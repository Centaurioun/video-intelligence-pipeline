"""Attribution-binding oracles for the v2 Stage-B verdict engine and CLI.

This file closes the fail-open routes reproduced by the independent review
(F1-F4) and the phase review (I1, I3, I5).  Every oracle is exercised through
the real CLI (``scripts/verify-stage-b-sandbox.py``) unless it asserts a named
predicate/code that is only observable from the engine's return value.

The file is deliberately self-contained: it does not import the shared
``tests/gate0/conftest.py`` factories, because those carry placeholder capture
digests and an empty ``repeatability`` object.  Every capture built here is
digest-correct by construction (``capture_digest`` is the instrument's own
``sha256("\\n".join(verbatim_line))`` and ``normalized_digest`` is
``normalized_evidence_digest``), and the control receipt carries the three
non-empty repeatability fields the spec requires.
"""
from __future__ import annotations

import copy
from collections.abc import Mapping
import dataclasses
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_SCHEMA_VERSION_V2,
    WORKER_SCHEMA_VERSION_V2,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow,
    OsEvidenceCapture,
    RawOsRecord,
    capture_os_denials,
    normalized_evidence_digest,
)
from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE,
    TARGET_SAFETY_ARTIFACT_SCHEMA,
    TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET_VERSION,
    artifact_digest,
)
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "verify-stage-b-sandbox.py"

HOSTNAME = "hostname_resolver_shaped"
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
ALL_KEYS = GENERIC_KEYS + (HOSTNAME,)

RUN_ID = "run-1"
EXECUTION_ID = f"{RUN_ID}:{HOSTNAME}"
LITERAL = "stage-b-synthetic-resolver-probe.invalid"
SEMANTIC_ROLE = "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH"

NOW = "2026-09-13T12:00:00+00:00"
EXPIRES = "2026-09-14T12:00:00+00:00"
RUN_CONFIG_DIGEST = "a" * 64
CHILD_PID = 7001

WINDOW_START = "2026-09-13T12:00:00+00:00"
WINDOW_END = "2026-09-13T12:00:01+00:00"
RECORD_TIMESTAMP = "2026-09-13T12:00:00.500000+00:00"
BOOT_ID = "BOOT-1"
STARTED_MONOTONIC_NS = 1
FINISHED_MONOTONIC_NS = 2_000_000_000

RESOLVER_TARGET = "/private/var/run/mDNSResponder"
OS_EVIDENCE_REF = "evidence/hostname.ndjson"
TARGET_SAFETY_REF = "docs/gate0/target-safety/x.json"

REQUIRED_REPEATABILITY = {
    "app_digest": "f" * 64,
    "signature_identity": "Apple Development: synthetic",
    "entitlements_digest": "b" * 64,
}


# ---------------------------------------------------------------------------
# Local, digest-correct fixture factories.
# ---------------------------------------------------------------------------

def _raw_record(*, target: str = RESOLVER_TARGET, child_pid: int = CHILD_PID,
                timestamp: str = RECORD_TIMESTAMP, record_id: str = "r1",
                verbatim: str | None = None) -> dict:
    message = f"Sandbox: Python({child_pid}) deny(1) network-outbound {target}"
    return {
        "record_id": record_id, "timestamp": timestamp, "sender": "kernel",
        "subsystem": "com.apple.sandbox.reporting", "category": "violation",
        "event_message": message,
        "verbatim_line": verbatim if verbatim is not None else message,
    }


def _capture(*, records: list | None = None, child_pid: int = CHILD_PID,
             window_start: str = WINDOW_START, window_end: str = WINDOW_END,
             boot_id: str = BOOT_ID, query_status: str = "COMPLETE",
             loss_reported: bool = False,
             with_capture_digest: bool = True,
             with_normalized_digest: bool = True,
             capture_digest_override: str | None = None,
             normalized_digest_override: str | None = None) -> dict:
    """A serialized capture whose recorded digests are correct by default."""
    raw_records = [_raw_record(child_pid=child_pid)] if records is None else list(records)
    recomputed_capture_digest = hashlib.sha256(
        "\n".join(record["verbatim_line"] for record in raw_records).encode("utf-8")
    ).hexdigest()
    recomputed_normalized_digest = normalized_evidence_digest(
        [RawOsRecord(**record) for record in raw_records])
    capture = {
        "schema_version": "stage-b-os-evidence.v1",
        "probe_execution_id": EXECUTION_ID,
        "child_pid": child_pid,
        "window": {
            "started_at": window_start, "finished_at": window_end,
            "started_monotonic_ns": STARTED_MONOTONIC_NS,
            "finished_monotonic_ns": FINISHED_MONOTONIC_NS, "boot_id": boot_id,
        },
        "predicate": 'subsystem == "com.apple.sandbox.reporting"',
        "command": ["/usr/bin/log", "show"],
        "records": raw_records,
        "loss_reported": loss_reported, "query_status": query_status,
        "evidence_path": OS_EVIDENCE_REF,
    }
    if with_capture_digest:
        capture["capture_digest"] = (capture_digest_override
                                     if capture_digest_override is not None
                                     else recomputed_capture_digest)
    if with_normalized_digest:
        capture["normalized_digest"] = (normalized_digest_override
                                        if normalized_digest_override is not None
                                        else recomputed_normalized_digest)
    return capture


