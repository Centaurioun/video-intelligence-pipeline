from collections.abc import Mapping as MappingABC
from dataclasses import FrozenInstanceError
from dataclasses import fields

import pytest

from gate2.contracts import (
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
        "schema_version": "1", "protocol_version": "1", "preregistration_id": "pre-1", "generation_id": "gen-1",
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
