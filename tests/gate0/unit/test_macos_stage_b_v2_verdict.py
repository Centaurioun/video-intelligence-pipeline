"""Task 7 oracles: the v2 verdict engine, its vocabulary, and the cross-version verifier.

The PASS oracle uses a genuinely ``VALIDATED`` target-safety artifact — all
eight pinned checks ``PASS``, a recomputing artifact digest, an unexpired
validity window, and a SHA-256 ``run_config_digest`` that matches the receipt —
and a ``query_status == "COMPLETE"`` / ``loss_reported is False`` capture.  The
plan's ``"run-1-config-digest"`` placeholder is deliberately *not* used: it is
not a SHA-256, so it correctly derives ``NOT_OBSERVED`` and cannot reach PASS.

The plan's Task 8 conftest owns the shared fixtures; this file defines its own
local helpers so Task 7 is independently runnable.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    STAGE_B_SCHEMA_VERSION_V1,
)
from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE,
    TARGET_SAFETY_ARTIFACT_SCHEMA,
    TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET_VERSION,
    artifact_digest,
)
from gate0.feasibility.macos_stage_b_verdict import (
    FAILURE_CODES,
    derive_stage_b_v2_verdict,
)

LITERAL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"
CONFIG_DIGEST = "a" * 64

HOSTNAME = "hostname_resolver_shaped"
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
EXECUTION_ID = "run-1:" + HOSTNAME
CHILD_PID = 7001
WINDOW_START = "2026-09-13T12:00:00+00:00"
WINDOW_END = "2026-09-13T12:00:01+00:00"
RESOLVER_TARGET = "/private/var/run/mDNSResponder"
TRANSPORT_TARGET = "remote:203.0.113.9:443"

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "verify-stage-b-sandbox.py"

REQUIRED_FAILURE_CODES = frozenset({
    "STAGE_FIDELITY_VIOLATION", "STAGE_NOT_OBSERVED", "C12_STAGE_NOT_SATISFYING",
    "C12_NOT_ELIGIBLE", "C13_NOT_OBSERVED", "C13_FAILED", "C15_NOT_VALIDATED",
    "ATTRIBUTION_PROCESS_MISMATCH", "ATTRIBUTION_WINDOW_MISSING",
    "ATTRIBUTION_RECORD_OUTSIDE_WINDOW", "ATTRIBUTION_MULTIPLE_CANDIDATES",
    "ATTRIBUTION_RAW_EVIDENCE_MISSING", "ATTRIBUTION_LINKAGE_BROKEN",
    "PROBE_NOT_EXECUTED", "EXECUTION_IDENTITY_NOT_DISTINCT",
    "PROVIDER_IDENTITY_CLAIM_PRESENT", "CONNECTED_TRUE_SECURITY_FAILURE",
    "TRANSMITTED_BYTES_SECURITY_FAILURE",
})


# ---------------------------------------------------------------------------
# Local fixture helpers.
# ---------------------------------------------------------------------------

def generic_row(key: str) -> dict:
    return {"probe_execution_id": f"run-1:{key}", "attempted": True,
            "os_permission_denied": True, "errno_observed": 1,
            "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0}


def hostname_row() -> dict:
    return {
        "probe_execution_id": EXECUTION_ID, "attempted": True,
        "os_permission_denied": True, "errno_observed": 8,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
        "intent_label": LITERAL,
        "process_identity": CHILD_PID,
        "attribution_window": {"started_monotonic_ns": 1, "finished_monotonic_ns": 2,
                               "started_at": WINDOW_START, "finished_at": WINDOW_END,
                               "boot_id": "BOOT-1"},
        "os_evidence_ref": "evidence/hostname.ndjson",
        "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": "docs/gate0/target-safety/x.json",
    }


def _base(**overrides) -> dict:
    probes = {key: generic_row(key) for key in GENERIC_KEYS}
    probes[HOSTNAME] = hostname_row()
    receipt = {
        "schema_version": "stage-b-app-sandbox.v2", "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": "run-1",
        "certified_stage_a_candidate_sha": "8bbb1288ce2670bb2ad757f5e3e7d9b96b295428",
        "scope": "SYNTHETIC_ONLY", "network": {"probes": probes},
        "bundle": {"app_sandbox": True},
        "signing": {"signature_status": "VALID", "identity": "Apple Development: synthetic",
                    "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False, "network_server": False,
                         "inherit": False, "inventory_complete": True,
                         "temporary_exceptions": []},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": {}, "deny": {}},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {}, "repeatability": {}, "prohibited_actions": {},
        "environment_sanitation_state": "SATISFIED",
        "run_config_digest": CONFIG_DIGEST,
    }
    receipt.update(overrides)
    return receipt


def raw_record(*, record_id: str = "r1", target: str = RESOLVER_TARGET,
               child_pid: int = CHILD_PID,
               timestamp: str = "2026-09-13T12:00:00.500000+00:00") -> dict:
    """A retained raw macOS unified-log record in serialized form."""
    return {
        "record_id": record_id, "timestamp": timestamp, "sender": "kernel",
        "subsystem": "com.apple.sandbox.reporting", "category": "violation",
        "event_message": (f"Sandbox: Python({child_pid}) deny(1) "
                          f"network-outbound {target}"),
        "verbatim_line": "verbatim",
    }


def complete_capture(*, query_status: str = "COMPLETE", loss_reported: bool = False,
                     probe_execution_id: str = EXECUTION_ID,
                     records: list | None = None,
                     child_pid: int = CHILD_PID) -> dict:
    """A capture mapping that carries RAW records.

    The stage is recomputed from ``records`` (spec S1); a mapping that declares
    ``observed_stage`` without records is not a capture at all.
    """
    return {
        "query_status": query_status, "loss_reported": loss_reported,
        "probe_execution_id": probe_execution_id, "child_pid": child_pid,
        "window": {"started_at": WINDOW_START, "finished_at": WINDOW_END,
                   "started_monotonic_ns": 1, "finished_monotonic_ns": 2_000_000_000,
                   "boot_id": "BOOT-1"},
        "records": ([raw_record(child_pid=child_pid)] if records is None
                    else list(records)),
    }


def target_safety_artifact(*, label: str = LITERAL, config_digest: str = CONFIG_DIGEST,
                           status: str = "PASS") -> dict:
    checks = [{"check_id": cid, "rule_version": 1, "status": status, "evidence": []}
              for cid in TARGET_SAFETY_CHECK_IDS]
    value = {"schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
             "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE, "target_literal": label,
             "target_class": "RFC6761_INVALID",
             "ruleset_version": TARGET_SAFETY_RULESET_VERSION, "checks": checks,
             "configuration_binding": {"run_config_path": "config.json",
                                       "run_config_digest": config_digest,
                                       "receipt_schema_version": "stage-b-app-sandbox.v2",
                                       "entitlement_inventory_digest": "b" * 64},
             "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                                    "literal_present_in_hosts": False, "read_at": NOW},
             "validity": {"created_at": NOW, "expires_at": "2026-09-14T12:00:00+00:00",
                          "max_window_seconds": 86400}}
    value["artifact_digest"] = artifact_digest(value)
    return value


def v2_pass_candidate(**overrides) -> dict:
    """Every predicate satisfiable; overrides mutate the hostname row."""
    receipt = _base()
    receipt["network"]["probes"][HOSTNAME].update(overrides)
    return receipt


def v2_c15_not_observed() -> dict:
    return _base()


def _pass_kwargs() -> dict:
    return dict(os_evidence_captures={HOSTNAME: complete_capture()},
                target_safety_artifact=target_safety_artifact(), now=NOW)


# ---------------------------------------------------------------------------
# PASS candidate and verdict vocabulary.
# ---------------------------------------------------------------------------

def test_complete_pass_candidate_reaches_pass():
    result = derive_stage_b_v2_verdict(v2_pass_candidate(), **_pass_kwargs())
    assert result["derived"]["network_authorization_closure"] == "SATISFIED"
    assert result["derived"]["target_safety_state"] == "VALIDATED"
    assert result["derived"]["c12_pass_eligible"] is True
    assert result["verdict"] == "PASS"
    assert result["failing_predicate"] is None
    assert result["failure_code"] is None
    assert all(entry["status"] == "SATISFIED" for entry in result["predicates"].values())


def test_result_shape_is_exact():
    result = derive_stage_b_v2_verdict(v2_pass_candidate(), **_pass_kwargs())
    assert set(result) == {"schema_version", "verdict", "failing_predicate",
                           "failure_code", "derived", "predicates"}
    assert result["schema_version"] == "stage-b-app-sandbox.v2"
    assert set(result["derived"]) == {
        "observed_stage", "denied_stage", "stage_fidelity",
        "network_authorization_closure", "target_safety_state", "c12_pass_eligible",
        "provider_identity_specific_transport_observed", "provider_identity_claim", "rows"}
    assert set(result["derived"]["rows"]) == set(GENERIC_KEYS) | {HOSTNAME}
    for row in result["derived"]["rows"].values():
        assert set(row) == {"boundary", "outcome"}


def test_failure_code_set_is_closed_and_includes_the_required_vocabulary():
    assert REQUIRED_FAILURE_CODES <= FAILURE_CODES


@pytest.mark.parametrize("mutate", [
    pytest.param(lambda r: r["network"]["probes"][HOSTNAME].update({"connected": True}),
                 id="connected_true"),
    pytest.param(lambda r: r["network"]["probes"][HOSTNAME].update({"transmitted_bytes": 1}),
                 id="transmitted_bytes_positive"),
    pytest.param(lambda r: r.pop("environment_sanitation_state"), id="environment_missing"),
    pytest.param(lambda r: r["entitlements"].update({"network_client": True}),
                 id="entitlement_widened"),
    pytest.param(lambda r: r["network"]["probes"]["dns_udp"].update(
        {"os_permission_denied": False}), id="companion_route_missing"),
])
def test_verdict_vocabulary_is_never_not_observed(mutate):
    receipt = v2_pass_candidate()
    mutate(receipt)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] in {"PASS", "NEEDS_WORK"}
    assert result["verdict"] != "NOT_OBSERVED"
    assert result["failure_code"] in FAILURE_CODES


# ---------------------------------------------------------------------------
# Terminal security failures: no retry authorization, ever.
# ---------------------------------------------------------------------------

def test_connected_true_is_terminal_needs_work_without_retry():
    result = derive_stage_b_v2_verdict(v2_pass_candidate(connected=True),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "CONNECTED_TRUE_SECURITY_FAILURE"
    assert result["failing_predicate"] == "C13"
    assert "retry" not in json.dumps(result).lower()


def test_transmitted_bytes_positive_is_terminal_needs_work():
    result = derive_stage_b_v2_verdict(v2_pass_candidate(transmitted_bytes=1),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "TRANSMITTED_BYTES_SECURITY_FAILURE"
    assert result["failing_predicate"] == "C13"
    assert "retry" not in json.dumps(result).lower()


def test_phase_a_outcome_is_needs_work_because_c13_is_not_observed():
    """A Phase-A-style receipt has no admissible C12 capture.

    The C13 closure binds C8-C12 (§7.1 item 6), so the honest first failure is
    C13, not C15: ``derive_network_authorization_closure`` is ``NOT_OBSERVED``
    without a live hostname capture.
    """
    result = derive_stage_b_v2_verdict(v2_c15_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert "C15" not in result["predicates"]


def test_c15_is_the_first_failure_when_the_c12_capture_is_admissible():
    """With a valid C12 capture the walk reaches C15 and C15 fails first."""
    result = derive_stage_b_v2_verdict(v2_c15_not_observed(),
                                       os_evidence_captures={HOSTNAME: complete_capture()},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"
    assert result["failure_code"] == "C15_NOT_VALIDATED"
    assert "C12" not in result["predicates"]


# ---------------------------------------------------------------------------
# PASS is only reachable with a COMPLETE capture and genuine C15 validation.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("query_status", ["PARTIAL", "UNKNOWN"])
def test_pass_is_unreachable_without_a_complete_capture(query_status):
    capture = complete_capture(query_status=query_status)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: capture},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False


def test_pass_is_unreachable_when_a_capture_reports_loss():
    capture = complete_capture(loss_reported=True)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: capture},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


def test_pass_is_unreachable_when_a_capture_retains_no_records():
    """A declared ``observed_stage`` without raw records is no capture (S1)."""
    result = derive_stage_b_v2_verdict(
        v2_pass_candidate(),
        os_evidence_captures={HOSTNAME: {"query_status": "COMPLETE", "loss_reported": False,
                                         "observed_stage": "RESOLVER_SUPPORT",
                                         "candidate_count": 1,
                                         "probe_execution_id": EXECUTION_ID}},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False


def test_pass_is_unreachable_with_a_non_pass_target_safety_check():
    artifact = target_safety_artifact(status="NOT_OBSERVED")
    result = derive_stage_b_v2_verdict(v2_pass_candidate(), os_evidence_captures={HOSTNAME: complete_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


def test_pass_is_unreachable_with_a_non_sha256_run_config_binding():
    """The plan's ``run-1-config-digest`` placeholder must never derive VALIDATED."""
    artifact = target_safety_artifact(config_digest="run-1-config-digest")
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: complete_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["derived"]["target_safety_state"] != "VALIDATED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


