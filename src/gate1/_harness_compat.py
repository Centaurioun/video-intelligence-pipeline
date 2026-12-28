"""Internal three-arm synthetic compatibility validation and pair evaluation helpers.

SYNTHETIC PROTOCOL COMPATIBILITY ONLY. Used exclusively by ``gate1.harness`` to
keep compatibility validation and pairwise orchestration modular and cohesive.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from gate1.artifacts import comparison_contract_from_payload
from gate1.contracts.types import Judgment, RankedCandidate
from gate1.contracts.validator import ContractError

CHARTER_ARMS = ("VIP_V1_BASE", "VIP_V2_BASE", "VIP_V2_SO400M")
CHARTER_PAIRS = (
    (CHARTER_ARMS[0], CHARTER_ARMS[1]),
    (CHARTER_ARMS[0], CHARTER_ARMS[2]),
    (CHARTER_ARMS[1], CHARTER_ARMS[2]),
)
JUDGMENT_EVIDENCE_CLASS = "NOT_APPLICABLE_SYNTHETIC"

_ARM_DERIVATION_FIELDS = {"arm_id", "derived_from_arm_id", "synthetic_projection"}
_B07_EXPECTED_REASONS = {
    "recall_at_5": "POOLED_GROUND_TRUTH",
    "ndcg_at_10": "METRIC_NOT_IMPLEMENTED",
}
_CODE_SHA_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class CompatibilityError(ValueError):
    """Raised when a three-arm synthetic comparison is not pair-compatible."""


@dataclass(frozen=True)
class CompatEnvelopeInputs:
    """Top-level three-arm compatibility envelope inputs."""

    contract: Any
    fixture_id: Any
    code_sha: Any
    protocol_validity: Any
    arm_derivations: Any


@dataclass(frozen=True)
class CompatCollections:
    """Sequence collections validated before charter indexing and pair evaluation."""

    descriptors: Any
    policies: Any
    failures: Any
    judgments: Any
    query_ids: Any


@dataclass(frozen=True)
class PairEvaluationContext:
    """Shared context and callables for evaluating each charter pair."""

    template: Mapping[str, Any]
    base_comparison_id: str
    eligibility: Mapping[str, Any]
    descriptor_by_arm: Mapping[str, Mapping[str, Any]]
    policies: Sequence[Mapping[str, Any]]
    run_manifest: Mapping[str, Any]
    manifest_inputs: Sequence[Mapping[str, Any]]
    rankings_by_arm: Mapping[str, Sequence[RankedCandidate]]
    judgments: Sequence[Any]
    failures: Sequence[Mapping[str, Any]]
    frozen_queries: tuple[str, ...]
    protocol_validity: str
    synthetic_fault: str
    validate_fn: Callable[..., Any]
    evaluate_fn: Callable[..., Any]


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise CompatibilityError(f"{name} must be a sequence")
    return value


def _require_mappings(rows: Sequence[Any], message: str) -> None:
    if any(not isinstance(row, Mapping) for row in rows):
        raise CompatibilityError(message)


def _validate_arm_derivation_row(index: int, row: Any) -> dict[str, Any]:
    if not isinstance(row, Mapping) or set(row) != _ARM_DERIVATION_FIELDS:
        raise CompatibilityError("arm derivation records must have exactly the frozen fields")
    if row.get("arm_id") != CHARTER_ARMS[index]:
        raise CompatibilityError("arm derivation order must match the frozen charter order")
    derived_from = row.get("derived_from_arm_id")
    if not isinstance(derived_from, str) or not derived_from:
        raise CompatibilityError("arm derived_from_arm_id must be a non-empty string")
    projection = row.get("synthetic_projection")
    if not isinstance(projection, bool):
        raise CompatibilityError("synthetic_projection must be a boolean")
    if projection is not (index == len(CHARTER_ARMS) - 1):
        raise CompatibilityError(
            "only the third charter arm is a synthetic projection of its source arm"
        )
    return {
        "arm_id": row["arm_id"],
        "derived_from_arm_id": derived_from,
        "synthetic_projection": projection,
    }


def validated_arm_derivations(arm_derivations: Any) -> list[dict[str, Any]]:
    """Validate the per-arm synthetic-derivation record (S-06)."""
    rows = _sequence(arm_derivations, "arm_derivations")
    if len(rows) != len(CHARTER_ARMS):
        raise CompatibilityError("arm_derivations must cover exactly the three charter arms")
    return [_validate_arm_derivation_row(index, row) for index, row in enumerate(rows)]


def _validate_metric_state_row(state: Any, seen: set[str]) -> dict[str, Any]:
    if not isinstance(state, Mapping) or set(state) != {"metric_id", "status", "reason"}:
        raise CompatibilityError("B07 metric states must preserve explicit NOT_COMPUTABLE markers")
    metric_id = state.get("metric_id")
    if metric_id not in _B07_EXPECTED_REASONS or metric_id in seen:
        raise CompatibilityError("B07 metric_id must be a unique implemented-gap metric id")
    if state.get("status") != "NOT_COMPUTABLE":
        raise CompatibilityError("B07 metric states must be NOT_COMPUTABLE")
    if state.get("reason") != _B07_EXPECTED_REASONS[metric_id]:
        raise CompatibilityError(f"B07 reason for {metric_id} must name the real gap")
    seen.add(metric_id)
    return {
        "metric_id": metric_id,
        "status": "NOT_COMPUTABLE",
        "reason": _B07_EXPECTED_REASONS[metric_id],
    }


def validated_metric_states(contract: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Require the explicit, metric-id-keyed B07 NOT_COMPUTABLE markers."""
    metric_states = contract.get("b07_metric_states")
    if not isinstance(metric_states, Sequence) or isinstance(metric_states, (str, bytes)):
        raise CompatibilityError("b07_metric_states must be a required sequence")
    if len(metric_states) != len(_B07_EXPECTED_REASONS):
        raise CompatibilityError("b07_metric_states must cover every B07 metric exactly once")
    seen: set[str] = set()
    return [_validate_metric_state_row(state, seen) for state in metric_states]


