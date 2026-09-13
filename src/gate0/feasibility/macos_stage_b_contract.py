"""Fail-closed receipt contract for the native macOS Stage-B feasibility run.

Two receipt semantics exist and are selected *only* by exact top-level
``schema_version`` string equality.  There is deliberately no
``STAGE_B_SCHEMA_VERSION`` alias: no symbol may flip version, so no producer can
emit a v2-labelled envelope before the complete v2 validator exists.
"""
from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

STAGE_B_SCHEMA_VERSION_V1 = "stage-b-app-sandbox.v1"
STAGE_B_SCHEMA_VERSION_V2 = "stage-b-app-sandbox.v2"
WORKER_SCHEMA_VERSION_V1 = "stage-b-worker.v1"
WORKER_SCHEMA_VERSION_V2 = "stage-b-worker.v2"
STAGE_B_BACKEND_ID = "macos_app_sandbox_v1"
CERTIFIED_STAGE_A_CANDIDATE_SHA = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"

REQUIRED_FIELDS = frozenset({
    "schema_version", "status", "backend_id", "run_id",
    "certified_stage_a_candidate_sha", "bundle", "signing", "entitlements",
    "runtime_identity", "model", "ffmpeg", "filesystem", "network",
    "child_inheritance", "lifecycle", "repeatability", "prohibited_actions",
})
REQUIRED_FIELDS_V2 = REQUIRED_FIELDS | frozenset({"worker_receipt"})

_DENIAL_KEYS_V1 = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")

HOSTNAME_PROBE_KEY_V2 = "hostname_resolver_shaped"
_GENERIC_DENIAL_KEYS_V2 = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
_DENIAL_KEYS_V2 = _GENERIC_DENIAL_KEYS_V2 + (HOSTNAME_PROBE_KEY_V2,)

STAGE_VOCABULARY = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})
C12_SATISFYING_STAGES = frozenset({"RESOLVER_SUPPORT"})
V2_SCOPE_VALUES = frozenset({"SYNTHETIC_ONLY"})

# Per-row required primitives.  A v2 envelope that omits the attribution chain
# (probe execution identity, process identity, window, raw OS evidence
# reference) is not a receipt with a missing optional detail: it is a receipt
# with no attribution at all, so absence must hard-fail.
V2_REQUIRED_GENERIC_ROW_FIELDS = frozenset({
    "probe_execution_id", "attempted", "connected", "attempted_bytes",
    "transmitted_bytes", "os_permission_denied",
})
V2_REQUIRED_HOSTNAME_ROW_FIELDS = V2_REQUIRED_GENERIC_ROW_FIELDS | frozenset({
    "semantic_role", "intent_label", "process_identity", "attribution_window",
    "os_evidence_ref", "denied_stage", "target_safety_validation_ref",
})

_ENTITLEMENT_INVARIANTS = (
    ("app_sandbox", True), ("network_client", False),
    ("network_server", False), ("inherit", False),
)

# Producer-authored primitive fields for a v2 row.  No DERIVED security field
# may appear here: boundary/outcome are derived by the verifier for every row,
# generic rows included.  Re-creating the v1 composite stamping on the generic
# rows is forbidden.
V2_GENERIC_ROW_FIELDS = frozenset({
    "probe_execution_id", "attempted", "connected", "attempted_bytes",
    "transmitted_bytes", "os_permission_denied", "errno_observed",
})
V2_HOSTNAME_ROW_FIELDS = V2_GENERIC_ROW_FIELDS | frozenset({
    "semantic_role", "intent_label", "process_identity", "attribution_window",
    "os_evidence_ref", "denied_stage", "target_safety_validation_ref",
})
V2_FORBIDDEN_DERIVED_FIELDS = frozenset({
    "boundary", "outcome", "observed_stage", "os_denial_class", "stage_fidelity",
    "attribution_candidate_count", "destination_identity", "name_attribution",
    "network_authorization_closure", "target_safety_state", "c12_pass_eligible",
    "provider_identity_specific_transport_observed", "provider_identity_claim",
    "verdict",
})

_VARIANT_KEYS = frozenset({"wall_seconds", "pid", "process_id", "child_pid",
                           "cleanup_duration_milliseconds", "started_at", "finished_at"})


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name}_MUST_BE_OBJECT")
    return value


# --------------------------------------------------------------------------
# v1 semantics (unchanged)
# --------------------------------------------------------------------------

def _require_denial_probe(probe: Any, name: str) -> None:
    p = _require_mapping(probe, name)
    # Absence is not a zero-byte observation.  Never manufacture security
    # evidence from a missing field.
    if "transmitted_bytes" not in p:
        raise ValueError(f"{name}_TRANSMITTED_BYTES_NOT_OBSERVED")
    if p["transmitted_bytes"] != 0:
        raise ValueError(f"{name}_TRANSMITTED_BYTES")
    if p.get("boundary") not in {"APP_SANDBOX", "MACOS_SANDBOX"}:
        raise ValueError(f"{name}_NOT_OS_BOUNDARY_DENIAL")
    if p.get("outcome") not in {"DENIED", "BLOCKED"}:
        raise ValueError(f"{name}_NOT_DENIED")


