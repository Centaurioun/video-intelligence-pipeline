"""Bounded offline query fan-out and rank fusion over shared discovery."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from .discovery_service import (
    DiscoveryCandidate,
    DiscoveryExecutionContext,
    DiscoveryRequest,
    DiscoveryResult,
    _error_code,
    _resolve_candidate_reference,
    discover,
)


MAX_FANOUT = 4
MAX_FUSION_TOP_K = 100
_RRF_K = 60


@dataclass(frozen=True)
class QueryScore:
    query: str
    rank: int
    raw_score: float


@dataclass(frozen=True)
class FusedCandidate:
    rank: int
    candidate: DiscoveryCandidate
    fused_score: float
    query_scores: tuple[QueryScore, ...]


@dataclass(frozen=True)
class MultiQueryResult:
    status: Literal["OK", "NO_MATCH", "ABSTAIN"]
    candidates: tuple[FusedCandidate, ...]
    queries: tuple[str, ...]
    error_code: str | None = None


def discover_multi_query(
    queries: Sequence[str], *, context: DiscoveryExecutionContext,
    top_k: int = 5, per_query_top_k: int = 5,
) -> MultiQueryResult:
    """Fuse at most four exact queries; any retrieval failure abstains the whole run."""
    if isinstance(queries, (str, bytes)) or not isinstance(queries, Sequence):
        raise ValueError("INVALID_MULTI_QUERY_SET")
    if not 1 <= len(queries) <= MAX_FANOUT:
        raise ValueError("INVALID_MULTI_QUERY_SET")
    exact_queries = tuple(queries)
    if (any(not isinstance(query, str) or not query.strip() for query in exact_queries)
            or len(set(exact_queries)) != len(exact_queries)):
        raise ValueError("INVALID_MULTI_QUERY_SET")
    if (type(top_k) is not int or not 1 <= top_k <= MAX_FUSION_TOP_K
            or type(per_query_top_k) is not int
            or not 1 <= per_query_top_k <= MAX_FUSION_TOP_K):
        raise ValueError("INVALID_MULTI_QUERY_TOP_K")

    buckets: dict[tuple[object, ...], dict[str, object]] = {}
    try:
        spec = context.engine.build_generation_spec(context.semantic_space)
        fanout_identity = (spec.generation_id, spec.space_id)
    except Exception:
        return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
    for query in exact_queries:
        try:
            before = context.engine.build_generation_spec(context.semantic_space)
            if (before.generation_id, before.space_id) != fanout_identity:
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        except Exception:
            return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
        try:
            result: DiscoveryResult = discover(
                DiscoveryRequest(query, per_query_top_k), context=context
            )
        except Exception as exc:
            return MultiQueryResult("ABSTAIN", (), exact_queries, _error_code(exc))
        try:
            after = context.engine.build_generation_spec(context.semantic_space)
            if (after.generation_id, after.space_id) != fanout_identity:
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        except Exception:
            return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
        if result.status in {"ERROR", "UNAVAILABLE"}:
            return MultiQueryResult("ABSTAIN", (), exact_queries, result.error_code)
        seen_in_query: set[tuple[object, ...]] = set()
        for candidate in result.candidates:
            try:
                binding = _resolve_candidate_reference(context, candidate.candidate_ref)
                internal = binding.candidate
                if (binding.generation_id, binding.semantic_space_id) != fanout_identity:
                    return MultiQueryResult("ABSTAIN", (), exact_queries,
                                            "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
                identity = (
                    binding.source_revision_id,
                    binding.source_occurrence_id,
                    getattr(internal, "source_sample_pts"),
                    getattr(internal, "source_timebase_num"),
                    getattr(internal, "source_timebase_den"),
                    getattr(internal, "selected_stream_index", None),
                )
            except Exception:
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_REFERENCE_UNRESOLVABLE")
            if identity in seen_in_query:
                continue
            seen_in_query.add(identity)
            bucket = buckets.setdefault(identity, {
                "candidate": candidate, "rank_sum": 0.0, "scores": []
            })
            bucket["rank_sum"] = float(bucket["rank_sum"]) + 1.0 / (_RRF_K + candidate.rank)
            bucket["scores"].append(QueryScore(query, candidate.rank, candidate.score))

    ordered = sorted(
        buckets.items(),
        key=lambda item: (-float(item[1]["rank_sum"]), tuple(map(str, item[0]))),
    )[:top_k]
    fused = tuple(
        FusedCandidate(
            rank=rank,
            candidate=bucket["candidate"],
            fused_score=float(bucket["rank_sum"]),
            query_scores=tuple(bucket["scores"]),
        )
        for rank, (_, bucket) in enumerate(ordered, start=1)
    )
    return MultiQueryResult("OK" if fused else "NO_MATCH", fused, exact_queries)


__all__ = ["FusedCandidate", "MultiQueryResult", "QueryScore", "discover_multi_query"]
