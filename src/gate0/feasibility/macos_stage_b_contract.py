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

from gate0.feasibility.macos_stage_b_v3_schema import (
    ASSERTED_STAGE_VOCABULARY,
    C4_PID_FIELDS,
    EXECUTION_MODES,
    STAGE_A_ALLOWED_WHEN_NOT_PERFORMED,
    V3_ENVIRONMENT_FIELDS,
    V3_FILESYSTEM_OPERATION_FIELDS,
    V3_PROHIBITED_ACTIONS,
    V3_WORKER_REQUIRED_FIELDS,
)

STAGE_B_SCHEMA_VERSION_V1 = "stage-b-app-sandbox.v1"
STAGE_B_SCHEMA_VERSION_V2 = "stage-b-app-sandbox.v2"
WORKER_SCHEMA_VERSION_V1 = "stage-b-worker.v1"
WORKER_SCHEMA_VERSION_V2 = "stage-b-worker.v2"
# v3 discriminators.  Additive only: v1/v2 strings above are byte-identical and
# no alias may select between versions.
STAGE_B_SCHEMA_VERSION_V3 = "stage-b-app-sandbox.v3"
WORKER_SCHEMA_VERSION_V3 = "stage-b-worker.v3"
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
HOSTNAME_SEMANTIC_ROLE_V2 = "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH"

# Declarative object closure for the v2 security-critical subobjects.  The
# declarative schema sets `additionalProperties: false` on each of these, so a
# producer that smuggles in an unregistered key must fail in code as well.
V2_NETWORK_FIELDS = frozenset({"probes"})
V2_PROBES_FIELDS = frozenset(_DENIAL_KEYS_V2)
V2_ENTITLEMENT_FIELDS = frozenset({
    "app_sandbox", "network_client", "network_server", "inherit",
    "inventory_complete", "temporary_exceptions",
})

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

