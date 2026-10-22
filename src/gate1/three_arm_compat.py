"""Thin, synthetic-only orchestration from three Gate-1 arms to v1 pairs.

The adapter delegates pair validation and evaluation to the accepted v1
contracts. It does not compare vectors across semantic spaces or select a
benchmark winner.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
from typing import Any

from gate1.artifacts import comparison_contract_from_payload
from gate1.contracts.types import Judgment, RankedCandidate
from gate1.contracts.validator import ContractError, validate_comparison
from gate1.evaluation import evaluate_comparison


CHARTER_ARMS = ("VIP_V1_BASE", "VIP_V2_BASE", "VIP_V2_SO400M")
CHARTER_PAIRS = ((CHARTER_ARMS[0], CHARTER_ARMS[1]),
                 (CHARTER_ARMS[0], CHARTER_ARMS[2]),
                 (CHARTER_ARMS[1], CHARTER_ARMS[2]))


class CompatibilityError(ValueError):
    """Raised when a three-arm synthetic comparison is not pair-compatible."""


def _sequence(value: Any, name: str) -> Sequence:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise CompatibilityError(f"{name} must be a sequence")
    return value


def _report_payload(report: Any) -> dict[str, Any]:
    return {
        "comparison_id": report.comparison_id,
        "validity": report.validity,
        "benchmark_status": report.benchmark_status,
        "primary_metric_id": report.primary_metric_id,
        "primary_value": report.primary_value,
        "arm_values": dict(report.arm_values),
        "coverage": dict(report.coverage),
        "failure_class": report.failure_class,
        "conclusion": report.conclusion,
    }


def build_three_arm_compat_report(
    contract: Mapping[str, Any],
    descriptors: Sequence[Mapping[str, Any]],
    policies: Sequence[Mapping[str, Any]],
    run_manifest: Mapping[str, Any],
    rankings_by_arm: Mapping[str, Sequence[RankedCandidate]],
    judgments: Sequence[Any],
    failures: Sequence[Mapping[str, Any]],
    *,
    query_ids: Sequence[str],
    synthetic_fault: str = "NONE",
) -> dict[str, Any]:
    """Validate the three-arm envelope and evaluate its three charter pairs.

    ``contract.pair_contract_template`` is an existing v1 two-arm contract.
    Its pair-specific IDs and policy map are projected per pair; validation
    and metric evaluation remain owned by the existing v1 implementations.
    """
    if not isinstance(contract, Mapping):
        raise CompatibilityError("contract must be an object")
    if contract.get("schema_version") != 2:
        raise CompatibilityError("compatibility schema_version must be 2")
    if contract.get("execution_mode") != "SYNTHETIC":
        raise CompatibilityError("three-arm compatibility is synthetic-only")
    declared_arms = contract.get("arm_ids")
    if (not isinstance(declared_arms, Sequence)
            or isinstance(declared_arms, (str, bytes))
            or tuple(declared_arms) != CHARTER_ARMS):
        raise CompatibilityError("arm_ids must match the frozen B00 charter order")

    descriptors = _sequence(descriptors, "descriptors")
    policies = _sequence(policies, "policies")
    failures = _sequence(failures, "failures")
    judgments = _sequence(judgments, "judgments")
    query_ids = _sequence(query_ids, "query_ids")
    if len(descriptors) != len(CHARTER_ARMS):
        raise CompatibilityError("exactly three arm descriptors are required")
    if any(not isinstance(row, Mapping) for row in descriptors):
        raise CompatibilityError("arm descriptors must be objects")
    if any(not isinstance(policy, Mapping) for policy in policies):
        raise CompatibilityError("policy declarations must be objects")
    if any(not isinstance(failure, Mapping) for failure in failures):
        raise CompatibilityError("failure declarations must be objects")
    if any(not isinstance(judgment, Judgment) for judgment in judgments):
        raise CompatibilityError("judgments must use existing Gate-1 Judgment records")
    descriptor_arm_ids = [row.get("arm_id") for row in descriptors]
    if any(not isinstance(arm_id, str) or not arm_id for arm_id in descriptor_arm_ids):
        raise CompatibilityError("descriptor arm_id values must be non-empty strings")
    descriptor_by_arm = {row["arm_id"]: row for row in descriptors}
    if len(descriptor_by_arm) != len(CHARTER_ARMS) or set(descriptor_by_arm) != set(CHARTER_ARMS):
        raise CompatibilityError("descriptors must uniquely match the three charter arms")
    spaces = [descriptor_by_arm[arm].get("space_id") for arm in CHARTER_ARMS]
    if any(not isinstance(space, str) or not space for space in spaces):
        raise CompatibilityError("each arm requires a non-empty semantic space")
    if len(set(spaces)) != len(CHARTER_ARMS):
        raise CompatibilityError("the three arms must use distinct semantic spaces")

    if not isinstance(rankings_by_arm, Mapping) or set(rankings_by_arm) != set(CHARTER_ARMS):
        raise CompatibilityError("rankings must be present for exactly the three charter arms")
    frozen_queries = tuple(query_ids)
    if not frozen_queries or any(not isinstance(q, str) or not q for q in frozen_queries):
        raise CompatibilityError("query_ids must contain non-empty frozen query IDs")
    if len(set(frozen_queries)) != len(frozen_queries):
        raise CompatibilityError("query_ids must be unique")

    observed_queries: dict[str, set[str]] = {}
    for arm in CHARTER_ARMS:
        rows = _sequence(rankings_by_arm[arm], f"rankings_by_arm[{arm}]")
        observed_queries[arm] = set()
        for row in rows:
            if not isinstance(row, RankedCandidate):
                raise CompatibilityError("rankings must use existing RankedCandidate records")
            if row.arm_id != arm or row.space_id != descriptor_by_arm[arm].get("space_id"):
                raise CompatibilityError(f"ranking row identity/space mismatch for {arm}")
            if not isinstance(row.query_id, str) or not row.query_id:
                raise CompatibilityError("ranking query_id values must be non-empty strings")
            observed_queries[arm].add(row.query_id)
        if observed_queries[arm] != set(frozen_queries):
            raise CompatibilityError(f"ranked query coverage does not match frozen queries for {arm}")

    template = contract.get("pair_contract_template")
    if not isinstance(template, Mapping):
        raise CompatibilityError("pair_contract_template must be a v1 comparison contract")
    base_comparison_id = template.get("comparison_id")
    eligibility = template.get("policy_eligibility")
    if not isinstance(base_comparison_id, str) or not base_comparison_id:
        raise CompatibilityError("pair contract requires comparison_id")
    if not isinstance(eligibility, Mapping):
        raise CompatibilityError("pair contract requires arm policy eligibility")
    if not isinstance(run_manifest, Mapping):
        raise CompatibilityError("run_manifest must be an object")

    manifest_inputs = run_manifest.get("candidate_production_inputs")
    if not isinstance(manifest_inputs, Sequence) or isinstance(manifest_inputs, (str, bytes)):
        raise CompatibilityError("run manifest must declare typed candidate production inputs")
    if any(not isinstance(item, Mapping) for item in manifest_inputs):
        raise CompatibilityError("candidate production declarations must be objects")

    pair_reports: list[dict[str, Any]] = []
    for pair_index, pair in enumerate(CHARTER_PAIRS):
        pair_contract = deepcopy(dict(template))
        pair_contract["comparison_id"] = f"{base_comparison_id}:pair-{pair_index + 1}"
        pair_contract["arm_ids"] = list(pair)
        pair_contract["policy_eligibility"] = {arm: eligibility[arm] for arm in pair
                                                if arm in eligibility}
        if set(pair_contract["policy_eligibility"]) != set(pair):
            raise CompatibilityError(f"pair policy eligibility is missing an arm for {pair}")
        pair_descriptors = [descriptor_by_arm[arm] for arm in pair]
        pair_policies = [policy for policy in policies
                         if policy.get("policy_decision_id") in pair_contract["policy_eligibility"].values()]
        pair_manifest = deepcopy(dict(run_manifest))
        pair_manifest["comparison_id"] = pair_contract["comparison_id"]
        pair_manifest["candidate_production_inputs"] = [
            item for item in manifest_inputs
            if item.get("kind") != "representation" or item.get("arm_id") in pair
        ]
        try:
            validate_comparison(pair_contract, pair_descriptors, pair_policies, pair_manifest)
            pair_model = comparison_contract_from_payload(pair_contract)
            pair_report = evaluate_comparison(
                pair_model,
                {arm: rankings_by_arm[arm] for arm in pair},
                judgments,
                failures,
                query_ids=frozen_queries,
                synthetic_fault=synthetic_fault,
            )
        except (ContractError, ValueError, KeyError, TypeError) as exc:
            raise CompatibilityError(f"pair {pair} failed current v1 validation/evaluation: {exc}") from exc
        pair_reports.append({"arm_ids": list(pair), **_report_payload(pair_report)})

    metric_states = contract.get("b07_metric_states", [])
    if not isinstance(metric_states, Sequence) or isinstance(metric_states, (str, bytes)):
        raise CompatibilityError("b07_metric_states must be a sequence")
    for state in metric_states:
        if (not isinstance(state, Mapping)
                or set(state) != {"metric_id", "status", "reason"}
                or not isinstance(state.get("metric_id"), str) or not state["metric_id"]
                or state.get("status") != "NOT_COMPUTABLE"
                or not isinstance(state.get("reason"), str) or not state["reason"]):
            raise CompatibilityError("B07 metric states must preserve explicit NOT_COMPUTABLE markers")
    return {
        "schema_version": 2,
        "execution_mode": "SYNTHETIC",
        "compatibility_status": "COMPATIBLE",
        "pairwise_evaluations": pair_reports,
        "b07_metric_states": deepcopy(list(metric_states)),
        "winner_status": "NOT_EVALUATED",
        "limitations": ["SYNTHETIC_PROTOCOL_COMPATIBILITY_ONLY"],
    }


__all__ = ["CHARTER_ARMS", "CHARTER_PAIRS", "CompatibilityError", "build_three_arm_compat_report"]
