from collections.abc import Mapping as MappingABC
from dataclasses import FrozenInstanceError
from dataclasses import fields
import json
from pathlib import Path

import pytest

from gate2.contracts import (
    PREREGISTRATION_SCHEMA_VERSION,
    AttemptRecord,
    AttemptTerminalState,
    AccountingSummary,
    Availability,
    Disposition,
    EvidenceClass,
    FaultEvent,
    MetricObservation,
    MetricSummary,
    ProtocolValidity,
    RecoveryAssessment,
    RootCObservation,
    Scope,
    UnsupportedSchemaVersionError,
)


def test_evidence_class_availability_validity_and_disposition_namespaces_are_distinct():
    assert {member.value for member in EvidenceClass} == {
        "MEASURED",
        "MATCHED",
        "VISUALLY_OBSERVED",
        "AUDIO_OBSERVED",
        "EDITORIAL_INFERENCE",
    }
    assert "NOT_OBSERVED" in {member.value for member in Availability}
    assert "NOT_OBSERVED" not in {member.value for member in EvidenceClass}
    assert "NOT_OBSERVED" not in {member.value for member in Disposition}
    assert {member.value for member in ProtocolValidity} == {"VALID", "INVALID"}
    assert {member.value for member in Disposition} == {
        "INVALID_PROTOCOL",
        "PRECONDITION_UNMET",
        "INSUFFICIENT_EVIDENCE",
        "NO_DEFICIT_OBSERVED",
        "DEFICIT_REPRODUCED",
        "CLASSIFICATION_AMBIGUOUS",
        "NO_MECHANISM_MAPPED",
        "ELIGIBLE_FOR_LATER_EVALUATION",
    }
    attempt = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.COMPLETED, ProtocolValidity.VALID)
    assert attempt.terminal_state is AttemptTerminalState.COMPLETED
    assert attempt.validity is ProtocolValidity.VALID
    with pytest.raises(FrozenInstanceError):
        attempt.run_id = "changed"
    with pytest.raises((TypeError, ValueError)):
        AttemptRecord("", "attempt-2", "process-1", AttemptTerminalState.COMPLETED, ProtocolValidity.VALID)
    raw = (MetricObservation("latency", "ms", 4.0, "clock", "a" * 64, "run-1", "attempt-1", None),)
    summary = MetricSummary("latency", "ms", raw, 1, None, None, None)
    assert summary.raw_observations == raw and summary.n == 1
    assert (summary.minimum, summary.maximum, summary.mean) == (None, None, None)
    two = raw + (MetricObservation("latency", "ms", 6.0, "clock", "b" * 64, "run-2", "attempt-2", None),)
    assert MetricSummary("latency", "ms", two, 2, 4.0, 6.0, 5.0).n == 2
    with pytest.raises(ValueError):
        MetricSummary("latency", "ms", two, 2, 4.0, 6.0, 4.0)
    with pytest.raises(ValueError):
        MetricSummary("latency", "ms", (raw[0], raw[0]), 2, 4.0, 4.0, 4.0)


def test_synthetic_scope_enum_has_no_archive_or_production_value():
    assert {member.value for member in Scope} == {"synthetic_local"}


def test_frozen_preregistration_and_measurement_shapes_are_closed_and_identity_bound():
    from gate2.contracts import (PREREGISTRATION_REQUIRED_FIELDS, DecisionResult,
                                 SealedPreregistration, VerificationReport)

    preregistration_fields = {field.name for field in fields(SealedPreregistration)}
    assert {"payload", "digest"} <= preregistration_fields
    assert {"schema_version", "protocol_version", "preregistration_id", "generation_id",
            "parent_generation_id", "execution_commit", "execution_digest", "root_c_commit",
            "workload_generator", "workload_version", "seed", "scenario", "fixture_digests",
            "dimension_bounds", "expected_run_ids", "expected_attempt_ids", "fresh_process_requirements",
            "fault_point", "fault_schedule", "fault_injection_confirmation", "metrics",
            "threshold", "threshold_rationale", "runtime_identity", "environment_identity",
            "configuration_identity", "resource_bounds", "artifact_policy_refs", "scope",
            "allowed_exclusions", "candidate_mechanisms", "blocked_pre_attempt_state"
            } == set(PREREGISTRATION_REQUIRED_FIELDS)
    assert [field.name for field in fields(DecisionResult)] == [
        "validity", "disposition", "eligible_candidate_id", "reasons", "supporting_attempt_ids", "rule_version"
    ]
    assert [field.name for field in fields(VerificationReport)] == [
        "valid", "protocol_validity", "recomputed_disposition", "eligible_candidate_id", "failures"
    ]


