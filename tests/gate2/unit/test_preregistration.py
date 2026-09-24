from dataclasses import replace
import json

import pytest

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate2.contracts import SealedPreregistration
from gate2.preregistration import (
    PreconditionUnmetError,
    amend_preregistration,
    artifact_policy_allowed,
    ROOT_C_BASELINE_SHA,
    seal_preregistration,
    validate_candidate_pair,
    verify_preregistration,
)
from gate2.contracts import DecisionResult, Disposition, ProtocolValidity


@pytest.fixture(autouse=True)
def _stable_execution_identity(monkeypatch):
    monkeypatch.setattr(
        "gate2.preregistration.resolve_execution_identity",
        lambda: ("a" * 40, "1" * 64),
    )


def valid_payload():
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-baseline-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "1" * 64,
        "root_c_commit": ROOT_C_BASELINE_SHA,
        "workload_generator": "synthetic",
        "workload_version": "1",
        "seed": 7,
        "scenario": "bounded-search-baseline",
        "fixture_digests": {"fixture-1": "2" * 64},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": ["attempt-1", "attempt-2", "attempt-3"],
        "fresh_process_requirements": {"attempt-1": True, "attempt-2": True, "attempt-3": True},
        "fault_point": "none",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [{
            "metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
            "aggregation": "raw", "required": True, "denominator": "all-attempts", "exclusions": [],
        }],
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 100},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": {"python": "3.12.13"},
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": {
            name: {"decision": "ALLOW", "decision_id": f"policy-{name}"}
            for name in ("preregistration", "workload", "attempts", "observations", "fault_recovery", "decision", "bundle")
        },
        "scope": "synthetic_local",
        "allowed_exclusions": [],
    }


def seal_valid(payload=None):
    sealed = seal_preregistration(payload or valid_payload())
    assert isinstance(sealed, SealedPreregistration)
    return sealed


def test_valid_preregistration_seals_and_round_trips():
    sealed = seal_valid()
    assert isinstance(sealed, SealedPreregistration)
    assert verify_preregistration(sealed).validity.value == "VALID"
    assert sealed.digest == digest_bytes(canonical_bytes(sealed.payload))


def test_each_required_identity_workload_fault_metric_runtime_policy_field_group_is_required():
    payload = valid_payload()
    for field in tuple(payload):
        missing = dict(payload)
        del missing[field]
        with pytest.raises((TypeError, ValueError)):
            seal_preregistration(missing)


def test_unknown_fields_duplicate_ids_rootf_rootc_or_runtime_identity_drift_are_rejected():
    payload = valid_payload()
    payload["unapproved"] = True
    with pytest.raises(ValueError, match="unknown"):
        seal_preregistration(payload)

    payload = valid_payload()
    payload["expected_attempt_ids"] = ["attempt-1", "attempt-1"]
    with pytest.raises(ValueError, match="unique"):
        seal_preregistration(payload)

    payload = valid_payload()
    payload["root_c_commit"] = payload["execution_commit"]
    with pytest.raises(ValueError, match="distinct"):
        seal_preregistration(payload)

    sealed = seal_valid()
    changed = json.loads(canonical_bytes(sealed.payload))
    changed["runtime_identity"]["python"] = "3.13"
    with pytest.raises(ValueError, match="runtime_identity drift"):
        seal_preregistration(changed)


def test_frozen_preregistration_mutation_and_digest_mismatch_are_rejected():
    sealed = seal_valid()
    original = canonical_bytes(sealed.payload)
    assert verify_preregistration(sealed).validity.value == "VALID"
    assert canonical_bytes(sealed.payload) == original
    with pytest.raises(ValueError, match="digest"):
        replace(sealed, digest="0" * 64)
    with pytest.raises(TypeError):
        sealed.payload["threshold"]["value"] = 0


def test_posthoc_threshold_wrong_fault_point_and_fixture_digest_change_invalidate_attempt():
    sealed = seal_valid()
    for key, value in (
        ("threshold", {"metric_id": "query_latency", "operator": "lte", "value": 0}),
        ("fault_point", "different-point"),
        ("fixture_digests", {"fixture-1": "3" * 64}),
    ):
        mutated = json.loads(canonical_bytes(sealed.payload))
        mutated[key] = value
        with pytest.raises(ValueError, match="digest"):
            replace(sealed, payload=mutated)


def test_baseline_preregistration_rejects_preselected_intervention():
    payload = valid_payload()
    payload["intervention"] = {"candidate_id": "candidate-1"}
    with pytest.raises(ValueError, match="unknown"):
        seal_preregistration(payload)


def test_missing_artifact_allow_is_precondition_unmet_and_publishes_nothing():
    payload = valid_payload()
    del payload["artifact_policy_refs"]["bundle"]
    assert not artifact_policy_allowed(payload)
    with pytest.raises(PreconditionUnmetError) as error:
        seal_preregistration(payload)
    assert error.value.disposition is Disposition.PRECONDITION_UNMET
    # The frozen record contract can only represent effective ALLOW decisions.
    # No bundle writer is called by this module.


def test_amendment_links_new_generation_without_rewriting_parent_bytes():
    parent = seal_valid()
    parent_bytes = canonical_bytes(parent.payload)
    amendment = json.loads(canonical_bytes(parent.payload))
    amendment.update({
        "preregistration_id": "prereg-amendment-2",
        "generation_id": "generation-2",
        "parent_generation_id": "generation-1",
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 90},
    })
    child = amend_preregistration(parent, amendment)
    assert child.payload["parent_generation_id"] == parent.payload["generation_id"]
    assert child.payload["generation_id"] != parent.payload["generation_id"]
    assert canonical_bytes(parent.payload) == parent_bytes


def test_candidate_preregistration_requires_exact_paired_baseline_identity():
    baseline = seal_valid()
    candidate = json.loads(canonical_bytes(baseline.payload))
    candidate.update({
        "preregistration_id": "prereg-candidate-2",
        "generation_id": "generation-candidate-2",
        "parent_generation_id": baseline.payload["generation_id"],
    })
    sealed_candidate = amend_preregistration(baseline, candidate)
    decision = DecisionResult(
        ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
        "mechanism-a", ("eligible after three attempts",),
        ("attempt-1", "attempt-2", "attempt-3"), "gate2-decision-v1",
    )
    validate_candidate_pair(sealed_candidate, baseline, decision)

    mismatched = json.loads(canonical_bytes(sealed_candidate.payload))
    mismatched["dimension_bounds"]["rows"]["maximum"] = 9
    changed_candidate = seal_preregistration(mismatched)
    with pytest.raises(ValueError, match="dimension_bounds"):
        validate_candidate_pair(changed_candidate, baseline, decision)
