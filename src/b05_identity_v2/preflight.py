"""Typed local-input preflight contracts; no canonical execution dispatcher."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .schema_validation import validate_instance
from .types import PURPOSE
from .records import _refusal

@dataclass(frozen=True)
class T5PreflightResult:
    status: str
    candidate_identity_sha256: str
    purpose: str
    aggregation: object | None = None
    dispatch_performed: bool = False


def refuse_pre_identity(stage: str, refusal_code: str, details: Mapping[str, object]) -> dict[str, object]:
    allowed={"PROCESSOR_BINDING_CHECK_FAILED","MANIFEST_V2_CHECK_FAILED","SOURCE_TRUST_CHECK_FAILED","LICENSE_USE_CHECK_FAILED","REQUIRED_EVIDENCE_NOT_OBSERVED","INPUT_UNRESOLVED","STRICT_JSON_INVALID","SCHEMA_INVALID","CROSS_RECORD_MISMATCH"}
    if refusal_code not in allowed or stage not in {"PROCESSOR_BINDING","MANIFEST_V2","SOURCE_TRUST","LICENSE_USE","IDENTITY","PREFLIGHT"}:
        raise ValueError("unknown pre-identity refusal stage/code")
    reason=details.get("reason")
    if not isinstance(reason,str) or not reason:
        raise ValueError("refusal details require one stable reason")
    return _refusal(stage,refusal_code,reason)


def preflight_t4(inputs: object) -> dict[str, object]:
    # Manifest-v2 has not frozen a verifier result schema/version at this boundary.
    return refuse_pre_identity("MANIFEST_V2","REQUIRED_EVIDENCE_NOT_OBSERVED",{"reason":"ManifestVerifierResultV2 contract is NOT_OBSERVED"})


def preflight_t5(request: object) -> T5PreflightResult | dict[str, object]:
    if isinstance(request,dict) and request.get("schema")=="b05-pre-identity-refusal.v2" and request.get("status")=="REFUSED":
        return request
    if not isinstance(request,dict):
        return refuse_pre_identity("PREFLIGHT","SCHEMA_INVALID",{"reason":"identity-bound admission request required"})
    identity=request.get("candidate_identity_sha256")
    purpose=request.get("purpose")
    if not isinstance(identity,str) or len(identity)!=64 or any(c not in "0123456789abcdef" for c in identity) or purpose!=PURPOSE:
        return refuse_pre_identity("PREFLIGHT","SCHEMA_INVALID",{"reason":"request identity or purpose invalid"})
    if request.get("schema")!="b05-admission-request.v2":
        return refuse_pre_identity("PREFLIGHT","SCHEMA_INVALID",{"reason":"unsupported T5 request version"})
    valid=validate_instance(request,"b05-admission-request.v2").status=="VALID"
    if not valid:
        return refuse_pre_identity("PREFLIGHT","SCHEMA_INVALID",{"reason":"identity-bound request schema invalid"})
    # Presence of hashes alone cannot prove the independently validated gates/attestation.
    return T5PreflightResult("NOT_ADMITTED",identity,purpose,None,False)
