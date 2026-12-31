"""Unit tests for VIP-RC02 Wave B P-B1 personal_delivery recovery & playback."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import tempfile
import threading
import pytest

from vip_fvs.personal_delivery import _probe_unix_socket, ensure_owner, resolve_playback
from vip_fvs.personal_library_inventory import InventoryRoot


@pytest.fixture
def short_socket_dir(tmp_path: Path):
    if len(str(tmp_path / "state" / "owner.sock").encode("utf-8")) <= 95:
        yield tmp_path
        return
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-") as td:
        sock_dir = Path(td)
        os.chmod(sock_dir, 0o700)
        info = sock_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700
        yield sock_dir


def _bind_unix_socket(path: Path) -> socket.socket:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.bind(str(path))
    sock.listen(4)
    return sock


def test_ensure_owner_rejects_symlink_socket(short_socket_dir: Path) -> None:
    state = short_socket_dir / "state"
    state.mkdir(mode=0o700)
    target = short_socket_dir / "other.sock"
    sock = _bind_unix_socket(target)
    try:
        (state / "owner.sock").symlink_to(target)
        spawned = False

        def spawn():
            nonlocal spawned
            spawned = True

        with pytest.raises(RuntimeError, match="OWNER_SOCKET_INVALID"):
            ensure_owner(state, spawn, lambda: True, mps_lock_path=short_socket_dir / "mps.lock")
        assert not spawned
    finally:
        sock.close()


def test_ensure_owner_rejects_regular_file_socket(tmp_path: Path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "owner.sock").write_bytes(b"not-a-socket")
    with pytest.raises(RuntimeError, match="OWNER_SOCKET_INVALID"):
        ensure_owner(state, lambda: None, lambda: True, mps_lock_path=tmp_path / "mps.lock")


def test_ensure_owner_stale_socket_recovers_when_mps_lock_absent(short_socket_dir: Path) -> None:
    state = short_socket_dir / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()  # Leaves stale socket path that returns ConnectionRefusedError

    spawned = []
    mps_lock = short_socket_dir / "absent-actual-pilot-mps.lock"
    assert not mps_lock.exists()

    ensure_owner(state, lambda: spawned.append(1), lambda: True, mps_lock_path=mps_lock)
    assert spawned == [1]
    assert not os.path.lexists(sock_path)


def test_ensure_owner_stale_socket_refuses_when_mps_lock_busy(short_socket_dir: Path) -> None:
    state = short_socket_dir / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()

    mps_lock = short_socket_dir / "actual-pilot-mps.lock"
    mps_lock.write_bytes(b"")
    holder_fd = os.open(mps_lock, os.O_RDONLY)
    try:
        fcntl.flock(holder_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spawned = []
        with pytest.raises(RuntimeError, match="OWNER_ORPHAN_LOCK_BUSY"):
            ensure_owner(state, lambda: spawned.append(1), lambda: True, mps_lock_path=mps_lock)
        assert spawned == []
        assert os.path.lexists(sock_path)
    finally:
        fcntl.flock(holder_fd, fcntl.LOCK_UN)
        os.close(holder_fd)


def test_ensure_owner_stale_socket_fails_closed_on_symlink_mps_lock(short_socket_dir: Path) -> None:
    state = short_socket_dir / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    stale = _bind_unix_socket(sock_path)
    stale.close()

    real_lock = short_socket_dir / "real.lock"
    real_lock.write_bytes(b"")
    link_lock = short_socket_dir / "link.lock"
    link_lock.symlink_to(real_lock)

    with pytest.raises(RuntimeError, match="OWNER_ORPHAN_LOCK_INVALID"):
        ensure_owner(state, lambda: None, lambda: True, mps_lock_path=link_lock)
    assert os.path.lexists(sock_path)


def test_ensure_owner_simultaneous_startup_spawns_once(short_socket_dir: Path) -> None:
    state = short_socket_dir / "state"
    state.mkdir(mode=0o700)
    sock_path = state / "owner.sock"
    server_holder = []
    spawn_count = 0
    count_lock = threading.Lock()

    def spawn():
        nonlocal spawn_count
        with count_lock:
            spawn_count += 1
        server_holder.append(_bind_unix_socket(sock_path))

    errors = []

    def worker():
        try:
            ensure_owner(state, spawn, lambda: True, mps_lock_path=short_socket_dir / "mps.lock")
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    try:
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert errors == []
        assert spawn_count == 1
    finally:
        for s in server_holder:
            s.close()


def test_probe_unix_socket(short_socket_dir: Path) -> None:
    sock_path = short_socket_dir / "owner.sock"
    assert _probe_unix_socket(sock_path) is False
    sock = _bind_unix_socket(sock_path)
    try:
        assert _probe_unix_socket(sock_path) is True
    finally:
        sock.close()
    assert _probe_unix_socket(sock_path) is False


def test_resolve_playback_o1_hardlink_and_stage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import vip_fvs.personal_delivery as delivery_mod

    lib_root = tmp_path / "library"
    lib_root.mkdir()
    media = lib_root / "clip.mp4"
    payload = b"fake-video-bytes"
    media.write_bytes(payload)
    # Create a hardlink so st_nlink == 2 on user media (must be allowed!)
    hardlink = tmp_path / "clip_hardlink.mp4"
    os.link(media, hardlink)
    assert media.stat().st_nlink == 2

    sha256 = hashlib.sha256(payload).hexdigest()
    stage_dir = tmp_path / "stage"
    stage_dir.mkdir(mode=0o700)

    probe_out = json.dumps({
        "streams": [{
            "index": 0,
            "time_base": "1/1000",
            "start_pts": 0,
            "duration_ts": 5000,
        }]
    }).encode()

    seen_cmd = []

    def fake_check_output(cmd, timeout=15):
        seen_cmd.append(cmd)
        return probe_out

    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")
    monkeypatch.setattr("subprocess.check_output", fake_check_output)
    monkeypatch.setattr(
        delivery_mod, "scan_inventory",
        lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("scan_inventory must not be called")),
    )

    root = InventoryRoot.create(lib_root, "lib_" + "a" * 32)
    window = {
        "relative_path": "clip.mp4",
        "source_sha256": sha256,
        "stream_index": 0,
        "start_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    res = resolve_playback(root, "occ_1", "rev_1", window, stage=stage_dir)
    assert res == {
        "status": "OK",
        "source_path": str(media),
        "source_pts": 1000,
        "stream_start_pts": 0,
        "relative_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    assert len(seen_cmd) == 1
    assert str(stage_dir) in seen_cmd[0][-1]


def test_resolve_playback_refuses_symlink(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lib_root = tmp_path / "library"
    lib_root.mkdir()
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"outside")
    link = lib_root / "clip.mp4"
    link.symlink_to(outside)

    monkeypatch.setenv("VIP_FFPROBE", "/usr/bin/false")
    root = InventoryRoot.create(lib_root, "lib_" + "b" * 32)
    window = {
        "relative_path": "clip.mp4",
        "stream_index": 0,
        "start_pts": 0,
        "timebase_num": 1,
        "timebase_den": 1000,
    }
    with pytest.raises(OSError):
        resolve_playback(root, "occ_1", "rev_1", window)


# ---------------------------------------------------------------------------
# Stage A — Defect A1: Lifecycle & Shutdown Regression Tests
# ---------------------------------------------------------------------------


def test_personal_collection_workspace_close_idempotent_and_ownership(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs.collections import CollectionStore
    from vip_fvs.personal_delivery import (
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )

    service_closed = False

    def _forbid_service_close() -> None:
        nonlocal service_closed
        service_closed = True

    fake_service = SimpleNamespace(close=_forbid_service_close)
    verifier = DeliveryWindowReferenceVerifier(fake_service)

    # owns_store=True (default): close() closes store and is idempotent; never closes service
    store_owned = CollectionStore(tmp_path / "owned.sqlite3", window_reference_verifier=verifier)
    ws_owned = PersonalCollectionWorkspace(store_owned, fake_service, verifier)
    assert ws_owned.collections is store_owned
    ws_owned.close()
    ws_owned.close()  # idempotent
    assert not service_closed
    with pytest.raises(Exception):
        store_owned.list_collections()

    # owns_store=False: close() does not close borrowed store
    store_borrowed = CollectionStore(tmp_path / "borrowed.sqlite3", window_reference_verifier=verifier)
    try:
        ws_borrowed = PersonalCollectionWorkspace(
            store_borrowed, fake_service, verifier, owns_store=False
        )
        ws_borrowed.close()
        ws_borrowed.close()
        assert store_borrowed.list_collections() == ()
    finally:
        store_borrowed.close()


def test_bridge_server_close_with_personal_collection_workspace(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.collections import CollectionStore
    from vip_fvs.personal_delivery import (
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    fake_service = SimpleNamespace(operations=frozenset())
    verifier = DeliveryWindowReferenceVerifier(fake_service)
    store = CollectionStore(tmp_path / "bridge_close.sqlite3", window_reference_verifier=verifier)
    workspace = PersonalCollectionWorkspace(store, fake_service, verifier)
    preview_service = PersonalPreviewService(tmp_path)
    server = BridgeServer(
        object(),
        library_management=fake_service,
        personal_workspace=workspace,
        personal_preview_service=preview_service,
    )
    # Must close cleanly without AttributeError and close the owned CollectionStore
    server.close()
    server.close()
    with pytest.raises(Exception):
        store.list_collections()


def test_run_surface_desktop_clean_shutdown_on_eof_and_joins_threads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.collections as collections_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            self.closed = False

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            self.closed = True

    close_calls: list[str] = []
    real_store_cls = collections_mod.CollectionStore

    class _TrackingStore(real_store_cls):
        def close(self) -> None:
            close_calls.append("close")
            super().close()

    worker_finished = threading.Event()

    def _fake_run_stdio(server) -> None:
        # Simulate an active background indexing thread still running at EOF
        def _bg() -> None:
            time.sleep(0.05)
            worker_finished.set()

        t = threading.Thread(target=_bg)
        server._library_management.threads.append(t)
        t.start()
        return None  # EOF

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    monkeypatch.setattr(collections_mod, "CollectionStore", _TrackingStore)
    monkeypatch.setattr(bridge_mod, "run_stdio", _fake_run_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert len(close_calls) >= 1
    assert worker_finished.is_set(), "background indexing thread was not joined on shutdown"


def test_run_surface_desktop_partial_init_failure_closes_collection_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.collections as collections_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            pass

    store_closed = []
    real_store_cls = collections_mod.CollectionStore

    class _TrackingStore(real_store_cls):
        def close(self) -> None:
            store_closed.append(True)
            super().close()

    def _failing_bridge(*_a, **_kw):
        raise RuntimeError("BRIDGE_INIT_FAILED")

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    monkeypatch.setattr(collections_mod, "CollectionStore", _TrackingStore)
    monkeypatch.setattr(bridge_mod, "BridgeServer", _failing_bridge)

    with pytest.raises(RuntimeError, match="BRIDGE_INIT_FAILED"):
        delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert store_closed, "CollectionStore.close() must run on partial initialization failure"


# ---------------------------------------------------------------------------
# Findings 3, 4, 5 — Reconciliation, Process Error Surfacing, Synthetic M1 E2E
# ---------------------------------------------------------------------------


def test_reconcile_interrupted_execution_constructs_owner_and_preserves_checkpoints(
    tmp_path: Path,
) -> None:
    from persistent_local_index.storage import WriterLock
    from vip_fvs.personal_delivery import reconcile_interrupted_execution
    from vip_fvs.personal_library_jobs import JobError, JobStore, reconcile_interrupted_job
    from vip_fvs.personal_library_registry import LibraryId

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    jobs = JobStore(state / "jobs")
    lib_id = LibraryId.new().value
    try:
        job = jobs.create_job(lib_id, unit_ids=("unit-1", "unit-2"))
        jobs.transition(job.job_id, "RUNNING", execution_id="exec-f3-1")
        jobs.checkpoint(job.job_id, "unit-1", artifact_ref="ref-1")
        interrupted = reconcile_interrupted_job(jobs, job.job_id, owner=None)
        assert interrupted.state == "INTERRUPTED_UNCERTAIN"
        jobs.close()

        # Healthy running owner refuses reconciliation and keeps INTERRUPTED_UNCERTAIN.
        with pytest.raises(JobError, match="RECONCILIATION_LOCK_NOT_CONFIRMED|RECONCILIATION_OWNER_UNCONFIRMED"):
            reconcile_interrupted_execution(
                state, lib_id, job.job_id, "exec-f3-1",
                owner_healthy_fn=lambda: True,
            )

        # Mismatched execution_id fails closed.
        with pytest.raises(ValueError, match="EXECUTION_IDENTITY_MISMATCH"):
            reconcile_interrupted_execution(
                state, lib_id, job.job_id, "wrong-exec",
                owner_healthy_fn=lambda: False,
            )

        # Stopped owner reconciles INTERRUPTED_UNCERTAIN -> FAILED and preserves checkpoints.
        reconciled = reconcile_interrupted_execution(
            state, lib_id, job.job_id, "exec-f3-1",
            owner_healthy_fn=lambda: False,
        )
        assert reconciled.state == "FAILED"
        assert reconciled.error_code == "RECONCILED_AFTER_INTERRUPTION"
        assert reconciled.completed_unit_ids == ("unit-1",)

        # Verify preparation.lock was released cleanly.
        with WriterLock(state / "preparation.lock"):
            pass
    finally:
        jobs.close()


def test_delivery_service_library_reconcile_unblocks_retry_and_respects_active_live(
    tmp_path: Path,
) -> None:
    from types import SimpleNamespace
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_library_jobs import JobError, JobStore, reconcile_interrupted_job
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        enqueued = []
        service.enqueue = lambda lib: enqueued.append(lib.library_id) or jobs.create_job(
            lib.library_id, unit_ids=("u-retry",)
        )
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]

        job = jobs.create_job(lib_id, unit_ids=("u-1", "u-2"))
        jobs.transition(job.job_id, "RUNNING", execution_id="exec-live-1")
        jobs.checkpoint(job.job_id, "u-1", artifact_ref="art-1")
        reconcile_interrupted_job(jobs, job.job_id, owner=None)

        # Unresolved job blocks library_retry.
        with pytest.raises(JobError, match="JOB_EXECUTION_UNRESOLVED"):
            service.desktop("library_retry", {"library_id": lib_id, "job_id": job.job_id})

        # If live execution is marked active, reconcile refuses.
        service._active_live[job.job_id] = SimpleNamespace(
            active=True, execution_id="exec-live-1", library_id=lib_id
        )
        with pytest.raises(ValueError, match="RECONCILIATION_"):
            service.desktop(
                "library_reconcile",
                {"library_id": lib_id, "job_id": job.job_id, "execution_id": "exec-live-1"},
            )
        service._active_live.clear()

        # Reconcile succeeds (even without explicit execution_id) -> FAILED, checkpoints preserved.
        reconciled = service.desktop(
            "library_reconcile", {"library_id": lib_id, "job_id": job.job_id}
        )
        assert reconciled == {
            "status": "OK",
            "library_id": lib_id,
            "job_id": job.job_id,
            "state": "FAILED",
        }
        assert jobs.checkpoint_refs(job.job_id) == {"u-1": "art-1"}
        status = service.desktop("library_status", {"library_id": lib_id})
        assert status["state"] == "FAILED"
        assert status["error_code"] == "RECONCILED_AFTER_INTERRUPTION"

        # Retry is now unblocked!
        retried = service.desktop("library_retry", {"library_id": lib_id, "job_id": job.job_id})
        assert retried["status"] == "OK"
        assert retried["state"] == "QUEUED"
        assert enqueued == [lib_id]
    finally:
        jobs.close()
        registry.close()


@pytest.mark.parametrize("failure_stage,exc_factory,expected_code", [
    ("finish", lambda: RuntimeError("JOB_SEAL_SOURCE_MISMATCH"), "JOB_SEAL_SOURCE_MISMATCH"),
    ("publish", lambda: ValueError("PUBLICATION_STALE"), "PUBLICATION_STALE"),
])
def test_delivery_service_process_surfaces_post_preparing_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure_stage: str, exc_factory, expected_code: str
) -> None:
    from contextlib import contextmanager
    from types import SimpleNamespace
    import vip_fvs.personal_delivery as delivery_mod
    from vip_fvs.personal_library_inventory import InventoryRoot
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()
    (media / "clip.mp4").write_bytes(b"synthetic-bytes")

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService_cls = delivery_mod.DeliveryService
        service = DeliveryService_cls(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        item = registry.get(lib_id)
        root = InventoryRoot.create(media, lib_id)
        job = jobs.begin_preparation(lib_id)

        class _FakeUnit:
            fingerprint = "a" * 64

        fake_spec = SimpleNamespace(identity="spec")
        fake_identity = SimpleNamespace(
            video_generation_id="b" * 64,
            video_revision_id="11111111-1111-4111-8111-111111111111",
        )
        import vip_fvs.personal_library_publication as pub_mod
        monkeypatch.setattr(delivery_mod, "prepare_library", lambda *_a, **_kw: (fake_spec, (_FakeUnit(),)))
        monkeypatch.setattr(delivery_mod, "build_video_identity", lambda _s: fake_identity)
        monkeypatch.setattr(pub_mod, "current_record_token", lambda *_a: None)
        monkeypatch.setattr(delivery_mod, "production_release", lambda: "rel")

        @contextmanager
        def fake_live(job_store, jid, _sock, _rel):
            eid = "exec-fake"
            job_store.transition(jid, "RUNNING", execution_id=eid)
            yield SimpleNamespace(execution_id=eid, client=SimpleNamespace(active_request_id=None))

        @contextmanager
        def fake_open_rev(*_a, **_kw):
            yield SimpleNamespace()

        monkeypatch.setattr(delivery_mod, "live_index_execution", fake_live)
        monkeypatch.setattr(delivery_mod, "open_video_revision", fake_open_rev)
        monkeypatch.setattr(delivery_mod, "execute_video_index_job", lambda **_kw: None)

        if failure_stage == "finish":
            monkeypatch.setattr(
                delivery_mod,
                "finish_video_index_job",
                lambda *_a, **_kw: (_ for _ in ()).throw(exc_factory()),
            )
        else:
            def complete_finish(_paths, _ident, _src, _inv, jstore, jid, _live):
                jstore.checkpoint(jid, "a" * 64, artifact_ref="ref-1")
                return jstore.transition(jid, "COMPLETE")

            monkeypatch.setattr(delivery_mod, "finish_video_index_job", complete_finish)
            monkeypatch.setattr(
                delivery_mod,
                "publish",
                lambda *_a, **_kw: (_ for _ in ()).throw(exc_factory()),
            )

        service.process(root, job)

        status = service.desktop("library_status", {"library_id": lib_id})
        assert status["state"] == "FAILED"
        assert status["error_code"] == expected_code

        # Verify retry is unblocked in both cases.
        retried = []
        service.enqueue = lambda lib: retried.append(lib.library_id) or jobs.create_job(
            lib.library_id, unit_ids=("b" * 64,)
        )
        retry_res = service.desktop("library_retry", {"library_id": lib_id, "job_id": job.job_id})
        assert retry_res["status"] == "OK"
        assert retried == [lib_id]
    finally:
        jobs.close()
        registry.close()


def test_personal_local_tampered_identity_still_fails_closed(tmp_path: Path) -> None:
    from dataclasses import replace
    from types import SimpleNamespace
    from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
    from vip_fvs.personal_delivery import (
        DeliveryService,
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        tampered_identity = SimpleNamespace(
            generation={"qualification_mode": "PERSONAL_LOCAL"},
            space={"tampered": True},
            policy={},
            runtime_identity="tampered",
            expected_coverage=[],
        )
        fake_manifest = SimpleNamespace(sha256="a" * 64)
        fake_snapshot = SimpleNamespace(entries=())

        import vip_fvs.personal_library_publication as pub_mod
        original_cwi = pub_mod.completed_generation_with_inventory
        original_cg = pub_mod.completed_generation
        pub_mod.completed_generation_with_inventory = lambda *_a: (fake_manifest, tampered_identity, fake_snapshot)
        pub_mod.completed_generation = lambda *_a: (fake_manifest, tampered_identity)
        try:
            with pytest.raises(ValueError, match="INVALID_PERSONAL_PROFILE"):
                service.desktop("library_playback", {
                    "library_id": lib_id,
                    "occurrence_id": "occ-1",
                    "window_fingerprint": "wf-1",
                    "generation": "a" * 64,
                })
            verifier = DeliveryWindowReferenceVerifier(service)
            with pytest.raises(ValueError, match="INVALID_PERSONAL_PROFILE"):
                verifier.verify(WindowReferenceCandidate(
                    hit_key={"library_id": lib_id, "window_fingerprint": "wf-1", "occurrence_id": "occ-1"},
                    original_query="q", original_rank=1, score=0.5, evidence_class="VISUALLY_OBSERVED",
                ))
            store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
            try:
                ws = PersonalCollectionWorkspace(store, service, verifier)
                col = store.create("Test")
                with pytest.raises(ValueError, match="INVALID_PERSONAL_PROFILE"):
                    ws.add_window_reference(col.collection_id, {
                        "library_id": lib_id, "generation": "a" * 64, "occurrence_id": "occ-1",
                        "window_fingerprint": "wf-1", "score": 0.5,
                        "start_pts": 0, "end_pts_exclusive": 1, "timebase_num": 1, "timebase_den": 30,
                        "query": "q", "rank": 1, "evidence_class": "MATCHED",
                    })
                preview_svc = PersonalPreviewService(state, service=service)
                with pytest.raises(ValueError, match="INVALID_PERSONAL_PROFILE"):
                    preview_svc._resolve_verified_window(lib_id, "a" * 64, "occ-1", "wf-1")
            finally:
                store.close()
        finally:
            pub_mod.completed_generation_with_inventory = original_cwi
            pub_mod.completed_generation = original_cg
    finally:
        jobs.close()
        registry.close()


def test_synthetic_milestone1_cfr_vfr_surface_and_source_identity_playback(
    tmp_path: Path,
) -> None:
    import shutil
    import sys
    import time
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("ffmpeg/ffprobe unavailable")
    integration_dir = str(Path(__file__).resolve().parents[1] / "integration")
    if integration_dir not in sys.path:
        sys.path.insert(0, integration_dir)
    from personal_library_fixture import synthesize_cfr_vfr_media, synthetic_milestone1_surface
    from vip_fvs.media_presentation_contracts import MediaScope

    media_dir = tmp_path / "media"
    cfr_path, vfr_path = synthesize_cfr_vfr_media(media_dir)
    with synthetic_milestone1_surface(tmp_path, media_dir, with_bridge=False) as env:
        service = env["service"]
        workspace = env["workspace"]
        preview_service = env["preview_service"]

        lib_id = service.desktop("library_create", {"path": str(media_dir)})["library_id"]
        service.desktop("library_index", {"library_id": lib_id})
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            status = service.desktop("library_status", {"library_id": lib_id})
            if status.get("coverage") == "COMPLETE":
                break
            assert status.get("state") != "FAILED", status
            time.sleep(0.05)
        else:
            pytest.fail(f"Synthetic indexing did not complete: {status}")

        gen = status["generation"]
        catalog = service.desktop("library_catalog", {"library_id": lib_id, "limit": 50, "offset": 0})
        assert catalog["total"] == 2
        by_name = {Path(item["relative_path"]).name: item for item in catalog["items"]}
        assert set(by_name) == {"synthetic_cfr.mp4", "synthetic_vfr.mp4"}

        search_res = service.desktop("library_search", {"library_id": lib_id, "query": "synthetic", "top_k": 10})
        assert len(search_res["hits"]) >= 2

        col_id = workspace.store.create("M1 CFR+VFR").collection_id
        for name, expected_path in (("synthetic_cfr.mp4", cfr_path), ("synthetic_vfr.mp4", vfr_path)):
            occ_id = by_name[name]["occurrence_id"]
            rev_id = by_name[name]["source_revision_id"]
            hit = next(h for h in search_res["hits"] if h["occurrence_id"] == occ_id)

            # library_playback succeeds for SYNTHETIC identity
            pb = service.desktop("library_playback", {
                "library_id": lib_id,
                "occurrence_id": occ_id,
                "window_fingerprint": hit["window_fingerprint"],
                "generation": gen,
            })
            assert pb["status"] == "OK"
            assert pb["source_path"] == str(expected_path)
            assert pb["source_pts"] == hit["start_pts"]

            # PersonalPreviewService manifest + image succeed for SYNTHETIC identity
            scope = MediaScope.from_dict({
                "kind": "RETAINED_WINDOW",
                "selection_id": f"personal:{lib_id}:{gen}:{occ_id}:{hit['window_fingerprint']}",
            })
            manifest_res = preview_service.personal_manifest(scope, limit=8, offset=0)
            assert manifest_res["status"] == "OK"
            ready_samples = [s for s in manifest_res["samples"] if s["media_state"] == "READY"]
            assert len(ready_samples) == 2
            img_res = preview_service.personal_image(scope, ready_samples[0]["derivative_id"])
            assert img_res["status"] == "OK" and img_res["image_byte_length"] > 0

            # Save WINDOW reference & reopen seek request (Finding 4 & 5)
            saved = workspace.add_window_reference(col_id, {
                "library_id": lib_id,
                "generation": gen,
                "occurrence_id": occ_id,
                "window_fingerprint": hit["window_fingerprint"],
                "score": hit["score"],
                "start_pts": hit["start_pts"],
                "end_pts_exclusive": hit["end_pts_exclusive"],
                "timebase_num": hit["timebase_num"],
                "timebase_den": hit["timebase_den"],
                "query": "synthetic",
                "rank": hit["rank"],
                "evidence_class": "MATCHED",
            })
            sel_id = saved["reference"]["selection_id"]
            seek_res = workspace.collection_seek_request(col_id, sel_id)
            assert seek_res["status"] == "OK"
            assert seek_res["seek_request"]["selection_kind"] == "WINDOW"
            assert seek_res["seek_request"]["source_revision_id"] == rev_id

        # If bridge module is importable (once mcp_tools is present), verify _personal_identity_playback_response too;
        # otherwise test the standalone logic directly if available.
        try:
            from vip_fvs.bridge import _personal_identity_playback_response
        except ModuleNotFoundError:
            return
        vfr_occ = by_name["synthetic_vfr.mp4"]["occurrence_id"]
        vfr_rev = by_name["synthetic_vfr.mp4"]["source_revision_id"]
        vfr_pb = _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )
        assert vfr_pb["status"] == "OK"
        assert vfr_pb["availability"] == "AVAILABLE"
        assert vfr_pb["source_locator"] == str(vfr_path)
        assert vfr_pb["source_path"] == str(vfr_path)
        assert vfr_pb["occurrence_identity_state"] == "VERIFIED"
        assert vfr_pb["custody_state"] == "PRESERVED"
        assert vfr_pb["playback_identity_continuity"] == "NOT_ESTABLISHED"
        assert vfr_pb["timebase_num"] == 1 and vfr_pb["timebase_den"] == 12000

        # Fail-closed drift checks: wrong revision, modified bytes, missing file
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id="rev_wrong",
        )["status"] == "UNAVAILABLE"
        orig_bytes = vfr_path.read_bytes()
        vfr_path.write_bytes(orig_bytes + b"drift")
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )["status"] == "UNAVAILABLE"
        vfr_path.write_bytes(orig_bytes)
        vfr_path.rename(media_dir / "moved.mp4")
        assert _personal_identity_playback_response(
            service, workspace, vfr_occ, expected_source_revision_id=vfr_rev,
        )["status"] == "UNAVAILABLE"


def test_synthetic_identity_allowed_where_guarded(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_library_publication as pub_mod
    from vip_fvs.bridge import _personal_identity_playback_response
    from vip_fvs.collections import CollectionStore, WindowReferenceCandidate
    from vip_fvs.media_presentation_contracts import HitKey
    from vip_fvs.personal_delivery import (
        DeliveryService,
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        wf_fp = "c" * 64
        src_sha = "b" * 64
        gen_sha = "a" * 64
        synthetic_identity = SimpleNamespace(
            generation={"qualification_mode": "SYNTHETIC"},
            video_generation_id=gen_sha,
            video_revision_id="rev-gen-1",
            space={"synthetic": True},
            policy={},
            runtime_identity="synthetic",
            expected_coverage=({
                "window_fingerprint": wf_fp,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 2,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
            },),
        )
        fake_manifest = SimpleNamespace(sha256=gen_sha)
        fake_snapshot = SimpleNamespace(entries=(
            SimpleNamespace(occurrence_id="occ-1", source_revision_id="rev-1",
                            relative_path="clip.mp4", sha256=src_sha),
        ))

        monkeypatch.setattr(pub_mod, "completed_generation_with_inventory",
                            lambda *_a: (fake_manifest, synthetic_identity, fake_snapshot))
        monkeypatch.setattr(pub_mod, "completed_generation",
                            lambda *_a: (fake_manifest, synthetic_identity))
        monkeypatch.setattr(delivery_mod, "resolve_playback",
                            lambda *_a, **_kw: {
                                "status": "OK",
                                "source_path": str(media / "clip.mp4"),
                                "source_pts": 0,
                                "stream_start_pts": 0,
                                "relative_pts": 0,
                                "timebase_num": 1,
                                "timebase_den": 30,
                            })

        pb = service.desktop("library_playback", {
            "library_id": lib_id, "occurrence_id": "occ-1",
            "window_fingerprint": wf_fp, "generation": gen_sha,
        })
        assert pb["status"] == "OK"

        import hashlib
        verifier = DeliveryWindowReferenceVerifier(service)
        hit_key = HitKey(
            query_id="q-1",
            query_sha256=hashlib.sha256(b"q").hexdigest(),
            snapshot_sha256=gen_sha,
            compatibility_sha256=gen_sha,
            generation_id=gen_sha,
            revision_id=lib_id,
            row_id=0,
            expected_ordinal=0,
            window_fingerprint=wf_fp,
            occurrence_id="occ-1",
            source_revision_id="rev-1",
            source_sha256=src_sha,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=2,
            timebase_num=1,
            timebase_den=30,
        )
        verified = verifier.verify(WindowReferenceCandidate(
            hit_key=hit_key,
            original_query="q", original_rank=1, score=0.5, evidence_class="VISUALLY_OBSERVED",
        ))
        assert verified.hit_key.occurrence_id == "occ-1"

        store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
        try:
            ws = PersonalCollectionWorkspace(store, service, verifier)
            col = store.create("Synth")
            added = ws.add_window_reference(col.collection_id, {
                "library_id": lib_id, "generation": gen_sha, "occurrence_id": "occ-1",
                "window_fingerprint": wf_fp, "score": 0.5,
                "start_pts": 0, "end_pts_exclusive": 2, "timebase_num": 1, "timebase_den": 30,
                "query": "q", "rank": 1, "evidence_class": "MATCHED",
            })
            assert added["status"] == "OK"
            seek = ws.collection_seek_request(col.collection_id, added["reference"]["selection_id"])
            assert seek["status"] == "OK"

            preview_svc = PersonalPreviewService(state, service=service)
            resolved = preview_svc._resolve_verified_window(lib_id, gen_sha, "occ-1", wf_fp)
            assert resolved[5].occurrence_id == "occ-1"

            bridge_pb = _personal_identity_playback_response(
                service, ws, "occ-1", expected_source_revision_id="rev-1",
            )
            assert bridge_pb["status"] == "OK"
            assert bridge_pb["occurrence_id"] == "occ-1"
        finally:
            store.close()
    finally:
        jobs.close()
        registry.close()


def test_delivery_service_library_status_reads_latest_job_once_and_preserves_error_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        mcp_status = service.mcp_handlers(frozenset({lib_id}))["library_status"]

        calls = 0
        real_latest = jobs.latest

        def counting_latest(library_id: str):
            nonlocal calls
            calls += 1
            return real_latest(library_id)

        monkeypatch.setattr(jobs, "latest", counting_latest)

        # Pre-unit FAILED surfaces error_code and total == 0 with a single jobs.latest read.
        prep_job = jobs.begin_preparation(lib_id)
        jobs.transition(prep_job.job_id, "FAILED", error_code="STAGING_EXHAUSTED")
        calls = 0
        desktop_res = service.desktop("library_status", {"library_id": lib_id})
        assert calls == 1
        assert desktop_res["state"] == "FAILED"
        assert desktop_res["total"] == 0
        assert desktop_res["error_code"] == "STAGING_EXHAUSTED"

        calls = 0
        mcp_res = mcp_status(library_id=lib_id)
        assert calls == 1
        assert mcp_res["state"] == "FAILED"
        assert mcp_res["total"] == 0
        assert mcp_res["error_code"] == "STAGING_EXHAUSTED"

        # Sidecar publication failure on a COMPLETE job still surfaces FAILED with a single jobs.latest read.
        done_job = jobs.create_job(lib_id, unit_ids=("u-1",))
        jobs.transition(done_job.job_id, "RUNNING", execution_id="exec-pub")
        jobs.checkpoint(done_job.job_id, "u-1", artifact_ref="art-1")
        jobs.transition(done_job.job_id, "COMPLETE")
        service._record_job_error(done_job.job_id, "PUBLICATION_STALE")

        calls = 0
        pub_res = service.desktop("library_status", {"library_id": lib_id})
        assert calls == 1
        assert pub_res["state"] == "FAILED"
        assert pub_res["total"] == 1
        assert pub_res["completed"] == 1
        assert pub_res["error_code"] == "PUBLICATION_STALE"

        calls = 0
        assert mcp_status(library_id=lib_id) == pub_res
        assert calls == 1
    finally:
        jobs.close()
        registry.close()


def test_run_surface_desktop_serves_metadata_while_owner_warming_and_gates_search(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json
    import time
    from persistent_local_index.storage import WriterLock
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_library_management as mgmt_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    owner_entered = threading.Event()
    allow_owner_finish = threading.Event()
    owner_finished = threading.Event()

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            self.closed = False

        def _exchange(self, *_a, **_kw) -> bool:
            return True

        def close(self) -> None:
            self.closed = True

    def _blocking_ensure_owner(*_a, **_kw) -> None:
        owner_entered.set()
        assert allow_owner_finish.wait(timeout=5.0)
        owner_finished.set()

    def _fake_search(*_a, **_kw):
        return {"generation": "gen-ready", "hits": []}

    responses: list[dict] = []

    def _drive_stdio(server) -> None:
        assert owner_entered.wait(timeout=2.0)
        server._library_management._search_warm_wait_seconds = 0.02

        def _send(req_id: str, op: str, args: dict) -> dict:
            line = json.dumps({
                "protocol_version": 1,
                "request_id": req_id,
                "operation": op,
                "arguments": args,
            }).encode("utf-8") + b"\n"
            return json.loads(server.handle_line(line))

        t0 = time.monotonic()
        create_res = _send("req-create", "library_create", {"path": str(media)})
        lib_id = create_res["result"]["library_id"]
        list_res = _send("req-list", "library_list", {})
        status_res = _send("req-status", "library_status", {"library_id": lib_id})
        elapsed = time.monotonic() - t0
        assert elapsed < 2.0, f"metadata calls took {elapsed:.3f}s while owner warming"
        assert list_res["status"] == "OK"
        assert status_res["status"] == "OK"
        assert not allow_owner_finish.is_set()

        warming_search = _send(
            "req-search-warming", "library_search",
            {"library_id": lib_id, "query": "sunset", "top_k": 5},
        )
        assert warming_search["status"] == "UNAVAILABLE"
        assert warming_search["result"]["error_code"] == "MODEL_WARMING"

        allow_owner_finish.set()
        assert owner_finished.wait(timeout=2.0)
        # Wait briefly for readiness transition after ensure_owner returns.
        assert server._library_management._owner_readiness.wait_ready(timeout=2.0) == "READY"

        ready_search = _send(
            "req-search-ready", "library_search",
            {"library_id": lib_id, "query": "sunset", "top_k": 5},
        )
        assert ready_search["status"] == "OK"
        assert ready_search["result"]["generation"] == "gen-ready"
        responses.extend([create_res, list_res, status_res, warming_search, ready_search])

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _blocking_ensure_owner)
    monkeypatch.setattr(mgmt_mod, "search", _fake_search)
    monkeypatch.setattr(bridge_mod, "run_stdio", _drive_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=media)

    assert len(responses) == 5
    with WriterLock(state / "startup.lock"), WriterLock(state / "attachments"):
        pass


def test_run_surface_desktop_reports_owner_failure_and_gates_index_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def close(self) -> None:
            pass

    def _failing_ensure_owner(*_a, **_kw) -> None:
        raise RuntimeError("OWNER_START_FAILED")

    live_called = False

    def _unexpected_live(*_a, **_kw):
        nonlocal live_called
        live_called = True
        raise AssertionError("live_index_execution must not run when owner failed")

    def _drive_stdio(server) -> None:
        service = server._library_management
        assert service._owner_readiness.wait_ready(timeout=2.0) == "FAILED"
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        assert service.desktop("library_list", {})["status"] == "OK"

        search_res = service.desktop(
            "library_search", {"library_id": lib_id, "query": "ocean", "top_k": 5},
        )
        assert search_res == {"status": "UNAVAILABLE", "error_code": "OWNER_START_FAILED"}

        job = service.jobs.create_job(lib_id, unit_ids=("unit-1",))
        ok = service._run_live_index_execution(
            service.jobs, job.job_id, (None, None, None, None, (), None),
        )
        assert ok is False
        failed_job = service.jobs.get(job.job_id)
        assert failed_job.state == "FAILED"
        assert failed_job.error_code == "OWNER_START_FAILED"

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _failing_ensure_owner)
    monkeypatch.setattr(delivery_mod, "live_index_execution", _unexpected_live)
    monkeypatch.setattr(bridge_mod, "run_stdio", _drive_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=media)
    assert live_called is False


def test_run_surface_desktop_close_while_owner_warming_releases_locks_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time
    from persistent_local_index.storage import WriterLock
    import vip_fvs.bridge as bridge_mod
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    owner_finished = threading.Event()

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def close(self) -> None:
            pass

    def _slow_ensure_owner(owner_state, *_a, **_kw) -> None:
        with WriterLock.blocking_exclusive(owner_state / "startup.lock"):
            time.sleep(0.15)
        owner_finished.set()

    def _quick_eof_stdio(server) -> None:
        assert server._library_management.desktop("library_list", {})["status"] == "OK"

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _slow_ensure_owner)
    monkeypatch.setattr(bridge_mod, "run_stdio", _quick_eof_stdio)

    delivery_mod.run_surface("desktop", state, config=None, allowed=None)

    assert owner_finished.is_set()
    with WriterLock(state / "startup.lock"), WriterLock(state / "attachments"):
        pass


def test_run_surface_mcp_keeps_synchronous_owner_startup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.personal_delivery as delivery_mod
    import vip_fvs.personal_model_client as client_mod

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    events: list[str] = []

    class _FakeClient:
        def __init__(self, *_a, **_kw) -> None:
            pass

        def close(self) -> None:
            events.append("client_close")

    def _sync_ensure_owner(*_a, **_kw) -> None:
        events.append("ensure_owner")

    def _fake_mcp_surface(*_a, **_kw) -> None:
        events.append("mcp_surface")

    monkeypatch.setattr(client_mod, "PersonalModelExecutionClient", _FakeClient)
    monkeypatch.setattr(delivery_mod, "ensure_owner", _sync_ensure_owner)
    monkeypatch.setattr(delivery_mod, "_run_personal_mcp_surface", _fake_mcp_surface)

    delivery_mod.run_surface("mcp", state, config=None, allowed=None)
    assert events == ["ensure_owner", "mcp_surface", "client_close"]

