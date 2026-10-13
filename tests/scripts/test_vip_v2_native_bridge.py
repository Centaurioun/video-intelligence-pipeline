from __future__ import annotations

from dataclasses import replace

from vip_v2_portfolio.native_binding import NativeExpectation, NativeObservation
from vip_v2_portfolio.native_bridge import NativeHostProbe


def expected() -> NativeExpectation:
    return NativeExpectation(
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        project_id="project-123",
        thread_id="01a1352c-f5fe-7411-b1ed-03d61f4ee989",
        writer_task_id="VIPV2-OWNER-20261013-C2",
        cwd="/workspace/vip",
        base_sha="a" * 40,
        named_branch="impl/vipv2-control-20261013-C2-01",
        worktree_identity="/workspace/vip/.git/worktrees/c2",
        exclusive_paths=(
            "scripts/vip_v2_portfolio/native_bridge.py",
            "tests/scripts/test_vip_v2_native_bridge.py",
        ),
    )


def observation(exp: NativeExpectation) -> NativeObservation:
    return NativeObservation(
        thread_id=exp.thread_id,
        portfolio_id=exp.portfolio_id,
        project_id=exp.project_id,
        cwd=exp.cwd,
        git_dir=exp.worktree_identity,
        base_sha=exp.base_sha,
        head_sha=exp.base_sha,
        branch=exp.named_branch,
        live_branch_ref=f"refs/heads/{exp.named_branch}",
        worktree_identity=exp.worktree_identity,
        exclusive_paths=exp.exclusive_paths,
        writer_task_id=exp.writer_task_id,
        writer_paths=exp.exclusive_paths,
    )


class FakeHost:
    def __init__(self, result: object):
        self.result = result
        self.targets: list[dict[str, object]] = []
        self.spawn_calls = 0

    def observe_thread(self, target: dict[str, object]) -> object:
        self.targets.append(target)
        return self.result

    def spawn_thread(self, *_args: object, **_kwargs: object) -> None:
        self.spawn_calls += 1


def test_unobserved_branch_is_refused():
    exp = expected()
    host = FakeHost(replace(observation(exp), branch=None, live_branch_ref=None))

    got = NativeHostProbe(host).probe(exp)

    assert got.status == "REFUSED_WORKTREE_BINDING"
    assert host.spawn_calls == 0


def test_probe_enforces_nested_project_target_fields():
    exp = expected()
    host = FakeHost(observation(exp))

    got = NativeHostProbe(host).probe(exp)

    assert got.status == "BOUND"
    assert host.targets == [
        {
            "type": "project",
            "projectId": exp.project_id,
            "environment": {
                "type": "worktree",
                "cwd": exp.cwd,
                "worktreeIdentity": exp.worktree_identity,
                "branchName": exp.named_branch,
                "baseSha": exp.base_sha,
            },
        }
    ]
    assert host.spawn_calls == 0


def test_wrong_nested_project_target_is_refused():
    exp = expected()
    host = FakeHost(observation(exp))

    got = NativeHostProbe(host).probe(
        exp,
        target={
            "type": "project",
            "projectId": "another-project",
            "environment": {"type": "worktree"},
        },
    )

    assert got.status == "REFUSED_WORKTREE_BINDING"
    assert host.targets == []
    assert host.spawn_calls == 0


def test_absent_capability_refuses_without_spawning():
    exp = expected()

    got = NativeHostProbe(None).probe(exp)

    assert got.status == "REFUSED_WORKTREE_BINDING"
