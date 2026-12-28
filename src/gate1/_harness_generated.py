"""Internal generated-case declaration, record, and artifact closure helpers.

Used exclusively by ``gate1.harness`` to keep generated-case contract assembly,
label-free record generation, and three-arm charter cloning modular and cohesive.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from gate1._harness_compat import CHARTER_ARMS
from gate1.artifacts import (
    contract_digest,
    derived_run_id,
    descriptor_digest,
    embedding_record_payload,
    failure_ledger_payload,
    frozen_protocol_digest,
    judgment_payload,
    policy_digest,
    ranked_candidate_payload,
)
from gate1.contracts.types import (
    BenchmarkEnvelope,
    EmbeddingPayload,
    EmbeddingRecord,
    Judgment,
    RankedCandidate,
)
from gate1.ranking import rank_arm

SPEC_SHA = "d39fad8412b904d7d79cad8e15688bd4b348991f"
EXECUTION_AUTHORITY_SHA = "1bdf57b423ae84034184b8c4d2c441616c78301f"
CANONICAL_CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
CONFIG_DIGEST = "b" * 64


@dataclass(frozen=True)
class ManifestInputs:
    """Validated inputs for building a deterministic Gate-1 run manifest."""

    contract: dict[str, Any]
    descriptors: list[dict[str, Any]]
    policies: list[dict[str, Any]]
    declarations: list[dict[str, Any]]
    synthetic_fault: str


@dataclass(frozen=True)
class EmbeddingRecordSpec:
    """Parameters for constructing one synthetic EmbeddingRecord."""

    arm: str
    kind: str
    ident: str
    descriptor: Mapping[str, Any]
    comparison_id: str
    run_id: str
    vector: Sequence[float] | None
    case_id: str


@dataclass(frozen=True)
class GeneratedEmbeddingInputs:
    """Inputs for building per-arm synthetic EmbeddingRecord lists."""

    arms: Sequence[str]
    descriptors: Sequence[dict[str, Any]]
    contract: Mapping[str, Any]
    manifest: Mapping[str, Any]
    production: Mapping[str, Any]
    query_ids: Sequence[str]
    candidate_ids: Sequence[str]
    case_id: str


@dataclass(frozen=True)
class ArtifactClosureInputs:
    """Inputs for assembling the ten-file generated Gate-1 artifact closure."""

    contract: Any
    contract_data: dict[str, Any]
    descriptors: list[dict[str, Any]]
    policies: list[dict[str, Any]]
    manifest: dict[str, Any]
    records_by_arm: Mapping[str, Sequence[EmbeddingRecord]]
    rankings_by_arm: Mapping[str, Sequence[RankedCandidate]]
    judgments: Sequence[Judgment]
    report: Any


@dataclass(frozen=True)
class CharterArmCloneSpec:
    """Parameters for cloning one source arm into a synthetic charter arm."""

    arm_id: str
    source_arm: str
    descriptor: Mapping[str, Any]
    policy_id: str
    source_rows: Sequence[EmbeddingRecord]
    source_inputs: Sequence[Mapping[str, Any]]


def json_copy(value: Any) -> Any:
    """Return a detached JSON-compatible value without fixture aliases."""
    return json.loads(json.dumps(value, sort_keys=True, allow_nan=False))


def prepare_generated_contract_inputs(
    case: dict[str, Any],
    case_id: str,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Copy and normalize label-free contract, descriptor, policy, and production inputs."""
    contract = json_copy(case["comparison"])
    descriptors = json_copy(case["descriptors"])
    policies = json_copy(case["policies"])
    production = json_copy(case["production"])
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
    return contract, descriptors, policies, production


