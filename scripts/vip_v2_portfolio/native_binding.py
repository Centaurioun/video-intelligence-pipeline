from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Mapping


@dataclass(frozen=True)
class NativeExpectation:
    portfolio_id: str
    project_id: str
    thread_id: str
    writer_task_id: str
    cwd: str
    base_sha: str
    named_branch: str
    worktree_identity: str
    exclusive_paths: tuple[str, ...]


@dataclass(frozen=True)
class NativeObservation:
    thread_id: str
    portfolio_id: str
    project_id: str
    cwd: str
    git_dir: str
    base_sha: str
    head_sha: str
    branch: str | None
    live_branch_ref: str | None
    worktree_identity: str
    exclusive_paths: tuple[str, ...]
    writer_task_id: str
    writer_paths: tuple[str, ...]
    unknown_fields: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class BindingVerdict:
    status: str
    binding_only: bool = False
    grant_eligible: bool = False


def verify_native_binding(
    expected: NativeExpectation,
    observed: NativeObservation | None,
) -> BindingVerdict:
    if type(expected) is not NativeExpectation or type(observed) is not NativeObservation:
        return BindingVerdict("REFUSED_WORKTREE_BINDING")

    expected_fields = {
        "portfolio_id",
        "project_id",
        "thread_id",
        "writer_task_id",
        "cwd",
        "base_sha",
        "named_branch",
        "worktree_identity",
        "exclusive_paths",
    }
    observed_fields = {
        "thread_id",
        "portfolio_id",
        "project_id",
        "cwd",
        "git_dir",
        "base_sha",
        "head_sha",
        "branch",
        "live_branch_ref",
        "worktree_identity",
        "exclusive_paths",
        "writer_task_id",
        "writer_paths",
        "unknown_fields",
    }
    if set(vars(expected)) != expected_fields or set(vars(observed)) != observed_fields:
        return BindingVerdict("REFUSED_WORKTREE_BINDING")
    if type(observed.unknown_fields) is not dict or observed.unknown_fields:
        return BindingVerdict("REFUSED_WORKTREE_BINDING")

    expected_text = (
        expected.portfolio_id,
        expected.project_id,
        expected.thread_id,
        expected.writer_task_id,
        expected.cwd,
        expected.named_branch,
        expected.worktree_identity,
    )
    observed_text = (
        observed.thread_id,
        observed.portfolio_id,
        observed.project_id,
        observed.cwd,
        observed.git_dir,
        observed.base_sha,
        observed.head_sha,
        observed.worktree_identity,
        observed.writer_task_id,
    )
    if any(type(value) is not str or not value for value in (*expected_text, *observed_text)):
        return BindingVerdict("REFUSED_WORKTREE_BINDING")
    if (
        re.fullmatch(r"[0-9a-f]{40}", expected.base_sha) is None
        or re.fullmatch(r"[0-9a-f]{40}", observed.base_sha) is None
        or re.fullmatch(r"[0-9a-f]{40}", observed.head_sha) is None
    ):
        return BindingVerdict("REFUSED_WORKTREE_BINDING")

    def valid_paths(paths: object) -> bool:
        return (
            type(paths) is tuple
            and bool(paths)
            and all(
                type(path) is str
                and bool(path)
                and not path.startswith("/")
                and "\\" not in path
                and all(part not in {"", ".", ".."} for part in path.split("/"))
                for path in paths
            )
        )

    if not valid_paths(expected.exclusive_paths) or not valid_paths(observed.exclusive_paths):
        return BindingVerdict("REFUSED_WORKTREE_BINDING")
    if not valid_paths(observed.writer_paths):
        return BindingVerdict("REFUSED_WORKTREE_BINDING")

    expected_branch_ref = f"refs/heads/{expected.named_branch}"
    if (
        observed.portfolio_id != expected.portfolio_id
        or observed.project_id != expected.project_id
        or observed.thread_id != expected.thread_id
        or observed.writer_task_id != expected.writer_task_id
        or observed.cwd != expected.cwd
        or observed.git_dir != expected.worktree_identity
        or observed.worktree_identity != expected.worktree_identity
        or observed.base_sha != expected.base_sha
        or observed.head_sha != expected.base_sha
        or observed.branch != expected.named_branch
        or observed.live_branch_ref != expected_branch_ref
        or observed.exclusive_paths != expected.exclusive_paths
        or observed.writer_paths != expected.exclusive_paths
    ):
        return BindingVerdict("REFUSED_WORKTREE_BINDING")

    return BindingVerdict("BOUND", binding_only=True, grant_eligible=False)
