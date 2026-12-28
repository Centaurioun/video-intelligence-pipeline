"""Equivalence-gated batch cosine scoring over memmap or dense matrices."""
from __future__ import annotations

import numpy as np

_NATIVE_FLOAT32 = np.dtype(np.float32)


def _search_mod():
    import persistent_local_index.search as search_mod

    return search_mod


def _validate_batch_matrix(matrix: np.ndarray) -> np.ndarray:
    arr = np.asarray(matrix)
    if arr.ndim != 2:
        raise ValueError(f"VECTOR_SHAPE:{arr.shape}")
    if arr.dtype.kind not in "fiu":
        raise ValueError("VECTOR_DTYPE_INVALID")
    return arr


def _validate_batch_queries(matrix: np.ndarray, queries: np.ndarray) -> np.ndarray:
    if queries.ndim != 2 or queries.shape[1] != matrix.shape[1]:
        raise ValueError(f"QUERY_SHAPE:{queries.shape}!={matrix.shape[1]}")
    if queries.dtype.kind not in "fiu":
        raise ValueError("VECTOR_DTYPE_INVALID")
    queries_f32 = np.asarray(queries, dtype=np.float32)
    if not np.isfinite(queries_f32).all():
        raise ValueError("QUERY_NONFINITE")
    return queries_f32


def _validate_batch_inputs(
    matrix: np.ndarray, queries: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    validated_matrix = _validate_batch_matrix(matrix)
    queries_f32 = _validate_batch_queries(validated_matrix, queries)
    return validated_matrix, queries_f32


def _tiled_sgemm(matrix: np.ndarray, queries_f32: np.ndarray) -> np.ndarray:
    row_count = int(matrix.shape[0])
    query_count = int(queries_f32.shape[0])
    tile_rows = _search_mod()._SCORE_TILE_ROWS
    batch = np.empty((row_count, query_count), dtype=np.float32)
    for start in range(0, row_count, tile_rows):
        end = min(start + tile_rows, row_count)
        tile = np.asarray(matrix[start:end], dtype=np.float32)
        batch[start:end, :] = tile @ queries_f32.T
        del tile
    return batch


def _sgemm_batch_scores(matrix: np.ndarray, queries_f32: np.ndarray) -> np.ndarray:
    if matrix.dtype == _NATIVE_FLOAT32:
        batch = matrix @ queries_f32.T
    else:
        batch = _tiled_sgemm(matrix, queries_f32)
    if not np.isfinite(batch).all():
        raise ValueError("SCORES_NONFINITE")
    return batch.astype(np.float64)


def _scores_for_batch_sgemm(matrix: np.ndarray, queries: np.ndarray) -> list[np.ndarray]:
    with np.errstate(over="ignore", invalid="ignore"):
        validated_matrix, queries_f32 = _validate_batch_inputs(matrix, queries)
        if int(validated_matrix.shape[0]) == 0:
            return [np.empty(0, dtype=np.float64) for _ in range(int(queries.shape[0]))]
        batch_f64 = _sgemm_batch_scores(validated_matrix, queries_f32)
    return [np.ascontiguousarray(batch_f64[:, index]) for index in range(int(queries.shape[0]))]


def _as_2d_queries(query_matrix: np.ndarray) -> np.ndarray:
    queries = np.asarray(query_matrix)
    if queries.ndim == 1:
        return queries.reshape(1, -1)
    return queries


def _scores_for_batch(
    matrix: np.ndarray,
    query_matrix: np.ndarray,
    *,
    allow_sgemm: bool = False,
) -> list[np.ndarray]:
    """Compute per-query exact cosine score arrays for a batch of queries.

    Defaults to iterating zero-copy ``_scores_for`` (``sgemv``) so scores and
    boundary tie-breaking remain bit-for-bit identical to ``exact_top_k`` even
    when host BLAS ``sgemm`` introduces 1-ULP blocking differences. Callers
    that explicitly opt into ``allow_sgemm=True`` use zero-copy (or row-tiled)
    matrix-matrix multiplication ``matrix_f32 @ query_matrix_f32.T``.
    """
    queries = _as_2d_queries(query_matrix)
    query_count = int(queries.shape[0])
    if query_count == 0:
        return []
    if query_count == 1 or not allow_sgemm:
        scores_for = _search_mod()._scores_for
        return [scores_for(matrix, queries[index]) for index in range(query_count)]
    return _scores_for_batch_sgemm(matrix, queries)
