"""Tests for durable intra-video chunk checkpoints, tamper fail-closed, quota and TTL."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.indexer as indexer_module
from persistent_local_index.checkpoints import (
    chunk_checkpoint_dir,
    cleanup_staging_checkpoints,
    source_checkpoint_dir,
)
from persistent_local_index.indexer import ArchiveConcurrencyProfile, index_inputs
from persistent_local_index.media import sha256_file
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_semantic_space,
    make_spec,
    requires_ffmpeg,
    synth_video,
)


def _pil_image_embedder():
    calls: list[int] = []
    thread_ids: list[int] = []

    def embedder(images, *, batch_size: int | None = None) -> np.ndarray:
        calls.append(len(images))
        thread_ids.append(threading.get_ident())
        rows = [
            deterministic_vector(hashlib.sha256(img.convert("RGB").tobytes()).hexdigest())
            for img in images
        ]
        return np.stack(rows).astype(np.float32)

    embedder._accepts_pil_images = True  # type: ignore[attr-defined]
    embedder.calls = calls  # type: ignore[attr-defined]
    embedder.thread_ids = thread_ids  # type: ignore[attr-defined]
    return embedder


def _sample_rows(generation):
    conn = connect_db(generation)
    try:
        rows = conn.execute(
            "SELECT row_id, source_sha256, stream_index, pts, timebase_num, "
            "timebase_den, pts_time, timestamp_human, thumbnail_relpath, active "
            "FROM samples ORDER BY row_id"
        ).fetchall()
        return [tuple(row) for row in rows]
    finally:
        conn.close()


def _fail_at_chunk(target_chunk: int):
    def _hook(chunk_index: int, _ckpt) -> None:
        if chunk_index == target_chunk:
            raise RuntimeError("SIMULATED_MID_VIDEO_INTERRUPT")

    return _hook


def _assert_zero_committed(generation) -> None:
    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn) == (0, 0)
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
    finally:
        conn.close()


def _apply_tamper(ckpt_dir: Path, tamper_kind: str) -> None:
    manifest_path = ckpt_dir / "chunk_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if tamper_kind == "vectors":
        vec_path = ckpt_dir / "vectors.f32"
        data = bytearray(vec_path.read_bytes())
        data[0] ^= 0xFF
        vec_path.write_bytes(bytes(data))
        return
    if tamper_kind == "thumbnail":
        thumb = ckpt_dir / manifest["samples"][0]["thumbnail_relpath"]
        thumb.write_bytes(thumb.read_bytes() + b"corrupt")
        return
    manifest[tamper_kind] = "0" * 64 if tamper_kind == "source_sha256" else "tampered-space-id"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")


def _assert_interrupted_staging(video: Path, resumed_gen, space_id: str) -> None:
    _assert_zero_committed(resumed_gen)
    assert resumed_gen.vectors.stat().st_size == 0
    ckpt0 = chunk_checkpoint_dir(resumed_gen, sha256_file(video), space_id, 0)
    assert (ckpt0 / "chunk_manifest.json").is_file()
    assert (ckpt0 / "vectors.f32").is_file()


def _install_stream_spy(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    decoded_chunks: list[int] = []
    real_stream = indexer_module.stream_sampled_frames

    def spy_stream(*args, **kwargs):
        opts = kwargs.get("options")
        if opts is not None and opts.window is not None:
            decoded_chunks.append(opts.window.chunk_index)
        return real_stream(*args, **kwargs)

    monkeypatch.setattr(indexer_module, "stream_sampled_frames", spy_stream)
    return decoded_chunks


def _assert_parity_and_clean_staging(resumed_gen, baseline_gen) -> None:
    assert resumed_gen.vectors.read_bytes() == baseline_gen.vectors.read_bytes()
    assert _sample_rows(resumed_gen) == _sample_rows(baseline_gen)
    remaining_files = [p for p in resumed_gen.staging.rglob("*") if p.is_file()]
    assert remaining_files == []


@requires_ffmpeg
def test_mid_video_interrupt_reuses_completed_chunks_and_matches_uninterrupted_bit_for_bit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    video = synth_video(tmp_path / "media" / "long.mp4", colour="red", seconds=15.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    base_profile = ArchiveConcurrencyProfile(chunk_duration_seconds=5.0, batch_size=4)

    baseline_root = tmp_path / "baseline"
    baseline_embedder = _pil_image_embedder()
    baseline = index_inputs(video, baseline_root, spec, baseline_embedder, concurrency_profile=base_profile)
    assert (baseline.indexed, len(baseline_embedder.calls)) == (1, 3)
    baseline_gen = open_or_create_generation(baseline_root, spec)

    resumed_root = tmp_path / "resumed"
    interrupt_profile = ArchiveConcurrencyProfile(
        chunk_duration_seconds=5.0, batch_size=4, on_chunk_complete=_fail_at_chunk(0)
    )
    first_embedder = _pil_image_embedder()
    failed = index_inputs(video, resumed_root, spec, first_embedder, concurrency_profile=interrupt_profile)
    assert (failed.failed, len(first_embedder.calls)) == (1, 1)

    resumed_gen = open_or_create_generation(resumed_root, spec)
    _assert_interrupted_staging(video, resumed_gen, spec.space_id)

    decoded_chunks = _install_stream_spy(monkeypatch)
    resume_embedder = _pil_image_embedder()
    resumed = index_inputs(video, resumed_root, spec, resume_embedder, concurrency_profile=base_profile)
    assert (resumed.indexed, resumed.failed, decoded_chunks, len(resume_embedder.calls)) == (1, 0, [1, 2], 2)
    _assert_parity_and_clean_staging(resumed_gen, baseline_gen)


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
    index_root = tmp_path / "idx"
    stop_profile = ArchiveConcurrencyProfile(
        chunk_duration_seconds=5.0, on_chunk_complete=_fail_at_chunk(0)
    )
    assert index_inputs(video, index_root, spec, _pil_image_embedder(), concurrency_profile=stop_profile).failed == 1

    gen = open_or_create_generation(index_root, spec)
    ckpt0 = chunk_checkpoint_dir(gen, sha256_file(video), spec.space_id, 0)
    _apply_tamper(ckpt0, tamper_kind)

    resumed = index_inputs(
        video, index_root, spec, _pil_image_embedder(),
        concurrency_profile=ArchiveConcurrencyProfile(chunk_duration_seconds=5.0),
    )
    assert resumed.failed == 1 and expected_error in (resumed.results[0].error or "")
    _assert_zero_committed(gen)


@requires_ffmpeg
def test_non_monotonic_pts_across_chunk_seam_fails_closed(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=15.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    index_root = tmp_path / "idx"
    stop_profile = ArchiveConcurrencyProfile(
        chunk_duration_seconds=5.0, on_chunk_complete=_fail_at_chunk(1)
    )
    assert index_inputs(video, index_root, spec, _pil_image_embedder(), concurrency_profile=stop_profile).failed == 1

    gen = open_or_create_generation(index_root, spec)
    ckpt1 = chunk_checkpoint_dir(gen, sha256_file(video), spec.space_id, 1)
    manifest_path = ckpt1 / "chunk_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["samples"][0]["pts"] = 0
    manifest["samples"][0]["pts_time"] = 0.0
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    resumed = index_inputs(
        video, index_root, spec, _pil_image_embedder(),
        concurrency_profile=ArchiveConcurrencyProfile(chunk_duration_seconds=5.0),
    )
    assert resumed.failed == 1
    assert "CHECKPOINT_PTS_NON_MONOTONIC" in (resumed.results[0].error or "")


@requires_ffmpeg
def test_staging_disk_quota_fails_closed_when_exceeded(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=10.0, fps=10)
    profile = ArchiveConcurrencyProfile(chunk_duration_seconds=5.0, max_staging_bytes=128)
    summary = index_inputs(
        video, tmp_path / "idx", make_spec(), _pil_image_embedder(), concurrency_profile=profile
    )
    assert summary.failed == 1
    assert "STAGING_QUOTA_EXCEEDED" in (summary.results[0].error or "")


@requires_ffmpeg
def test_cleanup_staging_checkpoints_purges_expired_and_orphaned_dirs(tmp_path: Path):
    video = synth_video(tmp_path / "media" / "clip.mp4", seconds=12.0, fps=10)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)
    index_root = tmp_path / "idx"
    stop_profile = ArchiveConcurrencyProfile(
        chunk_duration_seconds=5.0, on_chunk_complete=_fail_at_chunk(0)
    )
    index_inputs(video, index_root, spec, _pil_image_embedder(), concurrency_profile=stop_profile)

    gen = open_or_create_generation(index_root, spec)
    src_dir = source_checkpoint_dir(gen, sha256_file(video), spec.space_id)
    orphan = src_dir / "chunk_000001.tmp-abandoned"
    orphan.mkdir(parents=True)
    (orphan / "partial.bin").write_bytes(b"stale")

    removed = cleanup_staging_checkpoints(gen, ttl_seconds=60.0, now_epoch=time.time() + 120.0)
    assert removed >= 2 and not src_dir.exists()