def test_measurement_value_availability_and_frozen_exclusion_invariants():
    with pytest.raises((TypeError, ValueError)):
        MetricObservation("latency", "ms", 4.0, "clock", "a" * 64, "run-1", "attempt-1", EvidenceClass.MEASURED,
                         availability=Availability.NOT_OBSERVED, reason="not available")
    with pytest.raises((TypeError, ValueError)):
        MetricObservation("latency", "ms", None, "clock", "a" * 64, "run-1", "attempt-1", None)
    valid = MetricObservation("latency", "ms", 4.0, "clock", "a" * 64, "run-1", "attempt-1", None)
    assert (valid.run_id, valid.attempt_id, valid.metric_id) == ("run-1", "attempt-1", "latency")
    unavailable = MetricObservation("latency", "ms", None, "clock", "a" * 64, "run-1", "attempt-1", None,
                                    availability=Availability.NOT_OBSERVED, reason="clock unavailable")
    assert unavailable.availability is Availability.NOT_OBSERVED
    assertion = MetricObservation("claim", "bool", 1, "review", "b" * 64, "run-1", "attempt-1",
                                  EvidenceClass.EDITORIAL_INFERENCE, is_assertion=True, subject_id="revision-1",
                                  predicate="usable", value_type="boolean", producer="human", producer_ref="review-1",
                                  input_refs=("artifact-1",), input_coverage="full", uncertainty="unknown",
                                  assertion_status="ACTIVE")
    assert assertion.identity == ("run-1", "attempt-1", "claim")
    with pytest.raises((TypeError, ValueError)):
        AttemptRecord("run-1", "attempt-1", "process-1", "EXCLUDED", ProtocolValidity.VALID)
    excluded = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.EXCLUDED,
                             ProtocolValidity.VALID, "pre-1", "declared exclusion")
    assert excluded.exclusion_reason == "declared exclusion"


def test_strict_accounting_fault_and_recovery_record_invariants():
    with pytest.raises(ValueError):
        AccountingSummary(("attempt-1",), ("attempt-2",), 1, 0, 0, 0)
    with pytest.raises((TypeError, ValueError)):
        FaultEvent("event-1", "fault-1", "run-1", "attempt-1", "point", "yes")
    with pytest.raises(ValueError):
        RootCObservation("observation-1", "run-1", "attempt-1", "generation-1", "predicate", None,
                         Availability.NOT_OBSERVED)
    with pytest.raises((TypeError, ValueError)):
        RecoveryAssessment("assessment-1", "run-1", "attempt-1", (("predicate", "yes"),), True, Availability.OBSERVED)
    with pytest.raises((TypeError, ValueError)):
        AccountingSummary(("attempt-1",), ("attempt-1",), True, 0, 0, 0)


