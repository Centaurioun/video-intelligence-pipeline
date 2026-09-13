"""Gate-1 fail-closed comparison/preregistration validator contracts.

RED-first: every boundary named by Task 2 is asserted before implementation.
"""
from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from gate1.contracts.types import (
    EXPECTED_CANONICAL_CONTRACT_BLOB,
    GATE0_CONTINUATION_BASE_SHA,
    SPEC_SHA,
    CapabilityDescriptor,
    ComparisonContract,
    PolicyDecision,
)
from gate1.contracts.validator import ContractError, validate_comparison

WINDOW_DIGEST = "b" * 64
CONFIG_DIGEST = "c" * 64
VALID_GATE0_TERMINAL = "a" * 40


def _contract(**overrides: Any) -> ComparisonContract:
    base = ComparisonContract(
        comparison_id="cmp-synthetic-001",
        execution_mode="SYNTHETIC",
        question=(
            "Does synthetic embedding arm-b improve query-macro Hit@1 "
            "over synthetic embedding arm-a?"
        ),
        estimand="query_macro_hit_at_k_delta",
        changed_axis="space_id",
        pinned_controls={
            "operation": "embedding",
            "input_mode": "sampled_frames",
            "window_profile_digest": WINDOW_DIGEST,
            "metric": "cosine",
            "normalization": "l2",
            "provider_family": "synthetic",
        },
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
        dependency_refs={
            "gate0_terminal_sha": None,
            "gate0_dependency_state": "EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE",
            "spec_sha": SPEC_SHA,
        },
        policy_eligibility={"arm-a": "pol-syn-allow", "arm-b": "pol-syn-allow"},
        tie_rule="(-score, candidate_id_utf8)",
        retry_policy="NO_RETRY_SYNTHETIC",
        resource_budget={"max_attempts": 1, "wall_time_ms": None},
        owner_approval_ref="OWNER_EXECUTION_APPROVAL_GATE1_SYNTHETIC_M2M3",
    )
    return dataclasses.replace(base, **overrides)


def _descriptor(arm_id: str, **overrides: Any) -> CapabilityDescriptor:
    base = CapabilityDescriptor(
        record_id=f"desc-{arm_id}",
        arm_id=arm_id,
        capability_revision="synthetic-cap-v1",
        provider_family="synthetic",
        operation="embedding",
        input_mode="sampled_frames",
        requested_model="fake-embedding-v1",
        resolved_backend="NOT_OBSERVED",
        runtime_revision="NOT_OBSERVED",
        config_digest=CONFIG_DIGEST,
        space_id=f"space-synthetic-{arm_id}",
        policy_decision_id="pol-syn-allow",
        window_profile_digest=WINDOW_DIGEST,
        metric="cosine",
        normalization="l2",
    )
    return dataclasses.replace(base, **overrides)


def _policies(*, decision: str = "ALLOW") -> tuple[PolicyDecision, ...]:
    return (
        PolicyDecision(
            record_id="pol-1",
            policy_decision_id="pol-syn-allow",
            decision=decision,
            processing_boundary="SYNTHETIC_TEST_ONLY",
        ),
    )


def _manifest(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "schema_version": "gate1.run.v1",
        "run_id": "syn-0000000000000000",
        "comparison_id": "cmp-synthetic-001",
        "execution_mode": "SYNTHETIC",
        "spec_sha": SPEC_SHA,
        "execution_authority_sha": "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4",
        "canonical_contract_blob": EXPECTED_CANONICAL_CONTRACT_BLOB,
        "source_partitions": {
            "development": ["syn-src-dev"],
            "evaluation": ["syn-src-eval"],
        },
        "ranking_input_artifacts": [
            "capability_descriptors.jsonl",
            "comparison_contract.json",
            "embedding_results.jsonl",
        ],
        "contract_digest": "d" * 64,
        "descriptor_digest": "e" * 64,
        "policy_digest": "f" * 64,
        "frozen_protocol_digest": "1" * 64,
        "synthetic_fault": "NONE",
        "status": "PLANNED",
    }
    base.update(overrides)
    return base


def _validate(
    contract: ComparisonContract | None = None,
    descriptors: tuple[CapabilityDescriptor, ...] | None = None,
    policies: tuple[PolicyDecision, ...] | None = None,
    manifest: dict[str, Any] | None = None,
) -> None:
    validate_comparison(
        contract if contract is not None else _contract(),
        descriptors if descriptors is not None else (_descriptor("arm-a"), _descriptor("arm-b")),
        policies if policies is not None else _policies(),
        manifest if manifest is not None else _manifest(),
    )


def test_valid_synthetic_comparison_is_accepted():
    _validate()


def test_synthetic_null_gate0_terminal_sha_is_valid():
    _validate(contract=_contract(execution_mode="SYNTHETIC"))


