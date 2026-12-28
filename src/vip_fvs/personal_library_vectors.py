"""Streaming SHA-256 verification and chunked vector scoring for sealed generations."""
from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

HASH_CHUNK_BYTES = 1024 * 1024
DEFAULT_VECTOR_CHUNK_ROWS = 32_768
MAX_VECTOR_CHUNK_BYTES = 16 * 1024 * 1024
SMALL_MATRIX_CACHE_LIMIT_BYTES = 1024 * 1024
MATRIX_CACHE_LIMIT_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class VectorReadSpec:
    """Parameters describing a verified sealed vectors artifact."""

    path: Path
    expected_sha256: str
    num_rows: int
    chunk_rows: int = DEFAULT_VECTOR_CHUNK_ROWS


@dataclass(frozen=True, slots=True)
class SearchScoreContext:
    """Metadata needed to build ranked search hits during chunked scoring."""

    identity: Any
    inventory_by_occ: dict[str, dict[str, Any]]
    top_k: int


def _stat_tuple(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _ensure_no_symlink(path: Path) -> None:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")


def _stat_regular_single_link(fd: int) -> tuple[int, int, int, int, int]:
    meta = os.fstat(fd)
    if not stat.S_ISREG(meta.st_mode):
        raise ValueError("PUBLICATION_METADATA")
    if meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return _stat_tuple(meta)


def _open_regular_nofollow(path: Path) -> tuple[int, tuple[int, int, int, int, int]]:
    _ensure_no_symlink(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        return fd, _stat_regular_single_link(fd)
    except Exception:
        os.close(fd)
        raise


def _hash_open_fd(fd: int, expected_size: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = os.read(fd, HASH_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        digest.update(chunk)
    if total != expected_size:
        raise ValueError("PUBLICATION_CHANGED")
    return digest.hexdigest(), total


def stream_file_sha256(path: Path) -> tuple[str, int]:
    """Compute SHA-256 and byte count of a regular non-symlink file using 1 MiB chunks."""
    fd, before = _open_regular_nofollow(path)
    try:
        digest_hex, total = _hash_open_fd(fd, before[2])
        if _stat_tuple(os.fstat(fd)) != before:
            raise ValueError("PUBLICATION_CHANGED")
        return digest_hex, total
    finally:
        os.close(fd)


def _vector_geometry(total_bytes: int, num_rows: int) -> int:
    if num_rows <= 0 or total_bytes <= 0:
        raise ValueError("LIBRARY_VECTOR_INVALID")
    row_stride = num_rows * 4
    if total_bytes % row_stride != 0:
        raise ValueError("LIBRARY_VECTOR_INVALID")
    return total_bytes // row_stride


def _bounded_chunk_rows(dim: int, requested_rows: int) -> int:
    row_bytes = dim * 4
    by_bytes = max(1, MAX_VECTOR_CHUNK_BYTES // row_bytes)
    return max(1, min(requested_rows, by_bytes))


def _read_exact_into(fd: int, target: bytearray) -> None:
    view = memoryview(target)
    offset = 0
    total = len(target)
    while offset < total:
        data = os.read(fd, min(HASH_CHUNK_BYTES, total - offset))
        if not data:
            raise ValueError("VECTOR_CHANGED")
        end = offset + len(data)
        view[offset:end] = data
        offset = end


def _verify_fd_sha256(
    fd: int, before: tuple[int, int, int, int, int], expected_sha256: str
) -> None:
    digest_hex, _ = _hash_open_fd(fd, before[2])
    if _stat_tuple(os.fstat(fd)) != before or digest_hex != expected_sha256:
        raise ValueError("VECTOR_CHANGED")


def iter_verified_vector_chunks(
    spec: VectorReadSpec,
) -> Iterator[tuple[int, np.ndarray]]:
    """Verify vector SHA-256 via streaming read, then yield bounded float32 row blocks."""
    fd, before = _open_regular_nofollow(spec.path)
    try:
        _verify_fd_sha256(fd, before, spec.expected_sha256)
        dim = _vector_geometry(before[2], spec.num_rows)
        rows_per_chunk = _bounded_chunk_rows(dim, spec.chunk_rows)
        os.lseek(fd, 0, os.SEEK_SET)
        start = 0
        while start < spec.num_rows:
            count = min(rows_per_chunk, spec.num_rows - start)
            buf = bytearray(count * dim * 4)
            _read_exact_into(fd, buf)
            block = np.frombuffer(buf, dtype="<f4").reshape(count, dim)
            yield start, block
            start += count
        if _stat_tuple(os.fstat(fd)) != before:
            raise ValueError("VECTOR_CHANGED")
    finally:
        os.close(fd)


def load_verified_matrix(spec: VectorReadSpec) -> np.ndarray:
    """Load a verified read-only float32 matrix in a single allocation without 2x copy."""
    fd, before = _open_regular_nofollow(spec.path)
    try:
        _verify_fd_sha256(fd, before, spec.expected_sha256)
        dim = _vector_geometry(before[2], spec.num_rows)
        os.lseek(fd, 0, os.SEEK_SET)
        matrix = np.empty((spec.num_rows, dim), dtype="<f4")
        raw_view = matrix.view(np.uint8).reshape(-1)
        offset = 0
        total = raw_view.size
        while offset < total:
            chunk = os.read(fd, min(HASH_CHUNK_BYTES, total - offset))
            if not chunk:
                raise ValueError("VECTOR_CHANGED")
            end = offset + len(chunk)
            raw_view[offset:end] = np.frombuffer(chunk, dtype=np.uint8)
            offset = end
        if _stat_tuple(os.fstat(fd)) != before:
            raise ValueError("VECTOR_CHANGED")
        matrix.setflags(write=False)
        return matrix
    finally:
        os.close(fd)


def _collect_block_rows(
    start: int,
    block: np.ndarray,
    row_to_key: dict[int, str],
    result: dict[str, np.ndarray],
) -> None:
    for offset in range(block.shape[0]):
        key = row_to_key.get(start + offset)
        if key is not None:
            vec = block[offset].copy()
            vec.setflags(write=False)
            result[key] = vec


def extract_verified_rows(
    spec: VectorReadSpec, row_to_key: dict[int, str]
) -> dict[str, np.ndarray]:
    """Extract only requested row vectors while streaming verified bounded chunks."""
    if not row_to_key:
        next(iter_verified_vector_chunks(spec), None)
        return {}
    result: dict[str, np.ndarray] = {}
    for start, block in iter_verified_vector_chunks(spec):
        _collect_block_rows(start, block, row_to_key, result)
    return result


def _validate_query_vector(query_vec: np.ndarray, dim: int) -> float:
    if query_vec.shape != (1, dim):
        raise ValueError("QUERY_VECTOR_INVALID")
    if not np.isfinite(query_vec).all():
        raise ValueError("QUERY_VECTOR_INVALID")
    norm = float(np.linalg.norm(query_vec))
    if not np.isclose(norm, 1.0, atol=1e-6):
        raise ValueError("QUERY_VECTOR_INVALID")
    return norm


def _score_block(block: np.ndarray, query_1d: np.ndarray, query_norm: float) -> np.ndarray:
    lengths = np.linalg.norm(block.astype(np.float64), axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError("LIBRARY_VECTOR_INVALID")
    return np.clip((block @ query_1d) / (lengths * query_norm), -1.0, 1.0)


def _hit_sort_key(hit: dict[str, Any]) -> tuple[float, str, str, str]:
    return (
        -hit["score"],
        hit["window_fingerprint"],
        hit["occurrence_id"],
        hit["source_revision_id"],
    )


def _row_hits(row: int, score_val: float, context: SearchScoreContext) -> list[dict[str, Any]]:
    identity = context.identity
    window = identity.expected_coverage[row]
    bindings = window["occurrence_bindings"]
    eligible = len(bindings) == 1
    hits: list[dict[str, Any]] = []
    for binding in bindings:
        occ_id = binding["occurrence_id"]
        inv = context.inventory_by_occ.get(occ_id, {})
        hits.append({
            "score": score_val,
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "video_space_id": identity.video_space_id,
            "window_fingerprint": window["window_fingerprint"],
            "expected_ordinal": window.get("expected_ordinal", row),
            "vector_row_id": row,
            "stream_index": window["stream_index"],
            "start_pts": window["start_pts"],
            "end_pts_exclusive": window["end_pts_exclusive"],
            "timebase_num": window["timebase_num"],
            "timebase_den": window["timebase_den"],
            "occurrence_id": occ_id,
            "source_revision_id": binding["source_revision_id"],
            "relative_path": inv.get("relative_path", ""),
            "source_sha256": inv.get("source_sha256", ""),
            "evidence_class": "MATCHED",
            "binding_eligible": eligible,
        })
    return hits


def _merge_chunk_scores(
    start_row: int,
    scores: np.ndarray,
    top_hits: list[dict[str, Any]],
    context: SearchScoreContext,
) -> list[dict[str, Any]]:
    if len(top_hits) >= context.top_k:
        indices = np.flatnonzero(scores >= top_hits[-1]["score"])
    else:
        indices = np.arange(scores.shape[0])
    if indices.size == 0:
        return top_hits
    merged = list(top_hits)
    for local_idx in indices:
        row = start_row + int(local_idx)
        merged.extend(_row_hits(row, float(scores[local_idx]), context))
    merged.sort(key=_hit_sort_key)
    return merged[: context.top_k]


def score_matrix_chunked(
    matrix: np.ndarray,
    query_vec: np.ndarray,
    context: SearchScoreContext,
) -> list[dict[str, Any]]:
    """Score an in-memory matrix in bounded chunks with exact tie-breaking."""
    query_norm = _validate_query_vector(query_vec, matrix.shape[1])
    query_1d = query_vec[0]
    chunk_rows = _bounded_chunk_rows(matrix.shape[1], DEFAULT_VECTOR_CHUNK_ROWS)
    top_hits: list[dict[str, Any]] = []
    for start in range(0, matrix.shape[0], chunk_rows):
        scores = _score_block(matrix[start : start + chunk_rows], query_1d, query_norm)
        top_hits = _merge_chunk_scores(start, scores, top_hits, context)
    return top_hits


def _select_small_cache(chunk_count: int, block: np.ndarray) -> np.ndarray | None:
    if chunk_count == 1 and block.nbytes <= SMALL_MATRIX_CACHE_LIMIT_BYTES:
        return block
    return None


def score_verified_vectors(
    spec: VectorReadSpec,
    query_vec: np.ndarray,
    context: SearchScoreContext,
) -> tuple[list[dict[str, Any]], np.ndarray | None]:
    """Stream-verify vectors, score in bounded chunks, and return top-K hits."""
    query_norm: float | None = None
    query_1d = query_vec[0]
    top_hits: list[dict[str, Any]] = []
    small_cache: np.ndarray | None = None
    for chunk_count, (start, block) in enumerate(iter_verified_vector_chunks(spec), start=1):
        if query_norm is None:
            query_norm = _validate_query_vector(query_vec, block.shape[1])
        scores = _score_block(block, query_1d, query_norm)
        top_hits = _merge_chunk_scores(start, scores, top_hits, context)
        small_cache = _select_small_cache(chunk_count, block)
    if small_cache is not None:
        small_cache.setflags(write=False)
    return top_hits, small_cache
