"""Task 17 — v3 repeatability with an explicit run-variant normalization surface.

Revision-9 plan, Task 17.

Two repetitions of the same run differ only in *run-variant* values: dynamic
PIDs, dynamic listener ports, monotonic timestamps, and the three environment
keys whose values legitimately track the run root.  Everything else — execution
mode, source identity, the census, typed filesystem primitives — must compare
exactly.  Normalizing more than that surface would hide a real divergence.
"""
from __future__ import annotations

import copy

from gate0.feasibility.macos_stage_b_contract import compare_stage_b_v3_receipts


def test_clean_pair_is_repeatable(make_v3_receipt):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, copy.deepcopy(a))[0] is True


def test_dynamic_pid_port_and_timestamp_are_normalized(make_v3_receipt, vary_run_variant):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, vary_run_variant(copy.deepcopy(a)))[0] is True


def test_environment_run_variant_values_are_normalized(make_v3_receipt, vary_env_variant):
    a = make_v3_receipt()
    assert compare_stage_b_v3_receipts(a, vary_env_variant(copy.deepcopy(a)))[0] is True


def test_execution_mode_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt()
    b = copy.deepcopy(a)
    b["execution_mode"] = "STAGE_A_AND_STAGE_B"
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_source_identity_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt()
    b = copy.deepcopy(a)
    # The plan's literal mutation writes "0"*40, which is ALREADY the fixture's
    # value -- a no-op that makes this oracle vacuous.  A real divergence is
    # required for the node to exercise anything.
    b["worker_receipt"]["execution_source_identity_before"]["git_commit_sha"] = "1" * 40
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_census_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt()
    b = copy.deepcopy(a)
    b["lifecycle"]["orphaned_child_pids"] = [7]
    assert compare_stage_b_v3_receipts(a, b)[0] is False


def test_filesystem_operation_divergence_is_a_mismatch(make_v3_receipt):
    a = make_v3_receipt()
    b = copy.deepcopy(a)
    b["filesystem"]["operations"][0]["returncode"] = 99
    assert compare_stage_b_v3_receipts(a, b)[0] is False
