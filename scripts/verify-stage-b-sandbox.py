#!/usr/bin/env python3
"""Fail-closed verifier for the synthetic macOS Stage-B receipt.

This verifier intentionally does not perform an App Sandbox experiment.  It
only accepts an already-produced, synthetic receipt whose signing and OS
boundary denial evidence are explicit.  Missing evidence is a hard failure.

Two semantics are dispatched by **exact** top-level ``schema_version`` string
equality, never by prefix, integer coercion, or field presence:

* ``stage-b-app-sandbox.v1`` — the historical path.  It is validated exactly as
  before, but its outcome is a distinct non-promoting historical record: the
  status is never ``PASS`` and no ``denied_stage`` is ever synthesized for it.
* ``stage-b-app-sandbox.v2`` — the decision path.  The referenced OS-evidence
  capture and target-safety artifact are loaded and handed to
  :func:`derive_stage_b_v2_verdict`.  The process exits ``0`` only on ``PASS``
  and ``20`` otherwise.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

from gate0.feasibility.macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V1,
    STAGE_B_SCHEMA_VERSION_V2,
    STAGE_B_SCHEMA_VERSION_V3,
    HOSTNAME_PROBE_KEY_V2,
    compare_stage_b_receipts,
    compare_stage_b_v2_receipts,
    validate_stage_b_receipt,
    validate_stage_b_v2_receipt,
    validate_stage_b_v3_receipt,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow,
    OsEvidenceCapture,
    RawOsRecord,
)
from gate0.feasibility.macos_stage_b_verdict import (
    TERMINAL_SECURITY_FAILURE_CODES,
    derive_stage_b_v2_verdict,
)
from gate0.feasibility.macos_stage_b_v3_schema import (
    HISTORICAL_V1_NON_PROMOTING,
    HISTORICAL_V2_NON_PROMOTING,
)

PROBES = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped")
PROHIBITED = ("protected_media", "provider_cloud", "mps_cuda", "issue17", "gate_promotion", "model_mutation", "network_extension", "system_filtering")

# The v1 path is historical: it may be reported as a recorded, non-promoting
# observation, but it can never be a Stage-B certification PASS.
HISTORICAL_V1_OUTCOME = "HISTORICAL_V1_NON_PROMOTING"

_CAPTURE_FIELDS = (
    "schema_version", "probe_execution_id", "child_pid", "window", "predicate",
    "command", "records", "loss_reported", "query_status", "capture_digest",
    "normalized_digest", "evidence_path",
)
_WINDOW_FIELDS = ("started_at", "finished_at", "started_monotonic_ns",
                  "finished_monotonic_ns", "boot_id")
_RECORD_FIELDS = ("record_id", "timestamp", "sender", "subsystem", "category",
                  "event_message", "verbatim_line")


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
    """Validate a v1 receipt and report the distinct non-promoting outcome.

    The v1 evidence rules are unchanged.  What changes is only the disposition
    label: a v1 receipt is a historical record, never a v2 ``PASS``, and no
    ``denied_stage`` is synthesized for it (spec §13).
    """
    validated = validate_stage_b_receipt(receipt)
    _verify_security_evidence(validated, synthetic_only=synthetic_only)
    return {
        "status": HISTORICAL_V1_OUTCOME,
        "schema_version": STAGE_B_SCHEMA_VERSION_V1,
        "run_id": validated["run_id"],
        "synthetic_only": synthetic_only,
        "promoting": False,
    }


def _read(path: Path) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"RECEIPT_READ_FAILED:{path}") from exc
    return _mapping(value, "receipt")


def _read_json(path: Path, label: str) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label}_READ_FAILED:{path}") from exc
    return _mapping(value, label)


def _resolve_reference(reference: str, base: Path) -> Path:
    candidate = Path(reference)
    return candidate if candidate.is_absolute() else base / candidate


def _load_capture(path: Path) -> OsEvidenceCapture:
    """Reconstruct a real capture so the verifier re-selects from raw records.

    A capture is never trusted for its derived stage: ``select_single_candidate``
    recomputes ``observed_stage`` from the retained raw OS records.
    """
    data = _read_json(path, "os_evidence_capture")
    missing = [field for field in _CAPTURE_FIELDS if field not in data]
    if missing:
        raise ValueError("OS_EVIDENCE_CAPTURE_INCOMPLETE:" + ",".join(missing))
    window_raw = _mapping(data["window"], "os_evidence_window")
    missing = [field for field in _WINDOW_FIELDS if field not in window_raw]
    if missing:
        raise ValueError("OS_EVIDENCE_WINDOW_INCOMPLETE:" + ",".join(missing))
    window = CaptureWindow(
        started_at=window_raw["started_at"], finished_at=window_raw["finished_at"],
        started_monotonic_ns=window_raw["started_monotonic_ns"],
        finished_monotonic_ns=window_raw["finished_monotonic_ns"],
        boot_id=window_raw["boot_id"])
    raw_records = data["records"]
    if not isinstance(raw_records, (list, tuple)):
        raise ValueError("OS_EVIDENCE_RECORDS_MUST_BE_LIST")
    records = []
    for raw in raw_records:
        item = _mapping(raw, "os_evidence_record")
        missing = [field for field in _RECORD_FIELDS if field not in item]
        if missing:
            raise ValueError("OS_EVIDENCE_RECORD_INCOMPLETE:" + ",".join(missing))
        # Malformed raw evidence is inadmissible, not a crash.  A non-string
        # field (the reproduced case is a non-string ``verbatim_line``) would
        # otherwise reach the digest recomputation and raise ``TypeError`` out
        # of the verifier, violating the exit-20 discipline.  Reject it here,
        # exactly as the engine-side coercion does.
        non_string = [field for field in _RECORD_FIELDS
                      if not isinstance(item[field], str)]
        if non_string:
            raise ValueError("OS_EVIDENCE_RECORD_INVALID:" + ",".join(non_string))
        records.append(RawOsRecord(**{field: item[field] for field in _RECORD_FIELDS}))
    return OsEvidenceCapture(
        schema_version=data["schema_version"], probe_execution_id=data["probe_execution_id"],
        child_pid=data["child_pid"], window=window, predicate=data["predicate"],
        command=tuple(data["command"]), records=tuple(records),
        loss_reported=data["loss_reported"], query_status=data["query_status"],
        capture_digest=data["capture_digest"], normalized_digest=data["normalized_digest"],
        evidence_path=data["evidence_path"])


def _hostname_row(receipt: Mapping[str, Any]) -> Mapping[str, Any] | None:
    network = receipt.get("network")
    if not isinstance(network, Mapping):
        return None
    probes = network.get("probes")
    if not isinstance(probes, Mapping):
        return None
    row = probes.get(HOSTNAME_PROBE_KEY_V2)
    return row if isinstance(row, Mapping) else None


def _declares_usable_wall_clock_pair(receipt: Mapping[str, Any]) -> bool:
    """Whether the hostname row declares a parseable start/end wall-clock pair.

    Run-specific timestamp *values* legitimately vary between identical
    signed-app repetitions, but the *presence shape* of the wall-clock bounds is
    structural: a repetition that declares no usable pair is not the same
    structural observation as one that does.  ``compare_stage_b_v2_receipts``
    normalises ``started_at``/``finished_at`` away at every depth, so this
    presence parity is enforced here before the comparison is accepted.
    """
    row = _hostname_row(receipt)
    if row is None:
        return False
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return False
    for field in ("started_at", "finished_at"):
        value = window.get(field)
        if not isinstance(value, str) or not value:
            return False
        try:
            datetime.fromisoformat(value)
        except ValueError:
            return False
    return True


def _wall_clock_presence_parity(first: Mapping[str, Any],
                                second: Mapping[str, Any]) -> tuple[bool, str | None]:
    """Repeatability requires the same structural wall-clock bound presence."""
    if _declares_usable_wall_clock_pair(first) == _declares_usable_wall_clock_pair(second):
        return True, None
    return False, (
        "network.probes.hostname_resolver_shaped.attribution_window."
        "wall_clock_presence")


def _same_reference(left: Path, right: Path) -> bool:
    """Whether two reference paths denote the same evidence file.

    Both sides are resolved without requiring existence, so a declared
    reference that is present-different or absent is still compared correctly.
    """
    try:
        return left.resolve() == right.resolve()
    except (OSError, RuntimeError):
        return left == right


def _declared_reference(row: Mapping[str, Any] | None, field: str,
                        base: Path) -> Path | None:
    if row is None:
        return None
    reference = row.get(field)
    if isinstance(reference, str) and reference:
        return _resolve_reference(reference, base)
    return None


def _load_v2_evidence(receipt: Mapping[str, Any], *, receipt_path: Path,
                      capture_path: Path | None,
                      artifact_path: Path | None
                      ) -> tuple[dict[str, Any], Mapping[str, Any] | None,
                                 dict[str, Any], list[str]]:
    """Load the receipt-referenced capture and artifact and bind them to the receipt.

    Fail-closed plus auditable (Phase-A remediation F3):

    * the receipt's *declared* reference is authoritative.  An
      ``--os-evidence-capture`` / ``--target-safety-artifact`` override is
      accepted only when it resolves to the same file the receipt declares;
      otherwise it is recorded as a reference-binding violation and the caller
      refuses to certify (exit 20).  A flag can therefore never substitute for
      a missing/mismatched declared reference;
    * a declared reference that cannot be read leaves the capture absent, so
      C12/C13 fail closed as ``NOT_OBSERVED`` and the verdict cannot be PASS;
    * the resolved path and digest of the evidence actually used (capture
      ``capture_digest`` / artifact ``artifact_digest``) are returned for the
      emitted JSON, so a PASS is traceable to concrete evidence.
    """
    base = receipt_path.parent
    row = _hostname_row(receipt)
    captures: dict[str, Any] = {}
    violations: list[str] = []
    evidence: dict[str, Any] = {
        "os_evidence_capture": {"path": None, "capture_digest": None,
                                "status": "NOT_SUPPLIED", "error": None},
        "target_safety_artifact": {"path": None, "artifact_digest": None,
                                   "status": "NOT_SUPPLIED", "error": None},
        "reference_binding": "MATCHED",
    }

    declared_capture = _declared_reference(row, "os_evidence_ref", base)
    capture_reference = declared_capture
    if capture_path is not None:
        if declared_capture is not None and not _same_reference(capture_path,
                                                                declared_capture):
            violations.append(
                f"OS_EVIDENCE_REFERENCE_MISMATCH:declared={declared_capture}"
                f"|supplied={capture_path}")
            evidence["reference_binding"] = "MISMATCH"
        elif declared_capture is None:
            capture_reference = capture_path
    if capture_reference is not None:
        record = evidence["os_evidence_capture"]
        record["path"] = str(capture_reference)
        try:
            loaded = _load_capture(capture_reference)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            record["status"] = "INADMISSIBLE"
            record["error"] = str(exc) or type(exc).__name__
        else:
            captures[HOSTNAME_PROBE_KEY_V2] = loaded
            record["status"] = "USED"
            record["capture_digest"] = loaded.capture_digest

    declared_artifact = _declared_reference(row, "target_safety_validation_ref", base)
    artifact_reference = declared_artifact
    artifact: Mapping[str, Any] | None = None
    if artifact_path is not None:
        if declared_artifact is not None and not _same_reference(artifact_path,
                                                                 declared_artifact):
            violations.append(
                f"TARGET_SAFETY_REFERENCE_MISMATCH:declared={declared_artifact}"
                f"|supplied={artifact_path}")
            evidence["reference_binding"] = "MISMATCH"
        elif declared_artifact is None:
            artifact_reference = artifact_path
    if artifact_reference is not None:
        record = evidence["target_safety_artifact"]
        record["path"] = str(artifact_reference)
        try:
            artifact = _read_json(artifact_reference, "target_safety_artifact")
        except (OSError, ValueError) as exc:
            record["status"] = "INADMISSIBLE"
            record["error"] = str(exc) or type(exc).__name__
        else:
            record["status"] = "USED"
            digest = artifact.get("artifact_digest")
            record["artifact_digest"] = digest if isinstance(digest, str) else None
    return captures, artifact, evidence, violations


def _terminal_security_verdict(receipt: Mapping[str, Any], *,
                               captures: Mapping[str, Any],
                               artifact: Mapping[str, Any] | None,
                               now: str | None) -> dict[str, Any] | None:
    """The engine's verdict when, and only when, it names a terminal failure.

    A structurally invalid receipt is never certified.  The one thing that must
    still be surfaced rather than swallowed is a terminal security failure
    (``CONNECTED_TRUE_SECURITY_FAILURE`` / ``TRANSMITTED_BYTES_SECURITY_FAILURE``),
    which the engine can identify from the receipt's own primitives even when the
    envelope is incomplete.
    """
    try:
        verdict = derive_stage_b_v2_verdict(
            receipt, os_evidence_captures=captures,
            target_safety_artifact=artifact, now=now)
    except (KeyError, TypeError, AttributeError, ValueError):
        return None
    if verdict.get("failure_code") in TERMINAL_SECURITY_FAILURE_CODES:
        return verdict
    return None


def verify_v2_receipt(receipt: Mapping[str, Any], *, receipt_path: Path,
                      capture_path: Path | None = None,
                      artifact_path: Path | None = None,
                      now: str | None = None) -> dict[str, Any]:
    captures, artifact, evidence, violations = _load_v2_evidence(
        receipt, receipt_path=receipt_path, capture_path=capture_path,
        artifact_path=artifact_path)

    def _with_evidence(result: dict[str, Any]) -> dict[str, Any]:
        # F3 auditability: every emitted verdict names the resolved evidence
        # path and digest actually used, so a PASS is traceable to concrete
        # evidence rather than to a caller-supplied override.
        return {**result, "evidence": evidence}

    # The complete structural validator runs before any certification.  A
    # receipt it rejects is never PASS: a terminal security failure is reported
    # as itself, and anything else is reported as ``INVALID_RECEIPT:<code>``.
    # The caller exits 20 in both cases.
    try:
        validated = validate_stage_b_v2_receipt(receipt)
    except ValueError as exc:
        terminal = _terminal_security_verdict(
            receipt, captures=captures, artifact=artifact, now=now)
        if terminal is not None:
            return _with_evidence(terminal)
        raise ValueError(f"INVALID_RECEIPT:{exc}") from exc
    # F3 fail-closed: the evidence actually used must be the evidence the
    # receipt declares.  A structurally valid receipt whose declared reference
    # was bypassed by a flag is not certifiable -- it exits 20 with a
    # controlled code rather than reporting PASS against unbound evidence.
    if violations:
        raise ValueError("EVIDENCE_REFERENCE_BINDING_VIOLATION:" + ";".join(violations))
    return _with_evidence(derive_stage_b_v2_verdict(
        validated, os_evidence_captures=captures,
        target_safety_artifact=artifact, now=now))


def verify_v3_receipt(receipt: Mapping[str, Any], *, receipt_path: Path,
                      now: str | None = None) -> dict[str, Any]:
    """The v3 current-certification surface.

    Structural validation of the v3 envelope happens here.  The ordered v3 walk
    that decides PASS is the v3 predicate/verdict engine (plan Tasks 7-16).  This
    surface **fails closed** until that engine is wired in, so the dispatcher
    alone can never promote a v3 envelope to a certification.
    """
    try:
        validate_stage_b_v3_receipt(receipt)
    except ValueError as exc:
        return {"status": "INVALID_RECEIPT", "verdict": None, "promoting": False,
                "failure_code": f"INVALID_RECEIPT:{exc}", "failing_predicate": "structure"}
    return {"status": "NEEDS_WORK", "verdict": "NEEDS_WORK", "promoting": False,
            "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED",
            "failing_predicate": None}


def _verify_legacy(first: Mapping[str, Any], args: argparse.Namespace, version: Any) -> int:
    """Version-local evaluation, byte-for-byte as before (frozen behaviour)."""
    if version == STAGE_B_SCHEMA_VERSION_V1:
        result = verify_receipt(first, synthetic_only=not args.allow_real)
        if args.repeat_receipt:
            second = _read(args.repeat_receipt)
            verify_receipt(second, synthetic_only=not args.allow_real)
            equal, reason = compare_stage_b_receipts(first, second)
            if not equal:
                raise ValueError(f"REPEATABILITY_MISMATCH:{reason}")
        print(json.dumps(result, sort_keys=True))
        return 0
    if version == STAGE_B_SCHEMA_VERSION_V2:
        result = verify_v2_receipt(
            first, receipt_path=args.receipt,
            capture_path=args.os_evidence_capture,
            artifact_path=args.target_safety_artifact, now=args.now)
        if args.repeat_receipt:
            second = _read(args.repeat_receipt)
            parity, parity_reason = _wall_clock_presence_parity(first, second)
            if not parity:
                raise ValueError(f"REPEATABILITY_MISMATCH:{parity_reason}")
            equal, reason = compare_stage_b_v2_receipts(first, second)
            if not equal:
                raise ValueError(f"REPEATABILITY_MISMATCH:{reason}")
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("verdict") == "PASS" else 20
    raise ValueError("INVALID_SCHEMA_VERSION")


def _verify_v3_surface(first: Mapping[str, Any], args: argparse.Namespace, version: Any) -> int:
    """Current certification eligibility admits ONLY a v3 envelope.

    A v1 or v2 receipt is still evaluated version-locally so its historical
    outcome stays traceable, but it is reported NON_PROMOTING and exits 20:
    a legacy exit status never confers certification.
    """
    if version == STAGE_B_SCHEMA_VERSION_V3:
        result = verify_v3_receipt(first, receipt_path=args.receipt, now=args.now)
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("verdict") == "PASS" else 20
    if version == STAGE_B_SCHEMA_VERSION_V2:
        try:
            local = verify_v2_receipt(
                first, receipt_path=args.receipt,
                capture_path=args.os_evidence_capture,
                artifact_path=args.target_safety_artifact, now=args.now)
            local_verdict = local.get("verdict")
        except ValueError as exc:
            local_verdict = f"LOCAL_EVALUATION_FAILED:{exc}"
        print(json.dumps({"status": HISTORICAL_V2_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local_verdict},
                         sort_keys=True))
        return 20
    if version == STAGE_B_SCHEMA_VERSION_V1:
        # The version-local evaluation is retained for traceability only.  A
        # historical envelope whose local evaluation rejects it is STILL reported
        # NON_PROMOTING -- never as a certification and never as a crash.
        try:
            local = verify_receipt(first, synthetic_only=not args.allow_real)
            local_verdict = local.get("status")
        except ValueError as exc:
            local_verdict = f"LOCAL_EVALUATION_FAILED:{exc}"
        print(json.dumps({"status": HISTORICAL_V1_NON_PROMOTING, "promoting": False,
                          "schema_version": version,
                          "historical_version_local_verdict": local_verdict},
                         sort_keys=True))
        return 20
    raise ValueError("INVALID_VERSION")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--repeat-receipt", type=Path)
    parser.add_argument("--allow-real", action="store_true", help="disable synthetic-only scope check")
    parser.add_argument("--os-evidence-capture", type=Path,
                        help="override the receipt-referenced OS-evidence capture (v2)")
    parser.add_argument("--target-safety-artifact", type=Path,
                        help="override the receipt-referenced target-safety artifact (v2)")
    parser.add_argument("--now", help="deterministic RFC 3339 instant for C15 validity (v2)")
    parser.add_argument("--certification-surface", choices=("legacy", "v3"), default="legacy",
                        help="legacy keeps version-local evaluation; v3 admits only a v3 envelope")
    args = parser.parse_args(argv)
    try:
        first = _read(args.receipt)
        version = first.get("schema_version")
        if args.certification_surface == "v3":
            return _verify_v3_surface(first, args, version)
        return _verify_legacy(first, args, version)
    except (ValueError, OSError, TypeError) as exc:
        # ``TypeError`` is a backstop only: a malformed capture is rejected as
        # inadmissible evidence in ``_load_capture``, but no unexpected type
        # error may escape the verifier as an unhandled traceback with exit 1.
        print(f"BLOCKED:{exc}", file=sys.stderr)
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
