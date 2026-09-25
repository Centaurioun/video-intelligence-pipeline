"""GAP-I-007 (FIX A): the gate-decision publisher must be deterministic.

`render_gate_decision` embedded a wall-clock wall value in the rendered payload
whenever the caller did not pin `decided_at`, so two byte-identical calls
produced two different payloads and two different digests. That makes the sole
Gate-0 gate-decision publisher nondeterministic while the rest of the CLI pins
the `1970-01-01T00:00:00Z` epoch.

These tests are the TDD RED for FIX A and stay valid afterwards as the
regression proof of determinism.
"""

from __future__ import annotations

from gate0.evaluation import EvaluationResult, Metric
from gate0.stages.report import render_gate_decision

PINNED_EPOCH = "1970-01-01T00:00:00Z"


def _metric(metric_id: str, numerator: int, denominator: int = 24) -> Metric:
    return Metric(
        metric_id=metric_id,
        numerator=numerator,
        denominator=denominator,
        population_id="gate0-benchmark-24",
        benchmark_status="VALID",
        validity="VALID",
        query_version_digest="q" * 64,
        gold_version_digest="g" * 64,
        judgment_version_digest="j" * 64,
        ranking_digest="r" * 64,
        baseline_digest="m" * 64,
        calculation_version="metrics-v1",
    )


def _result() -> EvaluationResult:
    families = ("appearance", "visible_action", "interaction", "scene_composition_camera_movement")
    metrics = {
        "hit_at_10.metadata": _metric("hit_at_10.metadata", 12),
        "hit_at_10.semantic": _metric("hit_at_10.semantic", 24),
        "paired_lift.semantic_minus_metadata": _metric("paired_lift.semantic_minus_metadata", 12),
    }
    metrics.update({f"family_hit_at_10.semantic.{family}": _metric(f"family_hit_at_10.semantic.{family}", 6, 6) for family in families})
    return EvaluationResult(metrics=metrics, judgments_digest="j" * 64, decision_status="PASS",
                            per_query={"q0": {"semantic": 1}})


def _render(**overrides):
    kwargs = dict(run_id="run-1", authority="owner", reviewers=("reviewer-1", "reviewer-2"),
                  validity="VALID", policy_status="ALLOW", repeat_status="EQUAL",
                  threshold_digest="t" * 64)
    kwargs.update(overrides)
    return render_gate_decision(_result(), **kwargs)


def test_two_identical_calls_without_decided_at_are_byte_identical_and_digest_identical():
    first_projection, first_payload, first_digest = _render()
    second_projection, second_payload, second_digest = _render()

    assert first_payload == second_payload
    assert first_digest == second_digest
    assert first_projection == second_projection

    # The default must be the same pinned epoch convention used across Gate-0,
    # not the wall clock.
    assert b"decided_at: 1970-01-01T00:00:00Z\n" in first_payload


def test_default_decided_at_does_not_drift_across_clock_reads():
    """Two calls separated by real elapsed time must still agree."""
    import time

    _, first_payload, first_digest = _render()
    time.sleep(0.01)
    _, second_payload, second_digest = _render()

    assert first_payload == second_payload
    assert first_digest == second_digest


def test_explicit_decided_at_is_still_honored():
    explicit = "2026-09-25T12:34:56Z"
    _, pinned_payload, pinned_digest = _render(decided_at=explicit)
    _, default_payload, default_digest = _render()

    assert f"decided_at: {explicit}\n".encode("utf-8") in pinned_payload
    assert pinned_payload != default_payload
    assert pinned_digest != default_digest

    # Caller override must be stable across repeated calls too.
    _, pinned_again, pinned_digest_again = _render(decided_at=explicit)
    assert pinned_again == pinned_payload
    assert pinned_digest_again == pinned_digest


def test_payload_field_order_and_tuple_shape_are_unchanged():
    projection, payload, digest = _render()
    lines = payload.decode("utf-8").splitlines()
    assert [line.split(":")[0] for line in lines] == [
        "run_id", "benchmark_status", "gate_decision", "stop_reason", "metrics_digest",
        "threshold_digest", "authority", "reviewers", "decided_at",
    ]
    assert isinstance(projection.gate_decision, str)
    assert len(digest) == 64
