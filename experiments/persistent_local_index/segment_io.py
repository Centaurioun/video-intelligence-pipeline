"""Staging, atomic sealing, and cryptographic verification of vector segment files."""
from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from pathlib import Path
from typing import Sequence

import numpy as np

from persistent_local_index.segment_types import (
    DEFAULT_MAX_SEGMENT_BYTES,
    SegmentEntry,
    SegmentManifest,
    StagedSegment,
    compute_segments_merkle_root,
    is_valid_sha256 as _is_valid_sha256,
)

_UNIT_NORM_TOLERANCE = 1e-4
_STREAM_CHUNK_BYTES = 1 << 20


def _require_positive_dim(expected_dim: int) -> None:
    if type(expected_dim) is not int or expected_dim <= 0:
        raise ValueError(f"VECTOR_DIM_INVALID:{expected_dim}")


def _validate_stage_vectors(normalized_vectors: np.ndarray, *, expected_dim: int) -> np.ndarray:
    _require_positive_dim(expected_dim)
    array = np.asarray(normalized_vectors)
    if array.ndim != 2 or array.shape[1] != expected_dim:
        raise ValueError(f"VECTOR_SHAPE:{array.shape}")
    return _validate_vector_values(array)


def _validate_unit_norms(array: np.ndarray) -> None:
    if not np.isfinite(array).all():
        raise ValueError("VECTOR_NON_FINITE")
    norms = np.linalg.norm(array, axis=1)
    if not np.allclose(norms, 1.0, atol=_UNIT_NORM_TOLERANCE, rtol=0):
        raise ValueError(f"VECTOR_NOT_UNIT_NORM:max_deviation={float(np.abs(norms - 1).max())}")


def _validate_vector_values(array: np.ndarray) -> np.ndarray:
    if array.shape[0] <= 0:
        raise ValueError(f"VECTOR_SHAPE:{array.shape}")
    if array.dtype != np.float32:
        raise ValueError(f"VECTOR_DTYPE:{array.dtype}")
    _validate_unit_norms(array)
    return np.ascontiguousarray(array, dtype="<f4")


def _stream_raw_to_fd(fd: int, raw: memoryview, hasher) -> None:
    with os.fdopen(fd, "wb") as fh:
        for offset in range(0, len(raw), _STREAM_CHUNK_BYTES):
            piece = raw[offset : offset + _STREAM_CHUNK_BYTES]
            hasher.update(piece)
            fh.write(piece)
        fh.flush()
        os.fsync(fh.fileno())


def _write_one_staged_segment(chunk: np.ndarray, staging_dir: Path) -> StagedSegment:
    contiguous = np.ascontiguousarray(chunk, dtype="<f4")
    raw = memoryview(contiguous).cast("B")
    fd, tmp_name = tempfile.mkstemp(dir=str(staging_dir), prefix=".seg-", suffix=".f32.tmp")
    hasher = hashlib.sha256()
    try:
        _stream_raw_to_fd(fd, raw, hasher)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return StagedSegment(
        stage_path=Path(tmp_name),
        segment_sha256=hasher.hexdigest(),
        row_count=int(contiguous.shape[0]),
        byte_length=len(raw),
    )


