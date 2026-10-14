from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess


_OID = re.compile(r"[0-9a-f]{40}")
_BRANCH = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")


@dataclass(frozen=True)
class GitSourceExpectation:
    repository_root: str
    head_commit: str
    head_tree: str
    branch: str
    ref_target: str
    expected_source_identity: str
    git_dir: str | None = None
    worktree_identity: str | None = None


@dataclass(frozen=True)
class GitSourceMeasurement:
    status: str
    repository_root: str | None = None
    git_dir: str | None = None
    worktree_identity: str | None = None
    head_commit: str | None = None
    head_tree: str | None = None
    branch: str | None = None
    ref_target: str | None = None
    clean: bool = False
    has_untracked: bool = True
    expected_source_identity: str | None = None
    evidence: str = "MEASURED"
    native_evidence: str | None = None
    grant_eligible: bool = False


def _valid_expectation(expected: object) -> bool:
    if type(expected) is not GitSourceExpectation:
        return False
    if not isinstance(expected.repository_root, str) or not expected.repository_root:
        return False
    if any(_OID.fullmatch(value) is None for value in (expected.head_commit, expected.head_tree, expected.ref_target)):
        return False
    if (
        not isinstance(expected.branch, str)
        or _BRANCH.fullmatch(expected.branch) is None
        or expected.branch.startswith("-")
        or ".." in expected.branch
        or "@{" in expected.branch
        or expected.branch.endswith((".", "/", ".lock"))
    ):
        return False
    if not isinstance(expected.expected_source_identity, str) or not expected.expected_source_identity:
        return False
    return all(value is None or (isinstance(value, str) and bool(value)) for value in (expected.git_dir, expected.worktree_identity))


class _GitCommandError(RuntimeError):
    def __init__(self, returncode: int, stderr: str) -> None:
        super().__init__("git measurement command failed")
        self.returncode = returncode
        self.stderr = stderr


def _git(root: str, *args: str) -> str:
    env = dict(os.environ)
    for key in (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
        "GIT_PREFIX", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    ):
        env.pop(key, None)
    env.update({"GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"})
    result = subprocess.run(
        ["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", "-C", root, *args],
        check=False,
        capture_output=True,
        text=True,
        shell=False,
        env=env,
    )
    if result.returncode != 0:
        raise _GitCommandError(result.returncode, result.stderr)
    return result.stdout.strip()


def measure_git_source(expected: GitSourceExpectation) -> GitSourceMeasurement:
    """Measure a local checkout and compare it with independently supplied identity."""
    if not _valid_expectation(expected):
        return GitSourceMeasurement("REFUSED_BAD_EXPECTATION")
    try:
        root = str(Path(expected.repository_root).expanduser().resolve(strict=True))
        top = _git(root, "rev-parse", "--show-toplevel")
        git_dir = str(Path(_git(root, "rev-parse", "--absolute-git-dir")).resolve(strict=True))
        common_raw = Path(_git(root, "rev-parse", "--git-common-dir"))
        common_dir = str((common_raw if common_raw.is_absolute() else Path(root) / common_raw).resolve(strict=True))
        commit = _git(root, "rev-parse", "--verify", "HEAD^{commit}")
        tree = _git(root, "rev-parse", "--verify", "HEAD^{tree}")
        try:
            symbolic = _git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
        except _GitCommandError as error:
            if error.returncode == 1:
                symbolic = ""
            else:
                raise
        branch = symbolic if symbolic else None
        full_ref = f"refs/heads/{branch}" if branch is not None else None
        target = _git(root, "rev-parse", "--verify", full_ref) if full_ref else None
        # porcelain v1 is stable and reports both tracked modifications and untracked files.
        porcelain = _git(root, "status", "--porcelain=v1", "--untracked-files=all")
        untracked = any(line.startswith("?? ") for line in porcelain.splitlines())
        clean = porcelain == ""
        identity = f"{common_dir}::{git_dir}"
        measured = GitSourceMeasurement(
            "MEASURED", root, git_dir, identity, commit, tree, branch, target,
            clean, untracked, expected.expected_source_identity,
        )
    except (OSError, RuntimeError, ValueError):
        return GitSourceMeasurement("REFUSED_GIT_MEASUREMENT")

    expected_root = str(Path(expected.repository_root).expanduser().resolve(strict=True))
    consistent = top == root == expected_root
    consistent = consistent and (expected.git_dir is None or git_dir == str(Path(expected.git_dir).resolve()))
    consistent = consistent and (expected.worktree_identity is None or identity == expected.worktree_identity)
    if not consistent:
        return GitSourceMeasurement("REFUSED_WORKTREE_IDENTITY", **{k: v for k, v in vars(measured).items() if k != "status"})
    if branch is None:
        return GitSourceMeasurement("REFUSED_DETACHED_HEAD", **{k: v for k, v in vars(measured).items() if k != "status"})
    if not clean or untracked:
        return GitSourceMeasurement("REFUSED_DIRTY_WORKTREE", **{k: v for k, v in vars(measured).items() if k != "status"})
    if commit != expected.head_commit or tree != expected.head_tree or branch != expected.branch or target != expected.ref_target:
        return GitSourceMeasurement("REFUSED_STALE_OR_MISMATCHED_SOURCE", **{k: v for k, v in vars(measured).items() if k != "status"})
    return measured
