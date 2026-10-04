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

N-row coverage in this file:

* **N1** -> ``test_errno_8_is_never_a_denial``
* **N2** -> ``test_an_unobserved_capture_fails_at_c13_not_at_c12``
* **N3** -> ``test_ambiguous_attribution_fails_closed_at_c13``
* **N5** -> ``test_ambiguous_attribution_fails_closed_at_c13``
* **N14** -> ``test_stage_rule_is_isolated_by_supplying_every_earlier_predicate``
* **N18** -> ``test_n18_os_evidence_unavailable_fails_closed``

The full N1-N24 coverage map lives in
``test_macos_stage_b_v2_repeatability.py``.

The shared receipt/capture/target-safety factories live in
``tests/gate0/conftest.py`` (Task 8); this file no longer defines local
duplicates.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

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
SECOND_RESOLVER_TARGET = _shared.SECOND_RESOLVER_TARGET
TRANSPORT_TARGET = _shared.TRANSPORT_TARGET


# ---------------------------------------------------------------------------
# Shared fixture factories (Task 8 migration).
#
# The local duplicates of the v2 receipt / row / capture / target-safety
# builders are gone: they now come from tests/gate0/conftest.py, and this file
# requests the fixture classes by pytest injection.  ``_stage_capture`` remains
# local because it is the oracle-specific mapping from a stage name to the raw
# record set that represents it.
# ---------------------------------------------------------------------------

def _stage_capture(record_stage: str) -> dict:
    """A raw-record capture whose selection class is ``record_stage``."""
    return _shared.make_stage_capture(record_stage)


# ---------------------------------------------------------------------------
# Stage predicate isolation.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("asserted,expected_verdict,expected_code", [
    ("RESOLVER_SUPPORT", "PASS", None),
    ("TRANSPORT", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
    ("NOT_OBSERVED", "NEEDS_WORK", "STAGE_FIDELITY_VIOLATION"),
])
def test_stage_rule_is_isolated_by_supplying_every_earlier_predicate(
        asserted, expected_verdict, expected_code, v2_c12_stage_case,
        target_safety_artifact):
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


def test_a_transport_class_record_is_never_admitted_and_fails_at_c13(
        v2_c12_stage_case, target_safety_artifact):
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


def test_an_unobserved_capture_fails_at_c13_not_at_c12(v2_c12_stage_case,
                                                       target_safety_artifact):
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


def test_stage_fidelity_is_derived_as_ok_or_violation(v2_c12_stage_case,
                                                      target_safety_artifact):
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


