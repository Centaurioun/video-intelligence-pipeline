from __future__ import annotations

import importlib.util
from dataclasses import replace
import os
from pathlib import Path
import stat
import tempfile

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    resume_video_finalization,
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_registry import LibraryId
from vip_fvs.personal_model_client import PersonalModelExecutionClient
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian
try:
    from personal_library_examples import RELEASE, _generated_video_spec
except ModuleNotFoundError:  # Fallback when M1B fixture helper is not yet integrated.
    import hashlib
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.personal_model_ipc import ReleaseIdentity

    RELEASE = ReleaseIdentity("generated-video-profile", "r1", "a" * 64)

    def _generated_video_spec(entry, frame_payload: bytes):
        template = VideoBuildSpec.synthetic_fixture()
        expected = dict(template.expected_coverage[0])
        source_sha = entry.sha256
        frame_sha = hashlib.sha256(frame_payload).hexdigest()
        window = OrderedVideoWindow(
            source_sha, expected["stream_index"], expected["start_pts"], expected["end_pts_exclusive"],
            expected["timebase_num"], expected["timebase_den"], expected["construction_id"],
            expected["sampling_policy_id"], expected["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", expected["start_pts"], frame_sha, frame_payload),),
        )
        fingerprint = ordered_video_window_fingerprint(window)
        authorization_ref = "generated-root-capability"
        binding = {
            "occurrence_id": entry.occurrence_id,
            "source_revision_id": entry.source_revision_id,
            "authorization_ref": authorization_ref,
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fingerprint, occurrence_id=entry.occurrence_id,
                source_revision_id=entry.source_revision_id, source_sha256=source_sha,
                authorization_ref=authorization_ref, stream_index=window.stream_index,
                start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num, timebase_den=window.timebase_den,
            ),
        }
        expected.update(source_sha256=source_sha, window_fingerprint=fingerprint,
                        occurrence_bindings=(binding,))
        declared = dict(template.declared_inventory[0])
        declared.update(occurrence_id=entry.occurrence_id, source_revision_id=entry.source_revision_id,
                        source_sha256=source_sha, authorization_ref=authorization_ref)
        return replace(template, declared_inventory=(declared,), expected_coverage=(expected,)), window, (binding,)


def _video_worker(connection, pid_path: str):
    from pathlib import Path
    import os

    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        request = connection.recv()
        if request.get("kind") == "close":
            return
        if request.get("operation") == "EMBED_VIDEOS":
            count = len(request["video_payloads"])
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8] for _ in range(count)]}})
        else:
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8]]}})


@pytest.fixture
def short_socket_path(tmp_path: Path):
    candidate = tmp_path / "owner.sock"
    if len(str(candidate).encode("utf-8")) <= 95:
        yield candidate
        return
    base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
    with tempfile.TemporaryDirectory(dir=str(base), prefix="vip-sock-") as td:
        sock_dir = Path(td)
        os.chmod(sock_dir, 0o700)
        info = sock_dir.lstat()
        assert stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
        assert info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700
        yield sock_dir / "owner.sock"


