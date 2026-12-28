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
_METRIC_STATE_FIELDS = {"metric_id", "status", "reason"}
_B07_EXPECTED_REASONS = {
    "recall_at_5": "POOLED_GROUND_TRUTH",
    "ndcg_at_10": "METRIC_NOT_IMPLEMENTED",
}
_CODE_SHA_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_VALID_OUTCOME_BY_VALIDITY: dict[str, tuple[set[str], str | None, str]] = {
    "VALID": (
        {"PASS", "FAIL"},
        None,
        "a valid v1 comparison must yield a PASS/FAIL outcome",
    ),
    "INVALID_PROTOCOL": (
        {"INVALID_PROTOCOL"},
        "NOT_EVALUATED",
        "an invalid protocol must not carry a benchmark outcome",
    ),
}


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


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CompatibilityError(message)


def _is_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def _require_sequence(value: Any, message: str) -> Sequence[Any]:
    _require(_is_sequence(value), message)
    return value


def _require_mapping(value: Any, message: str) -> Mapping[str, Any]:
    _require(isinstance(value, Mapping), message)
    return value


def _require_mapping_fields(value: Any, fields: set[str], message: str) -> Mapping[str, Any]:
    mapping = _require_mapping(value, message)
    _require(set(mapping) == fields, message)
    return mapping


def _require_mappings(rows: Sequence[Any], message: str) -> None:
    _require(all(isinstance(row, Mapping) for row in rows), message)


def _require_non_empty_str(value: Any, message: str) -> str:
    _require(isinstance(value, str), message)
    _require(bool(value), message)
    return value


def _require_non_empty_strs(values: Sequence[Any], message: str) -> list[str]:
    return [_require_non_empty_str(value, message) for value in values]


def _validate_arm_derivation_row(index: int, row: Any) -> dict[str, Any]:
    mapping = _require_mapping_fields(
        row,
        _ARM_DERIVATION_FIELDS,
        "arm derivation records must have exactly the frozen fields",
    )
    _require(
        mapping.get("arm_id") == CHARTER_ARMS[index],
        "arm derivation order must match the frozen charter order",
    )
    derived_from = _require_non_empty_str(
        mapping.get("derived_from_arm_id"),
        "arm derived_from_arm_id must be a non-empty string",
    )
    projection = mapping.get("synthetic_projection")
    _require(isinstance(projection, bool), "synthetic_projection must be a boolean")
    _require(
        projection is (index == len(CHARTER_ARMS) - 1),
        "only the third charter arm is a synthetic projection of its source arm",
    )
    return {
        "arm_id": mapping["arm_id"],
        "derived_from_arm_id": derived_from,
        "synthetic_projection": projection,
    }


def validated_arm_derivations(arm_derivations: Any) -> list[dict[str, Any]]:
    """Validate the per-arm synthetic-derivation record (S-06)."""
    rows = _require_sequence(arm_derivations, "arm_derivations must be a sequence")
    _require(
        len(rows) == len(CHARTER_ARMS),
        "arm_derivations must cover exactly the three charter arms",
    )
    return [_validate_arm_derivation_row(index, row) for index, row in enumerate(rows)]


def _validate_metric_state_row(state: Any, seen: set[str]) -> dict[str, Any]:
    mapping = _require_mapping_fields(
        state,
        _METRIC_STATE_FIELDS,
        "B07 metric states must preserve explicit NOT_COMPUTABLE markers",
    )
    metric_id = mapping.get("metric_id")
    _require(
        metric_id in _B07_EXPECTED_REASONS,
        "B07 metric_id must be a unique implemented-gap metric id",
    )
    _require(
        metric_id not in seen,
        "B07 metric_id must be a unique implemented-gap metric id",
    )
    _require(
        mapping.get("status") == "NOT_COMPUTABLE",
        "B07 metric states must be NOT_COMPUTABLE",
    )
    _require(
        mapping.get("reason") == _B07_EXPECTED_REASONS[metric_id],
        f"B07 reason for {metric_id} must name the real gap",
    )
    seen.add(metric_id)
    return {
        "metric_id": metric_id,
        "status": "NOT_COMPUTABLE",
        "reason": _B07_EXPECTED_REASONS[metric_id],
    }