def validate_stage_b_v1_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and return a detached v1 receipt; reject unknown security ambiguity."""
    r = _require_mapping(receipt, "receipt")
    missing = REQUIRED_FIELDS - set(r)
    if missing:
        raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(sorted(missing))}")
    if r["schema_version"] != STAGE_B_SCHEMA_VERSION_V1:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if r["backend_id"] != STAGE_B_BACKEND_ID:
        raise ValueError("INVALID_BACKEND_ID")
    if r["certified_stage_a_candidate_sha"] != CERTIFIED_STAGE_A_CANDIDATE_SHA:
        raise ValueError("INVALID_STAGE_A_CANDIDATE")
    ent = _require_mapping(r["entitlements"], "entitlements")
    for key, expected in (("app_sandbox", True), ("network_client", False), ("network_server", False), ("inherit", False)):
        if ent.get(key) is not expected:
            raise ValueError(f"INVALID_ENTITLEMENT:{key}")
    network = _require_mapping(r["network"], "network")
    probes = _require_mapping(network.get("probes"), "network_probes")
    for key in _DENIAL_KEYS_V1:
        if key not in probes:
            raise ValueError(f"MISSING_NETWORK_PROBE:{key}")
        _require_denial_probe(probes[key], key)
    fs = _require_mapping(r["filesystem"], "filesystem")
    for key in ("allow", "deny"):
        if key not in fs:
            raise ValueError(f"MISSING_FILESYSTEM_RESULT:{key}")
    if r.get("status") not in {"SUCCEEDED", "PASS"}:
        raise ValueError("RECEIPT_NOT_SUCCESSFUL")
    return copy.deepcopy(dict(r))


# --------------------------------------------------------------------------
# v2 semantics (complete; implemented before any v2 producer exists)
# --------------------------------------------------------------------------

def _reject_derived_fields(row: Mapping[str, Any], name: str) -> None:
    for field in sorted(V2_FORBIDDEN_DERIVED_FIELDS & set(row)):
        raise ValueError(f"FORBIDDEN_DERIVED_FIELD:{name}:{field}")


def _require_v2_row_fields(p: Mapping[str, Any], name: str, required: frozenset[str]) -> None:
    missing = required - set(p)
    if missing:
        raise ValueError(f"MISSING_ROW_FIELD:{name}:{','.join(sorted(missing))}")


def _require_v2_generic_row(row: Any, name: str) -> None:
    p = _require_mapping(row, name)
    _reject_derived_fields(p, name)
    unknown = set(p) - V2_GENERIC_ROW_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(unknown)))
    _require_v2_row_fields(p, name, V2_REQUIRED_GENERIC_ROW_FIELDS)
    if "transmitted_bytes" not in p:
        raise ValueError(f"{name}_TRANSMITTED_BYTES_NOT_OBSERVED")
    if p["transmitted_bytes"] != 0:
        raise ValueError(f"{name}_TRANSMITTED_BYTES")
    if p.get("connected") is not False:
        raise ValueError(f"{name}_CONNECTED_MUST_BE_FALSE")


def _require_v2_hostname_row(row: Any) -> None:
    name = HOSTNAME_PROBE_KEY_V2
    p = _require_mapping(row, name)
    _reject_derived_fields(p, name)
    unknown = set(p) - V2_HOSTNAME_ROW_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(unknown)))
    _require_v2_row_fields(p, name, V2_REQUIRED_HOSTNAME_ROW_FIELDS)
    if p.get("denied_stage") not in STAGE_VOCABULARY:
        raise ValueError("INVALID_DENIED_STAGE")
    if "transmitted_bytes" not in p:
        raise ValueError(f"{name}_TRANSMITTED_BYTES_NOT_OBSERVED")
    if p["transmitted_bytes"] != 0:
        raise ValueError(f"{name}_TRANSMITTED_BYTES")
    if p.get("connected") is not False:
        raise ValueError(f"{name}_CONNECTED_MUST_BE_FALSE")


def validate_stage_b_v2_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Complete v2 structural validation.

    There is no partial-v2 mode: a v2 envelope that is missing required v2
    fields hard-fails rather than being partially accepted.  This validator
    enforces every rule the declarative v2 schema states *structurally*:
    required sections and row fields, closed enumerations, the entitlement
    security invariants, the embedded worker-subreceipt namespace, the
    scope value, and the absence of producer-authored DERIVED fields at both
    receipt and row level.

    Row value/type parity with the declarative schema (for example non-empty
    string constraints, numeric types, and `additionalProperties: false` on
    the `network`, `probes` and `entitlements` objects) is completed in Task 5,
    which owns the finalized v2 envelope.  Until then this validator is
    strictly narrower than the schema in no respect and never accepts a
    DERIVED field or a missing required field.
    """
    r = _require_mapping(receipt, "receipt")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if r.get("backend_id") != STAGE_B_BACKEND_ID:
        raise ValueError("INVALID_BACKEND_ID")
    missing = REQUIRED_FIELDS_V2 - set(r)
    if missing:
        raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(sorted(missing))}")
    if "scope" not in r:
        raise ValueError("SCOPE_MISSING")
    if r["scope"] not in V2_SCOPE_VALUES:
        raise ValueError("INVALID_SCOPE")
    _reject_derived_fields(r, "receipt")
    if r.get("certified_stage_a_candidate_sha") != CERTIFIED_STAGE_A_CANDIDATE_SHA:
        raise ValueError("INVALID_STAGE_A_CANDIDATE")

    worker = _require_mapping(r["worker_receipt"], "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")

    ent = _require_mapping(r["entitlements"], "entitlements")
    for key, expected in _ENTITLEMENT_INVARIANTS:
        if ent.get(key) is not expected:
            raise ValueError(f"INVALID_ENTITLEMENT:{key}")

    network = _require_mapping(r["network"], "network")
    probes = _require_mapping(network.get("probes"), "network_probes")
    for key in _DENIAL_KEYS_V2:
        if key not in probes:
            raise ValueError(f"MISSING_NETWORK_PROBE:{key}")
    for key in _GENERIC_DENIAL_KEYS_V2:
        _require_v2_generic_row(probes[key], key)
    _require_v2_hostname_row(probes[HOSTNAME_PROBE_KEY_V2])
    fs = _require_mapping(r["filesystem"], "filesystem")
    for key in ("allow", "deny"):
        if key not in fs:
            raise ValueError(f"MISSING_FILESYSTEM_RESULT:{key}")
    if r.get("status") not in {"SUCCEEDED", "PASS"}:
        raise ValueError("RECEIPT_NOT_SUCCESSFUL")
    return copy.deepcopy(dict(r))


