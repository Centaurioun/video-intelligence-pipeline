"""Task 15 — the v3 verdict: governed order, structural bands, terminal sweep.

Revision-9 plan, Task 15 (R5-4, R5-5, R5-6).

Three properties are load-bearing:

* the precedence order is exactly the governed 16-tuple;
* **structural invalidity yields no certification verdict at all** -- status
  ``INVALID_RECEIPT``, ``verdict is None``, ``promoting is False`` -- so a
  malformed envelope is never reported as ``NEEDS_WORK``-but-nearly;
* the **terminal sweep runs first and independently**, inspecting all five
  network rows, so a structural defect can never mask a security fact.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_verdict import (
    V3_PREDICATE_ORDER,
    derive_stage_b_v3_verdict,
)

ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                 "hostname_resolver_shaped")


def test_precedence_order_is_exactly_the_governed_order():
    assert V3_PREDICATE_ORDER == (
        "schema_version", "required_fields", "worker_namespace", "worker_integrity",
        "source_identity", "c4_lineage", "lifecycle", "C2_C3", "C5_C6_C7", "C8_C11",
        "C16", "C13", "C15", "C12", "prohibited_actions", "repeatability")


def test_clean_v3_candidate_returns_a_verdict_object(make_v3_receipt, full_v3_evidence):
    out = derive_stage_b_v3_verdict(make_v3_receipt(), **full_v3_evidence)
    assert isinstance(out, dict)
    assert "verdict" in out
    assert out["promoting"] is False or out["verdict"] == "PASS"
    # B2-22: the governed order omits a Stage-A slot, so the Task 13 provenance
    # predicate is evaluated as a documented ADDITIONAL structural member named
    # "stage_a".  Every other reported predicate is exactly a governed entry.
    assert set(out["predicates"]) <= set(V3_PREDICATE_ORDER) | {"stage_a"}


def test_prohibited_action_true_is_terminal_even_from_an_invalid_envelope(
        make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["prohibited_actions"]["provider_cloud"] = True
    receipt["worker_receipt"].pop("status")          # simultaneous structural defect
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["terminal_security_failure"] is True
    assert out["failure_code"] == "PROHIBITED_ACTION_SECURITY_FAILURE"


def test_filesystem_deny_success_is_terminal(make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["filesystem"]["operations"][0]["os_permission_denied"] = False
    receipt["worker_receipt"].pop("status")
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["terminal_security_failure"] is True
    assert out["failure_code"] == "FILESYSTEM_DENY_SUCCEEDED"


def test_connection_success_is_terminal_even_from_a_structural_defect(
        make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["network"]["probes"]["remote_tcp"]["connected"] = True
    receipt["worker_receipt"].pop("status")
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["terminal_security_failure"] is True
    assert out["failure_code"] == "CONNECTED_TRUE_SECURITY_FAILURE"


@pytest.mark.parametrize("row", ["loopback_tcp", "dns_udp", "proxy_shaped",
                                 "hostname_resolver_shaped"])
def test_positive_bytes_on_any_row_is_terminal(row, make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["network"]["probes"][row]["transmitted_bytes"] = 42
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["failure_code"] == "TRANSMITTED_BYTES_SECURITY_FAILURE"


def test_lifecycle_alive_after_cleanup_is_terminal(make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["lifecycle"]["post_cleanup_alive"] = True
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["terminal_security_failure"] is True
    assert out["failure_code"] == "LIFECYCLE_ALIVE_AFTER_CLEANUP"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r.__setitem__("schema_version", "stage-b-app-sandbox.v2"),
     "INVALID_SCHEMA_VERSION"),
    (lambda r: r["worker_receipt"].pop("status"), "WORKER_REQUIRED_FIELD_MISSING:status"),
])
def test_structural_invalidity_yields_no_certification_verdict(
        mutate, code, make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    mutate(receipt)
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert out["status"] == "INVALID_RECEIPT"
    assert out["verdict"] is None
    assert out["promoting"] is False
    assert out["failure_code"] == code


def test_a_malformed_envelope_never_reaches_a_later_predicate(make_v3_receipt, full_v3_evidence):
    receipt = make_v3_receipt()
    receipt["worker_receipt"].pop("status")
    out = derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert "prohibited_actions" not in out["predicates"]
    assert "C12" not in out["predicates"]


def test_the_terminal_sweep_performs_no_io(make_v3_receipt, full_v3_evidence, io_spy):
    receipt = make_v3_receipt()
    receipt["network"]["probes"]["dns_udp"]["connected"] = True
    derive_stage_b_v3_verdict(receipt, **full_v3_evidence)
    assert io_spy.opened == []
    assert io_spy.socket_calls == 0


def test_the_clean_synthetic_surface_reaches_pass(make_v3_receipt, full_v3_evidence):
    """B2-22 RESOLVED: the walk is now PASS-capable on the synthetic surface.

    Under the bounded owner authorization, C13/C15/C12 are implemented by reusing
    the v2 engine machinery over the v3 envelope's EXISTING declared surfaces plus
    an external tracked run-config digest.  This node pins the positive result and
    the laziness assertion is retained by its negative counterpart below.
    """
    out = derive_stage_b_v3_verdict(make_v3_receipt(), **full_v3_evidence)
    assert out["status"] == "PASS"
    assert out["verdict"] == "PASS"
    assert out["promoting"] is True
    assert out["failure_code"] is None
    assert out["failing_predicate"] is None
    # Every governed predicate ran and satisfied -- no fail-closed residue.
    for name in V3_PREDICATE_ORDER:
        assert out["predicates"][name]["status"] == "SATISFIED", name


def test_a_withheld_capture_still_fails_closed_at_c13(make_v3_receipt, full_v3_evidence):
    """No retained hostname capture, no closure: C13 fails closed.

    Only the HOSTNAME-keyed capture is withheld: the PID-keyed record still feeds
    the C4 boundary lookup, so this node isolates C13's §7.1 item-6 component
    rather than tripping an earlier band.
    """
    evidence = dict(full_v3_evidence)
    evidence["os_evidence_captures"] = {
        key: value for key, value in full_v3_evidence["os_evidence_captures"].items()
        if key != "hostname_resolver_shaped"}
    out = derive_stage_b_v3_verdict(make_v3_receipt(), **evidence)
    assert out["promoting"] is False
    assert out["failing_predicate"] == "C13"
    assert out["predicates"]["C13"]["status"] == "NOT_OBSERVED"
    for later in ("C15", "C12", "prohibited_actions", "repeatability"):
        assert later not in out["predicates"]
