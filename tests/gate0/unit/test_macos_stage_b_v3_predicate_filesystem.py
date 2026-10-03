"""Task 10 — typed filesystem operations and the derived C16 deny closure.

Revision-9 plan, Task 10.

C16 is proven from a **typed operation primitive** for the deny sentinel, not
from a producer-authored ``{"allow": {}, "deny": {}}`` conclusion.  The verifier
recomputes the retained raw evidence digest, and a denial whose errno is not an
OS-denial class is a mismatch rather than a pass.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_filesystem_c16


def test_typed_deny_operation_is_satisfied(make_v3_receipt, raw_denial):
    assert predicate_filesystem_c16(make_v3_receipt(), raw=raw_denial)[0] == "SATISFIED"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r.__setitem__("filesystem", {"allow": {}, "deny": {}}),
     "FILESYSTEM_NOT_TYPED_PRIMITIVES"),
    (lambda r: r["filesystem"].__setitem__("operations", []),
     "FILESYSTEM_DENY_OPERATION_MISSING"),
    (lambda r: r["filesystem"]["operations"][0].__setitem__("operation", "something_else"),
     "FILESYSTEM_DENY_OPERATION_MISSING"),
    (lambda r: r["filesystem"]["operations"][0].__setitem__("os_permission_denied", False),
     "FILESYSTEM_DENY_SUCCEEDED"),
    (lambda r: r["filesystem"]["operations"][0].pop("raw_evidence_digest"),
     "FILESYSTEM_RAW_EVIDENCE_MISSING"),
    (lambda r: r["filesystem"]["operations"][0].__setitem__("raw_evidence_digest", "0" * 64),
     "FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH"),
    (lambda r: r["filesystem"]["operations"][0].__setitem__("errno", 2),
     "FILESYSTEM_DENIAL_CLASS_MISMATCH"),
])
def test_filesystem_c16_denials(mutate, code, make_v3_receipt, raw_denial):
    receipt = make_v3_receipt()
    mutate(receipt)
    status, _detail, failure_code = predicate_filesystem_c16(receipt, raw=raw_denial)
    assert status == "FAILED"
    assert failure_code == code


def test_absent_raw_evidence_is_not_observed(make_v3_receipt):
    _status, _detail, code = predicate_filesystem_c16(make_v3_receipt(), raw={})
    assert code == "FILESYSTEM_RAW_EVIDENCE_MISSING"


def test_the_deny_operation_is_never_taken_from_the_producer_outcome(make_v3_receipt, raw_denial):
    """A producer-authored operation ``outcome`` is ignored; primitives decide."""
    receipt = make_v3_receipt()
    receipt["filesystem"]["operations"][0]["outcome"] = "ALLOWED"
    assert predicate_filesystem_c16(receipt, raw=raw_denial)[0] == "SATISFIED"
