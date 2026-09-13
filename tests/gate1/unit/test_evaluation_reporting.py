"""Gate-1 evaluation, status precedence, and reporting contracts.

RED-first. The evaluator consumes judgments only after candidate production and
never imports or calls the adapter/ranker.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from gate1.adapters.embedding import FakeEmbeddingAdapter
from gate1.contracts.types import (
    BENCHMARK_STATUSES,
    BenchmarkEnvelope,
    ComparisonContract,
    Judgment,
    RankedCandidate,
)
from gate1.evaluation import evaluate_comparison
from gate1.ranking import rank_arm

CONFIG_DIGEST = "c" * 64
WINDOW_DIGEST = "b" * 64
FORBIDDEN_STATUS_VOCABULARY = {"WINNER", "PROMOTED", "SELECTED", "CHAMPION", "BEST"}

BASE_VECTORS = {
    ("arm-a", "q1"): (1.0, 0.0),
    ("arm-a", "q2"): (1.0, 0.0),
    ("arm-a", "c1"): (1.0, 0.0),
    ("arm-a", "c2"): (0.0, 1.0),
    ("arm-b", "q1"): (1.0, 0.0),
    ("arm-b", "q2"): (0.0, 1.0),
    ("arm-b", "c1"): (1.0, 0.0),
    ("arm-b", "c2"): (0.0, 1.0),
}


def _contract(**overrides: Any) -> ComparisonContract:
    base = ComparisonContract(
        comparison_id="cmp-synthetic-001",
        execution_mode="SYNTHETIC",
        question="Does synthetic embedding arm-b improve query-macro Hit@1 over arm-a?",
        estimand="query_macro_hit_at_k_delta",
        changed_axis="space_id",
        pinned_controls={},
        arm_ids=("arm-a", "arm-b"),
        operation="embedding",
        primary_metric={
            "metric_id": "query_macro_hit_at_1",
            "k": 1,
            "min_delta": 0.5,
            "require_complete_coverage": True,
        },
        decision_rule={"comparison": "delta_gte_min_delta", "min_delta": 0.5},
        validity_rules={"require_complete_coverage": True},
        dependency_refs={},
        policy_eligibility={"arm-a": "pol-syn-allow", "arm-b": "pol-syn-allow"},
        tie_rule="(-score, candidate_id_utf8)",
        retry_policy="NO_RETRY_SYNTHETIC",
        resource_budget={"max_attempts": 1},
        owner_approval_ref="OWNER_EXECUTION_APPROVAL_GATE1_SYNTHETIC_M2M3",
    )
    return dataclasses.replace(base, **overrides)


def _envelope(arm_id: str, key: str) -> BenchmarkEnvelope:
    kind = "query" if key.startswith("q") else "candidate"
    return BenchmarkEnvelope(
        record_id=f"env-{arm_id}-{key}",
        comparison_id="cmp-synthetic-001",
        run_id="syn-0000000000000000",
        attempt_id="attempt-1",
        arm_id=arm_id,
        input_refs=(f"rep-{arm_id}-{kind}-{key}",),
        consumed_coverage={"requested": 1, "produced": 1},
        raw_response_artifact_ref=None,
        absence_reason="SYNTHETIC_INLINE_VECTOR",
        requested_model=f"fake-{arm_id}",
        resolved_backend="NOT_OBSERVED",
        config_digest=CONFIG_DIGEST,
        policy_decision_id="pol-syn-allow",
        provider_status="SUCCESS",
        per_item_errors=(),
        wall_time_ms=None,
    )


def _record(adapter: FakeEmbeddingAdapter, arm_id: str, key: str):
    kind = "query" if key.startswith("q") else "candidate"
    return adapter.embed(arm_id, f"space-synthetic-{arm_id}", kind, key,
                         envelope=_envelope(arm_id, key))


def _rankings(vectors: dict) -> dict[str, tuple[RankedCandidate, ...]]:
    adapter = FakeEmbeddingAdapter(vectors)
    rankings: dict[str, tuple[RankedCandidate, ...]] = {}
    for arm_id in ("arm-a", "arm-b"):
        rows: list[RankedCandidate] = []
        for query_key in ("q1", "q2"):
            query = _record(adapter, arm_id, query_key)
            candidates = tuple(_record(adapter, arm_id, key) for key in ("c1", "c2"))
            rows.extend(rank_arm(query, candidates))
        rankings[arm_id] = tuple(rows)
    return rankings


def _judgments() -> tuple[Judgment, ...]:
    return (
        Judgment(record_id="j-1", query_id="q1", candidate_id="c1", relevant=True,
                 reviewer_id="reviewer-1", synthetic=True, evidence_class="MATCHED"),
        Judgment(record_id="j-2", query_id="q2", candidate_id="c2", relevant=True,
                 reviewer_id="reviewer-1", synthetic=True, evidence_class="MATCHED"),
    )


def test_positive_fixture_yields_declared_arm_values_and_pass():
    report = evaluate_comparison(
        _contract(),
        _rankings(BASE_VECTORS),
        _judgments(),
        (),
    )
    assert report.validity == "VALID"
    assert report.benchmark_status == "PASS"
    assert report.arm_values["arm-a"] == pytest.approx(0.5)
    assert report.arm_values["arm-b"] == pytest.approx(1.0)
    assert report.primary_value == pytest.approx(0.5)
    assert report.primary_metric_id == "query_macro_hit_at_1"


def test_tied_arms_yield_fail_with_no_advantage_conclusion():
    vectors = dict(BASE_VECTORS)
    vectors[("arm-b", "q2")] = (1.0, 0.0)
    report = evaluate_comparison(_contract(), _rankings(vectors), _judgments(), ())
    assert report.validity == "VALID"
    assert report.benchmark_status == "FAIL"
    assert report.primary_value == pytest.approx(0.0)
    assert report.conclusion == "NO_MEANINGFUL_ADVANTAGE_DEMONSTRATED"


def test_partial_coverage_is_retained_and_fails_without_invalidating_protocol():
    vectors = {key: value for key, value in BASE_VECTORS.items() if key != ("arm-a", "c2")}
    report = evaluate_comparison(_contract(), _rankings(vectors), _judgments(), ())
    assert report.validity == "VALID"
    assert report.benchmark_status == "FAIL"
    assert report.failure_class == "COVERAGE_INCOMPLETE"


def test_partial_coverage_omission_rows_are_not_silently_dropped():
    vectors = {key: value for key, value in BASE_VECTORS.items() if key != ("arm-a", "c2")}
    rankings = _rankings(vectors)
    arm_a_rows = [row for row in rankings["arm-a"] if row.candidate_id == "c2"]
    assert arm_a_rows, "the omitted candidate row must still be present"
    assert arm_a_rows[0].coverage_status == "FAILED"


def test_quality_failure_remains_valid_negative_evidence():
    vectors = dict(BASE_VECTORS)
    vectors[("arm-b", "q2")] = (1.0, 0.0)
    report = evaluate_comparison(
        _contract(primary_metric={"metric_id": "query_macro_hit_at_1", "k": 1,
                                  "min_delta": 0.9, "require_complete_coverage": True},
                  decision_rule={"comparison": "delta_gte_min_delta", "min_delta": 0.9}),
        _rankings(vectors),
        _judgments(),
        (),
    )
    assert report.validity == "VALID"
    assert report.benchmark_status == "FAIL"
    assert report.failure_class == "QUALITY"


def test_resource_operability_fault_stays_valid_and_fails_with_failure_class():
    report = evaluate_comparison(
        _contract(),
        _rankings(BASE_VECTORS),
        _judgments(),
        ({"record_id": "f-1", "event_type": "RESOURCE_OPERABILITY"},),
        synthetic_fault="RESOURCE_OPERABILITY",
    )
    assert report.validity == "VALID"
    assert report.benchmark_status == "FAIL"
    assert report.failure_class == "RESOURCE_OPERABILITY"


def test_invalid_protocol_absorbs_outcome_and_emits_no_claim():
    report = evaluate_comparison(
        _contract(),
        _rankings(BASE_VECTORS),
        _judgments(),
        (),
        protocol_validity="INVALID_PROTOCOL",
    )
    assert report.validity == "INVALID_PROTOCOL"
    assert report.benchmark_status == "INVALID_PROTOCOL"
    assert report.primary_value is None
    assert report.conclusion == "COMPARISON_INVALID_NO_OUTCOME_CLAIM"


def test_invalid_protocol_never_yields_pass_even_with_a_large_delta():
    report = evaluate_comparison(
        _contract(),
        _rankings(BASE_VECTORS),
        _judgments(),
        (),
        protocol_validity="INVALID_PROTOCOL",
        synthetic_fault="RESOURCE_OPERABILITY",
    )
    assert report.benchmark_status == "INVALID_PROTOCOL"
    assert report.benchmark_status != "PASS"


def test_benchmark_status_is_canonical_and_excludes_winner_vocabulary():
    report = evaluate_comparison(_contract(), _rankings(BASE_VECTORS), _judgments(), ())
    assert report.benchmark_status in BENCHMARK_STATUSES
    assert report.benchmark_status not in FORBIDDEN_STATUS_VOCABULARY


def test_coverage_is_reported_per_arm():
    report = evaluate_comparison(_contract(), _rankings(BASE_VECTORS), _judgments(), ())
    assert set(report.coverage) == {"arm-a", "arm-b"}
    assert all(isinstance(value, int) for value in report.coverage.values())


def test_evaluator_does_not_import_adapter_or_ranker():
    source = (Path(__file__).resolve().parents[3] / "src" / "gate1" / "evaluation.py")
    text = source.read_text(encoding="utf-8")
    assert "gate1.adapters" not in text
    assert "gate1.ranking" not in text
