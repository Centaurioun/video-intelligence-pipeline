"""SDK-independent read-only handlers for the shared discovery service."""
from __future__ import annotations

from typing import Callable, Mapping

from persistent_local_index.search import MetadataFilter

from .discovery_service import (
    DiscoveryRequest,
    DiscoveryResult,
    SimilarityMode,
    SimilarityRequest,
    _SAFE_ERROR_CODES,
    discover,
    discover_similar,
    resolve_candidate_reference as _resolve_candidate_reference,
)

_SAFE_HANDLER_ERROR_CODES = _SAFE_ERROR_CODES | frozenset({
    "INVALID_MULTI_QUERY_SET",
    "INVALID_MULTI_QUERY_TOP_K",
    "DISCOVERY_QUERY_REQUIRED",
    "DISCOVERY_QUERY_TOO_LONG",
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_STORAGE_UNAVAILABLE",
    "INVALID_HYBRID_QUERY",
    "INVALID_HYBRID_TOP_K",
    "HYBRID_METADATA_FILTER_UNSUPPORTED",
    "POINT_METADATA_SNAPSHOT_REQUIRED",
    "INVALID_EXPECTED_METADATA_SNAPSHOT",
    "HYBRID_SINGLE_SOURCE_REVISION_REQUIRED",
    "HYBRID_ACTIVE_CONTEXT_MISMATCH",
    "HYBRID_DENSE_IDENTITY_UNVERIFIED",
    "LEXICAL_CANONICAL_MATERIALIZATION_FAILED",
    "LEXICAL_PAYLOAD_EQUIVALENCE_MISMATCH",
    "LEXICAL_METADATA_SNAPSHOT_MISMATCH",
    "LEXICAL_SIDECAR_UNAVAILABLE",
    "LEXICAL_SIDECAR_CORRUPT_OR_UNREADABLE",
    "DERIVED_STORAGE_CANNOT_ALIAS_CANONICAL_INDEX",
    "VIDEO_QUERY_CHECKED_SYNTHETIC_RUNTIME_REQUIRED",
    "VIDEO_QUERY_ADMISSION_IDENTITY_INVALID",
    "VIDEO_QUERY_STORAGE_UNAVAILABLE",
    "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER",
    "INDEX_ROOT_PATH_NUL_REFUSED",
    "INDEX_ROOT_UNREADABLE",
    "INDEX_ROOT_SYMLINK_REFUSED",
    "INDEX_ROOT_NOT_DIRECTORY",
})


_CANDIDATE_FIELDS = (
    "candidate_ref",
    "generation_ref",
    "semantic_space_ref",
    "source_revision_ref",
    "source_occurrence_ref",
    "query",
    "rank",
    "score",
    "candidate_type",
    "interval_availability",
    "interval_start_pts",
    "interval_end_pts_exclusive",
    "interval_timebase_num",
    "interval_timebase_den",
    "interval_provenance",
    "evidence_class",
    "binding_eligible",
    "source_sample_pts",
    "source_timebase_num",
    "source_timebase_den",
    "selected_stream_index",
    "stream_attribution_state",
    "occurrence_identity_state",
    "source_availability",
    "preview_availability",
)


def _project_candidate(candidate: object) -> dict[str, object]:
    return {
        field: getattr(candidate, field, "UNAVAILABLE" if field == "interval_availability" else None)
        for field in _CANDIDATE_FIELDS
    }


def _error_response(exc: Exception) -> dict[str, object]:
    raw = str(exc).partition(":")[0]
    code = raw if raw in _SAFE_HANDLER_ERROR_CODES else "DISCOVERY_FAILED"
    return {
        "status": "ERROR",
        "index_availability": "NOT_OBSERVED",
        "error_code": code,
        "candidates": [],
    }


def build_search_tool(
    context: object,
    *,
    discover_candidates: Callable[..., DiscoveryResult] = discover,
) -> Callable[..., dict[str, object]]:
    """Bind trusted process context to a bounded, locator-free search handler."""
    def search(query: str, top_k: int = 5, metadata_filter: Mapping[str, object] | None = None) -> dict[str, object]:
        try:
            if metadata_filter is not None:
                allowed = {"codec", "min_width", "max_width", "min_height", "max_height", "stream_index"}
                if not isinstance(metadata_filter, Mapping) or set(metadata_filter) - allowed:
                    raise ValueError("INVALID_METADATA_FILTER")
                metadata_filter = MetadataFilter(**metadata_filter)
            request = DiscoveryRequest(query=query, top_k=top_k, metadata_filter=metadata_filter)
            result = discover_candidates(request, context=context)
            return {
                "status": result.status,
                "index_availability": result.index_availability,
                "error_code": (
                    result.error_code
                    if result.error_code in _SAFE_HANDLER_ERROR_CODES
                    else "DISCOVERY_FAILED" if result.error_code is not None else None
                ),
                "metadata_filter_state": getattr(result, "metadata_filter_state", "NOT_APPLICABLE"),
                "metadata_unknown_rows": getattr(result, "metadata_unknown_rows", 0),
                "candidates": [
                    _project_candidate(candidate)
                    for candidate in result.candidates[:request.top_k]
                ],
            }
        except Exception as exc:
            return _error_response(exc)

    return search


def build_candidate_detail_tool(context: object) -> Callable[..., dict[str, object]]:
    """Resolve a transient search ref while it remains in the context store."""
    def candidate_detail(candidate_ref: str) -> dict[str, object]:
        try:
            binding = _resolve_candidate_reference(context, candidate_ref)
            return {
                "status": "OK",
                "error_code": None,
                "candidate": _project_candidate(binding.public_candidate),
            }
        except Exception as exc:
            result = _error_response(exc)
            return {
                "status": result["status"],
                "error_code": result["error_code"],
                "candidate": None,
            }

    return candidate_detail


