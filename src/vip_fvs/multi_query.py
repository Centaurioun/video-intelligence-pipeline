"""Bounded offline query fan-out and rank fusion over shared discovery."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Literal, Sequence
from persistent_local_index.search import MetadataFilter

from .discovery_service import (
    _reference_scope,
    DiscoveryCandidate,
    DiscoveryExecutionContext,
    DiscoveryRequest,
    DiscoveryResult,
    _error_code,
    _resolve_candidate_reference,
    discover,
)
from .query_modality import TerminologyResolution, resolve_terminology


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
    metadata_filter_state: Literal["COMPLETE", "PARTIAL", "NOT_APPLICABLE"] = "NOT_APPLICABLE"
    metadata_unknown_rows: int = 0


@dataclass(frozen=True)
class TerminologySearchResult:
    original_query: str
    terminology: TerminologyResolution
    retrieval: MultiQueryResult


def _record_bucket_hit(
    bucket: dict[str, object],
    query: str,
    candidate: DiscoveryCandidate,
    binding: object,
) -> None:
    current: DiscoveryCandidate = bucket["candidate"]
    if (candidate.rank, -candidate.score) < (current.rank, -current.score):
        bucket["candidate"] = candidate
        bucket["binding"] = binding
    bucket["rank_sum"] = float(bucket["rank_sum"]) + 1.0 / (_RRF_K + candidate.rank)
    bucket["scores"].append(QueryScore(query, candidate.rank, candidate.score))


def discover_multi_query(
    queries: Sequence[str], *, context: DiscoveryExecutionContext,
    top_k: int = 5, per_query_top_k: int = 5,
    metadata_filter: MetadataFilter | None = None,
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
    if metadata_filter is not None and not isinstance(metadata_filter, MetadataFilter):
        raise ValueError("INVALID_METADATA_FILTER")

    buckets: dict[tuple[object, ...], dict[str, object]] = {}
    coverage_states: list[str] = []
    unknown_rows: list[int] = []
    try:
        spec = context.engine.build_generation_spec(context.semantic_space)
        fanout_identity = (spec.generation_id, spec.space_id)
        fanout_scope = _reference_scope(context, spec)
        context.reference_store.activate_scope(fanout_scope)
    except Exception:
        return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
    for query in exact_queries:
        try:
            before = context.engine.build_generation_spec(context.semantic_space)
            if ((before.generation_id, before.space_id) != fanout_identity
                    or _reference_scope(context, before) != fanout_scope):
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        except Exception:
            return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
        try:
            result: DiscoveryResult = discover(
                DiscoveryRequest(query, per_query_top_k, metadata_filter), context=context
            )
        except Exception as exc:
            return MultiQueryResult("ABSTAIN", (), exact_queries, _error_code(exc))
        try:
            after = context.engine.build_generation_spec(context.semantic_space)
            if ((after.generation_id, after.space_id) != fanout_identity
                    or _reference_scope(context, after) != fanout_scope):
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        except Exception:
            return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")
        if result.status in {"ERROR", "UNAVAILABLE"}:
            return MultiQueryResult("ABSTAIN", (), exact_queries, result.error_code)
        coverage_states.append(getattr(result, "metadata_filter_state", "NOT_APPLICABLE"))
        unknown_rows.append(getattr(result, "metadata_unknown_rows", 0))
        seen_in_query: set[tuple[object, ...]] = set()
        for candidate in result.candidates:
            try:
                binding = _resolve_candidate_reference(context, candidate.candidate_ref)
                internal = binding.candidate
                if (binding.generation_id, binding.semantic_space_id) != fanout_identity:
                    return MultiQueryResult("ABSTAIN", (), exact_queries,
                                            "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
                occurrence_verified = (
                    isinstance(binding.source_occurrence_id, str)
                    and getattr(internal, "occurrence_identity_state", None) == "VERIFIED"
                    and getattr(internal, "stream_attribution_state", None) == "VERIFIED"
                    and type(getattr(internal, "selected_stream_index", None)) is int
                )
                identity = (
                    (binding.source_revision_id, binding.source_occurrence_id,
                     getattr(internal, "source_sample_pts"),
                     getattr(internal, "source_timebase_num"),
                     getattr(internal, "source_timebase_den"),
                     getattr(internal, "selected_stream_index"))
                    if occurrence_verified else
                    ("UNVERIFIED_IDENTITY", query, candidate.rank, candidate.candidate_ref)
                )
            except Exception:
                return MultiQueryResult("ABSTAIN", (), exact_queries,
                                        "DISCOVERY_REFERENCE_UNRESOLVABLE")
            if identity in seen_in_query:
                continue
            seen_in_query.add(identity)
            bucket = buckets.setdefault(identity, {
                "candidate": candidate, "binding": binding,
                "rank_sum": 0.0, "scores": []
            })
            _record_bucket_hit(bucket, query, candidate, binding)

    try:
        final_spec = context.engine.build_generation_spec(context.semantic_space)
        if ((final_spec.generation_id, final_spec.space_id) != fanout_identity
                or _reference_scope(context, final_spec) != fanout_scope):
            return MultiQueryResult("ABSTAIN", (), exact_queries,
                                    "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
    except Exception:
        return MultiQueryResult("ABSTAIN", (), exact_queries, "DISCOVERY_CONTEXT_UNAVAILABLE")

    ordered = sorted(
        buckets.items(),
        key=lambda item: (-float(item[1]["rank_sum"]), tuple(map(str, item[0]))),
    )[:min(top_k, context.reference_store.capacity)]
    # Fan-out can evict early query refs. Re-register only the bounded winners so
    # every returned candidate remains resolvable in this execution context.
    for _, bucket in ordered:
        candidate = bucket["candidate"]
        if not context.reference_store.register(
            candidate.candidate_ref, bucket["binding"], scope=fanout_scope
        ):
            return MultiQueryResult("ABSTAIN", (), exact_queries,
                                    "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
    fused = tuple(
        FusedCandidate(
            rank=rank,
            candidate=bucket["candidate"],
            fused_score=float(bucket["rank_sum"]),
            query_scores=tuple(bucket["scores"]),
        )
        for rank, (_, bucket) in enumerate(ordered, start=1)
    )
    filter_state = (
        "NOT_APPLICABLE" if metadata_filter is None else
        "PARTIAL" if "PARTIAL" in coverage_states else "COMPLETE"
    )
    return MultiQueryResult(
        "OK" if fused else "NO_MATCH", fused, exact_queries,
        metadata_filter_state=filter_state,
        metadata_unknown_rows=max(unknown_rows, default=0),
    )


def discover_with_terminology(
    query: str, *, context: DiscoveryExecutionContext,
    top_k: int = 5, per_query_top_k: int = 5,
    metadata_filter: MetadataFilter | None = None,
    assisted_expander: Callable[[str, MetadataFilter | None], Sequence[str]] | None = None,
) -> TerminologySearchResult:
    """Keep the exact original query and add bounded local or assisted variants.

    Assistance is an optional injected seam. Invalid, empty, or unavailable
    assistance falls back to the deterministic local terminology variants.
    Retrieval still applies the caller's metadata filter to every query.
    """
    terminology = resolve_terminology(query)
    # Whitespace normalization is only a comparison key here. The exact
    # original string remains the first search variant and in the result.
    proposed = terminology.query_variants or (query,)
    if assisted_expander is not None:
        try:
            assisted = assisted_expander(query, metadata_filter)
            if (isinstance(assisted, Sequence) and not isinstance(assisted, (str, bytes))
                    and assisted
                    and all(isinstance(item, str) and item.strip() for item in assisted)):
                proposed = tuple(assisted)
        except Exception:
            pass
    queries = [query]
    seen = {" ".join(query.split())}
    for variant in proposed:
        key = " ".join(variant.split())
        if key and key not in seen:
            seen.add(key)
            queries.append(variant)
        if len(queries) == MAX_FANOUT:
            break
    retrieval = discover_multi_query(
        tuple(queries), context=context, top_k=top_k, per_query_top_k=per_query_top_k,
        metadata_filter=metadata_filter,
    )
    return TerminologySearchResult(query, terminology, retrieval)


__all__ = ["FusedCandidate", "MultiQueryResult", "QueryScore", "TerminologySearchResult",
           "discover_multi_query", "discover_with_terminology"]