def validate_stage_b_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Dispatch on the exact ``schema_version`` string.

    No prefix matching, integer coercion, or field-presence inference: an
    unrecognised version is a hard failure rather than a v1 fallback.
    """
    r = _require_mapping(receipt, "receipt")
    version = r.get("schema_version")
    if version == STAGE_B_SCHEMA_VERSION_V1:
        return validate_stage_b_v1_receipt(r)
    if version == STAGE_B_SCHEMA_VERSION_V2:
        return validate_stage_b_v2_receipt(r)
    raise ValueError("INVALID_SCHEMA_VERSION")


# --------------------------------------------------------------------------
# v1 comparison
# --------------------------------------------------------------------------

def _stable(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _stable(v) for k, v in sorted(value.items()) if k not in _VARIANT_KEYS}
    if isinstance(value, list):
        return [_stable(v) for v in value]
    return value


def compare_stage_b_receipts(first: Mapping[str, Any], second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Compare repeat runs while ignoring only explicitly run-variant measurements."""
    validate_stage_b_v1_receipt(first)
    validate_stage_b_v1_receipt(second)
    a, b = _stable(first), _stable(second)
    if a == b:
        return True, None
    keys = sorted(set(a) | set(b))
    for key in keys:
        if a.get(key) != b.get(key):
            return False, key
    return False, "receipt"


# --------------------------------------------------------------------------
# v2 comparison
# --------------------------------------------------------------------------

_DYNAMIC_PORT_KEYS = frozenset({"loopback_port", "proxy_port", "port"})


def _v2_projection(value: Any) -> Any:
    """OBSERVATION + DECLARED projection of a v2 receipt.

    DERIVED fields are excluded because they are recomputed, never compared;
    run-variant measurements and dynamically assigned listener ports are
    normalised rather than treated as identity-bearing.
    """
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, val in sorted(value.items()):
            if key in _VARIANT_KEYS or key in V2_FORBIDDEN_DERIVED_FIELDS:
                continue
            out[key] = "<dynamic>" if key in _DYNAMIC_PORT_KEYS else _v2_projection(val)
        return out
    if isinstance(value, list):
        return [_v2_projection(v) for v in value]
    return value


def compare_stage_b_v2_receipts(first: Mapping[str, Any], second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Compare two v2 repeat receipts over their OBSERVATION + DECLARED projection."""
    validate_stage_b_v2_receipt(first)
    validate_stage_b_v2_receipt(second)
    a, b = _v2_projection(first), _v2_projection(second)
    if a == b:
        return True, None
    for key in sorted(set(a) | set(b)):
        if a.get(key) != b.get(key):
            return False, key
    return False, "receipt"
