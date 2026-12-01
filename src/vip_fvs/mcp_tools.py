"""SDK-independent read-only handlers for the shared discovery service."""
from __future__ import annotations

from typing import Callable

from .discovery_service import DiscoveryRequest, DiscoveryResult, discover


_CANDIDATE_FIELDS = (
    "candidate_ref",
    "query",
    "rank",
    "score",
    "candidate_type",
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


def build_search_tool(
    context: object,
    *,
    discover_candidates: Callable[..., DiscoveryResult] = discover,
) -> Callable[..., dict[str, object]]:
    """Bind trusted process context to a bounded, locator-free search handler."""
    def search(query: str, top_k: int = 5) -> dict[str, object]:
        request = DiscoveryRequest(query=query, top_k=top_k)
        result = discover_candidates(request, context=context)
        return {
            "status": result.status,
            "index_availability": result.index_availability,
            "candidates": [
                {field: getattr(candidate, field) for field in _CANDIDATE_FIELDS}
                for candidate in result.candidates[:request.top_k]
            ],
        }

    return search


__all__ = ["build_search_tool"]