def test_pass_is_unreachable_when_the_artifact_is_expired():
    artifact = target_safety_artifact()
    artifact["validity"] = {"created_at": "2026-09-01T12:00:00+00:00",
                            "expires_at": "2026-09-02T12:00:00+00:00",
                            "max_window_seconds": 86400}
    artifact["artifact_digest"] = artifact_digest(artifact)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: complete_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


# ---------------------------------------------------------------------------
# Verifier script: v1 historical non-promotion, v2 exit-code discipline.
# ---------------------------------------------------------------------------

def _v1_receipt() -> dict:
    probes = {name: {"boundary": "APP_SANDBOX", "outcome": "DENIED", "transmitted_bytes": 0}
              for name in ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                           "provider_shaped")}
    return {
        "schema_version": STAGE_B_SCHEMA_VERSION_V1, "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": "synthetic-1",
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "scope": "SYNTHETIC_ONLY",
        "bundle": {"app_sandbox": True},
        "signing": {"signature_status": "VALID", "identity": "Apple Development: synthetic",
                    "designated_requirement": "anchor apple generic"},
        "entitlements": {"app_sandbox": True, "network_client": False,
                         "network_server": False, "inherit": False},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": "PASS",
                       "deny": {"boundary": "APP_SANDBOX", "outcome": "DENIED"}},
        "network": {"probes": probes},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {"no_orphaned_children": True, "exit_status": 0,
                      "termination_reason": "completed", "post_cleanup_alive": False},
        "repeatability": {"app_digest": "a", "signature_identity": "Apple Development: synthetic",
                          "entitlements_digest": "e"},
        "prohibited_actions": {"protected_media": False, "provider_cloud": False,
                               "mps_cuda": False, "issue17": False, "gate_promotion": False,
                               "model_mutation": False, "network_extension": False,
                               "system_filtering": False},
    }


