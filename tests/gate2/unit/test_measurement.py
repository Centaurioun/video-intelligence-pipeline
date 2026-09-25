"""Task-3 unit tests: attempts, measurements, omissions, and denominators.

Every test here is local, synthetic, and deterministic.  No wall clock, no
network, no provider, no real workload, and no inferential statistic is used.
"""

from __future__ import annotations

from dataclasses import fields
import json
from pathlib import Path
import platform
from types import MappingProxyType

import pytest

from gate0.identity import opaque_id
from gate2 import measurement
from gate2.contracts import (
    AccountingSummary,
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    EvidenceClass,
    MetricObservation,
    MetricSummary,
    ProtocolValidity,
    SealedPreregistration,
    seal_preregistration,
)
from gate2.measurement import (
    AccountingError,
    AttemptMeasurementRecord,
    MeasurementError,
    MeasurementRecordKind,
    RUN_SENTINEL_RECORD_ID,
    RunSentinelRecord,
    measurement_record_id,
    parse_measurement_record,
    reconcile_attempts,
    validate_measurement_row,
    validate_measurement_rows,
)
from gate2.preregistration import CONSUMED_SUBSTRATE_BASELINE_SHA

FIXTURE_DIGEST = "f" * 64
SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "measurement.json"
GOVERNED_ARTIFACT_TYPES = (
    "preregistration", "workload", "attempts", "observations",
    "fault_recovery", "decision", "bundle",
)
LATENCY_SPEC = {
    "metric_id": "latency",
    "unit": "ms",
    "derivation": "monotonic-clock",
    "aggregation": "raw",
    "required": True,
    "denominator": "all attempts",
    "exclusions": [],
}


def _preregistration(attempt_ids=("attempt-1", "attempt-2", "attempt-3"), metrics=None,
                     allowed_exclusions=(), run_ids=("run-1",), mechanisms=(),
                     blocked_state=None):
    payload = {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "b" * 64,
        "root_c_commit": CONSUMED_SUBSTRATE_BASELINE_SHA,
        "workload_generator": "synthetic",
        "workload_version": "1",
        "seed": 7,
        "scenario": "bounded-search-baseline",
        "fixture_digests": {"fixture-1": FIXTURE_DIGEST},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": list(run_ids),
        "expected_attempt_ids": list(attempt_ids),
        "fresh_process_requirements": {attempt_id: True for attempt_id in attempt_ids},
        "fault_point": "none",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [dict(metric) for metric in (metrics or [LATENCY_SPEC])],
        "threshold": {"metric_id": "latency", "operator": "lte", "value": 100},
        "threshold_rationale": "bounded local comparison question",
        "runtime_identity": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "architecture": platform.machine(),
        },
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": {
            name: {"decision": "ALLOW", "decision_id": "policy-1"}
            for name in GOVERNED_ARTIFACT_TYPES
        },
        "scope": "synthetic_local",
        "allowed_exclusions": list(allowed_exclusions),
        "candidate_mechanisms": [dict(mechanism) for mechanism in mechanisms],
        "blocked_pre_attempt_state": dict(
            blocked_state or {"permitted": False, "reason": "blocked pre-attempt state not permitted"}),
    }
    sealed = seal_preregistration(payload)
    assert isinstance(sealed, SealedPreregistration)
    return sealed


def _attempt(attempt_id, terminal_state=AttemptTerminalState.COMPLETED,
             validity=ProtocolValidity.VALID, run_id="run-1",
             preregistration_id="prereg-1", exclusion_reason=None):
    return AttemptRecord(run_id, attempt_id, f"process-{attempt_id}", terminal_state,
                         validity, preregistration_id, exclusion_reason)


def _row(attempt_id, value=4.0, metric_id="latency", unit="ms",
         derivation="monotonic-clock", source_digest=FIXTURE_DIGEST, run_id="run-1"):
    return MetricObservation(metric_id, unit, value, derivation, source_digest,
                             run_id, attempt_id, None)


def _unavailable(attempt_id, reason="probe did not return", metric_id="latency", unit="ms",
                 derivation="monotonic-clock", source_digest=FIXTURE_DIGEST, run_id="run-1"):
    return MetricObservation(metric_id, unit, None, derivation, source_digest, run_id,
                             attempt_id, None, availability=Availability.NOT_OBSERVED,
                             reason=reason)


def _assertion_row(attempt_id, value=1, **overrides):
    payload = {
        "record_id": opaque_id("observation", ["run-1", attempt_id, "usable"]),
        "record_kind": "OBSERVATION",
        "metric_id": "usable",
        "unit": "boolean",
        "value": value,
        "derivation": "editorial-review",
        "source_digest": FIXTURE_DIGEST,
        "run_id": "run-1",
        "attempt_id": attempt_id,
        "evidence_class": "EDITORIAL_INFERENCE",
        "availability": "OBSERVED",
        "reason": None,
        "is_assertion": True,
        "subject_id": "revision-1",
        "predicate": "usable",
        "value_type": "boolean",
        "producer": "human",
        "producer_ref": "review-1",
        "input_refs": ["artifact-1"],
        "input_coverage": "full",
        "uncertainty": "unknown",
        "assertion_status": "ACTIVE",
        "review_refs": [],
        "retention_refs": [],
    }
    payload.update(overrides)
    return payload


