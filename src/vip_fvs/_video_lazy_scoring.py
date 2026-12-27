"""Lazy top-K exact float64-accumulated scoring over AdmittedVideoRevisionHandle."""
from __future__ import annotations

import math
from types import MappingProxyType
from typing import Any

import numpy as np

_SCORE_CHUNK_ROWS = 4096


def _require_query_ndarray(query_vector: np.ndarray, dimension: int) -> None:
    if not isinstance(query_vector, np.ndarray):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    if query_vector.shape != (dimension,):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")


def _require_finite_float32(query_vector: np.ndarray) -> np.ndarray:
    if query_vector.dtype != np.dtype("float32"):
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    if not np.isfinite(query_vector).all():
        raise ValueError("VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    return query_vector.astype(np.float64, copy=False)


def _validate_unit_norm(vector64: np.ndarray, tolerance: float, error_code: str) -> None:
    norm = float(np.linalg.norm(vector64))
    if not math.isfinite(norm):
        raise ValueError(error_code)
    if norm == 0.0:
        raise ValueError(error_code)
    if abs(norm - 1.0) > tolerance:
        raise ValueError(error_code)


def validate_query_vector_f64(
    query_vector: np.ndarray, dimension: int, tolerance: float,
) -> np.ndarray:
    """Validate float32 unit-normalized query vector and return float64 view."""
    _require_query_ndarray(query_vector, dimension)
    query64 = _require_finite_float32(query_vector)
    _validate_unit_norm(query64, tolerance, "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID")
    return query64


def validate_reference_embedding(
    embedding: Any, dimension: int, tolerance: float,
) -> np.ndarray:
    """Validate a prepared reference query embedding as a unit-normalized float32 vector."""
    query_vector = np.asarray(embedding, dtype=np.float32)
    if query_vector.shape != (dimension,):
        raise ValueError("REFERENCE_EMBEDDING_DIM_INVALID")
    if not np.isfinite(query_vector).all():
        raise ValueError("REFERENCE_EMBEDDING_DIM_INVALID")
    vector64 = query_vector.astype(np.float64, copy=False)
    _validate_unit_norm(vector64, tolerance, "REFERENCE_EMBEDDING_UNNORMALIZED")
    return query_vector


def _validate_profile(profile: Any) -> None:
    from .local_semantic import RealEG2Profile, SyntheticEG2Profile

    if not isinstance(profile, (SyntheticEG2Profile, RealEG2Profile)):
        raise ValueError("VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE")


def _validate_top_k(top_k: int) -> None:
    if type(top_k) is not int:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    if top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")


def _validated_handle_matrix(handle: Any, dimension: int) -> np.ndarray:
    matrix = handle.vector_matrix
    if matrix.ndim != 2:
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    if matrix.shape[1] != dimension:
        raise ValueError("VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID")
    return matrix


def _compute_scores_chunked(matrix: np.ndarray, query64: np.ndarray) -> np.ndarray:
    row_count = matrix.shape[0]
    scores = np.empty(row_count, dtype=np.float64)
    for start in range(0, row_count, _SCORE_CHUNK_ROWS):
        end = min(start + _SCORE_CHUNK_ROWS, row_count)
        chunk64 = matrix[start:end].astype(np.float64, copy=False)
        scores[start:end] = np.sum(chunk64 * query64, axis=1, dtype=np.float64)
    if not np.isfinite(scores).all():
        raise ValueError("VIDEO_RETRIEVAL_SCORE_NONFINITE")
    return scores


def _select_topk_cohort_row_ids(scores: np.ndarray, top_k: int) -> list[int]:
    """Select top-K row IDs including all score ties at the K-th boundary."""
    row_count = scores.shape[0]
    if row_count == 0:
        return []
    if top_k >= row_count:
        return list(range(row_count))
    kth_index = row_count - top_k
    partitioned = np.partition(scores, kth_index)
    threshold = partitioned[kth_index]
    return [int(idx) for idx in np.flatnonzero(scores >= threshold)]


def _hydrate_and_sort_candidates(
    handle: Any, scores: np.ndarray, candidate_ids: list[int], top_k: int,
) -> tuple[list[int], dict[int, Any]]:
    records = handle.fetch_records_by_row_ids(candidate_ids)
    if len(records) != len(candidate_ids):
        raise ValueError("VIDEO_RETRIEVAL_SNAPSHOT_ROW_COUNT_INVALID")
    ordered_ids = sorted(
        candidate_ids,
        key=lambda rid: (
            -float(scores[rid]),
            records[rid].expected_ordinal,
            records[rid].vector_row_id,
        ),
    )[:top_k]
    return ordered_ids, records


def build_video_search_hit(
    handle: Any, record: Any, profile_fingerprint: str, rank_and_score: tuple[int, float],
) -> Any:
    """Build one VideoWindowSearchHit from a snapshot/handle and hydrated record."""
    from .video_retrieval import VideoWindowSearchHit

    rank, score = rank_and_score
    metadata = record.metadata
    frames = tuple(MappingProxyType(dict(frame)) for frame in metadata["frames"])
    return VideoWindowSearchHit(
        rank=rank,
        score=score,
        generation_id=handle.generation_id,
        revision_id=handle.revision_id,
        video_space_id=handle.video_space_id,
        profile_fingerprint=profile_fingerprint,
        vector_row_id=record.vector_row_id,
        expected_ordinal=record.expected_ordinal,
        window_fingerprint=metadata["window_fingerprint"],
        source_sha256=metadata["source_sha256"],
        stream_index=metadata["stream_index"],
        start_pts=metadata["start_pts"],
        end_pts_exclusive=metadata["end_pts_exclusive"],
        timebase_num=metadata["timebase_num"],
        timebase_den=metadata["timebase_den"],
        occurrence_bindings=record.occurrence_bindings,
        frames=frames,
        policy=handle.policy,
        processor_receipt=record.processor_receipt,
    )


def score_video_window_handle(
    handle: Any, query_vector: np.ndarray, profile: Any, top_k: int,
) -> tuple[Any, ...]:
    """Score mmap vectors in float64 and lazily hydrate only top-K cohort metadata."""
    _validate_profile(profile)
    _validate_top_k(top_k)
    query64 = validate_query_vector_f64(
        query_vector, profile.dimension, profile.normalization_tolerance,
    )
    matrix = _validated_handle_matrix(handle, profile.dimension)
    if matrix.shape[0] == 0:
        return ()
    scores = _compute_scores_chunked(matrix, query64)
    candidate_ids = _select_topk_cohort_row_ids(scores, top_k)
    ordered_ids, records = _hydrate_and_sort_candidates(handle, scores, candidate_ids, top_k)
    return tuple(
        build_video_search_hit(
            handle, records[rid], profile.profile_fingerprint, (rank, float(scores[rid])),
        )
        for rank, rid in enumerate(ordered_ids, start=1)
    )
