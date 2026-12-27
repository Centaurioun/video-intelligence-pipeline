"""Personal-library playback authorization helpers shared by Discover and Collections."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from .personal_library_inventory import InventoryRoot


@dataclass(frozen=True)
class _PlaybackTargetQuery:
    library_id: str
    occurrence_id: str
    window_fingerprint: str
    expected_generation: str | None = None
    expected_source_revision_id: str | None = None
    expected_source_sha256: str | None = None


@dataclass(frozen=True)
class _SourceIdentityQuery:
    occurrence_id: str
    source_revision_id: str | None = None
    collection_id: str | None = None
    selection_id: str | None = None
    window_fingerprint: str | None = None


@dataclass(frozen=True)
class _SealedPlaybackTarget:
    library_id: str
    root: InventoryRoot
    window: dict
    occurrence_id: str
    source_revision_id: str
    entry: object | None


_UNAVAILABLE_SOURCE_PLAYBACK = {
    "status": "UNAVAILABLE",
    "availability": "UNAVAILABLE",
    "source_locator": None,
    "playback_identity_continuity": "NOT_ESTABLISHED",
    "error_code": "SOURCE_PLAYBACK_UNAVAILABLE",
}

_UNAVAILABLE_SOURCE_SEEK = {
    "status": "UNAVAILABLE",
    "error_code": "SOURCE_SEEK_UNAVAILABLE",
    "source_locator": None,
}


def _lookup_scoped_library(service: object, library_id: str) -> object:
    try:
        item = service.registry.get(library_id)
    except KeyError:
        code = "LIBRARY_SCOPE_DENIED" if service.allowed is not None else "LIBRARY_NOT_FOUND"
        raise ValueError(code) from None
    if service.allowed is not None and Path(item.root_path) != service.allowed:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    return item


def _matches_restored_root(root: InventoryRoot, restored_stat: object | None) -> bool:
    if restored_stat is None or root._selected is None:
        return False
    return os.path.samestat(root._selected, restored_stat)


def enforce_library_scope(service: object, library_id: str) -> tuple[object, InventoryRoot]:
    item = _lookup_scoped_library(service, library_id)
    if not service.restore(item):
        service._roots.pop(Path(item.root_path), None)
        raise ValueError("LIBRARY_OFFLINE")
    root = InventoryRoot.create(Path(item.root_path), item.library_id)
    if not _matches_restored_root(root, service._roots.get(root.path)):
        raise ValueError("LIBRARY_OFFLINE")
    return item, root


def _bindings_for_occurrence(window: dict, occurrence_id: str) -> list[tuple[dict, dict]]:
    return [
        (window, binding)
        for binding in window["occurrence_bindings"]
        if binding["occurrence_id"] == occurrence_id
    ]


def _find_window_occurrence_matches(
    identity: object, query: _PlaybackTargetQuery
) -> list[tuple[dict, dict]]:
    matches: list[tuple[dict, dict]] = []
    for window in identity.expected_coverage:
        if window["window_fingerprint"] == query.window_fingerprint:
            matches.extend(_bindings_for_occurrence(window, query.occurrence_id))
    return matches


def _verify_expected_source_binding(
    binding: dict, entry: object | None, query: _PlaybackTargetQuery
) -> None:
    expected_rev = query.expected_source_revision_id
    if expected_rev is not None and binding["source_revision_id"] != expected_rev:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    if query.expected_source_sha256 is None:
        return
    if entry is None or entry.sha256 != query.expected_source_sha256:
        raise ValueError("STALE_PLAYBACK_SOURCE")


def _fill_window_field(enriched: dict, field: str, entry: object | None, attr: str) -> None:
    if enriched.get(field):
        return
    if entry is None:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    enriched[field] = getattr(entry, attr)


def _enrich_window_from_entry(window: dict, entry: object | None) -> dict:
    enriched = dict(window)
    _fill_window_field(enriched, "relative_path", entry, "relative_path")
    _fill_window_field(enriched, "source_sha256", entry, "sha256")
    return enriched


def _match_playback_window_binding(
    identity: object, snapshot: object, query: _PlaybackTargetQuery
) -> tuple[dict, dict, object | None]:
    matches = _find_window_occurrence_matches(identity, query)
    if not matches:
        raise ValueError("PLAYBACK_NOT_FOUND")
    if len(matches) != 1:
        raise ValueError("PLAYBACK_AMBIGUOUS")
    window, binding = matches[0]
    entries_by_key = {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    _verify_expected_source_binding(binding, entry, query)
    return _enrich_window_from_entry(window, entry), binding, entry


def resolve_sealed_playback_target(
    service: object, query: _PlaybackTargetQuery
) -> _SealedPlaybackTarget:
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    item, root = enforce_library_scope(service, query.library_id)
    manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, item.library_id, service.jobs
    )
    validate_identity(identity)
    if query.expected_generation is not None and manifest.sha256 != query.expected_generation:
        raise ValueError("STALE_PLAYBACK_GENERATION")
    enriched, binding, entry = _match_playback_window_binding(identity, snapshot, query)
    return _SealedPlaybackTarget(
        library_id=item.library_id,
        root=root,
        window=enriched,
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        entry=entry,
    )


def authorize_library_playback(
    service: object, query: _PlaybackTargetQuery, resolve_playback_fn: object
) -> tuple[dict, _SealedPlaybackTarget]:
    target = resolve_sealed_playback_target(service, query)
    stage_dir = service.state / "stage"
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    playback = resolve_playback_fn(
        target.root,
        target.occurrence_id,
        target.source_revision_id,
        target.window,
        stage=stage_dir,
    )
    return playback, target


def _validated_relative_source_path(window: dict) -> Path:
    rel = window.get("relative_path")
    if not isinstance(rel, str) or not rel:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return rel_path


def _assert_pinned_stat_matches_entry(stat_tuple: tuple, entry: object | None) -> None:
    if entry is None:
        return
    _dev, _ino, size_bytes, modified_ns = stat_tuple
    if size_bytes != entry.size_bytes or modified_ns != entry.modified_ns:
        raise ValueError("SOURCE_REVISION_CHANGED")


def _verify_pinned_source_metadata(
    root: InventoryRoot, window: dict, entry: object | None
) -> None:
    """Lightweight O(1) pinned-fd stat check without full-file staging or ffprobe."""
    from .personal_production import _open_pinned_source

    rel_path = _validated_relative_source_path(window)
    fd, before = _open_pinned_source(root.path / rel_path)
    try:
        _assert_pinned_stat_matches_entry(before, entry)
    finally:
        os.close(fd)


def _binding_matches_query(binding: dict, query: _SourceIdentityQuery) -> bool:
    if binding["occurrence_id"] != query.occurrence_id:
        return False
    expected_rev = query.source_revision_id
    if expected_rev is not None and binding["source_revision_id"] != expected_rev:
        return False
    return True


def _window_matches_fingerprint(window: dict, window_fingerprint: str | None) -> bool:
    return window_fingerprint is None or window["window_fingerprint"] == window_fingerprint


def _window_query_matches(
    window: dict, query: _SourceIdentityQuery
) -> list[tuple[str, str]]:
    return [
        (window["window_fingerprint"], binding["source_revision_id"])
        for binding in window["occurrence_bindings"]
        if _binding_matches_query(binding, query)
    ]


def _matching_window_bindings(
    identity: object, query: _SourceIdentityQuery
) -> list[tuple[str, str]]:
    matches: list[tuple[str, str]] = []
    for window in identity.expected_coverage:
        if _window_matches_fingerprint(window, query.window_fingerprint):
            matches.extend(_window_query_matches(window, query))
    return matches


def _load_accessible_library_identity(service: object, library: object) -> object | None:
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    if service.allowed is not None and Path(library.root_path) != service.allowed:
        return None
    if not service.restore(library):
        return None
    try:
        _manifest, identity, _snapshot = completed_generation_with_inventory(
            service.index, library.library_id, service.jobs
        )
        validate_identity(identity)
    except (FileNotFoundError, OSError, RuntimeError, ValueError):
        return None
    return identity


def _select_unique_revision_candidate(
    raw_matches: list[tuple[str, str, str]],
) -> tuple[str, str, str]:
    candidates: dict[tuple[str, str], str] = {}
    for library_id, wf, rev in raw_matches:
        candidates.setdefault((library_id, rev), wf)
    if len(candidates) != 1:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    (library_id, rev), wf = next(iter(candidates.items()))
    return library_id, wf, rev


def _select_unique_unscoped_candidate(
    raw_matches: list[tuple[str, str, str]], *, exact_window: bool
) -> tuple[str, str, str]:
    if not exact_window:
        return _select_unique_revision_candidate(raw_matches)
    if len(raw_matches) != 1:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    return raw_matches[0]


def _collect_library_matches(
    service: object, library: object, query: _SourceIdentityQuery
) -> list[tuple[str, str, str]]:
    identity = _load_accessible_library_identity(service, library)
    if identity is None:
        return []
    return [
        (library.library_id, wf, rev)
        for wf, rev in _matching_window_bindings(identity, query)
    ]


def resolve_unscoped_playback_candidate(
    service: object, query: _SourceIdentityQuery
) -> _PlaybackTargetQuery:
    raw_matches: list[tuple[str, str, str]] = []
    for library in service.registry.libraries():
        raw_matches.extend(_collect_library_matches(service, library, query))
    library_id, wf, rev = _select_unique_unscoped_candidate(
        raw_matches, exact_window=query.window_fingerprint is not None
    )
    return _PlaybackTargetQuery(
        library_id=library_id,
        occurrence_id=query.occurrence_id,
        window_fingerprint=wf,
        expected_source_revision_id=rev,
    )


def _verify_saved_hit_matches(hit: object, query: _SourceIdentityQuery) -> None:
    if hit.occurrence_id != query.occurrence_id:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    if query.source_revision_id is not None and hit.source_revision_id != query.source_revision_id:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    if query.window_fingerprint is not None and hit.window_fingerprint != query.window_fingerprint:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")


def resolve_collection_playback_query(
    workspace: object, query: _SourceIdentityQuery
) -> _PlaybackTargetQuery:
    from .personal_search_receipts import _resolve_personal_library_id

    hit = workspace._lookup_saved_window_hit(query.collection_id, query.selection_id)
    _verify_saved_hit_matches(hit, query)
    library_id = _resolve_personal_library_id(workspace._service, hit)
    if not isinstance(library_id, str) or not library_id:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    return _PlaybackTargetQuery(
        library_id=library_id,
        occurrence_id=query.occurrence_id,
        window_fingerprint=hit.window_fingerprint,
        expected_source_revision_id=hit.source_revision_id,
        expected_source_sha256=hit.source_sha256,
    )


def _authorized_seek_response(hit: object) -> dict:
    return {
        "status": "OK",
        "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME",
        "seek_request": {
            "selection_kind": "WINDOW",
            "occurrence_id": hit.occurrence_id,
            "source_revision_id": hit.source_revision_id,
            "source_sha256": hit.source_sha256,
            "stream_index": hit.stream_index,
            "target_pts": hit.start_pts,
            "end_pts_exclusive": hit.end_pts_exclusive,
            "timebase_num": hit.timebase_num,
            "timebase_den": hit.timebase_den,
        },
    }


def build_collection_seek_response(
    workspace: object, collection_id: str, selection_id: str
) -> dict:
    from .personal_search_receipts import _resolve_personal_library_id

    try:
        hit = workspace._lookup_saved_window_hit(collection_id, selection_id)
        library_id = _resolve_personal_library_id(workspace._service, hit)
        if not isinstance(library_id, str) or not library_id:
            return _UNAVAILABLE_SOURCE_SEEK.copy()
        target = workspace._service.resolve_sealed_playback_target(
            _PlaybackTargetQuery(
                library_id=library_id,
                occurrence_id=hit.occurrence_id,
                window_fingerprint=hit.window_fingerprint,
                expected_source_revision_id=hit.source_revision_id,
                expected_source_sha256=hit.source_sha256,
            )
        )
        _verify_pinned_source_metadata(target.root, target.window, target.entry)
        return _authorized_seek_response(hit)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return _UNAVAILABLE_SOURCE_SEEK.copy()


def _authorized_source_identity_response(
    playback: dict, target: _SealedPlaybackTarget
) -> dict:
    return {
        "status": "OK",
        "availability": "AVAILABLE",
        "source_locator": playback["source_path"],
        "occurrence_id": target.occurrence_id,
        "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED",
        "source_revision_id": target.source_revision_id,
        "playback_identity_continuity": "NOT_ESTABLISHED",
        "source_pts": playback["source_pts"],
        "stream_start_pts": playback["stream_start_pts"],
        "relative_pts": playback["relative_pts"],
        "timebase_num": playback["timebase_num"],
        "timebase_den": playback["timebase_den"],
    }


def authorize_workspace_playback(
    workspace: object, query: _SourceIdentityQuery
) -> dict:
    try:
        if query.collection_id is not None and query.selection_id is not None:
            target_query = resolve_collection_playback_query(workspace, query)
        else:
            target_query = resolve_unscoped_playback_candidate(workspace._service, query)
        playback, target = workspace._service.authorize_library_playback(target_query)
        return _authorized_source_identity_response(playback, target)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return _UNAVAILABLE_SOURCE_PLAYBACK.copy()
