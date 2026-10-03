#!/usr/bin/env python3
"""Offline, fail-closed producer of the Stage-B target-safety validation ATTEMPT.

This script is deliberately network-free: it imports no networking module, opens
no socket, and runs no subprocess.  It inspects only local, offline-inspectable
evidence (the target literal and class, the optional probe call site, the static
host file, the optional run configuration, and the optional signed entitlement
inventory) and writes a *validation-attempt* artifact.

The artifact is never a positive validation: its ``artifact_role`` is
``VALIDATION_ATTEMPT``, its name ends in ``.target-safety-validation-attempt.json``,
and ``C07_entitlement_inventory`` is ``NOT_OBSERVED``
(``SIGNED_BUNDLE_NOT_PRESENT``) unless a signed inventory is supplied.  Selecting
an RFC 6761 ``.invalid`` literal records a ``TARGET_CANDIDATE_SELECTED`` value,
not a validated or approved target.

If any check cannot be computed, or the assembled artifact fails structural
validation, the script exits non-zero and writes nothing.
"""
from __future__ import annotations

import argparse
import json
import plistlib
import sys
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from gate0.canonical_json import canonical_text  # noqa: E402
from gate0.feasibility.macos_stage_b_contract import STAGE_B_SCHEMA_VERSION_V2  # noqa: E402
from gate0.feasibility.macos_stage_b_target_safety import (  # noqa: E402
    TARGET_SAFETY_ARTIFACT_ROLE,
    TARGET_SAFETY_ARTIFACT_SCHEMA,
    TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_MAX_WINDOW_SECONDS,
    TARGET_SAFETY_RULESET,
    TARGET_SAFETY_RULESET_VERSION,
    artifact_digest,
    class_pin_reasons,
    literal_has_provider_token,
    literal_renderer_reasons,
    literal_shape_reasons,
    parse_target_instant,
    validate_target_safety_artifact,
)
from gate0.identity import digest_bytes  # noqa: E402

_FORBIDDEN_NETWORK_ENTITLEMENTS = (
    "com.apple.security.network.client",
    "com.apple.security.network.server",
)
_SANDBOX_ENTITLEMENT = "com.apple.security.app-sandbox"


def _check(check_id: str, status: str, evidence: list[Any]) -> dict[str, Any]:
    return {"check_id": check_id, "rule_version": TARGET_SAFETY_RULESET_VERSION,
            "status": status, "evidence": evidence}


def _pass(check_id: str, source: str, observation: str) -> dict[str, Any]:
    return _check(check_id, "PASS", [{"source": source, "observation": observation}])


def _not_observed(check_id: str, source: str, reason: str) -> dict[str, Any]:
    return _check(check_id, "NOT_OBSERVED",
                  [{"source": source, "observation": "NOT_OBSERVED", "reason": reason}])


def _fail(check_id: str, source: str, reason: str) -> dict[str, Any]:
    return _check(check_id, "FAIL",
                  [{"source": source, "observation": "FAIL", "reason": reason}])


def _read_bytes(path: str) -> tuple[bytes | None, str | None]:
    try:
        return Path(path).read_bytes(), None
    except OSError as exc:
        return None, f"{type(exc).__name__}"


def _hosts_observation(literal: str, hosts_path: str) -> tuple[str | None, bool, str]:
    """Static /etc/hosts inspection; an unreadable host file is UNKNOWN, never absent."""
    raw, _ = _read_bytes(hosts_path)
    if raw is None:
        return None, False, "UNKNOWN"
    text = raw.decode("utf-8", errors="replace")
    target = literal.lower()
    present = False
    for line in text.splitlines():
        body = line.split("#", 1)[0].strip()
        if not body:
            continue
        fields = body.split()
        if len(fields) >= 2 and any(field.lower() == target for field in fields[1:]):
            present = True
    return digest_bytes(raw), present, ("PRESENT_OVERRIDE" if present else "ABSENT")


