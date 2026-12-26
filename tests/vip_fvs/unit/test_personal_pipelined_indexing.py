"""Unit and integration tests for RC03 pipelined indexing, persistent frame cache,
O(1) checkpoints, single-pass PNG decode, and bounded multi-window IPC with MPS fallback.
"""
from __future__ import annotations

from dataclasses import replace
import base64
import hashlib
import io
import os
from pathlib import Path
import stat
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
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ordered_video_window_fingerprint,
)
from vip_fvs.personal_frame_cache import FrameStagingCache
from vip_fvs.personal_library_indexing import (
    IndexingCancelled,
    MAX_INDEX_WINDOWS_PER_BATCH,
    VideoWindowUnit,
    execute_video_index_job,
    finish_video_index_job,
    live_index_execution,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobHeader, JobStore
from vip_fvs.personal_library_publication import publish, reopen
from vip_fvs.personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError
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


def _synthetic_decode_factory(frame_bytes_by_sha: dict[str, list[bytes]], *, calls: list[str] | None = None,
                              delay_s: float = 0.0, fail_on: dict[str, Exception] | None = None):
    """Deterministic decode_windows double that stages real RGB8 PNGs without requiring ffmpeg."""
    def _decode(root, entry, stage: Path, cancelled=lambda: False, *, frame_cache=None):
        if cancelled():
            raise InterruptedError
        if calls is not None:
            calls.append(entry.sha256)
        if delay_s > 0:
            deadline = time.monotonic() + delay_s
            while time.monotonic() < deadline:
                if cancelled():
                    raise InterruptedError
                time.sleep(0.005)
        if fail_on and entry.sha256 in fail_on:
            raise fail_on[entry.sha256]
        raw_frames = frame_bytes_by_sha[entry.sha256]
        pinned: list[str] = []
        frames: list[OrderedVideoFrame] = []
        try:
            for idx, raw in enumerate(raw_frames):
                if cancelled():
                    raise InterruptedError
                digest = hashlib.sha256(raw).hexdigest()
                if frame_cache is not None:
                    staged = frame_cache.stage_frame_bytes(raw, digest, pin=True, cancelled=cancelled)
                    pinned.append(digest)
                else:
                    target = stage / digest
                    if not target.exists():
                        with target.open("xb") as out:
                            out.write(raw)
                    staged = prod.StagedFrame(target, digest)
                    staged.read()
                frames.append(OrderedVideoFrame(f"0-{idx * 2000}", idx * 2000, digest, staged))
        finally:
            if frame_cache is not None and pinned:
                frame_cache.unpin_frames(pinned)
        windows = []
        for i in range(0, len(frames), 4):
            start_pts = frames[i].pts
            end_pts = frames[i + 4].pts if i + 4 < len(frames) else frames[-1].pts + 2000
            windows.append(OrderedVideoWindow(
                entry.sha256, 0, start_pts, end_pts, 1, 1000,
                prod.CONSTRUCTION, prod.SAMPLING, 1, tuple(frames[i:i + 4]),
            ))
        return tuple(windows)
    return _decode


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
    # Each noisy 512x512 PNG is ~780 KB; quota = 2 MiB fits 2 frames, evicts LRU on 3rd.
    frame_a = _make_png((512, 512), (1, 0, 0), noisy=True)
    frame_b = _make_png((512, 512), (2, 0, 0), noisy=True)
    frame_c = _make_png((512, 512), (3, 0, 0), noisy=True)
    assert len(frame_a) > 500_000

    quota = 2 * prod.FRAME_LIMIT  # 2 MiB
    cache = FrameStagingCache(cache_dir, max_bytes=quota)

    def _put(src_sha: str, data: bytes) -> None:
        d = hashlib.sha256(data).hexdigest()
        staged = cache.stage_frame_bytes(data, d, pin=True)
        try:
            win = OrderedVideoWindow(
                src_sha, 0, 0, 2000, 1, 1000, prod.CONSTRUCTION, prod.SAMPLING, 1,
                (OrderedVideoFrame("0-0", 0, d, staged),),
            )
            cache.store_bundle(src_sha, prod.SAMPLING, prod.FRAME_PROFILE, (win,), committed=True)
        finally:
            cache.unpin_frames((d,))

    sha_a, sha_b, sha_c = "a" * 64, "b" * 64, "c" * 64
    _put(sha_a, frame_a)
    _put(sha_b, frame_b)
    assert cache.total_bytes() <= quota
    # Touch sha_a so sha_b becomes LRU
    assert cache.load_bundle(sha_a, prod.SAMPLING, prod.FRAME_PROFILE) is not None
    # Insert sha_c -> must evict LRU (sha_b), keeping sha_a and sha_c within quota
    _put(sha_c, frame_c)
    assert cache.total_bytes() <= quota
    assert cache.evictions >= 1
    assert cache.load_bundle(sha_b, prod.SAMPLING, prod.FRAME_PROFILE) is None
    assert cache.load_bundle(sha_a, prod.SAMPLING, prod.FRAME_PROFILE) is not None
    assert cache.load_bundle(sha_c, prod.SAMPLING, prod.FRAME_PROFILE) is not None

    # Reopen cache across restart: persisted bundles remain verified cache hits
    reopened = FrameStagingCache(cache_dir, max_bytes=quota)
    assert reopened.load_bundle(sha_a, prod.SAMPLING, prod.FRAME_PROFILE) is not None
    assert reopened.load_bundle(sha_c, prod.SAMPLING, prod.FRAME_PROFILE) is not None


def test_frame_cache_rejects_symlinks_and_recovers_corrupt_frames(tmp_path: Path, monkeypatch):
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    clip = source_dir / "clip.mp4"
    clip.write_bytes(b"video-content-1")
    root = InventoryRoot.create(source_dir, "lib_" + "1" * 32)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]

    png_bytes = _make_png((32, 32), (9, 8, 7))
    calls: list[str] = []
    decode_double = _synthetic_decode_factory({entry.sha256: [png_bytes]}, calls=calls)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=2 * prod.FRAME_LIMIT)
    spec1, units1 = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert calls == [entry.sha256]

    # Second prepare is a cache hit (0 extra decodes)
    spec2, units2 = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert calls == [entry.sha256]
    fixed_rev = str(uuid.uuid4())
    assert (build_video_identity(replace(spec1, revision_id=fixed_rev)).immutable_manifest_sha256
            == build_video_identity(replace(spec2, revision_id=fixed_rev)).immutable_manifest_sha256)

    # Corrupt frame bytes -> StagedFrame.read fails closed with STAGING_DIGEST_MISMATCH,
    # and prepare_library safely invalidates and re-decodes.
    frame_path = units1[0].window.frames[0].payload.path
    frame_path.write_bytes(b"corrupted-bytes")
    with pytest.raises(ValueError, match="STAGING_DIGEST_MISMATCH"):
        units1[0].window.frames[0].payload.read()
    with pytest.raises(ValueError, match="STAGING_DIGEST_MISMATCH"):
        cache.load_bundle(entry.sha256, prod.SAMPLING, prod.FRAME_PROFILE)
    spec3, _ = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert len(calls) == 2
    assert (build_video_identity(replace(spec3, revision_id=fixed_rev)).immutable_manifest_sha256
            == build_video_identity(replace(spec1, revision_id=fixed_rev)).immutable_manifest_sha256)

    # Symlink injection into frame cache -> fails closed with INVALID_STAGING_FILE (no silent re-decode)
    outside = tmp_path / "outside.bin"
    outside.write_bytes(png_bytes)
    frame_path.unlink()
    frame_path.symlink_to(outside)
    with pytest.raises(ValueError, match="INVALID_STAGING_FILE"):
        units1[0].window.frames[0].payload.read()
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
            assert header.state == "RUNNING"
            assert header.execution_id == "exec-o1"
            assert store.checkpoint_unit(job.job_id, uid, artifact_ref=f"ref-{uid}") is True
        # Idempotent re-checkpoint returns False
        assert store.checkpoint_unit(job.job_id, unit_ids[0], artifact_ref=f"ref-{unit_ids[0]}") is False
    finally:
        store._db.set_trace_callback(None)

    # Zero O(W) ORDER BY scans of job_checkpoints occurred during the 40-unit loop!
    full_scans = [q for q in queries if "ORDER BY unit_id" in q or "count(*)" in q.lower()]
    assert full_scans == []

    final = store.get(job.job_id)
    assert final.completed_units == 40
    assert final.completed_unit_ids == unit_ids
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

    # Corrupt zlib bytes with valid CRC still fail closed with INVALID_PIXELS
    pos = good.index(b"IDAT") - 4
    import struct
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

    # Prevalidated request skips pixel decompression (uses validate_png_structure only)
    req_fast = Request(
        request_id=str(uuid.uuid4()), client_id="index", release=release,
        operation=Operation.EMBED_VIDEOS, deadline_monotonic_ns=10**17,
        cancellation_capability="a" * 64, video_payloads=((b64,), (b64,)),
        skip_pixel_validation=True,
    )
    assert len(req_fast.video_payloads) == 2
    assert parse_calls == 0

    # Non-prevalidated request still runs parse_png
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