def _generic_row(key: str) -> dict:
    return {
        "probe_execution_id": f"{RUN_ID}:{key}", "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": True, "errno_observed": 1,
    }


def _hostname_row(**overrides) -> dict:
    row = {
        "probe_execution_id": EXECUTION_ID, "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": True, "errno_observed": 8,
        "semantic_role": SEMANTIC_ROLE, "intent_label": LITERAL,
        "process_identity": CHILD_PID,
        "attribution_window": {
            "started_monotonic_ns": STARTED_MONOTONIC_NS,
            "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
            "started_at": WINDOW_START, "finished_at": WINDOW_END,
            "boot_id": BOOT_ID,
        },
        "os_evidence_ref": OS_EVIDENCE_REF, "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": TARGET_SAFETY_REF,
    }
    row.update(overrides)
    return row


def _receipt(*, hostname_overrides: dict | None = None, **overrides) -> dict:
    probes = {key: _generic_row(key) for key in GENERIC_KEYS}
    probes[HOSTNAME] = _hostname_row(**(hostname_overrides or {}))
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION_V2, "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": RUN_ID,
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "scope": "SYNTHETIC_ONLY",
        "worker_receipt": {"schema_version": WORKER_SCHEMA_VERSION_V2},
        "bundle": {"app_sandbox": True},
        "signing": {"signature_status": "VALID",
                    "identity": "Apple Development: synthetic",
                    "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False,
                         "network_server": False, "inherit": False,
                         "inventory_complete": True, "temporary_exceptions": []},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": {}, "deny": {}},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {}, "repeatability": dict(REQUIRED_REPEATABILITY),
        "prohibited_actions": {},
        "environment_sanitation_state": "SATISFIED",
        "run_config_digest": RUN_CONFIG_DIGEST,
        "network": {"probes": probes},
    }
    receipt.update(overrides)
    return receipt


def _artifact() -> dict:
    checks = [{"check_id": check_id, "rule_version": 1, "status": "PASS", "evidence": []}
              for check_id in TARGET_SAFETY_CHECK_IDS]
    value = {
        "schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
        "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE, "target_literal": LITERAL,
        "target_class": "RFC6761_INVALID",
        "ruleset_version": TARGET_SAFETY_RULESET_VERSION, "checks": checks,
        "configuration_binding": {"run_config_path": "config.json",
                                  "run_config_digest": RUN_CONFIG_DIGEST,
                                  "receipt_schema_version": STAGE_B_SCHEMA_VERSION_V2,
                                  "entitlement_inventory_digest": "b" * 64},
        "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                               "literal_present_in_hosts": False, "read_at": NOW},
        "validity": {"created_at": NOW, "expires_at": EXPIRES,
                     "max_window_seconds": 86400},
    }
    value["artifact_digest"] = artifact_digest(value)
    return value


def _write_case(tmp_path: Path, receipt: dict, capture: dict | None = None, *,
                declared_capture_ref: str | None = None,
                declared_artifact_ref: str | None = None) -> Path:
    """Persist receipt + capture + artifact so the CLI resolves both references.

    ``declared_capture_ref`` / ``declared_artifact_ref`` let an oracle declare a
    receipt reference that is deliberately *not* the on-disk evidence path
    (F3): by default the declared reference is the file that was written.
    """
    capture_path = tmp_path / "capture.json"
    capture_path.write_text(json.dumps(capture if capture is not None else _capture()),
                            encoding="utf-8")
    artifact_path = tmp_path / "target-safety.json"
    artifact_path.write_text(json.dumps(_artifact()), encoding="utf-8")
    row = receipt["network"]["probes"][HOSTNAME]
    row["os_evidence_ref"] = (declared_capture_ref if declared_capture_ref is not None
                              else capture_path.name)
    row["target_safety_validation_ref"] = (declared_artifact_ref
                                           if declared_artifact_ref is not None
                                           else artifact_path.name)
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    return path


def _run_cli(receipt_path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), str(receipt_path), *extra],
                          cwd=ROOT, text=True, capture_output=True)


def _cli_payload(result: subprocess.CompletedProcess[str]) -> dict:
    return json.loads(result.stdout)


def _engine(receipt: dict, capture: dict | None = None) -> dict:
    return derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: capture if capture is not None else _capture()},
        target_safety_artifact=_artifact(), now=NOW)


# ---------------------------------------------------------------------------
# Control: the digest-correct, binding-consistent receipt reaches PASS.
# ---------------------------------------------------------------------------