def test_real_null_gate0_terminal_sha_is_invalid():
    contract = _contract(
        execution_mode="REAL",
        dependency_refs={
            "gate0_terminal_sha": None,
            "gate0_dependency_state": "EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE",
            "spec_sha": SPEC_SHA,
        },
    )
    with pytest.raises(ContractError):
        _validate(contract=contract, manifest=_manifest(execution_mode="REAL"))


def test_real_gate0_continuation_base_sha_is_invalid():
    contract = _contract(
        execution_mode="REAL",
        dependency_refs={
            "gate0_terminal_sha": GATE0_CONTINUATION_BASE_SHA,
            "gate0_dependency_state": "EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE",
            "spec_sha": SPEC_SHA,
        },
    )
    with pytest.raises(ContractError):
        _validate(contract=contract, manifest=_manifest(execution_mode="REAL"))


def test_real_mode_with_non_continuation_gate0_sha_is_accepted():
    contract = _contract(
        execution_mode="REAL",
        dependency_refs={
            "gate0_terminal_sha": VALID_GATE0_TERMINAL,
            "gate0_dependency_state": "BOUND",
            "spec_sha": SPEC_SHA,
        },
    )
    _validate(contract=contract, manifest=_manifest(execution_mode="REAL"))


def test_canonical_contract_blob_mismatch_is_invalid():
    with pytest.raises(ContractError):
        _validate(manifest=_manifest(canonical_contract_blob="0" * 40))


def test_exactly_two_unique_arm_descriptors_are_required():
    with pytest.raises(ContractError):
        _validate(descriptors=(_descriptor("arm-a"),))
    with pytest.raises(ContractError):
        _validate(descriptors=(_descriptor("arm-a"), _descriptor("arm-a")))
    with pytest.raises(ContractError):
        _validate(descriptors=(_descriptor("arm-a"), _descriptor("arm-b"), _descriptor("arm-c")))


def test_declared_changed_axis_must_actually_differ():
    identical = (_descriptor("arm-a"), _descriptor("arm-b", space_id="space-synthetic-arm-a"))
    with pytest.raises(ContractError):
        _validate(descriptors=identical)


def test_every_other_pinned_control_must_still_match():
    drifted = (_descriptor("arm-a"), _descriptor("arm-b", window_profile_digest="9" * 64))
    with pytest.raises(ContractError):
        _validate(descriptors=drifted)
    drifted_metric = (_descriptor("arm-a"), _descriptor("arm-b", metric="dot"))
    with pytest.raises(ContractError):
        _validate(descriptors=drifted_metric)


def test_source_partition_overlap_is_invalid():
    manifest = _manifest(
        source_partitions={"development": ["syn-src-shared"], "evaluation": ["syn-src-shared"]}
    )
    with pytest.raises(ContractError):
        _validate(manifest=manifest)


def test_judgments_in_ranking_inputs_is_invalid():
    manifest = _manifest(
        ranking_input_artifacts=[
            "capability_descriptors.jsonl",
            "comparison_contract.json",
            "embedding_results.jsonl",
            "judgments.jsonl",
        ]
    )
    with pytest.raises(ContractError):
        _validate(manifest=manifest)


@pytest.mark.parametrize("decision", ["DENY", "EXPIRED", "REVOKED"])
def test_ineligible_policy_decision_invalidates_arm_eligibility(decision):
    with pytest.raises(ContractError):
        _validate(policies=_policies(decision=decision))


def test_missing_policy_for_declared_arm_id_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(policy_eligibility={"arm-a": "pol-syn-allow"}))


def test_unresolvable_policy_reference_is_invalid():
    policies = (
        PolicyDecision(
            record_id="pol-1",
            policy_decision_id="pol-other",
            decision="ALLOW",
            processing_boundary="SYNTHETIC_TEST_ONLY",
        ),
    )
    with pytest.raises(ContractError):
        _validate(policies=policies)


def test_synthetic_descriptor_claiming_concrete_backend_is_invalid():
    descriptors = (_descriptor("arm-a"), _descriptor("arm-b", resolved_backend="some-real-backend"))
    with pytest.raises(ContractError):
        _validate(descriptors=descriptors)


def test_real_mode_with_synthetic_fault_is_invalid():
    contract = _contract(
        execution_mode="REAL",
        dependency_refs={
            "gate0_terminal_sha": VALID_GATE0_TERMINAL,
            "gate0_dependency_state": "BOUND",
            "spec_sha": SPEC_SHA,
        },
    )
    manifest = _manifest(execution_mode="REAL", synthetic_fault="RESOURCE_OPERABILITY")
    with pytest.raises(ContractError):
        _validate(contract=contract, manifest=manifest)


