"""Generated-only structural contract for future library generations.

This module validates manifests and referenced bytes; it does not publish or
switch any operational generation pointer.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
from typing import Any
import uuid

from gate0.canonical_json import canonical_bytes


_MANIFEST_SCHEMA = "vip.personal-local.library-generation-manifest.v1"
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")
_MANIFEST_FIELDS = frozenset({
    "schema_id", "generation_id", "library_id", "inventory_id",
    "inventory_revision_id", "inventory_sha256", "inventory_state",
    "coverage_state", "included_occurrence_ids", "excluded_occurrences",
    "artifacts",
})
_EXCLUSION_FIELDS = frozenset({"occurrence_id", "reason_code"})
_ARTIFACT_FIELDS = frozenset({"artifact_id", "kind", "relative_path", "sha256", "byte_count"})


def _identifier(value: object, code: str) -> str:
    if (type(value) is not str or not value or len(value.encode("utf-8")) > 256
            or any(ord(ch) < 0x20 for ch in value)):
        raise ValueError(code)
    return value


def _digest(value: object, code: str) -> str:
    if type(value) is not str or _DIGEST.fullmatch(value) is None:
        raise ValueError(code)
    return value


def _closed(value: object, fields: frozenset[str], code: str) -> dict[str, Any]:
    if type(value) is not dict or frozenset(value) != fields:
        raise ValueError(code)
    return value


def inventory_snapshot_sha256(inventory: object) -> str:
    """Commit to the full CP05-B inventory snapshot, including scan issues."""
    from .personal_library_inventory import InventoryEntry, InventoryIssue, InventorySnapshot

    if type(inventory) is not InventorySnapshot:
        raise ValueError("LIBRARY_GENERATION_VERIFIED_INVENTORY_REQUIRED")
    if type(inventory.library_id) is not str or not inventory.library_id:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_ID_INVALID")
    if type(inventory.entries) is not tuple or type(inventory.issues) is not tuple:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_RECORD_INVALID")
    entries = []
    for entry in inventory.entries:
        if type(entry) is not InventoryEntry:
            raise ValueError("LIBRARY_GENERATION_INVENTORY_ENTRY_INVALID")
        entries.append({
            "relative_path": entry.relative_path, "occurrence_id": entry.occurrence_id,
            "content_id": entry.content_id, "source_revision_id": entry.source_revision_id,
            "size_bytes": entry.size_bytes, "modified_ns": entry.modified_ns,
            "sha256": entry.sha256, "relocation_candidate_for": entry.relocation_candidate_for,
        })
    issues = []
    for issue in inventory.issues:
        if type(issue) is not InventoryIssue:
            raise ValueError("LIBRARY_GENERATION_INVENTORY_ISSUE_INVALID")
        issues.append({"path": issue.path, "code": issue.code})
    entries.sort(key=lambda item: (item["relative_path"].casefold(), item["relative_path"]))
    issues.sort(key=lambda item: (item["path"].casefold(), item["path"], item["code"]))
    if (len({item["relative_path"] for item in entries}) != len(entries)
            or len({item["occurrence_id"] for item in entries}) != len(entries)):
        raise ValueError("LIBRARY_GENERATION_INVENTORY_DUPLICATE_ENTRY")
    raw = canonical_bytes({
        "schema_id": "vip.personal-local.inventory-snapshot.v1",
        "library_id": inventory.library_id,
        "entries": entries,
        "issues": issues,
    })
    return hashlib.sha256(raw).hexdigest()


def inventory_issue_occurrence_id(inventory: object, issue: object) -> str:
    """Derive the same stable occurrence identity used for a path-only scan issue."""
    from .personal_library_inventory import InventoryIssue, InventorySnapshot

    if type(inventory) is not InventorySnapshot or type(issue) is not InventoryIssue:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_ISSUE_INVALID")
    if not issue.path or issue.path.startswith("/") or ".." in issue.path.split("/"):
        raise ValueError("LIBRARY_GENERATION_INVENTORY_ISSUE_PATH_INVALID")
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, inventory.library_id)
    return f"occ_{uuid.uuid5(namespace, 'path:' + issue.path).hex}"


@dataclass(frozen=True, slots=True)
class GenerationArtifactReference:
    artifact_id: str
    kind: str
    relative_path: str
    sha256: str
    byte_count: int


@dataclass(frozen=True, slots=True, init=False)
class ValidatedLibraryGenerationManifest:
    generation_id: str
    library_id: str
    inventory_id: str
    inventory_revision_id: str
    inventory_sha256: str
    coverage_state: str
    included_occurrence_ids: tuple[str, ...]
    excluded_occurrences: tuple[tuple[str, str], ...]
    artifacts: tuple[GenerationArtifactReference, ...]
    sha256: str
    canonical_bytes: bytes

    def __init__(self, *args: object, **kwargs: object) -> None:
        raise TypeError("LIBRARY_GENERATION_MANIFEST_REQUIRES_VALIDATION")


def _validate_positive_bound(bound: int | None, code: str) -> None:
    if bound is None:
        return
    if type(bound) is not int or bound <= 0:
        raise ValueError(code)


def _exceeds_bound(size: int, max_bytes: int | None) -> bool:
    return max_bytes is not None and size > max_bytes


def _validate_manifest_size(raw: object, max_bytes: int | None) -> None:
    if type(raw) is not bytes or not raw:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    _validate_positive_bound(max_bytes, "LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    if _exceeds_bound(len(raw), max_bytes):
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")


def _read_chunk_size(total: int, max_artifact_bytes: int | None) -> int:
    if max_artifact_bytes is None:
        return 1024 * 1024
    return min(1024 * 1024, max_artifact_bytes + 1 - total)


def _decode_manifest_json(raw: bytes) -> object:
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_JSON_INVALID") from exc


def _check_manifest_identifiers(item: dict[str, Any]) -> None:
    for field in ("generation_id", "library_id", "inventory_id", "inventory_revision_id"):
        _identifier(item[field], "LIBRARY_GENERATION_" + field.upper() + "_INVALID")


def _parse_manifest_item(raw: bytes, expected_sha256: str) -> tuple[dict[str, Any], str]:
    expected = _digest(expected_sha256, "LIBRARY_GENERATION_MANIFEST_DIGEST_INVALID")
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_DIGEST_MISMATCH")
    item = _closed(_decode_manifest_json(raw), _MANIFEST_FIELDS, "LIBRARY_GENERATION_MANIFEST_FIELDS_INVALID")
    if canonical_bytes(item) != raw or item["schema_id"] != _MANIFEST_SCHEMA:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_CANONICAL_OR_SCHEMA_INVALID")
    _check_manifest_identifiers(item)
    return item, actual


_UNCERTAIN_INVENTORY_CODES = frozenset({
    "DIRECTORY_UNAVAILABLE",
    "SOURCE_UNAVAILABLE",
    "SOURCE_REVISION_CHANGED",
})


def _inventory_matches_item(item: dict[str, Any], inventory: Any, actual_sha: str) -> bool:
    if item["library_id"] != inventory.library_id or item["inventory_id"] != inventory.library_id:
        return False
    return item["inventory_revision_id"] == actual_sha and item["inventory_sha256"] == actual_sha


def _require_verified_inventory(item: dict[str, Any], inventory: object) -> None:
    # An unavailable or revoked root cannot support a new coverage claim.
    if item["inventory_state"] != "VERIFIED":
        raise ValueError("LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")
    from .personal_library_inventory import InventorySnapshot
    if type(inventory) is not InventorySnapshot:
        raise ValueError("LIBRARY_GENERATION_VERIFIED_INVENTORY_REQUIRED")
    for issue in inventory.issues:
        if issue.code in _UNCERTAIN_INVENTORY_CODES:
            raise ValueError("LIBRARY_GENERATION_INVENTORY_NOT_VERIFIED")


def _verify_manifest_inventory(item: dict[str, Any], inventory: object) -> str:
    actual_inventory_sha = inventory_snapshot_sha256(inventory)
    if not _inventory_matches_item(item, inventory, actual_inventory_sha):
        raise ValueError("LIBRARY_GENERATION_INVENTORY_CONTENT_MISMATCH")
    _require_verified_inventory(item, inventory)
    state = item["coverage_state"]
    if type(state) is not str or state not in {"COMPLETE", "PARTIAL"}:
        raise ValueError("LIBRARY_GENERATION_COVERAGE_STATE_INVALID")
    return state


def _parse_included_occurrences(included_raw: list[Any]) -> tuple[str, ...]:
    included = tuple(_identifier(value, "LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
                     for value in included_raw)
    if len(set(included)) != len(included):
        raise ValueError("LIBRARY_GENERATION_INCLUDED_OCCURRENCE_INVALID")
    return included


def _parse_excluded_occurrences(excluded_raw: list[Any]) -> list[tuple[str, str]]:
    excluded: list[tuple[str, str]] = []
    for raw_exclusion in excluded_raw:
        exclusion = _closed(raw_exclusion, _EXCLUSION_FIELDS,
                            "LIBRARY_GENERATION_EXCLUSION_FIELDS_INVALID")
        occurrence = _identifier(exclusion["occurrence_id"], "LIBRARY_GENERATION_EXCLUSION_ID_INVALID")
        reason = _identifier(exclusion["reason_code"], "LIBRARY_GENERATION_EXCLUSION_REASON_INVALID")
        excluded.append((occurrence, reason))
    return excluded


def _check_coverage_state_consistency(state: str, excluded: list[tuple[str, str]]) -> None:
    if state == "COMPLETE" and excluded:
        raise ValueError("LIBRARY_GENERATION_COMPLETE_HAS_EXCLUSIONS")
    if state == "PARTIAL" and not excluded:
        raise ValueError("LIBRARY_GENERATION_PARTIAL_EXCLUSIONS_REQUIRED")


def _check_no_coverage_overlap(included: tuple[str, ...], excluded: list[tuple[str, str]]) -> None:
    excluded_ids = [occurrence for occurrence, _ in excluded]
    if len(set(excluded_ids)) != len(excluded_ids) or set(included).intersection(excluded_ids):
        raise ValueError("LIBRARY_GENERATION_OCCURRENCE_COVERAGE_OVERLAP")


def _parse_coverage_lists(item: dict[str, Any], state: str) -> tuple[tuple[str, ...], list[tuple[str, str]]]:
    included_raw, excluded_raw = item["included_occurrence_ids"], item["excluded_occurrences"]
    if type(included_raw) is not list or type(excluded_raw) is not list:
        raise ValueError("LIBRARY_GENERATION_COVERAGE_INVALID")
    included = _parse_included_occurrences(included_raw)
    excluded = _parse_excluded_occurrences(excluded_raw)
    _check_no_coverage_overlap(included, excluded)
    _check_coverage_state_consistency(state, excluded)
    return included, excluded


def _build_issue_reason_map(inventory: Any) -> dict[str, str]:
    return {
        inventory_issue_occurrence_id(inventory, issue): issue.code for issue in inventory.issues
    }


def _check_excluded_issue_reasons(excluded: list[tuple[str, str]], issue_reason: dict[str, str]) -> None:
    for occurrence, reason in excluded:
        if issue_reason.get(occurrence, reason) != reason:
            raise ValueError("LIBRARY_GENERATION_ISSUE_REASON_MISMATCH")


def _inventory_occurrence_ids(inventory: Any) -> set[str]:
    return {entry.occurrence_id for entry in inventory.entries}


def _excluded_occurrence_ids(excluded: list[tuple[str, str]]) -> set[str]:
    return {occurrence for occurrence, _ in excluded}


def _check_coverage_sets(
    included_ids: set[str],
    excluded_ids: set[str],
    inventory_ids: set[str],
    issue_ids: set[str],
) -> None:
    if included_ids.union(excluded_ids) != inventory_ids.union(issue_ids):
        raise ValueError("LIBRARY_GENERATION_COVERAGE_INVENTORY_MISMATCH")
    if not included_ids.isdisjoint(issue_ids):
        raise ValueError("LIBRARY_GENERATION_ISSUE_MUST_BE_EXCLUDED")


def _verify_coverage_against_inventory(
    inventory: Any,
    state: str,
    included: tuple[str, ...],
    excluded: list[tuple[str, str]],
) -> None:
    issue_reason = _build_issue_reason_map(inventory)
    _check_coverage_sets(
        set(included),
        _excluded_occurrence_ids(excluded),
        _inventory_occurrence_ids(inventory),
        set(issue_reason),
    )
    _check_excluded_issue_reasons(excluded, issue_reason)
    if state == "COMPLETE" and inventory.issues:
        raise ValueError("LIBRARY_GENERATION_COMPLETE_HAS_INVENTORY_ISSUES")


def _has_invalid_path_part(path: str) -> bool:
    for part in path.split("/"):
        if part in {"", ".", ".."}:
            return True
    return False


def _is_relative_posix_path(path: str) -> bool:
    if "\\" in path or PurePosixPath(path).is_absolute():
        return False
    return not _has_invalid_path_part(path)


def _validate_artifact_relative_path(path: object) -> str:
    if type(path) is not str or not path:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    if not _is_relative_posix_path(path):
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_PATH_INVALID")
    return path


def _parse_manifest_artifact(raw_artifact: object) -> GenerationArtifactReference:
    artifact = _closed(raw_artifact, _ARTIFACT_FIELDS,
                       "LIBRARY_GENERATION_ARTIFACT_FIELDS_INVALID")
    artifact_id = _identifier(artifact["artifact_id"], "LIBRARY_GENERATION_ARTIFACT_ID_INVALID")
    kind = _identifier(artifact["kind"], "LIBRARY_GENERATION_ARTIFACT_KIND_INVALID")
    path = _validate_artifact_relative_path(artifact["relative_path"])
    digest = _digest(artifact["sha256"], "LIBRARY_GENERATION_ARTIFACT_DIGEST_INVALID")
    size = artifact["byte_count"]
    if type(size) is not int or size <= 0:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_INVALID")
    return GenerationArtifactReference(artifact_id, kind, path, digest, size)


def _record_unique_artifact(
    ref: GenerationArtifactReference,
    artifact_ids: set[str],
    paths: set[str],
    artifacts: list[GenerationArtifactReference],
) -> None:
    if ref.artifact_id in artifact_ids or ref.relative_path in paths:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_DUPLICATE")
    artifact_ids.add(ref.artifact_id)
    paths.add(ref.relative_path)
    artifacts.append(ref)


def _parse_manifest_artifacts(artifacts_raw: object) -> tuple[GenerationArtifactReference, ...]:
    if type(artifacts_raw) is not list or not artifacts_raw:
        raise ValueError("LIBRARY_GENERATION_ARTIFACTS_REQUIRED")
    artifacts: list[GenerationArtifactReference] = []
    artifact_ids: set[str] = set()
    paths: set[str] = set()
    for raw_artifact in artifacts_raw:
        _record_unique_artifact(_parse_manifest_artifact(raw_artifact), artifact_ids, paths, artifacts)
    return tuple(artifacts)


def _build_validated_manifest(
    item: dict[str, Any],
    coverage: tuple[str, tuple[str, ...], tuple[tuple[str, str], ...]],
    artifacts: tuple[GenerationArtifactReference, ...],
    digest_and_raw: tuple[str, bytes],
) -> ValidatedLibraryGenerationManifest:
    state, included, excluded = coverage
    actual, raw = digest_and_raw
    result = object.__new__(ValidatedLibraryGenerationManifest)
    for name, value in (
        ("generation_id", item["generation_id"]), ("library_id", item["library_id"]),
        ("inventory_id", item["inventory_id"]), ("inventory_revision_id", item["inventory_revision_id"]),
        ("inventory_sha256", item["inventory_sha256"]), ("coverage_state", state),
        ("included_occurrence_ids", included), ("excluded_occurrences", excluded),
        ("artifacts", artifacts), ("sha256", actual), ("canonical_bytes", raw),
    ):
        object.__setattr__(result, name, value)
    return result


def validate_library_generation_manifest(raw: bytes, *, expected_sha256: str, inventory: object,
                                         max_bytes: int | None = None
                                         ) -> ValidatedLibraryGenerationManifest:
    """Validate a canonical manifest and distinguish valid partial from corrupt."""
    _validate_manifest_size(raw, max_bytes)
    item, actual = _parse_manifest_item(raw, expected_sha256)
    state = _verify_manifest_inventory(item, inventory)
    included, excluded = _parse_coverage_lists(item, state)
    _verify_coverage_against_inventory(inventory, state, included, excluded)
    artifacts = _parse_manifest_artifacts(item["artifacts"])
    return _build_validated_manifest(item, (state, included, tuple(excluded)), artifacts, (actual, raw))


def _stat_tuple(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _open_artifact_fd(root_fd: int, relative_path: str) -> int:
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    parts = relative_path.split("/")
    parent_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child_fd = os.open(component, dir_flags, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        return os.open(parts[-1], file_flags, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def _stream_hash_artifact_fd(fd: int, max_artifact_bytes: int | None) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, _read_chunk_size(total, max_artifact_bytes))
        if not block:
            break
        total += len(block)
        if _exceeds_bound(total, max_artifact_bytes):
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")
        digest.update(block)
    return digest.hexdigest(), total


def _check_artifact_stat(meta: os.stat_result, expected_size: int) -> None:
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_METADATA_MISMATCH")
    if meta.st_size != expected_size:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_METADATA_MISMATCH")


def _verify_single_artifact(
    root_fd: int,
    artifact: GenerationArtifactReference,
    max_artifact_bytes: int | None,
) -> None:
    if _exceeds_bound(artifact.byte_count, max_artifact_bytes):
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")
    fd = _open_artifact_fd(root_fd, artifact.relative_path)
    try:
        before = os.fstat(fd)
        _check_artifact_stat(before, artifact.byte_count)
        actual_sha, total = _stream_hash_artifact_fd(fd, max_artifact_bytes)
        if _stat_tuple(before) != _stat_tuple(os.fstat(fd)):
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ")
        if total != artifact.byte_count or actual_sha != artifact.sha256:
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_DIGEST_MISMATCH")
    finally:
        os.close(fd)


def verify_generation_artifacts(root: str | Path, manifest: ValidatedLibraryGenerationManifest,
                                *, max_artifact_bytes: int | None = None) -> None:
    """Verify every declared generated artifact beneath root without symlink traversal."""
    if type(manifest) is not ValidatedLibraryGenerationManifest:
        raise TypeError("VALIDATED_LIBRARY_GENERATION_MANIFEST_REQUIRED")
    _validate_positive_bound(max_artifact_bytes, "LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID")
    root_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    root_fd = os.open(Path(root), root_flags)
    try:
        for artifact in manifest.artifacts:
            _verify_single_artifact(root_fd, artifact, max_artifact_bytes)
    finally:
        os.close(root_fd)