def build_label_free_declarations(
    arms: Sequence[str],
    descriptors: Sequence[dict[str, Any]],
    production: dict[str, Any],
) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    """Derive sorted label-free production declarations from the generated vector universe."""
    query_ids = list(production["query_ids"])
    candidate_ids = sorted(
        {
            candidate_id
            for per_arm in production["vectors"].values()
            for candidate_id in per_arm
            if candidate_id not in query_ids
        }
    )
    declarations: list[dict[str, Any]] = [
        *({"kind": "query", "input_id": ident} for ident in sorted(query_ids)),
        *({"kind": "candidate", "input_id": ident} for ident in candidate_ids),
    ]
    descriptor_by_arm = {row["arm_id"]: row for row in descriptors}
    for arm in arms:
        descriptor = descriptor_by_arm[arm]
        _ = production["vectors"][arm]
        for query_id in sorted(query_ids):
            repr_id = f"repr-{arm}-{query_id}"
            declarations.append(
                {
                    "kind": "representation",
                    "input_id": repr_id,
                    "arm_id": arm,
                    "space_id": descriptor["space_id"],
                }
            )
        for candidate_id in candidate_ids:
            repr_id = f"repr-{arm}-{candidate_id}"
            declarations.append(
                {
                    "kind": "representation",
                    "input_id": repr_id,
                    "arm_id": arm,
                    "space_id": descriptor["space_id"],
                }
            )
    declarations.sort(key=lambda item: (item["kind"], item["input_id"], item.get("arm_id", "")))
    return query_ids, candidate_ids, declarations


def build_validated_manifest(
    inputs: ManifestInputs,
    validate_fn: Callable[..., Any],
) -> dict[str, Any]:
    """Validate protocol declarations and finalize deterministic manifest digests."""
    manifest = {
        "schema_version": "gate1.run.v1",
        "run_id": "",
        "comparison_id": inputs.contract["comparison_id"],
        "execution_mode": "SYNTHETIC",
        "spec_sha": SPEC_SHA,
        "execution_authority_sha": EXECUTION_AUTHORITY_SHA,
        "canonical_contract_blob": CANONICAL_CONTRACT_BLOB,
        "source_partitions": {
            "development": ["generated-dev-1"],
            "evaluation": ["generated-eval-1"],
        },
        "candidate_production_inputs": inputs.declarations,
        "provenance": {
            "run_id": "generated-pending",
            "attempt_id": "attempt-1",
            "config_digest": CONFIG_DIGEST,
        },
        "backend_observation": "NOT_OBSERVED",
        "contract_digest": "",
        "descriptor_digest": "",
        "policy_digest": "",
        "frozen_protocol_digest": "",
        "synthetic_fault": inputs.synthetic_fault,
        "status": "NOT_RUN",
    }
    validate_fn(inputs.contract, inputs.descriptors, inputs.policies, manifest)

    # The declaration is valid and the generated run proceeds to execution.
    # This is a protocol-validity status, independent of PASS/FAIL outcome.
    manifest["status"] = "VALID"
    manifest["contract_digest"] = contract_digest(inputs.contract)
    manifest["descriptor_digest"] = descriptor_digest(inputs.descriptors)
    manifest["policy_digest"] = policy_digest(inputs.policies)
    manifest["frozen_protocol_digest"] = frozen_protocol_digest(
        inputs.contract, inputs.descriptors, inputs.policies, manifest
    )
    manifest["run_id"] = derived_run_id(manifest["frozen_protocol_digest"])
    manifest["provenance"]["run_id"] = manifest["run_id"]
    return manifest


def make_embedding_record(spec: EmbeddingRecordSpec) -> EmbeddingRecord:
    """Build one synthetic EmbeddingRecord with partial_coverage omission handling."""
    repr_id = f"repr-{spec.arm}-{spec.ident}"
    omitted = (
        spec.kind == "candidate" and spec.vector is None and spec.case_id == "partial_coverage"
    )
    if spec.vector is None and not omitted:
        raise ValueError(f"generated {spec.kind} vector missing unexpectedly: {spec.arm}/{spec.ident}")
    consumed = int(spec.vector is not None)
    envelope = BenchmarkEnvelope(
        record_id=f"env-{spec.arm}-{spec.kind}-{spec.ident}",
        comparison_id=spec.comparison_id,
        run_id=spec.run_id,
        attempt_id="attempt-1",
        arm_id=spec.arm,
        input_refs=(repr_id,),
        consumed_coverage={
            "expected": 1,
            "consumed": consumed,
            "omitted": 1 - consumed if omitted else 0,
            "failed": 0,
        },
        raw_response_artifact_ref=None,
        absence_reason="FIXTURE_OMISSION" if omitted else "SYNTHETIC_INLINE_VECTOR",
        requested_model=spec.descriptor["requested_model"],
        resolved_backend="NOT_OBSERVED",
        config_digest=spec.descriptor["config_digest"],
        policy_decision_id=spec.descriptor["policy_decision_id"],
        request_ref=None,
        judgment_version_refs=(),
        resource_observations={},
        validity_ref=None,
        outcome_ref=None,
        provider_status="SUCCESS",
        per_item_errors=(),
        wall_time_ms=None,
    )
    payload = EmbeddingPayload(
        space_id=spec.descriptor["space_id"],
        representation_id=repr_id,
        query_id=spec.ident if spec.kind == "query" else None,
        candidate_id=spec.ident if spec.kind == "candidate" else None,
        kind=spec.kind,
        vector=tuple(spec.vector) if spec.vector is not None else None,
        failure_reason=None,
    )
    return EmbeddingRecord(envelope=envelope, payload=payload)