def test_execution_mode_mismatch_between_contract_and_manifest_is_invalid():
    with pytest.raises(ContractError):
        _validate(manifest=_manifest(execution_mode="REAL"))


def test_comparison_id_mismatch_between_contract_and_manifest_is_invalid():
    with pytest.raises(ContractError):
        _validate(manifest=_manifest(comparison_id="cmp-other"))


def test_non_embedding_operation_is_rejected():
    with pytest.raises(ContractError):
        _validate(contract=_contract(operation="observation"))


def test_missing_required_contract_field_raises_not_silently_passes():
    broken = dataclasses.replace(_contract(), question="")
    with pytest.raises(ContractError):
        _validate(contract=broken)


# --- Fail-closed gaps found during M2 certification (RUL-06) --------------- #

def test_empty_pinned_controls_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(pinned_controls={}))


@pytest.mark.parametrize(
    "control",
    ["operation", "input_mode", "window_profile_digest", "metric", "normalization"],
)
def test_missing_required_pinned_control_is_invalid(control):
    controls = {
        "operation": "embedding",
        "input_mode": "sampled_frames",
        "window_profile_digest": WINDOW_DIGEST,
        "metric": "cosine",
        "normalization": "l2",
        "provider_family": "synthetic",
    }
    controls.pop(control)
    with pytest.raises(ContractError):
        _validate(contract=_contract(pinned_controls=controls))


def test_empty_primary_metric_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(primary_metric={}))


@pytest.mark.parametrize("key", ["metric_id", "k", "min_delta", "require_complete_coverage"])
def test_primary_metric_requires_each_frozen_key(key):
    metric = {
        "metric_id": "query_macro_hit_at_1",
        "k": 1,
        "min_delta": 0.5,
        "require_complete_coverage": True,
    }
    metric.pop(key)
    with pytest.raises(ContractError):
        _validate(contract=_contract(primary_metric=metric))


@pytest.mark.parametrize("value", [0, -1, "1", None])
def test_primary_metric_k_must_be_a_positive_integer(value):
    metric = {
        "metric_id": "query_macro_hit_at_1",
        "k": value,
        "min_delta": 0.5,
        "require_complete_coverage": True,
    }
    with pytest.raises(ContractError):
        _validate(contract=_contract(primary_metric=metric))


def test_empty_decision_rule_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(decision_rule={}))


def test_decision_rule_requires_a_comparison_key():
    with pytest.raises(ContractError):
        _validate(contract=_contract(decision_rule={"min_delta": 0.5}))


def test_empty_validity_rules_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(validity_rules={}))


def test_empty_resource_budget_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(resource_budget={}))


@pytest.mark.parametrize("axis", ["record_id", "arm_id"])
def test_identity_only_changed_axis_is_invalid(axis):
    with pytest.raises(ContractError):
        _validate(contract=_contract(changed_axis=axis))


def test_non_descriptor_changed_axis_is_invalid():
    with pytest.raises(ContractError):
        _validate(contract=_contract(changed_axis="not_a_descriptor_field"))


def test_dependency_refs_must_declare_the_gate0_dependency_state():
    with pytest.raises(ContractError):
        _validate(contract=_contract(dependency_refs={"spec_sha": SPEC_SHA}))


# --- Exactly-one-material-axis enforcement (RUL-07, certifier A defect 1) --- #

@pytest.mark.parametrize(
    "field,value",
    [
        ("capability_revision", "synthetic-cap-v2"),
        ("runtime_revision", "runtime-v2"),
        ("config_digest", "9" * 64),
        ("requested_model", "other-requested-model"),
    ],
)
def test_undeclared_secondary_material_axis_drift_is_invalid(field, value):
    drifted = (_descriptor("arm-a"), _descriptor("arm-b", **{field: value}))
    with pytest.raises(ContractError):
        _validate(descriptors=drifted)


def test_declaring_the_drifting_axis_as_changed_makes_it_a_valid_single_axis():
    shared_space = "space-synthetic-shared"
    pair = (
        _descriptor("arm-a", space_id=shared_space),
        _descriptor("arm-b", space_id=shared_space, capability_revision="synthetic-cap-v2"),
    )
    validate_comparison(
        _contract(changed_axis="capability_revision"),
        pair,
        _policies(),
        _manifest(),
    )


def test_declaring_one_axis_does_not_license_a_second_axis_to_drift():
    pair = (
        _descriptor("arm-a"),
        _descriptor("arm-b", capability_revision="synthetic-cap-v2"),
    )
    with pytest.raises(ContractError):
        _validate(contract=_contract(changed_axis="capability_revision"), descriptors=pair)


def test_arm_identity_fields_are_not_material_axes():
    """record_id/arm_id always differ and must not count as an axis change."""
    _validate()
