"""Exact arm-local cosine ranking for Gate 1.

Ranking is deliberately label-free: `rank_arm` accepts no gold, judgment, or
label input of any kind, so candidate production cannot be conditioned on
evaluation data. Vectors are never cross-scored between arm spaces; arms are
compared later, only through per-query outcome metrics.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from gate1.contracts.types import EmbeddingRecord, RankedCandidate

NORMALIZATION_TOLERANCE = 1e-9


class RankingError(ValueError):
    """Raised when a ranking request is not admissible under Gate-1 rules."""


def _admissible_vector(record: EmbeddingRecord, role: str) -> tuple[float, ...] | None:
    """Return a validated normalized vector, or None for an explicit failure row."""
    vector = record.payload.vector
    if vector is None:
        return None
    if len(vector) == 0:
        raise RankingError(f"{role} vector for {record.payload.representation_id} is empty")
    for value in vector:
        if not isinstance(value, float) or not math.isfinite(value):
            raise RankingError(
                f"{role} vector for {record.payload.representation_id} has a non-finite value"
            )
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0.0:
        raise RankingError(f"{role} vector for {record.payload.representation_id} is zero")
    if abs(norm - 1.0) > NORMALIZATION_TOLERANCE:
        raise RankingError(
            f"{role} vector for {record.payload.representation_id} is not L2-normalized"
        )
    return vector


def _cosine(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise RankingError("query and candidate vectors have different dimensions")
    return sum(a * b for a, b in zip(left, right))


def rank_arm(
    query: EmbeddingRecord,
    candidates: Sequence[EmbeddingRecord],
) -> tuple[RankedCandidate, ...]:
    """Rank `candidates` against one query, exactly, within a single arm space."""
    query_arm = query.envelope.arm_id
    query_space = query.payload.space_id
    query_id = query.payload.query_id or query.payload.candidate_id or query.envelope.record_id
    query_vector = _admissible_vector(query, "query")
    if query_vector is None:
        raise RankingError(f"query {query_id} has no vector and cannot rank")

    selected: list[tuple[float, bytes, EmbeddingRecord]] = []
    failed: list[RankedCandidate] = []

    for candidate in candidates:
        if candidate.envelope.arm_id != query_arm:
            raise RankingError(
                f"candidate arm {candidate.envelope.arm_id!r} differs from query arm {query_arm!r}"
            )
        if candidate.payload.space_id != query_space:
            raise RankingError(
                f"candidate space {candidate.payload.space_id!r} differs from query space "
                f"{query_space!r}; cross-space scoring is refused"
            )
        candidate_id = candidate.payload.candidate_id
        if candidate_id is None:
            raise RankingError("candidate records must declare a candidate_id")

        vector = _admissible_vector(candidate, "candidate")
        if vector is None:
            failed.append(
                RankedCandidate(
                    record_id=f"rank-{query_arm}-{query_id}-{candidate_id}",
                    arm_id=query_arm,
                    query_id=query_id,
                    candidate_id=candidate_id,
                    representation_id=candidate.payload.representation_id,
                    space_id=candidate.payload.space_id,
                    score=None,
                    rank=None,
                    tie_key=None,
                    coverage_status="FAILED",
                )
            )
            continue

        score = _cosine(query_vector, vector)
        selected.append((score, candidate_id.encode("utf-8"), candidate))

    selected.sort(key=lambda item: (-item[0], item[1]))

    ranked: list[RankedCandidate] = []
    for position, (score, candidate_key, candidate) in enumerate(selected, start=1):
        ranked.append(
            RankedCandidate(
                record_id=f"rank-{query_arm}-{query_id}-{candidate.payload.candidate_id}",
                arm_id=query_arm,
                query_id=query_id,
                candidate_id=candidate.payload.candidate_id,
                representation_id=candidate.payload.representation_id,
                space_id=candidate.payload.space_id,
                score=score,
                rank=position,
                tie_key=(-score, candidate_key),
                coverage_status="SELECTED",
            )
        )
    return tuple(ranked + failed)