def build_generated_embedding_records(
    inputs: GeneratedEmbeddingInputs,
) -> dict[str, list[EmbeddingRecord]]:
    """Build deterministic EmbeddingRecord lists for all arms in a generated case."""
    records_by_arm: dict[str, list[EmbeddingRecord]] = {arm: [] for arm in inputs.arms}
    descriptor_by_arm = {row["arm_id"]: row for row in inputs.descriptors}
    query_vector_map = inputs.production["vectors"]
    for arm in inputs.arms:
        descriptor = descriptor_by_arm[arm]
        for kind, identities in (("query", sorted(inputs.query_ids)), ("candidate", inputs.candidate_ids)):
            for ident in identities:
                records_by_arm[arm].append(
                    make_embedding_record(
                        EmbeddingRecordSpec(
                            arm=arm,
                            kind=kind,
                            ident=ident,
                            descriptor=descriptor,
                            comparison_id=inputs.contract["comparison_id"],
                            run_id=inputs.manifest["run_id"],
                            vector=query_vector_map[arm].get(ident),
                            case_id=inputs.case_id,
                        )
                    )
                )
    return records_by_arm


def rank_records_by_arm(
    records_by_arm: Mapping[str, Sequence[EmbeddingRecord]],
) -> dict[str, list[RankedCandidate]]:
    """Rank each arm's query and candidate embedding records."""
    return {
        arm: rank_arm(
            next(record for record in records if record.payload.kind == "query"),
            [record for record in records if record.payload.kind == "candidate"],
        )
        for arm, records in records_by_arm.items()
    }


def assemble_generated_artifact_closure(inputs: ArtifactClosureInputs) -> dict[str, object]:
    """Assemble the ten-file generated Gate-1 artifact closure dictionary."""
    # D04's frozen report projection exposes selected-row counts per arm and
    # a non-promotional conclusion. Preserve D03's computed values/statuses.
    report_payload = {
        "comparison_id": inputs.report.comparison_id,
        "validity": inputs.report.validity,
        "benchmark_status": inputs.report.benchmark_status,
        "primary_metric_id": inputs.report.primary_metric_id,
        "primary_value": inputs.report.primary_value,
        "arm_values": dict(inputs.report.arm_values),
        "coverage": {
            arm: sum(row.coverage_status == "SELECTED" for row in inputs.rankings_by_arm[arm])
            for arm in inputs.contract.arm_ids
        },
        "failure_class": inputs.report.failure_class,
        "conclusion": "COMPARISON_INVALID_NO_OUTCOME_CLAIM"
        if inputs.report.validity == "INVALID_PROTOCOL"
        else "SYNTHETIC_ONLY_NO_REAL_WINNER_OR_PROMOTION_CLAIM",
    }
    embeddings = [
        embedding_record_payload(record)
        for arm in inputs.contract.arm_ids
        for record in inputs.records_by_arm[arm]
    ]
    embeddings.sort(key=lambda row: row["envelope"]["record_id"])
    ranked = [
        ranked_candidate_payload(row)
        for arm in inputs.contract.arm_ids
        for row in inputs.rankings_by_arm[arm]
    ]
    ranked.sort(key=lambda row: row["record_id"])
    judgment_rows = [judgment_payload(row) for row in inputs.judgments]
    judgment_rows.sort(key=lambda row: row["record_id"])
    affected = sorted(row["envelope"]["record_id"] for row in embeddings)
    event_type = inputs.manifest["synthetic_fault"]
    ledger = failure_ledger_payload(
        run_id=inputs.manifest["run_id"],
        comparison_id=inputs.contract.comparison_id,
        attempt_id="attempt-1",
        event_type=event_type,
        reason="synthetic resource fault" if event_type != "NONE" else "no synthetic failures",
        affected_refs=affected if event_type != "NONE" else (),
    )
    return {
        "benchmark_report.json": report_payload,
        "capability_descriptors.jsonl": inputs.descriptors,
        "comparison_contract.json": inputs.contract_data,
        "embedding_results.jsonl": embeddings,
        "failure_ledger.json": ledger,
        "judgments.jsonl": judgment_rows,
        "policy_decisions.jsonl": inputs.policies,
        "ranked_candidates.jsonl": ranked,
        "run_manifest.json": inputs.manifest,
        "synthetic_receipt.json": {
            "spec_sha": SPEC_SHA,
            "execution_authority_sha": EXECUTION_AUTHORITY_SHA,
            "canonical_contract_blob": CANONICAL_CONTRACT_BLOB,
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
        },
    }