def _valid_preregistration_payload():
    return {
        "schema_version": PREREGISTRATION_SCHEMA_VERSION, "protocol_version": "1", "preregistration_id": "pre-1", "generation_id": "gen-1",
        "parent_generation_id": None, "execution_commit": "abc123", "execution_digest": "a" * 64,
        "root_c_commit": "def456", "workload_generator": "generator", "workload_version": "1", "seed": 7,
        "scenario": "baseline", "fixture_digests": {"fixture-1": "b" * 64}, "dimension_bounds": {"rows": [1, 10]},
        "expected_run_ids": ["run-1"], "expected_attempt_ids": ["attempt-1"],
        "fresh_process_requirements": {"attempt-1": True}, "fault_point": "none", "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not applicable"},
        "metrics": [{"metric_id": "latency", "unit": "ms", "derivation": "clock", "aggregation": "mean",
                     "required": True, "denominator": "valid attempts", "exclusions": []}],
        "threshold": {"operator": "lt", "value": 100}, "threshold_rationale": "experiment question",
        "runtime_identity": {"python": "3.x"}, "environment_identity": {"host": {"availability": "NOT_OBSERVED", "reason": "not recorded"}},
        "configuration_identity": {"profile": "fixed"}, "resource_bounds": {"max_rows": 10},
        "artifact_policy_refs": {"evidence_bundle": {"decision": "ALLOW", "decision_id": "policy-1"}},
        "scope": "synthetic_local", "allowed_exclusions": ["attempt-1"],
        "candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                  "addresses_metric_id": "latency", "description": "candidate explanation"}],
        "blocked_pre_attempt_state": {"permitted": True, "reason": "protocol permits a blocked run"},
    }


def test_preregistration_seal_binds_closed_payload_and_rejects_unknown_fields():
    from gate2.contracts import SealedPreregistration, seal_preregistration, verify_preregistration

    payload = _valid_preregistration_payload()
    sealed = seal_preregistration(payload)
    assert verify_preregistration(sealed).validity is ProtocolValidity.VALID
    with pytest.raises(TypeError):
        sealed.payload["scenario"] = "changed"
    with pytest.raises(ValueError):
        SealedPreregistration(sealed.payload, "0" * 64)
    object.__setattr__(sealed, "digest", "0" * 64)
    assert verify_preregistration(sealed).validity is ProtocolValidity.INVALID
    with pytest.raises((TypeError, ValueError)):
        seal_preregistration({**payload, "unexpected": True})
    with pytest.raises((TypeError, ValueError)):
        seal_preregistration({key: value for key, value in payload.items() if key != "fixture_digests"})


def test_exclusion_authorization_binds_attempt_and_preregistration_identity():
    from gate2.contracts import seal_preregistration

    sealed = seal_preregistration(_valid_preregistration_payload())
    authorized = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.EXCLUDED,
                               ProtocolValidity.VALID, "pre-1", "declared exclusion")
    wrong_preregistration = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.EXCLUDED,
                                          ProtocolValidity.VALID, "pre-other", "declared exclusion")
    unlisted_attempt = AttemptRecord("run-1", "attempt-2", "process-1", AttemptTerminalState.EXCLUDED,
                                     ProtocolValidity.VALID, "pre-1", "declared exclusion")
    assert sealed.authorizes_exclusion(authorized)
    assert not sealed.authorizes_exclusion(wrong_preregistration)
    assert not sealed.authorizes_exclusion(unlisted_attempt)


def _single_observation_summary():
    raw = (MetricObservation("latency", "ms", 4.0, "clock", "a" * 64, "run-1", "attempt-1", None),)
    return MetricSummary("latency", "ms", raw, 1, None, None, None)


