"""Intra-video chunk decode, embedding, checkpoint resume, and merge helpers."""
from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Sequence

import numpy as np

from persistent_local_index.checkpoints import (
    ChunkContext,
    ChunkPayload,
    LoadedChunkCheckpoint,
    load_and_verify_chunk_checkpoint,
    write_chunk_checkpoint,
)
from persistent_local_index.concurrency import (
    ArchiveConcurrencyProfile,
    MemoryWatermarkGate,
)
from persistent_local_index.embedding import embed_images as _embedding_embed_images
from persistent_local_index.media import (
    RawSampledFrame,
    StreamInfo,
    StreamOptions,
    TimeWindow,
    make_thumbnail_from_image,
    sample_one_pass as _media_sample_one_pass,
)
from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.siglip2_native import AuthenticSiglip2Session
from persistent_local_index.storage import GenerationPaths, PersistedSample


@dataclass(frozen=True)
class DecodedChunk:
    window: TimeWindow
    frames: tuple[RawSampledFrame, ...]
    samples: tuple[PersistedSample, ...]
    reused_checkpoint: LoadedChunkCheckpoint | None = None
    frame_paths: tuple[Path, ...] = ()


@dataclass(frozen=True)
class SourceDecodeRequest:
    snapshot: Path
    staging: Path
    generation: GenerationPaths
    spec: GenerationSpec
    source_sha256: str
    stream: StreamInfo
    profile: ArchiveConcurrencyProfile
    expected_stream_index: int | None = None


def _embedder_accepts_pil_images(image_embedder: object) -> bool:
    if getattr(image_embedder, "__func__", None) is AuthenticSiglip2Session.embed_images:
        return True
    if image_embedder is _embedding_embed_images:
        return True
    return bool(getattr(image_embedder, "_accepts_pil_images", False))


def _embed_pil_images(
    image_embedder: Callable, frames: Sequence[RawSampledFrame], batch_size: int
) -> np.ndarray:
    images = [frame.image for frame in frames]
    try:
        return np.asarray(image_embedder(images, batch_size=batch_size))
    except TypeError:
        return np.asarray(image_embedder(images))


def _embed_frames_via_png_staging(
    req: SourceDecodeRequest,
    window: TimeWindow,
    frames: Sequence[RawSampledFrame],
    image_embedder: Callable,
) -> np.ndarray:
    fallback_stage_dir = req.staging / f"chunk_{window.chunk_index:06d}_frames"
    fallback_stage_dir.mkdir(parents=True, exist_ok=True)
    png_paths: list[Path] = []
    try:
        for idx, frame in enumerate(frames):
            png_path = fallback_stage_dir / f"s_{idx:06d}.png"
            frame.image.save(png_path, format="PNG")
            png_paths.append(png_path)
        return np.asarray(image_embedder(png_paths))
    finally:
        shutil.rmtree(fallback_stage_dir, ignore_errors=True)


def embed_chunk_frames(
    req: SourceDecodeRequest,
    decoded: DecodedChunk,
    image_embedder: Callable,
) -> np.ndarray:
    if decoded.frame_paths:
        return np.asarray(image_embedder(list(decoded.frame_paths)))
    frames = decoded.frames
    if not frames:
        return np.zeros((0, req.spec.space.embedding_dim), dtype=np.float32)
    if _embedder_accepts_pil_images(image_embedder):
        return _embed_pil_images(image_embedder, frames, req.profile.batch_size)
    return _embed_frames_via_png_staging(req, decoded.window, frames, image_embedder)


def _use_legacy_monkeypatched_sampler(window: TimeWindow) -> bool:
    import persistent_local_index.indexer as indexer_mod

    if indexer_mod.sample_one_pass is _media_sample_one_pass:
        return False
    return window.chunk_index == 0 and window.is_final