# ---------------------------------------------------------------------------
# v3 environment rule sets (plan Task 1 / R3-6).
#
# The v2 allowlist is the frozen historical baseline.  The v3 rule sets are
# *derived from* it and never mutate it: ``ENVIRONMENT_ALLOWLIST_V3`` is
# ``ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}`` and
# ``ALLOWED_ENVIRONMENT_KEYS_V2`` itself is unchanged by any v3 addition.
# ---------------------------------------------------------------------------
ALLOWED_ENVIRONMENT_KEYS_V2 = frozenset({
    "PATH", "VIRTUAL_ENV", "PYTHONNOUSERSITE", "PYTHONPATH", "HF_HUB_OFFLINE",
    "TRANSFORMERS_OFFLINE", "PYTHONDONTWRITEBYTECODE", "TOKENIZERS_PARALLELISM",
    "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "XDG_CACHE_HOME", "HF_HOME", "TMPDIR", "VIP_STAGE_B_RUN_ID"})
ENVIRONMENT_ALLOWLIST_V3 = ALLOWED_ENVIRONMENT_KEYS_V2 | {"PYTHONSAFEPATH"}
PROHIBITED_ENV_PROXY_KEYS_V3 = frozenset({
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy",
    "NO_PROXY", "no_proxy", "FTP_PROXY", "ftp_proxy", "SOCKS_PROXY", "socks_proxy"})
PROHIBITED_ENV_CREDENTIAL_KEYS_V3 = frozenset({
    "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY",
    "TWELVELABS_API_KEY", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AZURE_OPENAI_API_KEY"})
ENVIRONMENT_RUN_VARIANT_KEYS_V3 = frozenset({"XDG_CACHE_HOME", "HF_HOME", "TMPDIR"})

_VARIANT_KEYS = frozenset({"wall_seconds", "pid", "process_id", "child_pid",
                           "cleanup_duration_milliseconds", "started_at", "finished_at"})


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name}_MUST_BE_OBJECT")
    return value


def _require_non_empty_string(value: Any, code: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(code)


def _require_boolean(value: Any, code: str) -> None:
    # bool is an int subclass, so the boolean and integer checks are deliberately
    # separate rather than one numeric isinstance test.
    if not isinstance(value, bool):
        raise ValueError(code)


def _require_integer(value: Any, code: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(code)


def _require_integer_or_null(value: Any, code: str) -> None:
    if value is None:
        return
    _require_integer(value, code)


def _require_attempted_bytes(value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("INVALID_ATTEMPTED_BYTES")


def _require_transmitted_bytes(p: Mapping[str, Any], name: str) -> None:
    # Absence is not a zero-byte observation.  Never manufacture security
    # evidence from a missing field.
    if "transmitted_bytes" not in p:
        raise ValueError(f"{name}_TRANSMITTED_BYTES_NOT_OBSERVED")
    value = p["transmitted_bytes"]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("INVALID_TRANSMITTED_BYTES")
    if value != 0:
        raise ValueError(f"{name}_TRANSMITTED_BYTES")


def _reject_unknown_fields(value: Mapping[str, Any], allowed: frozenset[str], name: str) -> None:
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"UNKNOWN_FIELD:{name}:" + ",".join(sorted(unknown)))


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
    _reject_unknown_fields(p, V2_GENERIC_ROW_FIELDS, name)
    # The byte count owns its own absence code so a missing measurement is
    # always reported as NOT_OBSERVED rather than as a generic missing field.
    _require_transmitted_bytes(p, name)
    _require_v2_row_fields(p, name, V2_REQUIRED_GENERIC_ROW_FIELDS)
    _require_non_empty_string(p["probe_execution_id"], "INVALID_PROBE_EXECUTION_ID")
    _require_boolean(p["attempted"], "INVALID_ATTEMPTED")
    _require_boolean(p["connected"], "INVALID_CONNECTED")
    _require_attempted_bytes(p["attempted_bytes"])
    _require_boolean(p["os_permission_denied"], "INVALID_OS_PERMISSION_DENIED")
    if "errno_observed" in p:
        _require_integer_or_null(p["errno_observed"], "INVALID_ERRNO_OBSERVED")
    if p["connected"] is not False:
        raise ValueError(f"{name}_CONNECTED_MUST_BE_FALSE")


def _require_v2_hostname_row(row: Any) -> None:
    name = HOSTNAME_PROBE_KEY_V2
    p = _require_mapping(row, name)
    _reject_derived_fields(p, name)
    _reject_unknown_fields(p, V2_HOSTNAME_ROW_FIELDS, name)
    _require_transmitted_bytes(p, name)
    _require_v2_row_fields(p, name, V2_REQUIRED_HOSTNAME_ROW_FIELDS)
    _require_non_empty_string(p["probe_execution_id"], "INVALID_PROBE_EXECUTION_ID")
    _require_boolean(p["attempted"], "INVALID_ATTEMPTED")
    _require_boolean(p["connected"], "INVALID_CONNECTED")
    _require_attempted_bytes(p["attempted_bytes"])
    _require_boolean(p["os_permission_denied"], "INVALID_OS_PERMISSION_DENIED")
    if "errno_observed" in p:
        _require_integer_or_null(p["errno_observed"], "INVALID_ERRNO_OBSERVED")
    _require_non_empty_string(p["intent_label"], "INVALID_INTENT_LABEL")
    _require_non_empty_string(p["os_evidence_ref"], "INVALID_OS_EVIDENCE_REF")
    _require_non_empty_string(p["target_safety_validation_ref"],
                              "INVALID_TARGET_SAFETY_VALIDATION_REF")
    if p["semantic_role"] != HOSTNAME_SEMANTIC_ROLE_V2:
        raise ValueError("INVALID_SEMANTIC_ROLE")
    _require_integer_or_null(p["process_identity"], "INVALID_PROCESS_IDENTITY")
    _require_mapping(p["attribution_window"], "attribution_window")
    if not isinstance(p.get("denied_stage"), str) or p["denied_stage"] not in STAGE_VOCABULARY:
        raise ValueError("INVALID_DENIED_STAGE")
    if p["connected"] is not False:
        raise ValueError(f"{name}_CONNECTED_MUST_BE_FALSE")


V2_OBJECT_SECTIONS = (
    "runtime_identity", "model", "ffmpeg", "child_inheritance", "lifecycle",
    "repeatability", "prohibited_actions",
)


def validate_stage_b_v2_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Complete v2 structural validation.

    There is no partial-v2 mode: a v2 envelope that is missing required v2
    fields hard-fails rather than being partially accepted.  This validator
    enforces every rule the declarative v2 schema states: required sections and
    row fields, closed enumerations, non-empty string and primitive-type rules,
    the entitlement security invariants and object closure, the embedded
    worker-subreceipt namespace, the scope value, and the absence of
    producer-authored DERIVED fields at both receipt and row level.

    Row value/type parity with the declarative schema (non-empty string
    constraints, numeric and boolean types, integer-or-null ``errno_observed``,
    and `additionalProperties: false` on the `network`, `probes` and
    `entitlements` objects) is completed here by Task 5, which owns the
    finalized v2 envelope.  No rule is ever relaxed: a DERIVED field or a
    missing required field still hard-fails.
    """
    r = _require_mapping(receipt, "receipt")
    if r.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if r.get("backend_id") != STAGE_B_BACKEND_ID:
        raise ValueError("INVALID_BACKEND_ID")
    missing = REQUIRED_FIELDS_V2 - set(r)
    if missing:
        raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(sorted(missing))}")
    _require_non_empty_string(r["run_id"], "INVALID_RUN_ID")
    if "scope" not in r:
        raise ValueError("SCOPE_MISSING")
    if not isinstance(r["scope"], str) or r["scope"] not in V2_SCOPE_VALUES:
        raise ValueError("INVALID_SCOPE")
    _reject_derived_fields(r, "receipt")
    if r.get("certified_stage_a_candidate_sha") != CERTIFIED_STAGE_A_CANDIDATE_SHA:
        raise ValueError("INVALID_STAGE_A_CANDIDATE")

    worker = _require_mapping(r["worker_receipt"], "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V2:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")

    # C1: signed App Sandbox identity is attested, not merely present as an
    # empty section.  An empty bundle/signing object is absence of attestation.
    bundle = _require_mapping(r["bundle"], "bundle")
    if bundle.get("app_sandbox") is not True:
        raise ValueError("INVALID_BUNDLE_ATTESTATION")
    signing = _require_mapping(r["signing"], "signing")
    if signing.get("signature_status") != "VALID":
        raise ValueError("INVALID_SIGNING_ATTESTATION")
    _require_non_empty_string(signing.get("identity"), "INVALID_SIGNING_IDENTITY")
    _require_non_empty_string(signing.get("designated_requirement"),
                              "INVALID_DESIGNATED_REQUIREMENT")

    # Every section the declarative schema types as an object must really be an
    # object; code may not be more permissive than the schema it mirrors.
    for section in V2_OBJECT_SECTIONS:
        _require_mapping(r[section], section)

    ent = _require_mapping(r["entitlements"], "entitlements")
    _reject_unknown_fields(ent, V2_ENTITLEMENT_FIELDS, "entitlements")
    for key, expected in _ENTITLEMENT_INVARIANTS:
        if ent.get(key) is not expected:
            raise ValueError(f"INVALID_ENTITLEMENT:{key}")
    if "inventory_complete" in ent and not isinstance(ent["inventory_complete"], bool):
        raise ValueError("INVALID_INVENTORY_COMPLETE")
    if "temporary_exceptions" in ent:
        exceptions = ent["temporary_exceptions"]
        if not isinstance(exceptions, (list, tuple)) or not all(
                isinstance(item, str) for item in exceptions):
            raise ValueError("INVALID_TEMPORARY_EXCEPTIONS")

    network = _require_mapping(r["network"], "network")
    _reject_unknown_fields(network, V2_NETWORK_FIELDS, "network")
    probes = _require_mapping(network.get("probes"), "network_probes")
    _reject_unknown_fields(probes, V2_PROBES_FIELDS, "network_probes")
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
    if not isinstance(r.get("status"), str) or r["status"] not in {"SUCCEEDED", "PASS"}:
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


def _v2_projection(value: Any, *, ban_derived: bool = False) -> Any:
    """OBSERVATION + DECLARED projection of a v2 receipt.

    DERIVED names are dropped only where they would be producer-authored
    *conclusions*: at the receipt top level and inside a probe row.  Names such
    as ``child_inheritance.boundary`` and ``filesystem.*.outcome`` are worker
    OBSERVATIONs copied verbatim by the assembler, so they are retained and
    compared; dropping them at any depth would silently hide divergence.
    Run-variant measurements and dynamically assigned listener ports are
    normalised rather than treated as identity-bearing.
    """
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, val in sorted(value.items()):
            if key in _VARIANT_KEYS:
                continue
            if ban_derived and key in V2_FORBIDDEN_DERIVED_FIELDS:
                continue
            if key == "probes" and isinstance(val, Mapping):
                out[key] = {probe: _v2_projection(row, ban_derived=True)
                            for probe, row in sorted(val.items())}
            else:
                out[key] = "<dynamic>" if key in _DYNAMIC_PORT_KEYS else _v2_projection(val)
        return out
    if isinstance(value, list):
        return [_v2_projection(v, ban_derived=ban_derived) for v in value]
    return value


def compare_stage_b_v2_receipts(first: Mapping[str, Any], second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Compare two v2 repeat receipts over their OBSERVATION + DECLARED projection."""
    validate_stage_b_v2_receipt(first)
    validate_stage_b_v2_receipt(second)
    a, b = _v2_projection(first, ban_derived=True), _v2_projection(second, ban_derived=True)
    if a == b:
        return True, None
    for key in sorted(set(a) | set(b)):
        if a.get(key) != b.get(key):
            return False, key
    return False, "receipt"


# ===========================================================================
# v3 receipt validation (plan Task 2).
#
# Additive: no v1/v2 symbol above is modified.  The v3 validator is a *structural*
# gate only -- it admits or rejects the envelope shape and bans producer-authored
# DERIVED fields.  It derives no verdict and grants no certification.
# ===========================================================================
V3_FORBIDDEN_DERIVED_FIELDS = frozenset({
    "environment_sanitation_state", "c4_state", "boundary", "outcome", "closure_state",
    "prohibited_actions_closure", "observed_stage", "stage_fidelity", "verdict",
    "c12_pass_eligible", "target_safety_state"})
V3_FORBIDDEN_C4_FIELDS = frozenset({"observed", "boundary", "evidence"})
# Derived fields that must never be authored inside a typed filesystem operation.
V3_FORBIDDEN_FILESYSTEM_FIELDS = frozenset({"outcome", "closure_state"})


def _require_v3_mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label.upper()}_MUST_BE_OBJECT")
    return value


def _reject_derived_fields_v3(node: Mapping[str, Any], where: str) -> None:
    for key in sorted(V3_FORBIDDEN_DERIVED_FIELDS):
        if key in node:
            raise ValueError(f"FORBIDDEN_DERIVED_FIELD:{where}:{key}")


def _validate_v3_c4(child: Any) -> None:
    child = _require_v3_mapping(child, "child_inheritance")
    for key in sorted(V3_FORBIDDEN_C4_FIELDS):
        if key in child:
            raise ValueError(f"FORBIDDEN_DERIVED_FIELD:child_inheritance:{key}")
    for field in C4_PID_FIELDS:
        value = child.get(field)
        # bool is an int subclass: reject it explicitly so True is never a PID.
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"C4_PRIMITIVE_MISSING:{field}")
    execution_id = child.get("probe_execution_id")
    if not isinstance(execution_id, str) or not execution_id:
        raise ValueError("C4_PRIMITIVE_MISSING:probe_execution_id")


def _validate_v3_environment(env: Any) -> None:
    env = _require_v3_mapping(env, "environment")
    unknown = set(env) - V3_ENVIRONMENT_FIELDS
    if unknown:
        raise ValueError("UNKNOWN_FIELD:environment:" + sorted(unknown)[0])
    keys, values = env.get("keys"), env.get("values")
    if not isinstance(keys, list) or not isinstance(values, Mapping):
        raise ValueError("ENVIRONMENT_EVIDENCE_NOT_OBSERVED")
    if env.get("key_count") != len(keys) or set(values) != set(keys):
        raise ValueError("ENVIRONMENT_EVIDENCE_NOT_OBSERVED")


def _validate_v3_filesystem(fs: Any) -> None:
    fs = _require_v3_mapping(fs, "filesystem")
    ops = fs.get("operations")
    if not isinstance(ops, list) or not ops:
        raise ValueError("FILESYSTEM_NOT_TYPED_PRIMITIVES")
    for op in ops:
        op = _require_v3_mapping(op, "filesystem.operation")
        # A producer-authored outcome/closure is a DERIVED conclusion: reject it
        # with the derived-field code before the generic unknown-field check.
        for key in sorted(V3_FORBIDDEN_FILESYSTEM_FIELDS):
            if key in op:
                raise ValueError(f"FORBIDDEN_DERIVED_FIELD:filesystem:{key}")
        unknown = set(op) - V3_FILESYSTEM_OPERATION_FIELDS
        if unknown:
            raise ValueError("UNKNOWN_FIELD:filesystem:" + sorted(unknown)[0])


def _validate_v3_prohibited(pa: Any) -> None:
    pa = _require_v3_mapping(pa, "prohibited_actions")
    for key in V3_PROHIBITED_ACTIONS:
        if key not in pa:
            raise ValueError(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")
        if not isinstance(pa[key], bool):
            raise ValueError(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")


def _validate_v3_stage_a(stage_a: Any, mode: str) -> None:
    stage_a = _require_v3_mapping(stage_a, "stage_a")
    if stage_a.get("execution_state") != "NOT_PERFORMED":
        return
    for key in sorted(stage_a):
        if key not in STAGE_A_ALLOWED_WHEN_NOT_PERFORMED:
            raise ValueError(f"STAGE_A_FORBIDDEN_FIELD_NOT_PERFORMED:{key}")


def validate_stage_b_v3_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a v3 envelope's structure, closures and derived-field bans."""
    if not isinstance(receipt, Mapping):
        raise ValueError("INVALID_RECEIPT:NOT_OBJECT")
    if receipt.get("schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_SCHEMA_VERSION")
    _reject_derived_fields_v3(receipt, "receipt")
    worker = _require_v3_mapping(receipt.get("worker_receipt"), "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        raise ValueError("INVALID_WORKER_SCHEMA_VERSION")
    for field in sorted(V3_WORKER_REQUIRED_FIELDS):
        if field not in worker:
            raise ValueError(f"WORKER_REQUIRED_FIELD_MISSING:{field}")
    if worker.get("execution_mode") not in EXECUTION_MODES:
        raise ValueError(f"INVALID_EXECUTION_MODE:{worker.get('execution_mode')!r}")
    if worker.get("asserted_stage") not in ASSERTED_STAGE_VOCABULARY:
        raise ValueError(f"INVALID_ASSERTED_STAGE:{worker.get('asserted_stage')!r}")
    _validate_v3_c4(worker["child_inheritance"])
    _validate_v3_environment(worker["environment"])
    _validate_v3_filesystem(worker["filesystem"])
    _validate_v3_prohibited(receipt.get("prohibited_actions"))
    _validate_v3_stage_a(worker["stage_a"], worker["execution_mode"])
    return dict(receipt)


# ---------------------------------------------------------------------------
# v3 repeatability (plan Task 17).
#
# ONLY the explicitly run-variant surface is normalized: dynamic PIDs, dynamic
# listener ports, monotonic/wall timestamps, the census observation digest (which
# is derived from the dynamic worker PID), and the three environment keys whose
# values legitimately track the run root.  Everything else -- execution mode,
# source identity, the census CONTENT, typed filesystem primitives, the
# attestation digest -- must compare exactly, so normalizing can never hide a
# real divergence.
# ---------------------------------------------------------------------------
_V3_RUN_VARIANT_KEYS = frozenset({
    "worker_pid", "probe_parent_pid", "probe_child_pid", "child_pid", "probeChildPID",
    "process_identity", "loopback_port", "proxy_port",
    "started_monotonic_ns", "finished_monotonic_ns",
    "cleanup_duration_milliseconds", "started_at", "finished_at",
    "observation_digest",
})
_V3_RUN_VARIANT_PLACEHOLDER = "<RUN_VARIANT>"


def _v3_projection(value: Any) -> Any:
    if isinstance(value, Mapping):
        projected: dict[Any, Any] = {}
        for key, item in value.items():
            if key in _V3_RUN_VARIANT_KEYS:
                projected[key] = _V3_RUN_VARIANT_PLACEHOLDER
            elif key == "values" and isinstance(item, Mapping):
                projected[key] = {
                    name: (_V3_RUN_VARIANT_PLACEHOLDER
                           if name in ENVIRONMENT_RUN_VARIANT_KEYS_V3 else entry)
                    for name, entry in item.items()}
            else:
                projected[key] = _v3_projection(item)
        return projected
    if isinstance(value, list):
        return [_v3_projection(entry) for entry in value]
    return value


def compare_stage_b_v3_receipts(first: Mapping[str, Any],
                               second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Compare two v3 repeat receipts over the run-variant-normalized projection."""
    validate_stage_b_v3_receipt(first)
    validate_stage_b_v3_receipt(second)
    a, b = _v3_projection(first), _v3_projection(second)
    if a == b:
        return True, None
    for key in sorted(set(a) | set(b), key=str):
        if a.get(key) != b.get(key):
            return False, str(key)
    return False, "receipt"