def test_complete_attempt_and_metric_population_reconciles():
    preregistration = _preregistration()
    attempts = [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3")]
    observations = [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)]

    summary = reconcile_attempts(preregistration, attempts, observations)

    expected_ids = tuple(preregistration.payload["expected_attempt_ids"])
    assert set(summary.attempt_ids) == set(preregistration.payload["expected_attempt_ids"])
    assert summary.expected_attempt_ids == expected_ids
    assert summary.attempt_ids == expected_ids
    assert summary.attempt_records == tuple(attempts)
    assert (summary.completed, summary.failed, summary.omitted, summary.excluded) == (3, 0, 0, 0)
    assert (summary.expected_count, summary.observed_count, summary.attempted_count) == (3, 3, 3)
    assert (summary.valid_count, summary.invalid_count) == (3, 0)
    assert summary.valid_attempt_ids == frozenset(expected_ids)
    assert summary.invalid_attempt_ids == frozenset()
    assert summary.invalid_attempt_ids <= set(summary.attempt_ids)
    assert summary.run_sentinels == ()

    assert summary.accounting == AccountingSummary(
        expected_ids, expected_ids, 3, 0, 0, 0, attempts=summary.attempt_records,
        protocol_valid=True, required_observations_complete=True, denominator_conserved=True,
        failure_accounting_preserved=True, metric_summaries=summary.metric_summaries,
    )
    assert summary.accounting.observed_attempt_ids == summary.attempt_ids

    metric = summary.metric_summaries["latency"]
    assert metric.n == 3 and len(metric.raw_observations) == 3
    assert (metric.minimum, metric.maximum, metric.mean) == (4.0, 8.0, 6.0)
    account = summary.metrics["latency"]
    assert account.derivation == "monotonic-clock"
    assert account.aggregation == "raw"
    assert account.denominator == "all attempts"
    assert account.required is True
    assert account.denominator_attempt_ids == expected_ids
    assert account.observed_attempt_ids == expected_ids
    assert account.observed_count == 3 and account.not_observed_count == 0
    assert account.summary is metric
    assert set(summary.metrics) == {"latency"}


def test_missing_required_metric_never_becomes_clean_negative():
    required = _preregistration(attempt_ids=("attempt-1", "attempt-2"))
    attempts = [_attempt("attempt-1"), _attempt("attempt-2")]
    with pytest.raises(AccountingError):
        reconcile_attempts(required, attempts, [_row("attempt-1", 4.0)])

    optional_spec = dict(LATENCY_SPEC, required=False)
    optional = _preregistration(attempt_ids=("attempt-1", "attempt-2"), metrics=[optional_spec])
    summary = reconcile_attempts(optional, attempts, [_row("attempt-1", 4.0)])
    metric = summary.metric_summaries["latency"]
    account = summary.metrics["latency"]
    assert metric.n == 1 and len(metric.raw_observations) == 1
    assert metric.minimum is None and metric.maximum is None and metric.mean is None
    assert account.observed_attempt_ids == ("attempt-1",)
    assert account.denominator_attempt_ids == ("attempt-1", "attempt-2")
    assert "attempt-2" not in account.observed_attempt_ids
    assert all(row.value != 0.0 for row in metric.raw_observations)
    assert summary.completed == 2 and summary.omitted == 0


def test_invalid_attempt_is_retained_but_excluded_from_valid_summary():
    preregistration = _preregistration()
    attempts = [
        _attempt("attempt-1"),
        _attempt("attempt-2"),
        _attempt("attempt-3", validity=ProtocolValidity.INVALID),
    ]
    observations = [_row("attempt-1", 10.0), _row("attempt-2", 20.0), _row("attempt-3", 999.0)]

    summary = reconcile_attempts(preregistration, attempts, observations)

    expected_ids = tuple(preregistration.payload["expected_attempt_ids"])
    assert summary.attempt_ids == expected_ids
    assert summary.completed == 3
    assert summary.valid_attempt_ids == frozenset({"attempt-1", "attempt-2"})
    assert summary.invalid_attempt_ids == frozenset({"attempt-3"})
    assert summary.valid_count == 2 and summary.invalid_count == 1
    assert summary.invalid_attempt_ids <= set(summary.attempt_ids)

    metric = summary.metric_summaries["latency"]
    assert metric.n == 2 and len(metric.raw_observations) == 2
    assert (metric.minimum, metric.maximum, metric.mean) == (10.0, 20.0, 15.0)

    account = summary.metrics["latency"]
    assert len(account.rows) == 3
    assert account.observed_attempt_ids == expected_ids
    assert [row.value for row in account.invalid_rows] == [999.0]
    assert [row.value for row in account.valid_rows] == [10.0, 20.0]
    assert 999.0 not in [row.value for row in metric.raw_observations]


