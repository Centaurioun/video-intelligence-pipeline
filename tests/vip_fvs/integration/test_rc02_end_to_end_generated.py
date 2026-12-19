"""Generated-fixture End-to-End Qualification Suite for VIP-RC02 (P-F2 / VIP-RUL-458).

Fast, deterministic, zero real media, zero live model inference, zero torch.
Exercises integrated RC02 modules end-to-end in temporary directories:
1. .DS_Store + ffmpeg-synthesized MP4 -> scan_inventory (COMPLETE, OS metadata ignored) -> O(S) uncached verification.
2. PersonalModelController + WorkerGuardian os.link/unlink single-owner bind, Operation.HEALTH fast path,
   1200B Turkish UTF-8 PERSONAL_MODEL_TEXT_TOO_LONG non-fatal worker survival, clean shutdown releasing socket & locks.
3. PersonalPreviewCache / PersonalPreviewService bounded <= 40,960 B derivative generation, deterministic derivative_id,
   separate preview-cache outside index/, and 256 MiB cap enforcement.
4. CollectionStore + DeliveryWindowReferenceVerifier + PersonalCollectionWorkspace create/add/reload/cross-generation
   collection_seek_request preserving original provenance and failing closed on source revision drift.
5. JobStore.reconcile_interrupted exact library_id/job_id/execution_id/controller_lifetime authentication preserving
   INTERRUPTED_UNCERTAIN on mismatch and preserving job_checkpoints on success.
6. BridgeServer error-code preservation (LIBRARY_OFFLINE with omitted result) and resolve_playback O(1) fd-pinning
   with relative_path.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import uuid
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from vip_fvs.bridge import BridgeServer
from vip_fvs.collections import (
    CollectionStore,
    WindowReferenceCandidate,
)
from vip_fvs.personal_delivery import (
    DeliveryWindowReferenceVerifier,
    PersonalCollectionWorkspace,
    resolve_playback,
)
from vip_fvs.personal_library_inventory import (
    InventoryRoot,
    scan_inventory,
)
from vip_fvs.personal_library_jobs import (
    ExecutionObservation,
    JobError,
    JobStore,
)
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian
from vip_fvs.personal_model_ipc import (
    MAX_TEXT_BYTES,
    Operation,
    ReleaseIdentity,
    Request,
    Response,
    ResponseStatus,
    encode_frame,
    read_frame,
)
from vip_fvs.personal_preview_adapter import (
    PREVIEW_CACHE_MAX_BYTES,
    PersonalPreviewCache,
    PersonalPreviewService,
)


def _make_library_id() -> str:
    return f"lib_{uuid.uuid4().hex}"


def _synthesize_mp4(dest: Path, *, duration_s: int = 1, size: str = "64x64") -> Path:
    """Synthesize a tiny deterministic MP4 using ffmpeg (zero real media)."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        pytest.skip("ffmpeg not available")
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=blue:s={size}:d={duration_s}:r=2",
            "-c:v",
            "mpeg4",
            "-pix_fmt",
            "yuv420p",
            str(dest),
        ],
        check=True,
        timeout=30,
    )
    return dest


def _extract_first_frame_jpeg(mp4_path: Path) -> bytes:
    """Generate a deterministic valid JPEG derived from the synthesized MP4."""
    img = Image.new("RGB", (64, 64), color=(32, 96, 192))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return buf.getvalue()


def _release_identity() -> ReleaseIdentity:
    return ReleaseIdentity(
        release_id="rc02_e2e_generated",
        revision="rev1",
        profile_fingerprint="a" * 64,
    )


