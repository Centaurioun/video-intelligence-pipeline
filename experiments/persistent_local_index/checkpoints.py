"""Durable intra-video chunk checkpoints, integrity verification, quota and TTL."""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

from persistent_local_index._checkpoint_gc import (  # noqa: F401
    DEFAULT_CHECKPOINT_TTL_SECONDS,
    checkpoints_root,
    chunk_checkpoint_dir,
    cleanup_staging_checkpoints,
    directory_size_bytes,
    purge_source_checkpoints,
    source_checkpoint_dir,
)
from persistent_local_index._checkpoint_verify import (  # noqa: F401
    CHECKPOINT_SCHEMA_VERSION,
    CheckpointIntegrityError,
    ChunkContext,
    validate_chunk_vectors,
    verify_and_load_vectors,
    verify_chunk_samples,
    verify_manifest_header,
)
from persistent_local_index.media import sha256_file
from persistent_local_index.storage import GenerationPaths, PersistedSample

DEFAULT_CHUNK_DURATION_SECONDS = 300.0
DEFAULT_MAX_STAGING_BYTES = 512 * 1024 * 1024  # 512 MiB


def _validate_positive_finite(value: object, code: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{code}:{value!r}")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{code}:{value!r}")


def _validate_positive_int(value: object, code: str) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{code}:{value!r}")


@dataclass(frozen=True)
class CheckpointPolicy:
    chunk_duration_seconds: float | None = DEFAULT_CHUNK_DURATION_SECONDS
    max_staging_bytes: int = DEFAULT_MAX_STAGING_BYTES
    checkpoint_ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS

    def __post_init__(self) -> None:
        if self.chunk_duration_seconds is not None:
            _validate_positive_finite(self.chunk_duration_seconds, "INVALID_CHUNK_DURATION")
        _validate_positive_int(self.max_staging_bytes, "INVALID_MAX_STAGING_BYTES")
        _validate_positive_finite(self.checkpoint_ttl_seconds, "INVALID_CHECKPOINT_TTL_SECONDS")


@dataclass(frozen=True)
class LoadedChunkCheckpoint:
    chunk_index: int
    samples: tuple[PersistedSample, ...]
    vectors: np.ndarray
    manifest_path: Path


def _fsync_file(path: Path) -> None:
    with path.open("rb") as handle:
        os.fsync(handle.fileno())


def _write_bytes_fsync(path: Path, payload: bytes) -> None:
    with path.open("wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def _stage_chunk_thumbnails(
    samples: Sequence[PersistedSample], tmp_dir: Path, final_dir: Path
) -> tuple[list[dict[str, object]], list[PersistedSample]]:
    manifest_samples: list[dict[str, object]] = []
    persisted: list[PersistedSample] = []
    for idx, sample in enumerate(samples):
        rel = f"thumbs/{idx:06d}.jpg"
        dst_thumb = tmp_dir / rel
        shutil.copy2(sample.thumbnail_stage_path, dst_thumb)
        _fsync_file(dst_thumb)
        manifest_samples.append(
            {
                "pts": int(sample.pts),
                "timebase_num": int(sample.timebase_num),
                "timebase_den": int(sample.timebase_den),
                "pts_time": float(sample.pts_time),
                "timestamp_human": sample.timestamp_human,
                "thumbnail_relpath": rel,
                "thumbnail_sha256": sha256_file(dst_thumb),
            }
        )
        persisted.append(
            PersistedSample(
                pts=int(sample.pts),
                timebase_num=int(sample.timebase_num),
                timebase_den=int(sample.timebase_den),
                pts_time=float(sample.pts_time),
                timestamp_human=sample.timestamp_human,
                thumbnail_stage_path=final_dir / rel,
            )
        )
    return manifest_samples, persisted


def _build_manifest_payload(
    ctx: ChunkContext,
    manifest_samples: list[dict[str, object]],
    vectors_sha: str,
    vectors_bytes: int,
    created_epoch: float,
) -> dict[str, object]:
    return {
        "schema_version": CHECKPOINT_SCHEMA_VERSION,
        "source_sha256": ctx.source_sha256,
        "space_id": ctx.space_id,
        "generation_id": ctx.generation_id,
        "sampling_interval_seconds": float(ctx.sampling_interval_seconds),
        "chunk_duration_seconds": (
            None if ctx.chunk_duration_seconds is None else float(ctx.chunk_duration_seconds)
        ),
        "chunk_index": int(ctx.window.chunk_index),
        "window_start_seconds": float(ctx.window.start_seconds),
        "window_end_seconds": (
            None if ctx.window.end_seconds is None else float(ctx.window.end_seconds)
        ),
        "is_final": bool(ctx.window.is_final),
        "stream_index": int(ctx.stream.stream_index),
        "timebase_num": int(ctx.stream.timebase_num),
        "timebase_den": int(ctx.stream.timebase_den),
        "embedding_dim": int(ctx.expected_dim),
        "sample_count": len(manifest_samples),
        "vectors_sha256": vectors_sha,
        "vectors_bytes": vectors_bytes,
        "created_at_epoch": created_epoch,
        "samples": manifest_samples,
    }


