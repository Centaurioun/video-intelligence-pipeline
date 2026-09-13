"""Fail-closed Gate-1 comparison/preregistration validator.

Check order is fixed by the approved plan Section Task 2:

    shape -> authority/blob binding -> synthetic/real dependency
    -> arm cardinality -> operation + changed axis -> pinned controls
    -> source-disjointness -> label firewall -> policy eligibility
    -> synthetic evidence boundary

Every failure raises `ContractError`; no partial acceptance is possible.
"""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from gate1.contracts.types import (
    BENCHMARK_STATUSES,
    EXPECTED_CANONICAL_CONTRACT_BLOB,
    GATE0_CONTINUATION_BASE_SHA,
    GATE0_TERMINAL_PARKED_STATE,
    INITIAL_OPERATION,
    SPEC_SHA,
    SYNTHETIC_BACKEND,
    CapabilityDescriptor,
    ComparisonContract,
    PolicyDecision,
)

_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

EXECUTION_MODES = frozenset({"SYNTHETIC", "REAL"})
SYNTHETIC_FAULTS = frozenset({"NONE", "RESOURCE_OPERABILITY"})
ELIGIBLE_POLICY_DECISION = "ALLOW"
LABEL_ARTIFACT = "judgments.jsonl"

#: Material descriptor axes that a one-axis comparison must pin.
REQUIRED_PINNED_CONTROLS = frozenset(
    {
        "operation",
        "input_mode",
        "window_profile_digest",
        "metric",
        "normalization",
        "provider_family",
    }
)

#: Axes that always differ between arms and therefore cannot be a real treatment.
IDENTITY_ONLY_AXES = frozenset({"record_id", "arm_id"})

#: Descriptor fields that are arm identity rather than material comparison axes.
NON_MATERIAL_AXES = frozenset({"record_id", "arm_id"})

REQUIRED_METRIC_KEYS = ("metric_id", "k", "min_delta", "require_complete_coverage")


class ContractError(ValueError):
    """Raised when a Gate-1 comparison contract is not eligible."""


def _require(condition: Any, message: str) -> None:
    if not condition:
        raise ContractError(message)


def _require_non_empty_str(value: Any, name: str) -> None:
    _require(isinstance(value, str) and value != "", f"{name} must be a non-empty string")


def _require_hex64(value: Any, name: str) -> None:
    _require(isinstance(value, str) and bool(_HEX64.match(value)), f"{name} must be 64 lowercase hex")


