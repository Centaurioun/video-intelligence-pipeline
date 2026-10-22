"""Generated-only Gate-1 harness for exercising D01-D04 contracts.

This module has no runtime/provider/media execution path. Candidate vectors are
read from the checked-in generated fixture catalog and all artifact identities
are deterministic.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    comparison_contract_from_payload,
    embedding_record_payload,
    failure_ledger_payload,
    frozen_protocol_digest,
    derived_run_id,
    judgment_payload,
    ranked_candidate_payload,
    write_artifact_root,
    contract_digest,
    descriptor_digest,
    policy_digest,
)
from gate1.contracts.types import (
    BenchmarkEnvelope,
    EmbeddingPayload,
    EmbeddingRecord,
    Judgment,
)
from gate1.contracts.validator import validate_comparison
from gate1.evaluation import evaluate_comparison
from gate1.ranking import rank_arm
from gate1.three_arm_compat import CHARTER_ARMS, build_three_arm_compat_report
from gate1.verify import verify_artifact_set, verify_path
from tests.gate1.fixtures.generated_cases import CASE_IDS, all_cases, get_case


SPEC_SHA = "d39fad8412b904d7d79cad8e15688bd4b348991f"
EXECUTION_AUTHORITY_SHA = "1bdf57b423ae84034184b8c4d2c441616c78301f"
CANONICAL_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
CONFIG_DIGEST = "b" * 64
_ALLOWED_CASES = frozenset({
    "positive_one_axis", "tie_no_superiority", "partial_coverage",
    "quality_failure", "resource_failure",
})
THREE_ARM_REPORT_FILENAME = "three_arm_compat_report.json"
B07_NOT_COMPUTABLE = (
    {"metric_id": "recall_at_5", "status": "NOT_COMPUTABLE", "reason": "POOLED_GROUND_TRUTH"},
    {"metric_id": "ndcg_at_10", "status": "NOT_COMPUTABLE", "reason": "ZERO_IDCG"},
)


def _json_copy(value: Any) -> Any:
    """Return a detached JSON-compatible value without fixture aliases."""
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def _descriptor_rows(case: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _json_copy(case["descriptors"])
    # Case declarations carry identity values; the execution contract uses
    # these stable generated identities and the fixture's axis values.
    return rows


def _valid_declarations(case: dict[str, Any], case_id: str) -> tuple[
    dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, list[dict[str, Any]]]
]:
    """Make validated synthetic declarations and deterministic vector records."""
    contract = _json_copy(case["comparison"])
    descriptors = _descriptor_rows(case)
    policies = _json_copy(case["policies"])
    production = _json_copy(case["production"])
    arms = list(contract["arm_ids"])
    for policy in policies:
        policy["processing_boundary"] = "SYNTHETIC_TEST_ONLY"

    # A generated comparison changes only its declared representation space;
    # model identity is held constant even though these fake descriptors are
    # never dispatched to a runtime.
    for descriptor in descriptors:
        descriptor["requested_model"] = "fake-generated"
    contract["pinned_controls"]["requested_model"] = "fake-generated"
    contract["decision_rule"] = {
        "comparison": "difference",
        "threshold": float(contract["primary_metric"]["min_delta"]),
        "direction": "higher_is_better",
    }
    contract["dependency_refs"] = {
        "spec_sha": SPEC_SHA,
        "canonical_contract_blob": CANONICAL_CONTRACT_BLOB,
    }
    contract["validity_rules"] = {
        "require_complete_coverage": bool(
            contract["primary_metric"].get("require_complete_coverage", False)
        )
    }

    # The partial case is deliberately a valid negative coverage result.
    if case_id == "partial_coverage":
        contract["primary_metric"]["require_complete_coverage"] = True
        contract["validity_rules"]["require_complete_coverage"] = True

    # Derive the complete, label-free production declaration from the generated
    # vector universe. Labels are intentionally not accessed in this function.
    query_ids = list(production["query_ids"])
    candidate_ids = sorted({
        candidate_id
        for per_arm in production["vectors"].values()
        for candidate_id in per_arm
        if candidate_id not in query_ids
    })
    declarations: list[dict[str, Any]] = [
        *({"kind": "query", "input_id": ident} for ident in sorted(query_ids)),
        *({"kind": "candidate", "input_id": ident} for ident in candidate_ids),
    ]
    for arm in arms:
        descriptor = next(row for row in descriptors if row["arm_id"] == arm)
        per_arm = production["vectors"][arm]
        for query_id in sorted(query_ids):
            repr_id = f"repr-{arm}-{query_id}"
            declarations.append({"kind": "representation", "input_id": repr_id,
                                 "arm_id": arm, "space_id": descriptor["space_id"]})
        for candidate_id in candidate_ids:
            repr_id = f"repr-{arm}-{candidate_id}"
            declarations.append({"kind": "representation", "input_id": repr_id,
                                 "arm_id": arm, "space_id": descriptor["space_id"]})
    declarations.sort(key=lambda item: (item["kind"], item["input_id"], item.get("arm_id", "")))

    synthetic_fault = case["synthetic_fault"]
    manifest = {
        "schema_version": "gate1.run.v1",
        "run_id": "", "comparison_id": contract["comparison_id"],
        "execution_mode": "SYNTHETIC", "spec_sha": SPEC_SHA,
        "execution_authority_sha": EXECUTION_AUTHORITY_SHA,
        "canonical_contract_blob": CANONICAL_CONTRACT_BLOB,
        "source_partitions": {"development": ["generated-dev-1"],
                              "evaluation": ["generated-eval-1"]},
        "candidate_production_inputs": declarations,
        "provenance": {"run_id": "generated-pending", "attempt_id": "attempt-1",
                       "config_digest": CONFIG_DIGEST},
        "backend_observation": "NOT_OBSERVED",
        "contract_digest": "", "descriptor_digest": "", "policy_digest": "",
        "frozen_protocol_digest": "", "synthetic_fault": synthetic_fault,
        "status": "NOT_RUN",
    }
    validate_comparison(contract, descriptors, policies, manifest)

    # The declaration is valid and the generated run proceeds to execution.
    # This is a protocol-validity status, independent of PASS/FAIL outcome.
    manifest["status"] = "VALID"
    manifest["contract_digest"] = contract_digest(contract)
    manifest["descriptor_digest"] = descriptor_digest(descriptors)
    manifest["policy_digest"] = policy_digest(policies)
    manifest["frozen_protocol_digest"] = frozen_protocol_digest(
        contract, descriptors, policies, manifest
    )
    manifest["run_id"] = derived_run_id(manifest["frozen_protocol_digest"])
    manifest["provenance"]["run_id"] = manifest["run_id"]

    records_by_arm: dict[str, list[EmbeddingRecord]] = {arm: [] for arm in arms}
    query_vector_map = production["vectors"]
    for arm in arms:
        descriptor = next(row for row in descriptors if row["arm_id"] == arm)
        for kind, identities in (("query", sorted(query_ids)), ("candidate", candidate_ids)):
            for ident in identities:
                repr_id = f"repr-{arm}-{ident}"
                vector = query_vector_map[arm].get(ident)
                omitted = kind == "candidate" and vector is None and case_id == "partial_coverage"
                if vector is None and not omitted:
                    raise ValueError(f"generated {kind} vector missing unexpectedly: {arm}/{ident}")
                consumed = int(vector is not None)
                envelope = BenchmarkEnvelope(
                    record_id=f"env-{arm}-{kind}-{ident}",
                    comparison_id=contract["comparison_id"], run_id=manifest["run_id"],
                    attempt_id="attempt-1", arm_id=arm, input_refs=(repr_id,),
                    consumed_coverage={"expected": 1, "consumed": consumed,
                                       "omitted": 1 - consumed if omitted else 0,
                                       "failed": 0},
                    raw_response_artifact_ref=None,
                    absence_reason="FIXTURE_OMISSION" if omitted else "SYNTHETIC_INLINE_VECTOR",
                    requested_model=descriptor["requested_model"],
                    resolved_backend="NOT_OBSERVED", config_digest=descriptor["config_digest"],
                    policy_decision_id=descriptor["policy_decision_id"], request_ref=None,
                    judgment_version_refs=(), resource_observations={}, validity_ref=None,
                    outcome_ref=None, provider_status="SUCCESS", per_item_errors=(), wall_time_ms=None,
                )
                payload = EmbeddingPayload(
                    space_id=descriptor["space_id"], representation_id=repr_id,
                    query_id=ident if kind == "query" else None,
                    candidate_id=ident if kind == "candidate" else None,
                    kind=kind, vector=tuple(vector) if vector is not None else None,
                    failure_reason=None,
                )
                records_by_arm[arm].append(EmbeddingRecord(envelope=envelope, payload=payload))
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
    rankings_by_arm = {
        arm: rank_arm(
            next(record for record in records if record.payload.kind == "query"),
            [record for record in records if record.payload.kind == "candidate"],
        )
        for arm, records in records_by_arm.items()
    }

    # Judgment values are opened only after all arms have been produced and
    # ranked, preserving the D01 label firewall.
    judgments = [Judgment(**row) for row in _json_copy(case["judgments"])]
    failures = _json_copy(case["failures"])
    report = evaluate_comparison(
        contract, rankings_by_arm, judgments, failures,
        query_ids=case["production"]["query_ids"],
        synthetic_fault=manifest["synthetic_fault"],
    )
    # D04's frozen report projection exposes selected-row counts per arm and
    # a non-promotional conclusion. Preserve D03's computed values/statuses.
    report_payload = {
        "comparison_id": report.comparison_id,
        "validity": report.validity,
        "benchmark_status": report.benchmark_status,
        "primary_metric_id": report.primary_metric_id,
        "primary_value": report.primary_value,
        "arm_values": dict(report.arm_values),
        "coverage": {
            arm: sum(row.coverage_status == "SELECTED" for row in rankings_by_arm[arm])
            for arm in contract.arm_ids
        },
        "failure_class": report.failure_class,
        "conclusion": "COMPARISON_INVALID_NO_OUTCOME_CLAIM"
        if report.validity == "INVALID_PROTOCOL"
        else "SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM",
    }
    embeddings = [embedding_record_payload(record)
                  for arm in contract.arm_ids for record in records_by_arm[arm]]
    embeddings.sort(key=lambda row: row["envelope"]["record_id"])
    ranked = [ranked_candidate_payload(row)
              for arm in contract.arm_ids for row in rankings_by_arm[arm]]
    ranked.sort(key=lambda row: row["record_id"])
    judgment_rows = [judgment_payload(row) for row in judgments]
    judgment_rows.sort(key=lambda row: row["record_id"])
    affected = sorted(row["envelope"]["record_id"] for row in embeddings)
    event_type = manifest["synthetic_fault"]
    ledger = failure_ledger_payload(
        run_id=manifest["run_id"], comparison_id=contract.comparison_id,
        attempt_id="attempt-1", event_type=event_type,
        reason="synthetic resource fault" if event_type != "NONE" else "no synthetic failures",
        affected_refs=affected if event_type != "NONE" else (),
    )
    candidate: dict[str, object] = {
        "benchmark_report.json": report_payload,
        "capability_descriptors.jsonl": descriptors,
        "comparison_contract.json": contract_data,
        "embedding_results.jsonl": embeddings,
        "failure_ledger.json": ledger,
        "judgments.jsonl": judgment_rows,
        "policy_decisions.jsonl": policies,
        "ranked_candidates.jsonl": ranked,
        "run_manifest.json": manifest,
        "synthetic_receipt.json": {
            "spec_sha": SPEC_SHA, "execution_authority_sha": EXECUTION_AUTHORITY_SHA,
            "canonical_contract_blob": CANONICAL_CONTRACT_BLOB,
            "execution_mode": "SYNTHETIC", "real_benchmark_executed": False,
            "provider_calls": 0, "network_egress_bytes": 0,
            "protected_media_used": False, "model_download_or_change": False,
            "winner_observed": False, "real_model_provider_claims": "NOT_OBSERVED",
            "gate0_terminal_sha": None, "gate_promotion": False,
        },
    }
    verify_artifact_set(candidate, mode="SYNTHETIC")
    destination = Path(output_root)
    write_artifact_root(destination, candidate)
    verify_path(destination, mode="SYNTHETIC")
    return destination


def run_generated_three_arm_case(case_id: str, output_root: Path) -> Path:
    """Run one generated case through the accepted three-arm adapter.

    The third charter arm is a deterministic synthetic projection of the
    generated second arm. No runtime is dispatched and no winner is selected.
    The report is written only after all case, pair, and adapter validation
    succeeds.
    """
    case = get_case(case_id)
    if case_id not in _ALLOWED_CASES:
        validate_comparison(
            case["comparison"], case["descriptors"], case["policies"], case["run_manifest"]
        )
        raise ValueError(f"generated case is not executable by this harness: {case_id}")

    contract_data, source_descriptors, source_policies, manifest, source_records = (
        _valid_declarations(case, case_id)
    )
    source_arms = tuple(contract_data["arm_ids"])
    arm_sources = (source_arms[0], source_arms[1], source_arms[1])

    descriptor_by_arm = {row["arm_id"]: row for row in source_descriptors}
    policy_by_id = {row["policy_decision_id"]: row for row in source_policies}
    descriptors: list[dict[str, Any]] = []
    policies: list[dict[str, Any]] = []
    policy_by_charter: dict[str, str] = {}
    for index, (arm_id, source_arm) in enumerate(zip(CHARTER_ARMS, arm_sources), start=1):
        source_descriptor = descriptor_by_arm[source_arm]
        policy_id = f"generated-three-arm-policy-{index}"
        policy_by_charter[arm_id] = policy_id
        descriptor = _json_copy(source_descriptor)
        descriptor.update(
            record_id=f"generated-three-arm-descriptor-{index}",
            arm_id=arm_id,
            space_id=f"generated-three-arm-space-{index}",
            policy_decision_id=policy_id,
        )
        descriptors.append(descriptor)
        policy = _json_copy(policy_by_id[source_descriptor["policy_decision_id"]])
        policy.update(
            record_id=f"generated-three-arm-policy-record-{index}",
            policy_decision_id=policy_id,
        )
        policies.append(policy)

    pair_template = _json_copy(contract_data)
    pair_template["comparison_id"] = f"generated-three-arm-{case_id}"
    pair_template["policy_eligibility"] = policy_by_charter

    source_inputs = manifest["candidate_production_inputs"]
    declarations = [
        _json_copy(item) for item in source_inputs if item["kind"] in {"query", "candidate"}
    ]
    rankings_by_arm = {}
    for arm_id, source_arm in zip(CHARTER_ARMS, arm_sources):
        descriptor = next(row for row in descriptors if row["arm_id"] == arm_id)
        source_rows = source_records[source_arm]
        arm_rows = []
        for record in source_rows:
            kind = record.payload.kind
            identity = record.payload.query_id if kind == "query" else record.payload.candidate_id
            representation_id = f"repr-{arm_id}-{identity}"
            cloned = replace(
                record,
                envelope=replace(
                    record.envelope,
                    record_id=f"env-{arm_id}-{kind}-{identity}",
                    arm_id=arm_id,
                    input_refs=(representation_id,),
                    policy_decision_id=policy_by_charter[arm_id],
                ),
                payload=replace(
                    record.payload,
                    representation_id=representation_id,
                    space_id=descriptor["space_id"],
                ),
            )
            arm_rows.append(cloned)
        for item in source_inputs:
            if item["kind"] != "representation" or item["arm_id"] != source_arm:
                continue
            source_prefix = f"repr-{source_arm}-"
            suffix = item["input_id"][len(source_prefix):]
            declarations.append({
                "kind": "representation",
                "input_id": f"repr-{arm_id}-{suffix}",
                "arm_id": arm_id,
                "space_id": descriptor["space_id"],
            })
        query = next(row for row in arm_rows if row.payload.kind == "query")
        candidates = [row for row in arm_rows if row.payload.kind == "candidate"]
        rankings_by_arm[arm_id] = rank_arm(query, candidates)

    manifest["candidate_production_inputs"] = sorted(
        declarations, key=lambda item: (item["kind"], item["input_id"], item.get("arm_id", ""))
    )
    compat_contract = {
        "schema_version": 2,
        "execution_mode": "SYNTHETIC",
        "arm_ids": list(CHARTER_ARMS),
        "pair_contract_template": pair_template,
        "b07_metric_states": _json_copy(B07_NOT_COMPUTABLE),
    }
    judgments = [Judgment(**row) for row in _json_copy(case["judgments"])]
    report = build_three_arm_compat_report(
        compat_contract,
        descriptors,
        policies,
        manifest,
        rankings_by_arm,
        judgments,
        _json_copy(case["failures"]),
        query_ids=case["production"]["query_ids"],
        synthetic_fault=manifest["synthetic_fault"],
    )

    destination = Path(output_root)
    destination.mkdir(parents=True, exist_ok=True)
    report_path = destination / THREE_ARM_REPORT_FILENAME
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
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


__all__ = ["run_generated_case", "run_generated_three_arm_case", "write_generated_fixtures"]