def _decode_legacy_monkeypatched_window(
    req: SourceDecodeRequest, window: TimeWindow
) -> tuple[DecodedChunk, int | None]:
    import persistent_local_index.indexer as indexer_mod

    sampled = (
        indexer_mod._sample_expected_stream(
            req.snapshot,
            req.spec.sampling_interval_seconds,
            req.staging / "frames",
            req.stream.stream_index,
        )
        if req.expected_stream_index is not None
        else indexer_mod.sample_one_pass(
            req.snapshot, req.spec.sampling_interval_seconds, req.staging / "frames"
        )
    )
    thumb_dir = req.staging / f"chunk_{window.chunk_index:06d}_thumbs"
    frame_paths: list[Path] = []
    samples: list[PersistedSample] = []
    last_pts: int | None = None
    for idx, frame in enumerate(sampled):
        thumb_path = thumb_dir / f"{idx:06d}.jpg"
        indexer_mod.make_thumbnail(frame.image_path, thumb_path)
        frame_paths.append(frame.image_path)
        samples.append(
            PersistedSample(
                pts=frame.pts,
                timebase_num=frame.timebase_num,
                timebase_den=frame.timebase_den,
                pts_time=frame.pts_time,
                timestamp_human=frame.timestamp_human,
                thumbnail_stage_path=thumb_path,
            )
        )
        last_pts = frame.pts
    chunk = DecodedChunk(window, (), tuple(samples), None, tuple(frame_paths))
    return chunk, last_pts


def _iter_streamed_frames(
    req: SourceDecodeRequest,
    window: TimeWindow,
    prev_last_pts: int | None,
    admission_wait: Callable[[], None] | None,
) -> Iterator[RawSampledFrame]:
    import persistent_local_index.indexer as indexer_mod

    options = StreamOptions(
        window=window,
        prev_selected_pts=prev_last_pts,
        max_queue_size=req.profile.frame_queue_maxsize,
        admission_wait=admission_wait,
    )
    yield from indexer_mod.stream_sampled_frames(
        req.snapshot,
        req.spec.sampling_interval_seconds,
        stream_info=req.stream,
        options=options,
    )


def build_chunk_context(req: SourceDecodeRequest, window: TimeWindow) -> ChunkContext:
    return ChunkContext(
        source_sha256=req.source_sha256,
        space_id=req.spec.space_id,
        generation_id=req.spec.generation_id,
        sampling_interval_seconds=req.spec.sampling_interval_seconds,
        chunk_duration_seconds=req.profile.chunk_duration_seconds,
        window=window,
        stream=req.stream,
        expected_dim=req.spec.space.embedding_dim,
    )


def _decode_streamed_window(
    req: SourceDecodeRequest,
    window: TimeWindow,
    prev_last_pts: int | None,
    admission_wait: Callable[[], None] | None,
) -> tuple[DecodedChunk, int | None]:
    frames: list[RawSampledFrame] = []
    samples: list[PersistedSample] = []
    thumb_dir = req.staging / f"chunk_{window.chunk_index:06d}_thumbs"
    last_pts = prev_last_pts
    for idx, frame in enumerate(_iter_streamed_frames(req, window, prev_last_pts, admission_wait)):
        thumb_path = thumb_dir / f"{idx:06d}.jpg"
        make_thumbnail_from_image(frame.image, thumb_path)
        frames.append(frame)
        samples.append(
            PersistedSample(
                pts=frame.pts,
                timebase_num=frame.timebase_num,
                timebase_den=frame.timebase_den,
                pts_time=frame.pts_time,
                timestamp_human=frame.timestamp_human,
                thumbnail_stage_path=thumb_path,
            )
        )
        last_pts = frame.pts
    return DecodedChunk(window, tuple(frames), tuple(samples), None), last_pts


