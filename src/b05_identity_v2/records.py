"""Cross-record identity graph validation and identity-bound aggregation."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Mapping, Sequence

from .canonical import canonical_json_bytes, record_digest
from .schema_validation import validate_instance
from .types import PURPOSE

_REFUSAL_CODES={"PROCESSOR_BINDING_CHECK_FAILED","MANIFEST_V2_CHECK_FAILED","SOURCE_TRUST_CHECK_FAILED","LICENSE_USE_CHECK_FAILED","REQUIRED_EVIDENCE_NOT_OBSERVED","INPUT_UNRESOLVED","STRICT_JSON_INVALID","SCHEMA_INVALID","CROSS_RECORD_MISMATCH"}
_GATE_KEYS={"PROCESSOR_BINDING":{"subject_processor_binding_digest_matches","manifest_runtime_projection_single_exact_match","all_present_components_closure_complete","all_present_components_authenticated_same_execution","runtime_compatibility_sources_exact","effective_defaults_complete_and_unambiguous","single_raw_semantic_weight","resize_semantics_admissible","semantic_space_recomputed_and_matches"},"MANIFEST_V2":{"manifest_schema_supported","release_inventory_closed","role_assignment_exact","file_set_digest_valid","publication_integrity_valid","runtime_component_mapping_available"},"SOURCE_TRUST":{"trust_record_schema_supported","subject_and_purpose_match","trust_evidence_complete_for_policy","authority_and_review_state_valid","revocation_state_clear","trust_record_digest_valid"},"LICENSE_USE":{"license_record_schema_supported","subject_and_purpose_match","known_restrictions_permit_exact_use","required_notices_fulfilled","training_data_rule_satisfied","authority_boundary_valid","license_record_digest_valid","owner_attestation_valid_and_approved"}}

@dataclass(frozen=True)
class SubjectIdentityResult:
    status: str
    subject_identity_sha256: str | None
    refusal: Mapping[str, object] | None = None

@dataclass(frozen=True)
class FinalIdentity:
    record: Mapping[str, object]
    candidate_identity_sha256: str
    subject_identity_sha256: str
    trust_root_record_sha256: str
    license_disposition_record_sha256: str

@dataclass(frozen=True)
class FinalIdentityResult:
    status: str
    record: FinalIdentity | None
    candidate_identity_sha256: str | None
    subject_identity_sha256: str | None
    trust_root_record_sha256: str | None
    license_disposition_record_sha256: str | None
    refusal: Mapping[str, object] | None = None

@dataclass(frozen=True)
class GateSetResult:
    status: str
    results: tuple[Mapping[str, object], ...]
    digests: Mapping[str, str]
    errors: tuple[str, ...] = ()

@dataclass(frozen=True)
class AggregationResult:
    status: str
    candidate_identity_sha256: str
    purpose: str
    gate_result_digests: Mapping[str, str]
    owner_attestation_sha256: str | None


def _refusal(stage: str, code: str, reason: str) -> dict[str, object]:
    return {"schema":"b05-pre-identity-refusal.v2","status":"REFUSED","stage":stage,"refusal_code":code,"details":{"reason":reason}}


def build_subject_identity(payload: object) -> SubjectIdentityResult:
    if not isinstance(payload, dict) or validate_instance(payload,"b05-candidate-subject.v2").status!="VALID":
        return SubjectIdentityResult("REFUSED",None,_refusal("IDENTITY","SCHEMA_INVALID","subject schema invalid"))
    semantic=payload["semantic_space"]
    expected=hashlib.sha256(canonical_json_bytes(semantic)).hexdigest()
    assigned_paths=[path for role_paths in payload["role_assignment"].values() for path in role_paths]
    if len(assigned_paths)!=len(set(assigned_paths)) or any(not path or path.startswith("/") or ".." in path.split("/") for path in assigned_paths):
        return SubjectIdentityResult("REFUSED",None,_refusal("IDENTITY","CROSS_RECORD_MISMATCH","role paths must be unique relative paths"))
    if (payload["space_id"]!=expected or semantic["model_identity"]!=payload["model_identity"]
        or semantic["frozen_revision"]!=payload["immutable_revision"]
        or semantic["weights_sha256"]!=payload["raw_weights_content_sha256"]
        or semantic["processor_digest"]!=payload["processor_binding_digest"]
        or semantic["image_preprocessing_digest"]!=payload["image_preprocessing_digest"]
        or len(payload["role_assignment"]["runtime_weight"])!=1):
        return SubjectIdentityResult("REFUSED",None,_refusal("IDENTITY","CROSS_RECORD_MISMATCH","subject semantic identity mismatch"))
    return SubjectIdentityResult("VALID",record_digest("subject",payload))


def build_final_identity(subject_digest: str, purpose: str, trust_record: Mapping[str, object], license_record: Mapping[str, object]) -> FinalIdentityResult:
    if purpose!=PURPOSE or not _is_digest(subject_digest):
        return _final_refusal("invalid purpose or subject digest")
    if validate_instance(dict(trust_record),"h3-b05-source-trust-root-record.v2").status!="VALID" or validate_instance(dict(license_record),"h3-b05-license-disposition-record.v2").status!="VALID":
        return _final_refusal("trust/license schema invalid")
    if trust_record.get("subject_identity_sha256")!=subject_digest or license_record.get("subject_identity_sha256")!=subject_digest or trust_record.get("purpose")!=purpose or license_record.get("purpose")!=purpose:
        return _final_refusal("trust/license subject or purpose mismatch")
    trust_digest=record_digest("trust",dict(trust_record)); license_digest=record_digest("license",dict(license_record))
    identity={"schema":"b05-admission-candidate-identity.v2","subject_identity_sha256":subject_digest,"purpose":purpose,"trust_root_record_sha256":trust_digest,"license_disposition_record_sha256":license_digest}
    if validate_instance(identity,"b05-admission-candidate-identity.v2").status!="VALID":
        return _final_refusal("final identity schema invalid")
    digest=record_digest("final_identity",identity)
    final=FinalIdentity(identity,digest,subject_digest,trust_digest,license_digest)
    return FinalIdentityResult("VALID",final,digest,subject_digest,trust_digest,license_digest)


def _final_refusal(reason: str) -> FinalIdentityResult:
    return FinalIdentityResult("REFUSED",None,None,None,None,None,_refusal("IDENTITY","CROSS_RECORD_MISMATCH",reason))


def validate_owner_attestation(attestation: Mapping[str, object], final_identity: FinalIdentity, license_digest: str) -> bool:
    value=dict(attestation)
    return (validate_instance(value,"b05-owner-attestation.v2").status=="VALID" and value.get("candidate_identity_sha256")==final_identity.candidate_identity_sha256 and value.get("purpose")==final_identity.record["purpose"] and value.get("license_disposition_record_sha256")==license_digest and value.get("status")=="APPROVED_FOR_EXACT_LOCAL_PURPOSE")


def validate_gate_set(gates: Sequence[Mapping[str, object]], final_identity: FinalIdentity) -> GateSetResult:
    if len(gates)!=4:
        return GateSetResult("INVALID",tuple(gates),{},("GATE_COUNT_INVALID",))
    by_id: dict[str,Mapping[str,object]]={}
    for gate in gates:
        if not isinstance(gate,Mapping):
            return GateSetResult("INVALID",tuple(gates),{},("GATE_RECORD_TYPE_INVALID",))
        gate_id=gate.get("gate_id")
        if gate_id not in _GATE_KEYS or gate_id in by_id:
            return GateSetResult("INVALID",tuple(gates),{},("GATE_ID_INVALID_OR_DUPLICATE",))
        if validate_instance(dict(gate),"b05-admission-gate-result.v2").status!="VALID" or set(gate.get("checks",{}))!=_GATE_KEYS[gate_id]:
            return GateSetResult("INVALID",tuple(gates),{},("GATE_SCHEMA_INVALID",))
        if gate.get("candidate_identity_sha256")!=final_identity.candidate_identity_sha256 or gate.get("purpose")!=final_identity.record["purpose"]:
            return GateSetResult("INVALID",tuple(gates),{},("GATE_IDENTITY_MISMATCH",))
        if gate.get("status")=="PASS" and any(value is not True for value in gate["checks"].values()):
            return GateSetResult("INVALID",tuple(gates),{},("GATE_PASS_WITH_FAILED_CHECK",))
        by_id[gate_id]=gate
    if set(by_id)!=set(_GATE_KEYS):
        return GateSetResult("INVALID",tuple(gates),{},("GATE_SET_INCOMPLETE",))
    digests={key:record_digest("gate_result",dict(value)) for key,value in by_id.items()}
    return GateSetResult("VALID",tuple(by_id[key] for key in _GATE_KEYS),digests)


def aggregate_admission(final_identity: FinalIdentity, gates: GateSetResult, attestation: Mapping[str, object]) -> AggregationResult:
    approved=validate_owner_attestation(attestation,final_identity,final_identity.license_disposition_record_sha256)
    # GateSetResult is a convenience dataclass, not an unforgeable trust token.
    # Re-validate its complete contents and independently recompute every edge.
    try:
        fresh=validate_gate_set(gates.results,final_identity) if isinstance(gates,GateSetResult) else GateSetResult("INVALID",(),{},("GATE_SET_TYPE_INVALID",))
        gate_set_valid=(isinstance(gates,GateSetResult) and gates.status=="VALID" and not gates.errors
            and fresh.status=="VALID" and isinstance(gates.digests,Mapping)
            and dict(gates.digests)==dict(fresh.digests)
            and set(gates.digests)==set(_GATE_KEYS))
    except (AttributeError, TypeError, ValueError):
        fresh=GateSetResult("INVALID",(),{},("GATE_SET_MALFORMED",))
        gate_set_valid=False
    admitted=gate_set_valid and all(g.get("status")=="PASS" for g in fresh.results) and approved
    digests=dict(fresh.digests) if fresh.status=="VALID" else {}
    return AggregationResult("ADMITTED" if admitted else "NOT_ADMITTED",final_identity.candidate_identity_sha256,str(final_identity.record["purpose"]),digests,record_digest("owner_attestation",dict(attestation)) if approved else None)


def _is_digest(value: str) -> bool:
    return isinstance(value,str) and len(value)==64 and all(ch in "0123456789abcdef" for ch in value)
