"""Fail-closed receipt contract for the native macOS Stage-B feasibility run."""
from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

STAGE_B_SCHEMA_VERSION = "stage-b-app-sandbox.v1"
STAGE_B_BACKEND_ID = "macos_app_sandbox_v1"
CERTIFIED_STAGE_A_CANDIDATE_SHA = "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428"

REQUIRED_FIELDS = frozenset({
    "schema_version", "status", "backend_id", "run_id",
    "certified_stage_a_candidate_sha", "bundle", "signing", "entitlements",
    "runtime_identity", "model", "ffmpeg", "filesystem", "network",
    "child_inheritance", "lifecycle", "repeatability", "prohibited_actions",
})
_DENIAL_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")
_VARIANT_KEYS = frozenset({"wall_seconds", "pid", "process_id", "child_pid",
                           "cleanup_duration_milliseconds", "started_at", "finished_at"})


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name}_MUST_BE_OBJECT")
    return value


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


def validate_stage_b_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and return a detached receipt; reject unknown security ambiguity."""
    r = _require_mapping(receipt, "receipt")
    missing = REQUIRED_FIELDS - set(r)
    if missing:
        raise ValueError(f"MISSING_REQUIRED_FIELDS:{','.join(sorted(missing))}")
    if r["schema_version"] != STAGE_B_SCHEMA_VERSION:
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
    for key in _DENIAL_KEYS:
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


def _stable(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _stable(v) for k, v in sorted(value.items()) if k not in _VARIANT_KEYS}
    if isinstance(value, list):
        return [_stable(v) for v in value]
    return value


def compare_stage_b_receipts(first: Mapping[str, Any], second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Compare repeat runs while ignoring only explicitly run-variant measurements."""
    validate_stage_b_receipt(first)
    validate_stage_b_receipt(second)
    a, b = _stable(first), _stable(second)
    if a == b:
        return True, None
    keys = sorted(set(a) | set(b))
    for key in keys:
        if a.get(key) != b.get(key):
            return False, key
    return False, "receipt"
