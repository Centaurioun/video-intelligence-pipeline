"""Read-only inventory and evidence-gated retirement for managed worktrees."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class WorktreeRecord:
    path: Path
    head: str | None
    branch: str | None
    detached: bool
    dirty: bool
    untracked: bool
    size_bytes: int


@dataclass(frozen=True)
class RemovalEvidence:
    disposable_registered: bool
    registration_run_id: str | None
    registered_path: Path | None
    registered_head: str | None
    authorization_run_id: str | None
    expected_run_id: str | None
    authorized_path: Path | None
    authorized_head: str | None
    exact_authorization: bool
    inactive_thread: bool
    inactive_process: bool
    no_active_lease: bool
    commits_remotely_reachable: bool
    evidence_remotely_reachable: bool
    recovery_proof_passed: bool


@dataclass(frozen=True)
class EligibilityReport:
    path: Path
    managed_root: Path
    expected_head: str
    repo_root: Path | None
    eligible: bool
    reasons: tuple[str, ...]
    disposition: str
    size_before_bytes: int


@dataclass(frozen=True)
class RemovalReceipt:
    path: Path
    head: str
    removed: bool
    size_before_bytes: int
    size_after_bytes: int
    command: tuple[str, ...]


def _git(path: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), *args], text=True, stderr=subprocess.DEVNULL
    ).strip()


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def tree_size_bytes(path: Path) -> int:
    """Sum regular-file sizes without following directory or file symlinks."""
    total = 0
    try:
        with os.scandir(path) as entries:
            for entry in entries:
                try:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        total += tree_size_bytes(Path(entry.path))
                    elif entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                except OSError:
                    continue
    except OSError:
        return total
    return total


def inventory_worktrees(repository: Path, managed_root: Path) -> tuple[WorktreeRecord, ...]:
    """Inspect Git worktrees under managed_root only; never change Git or files."""
    root = managed_root.resolve(strict=True)
    output = _git(repository, "worktree", "list", "--porcelain")
    records: list[WorktreeRecord] = []
    item: dict[str, str] = {}

    def add() -> None:
        raw_path = item.get("worktree")
        if not raw_path:
            return
        candidate = Path(raw_path)
        # Ignore all external/historical worktrees before asking Git about them.
        if candidate.is_symlink():
            if _inside(candidate.absolute(), root):
                records.append(WorktreeRecord(
                    candidate, item.get("HEAD"), item.get("branch"), "detached" in item, True, True, 0
                ))
            return
        try:
            canonical = candidate.resolve(strict=True)
        except OSError:
            return
        if not _inside(canonical, root):
            return
        try:
            status = _git(candidate, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching")
        except (OSError, ValueError, subprocess.CalledProcessError):
            records.append(WorktreeRecord(
                canonical, item.get("HEAD"), item.get("branch"), "detached" in item, True, True,
                tree_size_bytes(canonical),
            ))
            return
        lines = status.splitlines()
        records.append(WorktreeRecord(
            canonical,
            item.get("HEAD"),
            item.get("branch"),
            "detached" in item,
            bool(lines),
            any(line.startswith("??") for line in lines),
            tree_size_bytes(canonical),
        ))

    for line in output.splitlines() + [""]:
        if not line:
            add()
            item = {}
        elif " " in line:
            key, value = line.split(" ", 1)
            item[key] = value
        else:
            item[line] = ""
    return tuple(records)


def _current_state(path: Path) -> tuple[str, bool, Path]:
    head = _git(path, "rev-parse", "HEAD")
    dirty = bool(_git(path, "status", "--porcelain=v1", "--untracked-files=all", "--ignored=matching"))
    top_level = Path(_git(path, "rev-parse", "--show-toplevel")).resolve()
    common = Path(_git(path, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
    # In a linked worktree common-dir is <repo>/.git; in a main checkout it is also <repo>/.git.
    repo_root = common.parent
    if top_level != path.resolve() or top_level == repo_root:
        raise ValueError("candidate is not a linked worktree root")
    listed = _git(repo_root, "worktree", "list", "--porcelain")
    listed_paths = {Path(line[9:]).resolve() for line in listed.splitlines() if line.startswith("worktree ")}
    if top_level not in listed_paths:
        raise ValueError("candidate is not registered in the repository")
    return head, dirty, repo_root


def assess_removal(
    candidate_path: Path,
    managed_root: Path,
    expected_head: str,
    evidence: RemovalEvidence,
) -> EligibilityReport:
    path = Path(candidate_path)
    root = Path(managed_root)
    reasons: list[str] = []
    try:
        canonical_root = root.resolve(strict=True)
    except OSError:
        canonical_root = root.absolute()
        reasons.append("managed root missing or inaccessible")
    if path.is_symlink():
        reasons.append("candidate path is a symlink")
    try:
        canonical_path = path.resolve(strict=True)
    except OSError:
        canonical_path = path.absolute()
        reasons.append("candidate path missing or inaccessible")
    if not _inside(canonical_path, canonical_root):
        reasons.append("candidate is outside managed root")
    if not evidence.disposable_registered:
        reasons.append("not explicitly registered disposable")
    if (
        evidence.registration_run_id != evidence.expected_run_id
        or evidence.registered_path is None
        or evidence.registered_head != expected_head
        or evidence.registered_path.resolve(strict=False) != canonical_path
    ):
        reasons.append("disposable registration does not match run, path, and HEAD")
    if not evidence.exact_authorization:
        reasons.append("exact authorization missing")
    if not evidence.authorization_run_id or evidence.authorization_run_id != evidence.expected_run_id:
        reasons.append("run authorization mismatch")
    if (
        evidence.authorized_path is None
        or evidence.authorized_head != expected_head
        or evidence.authorized_path.resolve(strict=False) != canonical_path
    ):
        reasons.append("authorization does not match path and HEAD")
    if not evidence.inactive_thread:
        reasons.append("thread still active or unknown")
    if not evidence.inactive_process:
        reasons.append("process still active or unknown")
    if not evidence.no_active_lease:
        reasons.append("active or unknown lease")
    if not evidence.commits_remotely_reachable:
        reasons.append("candidate commits are not remotely reachable")
    if not evidence.evidence_remotely_reachable:
        reasons.append("evidence is not remotely reachable")
    if not evidence.recovery_proof_passed:
        reasons.append("recovery proof missing or failed")
    repo_root: Path | None = None
    if not reasons:
        try:
            head, dirty, repo_root = _current_state(canonical_path)
            if head != expected_head:
                reasons.append("HEAD mismatch")
            if dirty:
                reasons.append("worktree dirty or has untracked files")
        except (OSError, ValueError, subprocess.CalledProcessError):
            reasons.append("Git worktree identity or status unknown")
    size = tree_size_bytes(canonical_path) if canonical_path.exists() else 0
    eligible = not reasons
    return EligibilityReport(
        canonical_path,
        canonical_root,
        expected_head,
        repo_root,
        eligible,
        tuple(reasons),
        "REMOVAL_ELIGIBLE" if eligible else "QUARANTINED_PRESERVED",
        size,
    )


def remove_eligible(
    report: EligibilityReport,
    revalidate: Callable[[], RemovalEvidence],
) -> RemovalReceipt:
    """Recheck every local invariant immediately, then invoke non-force removal."""
    if not report.eligible or report.repo_root is None:
        raise RuntimeError("revalidation failed: candidate was not eligible")
    fresh = assess_removal(report.path, report.managed_root, report.expected_head, revalidate())
    if not fresh.eligible or fresh.repo_root != report.repo_root:
        raise RuntimeError("revalidation failed: " + "; ".join(fresh.reasons or ("repository changed",)))
    command = ("git", "worktree", "remove", "--", str(report.path))
    subprocess.run(command, cwd=report.repo_root, check=True)
    if report.path.exists() or report.path.is_symlink():
        raise RuntimeError("removal command completed but worktree path remains")
    return RemovalReceipt(report.path, report.expected_head, True, fresh.size_before_bytes, 0, command)
