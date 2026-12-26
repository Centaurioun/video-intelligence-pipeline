"""Unit and integration tests for RC03 per-source staging, O(1) checkpoints, and bounded IPC."""
from __future__ import annotations

import base64
from dataclasses import replace
import hashlib
import io
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import uuid
import zlib

import numpy as np
from PIL import Image
import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs import personal_library_indexing as indexing
from vip_fvs import personal_production as prod
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.personal_library_indexing import (
    IndexingCancelled,
    IndexingError,
    MAX_INDEX_WINDOWS_PER_BATCH,
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobError, JobHeader, JobStore
from vip_fvs.personal_library_publication import (
    load_reusable_source_windows,
    publish,
)
from vip_fvs.personal_model_client import PersonalModelExecutionError
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_ipc import Operation, Request
from vip_fvs.personal_production import (
    ProductionConfig,
    ReusedFrame,
    StagedFrame,
    parse_png,
    prepare_library,
    production_release,
)
from personal_library_examples import _generated_video_spec


def _make_png(size=(64, 48), color=(10, 20, 30), *, random_pixels: bool = False) -> bytes:
    if random_pixels:
        img = Image.frombytes("RGB", size, os.urandom(size[0] * size[1] * 3))
    else:
        img = Image.new("RGB", size, color)
    out = io.BytesIO()
    img.save(out, format="PNG", compress_level=6)
    return out.getvalue()


def _make_mp4(dest: Path, *, duration: int = 3, color: str = "blue") -> None:
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-f", "lavfi",
            "-i", f"color=c={color}:s=64x48:r=3:d={duration}",
            "-c:v", "mpeg4", str(dest),
        ],
        check=True,
    )


def _bind_ffmpeg(monkeypatch) -> None:
    for tool in ("ffmpeg", "ffprobe"):
        monkeypatch.setenv("VIP_" + tool.upper(), shutil.which(tool))


class _ProductionStubGuardian:
    lifecycle = "READY"

    def __init__(self, *, fail_first_multi_with_mps: bool = False, always_mps_fail: bool = False):
        self.fail_first_multi_with_mps = fail_first_multi_with_mps
        self.always_mps_fail = always_mps_fail
        self.batch_sizes: list[int] = []
        self._mps_tripped = False

    def request(self, request, *, timeout):
        from vip_fvs.personal_model_guardian import GuardianError

        if request.get("operation") == "EMBED_VIDEOS":
            count = len(request["video_payloads"])
            self.batch_sizes.append(count)
            if self.always_mps_fail:
                raise GuardianError("MPS_BUDGET_EXCEEDED")
            if self.fail_first_multi_with_mps and count > 1 and not self._mps_tripped:
                self._mps_tripped = True
                raise GuardianError("MPS_BUDGET_EXCEEDED")
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in range(count)]}}
        return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767]}}


