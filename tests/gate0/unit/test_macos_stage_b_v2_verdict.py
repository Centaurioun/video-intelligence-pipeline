"""Task 7 oracles: the v2 verdict engine, its vocabulary, and the cross-version verifier.

The PASS oracle uses a genuinely ``VALIDATED`` target-safety artifact — all
eight pinned checks ``PASS``, a recomputing artifact digest, an unexpired
validity window, and a SHA-256 ``run_config_digest`` that matches the receipt —
and a ``query_status == "COMPLETE"`` / ``loss_reported is False`` capture.  The
plan's ``"run-1-config-digest"`` placeholder is deliberately *not* used: it is
not a SHA-256, so it correctly derives ``NOT_OBSERVED`` and cannot reach PASS.

N-row coverage in this file:

* **N9** -> ``test_connected_true_is_terminal_needs_work_without_retry``
* **N10** -> ``test_transmitted_bytes_positive_is_terminal_needs_work``
* **N22** -> ``test_n22_transport_stage_is_recorded_but_never_c12_satisfying``

The full N1-N24 coverage map lives in
``test_macos_stage_b_v2_repeatability.py``.

The shared receipt/capture/target-safety factories live in
``tests/gate0/conftest.py`` (Task 8); this file no longer defines local
duplicates.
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

import conftest as _shared

LITERAL = _shared.LITERAL
NOW = _shared.NOW
CONFIG_DIGEST = _shared.RUN_CONFIG_DIGEST

HOSTNAME = _shared.HOSTNAME
GENERIC_KEYS = _shared.GENERIC_KEYS
EXECUTION_ID = _shared.EXECUTION_ID
CHILD_PID = _shared.CHILD_PID
WINDOW_START = _shared.WINDOW_START
WINDOW_END = _shared.WINDOW_END
RESOLVER_TARGET = _shared.RESOLVER_TARGET
TRANSPORT_TARGET = _shared.TRANSPORT_TARGET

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
# Shared fixture factories (Task 8 migration).
#
# The local duplicates of the v2 row / capture / target-safety builders are
# gone: the shared factories and the five required fixture classes live in
# tests/gate0/conftest.py.  This file requests ``v2_pass_candidate``,
# ``v2_c15_not_observed``, ``v2_capture`` and ``target_safety_artifact`` by
# pytest injection, so one source defines the receipt envelope.
# ---------------------------------------------------------------------------

def _pass_kwargs(capture, artifact) -> dict:
    return dict(os_evidence_captures={HOSTNAME: capture},
                target_safety_artifact=artifact, now=NOW)



# ---------------------------------------------------------------------------
# PASS candidate and verdict vocabulary.
# ---------------------------------------------------------------------------

def test_complete_pass_candidate_reaches_pass(v2_pass_candidate, v2_capture,
                                              target_safety_artifact):
    result = derive_stage_b_v2_verdict(
        v2_pass_candidate(), **_pass_kwargs(v2_capture(), target_safety_artifact()))
    assert result["derived"]["network_authorization_closure"] == "SATISFIED"
    assert result["derived"]["target_safety_state"] == "VALIDATED"
    assert result["derived"]["c12_pass_eligible"] is True
    assert result["verdict"] == "PASS"
    assert result["failing_predicate"] is None
    assert result["failure_code"] is None
    assert all(entry["status"] == "SATISFIED" for entry in result["predicates"].values())


def test_result_shape_is_exact(v2_pass_candidate, v2_capture, target_safety_artifact):
    result = derive_stage_b_v2_verdict(
        v2_pass_candidate(), **_pass_kwargs(v2_capture(), target_safety_artifact()))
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
def test_verdict_vocabulary_is_never_not_observed(v2_pass_candidate,
                                                  target_safety_artifact, mutate):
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

def test_connected_true_is_terminal_needs_work_without_retry(v2_pass_candidate,
                                                             target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(connected=True),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "CONNECTED_TRUE_SECURITY_FAILURE"
    assert result["failing_predicate"] == "C13"
    assert "retry" not in json.dumps(result).lower()


def test_transmitted_bytes_positive_is_terminal_needs_work(v2_pass_candidate,
                                                           target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_pass_candidate(transmitted_bytes=1),
                                       os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failure_code"] == "TRANSMITTED_BYTES_SECURITY_FAILURE"
    assert result["failing_predicate"] == "C13"
    assert "retry" not in json.dumps(result).lower()


def test_phase_a_outcome_is_needs_work_because_c13_is_not_observed(v2_c15_not_observed):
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


def test_c15_is_the_first_failure_when_the_c12_capture_is_admissible(
        v2_c15_not_observed, v2_capture):
    """With a valid C12 capture the walk reaches C15 and C15 fails first."""
    result = derive_stage_b_v2_verdict(v2_c15_not_observed(),
                                       os_evidence_captures={HOSTNAME: v2_capture()},
                                       target_safety_artifact=None, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"
    assert result["failure_code"] == "C15_NOT_VALIDATED"
    assert "C12" not in result["predicates"]


# ---------------------------------------------------------------------------
# PASS is only reachable with a COMPLETE capture and genuine C15 validation.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("query_status", ["PARTIAL", "UNKNOWN"])
def test_pass_is_unreachable_without_a_complete_capture(
        v2_pass_candidate, v2_capture, target_safety_artifact, query_status):
    capture = v2_capture(query_status=query_status)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: capture},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False


def test_pass_is_unreachable_when_a_capture_reports_loss(v2_pass_candidate,
                                                          v2_capture,
                                                          target_safety_artifact):
    capture = v2_capture(loss_reported=True)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: capture},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


def test_pass_is_unreachable_when_a_capture_retains_no_records(v2_pass_candidate,
                                                               target_safety_artifact):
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


def test_pass_is_unreachable_with_a_non_pass_target_safety_check(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    artifact = target_safety_artifact(status="NOT_OBSERVED")
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: v2_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


def test_pass_is_unreachable_with_a_non_sha256_run_config_binding(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    """The plan's ``run-1-config-digest`` placeholder must never derive VALIDATED."""
    artifact = target_safety_artifact(config_digest="run-1-config-digest")
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: v2_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["derived"]["target_safety_state"] != "VALIDATED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


