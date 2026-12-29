"""Personal identity playback resolution helpers for the desktop bridge."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from ._personal_library_streaming import publication_limit_kwargs

_UNAVAILABLE_PLAYBACK: dict[str, Any] = {
    "status": "UNAVAILABLE",
    "availability": "UNAVAILABLE",
    "source_locator": None,
    "playback_identity_continuity": "NOT_ESTABLISHED",
    "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
}


def unavailable_playback_response() -> dict[str, Any]:
    return dict(_UNAVAILABLE_PLAYBACK)


def _binding_matches(binding: dict[str, Any], entry: Any) -> bool:
    same_occ = binding["occurrence_id"] == entry.occurrence_id
    return same_occ and binding["source_revision_id"] == entry.source_revision_id


def _window_binds_entry(window: dict[str, Any], entry: Any) -> bool:
    return any(_binding_matches(binding, entry) for binding in window["occurrence_bindings"])


def _find_matching_window(identity: Any, entry: Any) -> dict[str, Any] | None:
    return next(
        (window for window in identity.expected_coverage if _window_binds_entry(window, entry)),
        None,
    )


def _entry_matches(entry: Any, occurrence_id: str, expected_rev: str | None) -> bool:
    if entry.occurrence_id != occurrence_id:
        return False
    return expected_rev is None or entry.source_revision_id == expected_rev


def _load_library_generation(service: Any, library_id: str) -> tuple[Any, Any] | None:
    from .personal_delivery import _is_synthetic_identity
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    try:
        _manifest, identity, snapshot = completed_generation_with_inventory(
            service.index, library_id, service.jobs, **publication_limit_kwargs(service)
        )
    except FileNotFoundError:
        return None
    if not _is_synthetic_identity(identity):
        validate_identity(identity)
    return identity, snapshot


def _match_entry(
    item: Any,
    identity: Any,
    entry: Any,
    target: tuple[str, str | None],
) -> tuple[Any, Any, dict[str, Any]] | None:
    occurrence_id, expected_rev = target
    if not _entry_matches(entry, occurrence_id, expected_rev):
        return None
    window = _find_matching_window(identity, entry)
    return None if window is None else (item, entry, window)


def _matches_in_library(
    service: Any,
    item: Any,
    target: tuple[str, str | None],
) -> list[tuple[Any, Any, dict[str, Any]]]:
    loaded = _load_library_generation(service, item.library_id)
    if loaded is None:
        return []
    identity, snapshot = loaded
    candidates = (_match_entry(item, identity, entry, target) for entry in snapshot.entries)
    return [match for match in candidates if match is not None]


def _library_allowed(service: Any, item: Any) -> bool:
    allowed = getattr(service, "allowed", None)
    return allowed is None or Path(item.root_path) == allowed


def _collect_matches(
    service: Any,
    occurrence_id: str,
    expected_rev: str | None,
) -> list[tuple[Any, Any, dict[str, Any]]]:
    target = (occurrence_id, expected_rev)
    matches: list[tuple[Any, Any, dict[str, Any]]] = []
    for item in service.registry.libraries():
        if _library_allowed(service, item):
            matches.extend(_matches_in_library(service, item, target))
    return matches


def _field_conflicts(enriched: dict[str, Any], key: str, expected: str) -> bool:
    existing = enriched.get(key)
    return bool(existing) and existing != expected


def _enrich_window_from_entry(window: dict[str, Any], entry: Any) -> dict[str, Any] | None:
    enriched = dict(window)
    if _field_conflicts(enriched, "relative_path", entry.relative_path):
        return None
    if _field_conflicts(enriched, "source_sha256", entry.sha256):
        return None
    enriched["relative_path"] = entry.relative_path
    enriched["source_sha256"] = entry.sha256
    return enriched


def _verified_library_root(service: Any, item: Any) -> Any | None:
    from .personal_library_inventory import InventoryRoot

    if not service.restore(item):
        return None
    root = InventoryRoot.create(Path(item.root_path), item.library_id)
    known = service._roots.get(root.path)
    if known is None or not os.path.samestat(root._selected, known):
        return None
    return root


def _format_playback_ok(entry: Any, window: dict[str, Any], playback: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "OK",
        "availability": "AVAILABLE",
        "source_locator": playback["source_path"],
        "source_path": playback["source_path"],
        "source_pts": playback["source_pts"],
        "stream_start_pts": playback["stream_start_pts"],
        "relative_pts": playback["relative_pts"],
        "stream_index": int(window["stream_index"]),
        "timebase_num": playback["timebase_num"],
        "timebase_den": playback["timebase_den"],
        "occurrence_id": entry.occurrence_id,
        "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED",
        "source_revision_id": entry.source_revision_id,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "error_code": None,
    }


def _valid_request(service: Any, occurrence_id: object) -> bool:
    return service is not None and type(occurrence_id) is str and bool(occurrence_id)


def _resolve_verified_context(
    service: Any,
    match: tuple[Any, Any, dict[str, Any]],
) -> tuple[Any, Any, dict[str, Any], dict[str, Any]] | None:
    item, entry, window = match
    root = _verified_library_root(service, item)
    if root is None:
        return None
    enriched = _enrich_window_from_entry(window, entry)
    return None if enriched is None else (root, entry, window, enriched)


def resolve_personal_identity_playback(
    service: Any,
    occurrence_id: str,
    expected_source_revision_id: str | None = None,
) -> dict[str, Any]:
    """Resolve verified personal library playback for a single occurrence."""
    from .personal_delivery import resolve_playback

    if not _valid_request(service, occurrence_id):
        return unavailable_playback_response()
    matches = _collect_matches(service, occurrence_id, expected_source_revision_id)
    if len(matches) != 1:
        return unavailable_playback_response()
    context = _resolve_verified_context(service, matches[0])
    if context is None:
        return unavailable_playback_response()
    root, entry, window, enriched = context
    stage_dir = service.state / "stage"
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    playback = resolve_playback(
        root, entry.occurrence_id, entry.source_revision_id, enriched, stage=stage_dir
    )
    return _format_playback_ok(entry, window, playback)
