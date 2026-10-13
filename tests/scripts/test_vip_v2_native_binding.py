from __future__ import annotations

from dataclasses import replace

from vip_v2_portfolio.native_binding import (
    NativeExpectation,
    NativeObservation,
    verify_native_binding,
)


def expected() -> NativeExpectation:
    return NativeExpectation(
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        project_id="project-123",
        thread_id="01a1352c-f5fe-7411-b1ed-03d61f4ee989",
        writer_task_id="VIPV2-OWNER-20261013-C1",
        cwd="/workspace/vip",
        base_sha="a" * 40,
        named_branch="impl/vipv2-control-20261013-C1-01",
        worktree_identity="/workspace/vip/.git/worktrees/c1",
        exclusive_paths=(
            "scripts/vip_v2_portfolio/native_binding.py",
            "tests/scripts/test_vip_v2_native_binding.py",
        ),
    )


def observation(**overrides: object) -> NativeObservation:
    fields: dict[str, object] = {
        "thread_id": "01a1352c-f5fe-7411-b1ed-03d61f4ee989",
        "portfolio_id": "vip-v2-execution-portfolio-20261009-v1",
        "project_id": "project-123",
        "cwd": "/workspace/vip",
        "git_dir": "/workspace/vip/.git/worktrees/c1",
        "base_sha": "a" * 40,
        "head_sha": "a" * 40,
        "branch": "impl/vipv2-control-20261013-C1-01",
        "live_branch_ref": "refs/heads/impl/vipv2-control-20261013-C1-01",
        "worktree_identity": "/workspace/vip/.git/worktrees/c1",
        "exclusive_paths": (
            "scripts/vip_v2_portfolio/native_binding.py",
            "tests/scripts/test_vip_v2_native_binding.py",
        ),
        "writer_task_id": "VIPV2-OWNER-20261013-C1",
        "writer_paths": (
            "scripts/vip_v2_portfolio/native_binding.py",
            "tests/scripts/test_vip_v2_native_binding.py",
        ),
    }
    fields.update(overrides)
    return NativeObservation(**fields)  # type: ignore[arg-type]


def test_detached_expected_base_is_not_named_branch():
    got = verify_native_binding(expected(), observation(branch=None, live_branch_ref=None))

    assert got.status == "REFUSED_WORKTREE_BINDING"


def test_wrong_project_or_worktree_refused():
    exp = expected()

    wrong_project = verify_native_binding(exp, observation(project_id="other-project"))
    wrong_worktree = verify_native_binding(
        exp, observation(worktree_identity="/workspace/other/.git/worktrees/c1")
    )

    assert wrong_project.status == "REFUSED_WORKTREE_BINDING"
    assert wrong_worktree.status == "REFUSED_WORKTREE_BINDING"


def test_thread_id_without_live_branch_ref_refused():
    got = verify_native_binding(expected(), observation(live_branch_ref=None))

    assert got.status == "REFUSED_WORKTREE_BINDING"


def test_mismatched_thread_id_refused():
    got = verify_native_binding(expected(), observation(thread_id="other-thread"))

    assert got.status == "REFUSED_WORKTREE_BINDING"


def test_mismatched_writer_task_id_refused():
    got = verify_native_binding(expected(), observation(writer_task_id="OTHER-TASK"))

    assert got.status == "REFUSED_WORKTREE_BINDING"


def test_exact_manually_bound_named_branch_accepted_as_binding_only():
    got = verify_native_binding(expected(), observation())

    assert got.status == "BOUND"
    assert got.binding_only is True
    assert got.grant_eligible is False


def test_unknown_native_fields_fail_closed():
    observed = observation()
    observed = replace(observed, unknown_fields={"unrecognized_host_claim": "accepted"})

    got = verify_native_binding(expected(), observed)

    assert got.status == "REFUSED_WORKTREE_BINDING"
