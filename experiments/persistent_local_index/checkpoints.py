"""Durable intra-video chunk checkpoints, integrity verification, quota and TTL.

Each source's resumable staging directory is keyed by ``(source_sha256, space_id)``
under ``generation.staging / "checkpoints"``.  Individual chunks are written to a
temporary sibling directory, validated against the staging disk quota, and
atomically promoted via ``os.replace``.  A chunk is never visible as complete
until its vector shard, thumbnails, and manifest are flushed and fsynced.

On resume, every existing chunk checkpoint is verified fail-closed (schema,
``source_sha256``, ``space_id``, sampling policy, window bounds, vector byte
length + SHA-256 digest, float32 finite/unit-norm checks, thumbnail digests,
and strict PTS monotonicity within and across chunk boundaries) before reuse.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Sequence

import numpy as np

from persistent_local_index.media import StreamInfo, TimeWindow, sha256_file
from persistent_local_index.storage import GenerationPaths, PersistedSample

CHECKPOINT_SCHEMA_VERSION = 1
DEFAULT_CHUNK_DURATION_SECONDS = 300.0
DEFAULT_MAX_STAGING_BYTES = 512 * 1024 * 1024  # 512 MiB
DEFAULT_CHECKPOINT_TTL_SECONDS = 24.0 * 3600.0  # 24 hours
_UNIT_NORM_TOLERANCE = 1e-4


class CheckpointIntegrityError(ValueError):
    """Fail-closed error raised when a staged chunk checkpoint is corrupt or stale."""


@dataclass(frozen=True)
class CheckpointPolicy:
    chunk_duration_seconds: float | None = DEFAULT_CHUNK_DURATION_SECONDS
    max_staging_bytes: int = DEFAULT_MAX_STAGING_BYTES
    checkpoint_ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS

    def __post_init__(self) -> None:
        if self.chunk_duration_seconds is not None:
            if (
                isinstance(self.chunk_duration_seconds, bool)
                or not isinstance(self.chunk_duration_seconds, (int, float))
                or not math.isfinite(self.chunk_duration_seconds)
                or self.chunk_duration_seconds <= 0
            ):
                raise ValueError(
                    f"INVALID_CHUNK_DURATION:{self.chunk_duration_seconds!r}"
                )
        if (
            isinstance(self.max_staging_bytes, bool)
            or not isinstance(self.max_staging_bytes, int)
            or self.max_staging_bytes <= 0
        ):
            raise ValueError(f"INVALID_MAX_STAGING_BYTES:{self.max_staging_bytes!r}")
        if (
            isinstance(self.checkpoint_ttl_seconds, bool)
            or not isinstance(self.checkpoint_ttl_seconds, (int, float))
            or not math.isfinite(self.checkpoint_ttl_seconds)
            or self.checkpoint_ttl_seconds <= 0
        ):
            raise ValueError(
                f"INVALID_CHECKPOINT_TTL_SECONDS:{self.checkpoint_ttl_seconds!r}"
            )


@dataclass(frozen=True)
class LoadedChunkCheckpoint:
    chunk_index: int
    samples: tuple[PersistedSample, ...]
    vectors: np.ndarray
    manifest_path: Path


def checkpoints_root(generation: GenerationPaths) -> Path:
    return generation.staging / "checkpoints"


def source_checkpoint_dir(
    generation: GenerationPaths, source_sha256: str, space_id: str
) -> Path:
    return checkpoints_root(generation) / f"{source_sha256}_{space_id[:16]}"


def chunk_checkpoint_dir(
    generation: GenerationPaths,
    source_sha256: str,
    space_id: str,
    chunk_index: int,
) -> Path:
    return source_checkpoint_dir(generation, source_sha256, space_id) / f"chunk_{chunk_index:06d}"


def directory_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            candidate = Path(root) / name
            try:
                if not candidate.is_symlink():
                    total += candidate.stat().st_size
            except OSError:
                continue
    return total


def _fsync_file(path: Path) -> None:
    with path.open("rb") as handle:
        os.fsync(handle.fileno())


def _write_json_fsync(path: Path, payload: dict[str, object]) -> None:
    encoded = json.dumps(payload, sort_keys=True, indent=2).encode("utf-8")
    with path.open("wb") as handle:
        handle.write(encoded)
        handle.flush()
        os.fsync(handle.fileno())


def _validate_chunk_vectors(
    vectors: np.ndarray, expected_rows: int, expected_dim: int
) -> np.ndarray:
    array = np.asarray(vectors)
    if expected_rows == 0:
        if array.size == 0:
            return np.zeros((0, expected_dim), dtype=np.float32)
        raise CheckpointIntegrityError(
            f"CHECKPOINT_VECTOR_SHAPE_MISMATCH:{array.shape}!=(0,{expected_dim})"
        )
    if array.ndim != 2 or array.shape != (expected_rows, expected_dim):
        raise CheckpointIntegrityError(
            f"CHECKPOINT_VECTOR_SHAPE_MISMATCH:{array.shape}!=({expected_rows},{expected_dim})"
        )
    if array.dtype != np.float32:
        raise CheckpointIntegrityError(f"CHECKPOINT_VECTOR_DTYPE_INVALID:{array.dtype}")
    if not np.isfinite(array).all():
        raise CheckpointIntegrityError("CHECKPOINT_VECTOR_NON_FINITE")
    norms = np.linalg.norm(array, axis=1)
    if not np.allclose(norms, 1.0, atol=_UNIT_NORM_TOLERANCE, rtol=0):
        raise CheckpointIntegrityError("CHECKPOINT_VECTOR_NOT_UNIT_NORM")
    return np.ascontiguousarray(array, dtype=np.float32)


def write_chunk_checkpoint(
    generation: GenerationPaths,
    *,
    source_sha256: str,
    space_id: str,
    generation_id: str,
    sampling_interval_seconds: float,
    chunk_duration_seconds: float | None,
    window: TimeWindow,
    stream: StreamInfo,
    expected_dim: int,
    samples: Sequence[PersistedSample],
    vectors: np.ndarray,
    policy: CheckpointPolicy,
    now_epoch: float | None = None,
) -> LoadedChunkCheckpoint:
    """Persist one completed chunk atomically and enforce staging disk quota."""
    validated_vectors = _validate_chunk_vectors(vectors, len(samples), expected_dim)
    source_dir = source_checkpoint_dir(generation, source_sha256, space_id)
    source_dir.mkdir(parents=True, exist_ok=True)
    final_dir = chunk_checkpoint_dir(generation, source_sha256, space_id, window.chunk_index)
    tmp_dir = source_dir / f"chunk_{window.chunk_index:06d}.tmp-{uuid.uuid4().hex[:10]}"
    tmp_thumbs = tmp_dir / "thumbs"
    tmp_thumbs.mkdir(parents=True, exist_ok=True)

    try:
        manifest_samples: list[dict[str, object]] = []
        persisted_samples: list[PersistedSample] = []
        for idx, sample in enumerate(samples):
            rel = f"thumbs/{idx:06d}.jpg"
            dst_thumb = tmp_dir / rel
            shutil.copy2(sample.thumbnail_stage_path, dst_thumb)
            _fsync_file(dst_thumb)
            thumb_sha = sha256_file(dst_thumb)
            manifest_samples.append(
                {
                    "pts": int(sample.pts),
                    "timebase_num": int(sample.timebase_num),
                    "timebase_den": int(sample.timebase_den),
                    "pts_time": float(sample.pts_time),
                    "timestamp_human": sample.timestamp_human,
                    "thumbnail_relpath": rel,
                    "thumbnail_sha256": thumb_sha,
                }
            )
            persisted_samples.append(
                PersistedSample(
                    pts=int(sample.pts),
                    timebase_num=int(sample.timebase_num),
                    timebase_den=int(sample.timebase_den),
                    pts_time=float(sample.pts_time),
                    timestamp_human=sample.timestamp_human,
                    thumbnail_stage_path=final_dir / rel,
                )
            )

        payload_bytes = validated_vectors.astype("<f4", copy=False).tobytes(order="C")
        vectors_path = tmp_dir / "vectors.f32"
        with vectors_path.open("wb") as handle:
            handle.write(payload_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        vectors_sha = hashlib.sha256(payload_bytes).hexdigest()

        created_epoch = float(time.time() if now_epoch is None else now_epoch)
        manifest_payload: dict[str, object] = {
            "schema_version": CHECKPOINT_SCHEMA_VERSION,
            "source_sha256": source_sha256,
            "space_id": space_id,
            "generation_id": generation_id,
            "sampling_interval_seconds": float(sampling_interval_seconds),
            "chunk_duration_seconds": (
                None if chunk_duration_seconds is None else float(chunk_duration_seconds)
            ),
            "chunk_index": int(window.chunk_index),
            "window_start_seconds": float(window.start_seconds),
            "window_end_seconds": (
                None if window.end_seconds is None else float(window.end_seconds)
            ),
            "is_final": bool(window.is_final),
            "stream_index": int(stream.stream_index),
            "timebase_num": int(stream.timebase_num),
            "timebase_den": int(stream.timebase_den),
            "embedding_dim": int(expected_dim),
            "sample_count": len(samples),
            "vectors_sha256": vectors_sha,
            "vectors_bytes": len(payload_bytes),
            "created_at_epoch": created_epoch,
            "samples": manifest_samples,
        }
        _write_json_fsync(tmp_dir / "chunk_manifest.json", manifest_payload)

        # Enforce staging quota before promoting the new chunk.
        root_dir = checkpoints_root(generation)
        total_bytes = directory_size_bytes(root_dir)
        if total_bytes > policy.max_staging_bytes:
            cleanup_staging_checkpoints(
                generation,
                ttl_seconds=policy.checkpoint_ttl_seconds,
                now_epoch=created_epoch,
                exclude_paths={tmp_dir, source_dir},
            )
            total_bytes = directory_size_bytes(root_dir)
        if total_bytes > policy.max_staging_bytes:
            raise ValueError(
                f"STAGING_QUOTA_EXCEEDED:{total_bytes}>{policy.max_staging_bytes}"
            )

        if final_dir.exists():
            shutil.rmtree(final_dir)
        os.replace(tmp_dir, final_dir)
        return LoadedChunkCheckpoint(
            chunk_index=window.chunk_index,
            samples=tuple(persisted_samples),
            vectors=validated_vectors,
            manifest_path=final_dir / "chunk_manifest.json",
        )
    except BaseException:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def load_and_verify_chunk_checkpoint(
    generation: GenerationPaths,
    *,
    source_sha256: str,
    space_id: str,
    generation_id: str,
    sampling_interval_seconds: float,
    chunk_duration_seconds: float | None,
    window: TimeWindow,
    stream: StreamInfo,
    expected_dim: int,
    prev_last_pts: int | None,
) -> LoadedChunkCheckpoint | None:
    """Return a verified chunk checkpoint if present, ``None`` if absent, or fail closed."""
    chunk_dir = chunk_checkpoint_dir(generation, source_sha256, space_id, window.chunk_index)
    if not chunk_dir.exists():
        return None
    manifest_path = chunk_dir / "chunk_manifest.json"
    if not manifest_path.is_file():
        raise CheckpointIntegrityError(
            f"CHECKPOINT_MANIFEST_MISSING:chunk={window.chunk_index}"
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointIntegrityError(
            f"CHECKPOINT_MANIFEST_CORRUPT:chunk={window.chunk_index}"
        ) from exc
    if not isinstance(manifest, dict):
        raise CheckpointIntegrityError("CHECKPOINT_MANIFEST_NOT_OBJECT")

    if manifest.get("schema_version") != CHECKPOINT_SCHEMA_VERSION:
        raise CheckpointIntegrityError(
            f"CHECKPOINT_SCHEMA_UNSUPPORTED:{manifest.get('schema_version')!r}"
        )
    if manifest.get("source_sha256") != source_sha256:
        raise CheckpointIntegrityError("CHECKPOINT_SOURCE_SHA256_MISMATCH")
    if manifest.get("space_id") != space_id:
        raise CheckpointIntegrityError("CHECKPOINT_SPACE_ID_MISMATCH")
    if manifest.get("generation_id") != generation_id:
        raise CheckpointIntegrityError("CHECKPOINT_GENERATION_ID_MISMATCH")
    if manifest.get("chunk_index") != window.chunk_index:
        raise CheckpointIntegrityError("CHECKPOINT_CHUNK_INDEX_MISMATCH")
    if float(manifest.get("sampling_interval_seconds", -1.0)) != float(
        sampling_interval_seconds
    ):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLING_INTERVAL_MISMATCH")
    manifest_chunk_dur = manifest.get("chunk_duration_seconds")
    expected_chunk_dur = (
        None if chunk_duration_seconds is None else float(chunk_duration_seconds)
    )
    if manifest_chunk_dur != expected_chunk_dur:
        raise CheckpointIntegrityError("CHECKPOINT_CHUNK_DURATION_MISMATCH")
    if float(manifest.get("window_start_seconds", -1.0)) != float(window.start_seconds):
        raise CheckpointIntegrityError("CHECKPOINT_WINDOW_MISMATCH")
    manifest_end = manifest.get("window_end_seconds")
    expected_end = None if window.end_seconds is None else float(window.end_seconds)
    if manifest_end != expected_end:
        raise CheckpointIntegrityError("CHECKPOINT_WINDOW_MISMATCH")
    if (
        manifest.get("stream_index") != stream.stream_index
        or manifest.get("timebase_num") != stream.timebase_num
        or manifest.get("timebase_den") != stream.timebase_den
    ):
        raise CheckpointIntegrityError("CHECKPOINT_STREAM_MISMATCH")
    if manifest.get("embedding_dim") != expected_dim:
        raise CheckpointIntegrityError("CHECKPOINT_EMBEDDING_DIM_MISMATCH")

    raw_samples = manifest.get("samples")
    sample_count = manifest.get("sample_count")
    if (
        not isinstance(raw_samples, list)
        or type(sample_count) is not int
        or sample_count < 0
        or len(raw_samples) != sample_count
    ):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_COUNT_MISMATCH")

    vectors_path = chunk_dir / "vectors.f32"
    if not vectors_path.is_file():
        raise CheckpointIntegrityError("CHECKPOINT_VECTORS_MISSING")
    expected_bytes = sample_count * expected_dim * 4
    actual_bytes = vectors_path.stat().st_size
    if actual_bytes != expected_bytes or manifest.get("vectors_bytes") != expected_bytes:
        raise CheckpointIntegrityError(
            f"CHECKPOINT_VECTOR_SIZE_MISMATCH:{actual_bytes}!={expected_bytes}"
        )
    actual_sha = sha256_file(vectors_path)
    if actual_sha != manifest.get("vectors_sha256"):
        raise CheckpointIntegrityError("CHECKPOINT_VECTOR_DIGEST_MISMATCH")

    if sample_count == 0:
        vectors = np.zeros((0, expected_dim), dtype=np.float32)
    else:
        raw_bytes = vectors_path.read_bytes()
        vectors = np.frombuffer(raw_bytes, dtype="<f4").reshape(sample_count, expected_dim).copy()
        vectors = _validate_chunk_vectors(vectors, sample_count, expected_dim)

    samples: list[PersistedSample] = []
    last_pts = prev_last_pts
    for item in raw_samples:
        if not isinstance(item, dict):
            raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_INVALID")
        pts = item.get("pts")
        tb_num = item.get("timebase_num")
        tb_den = item.get("timebase_den")
        pts_time = item.get("pts_time")
        ts_human = item.get("timestamp_human")
        rel = item.get("thumbnail_relpath")
        thumb_sha = item.get("thumbnail_sha256")
        if (
            type(pts) is not int
            or pts < 0
            or type(tb_num) is not int
            or type(tb_den) is not int
            or (tb_num, tb_den) != (stream.timebase_num, stream.timebase_den)
            or isinstance(pts_time, bool)
            or not isinstance(pts_time, (int, float))
            or not math.isfinite(pts_time)
            or not isinstance(ts_human, str)
            or not isinstance(rel, str)
            or not isinstance(thumb_sha, str)
        ):
            raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")

        reconstructed = Fraction(pts * tb_num, tb_den)
        tolerance = min(max(1e-6, abs(float(pts_time)) * 1e-5), 0.49 * tb_num / tb_den)
        if abs(float(reconstructed) - float(pts_time)) > tolerance:
            raise CheckpointIntegrityError(f"CHECKPOINT_PTS_ROUNDTRIP_FAILED:{pts}")
        if last_pts is not None:
            if pts == last_pts:
                raise CheckpointIntegrityError(f"CHECKPOINT_DUPLICATE_PTS:{pts}")
            if pts < last_pts:
                raise CheckpointIntegrityError(
                    f"CHECKPOINT_PTS_NON_MONOTONIC:{pts}<{last_pts}"
                )
        last_pts = pts

        thumb_path = (chunk_dir / rel).resolve()
        try:
            thumb_path.relative_to(chunk_dir.resolve())
        except ValueError as exc:
            raise CheckpointIntegrityError("CHECKPOINT_THUMBNAIL_PATH_ESCAPE") from exc
        if not thumb_path.is_file():
            raise CheckpointIntegrityError(f"CHECKPOINT_THUMBNAIL_MISSING:{rel}")
        if sha256_file(thumb_path) != thumb_sha:
            raise CheckpointIntegrityError(f"CHECKPOINT_THUMBNAIL_DIGEST_MISMATCH:{rel}")

        samples.append(
            PersistedSample(
                pts=pts,
                timebase_num=tb_num,
                timebase_den=tb_den,
                pts_time=float(pts_time),
                timestamp_human=ts_human,
                thumbnail_stage_path=thumb_path,
            )
        )

    return LoadedChunkCheckpoint(
        chunk_index=window.chunk_index,
        samples=tuple(samples),
        vectors=vectors,
        manifest_path=manifest_path,
    )


def purge_source_checkpoints(
    generation: GenerationPaths, source_sha256: str, space_id: str
) -> None:
    """Remove all staged chunk checkpoints for one source after commit or explicit purge."""
    target = source_checkpoint_dir(generation, source_sha256, space_id)
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    root = checkpoints_root(generation)
    if root.is_dir():
        try:
            if not any(root.iterdir()):
                root.rmdir()
        except OSError:
            pass


def cleanup_staging_checkpoints(
    generation: GenerationPaths,
    *,
    ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS,
    now_epoch: float | None = None,
    purge_invalid: bool = False,
    exclude_paths: set[Path] | None = None,
) -> int:
    """Purge orphaned temp dirs, expired checkpoints, and optionally invalid checkpoints.

    Returns the number of removed directories.
    """
    root = checkpoints_root(generation)
    if not root.is_dir():
        return 0
    now = float(time.time() if now_epoch is None else now_epoch)
    excluded = {p.resolve() for p in (exclude_paths or set())}
    removed = 0

    for source_dir in sorted(root.iterdir()):
        if not source_dir.is_dir():
            continue
        if source_dir.resolve() in excluded:
            continue
        for entry in sorted(source_dir.iterdir()):
            if entry.resolve() in excluded:
                continue
            if entry.is_dir() and ".tmp-" in entry.name:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
                continue
            if not entry.is_dir():
                continue
            manifest_path = entry / "chunk_manifest.json"
            if not manifest_path.is_file():
                if purge_invalid:
                    shutil.rmtree(entry, ignore_errors=True)
                    removed += 1
                continue
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                created = float(manifest.get("created_at_epoch", 0.0))
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                if purge_invalid:
                    shutil.rmtree(entry, ignore_errors=True)
                    removed += 1
                continue
            if now - created >= ttl_seconds:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1

        try:
            if not any(source_dir.iterdir()):
                source_dir.rmdir()
                removed += 1
        except OSError:
            pass

    try:
        if root.is_dir() and not any(root.iterdir()):
            root.rmdir()
    except OSError:
        pass
    return removed