@pytest.fixture
def sealed_job(tmp_path, short_socket_path):
    assert importlib.util.find_spec("vip_fvs.personal_library_indexing") is not None, \
        "CP05-E shared-owner indexing adapter is missing"
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job

    library_id = "lib_" + "a" * 32
    LibraryId(library_id)
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"generated source fixture; never decoded")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"generated encoded frame")
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(tmp_path / "index", identity.video_generation_id,
                                          identity.video_revision_id)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=(identity.expected_coverage[0]["window_fingerprint"],))
    from vip_fvs.personal_library_indexing import live_index_execution

    guardian = WorkerGuardian(tmp_path / "owner.lock", _video_worker, (str(tmp_path / "worker.pid"),))
    controller = None
    try:
        controller = PersonalModelController(short_socket_path, guardian, RELEASE)
        with live_index_execution(jobs, job.job_id, short_socket_path, RELEASE) as live:
            client = live.client
            unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings)
            with open_video_revision(revision_paths, identity, create=True) as store:
                result = execute_video_index_job(
                    inventory_root=inventory_root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=live, video_store=store,
                    units=(unit,), client=client, batch_size=1,
                )
                row = store.require_writer().execute(
                    "SELECT window_fingerprint FROM video_windows ORDER BY vector_row_id"
                ).fetchall()
                assert len(row) == 1
                assert row[0][0] == unit.fingerprint
            assert revision_paths.finalization_intent.exists()
            assert result.state == "RUNNING"
            assert hasattr(jobs, "checkpoint_refs")
            assert jobs.checkpoint_refs(job.job_id) == {
                unit.fingerprint: f"{identity.immutable_manifest_sha256}:0:{unit.fingerprint}"}
            from vip_fvs.personal_library_indexing import finish_video_index_job
            from unittest.mock import patch
            from vip_fvs.personal_library_indexing import IndexingError
            wrong = replace(revision_paths, database=tmp_path / "other.sqlite")
            with pytest.raises(IndexingError, match="JOB_SEAL_PATH"):
                finish_video_index_job(wrong, identity, inventory_root, inventory, jobs, job.job_id, live)
            with patch("persistent_local_index.video_persistence.resume_video_finalization",
                       side_effect=OSError("seal interrupted")):
                with pytest.raises(OSError, match="seal interrupted"):
                    finish_video_index_job(revision_paths, identity, inventory_root, inventory,
                                           jobs, job.job_id, live)
            assert jobs.get(job.job_id).state == "RUNNING"
            result = finish_video_index_job(revision_paths, identity, inventory_root, inventory,
                                            jobs, job.job_id, live)
            seal = resume_video_finalization(revision_paths, identity)
            assert seal["coverage_state"] == "COMPLETE"
            assert result.state == "COMPLETE"
            assert result.completed_unit_ids == (unit.fingerprint,)
            assert source_path.read_bytes() == b"generated source fixture; never decoded"
            assert int((tmp_path / "worker.pid").read_text()) > 0
        yield tmp_path / "index", inventory_root, inventory, jobs, job.job_id, identity, revision_paths
    finally:
        if controller is not None:
            controller.close()
        guardian.close()
        jobs.close()


def test_cancellation_after_owner_response_discards_uncommitted_generated_window(tmp_path, short_socket_path):
    assert importlib.util.find_spec("vip_fvs.personal_library_indexing") is not None
    from vip_fvs.personal_library_indexing import IndexingCancelled, VideoWindowUnit, execute_video_index_job

    library_id = "lib_" + "b" * 32
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"generated source fixture")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"generated frame")
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(tmp_path / "index", identity.video_generation_id,
                                          identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=(identity.expected_coverage[0]["window_fingerprint"],))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-generated-index-2")

    class ActiveGeneratedOwner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

    cancellation_observations = iter((False, True))
    guardian = WorkerGuardian(tmp_path / "owner.lock", _video_worker, (str(tmp_path / "worker.pid"),))
    controller = None
    client = None
    try:
        controller = PersonalModelController(short_socket_path, guardian, RELEASE)
        client = PersonalModelExecutionClient(short_socket_path, RELEASE, client_id="library-index")
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(IndexingCancelled, match="AFTER_OWNER_RESPONSE"):
                execute_video_index_job(
                    inventory_root=inventory_root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=ActiveGeneratedOwner(), video_store=store,
                    units=(VideoWindowUnit(entry, window, bindings),), client=client,
                    cancellation_requested=lambda: next(cancellation_observations, True),
                )
            assert store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0] == 0
        assert jobs.get(job.job_id).completed_units == 0
        assert source_path.read_bytes() == b"generated source fixture"
    finally:
        if client is not None:
            client.close()
        if controller is not None:
            controller.close()
        guardian.close()
        jobs.close()


def test_guardian_cleaned_up_if_controller_init_fails(tmp_path, short_socket_path):
    short_socket_path.write_bytes(b"existing-endpoint")
    guardian = WorkerGuardian(tmp_path / "owner.lock", _video_worker, (str(tmp_path / "worker.pid"),))
    controller = None
    try:
        with pytest.raises(FileExistsError, match="SOCKET_PATH_ALREADY_EXISTS"):
            controller = PersonalModelController(short_socket_path, guardian, RELEASE)
        assert guardian.lifecycle == "READY"
    finally:
        if controller is not None:
            controller.close()
        guardian.close()
    assert guardian.lifecycle == "STOPPED"
    assert not guardian.guardian_alive

