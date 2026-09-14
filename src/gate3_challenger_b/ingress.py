"""Dependency-safe enforcement of the M-8 constrained ingress field class."""
from __future__ import annotations

METHOD_KINDS = {"deterministic", "model_scored", "human_judged"}
PROVIDER_STATUSES = {"SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "ESCALATED"}


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonempty_string(value) -> bool:
    return isinstance(value, str) and bool(value)


def validate_m8_constraints(raw: dict) -> list[str]:
    """Return deterministic errors; malformed fields never raise TypeError."""
    errors: list[str] = []
    start = raw.get("start")
    end = raw.get("end")
    if not _is_int(start):
        errors.append("START_NOT_INTEGER")
    if not _is_int(end):
        errors.append("END_NOT_INTEGER")
    refs = raw.get("evidence_assertion_refs")
    if not isinstance(refs, list):
        errors.append("EVIDENCE_ASSERTION_REFS_NOT_LIST")
    else:
        for i, ref in enumerate(refs):
            if not isinstance(ref, str):
                errors.append(f"EVIDENCE_ASSERTION_REF_NOT_STRING:{i}")
    if "provider_status" in raw:
        provider_status = raw.get("provider_status")
        if provider_status is None:
            errors.append("PROVIDER_STATUS_NULL")
        elif provider_status not in PROVIDER_STATUSES:
            errors.append("PROVIDER_STATUS_INVALID")
    if "config_digest" in raw and not isinstance(raw.get("config_digest"), str):
        errors.append("CONFIG_DIGEST_NOT_STRING")
    provenance = raw.get("invocation_provenance")
    if provenance is not None:
        if not isinstance(provenance, dict):
            errors.append("INVOCATION_PROVENANCE_NOT_OBJECT")
        else:
            method_kind = provenance.get("method_kind")
            if method_kind not in METHOD_KINDS:
                if method_kind is None:
                    errors.append("INVOCATION_PROVENANCE_METHOD_KIND_INVALID")
                else:
                    errors.append("INVOCATION_METHOD_KIND_INVALID")
            for field in ("tool", "derivation", "config_digest"):
                if not _nonempty_string(provenance.get(field)):
                    errors.append(f"INVOCATION_PROVENANCE_{field.upper()}_INVALID")
    return errors
