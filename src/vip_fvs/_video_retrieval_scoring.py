"""Chunked float64 vector scoring helpers for admitted video snapshots."""
from __future__ import annotations

from collections.abc import Callable, Sequence
import numpy as np


_SCORE_CHUNK_ROWS = 1024


def _require_persisted_vector(valid: bool) -> None:
    if not valid:
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")


def _validate_chunk_norms(chunk64: np.ndarray, tolerance: float) -> None:
    norms = np.linalg.norm(chunk64, axis=1)
    valid = np.isfinite(norms) & (norms != 0.0) & (np.abs(norms - 1.0) <= tolerance)
    _require_persisted_vector(bool(valid.all()))


def _validate_and_score_chunk(
    chunk: np.ndarray, query64: np.ndarray, tolerance: float,
) -> list[float]:
    _require_persisted_vector(bool(np.isfinite(chunk).all()))
    chunk64 = chunk.astype(np.float64, copy=False)
    _validate_chunk_norms(chunk64, tolerance)
    chunk_scores = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
    if not np.isfinite(chunk_scores).all():
        raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
    return chunk_scores.tolist()


def _validate_matrix_contract(matrix: object, row_count: int, dimension: int) -> np.ndarray:
    _require_persisted_vector(isinstance(matrix, np.ndarray))
    _require_persisted_vector(matrix.ndim == 2)
    _require_persisted_vector(matrix.shape == (row_count, dimension))
    _require_persisted_vector(matrix.dtype == np.dtype("<f4"))
    return matrix


def _extract_valid_matrix(
    vectors: object, row_count: int, dimension: int,
) -> np.ndarray | None:
    as_array = getattr(vectors, "as_float32_array", None)
    if not callable(as_array):
        return None
    return _validate_matrix_contract(as_array(), row_count, dimension)


def _decode_sequence_vector(raw: bytes, dimension: int) -> np.ndarray:
    vector = np.frombuffer(raw, dtype="<f4")
    _require_persisted_vector(vector.shape == (dimension,))
    _require_persisted_vector(bool(np.isfinite(vector).all()))
    return vector


def _stack_sequence_chunk(
    vectors: Sequence[bytes], start: int, end: int, dimension: int,
) -> np.ndarray:
    return np.stack([_decode_sequence_vector(vectors[idx], dimension) for idx in range(start, end)])


def _select_vector_chunk(
    vectors: Sequence[bytes], matrix: np.ndarray | None, bounds: tuple[int, int], dimension: int,
) -> np.ndarray:
    start, end = bounds
    if matrix is not None:
        return matrix[start:end]
    return _stack_sequence_chunk(vectors, start, end, dimension)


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
        chunk = _select_vector_chunk(vectors, matrix, (start, end), dimension)
        scores = _validate_and_score_chunk(chunk, query64, tolerance)
        scored.extend(zip(scores, range(start, end)))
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
