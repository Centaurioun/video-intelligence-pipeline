"""Tests for intra-video chunked checkpoints, raw RGB streaming, and bounded concurrency.

Covers Rank 2 assessment (daee2c88-2635-4db7-98fb-1f48dcd8bd3e) requirements:
- Fault-injection mid-video interrupt & resume with bit-for-bit parity
- Fail-closed checkpoint corruption detection (vectors, space_id, source_sha256, thumbs, PTS seam)
- Staging disk quota and TTL/orphan cleanup
- VFR chunk-boundary PTS parity and round-trip validation
- Single ffprobe call per source (no duplicate probe_stream)
- Configurable batch_size, in-memory PIL embedding, and removal of per-batch torch.mps.synchronize()
- Bounded multi-worker decode (decode_workers > 1, embed_workers = 1) deterministic commit ordering
- Unified-memory RSS watermark backpressure gate
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

import persistent_local_index.embedding as embedding_module
import persistent_local_index.indexer as indexer_module
import persistent_local_index.media as media_module
import persistent_local_index.siglip2_native as siglip2_module
from persistent_local_index.checkpoints import (
    CheckpointIntegrityError,
    CheckpointPolicy,
    chunk_checkpoint_dir,
    cleanup_staging_checkpoints,
    source_checkpoint_dir,
)
from persistent_local_index.indexer import (
    ArchiveConcurrencyProfile,
    MemoryWatermarkGate,
    index_inputs,
    index_one_source,
)
from persistent_local_index.media import (
    partition_time_windows,
    probe_stream,
    sample_one_pass,
    sha256_file,
    stream_sampled_frames,
)
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_image_embedder,
    make_semantic_space,
    make_spec,
    requires_ffmpeg,
    synth_video,
)


def _pil_image_embedder():
    """Deterministic fake embedder that accepts in-memory PIL.Image objects."""
    calls: list[int] = []
    thread_ids: list[int] = []

    def embedder(images, *, batch_size: int | None = None) -> np.ndarray:
        calls.append(len(images))
        thread_ids.append(threading.get_ident())
        rows = []
        for img in images:
            digest = hashlib.sha256(img.convert("RGB").tobytes()).hexdigest()
            rows.append(deterministic_vector(digest))
        return np.stack(rows).astype(np.float32)

    embedder._accepts_pil_images = True  # type: ignore[attr-defined]
    embedder.calls = calls  # type: ignore[attr-defined]
    embedder.thread_ids = thread_ids  # type: ignore[attr-defined]
    return embedder


def _sample_rows(generation):
    conn = connect_db(generation)
    try:
        return [
            tuple(row)
            for row in conn.execute(
                "SELECT row_id, source_sha256, stream_index, pts, timebase_num, "
                "timebase_den, pts_time, timestamp_human, thumbnail_relpath, active "
                "FROM samples ORDER BY row_id"
            ).fetchall()
        ]
    finally:
        conn.close()


# --------------------------------------------------------------------------
# 1. Fault-injection resume & bit-for-bit parity
# --------------------------------------------------------------------------


@requires_ffmpeg
def test_mid_video_interrupt_reuses_completed_chunks_and_matches_uninterrupted_bit_for_bit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "long.mp4", colour="red", seconds=15.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    profile = ArchiveConcurrencyProfile(
        decode_workers=1,
        embed_workers=1,
        chunk_duration_seconds=5.0,
        batch_size=4,
    )

    # Baseline uninterrupted run
    baseline_root = tmp_path / "baseline"
    baseline_embedder = _pil_image_embedder()
    baseline_summary = index_inputs(
        video, baseline_root, spec, baseline_embedder, concurrency_profile=profile
    )
    assert baseline_summary.indexed == 1
    assert len(baseline_embedder.calls) == 3  # 3 chunks: [0,5), [5,10), [10,inf)
    baseline_gen = open_or_create_generation(baseline_root, spec)

    # Interrupted run: fail right after chunk 0 completes
    resumed_root = tmp_path / "resumed"
    first_embedder = _pil_image_embedder()

    def interrupt_after_chunk_0(chunk_index: int, _ckpt) -> None:
        if chunk_index == 0:
            raise RuntimeError("SIMULATED_MID_VIDEO_INTERRUPT")

    failed_summary = index_inputs(
        video,
        resumed_root,
        spec,
        first_embedder,
        concurrency_profile=profile,
        on_chunk_complete=interrupt_after_chunk_0,
    )
    assert failed_summary.failed == 1
    assert failed_summary.indexed == 0
    assert len(first_embedder.calls) == 1

    resumed_gen = open_or_create_generation(resumed_root, spec)
    conn = connect_db(resumed_gen)
    try:
        assert read_committed_counts(conn) == (0, 0)
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
    finally:
        conn.close()
    assert resumed_gen.vectors.stat().st_size == 0

    source_sha = sha256_file(video)
    ckpt0 = chunk_checkpoint_dir(resumed_gen, source_sha, spec.space_id, 0)
    assert (ckpt0 / "chunk_manifest.json").is_file()
    assert (ckpt0 / "vectors.f32").is_file()

    # Resume: spy on stream_sampled_frames to confirm chunk 0 is NOT re-decoded
    decoded_chunk_indices: list[int] = []
    real_stream = indexer_module.stream_sampled_frames

    def spy_stream(*args, **kwargs):
        window = kwargs.get("window")
        if window is not None:
            decoded_chunk_indices.append(window.chunk_index)
        return real_stream(*args, **kwargs)

    monkeypatch.setattr(indexer_module, "stream_sampled_frames", spy_stream)
    resume_embedder = _pil_image_embedder()
    resumed_summary = index_inputs(
        video, resumed_root, spec, resume_embedder, concurrency_profile=profile
    )

    assert resumed_summary.indexed == 1
    assert resumed_summary.failed == 0
    assert decoded_chunk_indices == [1, 2], "chunk 0 must be reused without re-decoding"
    assert len(resume_embedder.calls) == 2, "chunk 0 must be reused without re-embedding"

    # Bit-for-bit parity on vectors.f32 and SQLite rows
    assert resumed_gen.vectors.read_bytes() == baseline_gen.vectors.read_bytes()
    assert _sample_rows(resumed_gen) == _sample_rows(baseline_gen)
    # Staging checkpoints are purged on completion
    assert [p for p in resumed_gen.staging.rglob("*") if p.is_file()] == []


# --------------------------------------------------------------------------
# 2. Checkpoint corruption / tampering fails closed
# --------------------------------------------------------------------------


@requires_ffmpeg
@pytest.mark.parametrize(
    "tamper_kind,expected_error",
    [
        ("vectors", "CHECKPOINT_VECTOR_DIGEST_MISMATCH"),
        ("space_id", "CHECKPOINT_SPACE_ID_MISMATCH"),
        ("source_sha256", "CHECKPOINT_SOURCE_SHA256_MISMATCH"),
        ("thumbnail", "CHECKPOINT_THUMBNAIL_DIGEST_MISMATCH"),
    ],
)
def test_corrupted_or_mismatched_checkpoint_fails_closed(
    tmp_path: Path, tamper_kind: str, expected_error: str
):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=12.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    profile = ArchiveConcurrencyProfile(chunk_duration_seconds=5.0)
    index_root = tmp_path / "idx"

    # Interrupt after chunk 0 so a real checkpoint exists
    summary = index_inputs(
        video,
        index_root,
        spec,
        _pil_image_embedder(),
        concurrency_profile=profile,
        on_chunk_complete=lambda idx, _c: (_ for _ in ()).throw(RuntimeError("STOP")) if idx == 0 else None,
    )
    assert summary.failed == 1

    gen = open_or_create_generation(index_root, spec)
    source_sha = sha256_file(video)
    ckpt0 = chunk_checkpoint_dir(gen, source_sha, spec.space_id, 0)
    manifest_path = ckpt0 / "chunk_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if tamper_kind == "vectors":
        vec_path = ckpt0 / "vectors.f32"
        data = bytearray(vec_path.read_bytes())
        data[0] ^= 0xFF
        vec_path.write_bytes(bytes(data))
    elif tamper_kind == "space_id":
        manifest["space_id"] = "tampered-space-id"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    elif tamper_kind == "source_sha256":
        manifest["source_sha256"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    elif tamper_kind == "thumbnail":
        thumb = ckpt0 / manifest["samples"][0]["thumbnail_relpath"]
        thumb.write_bytes(thumb.read_bytes() + b"corrupt")

    resumed = index_inputs(
        video, index_root, spec, _pil_image_embedder(), concurrency_profile=profile
    )
    assert resumed.failed == 1
    assert resumed.indexed == 0
    assert expected_error in (resumed.results[0].error or "")
    conn = connect_db(gen)
    try:
        assert read_committed_counts(conn) == (0, 0)
    finally:
        conn.close()


@requires_ffmpeg
def test_non_monotonic_pts_across_chunk_seam_fails_closed(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=15.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    profile = ArchiveConcurrencyProfile(chunk_duration_seconds=5.0)
    index_root = tmp_path / "idx"

    # Interrupt after chunk 1 so both chunk 0 and chunk 1 checkpoints exist
    summary = index_inputs(
        video,
        index_root,
        spec,
        _pil_image_embedder(),
        concurrency_profile=profile,
        on_chunk_complete=lambda idx, _c: (_ for _ in ()).throw(RuntimeError("STOP")) if idx == 1 else None,
    )
    assert summary.failed == 1

    gen = open_or_create_generation(index_root, spec)
    source_sha = sha256_file(video)
    ckpt1 = chunk_checkpoint_dir(gen, source_sha, spec.space_id, 1)
    manifest_path = ckpt1 / "chunk_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    # Set chunk 1's first sample PTS to 0 (<= chunk 0's last PTS)
    manifest["samples"][0]["pts"] = 0
    manifest["samples"][0]["pts_time"] = 0.0
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    resumed = index_inputs(
        video, index_root, spec, _pil_image_embedder(), concurrency_profile=profile
    )
    assert resumed.failed == 1
    assert "CHECKPOINT_PTS_NON_MONOTONIC" in (resumed.results[0].error or "")


# --------------------------------------------------------------------------
# 3. Staging disk quota & TTL / orphan cleanup
# --------------------------------------------------------------------------


@requires_ffmpeg
def test_staging_disk_quota_fails_closed_when_exceeded(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=10.0, fps=10)
    spec = make_spec()
    profile = ArchiveConcurrencyProfile(
        chunk_duration_seconds=5.0,
        max_staging_bytes=128,  # impossibly small quota
    )
    summary = index_inputs(
        video, tmp_path / "idx", spec, _pil_image_embedder(), concurrency_profile=profile
    )
    assert summary.failed == 1
    assert "STAGING_QUOTA_EXCEEDED" in (summary.results[0].error or "")


@requires_ffmpeg
def test_cleanup_staging_checkpoints_purges_expired_and_orphaned_dirs(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=12.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    profile = ArchiveConcurrencyProfile(chunk_duration_seconds=5.0)
    index_root = tmp_path / "idx"

    index_inputs(
        video,
        index_root,
        spec,
        _pil_image_embedder(),
        concurrency_profile=profile,
        on_chunk_complete=lambda idx, _c: (_ for _ in ()).throw(RuntimeError("STOP")) if idx == 0 else None,
    )
    gen = open_or_create_generation(index_root, spec)
    source_sha = sha256_file(video)
    src_dir = source_checkpoint_dir(gen, source_sha, spec.space_id)
    orphan = src_dir / "chunk_000001.tmp-abandoned"
    orphan.mkdir(parents=True)
    (orphan / "partial.bin").write_bytes(b"stale")

    # Future epoch beyond TTL should remove both orphan and expired chunk 0
    removed = cleanup_staging_checkpoints(
        gen, ttl_seconds=60.0, now_epoch=time.time() + 120.0
    )
    assert removed >= 2
    assert not src_dir.exists()


# --------------------------------------------------------------------------
# 4. VFR chunk-boundary PTS parity & single ffprobe
# --------------------------------------------------------------------------


@requires_ffmpeg
def test_vfr_chunked_streaming_matches_single_pass_pts_exactly(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "vfr.mp4", seconds=15.0, fps=10, vfr=True)
    info = probe_stream(video)
    interval = 2.5

    single_pass = sample_one_pass(video, interval, tmp_path / "single", stream_info=info)
    windows = partition_time_windows(info.duration_seconds, 5.0)
    assert len(windows) >= 2

    chunked_frames = []
    prev_pts = None
    for window in windows:
        for frame in stream_sampled_frames(
            video,
            interval,
            stream_info=info,
            window=window,
            prev_selected_pts=prev_pts,
            max_queue_size=4,
        ):
            chunked_frames.append(frame)
            prev_pts = frame.pts

    assert [f.pts for f in chunked_frames] == [f.pts for f in single_pass]
    assert len({f.pts for f in chunked_frames}) == len(chunked_frames)
    assert [f.pts for f in chunked_frames] == sorted(f.pts for f in chunked_frames)
    for frame in chunked_frames:
        assert abs(frame.pts * frame.timebase_num / frame.timebase_den - frame.pts_time) < 1e-6


@requires_ffmpeg
def test_no_duplicate_ffprobe_calls_in_sample_one_pass_and_index_one_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=6.0, fps=10)
    ffprobe_calls: list[list[str]] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "ffprobe":
            ffprobe_calls.append(list(cmd))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy_run)

    # 1. Passing stream_info into sample_one_pass makes zero additional ffprobe calls
    info = probe_stream(video)
    assert len(ffprobe_calls) == 1
    sample_one_pass(video, 2.5, tmp_path / "stage", stream_info=info)
    assert len(ffprobe_calls) == 1, "sample_one_pass must not re-probe when stream_info is supplied"

    # 2. index_one_source probes exactly once
    ffprobe_calls.clear()
    spec = make_spec()
    gen = open_or_create_generation(tmp_path / "idx", spec)
    result = index_one_source(video, gen, spec, _pil_image_embedder())
    assert result.disposition == "INDEXED"
    assert len(ffprobe_calls) == 1, f"expected 1 ffprobe call, observed {len(ffprobe_calls)}"


# --------------------------------------------------------------------------
# 5. Configurable batch_size & no unconditional per-batch torch.mps.synchronize
# --------------------------------------------------------------------------


def test_embedding_and_siglip2_batch_size_and_no_per_batch_mps_sync(
    monkeypatch: pytest.MonkeyPatch,
):
    batch_sizes_seen: list[int] = []
    sync_calls: list[str] = []

    class _FakeTensor:
        def __init__(self, rows: int, dim: int = 768):
            self._rows = rows
            self._dim = dim

        def detach(self):
            return self

        def to(self, _device):
            return self

        def float(self):
            return self

        def numpy(self):
            return np.ones((self._rows, self._dim), dtype=np.float32)

    class _Processor:
        def __call__(self, *, images, return_tensors="pt"):
            batch_sizes_seen.append(len(images))
            return {"pixel_values": SimpleNamespace(to=lambda _d: images)}

    class _Model:
        def get_image_features(self, **kwargs):
            return SimpleNamespace(pooler_output=_FakeTensor(len(kwargs["pixel_values"])))

    monkeypatch.setattr(
        embedding_module, "_synchronize", lambda dev: sync_calls.append(f"emb:{dev}")
    )
    monkeypatch.setattr(
        siglip2_module, "_synchronize", lambda dev: sync_calls.append(f"s2:{dev}")
    )

    pil_images = [Image.new("RGB", (16, 16), (i * 20, 0, 0)) for i in range(7)]

    # 1. LocalSiglipSession via embedding.embed_images with default_batch_size=3 and device="mps"
    local_session = embedding_module.LocalSiglipSession(
        adapter=SimpleNamespace(model=_Model(), processor=_Processor()),
        device="mps",
        dimension=768,
        default_batch_size=3,
    )
    out = embedding_module.embed_images(local_session, pil_images)
    assert out.shape == (7, 768)
    assert batch_sizes_seen == [3, 3, 1]
    assert sync_calls == [], "unconditional per-batch MPS sync must be removed from embedding.py"

    # 2. AuthenticSiglip2Session with custom batch_size=4 and device="mps"
    batch_sizes_seen.clear()
    authentic_session = siglip2_module.AuthenticSiglip2Session(
        profile=None,  # type: ignore[arg-type]
        runtime_identity="test-synthetic",
        model=_Model(),
        processor=_Processor(),
        device="mps",
        model_root=Path("/tmp"),
        dimension=768,
        default_batch_size=4,
    )
    out2 = authentic_session.embed_images(pil_images)
    assert out2.shape == (7, 768)
    assert batch_sizes_seen == [4, 3]
    assert sync_calls == [], "unconditional per-batch MPS sync must be removed from siglip2_native.py"


# --------------------------------------------------------------------------
# 6. Bounded archive concurrency, deterministic commit order, RSS watermark gate
# --------------------------------------------------------------------------


def test_concurrency_profile_rejects_invalid_embed_and_decode_workers():
    with pytest.raises(ValueError, match="EMBED_WORKERS_MUST_BE_ONE"):
        ArchiveConcurrencyProfile(decode_workers=2, embed_workers=2)
    with pytest.raises(ValueError, match="INVALID_DECODE_WORKERS"):
        ArchiveConcurrencyProfile(decode_workers=0, embed_workers=1)
    with pytest.raises(ValueError, match="INVALID_DECODE_WORKERS"):
        ArchiveConcurrencyProfile(decode_workers=17, embed_workers=1)
    with pytest.raises(ValueError, match="RSS_LOW_WATERMARK_EXCEEDS_HIGH_WATERMARK"):
        ArchiveConcurrencyProfile(rss_high_watermark_bytes=100, rss_low_watermark_bytes=200)


@requires_ffmpeg
@pytest.mark.parametrize("decode_workers", [2, 4])
def test_multi_worker_decode_matches_single_worker_commit_order_and_vectors_bit_for_bit(
    tmp_path: Path, decode_workers: int
):
    import shutil

    media = tmp_path / "media"
    v1 = synth_video(media / "01_red.mp4", colour="red", seconds=8.0, fps=10)
    synth_video(media / "02_blue.mp4", colour="blue", seconds=8.0, fps=10)
    synth_video(media / "03_green.mp4", colour="green", seconds=8.0, fps=10)
    synth_video(media / "04_yellow.mp4", colour="yellow", seconds=8.0, fps=10)
    shutil.copy2(v1, media / "05_red_dup.mp4")

    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)

    # Single-worker baseline
    root_1 = tmp_path / "idx_1"
    emb_1 = _pil_image_embedder()
    sum_1 = index_inputs(
        media,
        root_1,
        spec,
        emb_1,
        concurrency_profile=ArchiveConcurrencyProfile(
            decode_workers=1, embed_workers=1, chunk_duration_seconds=5.0
        ),
    )

    # Multi-worker decode with embed_workers=1
    root_n = tmp_path / f"idx_{decode_workers}"
    emb_n = _pil_image_embedder()
    sum_n = index_inputs(
        media,
        root_n,
        spec,
        emb_n,
        concurrency_profile=ArchiveConcurrencyProfile(
            decode_workers=decode_workers, embed_workers=1, chunk_duration_seconds=5.0
        ),
    )

    assert sum_n.indexed == sum_1.indexed == 4
    assert sum_n.reused == sum_1.reused == 1
    assert sum_n.failed == 0
    assert [(r.path, r.disposition, r.row_start, r.row_end) for r in sum_n.results] == [
        (r.path, r.disposition, r.row_start, r.row_end) for r in sum_1.results
    ]
    # All embedding calls MUST run serialized on one thread (embed_workers = 1)
    assert len(set(emb_n.thread_ids)) == 1

    gen_1 = open_or_create_generation(root_1, spec)
    gen_n = open_or_create_generation(root_n, spec)
    assert gen_n.vectors.read_bytes() == gen_1.vectors.read_bytes()
    assert _sample_rows(gen_n) == _sample_rows(gen_1)


def test_memory_watermark_gate_pauses_when_rss_exceeds_high_watermark():
    readings = iter([250, 220, 150])
    current = {"value": 250}

    def rss_provider() -> int:
        try:
            current["value"] = next(readings)
        except StopIteration:
            pass
        return current["value"]

    gate = MemoryWatermarkGate(
        high_watermark_bytes=200,
        low_watermark_bytes=160,
        rss_provider=rss_provider,
        poll_interval_seconds=0.005,
        max_wait_seconds=0.2,
    )
    gate.wait_for_admission(has_other_inflight=lambda: True)
    assert gate.pause_events == 1
    assert current["value"] <= 160