@pytest.mark.parametrize("fault", ["payload", "ownership", "mutation", "checkpoint", "timeout"])
def test_index_refuses_unverified_work(tmp_path, fault):
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job
    from vip_fvs.personal_model_client import PersonalModelExecutionError

    root = InventoryRoot.create(tmp_path, "lib_" + "c" * 32)
    source = tmp_path / "generated.mp4"
    source.write_bytes(b"source")
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"frame")
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "derived", identity.video_generation_id,
                                 identity.video_revision_id)
    if fault == "payload":
        window = replace(window, frames=(replace(window.frames[0], payload=b"other"),))
    unit = VideoWindowUnit(entry, window, bindings)
    jobs = JobStore(tmp_path / "job.sqlite")
    job = jobs.create_job(root.library_id, unit_ids=(unit.fingerprint,))
    jobs.transition(job.job_id, "RUNNING", execution_id="live")
    if fault == "checkpoint":
        jobs.checkpoint(job.job_id, unit.fingerprint, artifact_ref="foreign")
    calls = []

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, not (calls and fault == "ownership"))

        def embed_videos(self, videos, *, timeout):
            calls.append(videos)
            if fault == "mutation":
                source.write_bytes(b"changed")
            if fault == "timeout":
                raise PersonalModelExecutionError("DEADLINE_EXCEEDED")
            return [[1., 0.]]

    try:
        with open_video_revision(paths, identity, create=True) as store:
            with pytest.raises(RuntimeError, match={
                "payload": "FRAME_DIGEST", "ownership": "OWNERSHIP", "mutation": "SOURCE_REVISION",
                "checkpoint": "CHECKPOINT", "timeout": "DEADLINE"}[fault]):
                execute_video_index_job(inventory_root=root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=Owner(), video_store=store, units=(unit,), client=Owner())
            assert len(calls) == int(fault not in ("payload", "checkpoint"))
            assert paths.vectors.stat().st_size == 0
            assert not paths.finalization_intent.exists()
            if fault in ("timeout", "ownership"):
                assert jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"
    finally:
        jobs.close()


def test_live_binding_owns_one_attempt_and_refuses_replacement(tmp_path):
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_jobs import JobError

    jobs = JobStore(tmp_path / "live.db")
    library = "lib_" + "d" * 32
    job = jobs.create_job(library, unit_ids=("window",))
    assert hasattr(indexing, "live_index_execution")
    with indexing.live_index_execution(jobs, job.job_id, tmp_path / "owner.sock", RELEASE) as live:
        assert live.inspect(job.job_id, live.execution_id).running
        assert not live.inspect("other", live.execution_id).authority_confirmed
        assert live.library_id == library
        with pytest.raises(JobError, match="UNRESOLVED"):
            with indexing.live_index_execution(jobs, job.job_id, tmp_path / "owner.sock", RELEASE):
                pytest.fail("second owner")
    assert not live.inspect(job.job_id, live.execution_id).authority_confirmed
    assert jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"
    with pytest.raises(JobError, match="UNRESOLVED"):
        jobs.create_job(library, unit_ids=("window",))
    jobs.close()


def test_generated_index_job_uses_shared_owner_and_seals_source_bound_window(sealed_job):
    _, _, _, jobs, job_id, _, _ = sealed_job
    assert jobs.get(job_id).state == "COMPLETE"