def _run_production_job(index: Path, root: InventoryRoot, inventory, jobs: JobStore,
                        spec, units, guardian, *, prior=None,
                        batch_size: int = MAX_INDEX_WINDOWS_PER_BATCH,
                        metrics: dict[str, int] | None = None):
    identity = build_video_identity(spec)
    paths = video_revision_paths(index, identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    release = production_release()
    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner"
        controller = PersonalModelController(sock, guardian, release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(
                        inventory_root=root,
                        inventory=inventory,
                        job_store=jobs,
                        job_id=job.job_id,
                        execution_owner=live,
                        video_store=store,
                        units=units,
                        client=live.client,
                        batch_size=batch_size,
                        prior_generation=prior,
                        metrics=metrics,
                    )
                finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
            manifest = publish(index, root, inventory, jobs, job.job_id, identity, expected_current=prior)
            return manifest, identity, job.job_id
        finally:
            controller.close()


# ---------------------------------------------------------------------------
# Requirement 1: Reuse-first preparation
# ---------------------------------------------------------------------------


def test_reuse_first_preparation_skips_decode_and_matches_fresh_manifest(tmp_path, monkeypatch):
    _bind_ffmpeg(monkeypatch)
    source = tmp_path / "source"
    source.mkdir()
    _make_mp4(source / "a.mp4", duration=3, color="red")
    root = InventoryRoot.create(source, "lib_" + "1" * 32)
    index = tmp_path / "index"
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    stage1 = tmp_path / "stage1"
    stage1.mkdir(mode=0o700)
    try:
        inv1 = scan_inventory(root)
        spec1, units1 = prepare_library(root, inv1, stage1)
        g1, _id1, _ = _run_production_job(index, root, inv1, jobs, spec1, units1, _ProductionStubGuardian())

        # Add a second clip and prepare incrementally with reuse-first.
        _make_mp4(source / "b.mp4", duration=3, color="green")
        inv2 = scan_inventory(root)
        prior_sources = load_reusable_source_windows(index, root.library_id, jobs, g1.sha256)
        assert inv1.entries[0].sha256 in prior_sources

        decoded_paths: list[str] = []
        verified_paths: list[str] = []
        real_decode = prod.decode_windows
        from vip_fvs import personal_library_inventory as inv_mod
        real_verify = inv_mod.verify_source_revision

        def spy_decode(r, entry, st, cancelled=lambda: False):
            decoded_paths.append(entry.relative_path)
            return real_decode(r, entry, st, cancelled)

        def spy_verify(r, entry):
            verified_paths.append(entry.relative_path)
            return real_verify(r, entry)

        monkeypatch.setattr(prod, "decode_windows", spy_decode)
        monkeypatch.setattr(inv_mod, "verify_source_revision", spy_verify)

        stage2 = tmp_path / "stage2"
        stage2.mkdir(mode=0o700)
        prep_metrics: dict[str, int] = {}
        spec2_reused, units2_reused = prepare_library(
            root, inv2, stage2, prior_source_windows=prior_sources, metrics=prep_metrics,
        )
        assert decoded_paths == ["b.mp4"]
        assert "a.mp4" in verified_paths
        assert prep_metrics["reused_windows"] >= 1
        assert prep_metrics["fresh_windows"] >= 1

        # Compare deterministic identity against a cold decode of both clips.
        stage_cold = tmp_path / "stage_cold"
        stage_cold.mkdir(mode=0o700)
        spec2_cold, _ = prepare_library(root, inv2, stage_cold)
        assert spec2_reused == spec2_cold
        fixed_rev = str(uuid.uuid4())
        assert build_video_identity(replace(spec2_reused, revision_id=fixed_rev)).immutable_manifest_sha256 == (
            build_video_identity(replace(spec2_cold, revision_id=fixed_rev)).immutable_manifest_sha256
        )

        guardian2 = _ProductionStubGuardian()
        exec_metrics: dict[str, int] = {}
        _g2, _id2, _ = _run_production_job(
            index, root, inv2, jobs, spec2_reused, units2_reused, guardian2,
            prior=g1.sha256, metrics=exec_metrics,
        )
        assert sum(guardian2.batch_sizes) == prep_metrics["fresh_windows"]
        assert exec_metrics["reused_windows"] == prep_metrics["reused_windows"]
        assert exec_metrics["fresh_windows"] == prep_metrics["fresh_windows"]
        assert list(stage2.iterdir()) == []
    finally:
        jobs.close()


def test_reused_frame_without_prior_generation_fails_closed(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    clip = source / "clip.mp4"
    clip.write_bytes(b"synthetic clip")
    root = InventoryRoot.create(source, "lib_" + "2" * 32)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"frame")
    reused_window = replace(
        window,
        frames=(replace(window.frames[0], payload=ReusedFrame(window.frames[0].decoded_input_sha256)),),
    )
    unit = VideoWindowUnit(entry, reused_window, bindings)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(root.library_id, unit_ids=(unit.fingerprint,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-1")

    class Owner:
        def inspect(self, jid, eid):
            return ExecutionObservation(True, jid, eid, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[1.0, 0.0] for _ in videos]

    try:
        with open_video_revision(paths, identity, create=True) as store:
            with pytest.raises(IndexingError, match="INDEX_FRAME_DIGEST_MISMATCH"):
                execute_video_index_job(
                    inventory_root=root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=Owner(), video_store=store,
                    units=(unit,), client=Owner(), prior_generation=None,
                )
    finally:
        jobs.close()


# ---------------------------------------------------------------------------
# Requirement 2: Per-source bounded staging (>1 GiB cumulative) + cleanup
# ---------------------------------------------------------------------------


def test_per_source_staging_over_1gib_cumulative_without_staging_exhausted(tmp_path, monkeypatch):
    """3 sources each staging 400 MiB (1.2 GiB cumulative > 1 GiB) stay under 1 GiB peak."""
    source = tmp_path / "source"
    source.mkdir()
    for i in range(3):
        (source / f"clip_{i}.mp4").write_bytes(f"video-source-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "3" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    chunk_bytes = 400 * 1024 * 1024  # 400 MiB per source -> 1.2 GiB cumulative
    peak_bytes = 0
    cumulative_bytes = 0

    def fake_decode_windows(r, entry, target_stage: Path, cancelled=lambda: False):
        nonlocal peak_bytes, cumulative_bytes
        # Verify per-source budget succeeds inside target_stage.
        assert prod.sample_budget(target_stage) == 512
        digest = hashlib.sha256(entry.relative_path.encode()).hexdigest()
        frame_path = target_stage / digest
        with frame_path.open("wb") as handle:
            handle.truncate(chunk_bytes)
        cumulative_bytes += chunk_bytes
        current_total = sum(
            p.stat().st_size for p in stage.rglob("*") if p.is_file()
        )
        peak_bytes = max(peak_bytes, current_total)
        frame = OrderedVideoFrame(f"0-{entry.relative_path}", 0, digest, StagedFrame(frame_path, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    monkeypatch.setattr(prod, "decode_windows", fake_decode_windows)
    spec, units = prepare_library(root, inventory, stage)
    assert len(units) == 3
    assert len(spec.expected_coverage) == 3
    assert cumulative_bytes == 3 * chunk_bytes > (1 << 30)
    assert peak_bytes <= (1 << 30)
    assert any(u.window.frames[0].payload.deferred for u in units)


def test_deferred_restaging_and_post_commit_cleanup_end_to_end(tmp_path, monkeypatch):
    """Cumulative real PNGs exceeding staging_budget_bytes restage on demand and unlink after commit."""
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"clip-bytes-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "4" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    png_by_sha: dict[str, bytes] = {}
    for entry in inventory.entries:
        png_by_sha[entry.sha256] = _make_png((256, 256), random_pixels=True)
    single_size = min(len(v) for v in png_by_sha.values())
    budget = int(single_size * 1.5)  # Fits 1 source, forces eviction/deferred restaging across 4 sources

    peak_bytes = 0

    def fake_decode(r, entry, target_stage: Path, cancelled=lambda: False):
        nonlocal peak_bytes
        raw = png_by_sha[entry.sha256]
        digest = hashlib.sha256(raw).hexdigest()
        frame_path = target_stage / digest
        if not frame_path.exists():
            frame_path.write_bytes(raw)
        current_total = sum(p.stat().st_size for p in stage.rglob("*") if p.is_file())
        peak_bytes = max(peak_bytes, current_total)
        frame = OrderedVideoFrame("0-0", 0, digest, StagedFrame(frame_path, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    monkeypatch.setattr(prod, "decode_windows", fake_decode)
    spec, units = prepare_library(root, inventory, stage, staging_budget_bytes=budget)
    assert sum(len(v) for v in png_by_sha.values()) > budget
    assert any(u.window.frames[0].payload.deferred for u in units)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    exec_metrics: dict[str, int] = {}
    try:
        _manifest, _identity, _jid = _run_production_job(
            tmp_path / "index", root, inventory, jobs, spec, units,
            _ProductionStubGuardian(), batch_size=1, metrics=exec_metrics,
        )
        assert exec_metrics["fresh_windows"] == 4
        assert exec_metrics["staged_frames_deleted"] == 4
        assert list(stage.iterdir()) == []
        assert peak_bytes <= budget * 2
    finally:
        jobs.close()


# ---------------------------------------------------------------------------
# Requirement 3: O(1) checkpoint header and write paths
# ---------------------------------------------------------------------------


def _run_synthetic_w_windows(tmp_path: Path, count: int) -> tuple[int, int]:
    lib_id = "lib_" + f"{count:032x}"
    source_root = tmp_path / f"src_{count}"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(f"clip-{count}".encode())
    root = InventoryRoot.create(source_root, lib_id)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]

    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    units = []
    expected_coverage = []
    for idx in range(count):
        payload = f"frame-{idx}".encode()
        digest = hashlib.sha256(payload).hexdigest()
        frame = OrderedVideoFrame(f"f-{idx}", idx * 1000, digest, payload)
        window = replace(
            base_window,
            start_pts=idx * 1000,
            end_pts_exclusive=(idx + 1) * 1000,
            frames=(frame,),
        )
        unit_fp = ordered_video_window_fingerprint(window)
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
        )
        unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
        units.append(unit)
        cov = dict(spec.expected_coverage[0])
        cov["expected_ordinal"] = idx
        cov["window_fingerprint"] = unit_fp
        cov["start_pts"] = window.start_pts
        cov["end_pts_exclusive"] = window.end_pts_exclusive
        cov["occurrence_bindings"] = list(win_bindings)
        expected_coverage.append(cov)

    spec = replace(spec, expected_coverage=tuple(expected_coverage))
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / f"idx_{count}", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / f"jobs_{count}.sqlite3")
    job = jobs.create_job(lib_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-scale")

    full_scans = 0
    total_checkpoint_selects = 0

    def trace(sql: str) -> None:
        nonlocal full_scans, total_checkpoint_selects
        if "job_checkpoints" in sql and sql.lstrip().upper().startswith("SELECT"):
            total_checkpoint_selects += 1
        if "job_checkpoints" in sql and "ORDER BY unit_id" in sql:
            full_scans += 1

    jobs._db.set_trace_callback(trace)

    class Owner:
        def inspect(self, jid, eid):
            return ExecutionObservation(True, jid, eid, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    try:
        with open_video_revision(paths, identity, create=True) as store:
            result = execute_video_index_job(
                inventory_root=root, inventory=inventory, job_store=jobs,
                job_id=job.job_id, execution_owner=Owner(), video_store=store,
                units=tuple(units), client=Owner(), batch_size=4,
            )
            assert result.completed_units == count
    finally:
        jobs._db.set_trace_callback(None)
        jobs.close()
    return full_scans, total_checkpoint_selects


def test_checkpoint_queries_scale_linearly_from_50_to_500_windows(tmp_path):
    scans_50, total_50 = _run_synthetic_w_windows(tmp_path, 50)
    scans_500, total_500 = _run_synthetic_w_windows(tmp_path, 500)
    # Full checkpoint list is loaded strictly twice (startup recovery + finalization).
    assert scans_50 == 2
    assert scans_500 == 2
    # Total checkpoint SELECTs scale linearly O(W), not quadratically O(W^2).
    assert total_500 / total_50 < 12.0


def test_job_store_get_header_and_checkpoint_unit_o1_contracts(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    job = store.create_job("lib_" + "5" * 32, unit_ids=("u1", "u2"))
    store.transition(job.job_id, "RUNNING", execution_id="exec-o1")

    queries: list[str] = []
    store._db.set_trace_callback(queries.append)
    try:
        header = store.get_header(job.job_id)
        assert header == JobHeader(job.job_id, job.library_id, "RUNNING", 2, "exec-o1", None)
        assert not any("job_checkpoints" in q for q in queries)

        queries.clear()
        store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-1")
        assert not any("ORDER BY unit_id" in q for q in queries)
        # Idempotent repeat succeeds; conflicting ref fails closed.
        store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-1")
        with pytest.raises(JobError, match="JOB_CHECKPOINT_CONFLICT"):
            store.checkpoint_unit(job.job_id, "u1", artifact_ref="ref-other")
        with pytest.raises(JobError, match="JOB_CHECKPOINT_UNDECLARED_UNIT"):
            store.checkpoint_unit(job.job_id, "u999", artifact_ref="ref-999")
    finally:
        store._db.set_trace_callback(None)
        store.close()


# ---------------------------------------------------------------------------
# Requirement 4: Single-pass parse_png & bounded multi-window IPC + MPS fallback
# ---------------------------------------------------------------------------


def test_single_pass_parse_png_and_client_ipc_validation(monkeypatch):
    raw_png = _make_png((48, 32), color=(12, 34, 56))
    b64_png = base64.b64encode(raw_png).decode("ascii")

    decompressobj_calls = 0
    real_decomp = zlib.decompressobj

    def spy_decomp(*args, **kwargs):
        nonlocal decompressobj_calls
        decompressobj_calls += 1
        return real_decomp(*args, **kwargs)

    pil_open_calls = 0
    real_open = Image.open

    def spy_open(*args, **kwargs):
        nonlocal pil_open_calls
        pil_open_calls += 1
        return real_open(*args, **kwargs)

    monkeypatch.setattr(zlib, "decompressobj", spy_decomp)
    monkeypatch.setattr(Image, "open", spy_open)

    img = parse_png(raw_png)
    try:
        assert img.size == (48, 32)
        assert img.mode == "RGB"
    finally:
        img.close()
    assert decompressobj_calls == 0
    assert pil_open_calls == 1

    # Request construction with verified_staged_frames=True skips PNG decode completely.
    pil_open_calls = 0
    rel = production_release()
    req = Request(
        request_id=str(uuid.uuid4()),
        client_id="idx",
        release=rel,
        operation=Operation.EMBED_VIDEOS,
        deadline_monotonic_ns=10**17,
        cancellation_capability="c" * 64,
        video_payloads=((b64_png,), (b64_png,), (b64_png,), (b64_png,)),
        verified_staged_frames=True,
    )
    assert len(req.video_payloads) == 4
    assert pil_open_calls == 0

    # Untrusted Request still validates PNG framing without PIL pixel decompression.
    req_wire = Request.from_wire(req.to_wire())
    assert len(req_wire.video_payloads) == 4
    assert pil_open_calls == 0

    # Malformed chunk CRC is still rejected at untrusted Request boundary.
    bad_crc = bytearray(raw_png)
    bad_crc[30] ^= 0xFF
    bad_b64 = base64.b64encode(bytes(bad_crc)).decode("ascii")
    with pytest.raises(ValueError, match="INVALID_CHUNK"):
        Request(
            request_id=str(uuid.uuid4()),
            client_id="idx",
            release=rel,
            operation=Operation.EMBED_VIDEOS,
            deadline_monotonic_ns=10**17,
            cancellation_capability="c" * 64,
            video_payloads=((bad_b64,),),
        )


def test_worker_infer_multi_window_and_mps_budget_exceeded_recovery(tmp_path, monkeypatch):
    raw_png = _make_png((32, 32), color=(5, 10, 15))
    b64_png = base64.b64encode(raw_png).decode("ascii")

    class MultiEncoder:
        def encode(self, inputs, **options):
            assert options["processing_kwargs"]["video"]["do_sample_frames"] is False
            return np.ones((len(inputs), 768), dtype=np.float32)

    vectors = prod.infer(
        MultiEncoder(),
        {
            "protocol_version": 1,
            "operation": "EMBED_VIDEOS",
            "texts": [],
            "video_payloads": [[b64_png], [b64_png, b64_png], [b64_png]],
        },
    )
    assert len(vectors) == 3
    assert all(np.linalg.norm(v) == pytest.approx(1.0) for v in vectors)

    with pytest.raises(ValueError, match="INVALID_VIDEO"):
        prod.infer(
            MultiEncoder(),
            {
                "protocol_version": 1,
                "operation": "EMBED_VIDEOS",
                "texts": [],
                "video_payloads": [[b64_png]] * 5,
            },
        )

    # Worker catches MPS_BUDGET_EXCEEDED, calls empty_cache, stays alive, and serves batch_size=1 retry.
    empty_cache_calls = 0
    alloc_seq = iter([1 << 30, (6 << 30) + 1, 1 << 30])

    def _empty_cache():
        nonlocal empty_cache_calls
        empty_cache_calls += 1

    fake_mps = SimpleNamespace(
        recommended_max_memory=lambda: 12 << 30,
        set_per_process_memory_fraction=lambda _f: None,
        current_allocated_memory=lambda: next(alloc_seq),
        driver_allocated_memory=lambda: 2 << 30,
        synchronize=lambda: None,
        empty_cache=_empty_cache,
    )
    monkeypatch.setattr(prod, "open_encoder", lambda _cfg: MultiEncoder())
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(mps=fake_mps))

    class FakeConn:
        def __init__(self, msgs):
            self._msgs = list(msgs)
            self.sent = []

        def recv(self):
            return self._msgs.pop(0)

        def send(self, payload):
            self.sent.append(payload)

    conn = FakeConn([
        {"protocol_version": 1, "seq": 1, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_png], [b64_png]]},
        {"protocol_version": 1, "seq": 2, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_png]]},
        {"kind": "close"},
    ])
    prod.production_worker(conn, ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert conn.sent[0] == {"kind": "ready"}
    assert conn.sent[1] == {"kind": "error", "seq": 1, "code": "MPS_BUDGET_EXCEEDED"}
    assert conn.sent[2]["kind"] == "result"
    assert len(conn.sent[2]["result"]["vectors"]) == 1
    assert empty_cache_calls == 1


def test_execute_video_index_job_mps_fallback_and_batch_size_1_failure(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"mps-clip-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "7" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    def fake_decode(r, entry, target_stage: Path, cancelled=lambda: False):
        raw = _make_png((32, 32), color=(int(entry.sha256[:2], 16), 20, 30))
        digest = hashlib.sha256(raw).hexdigest()
        fp = target_stage / digest
        if not fp.exists():
            fp.write_bytes(raw)
        frame = OrderedVideoFrame("0-0", 0, digest, StagedFrame(fp, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    monkeypatch.setattr(prod, "decode_windows", fake_decode)
    spec, units = prepare_library(root, inventory, stage)

    # Case 1: 4-window batch hits MPS_BUDGET_EXCEEDED -> automatic fallback to batch_size=1 succeeds.
    jobs = JobStore(tmp_path / "jobs_ok.sqlite3")
    guardian = _ProductionStubGuardian(fail_first_multi_with_mps=True)
    metrics: dict[str, int] = {}
    try:
        _manifest, _identity, _jid = _run_production_job(
            tmp_path / "index_ok", root, inventory, jobs, spec, units, guardian,
            batch_size=4, metrics=metrics,
        )
        assert guardian.batch_sizes == [4, 1, 1, 1, 1]
        assert metrics["mps_retries"] == 1
        assert metrics["fresh_windows"] == 4
        assert metrics["failed_windows"] == 0
    finally:
        jobs.close()

    # Case 2: batch_size=1 also fails with MPS_BUDGET_EXCEEDED -> job FAILED with exact error code.
    stage2 = tmp_path / "stage2"
    stage2.mkdir(mode=0o700)
    spec2, units2 = prepare_library(root, inventory, stage2)
    jobs2 = JobStore(tmp_path / "jobs_fail.sqlite3")
    guardian_fail = _ProductionStubGuardian(always_mps_fail=True)
    metrics_fail: dict[str, int] = {}
    try:
        with pytest.raises(PersonalModelExecutionError, match="MPS_BUDGET_EXCEEDED"):
            _run_production_job(
                tmp_path / "index_fail", root, inventory, jobs2, spec2, units2, guardian_fail,
                batch_size=4, metrics=metrics_fail,
            )
        latest = jobs2.latest(root.library_id)
        assert latest.state == "FAILED"
        assert latest.error_code == "MPS_BUDGET_EXCEEDED"
        assert metrics_fail["mps_retries"] == 1
        assert metrics_fail["failed_windows"] == 1
    finally:
        jobs2.close()


# ---------------------------------------------------------------------------
# Cancel and resume across batches
# ---------------------------------------------------------------------------


def test_cancel_and_resume_preserves_committed_windows_and_manifest(tmp_path, monkeypatch):
    source = tmp_path / "source"
    source.mkdir()
    for i in range(4):
        (source / f"clip_{i}.mp4").write_bytes(f"cancel-clip-{i}".encode())
    root = InventoryRoot.create(source, "lib_" + "8" * 32)
    inventory = scan_inventory(root)
    stage = tmp_path / "stage"
    stage.mkdir(mode=0o700)

    def fake_decode(r, entry, target_stage: Path, cancelled=lambda: False):
        raw = _make_png((32, 32), color=(int(entry.sha256[:2], 16), 40, 60))
        digest = hashlib.sha256(raw).hexdigest()
        fp = target_stage / digest
        if not fp.exists():
            fp.write_bytes(raw)
        frame = OrderedVideoFrame("0-0", 0, digest, StagedFrame(fp, digest))
        return (
            OrderedVideoWindow(
                entry.sha256, 0, 0, 2000, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, (frame,),
            ),
        )

    monkeypatch.setattr(prod, "decode_windows", fake_decode)
    spec, units = prepare_library(root, inventory, stage)
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    release = production_release()
    guardian = _ProductionStubGuardian()

    cancel_checks = {"count": 0}

    def cancel_after_first_batch() -> bool:
        cancel_checks["count"] += 1
        # Batch 1 checks: before batch (1), after response (2), before win 0 (3), before win 1 (4).
        # Batch 2 check (5) cancels cleanly at batch boundary.
        return cancel_checks["count"] >= 5

    try:
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            sock = Path(td) / "owner"
            controller = PersonalModelController(sock, guardian, release)
            try:
                with live_index_execution(jobs, job.job_id, sock, release) as live:
                    with open_video_revision(paths, identity, create=True) as store:
                        with pytest.raises(IndexingCancelled, match="BATCH_BOUNDARY"):
                            execute_video_index_job(
                                inventory_root=root, inventory=inventory, job_store=jobs,
                                job_id=job.job_id, execution_owner=live, video_store=store,
                                units=units, client=live.client, batch_size=2,
                                cancellation_requested=cancel_after_first_batch,
                            )
                        committed = store.require_writer().execute(
                            "SELECT count(*) FROM video_windows"
                        ).fetchone()[0]
                        assert committed == 2
                # Committed windows' staged frames were deleted; 2 uncommitted remain.
                assert len(list(stage.iterdir())) == 2
                assert jobs.get(job.job_id).completed_units == 2

                # Resume with a new job on the same VideoStore revision; only 2 remaining windows run.
                jobs.reconcile_interrupted(
                    job.job_id,
                    SimpleNamespace(
                        inspect=lambda jid, eid: ExecutionObservation(
                            True, jid, eid, running=False, controller_lifetime="ctrl-1"
                        )
                    ),
                    library_id=root.library_id,
                    execution_id=jobs.get_header(job.job_id).execution_id,
                    controller_lifetime="ctrl-1",
                    lock_free_confirmed=True,
                )
                job2 = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
                guardian.batch_sizes.clear()
                with live_index_execution(jobs, job2.job_id, sock, release) as live2:
                    with open_video_revision(paths, identity, create=False) as store:
                        execute_video_index_job(
                            inventory_root=root, inventory=inventory, job_store=jobs,
                            job_id=job2.job_id, execution_owner=live2, video_store=store,
                            units=units, client=live2.client, batch_size=2,
                        )
                    finish_video_index_job(paths, identity, root, inventory, jobs, job2.job_id, live2)
                seal = resume_video_finalization(paths, identity)
                assert seal["coverage_state"] == "COMPLETE"
                assert guardian.batch_sizes == [2]
                assert list(stage.iterdir()) == []
            finally:
                controller.close()
    finally:
        jobs.close()