def _validate_shape(
    contract: ComparisonContract,
    descriptors: Sequence[CapabilityDescriptor],
    policies: Sequence[PolicyDecision],
    run_manifest: Mapping[str, Any],
) -> None:
    _require(isinstance(contract, ComparisonContract), "contract must be a ComparisonContract")
    _require(isinstance(run_manifest, Mapping), "run_manifest must be a mapping")
    _require(isinstance(descriptors, Sequence), "descriptors must be a sequence")
    _require(isinstance(policies, Sequence), "policies must be a sequence")

    for name in ("comparison_id", "execution_mode", "question", "estimand",
                 "changed_axis", "operation", "tie_rule", "retry_policy",
                 "owner_approval_ref"):
        _require_non_empty_str(getattr(contract, name), f"contract.{name}")

    _require(contract.execution_mode in EXECUTION_MODES,
             f"contract.execution_mode must be one of {sorted(EXECUTION_MODES)}")
    _require(len(contract.arm_ids) == 2, "contract.arm_ids must declare exactly two arms")
    _require(len(set(contract.arm_ids)) == 2, "contract.arm_ids must be unique")

    for field in ("pinned_controls", "primary_metric", "decision_rule",
                  "validity_rules", "dependency_refs", "policy_eligibility",
                  "resource_budget"):
        _require(isinstance(getattr(contract, field), Mapping),
                 f"contract.{field} must be a mapping")

    # An undeclared or empty control set is a missing-control failure, not a
    # silently uncontrolled comparison.
    _require(len(contract.pinned_controls) > 0,
             "contract.pinned_controls must declare at least one control")
    for field in ("decision_rule", "validity_rules", "resource_budget"):
        _require(len(getattr(contract, field)) > 0, f"contract.{field} must not be empty")
    _require("comparison" in contract.decision_rule,
             "contract.decision_rule must declare a comparison rule")
    for required_ref in ("gate0_terminal_sha", "gate0_dependency_state"):
        _require(required_ref in contract.dependency_refs,
                 f"contract.dependency_refs must declare {required_ref}")

    metric = contract.primary_metric
    for required_key in REQUIRED_METRIC_KEYS:
        _require(required_key in metric, f"contract.primary_metric must declare {required_key}")
    _require_non_empty_str(metric["metric_id"], "contract.primary_metric.metric_id")
    k = metric["k"]
    _require(isinstance(k, int) and not isinstance(k, bool) and k >= 1,
             "contract.primary_metric.k must be a positive integer")
    min_delta = metric["min_delta"]
    _require(isinstance(min_delta, (int, float)) and not isinstance(min_delta, bool),
             "contract.primary_metric.min_delta must be numeric")
    _require(isinstance(metric["require_complete_coverage"], bool),
             "contract.primary_metric.require_complete_coverage must be boolean")

    for index, descriptor in enumerate(descriptors):
        _require(isinstance(descriptor, CapabilityDescriptor),
                 f"descriptors[{index}] must be a CapabilityDescriptor")
        for name in ("record_id", "arm_id", "capability_revision", "operation",
                     "input_mode", "requested_model", "resolved_backend",
                     "runtime_revision", "space_id", "policy_decision_id",
                     "metric", "normalization"):
            _require_non_empty_str(getattr(descriptor, name),
                                   f"descriptors[{index}].{name}")
        _require_hex64(descriptor.config_digest, f"descriptors[{index}].config_digest")
        _require_hex64(descriptor.window_profile_digest,
                       f"descriptors[{index}].window_profile_digest")

    for index, policy in enumerate(policies):
        _require(isinstance(policy, PolicyDecision), f"policies[{index}] must be a PolicyDecision")
        for name in ("record_id", "policy_decision_id", "decision", "processing_boundary"):
            _require_non_empty_str(getattr(policy, name), f"policies[{index}].{name}")

    for name in ("schema_version", "run_id", "comparison_id", "execution_mode",
                 "spec_sha", "execution_authority_sha", "canonical_contract_blob",
                 "synthetic_fault", "status"):
        _require_non_empty_str(run_manifest.get(name), f"run_manifest.{name}")
    for name in ("contract_digest", "descriptor_digest", "policy_digest",
                 "frozen_protocol_digest"):
        _require_hex64(run_manifest.get(name), f"run_manifest.{name}")
    for name in ("spec_sha", "execution_authority_sha", "canonical_contract_blob"):
        value = run_manifest.get(name)
        _require(isinstance(value, str) and bool(_SHA40.match(value)),
                 f"run_manifest.{name} must be a 40-hex commit/blob id")
    _require(run_manifest.get("status") in BENCHMARK_STATUSES,
             f"run_manifest.status must be one of {sorted(BENCHMARK_STATUSES)}")
    _require(run_manifest.get("synthetic_fault") in SYNTHETIC_FAULTS,
             f"run_manifest.synthetic_fault must be one of {sorted(SYNTHETIC_FAULTS)}")
    source_partitions = run_manifest.get("source_partitions")
    _require(isinstance(source_partitions, Mapping), "run_manifest.source_partitions must be a mapping")
    for partition in ("development", "evaluation"):
        _require(isinstance(source_partitions.get(partition), Sequence)
                 and not isinstance(source_partitions.get(partition), (str, bytes)),
                 f"source_partitions.{partition} must be a sequence")
    ranking_inputs = run_manifest.get("ranking_input_artifacts")
    _require(isinstance(ranking_inputs, Sequence) and not isinstance(ranking_inputs, (str, bytes)),
             "run_manifest.ranking_input_artifacts must be a sequence")
    _require(len(ranking_inputs) > 0, "run_manifest.ranking_input_artifacts must not be empty")