def test_publication_recovery_and_unresolved_execution(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    from vip_fvs.personal_library_jobs import JobError
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    publish = lambda snapshot, prior: pub.publish(index, root, snapshot, jobs, job_id, identity,
                                                   expected_current=prior)
    first = publish(inventory, None)
    first_token = pub.current_record_token(index, root.library_id)
    assert first_token is not None
    assert first.coverage_state == "COMPLETE"
    (root.path / "note.txt").write_bytes(b"unsupported")
    partial = scan_inventory(root)
    with pytest.raises(ValueError, match="INVENTORY_CHANGED"):
        publish(inventory, first_token)
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise InterruptedError
        patch.setattr(pub, "_switch", interrupt)
        with pytest.raises(InterruptedError):
            publish(partial, first_token)
    assert pub.reopen(index, root.library_id) == first
    second = publish(partial, first_token)
    second_token = pub.current_record_token(index, root.library_id)
    assert second_token is not None and second_token != first_token
    assert second.coverage_state == "PARTIAL"
    assert second.excluded_occurrences[0][1] == "UNSUPPORTED_FORMAT"
    with pytest.raises(ValueError, match="STALE"):
        publish(partial, first_token)
    assert pub.reopen(index, root.library_id, first_token) == first
    assert pub.reopen_by_manifest(index, root.library_id, first.sha256) == first
    other = jobs.create_job(root.library_id, unit_ids=("u",))
    jobs.transition(other.job_id, "RUNNING", execution_id="lost")
    jobs.transition(other.job_id, "INTERRUPTED_UNCERTAIN")
    with pytest.raises(JobError, match="UNRESOLVED"):
        publish(partial, second_token)
    assert pub.reopen(index, root.library_id) == second
    assert pub.completed_generation(index, root.library_id, jobs)[0] == second


def test_invalid_seal_and_artifact_corruption_block_visibility(sealed_job):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    receipt = paths.seal_receipt.read_bytes()
    paths.seal_receipt.write_bytes(b"{}")
    with pytest.raises(ValueError):
        pub.publish(index, root, inventory, jobs, job_id, identity, expected_current=None)
    with pytest.raises(FileNotFoundError):
        pub.reopen(index, root.library_id)
    paths.seal_receipt.write_bytes(receipt)
    pub.publish(index, root, inventory, jobs, job_id, identity, expected_current=None)
    paths.vectors.write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        pub.reopen(index, root.library_id)


def test_post_switch_interruption_and_changed_evidence(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    args = index, root, inventory, jobs, job_id, identity
    switch = pub._switch
    def interrupt(*args):
        switch(*args)
        raise InterruptedError
    with monkeypatch.context() as patch:
        patch.setattr(pub, "_switch", interrupt)
        with pytest.raises(InterruptedError):
            pub.publish(*args, expected_current=None)
    current = pub.reopen(index, root.library_id)
    current_token = pub.current_record_token(index, root.library_id)
    assert current_token is not None
    scan = pub.scan_inventory
    def change(*args, **kwargs):
        result = scan(*args, **kwargs)
        paths.seal_receipt.write_bytes(b"{}")
        return result
    monkeypatch.setattr(pub, "scan_inventory", change)
    with pytest.raises(ValueError, match="ARTIFACT"):
        pub.publish(*args, expected_current=current_token)


def test_generated_search_checks_durable_completion_and_native_time(sealed_job, tmp_path, short_socket_path):
    from vip_fvs import personal_library_publication as pub
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    (root.path / "note.txt").write_bytes(b"unsupported")
    manifest = pub.publish(index, root, scan_inventory(root), jobs, job_id, identity, expected_current=None)
    client = PersonalModelExecutionClient(short_socket_path, RELEASE, client_id="reader")
    lost = JobStore(tmp_path / "lost.sqlite")
    try:
        with pytest.raises(ValueError, match="JOB_MISMATCH"):
            pub.search(index, root.library_id, lost, client, "clip", top_k=1)
        assert pub.reopen(index, root.library_id) == manifest
        results = pub.search(index, root.library_id, jobs, client, "clip", top_k=1)
        assert results["generation"] == manifest.sha256
        assert results["coverage"] == "PARTIAL" and results["excluded"] == 1
        hit, = results["hits"]
        assert hit["occurrence_id"] == inventory.entries[0].occurrence_id
        assert hit["score"] == pytest.approx(1)
        for key in ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
            assert type(hit[key]) is int and hit[key] == identity.expected_coverage[0][key]
    finally:
        lost.close()
        client.close()


def test_concurrent_publisher_and_failed_write_leave_current(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    args = index, root, inventory, jobs, job_id, identity
    current = pub.publish(*args, expected_current=None)
    current_token = pub.current_record_token(index, root.library_id)
    assert current_token is not None
    with pub.WriterLock(index / root.library_id / ".publisher.lock"):
        with pytest.raises((OSError, RuntimeError)):
            pub.publish(*args, expected_current=current_token)
    def fail(fd):
        raise OSError("disk full")
    monkeypatch.setattr(pub.os, "fsync", fail)
    with pytest.raises(OSError, match="disk full"):
        pub.publish(*args, expected_current=current_token)
    assert pub.reopen(index, root.library_id) == current


def test_multi_window_indexing_hashes_source_os_not_ows(tmp_path, monkeypatch):
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    library_id = "lib_" + "6" * 32
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"single source with multiple windows")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]

    # Build 3 distinct windows referencing the same source occurrence.
    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    units = []
    expected_coverage = []
    for idx in range(3):
        payload = f"frame-{idx}".encode()
        import hashlib
        digest = hashlib.sha256(payload).hexdigest()
        frame = OrderedVideoFrame(
            frame_id=f"f-{idx}",
            pts=idx * 1000,
            decoded_input_sha256=digest,
            payload=payload,
        )
        window = replace(
            base_window,
            start_pts=idx * 1000,
            end_pts_exclusive=(idx + 1) * 1000,
            frames=(frame,),
        )
        from persistent_local_index.video_persistence import temporal_binding_sha256
        win_bindings = tuple(
            {
                **dict(b),
                "temporal_binding_sha256": temporal_binding_sha256(
                    window_fingerprint=unit_fp,
                    occurrence_id=b["occurrence_id"],
                    source_revision_id=b["source_revision_id"],
                    source_sha256=window.source_sha256,
                    authorization_ref=b["authorization_ref"],
                    stream_index=window.stream_index,
                    start_pts=window.start_pts,
                    end_pts_exclusive=window.end_pts_exclusive,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                ),
            }
            for b in bindings
            for unit_fp in [VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings).fingerprint]
        )
        unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
        units.append(unit)
        cov = dict(spec.expected_coverage[0])
        cov["expected_ordinal"] = idx
        cov["window_fingerprint"] = unit.fingerprint
        cov["start_pts"] = window.start_pts
        cov["end_pts_exclusive"] = window.end_pts_exclusive
        cov["occurrence_bindings"] = list(win_bindings)
        expected_coverage.append(cov)
    spec = replace(spec, expected_coverage=tuple(expected_coverage))
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-os-hash")

    rev_calls = 0
    stat_calls = 0
    real_rev = indexing.verify_source_revision
    real_stat = indexing.verify_source_stat

    def counted_rev(*args, **kwargs):
        nonlocal rev_calls
        rev_calls += 1
        return real_rev(*args, **kwargs)

    def counted_stat(*args, **kwargs):
        nonlocal stat_calls
        stat_calls += 1
        return real_stat(*args, **kwargs)

    monkeypatch.setattr(indexing, "verify_source_revision", counted_rev)
    monkeypatch.setattr(indexing, "verify_source_stat", counted_stat)

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=Owner(),
                video_store=store,
                units=tuple(units),
                client=Owner(),
                batch_size=1,
            )
    finally:
        jobs.close()

    # O(S): full-file SHA-256 verification called strictly twice (1× admission + 1× pre-seal), not W=3 times per loop.
    assert rev_calls == 2
    assert stat_calls > 0


