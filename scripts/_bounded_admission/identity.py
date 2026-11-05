"""Git, workflow, runtime and dependency identities for receipt validation."""
from __future__ import annotations

import importlib.metadata
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from .contract import (
    LOCK_PATH, ORIGINAL_SOURCE_BLOBS, ORIGINAL_TEST_BLOB, REPOSITORY, SOURCE_PATHS,
    TEST_PATH, WORKFLOW,
)
from .junit import required_file_blockers, _sha256


def _git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo_root), *args], check=True, text=True, capture_output=True)
    return result.stdout.strip()


def _blob(repo_root: Path, path: str) -> str:
    return _git(repo_root, "rev-parse", f"HEAD:{path}")


def _positive_env_int(name: str, *, optional: bool = False) -> int | None:
    value = os.environ.get(name)
    if optional and value in (None, ""):
        return None
    if value is None or re.fullmatch(r"[1-9][0-9]*", value) is None:
        return None
    return int(value)


def _is_sha(value: Any) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _observed_identity(repo_root: Path) -> dict[str, Any]:
    return {
        "repository": os.environ.get("GITHUB_REPOSITORY", "NOT_OBSERVED"),
        "checkout_commit_sha": _git(repo_root, "rev-parse", "HEAD"),
        "checkout_tree_sha": _git(repo_root, "rev-parse", "HEAD^{tree}"),
        "pr_source_head_sha": os.environ.get("PR_SOURCE_HEAD_SHA", "NOT_OBSERVED"),
        "pr_base_sha": os.environ.get("PR_BASE_SHA", "NOT_OBSERVED"),
        "pr_merge_sha": os.environ.get("PR_MERGE_SHA") or None,
        "workflow_path": WORKFLOW,
        "workflow_blob_sha": _blob(repo_root, WORKFLOW) if (repo_root / WORKFLOW).is_file() else "NOT_OBSERVED",
        "implementation_blobs": {
            path: _blob(repo_root, path) if (repo_root / path).is_file() else "NOT_OBSERVED"
            for path in SOURCE_PATHS
        },
        "test_blob_sha": _blob(repo_root, TEST_PATH) if (repo_root / TEST_PATH).is_file() else "NOT_OBSERVED",
        "dependency_lock_sha256": _sha256(repo_root / LOCK_PATH) if (repo_root / LOCK_PATH).is_file() else "NOT_OBSERVED",
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}",
        "pytest_version": importlib.metadata.version("pytest"),
        "github_run_id": _positive_env_int("GITHUB_RUN_ID"),
        "github_job_id": _positive_env_int("GITHUB_JOB_ID", optional=True),
        "logical_job_key": os.environ.get("LOGICAL_JOB_KEY", "NOT_OBSERVED"),
    }


