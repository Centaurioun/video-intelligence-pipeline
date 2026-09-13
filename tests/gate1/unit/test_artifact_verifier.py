"""Gate-1 exact artifact closure, frozen protocol digest, and verifier contracts.

RED-first. The candidate roots here are independent hand-authored oracles: they
are written as literal file content, not produced by the implementation under
test.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    ArtifactError,
    contract_digest,
    descriptor_digest,
    frozen_protocol_digest,
    load_artifact_root,
    policy_digest,
    write_artifact_root,
)
from gate1.verify import (
    VerificationError,
    verify_artifact_set,
    verify_path,
    verify_schemas,
    verify_synthetic_only,
)

SPEC_SHA = "d39fad8412b904d7d79cad8e15688bd4b348991f"
CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
AUTHORITY_SHA = "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4"
CONTINUATION_BASE = "865c55c30147eb5320a80b70344f6201f98332f8"
CONFIG_DIGEST = "c" * 64
WINDOW_DIGEST = "b" * 64
REPO_ROOT = Path(__file__).resolve().parents[3]


def _contract_payload() -> dict[str, Any]:
    return {
        "comparison_id": "cmp-synthetic-001",
        "execution_mode": "SYNTHETIC",
        "question": "Does synthetic embedding arm-b improve query-macro Hit@1 over arm-a?",
        "estimand": "query_macro_hit_at_k_delta",
        "changed_axis": "space_id",
        "pinned_controls": {
            "operation": "embedding",
            "input_mode": "sampled_frames",
            "window_profile_digest": WINDOW_DIGEST,
            "metric": "cosine",
            "normalization": "l2",
            "provider_family": "synthetic",
        },
        "arm_ids": ["arm-a", "arm-b"],
        "operation": "embedding",
        "primary_metric": {
            "metric_id": "query_macro_hit_at_1",
            "k": 1,
            "min_delta": 0.5,
            "require_complete_coverage": True,
        },
        "decision_rule": {"comparison": "delta_gte_min_delta", "min_delta": 0.5},
        "validity_rules": {"require_complete_coverage": True},
        "dependency_refs": {
            "gate0_terminal_sha": None,
            "gate0_dependency_state": "EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE",
            "spec_sha": SPEC_SHA,
        },
        "policy_eligibility": {"arm-a": "pol-syn-allow", "arm-b": "pol-syn-allow"},
        "tie_rule": "(-score, candidate_id_utf8)",
        "retry_policy": "NO_RETRY_SYNTHETIC",
        "resource_budget": {"max_attempts": 1, "wall_time_ms": None},
        "owner_approval_ref": "OWNER_EXECUTION_APPROVAL_GATE1_SYNTHETIC_M2M3",
    }


def _descriptor_payload(arm_id: str) -> dict[str, Any]:
    return {
        "record_id": f"desc-{arm_id}",
        "arm_id": arm_id,
        "capability_revision": "synthetic-cap-v1",
        "provider_family": "synthetic",
        "operation": "embedding",
        "input_mode": "sampled_frames",
        "requested_model": "fake-embedding-v1",
        "resolved_backend": "NOT_OBSERVED",
        "runtime_revision": "NOT_OBSERVED",
        "config_digest": CONFIG_DIGEST,
        "space_id": f"space-synthetic-{arm_id}",
        "policy_decision_id": "pol-syn-allow",
        "window_profile_digest": WINDOW_DIGEST,
        "metric": "cosine",
        "normalization": "l2",
    }


def _policy_payload() -> dict[str, Any]:
    return {
        "record_id": "pol-1",
        "policy_decision_id": "pol-syn-allow",
        "decision": "ALLOW",
        "processing_boundary": "SYNTHETIC_TEST_ONLY",
    }


def _envelope_payload(arm_id: str, key: str, run_id: str) -> dict[str, Any]:
    kind = "query" if key.startswith("q") else "candidate"
    return {
        "record_id": f"env-{arm_id}-{key}",
        "comparison_id": "cmp-synthetic-001",
        "run_id": run_id,
        "attempt_id": "attempt-1",
        "arm_id": arm_id,
        "input_refs": [f"rep-{arm_id}-{kind}-{key}"],
        "consumed_coverage": {"requested": 1, "produced": 1},
        "raw_response_artifact_ref": None,
        "absence_reason": "SYNTHETIC_INLINE_VECTOR",
        "requested_model": "fake-embedding-v1",
        "resolved_backend": "NOT_OBSERVED",
        "config_digest": CONFIG_DIGEST,
        "policy_decision_id": "pol-syn-allow",
        "provider_status": "SUCCESS",
        "per_item_errors": [],
        "wall_time_ms": None,
    }


def _embedding_payload(arm_id: str, key: str, vector: list[float]) -> dict[str, Any]:
    kind = "query" if key.startswith("q") else "candidate"
    return {
        "space_id": f"space-synthetic-{arm_id}",
        "representation_id": f"rep-{arm_id}-{kind}-{key}",
        "query_id": key if kind == "query" else None,
        "candidate_id": key if kind == "candidate" else None,
        "kind": kind,
        "vector": vector,
        "failure_reason": None,
    }


def _embedding_rows(run_id: str) -> list[dict[str, Any]]:
    vectors = {
        ("arm-a", "q1"): [1.0, 0.0],
        ("arm-a", "c1"): [1.0, 0.0],
        ("arm-a", "c2"): [0.0, 1.0],
        ("arm-b", "q1"): [1.0, 0.0],
        ("arm-b", "c1"): [1.0, 0.0],
        ("arm-b", "c2"): [0.0, 1.0],
    }
    rows = [
        {"envelope": _envelope_payload(arm, key, run_id),
         "payload": _embedding_payload(arm, key, vec)}
        for (arm, key), vec in vectors.items()
    ]
    return sorted(rows, key=lambda row: row["envelope"]["record_id"])


def _ranked_rows() -> list[dict[str, Any]]:
    rows = []
    for arm in ("arm-a", "arm-b"):
        for key, score, rank in (("c1", 1.0, 1), ("c2", 0.0, 2)):
            rows.append(
                {
                    "record_id": f"rank-{arm}-q1-{key}",
                    "arm_id": arm,
                    "query_id": "q1",
                    "candidate_id": key,
                    "representation_id": f"rep-{arm}-candidate-{key}",
                    "space_id": f"space-synthetic-{arm}",
                    "score": score,
                    "rank": rank,
                    "tie_key": [-score, key],
                    "coverage_status": "SELECTED",
                }
            )
    return sorted(rows, key=lambda row: row["record_id"])


def _judgment_rows() -> list[dict[str, Any]]:
    return [
        {
            "record_id": "j-1",
            "query_id": "q1",
            "candidate_id": "c1",
            "relevant": True,
            "reviewer_id": "reviewer-1",
            "synthetic": True,
            "evidence_class": "MATCHED",
        },
        {
            "record_id": "j-2",
            "query_id": "q1",
            "candidate_id": "c2",
            "relevant": False,
            "reviewer_id": "reviewer-1",
            "synthetic": True,
            "evidence_class": "MATCHED",
        },
    ]


def _report_payload() -> dict[str, Any]:
    return {
        "comparison_id": "cmp-synthetic-001",
        "validity": "VALID",
        "benchmark_status": "FAIL",
        "primary_metric_id": "query_macro_hit_at_1",
        "primary_value": 0.0,
        "arm_values": {"arm-a": 1.0, "arm-b": 1.0},
        "coverage": {"arm-a": 2, "arm-b": 2},
        "failure_class": "QUALITY",
        "conclusion": "NO_MEANINGFUL_ADVANTAGE_DEMONSTRATED",
    }


def _receipt_payload() -> dict[str, Any]:
    return {
        "spec_sha": SPEC_SHA,
        "execution_authority_sha": AUTHORITY_SHA,
        "canonical_contract_blob": CONTRACT_BLOB,
        "execution_mode": "SYNTHETIC",
        "real_benchmark_executed": False,
        "provider_calls": 0,
        "network_egress_bytes": 0,
        "protected_media_used": False,
        "model_download_or_change": False,
        "winner_observed": False,
        "real_model_provider_claims": "NOT_OBSERVED",
        "gate0_terminal_sha": None,
        "gate_promotion": False,
    }


def _manifest_payload() -> dict[str, Any]:
    contract = _contract_payload()
    descriptors = [_descriptor_payload("arm-a"), _descriptor_payload("arm-b")]
    policies = [_policy_payload()]
    manifest: dict[str, Any] = {
        "schema_version": "gate1.run.v1",
        "run_id": "syn-0000000000000000",
        "comparison_id": "cmp-synthetic-001",
        "execution_mode": "SYNTHETIC",
        "spec_sha": SPEC_SHA,
        "execution_authority_sha": AUTHORITY_SHA,
        "canonical_contract_blob": CONTRACT_BLOB,
        "source_partitions": {
            "development": ["syn-src-dev"],
            "evaluation": ["syn-src-eval"],
        },
        "ranking_input_artifacts": [
            "capability_descriptors.jsonl",
            "comparison_contract.json",
            "embedding_results.jsonl",
        ],
        "contract_digest": contract_digest(contract),
        "descriptor_digest": descriptor_digest(descriptors),
        "policy_digest": policy_digest(policies),
        "frozen_protocol_digest": "0" * 64,
        "synthetic_fault": "NONE",
        "status": "PLANNED",
    }
    manifest["frozen_protocol_digest"] = frozen_protocol_digest(
        contract, descriptors, policies, manifest
    )
    manifest["run_id"] = f"syn-{manifest['frozen_protocol_digest'][:16]}"
    return manifest


def _failure_ledger_payload(run_id: str) -> dict[str, Any]:
    return {
        "record_id": "f-1",
        "run_id": run_id,
        "comparison_id": "cmp-synthetic-001",
        "event_type": "NONE",
        "attempt_id": "attempt-1",
        "affected_refs": [],
        "reason": "NO_FAILURE_RECORDED",
        "occurred_at": "SYNTHETIC_FIXED",
    }


def _candidate() -> dict[str, Any]:
    manifest = _manifest_payload()
    return {
        "comparison_contract.json": _contract_payload(),
        "capability_descriptors.jsonl": [
            _descriptor_payload("arm-a"),
            _descriptor_payload("arm-b"),
        ],
        "policy_decisions.jsonl": [_policy_payload()],
        "run_manifest.json": manifest,
        "embedding_results.jsonl": _embedding_rows(manifest["run_id"]),
        "ranked_candidates.jsonl": _ranked_rows(),
        "judgments.jsonl": _judgment_rows(),
        "failure_ledger.json": _failure_ledger_payload(manifest["run_id"]),
        "benchmark_report.json": _report_payload(),
        "synthetic_receipt.json": _receipt_payload(),
    }


def _recompute_manifest(candidate: dict[str, Any]) -> None:
    manifest = candidate["run_manifest.json"]
    contract = candidate["comparison_contract.json"]
    descriptors = candidate["capability_descriptors.jsonl"]
    policies = candidate["policy_decisions.jsonl"]
    manifest["contract_digest"] = contract_digest(contract)
    manifest["descriptor_digest"] = descriptor_digest(descriptors)
    manifest["policy_digest"] = policy_digest(policies)
    manifest["frozen_protocol_digest"] = frozen_protocol_digest(
        contract, descriptors, policies, manifest
    )
    manifest["run_id"] = f"syn-{manifest['frozen_protocol_digest'][:16]}"
    for row in candidate["embedding_results.jsonl"]:
        row["envelope"]["run_id"] = manifest["run_id"]
    candidate["failure_ledger.json"]["run_id"] = manifest["run_id"]


def test_valid_candidate_root_passes_verification():
    verify_artifact_set(_candidate(), mode="SYNTHETIC")


def test_artifact_closure_is_exactly_ten_files():
    assert len(ARTIFACT_FILENAMES) == 10
    assert set(ARTIFACT_FILENAMES) == set(_candidate())


def test_missing_artifact_is_rejected():
    candidate = _candidate()
    del candidate["judgments.jsonl"]
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_extra_artifact_is_rejected():
    candidate = _candidate()
    candidate["extra.json"] = {}
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_unsorted_jsonl_records_are_rejected():
    candidate = _candidate()
    candidate["policy_decisions.jsonl"] = [
        _policy_payload(),
        {**_policy_payload(), "record_id": "pol-0"},
    ]
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_contract_digest_mismatch_is_rejected():
    candidate = _candidate()
    candidate["comparison_contract.json"]["question"] = "tampered question"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_descriptor_digest_mismatch_is_rejected():
    candidate = _candidate()
    candidate["capability_descriptors.jsonl"][1]["space_id"] = "space-tampered"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_policy_digest_mismatch_is_rejected():
    candidate = _candidate()
    candidate["policy_decisions.jsonl"][0]["decision"] = "DENY"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


@pytest.mark.parametrize(
    "mutate",
    [
        lambda c: c["comparison_contract.json"]["primary_metric"].__setitem__("min_delta", 0.1),
        lambda c: c["comparison_contract.json"].__setitem__("tie_rule", "different-tie-rule"),
        lambda c: c["comparison_contract.json"].__setitem__("retry_policy", "ALLOW_ONE_RETRY"),
        lambda c: c["capability_descriptors.jsonl"][0].__setitem__("space_id", "space-other"),
        lambda c: c["policy_decisions.jsonl"][0].__setitem__("processing_boundary", "LOCAL_ONLY"),
        lambda c: c["run_manifest.json"]["source_partitions"].__setitem__(
            "evaluation", ["syn-src-other"]
        ),
        lambda c: c["run_manifest.json"].__setitem__("synthetic_fault", "RESOURCE_OPERABILITY"),
    ],
)
def test_post_freeze_mutation_breaks_the_frozen_protocol_digest(mutate):
    candidate = _candidate()
    mutate(candidate)
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_frozen_protocol_digest_excludes_execution_authority_and_volatile_fields():
    baseline = _candidate()
    shifted = _candidate()
    shifted["run_manifest.json"]["execution_authority_sha"] = "1" * 40
    shifted["synthetic_receipt.json"]["execution_authority_sha"] = "1" * 40
    _recompute_manifest(shifted)
    assert (
        baseline["run_manifest.json"]["frozen_protocol_digest"]
        == shifted["run_manifest.json"]["frozen_protocol_digest"]
    )
    verify_artifact_set(shifted, mode="SYNTHETIC")


def test_embedding_record_requires_the_common_envelope():
    candidate = _candidate()
    candidate["embedding_results.jsonl"][0].pop("envelope")
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_payload_cannot_carry_envelope_owned_provider_fields():
    candidate = _candidate()
    candidate["embedding_results.jsonl"][0]["payload"]["resolved_backend"] = "NOT_OBSERVED"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_payload_cannot_carry_envelope_owned_policy_fields():
    candidate = _candidate()
    candidate["embedding_results.jsonl"][0]["payload"]["policy_decision_id"] = "pol-syn-allow"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_synthetic_descriptor_claiming_a_concrete_backend_is_rejected():
    candidate = _candidate()
    candidate["capability_descriptors.jsonl"][0]["resolved_backend"] = "concrete-backend"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_synthetic_envelope_claiming_a_concrete_backend_is_rejected():
    candidate = _candidate()
    candidate["embedding_results.jsonl"][0]["envelope"]["resolved_backend"] = "concrete-backend"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_dangling_reference_is_rejected():
    candidate = _candidate()
    candidate["ranked_candidates.jsonl"][0]["representation_id"] = "rep-does-not-exist"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_run_id_mismatch_is_rejected():
    candidate = _candidate()
    candidate["embedding_results.jsonl"][0]["envelope"]["run_id"] = "syn-ffffffffffffffff"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_run_id_must_be_derived_from_the_frozen_protocol_digest():
    candidate = _candidate()
    candidate["run_manifest.json"]["run_id"] = "syn-0000000000000000"
    for row in candidate["embedding_results.jsonl"]:
        row["envelope"]["run_id"] = "syn-0000000000000000"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_invalid_protocol_report_cannot_claim_pass():
    candidate = _candidate()
    candidate["benchmark_report.json"]["validity"] = "INVALID_PROTOCOL"
    candidate["benchmark_report.json"]["benchmark_status"] = "PASS"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("real_benchmark_executed", True),
        ("provider_calls", 1),
        ("network_egress_bytes", 1),
        ("protected_media_used", True),
        ("model_download_or_change", True),
        ("winner_observed", True),
        ("gate_promotion", True),
        ("real_model_provider_claims", "OBSERVED"),
    ],
)
def test_synthetic_receipt_must_state_the_evidence_boundary(field, bad_value):
    candidate = _candidate()
    candidate["synthetic_receipt.json"][field] = bad_value
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_real_mode_rejects_a_null_gate0_terminal_sha():
    candidate = _candidate()
    candidate["run_manifest.json"]["execution_mode"] = "REAL"
    candidate["comparison_contract.json"]["execution_mode"] = "REAL"
    candidate["comparison_contract.json"]["dependency_refs"]["gate0_terminal_sha"] = None
    candidate["synthetic_receipt.json"]["execution_mode"] = "REAL"
    _recompute_manifest(candidate)
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="REAL")


def test_real_mode_rejects_the_gate0_continuation_base():
    candidate = _candidate()
    candidate["run_manifest.json"]["execution_mode"] = "REAL"
    candidate["comparison_contract.json"]["execution_mode"] = "REAL"
    candidate["comparison_contract.json"]["dependency_refs"]["gate0_terminal_sha"] = CONTINUATION_BASE
    candidate["synthetic_receipt.json"]["execution_mode"] = "REAL"
    candidate["synthetic_receipt.json"]["gate0_terminal_sha"] = CONTINUATION_BASE
    _recompute_manifest(candidate)
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="REAL")


def test_verify_path_round_trips_a_written_root(tmp_path: Path):
    root = tmp_path / "run"
    write_artifact_root(root, _candidate())
    loaded = load_artifact_root(root)
    verify_artifact_set(loaded, mode="SYNTHETIC")
    verify_path(root, mode="SYNTHETIC")


def test_verify_path_rejects_a_missing_root(tmp_path: Path):
    with pytest.raises(VerificationError):
        verify_path(tmp_path / "absent", mode="SYNTHETIC")


def test_load_artifact_root_requires_the_exact_closure(tmp_path: Path):
    root = tmp_path / "run"
    write_artifact_root(root, _candidate())
    (root / "extra.json").write_text("{}", encoding="utf-8")
    with pytest.raises((ArtifactError, VerificationError)):
        load_artifact_root(root)


def test_schema_verification_passes_for_the_gate1_namespace():
    verify_schemas(REPO_ROOT / "schemas" / "gate1")


def test_synthetic_only_scan_passes_for_gate1_sources():
    verify_synthetic_only(REPO_ROOT)


def test_synthetic_only_scan_rejects_a_provider_import(tmp_path: Path):
    planted = tmp_path / "src" / "gate1"
    planted.mkdir(parents=True)
    (planted / "leak.py").write_text("import requests\n", encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_synthetic_only(tmp_path)


def test_synthetic_only_scan_rejects_a_credentials_file(tmp_path: Path):
    (tmp_path / "src" / "gate1").mkdir(parents=True)
    (tmp_path / "src" / "gate1" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / ".env").write_text("PROVIDER_API_KEY=secret\n", encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_synthetic_only(tmp_path)


# --- M2 remediation round 2 (RUL-07) --------------------------------------- #

def test_real_ranked_candidate_serializes_to_canonical_json():
    """D5: real ranker output must be persistable."""
    from gate1.adapters.embedding import FakeEmbeddingAdapter
    from gate1.artifacts import ranked_candidate_payload
    from gate1.canonical_json import canonical_bytes
    from gate1.contracts.types import BenchmarkEnvelope
    from gate1.ranking import rank_arm

    def envelope(arm_id: str, key: str) -> BenchmarkEnvelope:
        return BenchmarkEnvelope(
            record_id=f"env-{arm_id}-{key}", comparison_id="cmp-synthetic-001",
            run_id="syn-0000000000000000", attempt_id="attempt-1", arm_id=arm_id,
            input_refs=(f"rep-{arm_id}-{key}",), consumed_coverage={"requested": 1, "produced": 1},
            raw_response_artifact_ref=None, absence_reason="SYNTHETIC_INLINE_VECTOR",
            requested_model=f"fake-{arm_id}", resolved_backend="NOT_OBSERVED",
            config_digest=CONFIG_DIGEST, policy_decision_id="pol-syn-allow",
            provider_status="SUCCESS", per_item_errors=(), wall_time_ms=None,
        )

    adapter = FakeEmbeddingAdapter({("arm-a", "q1"): (1.0, 0.0), ("arm-a", "c1"): (1.0, 0.0)})
    query = adapter.embed("arm-a", "space-synthetic-arm-a", "query", "q1",
                          envelope=envelope("arm-a", "q1"))
    candidate = adapter.embed("arm-a", "space-synthetic-arm-a", "candidate", "c1",
                             envelope=envelope("arm-a", "c1"))
    row = rank_arm(query, (candidate,))[0]
    payload = ranked_candidate_payload(row)
    assert canonical_bytes(payload)
    assert payload["tie_key"] == [-1.0, "c1"]


def test_synthetic_only_scan_rejects_a_from_import(tmp_path: Path):
    planted = tmp_path / "src" / "gate1"
    planted.mkdir(parents=True)
    (planted / "leak.py").write_text("from requests import get\n", encoding="utf-8")
    with pytest.raises(VerificationError):
        verify_synthetic_only(tmp_path)


def test_synthetic_only_scan_rejects_a_dynamic_import(tmp_path: Path):
    planted = tmp_path / "src" / "gate1"
    planted.mkdir(parents=True)
    (planted / "leak.py").write_text(
        "import importlib\nmod = importlib.import_module('requests')\n", encoding="utf-8"
    )
    with pytest.raises(VerificationError):
        verify_synthetic_only(tmp_path)


def test_failure_ledger_must_be_run_bound():
    candidate = _candidate()
    candidate["failure_ledger.json"]["run_id"] = "syn-ffffffffffffffff"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_failure_ledger_requires_run_and_comparison_identity():
    candidate = _candidate()
    candidate["failure_ledger.json"].pop("run_id")
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_failure_ledger_failure_state_must_agree_with_the_report():
    candidate = _candidate()
    candidate["failure_ledger.json"]["event_type"] = "RESOURCE_OPERABILITY"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_instance_violating_its_schema_is_rejected_on_a_missing_required_field():
    candidate = _candidate()
    candidate["benchmark_report.json"].pop("conclusion")
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_instance_violating_its_schema_is_rejected_on_an_undeclared_field():
    candidate = _candidate()
    candidate["policy_decisions.jsonl"][0]["unexpected_field"] = "x"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_ranking_input_manifest_must_name_the_consumed_inputs():
    candidate = _candidate()
    candidate["run_manifest.json"]["ranking_input_artifacts"] = ["comparison_contract.json"]
    _recompute_manifest(candidate)
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


# --- M3 remediation: outcome artifacts must be recomputable (certifier 2) --- #

def test_forged_report_arm_values_are_rejected():
    candidate = _candidate()
    candidate["benchmark_report.json"]["arm_values"] = {"arm-a": 0.0, "arm-b": 0.99}
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_report_primary_value_is_rejected():
    candidate = _candidate()
    candidate["benchmark_report.json"]["primary_value"] = 0.99
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_report_conclusion_is_rejected():
    candidate = _candidate()
    candidate["benchmark_report.json"]["conclusion"] = "ARM_A_DEFINITIVELY_SUPERIOR_WINNER"
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_report_status_is_rejected():
    candidate = _candidate()
    candidate["benchmark_report.json"]["benchmark_status"] = "PASS"
    candidate["benchmark_report.json"]["failure_class"] = None
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_ranking_order_is_rejected():
    candidate = _candidate()
    rows = candidate["ranked_candidates.jsonl"]
    for row in rows:
        if row["record_id"] == "rank-arm-b-q1-c1":
            row["rank"] = 2
        elif row["record_id"] == "rank-arm-b-q1-c2":
            row["rank"] = 1
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_ranking_score_is_rejected():
    candidate = _candidate()
    for row in candidate["ranked_candidates.jsonl"]:
        if row["record_id"] == "rank-arm-a-q1-c1":
            row["score"] = 0.25
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")


def test_forged_coverage_accounting_is_rejected():
    candidate = _candidate()
    candidate["benchmark_report.json"]["coverage"] = {"arm-a": 0, "arm-b": 0}
    with pytest.raises(VerificationError):
        verify_artifact_set(candidate, mode="SYNTHETIC")