def _probe_call_site_check(literal: str, call_site_path: str | None) -> dict[str, Any]:
    """T7 is a run-time property, so an unbound call site is NOT_OBSERVED offline."""
    if call_site_path is None:
        return _not_observed("C04_probe_call_site", "probe_call_site", "PROBE_CALL_SITE_NOT_PRESENT")
    raw, _ = _read_bytes(call_site_path)
    if raw is None:
        return _not_observed("C04_probe_call_site", str(call_site_path),
                             "PROBE_CALL_SITE_UNREADABLE")
    occurrences = raw.decode("utf-8", errors="replace").count(literal)
    if occurrences == 1:
        return _pass("C04_probe_call_site", str(call_site_path),
                     "EXACTLY_ONE_DEDICATED_CALL_SITE_OCCURRENCE")
    return _fail("C04_probe_call_site", str(call_site_path),
                 f"CALL_SITE_OCCURRENCES:{occurrences}")


def _entitlement_check(inventory_path: str | None) -> tuple[dict[str, Any], str | None]:
    """C07: online-free inspection of a supplied signed entitlement inventory."""
    if inventory_path is None:
        return _not_observed("C07_entitlement_inventory", "signed_bundle",
                             "SIGNED_BUNDLE_NOT_PRESENT"), None
    raw, _ = _read_bytes(inventory_path)
    if raw is None:
        return _not_observed("C07_entitlement_inventory", str(inventory_path),
                             "ENTITLEMENT_INVENTORY_UNREADABLE"), None
    inventory_digest = digest_bytes(raw)
    parsed: Any = None
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        try:
            parsed = plistlib.loads(raw)
        except Exception:
            parsed = None
    if not isinstance(parsed, Mapping):
        return _not_observed("C07_entitlement_inventory", str(inventory_path),
                             "ENTITLEMENT_INVENTORY_UNRECOGNIZED"), inventory_digest
    declared = parsed.get("entitlements") if isinstance(parsed.get("entitlements"), Mapping) else parsed
    asserted_network = [key for key in _FORBIDDEN_NETWORK_ENTITLEMENTS if declared.get(key)]
    if asserted_network:
        return _fail("C07_entitlement_inventory", str(inventory_path),
                     "NETWORK_ENTITLEMENT_ASSERTED:" + ",".join(sorted(asserted_network))), inventory_digest
    if declared.get(_SANDBOX_ENTITLEMENT) is not True:
        return _not_observed("C07_entitlement_inventory", str(inventory_path),
                             "SANDBOX_ENTITLEMENT_NOT_ASSERTED"), inventory_digest
    return _pass("C07_entitlement_inventory", str(inventory_path),
                 "SANDBOX_ASSERTED_NO_NETWORK_ENTITLEMENT"), inventory_digest


def _provenance_check(literal: str, target_class: str) -> dict[str, Any]:
    if TARGET_SAFETY_RULESET_VERSION not in TARGET_SAFETY_RULESET:
        return _fail("C08_provenance", "ruleset", "RULESET_NOT_PINNED")
    if class_pin_reasons(literal, target_class):
        return _fail("C08_provenance", "ruleset", "CLASS_NOT_PINNED")
    return _pass("C08_provenance", "ruleset",
                 "TARGET_CANDIDATE_SELECTED_UNDER_PINNED_RULESET_V1")