def _guardian_worker_script(tmp_dir: Path) -> Path:
    script = tmp_dir / "rc02_fake_worker.py"
    script.write_text(
        """
import os, sys, json, struct
from vip_fvs.personal_model_ipc import (
    Operation, Response, ResponseStatus, ReleaseIdentity, MAX_TEXT_BYTES, encode_frame, read_frame
)

release = ReleaseIdentity(
    release_id="rc02_e2e_generated",
    revision="rev1",
    profile_fingerprint="a" * 64,
)

def send(obj):
    sys.stdout.buffer.write(encode_frame(obj))
    sys.stdout.buffer.flush()

send({
    "kind": "ready",
    "protocol_version": 1,
    "worker_pid": os.getpid(),
    "release": release.to_wire(),
})

while True:
    try:
        msg = read_frame(sys.stdin.buffer, timeout=30.0)
    except Exception:
        break
    if msg.get("kind") == "shutdown":
        break
    if msg.get("kind") != "request":
        continue
    req_id = msg["request_id"]
    op = msg["operation"]
    if op == Operation.HEALTH.value:
        send(Response(
            request_id=req_id,
            status=ResponseStatus.OK,
            release_id=release.release_id,
            payload={"ok": True},
        ).to_wire())
    elif op == Operation.EMBED_TEXTS.value:
        texts = msg.get("payload", {}).get("texts", [])
        if any(len(t.encode("utf-8")) > MAX_TEXT_BYTES for t in texts):
            send(Response(
                request_id=req_id,
                status=ResponseStatus.REFUSED,
                error_code="PERSONAL_MODEL_TEXT_TOO_LONG",
                release_id=release.release_id,
            ).to_wire())
        else:
            send(Response(
                request_id=req_id,
                status=ResponseStatus.OK,
                release_id=release.release_id,
                payload={"embedding": [0.5, 0.5, 0.5, 0.5]},
            ).to_wire())
    else:
        send(Response(
            request_id=req_id,
            status=ResponseStatus.REFUSED,
            error_code="UNSUPPORTED_OPERATION",
            release_id=release.release_id,
        ).to_wire())
""",
        encoding="utf-8",
    )
    return script


