"""Deterministic rank-only fusion across same-scope dense and lexical POINT hits."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .lexical_sidecar import LexicalHit, LexicalScope

RRF_K = 60


class HybridUnavailable(RuntimeError):
    """A hybrid contribution failed scope or identity validation."""


@dataclass(frozen=True)
class DensePointHit:
    point_key: str
    rank: int
    payload: object
    generation_id: str
    revision_id: str
    representation: str
    semantic_space_id: str
    exact_term: bool = False


@dataclass(frozen=True)
class HybridCandidate:
    point_key: str
    rank: int
    score: float
    channel_ranks: tuple[tuple[str, int], ...]
    exact_term: bool
    dense_payload: object | None
    lexical_hit: LexicalHit | None
    source_identity: tuple[object, ...] | None


def fuse_hybrid(dense_hits: Sequence[DensePointHit], lexical_hits: Sequence[LexicalHit], *,
                expected_scope: LexicalScope, top_k: int = 100) -> tuple[HybridCandidate, ...]:
    """Fuse ordinal ranks only. Scope disagreement aborts before any result escapes."""
    if type(top_k) is not int or not 1 <= top_k <= 1000:
        raise ValueError("INVALID_HYBRID_TOP_K")
    if isinstance(dense_hits, (str, bytes)) or isinstance(lexical_hits, (str, bytes)):
        raise ValueError("INVALID_HYBRID_CANDIDATES")
    buckets: dict[str, dict[str, object]] = {}
    channel_seen: dict[str, set[str]] = {"DENSE": set(), "LEXICAL_FTS5": set()}

    def add(key: str, channel: str, rank: int, *, payload=None, lexical=None,
            exact_term=False, source_identity=None):
        if not isinstance(key, str) or not key or type(rank) is not int or rank < 1:
            raise HybridUnavailable("INVALID_HYBRID_EVIDENCE_IDENTITY")
        if key in channel_seen[channel]:
            return
        channel_seen[channel].add(key)
        item = buckets.setdefault(key, {"score": 0.0, "ranks": [], "exact": False,
                                         "dense": None, "lexical": None, "source": None})
        item["score"] = float(item["score"]) + 1.0 / (RRF_K + rank)
        item["ranks"].append((channel, rank))
        item["exact"] = bool(item["exact"] or exact_term)
        if payload is not None:
            item["dense"] = payload
        if lexical is not None:
            item["lexical"] = lexical
            item["source"] = source_identity
            item["exact"] = bool(item["exact"] or lexical.exact_term)

    for hit in dense_hits:
        if not isinstance(hit, DensePointHit):
            raise HybridUnavailable("INVALID_DENSE_POINT_HIT")
        observed = (hit.generation_id, hit.revision_id, hit.representation, hit.semantic_space_id)
        expected = (expected_scope.generation_id, expected_scope.revision_id,
                    expected_scope.representation, expected_scope.semantic_space_id)
        if observed != expected or hit.representation != "POINT":
            raise HybridUnavailable("HYBRID_SCOPE_MISMATCH")
        add(hit.point_key, "DENSE", hit.rank, payload=hit.payload, exact_term=hit.exact_term)

    for hit in lexical_hits:
        if not isinstance(hit, LexicalHit) or hit.source_revision_id != expected_scope.revision_id:
            raise HybridUnavailable("HYBRID_SCOPE_MISMATCH")
        add(hit.point_key, "LEXICAL_FTS5", hit.rank, lexical=hit,
            source_identity=(hit.source_revision_id, hit.occurrence_id, hit.sample_pts,
                            hit.timebase_num, hit.timebase_den, hit.selected_stream_index))

    ordered = sorted(buckets.items(), key=lambda item: (-float(item[1]["score"]), item[0]))[:top_k]
    return tuple(HybridCandidate(key, index, float(item["score"]), tuple(item["ranks"]),
                                 bool(item["exact"]), item["dense"], item["lexical"], item["source"])
                 for index, (key, item) in enumerate(ordered, 1))


__all__ = ["DensePointHit", "HybridCandidate", "HybridUnavailable", "RRF_K", "fuse_hybrid"]
