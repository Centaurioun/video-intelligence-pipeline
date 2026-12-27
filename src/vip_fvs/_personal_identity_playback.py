"""Personal-library source_identity_playback verification and response helpers."""
from __future__ import annotations

import os
from pathlib import Path
import stat

from .personal_library_inventory import InventoryRoot
from .personal_library_publication import completed_generation_with_inventory
from .personal_production import (
    _assert_source_stable,
    _open_pinned_source,
    _stage_verified_copy,
    validate_identity,
)

_UNAVAILABLE_RESPONSE: dict[str, object] = {
    "status": "UNAVAILABLE",
    "availability": "UNAVAILABLE",
    "source_locator": None,
    "playback_identity_continuity": "NOT_ESTABLISHED",
    "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
}


def _unavailable_response() -> dict[str, object]:
    return dict(_UNAVAILABLE_RESPONSE)


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _valid_identity_args(occurrence_id: object, expected_revision: object) -> bool:
    if not _is_nonempty_str(occurrence_id):
        return False
    if expected_revision is None:
        return True
    return _is_nonempty_str(expected_revision)


def _is_admitted_library(service: object, library: object) -> bool:
    allowed = service.allowed
    return allowed is None or Path(library.root_path) == allowed


def _raise_if_current_pointer_exists(service: object, library: object) -> None:
    if os.path.lexists(service.index / library.library_id / "current"):
        raise ValueError("LIBRARY_GENERATION_INVALID")


def _load_library_snapshot(service: object, library: object):
    if not service.restore(library):
        return None
    try:
        _manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library.library_id, service.jobs
        )
    except FileNotFoundError:
        _raise_if_current_pointer_exists(service, library)
        return None
    validate_identity(identity)
    return snapshot


def _entry_matches(entry: object, occurrence_id: str, expected_revision: str | None) -> bool:
    if entry.occurrence_id != occurrence_id:
        return False
    return expected_revision is None or entry.source_revision_id == expected_revision


def _filter_snapshot_entries(
    library: object, entries: object, occurrence_id: str, expected_revision: str | None
) -> list[tuple[object, object]]:
    return [
        (library, entry)
        for entry in entries
        if _entry_matches(entry, occurrence_id, expected_revision)
    ]


def _matching_entries_in_library(
    service: object, library: object, occurrence_id: str, expected_revision: str | None
) -> list[tuple[object, object]]:
    if not _is_admitted_library(service, library):
        return []
    snapshot = _load_library_snapshot(service, library)
    if snapshot is None:
        return []
    return _filter_snapshot_entries(library, snapshot.entries, occurrence_id, expected_revision)


def _find_matching_entries(
    service: object, occurrence_id: str, expected_revision: str | None
) -> list[tuple[object, object]]:
    matches: list[tuple[object, object]] = []
    for library in service.registry.libraries():
        matches.extend(_matching_entries_in_library(service, library, occurrence_id, expected_revision))
    return matches


def _verify_pinned_root(service: object, library: object) -> InventoryRoot:
    root = InventoryRoot.create(Path(library.root_path), library.library_id)
    expected_stat = service._roots.get(root.path)
    if root._selected is None or expected_stat is None:
        raise ValueError("LIBRARY_OFFLINE")
    if not os.path.samestat(root._selected, expected_stat):
        raise ValueError("LIBRARY_OFFLINE")
    return root


def _parse_relative_source_path(rel: object) -> Path:
    if not _is_nonempty_str(rel):
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return rel_path


def _resolve_safe_source_path(root: InventoryRoot, entry: object) -> Path:
    rel_path = _parse_relative_source_path(entry.relative_path)
    source_path = root.path / rel_path
    if not source_path.is_absolute() or not source_path.is_relative_to(root.path):
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return source_path


def _assert_staged_regular_file(copy_path: Path) -> None:
    staged_stat = os.lstat(copy_path)
    if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
        raise ValueError("INVALID_STAGING_FILE")


def _verify_live_custody(source_path: Path, stage_dir: Path, expected_sha256: object) -> None:
    if not _is_nonempty_str(expected_sha256):
        raise ValueError("STALE_PLAYBACK_SOURCE")
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    fd, before = _open_pinned_source(source_path)
    copy_dir = None
    try:
        copy_dir, copy_path = _stage_verified_copy(fd, stage_dir, expected_sha256)
        _assert_staged_regular_file(copy_path)
        _assert_source_stable(fd, before)
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


def _ok_playback_response(source_path: Path, entry: object) -> dict[str, object]:
    return {
        "status": "OK",
        "availability": "AVAILABLE",
        "source_locator": str(source_path),
        "occurrence_id": entry.occurrence_id,
        "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED",
        "source_revision_id": entry.source_revision_id,
        "playback_identity_continuity": "NOT_ESTABLISHED",
    }


def resolve_personal_source_identity_playback(
    service: object,
    occurrence_id: str,
    expected_source_revision_id: str | None = None,
) -> dict[str, object]:
    """Re-verify admitted personal-library custody and return local playback authorization."""
    if not _valid_identity_args(occurrence_id, expected_source_revision_id):
        return _unavailable_response()
    try:
        matches = _find_matching_entries(service, occurrence_id, expected_source_revision_id)
        if len(matches) != 1:
            return _unavailable_response()
        library, entry = matches[0]
        root = _verify_pinned_root(service, library)
        source_path = _resolve_safe_source_path(root, entry)
        _verify_live_custody(source_path, service.state / "stage", entry.sha256)
        return _ok_playback_response(source_path, entry)
    except Exception:
        return _unavailable_response()
