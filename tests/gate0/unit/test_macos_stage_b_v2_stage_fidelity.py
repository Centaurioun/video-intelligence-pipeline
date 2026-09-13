"""Task 7 oracles: stage fidelity, attribution refinement, and fixed precedence.

Every oracle here isolates **one** predicate.  Later-predicate tests supply a
genuinely valid C13 closure and a genuinely ``VALIDATED`` C15 target-safety
artifact so the reported ``failing_predicate`` can only be the one under test
(plan section 4.1).

The observed stage is always supplied through ``os_evidence_captures`` as a
``query_status == "COMPLETE"`` and ``loss_reported is False`` capture whose raw
``records`` select the candidate.  A bare ``{"observed_stage": ...}`` mapping is
not a capture: the binding Task 3/6 gate never reads a declared stage, and the
C13 closure (which binds C8-C12) refuses to select a candidate from a missing,
non-``COMPLETE``, lossy, or record-less capture.  Consequently a
transport-class or unobserved record fails at **C13**, and the reachable C12
stage failure is the declared-vs-observed fidelity violation.

The plan's Task 8 conftest owns the shared fixtures; this file defines its own
local helpers so Task 7 is independently runnable.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE,
    TARGET_SAFETY_ARTIFACT_SCHEMA,
    TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET_VERSION,
    artifact_digest,
)
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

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
SECOND_RESOLVER_TARGET = "remote:*:53"
TRANSPORT_TARGET = "remote:203.0.113.9:443"


# ---------------------------------------------------------------------------
# Local fixture helpers (Task 8 introduces the shared conftest fixtures).
# ---------------------------------------------------------------------------

def generic_row(key: str) -> dict:
    """Producer-authored generic row: PRIMITIVES ONLY. No boundary/outcome."""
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
    """A v2 receipt whose C13 inputs are all measured and whose C15 binding is real."""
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

    ``observed_stage``/``candidate_count``/``failure_code`` are deliberately
    absent: the verifier recomputes the stage from ``records`` (spec S1).  The
    ``query_status``/``loss_reported`` pair is mandatory: without it the binding
    capture gate yields no selection.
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
    """A digest-valid, current artifact bound to the exact literal and run config."""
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


def v2_c12_stage_case(*, record_stage: str, asserted_stage: str, errno=None) -> dict:
    """Every earlier predicate valid; only the stage outcome varies."""
    receipt = _base()
    row = receipt["network"]["probes"][HOSTNAME]
    row["denied_stage"] = asserted_stage
    row["errno_observed"] = errno
    row["os_permission_denied"] = record_stage != "NOT_OBSERVED"
    return receipt


def v2_c13_not_observed() -> dict:
    """Incomplete entitlement/platform basis: C13 fails before C15 is reached."""
    receipt = _base()
    receipt["entitlements"] = {"app_sandbox": True, "network_client": False,
                               "network_server": False, "inherit": False,
                               "temporary_exceptions": [], "inventory_complete": False}
    return receipt


def _stage_capture(record_stage: str) -> dict:
    """A raw-record capture whose selection class is ``record_stage``.

    ``select_single_candidate`` only ever admits ``RESOLVER_SUPPORT``; a
    transport-class record or an empty record set fails closed as
    ``NOT_OBSERVED``.  ``TRANSPORT`` therefore cannot be *admitted* here -- it
    is represented by a transport-class record to prove it is refused.
    """
    if record_stage == "TRANSPORT":
        return complete_capture(records=[raw_record(target=TRANSPORT_TARGET)])
    if record_stage == "NOT_OBSERVED":
        return complete_capture(records=[])
    return complete_capture()


# ---------------------------------------------------------------------------
# Stage predicate isolation.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("asserted,expected_verdict,expected_code", [
    ("RESOLVER_SUPPORT", "PASS", None),
    ("TRANSPORT", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
    ("NOT_OBSERVED", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
])
def test_stage_rule_is_isolated_by_supplying_every_earlier_predicate(
        asserted, expected_verdict, expected_code):
    """Only ``RESOLVER_SUPPORT`` is admissible, so fidelity is the reachable rule.

    A capture that admits a stage always admits exactly ``RESOLVER_SUPPORT``
    (``select_single_candidate`` never returns ``TRANSPORT``).  The stage
    predicate therefore fails at C12 only as a declared-vs-observed fidelity
    violation; an unobserved or transport-class record fails the C13 closure
    first (see the oracles below).
    """
    receipt = v2_c12_stage_case(record_stage="RESOLVER_SUPPORT", asserted_stage=asserted)
    result = derive_stage_b_v2_verdict(
        receipt,
        os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["verdict"] == expected_verdict
    assert result["failure_code"] == expected_code
    assert result["verdict"] != "NOT_OBSERVED"
    # The stage predicate is the last security predicate and must have been
    # reached here: every earlier predicate is supplied valid evidence.
    assert "C12" in result["predicates"]
    assert "C13" in result["predicates"] and "C15" in result["predicates"]
    if expected_verdict == "PASS":
        assert result["failing_predicate"] is None
        assert result["predicates"]["C12"]["status"] == "SATISFIED"
    else:
        assert result["failing_predicate"] == "C12"


def test_a_transport_class_record_is_never_admitted_and_fails_at_c13():
    """S9/S10 are enforced upstream: a transport-class record is not a candidate.

    ``select_single_candidate`` refuses a transport-class record, so the C13
    closure (which binds C12) is ``NOT_OBSERVED`` and the walk stops there.
    ``TRANSPORT`` is never recorded as an observed stage and never PASS-eligible.
    """
    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="TRANSPORT", asserted_stage="TRANSPORT"),
        os_evidence_captures={HOSTNAME: _stage_capture("TRANSPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["denied_stage"] == "TRANSPORT"
    assert result["derived"]["stage_fidelity"] == "VIOLATION"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


def test_an_unobserved_capture_fails_at_c13_not_at_c12():
    """A complete but empty record set admits no stage; C13 binds that too."""
    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="NOT_OBSERVED", asserted_stage="NOT_OBSERVED"),
        os_evidence_captures={HOSTNAME: _stage_capture("NOT_OBSERVED")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


def test_stage_fidelity_is_derived_as_ok_or_violation():
    ok = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="RESOLVER_SUPPORT", asserted_stage="RESOLVER_SUPPORT"),
        os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert ok["derived"]["stage_fidelity"] == "OK"

    violated = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="RESOLVER_SUPPORT", asserted_stage="TRANSPORT"),
        os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert violated["derived"]["stage_fidelity"] == "VIOLATION"


def test_errno_8_is_never_a_denial():
    """An ordinary resolver error is not an OS denial (S4/S11).

    With no admissible capture the C13 closure — which binds the C12 OS denial
    — is the honest first failure for a Phase-A-style row.
    """
    receipt = v2_c12_stage_case(record_stage="NOT_OBSERVED", asserted_stage="NOT_OBSERVED",
                                errno=8)
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


def test_a_bare_observed_stage_mapping_is_not_a_complete_capture():
    """A mapping that declares ``observed_stage`` retains no raw OS record.

    Under spec S1 the stage is never read from a declared field, so a mapping
    without ``records`` yields no selection: the C13 closure is ``NOT_OBSERVED``
    and the declared ``TRANSPORT`` stage cannot be laundered into the walk.
    """
    receipt = v2_c12_stage_case(record_stage="TRANSPORT", asserted_stage="TRANSPORT")
    result = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: {"query_status": "COMPLETE",
                                                  "loss_reported": False,
                                                  "observed_stage": "TRANSPORT",
                                                  "candidate_count": 1}},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


# ---------------------------------------------------------------------------
# Fixed precedence: C13 before C15 before C12.
# ---------------------------------------------------------------------------

def test_precedence_reports_c15_before_c12():
    """With target safety missing, the failure is C15 — never masked by the C12 rule."""
    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="RESOLVER_SUPPORT", asserted_stage="RESOLVER_SUPPORT"),
        os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=None, now=NOW)
    assert result["failing_predicate"] == "C15"
    assert result["failure_code"] == "C15_NOT_VALIDATED"
    assert "C12" not in result["predicates"]


def test_precedence_reports_c13_before_c15():
    result = derive_stage_b_v2_verdict(v2_c13_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] in {"C13_NOT_OBSERVED", "C13_FAILED"}
    assert "C15" not in result["predicates"]
    assert "C12" not in result["predicates"]


def test_precedence_stops_evaluating_after_the_first_failure():
    """Later predicates are not evaluated as if passing (plan section 4.1)."""
    result = derive_stage_b_v2_verdict(v2_c13_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert list(result["predicates"]) == [
        "schema_version", "required_fields", "C2_C3", "C5_C6_C7", "C8_C11", "C13"]


def test_precedence_reports_schema_version_first():
    receipt = _base()
    receipt["schema_version"] = "stage-b-app-sandbox.v1"
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "schema_version"
    assert result["failure_code"] == "INVALID_SCHEMA_VERSION"
    assert list(result["predicates"]) == ["schema_version"]


def test_precedence_reports_required_fields_before_entitlements():
    receipt = _base()
    del receipt["network"]["probes"][HOSTNAME]["denied_stage"]
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "required_fields"
    assert result["failure_code"] == "MISSING_REQUIRED_FIELDS"


def test_precedence_reports_c2_c3_before_c5_c6_c7():
    receipt = _base()
    receipt["entitlements"]["network_client"] = True
    del receipt["environment_sanitation_state"]
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C2_C3"
    assert result["failure_code"] == "C2_C3_ENTITLEMENT_VIOLATION"


def test_precedence_reports_c5_c6_c7_before_c8_c11():
    receipt = _base()
    del receipt["environment_sanitation_state"]
    receipt["network"]["probes"]["remote_tcp"]["os_permission_denied"] = False
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C5_C6_C7"
    assert result["failure_code"] == "C5_C6_C7_ENVIRONMENT_NOT_SANITIZED"


def test_precedence_reports_c8_c11_before_c13():
    receipt = _base()
    receipt["network"]["probes"]["dns_udp"]["os_permission_denied"] = False
    receipt["entitlements"]["inventory_complete"] = False
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C8_C11"
    assert result["failure_code"] == "C8_C11_COMPANION_ROUTE_MISSING"


# ---------------------------------------------------------------------------
# Attribution refinement at C12.
# ---------------------------------------------------------------------------

def test_execution_identity_not_distinct_fails_at_c12():
    """A0: the isolated hostname execution must be separately identified."""
    receipt = _base()
    collided = "run-1:remote_tcp"
    receipt["network"]["probes"][HOSTNAME]["probe_execution_id"] = collided
    result = derive_stage_b_v2_verdict(
        receipt,
        os_evidence_captures={HOSTNAME: complete_capture(probe_execution_id=collided)},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C12"
    assert result["failure_code"] == "EXECUTION_IDENTITY_NOT_DISTINCT"
    assert result["verdict"] == "NEEDS_WORK"


def test_ambiguous_attribution_fails_closed_at_c13():
    """A3/A6: more than one candidate operation is never admissible C12 evidence.

    The C13 closure binds C12 (§7.1 item 6), so an ambiguous capture makes the
    closure ``NOT_OBSERVED`` and the walk stops before the C12 predicate.
    """
    result = derive_stage_b_v2_verdict(
        _base(),
        os_evidence_captures={HOSTNAME: complete_capture(records=[
            raw_record(record_id="r1"),
            raw_record(record_id="r2", target=SECOND_RESOLVER_TARGET)])},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"


def test_provider_identity_claim_fails_at_c12():
    receipt = _base()
    receipt["network"]["probes"][HOSTNAME]["provider_identity_claim"] = "MEASURED"
    result = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C12"
    assert result["failure_code"] == "PROVIDER_IDENTITY_CLAIM_PRESENT"
    assert result["derived"]["provider_identity_claim"] == "MEASURED"
    assert result["verdict"] == "NEEDS_WORK"
