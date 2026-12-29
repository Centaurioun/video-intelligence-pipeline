"""Private collection, window-lookup, and catalog helpers for personal_delivery."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
from types import SimpleNamespace

from ._personal_library_streaming import publication_limit_kwargs
from .personal_library_inventory import InventoryRoot


_REQUIRED_HIT_DICT_KEYS = frozenset({
    "library_id",
    "generation",
    "occurrence_id",
    "window_fingerprint",
    "score",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
})

_PLAYBACK_ARGUMENT_KEYS = frozenset({
    "library_id",
    "occurrence_id",
    "window_fingerprint",
    "generation",
})

_SEEK_DENIED_RESPONSE = {
    "status": "UNAVAILABLE",
    "error_code": "SOURCE_SEEK_UNAVAILABLE",
    "source_locator": None,
}


def is_synthetic_identity(identity: object) -> bool:
    generation = getattr(identity, "generation", None)
    return isinstance(generation, dict) and generation.get("qualification_mode") == "SYNTHETIC"


def is_valid_window_timing(
    start_pts: object,
    end_pts_exclusive: object,
    timebase_num: object,
    timebase_den: object,
) -> bool:
    if not all(type(v) is int for v in (start_pts, end_pts_exclusive, timebase_num, timebase_den)):
        return False
    if timebase_num <= 0 or timebase_den <= 0:
        return False
    return math.gcd(timebase_num, timebase_den) == 1 and end_pts_exclusive > start_pts


def _find_occurrence_binding(window: dict, occurrence_id: object) -> dict | None:
    for binding in window["occurrence_bindings"]:
        if binding["occurrence_id"] == occurrence_id:
            return binding
    return None


def find_sealed_window_binding(
    expected_coverage,
    window_fingerprint: object,
    occurrence_id: object,
) -> tuple[int, dict, dict] | None:
    """Return the first (row_idx, window, binding) matching fingerprint and occurrence."""
    for row_idx, window in enumerate(expected_coverage):
        if window["window_fingerprint"] != window_fingerprint:
            continue
        binding = _find_occurrence_binding(window, occurrence_id)
        if binding is not None:
            return row_idx, window, binding
    return None


def index_snapshot_entries(snapshot) -> dict[tuple[str, str], object]:
    return {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}


def _generation_matches_hit(service, library_id: str, hit_key) -> bool:
    from .personal_library_publication import completed_generation

    try:
        manifest, _identity = completed_generation(
            service.index, library_id, service.jobs, **publication_limit_kwargs(service),
        )
    except Exception:
        return False
    return manifest.sha256 in (hit_key.generation_id, hit_key.snapshot_sha256)


def _find_library_by_generation(service, hit_key) -> str | None:
    list_fn = getattr(service.registry, "libraries", None) or getattr(service.registry, "list", None)
    if not callable(list_fn):
        return None
    for item in list_fn():
        if _generation_matches_hit(service, item.library_id, hit_key):
            return item.library_id
    return None


def _dict_library_id(hit_key: dict) -> str | None:
    library_id = hit_key.get("library_id")
    return library_id if _is_non_empty_str(library_id) else None


def resolve_personal_library_id(service, hit_key: object) -> str | None:
    """Resolve library_id from a canonical HitKey or legacy dict hit_key."""
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, dict):
        return _dict_library_id(hit_key)
    if not isinstance(hit_key, HitKey):
        return None
    if hit_key.query_id.startswith("personal:"):
        library_id = hit_key.query_id[len("personal:"):]
        if library_id:
            return library_id
    return _find_library_by_generation(service, hit_key)


def _load_online_library(service, library_id: str):
    try:
        item = service.registry.get(library_id)
    except KeyError as exc:
        raise ValueError("LIBRARY_NOT_FOUND") from exc
    if not service.restore(item):
        raise ValueError("LIBRARY_OFFLINE")
    return item


def _validate_non_synthetic_identity(identity) -> None:
    if not is_synthetic_identity(identity):
        from .personal_production import validate_identity
        validate_identity(identity)


def _extract_hit_key_targets(hit_key: object) -> tuple[object, object, object]:
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, HitKey):
        return hit_key.window_fingerprint, hit_key.occurrence_id, hit_key.source_revision_id
    if isinstance(hit_key, dict):
        return (
            hit_key.get("window_fingerprint"),
            hit_key.get("occurrence_id"),
            hit_key.get("source_revision_id"),
        )
    raise ValueError("INVALID_HIT_KEY")


def _require_resolved_library_id(service, hit_key: object) -> str:
    library_id = resolve_personal_library_id(service, hit_key)
    if not _is_non_empty_str(library_id):
        raise ValueError("INVALID_LIBRARY_ID")
    return library_id


def _require_verified_binding(identity, hit_key: object) -> None:
    target_fp, target_occ, target_rev = _extract_hit_key_targets(hit_key)
    matched = find_sealed_window_binding(identity.expected_coverage, target_fp, target_occ)
    if matched is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    _row_idx, _window, binding = matched
    if target_rev is not None and binding["source_revision_id"] != target_rev:
        raise ValueError("SOURCE_REVISION_DRIFT")


def verify_window_reference(service, candidate) -> object:
    """Verify a window reference candidate against its current sealed generation."""
    from .collections import VerifiedWindowReference
    from .personal_library_publication import completed_generation

    library_id = _require_resolved_library_id(service, candidate.hit_key)
    _load_online_library(service, library_id)
    _manifest, identity = completed_generation(
        service.index, library_id, service.jobs, **publication_limit_kwargs(service),
    )
    _validate_non_synthetic_identity(identity)
    _require_verified_binding(identity, candidate.hit_key)
    return VerifiedWindowReference(
        hit_key=candidate.hit_key,
        original_query=candidate.original_query,
        original_rank=candidate.original_rank,
        score=candidate.score,
        evidence_class=candidate.evidence_class,
    )


def _is_non_empty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _is_valid_hit_score(score_raw: object) -> bool:
    return type(score_raw) in (int, float) and math.isfinite(score_raw)


def _extract_hit_identity_fields(hit: dict) -> tuple[str, str, str, str]:
    if not _REQUIRED_HIT_DICT_KEYS.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    fields = (hit["library_id"], hit["generation"], hit["occurrence_id"], hit["window_fingerprint"])
    if not all(_is_non_empty_str(v) for v in fields):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return fields


def _validate_hit_timing_and_score(hit: dict) -> None:
    valid_timing = is_valid_window_timing(
        hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"],
    )
    if not valid_timing or not _is_valid_hit_score(hit["score"]):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _validate_hit_dict_shape(hit: dict) -> tuple[str, str, str, str]:
    fields = _extract_hit_identity_fields(hit)
    _validate_hit_timing_and_score(hit)
    return fields


def _timing_tuple(record: dict) -> tuple[int, int, int, int]:
    return (
        int(record["start_pts"]),
        int(record["end_pts_exclusive"]),
        int(record["timebase_num"]),
        int(record["timebase_den"]),
    )


def _window_timing_matches(hit: dict, window: dict) -> bool:
    return _timing_tuple(hit) == _timing_tuple(window)


def _is_valid_query_text(raw_query: object, max_chars: int) -> bool:
    if type(raw_query) is not str or "\x00" in raw_query:
        return False
    stripped = raw_query.strip()
    return 0 < len(stripped) <= max_chars


def _validate_hit_query(hit: dict) -> str:
    from .collections import MAX_WINDOW_QUERY_CHARS

    raw_query = hit.get("query")
    if not _is_valid_query_text(raw_query, MAX_WINDOW_QUERY_CHARS):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return raw_query.strip()


def _is_valid_rank(rank_raw: object) -> bool:
    return type(rank_raw) is int and 1 <= rank_raw <= (1 << 63) - 1


def _validate_hit_query_and_evidence(hit: dict) -> tuple[str, int, str]:
    from .collections import _EVIDENCE_CLASSES

    original_query = _validate_hit_query(hit)
    rank_raw = hit.get("rank")
    if not _is_valid_rank(rank_raw):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    evidence_class = hit.get("evidence_class")
    if type(evidence_class) is not str or evidence_class not in _EVIDENCE_CLASSES:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return original_query, rank_raw, evidence_class


def _construct_hit_key(library_id: str, original_query: str, sealed: tuple, matched: tuple):
    from .media_presentation_contracts import HitKey

    manifest, identity, entry = sealed
    row_idx, window, binding = matched
    query_sha256 = hashlib.sha256(original_query.encode("utf-8")).hexdigest()
    return HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=query_sha256,
        snapshot_sha256=manifest.sha256,
        compatibility_sha256=identity.video_generation_id,
        generation_id=manifest.sha256,
        revision_id=identity.video_revision_id,
        row_id=int(row_idx),
        expected_ordinal=int(window.get("expected_ordinal", row_idx)),
        window_fingerprint=window["window_fingerprint"],
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=entry.sha256,
        stream_index=int(window["stream_index"]),
        start_pts=int(window["start_pts"]),
        end_pts_exclusive=int(window["end_pts_exclusive"]),
        timebase_num=int(window["timebase_num"]),
        timebase_den=int(window["timebase_den"]),
    )


def _match_sealed_hit_entry(identity, snapshot, hit: dict):
    matched = find_sealed_window_binding(
        identity.expected_coverage, hit["window_fingerprint"], hit["occurrence_id"],
    )
    if matched is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    _row_idx, window, binding = matched
    if not _window_timing_matches(hit, window):
        raise ValueError("WINDOW_TIMING_MISMATCH")
    entry = index_snapshot_entries(snapshot).get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    return matched, entry


def build_candidate_from_hit_dict(service, hit: dict):
    """Validate a raw hit dictionary against the sealed generation and build a candidate."""
    from .collections import WindowReferenceCandidate
    from .personal_library_publication import completed_generation_with_inventory

    library_id, generation, _occ, _fp = _validate_hit_dict_shape(hit)
    _load_online_library(service, library_id)
    manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, library_id, service.jobs, **publication_limit_kwargs(service),
    )
    _validate_non_synthetic_identity(identity)
    if manifest.sha256 != generation:
        raise ValueError("STALE_GENERATION")
    matched, entry = _match_sealed_hit_entry(identity, snapshot, hit)
    original_query, rank_raw, evidence_class = _validate_hit_query_and_evidence(hit)
    hit_key = _construct_hit_key(library_id, original_query, (manifest, identity, entry), matched)
    return WindowReferenceCandidate(
        hit_key=hit_key,
        original_query=original_query,
        original_rank=rank_raw,
        score=float(hit["score"]),
        evidence_class=evidence_class,
    )


def _assert_explicit_playback_entry(enriched: dict, entry) -> None:
    if entry is None:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    if enriched.get("relative_path") not in (None, "", entry.relative_path):
        raise ValueError("STALE_PLAYBACK_SOURCE")
    if enriched.get("source_sha256") not in (None, "", entry.sha256):
        raise ValueError("STALE_PLAYBACK_SOURCE")


def _fill_missing_playback_field(enriched: dict, entry, field: str, attr: str) -> None:
    if enriched.get(field):
        return
    if entry is None:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    enriched[field] = getattr(entry, attr)


def enrich_playback_window(window: dict, binding: dict, entries_by_key: dict, *, explicit: bool) -> dict:
    enriched = dict(window)
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if explicit:
        _assert_explicit_playback_entry(enriched, entry)
    _fill_missing_playback_field(enriched, entry, "relative_path", "relative_path")
    _fill_missing_playback_field(enriched, entry, "source_sha256", "sha256")
    if explicit and len(window["occurrence_bindings"]) != 1:
        raise ValueError("PLAYBACK_AMBIGUOUS")
    return enriched


def _open_verified_inventory_root(service, item) -> InventoryRoot:
    root = InventoryRoot.create(Path(item.root_path), item.library_id)
    if not os.path.samestat(root._selected, service._roots[root.path]):
        raise ValueError("LIBRARY_OFFLINE")
    return root


def _require_playback_generation(service, item, arguments: dict) -> tuple:
    from .personal_library_publication import completed_generation_with_inventory

    manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, item.library_id, service.jobs, **publication_limit_kwargs(service),
    )
    _validate_non_synthetic_identity(identity)
    if manifest.sha256 != arguments["generation"]:
        raise ValueError("STALE_PLAYBACK_GENERATION")
    return identity, snapshot


def load_playback_moment_context(service, arguments: dict) -> tuple:
    """Validate playback arguments and load sealed root, window, binding, and snapshot."""
    item = service.registry.get(arguments["library_id"])
    if not service.restore(item):
        raise ValueError("LIBRARY_OFFLINE")
    if set(arguments) != _PLAYBACK_ARGUMENT_KEYS:
        raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
    identity, snapshot = _require_playback_generation(service, item, arguments)
    root = _open_verified_inventory_root(service, item)
    matched = find_sealed_window_binding(
        identity.expected_coverage, arguments["window_fingerprint"], arguments["occurrence_id"],
    )
    if matched is None:
        raise ValueError("PLAYBACK_NOT_FOUND")
    _row_idx, window, binding = matched
    return root, window, binding, snapshot


def _find_unique_window_reference(store, collection_id: str, selection_id: str):
    store.get(collection_id)
    matches = []
    offset = 0
    while True:
        page = store.list_window_references(collection_id, limit=100, offset=offset)
        matches.extend(ref for ref in page if ref.selection_id == selection_id)
        if len(page) < 100 or len(matches) > 1:
            break
        offset += len(page)
    return matches[0] if len(matches) == 1 else None


def _enrich_seek_window(window: dict, entry) -> dict:
    enriched = dict(window)
    if not enriched.get("relative_path"):
        enriched["relative_path"] = entry.relative_path
    if not enriched.get("source_sha256"):
        enriched["source_sha256"] = entry.sha256
    return enriched


def _format_seek_payload(hit) -> dict:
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


def _match_seek_window_and_entry(identity, snapshot, hit):
    matched = find_sealed_window_binding(
        identity.expected_coverage, hit.window_fingerprint, hit.occurrence_id,
    )
    if matched is None:
        return None
    _row_idx, window, binding = matched
    if binding["source_revision_id"] != hit.source_revision_id:
        return None
    entry = index_snapshot_entries(snapshot).get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None or entry.sha256 != hit.source_sha256:
        return None
    return window, binding, entry


def _load_seek_library_item(service, hit):
    library_id = resolve_personal_library_id(service, hit)
    if not _is_non_empty_str(library_id):
        return None
    item = service.registry.get(library_id)
    return item if service.restore(item) else None


def _resolve_verified_seek_hit(service, hit, playback_resolver) -> dict | None:
    from .personal_library_publication import completed_generation_with_inventory

    item = _load_seek_library_item(service, hit)
    if item is None:
        return None
    _manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, item.library_id, service.jobs, **publication_limit_kwargs(service),
    )
    _validate_non_synthetic_identity(identity)
    found = _match_seek_window_and_entry(identity, snapshot, hit)
    if found is None:
        return None
    window, binding, entry = found
    root = InventoryRoot.create(Path(item.root_path), item.library_id)
    if not os.path.samestat(root._selected, service._roots[root.path]):
        return None
    stage_dir = service.state / "stage"
    stage_dir.mkdir(exist_ok=True, mode=0o700)
    enriched = _enrich_seek_window(window, entry)
    playback_resolver(root, binding["occurrence_id"], binding["source_revision_id"], enriched, stage=stage_dir)
    return _format_seek_payload(hit)


def _extract_valid_seek_hit(store, collection_id: str, selection_id: str):
    from .media_presentation_contracts import HitKey

    ref = _find_unique_window_reference(store, collection_id, selection_id)
    if ref is None or not isinstance(ref.hit_key, HitKey):
        return None
    hit = ref.hit_key
    if not is_valid_window_timing(hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den):
        return None
    return hit


def resolve_collection_seek_request(
    workspace,
    collection_id: str,
    selection_id: str,
    *,
    playback_resolver,
) -> dict:
    """Resolve an authorized seek request for a stored collection window reference."""
    try:
        hit = _extract_valid_seek_hit(workspace.store, collection_id, selection_id)
        if hit is None:
            return dict(_SEEK_DENIED_RESPONSE)
        resolved = _resolve_verified_seek_hit(workspace._service, hit, playback_resolver)
        return resolved if resolved is not None else dict(_SEEK_DENIED_RESPONSE)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return dict(_SEEK_DENIED_RESPONSE)


def _stream_indices_by_source(expected_coverage) -> dict[tuple[str, str], set[int]]:
    streams: dict[tuple[str, str], set[int]] = {}
    for window in expected_coverage:
        _record_window_streams(streams, window)
    return streams


def _record_window_streams(streams: dict[tuple[str, str], set[int]], window: dict) -> None:
    stream_index = window["stream_index"]
    for binding in window["occurrence_bindings"]:
        key = (binding["occurrence_id"], binding["source_revision_id"])
        streams.setdefault(key, set()).add(stream_index)


def _build_catalog_entry(entry, streams: dict, included: set[str]) -> SimpleNamespace:
    candidates = streams.get((entry.occurrence_id, entry.source_revision_id), set())
    stream = next(iter(candidates)) if len(candidates) == 1 else None
    return SimpleNamespace(
        occurrence_id=entry.occurrence_id,
        revision_id=entry.source_revision_id,
        source_sha256=entry.sha256,
        selected_stream_index=stream,
        occurrence_identity_state="VERIFIED" if stream is not None else "UNKNOWN",
        display_name=Path(entry.relative_path).name,
        indexed=entry.occurrence_id in included,
    )


def _collect_library_catalog_entries(manifest, identity, inventory) -> list[SimpleNamespace]:
    streams = _stream_indices_by_source(identity.expected_coverage)
    included = set(manifest.included_occurrence_ids)
    return [_build_catalog_entry(entry, streams, included) for entry in inventory.entries]


def _load_catalog_library_generation(service, library):
    from .personal_library_publication import completed_generation_with_inventory

    if not service.restore(library):
        raise ValueError("LIBRARY_OFFLINE")
    try:
        return completed_generation_with_inventory(
            service.index, library.library_id, service.jobs, **publication_limit_kwargs(service),
        )
    except FileNotFoundError:
        if os.path.lexists(service.index / library.library_id / "current"):
            raise ValueError("LIBRARY_GENERATION_INVALID")
        return None


def _catalog_manifest_digest(generations: list[tuple[str, str]]) -> str:
    payload = json.dumps(sorted(generations), separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_catalog_context(service):
    """Project only sealed generations of libraries admitted to this desktop."""
    entries = []
    generations = []
    for library in service.registry.libraries():
        if service.allowed is not None and Path(library.root_path) != service.allowed:
            continue
        loaded = _load_catalog_library_generation(service, library)
        if loaded is None:
            continue
        manifest, identity, inventory = loaded
        generations.append((library.library_id, manifest.sha256))
        entries.extend(_collect_library_catalog_entries(manifest, identity, inventory))
    digest = _catalog_manifest_digest(generations)
    return SimpleNamespace(manifest=SimpleNamespace(entries=tuple(entries), manifest_digest=digest))