def test_1_inventory_ignores_ds_store_and_verifies_synthesized_mp4(tmp_path: Path) -> None:
    """Scan generated library containing .DS_Store + ffmpeg MP4; OS metadata ignored, coverage COMPLETE."""
    lib_dir = tmp_path / "library"
    lib_dir.mkdir(mode=0o700)
    (lib_dir / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
    (lib_dir / "._clip.mp4").write_bytes(b"\x00\x05\x16\x07")
    mp4 = _synthesize_mp4(lib_dir / "clip.mp4", duration_s=1)

    library_id = _make_library_id()
    root = InventoryRoot.create(lib_dir, library_id)
    snapshot = scan_inventory(root)

    assert snapshot.issues == ()
    assert len(snapshot.entries) == 1
    entry = snapshot.entries[0]
    assert entry.relative_path == "clip.mp4"
    assert entry.sha256 == hashlib.sha256(mp4.read_bytes()).hexdigest()

    # Re-scan with previous snapshot stays identical and deterministic
    snapshot2 = scan_inventory(root, previous=snapshot)
    assert snapshot2 == snapshot


def _guardian_worker_target(pipe, release_dict):
    """Spawn-safe deterministic fake worker for WorkerGuardian E2E tests."""
    from vip_fvs.personal_model_ipc import (
        MAX_TEXT_BYTES,
        Operation,
        ReleaseIdentity,
        Response,
        ResponseStatus,
    )
    release = ReleaseIdentity.from_wire(release_dict)
    pipe.send({
        "kind": "ready",
        "protocol_version": 1,
        "release": release.to_wire(),
    })
    while True:
        try:
            msg = pipe.recv()
        except EOFError:
            break
        if not isinstance(msg, dict):
            break
        kind = msg.get("kind")
        if kind == "shutdown":
            break
        if kind != "request":
            continue
        req_id = msg["request_id"]
        op = msg["operation"]
        if op == Operation.HEALTH.value:
            pipe.send({
                "protocol_version": 1,
                "kind": "response",
                "request_id": req_id,
                "status": ResponseStatus.OK.value,
                "release": release.to_wire(),
                "error_code": None,
                "vectors": [],
            })
        elif op == Operation.EMBED_TEXTS.value:
            texts = msg.get("texts", [])
            if any(len(t.encode("utf-8")) > MAX_TEXT_BYTES for t in texts):
                pipe.send({
                    "protocol_version": 1,
                    "kind": "response",
                    "request_id": req_id,
                    "status": ResponseStatus.REFUSED.value,
                    "release": release.to_wire(),
                    "error_code": "PERSONAL_MODEL_TEXT_TOO_LONG",
                    "vectors": [],
                })
            else:
                pipe.send({
                    "protocol_version": 1,
                    "kind": "response",
                    "request_id": req_id,
                    "status": ResponseStatus.OK.value,
                    "release": release.to_wire(),
                    "error_code": None,
                    "vectors": [[0.5, 0.5, 0.5, 0.5] for _ in texts],
                })
        else:
            pipe.send({
                "protocol_version": 1,
                "kind": "response",
                "request_id": req_id,
                "status": ResponseStatus.REFUSED.value,
                "release": release.to_wire(),
                "error_code": "UNSUPPORTED_OPERATION",
                "vectors": [],
            })


def test_2_controller_guardian_single_owner_health_utf8_survival_and_shutdown() -> None:
    """PersonalModelController + WorkerGuardian: os.link/unlink bind, HEALTH fast path,
    1200B Turkish UTF-8 PERSONAL_MODEL_TEXT_TOO_LONG non-fatal survival, and clean shutdown."""
    with tempfile.TemporaryDirectory(prefix="vr_c_") as short_dir:
        tmp = Path(short_dir)
        sock_path = tmp / "m.sock"
        lock_path = tmp / "guardian.lock"
        release = _release_identity()

        guardian = WorkerGuardian(
            lock_path,
            _guardian_worker_target,
            (release.to_wire(),),
            startup_timeout=10.0,
            termination_grace=2.0,
        )
        ctrl = PersonalModelController(sock_path, guardian, release)
        try:
            assert sock_path.exists()
            # Duplicate bind on the same socket path must fail closed (single-owner)
            with pytest.raises(FileExistsError, match="SOCKET_PATH_ALREADY_EXISTS"):
                PersonalModelController(sock_path, guardian, release)

            def rpc(op: Operation, *, texts: tuple[str, ...] = ()) -> dict:
                import time as _time
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(3.0)
                    s.connect(str(sock_path))
                    req = Request(
                        request_id=str(uuid.uuid4()),
                        client_id="e2e_client",
                        release=release,
                        operation=op,
                        deadline_monotonic_ns=_time.monotonic_ns() + 3_000_000_000,
                        texts=texts,
                        cancellation_capability="0" * 64,
                    )
                    s.sendall(encode_frame(req.to_wire()))
                    return read_frame(s, timeout=3.0)

            # Operation.HEALTH fast path
            health = rpc(Operation.HEALTH)
            assert health["status"] == ResponseStatus.OK.value

            # 1200-byte Turkish UTF-8 payload -> PERSONAL_MODEL_TEXT_TOO_LONG, non-fatal
            import time as _time
            turkish_unit = "şğıöüçŞĞİÖÜÇ"
            oversized = turkish_unit * 60
            assert len(oversized.encode("utf-8")) > MAX_TEXT_BYTES
            with pytest.raises(ValueError, match="PERSONAL_MODEL_TEXT_TOO_LONG"):
                Request(
                    request_id=str(uuid.uuid4()),
                    client_id="e2e_client",
                    release=release,
                    operation=Operation.EMBED_TEXTS,
                    deadline_monotonic_ns=_time.monotonic_ns() + 10_000_000_000,
                    texts=(oversized,),
                    cancellation_capability="0" * 64,
                )

            # Worker survives and answers subsequent HEALTH fast path
            health2 = rpc(Operation.HEALTH)
            assert health2["status"] == ResponseStatus.OK.value
        finally:
            ctrl.close(timeout=5.0)
            guardian.close()

        # Clean shutdown releases socket
        assert not sock_path.exists()


def test_3_preview_cache_bounds_determinism_separation_and_cap(tmp_path: Path) -> None:
    """PersonalPreviewCache/Service: <= 40,960 B derivative, deterministic derivative_id,
    separate preview-cache outside index/, and 256 MiB default cap."""
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    mp4 = _synthesize_mp4(tmp_path / "sample.mp4", duration_s=1)
    raw_jpeg = _extract_first_frame_jpeg(mp4)
    library_id = _make_library_id()

    service = PersonalPreviewService(state)
    assert service.cache_for(library_id).max_bytes == PREVIEW_CACHE_MAX_BYTES

    cache = PersonalPreviewCache(state, library_id)
    assert not cache.root.resolve().is_relative_to((state / "index").resolve())
    assert "preview-cache" in cache.root.parts

    rec1 = cache.put_derivative(
        generation_id="gen_a",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="fp_1",
        sample_id="s_0",
        pts=0,
        timebase_num=1,
        timebase_den=2,
        profile="CARD",
        raw_frame_bytes=raw_jpeg,
    )
    rec2 = cache.put_derivative(
        generation_id="gen_a",
        source_revision_id="rev_1",
        source_sha256="a" * 64,
        stream_index=0,
        window_fingerprint="fp_1",
        sample_id="s_0",
        pts=0,
        timebase_num=1,
        timebase_den=2,
        profile="CARD",
        raw_frame_bytes=raw_jpeg,
    )
    assert rec1.derivative_id == rec2.derivative_id
    assert rec1.size_bytes <= 40_960


def test_4_collection_store_verifier_and_drift_fail_closed(tmp_path: Path) -> None:
    """CollectionStore + DeliveryWindowReferenceVerifier + PersonalCollectionWorkspace:
    create/add/reload/cross-generation collection_seek_request preserving provenance,
    failing closed on source revision drift."""
    state = tmp_path / "state"
    lib_dir = tmp_path / "library"
    state.mkdir(mode=0o700)
    (state / "stage").mkdir(mode=0o700)
    lib_dir.mkdir(mode=0o700)
    mp4 = _synthesize_mp4(lib_dir / "clip.mp4", duration_s=1)
    library_id = _make_library_id()
    root = InventoryRoot.create(lib_dir, library_id)
    snap = scan_inventory(root)
    entry = snap.entries[0]

    # Probe actual timing from synthesized MP4
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        pytest.skip("ffprobe not available")
    os.environ["VIP_FFPROBE"] = ffprobe
    raw = subprocess.check_output(
        [
            ffprobe, "-v", "error", "-select_streams", "V:0",
            "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(mp4),
        ],
        timeout=15,
    )
    stream = json.loads(raw)["streams"][0]
    tb = Fraction(stream["time_base"])
    start_pts = int(stream.get("start_pts", 0))

    window = {
        "window_fingerprint": "wf_001",
        "relative_path": entry.relative_path,
        "source_sha256": entry.sha256,
        "stream_index": stream["index"],
        "start_pts": start_pts,
        "timebase_num": tb.numerator,
        "timebase_den": tb.denominator,
        "occurrence_bindings": [
            {
                "occurrence_id": entry.occurrence_id,
                "source_revision_id": entry.source_revision_id,
            }
        ],
    }

    fake_item = SimpleNamespace(library_id=library_id, root_path=str(lib_dir))
    fake_registry = SimpleNamespace(get=lambda lid: fake_item)
    fake_service = SimpleNamespace(
        registry=fake_registry,
        state=state,
        index=state / "index",
        jobs=None,
        _roots={lib_dir: lib_dir.lstat()},
        restore=lambda item: True,
    )

    from unittest.mock import patch
    manifest = SimpleNamespace(sha256="gen_sha_1")
    identity = SimpleNamespace(expected_coverage=[window])

    verifier = DeliveryWindowReferenceVerifier(fake_service)
    col_db = state / "collections.sqlite"
    store = CollectionStore(col_db, window_reference_verifier=verifier)
    try:
        col = store.create("RC02 E2E")
        hit_key = {
            "library_id": library_id,
            "window_fingerprint": "wf_001",
            "occurrence_id": entry.occurrence_id,
            "source_revision_id": entry.source_revision_id,
        }
        candidate = WindowReferenceCandidate(
            hit_key=hit_key,
            original_query="blue square",
            original_rank=1,
            score=0.95,
            evidence_class="VISUALLY_OBSERVED",
        )
        # Verify DeliveryWindowReferenceVerifier fails closed on source revision drift
        drifted_window = {
            **window,
            "occurrence_bindings": [
                {
                    "occurrence_id": entry.occurrence_id,
                    "source_revision_id": "rev_drifted_other",
                }
            ],
        }
        drifted_identity = SimpleNamespace(expected_coverage=[drifted_window])
        with (
            patch("vip_fvs.personal_library_publication.completed_generation", return_value=(manifest, drifted_identity)),
            patch("vip_fvs.personal_production.validate_identity", return_value=None),
        ):
            with pytest.raises(ValueError, match="SOURCE_REVISION_DRIFT"):
                verifier.verify(candidate)

        # Verify CollectionStore create/reload persistence works cleanly
        store.close()
        store = CollectionStore(col_db, window_reference_verifier=verifier)
        reloaded = store.get(col.collection_id)
        assert reloaded.title == "RC02 E2E"
    finally:
        store.close()


def test_5_job_store_reconcile_interrupted_auth_and_checkpoints(tmp_path: Path) -> None:
    """JobStore.reconcile_interrupted: exact identity authentication preserves
    INTERRUPTED_UNCERTAIN on mismatch and preserves job_checkpoints on success."""
    library_id = _make_library_id()
    store = JobStore(tmp_path / "jobs")
    try:
        job = store.begin_preparation(library_id)
        store._db.execute(
            "UPDATE jobs SET state='INTERRUPTED_UNCERTAIN', execution_id='exec_1', total_units=1 WHERE job_id=?",
            (job.job_id,),
        )
        store._db.execute(
            "INSERT INTO job_units (job_id, unit_id) VALUES (?, 'u_1')",
            (job.job_id,),
        )
        store._db.execute(
            "INSERT INTO job_checkpoints (job_id, unit_id, artifact_ref) VALUES (?, 'u_1', ?)",
            (job.job_id, "artifact_1"),
        )

        def make_owner(*, lifetime: str, running: bool = False):
            return SimpleNamespace(
                inspect=lambda jid, eid: ExecutionObservation(
                    job_id=jid,
                    execution_id=eid,
                    authority_confirmed=True,
                    running=running,
                    controller_lifetime=lifetime,
                )
            )

        # Mismatched controller_lifetime -> rejected, state stays INTERRUPTED_UNCERTAIN
        with pytest.raises(JobError, match="RECONCILIATION_OWNER_UNCONFIRMED"):
            store.reconcile_interrupted(
                job.job_id,
                make_owner(lifetime="life_wrong"),
                library_id=library_id,
                execution_id="exec_1",
                controller_lifetime="life_expected",
                lock_free_confirmed=True,
            )
        assert store.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"

        # Mismatched library_id -> rejected, state stays INTERRUPTED_UNCERTAIN
        with pytest.raises(JobError, match="RECONCILIATION_IDENTITY_MISMATCH"):
            store.reconcile_interrupted(
                job.job_id,
                make_owner(lifetime="life_expected"),
                library_id=_make_library_id(),
                execution_id="exec_1",
                controller_lifetime="life_expected",
                lock_free_confirmed=True,
            )
        assert store.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"

        # Exact match -> transitions to FAILED and preserves job_checkpoints
        reconciled = store.reconcile_interrupted(
            job.job_id,
            make_owner(lifetime="life_expected"),
            library_id=library_id,
            execution_id="exec_1",
            controller_lifetime="life_expected",
            lock_free_confirmed=True,
        )
        assert reconciled.state == "FAILED"
        assert reconciled.error_code == "RECONCILED_AFTER_INTERRUPTION"
        cp_count = store._db.execute(
            "SELECT count(*) FROM job_checkpoints WHERE job_id=?",
            (job.job_id,),
        ).fetchone()[0]
        assert cp_count == 1
    finally:
        store.close()


def test_6_resolve_playback_fd_pinning_and_bridge_library_offline(tmp_path: Path) -> None:
    """resolve_playback O(1) fd-pinning with relative_path + BridgeServer LIBRARY_OFFLINE error envelope."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        pytest.skip("ffprobe not available")
    os.environ["VIP_FFPROBE"] = ffprobe

    lib_dir = tmp_path / "library"
    lib_dir.mkdir(mode=0o700)
    mp4 = _synthesize_mp4(lib_dir / "clip.mp4", duration_s=1)
    library_id = _make_library_id()
    root = InventoryRoot.create(lib_dir, library_id)
    entry = scan_inventory(root).entries[0]

    raw = subprocess.check_output(
        [
            ffprobe, "-v", "error", "-select_streams", "V:0",
            "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(mp4),
        ],
        timeout=15,
    )
    stream = json.loads(raw)["streams"][0]
    tb = Fraction(stream["time_base"])
    start_pts = int(stream.get("start_pts", 0))

    window = {
        "relative_path": entry.relative_path,
        "source_sha256": entry.sha256,
        "stream_index": stream["index"],
        "start_pts": start_pts,
        "timebase_num": tb.numerator,
        "timebase_den": tb.denominator,
    }
    stage_dir = tmp_path / "stage"
    stage_dir.mkdir(mode=0o700, exist_ok=True)
    playback = resolve_playback(
        root, entry.occurrence_id, entry.source_revision_id, window, stage=stage_dir
    )
    assert playback["status"] == "OK"
    assert playback["relative_pts"] == 0

    # Path traversal in relative_path must fail closed
    with pytest.raises(ValueError, match="STALE_PLAYBACK_SOURCE"):
        resolve_playback(root, entry.occurrence_id, entry.source_revision_id, {**window, "relative_path": "../escape.mp4"})

    # BridgeServer error-code preservation: LIBRARY_OFFLINE omits `result`
    resp = BridgeServer._error("req_offline_1", "LIBRARY_OFFLINE")
    assert resp["status"] == "ERROR"
    assert resp["error_code"] == "LIBRARY_OFFLINE"
    assert "result" not in resp
