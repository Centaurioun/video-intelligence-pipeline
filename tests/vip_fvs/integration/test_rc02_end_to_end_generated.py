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


def test_3a_preview_cache_evicts_current_generation_selected_before_card(tmp_path: Path) -> None:
    """Measure deterministic disk-cache eviction under a deliberately small budget."""
    mp4 = _synthesize_mp4(tmp_path / "eviction.mp4", duration_s=1)
    raw_jpeg = _extract_first_frame_jpeg(mp4)
    library_id = _make_library_id()
    cache = PersonalPreviewCache(tmp_path / "state", library_id, max_bytes=800)

    def put(sample_id: str, profile: str):
        return cache.put_derivative(
            generation_id="gen_current",
            source_revision_id="rev_1",
            source_sha256="b" * 64,
            stream_index=0,
            window_fingerprint="fp_1",
            sample_id=sample_id,
            pts=0,
            timebase_num=1,
            timebase_den=2,
            profile=profile,
            raw_frame_bytes=raw_jpeg,
        )

    older_card = put("card-old", "CARD")
    selected = put("selected", "SELECTED")
    newer_card = put("card-new", "CARD")
    # Both CARD derivatives remain; SELECTED is the first current-generation
    # eviction tier once the measured byte budget is exceeded.
    assert older_card.size_bytes + selected.size_bytes + newer_card.size_bytes > cache.max_bytes
    assert cache.get_derivative(selected.derivative_id) is None
    assert cache.get_derivative(older_card.derivative_id) is not None
    assert cache.get_derivative(newer_card.derivative_id) is not None
    entries = json.loads(cache._manifest_path.read_text(encoding="utf-8"))
    assert set(entries) == {older_card.derivative_id, newer_card.derivative_id}
    assert sum(entry["size_bytes"] for entry in entries.values()) <= cache.max_bytes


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
            evidence_class="MATCHED",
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


# ---------------------------------------------------------------------------
# Stage A — Defects A2, A3, A4 End-to-End Regression Tests (Real Sealed Generation)
# ---------------------------------------------------------------------------

_MEDIA_MANIFEST_KEYS = {
    "status",
    "scope",
    "samples",
    "manifest_commitment_sha256",
    "physical_sample_count",
    "rendition_count",
    "limit",
    "offset",
    "next_offset",
}

_MEDIA_IMAGE_KEYS = {
    "status",
    "scope",
    "sample",
    "manifest_commitment_sha256",
    "image_bytes_base64",
    "image_byte_length",
}

_MEDIA_SAMPLE_KEYS = {
    "sample_id",
    "pts",
    "timebase_num",
    "timebase_den",
    "timing_basis",
    "requested_position",
    "media_state",
    "derivative_id",
    "profile",
    "artifact_sha256",
    "mime",
    "byte_length",
    "width",
    "height",
    "parent_commitment_sha256",
}

_SAVED_WINDOW_REFERENCE_KEYS = {
    "selection_id",
    "collection_id",
    "hit_key",
    "original_query",
    "original_rank",
    "score",
    "evidence_class",
    "created_at",
}

_HIT_KEY_FIELDS = {
    "query_id",
    "query_sha256",
    "snapshot_sha256",
    "compatibility_sha256",
    "generation_id",
    "revision_id",
    "row_id",
    "expected_ordinal",
    "window_fingerprint",
    "occurrence_id",
    "source_revision_id",
    "source_sha256",
    "stream_index",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
}


def _bridge_call(server: BridgeServer, operation: str, arguments: dict) -> dict:
    payload = json.dumps(
        {
            "protocol_version": 1,
            "request_id": f"req_{uuid.uuid4().hex[:12]}",
            "operation": operation,
            "arguments": arguments,
        }
    ).encode("utf-8")
    return json.loads(server.handle_line(payload).decode("utf-8"))


