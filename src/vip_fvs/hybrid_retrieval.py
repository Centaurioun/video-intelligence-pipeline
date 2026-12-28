"""Validated rank fusion for same-scope, source-native POINT evidence."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence

from .lexical_sidecar import (
    LexicalHit, LexicalScope, LexicalSearchResult, PointIdentity, SidecarState,
    stable_point_key,
)

RRF_K = 60


class HybridUnavailable(RuntimeError):
    """A contribution cannot be authenticated against the active retrieval snapshot."""


class HybridStatus(str, Enum):
    DENSE_ONLY = "DENSE_ONLY"
    SPARSE_ONLY = "SPARSE_ONLY"
    HYBRID = "HYBRID"
    NO_MATCH = "NO_MATCH"


@dataclass(frozen=True)
class DensePointHit:
    identity: PointIdentity
    rank: int
    payload: object
    query: str
    exact_term_matches: tuple[str, ...] = ()
    exact_term_provenance: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identity, PointIdentity):
            raise ValueError("INVALID_DENSE_POINT_HIT")
        if type(self.rank) is not int or self.rank < 1:
            raise ValueError("INVALID_DENSE_POINT_HIT")
        if type(self.query) is not str or not self.query.strip():
            raise ValueError("INVALID_DENSE_POINT_HIT")
        if self.exact_term_matches and not self.exact_term_provenance:
            raise ValueError("INVALID_DENSE_POINT_HIT")

    @property
    def point_key(self) -> str:
        return stable_point_key(self.identity)


@dataclass(frozen=True)
class HybridCandidate:
    identity: PointIdentity
    rank: int
    score: float
    channel_ranks: tuple[tuple[str, int], ...]
    query_provenance: tuple[tuple[str, str], ...]
    exact_term_matches: tuple[str, ...]
    exact_term_provenance: tuple[tuple[str, str], ...]
    dense_payload: object | None
    lexical_hit: LexicalHit | None

    @property
    def point_key(self) -> str:
        return stable_point_key(self.identity)

    @property
    def source_identity(self) -> tuple[object, ...]:
        return self.identity.source_identity


@dataclass(frozen=True)
class HybridResult:
    status: HybridStatus
    candidates: tuple[HybridCandidate, ...]
    lexical_state: SidecarState
    scope: LexicalScope
    metadata_snapshot_id: str


def _payloads_equal(left: object, right: object) -> bool:
    if left is right:
        return True
    try:
        equal = left == right
    except Exception:
        return False
    return type(equal) is bool and equal


def _same_dense(left: DensePointHit, right: DensePointHit) -> bool:
    return (left.identity == right.identity and left.rank == right.rank
            and left.query == right.query
            and left.exact_term_matches == right.exact_term_matches
            and left.exact_term_provenance == right.exact_term_provenance
            and _payloads_equal(left.payload, right.payload))


def _record_contribution(item, channel, hit):
    ranked = item[channel + "_by_rank"]
    prior = ranked.get(hit.rank)
    if prior is None:
        ranked[hit.rank] = hit
    elif channel == "dense":
        if not _same_dense(prior, hit):
            raise HybridUnavailable("HYBRID_CONFLICTING_EQUAL_RANK_DENSE_DUPLICATE")
    elif prior != hit:
        raise HybridUnavailable("HYBRID_CONFLICTING_EQUAL_RANK_LEXICAL_DUPLICATE")
    best = item[channel]
    if best is None or hit.rank < best.rank:
        item[channel] = hit


def _validate_lexical_result(lexical_result, expected_scope, expected_metadata_snapshot_id):
    if not isinstance(lexical_result, LexicalSearchResult):
        raise HybridUnavailable("VALIDATED_LEXICAL_SEARCH_RESULT_REQUIRED")
    if (lexical_result.scope != expected_scope
            or lexical_result.metadata_snapshot_id != expected_metadata_snapshot_id):
        raise HybridUnavailable("HYBRID_LEXICAL_SCOPE_OR_SNAPSHOT_MISMATCH")
    if lexical_result.state is SidecarState.UNAVAILABLE:
        raise HybridUnavailable(lexical_result.error_code or "LEXICAL_SIDECAR_UNAVAILABLE")


def _validate_hybrid_inputs(top_k, dense_hits, expected_scope, expected_metadata_snapshot_id):
    if type(top_k) is not int or not 1 <= top_k <= 1000:
        raise ValueError("INVALID_HYBRID_TOP_K")
    if isinstance(dense_hits, (str, bytes)) or not isinstance(dense_hits, Sequence):
        raise ValueError("INVALID_DENSE_CANDIDATES")
    if not isinstance(expected_scope, LexicalScope):
        raise ValueError("EXPECTED_LEXICAL_SCOPE_REQUIRED")
    _validate_snapshot_id(expected_metadata_snapshot_id)


def _validate_snapshot_id(expected_metadata_snapshot_id):
    if (not isinstance(expected_metadata_snapshot_id, str)
            or len(expected_metadata_snapshot_id) != 64
            or any(char not in "0123456789abcdef" for char in expected_metadata_snapshot_id)):
        raise ValueError("INVALID_EXPECTED_METADATA_SNAPSHOT")


def _exact_evidence(dense, lexical):
    exact_evidence = set()
    for contribution in (dense, lexical):
        if contribution is not None and contribution.exact_term_provenance:
            exact_evidence.update(
                (term, contribution.exact_term_provenance)
                for term in contribution.exact_term_matches
            )
    exact_evidence = tuple(sorted(exact_evidence))
    return exact_evidence


def _validate_lexical_hit(hit, expected_scope, expected_metadata_snapshot_id):
    if not isinstance(hit, LexicalHit):
        raise HybridUnavailable("INVALID_OR_STALE_LEXICAL_HIT")
    if (hit.scope != expected_scope
            or hit.metadata_snapshot_id != expected_metadata_snapshot_id
            or hit.point_key != stable_point_key(hit.identity)):
        raise HybridUnavailable("INVALID_OR_STALE_LEXICAL_HIT")


def _validate_dense_hit(hit):
    if not isinstance(hit, DensePointHit):
        raise HybridUnavailable("INVALID_DENSE_POINT_HIT")


def _fused_candidate(item, rank):
    dense = item["dense"]
    lexical = item["lexical"]
    channels = [(name, hit) for name, hit in (("DENSE", dense), ("LEXICAL_FTS5", lexical))
                if hit is not None]
    contributions = [(name, hit.rank) for name, hit in channels]
    queries = [(name, hit.query) for name, hit in channels]
    exact_evidence = _exact_evidence(dense, lexical)
    return HybridCandidate(
        identity=item["identity"], rank=rank,
        score=sum(1.0 / (RRF_K + channel_rank) for _, channel_rank in contributions),
        channel_ranks=tuple(contributions), query_provenance=tuple(queries),
        exact_term_matches=tuple(sorted({term for term, _ in exact_evidence})),
        exact_term_provenance=exact_evidence,
        dense_payload=dense.payload if dense is not None else None,
        lexical_hit=lexical,
    )


def fuse_hybrid(dense_hits: Sequence[DensePointHit], lexical_result: LexicalSearchResult, *,
                expected_scope: LexicalScope, expected_metadata_snapshot_id: str,
                top_k: int = 100) -> HybridResult:
    """Require a shared validated PointIdentity and current lexical snapshot.

    Duplicate rows inside one channel retain the best valid rank, independent of
    input ordering. RRF combines ranks only; embedding vectors are never averaged.
    """
    _validate_hybrid_inputs(top_k, dense_hits, expected_scope, expected_metadata_snapshot_id)
    _validate_lexical_result(lexical_result, expected_scope, expected_metadata_snapshot_id)

    # Each key maps to verified identity and per-channel best contributions.
    grouped: dict[str, dict[str, object]] = {}

    def group(identity: PointIdentity) -> dict[str, object]:
        if identity.scope != expected_scope:
            raise HybridUnavailable("HYBRID_SCOPE_MISMATCH")
        key = stable_point_key(identity)
        item = grouped.get(key)
        if item is None:
            item = {"identity": identity, "dense": None, "lexical": None,
                    "dense_by_rank": {}, "lexical_by_rank": {}}
            grouped[key] = item
        elif item["identity"] != identity:
            raise HybridUnavailable("HYBRID_POINT_IDENTITY_COLLISION")
        return item

    for hit in dense_hits:
        _validate_dense_hit(hit)
        item = group(hit.identity)
        _record_contribution(item, "dense", hit)
    for hit in lexical_result.hits:
        _validate_lexical_hit(hit, expected_scope, expected_metadata_snapshot_id)
        item = group(hit.identity)
        _record_contribution(item, "lexical", hit)

    ordered_items = sorted(
        grouped.items(),
        key=lambda pair: (
            -sum(1.0 / (RRF_K + contribution.rank)
                 for contribution in (pair[1]["dense"], pair[1]["lexical"])
                 if contribution is not None),
            pair[0],
        ),
    )[:top_k]
    candidates: list[HybridCandidate] = []
    for rank, (_key, item) in enumerate(ordered_items, 1):
        candidates.append(_fused_candidate(item, rank))

    if not candidates:
        status = HybridStatus.NO_MATCH
    elif dense_hits and lexical_result.state is SidecarState.AVAILABLE and lexical_result.hits:
        status = HybridStatus.HYBRID
    elif dense_hits:
        status = HybridStatus.DENSE_ONLY
    else:
        status = HybridStatus.SPARSE_ONLY
    return HybridResult(status, tuple(candidates), lexical_result.state,
                        expected_scope, expected_metadata_snapshot_id)


__all__ = ["DensePointHit", "HybridCandidate", "HybridResult", "HybridStatus",
           "HybridUnavailable", "RRF_K", "fuse_hybrid"]