def test_worker_infer_supports_four_window_microbatch_and_mps_budget_recovery(tmp_path: Path, monkeypatch):
    seen_batch_sizes: list[int] = []

    class FakeEncoder:
        def encode(self, inputs, **options):
            seen_batch_sizes.append(len(inputs))
            if len(inputs) > 1:
                raise MemoryError("MPS_BUDGET_EXCEEDED")
            return np.ones((len(inputs), 768), dtype=np.float32)

    b64_frame = base64.b64encode(_make_png((32, 32), (5, 6, 7))).decode("ascii")
    # Direct infer with 4 windows succeeds when encoder allows it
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

    # production_worker catches MemoryError("MPS_BUDGET_EXCEEDED"), empties cache, stays alive
    emptied = []
    fake_mps = SimpleNamespace(
        recommended_max_memory=lambda: 12 << 30,
        set_per_process_memory_fraction=lambda _f: None,
        current_allocated_memory=lambda: 1 << 30,
        driver_allocated_memory=lambda: 2 << 30,
        synchronize=lambda: None,
        empty_cache=lambda: emptied.append(True),
    )
    monkeypatch.setattr(prod, "open_encoder", lambda _cfg: FakeEncoder())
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
         "video_payloads": [[b64_frame], [b64_frame]]},
        {"protocol_version": 1, "seq": 2, "operation": "EMBED_VIDEOS", "texts": [],
         "video_payloads": [[b64_frame]]},
        {"kind": "close"},
    ])
    prod.production_worker(conn, prod.ProductionConfig("PERSONAL_LOCAL", tmp_path))
    assert conn.sent[0] == {"kind": "ready"}
    assert conn.sent[1] == {"kind": "error", "seq": 1, "code": "MPS_BUDGET_EXCEEDED"}
    assert conn.sent[2]["kind"] == "result" and len(conn.sent[2]["result"]["vectors"]) == 1
    assert emptied == [True]
    assert seen_batch_sizes == [2, 1]