def project_charter_descriptors_and_policies(
    source_descriptors: Sequence[dict[str, Any]],
    source_policies: Sequence[dict[str, Any]],
    arm_sources: tuple[str, ...],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    """Project two-arm source descriptors and policies onto the three charter arms."""
    descriptor_by_arm = {row["arm_id"]: row for row in source_descriptors}
    policy_by_id = {row["policy_decision_id"]: row for row in source_policies}
    descriptors: list[dict[str, Any]] = []
    policies: list[dict[str, Any]] = []
    policy_by_charter: dict[str, str] = {}
    for index, (arm_id, source_arm) in enumerate(zip(CHARTER_ARMS, arm_sources), start=1):
        source_descriptor = descriptor_by_arm[source_arm]
        policy_id = f"generated-three-arm-policy-{index}"
        policy_by_charter[arm_id] = policy_id
        descriptor = json_copy(source_descriptor)
        descriptor.update(
            record_id=f"generated-three-arm-descriptor-{index}",
            arm_id=arm_id,
            space_id=f"generated-three-arm-space-{index}",
            policy_decision_id=policy_id,
        )
        descriptors.append(descriptor)
        policy = json_copy(policy_by_id[source_descriptor["policy_decision_id"]])
        policy.update(
            record_id=f"generated-three-arm-policy-record-{index}",
            policy_decision_id=policy_id,
        )
        policies.append(policy)
    return descriptors, policies, policy_by_charter


def clone_charter_arm_records_and_declarations(
    spec: CharterArmCloneSpec,
) -> tuple[list[RankedCandidate], list[dict[str, Any]]]:
    """Clone source arm records and representation declarations for one charter arm."""
    arm_rows: list[EmbeddingRecord] = []
    for record in spec.source_rows:
        kind = record.payload.kind
        identity = record.payload.query_id if kind == "query" else record.payload.candidate_id
        representation_id = f"repr-{spec.arm_id}-{identity}"
        cloned = replace(
            record,
            envelope=replace(
                record.envelope,
                record_id=f"env-{spec.arm_id}-{kind}-{identity}",
                arm_id=spec.arm_id,
                input_refs=(representation_id,),
                policy_decision_id=spec.policy_id,
            ),
            payload=replace(
                record.payload,
                representation_id=representation_id,
                space_id=spec.descriptor["space_id"],
            ),
        )
        arm_rows.append(cloned)
    arm_declarations: list[dict[str, Any]] = []
    source_prefix = f"repr-{spec.source_arm}-"
    for item in spec.source_inputs:
        if item["kind"] != "representation" or item["arm_id"] != spec.source_arm:
            continue
        suffix = item["input_id"][len(source_prefix) :]
        arm_declarations.append(
            {
                "kind": "representation",
                "input_id": f"repr-{spec.arm_id}-{suffix}",
                "arm_id": spec.arm_id,
                "space_id": spec.descriptor["space_id"],
            }
        )
    query = next(row for row in arm_rows if row.payload.kind == "query")
    candidates = [row for row in arm_rows if row.payload.kind == "candidate"]
    return rank_arm(query, candidates), arm_declarations