def test_control_receipt_reaches_pass_through_the_cli(tmp_path):
    path = _write_case(tmp_path, _receipt())
    result = _run_cli(path)
    assert result.returncode == 0, result.stderr
    payload = _cli_payload(result)
    assert payload["verdict"] == "PASS"
    assert payload["failure_code"] is None
    assert payload["derived"]["observed_stage"] == "RESOLVER_SUPPORT"
    assert payload["derived"]["c12_pass_eligible"] is True
    assert payload["derived"]["network_authorization_closure"] == "SATISFIED"


# ---------------------------------------------------------------------------
# F1: A1 process identity must equal the capture's child_pid.
# ---------------------------------------------------------------------------

def test_f1_process_identity_mismatch_never_reaches_pass(tmp_path):
    receipt = _receipt(hostname_overrides={"process_identity": 9999})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "ATTRIBUTION_PROCESS_MISMATCH"
    assert payload["derived"]["c12_pass_eligible"] is False


def test_f1_process_identity_mismatch_is_named_by_the_engine():
    result = _engine(_receipt(hostname_overrides={"process_identity": 9999}))
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "ATTRIBUTION_PROCESS_MISMATCH"
    assert result["failing_predicate"] == "C12"


def test_f1_matching_process_identity_is_still_pass():
    """The matching-PID control keeps its prior PASS behaviour."""
    receipt = _receipt()
    assert receipt["network"]["probes"][HOSTNAME]["process_identity"] == CHILD_PID
    result = _engine(receipt)
    assert result["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# F2: A2 window must be consistent with the capture's window.
# ---------------------------------------------------------------------------

def test_f2_disjoint_attribution_window_never_reaches_pass(tmp_path):
    receipt = _receipt(hostname_overrides={"attribution_window": {
        "started_monotonic_ns": STARTED_MONOTONIC_NS,
        "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
        "started_at": "2020-01-01T00:00:00+00:00",
        "finished_at": "2020-01-01T00:00:01+00:00",
        "boot_id": BOOT_ID,
    }})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"


def test_f2_different_boot_id_never_reaches_pass(tmp_path):
    receipt = _receipt(hostname_overrides={"attribution_window": {
        "started_monotonic_ns": STARTED_MONOTONIC_NS,
        "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
        "started_at": WINDOW_START,
        "finished_at": WINDOW_END,
        "boot_id": "OTHER-BOOT",
    }})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"


def test_f2_consistent_window_is_still_pass():
    result = _engine(_receipt())
    assert result["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# F3: the CLI runs the complete structural validator before certifying.
# ---------------------------------------------------------------------------

def test_f3_missing_worker_receipt_exits_20(tmp_path):
    receipt = _receipt()
    del receipt["worker_receipt"]
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    assert "INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt" in result.stderr


@pytest.mark.parametrize("field", ["verdict", "observed_stage", "c12_pass_eligible"])
def test_f3_producer_authored_derived_field_exits_20(tmp_path, field):
    receipt = _receipt()
    receipt[field] = "PASS" if field == "verdict" else True
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    assert f"INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:{field}" in result.stderr


def test_f3_connected_true_is_reported_as_the_terminal_security_failure(tmp_path):
    receipt = _receipt(hostname_overrides={"connected": True})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] == "NEEDS_WORK"
    assert payload["failure_code"] == "CONNECTED_TRUE_SECURITY_FAILURE"


def test_f3_structurally_invalid_receipt_never_prints_pass(tmp_path):
    receipt = _receipt()
    del receipt["worker_receipt"]
    receipt["verdict"] = "PASS"
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20
    assert "PASS" not in result.stdout


# ---------------------------------------------------------------------------
# F4: repeatability requires real evidence, not an empty object.
# ---------------------------------------------------------------------------

def test_f4_empty_repeatability_never_reaches_pass(tmp_path):
    result = _run_cli(_write_case(tmp_path, _receipt(repeatability={})))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "REPEATABILITY_FAILURE"


@pytest.mark.parametrize("field", ["app_digest", "signature_identity", "entitlements_digest"])
def test_f4_missing_repeatability_field_never_reaches_pass(tmp_path, field):
    repeatability = dict(REQUIRED_REPEATABILITY)
    del repeatability[field]
    result = _engine(_receipt(repeatability=repeatability))
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "REPEATABILITY_FAILURE"


def test_f4_complete_repeatability_is_still_pass():
    result = _engine(_receipt())
    assert result["verdict"] == "PASS"
    assert result["predicates"]["repeatability"]["status"] == "SATISFIED"


# ---------------------------------------------------------------------------
# I1: A0/A3 -- attempted must actually be True.
# ---------------------------------------------------------------------------

def test_i1_attempted_false_never_reaches_pass(tmp_path):
    receipt = _receipt(hostname_overrides={"attempted": False})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "PROBE_NOT_EXECUTED"


def test_i1_attempted_false_is_named_by_the_engine():
    result = _engine(_receipt(hostname_overrides={"attempted": False}))
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "PROBE_NOT_EXECUTED"
    assert result["derived"]["c12_pass_eligible"] is False


def test_i1_attempted_true_is_still_pass():
    result = _engine(_receipt())
    assert result["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# I3: A4 -- the capture's own recorded integrity digests must recompute.
# ---------------------------------------------------------------------------

def test_i3_wrong_capture_digest_never_reaches_pass(tmp_path):
    capture = _capture(capture_digest_override="0" * 64)
    result = _run_cli(_write_case(tmp_path, _receipt(), capture=capture))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["derived"]["c12_pass_eligible"] is False


def test_i3_missing_capture_digest_never_reaches_pass(tmp_path):
    capture = _capture(with_capture_digest=False)
    result = _run_cli(_write_case(tmp_path, _receipt(), capture=capture))
    assert result.returncode == 20, result.stdout
    assert _cli_payload(result)["verdict"] != "PASS"


def test_i3_wrong_normalized_digest_never_reaches_pass():
    capture = _capture(normalized_digest_override="1" * 64)
    result = _engine(_receipt(), capture=capture)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["derived"]["c12_pass_eligible"] is False


def test_i3_correct_digest_is_still_pass():
    result = _engine(_receipt())
    assert result["verdict"] == "PASS"


def test_i3_real_instrument_capture_verifies_against_its_own_recorded_digest(tmp_path):
    """A capture produced by ``capture_os_denials`` passes its own digest check."""
    record = _raw_record()
    runner = lambda argv: (0, json.dumps(record, sort_keys=True) + "\n", "")
    window = CaptureWindow(WINDOW_START, WINDOW_END, STARTED_MONOTONIC_NS,
                           FINISHED_MONOTONIC_NS, BOOT_ID)
    capture = capture_os_denials(probe_execution_id=EXECUTION_ID, child_pid=CHILD_PID,
                                 window=window, command_runner=runner)
    assert capture.query_status == "COMPLETE"
    serialized = dataclasses.asdict(capture)
    result = _run_cli(_write_case(tmp_path, _receipt(), capture=serialized))
    assert result.returncode == 0, result.stderr
    assert _cli_payload(result)["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# I5: C13 must bind the signed App Sandbox identity (spec 7.1 item 1 / C1).
# ---------------------------------------------------------------------------

def test_i5_invalid_signature_status_fails_c13_and_never_passes():
    receipt = _receipt(signing={"signature_status": "INVALID",
                                "identity": "Apple Development: synthetic",
                                "designated_requirement": "anchor apple generic"})
    result = _engine(receipt)
    assert result["derived"]["network_authorization_closure"] == "FAILED"
    assert result["failure_code"] == "C13_FAILED"
    assert result["verdict"] == "NEEDS_WORK"


def test_i5_empty_signing_identity_fails_c13():
    receipt = _receipt(signing={"signature_status": "VALID", "identity": "",
                                "designated_requirement": "anchor apple generic"})
    result = _engine(receipt)
    assert result["derived"]["network_authorization_closure"] == "FAILED"
    assert result["verdict"] == "NEEDS_WORK"


def test_i5_missing_designated_requirement_fails_c13():
    receipt = _receipt(signing={"signature_status": "VALID",
                                "identity": "Apple Development: synthetic",
                                "designated_requirement": ""})
    result = _engine(receipt)
    assert result["derived"]["network_authorization_closure"] == "FAILED"
    assert result["verdict"] == "NEEDS_WORK"


def test_i5_invalid_signature_is_also_rejected_structurally_by_the_cli(tmp_path):
    receipt = _receipt(signing={"signature_status": "INVALID",
                                "identity": "Apple Development: synthetic",
                                "designated_requirement": "anchor apple generic"})
    result = _run_cli(_write_case(tmp_path, receipt))
    assert result.returncode == 20
    assert "INVALID_RECEIPT:INVALID_SIGNING_ATTESTATION" in result.stderr


def test_i5_valid_signing_is_still_pass():
    result = _engine(_receipt())
    assert result["derived"]["network_authorization_closure"] == "SATISFIED"
    assert result["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# The originally reproduced false-PASS routes, asserted end to end.
# ---------------------------------------------------------------------------

def test_all_reproduced_routes_are_exit_20(tmp_path):
    """The four review-reproduced false-PASS routes, asserted end to end."""
    cases = {
        "f1_pid": _receipt(hostname_overrides={"process_identity": 9999}),
        "f2_window": _receipt(hostname_overrides={"attribution_window": {
            "started_monotonic_ns": STARTED_MONOTONIC_NS,
            "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
            "started_at": "2020-01-01T00:00:00+00:00",
            "finished_at": "2020-01-01T00:00:01+00:00",
            "boot_id": "OTHER-BOOT",
        }}),
        "f4_repeatability": _receipt(repeatability={}),
        "i1_attempted": _receipt(hostname_overrides={"attempted": False}),
    }
    for name, receipt in cases.items():
        case_dir = tmp_path / name
        case_dir.mkdir()
        result = _run_cli(_write_case(case_dir, copy.deepcopy(receipt)))
        assert result.returncode == 20, f"{name}: {result.stdout}"
        assert _cli_payload(result)["verdict"] != "PASS", name


# ---------------------------------------------------------------------------
# Phase-A remediation F1: the row's DECLARED attribution window must bound the
# admitted OS record, not merely be contained by the capture window (spec
# §10.1 A2/A3 and the §10.2 falsifier "R's timestamp outside A's declared
# window").  The pre-existing F2 oracles above only cover the DISJOINT case;
# these cover the narrower-window case reproduced by the independent certifier.
# ---------------------------------------------------------------------------

# Certifier case: capture window 12:00:00-12:00:01, declared row window
# 12:00:00.000000-12:00:00.100000, admitted record 12:00:00.900000.
NARROW_WINDOW_START = "2026-09-13T12:00:00.000000+00:00"
NARROW_WINDOW_END = "2026-09-13T12:00:00.100000+00:00"
NARROW_WINDOW_MONOTONIC_END = 100_000_000
OUTSIDE_WINDOW_RECORD = "2026-09-13T12:00:00.900000+00:00"


def _narrow_attribution_window() -> dict:
    """A declared window strictly inside the capture window but before the record."""
    return {
        "started_monotonic_ns": STARTED_MONOTONIC_NS,
        "finished_monotonic_ns": NARROW_WINDOW_MONOTONIC_END,
        "started_at": NARROW_WINDOW_START,
        "finished_at": NARROW_WINDOW_END,
        "boot_id": BOOT_ID,
    }


def test_phasea_f1_record_outside_the_declared_row_window_is_never_pass(tmp_path):
    """The record is inside the capture window but outside the declared row window."""
    receipt = _receipt(hostname_overrides={"attribution_window": _narrow_attribution_window()})
    capture = _capture(records=[_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)])
    result = _run_cli(_write_case(tmp_path, receipt, capture=capture))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"
    assert payload["derived"]["c12_pass_eligible"] is False


# Blocker 1 (independent certifier reproduction): a declared ``attribution_window``
# that IS bound to the capture window on the monotonic axis and boot identity but
# declares NO wall-clock pair.  ``RawOsRecord`` carries only a wall-clock
# ``timestamp``, so such a window is structurally incapable of bounding the
# admitted record.  The pre-remediation engine fell back to the capture-window
# selection and reported PASS; it must now fail closed as
# ``ATTRIBUTION_WINDOW_MISSING`` named at C12 (C13 stays capture-admissible).
MONOTONIC_ONLY_ATTRIBUTION_WINDOW = {
    "started_monotonic_ns": STARTED_MONOTONIC_NS,
    "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
    "boot_id": BOOT_ID,
}


def test_phasea_blocker1_monotonic_only_row_window_is_attribution_window_missing(tmp_path):
    """The exact certifier reproduction: capture window 12:00:00-12:00:01,
    admitted record 12:00:00.9, declared window monotonic-only (no
    ``started_at``/``finished_at``).

    The record is inside the capture window, so C13 remains SATISFIED; the
    declared-window falsifier is named at C12 and must surface as the top-level
    ``failure_code`` rather than being collapsed.
    """
    receipt = _receipt(hostname_overrides={
        "attribution_window": dict(MONOTONIC_ONLY_ATTRIBUTION_WINDOW)})
    capture = _capture(records=[_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)])
    result = _run_cli(_write_case(tmp_path, receipt, capture=capture))
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["failure_code"] == "ATTRIBUTION_WINDOW_MISSING"
    assert payload["derived"]["c12_pass_eligible"] is False
    assert payload["derived"]["network_authorization_closure"] == "SATISFIED"
    assert payload["failing_predicate"] == "C12"


def test_phasea_blocker1_monotonic_only_row_window_is_named_by_the_engine():
    """The engine itself names the falsifier at C12, never PASS."""
    receipt = _receipt(hostname_overrides={
        "attribution_window": dict(MONOTONIC_ONLY_ATTRIBUTION_WINDOW)})
    capture = _capture(records=[_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)])
    result = _engine(receipt, capture=capture)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "ATTRIBUTION_WINDOW_MISSING"
    assert result["failing_predicate"] == "C12"
    assert result["derived"]["c12_pass_eligible"] is False


def test_phasea_f1_outside_window_is_named_by_the_engine():
    """The engine itself names the falsifier at C12, never PASS."""
    receipt = _receipt(hostname_overrides={"attribution_window": _narrow_attribution_window()})
    capture = _capture(records=[_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)])
    result = _engine(receipt, capture=capture)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"
    assert result["failing_predicate"] == "C12"
    assert result["derived"]["c12_pass_eligible"] is False


