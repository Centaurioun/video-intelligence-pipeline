"""Generated-only structural contract for future library generations.

This module validates manifests and referenced bytes; it does not publish or
switch any operational generation pointer.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
from typing import Any
import uuid

from gate0.canonical_json import canonical_bytes
from ._personal_library_manifest_validation import (
    parse_manifest_envelope,
    validate_manifest_artifacts,
    validate_manifest_coverage,
    validate_manifest_identifiers,
    validate_manifest_inventory,
)
from ._personal_library_streaming import (
    DEFAULT_MAX_MANIFEST_BYTES,
    validate_artifact_bound,
    verify_artifact_fd,
)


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


def _build_validated_manifest(
    item: dict[str, Any],
    state: str,
    coverage: tuple[tuple[str, ...], tuple[tuple[str, str], ...], tuple[GenerationArtifactReference, ...]],
    digest_and_raw: tuple[str, bytes],
) -> ValidatedLibraryGenerationManifest:
    included, excluded, artifacts = coverage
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
                                         max_bytes: int | None = DEFAULT_MAX_MANIFEST_BYTES
                                         ) -> ValidatedLibraryGenerationManifest:
    """Validate a canonical manifest and distinguish valid partial from corrupt."""
    item, actual = parse_manifest_envelope(raw, expected_sha256, max_bytes)
    validate_manifest_identifiers(item)
    actual_inventory_sha = inventory_snapshot_sha256(inventory)
    state = validate_manifest_inventory(item, inventory, actual_inventory_sha)
    included, excluded = validate_manifest_coverage(
        item, inventory, state, inventory_issue_occurrence_id
    )
    artifacts = validate_manifest_artifacts(item["artifacts"], GenerationArtifactReference)
    return _build_validated_manifest(
        item, state, (included, excluded, artifacts), (actual, raw)
    )


def verify_generation_artifacts(root: str | Path, manifest: ValidatedLibraryGenerationManifest,
                                *, max_artifact_bytes: int | None = None) -> None:
    """Verify every declared generated artifact beneath root without symlink traversal."""
    if type(manifest) is not ValidatedLibraryGenerationManifest:
        raise TypeError("VALIDATED_LIBRARY_GENERATION_MANIFEST_REQUIRED")
    validate_artifact_bound(max_artifact_bytes)
    root_path = Path(root)
    root_fd = os.open(root_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        for artifact in manifest.artifacts:
            if max_artifact_bytes is not None and artifact.byte_count > max_artifact_bytes:
                raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")
            parts = artifact.relative_path.split("/")
            parent_fd = os.dup(root_fd)
            try:
                for component in parts[:-1]:
                    child_fd = os.open(component, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                                       | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
                    os.close(parent_fd)
                    parent_fd = child_fd
                fd = os.open(parts[-1], os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                             | getattr(os, "O_NONBLOCK", 0), dir_fd=parent_fd)
                try:
                    verify_artifact_fd(fd, artifact.byte_count, artifact.sha256, max_artifact_bytes)
                finally:
                    os.close(fd)
            finally:
                os.close(parent_fd)
    finally:
        os.close(root_fd)