def test_accounting_summary_widening_keeps_the_frozen_six_fields_and_fails_closed_by_default():
    assert [field.name for field in fields(AccountingSummary)] == [
        "expected_attempt_ids", "observed_attempt_ids", "completed", "failed", "omitted", "excluded",
        "attempts", "protocol_valid", "required_observations_complete", "denominator_conserved",
        "failure_accounting_preserved", "metric_summaries",
    ]
    legacy = AccountingSummary(("attempt-1",), ("attempt-1",), 1, 0, 0, 0)
    assert legacy.attempts == ()
    assert legacy.protocol_valid is False
    assert legacy.required_observations_complete is False
    assert legacy.denominator_conserved is False
    assert legacy.failure_accounting_preserved is False
    assert isinstance(legacy.metric_summaries, MappingABC)
    assert dict(legacy.metric_summaries) == {}

    attempt = AttemptRecord("run-1", "attempt-1", "process-1", AttemptTerminalState.COMPLETED,
                            ProtocolValidity.VALID)
    summary = _single_observation_summary()
    widened = AccountingSummary(
        ("attempt-1",), ("attempt-1",), 1, 0, 0, 0, attempts=(attempt,), protocol_valid=True,
        required_observations_complete=True, denominator_conserved=True,
        failure_accounting_preserved=True, metric_summaries={"latency": summary},
    )
    assert widened.attempts == (attempt,)
    assert widened.protocol_valid is True and widened.denominator_conserved is True
    assert dict(widened.metric_summaries) == {"latency": summary}

    base = {
        "expected_attempt_ids": ("attempt-1",), "observed_attempt_ids": ("attempt-1",),
        "completed": 1, "failed": 0, "omitted": 0, "excluded": 0, "attempts": (attempt,),
        "protocol_valid": True, "required_observations_complete": True, "denominator_conserved": True,
        "failure_accounting_preserved": True, "metric_summaries": {"latency": summary},
    }
    for bad in (
        {"attempts": (attempt, "attempt-1")},
        {"attempts": (attempt, attempt)},
        {"protocol_valid": 1},
        {"required_observations_complete": "yes"},
        {"denominator_conserved": None},
        {"failure_accounting_preserved": 0},
        {"metric_summaries": {"latency": "not-a-summary"}},
        {"metric_summaries": {"other": summary}},
        {"metric_summaries": "latency"},
    ):
        with pytest.raises((TypeError, ValueError)):
            AccountingSummary(**{**base, **bad})


def test_recovery_assessment_widening_is_additive_and_fails_closed_by_default():
    assert [field.name for field in fields(RecoveryAssessment)] == [
        "assessment_id", "run_id", "attempt_id", "predicate_results", "invariant_preserved",
        "availability", "observed_fault_point", "injection_confirmed", "harness_failed", "reason",
    ]
    legacy = RecoveryAssessment("assessment-1", "run-1", "attempt-1", (("invariant", True),), True,
                               Availability.OBSERVED)
    assert legacy.observed_fault_point is None
    assert legacy.injection_confirmed is False
    assert legacy.harness_failed is False
    assert legacy.reason is None

    observed = RecoveryAssessment(
        "assessment-1", "run-1", "attempt-1", (("invariant", True),), True, Availability.OBSERVED,
        observed_fault_point="crash-before-commit", injection_confirmed=True, harness_failed=False,
        reason="fault point observed as declared",
    )
    assert observed.observed_fault_point == "crash-before-commit"
    assert observed.injection_confirmed is True and observed.harness_failed is False
    assert observed.reason == "fault point observed as declared"
    harness = RecoveryAssessment(
        "assessment-2", "run-1", "attempt-1", (("invariant", True),), False, Availability.NOT_OBSERVED,
        observed_fault_point=None, injection_confirmed=False, harness_failed=True,
        reason="harness malfunction prevented the declared injection",
    )
    assert harness.harness_failed is True and harness.observed_fault_point is None

    base = {
        "assessment_id": "assessment-1", "run_id": "run-1", "attempt_id": "attempt-1",
        "predicate_results": (("invariant", True),), "invariant_preserved": True,
        "availability": Availability.OBSERVED,
    }
    for bad in (
        {"observed_fault_point": ""},
        {"observed_fault_point": 3},
        {"injection_confirmed": "yes"},
        {"harness_failed": 1},
        {"reason": ""},
        {"reason": 0},
    ):
        with pytest.raises((TypeError, ValueError)):
            RecoveryAssessment(**{**base, **bad})