def test_pass_is_unreachable_when_the_artifact_is_expired(v2_pass_candidate,
                                                          v2_capture,
                                                          target_safety_artifact):
    artifact = target_safety_artifact()
    artifact["validity"] = {"created_at": "2026-09-01T12:00:00+00:00",
                            "expires_at": "2026-09-02T12:00:00+00:00",
                            "max_window_seconds": 86400}
    artifact["artifact_digest"] = artifact_digest(artifact)
    result = derive_stage_b_v2_verdict(v2_pass_candidate(),
                                       os_evidence_captures={HOSTNAME: v2_capture()},
                                       target_safety_artifact=artifact, now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C15"


# ---------------------------------------------------------------------------
# N22: TRANSPORT is a factual stage but never C12-satisfying (spec S9).
# ---------------------------------------------------------------------------

def test_n22_transport_stage_is_recorded_but_never_c12_satisfying(
        v2_c12_stage_case, v2_stage_capture, target_safety_artifact):
    from gate0.feasibility.macos_stage_b_contract import (
        C12_SATISFYING_STAGES,
        STAGE_VOCABULARY,
    )

    # The vocabulary keeps TRANSPORT; only RESOLVER_SUPPORT can satisfy C12.
    assert "TRANSPORT" in STAGE_VOCABULARY
    assert C12_SATISFYING_STAGES == frozenset({"RESOLVER_SUPPORT"})

    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="TRANSPORT", asserted_stage="TRANSPORT"),
        os_evidence_captures={HOSTNAME: v2_stage_capture("TRANSPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == "NEEDS_WORK"
    assert result["verdict"] != "PASS"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["derived"]["denied_stage"] == "TRANSPORT"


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


def test_verifier_v2_receipt_exits_zero_only_on_pass(tmp_path, v2_pass_candidate,
                                                     v2_capture, target_safety_artifact):
    capture_path = tmp_path / "hostname-capture.json"
    capture_path.write_text(json.dumps(v2_capture()), encoding="utf-8")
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


def test_verifier_v2_receipt_without_evidence_exits_20(tmp_path, v2_pass_candidate):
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
