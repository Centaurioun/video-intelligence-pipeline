"""Deterministic synthetic Gate-1 fixture runner.

Execution order is frozen and must not be reordered:

    load contract/descriptors/policies/run controls/vectors
    -> validate without opening judgments
    -> freeze the protocol digest
    -> create envelope + payload records
    -> rank both arms
    -> open judgments only now
    -> evaluate
    -> write failures/report/receipt
    -> verify the ten-file output

The runner is local-only and deterministic: no clock, path, PID, random, or
network contribution enters any identity or digest, and it never fabricates
runtime, provider, or resource evidence.
"""
from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from gate1.adapters.embedding import FakeEmbeddingAdapter
from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    EXACT_REBUILD_UNAVAILABLE,
    TOMBSTONE_AVAILABILITY,
    contract_digest,
    derived_run_id,
    descriptor_digest,
    embedding_record_payload,
    failure_ledger_payload,
    frozen_protocol_digest,
    policy_digest,
    ranked_candidate_payload,
    write_artifact_root,
)
from gate1.canonical_json import sha256_digest_bytes
from gate1.contracts.types import (
    SYNTHETIC_BACKEND,
    BenchmarkEnvelope,
    CapabilityDescriptor,
    ComparisonContract,
    Judgment,
    PolicyDecision,
)
from gate1.contracts.validator import validate_comparison
from gate1.evaluation import evaluate_comparison
from gate1.ranking import rank_arm
from gate1.verify import verify_path

CONTRACT_ARTIFACT = "comparison_contract.json"
DESCRIPTOR_ARTIFACT = "capability_descriptors.jsonl"
POLICY_ARTIFACT = "policy_decisions.jsonl"
MANIFEST_ARTIFACT = "run_manifest.json"
VECTOR_ARTIFACT = "vectors.json"
JUDGMENT_ARTIFACT = "judgments.jsonl"

INPUT_ARTIFACTS = (
    CONTRACT_ARTIFACT,
    DESCRIPTOR_ARTIFACT,
    POLICY_ARTIFACT,
    MANIFEST_ARTIFACT,
    VECTOR_ARTIFACT,
    JUDGMENT_ARTIFACT,
)

ATTEMPT_ID = "attempt-1"
NO_FAILURE = "NONE"
RESOURCE_OPERABILITY = "RESOURCE_OPERABILITY"
NO_FAILURE_REASON = "NO_FAILURE_RECORDED"
RESOURCE_FAILURE_REASON = "SYNTHETIC_RESOURCE_OPERABILITY_FAULT"


class SyntheticRunError(ValueError):
    """Raised when a synthetic run cannot proceed under the frozen protocol."""


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[Any]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def comparison_contract_from_payload(payload: Mapping[str, Any]) -> ComparisonContract:
    return ComparisonContract(
        comparison_id=payload["comparison_id"],
        execution_mode=payload["execution_mode"],
        question=payload["question"],
        estimand=payload["estimand"],
        changed_axis=payload["changed_axis"],
        pinned_controls=dict(payload["pinned_controls"]),
        arm_ids=tuple(payload["arm_ids"]),
        operation=payload["operation"],
        primary_metric=dict(payload["primary_metric"]),
        decision_rule=dict(payload["decision_rule"]),
        validity_rules=dict(payload["validity_rules"]),
        dependency_refs=dict(payload["dependency_refs"]),
        policy_eligibility=dict(payload["policy_eligibility"]),
        tie_rule=payload["tie_rule"],
        retry_policy=payload["retry_policy"],
        resource_budget=dict(payload["resource_budget"]),
        owner_approval_ref=payload["owner_approval_ref"],
    )


def capability_descriptor_from_payload(payload: Mapping[str, Any]) -> CapabilityDescriptor:
    return CapabilityDescriptor(
        record_id=payload["record_id"],
        arm_id=payload["arm_id"],
        capability_revision=payload["capability_revision"],
        provider_family=payload["provider_family"],
        operation=payload["operation"],
        input_mode=payload["input_mode"],
        requested_model=payload["requested_model"],
        resolved_backend=payload["resolved_backend"],
        runtime_revision=payload["runtime_revision"],
        config_digest=payload["config_digest"],
        space_id=payload["space_id"],
        policy_decision_id=payload["policy_decision_id"],
        window_profile_digest=payload["window_profile_digest"],
        metric=payload["metric"],
        normalization=payload["normalization"],
    )


def policy_decision_from_payload(payload: Mapping[str, Any]) -> PolicyDecision:
    return PolicyDecision(
        record_id=payload["record_id"],
        policy_decision_id=payload["policy_decision_id"],
        decision=payload["decision"],
        processing_boundary=payload["processing_boundary"],
    )


