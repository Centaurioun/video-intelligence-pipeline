"""Deterministic, JSON-safe generated inputs and independent outcome oracles.

These fixtures describe protocol cases only. They contain no media, provider
payloads, runtime observations, or source-corpus identities.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any


CASE_IDS = (
    "positive_one_axis",
    "tie_no_superiority",
    "partial_coverage",
    "quality_failure",
    "resource_failure",
    "invalid_multi_axis",
    "invalid_pinned_control",
    "source_overlap",
    "label_leakage_declaration",
    "incompatible_space",
    "policy_ineligible",
    "fabricated_backend",
    "frozen_protocol_mutation",
)

_HEX_A = "a" * 64
_HEX_B = "b" * 64
_HEX_C = "c" * 64


def _baseline(case_id: str) -> dict[str, Any]:
    """Return a fresh valid synthetic comparison before case-specific edits."""
    arms = ["arm_a", "arm_b"]
    controls = {
        "operation": "embedding",
        "input_mode": "text",
        "window_profile_digest": _HEX_A,
        "metric": "cosine",
        "normalization": "l2",
        "provider_family": "local_fake",
    }
    descriptors = [
        {
            "record_id": "descriptor_a", "arm_id": arms[0],
            "capability_revision": "fake-capability-v1", "provider_family": "local_fake",
            "operation": "embedding", "input_mode": "text", "requested_model": "fake-a",
            "resolved_backend": "NOT_OBSERVED", "runtime_revision": "NOT_OBSERVED",
            "config_digest": _HEX_B, "space_id": "space_a", "policy_decision_id": "policy_a",
            "window_profile_digest": _HEX_A, "metric": "cosine", "normalization": "l2",
        },
        {
            "record_id": "descriptor_b", "arm_id": arms[1],
            "capability_revision": "fake-capability-v1", "provider_family": "local_fake",
            "operation": "embedding", "input_mode": "text", "requested_model": "fake-b",
            "resolved_backend": "NOT_OBSERVED", "runtime_revision": "NOT_OBSERVED",
            "config_digest": _HEX_B, "space_id": "space_b", "policy_decision_id": "policy_b",
            "window_profile_digest": _HEX_A, "metric": "cosine", "normalization": "l2",
        },
    ]
    contract = {
        "comparison_id": f"cmp_{case_id}", "execution_mode": "SYNTHETIC",
        "question": "Does the declared representation change retrieval?",
        "estimand": "paired macro hit-at-1 difference", "changed_axis": "space_id",
        "pinned_controls": controls, "arm_ids": arms, "operation": "embedding",
        "primary_metric": {"metric_id": "macro_hit_at_1", "k": 1, "min_delta": 0.25,
                           "require_complete_coverage": False},
        "decision_rule": {"minimum_delta": 0.25}, "validity_rules": {"fail_closed": True},
        "dependency_refs": {"fixture": "generated-only"},
        "policy_eligibility": {"arm_a": "policy_a", "arm_b": "policy_b"},
        "tie_rule": "stable_candidate_id_utf8", "retry_policy": "no_retry",
        "resource_budget": {"max_attempts": 1}, "owner_approval_ref": "synthetic-fixture-only",
    }
    policies = [
        {"record_id": "policy-record-a", "policy_decision_id": "policy_a", "decision": "ALLOW",
         "processing_boundary": "LOCAL_SYNTHETIC", "expires_at": None, "revoked": False},
        {"record_id": "policy-record-b", "policy_decision_id": "policy_b", "decision": "ALLOW",
         "processing_boundary": "LOCAL_SYNTHETIC", "expires_at": None, "revoked": False},
    ]
    run = {
        "schema_version": "gate1.v1", "run_id": f"run_{case_id}",
        "comparison_id": f"cmp_{case_id}", "execution_mode": "SYNTHETIC",
        "spec_sha": "d39fad8412b904d7d79cad8e15688bd4b348991f",
        "execution_authority_sha": "synthetic-only", "canonical_contract_blob": _HEX_C,
        "source_partitions": {"development": ["generated-dev-1"],
                              "evaluation": ["generated-eval-1"]},
        "candidate_production_inputs": [
            {"kind": "query", "input_id": "query-1"},
            {"kind": "candidate", "input_id": "candidate-1"},
            {"kind": "representation", "input_id": "rep-a", "arm_id": "arm_a", "space_id": "space_a"},
            {"kind": "representation", "input_id": "rep-b", "arm_id": "arm_b", "space_id": "space_b"},
        ],
        "provenance": {"run_id": f"run_{case_id}", "attempt_id": "attempt-1", "config_digest": _HEX_B},
        "backend_observation": "NOT_OBSERVED", "contract_digest": "", "descriptor_digest": "",
        "policy_digest": "", "frozen_protocol_digest": "", "synthetic_fault": "NONE", "status": "PLANNED",
    }
    # Candidate production is fixed before the independent judgments below.
    vectors = {
        "arm_a": {"query-1": [1.0, 0.0], "candidate-1": [0.0, 1.0], "candidate-2": [1.0, 0.0]},
        "arm_b": {"query-1": [1.0, 0.0], "candidate-1": [1.0, 0.0], "candidate-2": [0.0, 1.0]},
    }
    judgments = [{"record_id": "judgment-1", "query_id": "query-1", "candidate_id": "candidate-1",
                  "relevant": True, "reviewer_id": "synthetic-fixture", "synthetic": True,
                  "evidence_class": "EDITORIAL_INFERENCE"}]
    return {
        "case_id": case_id,
        "comparison": contract,
        "descriptors": descriptors,
        "policies": policies,
        "run_manifest": run,
        "production": {"query_ids": ["query-1"], "candidate_ids": ["candidate-1", "candidate-2"],
                        "vectors": vectors},
        "judgments": judgments,
        "failures": [],
        "synthetic_fault": "NONE",
        "frozen_artifact_mutation": None,
        "expected": {"protocol_validity": "VALID", "benchmark_status": "PASS",
                     "failure_class": None, "primary_value": 1.0,
                     "arm_values": {"arm_a": 0.0, "arm_b": 1.0},
                     "coverage": {"arm_a::SELECTED": 2, "arm_a::FAILED": 0, "arm_a::OMITTED": 0,
                                  "arm_a::QUARANTINED": 0, "arm_b::SELECTED": 2,
                                  "arm_b::FAILED": 0, "arm_b::OMITTED": 0, "arm_b::QUARANTINED": 0}},
    }


def _expected_ranked_candidates(*, partial: bool = False,
                                arms_match: bool = False) -> dict[str, dict[str, dict[str, Any]]]:
    """Static expected ranking projection, independent of harness execution."""
    arm_a = {
        "candidate-1": {"score": 0.0, "rank": 2, "tie_key": [-0.0, "candidate-1"], "coverage_status": "SELECTED"},
        "candidate-2": {"score": 1.0, "rank": 1, "tie_key": [-1.0, "candidate-2"], "coverage_status": "SELECTED"},
    }
    arm_b = deepcopy(arm_a) if arms_match else {
        "candidate-1": {"score": 1.0, "rank": 1, "tie_key": [-1.0, "candidate-1"], "coverage_status": "SELECTED"},
        "candidate-2": {"score": 0.0, "rank": 2, "tie_key": [-0.0, "candidate-2"], "coverage_status": "SELECTED"},
    }
    if partial:
        arm_b["candidate-2"] = {"score": None, "rank": None, "tie_key": None, "coverage_status": "OMITTED"}
    return {"arm_a": arm_a, "arm_b": arm_b}


def _expected_benchmark_report(case_id: str, *, status: str, primary_value: float,
                               arm_values: dict[str, float], coverage: dict[str, int],
                               failure_class: str | None) -> dict[str, Any]:
    """Frozen report projection from fixture declarations and judgments."""
    return {
        "comparison_id": f"cmp_{case_id}",
        "validity": "VALID",
        "benchmark_status": status,
        "primary_metric_id": "macro_hit_at_1",
        "primary_value": primary_value,
        "arm_values": deepcopy(arm_values),
        "coverage": deepcopy(coverage),
        "failure_class": failure_class,
        "conclusion": "SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM",
    }


def _build_cases() -> dict[str, dict[str, Any]]:
    cases = {case_id: _baseline(case_id) for case_id in CASE_IDS}

    case = cases["tie_no_superiority"]
    case["production"]["vectors"]["arm_b"] = deepcopy(case["production"]["vectors"]["arm_a"])
    case["expected"].update(benchmark_status="FAIL", failure_class="QUALITY", primary_value=0.0,
                            arm_values={"arm_a": 0.0, "arm_b": 0.0},
                            conclusion="SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM")

    # One valid omitted candidate; no provider failure state or item error is invented.
    case = cases["partial_coverage"]
    case["comparison"]["primary_metric"]["require_complete_coverage"] = True
    case["production"]["vectors"]["arm_b"].pop("candidate-2")
    case["production"]["omitted"] = [{"arm_id": "arm_b", "candidate_id": "candidate-2",
                                       "absence_reason": "FIXTURE_OMISSION", "provider_status": "SUCCESS",
                                       "per_item_errors": [], "failure_reason": None}]
    case["expected"].update(benchmark_status="FAIL", failure_class="COVERAGE_INCOMPLETE",
                            conclusion="SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM",
                            coverage={"arm_a::SELECTED": 2, "arm_a::FAILED": 0, "arm_a::OMITTED": 0,
                                      "arm_a::QUARANTINED": 0, "arm_b::SELECTED": 1,
                                      "arm_b::FAILED": 0, "arm_b::OMITTED": 1,
                                      "arm_b::QUARANTINED": 0},
                            omission_accounting={"arm_b": 1, "candidate_ids": ["candidate-2"],
                                                "provider_status": "SUCCESS", "per_item_errors": [],
                                                "failure_reason": None})

    case = cases["quality_failure"]
    case["production"]["vectors"]["arm_b"] = deepcopy(case["production"]["vectors"]["arm_a"])
    case["expected"].update(benchmark_status="FAIL", failure_class="QUALITY", primary_value=0.0,
                            arm_values={"arm_a": 0.0, "arm_b": 0.0},
                            conclusion="SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM")

    case = cases["resource_failure"]
    case["synthetic_fault"] = "RESOURCE_OPERABILITY"
    case["failures"] = [{"event_type": "RESOURCE_OPERABILITY", "reason": "synthetic resource fault"}]
    case["expected"].update(benchmark_status="FAIL", failure_class="RESOURCE_OPERABILITY",
                            conclusion="SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM")

    # Explicit oracles cover every valid executable case. Their contents are
    # fixed from these synthetic declarations, never sampled from harness output.
    report_oracles = {
        "positive_one_axis": ("PASS", 1.0, {"arm_a": 0.0, "arm_b": 1.0}, {"arm_a": 2, "arm_b": 2}, None),
        "tie_no_superiority": ("FAIL", 0.0, {"arm_a": 0.0, "arm_b": 0.0}, {"arm_a": 2, "arm_b": 2}, "QUALITY"),
        "partial_coverage": ("FAIL", 1.0, {"arm_a": 0.0, "arm_b": 1.0}, {"arm_a": 2, "arm_b": 1}, "COVERAGE_INCOMPLETE"),
        "quality_failure": ("FAIL", 0.0, {"arm_a": 0.0, "arm_b": 0.0}, {"arm_a": 2, "arm_b": 2}, "QUALITY"),
        "resource_failure": ("FAIL", 1.0, {"arm_a": 0.0, "arm_b": 1.0}, {"arm_a": 2, "arm_b": 2}, "RESOURCE_OPERABILITY"),
    }
    for case_id, (status, value, arm_values, selected_counts, failure_class) in report_oracles.items():
        expected = cases[case_id]["expected"]
        expected["conclusion"] = "SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM"
        expected["ranked_candidates"] = _expected_ranked_candidates(
            partial=case_id == "partial_coverage",
            arms_match=case_id in {"tie_no_superiority", "quality_failure"},
        )
        expected["benchmark_report"] = _expected_benchmark_report(
            case_id,
            status=status,
            primary_value=value,
            arm_values=arm_values,
            coverage=selected_counts,
            failure_class=failure_class,
        )

    case = cases["invalid_multi_axis"]
    case["descriptors"][1]["provider_family"] = "other_fake"
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["invalid_pinned_control"]
    case["descriptors"][1]["metric"] = "dot"
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["source_overlap"]
    case["run_manifest"]["source_partitions"]["evaluation"] = ["generated-dev-1"]
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["label_leakage_declaration"]
    case["run_manifest"]["candidate_production_inputs"].append(
        {"kind": "judgment", "input_id": "judgment-1"})
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["incompatible_space"]
    case["run_manifest"]["candidate_production_inputs"][2]["space_id"] = "space_b"
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["policy_ineligible"]
    case["policies"][1]["decision"] = "DENY"
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["fabricated_backend"]
    case["descriptors"][1]["resolved_backend"] = "fake-runtime-claimed-observed"
    case["expected"].update(protocol_validity="INVALID_PROTOCOL", benchmark_status="INVALID_PROTOCOL",
                            failure_class=None, primary_value=None, arm_values={},
                            conclusion="COMPARISON_INVALID_NO_OUTCOME_CLAIM")

    case = cases["frozen_protocol_mutation"]
    case["frozen_artifact_mutation"] = {"artifact": "comparison_contract.json",
                                        "path": "changed_axis", "value": "provider_family"}
    case["expected"].update(protocol_validity="VALID", benchmark_status="REJECT_MUTATED_ARTIFACT",
                            failure_class=None, mutation_rejected=True,
                            conclusion="FROZEN_PROTOCOL_MUTATION_REJECTED")
    return cases


_CASES = _build_cases()


def get_case(case_id: str) -> dict[str, Any]:
    """Return an isolated deep copy of one fixture case."""
    try:
        return deepcopy(_CASES[case_id])
    except KeyError:
        raise KeyError(f"unknown generated Gate-1 case: {case_id}") from None


def all_cases() -> dict[str, dict[str, Any]]:
    """Return all catalog entries as an isolated deep copy."""
    return deepcopy(_CASES)


__all__ = ["CASE_IDS", "all_cases", "get_case"]