def build_artifact(*, literal: str, target_class: str, ruleset_version: int,
                   run_config_path: str | None, entitlement_inventory: str | None,
                   hosts_path: str, receipt_schema_version: str, now: str | None,
                   probe_call_site: str | None) -> dict[str, Any]:
    if ruleset_version not in TARGET_SAFETY_RULESET:
        raise ValueError("UNKNOWN_RULESET")
    created_at = (parse_target_instant(now, "now") if now is not None
                  else datetime.now(timezone.utc).replace(microsecond=0))
    expires_at = created_at + timedelta(seconds=TARGET_SAFETY_MAX_WINDOW_SECONDS)

    if run_config_path is None:
        bound_run_config_path: str | None = None
        run_config_digest: str | None = None
    else:
        raw, _ = _read_bytes(run_config_path)
        if raw is None:
            raise ValueError("RUN_CONFIG_UNREADABLE")
        bound_run_config_path = str(run_config_path)
        run_config_digest = digest_bytes(raw)

    hosts_digest, literal_present, resolver_state = _hosts_observation(literal, hosts_path)
    entitlement_check, entitlement_digest = _entitlement_check(entitlement_inventory)

    if literal_has_provider_token(literal):
        token_check = _fail("C01_token_neutrality", "literal", "PROVIDER_AFFILIATED_TOKEN")
    else:
        token_check = _pass("C01_token_neutrality", "literal", "NO_PROVIDER_TOKEN")

    shape_reasons = literal_shape_reasons(literal)
    shape_check = (_fail("C02_literal_shape", "literal", ";".join(shape_reasons)) if shape_reasons
                   else _pass("C02_literal_shape", "literal", "CLOSED_HOSTNAME_SHAPE"))

    pin_reasons = class_pin_reasons(literal, target_class)
    pin_check = (_fail("C03_class_pin", "target_class", ";".join(pin_reasons)) if pin_reasons
                 else _pass("C03_class_pin", "target_class",
                            f"PINNED_SUFFIX:{target_class}"))

    renderer_reasons = literal_renderer_reasons(literal)
    renderer_check = (_fail("C05_renderer_closure", "literal", ";".join(renderer_reasons))
                      if renderer_reasons
                      else _pass("C05_renderer_closure", "literal", "FULLY_RENDERED_CONSTANT"))

    if resolver_state == "UNKNOWN":
        hosts_check = _not_observed("C06_hosts_absence", str(hosts_path), "HOSTS_UNREADABLE")
    elif literal_present:
        hosts_check = _fail("C06_hosts_absence", str(hosts_path), "LITERAL_PRESENT_IN_HOSTS")
    else:
        hosts_check = _pass("C06_hosts_absence", str(hosts_path), "LITERAL_ABSENT_FROM_HOSTS")

    by_id = {
        "C01_token_neutrality": token_check,
        "C02_literal_shape": shape_check,
        "C03_class_pin": pin_check,
        "C04_probe_call_site": _probe_call_site_check(literal, probe_call_site),
        "C05_renderer_closure": renderer_check,
        "C06_hosts_absence": hosts_check,
        "C07_entitlement_inventory": entitlement_check,
        "C08_provenance": _provenance_check(literal, target_class),
    }

    artifact: dict[str, Any] = {
        "schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
        "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE,
        "target_literal": literal,
        "target_class": target_class,
        "ruleset_version": ruleset_version,
        "checks": [by_id[check_id] for check_id in TARGET_SAFETY_CHECK_IDS],
        "configuration_binding": {
            "run_config_path": bound_run_config_path,
            "run_config_digest": run_config_digest,
            "receipt_schema_version": receipt_schema_version,
            "entitlement_inventory_digest": entitlement_digest,
        },
        "host_state_binding": {
            "hosts_digest": hosts_digest,
            "resolver_state": resolver_state,
            "literal_present_in_hosts": literal_present,
            "read_at": created_at.isoformat(),
        },
        "validity": {
            "created_at": created_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "max_window_seconds": TARGET_SAFETY_MAX_WINDOW_SECONDS,
        },
    }
    artifact["artifact_digest"] = artifact_digest(artifact)
    validate_target_safety_artifact(artifact)
    return artifact


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--literal", required=True)
    parser.add_argument("--target-class", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--ruleset-version", type=int, default=TARGET_SAFETY_RULESET_VERSION)
    parser.add_argument("--run-config", default=None)
    parser.add_argument("--entitlement-inventory", default=None)
    parser.add_argument("--hosts-path", default="/etc/hosts")
    parser.add_argument("--probe-call-site", default=None)
    parser.add_argument("--receipt-schema-version", default=STAGE_B_SCHEMA_VERSION_V2)
    parser.add_argument("--now", default=None)
    args = parser.parse_args(argv)

    try:
        artifact = build_artifact(
            literal=args.literal, target_class=args.target_class,
            ruleset_version=args.ruleset_version, run_config_path=args.run_config,
            entitlement_inventory=args.entitlement_inventory, hosts_path=args.hosts_path,
            receipt_schema_version=args.receipt_schema_version, now=args.now,
            probe_call_site=args.probe_call_site,
        )
    except Exception as exc:  # fail closed: never write a partial or invalid attempt
        print(f"TARGET_SAFETY_VALIDATION_ATTEMPT_FAILED:{type(exc).__name__}:{exc}", file=sys.stderr)
        return 2

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(canonical_text(artifact).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
