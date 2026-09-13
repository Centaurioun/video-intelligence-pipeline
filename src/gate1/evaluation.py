"""Post-ranking Gate-1 evaluation and status/failure precedence.

This module consumes judgments only after candidate production has completed.
It contains no operation-adapter or ranker dependency, so evaluation data cannot
influence candidate production.

Precedence is frozen by the approved plan:

    invalid protocol -> INVALID_PROTOCOL
    else RESOURCE_OPERABILITY -> FAIL
    else required coverage incomplete -> FAIL
    else delta >= frozen threshold -> PASS
    else -> FAIL
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gate1.contracts.types import (
    BenchmarkReport,
    ComparisonContract,
    Judgment,
    RankedCandidate,
)

INVALID_VALIDITY = "INVALID_PROTOCOL"
VALID_VALIDITY = "VALID"

CONCLUSION_INVALID = "COMPARISON_INVALID_NO_OUTCOME_CLAIM"
CONCLUSION_NO_ADVANTAGE = "NO_MEANINGFUL_ADVANTAGE_DEMONSTRATED"
CONCLUSION_ADVANTAGE = "CHANGED_ARM_MERITS_BROADER_STUDY"

FAILURE_RESOURCE = "RESOURCE_OPERABILITY"
FAILURE_COVERAGE = "COVERAGE_INCOMPLETE"
FAILURE_QUALITY = "QUALITY"

SELECTED_COVERAGE = "SELECTED"


class EvaluationError(ValueError):
    """Raised when a comparison cannot be evaluated under its frozen contract."""


def _metric_settings(contract: ComparisonContract) -> tuple[int, float, bool]:
    metric = contract.primary_metric
    try:
        k = int(metric["k"])
        min_delta = float(metric["min_delta"])
    except (KeyError, TypeError, ValueError) as exc:
        raise EvaluationError("primary_metric must declare integer k and numeric min_delta") from exc
    if k < 1:
        raise EvaluationError("primary_metric.k must be at least 1")
    require_complete = bool(metric.get("require_complete_coverage", False))
    return k, min_delta, require_complete


def _query_ids(rankings_by_arm: Mapping[str, Sequence[RankedCandidate]]) -> tuple[str, ...]:
    ids: set[str] = set()
    for rows in rankings_by_arm.values():
        for row in rows:
            ids.add(row.query_id)
    return tuple(sorted(ids))


def _hit_at_k(
    rows: Sequence[RankedCandidate],
    query_id: str,
    relevant: frozenset[tuple[str, str]],
    k: int,
) -> float:
    for row in rows:
        if row.query_id != query_id or row.rank is None or row.rank > k:
            continue
        if (row.query_id, row.candidate_id) in relevant:
            return 1.0
    return 0.0


def _macro_hit_at_k(
    rows: Sequence[RankedCandidate],
    query_ids: Sequence[str],
    relevant: frozenset[tuple[str, str]],
    k: int,
) -> float:
    if not query_ids:
        raise EvaluationError("a comparison must declare at least one query")
    total = sum(_hit_at_k(rows, query_id, relevant, k) for query_id in query_ids)
    return total / len(query_ids)


def _coverage(rankings_by_arm: Mapping[str, Sequence[RankedCandidate]]) -> dict[str, int]:
    return {
        arm_id: sum(1 for row in rows if row.coverage_status == SELECTED_COVERAGE)
        for arm_id, rows in rankings_by_arm.items()
    }


def _coverage_incomplete(
    rankings_by_arm: Mapping[str, Sequence[RankedCandidate]],
) -> bool:
    return any(
        row.coverage_status != SELECTED_COVERAGE
        for rows in rankings_by_arm.values()
        for row in rows
    )


def evaluate_comparison(
    contract: ComparisonContract,
    rankings_by_arm: Mapping[str, Sequence[RankedCandidate]],
    judgments: Sequence[Judgment],
    failures: Sequence[Mapping[str, Any]],
    *,
    protocol_validity: str = VALID_VALIDITY,
    synthetic_fault: str = "NONE",
) -> BenchmarkReport:
    """Evaluate one comparison and return a canonical, claim-bounded report."""
    k, min_delta, require_complete = _metric_settings(contract)
    relevant = frozenset(
        (judgment.query_id, judgment.candidate_id)
        for judgment in judgments
        if judgment.relevant
    )
    query_ids = _query_ids(rankings_by_arm)
    coverage = _coverage(rankings_by_arm)

    arm_values = {
        arm_id: _macro_hit_at_k(rankings_by_arm.get(arm_id, ()), query_ids, relevant, k)
        for arm_id in contract.arm_ids
    }
    delta = arm_values[contract.arm_ids[1]] - arm_values[contract.arm_ids[0]]
    metric_id = str(contract.primary_metric["metric_id"])

    if protocol_validity != VALID_VALIDITY:
        return BenchmarkReport(
            comparison_id=contract.comparison_id,
            validity=INVALID_VALIDITY,
            benchmark_status=INVALID_VALIDITY,
            primary_metric_id=metric_id,
            primary_value=None,
            arm_values=arm_values,
            coverage=coverage,
            failure_class=None,
            conclusion=CONCLUSION_INVALID,
        )

    if synthetic_fault == FAILURE_RESOURCE or any(
        failure.get("event_type") == FAILURE_RESOURCE for failure in failures
    ):
        status, failure_class, conclusion = (
            "FAIL",
            FAILURE_RESOURCE,
            CONCLUSION_NO_ADVANTAGE,
        )
    elif require_complete and _coverage_incomplete(rankings_by_arm):
        status, failure_class, conclusion = (
            "FAIL",
            FAILURE_COVERAGE,
            CONCLUSION_NO_ADVANTAGE,
        )
    elif delta >= min_delta:
        status, failure_class, conclusion = "PASS", None, CONCLUSION_ADVANTAGE
    else:
        status, failure_class, conclusion = "FAIL", FAILURE_QUALITY, CONCLUSION_NO_ADVANTAGE

    return BenchmarkReport(
        comparison_id=contract.comparison_id,
        validity=VALID_VALIDITY,
        benchmark_status=status,
        primary_metric_id=metric_id,
        primary_value=delta,
        arm_values=arm_values,
        coverage=coverage,
        failure_class=failure_class,
        conclusion=conclusion,
    )