def _validate_authority_binding(run_manifest: Mapping[str, Any]) -> None:
    _require(run_manifest["canonical_contract_blob"] == EXPECTED_CANONICAL_CONTRACT_BLOB,
             "canonical contract blob binding mismatch")
    _require(run_manifest["spec_sha"] == SPEC_SHA, "run_manifest.spec_sha does not match the approved spec")


def _validate_execution_mode(
    contract: ComparisonContract, run_manifest: Mapping[str, Any]
) -> None:
    _require(contract.execution_mode == run_manifest["execution_mode"],
             "contract/run-manifest execution_mode mismatch")
    _require(contract.comparison_id == run_manifest["comparison_id"],
             "contract/run-manifest comparison_id mismatch")


def _validate_dependency_state(contract: ComparisonContract) -> None:
    refs = contract.dependency_refs
    _require(refs.get("spec_sha") == SPEC_SHA, "dependency_refs.spec_sha does not match the approved spec")
    gate0_sha = refs.get("gate0_terminal_sha")
    if contract.execution_mode == "SYNTHETIC":
        # Synthetic mode represents the parked real-execution dependency explicitly.
        _require(gate0_sha is None and refs.get("gate0_dependency_state") == GATE0_TERMINAL_PARKED_STATE,
                 "synthetic mode must declare the parked Gate-0 terminal dependency")
        return
    _require(isinstance(gate0_sha, str) and bool(_SHA40.match(gate0_sha)),
             "real mode requires an exact 40-hex Gate-0 terminal receipt SHA")
    _require(gate0_sha != GATE0_CONTINUATION_BASE_SHA,
             "the Gate-0 continuation base can never satisfy the real-execution prerequisite")


def _validate_arm_cardinality(
    contract: ComparisonContract, descriptors: Sequence[CapabilityDescriptor]
) -> None:
    _require(len(descriptors) == 2, "exactly two arm descriptors are required")
    arm_ids = [descriptor.arm_id for descriptor in descriptors]
    _require(len(set(arm_ids)) == 2, "arm descriptors must declare two unique arms")
    _require(set(arm_ids) == set(contract.arm_ids),
             "descriptor arm ids must match contract.arm_ids")


def _validate_operation_and_changed_axis(
    contract: ComparisonContract, descriptors: Sequence[CapabilityDescriptor]
) -> None:
    _require(contract.operation == INITIAL_OPERATION,
             f"initial operation class must be exactly {INITIAL_OPERATION!r}")
    for descriptor in descriptors:
        _require(descriptor.operation == contract.operation,
                 f"descriptor {descriptor.arm_id} operation differs from the contract")

    changed_axis = contract.changed_axis
    _require(changed_axis not in IDENTITY_ONLY_AXES,
             f"changed axis {changed_axis!r} is arm identity, not a treatment axis")
    _require(all(hasattr(descriptor, changed_axis) for descriptor in descriptors),
             f"changed axis {changed_axis!r} is not a descriptor field")
    values = {getattr(descriptor, changed_axis) for descriptor in descriptors}
    _require(len(values) == 2,
             f"declared changed axis {changed_axis!r} does not actually differ across arms")