def test_denominator_mismatch_and_unreasoned_omission_fail_closed():
    attempts = [_attempt("attempt-1"), _attempt("attempt-2", validity=ProtocolValidity.INVALID)]

    valid_only = _preregistration(attempt_ids=("attempt-1", "attempt-2"),
                                  metrics=[dict(LATENCY_SPEC, denominator="valid attempts")])
    with pytest.raises(AccountingError):
        reconcile_attempts(valid_only, attempts, [_row("attempt-1", 10.0), _row("attempt-2", 20.0)])

    all_attempts = _preregistration(attempt_ids=("attempt-1", "attempt-2"))
    with pytest.raises(AccountingError):
        reconcile_attempts(all_attempts, attempts, [_row("attempt-1", 10.0)])

    unclosed_denominator = _preregistration(
        attempt_ids=("attempt-1", "attempt-2"),
        metrics=[dict(LATENCY_SPEC, denominator="measured attempts")])
    with pytest.raises(MeasurementError):
        reconcile_attempts(unclosed_denominator, attempts,
                           [_row("attempt-1", 10.0), _row("attempt-2", 20.0)])

    omitted_attempts = [
        _attempt("attempt-1"),
        _attempt("attempt-2", terminal_state=AttemptTerminalState.OMITTED),
    ]
    with pytest.raises(AccountingError):
        reconcile_attempts(all_attempts, omitted_attempts, [_row("attempt-1", 10.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(all_attempts, omitted_attempts,
                           [_row("attempt-1", 10.0), _row("attempt-2", 20.0)])

    reasoned = reconcile_attempts(all_attempts, omitted_attempts,
                                  [_row("attempt-1", 10.0), _unavailable("attempt-2")])
    assert reasoned.omitted == 1 and reasoned.completed == 1
    assert reasoned.attempted_count == 1 and reasoned.observed_count == 2
    metric = reasoned.metric_summaries["latency"]
    assert metric.n == 2 and metric.minimum is None and metric.maximum is None and metric.mean is None
    account = reasoned.metrics["latency"]
    assert account.observed_count == 1 and account.not_observed_count == 1
    assert account.rows[1].availability is Availability.NOT_OBSERVED
    assert account.rows[1].value is None


def test_duplicate_missing_extra_attempt_ids_and_metric_cells_fail():
    preregistration = _preregistration()

    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration,
                           [_attempt("attempt-1"), _attempt("attempt-1"), _attempt("attempt-3")],
                           [_row("attempt-1", 1.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration, [_attempt("attempt-1"), _attempt("attempt-2")],
                           [_row("attempt-1", 1.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration,
                           [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3"),
                            _attempt("attempt-4")],
                           [_row("attempt-1", 1.0)])

    attempts = [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3")]
    rows = [_row("attempt-1", 1.0), _row("attempt-2", 2.0), _row("attempt-3", 3.0)]
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration, attempts, rows + [_row("attempt-1", 1.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration, attempts, rows + [_row("attempt-1", 1.0, metric_id="unregistered")])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration, attempts,
                           rows[:-1] + [_row("attempt-9", 3.0)])

    unknown_exclusion = _preregistration(
        metrics=[dict(LATENCY_SPEC, exclusions=["attempt-9"])])
    with pytest.raises(AccountingError):
        reconcile_attempts(unknown_exclusion, attempts, rows)

    ok = reconcile_attempts(preregistration, attempts, rows)
    assert ok.completed == 3 and len(ok.observations) == 3


def test_only_preregistered_exclusions_are_allowed():
    attempts = [
        _attempt("attempt-1"),
        _attempt("attempt-2", terminal_state=AttemptTerminalState.EXCLUDED,
                 exclusion_reason="declared before execution"),
        _attempt("attempt-3"),
    ]
    observations = [_row("attempt-1", 1.0), _row("attempt-3", 3.0)]

    permitted = _preregistration(allowed_exclusions=("attempt-2",))
    summary = reconcile_attempts(permitted, attempts, observations)
    assert summary.excluded == 1 and summary.completed == 2
    assert summary.attempted_count == 2 and summary.observed_count == 3
    assert summary.metrics["latency"].denominator_attempt_ids == ("attempt-1", "attempt-3")
    with pytest.raises(AccountingError):
        reconcile_attempts(permitted, attempts, observations + [_row("attempt-2", 2.0)])

    not_permitted = _preregistration(allowed_exclusions=())
    with pytest.raises(AccountingError):
        reconcile_attempts(not_permitted, attempts, observations)

    wrong_binding = _preregistration(allowed_exclusions=("attempt-2",))
    rebound = [
        _attempt("attempt-1"),
        _attempt("attempt-2", terminal_state=AttemptTerminalState.EXCLUDED,
                 preregistration_id="prereg-other", exclusion_reason="declared before execution"),
        _attempt("attempt-3"),
    ]
    assert wrong_binding.authorizes_exclusion(attempts[1]) is True
    assert wrong_binding.authorizes_exclusion(rebound[1]) is False
    with pytest.raises(AccountingError):
        reconcile_attempts(wrong_binding, rebound, observations)

    omission_is_not_an_exclusion = reconcile_attempts(
        not_permitted,
        [_attempt("attempt-1"),
         _attempt("attempt-2", terminal_state=AttemptTerminalState.OMITTED),
         _attempt("attempt-3")],
        observations + [_unavailable("attempt-2")],
    )
    assert omission_is_not_an_exclusion.omitted == 1
    assert omission_is_not_an_exclusion.excluded == 0

    with pytest.raises(ValueError):
        _attempt("attempt-1", exclusion_reason="reason without an exclusion")


def test_metric_row_requires_unit_derivation_fixture_and_attempt_identity():
    preregistration = _preregistration(attempt_ids=("attempt-1",))
    attempt = _attempt("attempt-1")

    assert validate_measurement_row(_row("attempt-1", 4.0), preregistration, attempt) is None
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-1", 4.0, unit="s"), preregistration, attempt)
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-1", 4.0, derivation="wall-clock"), preregistration, attempt)
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-1", 4.0, source_digest="9" * 64), preregistration, attempt)
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-1", 4.0, metric_id="unregistered"), preregistration, attempt)
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-2", 4.0), preregistration, attempt)
    with pytest.raises(MeasurementError):
        validate_measurement_row(_row("attempt-1", 4.0, run_id="run-2"), preregistration, attempt)

    with pytest.raises(MeasurementError):
        reconcile_attempts(preregistration, [_attempt("attempt-1")],
                           [_row("attempt-1", 4.0, unit="s")])
    with pytest.raises(MeasurementError):
        reconcile_attempts(preregistration, [_attempt("attempt-1")],
                           [_row("attempt-1", 4.0, derivation="wall-clock")])
    with pytest.raises(MeasurementError):
        reconcile_attempts(preregistration, [_attempt("attempt-1")],
                           [_row("attempt-1", 4.0, source_digest="9" * 64)])

    accepted = reconcile_attempts(preregistration, [_attempt("attempt-1")], [_row("attempt-1", 4.0)])
    assert accepted.metric_summaries["latency"].n == 1


def test_single_value_is_not_a_distribution():
    single_preregistration = _preregistration(attempt_ids=("attempt-1",))
    single = reconcile_attempts(single_preregistration, [_attempt("attempt-1")], [_row("attempt-1", 4.0)])
    metric = single.metric_summaries["latency"]
    assert metric.n == 1 and len(metric.raw_observations) == 1
    assert (metric.minimum, metric.maximum, metric.mean) == (None, None, None)
    with pytest.raises(ValueError):
        MetricSummary("latency", "ms", metric.raw_observations, 1, 4.0, 4.0, 4.0)

    paired_preregistration = _preregistration(attempt_ids=("attempt-1", "attempt-2"))
    paired = reconcile_attempts(paired_preregistration, [_attempt("attempt-1"), _attempt("attempt-2")],
                                [_row("attempt-1", 4.0), _row("attempt-2", 8.0)])
    two = paired.metric_summaries["latency"]
    assert two.n == 2 and (two.minimum, two.maximum, two.mean) == (4.0, 8.0, 6.0)

    forbidden = ("failure_rate", "failure-rate", "confidence_interval", "p_value",
                 "significance", "proportion", "percentile", "stddev", "variance")
    exposed = {name for name in dir(measurement) if not name.startswith("__")}
    assert not {name for name in exposed if any(token in name for token in forbidden)}


def test_not_observed_requires_reason_and_is_neither_zero_nor_evidence_class():
    assert "NOT_OBSERVED" in {member.value for member in Availability}
    assert "NOT_OBSERVED" not in {member.value for member in EvidenceClass}

    with pytest.raises((TypeError, ValueError)):
        MetricObservation("latency", "ms", None, "monotonic-clock", FIXTURE_DIGEST, "run-1",
                          "attempt-1", None, availability=Availability.NOT_OBSERVED)
    with pytest.raises((TypeError, ValueError)):
        MetricObservation("latency", "ms", 0.0, "monotonic-clock", FIXTURE_DIGEST, "run-1",
                          "attempt-1", None, availability=Availability.NOT_OBSERVED, reason="no probe")
    with pytest.raises((TypeError, ValueError)):
        MetricObservation("latency", "ms", None, "monotonic-clock", FIXTURE_DIGEST, "run-1",
                          "attempt-1", EvidenceClass.MEASURED, availability=Availability.NOT_OBSERVED,
                          reason="no probe")

    preregistration = _preregistration(attempt_ids=("attempt-1", "attempt-2"))
    summary = reconcile_attempts(preregistration,
                                 [_attempt("attempt-1"), _attempt("attempt-2")],
                                 [_row("attempt-1", 5.0), _unavailable("attempt-2")])
    metric = summary.metric_summaries["latency"]
    assert metric.n == 2
    assert (metric.minimum, metric.maximum, metric.mean) == (None, None, None)
    account = summary.metrics["latency"]
    assert account.observed_count == 1 and account.not_observed_count == 1
    unavailable = account.rows[1]
    assert unavailable.availability is Availability.NOT_OBSERVED
    assert unavailable.value is None and unavailable.evidence_class is None
    assert unavailable.reason == "probe did not return"
    assert [row.value for row in metric.raw_observations if row.value is not None] == [5.0]


def test_assertion_row_requires_canonical_identity_coverage_and_uncertainty_fields():
    preregistration = _preregistration(
        attempt_ids=("attempt-1",),
        metrics=[{
            "metric_id": "usable", "unit": "boolean", "derivation": "editorial-review",
            "aggregation": "raw", "required": True, "denominator": "all attempts",
            "exclusions": [],
        }],
    )
    attempt = _attempt("attempt-1")

    parsed = parse_measurement_record(_assertion_row("attempt-1"))
    assert isinstance(parsed, MetricObservation)
    assert parsed.is_assertion is True
    assert parsed.evidence_class is EvidenceClass.EDITORIAL_INFERENCE
    assert parsed.subject_id == "revision-1" and parsed.predicate == "usable"
    assert parsed.input_coverage == "full" and parsed.uncertainty == "unknown"
    assert parsed.assertion_status == "ACTIVE" and parsed.input_refs == ("artifact-1",)

    for override in (
        {"uncertainty": None},
        {"uncertainty": ""},
        {"input_coverage": None},
        {"input_refs": []},
        {"evidence_class": None},
        {"producer": None},
        {"subject_id": None},
        {"predicate": None},
        {"assertion_status": None},
    ):
        with pytest.raises(MeasurementError):
            parse_measurement_record(_assertion_row("attempt-1", **override))

    with pytest.raises(MeasurementError):
        parse_measurement_record(_assertion_row(
            "attempt-1", availability="NOT_OBSERVED", value=None, reason="no review"))
    with pytest.raises(MeasurementError):
        parse_measurement_record(_assertion_row("attempt-1", unexpected="value"))
    with pytest.raises(MeasurementError):
        parse_measurement_record(_assertion_row("attempt-1", record_kind="ASSERTION"))

    assert validate_measurement_row(parsed, preregistration, attempt) is None
    summary = reconcile_attempts(preregistration, [attempt], [parsed])
    retained = summary.metrics["usable"].rows[0]
    assert retained.evidence_class is EvidenceClass.EDITORIAL_INFERENCE
    assert retained.is_assertion is True and retained.value == 1
    assert summary.metric_summaries["usable"].n == 1


def test_run_sentinel_and_attempt_record_are_closed_disjoint_variants():
    sentinel = RunSentinelRecord("run-1", "index build did not start")
    assert sentinel.record_kind is MeasurementRecordKind.RUN
    assert sentinel.attempt_id is None
    assert sentinel.status == "NOT_STARTED"
    assert sentinel.reason == "index build did not start"
    assert not isinstance(sentinel, AttemptRecord)
    assert {field.name for field in fields(RunSentinelRecord)} == {
        "record_kind", "run_id", "status", "attempt_id", "reason"}
    assert measurement_record_id(sentinel) == RUN_SENTINEL_RECORD_ID == "run_sentinel"

    serialized_sentinel = {
        "record_id": RUN_SENTINEL_RECORD_ID,
        "record_kind": "RUN", "run_id": "run-1", "status": "NOT_STARTED",
        "attempt_id": None, "reason": "index build did not start",
    }
    for prescribed in ("record_id", "record_kind", "status", "attempt_id", "reason"):
        assert prescribed in serialized_sentinel

    with pytest.raises((TypeError, ValueError)):
        RunSentinelRecord("run-1", "index build did not start", attempt_id="attempt-1")
    with pytest.raises((TypeError, ValueError)):
        RunSentinelRecord("run-1", "index build did not start", status="COMPLETED")
    with pytest.raises((TypeError, ValueError)):
        RunSentinelRecord("run-1", "index build did not start", record_kind="ATTEMPT")
    with pytest.raises(MeasurementError):
        RunSentinelRecord("run-1", "index build did not start", record_kind="BOGUS")
    with pytest.raises((TypeError, ValueError)):
        RunSentinelRecord("run-1", "")
    with pytest.raises(TypeError):
        RunSentinelRecord("run-1")
    with pytest.raises(TypeError):
        AttemptMeasurementRecord(sentinel)

    parsed_sentinel = parse_measurement_record(serialized_sentinel)
    assert parsed_sentinel == sentinel
    assert parsed_sentinel.record_kind is MeasurementRecordKind.RUN
    assert parsed_sentinel.status == "NOT_STARTED"
    assert parsed_sentinel.attempt_id is None
    assert parsed_sentinel.reason == "index build did not start"

    for stale in ({"kind": "RUN"}, {"terminal_state": "NOT_STARTED"}):
        with pytest.raises(MeasurementError):
            parse_measurement_record({**serialized_sentinel, **stale})
    with pytest.raises(MeasurementError):
        parse_measurement_record(
            {key: value for key, value in serialized_sentinel.items() if key != "reason"})
    with pytest.raises(MeasurementError):
        parse_measurement_record({**serialized_sentinel, "reason": ""})
    with pytest.raises(MeasurementError):
        parse_measurement_record({**serialized_sentinel, "status": "COMPLETED"})
    with pytest.raises(MeasurementError):
        parse_measurement_record({**serialized_sentinel, "attempt_id": "attempt-1"})
    # GAP 2: the canonical JSONL row identity is a required, pinned slot
    with pytest.raises(MeasurementError, match="record_id"):
        parse_measurement_record(
            {key: value for key, value in serialized_sentinel.items() if key != "record_id"})
    with pytest.raises(MeasurementError, match="MEASUREMENT_RECORD_ID_MISMATCH"):
        parse_measurement_record({**serialized_sentinel, "record_id": "run_sentinel-2"})
    with pytest.raises(MeasurementError, match="MEASUREMENT_RECORD_ID_REQUIRED"):
        parse_measurement_record({**serialized_sentinel, "record_id": "  "})
    with pytest.raises(MeasurementError, match="MEASUREMENT_RECORD_ID_REQUIRED"):
        parse_measurement_record({**serialized_sentinel, "record_id": 1})

    parsed_attempt = parse_measurement_record({
        "record_id": "attempt-1",
        "record_kind": "ATTEMPT", "run_id": "run-1", "attempt_id": "attempt-1",
        "process_id": "process-1", "terminal_state": "COMPLETED", "validity": "VALID",
        "preregistration_id": "prereg-1", "exclusion_reason": None})
    assert isinstance(parsed_attempt, AttemptMeasurementRecord)
    assert isinstance(parsed_attempt.attempt, AttemptRecord)
    assert measurement_record_id(parsed_attempt) == "attempt-1"
    assert parsed_attempt.attempt == AttemptRecord(
        "run-1", "attempt-1", "process-1", AttemptTerminalState.COMPLETED,
        ProtocolValidity.VALID, "prereg-1", None)
    with pytest.raises(MeasurementError):
        parse_measurement_record({"record_kind": "OBSERVATION", "run_id": "run-1"})

    preregistration = _preregistration(attempt_ids=("attempt-1",))
    summary = reconcile_attempts(preregistration, [sentinel, _attempt("attempt-1")],
                                 [_row("attempt-1", 4.0)])
    assert summary.run_sentinels == (sentinel,)
    assert summary.attempt_ids == ("attempt-1",)
    assert summary.completed == 1 and summary.observed_count == 1
    with pytest.raises(TypeError):
        reconcile_attempts(preregistration, [_attempt("attempt-1")], [sentinel, _row("attempt-1", 4.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration,
                           [RunSentinelRecord("run-9", "unpreregistered run"), _attempt("attempt-1")],
                           [_row("attempt-1", 4.0)])
    with pytest.raises(AccountingError):
        reconcile_attempts(preregistration, [sentinel, sentinel, _attempt("attempt-1")],
                           [_row("attempt-1", 4.0)])

    assert SCHEMA_PATH.is_file(), "measurement schema must exist"
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert "record_kind" in SCHEMA_PATH.read_text(encoding="utf-8")
    variants = schema["oneOf"]
    assert isinstance(variants, list) and len(variants) == 3
    names = [variant["$ref"].rsplit("/", 1)[-1] for variant in variants]
    assert set(names) == {"runSentinel", "attemptRecord", "observation"}
    definitions = schema["$defs"]

    def resolve(node):
        if "$ref" in node:
            return definitions[node["$ref"].rsplit("/", 1)[-1]]
        return node

    discriminators = {"runSentinel": "RUN", "attemptRecord": "ATTEMPT", "observation": "OBSERVATION"}
    seen = set()
    for name, discriminator in discriminators.items():
        variant = definitions[name]
        assert variant["additionalProperties"] is False
        assert variant["properties"]["record_kind"] == {"const": discriminator}
        assert "kind" not in variant["properties"]
        assert set(variant["required"]) == set(variant["properties"])
        seen.add(discriminator)
    assert seen == {"RUN", "ATTEMPT", "OBSERVATION"}

    run_sentinel = definitions["runSentinel"]
    assert {"record_id", "record_kind", "status", "attempt_id", "reason"} <= set(run_sentinel["required"])
    assert run_sentinel["properties"]["record_id"] == {"const": RUN_SENTINEL_RECORD_ID}
    assert run_sentinel["properties"]["record_kind"] == {"const": "RUN"}
    assert run_sentinel["properties"]["status"] == {"const": "NOT_STARTED"}
    assert run_sentinel["properties"]["attempt_id"] == {"type": "null"}
    assert run_sentinel["properties"]["reason"] == {"type": "string", "minLength": 1}
    assert "terminal_state" not in run_sentinel["properties"]

    # GAP 2: every variant declares record_id, and every non-literal variant uses
    # the canonical closed id pattern -- matching the runtime derivation exactly.
    id_pattern = definitions["id"]
    assert id_pattern == {"type": "string", "pattern": "^[a-z0-9][a-z0-9_-]{0,127}$"}
    for name in ("attemptRecord", "observation"):
        assert definitions[name]["properties"]["record_id"] == {"$ref": "#/$defs/id"}
        assert "record_id" in definitions[name]["required"]

    attempt_record = definitions["attemptRecord"]
    assert "status" not in attempt_record["properties"]
    assert set(resolve(attempt_record["properties"]["terminal_state"])["enum"]) == {
        "COMPLETED", "FAILED", "OMITTED", "EXCLUDED"}
    assert "NOT_STARTED" not in resolve(attempt_record["properties"]["terminal_state"])["enum"]

    observation_fields = {"record_id", "record_kind"} | {field.name for field in fields(MetricObservation)}
    assert set(definitions["observation"]["required"]) == observation_fields
    assert "allOf" in definitions["observation"]
    assert "allOf" in attempt_record


def test_record_ids_are_pinned_deterministic_and_unique_per_row_population():
    """GAP 2: the canonical JSONL row identity is required, pinned, and unique.

    ``gate0.canonical_json.canonical_jsonl`` refuses a row population that lacks
    a string ``record_id``, that is not ascending, or that repeats an identity.
    The measurement surface derives the same identity deterministically and
    fails closed on it before any serializer is reached.
    """
    sentinel = {
        "record_id": "run_sentinel", "record_kind": "RUN", "run_id": "run-1",
        "status": "NOT_STARTED", "attempt_id": None, "reason": "the run never started",
    }
    attempt_row = {
        "record_id": "attempt-1", "record_kind": "ATTEMPT", "run_id": "run-1",
        "attempt_id": "attempt-1", "process_id": "process-1", "terminal_state": "COMPLETED",
        "validity": "VALID", "preregistration_id": "prereg-1", "exclusion_reason": None,
    }
    observation = _row("attempt-1", 4.0)
    observation_row = {
        "record_id": opaque_id("observation", ["run-1", "attempt-1", "latency"]),
        "record_kind": "OBSERVATION", "metric_id": observation.metric_id, "unit": observation.unit,
        "value": observation.value, "derivation": observation.derivation,
        "source_digest": observation.source_digest, "run_id": observation.run_id,
        "attempt_id": observation.attempt_id, "evidence_class": None, "availability": "OBSERVED",
        "reason": None, "is_assertion": False, "subject_id": None, "predicate": None,
        "value_type": None, "producer": None, "producer_ref": None, "input_refs": [],
        "input_coverage": None, "uncertainty": None, "assertion_status": None,
        "review_refs": [], "retention_refs": [],
    }

    # derivation is deterministic and matches the pinned literal / id pattern / cell identity
    assert measurement_record_id(sentinel) == RUN_SENTINEL_RECORD_ID == "run_sentinel"
    assert measurement_record_id(attempt_row) == "attempt-1"
    assert measurement_record_id(observation_row) == observation_row["record_id"]
    assert measurement_record_id(observation) == observation_row["record_id"]
    assert measurement_record_id(parse_measurement_record(observation_row)) == observation_row["record_id"]
    assert measurement_record_id(parse_measurement_record(attempt_row)) == "attempt-1"
    assert measurement_record_id(parse_measurement_record(sentinel)) == RUN_SENTINEL_RECORD_ID
    for row in (sentinel, attempt_row, observation_row):
        assert measurement_record_id(row) == measurement_record_id(dict(row))
        assert parse_measurement_record(row) is not None

    # a row WITHOUT record_id is refused
    for row in (sentinel, attempt_row, observation_row):
        without = {key: value for key, value in row.items() if key != "record_id"}
        with pytest.raises(MeasurementError, match="record_id"):
            parse_measurement_record(without)

    # a WRONG record_id is refused rather than trusted
    with pytest.raises(MeasurementError, match="MEASUREMENT_RECORD_ID_MISMATCH"):
        parse_measurement_record({**attempt_row, "record_id": "attempt-2"})
    with pytest.raises(MeasurementError, match="MEASUREMENT_RECORD_ID_MISMATCH"):
        parse_measurement_record({**observation_row,
                                  "record_id": opaque_id("observation", ["run-1", "attempt-1", "other"])})

    # a duplicate record_id is refused over the population, and the population is
    # required to be strictly ascending exactly as canonical_jsonl requires
    ascending = sorted((sentinel, attempt_row, observation_row), key=lambda row: row["record_id"])
    assert [row["record_id"] for row in ascending] == [
        "attempt-1", observation_row["record_id"], "run_sentinel"]
    assert len(validate_measurement_rows(ascending)) == 3
    with pytest.raises(MeasurementError, match="DUPLICATE_RECORD_ID"):
        validate_measurement_rows([attempt_row, {**attempt_row}])
    with pytest.raises(MeasurementError, match="MEASUREMENT_ROWS_NOT_ASCENDING"):
        validate_measurement_rows([observation_row, attempt_row])
    # a valid different legal variation keeps the positive control alive
    second = {**attempt_row, "record_id": "attempt-10", "attempt_id": "attempt-10"}
    assert len(validate_measurement_rows([attempt_row, second])) == 2
    with pytest.raises(MeasurementError, match="sequence of rows"):
        validate_measurement_rows("attempt-1")


def test_accounting_projection_derives_every_widened_field_truthfully():
    preregistration = _preregistration()
    attempts = [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3")]
    observations = [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)]

    summary = reconcile_attempts(preregistration, attempts, observations)
    accounting = summary.accounting

    assert isinstance(accounting, AccountingSummary)
    assert accounting.attempts == summary.attempt_records == tuple(attempts)
    assert accounting.protocol_valid is True
    assert accounting.required_observations_complete is True
    assert accounting.denominator_conserved is True
    assert accounting.failure_accounting_preserved is True
    assert dict(accounting.metric_summaries) == dict(summary.metric_summaries)
    assert accounting.metric_summaries["latency"] is summary.metrics["latency"].summary
    expected_ids = tuple(preregistration.payload["expected_attempt_ids"])
    assert (accounting.expected_attempt_ids, accounting.observed_attempt_ids,
            accounting.completed, accounting.failed, accounting.omitted, accounting.excluded) == (
        expected_ids, expected_ids, 3, 0, 0, 0)


def test_accounting_projection_is_fail_closed_for_invalid_omitted_and_optional_only_metrics():
    # (a) an INVALID retained attempt makes the run-level protocol_valid False
    #     while key-set and failure accounting stay conserved.
    preregistration = _preregistration()
    invalid = [
        _attempt("attempt-1"),
        _attempt("attempt-2"),
        _attempt("attempt-3", validity=ProtocolValidity.INVALID),
    ]
    invalid_accounting = reconcile_attempts(
        preregistration, invalid, [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)],
    ).accounting
    assert invalid_accounting.protocol_valid is False
    assert invalid_accounting.denominator_conserved is True
    assert invalid_accounting.failure_accounting_preserved is True
    assert invalid_accounting.required_observations_complete is True

    # (b) a required metric cell that is NOT_OBSERVED breaks completeness even
    #     though every attempt stays protocol-valid and fully accounted for.
    paired = _preregistration(attempt_ids=("attempt-1", "attempt-2"))
    omitted = [_attempt("attempt-1"),
               _attempt("attempt-2", terminal_state=AttemptTerminalState.OMITTED)]
    omitted_accounting = reconcile_attempts(
        paired, omitted, [_row("attempt-1", 4.0), _unavailable("attempt-2")],
    ).accounting
    assert omitted_accounting.required_observations_complete is False
    assert omitted_accounting.protocol_valid is True
    assert omitted_accounting.denominator_conserved is True
    assert omitted_accounting.failure_accounting_preserved is True
    assert (omitted_accounting.completed, omitted_accounting.failed,
            omitted_accounting.omitted, omitted_accounting.excluded) == (1, 0, 1, 0)
    assert omitted_accounting.attempts == tuple(omitted)

    # (c) with only optional metrics there is no required population to complete;
    #     the truthful reading of "every required metric is complete" holds.
    optional = _preregistration(attempt_ids=("attempt-1", "attempt-2"),
                                metrics=[dict(LATENCY_SPEC, required=False)])
    optional_accounting = reconcile_attempts(
        optional, [_attempt("attempt-1"), _attempt("attempt-2")], [_row("attempt-1", 4.0)],
    ).accounting
    assert optional_accounting.required_observations_complete is True
    assert optional_accounting.protocol_valid is True
    assert optional_accounting.failure_accounting_preserved is True


def test_accounting_projection_recomputes_failure_accounting_from_the_retained_records():
    preregistration = _preregistration()
    mixed = [
        _attempt("attempt-1"),
        _attempt("attempt-2", terminal_state=AttemptTerminalState.FAILED),
        _attempt("attempt-3"),
    ]
    accounting = reconcile_attempts(
        preregistration, mixed, [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)],
    ).accounting
    assert accounting.failure_accounting_preserved is True
    assert (accounting.completed, accounting.failed, accounting.omitted, accounting.excluded) == (2, 1, 0, 0)
    assert [record.terminal_state for record in accounting.attempts] == [
        AttemptTerminalState.COMPLETED, AttemptTerminalState.FAILED, AttemptTerminalState.COMPLETED]

    excluded_preregistration = _preregistration(allowed_exclusions=("attempt-2",))
    excluded = reconcile_attempts(
        excluded_preregistration,
        [_attempt("attempt-1"),
         _attempt("attempt-2", terminal_state=AttemptTerminalState.EXCLUDED,
                  exclusion_reason="declared before execution"),
         _attempt("attempt-3", terminal_state=AttemptTerminalState.OMITTED)],
        [_row("attempt-1", 4.0), _unavailable("attempt-3")],
    ).accounting
    assert (excluded.completed, excluded.failed, excluded.omitted, excluded.excluded) == (1, 0, 1, 1)
    assert excluded.failure_accounting_preserved is True
    assert excluded.denominator_conserved is True
    assert excluded.protocol_valid is True
    assert excluded.required_observations_complete is False
    assert {record.attempt_id for record in excluded.attempts} == {"attempt-1", "attempt-2", "attempt-3"}


def test_nonempty_candidate_mechanism_map_seals_and_leaves_accounting_untouched():
    mechanism = {
        "mechanism_id": "mechanism-a", "cause_id": "cause-a",
        "addresses_metric_id": "latency", "description": "short vector append",
    }
    preregistration = _preregistration(
        attempt_ids=("attempt-1",), mechanisms=(mechanism,),
        blocked_state={"permitted": True, "reason": "blocked pre-attempt state permitted"},
    )
    assert len(preregistration.payload["candidate_mechanisms"]) == 1
    assert preregistration.payload["blocked_pre_attempt_state"]["permitted"] is True

    summary = reconcile_attempts(preregistration, [_attempt("attempt-1")], [_row("attempt-1", 4.0)])
    assert summary.accounting.failure_accounting_preserved is True
    assert summary.accounting.required_observations_complete is True
    assert summary.accounting.protocol_valid is True


def test_accounting_derivations_are_recomputed_over_the_held_records():
    """Prove the widened flags are DERIVED, not hardcoded True.

    A fully reconciled producer always satisfies the conservation invariants, so
    the two flags it cannot otherwise expose as False are probed by deliberately
    violating the held records after construction (test-only mutation of a frozen
    instance; no producer path can reach these states, which is exactly why the
    flags must be recomputed rather than asserted).
    """
    preregistration = _preregistration()
    attempts = [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3")]
    observations = [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)]

    healthy = reconcile_attempts(preregistration, attempts, observations)
    assert healthy.accounting.failure_accounting_preserved is True
    object.__setattr__(healthy, "attempt_records", healthy.attempt_records[:-1])
    assert healthy.failure_accounting_preserved is False
    assert healthy.accounting.failure_accounting_preserved is False

    degraded = reconcile_attempts(preregistration, attempts, observations)
    assert degraded.accounting.denominator_conserved is True
    object.__setattr__(degraded, "metrics", MappingProxyType({}))
    assert degraded.denominator_conserved is False
    assert degraded.accounting.denominator_conserved is False
    assert degraded.accounting.protocol_valid is False


# --- repair-wave1 FIX 2: an empty required denominator is NOT vacuous -------- #


def _omitted(attempt_id):
    return _attempt(attempt_id, terminal_state=AttemptTerminalState.OMITTED)


def _completed_metric_preregistration():
    """A REQUIRED metric whose denominator selects only COMPLETED attempts."""
    return _preregistration(
        attempt_ids=("attempt-1", "attempt-2", "attempt-3"),
        metrics=[dict(LATENCY_SPEC, denominator="completed-attempts")],
    )


def test_required_metric_with_an_empty_denominator_is_incomplete_never_vacuous():
    """A required metric with no eligible attempt has NO evidence, so it cannot be complete.

    Reproduced by falsify-wave1 probe 3b: three OMITTED attempts with a required
    ``completed-attempts`` metric yielded ``required_observations_complete=True``
    and ``protocol_valid=True``.
    """
    preregistration = _completed_metric_preregistration()
    summary = reconcile_attempts(
        preregistration, [_omitted(attempt_id) for attempt_id in ("attempt-1", "attempt-2", "attempt-3")], [],
    )
    account = summary.metrics["latency"]
    accounting = summary.accounting

    assert account.denominator_attempt_ids == ()
    assert account.required is True
    assert accounting.required_observations_complete is False
    # the attempt population itself stays conserved and protocol-valid
    assert accounting.protocol_valid is True
    assert accounting.denominator_conserved is True
    assert accounting.failure_accounting_preserved is True
    assert (accounting.completed, accounting.omitted) == (0, 3)


def test_required_metric_whose_valid_attempt_intersection_is_empty_is_incomplete():
    """The denominator may be non-empty while every member is protocol-INVALID."""
    preregistration = _completed_metric_preregistration()
    invalid = [_attempt(attempt_id, validity=ProtocolValidity.INVALID)
               for attempt_id in ("attempt-1", "attempt-2", "attempt-3")]
    rows = [_row(attempt_id, 4.0) for attempt_id in ("attempt-1", "attempt-2", "attempt-3")]
    summary = reconcile_attempts(preregistration, invalid, rows)
    accounting = summary.accounting

    assert summary.metrics["latency"].denominator_attempt_ids == (
        "attempt-1", "attempt-2", "attempt-3")
    assert summary.valid_attempt_ids == frozenset()
    assert accounting.required_observations_complete is False
    assert accounting.protocol_valid is False


def test_required_metric_positive_controls_stay_complete_and_optional_empties_do_not_break():
    # (a) a fully observed required denominator is complete
    complete = reconcile_attempts(
        _preregistration(),
        [_attempt("attempt-1"), _attempt("attempt-2"), _attempt("attempt-3")],
        [_row("attempt-1", 4.0), _row("attempt-2", 6.0), _row("attempt-3", 8.0)],
    )
    assert complete.accounting.required_observations_complete is True
    assert complete.metrics["latency"].denominator_attempt_ids == (
        "attempt-1", "attempt-2", "attempt-3")

    # (b) the same empty denominator on an OPTIONAL metric never breaks completeness
    optional = _preregistration(
        attempt_ids=("attempt-1",), metrics=[dict(LATENCY_SPEC, required=False,
                                                  denominator="completed-attempts")],
    )
    optional_summary = reconcile_attempts(optional, [_omitted("attempt-1")], [])
    assert optional_summary.metrics["latency"].denominator_attempt_ids == ()
    assert optional_summary.accounting.required_observations_complete is True

    # (c) the documented vacuity (every metric optional) is preserved
    all_optional = _preregistration(
        attempt_ids=("attempt-1",), metrics=[dict(LATENCY_SPEC, required=False)],
    )
    observed = reconcile_attempts(all_optional, [_attempt("attempt-1")], [_row("attempt-1", 4.0)])
    assert observed.accounting.required_observations_complete is True
