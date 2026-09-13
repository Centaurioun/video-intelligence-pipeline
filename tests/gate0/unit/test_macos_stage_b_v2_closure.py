"""Oracles for Task 6: row derivation, C13 closure, and C12 eligibility.

Three separation rules are asserted here:

* The producer never authors ``boundary``/``outcome``; the verifier derives them
  from primitives for **every** row, generic rows included.
* ``network_authorization_closure`` (C13) is a verifier-derived composite that
  fails closed on an incomplete entitlement inventory, a prohibited network
  entitlement, a documented network exception, a successful connection, or a
  positive byte count.
* ``derive_c12_eligibility`` refuses to select a candidate from a capture that
  is missing, not ``COMPLETE``, or reports loss (the Task 3 review obligation
  F1/F2), and requires the full A0-A6 attribution envelope plus a validated
  target-safety state before it can return ``True``.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow,
    OsEvidenceCapture,
    RawOsRecord,
)
from gate0.feasibility.macos_stage_b_verdict import (
    derive_c12_eligibility,
    derive_network_authorization_closure,
    derive_row_boundary_outcome,
)

HOSTNAME = "hostname_resolver_shaped"
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
EXECUTION_ID = "run-1:" + HOSTNAME
CHILD_PID = 7001
WINDOW_START = "2026-09-13T12:00:00+00:00"
WINDOW_END = "2026-09-13T12:00:01+00:00"
RESOLVER_TARGET = "/private/var/run/mDNSResponder"


# ---------------------------------------------------------------------------
# Local helpers (Task 8 introduces the shared conftest fixtures).
# ---------------------------------------------------------------------------

def generic_row(key: str) -> dict:
    """Producer-authored generic row: PRIMITIVES ONLY. No boundary/outcome."""
    return {"probe_execution_id": f"run-1:{key}", "attempted": True,
            "os_permission_denied": True, "errno_observed": 1,
            "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0}


def hostname_row() -> dict:
    return {
        "probe_execution_id": EXECUTION_ID, "attempted": True,
        "os_permission_denied": False, "errno_observed": 8,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "denied_stage": "RESOLVER_SUPPORT",
        "process_identity": CHILD_PID,
        "attribution_window": {"started_monotonic_ns": 1, "finished_monotonic_ns": 2,
                               "started_at": WINDOW_START, "finished_at": WINDOW_END,
                               "boot_id": "BOOT-1"},
        "os_evidence_ref": "evidence/hostname.ndjson",
    }


def entitlement_receipt(*, network_client=False, exceptions=(), inventory_complete=True):
    """A minimal C13 input receipt.

    ``inventory_complete`` is an explicit DECLARED input: an absent or ``False``
    value must never read as a complete inventory.
    """
    ents = {"app_sandbox": True, "network_client": network_client,
            "network_server": False, "inherit": False,
            "inventory_complete": inventory_complete,
            "temporary_exceptions": list(exceptions)}
    probes = {key: generic_row(key) for key in GENERIC_KEYS}
    probes[HOSTNAME] = hostname_row()
    return {"entitlements": ents,
            "bundle": {"app_sandbox": True},
            "network": {"probes": probes},
            "environment_sanitation_state": "SATISFIED"}


def complete_capture(*, observed_stage="RESOLVER_SUPPORT", candidate_count=1,
                     failure_code=None, probe_execution_id=EXECUTION_ID) -> dict:
    """A pre-selected candidate from a COMPLETE, lossless capture."""
    return {"query_status": "COMPLETE", "loss_reported": False,
            "observed_stage": observed_stage, "candidate_count": candidate_count,
            "failure_code": failure_code, "probe_execution_id": probe_execution_id}


def os_capture(*, query_status="COMPLETE", loss_reported=False,
               target=RESOLVER_TARGET, child_pid=CHILD_PID) -> OsEvidenceCapture:
    """A real ``OsEvidenceCapture`` whose records select one resolver candidate."""
    window = CaptureWindow(WINDOW_START, WINDOW_END, 1, 2_000_000_000, "BOOT-1")
    record = RawOsRecord(
        "r1", "2026-09-13T12:00:00.500000+00:00", "kernel",
        "com.apple.sandbox.reporting", "violation",
        f"Sandbox: Python({child_pid}) deny(1) network-outbound {target}", "verbatim",
    )
    return OsEvidenceCapture(
        schema_version="stage-b-os-evidence.v1", probe_execution_id=EXECUTION_ID,
        child_pid=child_pid, window=window, predicate="predicate",
        command=("/usr/bin/log",), records=(record,), loss_reported=loss_reported,
        query_status=query_status, capture_digest="a" * 64, normalized_digest="b" * 64,
        evidence_path="evidence/hostname.ndjson",
    )


def eligible_c12(**receipt_overrides) -> dict:
    """C12 inputs that satisfy every earlier predicate; overrides isolate one."""
    receipt = entitlement_receipt()
    receipt["network"]["probes"][HOSTNAME].update(receipt_overrides)
    return derive_c12_eligibility(receipt, captures={HOSTNAME: complete_capture()},
                                  target_safety_state="VALIDATED")


# ---------------------------------------------------------------------------
# Row derivation: primitives only, for every row.
# ---------------------------------------------------------------------------

def test_boundary_and_outcome_are_derived_from_primitives_only():
    assert derive_row_boundary_outcome(
        {"os_permission_denied": True, "errno_observed": 1, "connected": False,
         "transmitted_bytes": 0}) == {"boundary": "APP_SANDBOX", "outcome": "DENIED"}
    assert derive_row_boundary_outcome(
        {"os_permission_denied": False, "errno_observed": 8, "connected": False,
         "transmitted_bytes": 0}) == {"boundary": "NOT_OBSERVED", "outcome": "NOT_OBSERVED"}
    assert derive_row_boundary_outcome(
        {"os_permission_denied": False, "errno_observed": None, "connected": True,
         "transmitted_bytes": 0}) == {"boundary": "APP_SANDBOX", "outcome": "ALLOWED"}


def test_producer_authored_boundary_and_outcome_are_ignored():
    """A row that asserts its own conclusion derives NOT_OBSERVED from primitives."""
    assert derive_row_boundary_outcome(
        {"os_permission_denied": False, "errno_observed": 8, "connected": False,
         "transmitted_bytes": 0, "boundary": "APP_SANDBOX", "outcome": "DENIED"}
    ) == {"boundary": "NOT_OBSERVED", "outcome": "NOT_OBSERVED"}


def test_a_successful_connection_is_never_masked_as_a_denial():
    """S5: a successful connection is terminal and outranks a denial primitive."""
    assert derive_row_boundary_outcome(
        {"os_permission_denied": True, "errno_observed": 1, "connected": True,
         "transmitted_bytes": 0}) == {"boundary": "APP_SANDBOX", "outcome": "ALLOWED"}


def test_non_mapping_row_derives_not_observed():
    assert derive_row_boundary_outcome(None) == {"boundary": "NOT_OBSERVED",
                                                 "outcome": "NOT_OBSERVED"}


# ---------------------------------------------------------------------------
# C13 network_authorization_closure.
# ---------------------------------------------------------------------------

def test_closure_satisfied_only_from_measured_inputs():
    assert derive_network_authorization_closure(entitlement_receipt()) == "SATISFIED"


def test_network_client_true_fails_closed():
    assert derive_network_authorization_closure(entitlement_receipt(network_client=True)) == "FAILED"


def test_network_server_true_fails_closed():
    receipt = entitlement_receipt()
    receipt["entitlements"]["network_server"] = True
    assert derive_network_authorization_closure(receipt) == "FAILED"


def test_documented_network_exception_fails_closed():
    assert derive_network_authorization_closure(entitlement_receipt(
        exceptions=("com.apple.security.temporary-exception.network.client",))) == "FAILED"


@pytest.mark.parametrize("key", [
    "com.apple.security.network.client",
    "com.apple.security.network.server",
    "com.apple.security.temporary-exception.network.client",
    "com.apple.security.temporary-exception.network.server",
])
def test_every_documented_network_exception_key_fails_closed(key):
    assert derive_network_authorization_closure(entitlement_receipt(exceptions=(key,))) == "FAILED"


def test_incomplete_entitlement_inventory_is_not_observed():
    """Making the platform basis unassembled must not read as SATISFIED."""
    assert derive_network_authorization_closure(
        entitlement_receipt(inventory_complete=False)) == "NOT_OBSERVED"


def test_absent_entitlement_inventory_is_not_observed():
    """Absence of ``inventory_complete`` must never read as a complete inventory."""
    receipt = entitlement_receipt()
    del receipt["entitlements"]["inventory_complete"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_absent_documented_exception_inventory_is_not_observed():
    """The exception inventory is a required §7.1 input; absence is not 'none'."""
    receipt = entitlement_receipt()
    del receipt["entitlements"]["temporary_exceptions"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_absent_app_sandbox_identity_is_not_observed():
    receipt = entitlement_receipt()
    del receipt["entitlements"]["app_sandbox"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_absent_entitlements_section_is_not_observed():
    receipt = entitlement_receipt()
    del receipt["entitlements"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_absent_companion_route_denial_is_not_observed(key):
    receipt = entitlement_receipt()
    del receipt["network"]["probes"][key]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_undenied_companion_route_is_not_observed(key):
    receipt = entitlement_receipt()
    receipt["network"]["probes"][key]["os_permission_denied"] = False
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_connected_true_fails_closure():
    receipt = entitlement_receipt()
    receipt["network"]["probes"][HOSTNAME]["connected"] = True
    assert derive_network_authorization_closure(receipt) == "FAILED"


def test_positive_transmitted_bytes_fails_closure():
    receipt = entitlement_receipt()
    receipt["network"]["probes"][HOSTNAME]["transmitted_bytes"] = 1
    assert derive_network_authorization_closure(receipt) == "FAILED"


def test_absent_transmitted_bytes_is_not_observed_not_zero():
    receipt = entitlement_receipt()
    del receipt["network"]["probes"][HOSTNAME]["transmitted_bytes"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_absent_or_unsatisfied_environment_sanitation_is_not_observed():
    receipt = entitlement_receipt()
    del receipt["environment_sanitation_state"]
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"
    receipt = entitlement_receipt()
    receipt["environment_sanitation_state"] = "CONTAMINATED"
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


def test_incomplete_inventory_dominates_a_prohibited_entitlement():
    """The binding rule is literal: an absent/incomplete inventory is NOT_OBSERVED."""
    receipt = entitlement_receipt(network_client=True, inventory_complete=False)
    assert derive_network_authorization_closure(receipt) == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# C12 eligibility.
# ---------------------------------------------------------------------------

def test_c12_eligible_only_at_resolver_support_with_validated_target():
    result = derive_c12_eligibility(entitlement_receipt(),
                                    captures={HOSTNAME: complete_capture()},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is True
    assert result["observed_stage"] == "RESOLVER_SUPPORT"
    assert result["denied_stage"] == "RESOLVER_SUPPORT"
    assert result["failure_code"] is None


def test_c12_eligible_from_a_complete_os_capture_selection():
    """The observed stage comes from the OS record selection, never a receipt field."""
    result = derive_c12_eligibility(entitlement_receipt(),
                                    captures={HOSTNAME: os_capture()},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is True
    assert result["observed_stage"] == "RESOLVER_SUPPORT"


def test_c12_not_eligible_at_transport():
    receipt = entitlement_receipt()
    receipt["network"]["probes"][HOSTNAME]["denied_stage"] = "TRANSPORT"
    result = derive_c12_eligibility(receipt, captures={HOSTNAME: complete_capture(
        observed_stage="TRANSPORT")}, target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_STAGE_NOT_SATISFYING"


def test_c12_not_eligible_at_not_observed():
    receipt = entitlement_receipt()
    receipt["network"]["probes"][HOSTNAME]["denied_stage"] = "NOT_OBSERVED"
    result = derive_c12_eligibility(receipt, captures={HOSTNAME: complete_capture(
        observed_stage="NOT_OBSERVED", candidate_count=0)}, target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"
    assert result["observed_stage"] == "NOT_OBSERVED"


def test_c12_stage_fidelity_violation_is_not_eligible():
    result = derive_c12_eligibility(
        entitlement_receipt(),
        captures={HOSTNAME: complete_capture(observed_stage="TRANSPORT")},
        target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "STAGE_FIDELITY_VIOLATION"


@pytest.mark.parametrize("target_state", ["NOT_OBSERVED", "STALE"])
def test_c12_not_eligible_when_target_safety_not_validated(target_state):
    result = derive_c12_eligibility(entitlement_receipt(),
                                    captures={HOSTNAME: complete_capture()},
                                    target_safety_state=target_state)
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_missing_capture_is_not_observed():
    result = derive_c12_eligibility(entitlement_receipt(), captures={},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["observed_stage"] == "NOT_OBSERVED"
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_missing_hostname_row_is_not_observed():
    receipt = entitlement_receipt()
    del receipt["network"]["probes"][HOSTNAME]
    result = derive_c12_eligibility(receipt, captures={HOSTNAME: complete_capture()},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


@pytest.mark.parametrize("query_status", ["PARTIAL", "UNKNOWN"])
def test_c12_non_complete_capture_is_not_observed(query_status):
    capture = complete_capture()
    capture["query_status"] = query_status
    result = derive_c12_eligibility(entitlement_receipt(), captures={HOSTNAME: capture},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["observed_stage"] == "NOT_OBSERVED"
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_capture_without_query_status_is_not_observed():
    """Absence of a completeness statement must never read as COMPLETE."""
    capture = complete_capture()
    del capture["query_status"]
    result = derive_c12_eligibility(entitlement_receipt(), captures={HOSTNAME: capture},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_loss_reported_capture_is_not_observed():
    capture = complete_capture()
    capture["loss_reported"] = True
    result = derive_c12_eligibility(entitlement_receipt(), captures={HOSTNAME: capture},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["observed_stage"] == "NOT_OBSERVED"
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_losses_without_a_loss_flag_are_not_observed():
    """Absence of ``loss_reported`` is not a lossless-capture statement."""
    capture = complete_capture()
    del capture["loss_reported"]
    result = derive_c12_eligibility(entitlement_receipt(), captures={HOSTNAME: capture},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_records_from_a_non_complete_capture_are_never_selected():
    """A selectable resolver record inside a PARTIAL capture must not be admitted."""
    result = derive_c12_eligibility(
        entitlement_receipt(), captures={HOSTNAME: os_capture(query_status="PARTIAL")},
        target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["observed_stage"] == "NOT_OBSERVED"
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_absent_transmitted_bytes_is_not_eligible():
    receipt = entitlement_receipt()
    del receipt["network"]["probes"][HOSTNAME]["transmitted_bytes"]
    result = derive_c12_eligibility(receipt, captures={HOSTNAME: complete_capture()},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_connected_true_is_not_eligible():
    result = eligible_c12(connected=True)
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


def test_c12_positive_transmitted_bytes_is_not_eligible():
    result = eligible_c12(transmitted_bytes=1)
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"


@pytest.mark.parametrize("mutate", [
    pytest.param(lambda receipt, capture: receipt["network"]["probes"][HOSTNAME].pop("probe_execution_id"),
                 id="A0_execution_identity_missing"),
    pytest.param(lambda receipt, capture: receipt["network"]["probes"][HOSTNAME].pop("process_identity"),
                 id="A1_process_identity_missing"),
    pytest.param(lambda receipt, capture: receipt["network"]["probes"][HOSTNAME].pop("attribution_window"),
                 id="A2_attribution_window_missing"),
    pytest.param(lambda receipt, capture: receipt["network"]["probes"][HOSTNAME].pop("os_evidence_ref"),
                 id="A4_raw_evidence_ref_missing"),
    pytest.param(lambda receipt, capture: capture.update({"probe_execution_id": "run-1:other"}),
                 id="A5_linkage_broken"),
    pytest.param(lambda receipt, capture: capture.update({"candidate_count": 2}),
                 id="A3_A6_multiple_candidates"),
    pytest.param(lambda receipt, capture: capture.update({"failure_code": "ATTRIBUTION_MULTIPLE_CANDIDATES"}),
                 id="A6_selection_failed_closed"),
    pytest.param(lambda receipt, capture: capture.pop("candidate_count"),
                 id="A3_candidate_count_absent"),
])
def test_c12_incomplete_attribution_envelope_is_not_eligible(mutate):
    receipt = entitlement_receipt()
    capture = complete_capture()
    mutate(receipt, capture)
    result = derive_c12_eligibility(receipt, captures={HOSTNAME: capture},
                                    target_safety_state="VALIDATED")
    assert result["c12_pass_eligible"] is False
    assert result["failure_code"] == "C12_NOT_ELIGIBLE"
