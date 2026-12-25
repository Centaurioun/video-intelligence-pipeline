"""Fail-closed integrity verification for staged chunk checkpoints."""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np

from persistent_local_index.media import StreamInfo, TimeWindow, sha256_file
from persistent_local_index.storage import PersistedSample

CHECKPOINT_SCHEMA_VERSION = 1
_UNIT_NORM_TOLERANCE = 1e-4


class CheckpointIntegrityError(ValueError):
    """Fail-closed error raised when a staged chunk checkpoint is corrupt or stale."""


@dataclass(frozen=True)
class ChunkContext:
    """Immutable identity and stream context for one video chunk checkpoint."""

    source_sha256: str
    space_id: str
    generation_id: str
    sampling_interval_seconds: float
    chunk_duration_seconds: float | None
    window: TimeWindow
    stream: StreamInfo
    expected_dim: int


def _validate_empty_vectors(array: np.ndarray, expected_dim: int) -> np.ndarray:
    if array.size == 0:
        return np.zeros((0, expected_dim), dtype=np.float32)
    raise CheckpointIntegrityError(
        f"CHECKPOINT_VECTOR_SHAPE_MISMATCH:{array.shape}!=(0,{expected_dim})"
    )


def _validate_vector_values(array: np.ndarray) -> None:
    if array.dtype != np.float32:
        raise CheckpointIntegrityError(f"CHECKPOINT_VECTOR_DTYPE_INVALID:{array.dtype}")
    if not np.isfinite(array).all():
        raise CheckpointIntegrityError("CHECKPOINT_VECTOR_NON_FINITE")
    norms = np.linalg.norm(array, axis=1)
    if not np.allclose(norms, 1.0, atol=_UNIT_NORM_TOLERANCE, rtol=0):
        raise CheckpointIntegrityError("CHECKPOINT_VECTOR_NOT_UNIT_NORM")


def validate_chunk_vectors(
    vectors: np.ndarray, expected_rows: int, expected_dim: int
) -> np.ndarray:
    array = np.asarray(vectors)
    if expected_rows == 0:
        return _validate_empty_vectors(array, expected_dim)
    if array.shape != (expected_rows, expected_dim):
        raise CheckpointIntegrityError(
            f"CHECKPOINT_VECTOR_SHAPE_MISMATCH:{array.shape}!=({expected_rows},{expected_dim})"
        )
    _validate_vector_values(array)
    return np.ascontiguousarray(array, dtype=np.float32)


def _require_eq(actual: object, expected: object, error: str) -> None:
    if actual != expected:
        raise CheckpointIntegrityError(error)


def _verify_manifest_window(manifest: dict[str, object], ctx: ChunkContext) -> None:
    expected_chunk_dur = (
        None if ctx.chunk_duration_seconds is None else float(ctx.chunk_duration_seconds)
    )
    expected_end = (
        None if ctx.window.end_seconds is None else float(ctx.window.end_seconds)
    )
    _require_eq(
        float(manifest.get("sampling_interval_seconds", -1.0)),
        float(ctx.sampling_interval_seconds),
        "CHECKPOINT_SAMPLING_INTERVAL_MISMATCH",
    )
    _require_eq(
        manifest.get("chunk_duration_seconds"),
        expected_chunk_dur,
        "CHECKPOINT_CHUNK_DURATION_MISMATCH",
    )
    _require_eq(
        float(manifest.get("window_start_seconds", -1.0)),
        float(ctx.window.start_seconds),
        "CHECKPOINT_WINDOW_MISMATCH",
    )
    _require_eq(
        manifest.get("window_end_seconds"),
        expected_end,
        "CHECKPOINT_WINDOW_MISMATCH",
    )


def verify_manifest_header(manifest: dict[str, object], ctx: ChunkContext) -> None:
    _require_eq(
        manifest.get("schema_version"),
        CHECKPOINT_SCHEMA_VERSION,
        f"CHECKPOINT_SCHEMA_UNSUPPORTED:{manifest.get('schema_version')!r}",
    )
    _require_eq(manifest.get("source_sha256"), ctx.source_sha256, "CHECKPOINT_SOURCE_SHA256_MISMATCH")
    _require_eq(manifest.get("space_id"), ctx.space_id, "CHECKPOINT_SPACE_ID_MISMATCH")
    _require_eq(manifest.get("generation_id"), ctx.generation_id, "CHECKPOINT_GENERATION_ID_MISMATCH")
    _require_eq(manifest.get("chunk_index"), ctx.window.chunk_index, "CHECKPOINT_CHUNK_INDEX_MISMATCH")
    _verify_manifest_window(manifest, ctx)
    stream_actual = (
        manifest.get("stream_index"),
        manifest.get("timebase_num"),
        manifest.get("timebase_den"),
    )
    stream_expected = (
        ctx.stream.stream_index,
        ctx.stream.timebase_num,
        ctx.stream.timebase_den,
    )
    _require_eq(stream_actual, stream_expected, "CHECKPOINT_STREAM_MISMATCH")
    _require_eq(manifest.get("embedding_dim"), ctx.expected_dim, "CHECKPOINT_EMBEDDING_DIM_MISMATCH")


