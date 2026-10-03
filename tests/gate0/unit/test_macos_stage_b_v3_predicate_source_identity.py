"""Task 14 — executed-source binding and the distinct verifier source identity.

Revision-9 plan, Task 14.

The executed-source identity is checked **field by field** against the
verifier's own tree, not trusted: schema, scope id, per-module path and digest,
the recomputed aggregate digest, dirty state, bytecode staleness and unexpected
modules.  A separate, distinct **verifier** identity is required — never the
executed identity, and never emitted by the producer.
"""
from __future__ import annotations

import copy

import pytest

from gate0.feasibility.macos_stage_b_source_identity import VERIFIER_SCOPE_ID
from gate0.feasibility.macos_stage_b_v3_predicates import (
    build_verifier_identity,
    predicate_source_identity,
)


def test_clean_identity_is_satisfied(make_v3_receipt, verifier_identity, source_tree):
    status, _detail, _code = predicate_source_identity(
        make_v3_receipt(), verifier_identity=verifier_identity, source_tree=source_tree)
    assert status == "SATISFIED"


def test_the_verifier_identity_is_distinct_and_verifier_owned(verifier_identity, source_tree):
    emitted = build_verifier_identity(source_tree)
    assert emitted["module_scope_id"] == VERIFIER_SCOPE_ID
    assert emitted["module_scope_id"] != source_tree["module_scope_id"]
    assert emitted["modules"], "the verifier identity must name its own modules"


def test_an_unavailable_verifier_identity_prevents_pass(make_v3_receipt, source_tree):
    status, _detail, code = predicate_source_identity(
        make_v3_receipt(), verifier_identity=None, source_tree=source_tree)
    assert status == "FAILED"
    assert code == "VERIFIER_SOURCE_IDENTITY_UNAVAILABLE"


def _set_both(receipt, key, value):
    """Apply a field change to BOTH identity maps.

    A one-sided change is a before/after drift, which is its own denial.  These
    three properties describe a *consistently recorded* envelope, so they must be
    mutated on both sides to exercise their own failure code.
    """
    for name in ("execution_source_identity_before", "execution_source_identity_after"):
        receipt["worker_receipt"][name][key] = value


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["worker_receipt"]["execution_source_identity_before"].__setitem__(
        "source_schema", "something-else"), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
    (lambda r: r["worker_receipt"]["execution_source_identity_before"].__setitem__(
        "module_scope_id", "some-other-scope"), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
    (lambda r: r["worker_receipt"]["execution_source_identity_before"]["modules"][0].__setitem__(
        "path", "src/elsewhere.py"), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
    (lambda r: r["worker_receipt"]["execution_source_identity_before"]["modules"][0].__setitem__(
        "sha256", "0" * 64), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
    (lambda r: r["worker_receipt"]["execution_source_identity_before"].__setitem__(
        "source_digest", "sha256:" + "0" * 64), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
    (lambda r: _set_both(r, "git_dirty_in_scope", True), "EXECUTION_SOURCE_DIRTY"),
    (lambda r: _set_both(r, "unexpected_modules", ["gate0.surprise"]),
     "EXECUTION_SOURCE_UNEXPECTED_MODULE:gate0.surprise"),
    (lambda r: _set_both(r, "pycache_present", True), "EXECUTION_SOURCE_STALE_BYTECODE"),
    (lambda r: r["worker_receipt"]["execution_source_identity_after"].__setitem__(
        "git_commit_sha", "1" * 40), "EXECUTION_SOURCE_IDENTITY_MISMATCH"),
])
def test_source_identity_denials(mutate, code, make_v3_receipt, verifier_identity, source_tree):
    receipt = make_v3_receipt()
    mutate(receipt)
    status, _detail, failure_code = predicate_source_identity(
        receipt, verifier_identity=verifier_identity, source_tree=source_tree)
    assert status == "FAILED"
    assert failure_code == code