def _validate_pinned_controls(
    contract: ComparisonContract, descriptors: Sequence[CapabilityDescriptor]
) -> None:
    changed_axis = contract.changed_axis
    # Every material axis must be explicitly pinned unless it is the single
    # declared treatment.
    missing_controls = REQUIRED_PINNED_CONTROLS - set(contract.pinned_controls) - {changed_axis}
    _require(not missing_controls,
             f"pinned_controls must declare the material controls {sorted(missing_controls)}")
    for control, pinned in contract.pinned_controls.items():
        if control == changed_axis:
            continue
        for descriptor in descriptors:
            _require(hasattr(descriptor, control),
                     f"pinned control {control!r} is not a descriptor field")
            _require(getattr(descriptor, control) == pinned,
                     f"pinned control {control!r} drifted for arm {descriptor.arm_id}")

    # Exactly-one-material-axis enforcement: no material descriptor field outside
    # the declared treatment may differ between arms, whether or not it was
    # declared in pinned_controls. Arm identity (record_id/arm_id) is exempt.
    material_axes = sorted(
        field
        for field in descriptors[0].__dataclass_fields__
        if field not in NON_MATERIAL_AXES
    )
    for axis in material_axes:
        if axis == changed_axis:
            continue
        observed = {getattr(descriptor, axis) for descriptor in descriptors}
        _require(len(observed) == 1,
                 f"undeclared material axis {axis!r} differs across arms; "
                 "a one-axis comparison may not drift on a second axis")


def _validate_source_disjointness(run_manifest: Mapping[str, Any]) -> None:
    partitions = run_manifest["source_partitions"]
    development = set(partitions["development"])
    evaluation = set(partitions["evaluation"])
    overlap = development & evaluation
    _require(not overlap,
             f"source partitions must be disjoint; overlap={sorted(overlap)}")


def _validate_label_firewall(run_manifest: Mapping[str, Any]) -> None:
    _require(LABEL_ARTIFACT not in set(run_manifest["ranking_input_artifacts"]),
             f"{LABEL_ARTIFACT} must never be a ranking input")


def _validate_policy_eligibility(
    contract: ComparisonContract,
    descriptors: Sequence[CapabilityDescriptor],
    policies: Sequence[PolicyDecision],
) -> None:
    by_id = {policy.policy_decision_id: policy for policy in policies}
    for arm_id in contract.arm_ids:
        _require(arm_id in contract.policy_eligibility,
                 f"arm {arm_id} has no declared policy eligibility")
        policy_id = contract.policy_eligibility[arm_id]
        _require(policy_id in by_id,
                 f"arm {arm_id} references unresolvable policy {policy_id!r}")
        decision = by_id[policy_id].decision
        _require(decision == ELIGIBLE_POLICY_DECISION,
                 f"arm {arm_id} policy {policy_id!r} is not eligible (decision={decision!r})")
    for descriptor in descriptors:
        _require(descriptor.policy_decision_id in by_id,
                 f"descriptor {descriptor.arm_id} references unresolvable policy "
                 f"{descriptor.policy_decision_id!r}")


def _validate_synthetic_evidence_boundary(
    contract: ComparisonContract,
    descriptors: Sequence[CapabilityDescriptor],
    run_manifest: Mapping[str, Any],
) -> None:
    if contract.execution_mode == "SYNTHETIC":
        for descriptor in descriptors:
            _require(descriptor.resolved_backend == SYNTHETIC_BACKEND,
                     f"synthetic descriptor {descriptor.arm_id} must not claim an observed backend")
        return
    _require(run_manifest["synthetic_fault"] == "NONE",
             "real mode rejects any synthetic fault injection")


def validate_comparison(
    contract: ComparisonContract,
    descriptors: Sequence[CapabilityDescriptor],
    policies: Sequence[PolicyDecision],
    run_manifest: Mapping[str, Any],
) -> None:
    """Validate one Gate-1 comparison contract, failing closed at the first defect."""
    _validate_shape(contract, descriptors, policies, run_manifest)
    _validate_authority_binding(run_manifest)
    _validate_execution_mode(contract, run_manifest)
    _validate_dependency_state(contract)
    _validate_arm_cardinality(contract, descriptors)
    _validate_operation_and_changed_axis(contract, descriptors)
    _validate_pinned_controls(contract, descriptors)
    _validate_source_disjointness(run_manifest)
    _validate_label_firewall(run_manifest)
    _validate_policy_eligibility(contract, descriptors, policies)
    _validate_synthetic_evidence_boundary(contract, descriptors, run_manifest)
