"""Label-free deterministic ranking over a frozen candidate universe.

The ranker consumes only frozen non-label inputs. It has no label, judgment,
reviewer, adjudication, metric, or evaluation-envelope parameter, and its identity
and cache-identity projections exclude any label material. Ranking bytes are sealed
before any evaluation input exists.
"""

from dataclasses import dataclass
from typing import Any, Mapping

from .canonical import canonical_json_bytes, sha256_hex
from .errors import ErrorCode, Gate1Error
from .lineage import Stage, validate_lineage

_SCHEMA_VERSION = "gate1.ranking.v1"
_RESOURCE_TERMS = ("latency", "memory", "wall_clock", "resource", "duration", "runtime")


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode.INVALID_DOMAIN_VALUE, f"{code}: {detail}".rstrip())


@dataclass(frozen=True, slots=True)
class RankingInput:
    """Frozen, non-label ranking inputs for exactly one arm."""

    comparison_id: str
    protocol_id: str
    arm_id: str
    query_ids: tuple[str, ...]
    candidate_ids: tuple[str, ...]
    scores: Mapping[str, Mapping[str, float]]
    lineage: object | None = None
    lineage_artifact_id: str | None = None

    def __post_init__(self) -> None:
        for name in ("comparison_id", "protocol_id", "arm_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                _fail("INVALID_RANKING_INPUT", name)
        for values, name in ((self.query_ids, "query_ids"), (self.candidate_ids, "candidate_ids")):
            if not isinstance(values, tuple) or not values:
                _fail("INVALID_RANKING_INPUT", f"{name} must be a non-empty tuple")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                _fail("INVALID_RANKING_INPUT", name)
            if len(set(values)) != len(values):
                _fail("INVALID_RANKING_INPUT", f"{name} must be unique")
        if not isinstance(self.scores, Mapping) or set(self.scores) != set(self.query_ids):
            _fail("INVALID_RANKING_INPUT", "scores must cover exactly the frozen query universe")
        normalized: dict[str, dict[str, float]] = {}
        for query in sorted(self.scores):
            row = self.scores[query]
            if not isinstance(row, Mapping) or set(row) != set(self.candidate_ids):
                _fail("INVALID_RANKING_INPUT", f"scores for {query} must cover the frozen candidate universe")
            normalized[query] = {}
            for candidate in sorted(row):
                value = row[candidate]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    _fail("INVALID_RANKING_INPUT", f"score for {query}/{candidate} must be numeric")
                normalized[query][candidate] = float(value)
        object.__setattr__(self, "scores", {query: dict(row) for query, row in normalized.items()})


@dataclass(frozen=True, slots=True)
class SealedRankingArtifact:
    """Canonical ranking bytes sealed before any downstream evaluation input exists."""

    comparison_id: str
    protocol_id: str
    arm_id: str
    query_ids: tuple[str, ...]
    candidate_ids: tuple[str, ...]
    ranking: Mapping[str, tuple[str, ...]]
    canonical_bytes: bytes
    digest: str


def _frozen_projection(ranking_input: RankingInput) -> dict[str, Any]:
    """The allowed, label-free preimage shared by ranking and cache identity."""
    return {
        "comparison_id": ranking_input.comparison_id,
        "protocol_id": ranking_input.protocol_id,
        "arm_id": ranking_input.arm_id,
        "query_ids": list(ranking_input.query_ids),
        "candidate_ids": list(ranking_input.candidate_ids),
        "scores": {
            query: {candidate: ranking_input.scores[query][candidate] for candidate in sorted(ranking_input.scores[query])}
            for query in sorted(ranking_input.scores)
        },
    }


def ranking_identity(ranking_input: RankingInput) -> str:
    """Identity of the frozen non-label ranking inputs; never includes a label digest."""
    if not isinstance(ranking_input, RankingInput):
        _fail("INVALID_RANKING_INPUT", "expected RankingInput")
    return sha256_hex({"identity_of": _frozen_projection(ranking_input)})


def ranking_cache_identity(ranking_input: RankingInput) -> str:
    """Cache key over allowed stage inputs only. No cache backend is created here."""
    if not isinstance(ranking_input, RankingInput):
        _fail("INVALID_RANKING_INPUT", "expected RankingInput")
    return sha256_hex({"cache_of": _frozen_projection(ranking_input)})


def _assert_label_free_lineage(ranking_input: RankingInput) -> None:
    """Resolve the declared ranking lineage and fail closed on any label access."""
    registry = ranking_input.lineage
    if registry is None:
        return
    if not isinstance(ranking_input.lineage_artifact_id, str) or not ranking_input.lineage_artifact_id.strip():
        _fail("INVALID_RANKING_INPUT", "a lineage registry requires the ranking artifact id")
    validate_lineage(registry, [ranking_input.lineage_artifact_id], Stage.RANKING)


def rank(ranking_input: RankingInput) -> SealedRankingArtifact:
    """Rank the frozen candidate universe for every query and seal the canonical bytes."""
    if not isinstance(ranking_input, RankingInput):
        _fail("INVALID_RANKING_INPUT", "expected RankingInput")
    # Lineage is validated before any input is consumed.
    _assert_label_free_lineage(ranking_input)
    ordered: dict[str, tuple[str, ...]] = {}
    for query in sorted(ranking_input.scores):
        row = ranking_input.scores[query]
        ordered[query] = tuple(sorted(row, key=lambda candidate: (-row[candidate], candidate)))
    document = {
        "schema_version": _SCHEMA_VERSION,
        "ranking_identity": ranking_identity(ranking_input),
        "comparison_id": ranking_input.comparison_id,
        "protocol_id": ranking_input.protocol_id,
        "arm_id": ranking_input.arm_id,
        "query_ids": list(ranking_input.query_ids),
        "candidate_ids": list(ranking_input.candidate_ids),
        "ranking": {query: list(ordered[query]) for query in sorted(ordered)},
    }
    return SealedRankingArtifact(
        comparison_id=ranking_input.comparison_id,
        protocol_id=ranking_input.protocol_id,
        arm_id=ranking_input.arm_id,
        query_ids=ranking_input.query_ids,
        candidate_ids=ranking_input.candidate_ids,
        ranking={query: ordered[query] for query in sorted(ordered)},
        canonical_bytes=canonical_json_bytes(document),
        digest=sha256_hex(document),
    )