def build_similarity_tool(context: object) -> Callable[..., dict[str, object]]:
    def similar(candidate_ref: str, mode: str, top_k: int = 5) -> dict[str, object]:
        try:
            try:
                similarity_mode = SimilarityMode(mode.upper())
            except (AttributeError, ValueError) as exc:
                raise ValueError("SIMILARITY_MODE_INVALID") from exc
            result = discover_similar(
                SimilarityRequest(candidate_ref, similarity_mode, top_k),
                context=context,
            )
            return {
                "status": result.status,
                "index_availability": result.index_availability,
                "operation": result.operation,
                "similarity_mode": result.similarity_mode,
                "similarity_description": getattr(result, "similarity_description", None),
                "seed_candidate_ref": result.seed_candidate_ref,
                "error_code": result.error_code,
                "candidates": [_project_candidate(candidate) for candidate in result.candidates[:top_k]],
            }
        except Exception as exc:
            return _error_response(exc)
    return similar


def build_search_intelligence_tool(context: object) -> Callable[..., dict[str, object]]:
    """Expose bounded deterministic terminology expansion through shared discovery."""
    def search_intelligence(query: str, top_k: int = 5,
                            per_query_top_k: int = 5,
                            metadata_filter: Mapping[str, object] | None = None) -> dict[str, object]:
        try:
            from .multi_query import discover_with_terminology

            if metadata_filter is not None:
                allowed = {"codec", "min_width", "max_width", "min_height", "max_height", "stream_index"}
                if not isinstance(metadata_filter, Mapping) or set(metadata_filter) - allowed:
                    raise ValueError("INVALID_METADATA_FILTER")
                metadata_filter = MetadataFilter(**metadata_filter)
            result = discover_with_terminology(
                query, context=context, top_k=top_k, per_query_top_k=per_query_top_k,
                metadata_filter=metadata_filter,
            )
            retrieval = result.retrieval
            return {
                "status": retrieval.status,
                "error_code": retrieval.error_code,
                "metadata_filter_state": retrieval.metadata_filter_state,
                "metadata_unknown_rows": retrieval.metadata_unknown_rows,
                "original_query": result.original_query,
                "terminology": {
                    "lookup_key": result.terminology.lookup_key,
                    "canonical_terms": list(result.terminology.canonical_terms),
                    "status": result.terminology.status.value,
                },
                "queries": list(retrieval.queries),
                "candidates": [
                    {
                        **_project_candidate(fused.candidate),
                        "fused_rank": fused.rank,
                        "fused_score": fused.fused_score,
                        "query_scores": [
                            {"query": item.query, "rank": item.rank, "raw_score": item.raw_score}
                            for item in fused.query_scores
                        ],
                    }
                    for fused in retrieval.candidates
                ],
            }
        except Exception as exc:
            return _error_response(exc)

    return search_intelligence


def build_hybrid_point_search_tool(context: object) -> Callable[..., dict[str, object]]:
    """Expose shared hybrid dense+FTS5 point retrieval from startup-bound trust."""
    def search_hybrid(query: str, top_k: int = 10, per_query_top_k: int = 10) -> dict[str, object]:
        try:
            from .hybrid_product_serving import search_admitted_points_hybrid

            return dict(search_admitted_points_hybrid(
                query=query,
                context=context,
                top_k=top_k,
                per_query_top_k=per_query_top_k,
            ))
        except Exception as exc:
            return _error_response(exc)

    return search_hybrid


def build_video_search_tool(
    *,
    index_root: object,
    generation_id: str,
    revision_id: str,
    admission_receipt_sha256: str,
    runtime: object,
) -> Callable[..., dict[str, object]]:
    """Expose shared ordered-video serving from startup-bound trust."""
    from pathlib import Path

    bound_root = Path(index_root)

    def search_video(query: str, top_k: int = 10) -> dict[str, object]:
        try:
            from .video_serving import search_admitted_video

            return dict(search_admitted_video(
                index_root=bound_root,
                generation_id=generation_id,
                revision_id=revision_id,
                admission_receipt_sha256=admission_receipt_sha256,
                runtime=runtime,
                query=query,
                top_k=top_k,
            ))
        except Exception as exc:
            return _error_response(exc)

    return search_video


__all__ = [
    "build_search_tool",
    "build_candidate_detail_tool",
    "build_similarity_tool",
    "build_search_intelligence_tool",
    "build_hybrid_point_search_tool",
    "build_video_search_tool",
    "build_product_handlers",
]


def build_product_handlers(
    *,
    video_config: Mapping[str, object] | None = None,
    hybrid_runtime: object | None = None,
    **context_options: object,
) -> dict[str, Callable[..., dict[str, object]]]:
    """Construct the existing read-only handlers from trusted process startup."""
    from dataclasses import replace
    from .trusted_discovery_context import build_trusted_discovery_context

    context = build_trusted_discovery_context(**context_options)
    hybrid_context = replace(context, runtime=hybrid_runtime) if hybrid_runtime is not None else context
    handlers: dict[str, Callable[..., dict[str, object]]] = {
        "search": build_search_tool(context),
        "candidate_detail": build_candidate_detail_tool(context),
        "similarity": build_similarity_tool(context),
        "search_intelligence": build_search_intelligence_tool(context),
        "search_hybrid": build_hybrid_point_search_tool(hybrid_context),
    }
    if video_config is not None:
        handlers["search_video"] = build_video_search_tool(
            index_root=video_config["index_root"],
            generation_id=str(video_config["generation_id"]),
            revision_id=str(video_config["revision_id"]),
            admission_receipt_sha256=str(video_config["admission_receipt_sha256"]),
            runtime=video_config["runtime"],
        )
    return handlers

