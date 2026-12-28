"""Generated-only Gate-1 harness for exercising D01-D04 contracts.

This module has no runtime/provider/media execution path. Candidate vectors are
generated from the deterministic catalog defined below (moved in-tree from the
test fixtures so production code never imports ``tests``) and all artifact
identities are deterministic. It also hosts the synthetic-only three-arm
compatibility adapter (formerly ``gate1.three_arm_compat``): that adapter
performs SYNTHETIC PROTOCOL COMPATIBILITY ONLY and is not an operational
three-arm B00-B18 evaluation.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import Any

from gate1._harness_compat import (
    CHARTER_ARMS,
    CHARTER_PAIRS,
    JUDGMENT_EVIDENCE_CLASS,
    CompatCollections,
    CompatEnvelopeInputs,
    CompatibilityError,
    PairEvaluationContext,
    evaluate_charter_pair,
    index_charter_descriptors,
    validate_compat_collections,
    validate_compat_envelope,
    validate_compat_rankings,
    validate_compat_template_and_manifest,
    validated_metric_states,
)
from gate1._harness_generated import (
    ArtifactClosureInputs,
    CharterArmCloneSpec,
    GeneratedEmbeddingInputs,
    ManifestInputs,
    assemble_generated_artifact_closure,
    build_generated_embedding_records,
    build_label_free_declarations,
    build_validated_manifest,
    clone_charter_arm_records_and_declarations,
    json_copy,
    prepare_generated_contract_inputs,
    project_charter_descriptors_and_policies,
    rank_records_by_arm,
)
from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    comparison_contract_from_payload,
    contract_digest,
    write_artifact_root,
)
from gate1.canonical_json import sha256_digest
from gate1.contracts.types import Judgment, RankedCandidate
from gate1.contracts.validator import ContractError, validate_comparison
from gate1.evaluation import evaluate_comparison
from gate1.verify import verify_artifact_set, verify_path

# --- Synthetic three-arm compatibility adapter (S-09 in-tree move) ---------
#
# SYNTHETIC PROTOCOL COMPATIBILITY ONLY. This adapter orchestrates three
# pairwise comparisons through the accepted v1 comparison contract and
# evaluation code. It does not implement operational three-arm B00-B18
# evaluation and must never be read as model evidence, benchmark readiness,
# a winner, or a Gate-1 promotion.

EVIDENCE_STATUS = "SYNTHETIC_NOT_MODEL_EVIDENCE"
EVALUATION_SCOPE = "SYNTHETIC_PROTOCOL_COMPATIBILITY_ONLY"
OPERATIONAL_EVALUATION_STATUS = "NOT_IMPLEMENTED"
BENCHMARK_READINESS = "NOT_BENCHMARK_READY"
LIMITATIONS = (
    "SYNTHETIC_PROTOCOL_COMPATIBILITY_ONLY",
    "NOT_OPERATIONAL_THREE_ARM_B00_B18_EVALUATION",
    "NO_MODEL_EVIDENCE",
    "NO_WINNER_SELECTION",
    "NO_GATE1_PROMOTION",
)
# The third charter arm is a synthetic projection/clone of the second source
# arm; every arm states where it was derived from.
ARM_DERIVATIONS = (
    {"arm_id": CHARTER_ARMS[0], "derived_from_arm_id": "arm_a", "synthetic_projection": False},
    {"arm_id": CHARTER_ARMS[1], "derived_from_arm_id": "arm_b", "synthetic_projection": False},
    {"arm_id": CHARTER_ARMS[2], "derived_from_arm_id": "arm_b", "synthetic_projection": True},
)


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
    fixture_id: str,
    code_sha: str,
    arm_derivations: Sequence[Mapping[str, Any]],
    synthetic_fault: str = "NONE",
    protocol_validity: str = "VALID",
) -> dict[str, Any]:
    """Validate the three-arm envelope and evaluate its three charter pairs.

    ``contract.pair_contract_template`` is an existing v1 two-arm contract.
    Its pair-specific IDs and policy map are projected per pair; validation
    and metric evaluation remain owned by the existing v1 implementations.

    The report is explicitly SYNTHETIC_NOT_MODEL_EVIDENCE: it records its
    fixture, producing-code digest, compatibility-contract digest, and the
    synthetic derivation of every arm.
    """
    derivation_rows = validate_compat_envelope(
        CompatEnvelopeInputs(
            contract=contract,
            fixture_id=fixture_id,
            code_sha=code_sha,
            protocol_validity=protocol_validity,
            arm_derivations=arm_derivations,
        )
    )
    descriptors, policies, failures, judgments, query_ids = validate_compat_collections(
        CompatCollections(
            descriptors=descriptors,
            policies=policies,
            failures=failures,
            judgments=judgments,
            query_ids=query_ids,
        )
    )
    descriptor_by_arm = index_charter_descriptors(descriptors)
    frozen_queries = validate_compat_rankings(rankings_by_arm, query_ids, descriptor_by_arm)
    template, base_comparison_id, eligibility, manifest_inputs = (
        validate_compat_template_and_manifest(contract, run_manifest)
    )
    metric_states = validated_metric_states(contract)
    pair_ctx = PairEvaluationContext(
        template=template,
        base_comparison_id=base_comparison_id,
        eligibility=eligibility,
        descriptor_by_arm=descriptor_by_arm,
        policies=policies,
        run_manifest=run_manifest,
        manifest_inputs=manifest_inputs,
        rankings_by_arm=rankings_by_arm,
        judgments=judgments,
        failures=failures,
        frozen_queries=frozen_queries,
        protocol_validity=protocol_validity,
        synthetic_fault=synthetic_fault,
        validate_fn=validate_comparison,
        evaluate_fn=evaluate_comparison,
    )
    pair_reports = [
        evaluate_charter_pair(pair_index, pair, pair_ctx)
        for pair_index, pair in enumerate(CHARTER_PAIRS)
    ]

    return {
        "schema_version": 2,
        "execution_mode": "SYNTHETIC",
        "fixture_id": fixture_id,
        "code_sha": code_sha,
        "contract_digest": contract_digest(contract),
        "evidence_status": EVIDENCE_STATUS,
        "judgment_evidence_class": JUDGMENT_EVIDENCE_CLASS,
        "evaluation_scope": EVALUATION_SCOPE,
        "operational_evaluation_status": OPERATIONAL_EVALUATION_STATUS,
        "compatibility_status": "COMPATIBLE",
        "benchmark_readiness": BENCHMARK_READINESS,
        "pairwise_evaluations": pair_reports,
        "b07_metric_states": metric_states,
        "arm_derivations": derivation_rows,
        "winner_status": "NOT_EVALUATED",
        "limitations": list(LIMITATIONS),
    }

# --- Deterministic generated-case catalog (S-09 in-tree move) --------------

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


_ALLOWED_CASES = frozenset({
    "positive_one_axis", "tie_no_superiority", "partial_coverage",
    "quality_failure", "resource_failure",
})
THREE_ARM_REPORT_FILENAME = "three_arm_compat_report.json"
THREE_ARM_RECEIPT_FILENAME = "three_arm_compat_receipt.json"
B07_NOT_COMPUTABLE = (
    {"metric_id": "recall_at_5", "status": "NOT_COMPUTABLE", "reason": "POOLED_GROUND_TRUTH"},
    {"metric_id": "ndcg_at_10", "status": "NOT_COMPUTABLE", "reason": "METRIC_NOT_IMPLEMENTED"},
)
# Deterministic producing-code identity (S-12): SHA-256 over canonical JSON of
# sorted [relative POSIX path, SHA-256 hex of module bytes] pairs for the
# Gate-1 modules that produce the compatibility report. It is derived only
# from checked-in module bytes/config, never from wall-clock or environment.
_PRODUCING_MODULE_PATHS = (
    "__init__.py",
    "_harness_compat.py",
    "_harness_generated.py",
    "artifacts.py",
    "canonical_json.py",
    "contracts/__init__.py",
    "contracts/types.py",
    "contracts/validator.py",
    "evaluation.py",
    "harness.py",
    "ranking.py",
    "verify.py",
)


def gate1_code_sha() -> str:
    """Return the deterministic sha256 identity of the producing Gate-1 code.

    Digest method: sha256 over the canonical JSON encoding (sorted keys,
    compact separators, UTF-8) of a path-sorted list of
    ``[relative_path, sha256_hex(file_bytes)]`` pairs covering every module in
    ``_PRODUCING_MODULE_PATHS``. Only checked-out tracked module/config bytes
    feed the digest - never wall-clock time, host identity, environment, or
    run identifiers - so the same source tree always yields the same
    ``code_sha``. Any edit to a producing module changes the value.
    """
    package_root = Path(__file__).resolve().parent
    entries = []
    for relative_path in _PRODUCING_MODULE_PATHS:
        path = package_root / relative_path
        entries.append([
            relative_path,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        ])
    entries.sort(key=lambda item: item[0])
    return sha256_digest(entries)


def _valid_declarations(case: dict[str, Any], case_id: str) -> tuple[
    dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, list[Any]]
]:
    """Make validated synthetic declarations and deterministic vector records."""
    # Labels (case["judgments"]) are intentionally not accessed in this function
    # or its helpers, preserving the D01 label firewall.
    contract, descriptors, policies, production = prepare_generated_contract_inputs(case, case_id)
    arms = list(contract["arm_ids"])
    query_ids, candidate_ids, declarations = build_label_free_declarations(
        arms, descriptors, production
    )
    manifest = build_validated_manifest(
        ManifestInputs(
            contract=contract,
            descriptors=descriptors,
            policies=policies,
            declarations=declarations,
            synthetic_fault=case["synthetic_fault"],
        ),
        validate_comparison,
    )
    records_by_arm = build_generated_embedding_records(
        GeneratedEmbeddingInputs(
            arms=arms,
            descriptors=descriptors,
            contract=contract,
            manifest=manifest,
            production=production,
            query_ids=query_ids,
            candidate_ids=candidate_ids,
            case_id=case_id,
        )
    )
    return contract, descriptors, policies, manifest, records_by_arm


def run_generated_case(case_id: str, output_root: Path) -> Path:
    """Run one named valid generated case and emit a verified ten-file closure.

    Invalid protocol catalog entries are validated against their declarations
    and raise ``ValueError`` before the output path is inspected or created.
    """
    case = get_case(case_id)
    if case_id not in _ALLOWED_CASES:
        # Preserve D01's own rejection evidence and fail closed before any
        # output side effect. The frozen D04 verifier does not accept arbitrary
        # invalid declarations as artifact outcomes.
        validate_comparison(
            case["comparison"], case["descriptors"], case["policies"], case["run_manifest"]
        )
        if case_id == "frozen_protocol_mutation":
            raise ValueError("frozen protocol mutation case requires verifier-only handling")
        raise ValueError(f"generated case is not executable by this harness: {case_id}")

    contract_data, descriptors, policies, manifest, records_by_arm = _valid_declarations(case, case_id)
    contract = comparison_contract_from_payload(contract_data)
    rankings_by_arm = rank_records_by_arm(records_by_arm)

    # Judgment values are opened only after all arms have been produced and
    # ranked, preserving the D01 label firewall.
    judgments = [Judgment(**row) for row in json_copy(case["judgments"])]
    failures = json_copy(case["failures"])
    report = evaluate_comparison(
        contract, rankings_by_arm, judgments, failures,
        query_ids=case["production"]["query_ids"],
        synthetic_fault=manifest["synthetic_fault"],
    )
    candidate = assemble_generated_artifact_closure(
        ArtifactClosureInputs(
            contract=contract,
            contract_data=contract_data,
            descriptors=descriptors,
            policies=policies,
            manifest=manifest,
            records_by_arm=records_by_arm,
            rankings_by_arm=rankings_by_arm,
            judgments=judgments,
            report=report,
        )
    )
    verify_artifact_set(candidate, mode="SYNTHETIC")
    destination = Path(output_root)
    write_artifact_root(destination, candidate)
    verify_path(destination, mode="SYNTHETIC")
    return destination


def build_generated_three_arm_inputs(case_id: str) -> dict[str, Any]:
    """Build schema-closed three-arm inputs for one executable generated case.

    Non-executable generated cases are refused before any output path is
    touched. The returned compatibility contract is validated against
    ``schemas/gate1_compat_v2/three_arm_compat_contract.json`` by the tests.
    """
    case = get_case(case_id)
    if case_id not in _ALLOWED_CASES:
        # Negative generated cases are not executable by the three-arm harness;
        # refuse before any artifact directory is created. When the fixture
        # already violates the v1 protocol contract, preserve that diagnostic.
        try:
            validate_comparison(
                case["comparison"], case["descriptors"], case["policies"], case["run_manifest"]
            )
        except ContractError as exc:
            raise ValueError(
                f"generated case is not executable by this harness: {case_id}: {exc}"
            ) from exc
        raise ValueError(f"generated case is not executable by this harness: {case_id}")

    contract_data, source_descriptors, source_policies, manifest, source_records = (
        _valid_declarations(case, case_id)
    )
    source_arms = tuple(contract_data["arm_ids"])
    arm_sources = (source_arms[0], source_arms[1], source_arms[1])

    descriptors, policies, policy_by_charter = project_charter_descriptors_and_policies(
        source_descriptors, source_policies, arm_sources
    )

    pair_template = json_copy(contract_data)
    pair_template["comparison_id"] = f"generated-three-arm-{case_id}"
    # S-08: the embedded template must be one frozen charter pair and its
    # policy keys must match the charter arms (not the source fixture arms).
    pair_template["arm_ids"] = list(CHARTER_PAIRS[0])
    pair_template["policy_eligibility"] = policy_by_charter
    pair_template["b07_metric_states"] = json_copy(B07_NOT_COMPUTABLE)

    source_inputs = manifest["candidate_production_inputs"]
    declarations = [
        json_copy(item) for item in source_inputs if item["kind"] in {"query", "candidate"}
    ]
    descriptor_by_arm = {row["arm_id"]: row for row in descriptors}
    rankings_by_arm: dict[str, list[RankedCandidate]] = {}
    for arm_id, source_arm in zip(CHARTER_ARMS, arm_sources):
        ranked_rows, arm_declarations = clone_charter_arm_records_and_declarations(
            CharterArmCloneSpec(
                arm_id=arm_id,
                source_arm=source_arm,
                descriptor=descriptor_by_arm[arm_id],
                policy_id=policy_by_charter[arm_id],
                source_rows=source_records[source_arm],
                source_inputs=source_inputs,
            )
        )
        rankings_by_arm[arm_id] = ranked_rows
        declarations.extend(arm_declarations)

    manifest["candidate_production_inputs"] = sorted(
        declarations, key=lambda item: (item["kind"], item["input_id"], item.get("arm_id", ""))
    )
    compat_contract = {
        "schema_version": 2,
        "execution_mode": "SYNTHETIC",
        "arm_ids": list(CHARTER_ARMS),
        "pair_contract_template": pair_template,
        "b07_metric_states": json_copy(B07_NOT_COMPUTABLE),
    }
    judgments = [
        replace(Judgment(**row), evidence_class=JUDGMENT_EVIDENCE_CLASS)
        for row in json_copy(case["judgments"])
    ]
    return {
        "fixture_id": case_id,
        "contract": compat_contract,
        "descriptors": descriptors,
        "policies": policies,
        "run_manifest": manifest,
        "rankings_by_arm": rankings_by_arm,
        "judgments": judgments,
        "failures": json_copy(case["failures"]),
        "query_ids": case["production"]["query_ids"],
        "arm_sources": arm_sources,
    }


def run_generated_three_arm_case(case_id: str, output_root: Path) -> Path:
    """Run one generated case through the accepted three-arm adapter.

    The third charter arm is a deterministic synthetic projection of the
    generated second arm. No runtime is dispatched and no winner is selected.
    The report is written only after all case, pair, and adapter validation
    succeeds.
    """
    inputs = build_generated_three_arm_inputs(case_id)
    arm_sources = inputs["arm_sources"]
    runtime_derivations = [
        {
            "arm_id": CHARTER_ARMS[index],
            "derived_from_arm_id": arm_sources[index],
            "synthetic_projection": index == len(CHARTER_ARMS) - 1,
        }
        for index in range(len(CHARTER_ARMS))
    ]
    report = build_three_arm_compat_report(
        inputs["contract"],
        inputs["descriptors"],
        inputs["policies"],
        inputs["run_manifest"],
        inputs["rankings_by_arm"],
        inputs["judgments"],
        inputs["failures"],
        query_ids=inputs["query_ids"],
        fixture_id=inputs["fixture_id"],
        code_sha=gate1_code_sha(),
        arm_derivations=runtime_derivations,
        synthetic_fault=inputs["run_manifest"]["synthetic_fault"],
    )

    destination = Path(output_root)
    report_bytes = (
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    receipt = {
        "schema_version": 2,
        "execution_mode": "SYNTHETIC",
        "fixture_id": report["fixture_id"],
        "evidence_status": EVIDENCE_STATUS,
        "judgment_evidence_class": JUDGMENT_EVIDENCE_CLASS,
        "code_sha": report["code_sha"],
        "contract_digest": report["contract_digest"],
        "compat_contract": inputs["contract"],
        "report_filename": THREE_ARM_REPORT_FILENAME,
        "report_sha256": hashlib.sha256(report_bytes).hexdigest(),
        "claim_limits": list(LIMITATIONS),
        "real_benchmark_executed": False,
        "provider_calls": 0,
        "network_egress_bytes": 0,
        "protected_media_used": False,
        "model_download_or_change": False,
        "winner_observed": False,
        "gate_promotion": False,
    }
    receipt_bytes = (
        json.dumps(receipt, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("utf-8")
    destination.mkdir(parents=True, exist_ok=True)
    report_path = destination / THREE_ARM_REPORT_FILENAME
    report_path.write_bytes(report_bytes)
    (destination / THREE_ARM_RECEIPT_FILENAME).write_bytes(receipt_bytes)
    return report_path


def write_generated_fixtures(output_dir: Path) -> Path:
    """Write the JSON-only generated fixture catalog and a readiness summary."""
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    cases = all_cases()
    for case_id in CASE_IDS:
        path = destination / f"{case_id}.json"
        path.write_text(json.dumps(cases[case_id], ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":"), allow_nan=False) + "\n",
                        encoding="utf-8")
    summary = {
        "case_ids": list(CASE_IDS),
        "generated_fixture_count": len(CASE_IDS),
        "execution_mode": "SYNTHETIC",
        "real_benchmark_executed": False,
        "provider_calls": 0,
        "network_egress_bytes": 0,
        "protected_media_used": False,
        "model_download_or_change": False,
        "winner_observed": False,
        "gate_promotion": False,
        "artifact_filenames": list(ARTIFACT_FILENAMES),
    }
    (destination / "readiness.json").write_text(
        json.dumps(summary, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return destination


__all__ = [
    "B07_NOT_COMPUTABLE",
    "CASE_IDS",
    "CHARTER_ARMS",
    "CHARTER_PAIRS",
    "CompatibilityError",
    "all_cases",
    "build_three_arm_compat_report",
    "get_case",
    "run_generated_case",
    "run_generated_three_arm_case",
    "write_generated_fixtures",
]