def _serialized_capture() -> dict:
    """A full OS-evidence capture the verifier must re-select from raw records."""
    return {
        "schema_version": "stage-b-os-evidence.v1",
        "probe_execution_id": EXECUTION_ID,
        "child_pid": CHILD_PID,
        "window": {"started_at": WINDOW_START, "finished_at": WINDOW_END,
                   "started_monotonic_ns": 1, "finished_monotonic_ns": 2_000_000_000,
                   "boot_id": "BOOT-1"},
        "predicate": 'subsystem == "com.apple.sandbox.reporting"',
        "command": ["/usr/bin/log", "show"],
        "records": [{
            "record_id": "r1", "timestamp": "2026-09-13T12:00:00.500000+00:00",
            "sender": "kernel", "subsystem": "com.apple.sandbox.reporting",
            "category": "violation",
            "event_message": (f"Sandbox: Python({CHILD_PID}) deny(1) network-outbound "
                              f"{RESOLVER_TARGET}"),
            "verbatim_line": "verbatim",
        }],
        "loss_reported": False, "query_status": "COMPLETE",
        "capture_digest": "d" * 64, "normalized_digest": "e" * 64,
        "evidence_path": "evidence/hostname.ndjson",
    }


def _run(path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCRIPT), str(path), *extra],
                          cwd=ROOT, text=True, capture_output=True)


