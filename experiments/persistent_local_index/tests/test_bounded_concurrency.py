"""Tests for bounded multi-worker decode concurrency and RSS watermark backpressure."""
from __future__ import annotations

import hashlib
import shutil
import threading
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.concurrency import WatermarkTiming
from persistent_local_index.indexer import (
    ArchiveConcurrencyProfile,
    MemoryWatermarkGate,
    index_inputs,
)
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import connect_db, open_or_create_generation

from conftest import (  # noqa: E402
    deterministic_vector,
    make_semantic_space,
    requires_ffmpeg,
    synth_video,
)


def _pil_image_embedder():
    thread_ids: list[int] = []

    def embedder(images, *, batch_size: int | None = None) -> np.ndarray:
        thread_ids.append(threading.get_ident())
        rows = [
            deterministic_vector(hashlib.sha256(img.convert("RGB").tobytes()).hexdigest())
            for img in images
        ]
        return np.stack(rows).astype(np.float32)

    embedder._accepts_pil_images = True  # type: ignore[attr-defined]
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


def _create_media_archive(media_dir: Path) -> None:
    v1 = synth_video(media_dir / "01_red.mp4", colour="red", seconds=8.0, fps=10)
    synth_video(media_dir / "02_blue.mp4", colour="blue", seconds=8.0, fps=10)
    synth_video(media_dir / "03_green.mp4", colour="green", seconds=8.0, fps=10)
    synth_video(media_dir / "04_yellow.mp4", colour="yellow", seconds=8.0, fps=10)
    shutil.copy2(v1, media_dir / "05_red_dup.mp4")


def test_concurrency_profile_rejects_invalid_embed_and_decode_workers():
    with pytest.raises(ValueError, match="EMBED_WORKERS_MUST_BE_ONE"):
        ArchiveConcurrencyProfile(decode_workers=2, embed_workers=2)
    with pytest.raises(ValueError, match="INVALID_DECODE_WORKERS"):
        ArchiveConcurrencyProfile(decode_workers=0, embed_workers=1)
    with pytest.raises(ValueError, match="INVALID_DECODE_WORKERS"):
        ArchiveConcurrencyProfile(decode_workers=17, embed_workers=1)
    with pytest.raises(ValueError, match="RSS_LOW_WATERMARK_EXCEEDS_HIGH_WATERMARK"):
        ArchiveConcurrencyProfile(rss_high_watermark_bytes=100, rss_low_watermark_bytes=200)


def _result_order(summary) -> list[tuple[str, str, int | None, int | None]]:
    return [(r.path, r.disposition, r.row_start, r.row_end) for r in summary.results]


def _assert_bit_for_bit_parity(root_1: Path, root_n: Path, spec) -> None:
    gen_1 = open_or_create_generation(root_1, spec)
    gen_n = open_or_create_generation(root_n, spec)
    assert gen_n.vectors.read_bytes() == gen_1.vectors.read_bytes()
    assert _sample_rows(gen_n) == _sample_rows(gen_1)


@requires_ffmpeg
@pytest.mark.parametrize("decode_workers", [2, 4])
def test_multi_worker_decode_matches_single_worker_commit_order_and_vectors_bit_for_bit(
    tmp_path: Path, decode_workers: int
):
    media = tmp_path / "media"
    _create_media_archive(media)
    spec = build_generation_spec(make_semantic_space(), sampling_interval_seconds=2.5)

    root_1 = tmp_path / "idx_1"
    sum_1 = index_inputs(
        media, root_1, spec, _pil_image_embedder(),
        concurrency_profile=ArchiveConcurrencyProfile(decode_workers=1, chunk_duration_seconds=5.0),
    )

    root_n = tmp_path / f"idx_{decode_workers}"
    emb_n = _pil_image_embedder()
    sum_n = index_inputs(
        media, root_n, spec, emb_n,
        concurrency_profile=ArchiveConcurrencyProfile(decode_workers=decode_workers, chunk_duration_seconds=5.0),
    )

    assert (sum_n.indexed, sum_n.reused, sum_n.failed) == (4, 1, 0)
    assert (_result_order(sum_n), len(set(emb_n.thread_ids))) == (_result_order(sum_1), 1)
    _assert_bit_for_bit_parity(root_1, root_n, spec)


def test_memory_watermark_gate_pauses_when_rss_exceeds_high_watermark():
    readings = iter([250, 220, 150])
    current = {"value": 250}

    def rss_provider() -> int:
        current["value"] = next(readings, current["value"])
        return current["value"]

    gate = MemoryWatermarkGate(
        high_watermark_bytes=200,
        low_watermark_bytes=160,
        rss_provider=rss_provider,
        timing=WatermarkTiming(poll_interval_seconds=0.005, max_wait_seconds=0.2),
    )
    gate.wait_for_admission(has_other_inflight=lambda: True)
    assert gate.pause_events == 1
    assert current["value"] <= 160
