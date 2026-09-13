#!/usr/bin/env python3
"""Fail-closed verifier for the synthetic macOS Stage-B receipt.

This verifier intentionally does not perform an App Sandbox experiment.  It
only accepts an already-produced, synthetic receipt whose signing and OS
boundary denial evidence are explicit.  Missing evidence is a hard failure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Mapping

from gate0.feasibility.macos_stage_b_contract import (
    compare_stage_b_receipts,
    validate_stage_b_receipt,
)

PROBES = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")
PROHIBITED = ("protected_media", "provider_cloud", "mps_cuda", "issue17", "gate_promotion", "model_mutation", "network_extension", "system_filtering")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label}_MUST_BE_OBJECT")
    return value


def _nonempty(value: Any, label: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}_MISSING")


def _verify_security_evidence(receipt: Mapping[str, Any], *, synthetic_only: bool) -> None:
    if synthetic_only and receipt.get("scope") not in (None, "SYNTHETIC_ONLY"):
        raise ValueError("NON_SYNTHETIC_SCOPE")

    signing = _mapping(receipt.get("signing"), "signing")
    # A bundle can be present without being signed.  Never infer a signature
    # from a path, identity, or codesign output string.
    if signing.get("signature_status") != "VALID":
        raise ValueError("SIGNATURE_NOT_VALID")
    _nonempty(signing.get("identity"), "SIGNING_IDENTITY")
    _nonempty(signing.get("designated_requirement"), "DESIGNATED_REQUIREMENT")

    bundle = _mapping(receipt.get("bundle"), "bundle")
    if bundle.get("app_sandbox") is not True:
        raise ValueError("APP_SANDBOX_NOT_ATTESTED")

    network = _mapping(receipt.get("network"), "network")
    probes = _mapping(network.get("probes"), "network_probes")
    for name in PROBES:
        probe = _mapping(probes.get(name), name)
        if probe.get("boundary") not in {"APP_SANDBOX", "MACOS_SANDBOX"}:
            raise ValueError(f"{name}_NOT_OS_BOUNDARY_DENIAL")
        if probe.get("outcome") not in {"DENIED", "BLOCKED"}:
            raise ValueError(f"{name}_DENIAL_MISSING")
        if probe.get("transmitted_bytes") != 0:
            raise ValueError(f"{name}_TRANSMITTED_BYTES")

    filesystem = _mapping(receipt.get("filesystem"), "filesystem")
    deny = filesystem.get("deny")
    if isinstance(deny, str):
        raise ValueError("FILESYSTEM_DENIAL_EVIDENCE_MISSING")
    deny = _mapping(deny, "filesystem_deny")
    if deny.get("boundary") not in {"APP_SANDBOX", "MACOS_SANDBOX"}:
        raise ValueError("FILESYSTEM_DENIAL_NOT_OS_BOUNDARY")
    if deny.get("outcome") not in {"DENIED", "BLOCKED"}:
        raise ValueError("FILESYSTEM_DENIAL_EVIDENCE_MISSING")

    # Lifecycle closure is an evidence claim, not an inferred property of a
    # successful process exit.  Require explicit controller observations.
    lifecycle = _mapping(receipt.get("lifecycle"), "lifecycle")
    if lifecycle.get("no_orphaned_children") is not True:
        raise ValueError("ORPHAN_CHILD_EVIDENCE_MISSING")
    if lifecycle.get("exit_status") != 0 or lifecycle.get("termination_reason") != "completed" or lifecycle.get("post_cleanup_alive") is not False:
        raise ValueError("LIFECYCLE_COMPLETION_EVIDENCE_MISSING")
    child = _mapping(receipt.get("child_inheritance"), "child_inheritance")
    if child.get("observed") is not True or child.get("boundary") != "APP_SANDBOX":
        raise ValueError("CHILD_INHERITANCE_EVIDENCE_MISSING")
    prohibited = _mapping(receipt.get("prohibited_actions"), "prohibited_actions")
    for key in PROHIBITED:
        if prohibited.get(key) is not False:
            raise ValueError(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")
    repeatability = _mapping(receipt.get("repeatability"), "repeatability")
    for key in ("app_digest", "signature_identity", "entitlements_digest"):
        _nonempty(repeatability.get(key), f"REPEATABILITY_{key.upper()}")


def verify_receipt(receipt: Mapping[str, Any], *, synthetic_only: bool = True) -> dict[str, Any]:
    validated = validate_stage_b_receipt(receipt)
    _verify_security_evidence(validated, synthetic_only=synthetic_only)
    return {"status": "PASS", "run_id": validated["run_id"], "synthetic_only": synthetic_only}


def _read(path: Path) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"RECEIPT_READ_FAILED:{path}") from exc
    return _mapping(value, "receipt")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--repeat-receipt", type=Path)
    parser.add_argument("--allow-real", action="store_true", help="disable synthetic-only scope check")
    args = parser.parse_args(argv)
    try:
        first = _read(args.receipt)
        result = verify_receipt(first, synthetic_only=not args.allow_real)
        if args.repeat_receipt:
            second = _read(args.repeat_receipt)
            verify_receipt(second, synthetic_only=not args.allow_real)
            equal, reason = compare_stage_b_receipts(first, second)
            if not equal:
                raise ValueError(f"REPEATABILITY_MISMATCH:{reason}")
        print(json.dumps(result, sort_keys=True))
        return 0
    except (ValueError, OSError) as exc:
        print(f"BLOCKED:{exc}", file=sys.stderr)
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
