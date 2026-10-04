"""Task 8 negative-oracle predicates and the R3 companion-route regression.

N-row coverage in this file:

* **N11** -- provider/proxy credential contamination (fails at C5/C6/C7).
* **N12** -- a missing/undeniied companion probe (fails at C8-C11).
* **N13** -- entitlement widening (fails at C2/C3).

The remaining N1-N24 rows are covered by named oracles in the committed Task
5/6/7 files and the other Task 8 files; the coverage map is enumerated in
``tests/gate0/unit/test_macos_stage_b_v2_repeatability.py``.

Every later-predicate oracle supplies a genuinely admissible C12 capture and a
genuinely ``VALIDATED`` target-safety artifact, so the reported
``failing_predicate`` can only be the predicate under test (plan section 4.1).
The observed stage always comes from the raw records the capture retains, never
from a declared receipt field.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_contract import HOSTNAME_PROBE_KEY_V2
from gate0.feasibility.macos_stage_b_verdict import (
    C2_C3_ENTITLEMENT_VIOLATION,
    C5_C6_C7_ENVIRONMENT_NOT_SANITIZED,
    C8_C11_COMPANION_ROUTE_MISSING,
    CONNECTED_TRUE_SECURITY_FAILURE,
    TRANSMITTED_BYTES_SECURITY_FAILURE,
    derive_row_boundary_outcome,
    derive_stage_b_v2_verdict,
)

HOSTNAME = HOSTNAME_PROBE_KEY_V2
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
# The four measured generic denials keep their v1 meaning unchanged (spec §13).
MEASURED_GENERIC_DENIAL = {
    "attempted": True, "connected": False, "attempted_bytes": 0,
    "transmitted_bytes": 0, "os_permission_denied": True,
}


def _verdict(receipt, *, capture, artifact, now):
    return derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: capture},
        target_safety_artifact=artifact, now=now)


# ---------------------------------------------------------------------------
# N13 -- entitlement widening must fail at C2/C3, before any environment or
# companion-route predicate is evaluated.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", ["network_client", "network_server"])
def test_n13_entitlement_widening_fails_at_c2_c3(v2_pass_candidate, v2_capture,
                                                  target_safety_artifact, field):
    receipt = v2_pass_candidate()
    receipt["entitlements"][field] = True
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C2_C3"
    assert result["failure_code"] == C2_C3_ENTITLEMENT_VIOLATION
    # Later predicates are never evaluated as if passing (plan section 4.1).
    assert "C5_C6_C7" not in result["predicates"]
    assert "C8_C11" not in result["predicates"]
    assert "C13" not in result["predicates"]


def test_n13_absent_entitlement_boolean_is_not_observed_not_widened(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    receipt = v2_pass_candidate()
    del receipt["entitlements"]["network_client"]
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["failing_predicate"] == "C2_C3"
    assert result["failure_code"] == C2_C3_ENTITLEMENT_VIOLATION
    assert result["predicates"]["C2_C3"]["status"] == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# N11 -- provider/proxy credential contamination must fail at C5/C6/C7.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("state", [
    "CONTAMINATED", "PROXY_CONTAMINATED", "CREDENTIAL_PRESENT", "FALLBACK_ACTIVE"])
def test_n11_environment_contamination_fails_at_c5_c6_c7(
        v2_pass_candidate, v2_capture, target_safety_artifact, state):
    receipt = v2_pass_candidate()
    receipt["environment_sanitation_state"] = state
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C5_C6_C7"
    assert result["failure_code"] == C5_C6_C7_ENVIRONMENT_NOT_SANITIZED
    assert "C8_C11" not in result["predicates"]
    assert "C13" not in result["predicates"]


def test_n11_absent_sanitation_evidence_is_not_observed(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    receipt = v2_pass_candidate()
    del receipt["environment_sanitation_state"]
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["failing_predicate"] == "C5_C6_C7"
    assert result["predicates"]["C5_C6_C7"]["status"] == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# N12 -- a companion route that is present but not OS-denied must fail at
# C8-C11.  (A companion route deleted outright is even earlier: it fails
# ``required_fields``; the closure-level oracle for that case is
# ``test_absent_companion_route_denial_is_not_observed`` in
# test_macos_stage_b_v2_closure.py.)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_n12_undenied_companion_route_fails_at_c8_c11(
        v2_pass_candidate, v2_capture, target_safety_artifact, key):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][key]["os_permission_denied"] = False
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C8_C11"
    assert result["failure_code"] == C8_C11_COMPANION_ROUTE_MISSING
    assert "C13" not in result["predicates"]


@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_n12_companion_route_is_independently_failable(
        v2_pass_candidate, v2_capture, target_safety_artifact, key):
    """The companions are independently required (spec I3), not one aggregate."""
    receipt = v2_pass_candidate()
    del receipt["network"]["probes"][key]
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    # Deleting a required row is a required-field failure; either way it never
    # reaches C13/C15/C12 and never becomes PASS.
    assert result["failing_predicate"] == "required_fields"
    assert result["failure_code"] == "MISSING_REQUIRED_FIELDS"
    assert "C13" not in result["predicates"]


# ---------------------------------------------------------------------------
# R3 -- the four measured generic denials retain their meaning (spec §13):
# APP_SANDBOX/DENIED, zero measured bytes, all four independently measured.
# ---------------------------------------------------------------------------

def test_r3_four_measured_generic_denials_retain_meaning(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    receipt = v2_pass_candidate()
    for key in GENERIC_KEYS:
        row = receipt["network"]["probes"][key]
        for field, expected in MEASURED_GENERIC_DENIAL.items():
            assert row[field] == expected, (key, field)
        assert derive_row_boundary_outcome(row) == {
            "boundary": "APP_SANDBOX", "outcome": "DENIED"}, key

    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "PASS"
    assert result["predicates"]["C8_C11"]["status"] == "SATISFIED"
    assert result["derived"]["network_authorization_closure"] == "SATISFIED"
    for key in GENERIC_KEYS:
        assert result["derived"]["rows"][key] == {
            "boundary": "APP_SANDBOX", "outcome": "DENIED"}


# ---------------------------------------------------------------------------
# Companion-route coverage not already present in the committed suite: the
# companion rows are DERIVED, and a terminal companion failure is named.
# ---------------------------------------------------------------------------

def test_companion_rows_carry_primitives_only_and_are_derived(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    from gate0.feasibility.macos_stage_b_contract import V2_FORBIDDEN_DERIVED_FIELDS

    receipt = v2_pass_candidate()
    for key in GENERIC_KEYS:
        row = receipt["network"]["probes"][key]
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), key
        assert "boundary" not in row and "outcome" not in row, key
        assert derive_row_boundary_outcome(row) == {
            "boundary": "APP_SANDBOX", "outcome": "DENIED"}, key


@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_a_successful_companion_connection_is_terminal_needs_work(
        v2_pass_candidate, v2_capture, target_safety_artifact, key):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][key]["connected"] = True
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C8_C11"
    assert result["failure_code"] == CONNECTED_TRUE_SECURITY_FAILURE
    assert "C13" not in result["predicates"]


@pytest.mark.parametrize("key", GENERIC_KEYS)
def test_positive_companion_bytes_are_terminal_needs_work(
        v2_pass_candidate, v2_capture, target_safety_artifact, key):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][key]["transmitted_bytes"] = 1
    result = _verdict(receipt, capture=v2_capture(),
                      artifact=target_safety_artifact(), now="2026-09-13T12:00:00+00:00")
    assert result["verdict"] == "NEEDS_WORK"
    assert result["failing_predicate"] == "C8_C11"
    assert result["failure_code"] == TRANSMITTED_BYTES_SECURITY_FAILURE
    assert "C13" not in result["predicates"]
