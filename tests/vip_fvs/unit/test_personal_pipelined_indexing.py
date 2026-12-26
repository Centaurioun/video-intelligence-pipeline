"""Unit and integration tests for RC03 pipelined indexing, persistent frame cache,
O(1) checkpoints, single-pass PNG decode, and bounded multi-window IPC with MPS fallback.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
import base64
import hashlib
import io
from pathlib import Path
import stat
import struct
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import uuid
import zlib

import numpy as np
from PIL import Image
import pytest

from persistent_local_index.video_persistence import (
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs import personal_production as prod
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from vip_fvs.personal_frame_cache import BundleStoreOptions, FrameBundleSpec, FrameStagingCache
from vip_fvs.personal_library_indexing import (
    IndexingCancelled,
    MAX_INDEX_WINDOWS_PER_BATCH,
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import JobHeader, JobStore
from vip_fvs.personal_library_publication import publish, reopen
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_ipc import Operation, Request


def _make_png(size=(64, 64), color=(10, 20, 30), *, noisy: bool = False) -> bytes:
    buf = io.BytesIO()
    if noisy:
        rng = np.random.default_rng(color[0] * 1000 + color[1] * 10 + color[2])
        arr = rng.integers(0, 256, size=(size[1], size[0], 3), dtype=np.uint8)
        img = Image.fromarray(arr, mode="RGB")
    else:
        img = Image.new("RGB", size, color)
    img.save(buf, format="PNG", compress_level=6)
    return buf.getvalue()


def _sleep_with_cancel(delay_s: float, cancelled) -> None:
    if delay_s <= 0:
        return
    deadline = time.monotonic() + delay_s
    while time.monotonic() < deadline:
        if cancelled():
            raise InterruptedError
        time.sleep(0.005)


def _stage_synthetic_frame(raw: bytes, stage: Path, *, frame_cache, cancelled) -> tuple[str, prod.StagedFrame]:
    digest = hashlib.sha256(raw).hexdigest()
    if frame_cache is not None:
        return digest, frame_cache.stage_frame_bytes(raw, digest, pin=True, cancelled=cancelled)
    target = stage / digest
    if not target.exists():
        with target.open("xb") as out:
            out.write(raw)
    staged = prod.StagedFrame(target, digest)
    staged.read()
    return digest, staged


def _build_synthetic_windows(source_sha: str, frames: list[OrderedVideoFrame]) -> tuple[OrderedVideoWindow, ...]:
    windows = []
    for idx in range(0, len(frames), 4):
        start_pts = frames[idx].pts
        end_pts = frames[idx + 4].pts if idx + 4 < len(frames) else frames[-1].pts + 2000
        windows.append(OrderedVideoWindow(
            source_sha, 0, start_pts, end_pts, 1, 1000,
            prod.CONSTRUCTION, prod.SAMPLING, 1, tuple(frames[idx:idx + 4]),
        ))
    return tuple(windows)


def _stage_synthetic_loop(raw_frames: list[bytes], stage: Path, pinned: list[str], *, cache_ctx: tuple) -> list[OrderedVideoFrame]:
    frame_cache, cancelled = cache_ctx
    frames: list[OrderedVideoFrame] = []
    for idx, raw in enumerate(raw_frames):
        if cancelled():
            raise InterruptedError
        digest, staged = _stage_synthetic_frame(raw, stage, frame_cache=frame_cache, cancelled=cancelled)
        if frame_cache is not None:
            pinned.append(digest)
        frames.append(OrderedVideoFrame(f"0-{idx * 2000}", idx * 2000, digest, staged))
    return frames


def _stage_all_synthetic_frames(raw_frames: list[bytes], stage: Path, *, frame_cache, cancelled) -> list[OrderedVideoFrame]:
    pinned: list[str] = []
    try:
        return _stage_synthetic_loop(raw_frames, stage, pinned, cache_ctx=(frame_cache, cancelled))
    finally:
        if frame_cache is not None and pinned:
            frame_cache.unpin_frames(pinned)


def _synthetic_decode_factory(
    frame_bytes_by_sha: dict[str, list[bytes]],
    *,
    calls: list[str] | None = None,
    delay_s: float = 0.0,
    fail_on: dict[str, Exception] | None = None,
):
    """Deterministic decode_windows double that stages real RGB8 PNGs without requiring ffmpeg."""
    def _decode(_root, entry, stage: Path, cancelled=lambda: False, *, frame_cache=None):
        if cancelled():
            raise InterruptedError
        if calls is not None:
            calls.append(entry.sha256)
        _sleep_with_cancel(delay_s, cancelled)
        if fail_on and entry.sha256 in fail_on:
            raise fail_on[entry.sha256]
        frames = _stage_all_synthetic_frames(
            frame_bytes_by_sha[entry.sha256], stage, frame_cache=frame_cache, cancelled=cancelled,
        )
        return _build_synthetic_windows(entry.sha256, frames)
    return _decode


class _StubGuardian:
    lifecycle = "READY"

    def __init__(self, handler=None) -> None:
        self._handler = handler
        self.batch_sizes: list[int] = []

    def request(self, req, *, timeout):
        count = len(req["video_payloads"])
        self.batch_sizes.append(count)
        if self._handler is not None:
            self._handler(count)
        return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in range(count)]}}


def _build_multi_video_library(tmp_path: Path, count: int = 4, *, noisy: bool = False):
    source_dir = tmp_path / "source"
    source_dir.mkdir(exist_ok=True)
    frame_bytes_by_sha: dict[str, list[bytes]] = {}
    for idx in range(count):
        clip = source_dir / f"clip_{idx:02d}.mp4"
        clip.write_bytes(f"synthetic-clip-{idx}".encode())
        sha = hashlib.sha256(clip.read_bytes()).hexdigest()
        size = (512, 512) if noisy else (48, 48)
        frame_bytes_by_sha[sha] = [
            _make_png(size, ((idx * 37 + f) % 250, (idx * 17) % 250, (f * 53) % 250), noisy=noisy)
            for f in range(2)
        ]
    root = InventoryRoot.create(source_dir, "lib_" + "9" * 32)
    return root, scan_inventory(root), frame_bytes_by_sha


def _put_single_frame_bundle(cache: FrameStagingCache, src_sha: str, data: bytes) -> None:
    digest = hashlib.sha256(data).hexdigest()
    staged = cache.stage_frame_bytes(data, digest, pin=True)
    try:
        win = OrderedVideoWindow(
            src_sha, 0, 0, 2000, 1, 1000, prod.CONSTRUCTION, prod.SAMPLING, 1,
            (OrderedVideoFrame("0-0", 0, digest, staged),),
        )
        cache.store_bundle(
            FrameBundleSpec(src_sha, prod.SAMPLING, prod.FRAME_PROFILE),
            (win,),
            BundleStoreOptions(committed=True),
        )
    finally:
        cache.unpin_frames((digest,))


def _run_controller_job(
    tmp_path: Path,
    guardian: _StubGuardian,
    job_bundle: tuple,
    exec_kwargs: dict,
):
    root, inventory, identity, units = job_bundle
    kwargs = dict(exec_kwargs)
    finish = kwargs.pop("finish", True)
    release = prod.production_release()
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    index_dir = tmp_path / "index"
    paths = video_revision_paths(index_dir, identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    with ExitStack() as stack:
        td = stack.enter_context(tempfile.TemporaryDirectory(dir="/tmp"))
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, guardian, release)
        stack.callback(controller.close)
        live = stack.enter_context(live_index_execution(jobs, job.job_id, sock, release))
        with open_video_revision(paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=root, inventory=inventory, job_store=jobs,
                job_id=job.job_id, execution_owner=live, video_store=store,
                units=units, client=live.client, **kwargs,
            )
        if finish:
            finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
    return jobs, job.job_id, index_dir


# ---------------------------------------------------------------------------
# 1. Persistent content-addressed frame cache: permissions, LRU, security
# ---------------------------------------------------------------------------


def test_frame_cache_private_permissions_and_outside_index(tmp_path: Path):
    index_dir = tmp_path / "index"
    index_dir.mkdir(mode=0o700)
    with pytest.raises(ValueError, match="INVALID_STAGING_LOCATION"):
        FrameStagingCache(index_dir / "frame_cache", forbidden_roots=(index_dir,))

    cache_dir = tmp_path / "frame_cache"
    cache = FrameStagingCache(cache_dir, max_bytes=2 * prod.FRAME_LIMIT, forbidden_roots=(index_dir,))
    assert stat.S_IMODE(cache_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(cache.frames_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(cache.bundles_dir.stat().st_mode) == 0o700

    png_bytes = _make_png((32, 32), (1, 2, 3))
    digest = hashlib.sha256(png_bytes).hexdigest()
    staged = cache.stage_frame_bytes(png_bytes, digest)
    assert stat.S_IMODE(staged.path.stat().st_mode) == 0o600
    assert staged.read() == png_bytes


def test_frame_cache_lru_eviction_and_persistence_across_restart(tmp_path: Path):
    cache_dir = tmp_path / "frame_cache"
    frame_a = _make_png((512, 512), (1, 0, 0), noisy=True)
    frame_b = _make_png((512, 512), (2, 0, 0), noisy=True)
    frame_c = _make_png((512, 512), (3, 0, 0), noisy=True)
    assert len(frame_a) > 500_000

    quota = 2 * prod.FRAME_LIMIT
    cache = FrameStagingCache(cache_dir, max_bytes=quota)
    sha_a, sha_b, sha_c = "a" * 64, "b" * 64, "c" * 64
    _put_single_frame_bundle(cache, sha_a, frame_a)
    _put_single_frame_bundle(cache, sha_b, frame_b)
    assert cache.total_bytes() <= quota
    spec_a = FrameBundleSpec(sha_a, prod.SAMPLING, prod.FRAME_PROFILE)
    spec_b = FrameBundleSpec(sha_b, prod.SAMPLING, prod.FRAME_PROFILE)
    spec_c = FrameBundleSpec(sha_c, prod.SAMPLING, prod.FRAME_PROFILE)
    assert cache.load_bundle(spec_a) is not None
    _put_single_frame_bundle(cache, sha_c, frame_c)
    assert cache.total_bytes() <= quota
    assert cache.evictions >= 1
    assert cache.load_bundle(spec_b) is None
    assert cache.load_bundle(spec_a) is not None
    assert cache.load_bundle(spec_c) is not None

    reopened = FrameStagingCache(cache_dir, max_bytes=quota)
    assert reopened.load_bundle(spec_a) is not None
    assert reopened.load_bundle(spec_c) is not None


def _prepare_single_clip_cache(tmp_path: Path, monkeypatch):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    (source_dir / "clip.mp4").write_bytes(b"video-content-1")
    root = InventoryRoot.create(source_dir, "lib_" + "1" * 32)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    png_bytes = _make_png((32, 32), (9, 8, 7))
    calls: list[str] = []
    monkeypatch.setattr(prod, "decode_windows", _synthetic_decode_factory({entry.sha256: [png_bytes]}, calls=calls))
    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=2 * prod.FRAME_LIMIT)
    return root, inventory, entry, cache, calls, png_bytes


def test_frame_cache_reuses_hits_and_recovers_corrupt_frames(tmp_path: Path, monkeypatch):
    root, inventory, entry, cache, calls, _ = _prepare_single_clip_cache(tmp_path, monkeypatch)
    fixed_rev = str(uuid.uuid4())
    spec1, units1 = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    spec2, _ = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert calls == [entry.sha256]
    sha1 = build_video_identity(replace(spec1, revision_id=fixed_rev)).immutable_manifest_sha256
    assert sha1 == build_video_identity(replace(spec2, revision_id=fixed_rev)).immutable_manifest_sha256

    frame_path = units1[0].window.frames[0].payload.path
    frame_path.write_bytes(b"corrupted-bytes")
    with pytest.raises(ValueError, match="STAGING_DIGEST_MISMATCH"):
        units1[0].window.frames[0].payload.read()
    with pytest.raises(ValueError, match="STAGING_DIGEST_MISMATCH"):
        cache.load_bundle(FrameBundleSpec(entry.sha256, prod.SAMPLING, prod.FRAME_PROFILE))
    spec3, _ = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert len(calls) == 2
    assert sha1 == build_video_identity(replace(spec3, revision_id=fixed_rev)).immutable_manifest_sha256


def test_frame_cache_rejects_symlinks_fail_closed(tmp_path: Path, monkeypatch):
    root, inventory, _, cache, _, png_bytes = _prepare_single_clip_cache(tmp_path, monkeypatch)
    _, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    frame_path = units[0].window.frames[0].payload.path
    outside = tmp_path / "outside.bin"
    outside.write_bytes(png_bytes)
    frame_path.unlink()
    frame_path.symlink_to(outside)
    with pytest.raises(ValueError, match="INVALID_STAGING_FILE"):
        units[0].window.frames[0].payload.read()
    with pytest.raises(ValueError, match="INVALID_STAGING_FILE"):
        prod.prepare_library(root, inventory, cache.root, frame_cache=cache)


# ---------------------------------------------------------------------------
# 2. O(1) JobStore.get_header & checkpoint_unit
# ---------------------------------------------------------------------------


def test_job_store_get_header_and_checkpoint_unit_avoid_full_scans(tmp_path: Path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    unit_ids = tuple(f"u-{i:04d}" for i in range(40))
    job = store.create_job("lib_" + "2" * 32, unit_ids=unit_ids)
    store.transition(job.job_id, "RUNNING", execution_id="exec-o1")

    queries: list[str] = []
    store._db.set_trace_callback(queries.append)
    try:
        for uid in unit_ids:
            header = store.get_header(job.job_id)
            assert isinstance(header, JobHeader)
            assert header.state == "RUNNING" and header.execution_id == "exec-o1"
            assert store.checkpoint_unit(job.job_id, uid, artifact_ref=f"ref-{uid}") is True
        assert store.checkpoint_unit(job.job_id, unit_ids[0], artifact_ref=f"ref-{unit_ids[0]}") is False
    finally:
        store._db.set_trace_callback(None)

    assert [q for q in queries if "ORDER BY unit_id" in q or "count(*)" in q.lower()] == []
    final = store.get(job.job_id)
    assert final.completed_units == 40 and final.completed_unit_ids == unit_ids
    store.close()


# ---------------------------------------------------------------------------
# 3. Single-pass parse_png & client-side prevalidated pixel decode skip
# ---------------------------------------------------------------------------


def test_parse_png_is_single_pass_and_rejects_corrupt_streams(monkeypatch):
    def _forbid_decompressobj(*_a, **_kw):
        raise AssertionError("parse_png must not call zlib.decompressobj (single-pass decode required)")

    monkeypatch.setattr(zlib, "decompressobj", _forbid_decompressobj)
    good = _make_png((48, 36), (12, 34, 56))
    img = prod.parse_png(good)
    assert img.size == (48, 36) and img.mode == "RGB"
    img.close()

    pos = good.index(b"IDAT") - 4
    length = struct.unpack_from(">I", good, pos)[0]
    bad_idat = b"IDAT" + b"\x78\x9c" + b"\x00" * max(1, length - 2)
    bad_crc = struct.pack(">I", zlib.crc32(bad_idat))
    bad = good[:pos] + struct.pack(">I", len(bad_idat) - 4) + bad_idat + bad_crc + good[pos + 8 + length + 4:]
    with pytest.raises(ValueError, match="INVALID_PIXELS"):
        prod.parse_png(bad)


def test_request_skips_client_pixel_decode_when_prevalidated(monkeypatch):
    good = _make_png((32, 32), (1, 2, 3))
    b64 = base64.b64encode(good).decode("ascii")
    release = prod.production_release()
    parse_calls = 0
    real_parse = prod.parse_png

    def _counted_parse(data: bytes):
        nonlocal parse_calls
        parse_calls += 1
        return real_parse(data)

    monkeypatch.setattr(prod, "parse_png", _counted_parse)
    req_fast = Request(
        request_id=str(uuid.uuid4()), client_id="index", release=release,
        operation=Operation.EMBED_VIDEOS, deadline_monotonic_ns=10**17,
        cancellation_capability="a" * 64, video_payloads=((b64,), (b64,)),
        skip_pixel_validation=True,
    )
    assert len(req_fast.video_payloads) == 2 and parse_calls == 0

    Request(
        request_id=str(uuid.uuid4()), client_id="index", release=release,
        operation=Operation.EMBED_VIDEOS, deadline_monotonic_ns=10**17,
        cancellation_capability="a" * 64, video_payloads=((b64,),),
        skip_pixel_validation=False,
    )
    assert parse_calls == 1


# ---------------------------------------------------------------------------
# 4. Multi-window worker infer (1..4 windows) & MPS_BUDGET_EXCEEDED fallback
# ---------------------------------------------------------------------------


def test_worker_infer_supports_four_window_microbatch():
    b64_frame = base64.b64encode(_make_png((32, 32), (5, 6, 7))).decode("ascii")

    class OkEncoder:
        def encode(self, inputs, **options):
            assert len(inputs) == 4
            assert options["processing_kwargs"]["video"]["do_sample_frames"] is False
            return np.ones((4, 768), dtype=np.float32)

    vecs = prod.infer(OkEncoder(), {
        "protocol_version": 1, "operation": "EMBED_VIDEOS", "texts": [],
        "video_payloads": [[b64_frame]] * 4,
    })
    assert len(vecs) == 4 and len(vecs[0]) == 768
    with pytest.raises(ValueError, match="INVALID_VIDEO"):
        prod.infer(OkEncoder(), {
            "protocol_version": 1, "operation": "EMBED_VIDEOS", "texts": [],
            "video_payloads": [[b64_frame]] * 5,
        })


def test_production_worker_recovers_from_mps_budget_exceeded(tmp_path: Path, monkeypatch):
    seen_batch_sizes: list[int] = []
    emptied: list[bool] = []
    b64_frame = base64.b64encode(_make_png((32, 32), (5, 6, 7))).decode("ascii")

    class BudgetEncoder:
        def encode(self, inputs, **_options):
            seen_batch_sizes.append(len(inputs))
            if len(inputs) > 1:
                raise MemoryError("MPS_BUDGET_EXCEEDED")
            return np.ones((len(inputs), 768), dtype=np.float32)

    fake_mps = SimpleNamespace(
        recommended_max_memory=lambda: 12 << 30,
        set_per_process_memory_fraction=lambda _f: None,
        current_allocated_memory=lambda: 1 << 30,
        driver_allocated_memory=lambda: 2 << 30,
        synchronize=lambda: None,
        empty_cache=lambda: emptied.append(True),
    )
    monkeypatch.setattr(prod, "open_encoder", lambda _cfg: BudgetEncoder())
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(mps=fake_mps))

    sent: list[dict] = []
    msgs = [
        {"protocol_version": 1, "seq": 1, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_frame], [b64_frame]]},
        {"protocol_version": 1, "seq": 2, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_frame]]},
        {"kind": "close"},
    ]
    conn = SimpleNamespace(recv=lambda: msgs.pop(0), send=sent.append)
    prod.production_worker(conn, prod.ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert sent[0] == {"kind": "ready"}
    assert sent[1] == {"kind": "error", "seq": 1, "code": "MPS_BUDGET_EXCEEDED"}
    assert sent[2]["kind"] == "result" and len(sent[2]["result"]["vectors"]) == 1
    assert emptied == [True] and seen_batch_sizes == [2, 1]


# ---------------------------------------------------------------------------
# 5. End-to-end pipelined indexing: >quota archive, determinism, MPS fallback,
#    overlap, producer error propagation, and clean cancellation
# ---------------------------------------------------------------------------


def test_pipelined_exceeding_cache_quota_matches_sequential_manifest_byte_for_byte(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=True)
    quota = 3 * prod.FRAME_LIMIT
    assert sum(len(b) for fl in frames_by_sha.values() for b in fl) > quota

    decode_double = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    fixed_rev = str(uuid.uuid4())
    seq_stage = tmp_path / "seq_stage"
    seq_stage.mkdir(mode=0o700)
    seq_spec, _ = prod.prepare_library(root, inventory, seq_stage)
    seq_identity = build_video_identity(replace(seq_spec, revision_id=fixed_rev))

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=quota)
    pipe_spec, pipe_units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    pipe_identity = build_video_identity(replace(pipe_spec, revision_id=fixed_rev))
    assert pipe_identity.video_generation_id == seq_identity.video_generation_id
    assert pipe_identity.immutable_manifest_sha256 == seq_identity.immutable_manifest_sha256
    assert pipe_identity.expected_coverage == seq_identity.expected_coverage

    guardian = _StubGuardian()
    jobs, job_id, index_dir = _run_controller_job(
        tmp_path, guardian, (root, inventory, pipe_identity, pipe_units),
        {"batch_size": MAX_INDEX_WINDOWS_PER_BATCH, "frame_cache": cache, "decode_fn": decode_double},
    )
    try:
        manifest = publish(index_dir, root, inventory, jobs, job_id, pipe_identity, expected_current=None)
        assert reopen(index_dir, root.library_id) == manifest
    finally:
        jobs.close()
    assert cache.total_bytes() <= quota and cache.evictions >= 1


def test_pipelined_mps_budget_fallback_retries_at_batch_size_one_and_records_diagnostics(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    first_sha = inventory.entries[0].sha256
    frames_by_sha[first_sha] = [_make_png((32, 32), (i, i * 2, i * 3)) for i in range(16)]
    decode_double = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    failed_once = {"done": False}

    def _fail_first_multi(count: int) -> None:
        if not failed_once["done"] and count > 1:
            failed_once["done"] = True
            from vip_fvs.personal_model_guardian import GuardianError
            raise GuardianError("MPS_BUDGET_EXCEEDED")

    guardian = _StubGuardian(_fail_first_multi)
    diagnostics: dict[str, int] = {}
    jobs, job_id, _ = _run_controller_job(
        tmp_path, guardian, (root, inventory, identity, units),
        {
            "batch_size": MAX_INDEX_WINDOWS_PER_BATCH, "frame_cache": cache,
            "decode_fn": decode_double, "diagnostics": diagnostics,
        },
    )
    try:
        assert jobs.get(job_id).state == "COMPLETE"
        assert guardian.batch_sizes[0] == 4
        assert guardian.batch_sizes[1:] == [1] * len(units)
        assert diagnostics["mps_budget_retries"] == 1
    finally:
        jobs.close()


def test_mid_prepare_cancel_and_resume_reuses_cached_frames(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    calls: list[str] = []
    committed: set[str] = set()
    monkeypatch.setattr(prod, "decode_windows", _synthetic_decode_factory(frames_by_sha, calls=calls))

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    with pytest.raises(InterruptedError):
        prod.prepare_library(
            root, inventory, cache.root,
            cancelled=lambda: len(committed) >= 2,
            preview_sink=lambda *, entry, **_: committed.add(entry.sha256),
            frame_cache=cache,
        )
    assert len(calls) == 2

    _, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert len(calls) == 4 and cache.hits >= 2 and len(units) == 4


def test_producer_and_consumer_overlap_concurrently(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    decode_ok = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_ok)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    for entry in inventory.entries:
        cache.invalidate_corrupt_bundle(entry.sha256, prod.SAMPLING, prod.FRAME_PROFILE)

    in_embed = threading.Event()
    overlap_observed = threading.Event()

    def _overlapping_decode(*args, **kwargs):
        if in_embed.is_set():
            overlap_observed.set()
        return decode_ok(*args, **kwargs)

    def _slow_embed(_count: int) -> None:
        in_embed.set()
        try:
            time.sleep(0.06)
        finally:
            in_embed.clear()

    jobs, _, _ = _run_controller_job(
        tmp_path, _StubGuardian(_slow_embed), (root, inventory, identity, units),
        {"frame_cache": cache, "decode_fn": _overlapping_decode},
    )
    jobs.close()
    assert overlap_observed.is_set(), "producer decode did not overlap with consumer embed"


@pytest.mark.parametrize("error_code", [
    "DECODE_FAILED",
    "DECODE_TIMEOUT",
    "SOURCE_REVISION_CHANGED",
    "UNVERIFIED_NATIVE_TIMING",
])
def test_producer_errors_propagate_and_transition_job_to_failed(tmp_path: Path, monkeypatch, error_code: str):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=2, noisy=False)
    monkeypatch.setattr(prod, "decode_windows", _synthetic_decode_factory(frames_by_sha))

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    second_sha = inventory.entries[1].sha256
    cache.invalidate_corrupt_bundle(second_sha, prod.SAMPLING, prod.FRAME_PROFILE)

    exc = TimeoutError("DECODE_TIMEOUT") if error_code == "DECODE_TIMEOUT" else ValueError(error_code)
    decode_fail = _synthetic_decode_factory(frames_by_sha, fail_on={second_sha: exc})
    with pytest.raises((ValueError, TimeoutError), match=error_code):
        _run_controller_job(
            tmp_path, _StubGuardian(), (root, inventory, identity, units),
            {"frame_cache": cache, "decode_fn": decode_fail, "finish": False},
        )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        failed = jobs.latest(root.library_id)
        assert failed is not None and failed.state == "FAILED" and failed.error_code == error_code
    finally:
        jobs.close()


def test_producer_consumer_cancellation_stops_both_cleanly(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    monkeypatch.setattr(prod, "decode_windows", _synthetic_decode_factory(frames_by_sha))

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    for entry in inventory.entries:
        cache.invalidate_corrupt_bundle(entry.sha256, prod.SAMPLING, prod.FRAME_PROFILE)

    cancel_flag = {"cancelled": False}
    guardian = _StubGuardian(lambda _n: cancel_flag.__setitem__("cancelled", True))
    decode_slow = _synthetic_decode_factory(frames_by_sha, delay_s=0.05)

    with pytest.raises(IndexingCancelled):
        _run_controller_job(
            tmp_path, guardian, (root, inventory, identity, units),
            {
                "cancellation_requested": lambda: cancel_flag["cancelled"],
                "frame_cache": cache, "decode_fn": decode_slow, "finish": False,
            },
        )
    assert [t for t in threading.enumerate() if t.name.startswith("vip-decode-producer-")] == []
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        latest = jobs.latest(root.library_id)
        assert latest is not None and latest.state == "INTERRUPTED_UNCERTAIN"
    finally:
        jobs.close()
