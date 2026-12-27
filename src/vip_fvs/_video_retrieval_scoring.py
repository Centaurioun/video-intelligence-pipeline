"""Chunked float64 vector scoring helpers for admitted video snapshots."""
from __future__ import annotations

from collections.abc import Callable, Sequence
import numpy as np


_SCORE_CHUNK_ROWS = 1024


def _validate_chunk_norms(chunk64: np.ndarray, tolerance: float) -> None:
    norms = np.linalg.norm(chunk64, axis=1)
    if not np.isfinite(norms).all():
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if bool(np.any(norms == 0.0)):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if bool(np.any(np.abs(norms - 1.0) > tolerance)):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")


def _validate_and_score_chunk(
    chunk: np.ndarray, query64: np.ndarray, tolerance: float,
) -> list[float]:
    if not np.isfinite(chunk).all():
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    chunk64 = chunk.astype(np.float64, copy=False)
    _validate_chunk_norms(chunk64, tolerance)
    chunk_scores = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
    if not np.isfinite(chunk_scores).all():
        raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
    return [float(score) for score in chunk_scores.tolist()]


def _validate_matrix_contract(matrix: object, row_count: int, dimension: int) -> np.ndarray:
    if not isinstance(matrix, np.ndarray):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if matrix.ndim != 2 or matrix.shape != (row_count, dimension):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if matrix.dtype != np.dtype("<f4"):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    return matrix


def _extract_valid_matrix(
    vectors: object, row_count: int, dimension: int,
) -> np.ndarray | None:
    as_array = getattr(vectors, "as_float32_array", None)
    if not callable(as_array):
        return None
    return _validate_matrix_contract(as_array(), row_count, dimension)


def _stack_sequence_chunk(
    vectors: Sequence[bytes], start: int, end: int, dimension: int,
) -> np.ndarray:
    rows: list[np.ndarray] = []
    for idx in range(start, end):
        vector = np.frombuffer(vectors[idx], dtype="<f4")
        if vector.shape != (dimension,) or not np.isfinite(vector).all():
            raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
        rows.append(vector)
    return np.stack(rows)


def score_snapshot_vectors_chunked(
    vectors: Sequence[bytes],
    query_vector: np.ndarray,
    dimension: int,
    tolerance: float,
) -> list[tuple[float, int]]:
    """Score contiguous mmap/buffer or legacy byte-sequence vectors in bounded float64 chunks."""
    row_count = len(vectors)
    query64 = query_vector.astype(np.float64, copy=False)
    matrix = _extract_valid_matrix(vectors, row_count, dimension)
    scored: list[tuple[float, int]] = []
    for start in range(0, row_count, _SCORE_CHUNK_ROWS):
        end = min(row_count, start + _SCORE_CHUNK_ROWS)
        chunk = matrix[start:end] if matrix is not None else _stack_sequence_chunk(vectors, start, end, dimension)
        scores = _validate_and_score_chunk(chunk, query64, tolerance)
        scored.extend((score, start + offset) for offset, score in enumerate(scores))
    return scored


def load_snapshot_with_optional_loader(
    paths: object,
    expected_trust: object,
    default_loader: Callable[[object, object], object],
    override_loader: object | None,
) -> object:
    """Invoke override_loader when callable, otherwise fall back to default_loader."""
    loader = override_loader if callable(override_loader) else default_loader
    return loader(paths, expected_trust)