def test_candidate_mechanisms_and_blocked_pre_attempt_state_are_closed_required_fields():
    from gate2.contracts import PREREGISTRATION_REQUIRED_FIELDS, seal_preregistration

    assert {"candidate_mechanisms", "blocked_pre_attempt_state"} <= set(PREREGISTRATION_REQUIRED_FIELDS)

    payload = _valid_preregistration_payload()
    sealed = seal_preregistration(payload)
    assert len(sealed.payload["candidate_mechanisms"]) == 1
    assert dict(sealed.payload["candidate_mechanisms"][0]) == payload["candidate_mechanisms"][0]
    assert dict(sealed.payload["blocked_pre_attempt_state"]) == {"permitted": True,
                                                                "reason": "protocol permits a blocked run"}

    empty = _valid_preregistration_payload()
    empty["candidate_mechanisms"] = []
    empty["blocked_pre_attempt_state"] = {"permitted": False, "reason": "blocked runs are not permitted"}
    assert seal_preregistration(empty).payload["candidate_mechanisms"] == ()

    for bad in (
        {"candidate_mechanisms": {"mechanism_id": "mechanism-a"}},
        {"candidate_mechanisms": "mechanism-a"},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "latency"}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "latency", "description": "d", "extra": True}]},
        {"candidate_mechanisms": [{"mechanism_id": "", "cause_id": "cause-a",
                                   "addresses_metric_id": "latency", "description": "d"}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": 3, "description": "d"}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "latency", "description": "d"},
                                  {"mechanism_id": "mechanism-a", "cause_id": "cause-b",
                                   "addresses_metric_id": "latency", "description": "d2"}]},
        {"blocked_pre_attempt_state": {"permitted": True}},
        {"blocked_pre_attempt_state": {"permitted": True, "reason": "r", "extra": True}},
        {"blocked_pre_attempt_state": {"permitted": "yes", "reason": "r"}},
        {"blocked_pre_attempt_state": {"permitted": True, "reason": ""}},
        {"blocked_pre_attempt_state": True},
    ):
        with pytest.raises((TypeError, ValueError)):
            seal_preregistration({**_valid_preregistration_payload(), **bad})


# --- repair-wave1 FIX 3/4/5: MetricObservation and MetricSummary discipline --- #


def _observed(attempt_id, value, run_id="run-1", digest="a" * 64):
    return MetricObservation("latency", "ms", value, "clock", digest, run_id, attempt_id, None)


def _unavailable(attempt_id, reason="probe did not return"):
    return MetricObservation(
        "latency", "ms", None, "clock", "c" * 64, "run-1", attempt_id, None,
        availability=Availability.NOT_OBSERVED, reason=reason,
    )


@pytest.mark.parametrize(
    "value",
    ["not-a-number", True, False, [1.0, 2.0], (1.0,), {"value": 1.0},
     float("nan"), float("inf"), float("-inf")],
)
def test_observed_metric_value_must_be_a_finite_real_number(value):
    """The published schema requires ``number|null``; bool/str/sequence/NaN do not qualify."""
    with pytest.raises((TypeError, ValueError)):
        _observed("attempt-1", value)


def test_observed_metric_value_positive_controls_including_a_true_zero():
    assert _observed("attempt-1", 0.0).value == 0.0
    assert _observed("attempt-1", 0).value == 0
    assert _observed("attempt-1", -12.5).value == -12.5


@pytest.mark.parametrize("reason", ["", "   ", "\t\n ", None, 0])
def test_not_observed_requires_a_non_blank_stripped_reason(reason):
    """A whitespace-only reason is not a reason; siblings already strip (RootCObservation)."""
    with pytest.raises((TypeError, ValueError)):
        _unavailable("attempt-1", reason)
    with pytest.raises((TypeError, ValueError)):
        RootCObservation("observation-1", "run-1", "attempt-1", "generation-1", "predicate", None,
                         Availability.NOT_OBSERVED, reason=reason)


def test_not_observed_positive_control_keeps_a_real_reason():
    row = _unavailable("attempt-1", "index unreadable")
    assert row.availability is Availability.NOT_OBSERVED and row.reason == "index unreadable"


