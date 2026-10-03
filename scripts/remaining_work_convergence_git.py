"""Exact Git object identity helpers for convergence candidates."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping


_FULL_OBJECT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


class GitEvidenceError(ValueError):
    """Raised when a claimed Git identity cannot be verified exactly."""


@dataclass(frozen=True)
class CandidateIdentity:
    """Verified immutable commit and tree identity for one candidate."""

    task_id: str
    candidate_sha: str
    tree_sha: str


def _run_git(repo_root: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_root), *args],
            check=False,
            env={**os.environ, "GIT_NO_REPLACE_OBJECTS": "1"},
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        raise GitEvidenceError(f"unable to run git: {exc}") from exc
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise GitEvidenceError(message or f"git {' '.join(args)} failed")
    return result.stdout


def _validate_full_object_id(value: object, label: str) -> str:
    if not isinstance(value, str) or not _FULL_OBJECT_ID.fullmatch(value):
        raise GitEvidenceError(f"{label} must be a full 40- or 64-character lowercase Git object ID")
    return value


def require_commit(repo_root: Path, supplied_sha: object, label: str = "commit") -> str:
    """Verify that ``supplied_sha`` names exactly an existing commit object.

    The explicit type check rejects annotated tag object IDs even though Git's
    ``^{commit}`` peeling syntax can resolve those tags to a commit.
    """

    sha = _validate_full_object_id(supplied_sha, label)
    _run_git(repo_root, "cat-file", "-e", f"{sha}^{{commit}}")
    object_type = _run_git(repo_root, "cat-file", "-t", sha).decode("ascii").strip()
    if object_type != "commit":
        raise GitEvidenceError(f"{label} {sha} is a {object_type}, not a commit object")
    resolved = _run_git(repo_root, "rev-parse", "--verify", f"{sha}^{{commit}}").decode("ascii").strip()
    if resolved != sha:
        raise GitEvidenceError(f"{label} does not resolve to the exact supplied commit ID")
    return sha


def resolve_candidate_identity(
    repo_root: Path, candidate: Mapping[str, object]
) -> CandidateIdentity:
    """Return candidate identity only when full commit/tree IDs match Git."""

    if not isinstance(candidate, Mapping):
        raise GitEvidenceError("candidate must be a mapping")
    task_id = candidate.get("task_id")
    if not isinstance(task_id, str) or not task_id.strip():
        raise GitEvidenceError("candidate task_id must be a non-empty string")

    candidate_sha = require_commit(repo_root, candidate.get("candidate_sha"), "candidate_sha")
    supplied_tree_sha = _validate_full_object_id(candidate.get("tree_sha"), "tree_sha")
    resolved_tree_sha = _run_git(
        repo_root, "rev-parse", "--verify", f"{candidate_sha}^{{tree}}"
    ).decode("ascii").strip()
    if supplied_tree_sha != resolved_tree_sha:
        raise GitEvidenceError(
            f"tree_sha mismatch for {candidate_sha}: expected {resolved_tree_sha}, "
            f"received {supplied_tree_sha}"
        )
    return CandidateIdentity(task_id, candidate_sha, resolved_tree_sha)
