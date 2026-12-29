"""Streaming canonical SHA-256 helpers for CP05-B inventory snapshots."""
from __future__ import annotations

import hashlib
from typing import Any

from gate0.canonical_json import canonical_bytes


def _entry_to_canonical_dict(entry: Any) -> dict[str, Any]:
    return {
        "relative_path": entry.relative_path,
        "occurrence_id": entry.occurrence_id,
        "content_id": entry.content_id,
        "source_revision_id": entry.source_revision_id,
        "size_bytes": entry.size_bytes,
        "modified_ns": entry.modified_ns,
        "sha256": entry.sha256,
        "relocation_candidate_for": entry.relocation_candidate_for,
    }


def _check_inventory_entry(
    entry: Any,
    entry_cls: type,
    seen_paths: set[str],
    seen_occs: set[str],
) -> None:
    if type(entry) is not entry_cls:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_ENTRY_INVALID")
    if entry.relative_path in seen_paths or entry.occurrence_id in seen_occs:
        raise ValueError("LIBRARY_GENERATION_INVENTORY_DUPLICATE_ENTRY")
    seen_paths.add(entry.relative_path)
    seen_occs.add(entry.occurrence_id)


def _validate_inventory_entries(raw_entries: tuple[Any, ...], entry_cls: type) -> list[Any]:
    seen_paths: set[str] = set()
    seen_occs: set[str] = set()
    entries: list[Any] = []
    for entry in raw_entries:
        _check_inventory_entry(entry, entry_cls, seen_paths, seen_occs)
        entries.append(entry)
    entries.sort(key=lambda item: (item.relative_path.casefold(), item.relative_path))
    return entries


def _validate_inventory_issues(raw_issues: tuple[Any, ...], issue_cls: type) -> list[Any]:
    issues: list[Any] = []
    for issue in raw_issues:
        if type(issue) is not issue_cls:
            raise ValueError("LIBRARY_GENERATION_INVENTORY_ISSUE_INVALID")
        issues.append(issue)
    issues.sort(key=lambda item: (item.path.casefold(), item.path, item.code))
    return issues


def _update_json_array(hasher: Any, items: list[Any], serializer: Any) -> None:
    sep = b""
    for item in items:
        hasher.update(sep)
        hasher.update(canonical_bytes(serializer(item)))
        sep = b","


def stream_inventory_snapshot_sha256(inventory: Any, entry_cls: type, issue_cls: type) -> str:
    """Compute canonical inventory snapshot SHA-256 incrementally without full buffer copy."""
    entries = _validate_inventory_entries(inventory.entries, entry_cls)
    issues = _validate_inventory_issues(inventory.issues, issue_cls)
    hasher = hashlib.sha256()
    hasher.update(b'{"entries":[')
    _update_json_array(hasher, entries, _entry_to_canonical_dict)
    hasher.update(b'],"issues":[')
    _update_json_array(hasher, issues, lambda issue: {"code": issue.code, "path": issue.path})
    hasher.update(b'],"library_id":')
    hasher.update(canonical_bytes(inventory.library_id))
    hasher.update(b',"schema_id":"vip.personal-local.inventory-snapshot.v1"}')
    return hasher.hexdigest()