def _report_payload(report: Any) -> dict[str, Any]:
    """Split v1 validity (protocol truth) from benchmark outcome (S-13)."""
    if report.validity == "VALID":
        if report.benchmark_status not in {"PASS", "FAIL"}:
            raise CompatibilityError("a valid v1 comparison must yield a PASS/FAIL outcome")
        outcome = report.benchmark_status
    elif report.validity == "INVALID_PROTOCOL":
        if report.benchmark_status != "INVALID_PROTOCOL":
            raise CompatibilityError("an invalid protocol must not carry a benchmark outcome")
        outcome = "NOT_EVALUATED"
    else:
        raise CompatibilityError(f"unknown v1 validity state: {report.validity}")
    return {
        "comparison_id": report.comparison_id,
        "validity": report.validity,
        "benchmark_status": report.benchmark_status,
        "outcome": outcome,
        "primary_metric_id": report.primary_metric_id,
        "primary_value": report.primary_value,
        "arm_values": dict(report.arm_values),
        "coverage": dict(report.coverage),
        "failure_class": report.failure_class,
        "conclusion": report.conclusion,
    }


def _validate_compat_contract_header(contract: Any) -> None:
    if not isinstance(contract, Mapping):
        raise CompatibilityError("contract must be an object")
    if contract.get("schema_version") != 2:
        raise CompatibilityError("compatibility schema_version must be 2")
    if contract.get("execution_mode") != "SYNTHETIC":
        raise CompatibilityError("three-arm compatibility is synthetic-only")
    declared_arms = contract.get("arm_ids")
    if (
        not isinstance(declared_arms, Sequence)
        or isinstance(declared_arms, (str, bytes))
        or tuple(declared_arms) != CHARTER_ARMS
    ):
        raise CompatibilityError("arm_ids must match the frozen B00 charter order")


def validate_compat_envelope(envelope: CompatEnvelopeInputs) -> list[dict[str, Any]]:
    """Validate compatibility contract header, identity fields, and arm derivations."""
    _validate_compat_contract_header(envelope.contract)
    if not isinstance(envelope.fixture_id, str) or not envelope.fixture_id:
        raise CompatibilityError("fixture_id must be a non-empty generated case id")
    if not isinstance(envelope.code_sha, str) or not _CODE_SHA_PATTERN.match(envelope.code_sha):
        raise CompatibilityError("code_sha must be a deterministic lowercase sha256 digest")
    if envelope.protocol_validity not in {"VALID", "INVALID_PROTOCOL"}:
        raise CompatibilityError("protocol_validity must be VALID or INVALID_PROTOCOL")
    return validated_arm_derivations(envelope.arm_derivations)


def validate_compat_collections(
    collections: CompatCollections,
) -> tuple[
    Sequence[Mapping[str, Any]],
    Sequence[Mapping[str, Any]],
    Sequence[Mapping[str, Any]],
    Sequence[Judgment],
    Sequence[str],
]:
    """Validate top-level sequence types, element mappings, and synthetic judgments."""
    descriptors = _sequence(collections.descriptors, "descriptors")
    policies = _sequence(collections.policies, "policies")
    failures = _sequence(collections.failures, "failures")
    judgments = _sequence(collections.judgments, "judgments")
    query_ids = _sequence(collections.query_ids, "query_ids")
    if len(descriptors) != len(CHARTER_ARMS):
        raise CompatibilityError("exactly three arm descriptors are required")
    _require_mappings(descriptors, "arm descriptors must be objects")
    _require_mappings(policies, "policy declarations must be objects")
    _require_mappings(failures, "failure declarations must be objects")
    if any(not isinstance(judgment, Judgment) for judgment in judgments):
        raise CompatibilityError("judgments must use existing Gate-1 Judgment records")
    if any(
        not judgment.synthetic or judgment.evidence_class != JUDGMENT_EVIDENCE_CLASS
        for judgment in judgments
    ):
        raise CompatibilityError(
            "synthetic judgments must declare synthetic NOT_APPLICABLE_SYNTHETIC evidence"
        )
    return descriptors, policies, failures, judgments, query_ids