def _build_two_window_indexing_fixture(tmp_path, library_suffix: str = "7"):
    import hashlib
    from persistent_local_index.video_persistence import temporal_binding_sha256
    from vip_fvs.eg2_runtime import OrderedVideoFrame
    from vip_fvs.personal_library_indexing import VideoWindowUnit

    library_id = "lib_" + library_suffix * 32
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"f21 two-window source fixture")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]

    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    units = []
    expected_coverage = []
    for idx in range(2):
        payload = f"frame-{idx}".encode()
        digest = hashlib.sha256(payload).hexdigest()
        frame = OrderedVideoFrame(
            frame_id=f"f-{idx}",
            pts=idx * 1000,
            decoded_input_sha256=digest,
            payload=payload,
        )
        window = replace(
            base_window,
            start_pts=idx * 1000,
            end_pts_exclusive=(idx + 1) * 1000,
            frames=(frame,),
        )
        fp = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings).fingerprint
        win_bindings = tuple(
            {
                **dict(b),
                "temporal_binding_sha256": temporal_binding_sha256(
                    window_fingerprint=fp,
                    occurrence_id=b["occurrence_id"],
                    source_revision_id=b["source_revision_id"],
                    source_sha256=window.source_sha256,
                    authorization_ref=b["authorization_ref"],
                    stream_index=window.stream_index,
                    start_pts=window.start_pts,
                    end_pts_exclusive=window.end_pts_exclusive,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                ),
            }
            for b in bindings
        )
        unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
        units.append(unit)
        cov = dict(spec.expected_coverage[0])
        cov["expected_ordinal"] = idx
        cov["window_fingerprint"] = unit.fingerprint
        cov["start_pts"] = window.start_pts
        cov["end_pts_exclusive"] = window.end_pts_exclusive
        cov["occurrence_bindings"] = list(win_bindings)
        expected_coverage.append(cov)
    spec = replace(spec, expected_coverage=tuple(expected_coverage))
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    return source_path, inventory_root, inventory, identity, revision_paths, tuple(units)


