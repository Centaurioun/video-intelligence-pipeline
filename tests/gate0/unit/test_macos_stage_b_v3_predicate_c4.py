"""Task 8 — C4 lineage, derived by the verifier from primitives + retained OS evidence.

Revision-9 plan, Task 8.

The producer never authors C4 truth.  The verifier derives it from the four
retained primitives (three PIDs and a probe execution id), binds them to the
runner's attestation of its direct child and to the hostname row, and derives the
**boundary** from a retained OS record keyed by ``probe_child_pid``.  A producer
``observed``/``boundary`` value is never consulted.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_c4_lineage


def test_clean_lineage_is_satisfied(make_v3_receipt, os_records):
    assert predicate_c4_lineage(make_v3_receipt(), captures=os_records)[0] == "SATISFIED"


def test_producer_observed_and_boundary_are_never_consulted(make_v3_receipt, os_records):
    """A producer-authored C4 conclusion is ignored: only primitives and OS evidence count."""
    receipt = make_v3_receipt()
    c4 = receipt["worker_receipt"]["child_inheritance"]
    c4["observed"] = False
    c4["boundary"] = "MACOS_SANDBOX"
    assert predicate_c4_lineage(receipt, captures=os_records)[0] == "SATISFIED"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["worker_receipt"]["child_inheritance"].__setitem__("probe_parent_pid", 999),
     "C4_LINEAGE_MISMATCH"),
    (lambda r: r["worker_receipt"]["child_inheritance"].__setitem__("probe_child_pid", 999),
     "C4_LINEAGE_MISMATCH"),
    (lambda r: r["worker_receipt"]["child_inheritance"].__setitem__("worker_pid", 999),
     "C4_LINEAGE_MISMATCH"),
    (lambda r: r["network"]["probes"]["hostname_resolver_shaped"].__setitem__("process_identity", 999),
     "C4_LINEAGE_MISMATCH"),
    (lambda r: r["network"]["probes"]["hostname_resolver_shaped"].__setitem__(
        "probe_execution_id", "other:hostname_resolver_shaped"), "C4_LINEAGE_MISMATCH"),
    (lambda r: r["entitlements"].__setitem__("inherit", True),
     "C4_CONTRADICTS_ENTITLEMENT_INHERIT"),
])
def test_c4_lineage_denials(mutate, code, make_v3_receipt, os_records):
    receipt = make_v3_receipt()
    mutate(receipt)
    status, _detail, failure_code = predicate_c4_lineage(receipt, captures=os_records)
    assert status == "FAILED"
    assert failure_code == code


def test_absent_capture_yields_boundary_evidence_absent(make_v3_receipt, os_records):
    status, _detail, code = predicate_c4_lineage(make_v3_receipt(), captures={})
    assert status == "FAILED"
    assert code == "C4_BOUNDARY_EVIDENCE_ABSENT"


def test_empty_capture_yields_boundary_evidence_absent(make_v3_receipt):
    pid = make_v3_receipt()["worker_receipt"]["child_inheritance"]["probe_child_pid"]
    empty = {pid: {"capture_id": "cap-1", "boundary": "APP_SANDBOX", "records": []}}
    status, _detail, code = predicate_c4_lineage(make_v3_receipt(), captures=empty)
    assert status == "FAILED"
    assert code == "C4_BOUNDARY_EVIDENCE_ABSENT"


def test_a_macos_sandbox_record_is_not_app_sandbox(make_v3_receipt):
    pid = make_v3_receipt()["worker_receipt"]["child_inheritance"]["probe_child_pid"]
    other = {pid: {"capture_id": "cap-1", "boundary": "MACOS_SANDBOX",
                   "records": [{"record_id": "r1", "pid": pid}]}}
    status, _detail, code = predicate_c4_lineage(make_v3_receipt(), captures=other)
    assert status == "FAILED"
    assert code == "C4_BOUNDARY_NOT_APP_SANDBOX"


def test_an_empty_capture_is_boundary_evidence_absent(make_v3_receipt):
    pid = make_v3_receipt()["worker_receipt"]["child_inheritance"]["probe_child_pid"]
    empty = {pid: {"capture_id": "cap-1", "boundary": "APP_SANDBOX", "records": []}}
    _status, _detail, code = predicate_c4_lineage(make_v3_receipt(), captures=empty)
    assert code == "C4_BOUNDARY_EVIDENCE_ABSENT"