def _enforce_staging_quota(
    generation: GenerationPaths,
    policy: CheckpointPolicy,
    created_epoch: float,
    excluded: set[Path],
) -> None:
    root_dir = checkpoints_root(generation)
    total_bytes = directory_size_bytes(root_dir)
    if total_bytes > policy.max_staging_bytes:
        cleanup_staging_checkpoints(
            generation,
            ttl_seconds=policy.checkpoint_ttl_seconds,
            now_epoch=created_epoch,
            exclude_paths=excluded,
        )
        total_bytes = directory_size_bytes(root_dir)
    if total_bytes > policy.max_staging_bytes:
        raise ValueError(f"STAGING_QUOTA_EXCEEDED:{total_bytes}>{policy.max_staging_bytes}")


def write_chunk_checkpoint(
    generation: GenerationPaths,
    ctx: ChunkContext,
    samples: Sequence[PersistedSample],
    vectors: np.ndarray,
    policy: CheckpointPolicy,
) -> LoadedChunkCheckpoint:
    """Persist one completed chunk atomically and enforce staging disk quota."""
    validated = validate_chunk_vectors(vectors, len(samples), ctx.expected_dim)
    source_dir = source_checkpoint_dir(generation, ctx.source_sha256, ctx.space_id)
    source_dir.mkdir(parents=True, exist_ok=True)
    final_dir = chunk_checkpoint_dir(
        generation, ctx.source_sha256, ctx.space_id, ctx.window.chunk_index
    )
    tmp_dir = source_dir / f"chunk_{ctx.window.chunk_index:06d}.tmp-{uuid.uuid4().hex[:10]}"
    (tmp_dir / "thumbs").mkdir(parents=True, exist_ok=True)

    try:
        manifest_samples, persisted = _stage_chunk_thumbnails(samples, tmp_dir, final_dir)
        payload_bytes = validated.astype("<f4", copy=False).tobytes(order="C")
        _write_bytes_fsync(tmp_dir / "vectors.f32", payload_bytes)
        created_epoch = float(time.time())
        manifest = _build_manifest_payload(
            ctx,
            manifest_samples,
            hashlib.sha256(payload_bytes).hexdigest(),
            len(payload_bytes),
            created_epoch,
        )
        encoded = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8")
        _write_bytes_fsync(tmp_dir / "chunk_manifest.json", encoded)
        _enforce_staging_quota(generation, policy, created_epoch, {tmp_dir, source_dir})
        if final_dir.exists():
            shutil.rmtree(final_dir)
        os.replace(tmp_dir, final_dir)
        return LoadedChunkCheckpoint(
            chunk_index=ctx.window.chunk_index,
            samples=tuple(persisted),
            vectors=validated,
            manifest_path=final_dir / "chunk_manifest.json",
        )
    except BaseException:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def _read_manifest_json(manifest_path: Path, chunk_index: int) -> dict[str, object]:
    if not manifest_path.is_file():
        raise CheckpointIntegrityError(f"CHECKPOINT_MANIFEST_MISSING:chunk={chunk_index}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointIntegrityError(
            f"CHECKPOINT_MANIFEST_CORRUPT:chunk={chunk_index}"
        ) from exc
    if not isinstance(manifest, dict):
        raise CheckpointIntegrityError("CHECKPOINT_MANIFEST_NOT_OBJECT")
    return manifest


def load_and_verify_chunk_checkpoint(
    generation: GenerationPaths,
    ctx: ChunkContext,
    *,
    prev_last_pts: int | None,
) -> LoadedChunkCheckpoint | None:
    """Return a verified chunk checkpoint if present, ``None`` if absent, or fail closed."""
    chunk_dir = chunk_checkpoint_dir(
        generation, ctx.source_sha256, ctx.space_id, ctx.window.chunk_index
    )
    if not chunk_dir.exists():
        return None
    manifest_path = chunk_dir / "chunk_manifest.json"
    manifest = _read_manifest_json(manifest_path, ctx.window.chunk_index)
    verify_manifest_header(manifest, ctx)
    samples = verify_chunk_samples(
        chunk_dir,
        manifest.get("samples"),
        manifest.get("sample_count"),
        ctx.stream,
        prev_last_pts,
    )
    vectors = verify_and_load_vectors(
        chunk_dir, manifest, len(samples), ctx.expected_dim
    )
    return LoadedChunkCheckpoint(
        chunk_index=ctx.window.chunk_index,
        samples=samples,
        vectors=vectors,
        manifest_path=manifest_path,
    )