# ---------------------------------------------------------------------------
# 5. End-to-end pipelined indexing: >quota archive, determinism, MPS fallback,
#    overlap, producer error propagation, and clean cancellation
# ---------------------------------------------------------------------------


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
    inventory = scan_inventory(root)
    return root, inventory, frame_bytes_by_sha


def test_pipelined_exceeding_cache_quota_matches_sequential_manifest_byte_for_byte(tmp_path: Path, monkeypatch):
    # 4 videos x 2 noisy 512x512 frames (~6.2 MiB total) under a strict 3 MiB cache quota!
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=True)
    total_raw_bytes = sum(len(b) for fl in frames_by_sha.values() for b in fl)
    quota = 3 * prod.FRAME_LIMIT  # 3 MiB < ~6.2 MiB total
    assert total_raw_bytes > quota

    decode_double = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    # Sequential baseline (unbounded temp stage)
    fixed_rev = str(uuid.uuid4())
    seq_stage = tmp_path / "seq_stage"
    seq_stage.mkdir(mode=0o700)
    seq_spec, _ = prod.prepare_library(root, inventory, seq_stage)
    seq_identity = build_video_identity(replace(seq_spec, revision_id=fixed_rev))

    # Pipelined with bounded persistent cache strictly below total library frame size
    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=quota)
    pipe_spec, pipe_units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert cache.total_bytes() <= quota
    pipe_identity = build_video_identity(replace(pipe_spec, revision_id=fixed_rev))

    # Byte-for-byte determinism of manifest & expected_coverage
    assert pipe_identity.video_generation_id == seq_identity.video_generation_id
    assert pipe_identity.immutable_manifest_sha256 == seq_identity.immutable_manifest_sha256
    assert pipe_identity.expected_coverage == seq_identity.expected_coverage

    # Execute pipelined indexing through a real PersonalModelController + PersonalModelExecutionClient
    release = prod.production_release()
    batch_sizes_seen: list[int] = []
    mps_fail_once = {"done": False}

    class StubGuardian:
        lifecycle = "READY"

        def request(self, req, *, timeout):
            n = len(req["video_payloads"])
            batch_sizes_seen.append(n)
            if not mps_fail_once["done"] and n > 1:
                mps_fail_once["done"] = True
                from vip_fvs.personal_model_guardian import GuardianError
                raise GuardianError("MPS_BUDGET_EXCEEDED")
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in range(n)]}}

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    index_dir = tmp_path / "index"
    paths = video_revision_paths(index_dir, pipe_identity.video_generation_id, pipe_identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in pipe_units))
    diagnostics: dict[str, int] = {}

    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, StubGuardian(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, pipe_identity, create=True) as store:
                    execute_video_index_job(
                        inventory_root=root, inventory=inventory, job_store=jobs,
                        job_id=job.job_id, execution_owner=live, video_store=store,
                        units=pipe_units, client=live.client,
                        batch_size=MAX_INDEX_WINDOWS_PER_BATCH,
                        frame_cache=cache, decode_fn=decode_double,
                        diagnostics=diagnostics,
                    )
                finish_video_index_job(paths, pipe_identity, root, inventory, jobs, job.job_id, live)
            manifest = publish(index_dir, root, inventory, jobs, job.job_id, pipe_identity, expected_current=None)
            assert reopen(index_dir, root.library_id) == manifest
        finally:
            controller.close()
            jobs.close()

    assert cache.total_bytes() <= quota
    assert cache.evictions >= 1