def test_f21_video_before_checkpoint_resume_unchanged_source_no_duplicate_embed(tmp_path, monkeypatch):
    from vip_fvs.personal_library_indexing import (
        _references,
        execute_video_index_job,
        finish_video_index_job,
    )

    _, inventory_root, inventory, identity, revision_paths, units = (
        _build_two_window_indexing_fixture(tmp_path, "7")
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(inventory.library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="attempt-1")

    embed_batches: list[int] = []

    class _CountingClientAndOwner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            embed_batches.append(len(videos))
            return [[0.6, 0.8] for _ in videos]

    # Inject crash after window 0 is committed to VideoStore, right before job_store.checkpoint.
    real_checkpoint = jobs.checkpoint

    class _CrashBeforeCheckpoint(RuntimeError):
        pass

    def _crash_on_first_checkpoint(*args, **kwargs):
        raise _CrashBeforeCheckpoint("simulated crash before checkpoint")

    monkeypatch.setattr(jobs, "checkpoint", _crash_on_first_checkpoint)
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(_CrashBeforeCheckpoint):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=_CountingClientAndOwner(),
                    video_store=store,
                    units=units,
                    client=_CountingClientAndOwner(),
                    batch_size=1,
                )
            committed_rows = store.require_writer().execute(
                "SELECT window_fingerprint FROM video_windows ORDER BY vector_row_id"
            ).fetchall()
            assert [r[0] for r in committed_rows] == [units[0].fingerprint]
        assert jobs.get(job.job_id).completed_units == 0
        assert embed_batches == [1]

        # Reconcile interrupted attempt-1 via ExecutionObservation(running=False) -> FAILED,
        # then resume on a fresh retry job (attempt-2) against the same VideoStore.
        monkeypatch.setattr(jobs, "checkpoint", real_checkpoint)
        jobs.transition(job.job_id, "INTERRUPTED_UNCERTAIN")

        class _StoppedOwner:
            def inspect(self, jid, eid):
                return ExecutionObservation(
                    True, jid, eid, running=False, controller_lifetime="ctl-1"
                )

        jobs.reconcile_interrupted(
            job.job_id,
            _StoppedOwner(),
            library_id=inventory.library_id,
            execution_id="attempt-1",
            controller_lifetime="ctl-1",
            lock_free_confirmed=True,
        )
        assert jobs.get(job.job_id).state == "FAILED"

        retry_job = jobs.create_job(inventory.library_id, unit_ids=tuple(u.fingerprint for u in units))
        jobs.transition(retry_job.job_id, "RUNNING", execution_id="attempt-2")

        checkpoint_calls: list[tuple[str, str | None]] = []

        def _recording_checkpoint(jid, unit_id, *, artifact_ref=None):
            checkpoint_calls.append((unit_id, artifact_ref))
            return real_checkpoint(jid, unit_id, artifact_ref=artifact_ref)

        monkeypatch.setattr(jobs, "checkpoint", _recording_checkpoint)
        embed_batches.clear()
        with open_video_revision(revision_paths, identity, create=False) as store:
            resumed = execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=retry_job.job_id,
                execution_owner=_CountingClientAndOwner(),
                video_store=store,
                units=units,
                client=_CountingClientAndOwner(),
                batch_size=1,
            )
            assert resumed.completed_units == 2

        # Window 0 was NOT re-embedded; only window 1 was embedded, and each got 1 checkpoint.
        assert embed_batches == [1]
        expected_refs = _references(identity)
        assert checkpoint_calls == [
            (units[0].fingerprint, expected_refs[units[0].fingerprint]),
            (units[1].fingerprint, expected_refs[units[1].fingerprint]),
        ]
        assert jobs.checkpoint_refs(retry_job.job_id) == expected_refs

        finished = finish_video_index_job(
            revision_paths,
            identity,
            inventory_root,
            inventory,
            jobs,
            retry_job.job_id,
            _CountingClientAndOwner(),
        )
        assert finished.state == "COMPLETE"
        assert revision_paths.seal_receipt.is_file()
    finally:
        jobs.close()