def stage_vector_segments(
    normalized_vectors: np.ndarray,
    staging_dir: Path,
    *,
    expected_dim: int,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> tuple[StagedSegment, ...]:
    """Stream validated vectors into fixed-cap staged segment files, hashing each once."""
    vectors = _validate_stage_vectors(normalized_vectors, expected_dim=expected_dim)
    row_width = expected_dim * 4
    if type(max_segment_bytes) is not int or max_segment_bytes < row_width:
        raise ValueError(f"SEGMENT_MAX_BYTES_INVALID:{max_segment_bytes}:{row_width}")
    rows_per_segment = max_segment_bytes // row_width
    staging_dir = Path(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)
    total_rows = int(vectors.shape[0])
    return tuple(
        _write_one_staged_segment(vectors[start : min(start + rows_per_segment, total_rows)], staging_dir)
        for start in range(0, total_rows, rows_per_segment)
    )


def _lstat_segment(path: Path) -> os.stat_result:
    try:
        return path.lstat()
    except FileNotFoundError as exc:
        raise ValueError(f"PROVENANCE_SEGMENT_MISSING:{path.name}") from exc
    except OSError as exc:
        raise ValueError(f"PROVENANCE_SEGMENT_UNREADABLE:{path.name}") from exc


def _assert_regular_single_link(path: Path, info: os.stat_result) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"PROVENANCE_SEGMENT_SYMLINK_REFUSED:{path.name}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"PROVENANCE_SEGMENT_NOT_REGULAR:{path.name}")
    if info.st_nlink != 1:
        raise ValueError(f"PROVENANCE_SEGMENT_HARDLINK_REFUSED:{path.name}")


def _assert_sealed_segment_stat(path: Path, expected_bytes: int) -> os.stat_result:
    """Verify a sealed segment is a regular single-link read-only file of exact size."""
    info = _lstat_segment(path)
    _assert_regular_single_link(path, info)
    if (info.st_mode & 0o222) != 0:
        raise ValueError(f"PROVENANCE_SEGMENT_NOT_READONLY:{path.name}")
    if info.st_size != expected_bytes:
        raise ValueError(f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{path.name}:{info.st_size}!={expected_bytes}")
    return info


def _copy_stream_to_fd(src_path: Path, fd: int) -> None:
    with src_path.open("rb") as src, os.fdopen(fd, "wb") as dst:
        for block in iter(lambda: src.read(_STREAM_CHUNK_BYTES), b""):
            dst.write(block)
        dst.flush()
        os.fsync(dst.fileno())


def _copy_and_link_segment(seg: StagedSegment, segments_dir: Path, dest: Path) -> None:
    fd, local_tmp = tempfile.mkstemp(dir=str(segments_dir), prefix=".pub-", suffix=".f32.tmp")
    try:
        _copy_stream_to_fd(seg.stage_path, fd)
        os.chmod(local_tmp, 0o444)
        _link_or_verify_existing(Path(local_tmp), dest, seg.byte_length)
    finally:
        Path(local_tmp).unlink(missing_ok=True)


def _link_or_verify_existing(src: Path, dest: Path, expected_bytes: int) -> None:
    try:
        os.link(src, dest)
    except FileExistsError:
        _assert_sealed_segment_stat(dest, expected_bytes)


def _link_or_copy_segment(seg: StagedSegment, segments_dir: Path, dest: Path) -> None:
    os.chmod(seg.stage_path, 0o444)
    try:
        _link_or_verify_existing(seg.stage_path, dest, seg.byte_length)
    except OSError:
        _copy_and_link_segment(seg, segments_dir, dest)


def _publish_one_segment(seg: StagedSegment, segments_dir: Path) -> Path:
    if not _is_valid_sha256(seg.segment_sha256):
        raise ValueError(f"SEGMENT_DIGEST_INVALID:{seg.segment_sha256!r}")
    dest = segments_dir / f"{seg.segment_sha256}.f32"
    if dest.exists() or dest.is_symlink():
        _assert_sealed_segment_stat(dest, seg.byte_length)
    else:
        _link_or_copy_segment(seg, segments_dir, dest)
    seg.stage_path.unlink(missing_ok=True)
    return dest


def publish_staged_segments(
    staged_segments: Sequence[StagedSegment],
    segments_dir: Path,
) -> tuple[Path, ...]:
    """Publish staged segment files into ``segments/<segment_sha256>.f32`` with ``0o444`` mode."""
    segments_dir = Path(segments_dir)
    segments_dir.mkdir(parents=True, exist_ok=True)
    return tuple(_publish_one_segment(seg, segments_dir) for seg in staged_segments)


from persistent_local_index.segment_verify import (  # noqa: E402, F401
    _hash_segment_file,
    verify_segment_files,
)