def _check_vectors_file(
    vectors_path: Path, manifest: dict[str, object], expected_bytes: int
) -> None:
    if not vectors_path.is_file():
        raise CheckpointIntegrityError("CHECKPOINT_VECTORS_MISSING")
    actual_bytes = vectors_path.stat().st_size
    if actual_bytes != expected_bytes:
        raise CheckpointIntegrityError(
            f"CHECKPOINT_VECTOR_SIZE_MISMATCH:{actual_bytes}!={expected_bytes}"
        )
    _require_eq(
        manifest.get("vectors_bytes"),
        expected_bytes,
        f"CHECKPOINT_VECTOR_SIZE_MISMATCH:{actual_bytes}!={expected_bytes}",
    )
    _require_eq(
        sha256_file(vectors_path),
        manifest.get("vectors_sha256"),
        "CHECKPOINT_VECTOR_DIGEST_MISMATCH",
    )


def verify_and_load_vectors(
    chunk_dir: Path,
    manifest: dict[str, object],
    sample_count: int,
    expected_dim: int,
) -> np.ndarray:
    vectors_path = chunk_dir / "vectors.f32"
    _check_vectors_file(vectors_path, manifest, sample_count * expected_dim * 4)
    if sample_count == 0:
        return np.zeros((0, expected_dim), dtype=np.float32)
    raw_bytes = vectors_path.read_bytes()
    vectors = np.frombuffer(raw_bytes, dtype="<f4").reshape(sample_count, expected_dim).copy()
    return validate_chunk_vectors(vectors, sample_count, expected_dim)


def _check_finite_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")
    if not math.isfinite(value):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")
    return float(value)


def _check_pts_fields(item: dict[str, object], stream: StreamInfo) -> tuple[int, float]:
    pts = item.get("pts")
    tb = (item.get("timebase_num"), item.get("timebase_den"))
    if type(pts) is not int or pts < 0:
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")
    _require_eq(tb, (stream.timebase_num, stream.timebase_den), "CHECKPOINT_SAMPLE_METADATA_INVALID")
    return pts, _check_finite_number(item.get("pts_time"))


def _check_pts_monotonic(pts: int, last_pts: int | None) -> None:
    if last_pts is None:
        return
    if pts == last_pts:
        raise CheckpointIntegrityError(f"CHECKPOINT_DUPLICATE_PTS:{pts}")
    if pts < last_pts:
        raise CheckpointIntegrityError(f"CHECKPOINT_PTS_NON_MONOTONIC:{pts}<{last_pts}")


def _check_pts_roundtrip_and_order(
    pts: int, pts_time: float, stream: StreamInfo, last_pts: int | None
) -> None:
    reconstructed = Fraction(pts * stream.timebase_num, stream.timebase_den)
    tol = min(max(1e-6, abs(pts_time) * 1e-5), 0.49 * stream.timebase_num / stream.timebase_den)
    if abs(float(reconstructed) - pts_time) > tol:
        raise CheckpointIntegrityError(f"CHECKPOINT_PTS_ROUNDTRIP_FAILED:{pts}")
    _check_pts_monotonic(pts, last_pts)


def _resolve_thumbnail_path(chunk_dir: Path, rel: str) -> Path:
    thumb_path = (chunk_dir / rel).resolve()
    try:
        thumb_path.relative_to(chunk_dir.resolve())
    except ValueError as exc:
        raise CheckpointIntegrityError("CHECKPOINT_THUMBNAIL_PATH_ESCAPE") from exc
    if not thumb_path.is_file():
        raise CheckpointIntegrityError(f"CHECKPOINT_THUMBNAIL_MISSING:{rel}")
    return thumb_path


def _verify_thumbnail(chunk_dir: Path, rel: object, expected_sha: object) -> Path:
    if not isinstance(rel, str) or not isinstance(expected_sha, str):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")
    thumb_path = _resolve_thumbnail_path(chunk_dir, rel)
    _require_eq(
        sha256_file(thumb_path),
        expected_sha,
        f"CHECKPOINT_THUMBNAIL_DIGEST_MISMATCH:{rel}",
    )
    return thumb_path


def _verify_one_sample(
    chunk_dir: Path, item: object, stream: StreamInfo, last_pts: int | None
) -> PersistedSample:
    if not isinstance(item, dict):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_INVALID")
    pts, pts_time = _check_pts_fields(item, stream)
    _check_pts_roundtrip_and_order(pts, pts_time, stream, last_pts)
    ts_human = item.get("timestamp_human")
    if not isinstance(ts_human, str):
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_METADATA_INVALID")
    thumb_path = _verify_thumbnail(
        chunk_dir, item.get("thumbnail_relpath"), item.get("thumbnail_sha256")
    )
    return PersistedSample(
        pts=pts,
        timebase_num=stream.timebase_num,
        timebase_den=stream.timebase_den,
        pts_time=pts_time,
        timestamp_human=ts_human,
        thumbnail_stage_path=thumb_path,
    )


def _extract_raw_samples(manifest: dict[str, object]) -> list[object]:
    raw_samples = manifest.get("samples")
    sample_count = manifest.get("sample_count")
    if not isinstance(raw_samples, list) or type(sample_count) is not int:
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_COUNT_MISMATCH")
    if sample_count < 0 or len(raw_samples) != sample_count:
        raise CheckpointIntegrityError("CHECKPOINT_SAMPLE_COUNT_MISMATCH")
    return raw_samples


def verify_chunk_samples(
    chunk_dir: Path,
    manifest: dict[str, object],
    stream: StreamInfo,
    prev_last_pts: int | None,
) -> tuple[PersistedSample, ...]:
    raw_samples = _extract_raw_samples(manifest)
    samples: list[PersistedSample] = []
    last_pts = prev_last_pts
    for item in raw_samples:
        sample = _verify_one_sample(chunk_dir, item, stream, last_pts)
        last_pts = sample.pts
        samples.append(sample)
    return tuple(samples)