def validated_metric_states(contract: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Require the explicit, metric-id-keyed B07 NOT_COMPUTABLE markers."""
    metric_states = _require_sequence(
        contract.get("b07_metric_states"),
        "b07_metric_states must be a required sequence",
    )
    _require(
        len(metric_states) == len(_B07_EXPECTED_REASONS),
        "b07_metric_states must cover every B07 metric exactly once",
    )
    seen: set[str] = set()
    return [_validate_metric_state_row(state, seen) for state in metric_states]


def _report_payload(report: Any) -> dict[str, Any]:
    """Split v1 validity (protocol truth) from benchmark outcome (S-13)."""
    rule = _VALID_OUTCOME_BY_VALIDITY.get(report.validity)
    if rule is None:
        raise CompatibilityError(f"unknown v1 validity state: {report.validity}")
    allowed_statuses, fixed_outcome, error_message = rule
    _require(report.benchmark_status in allowed_statuses, error_message)
    return {
        "comparison_id": report.comparison_id,
        "validity": report.validity,
        "benchmark_status": report.benchmark_status,
        "outcome": report.benchmark_status if fixed_outcome is None else fixed_outcome,
        "primary_metric_id": report.primary_metric_id,
        "primary_value": report.primary_value,
        "arm_values": dict(report.arm_values),
        "coverage": dict(report.coverage),
        "failure_class": report.failure_class,
        "conclusion": report.conclusion,
    }


def _validate_compat_contract_header(contract: Any) -> None:
    mapping = _require_mapping(contract, "contract must be an object")
    _require(mapping.get("schema_version") == 2, "compatibility schema_version must be 2")
    _require(mapping.get("execution_mode") == "SYNTHETIC", "three-arm compatibility is synthetic-only")
    arm_ids = mapping.get("arm_ids")
    _require(_is_sequence(arm_ids), "arm_ids must match the frozen B00 charter order")
    _require(tuple(arm_ids) == CHARTER_ARMS, "arm_ids must match the frozen B00 charter order")


def validate_compat_envelope(envelope: CompatEnvelopeInputs) -> list[dict[str, Any]]:
    """Validate compatibility contract header, identity fields, and arm derivations."""
    _validate_compat_contract_header(envelope.contract)
    _require_non_empty_str(
        envelope.fixture_id,
        "fixture_id must be a non-empty generated case id",
    )
    _require(
        isinstance(envelope.code_sha, str),
        "code_sha must be a deterministic lowercase sha256 digest",
    )
    _require(
        bool(_CODE_SHA_PATTERN.match(envelope.code_sha)),
        "code_sha must be a deterministic lowercase sha256 digest",
    )
    _require(
        envelope.protocol_validity in {"VALID", "INVALID_PROTOCOL"},
        "protocol_validity must be VALID or INVALID_PROTOCOL",
    )
    return validated_arm_derivations(envelope.arm_derivations)


def _is_valid_synthetic_judgment(judgment: Judgment) -> bool:
    return judgment.synthetic and judgment.evidence_class == JUDGMENT_EVIDENCE_CLASS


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
    descriptors = _require_sequence(collections.descriptors, "descriptors must be a sequence")
    policies = _require_sequence(collections.policies, "policies must be a sequence")
    failures = _require_sequence(collections.failures, "failures must be a sequence")
    judgments = _require_sequence(collections.judgments, "judgments must be a sequence")
    query_ids = _require_sequence(collections.query_ids, "query_ids must be a sequence")
    _require(len(descriptors) == len(CHARTER_ARMS), "exactly three arm descriptors are required")
    _require_mappings(descriptors, "arm descriptors must be objects")
    _require_mappings(policies, "policy declarations must be objects")
    _require_mappings(failures, "failure declarations must be objects")
    _require(
        all(isinstance(judgment, Judgment) for judgment in judgments),
        "judgments must use existing Gate-1 Judgment records",
    )
    _require(
        all(_is_valid_synthetic_judgment(judgment) for judgment in judgments),
        "synthetic judgments must declare synthetic NOT_APPLICABLE_SYNTHETIC evidence",
    )
    return descriptors, policies, failures, judgments, query_ids


def _validate_distinct_spaces(descriptor_by_arm: Mapping[str, Mapping[str, Any]]) -> None:
    spaces = _require_non_empty_strs(
        [descriptor_by_arm[arm].get("space_id") for arm in CHARTER_ARMS],
        "each arm requires a non-empty semantic space",
    )
    _require(
        len(set(spaces)) == len(CHARTER_ARMS),
        "the three arms must use distinct semantic spaces",
    )


def index_charter_descriptors(
    descriptors: Sequence[Mapping[str, Any]],
) -> dict[str, Mapping[str, Any]]:
    """Index descriptors by charter arm ID and enforce distinct semantic spaces."""
    arm_ids = _require_non_empty_strs(
        [row.get("arm_id") for row in descriptors],
        "descriptor arm_id values must be non-empty strings",
    )
    descriptor_by_arm = dict(zip(arm_ids, descriptors))
    _require(
        len(descriptor_by_arm) == len(CHARTER_ARMS),
        "descriptors must uniquely match the three charter arms",
    )
    _require(
        set(descriptor_by_arm) == set(CHARTER_ARMS),
        "descriptors must uniquely match the three charter arms",
    )
    _validate_distinct_spaces(descriptor_by_arm)
    return descriptor_by_arm


def _validate_ranking_row(arm: str, row: Any, expected_space_id: Any) -> str:
    _require(isinstance(row, RankedCandidate), "rankings must use existing RankedCandidate records")
    _require(row.arm_id == arm, f"ranking row identity/space mismatch for {arm}")
    _require(row.space_id == expected_space_id, f"ranking row identity/space mismatch for {arm}")
    return _require_non_empty_str(
        row.query_id,
        "ranking query_id values must be non-empty strings",
    )


def _validate_arm_ranking_rows(
    arm: str,
    raw_rows: Any,
    expected_space_id: Any,
    expected_queries: set[str],
) -> None:
    rows = _require_sequence(raw_rows, f"rankings_by_arm[{arm}] must be a sequence")
    observed = {_validate_ranking_row(arm, row, expected_space_id) for row in rows}
    _require(
        observed == expected_queries,
        f"ranked query coverage does not match frozen queries for {arm}",
    )


def _validate_frozen_queries(query_ids: Sequence[Any]) -> tuple[str, ...]:
    frozen_queries = tuple(
        _require_non_empty_strs(query_ids, "query_ids must contain non-empty frozen query IDs")
    )
    _require(bool(frozen_queries), "query_ids must contain non-empty frozen query IDs")
    _require(len(set(frozen_queries)) == len(frozen_queries), "query_ids must be unique")
    return frozen_queries


def validate_compat_rankings(
    rankings_by_arm: Any,
    query_ids: Sequence[Any],
    descriptor_by_arm: Mapping[str, Mapping[str, Any]],
) -> tuple[str, ...]:
    """Validate charter arm ranking coverage and frozen query IDs."""
    _require(
        isinstance(rankings_by_arm, Mapping),
        "rankings must be present for exactly the three charter arms",
    )
    _require(
        set(rankings_by_arm) == set(CHARTER_ARMS),
        "rankings must be present for exactly the three charter arms",
    )
    frozen_queries = _validate_frozen_queries(query_ids)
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
    template = _require_mapping(
        contract.get("pair_contract_template"),
        "pair_contract_template must be a v1 comparison contract",
    )
    base_comparison_id = _require_non_empty_str(
        template.get("comparison_id"),
        "pair contract requires comparison_id",
    )
    eligibility = _require_mapping(
        template.get("policy_eligibility"),
        "pair contract requires arm policy eligibility",
    )
    manifest = _require_mapping(run_manifest, "run_manifest must be an object")
    manifest_inputs = _require_sequence(
        manifest.get("candidate_production_inputs"),
        "run manifest must declare typed candidate production inputs",
    )
    _require_mappings(manifest_inputs, "candidate production declarations must be objects")
    return template, base_comparison_id, eligibility, manifest_inputs


def _build_pair_contract(
    pair_index: int,
    pair: tuple[str, str],
    ctx: PairEvaluationContext,
) -> dict[str, Any]:
    pair_contract = deepcopy(dict(ctx.template))
    pair_contract.pop("b07_metric_states", None)
    pair_contract["comparison_id"] = f"{ctx.base_comparison_id}:pair-{pair_index + 1}"
    pair_contract["arm_ids"] = list(pair)
    pair_contract["policy_eligibility"] = {
        arm: ctx.eligibility[arm] for arm in pair if arm in ctx.eligibility
    }
    _require(
        set(pair_contract["policy_eligibility"]) == set(pair),
        f"pair policy eligibility is missing an arm for {pair}",
    )
    return pair_contract


def _select_pair_policies(
    policies: Sequence[Mapping[str, Any]],
    eligibility: Mapping[str, Any],
) -> list[Mapping[str, Any]]:
    eligible_ids = set(eligibility.values())
    return [policy for policy in policies if policy.get("policy_decision_id") in eligible_ids]


def _build_pair_manifest(
    comparison_id: str,
    pair: tuple[str, str],
    ctx: PairEvaluationContext,
) -> dict[str, Any]:
    pair_manifest = deepcopy(dict(ctx.run_manifest))
    pair_manifest["comparison_id"] = comparison_id
    pair_manifest["candidate_production_inputs"] = [
        item
        for item in ctx.manifest_inputs
        if item.get("kind") != "representation" or item.get("arm_id") in pair
    ]
    return pair_manifest


def evaluate_charter_pair(
    pair_index: int,
    pair: tuple[str, str],
    ctx: PairEvaluationContext,
) -> dict[str, Any]:
    """Project one charter pair and run v1 validation and evaluation."""
    pair_contract = _build_pair_contract(pair_index, pair, ctx)
    pair_descriptors = [ctx.descriptor_by_arm[arm] for arm in pair]
    pair_policies = _select_pair_policies(ctx.policies, pair_contract["policy_eligibility"])
    pair_manifest = _build_pair_manifest(pair_contract["comparison_id"], pair, ctx)
    pair_rankings = {arm: ctx.rankings_by_arm[arm] for arm in pair}
    try:
        ctx.validate_fn(pair_contract, pair_descriptors, pair_policies, pair_manifest)
        pair_model = comparison_contract_from_payload(pair_contract)
        pair_report = ctx.evaluate_fn(
            pair_model,
            pair_rankings,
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