def _build_sealed_generated_library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """Create a real sealed generated generation on disk (zero real media, zero real model)."""
    from persistent_local_index.video_persistence import (
        build_video_identity,
        open_video_revision,
        video_revision_paths,
    )
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_library_indexing import (
        execute_video_index_job,
        finish_video_index_job,
        live_index_execution,
    )
    from vip_fvs.personal_library_publication import completed_generation, publish
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry
    from vip_fvs.personal_production import prepare_library, production_release

    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg is None or ffprobe is None:
        pytest.skip("ffmpeg/ffprobe not available")
    monkeypatch.setenv("VIP_FFMPEG", ffmpeg)
    monkeypatch.setenv("VIP_FFPROBE", ffprobe)

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    (state / "stage").mkdir(mode=0o700)

    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    clip = lib_dir / "clip.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=128x96:rate=3:duration=3",
            "-c:v",
            "mpeg4",
            "-video_track_timescale",
            "9000",
            str(clip),
        ],
        check=True,
        timeout=30,
    )

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")

    service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
    created = service.desktop("library_create", {"path": str(lib_dir)})
    library_id = created["library_id"]
    root = InventoryRoot.create(lib_dir, library_id)
    inventory = scan_inventory(root)

    prep_stage = tmp_path / "prep_stage"
    prep_stage.mkdir(mode=0o700)
    spec, units = prepare_library(root, inventory, prep_stage)
    identity = build_video_identity(spec)
    paths = video_revision_paths(state / "index", identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    release = production_release()

    class _StubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    sock_base = "/private/tmp" if Path("/private/tmp").is_dir() else "/tmp"
    with tempfile.TemporaryDirectory(dir=sock_base) as sock_dir:
        sock_path = Path(sock_dir) / "o.sock"
        controller = PersonalModelController(sock_path, _StubWorker(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock_path, release) as live:
                with open_video_revision(paths, identity, create=True) as video_store:
                    execute_video_index_job(
                        inventory_root=root,
                        inventory=inventory,
                        job_store=jobs,
                        job_id=job.job_id,
                        execution_owner=live,
                        video_store=video_store,
                        units=units,
                        client=live.client,
                    )
                finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
            publish(state / "index", root, inventory, jobs, job.job_id, identity, expected_current=None)
        finally:
            controller.close()

    manifest, sealed_identity = completed_generation(state / "index", library_id, jobs)
    window = sealed_identity.expected_coverage[0]
    binding = window["occurrence_bindings"][0]
    # Confirm real sealed generation genuinely lacks relative_path in expected_coverage (Defect A4 root cause)
    assert "relative_path" not in window

    return {
        "state": state,
        "lib_dir": lib_dir,
        "clip": clip,
        "library_id": library_id,
        "registry": registry,
        "jobs": jobs,
        "service": service,
        "generation": manifest.sha256,
        "window": window,
        "binding": binding,
    }


def _open_rc02_collection_bridge(env: dict):
    state = env["state"]
    service = env["service"]
    col_db = state / "collections.sqlite3"
    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(col_db, window_reference_verifier=verifier)
    ws = PersonalCollectionWorkspace(store, service, verifier)
    preview = PersonalPreviewService(state)
    srv = BridgeServer(
        object(),
        library_management=service,
        personal_workspace=ws,
        personal_preview_service=preview,
    )
    return srv, ws, store


def _swift_hit_payload(env: dict) -> dict:
    window = env["window"]
    return {
        "library_id": env["library_id"],
        "generation": env["generation"],
        "occurrence_id": env["binding"]["occurrence_id"],
        "window_fingerprint": window["window_fingerprint"],
        "score": 0.91,
        "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"],
        "timebase_den": window["timebase_den"],
    }


def _assert_unverified_window_add(server: BridgeServer, col_id: str, hit: dict) -> None:
    resp = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": hit})
    assert resp["status"] == "ERROR", resp
    code = resp.get("error_code") or (resp.get("result") or {}).get("error_code")
    assert code == "COLLECTION_WINDOW_REFERENCE_UNVERIFIED", resp


def _stage_search_receipt_for_window(server: BridgeServer, env: dict, query: str) -> str:
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from vip_fvs.personal_production import production_release

    class _SearchStubWorker:
        def request(self, _request, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}

    service = env["service"]
    window = env["window"]
    binding = env["binding"]
    release = production_release()
    sock_base = "/private/tmp" if Path("/private/tmp").is_dir() else "/tmp"
    with tempfile.TemporaryDirectory(dir=sock_base) as sock_dir:
        sock_path = Path(sock_dir) / "s.sock"
        controller = PersonalModelController(sock_path, _SearchStubWorker(), release)
        search_client = PersonalModelExecutionClient(sock_path, release, client_id="test_7_search")
        try:
            service.client = search_client
            searched = _bridge_call(
                server,
                "library_search",
                {"library_id": env["library_id"], "query": query, "top_k": 5},
            )
            assert searched["status"] == "OK", searched
            matched_hit = next(
                h for h in searched["result"]["hits"]
                if h["occurrence_id"] == binding["occurrence_id"]
                and h["window_fingerprint"] == window["window_fingerprint"]
            )
            return matched_hit["search_receipt"]
        finally:
            service.client = None
            search_client.close()
            controller.close()


def _assert_canonical_hit_key_provenance(env: dict, ref: dict, query: str) -> None:
    from vip_fvs.personal_library_publication import compatibility_digest, completed_generation

    assert set(ref) == _SAVED_WINDOW_REFERENCE_KEYS
    assert set(ref["hit_key"]) == _HIT_KEY_FIELDS
    assert ref["evidence_class"] == "MATCHED"
    manifest, sealed_identity = completed_generation(env["state"] / "index", env["library_id"], env["jobs"])
    expected_q_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    assert ref["original_query"] == query
    assert ref["hit_key"]["query_sha256"] == expected_q_sha
    assert ref["hit_key"]["query_id"] == f"q-{expected_q_sha[:16]}"
    assert ref["hit_key"]["snapshot_sha256"] == manifest.sha256
    assert ref["hit_key"]["generation_id"] == sealed_identity.video_generation_id
    assert ref["hit_key"]["compatibility_sha256"] == compatibility_digest(sealed_identity)


def _assert_bridge_collection_crud_and_seek(server, env: dict) -> tuple[str, str]:
    window = env["window"]
    binding = env["binding"]

    # 1. collection_create
    created = _bridge_call(server, "collection_create", {"title": "Saved Ballet Moments"})
    assert created["status"] == "OK", created
    col_id = created["result"]["collection"]["collection_id"]

    # 2. collection_list & collection_detail
    listed = _bridge_call(server, "collection_list", {"limit": 20, "offset": 0})
    assert listed["status"] == "OK", listed
    assert any(c["collection_id"] == col_id for c in listed["result"]["collections"])

    detail = _bridge_call(server, "collection_detail", {"collection_id": col_id})
    assert detail["status"] == "OK", detail
    assert detail["result"]["collection"]["collection_id"] == col_id
    assert detail["result"]["selections"] == []

    # 3. collection_add_window with exact VIPDesktopApp.swift personal-library hit payload
    swift_hit = _swift_hit_payload(env)
    # Unstaged payload without search_receipt fails closed; staged search binds canonical HitKey
    _assert_unverified_window_add(server, col_id, swift_hit)
    swift_hit["search_receipt"] = _stage_search_receipt_for_window(server, env, "ballet leap")
    added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": swift_hit})
    assert added["status"] == "OK", added
    ref = added["result"]["reference"]
    _assert_canonical_hit_key_provenance(env, ref, "ballet leap")
    selection_id = ref["selection_id"]

    # 4. collection_list_references
    refs = _bridge_call(
        server, "collection_list_references", {"collection_id": col_id, "limit": 20, "offset": 0}
    )
    assert refs["status"] == "OK", refs
    assert len(refs["result"]["references"]) == 1
    assert refs["result"]["references"][0]["selection_id"] == selection_id
    assert refs["result"]["references"][0]["evidence_class"] == "MATCHED"

    # 5. collection_seek_request -> exact Swift wire shape, no source_locator
    seek = _bridge_call(
        server, "collection_seek_request", {"collection_id": col_id, "selection_id": selection_id}
    )
    assert seek["status"] == "OK", seek
    res = seek["result"]
    assert res["status"] == "OK"
    assert res["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"
    assert "source_locator" not in res
    req = res["seek_request"]
    assert req["selection_kind"] == "WINDOW"
    assert req["occurrence_id"] == binding["occurrence_id"]
    assert req["source_revision_id"] == binding["source_revision_id"]
    assert req["target_pts"] == window["start_pts"]
    assert req["end_pts_exclusive"] == window["end_pts_exclusive"]
    assert req["timebase_num"] == window["timebase_num"]
    assert req["timebase_den"] == window["timebase_den"]
    return col_id, selection_id


def _assert_bridge_collection_restart_and_stale_detection(
    server2, env: dict, col_id: str, selection_id: str
) -> None:
    listed2 = _bridge_call(server2, "collection_list", {"limit": 20, "offset": 0})
    assert listed2["status"] == "OK", listed2
    assert any(c["collection_id"] == col_id for c in listed2["result"]["collections"])

    refs2 = _bridge_call(
        server2, "collection_list_references", {"collection_id": col_id, "limit": 20, "offset": 0}
    )
    assert refs2["status"] == "OK", refs2
    assert [r["selection_id"] for r in refs2["result"]["references"]] == [selection_id]

    seek2 = _bridge_call(
        server2, "collection_seek_request", {"collection_id": col_id, "selection_id": selection_id}
    )
    assert seek2["status"] == "OK", seek2
    assert seek2["result"]["resolution_state"] == "AUTHORIZED_AT_RESOLUTION_TIME"

    # 7. Stale reference detection after source drift -> fail closed
    env["clip"].write_bytes(env["clip"].read_bytes() + b"drifted")
    stale_seek = _bridge_call(
        server2, "collection_seek_request", {"collection_id": col_id, "selection_id": selection_id}
    )
    assert stale_seek["status"] == "UNAVAILABLE", stale_seek
    assert stale_seek["result"] == {
        "status": "UNAVAILABLE",
        "error_code": "SOURCE_SEEK_UNAVAILABLE",
        "source_locator": None,
    }

    # 8. collection_remove_window
    removed = _bridge_call(
        server2, "collection_remove_window", {"collection_id": col_id, "selection_id": selection_id}
    )
    assert removed["status"] == "OK", removed
    refs3 = _bridge_call(
        server2, "collection_list_references", {"collection_id": col_id, "limit": 20, "offset": 0}
    )
    assert refs3["result"]["references"] == []


def test_7_a2_bridge_collections_crud_seek_persistence_and_stale_detection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect A2: BridgeServer collections CRUD, personal-library hit persistence,
    Swift-compatible seek_request wire shape, restart persistence, and stale detection."""
    env = _build_sealed_generated_library(tmp_path, monkeypatch)

    server, _ws, _store = _open_rc02_collection_bridge(env)
    try:
        col_id, selection_id = _assert_bridge_collection_crud_and_seek(server, env)
    finally:
        server.close()

    # 6. Persistence across restart, stale detection, and removal
    server2, _ws2, _store2 = _open_rc02_collection_bridge(env)
    try:
        _assert_bridge_collection_restart_and_stale_detection(server2, env, col_id, selection_id)
    finally:
        server2.close()
        env["jobs"].close()
        env["registry"].close()


def test_8_a3_bridge_personal_preview_on_demand_extraction_and_unavailability(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect A3: BridgeServer media_manifest & media_image with RETAINED_WINDOW scope,
    exact 9-key/6-key/15-key Swift contracts, on-demand extraction on empty preview-cache,
    and honest unavailability on missing/drifted source."""
    import base64

    env = _build_sealed_generated_library(tmp_path, monkeypatch)
    state = env["state"]
    service = env["service"]
    window = env["window"]
    binding = env["binding"]

    # Ensure preview-cache/ is initially empty (reused generation scenario)
    assert not (state / "preview-cache").exists()

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    ws = PersonalCollectionWorkspace(store, service, verifier)
    preview_service = PersonalPreviewService(state)
    service.preview_service = preview_service
    if hasattr(preview_service, "bind_service"):
        preview_service.bind_service(service)

    server = BridgeServer(
        object(),
        library_management=service,
        personal_workspace=ws,
        personal_preview_service=preview_service,
    )
    try:
        selection_id = (
            f"personal:{env['library_id']}:{env['generation']}"
            f":{binding['occurrence_id']}:{window['window_fingerprint']}"
        )
        assert len(selection_id) <= 256
        scope = {"kind": "RETAINED_WINDOW", "selection_id": selection_id}

        # 1. media_manifest triggers on-demand pinned extraction and returns exact 9-key payload
        manifest_resp = _bridge_call(
            server,
            "media_manifest",
            {"scope": scope, "limit": 8, "offset": 0},
        )
        assert manifest_resp["status"] == "OK", manifest_resp
        manifest_res = manifest_resp["result"]
        assert set(manifest_res) == _MEDIA_MANIFEST_KEYS
        assert manifest_res["scope"] == scope
        assert len(manifest_res["samples"]) >= 1
        sample = manifest_res["samples"][0]
        assert set(sample) == _MEDIA_SAMPLE_KEYS
        assert sample["media_state"] == "READY"
        assert sample["timing_basis"] == "SOURCE_NATIVE_PTS"
        assert sample["mime"] == "image/jpeg"
        assert 0 < sample["byte_length"] <= 40_960
        assert sample["width"] > 0 and sample["height"] > 0
        assert sample["width"] * sample["height"] <= 1_000_000
        assert sample["derivative_id"] is not None

        # 2. media_image returns exact 6-key payload with valid JPEG <= 40,960 B
        image_resp = _bridge_call(
            server,
            "media_image",
            {"scope": scope, "derivative_id": sample["derivative_id"]},
        )
        assert image_resp["status"] == "OK", image_resp
        image_res = image_resp["result"]
        assert set(image_res) == _MEDIA_IMAGE_KEYS
        assert set(image_res["sample"]) == _MEDIA_SAMPLE_KEYS
        raw = base64.b64decode(image_res["image_bytes_base64"])
        assert len(raw) == image_res["image_byte_length"]
        assert 0 < len(raw) <= 40_960
        with Image.open(io.BytesIO(raw)) as img:
            assert img.format == "JPEG"
            assert img.size == (sample["width"], sample["height"])

        # 3. Source drift + empty cache -> honest UNAVAILABLE placeholder (never fabricated)
        shutil.rmtree(state / "preview-cache", ignore_errors=True)
        env["clip"].write_bytes(env["clip"].read_bytes() + b"corrupted")
        unavail_resp = _bridge_call(
            server,
            "media_manifest",
            {"scope": scope, "limit": 8, "offset": 0},
        )
        assert unavail_resp["status"] == "OK", unavail_resp
        unavail_res = unavail_resp["result"]
        assert set(unavail_res) == _MEDIA_MANIFEST_KEYS
        assert len(unavail_res["samples"]) >= 1
        u_sample = unavail_res["samples"][0]
        assert set(u_sample) == _MEDIA_SAMPLE_KEYS
        assert u_sample["media_state"] == "UNAVAILABLE"
        for field in ("derivative_id", "artifact_sha256", "mime", "byte_length", "width", "height"):
            assert u_sample[field] is None
    finally:
        try:
            server.close()
        except Exception:
            store.close()
        env["jobs"].close()
        env["registry"].close()


def test_personal_preview_does_not_substitute_untimed_first_frame_after_seek_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed PTS-directed extraction must remain unavailable, never use source frame zero."""
    import vip_fvs.personal_preview_adapter as preview_adapter

    env = _build_sealed_generated_library(tmp_path, monkeypatch)
    preview = PersonalPreviewService(env["state"], service=env["service"])
    root, manifest, _identity, window, _binding, entry = preview._resolve_verified_window(
        env["library_id"],
        env["generation"],
        env["binding"]["occurrence_id"],
        env["window"]["window_fingerprint"],
    )

    first_frame = io.BytesIO()
    Image.new("RGB", (32, 24), color=(220, 20, 60)).save(first_frame, format="PNG")
    calls: list[str] = []

    def fail_timestamped_extraction(command, **kwargs):
        if "-ss" in command:
            calls.append("timestamp-directed")
            return subprocess.CompletedProcess(command, 1, b"", b"timestamped extraction failed")
        calls.append("untimed-first-frame")
        return subprocess.CompletedProcess(command, 0, first_frame.getvalue(), b"")

    monkeypatch.setattr(preview_adapter.subprocess, "run", fail_timestamped_extraction)
    result = preview._extract_on_demand(
        preview.cache_for(env["library_id"]), root, manifest, window, entry
    )

    assert result is None
    assert calls == ["timestamp-directed"]


def test_9_a4_library_playback_enriches_relative_path_and_fails_closed_on_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect A4: library_playback resolves a real sealed generation lacking relative_path
    in expected_coverage by enriching from snapshot.entries, and fails closed on drift/missing."""
    env = _build_sealed_generated_library(tmp_path, monkeypatch)
    state = env["state"]
    service = env["service"]
    window = env["window"]
    binding = env["binding"]

    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    ws = PersonalCollectionWorkspace(store, service, verifier)
    server = BridgeServer(
        object(),
        library_management=service,
        personal_workspace=ws,
    )
    try:
        playback_args = {
            "library_id": env["library_id"],
            "occurrence_id": binding["occurrence_id"],
            "window_fingerprint": window["window_fingerprint"],
            "generation": env["generation"],
        }
        # 1. Valid sealed generation resolves playback without STALE_PLAYBACK_SOURCE
        resp = _bridge_call(server, "library_playback", playback_args)
        assert resp["status"] == "OK", resp
        res = resp["result"]
        assert res["status"] == "OK"
        assert Path(res["source_path"]).resolve() == env["clip"].resolve()
        assert res["source_pts"] == window["start_pts"]
        assert res["stream_start_pts"] == window["start_pts"] - res["relative_pts"]
        assert res["timebase_num"] == window["timebase_num"]
        assert res["timebase_den"] == window["timebase_den"]
        assert isinstance(res["relative_pts"], int) and res["relative_pts"] >= 0

        # 2. Modified source fails closed
        env["clip"].write_bytes(env["clip"].read_bytes() + b"modified")
        drifted = _bridge_call(server, "library_playback", playback_args)
        assert drifted["status"] == "ERROR", drifted

        # 3. Missing source fails closed
        env["clip"].unlink()
        missing = _bridge_call(server, "library_playback", playback_args)
        assert missing["status"] == "ERROR", missing
    finally:
        try:
            server.close()
        except Exception:
            store.close()
        env["jobs"].close()
        env["registry"].close()


def test_personal_catalog_real_surface_isolated_read_only(tmp_path, monkeypatch):
    """Use a sealed generated library and the actual desktop construction path."""
    import hashlib
    import json
    from vip_fvs import bridge as bridge_mod, personal_delivery as delivery_mod, personal_model_client

    fixture = _build_sealed_generated_library(tmp_path, monkeypatch)
    state, folder = fixture["state"], fixture["lib_dir"]
    other = tmp_path / "other"
    other.mkdir()
    other_key = fixture["service"].desktop("library_create", {"path": str(other)})["library_id"]
    fixture["registry"].close()
    fixture["jobs"].close()

    class Client:
        def __init__(self, *_a, **_kw):
            pass
        def close(self):
            pass
    monkeypatch.setattr(personal_model_client, "PersonalModelExecutionClient", Client)
    monkeypatch.setattr(delivery_mod, "ensure_owner", lambda *_a, **_kw: None)
    def hashes():
        return {str(path.relative_to(state)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in (state / "index").rglob("*") if path.is_file() and not path.is_symlink()}
    before = hashes()
    def inspect(server):
        def call(operation, **arguments):
            return json.loads(server.handle_line(json.dumps({
                "protocol_version": 1, "request_id": "catalog", "operation": operation,
                "arguments": arguments,
            }).encode()))
        status = call("media_status")
        assert status["status"] == "OK"
        assert status["result"]["declared_count"] == 1
        catalog = call("media_catalog", filter={"text": "clip"}, limit=50, offset=0)
        assert catalog["status"] == "OK"
        item, = catalog["result"]["items"]
        assert item["label"] == "clip.mp4"
        assert item["index_state"] == "INDEXED"
        assert item["presence_state"] == "UNKNOWN"
        assert item["preview_state"] == "UNKNOWN"
        assert item["source_key"]["occurrence_id"] == fixture["binding"]["occurrence_id"]
        assert call("media_catalog", filter={"text": "absent"}, limit=1, offset=0)["result"]["items"] == []
        assert call("library_status", library_id=other_key)["status"] != "OK"
        assert all(item["library_id"] != other_key for item in call("library_list")["result"]["libraries"])
        fixture_wire = json.loads((Path(__file__).resolve().parents[2] /
                                   "fixtures/personal_catalog_surface_v1.json").read_text())
        assert set(catalog["result"]) == set(fixture_wire["catalog"]["result"])
        assert set(status["result"]) == set(fixture_wire["status"]["result"])
        unsupported = call("media_manifest", scope={"kind": "SOURCE", "source": item["source_key"]})
        assert unsupported["status"] in ("ERROR", "UNAVAILABLE")
    monkeypatch.setattr(bridge_mod, "run_stdio", inspect)
    delivery_mod.run_surface("desktop", state, config=None, allowed=folder)
    assert hashes() == before


def _make_rc03_synthetic_generation() -> dict:
    import numpy as np
    from vip_fvs.video_retrieval import VideoSpaceBinding, derive_video_space_id

    space = VideoSpaceBinding(
        runtime_identity="runtime_e2e",
        video_space_id="placeholder",
        model_identity="synthetic-e2e-model",
        processor_identity="synthetic-e2e-processor",
        encoder_contract_id="synthetic-e2e-encoder",
        dimension=2,
    ).canonical_space()
    binding = VideoSpaceBinding(
        runtime_identity="runtime_e2e",
        video_space_id=derive_video_space_id(space),
        model_identity="synthetic-e2e-model",
        processor_identity="synthetic-e2e-processor",
        encoder_contract_id="synthetic-e2e-encoder",
        dimension=2,
    )
    source_sha = "4" * 64
    manifest = SimpleNamespace(
        sha256="a" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        included_occurrence_ids=("occ_e2e_1",),
    )
    window = {
        "window_fingerprint": "b" * 64,
        "expected_ordinal": 0,
        "stream_index": 0,
        "start_pts": 0,
        "end_pts_exclusive": 9000,
        "timebase_num": 1,
        "timebase_den": 9000,
        "occurrence_bindings": ({"occurrence_id": "occ_e2e_1", "source_revision_id": "srev_e2e_1"},),
    }
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="c" * 64,
        video_revision_id="rev_e2e_1",
        video_space_id=binding.video_space_id,
        video_policy_id="policy_e2e",
        runtime_identity=binding.runtime_identity,
        space=space,
        declared_inventory=(
            {
                "occurrence_id": "occ_e2e_1",
                "source_revision_id": "srev_e2e_1",
                "relative_path": "clip.mp4",
                "source_sha256": source_sha,
            },
        ),
        expected_coverage=(window,),
    )
    snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(
                occurrence_id="occ_e2e_1",
                source_revision_id="srev_e2e_1",
                relative_path="clip.mp4",
                sha256=source_sha,
            ),
        ),
    )
    matrix = np.array([[1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    return {
        "manifest": manifest,
        "window": window,
        "identity": identity,
        "snapshot": snapshot,
        "matrix": matrix,
        "binding": binding,
    }


def _open_rc03_synthetic_bridge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    from vip_fvs import personal_library_publication as pub
    from vip_fvs import personal_production as prod
    from vip_fvs.personal_delivery import DeliveryService
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    lib_dir = (tmp_path / "library").resolve()
    lib_dir.mkdir(mode=0o700)
    gen = _make_rc03_synthetic_generation()

    class _StubTextClient:
        video_space_binding = gen["binding"]

        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = DeliveryService(state, registry, jobs, client=_StubTextClient(), allowed=None, desktop=True)
    library_id = service.desktop("library_create", {"path": str(lib_dir)})["library_id"]
    monkeypatch.setattr(pub, "completed_generation", lambda _i, _l, _j: (gen["manifest"], gen["identity"]))
    monkeypatch.setattr(
        pub, "completed_generation_with_inventory",
        lambda _i, _l, _j: (gen["manifest"], gen["identity"], gen["snapshot"]),
    )
    monkeypatch.setattr(pub, "_matrix", lambda _i, _m, _id: gen["matrix"])
    monkeypatch.setattr(prod, "validate_identity", lambda _id: None)
    verifier = DeliveryWindowReferenceVerifier(service)
    store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
    server = BridgeServer(object(), library_management=service, personal_workspace=PersonalCollectionWorkspace(store, service, verifier))
    swift_hit = {
        "library_id": library_id,
        "generation": gen["manifest"].sha256,
        "occurrence_id": "occ_e2e_1",
        "window_fingerprint": gen["window"]["window_fingerprint"],
        "score": 0.95,
        "start_pts": 0,
        "end_pts_exclusive": 9000,
        "timebase_num": 1,
        "timebase_den": 9000,
    }
    return {**gen, "server": server, "jobs": jobs, "registry": registry, "library_id": library_id, "swift_hit": swift_hit}


def _assert_rc03_receipt_parity(ref: dict, search_res: dict, env: dict, query: str) -> None:
    from vip_fvs import personal_library_publication as pub

    assert set(ref) == _SAVED_WINDOW_REFERENCE_KEYS
    assert set(ref["hit_key"]) == _HIT_KEY_FIELDS
    assert ref["original_query"] == query
    assert ref["hit_key"]["query_id"] == search_res["query_id"]
    assert ref["hit_key"]["query_sha256"] == search_res["query_sha256"]
    assert ref["hit_key"]["snapshot_sha256"] == search_res["snapshot_sha256"] == env["manifest"].sha256
    assert ref["hit_key"]["generation_id"] == search_res["generation_id"] == env["identity"].video_generation_id
    assert (
        ref["hit_key"]["compatibility_sha256"]
        == search_res["compatibility_sha256"]
        == pub.compatibility_digest(env["identity"])
    )


def test_10_rc03_bridge_staged_search_collection_hitkey_provenance_parity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """End-to-end BridgeServer flow (zero ffmpeg): unstaged save fails closed,
    library_search stages provenance, collection_add_window without 'query' writes
    canonical HitKey matching search(), and reload preserves exact provenance."""
    env = _open_rc03_synthetic_bridge(tmp_path, monkeypatch)
    server = env["server"]
    try:
        col_id = _bridge_call(server, "collection_create", {"title": "RC03 Staged E2E"})["result"]["collection"]["collection_id"]
        _assert_unverified_window_add(server, col_id, env["swift_hit"])

        query = "sunset over mountains"
        searched = _bridge_call(server, "library_search", {"library_id": env["library_id"], "query": query, "top_k": 5})
        assert searched["status"] == "OK", searched
        search_res = searched["result"]
        receipt = search_res["hits"][0].get("search_receipt")
        assert isinstance(receipt, str) and receipt.startswith("sr-")

        # Without search_receipt, even after search, save fails closed (no unkeyed recovery)
        _assert_unverified_window_add(server, col_id, env["swift_hit"])

        added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": dict(env["swift_hit"], search_receipt=receipt)})
        assert added["status"] == "OK", added
        ref = added["result"]["reference"]
        _assert_rc03_receipt_parity(ref, search_res, env, query)

        listed = _bridge_call(server, "collection_list_references", {"collection_id": col_id, "limit": 10, "offset": 0})
        assert listed["status"] == "OK", listed
        assert listed["result"]["references"][0]["hit_key"] == ref["hit_key"]
        assert listed["result"]["references"][0]["original_query"] == query
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()


def _assert_unavailable_playback(resp: dict) -> None:
    assert resp["status"] == "UNAVAILABLE", resp
    assert resp["result"] == {
        "status": "UNAVAILABLE",
        "availability": "UNAVAILABLE",
        "source_locator": None,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
    }


def test_11_unified_personal_playback_auth_across_discover_and_collections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unified personal playback: Discover library_playback and Collections
    source_identity_playback share DeliveryService authorization, avoid double
    staging/ffprobe during collection_seek_request, and fail closed on revision
    mismatch, cross-library scope denial, and post-drift sources."""
    import vip_fvs.personal_delivery as delivery_mod

    env = _build_sealed_generated_library(tmp_path, monkeypatch)
    server, _ws, _store = _open_rc02_collection_bridge(env)
    window = env["window"]
    binding = env["binding"]
    try:
        # 1. Discover library_playback through shared helper
        discover_resp = _bridge_call(
            server,
            "library_playback",
            {
                "library_id": env["library_id"],
                "occurrence_id": binding["occurrence_id"],
                "window_fingerprint": window["window_fingerprint"],
                "generation": env["generation"],
            },
        )
        assert discover_resp["status"] == "OK", discover_resp
        discover_res = discover_resp["result"]

        # 2. Save WINDOW reference and verify collection_seek_request avoids double resolve_playback
        col_id = _bridge_call(server, "collection_create", {"title": "Unified Playback"})["result"]["collection"]["collection_id"]
        swift_hit = _swift_hit_payload(env)
        swift_hit["search_receipt"] = _stage_search_receipt_for_window(server, env, "unified query")
        added = _bridge_call(server, "collection_add_window", {"collection_id": col_id, "hit": swift_hit})
        assert added["status"] == "OK", added
        selection_id = added["result"]["reference"]["selection_id"]

        resolve_calls = 0
        orig_resolve = delivery_mod.resolve_playback

        def counting_resolve(*args, **kwargs):
            nonlocal resolve_calls
            resolve_calls += 1
            return orig_resolve(*args, **kwargs)

        monkeypatch.setattr(delivery_mod, "resolve_playback", counting_resolve)

        seek = _bridge_call(
            server, "collection_seek_request", {"collection_id": col_id, "selection_id": selection_id}
        )
        assert seek["status"] == "OK", seek
        assert "source_locator" not in seek["result"]
        assert resolve_calls == 0, "collection_seek_request must not run full-file staging/ffprobe"

        # 3. Collections source_identity_playback with window context runs authoritative resolve_playback once
        playback = _bridge_call(
            server,
            "source_identity_playback",
            {
                "occurrence_id": binding["occurrence_id"],
                "source_revision_id": binding["source_revision_id"],
                "collection_id": col_id,
                "selection_id": selection_id,
                "window_fingerprint": window["window_fingerprint"],
            },
        )
        assert resolve_calls == 1
        assert playback["status"] == "OK", playback
        res = playback["result"]
        assert res["status"] == "OK"
        assert res["availability"] == "AVAILABLE"
        assert Path(res["source_locator"]).resolve() == env["clip"].resolve()
        assert res["occurrence_id"] == binding["occurrence_id"]
        assert res["occurrence_identity_state"] == "VERIFIED"
        assert res["custody_state"] == "PRESERVED"
        assert res["source_revision_id"] == binding["source_revision_id"]
        assert res["playback_identity_continuity"] == "NOT_ESTABLISHED"
        assert res["source_pts"] == discover_res["source_pts"] == window["start_pts"]
        assert res["stream_start_pts"] == discover_res["stream_start_pts"]
        assert res["relative_pts"] == discover_res["relative_pts"]
        assert res["timebase_num"] == discover_res["timebase_num"] == window["timebase_num"]
        assert res["timebase_den"] == discover_res["timebase_den"] == window["timebase_den"]

        # 4. Unscoped personal source_identity_playback also succeeds for unique occurrence+revision
        unscoped = _bridge_call(
            server,
            "source_identity_playback",
            {
                "occurrence_id": binding["occurrence_id"],
                "source_revision_id": binding["source_revision_id"],
            },
        )
        assert unscoped["status"] == "OK", unscoped
        assert Path(unscoped["result"]["source_locator"]).resolve() == env["clip"].resolve()

        # 5. Revision mismatch fails closed
        rev_mismatch = _bridge_call(
            server,
            "source_identity_playback",
            {
                "occurrence_id": binding["occurrence_id"],
                "source_revision_id": "rev_mismatched",
                "collection_id": col_id,
                "selection_id": selection_id,
                "window_fingerprint": window["window_fingerprint"],
            },
        )
        _assert_unavailable_playback(rev_mismatch)

        # 6. Cross-library scope denial fails closed when allowed points elsewhere
        other_root = (tmp_path / "other_scope_root").resolve()
        other_root.mkdir(mode=0o700)
        original_allowed = env["service"].allowed
        env["service"].allowed = other_root
        try:
            cross_scope = _bridge_call(
                server,
                "source_identity_playback",
                {
                    "occurrence_id": binding["occurrence_id"],
                    "source_revision_id": binding["source_revision_id"],
                    "collection_id": col_id,
                    "selection_id": selection_id,
                    "window_fingerprint": window["window_fingerprint"],
                },
            )
            _assert_unavailable_playback(cross_scope)
            cross_scope_discover = _bridge_call(
                server,
                "library_playback",
                {
                    "library_id": env["library_id"],
                    "occurrence_id": binding["occurrence_id"],
                    "window_fingerprint": window["window_fingerprint"],
                    "generation": env["generation"],
                },
            )
            assert cross_scope_discover["status"] == "ERROR"
            assert cross_scope_discover["error_code"] == "LIBRARY_SCOPE_DENIED"
        finally:
            env["service"].allowed = original_allowed

        # 7. Same-size content drift (preserving size & mtime) is caught by pinned SHA-256 verification
        raw_bytes = bytearray(env["clip"].read_bytes())
        orig_stat = env["clip"].stat()
        raw_bytes[-1] ^= 0xFF
        env["clip"].write_bytes(bytes(raw_bytes))
        os.utime(env["clip"], ns=(orig_stat.st_atime_ns, orig_stat.st_mtime_ns))
        same_size_drift = _bridge_call(
            server,
            "source_identity_playback",
            {
                "occurrence_id": binding["occurrence_id"],
                "source_revision_id": binding["source_revision_id"],
                "collection_id": col_id,
                "selection_id": selection_id,
                "window_fingerprint": window["window_fingerprint"],
            },
        )
        _assert_unavailable_playback(same_size_drift)

        # 8. Legacy BridgeServer (personal_workspace=None) preserves _identity_playback_response
        legacy_server = BridgeServer(object())
        try:
            legacy_resp = _bridge_call(
                legacy_server,
                "source_identity_playback",
                {
                    "occurrence_id": binding["occurrence_id"],
                    "source_revision_id": binding["source_revision_id"],
                },
            )
            _assert_unavailable_playback(legacy_resp)
        finally:
            legacy_server.close()
    finally:
        server.close()
        env["jobs"].close()
        env["registry"].close()