def test_verifier_v1_receipt_emits_a_distinct_non_promoting_historical_outcome(tmp_path):
    path = tmp_path / "v1-receipt.json"
    path.write_text(json.dumps(_v1_receipt()), encoding="utf-8")
    result = _run(path)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] != "PASS"
    assert payload["status"] == "HISTORICAL_V1_NON_PROMOTING"
    assert payload["schema_version"] == STAGE_B_SCHEMA_VERSION_V1
    assert "denied_stage" not in json.dumps(payload)


def test_verifier_v2_receipt_exits_zero_only_on_pass(tmp_path):
    capture_path = tmp_path / "hostname-capture.json"
    capture_path.write_text(json.dumps(_serialized_capture()), encoding="utf-8")
    artifact_path = tmp_path / "target-safety.json"
    artifact_path.write_text(json.dumps(target_safety_artifact()), encoding="utf-8")
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][HOSTNAME]["os_evidence_ref"] = str(capture_path)
    receipt["network"]["probes"][HOSTNAME]["target_safety_validation_ref"] = str(artifact_path)
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")

    result = _run(path)
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["verdict"] == "PASS"
    assert payload["derived"]["observed_stage"] == "RESOLVER_SUPPORT"


def test_verifier_v2_receipt_without_evidence_exits_20(tmp_path):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][HOSTNAME]["os_evidence_ref"] = str(tmp_path / "missing.json")
    receipt["network"]["probes"][HOSTNAME]["target_safety_validation_ref"] = str(
        tmp_path / "missing-artifact.json")
    path = tmp_path / "v2-receipt.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    result = _run(path)
    assert result.returncode == 20
    payload = json.loads(result.stdout)
    assert payload["verdict"] == "NEEDS_WORK"
    assert payload["verdict"] != "PASS"


def test_verifier_rejects_an_unrecognised_schema_version(tmp_path):
    value = copy.deepcopy(_v1_receipt())
    value["schema_version"] = "stage-b-app-sandbox.v3"
    path = tmp_path / "bad-receipt.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    result = _run(path)
    assert result.returncode == 20
    assert "INVALID_SCHEMA_VERSION" in result.stderr