def test_f21_checkpoint_without_committed_window_refused(tmp_path):
    from vip_fvs.personal_library_indexing import IndexingError, execute_video_index_job

    _, inventory_root, inventory, identity, revision_paths, units = (
        _build_two_window_indexing_fixture(tmp_path, "8")
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(inventory.library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-orphan-ckpt")
    jobs.checkpoint(
        job.job_id,
        units[0].fingerprint,
        artifact_ref=f"{identity.immutable_manifest_sha256}:0:{units[0].fingerprint}",
    )

    class _Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            raise AssertionError("must not embed when checkpoint lacks committed window")

    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(IndexingError, match="JOB_CHECKPOINT_WITHOUT_COMMITTED_WINDOW"):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=_Owner(),
                    video_store=store,
                    units=units,
                    client=_Owner(),
                    batch_size=1,
                )
    finally:
        jobs.close()


@pytest.mark.parametrize("source_fault", ["changed", "missing"])
def test_f21_video_before_checkpoint_resume_refuses_changed_or_missing_source(
    tmp_path, monkeypatch, source_fault
):
    from vip_fvs.personal_library_indexing import execute_video_index_job
    from vip_fvs.personal_library_inventory import InventoryError

    source_path, inventory_root, inventory, identity, revision_paths, units = (
        _build_two_window_indexing_fixture(tmp_path, "9")
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(inventory.library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="attempt-1")

    class _Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    real_checkpoint = jobs.checkpoint

    class _CrashBeforeCheckpoint(RuntimeError):
        pass

    monkeypatch.setattr(
        jobs,
        "checkpoint",
        lambda *args, **kwargs: (_ for _ in ()).throw(_CrashBeforeCheckpoint("crash")),
    )
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(_CrashBeforeCheckpoint):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=_Owner(),
                    video_store=store,
                    units=units,
                    client=_Owner(),
                    batch_size=1,
                )

        monkeypatch.setattr(jobs, "checkpoint", real_checkpoint)
        jobs.transition(job.job_id, "INTERRUPTED_UNCERTAIN")

        class _StoppedOwner:
            def inspect(self, jid, eid):
                return ExecutionObservation(
                    True, jid, eid, running=False, controller_lifetime="ctl-2"
                )

        jobs.reconcile_interrupted(
            job.job_id,
            _StoppedOwner(),
            library_id=inventory.library_id,
            execution_id="attempt-1",
            controller_lifetime="ctl-2",
            lock_free_confirmed=True,
        )
        retry_job = jobs.create_job(inventory.library_id, unit_ids=tuple(u.fingerprint for u in units))
        jobs.transition(retry_job.job_id, "RUNNING", execution_id="attempt-2")

        if source_fault == "changed":
            source_path.write_bytes(b"source modified while job was interrupted")
        else:
            source_path.unlink()

        with open_video_revision(revision_paths, identity, create=False) as store:
            with pytest.raises(InventoryError, match="SOURCE_REVISION_CHANGED"):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=retry_job.job_id,
                    execution_owner=_Owner(),
                    video_store=store,
                    units=units,
                    client=_Owner(),
                    batch_size=1,
                )
        assert jobs.get(retry_job.job_id).completed_units == 0
        assert jobs.get(retry_job.job_id).state != "COMPLETE"
        assert not revision_paths.finalization_intent.exists()
        assert not revision_paths.seal_receipt.exists()
    finally:
        jobs.close()