def test_errno_8_is_never_a_denial(v2_c12_stage_case, target_safety_artifact):
    """N1/S4/S11: an ordinary resolver error is not an OS denial.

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


def test_a_bare_observed_stage_mapping_is_not_a_complete_capture(
        v2_c12_stage_case, target_safety_artifact):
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
# N18: OS evidence unavailable (A4/S7).
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("captures", [
    pytest.param({}, id="no_capture_entry"),
    pytest.param({HOSTNAME: None}, id="capture_is_null"),
    pytest.param({HOSTNAME: {"query_status": "UNKNOWN", "loss_reported": False,
                             "probe_execution_id": _shared.EXECUTION_ID,
                             "records": [_shared.make_raw_record()]}}, id="query_unknown"),
])
def test_n18_os_evidence_unavailable_fails_closed(captures, v2_c12_stage_case,
                                                  target_safety_artifact):
    """Missing raw OS evidence is ``NOT_OBSERVED``, never an inferred denial."""
    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="RESOLVER_SUPPORT",
                          asserted_stage="RESOLVER_SUPPORT"),
        os_evidence_captures=captures,
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"
    assert result["verdict"] != "NOT_OBSERVED"
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"


# ---------------------------------------------------------------------------
# Fixed precedence: C13 before C15 before C12.
# ---------------------------------------------------------------------------

def test_precedence_reports_c15_before_c12(v2_c12_stage_case):
    """With target safety missing, the failure is C15 — never masked by the C12 rule."""
    result = derive_stage_b_v2_verdict(
        v2_c12_stage_case(record_stage="RESOLVER_SUPPORT", asserted_stage="RESOLVER_SUPPORT"),
        os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=None, now=NOW)
    assert result["failing_predicate"] == "C15"
    assert result["failure_code"] == "C15_NOT_VALIDATED"
    assert "C12" not in result["predicates"]


def test_precedence_reports_c13_before_c15(v2_c13_not_observed, target_safety_artifact):
    result = derive_stage_b_v2_verdict(v2_c13_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] in {"C13_NOT_OBSERVED", "C13_FAILED"}
    assert "C15" not in result["predicates"]
    assert "C12" not in result["predicates"]


def test_precedence_stops_evaluating_after_the_first_failure(v2_c13_not_observed,
                                                             target_safety_artifact):
    """Later predicates are not evaluated as if passing (plan section 4.1)."""
    result = derive_stage_b_v2_verdict(v2_c13_not_observed(), os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert list(result["predicates"]) == [
        "schema_version", "required_fields", "C2_C3", "C5_C6_C7", "C8_C11", "C13"]


def test_precedence_reports_schema_version_first(v2_pass_candidate, target_safety_artifact):
    receipt = v2_pass_candidate()
    receipt["schema_version"] = "stage-b-app-sandbox.v1"
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "schema_version"
    assert result["failure_code"] == "INVALID_SCHEMA_VERSION"
    assert list(result["predicates"]) == ["schema_version"]


def test_precedence_reports_required_fields_before_entitlements(v2_pass_candidate,
                                                               target_safety_artifact):
    receipt = v2_pass_candidate()
    del receipt["network"]["probes"][HOSTNAME]["denied_stage"]
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "required_fields"
    assert result["failure_code"] == "MISSING_REQUIRED_FIELDS"


def test_precedence_reports_c2_c3_before_c5_c6_c7(v2_pass_candidate, target_safety_artifact):
    receipt = v2_pass_candidate()
    receipt["entitlements"]["network_client"] = True
    del receipt["environment_sanitation_state"]
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C2_C3"
    assert result["failure_code"] == "C2_C3_ENTITLEMENT_VIOLATION"


def test_precedence_reports_c5_c6_c7_before_c8_c11(v2_pass_candidate, target_safety_artifact):
    receipt = v2_pass_candidate()
    del receipt["environment_sanitation_state"]
    receipt["network"]["probes"]["remote_tcp"]["os_permission_denied"] = False
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C5_C6_C7"
    assert result["failure_code"] == "C5_C6_C7_ENVIRONMENT_NOT_SANITIZED"


def test_precedence_reports_c8_c11_before_c13(v2_pass_candidate, target_safety_artifact):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"]["dns_udp"]["os_permission_denied"] = False
    receipt["entitlements"]["inventory_complete"] = False
    result = derive_stage_b_v2_verdict(receipt, os_evidence_captures={},
                                       target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C8_C11"
    assert result["failure_code"] == "C8_C11_COMPANION_ROUTE_MISSING"


# ---------------------------------------------------------------------------
# Attribution refinement at C12.
# ---------------------------------------------------------------------------

def test_execution_identity_not_distinct_fails_at_c12(v2_pass_candidate, v2_capture,
                                                      target_safety_artifact):
    """A0: the isolated hostname execution must be separately identified."""
    receipt = v2_pass_candidate()
    collided = "run-1:remote_tcp"
    receipt["network"]["probes"][HOSTNAME]["probe_execution_id"] = collided
    result = derive_stage_b_v2_verdict(
        receipt,
        os_evidence_captures={HOSTNAME: v2_capture(probe_execution_id=collided)},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C12"
    assert result["failure_code"] == "EXECUTION_IDENTITY_NOT_DISTINCT"
    assert result["verdict"] == "NEEDS_WORK"


def test_ambiguous_attribution_fails_closed_at_c13(v2_pass_candidate, v2_capture,
                                                   v2_raw_record, target_safety_artifact):
    """N3/N4/N5: more than one candidate operation is never admissible C12 evidence.

    The C13 closure binds C12 (§7.1 item 6), so an ambiguous capture makes the
    closure ``NOT_OBSERVED`` and the walk stops before the C12 predicate.
    """
    result = derive_stage_b_v2_verdict(
        v2_pass_candidate(),
        os_evidence_captures={HOSTNAME: v2_capture(records=[
            v2_raw_record(record_id="r1"),
            v2_raw_record(record_id="r2", target=SECOND_RESOLVER_TARGET)])},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert result["derived"]["c12_pass_eligible"] is False
    assert result["failing_predicate"] == "C13"
    assert result["failure_code"] == "C13_NOT_OBSERVED"
    assert result["verdict"] == "NEEDS_WORK"


def test_provider_identity_claim_fails_at_c12(v2_pass_candidate, target_safety_artifact):
    receipt = v2_pass_candidate()
    receipt["network"]["probes"][HOSTNAME]["provider_identity_claim"] = "MEASURED"
    result = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: _stage_capture("RESOLVER_SUPPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    assert result["failing_predicate"] == "C12"
    assert result["failure_code"] == "PROVIDER_IDENTITY_CLAIM_PRESENT"
    assert result["derived"]["provider_identity_claim"] == "MEASURED"
    assert result["verdict"] == "NEEDS_WORK"
