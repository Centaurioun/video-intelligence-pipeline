"""Task 9 — outer lifecycle closure with a genuine orphan census.

Revision-9 plan, Task 9.

Lifecycle is an **OUTER** object: the signed runner attests its own direct child
(the Python worker), ingests the worker's final pre-cleanup census, and performs
post-cleanup liveness.  A bare ``orphaned_child_pids == []`` is never sufficient
on its own -- the census method must be the governed one, the attestation must be
bound by a recomputed digest, and the process identity must be the runner's
direct child rather than the dedicated probe child.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_lifecycle


def test_clean_outer_lifecycle_is_satisfied(make_v3_receipt, attestation):
    status, _detail, _code = predicate_lifecycle(make_v3_receipt(), attestation=attestation)
    assert status == "SATISFIED"


def test_lifecycle_binds_the_runner_direct_child_not_the_probe_child(make_v3_receipt, attestation):
    receipt = make_v3_receipt()
    c4 = receipt["worker_receipt"]["child_inheritance"]
    assert receipt["lifecycle"]["child_pid"] == c4["worker_pid"]
    assert c4["probe_child_pid"] != c4["worker_pid"]
    receipt["lifecycle"]["child_pid"] = c4["probe_child_pid"]
    _status, _detail, code = predicate_lifecycle(receipt, attestation=attestation)
    assert code == "LIFECYCLE_PROCESS_IDENTITY_MISMATCH"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["lifecycle"].__setitem__("exit_status", 1), "LIFECYCLE_EXIT_STATUS_NONZERO"),
    (lambda r: r["lifecycle"].__setitem__("termination_reason", "killed"),
     "LIFECYCLE_TERMINATION_NOT_COMPLETED"),
    (lambda r: r["lifecycle"].__setitem__("post_cleanup_alive", True),
     "LIFECYCLE_ALIVE_AFTER_CLEANUP"),
    (lambda r: r["lifecycle"].__setitem__("orphaned_child_pids", [4242]),
     "ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED"),
    (lambda r: r["lifecycle"].pop("orphaned_child_pids"), "ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED"),
    (lambda r: r["lifecycle"].pop("census_method"), "ORPHAN_CENSUS_METHOD_MISSING"),
    (lambda r: r["lifecycle"].__setitem__("census_method", "SOMETHING_ELSE"),
     "ORPHAN_CENSUS_METHOD_MISSING"),
    (lambda r: r["lifecycle"].__setitem__("child_pid", 999999),
     "LIFECYCLE_PROCESS_IDENTITY_MISMATCH"),
    (lambda r: r["lifecycle"].pop("attestation_digest"), "LIFECYCLE_ATTESTATION_UNBOUND"),
    (lambda r: r.pop("lifecycle"), "LIFECYCLE_EVIDENCE_MISSING"),
])
def test_lifecycle_denials(mutate, code, make_v3_receipt, attestation):
    receipt = make_v3_receipt()
    mutate(receipt)
    status, _detail, failure_code = predicate_lifecycle(receipt, attestation=attestation)
    assert status == "FAILED"
    assert failure_code == code


def test_a_forged_attestation_digest_is_unbound(make_v3_receipt, attestation):
    receipt = make_v3_receipt()
    receipt["lifecycle"]["attestation_digest"] = "0" * 64
    _status, _detail, code = predicate_lifecycle(receipt, attestation=attestation)
    assert code == "LIFECYCLE_ATTESTATION_UNBOUND"


def test_a_missing_attestation_is_unbound(make_v3_receipt):
    _status, _detail, code = predicate_lifecycle(make_v3_receipt(), attestation=None)
    assert code == "LIFECYCLE_ATTESTATION_UNBOUND"