def judgment_from_payload(payload: Mapping[str, Any]) -> Judgment:
    return Judgment(
        record_id=payload["record_id"],
        query_id=payload["query_id"],
        candidate_id=payload["candidate_id"],
        relevant=bool(payload["relevant"]),
        reviewer_id=payload["reviewer_id"],
        synthetic=bool(payload["synthetic"]),
        evidence_class=payload["evidence_class"],
    )


def _envelope(
    *,
    arm_id: str,
    key: str,
    kind: str,
    descriptor: CapabilityDescriptor,
    comparison_id: str,
    run_id: str,
) -> BenchmarkEnvelope:
    representation_id = f"rep-{arm_id}-{kind}-{key}"
    return BenchmarkEnvelope(
        record_id=f"env-{arm_id}-{key}",
        comparison_id=comparison_id,
        run_id=run_id,
        attempt_id=ATTEMPT_ID,
        arm_id=arm_id,
        input_refs=(representation_id,),
        consumed_coverage={"requested": 1, "produced": 0},
        raw_response_artifact_ref=None,
        absence_reason="SYNTHETIC_INLINE_VECTOR",
        requested_model=descriptor.requested_model,
        resolved_backend=SYNTHETIC_BACKEND,
        config_digest=descriptor.config_digest,
        policy_decision_id=descriptor.policy_decision_id,
        provider_status="SUCCESS",
        per_item_errors=(),
        wall_time_ms=None,
    )