def _pull_request_blockers(identity: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if identity["repository"] != REPOSITORY:
        blockers.append("WRONG_REPOSITORY")
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request" or os.environ.get("PR_NUMBER") != "258":
        blockers.append("WRONG_PULL_REQUEST_CONTEXT")
    if os.environ.get("GITHUB_REF") != "refs/pull/258/merge":
        blockers.append("WRONG_PULL_REQUEST_REF")
    return blockers


def _merge_identity_blockers(identity: dict[str, Any]) -> list[str]:
    return _pr_merge_blockers(identity) + _checkout_identity_blockers(identity)


def _pr_merge_blockers(identity: dict[str, Any]) -> list[str]:
    blockers = _pr_endpoint_sha_blockers(identity)
    blockers.extend(_merge_sha_blockers(identity))
    return blockers


def _pr_endpoint_sha_blockers(identity: dict[str, Any]) -> list[str]:
    if not _is_sha(identity["pr_source_head_sha"]) or not _is_sha(identity["pr_base_sha"]):
        return ["PR_SOURCE_OR_BASE_SHA_NOT_OBSERVED"]
    return []


def _merge_sha_blockers(identity: dict[str, Any]) -> list[str]:
    merge_sha = identity["pr_merge_sha"]
    blockers: list[str] = []
    if merge_sha is not None and not _is_sha(merge_sha):
        blockers.append("PR_MERGE_SHA_INVALID")
    if merge_sha is None:
        blockers.append("PR_MERGE_SHA_NOT_OBSERVED")
    elif merge_sha != identity["checkout_commit_sha"]:
        blockers.append("PR_MERGE_SHA_CHECKOUT_MISMATCH")
    if merge_sha == identity["pr_source_head_sha"]:
        blockers.append("PR_MERGE_SHA_CONFUSED_WITH_SOURCE_HEAD")
    return blockers


def _checkout_identity_blockers(identity: dict[str, Any]) -> list[str]:
    if os.environ.get("GITHUB_SHA") != identity["checkout_commit_sha"]:
        return ["CHECKOUT_SHA_MISMATCH"]
    return []


def _ancestry_blockers(repo_root: Path, identity: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    for field_name in ("pr_source_head_sha", "pr_base_sha"):
        sha = identity[field_name]
        if _is_sha(sha):
            try:
                subprocess.run(
                    ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", sha, "HEAD"],
                    check=True, capture_output=True,
                )
            except subprocess.CalledProcessError:
                blockers.append(f"{field_name.upper()}_NOT_IN_CHECKOUT_ANCESTRY")
    return blockers


def _source_blob_blockers(identity: dict[str, Any]) -> list[str]:
    blockers = [
        f"ORIGINAL_SOURCE_BLOB_CHANGED:{path}"
        for path, original_blob in ORIGINAL_SOURCE_BLOBS.items()
        if identity["implementation_blobs"].get(path) != original_blob
    ]
    if identity["test_blob_sha"] != ORIGINAL_TEST_BLOB:
        blockers.append("ORIGINAL_BOUNDED_ADMISSION_TEST_BLOB_CHANGED")
    return blockers


def _runtime_blockers(repo_root: Path, identity: dict[str, Any]) -> list[str]:
    blockers: list[str] = []
    if os.environ.get("EXPECTED_PYTHON_VERSION") != identity["python_version"]:
        blockers.append("WRONG_PYTHON_VERSION")
    if identity["github_run_id"] is None:
        blockers.append("GITHUB_RUN_ID_NOT_OBSERVED")
    job_id_env = os.environ.get("GITHUB_JOB_ID")
    if job_id_env not in (None, "") and identity["github_job_id"] is None:
        blockers.append("GITHUB_JOB_ID_INVALID")
    if identity["logical_job_key"] in (None, "", "NOT_OBSERVED"):
        blockers.append("LOGICAL_JOB_KEY_NOT_OBSERVED")
    lock_path = repo_root / LOCK_PATH
    if lock_path.is_file() and not _pytest_matches_lock(identity["pytest_version"], lock_path):
        blockers.append("PYTEST_VERSION_DIFFERS_FROM_LOCKFILE")
    return blockers


def _pytest_matches_lock(pytest_version: str, lock_path: Path) -> bool:
    lock_text = lock_path.read_text(encoding="utf-8")
    pinned = next((line.strip().split("==", 1)[1] for line in lock_text.splitlines()
                   if line.strip().startswith("pytest==") and line.strip().count("==") == 1), None)
    return pinned is not None and pytest_version == pinned


def _identity(repo_root: Path) -> tuple[dict[str, Any], list[str]]:
    blockers = required_file_blockers(repo_root)
    identity = _observed_identity(repo_root)
    blockers.extend(_pull_request_blockers(identity))
    blockers.extend(_merge_identity_blockers(identity))
    blockers.extend(_ancestry_blockers(repo_root, identity))
    blockers.extend(_source_blob_blockers(identity))
    blockers.extend(_runtime_blockers(repo_root, identity))
    return identity, blockers