def test_pipelined_mps_budget_fallback_retries_at_batch_size_one_and_records_diagnostics(tmp_path: Path, monkeypatch):
    # Small PNGs so all 4 windows fit in one IPC batch (<= 4 MiB) -> triggers batch_size=4 then fallback to 1
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    # Put 4 windows under a single source so a single group has 4 windows
    first_sha = inventory.entries[0].sha256
    frames_by_sha[first_sha] = [_make_png((32, 32), (i, i * 2, i * 3)) for i in range(16)]  # 4 windows of 4 frames
    decode_double = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    release = prod.production_release()
    batch_sizes_seen: list[int] = []
    failed_once = {"done": False}

    class StubGuardian:
        lifecycle = "READY"

        def request(self, req, *, timeout):
            n = len(req["video_payloads"])
            batch_sizes_seen.append(n)
            if not failed_once["done"] and n > 1:
                failed_once["done"] = True
                from vip_fvs.personal_model_guardian import GuardianError
                raise GuardianError("MPS_BUDGET_EXCEEDED")
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in range(n)]}}

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    index_dir = tmp_path / "index"
    paths = video_revision_paths(index_dir, identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))
    diagnostics: dict[str, int] = {}

    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, StubGuardian(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(
                        inventory_root=root, inventory=inventory, job_store=jobs,
                        job_id=job.job_id, execution_owner=live, video_store=store,
                        units=units, client=live.client,
                        batch_size=MAX_INDEX_WINDOWS_PER_BATCH,
                        frame_cache=cache, decode_fn=decode_double,
                        diagnostics=diagnostics,
                    )
                finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
        finally:
            controller.close()
    assert jobs.get(job.job_id).state == "COMPLETE"
    assert batch_sizes_seen[0] == 4
    assert batch_sizes_seen[1:] == [1] * len(units)
    assert diagnostics["mps_budget_retries"] == 1
    jobs.close()


def test_mid_prepare_cancel_and_resume_reuses_cached_frames(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    calls: list[str] = []
    committed: set[str] = set()
    decode_double = _synthetic_decode_factory(frames_by_sha, calls=calls)
    monkeypatch.setattr(prod, "decode_windows", decode_double)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    # Cancel once 2 videos have been decoded AND committed to the frame cache
    with pytest.raises(InterruptedError):
        prod.prepare_library(
            root, inventory, cache.root,
            cancelled=lambda: len(committed) >= 2,
            preview_sink=lambda *, entry, **_: committed.add(entry.sha256),
            frame_cache=cache,
        )
    assert len(calls) == 2

    # Resume: first 2 videos are cache hits, only remaining 2 are decoded!
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    assert len(calls) == 4  # total across both runs == 4 (no re-decode of the first 2!)
    assert cache.hits >= 2
    assert len(units) == 4


def test_producer_and_consumer_overlap_concurrently(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    decode_ok = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_ok)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    # Evict all bundles so producer must decode each source during execute_video_index_job
    for e in inventory.entries:
        cache.invalidate_corrupt_bundle(e.sha256, prod.SAMPLING, prod.FRAME_PROFILE)

    in_embed = threading.Event()
    overlap_observed = threading.Event()

    def _overlapping_decode(*args, **kwargs):
        if in_embed.is_set():
            overlap_observed.set()
        return decode_ok(*args, **kwargs)

    class SlowStubGuardian:
        lifecycle = "READY"

        def request(self, req, *, timeout):
            in_embed.set()
            try:
                time.sleep(0.06)
            finally:
                in_embed.clear()
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in req["video_payloads"]]}}

    release = prod.production_release()
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))

    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, SlowStubGuardian(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(
                        inventory_root=root, inventory=inventory, job_store=jobs,
                        job_id=job.job_id, execution_owner=live, video_store=store,
                        units=units, client=live.client,
                        frame_cache=cache, decode_fn=_overlapping_decode,
                    )
                finish_video_index_job(paths, identity, root, inventory, jobs, job.job_id, live)
        finally:
            controller.close()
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
    decode_ok = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_ok)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)

    # Evict second source so producer must decode it during execute_video_index_job
    second_sha = inventory.entries[1].sha256
    cache.invalidate_corrupt_bundle(second_sha, prod.SAMPLING, prod.FRAME_PROFILE)

    exc = TimeoutError("DECODE_TIMEOUT") if error_code == "DECODE_TIMEOUT" else ValueError(error_code)
    decode_fail = _synthetic_decode_factory(frames_by_sha, fail_on={second_sha: exc})
    release = prod.production_release()

    class StubGuardian:
        lifecycle = "READY"

        def request(self, req, *, timeout):
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in req["video_payloads"]]}}

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))

    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, StubGuardian(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    with pytest.raises((ValueError, TimeoutError), match=error_code):
                        execute_video_index_job(
                            inventory_root=root, inventory=inventory, job_store=jobs,
                            job_id=job.job_id, execution_owner=live, video_store=store,
                            units=units, client=live.client,
                            frame_cache=cache, decode_fn=decode_fail,
                        )
        finally:
            controller.close()

    failed = jobs.get(job.job_id)
    assert failed.state == "FAILED"
    assert failed.error_code == error_code
    jobs.close()


def test_producer_consumer_cancellation_stops_both_cleanly(tmp_path: Path, monkeypatch):
    root, inventory, frames_by_sha = _build_multi_video_library(tmp_path, count=4, noisy=False)
    decode_ok = _synthetic_decode_factory(frames_by_sha)
    monkeypatch.setattr(prod, "decode_windows", decode_ok)

    cache = FrameStagingCache(tmp_path / "frame_cache", max_bytes=4 * prod.FRAME_LIMIT)
    spec, units = prod.prepare_library(root, inventory, cache.root, frame_cache=cache)
    identity = build_video_identity(spec)
    # Clear cache so producer decodes slowly
    for e in inventory.entries:
        cache.invalidate_corrupt_bundle(e.sha256, prod.SAMPLING, prod.FRAME_PROFILE)

    cancel_flag = {"cancelled": False}
    embed_calls = 0

    class StubGuardian:
        lifecycle = "READY"

        def request(self, req, *, timeout):
            nonlocal embed_calls
            embed_calls += 1
            cancel_flag["cancelled"] = True
            return {"kind": "result", "result": {"vectors": [[1.0] + [0.0] * 767 for _ in req["video_payloads"]]}}

    decode_slow = _synthetic_decode_factory(frames_by_sha, delay_s=0.05)
    release = prod.production_release()
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    paths = video_revision_paths(tmp_path / "index", identity.video_generation_id, identity.video_revision_id)
    job = jobs.create_job(root.library_id, unit_ids=tuple(u.fingerprint for u in units))

    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        sock = Path(td) / "owner.sock"
        controller = PersonalModelController(sock, StubGuardian(), release)
        try:
            with live_index_execution(jobs, job.job_id, sock, release) as live:
                with open_video_revision(paths, identity, create=True) as store:
                    with pytest.raises(IndexingCancelled):
                        execute_video_index_job(
                            inventory_root=root, inventory=inventory, job_store=jobs,
                            job_id=job.job_id, execution_owner=live, video_store=store,
                            units=units, client=live.client,
                            cancellation_requested=lambda: cancel_flag["cancelled"],
                            frame_cache=cache, decode_fn=decode_slow,
                        )
                # Producer thread must already be stopped before we return
                alive_producers = [t for t in threading.enumerate() if t.name.startswith("vip-decode-producer-")]
                assert alive_producers == []
                jobs.transition(job.job_id, "CANCELLING")
                class StoppedOwner:
                    def inspect(self, jid, eid):
                        return ExecutionObservation((jid, eid) == (job.job_id, live.execution_id), jid, eid, running=False)
                cancelled = jobs.complete_cancellation(job.job_id, StoppedOwner())
                assert cancelled.state == "CANCELLED"
        finally:
            controller.close()
            jobs.close()
