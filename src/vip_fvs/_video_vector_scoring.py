"""Private chunked vector validation and float64 inner-product scoring helpers for video_retrieval."""
from __future__ import annotations

from collections.abc import Sequence
import math

import numpy as np

from persistent_local_index.video_persistence import ReadOnlyVectorSequence


VECTOR_SCORE_CHUNK_ROWS = 4096


def valid_unit_norms(norms: np.ndarray, tolerance: float) -> bool:
    """Return True iff every L2 norm is finite, non-zero, and within tolerance of 1.0."""
    if not np.isfinite(norms).all():
        return False
    if np.any(norms == 0.0):
        return False
    return not bool(np.any(np.abs(norms - 1.0) > tolerance))


def validate_vector_matrix_chunks(matrix: np.ndarray, tolerance: float) -> bool:
    """Validate finiteness and unit L2 norms in bounded float64 chunks."""
    for start in range(0, len(matrix), VECTOR_SCORE_CHUNK_ROWS):
        chunk = matrix[start:start + VECTOR_SCORE_CHUNK_ROWS]
        if not np.isfinite(chunk).all():
            return False
        norms = np.linalg.norm(chunk.astype(np.float64), axis=1)
        if not valid_unit_norms(norms, tolerance):
            return False
    return True


def _score_single_chunk(
    query64: np.ndarray,
    chunk: np.ndarray,
    start: int,
    tolerance: float,
) -> list[tuple[float, int]]:
    if not np.isfinite(chunk).all():
        raise ValueError("VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID")
    chunk64 = chunk.astype(np.float64)
    norms = np.linalg.norm(chunk64, axis=1)
    if not valid_unit_norms(norms, tolerance):
        raise ValueError("VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID")
    chunk_scores = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
    if not np.isfinite(chunk_scores).all():
        raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
    return [
        (float(score_val), start + offset)
        for offset, score_val in enumerate(chunk_scores.tolist())
    ]


def score_matrix_chunks(
    query64: np.ndarray,
    window_vectors: np.ndarray,
    tolerance: float,
) -> tuple[tuple[float, int], ...]:
    """Validate and accumulate float64 inner products in bounded row chunks."""
    scored: list[tuple[float, int]] = []
    for start in range(0, len(window_vectors), VECTOR_SCORE_CHUNK_ROWS):
        chunk = window_vectors[start:start + VECTOR_SCORE_CHUNK_ROWS]
        scored.extend(_score_single_chunk(query64, chunk, start, tolerance))
    return tuple(scored)


def _extract_readonly_matrix(
    vectors: ReadOnlyVectorSequence,
    row_count: int,
    dimension: int,
    tolerance: float,
) -> np.ndarray:
    matrix = vectors.as_float32_matrix()
    if matrix.shape != (row_count, dimension):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if not validate_vector_matrix_chunks(matrix, tolerance):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    return matrix


def _valid_scalar_unit_norm(vector: np.ndarray, tolerance: float) -> bool:
    vector_norm = float(np.linalg.norm(vector.astype(np.float64, copy=False)))
    if not math.isfinite(vector_norm):
        return False
    if vector_norm == 0.0:
        return False
    return abs(vector_norm - 1.0) <= tolerance


def _decode_validated_row_vector(
    vector_bytes: bytes | memoryview,
    dimension: int,
    tolerance: float,
) -> np.ndarray:
    vector = np.frombuffer(vector_bytes, dtype="<f4")
    if vector.shape != (dimension,):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if not np.isfinite(vector).all():
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if not _valid_scalar_unit_norm(vector, tolerance):
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    return vector


def _extract_sequence_matrix(
    vectors: Sequence[bytes | memoryview],
    dimension: int,
    tolerance: float,
) -> np.ndarray:
    rows = [
        _decode_validated_row_vector(vector_bytes, dimension, tolerance)
        for vector_bytes in vectors
    ]
    return np.stack(rows)


def extract_validated_snapshot_matrix(
    vectors: Sequence[bytes | memoryview],
    row_count: int,
    dimension: int,
    tolerance: float,
) -> np.ndarray:
    """Validate snapshot vectors and return a (row_count, dimension) float32 matrix."""
    if isinstance(vectors, ReadOnlyVectorSequence):
        return _extract_readonly_matrix(vectors, row_count, dimension, tolerance)
    return _extract_sequence_matrix(vectors, dimension, tolerance)