def index_charter_descriptors(
    descriptors: Sequence[Mapping[str, Any]],
) -> dict[str, Mapping[str, Any]]:
    """Index descriptors by charter arm ID and enforce distinct semantic spaces."""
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
    return descriptor_by_arm


def _validate_arm_ranking_rows(
    arm: str,
    raw_rows: Any,
    expected_space_id: Any,
    expected_queries: set[str],
) -> None:
    rows = _sequence(raw_rows, f"rankings_by_arm[{arm}]")
    observed: set[str] = set()
    for row in rows:
        if not isinstance(row, RankedCandidate):
            raise CompatibilityError("rankings must use existing RankedCandidate records")
        if row.arm_id != arm or row.space_id != expected_space_id:
            raise CompatibilityError(f"ranking row identity/space mismatch for {arm}")
        if not isinstance(row.query_id, str) or not row.query_id:
            raise CompatibilityError("ranking query_id values must be non-empty strings")
        observed.add(row.query_id)
    if observed != expected_queries:
        raise CompatibilityError(f"ranked query coverage does not match frozen queries for {arm}")


def validate_compat_rankings(
    rankings_by_arm: Any,
    query_ids: Sequence[Any],
    descriptor_by_arm: Mapping[str, Mapping[str, Any]],
) -> tuple[str, ...]:
    """Validate charter arm ranking coverage and frozen query IDs."""
    if not isinstance(rankings_by_arm, Mapping) or set(rankings_by_arm) != set(CHARTER_ARMS):
        raise CompatibilityError("rankings must be present for exactly the three charter arms")
    frozen_queries = tuple(query_ids)
    if not frozen_queries or any(not isinstance(q, str) or not q for q in frozen_queries):
        raise CompatibilityError("query_ids must contain non-empty frozen query IDs")
    if len(set(frozen_queries)) != len(frozen_queries):
        raise CompatibilityError("query_ids must be unique")
    expected_queries = set(frozen_queries)
    for arm in CHARTER_ARMS:
        _validate_arm_ranking_rows(
            arm,
            rankings_by_arm[arm],
            descriptor_by_arm[arm].get("space_id"),
            expected_queries,
        )
    return frozen_queries


def validate_compat_template_and_manifest(
    contract: Mapping[str, Any],
    run_manifest: Any,
) -> tuple[Mapping[str, Any], str, Mapping[str, Any], Sequence[Mapping[str, Any]]]:
    """Validate pair contract template and run manifest declarations."""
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
    _require_mappings(manifest_inputs, "candidate production declarations must be objects")
    return template, base_comparison_id, eligibility, manifest_inputs


def evaluate_charter_pair(
    pair_index: int,
    pair: tuple[str, str],
    ctx: PairEvaluationContext,
) -> dict[str, Any]:
    """Project one charter pair and run v1 validation and evaluation."""
    pair_contract = deepcopy(dict(ctx.template))
    pair_contract.pop("b07_metric_states", None)
    pair_contract["comparison_id"] = f"{ctx.base_comparison_id}:pair-{pair_index + 1}"
    pair_contract["arm_ids"] = list(pair)
    pair_contract["policy_eligibility"] = {
        arm: ctx.eligibility[arm] for arm in pair if arm in ctx.eligibility
    }
    if set(pair_contract["policy_eligibility"]) != set(pair):
        raise CompatibilityError(f"pair policy eligibility is missing an arm for {pair}")
    pair_descriptors = [ctx.descriptor_by_arm[arm] for arm in pair]
    pair_policies = [
        policy
        for policy in ctx.policies
        if policy.get("policy_decision_id") in pair_contract["policy_eligibility"].values()
    ]
    pair_manifest = deepcopy(dict(ctx.run_manifest))
    pair_manifest["comparison_id"] = pair_contract["comparison_id"]
    pair_manifest["candidate_production_inputs"] = [
        item
        for item in ctx.manifest_inputs
        if item.get("kind") != "representation" or item.get("arm_id") in pair
    ]
    try:
        ctx.validate_fn(pair_contract, pair_descriptors, pair_policies, pair_manifest)
        pair_model = comparison_contract_from_payload(pair_contract)
        pair_report = ctx.evaluate_fn(
            pair_model,
            {arm: ctx.rankings_by_arm[arm] for arm in pair},
            ctx.judgments,
            ctx.failures,
            query_ids=ctx.frozen_queries,
            protocol_validity=ctx.protocol_validity,
            synthetic_fault=ctx.synthetic_fault,
        )
    except (ContractError, ValueError, KeyError, TypeError) as exc:
        raise CompatibilityError(
            f"pair {pair} failed current v1 validation/evaluation: {exc}"
        ) from exc
    return {"arm_ids": list(pair), **_report_payload(pair_report)}