def _receipt(manifest: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "spec_sha": manifest["spec_sha"],
        "execution_authority_sha": manifest["execution_authority_sha"],
        "canonical_contract_blob": manifest["canonical_contract_blob"],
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


def run_synthetic_fixture(
    input_root: Path, output_root: Path, *, execution_authority_sha: str
) -> Path:
    """Execute the frozen synthetic comparison and write the ten-artifact root."""
    source = Path(input_root)
    destination = Path(output_root)

    for name in INPUT_ARTIFACTS[:-1]:
        if not (source / name).is_file():
            raise SyntheticRunError(f"missing synthetic input artifact {name}")
    if destination.exists() and any(destination.iterdir()):
        raise SyntheticRunError(f"{destination} is not empty; refusing to write")

    contract_payload = _read_json(source / CONTRACT_ARTIFACT)
    descriptor_payloads = _read_jsonl(source / DESCRIPTOR_ARTIFACT)
    policy_payloads = _read_jsonl(source / POLICY_ARTIFACT)
    manifest = _read_json(source / MANIFEST_ARTIFACT)
    vector_payload = _read_json(source / VECTOR_ARTIFACT)

    contract = comparison_contract_from_payload(contract_payload)
    descriptors = tuple(capability_descriptor_from_payload(row) for row in descriptor_payloads)
    policies = tuple(policy_decision_from_payload(row) for row in policy_payloads)

    # Freeze the protocol before any candidate production. The execution
    # authority SHA is provenance, not scientific identity, so it does not enter
    # the frozen protocol digest.
    manifest["execution_authority_sha"] = execution_authority_sha
    manifest["contract_digest"] = contract_digest(contract_payload)
    manifest["descriptor_digest"] = descriptor_digest(descriptor_payloads)
    manifest["policy_digest"] = policy_digest(policy_payloads)
    manifest["frozen_protocol_digest"] = frozen_protocol_digest(
        contract_payload, descriptor_payloads, policy_payloads, manifest
    )
    manifest["run_id"] = derived_run_id(manifest["frozen_protocol_digest"])

    # Validate WITHOUT opening the judgment artifact.
    validate_comparison(contract, descriptors, policies, manifest)

    vector_table: dict[tuple[str, str], tuple[float, ...]] = {}
    kinds: dict[str, list[str]] = {"query": [], "candidate": []}
    for row in vector_payload["vectors"]:
        vector_table[(row["arm_id"], row["key"])] = tuple(float(v) for v in row["vector"])
        kinds[row["kind"]].append(row["key"])
    query_keys = sorted(set(kinds["query"]))
    candidate_keys = sorted(set(kinds["candidate"]))

    adapter = FakeEmbeddingAdapter(vector_table)
    descriptor_by_arm = {descriptor.arm_id: descriptor for descriptor in descriptors}

    records: list[Any] = []
    by_arm_key: dict[tuple[str, str, str], Any] = {}
    for arm_id in contract.arm_ids:
        descriptor = descriptor_by_arm[arm_id]
        for kind, keys in (("query", query_keys), ("candidate", candidate_keys)):
            for key in keys:
                record = adapter.embed(
                    arm_id,
                    descriptor.space_id,
                    kind,
                    key,
                    envelope=_envelope(
                        arm_id=arm_id,
                        key=key,
                        kind=kind,
                        descriptor=descriptor,
                        comparison_id=contract.comparison_id,
                        run_id=manifest["run_id"],
                    ),
                )
                records.append(record)
                by_arm_key[(arm_id, kind, key)] = record

    rankings: dict[str, list[Any]] = {}
    for arm_id in contract.arm_ids:
        rows: list[Any] = []
        for query_key in query_keys:
            query = by_arm_key[(arm_id, "query", query_key)]
            candidates = tuple(by_arm_key[(arm_id, "candidate", key)] for key in candidate_keys)
            rows.extend(rank_arm(query, candidates))
        rankings[arm_id] = rows

    # Judgments are opened only after all candidate production has completed.
    judgment_payloads = _read_jsonl(source / JUDGMENT_ARTIFACT)
    judgments = tuple(judgment_from_payload(row) for row in judgment_payloads)

    synthetic_fault = manifest["synthetic_fault"]
    failures: tuple[Mapping[str, Any], ...] = (
        ({"record_id": "failure-1", "event_type": RESOURCE_OPERABILITY},)
        if synthetic_fault == RESOURCE_OPERABILITY
        else ()
    )

    report = evaluate_comparison(
        contract,
        {arm_id: tuple(rows) for arm_id, rows in rankings.items()},
        judgments,
        failures,
        synthetic_fault=synthetic_fault,
    )

    ledger = failure_ledger_payload(
        run_id=manifest["run_id"],
        comparison_id=contract.comparison_id,
        attempt_id=ATTEMPT_ID,
        event_type=RESOURCE_OPERABILITY if synthetic_fault == RESOURCE_OPERABILITY else NO_FAILURE,
        reason=(RESOURCE_FAILURE_REASON if synthetic_fault == RESOURCE_OPERABILITY
                else NO_FAILURE_REASON),
    )

    report_payload = {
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

    candidate = {
        CONTRACT_ARTIFACT: contract_payload,
        DESCRIPTOR_ARTIFACT: descriptor_payloads,
        POLICY_ARTIFACT: policy_payloads,
        MANIFEST_ARTIFACT: manifest,
        "embedding_results.jsonl": sorted(
            (embedding_record_payload(record) for record in records),
            key=lambda row: row["envelope"]["record_id"],
        ),
        "ranked_candidates.jsonl": sorted(
            (ranked_candidate_payload(row) for rows in rankings.values() for row in rows),
            key=lambda row: row["record_id"],
        ),
        JUDGMENT_ARTIFACT: judgment_payloads,
        "failure_ledger.json": ledger,
        "benchmark_report.json": report_payload,
        "synthetic_receipt.json": _receipt(manifest),
    }

    if set(candidate) != set(ARTIFACT_FILENAMES):
        raise SyntheticRunError("runner produced an unexpected artifact set")

    write_artifact_root(destination, candidate)
    verify_path(destination, mode="SYNTHETIC")
    return destination


def apply_retention_tombstone(root: Path, artifact_id: str) -> dict[str, Any]:
    """Simulate authorized retention of one derived artifact.

    The artifact bytes are removed and a permitted tombstone is recorded in the
    retained failure/provenance ledger. The tombstone keeps only the artifact id,
    type, payload digest, producer reference, and availability state: no source
    locator, filesystem path, credential, request body, or environment value.
    Exact rebuildability becomes unavailable and is stated rather than implied.
    """
    destination = Path(root)
    target = destination / artifact_id
    if not target.is_file():
        raise SyntheticRunError(f"artifact {artifact_id!r} is not present to retain")

    ledger_path = destination / "failure_ledger.json"
    if not ledger_path.is_file():
        raise SyntheticRunError("retention requires retained failure/provenance evidence")

    payload_digest = sha256_digest_bytes(target.read_bytes())
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    tombstones = ledger.setdefault("tombstones", [])
    tombstones.append(
        {
            "artifact_id": artifact_id,
            "artifact_type": "DERIVED_REPLAYABLE",
            "payload_digest": payload_digest,
            "producer_ref": f"attempt:{ledger.get('attempt_id', ATTEMPT_ID)}",
            "availability": TOMBSTONE_AVAILABILITY,
            "rebuildability": EXACT_REBUILD_UNAVAILABLE,
        }
    )
    ledger_path.write_text(
        json.dumps(ledger, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    target.unlink()
    return ledger