def test_phasea_f1_record_inside_both_windows_is_still_pass(tmp_path):
    """The in-both-windows control keeps its PASS behaviour (record 12:00:00.5
    inside a declared 12:00:00.4-12:00:00.6 window inside the capture window)."""
    receipt = _receipt(hostname_overrides={"attribution_window": {
        "started_monotonic_ns": 400_000_000,
        "finished_monotonic_ns": 600_000_000,
        "started_at": "2026-09-13T12:00:00.400000+00:00",
        "finished_at": "2026-09-13T12:00:00.600000+00:00",
        "boot_id": BOOT_ID,
    }})
    capture = _capture(records=[_raw_record(timestamp=RECORD_TIMESTAMP)])
    result = _run_cli(_write_case(tmp_path, receipt, capture=capture))
    assert result.returncode == 0, result.stderr
    assert _cli_payload(result)["verdict"] == "PASS"


def test_phasea_f1_exact_outer_row_window_is_still_pass(tmp_path):
    """A declared window equal to the capture window still admits the record."""
    receipt = _receipt()
    capture = _capture(records=[_raw_record(timestamp=RECORD_TIMESTAMP)])
    result = _run_cli(_write_case(tmp_path, receipt, capture=capture))
    assert result.returncode == 0, result.stderr
    assert _cli_payload(result)["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# Phase-A remediation F2: a malformed capture must be inadmissible evidence
# (controlled exit 20), never an unhandled traceback and exit 1.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("verbatim_line", [12345, None, ["not", "a", "string"], {"x": 1}])
def test_phasea_f2_non_string_verbatim_line_exits_20_without_traceback(tmp_path,
                                                                       verbatim_line):
    capture = _capture()
    capture["records"][0]["verbatim_line"] = verbatim_line
    result = _run_cli(_write_case(tmp_path, _receipt(), capture=capture))
    assert result.returncode == 20, f"{result.returncode}: {result.stderr}"
    assert result.returncode != 1
    assert "Traceback" not in result.stderr
    assert "PASS" not in result.stdout
    assert "OS_EVIDENCE_RECORD_INVALID" in result.stdout


@pytest.mark.parametrize("field,value", [
    ("event_message", 7),
    ("timestamp", 3.14),
    ("sender", None),
    ("record_id", ["r1"]),
])
def test_phasea_f2_non_string_record_field_exits_20(tmp_path, field, value):
    """Every raw-record field is type-checked, matching the engine-side coercion."""
    capture = _capture()
    capture["records"][0][field] = value
    result = _run_cli(_write_case(tmp_path, _receipt(), capture=capture))
    assert result.returncode == 20, f"{result.returncode}: {result.stderr}"
    assert "Traceback" not in result.stderr
    assert "OS_EVIDENCE_RECORD_INVALID" in result.stdout


def test_phasea_f2_engine_treats_a_directly_built_malformed_capture_as_inadmissible():
    """Defense in depth: a malformed capture object handed straight to the
    engine is NOT_OBSERVED, never a ``TypeError`` escaping the verdict."""
    malformed = OsEvidenceCapture(
        schema_version="stage-b-os-evidence.v1",
        probe_execution_id=EXECUTION_ID,
        child_pid=CHILD_PID,
        window=CaptureWindow(WINDOW_START, WINDOW_END, STARTED_MONOTONIC_NS,
                             FINISHED_MONOTONIC_NS, BOOT_ID),
        predicate='subsystem == "com.apple.sandbox.reporting"',
        command=("/usr/bin/log", "show"),
        records=(RawOsRecord(
            record_id="r1", timestamp=RECORD_TIMESTAMP, sender="kernel",
            subsystem="com.apple.sandbox.reporting", category="violation",
            event_message=f"Sandbox: Python({CHILD_PID}) deny(1) network-outbound "
                          f"{RESOLVER_TARGET}",
            verbatim_line=12345),),
        loss_reported=False, query_status="COMPLETE",
        capture_digest="0" * 64, normalized_digest="0" * 64,
        evidence_path=OS_EVIDENCE_REF)
    result = _engine(_receipt(), capture=malformed)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["verdict"] != "PASS"
    assert result["derived"]["c12_pass_eligible"] is False


# ---------------------------------------------------------------------------
# Phase-A remediation F3: the receipt's declared evidence reference must
# resolve to the evidence actually used, and the resolved path + digest must be
# echoed so a PASS is auditable back to concrete evidence.
# ---------------------------------------------------------------------------

def test_phasea_f3_flag_cannot_substitute_for_a_missing_declared_capture(tmp_path):
    receipt = _receipt()
    path = _write_case(tmp_path, receipt,
                       declared_capture_ref="missing-capture.json")
    result = _run_cli(path, "--os-evidence-capture", str(tmp_path / "capture.json"))
    assert result.returncode == 20, result.stdout
    assert result.returncode != 0
    assert "PASS" not in result.stdout
    assert "EVIDENCE_REFERENCE_BINDING_VIOLATION" in result.stderr


def test_phasea_f3_flag_cannot_substitute_for_a_missing_declared_artifact(tmp_path):
    receipt = _receipt()
    path = _write_case(tmp_path, receipt,
                       declared_artifact_ref="missing-artifact.json")
    result = _run_cli(path, "--target-safety-artifact",
                      str(tmp_path / "target-safety.json"))
    assert result.returncode == 20, result.stdout
    assert "PASS" not in result.stdout
    assert "EVIDENCE_REFERENCE_BINDING_VIOLATION" in result.stderr


def test_phasea_f3_flag_pointing_at_other_evidence_is_rejected(tmp_path):
    """A declared reference is authoritative: a different supplied file is a mismatch."""
    receipt = _receipt()
    path = _write_case(tmp_path, receipt)
    other = tmp_path / "other-capture.json"
    other.write_text(json.dumps(_capture()), encoding="utf-8")
    result = _run_cli(path, "--os-evidence-capture", str(other))
    assert result.returncode == 20, result.stdout
    assert "PASS" not in result.stdout
    assert "EVIDENCE_REFERENCE_BINDING_VIOLATION" in result.stderr


def test_phasea_f3_pass_control_echoes_resolved_evidence_path_and_digest(tmp_path):
    capture = _capture()
    path = _write_case(tmp_path, _receipt(), capture=capture)
    result = _run_cli(path)
    assert result.returncode == 0, result.stderr
    payload = _cli_payload(result)
    assert payload["verdict"] == "PASS"
    evidence = payload["evidence"]
    assert Path(evidence["os_evidence_capture"]["path"]).resolve() == (
        tmp_path / "capture.json").resolve()
    assert evidence["os_evidence_capture"]["capture_digest"] == capture["capture_digest"]
    assert Path(evidence["target_safety_artifact"]["path"]).resolve() == (
        tmp_path / "target-safety.json").resolve()
    assert evidence["target_safety_artifact"]["artifact_digest"] == (
        _artifact()["artifact_digest"])


def test_phasea_f3_matching_flag_override_is_still_pass(tmp_path):
    """Supplying the declared evidence explicitly is not a mismatch."""
    receipt = _receipt()
    path = _write_case(tmp_path, receipt)
    result = _run_cli(path,
                      "--os-evidence-capture", str(tmp_path / "capture.json"),
                      "--target-safety-artifact", str(tmp_path / "target-safety.json"))
    assert result.returncode == 0, result.stderr
    assert _cli_payload(result)["verdict"] == "PASS"


# ---------------------------------------------------------------------------
# Blocker 1b / F-B: the row's declared window is read more than once.  A
# stateful Mapping can return a binding-failing window to the bounding read and
# a binding-holding window to the envelope read, admitting a record the first
# declared window cannot explain.  The row window is snapshotted once so one
# consistent declaration governs the whole C12 derivation.
# ---------------------------------------------------------------------------

class _StatefulAttributionWindowRow(Mapping):
    """A hostname row whose ``get("attribution_window")`` changes between reads."""

    def __init__(self, base: dict, first_window: dict, later_window: dict) -> None:
        self._base = dict(base)
        self._first = first_window
        self._later = later_window
        self._reads = 0

    def __getitem__(self, key):
        return self._base[key]

    def __iter__(self):
        return iter(self._base)

    def __len__(self):
        return len(self._base)

    def get(self, key, default=None):
        if key == "attribution_window":
            self._reads += 1
            return self._first if self._reads == 1 else self._later
        return self._base.get(key, default)


def test_phasea_fb_stateful_row_window_is_not_admitted():
    """The declared window is disjoint from the capture; a stateful ``get``
    returns the capture window to the second read.  One snapshot must govern
    both reads, so the declared disjoint window fails the envelope, not PASS."""
    declared_disjoint = {
        "started_monotonic_ns": STARTED_MONOTONIC_NS,
        "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
        "started_at": "2020-01-01T00:00:00+00:00",
        "finished_at": "2020-01-01T00:00:01+00:00",
        "boot_id": BOOT_ID,
    }
    binding_window = {
        "started_monotonic_ns": STARTED_MONOTONIC_NS,
        "finished_monotonic_ns": FINISHED_MONOTONIC_NS,
        "started_at": WINDOW_START, "finished_at": WINDOW_END, "boot_id": BOOT_ID,
    }
    receipt = _receipt()
    base_row = dict(receipt["network"]["probes"][HOSTNAME])
    base_row["attribution_window"] = declared_disjoint
    receipt["network"]["probes"][HOSTNAME] = _StatefulAttributionWindowRow(
        base_row, declared_disjoint, binding_window)
    result = _engine(receipt)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["verdict"] != "PASS"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["failure_code"] == "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"


# ---------------------------------------------------------------------------
# Issue 2 / F-C: the embedded worker subreceipt is not cross-checked, so a
# worker namespace that contradicts the outer hostname row still PASSes.  A5 /
# spec 7.1 bind the OS evidence -> probe execution -> receipt row chain; a
# declared worker hostname row must agree with the outer row on every
# attribution-relevant field.
# ---------------------------------------------------------------------------

def _mirror_worker_hostname_row(receipt: dict, override: dict | None = None) -> None:
    """Mirror the (already path-bound) outer row into ``worker_receipt``.

    ``_write_case`` rewrites the outer row's ``os_evidence_ref`` to the on-disk
    capture name, so the mirror is built after that rewrite; ``override`` then
    injects the disagreement under test.
    """
    outer_row = receipt["network"]["probes"][HOSTNAME]
    worker_row = copy.deepcopy(outer_row)
    if override:
        worker_row.update(override)
    receipt["worker_receipt"] = {
        "schema_version": WORKER_SCHEMA_VERSION_V2,
        "network": {"probes": {HOSTNAME: worker_row}},
    }


@pytest.mark.parametrize("override", [
    pytest.param({"process_identity": CHILD_PID + 1}, id="process_identity"),
    pytest.param({"probe_execution_id": f"{RUN_ID}:other"}, id="probe_execution_id"),
    pytest.param({"attribution_window": dict(MONOTONIC_ONLY_ATTRIBUTION_WINDOW)},
                 id="attribution_window"),
    pytest.param({"attempted": False}, id="attempted"),
    pytest.param({"denied_stage": "TRANSPORT"}, id="denied_stage"),
    pytest.param({"connected": True}, id="connected"),
    pytest.param({"transmitted_bytes": 5}, id="transmitted_bytes"),
    pytest.param({"os_evidence_ref": "evidence/other.ndjson"}, id="os_evidence_ref"),
])
def test_phasea_fc_disagreeing_embedded_worker_row_never_passes(tmp_path, override):
    receipt = _receipt()
    path = _write_case(tmp_path, receipt)
    _mirror_worker_hostname_row(receipt, override=override)
    path.write_text(json.dumps(receipt), encoding="utf-8")
    result = _run_cli(path)
    assert result.returncode == 20, result.stdout
    payload = _cli_payload(result)
    assert payload["verdict"] != "PASS"
    assert payload["derived"]["c12_pass_eligible"] is False
    assert payload["failure_code"] == "ATTRIBUTION_LINKAGE_BROKEN"
    assert payload["failing_predicate"] == "C12"


def test_phasea_fc_disagreeing_worker_row_is_named_by_the_engine():
    receipt = _receipt()
    _mirror_worker_hostname_row(receipt, override={"process_identity": CHILD_PID + 1})
    result = _engine(receipt)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "ATTRIBUTION_LINKAGE_BROKEN"
    assert result["failing_predicate"] == "C12"


def test_phasea_fc_agreeing_embedded_worker_row_is_still_pass(tmp_path):
    """The matching control: a worker row that mirrors the outer row PASSes."""
    receipt = _receipt()
    path = _write_case(tmp_path, receipt)
    _mirror_worker_hostname_row(receipt)
    path.write_text(json.dumps(receipt), encoding="utf-8")
    result = _run_cli(path)
    assert result.returncode == 0, result.stderr
    payload = _cli_payload(result)
    assert payload["verdict"] == "PASS"
    assert payload["derived"]["c12_pass_eligible"] is True


# ---------------------------------------------------------------------------
# Issue 3 / F-D: repeatability ignores the presence shape of the wall-clock
# bounds because ``_VARIANT_KEYS`` drops ``started_at``/``finished_at`` at every
# depth.  Timestamp VALUES may legitimately vary; the presence of a usable
# wall-clock pair is structural and must be compared.
# ---------------------------------------------------------------------------

def test_phasea_fd_wall_clock_presence_change_is_a_repeatability_difference(tmp_path):
    """A wall-clock-bounded receipt and a monotonic-only receipt are not the
    same structural observation, so ``--repeat-receipt`` must report a
    repeatability difference rather than sampling them as identical."""
    first = _receipt()
    first_path = _write_case(tmp_path, first)
    second = copy.deepcopy(first)
    window = second["network"]["probes"][HOSTNAME]["attribution_window"]
    del window["started_at"]
    del window["finished_at"]
    second_path = tmp_path / "repeat.json"
    second_path.write_text(json.dumps(second), encoding="utf-8")
    result = _run_cli(first_path, "--repeat-receipt", str(second_path))
    assert result.returncode == 20, result.stdout
    assert result.stdout.strip() == ""
    assert "REPEATABILITY_MISMATCH" in result.stderr
    assert "wall_clock_presence" in result.stderr


def test_phasea_fd_timestamp_value_differences_are_still_repeatable(tmp_path):
    """The matching control: differing timestamp VALUES remain repeatable."""
    first = _receipt()
    first_path = _write_case(tmp_path, first)
    second = copy.deepcopy(first)
    window = second["network"]["probes"][HOSTNAME]["attribution_window"]
    window["started_at"] = "2026-09-13T12:00:00.200000+00:00"
    window["finished_at"] = "2026-09-13T12:00:00.800000+00:00"
    second_path = tmp_path / "repeat.json"
    second_path.write_text(json.dumps(second), encoding="utf-8")
    result = _run_cli(first_path, "--repeat-receipt", str(second_path))
    assert result.returncode == 0, result.stderr
    assert _cli_payload(result)["verdict"] == "PASS"
