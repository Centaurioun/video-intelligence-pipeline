"""Verification for immutable, digest-bound Git evidence references."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Mapping

from scripts.remaining_work_convergence_git import (
    GitEvidenceError,
    _run_git,
    _validate_full_object_id,
    require_commit,
)


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _validated_repo_path(value: object) -> str:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise GitEvidenceError("Git blob locator path must be a non-empty repository-relative POSIX path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in value.split("/")):
        raise GitEvidenceError("Git blob locator path must not be absolute or traverse directories")
    return value


def _resolve_committed_blob(repo_root: Path, revision: str, path: str, expected_blob: str) -> bytes:
    output = _run_git(repo_root, "ls-tree", "-z", "--full-tree", revision, "--", path)
    entries = [entry for entry in output.split(b"\x00") if entry]
    matching: list[tuple[str, str, str]] = []
    for entry in entries:
        try:
            metadata, entry_path = entry.split(b"\t", 1)
            mode, object_type, object_id = metadata.decode("ascii").split(" ", 2)
            decoded_path = entry_path.decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError) as exc:
            raise GitEvidenceError("Git returned an invalid tree entry") from exc
        if decoded_path == path:
            matching.append((mode, object_type, object_id))

    if len(matching) != 1:
        raise GitEvidenceError(f"path {path!r} is absent or ambiguous in source revision {revision}")
    mode, object_type, resolved_blob = matching[0]
    if object_type != "blob" or mode in {"120000", "160000"}:
        raise GitEvidenceError(f"path {path!r} does not identify a regular Git blob")
    if resolved_blob != expected_blob:
        raise GitEvidenceError(
            f"blob mismatch for {path!r} at {revision}: expected {resolved_blob}, received {expected_blob}"
        )

    actual_type = _run_git(repo_root, "cat-file", "-t", expected_blob).decode("ascii").strip()
    if actual_type != "blob":
        raise GitEvidenceError(f"evidence object {expected_blob} is a {actual_type}, not a blob")
    return _run_git(repo_root, "cat-file", "blob", expected_blob)


def verify_evidence_ref(repo_root: Path, evidence_ref: Mapping[str, object]) -> None:
    """Resolve a typed Git blob reference and compare the SHA-256 of its bytes.

    Supported locator form::

        {
          "locator": {"type": "git_blob", "path": "...", "blob_sha": "..."},
          "source_revision": "<full commit object ID>",
          "sha256": "<lowercase SHA-256 of exact blob bytes>"
        }

    A path, ref name, or current worktree file is never used as a fallback.
    """

    if not isinstance(evidence_ref, Mapping):
        raise GitEvidenceError("evidence reference must be a mapping")
    locator = evidence_ref.get("locator")
    if not isinstance(locator, Mapping):
        raise GitEvidenceError("evidence reference requires a typed immutable locator")
    if locator.get("type") != "git_blob":
        raise GitEvidenceError("unsupported evidence locator type")

    path = _validated_repo_path(locator.get("path"))
    blob_sha = _validate_full_object_id(locator.get("blob_sha"), "blob_sha")
    source_revision = require_commit(repo_root, evidence_ref.get("source_revision"), "source_revision")
    supplied_digest = evidence_ref.get("sha256")
    if not isinstance(supplied_digest, str) or not _SHA256.fullmatch(supplied_digest):
        raise GitEvidenceError("sha256 must be 64 lowercase hexadecimal characters")

    exact_bytes = _resolve_committed_blob(repo_root, source_revision, path, blob_sha)
    actual_digest = hashlib.sha256(exact_bytes).hexdigest()
    if actual_digest != supplied_digest:
        raise GitEvidenceError(
            f"SHA-256 mismatch for immutable evidence blob {blob_sha}: "
            f"expected {actual_digest}, received {supplied_digest}"
        )
