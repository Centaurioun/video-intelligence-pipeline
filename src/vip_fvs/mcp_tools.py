"""SDK-independent read-only handlers for the shared discovery service."""
from __future__ import annotations

from typing import Callable

from .discovery_service import (
    DiscoveryRequest,
    DiscoveryResult,
    _SAFE_ERROR_CODES,
    _resolve_candidate_reference,
    discover,
)

_SAFE_HANDLER_ERROR_CODES = _SAFE_ERROR_CODES | frozenset({
    "DISCOVERY_QUERY_REQUIRED",
    "DISCOVERY_QUERY_TOO_LONG",
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_STORAGE_UNAVAILABLE",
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
    return {field: getattr(candidate, field) for field in _CANDIDATE_FIELDS}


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
    def search(query: str, top_k: int = 5) -> dict[str, object]:
        try:
            request = DiscoveryRequest(query=query, top_k=top_k)
            result = discover_candidates(request, context=context)
            return {
                "status": result.status,
                "index_availability": result.index_availability,
                "error_code": (
                    result.error_code
                    if result.error_code in _SAFE_HANDLER_ERROR_CODES
                    else "DISCOVERY_FAILED" if result.error_code is not None else None
                ),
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


__all__ = ["build_search_tool", "build_candidate_detail_tool"]