def test_metric_summary_cross_checks_statistics_against_the_observed_subset_only():
    first, second = _observed("attempt-1", 5.0), _observed("attempt-2", 7.0, digest="b" * 64)
    third = _unavailable("attempt-3")
    mixed = (first, second, third)

    # positive controls: correct statistics over the observed subset, or none at all
    assert MetricSummary("latency", "ms", (first, second), 2, 5.0, 7.0, 6.0).n == 2
    assert MetricSummary("latency", "ms", mixed, 3, 5.0, 7.0, 6.0).n == 3
    assert MetricSummary("latency", "ms", mixed, 3, None, None, None).n == 3
    assert MetricSummary("latency", "ms", (first,), 1, None, None, None).n == 1

    # a single observed row is not a distribution, whatever n claims
    for rows, n, stats in (
        ((first, third), 2, (5.0, 5.0, 5.0)),
        ((first, third, _unavailable("attempt-4")), 3, (5.0, 5.0, 5.0)),
        ((first, _unavailable("attempt-2"), _unavailable("attempt-4")), 3, (5.0, 5.0, 5.0)),
    ):
        with pytest.raises(ValueError, match="two observed values"):
            MetricSummary("latency", "ms", rows, n, *stats)

    # arbitrary wrong statistics over the observed subset are refused
    for stats in ((1.0, 2.0, 3.0), (5.0, 7.0, 4.0), (5.0, 5.0, 5.0)):
        with pytest.raises(ValueError, match="match raw observations"):
            MetricSummary("latency", "ms", mixed, 3, *stats)


def test_preregistration_validator_matches_the_closed_schema_vocabulary():
    """FIX 6: the pinned schema shapes the hand-written validator must also refuse.

    The six falsify-wave1 under-validation shapes are closed here, plus the
    ``schema_version`` const closure (falsifier finding XX-01): the document
    declares ``{"const": "1.0"}`` and the validator now enforces exactly that
    const rather than accepting any non-empty string.  ``protocol_version`` is
    deliberately NOT pinned, because the document declares only
    ``type: string`` with ``minLength: 1``; inventing a const for it would make
    the validator stricter than the published contract.
    """
    from gate2.contracts import seal_preregistration

    base = _valid_preregistration_payload()
    assert seal_preregistration(dict(base)) is not None  # positive control

    def mutated(**overrides):
        payload = _valid_preregistration_payload()
        payload.update(overrides)
        return payload

    def with_metric(mutation):
        payload = _valid_preregistration_payload()
        mutation(payload["metrics"][0])
        return payload

    cases = (
        ("preregistration_id", mutated(preregistration_id="Prereg Baseline 1")),
        ("generation_id", mutated(generation_id="Generation 1")),
        ("parent_generation_id", mutated(parent_generation_id="Bad Parent")),
        ("expected_run_ids", mutated(expected_run_ids=["Run-1"])),
        ("expected_attempt_ids", mutated(expected_attempt_ids=["Attempt-1"])),
        ("metric_id", with_metric(lambda metric: metric.update({"metric_id": "QueryLatency"}))),
        ("exclusions", with_metric(lambda metric: metric.update({"exclusions": ["Attempt-1"]}))),
        ("dimension_bounds", mutated(dimension_bounds={"9rows": [1, 10]})),
        ("resource_bounds", mutated(resource_bounds={"max seconds": 30})),
        ("fixture_digests", mutated(fixture_digests={"": "b" * 64})),
        ("decision_id", mutated(artifact_policy_refs={
            "evidence_bundle": {"decision": "ALLOW", "decision_id": "Policy 1"}})),
    )
    for name, payload in cases:
        with pytest.raises((TypeError, ValueError)):
            seal_preregistration(payload)
        assert name  # keeps the loop self-documenting on failure

    # the schema_version const is closed with its own named fail-closed error
    assert PREREGISTRATION_SCHEMA_VERSION == "1.0"
    assert UnsupportedSchemaVersionError.code == "UNKNOWN_PROTOCOL_SCHEMA_VERSION"
    with pytest.raises(UnsupportedSchemaVersionError) as excinfo:
        seal_preregistration(mutated(schema_version="9.9"))
    assert excinfo.value.code == "UNKNOWN_PROTOCOL_SCHEMA_VERSION"

    # protocol_version stays free text: the document declares no const for it
    assert seal_preregistration(mutated(protocol_version="2.0")) is not None
    schema_path = (
        Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "preregistration.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"] == {"const": PREREGISTRATION_SCHEMA_VERSION}
    assert "const" not in schema["properties"]["protocol_version"]
    assert schema["properties"]["protocol_version"] == {"type": "string", "minLength": 1}