def _decode_one_window(
    req: SourceDecodeRequest,
    window: TimeWindow,
    prev_last_pts: int | None,
    admission_wait: Callable[[], None] | None,
) -> tuple[DecodedChunk, int | None]:
    ctx = build_chunk_context(req, window)
    existing = load_and_verify_chunk_checkpoint(
        req.generation, ctx, prev_last_pts=prev_last_pts
    )
    if existing is not None:
        next_pts = existing.samples[-1].pts if existing.samples else prev_last_pts
        return DecodedChunk(window, (), existing.samples, existing), next_pts

    if admission_wait is not None:
        admission_wait()
    if _use_legacy_monkeypatched_sampler(window):
        return _decode_legacy_monkeypatched_window(req, window)
    return _decode_streamed_window(req, window, prev_last_pts, admission_wait)


def decode_source_chunks(
    req: SourceDecodeRequest,
    windows: tuple[TimeWindow, ...],
    admission_wait: Callable[[], None] | None = None,
) -> tuple[DecodedChunk, ...]:
    decoded: list[DecodedChunk] = []
    prev_last_pts: int | None = None
    for window in windows:
        chunk, prev_last_pts = _decode_one_window(
            req, window, prev_last_pts, admission_wait
        )
        decoded.append(chunk)
    return tuple(decoded)


def persist_decoded_chunk(
    req: SourceDecodeRequest,
    decoded: DecodedChunk,
    image_embedder: Callable,
) -> LoadedChunkCheckpoint:
    if decoded.reused_checkpoint is not None:
        return decoded.reused_checkpoint
    vectors = embed_chunk_frames(req, decoded, image_embedder)
    ctx = build_chunk_context(req, decoded.window)
    return write_chunk_checkpoint(
        req.generation,
        ctx,
        ChunkPayload(samples=decoded.samples, vectors=vectors),
        req.profile.checkpoint_policy(),
    )


def process_source_chunks(
    req: SourceDecodeRequest,
    windows: tuple[TimeWindow, ...],
    image_embedder: Callable,
    memory_gate: MemoryWatermarkGate,
) -> list[LoadedChunkCheckpoint]:
    admission_wait = (
        memory_gate.wait_for_admission
        if req.profile.rss_high_watermark_bytes is not None
        else None
    )
    completed: list[LoadedChunkCheckpoint] = []
    prev_last_pts: int | None = None
    for window in windows:
        decoded, prev_last_pts = _decode_one_window(
            req, window, prev_last_pts, admission_wait
        )
        ckpt = persist_decoded_chunk(req, decoded, image_embedder)
        if decoded.reused_checkpoint is None:
            memory_gate.notify_released()
        completed.append(ckpt)
        if req.profile.on_chunk_complete is not None:
            req.profile.on_chunk_complete(window.chunk_index, ckpt)
    return completed


def _check_pts_monotonic(pts: int, last_pts: int | None) -> int:
    if last_pts is None:
        return pts
    if pts == last_pts:
        raise ValueError(f"DUPLICATE_PTS:{pts}")
    if pts < last_pts:
        raise ValueError(f"NON_MONOTONIC_PTS:{pts}<{last_pts}")
    return pts


def _append_chunk_samples(
    ckpt: LoadedChunkCheckpoint,
    all_samples: list[PersistedSample],
    last_pts: int | None,
) -> int | None:
    for sample in ckpt.samples:
        last_pts = _check_pts_monotonic(sample.pts, last_pts)
        all_samples.append(sample)
    return last_pts


def _concat_vector_parts(vector_parts: list[np.ndarray]) -> np.ndarray:
    if len(vector_parts) > 1:
        return np.concatenate(vector_parts, axis=0)
    return vector_parts[0]


def merge_chunk_outputs(
    completed_chunks: Sequence[LoadedChunkCheckpoint],
) -> tuple[list[PersistedSample], np.ndarray]:
    all_samples: list[PersistedSample] = []
    vector_parts: list[np.ndarray] = []
    last_pts: int | None = None
    for ckpt in completed_chunks:
        last_pts = _append_chunk_samples(ckpt, all_samples, last_pts)
        if ckpt.vectors.shape[0] > 0:
            vector_parts.append(ckpt.vectors)
    if not all_samples:
        raise ValueError("NO_SAMPLES")
    return all_samples, _concat_vector_parts(vector_parts)
