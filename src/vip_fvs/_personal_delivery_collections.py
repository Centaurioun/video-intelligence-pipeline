"""Private collection, window-lookup, and catalog helpers for personal_delivery."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
from types import SimpleNamespace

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


def find_sealed_window_binding(
    expected_coverage,
    window_fingerprint: object,
    occurrence_id: object,
) -> tuple[int, dict, dict] | None:
    """Return the first (row_idx, window, binding) matching fingerprint and occurrence."""
    for row_idx, window in enumerate(expected_coverage):
        if window["window_fingerprint"] != window_fingerprint:
            continue
        for binding in window["occurrence_bindings"]:
            if binding["occurrence_id"] == occurrence_id:
                return row_idx, window, binding
    return None


def index_snapshot_entries(snapshot) -> dict[tuple[str, str], object]:
    return {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}


def _find_library_by_generation(service, hit_key) -> str | None:
    list_fn = getattr(service.registry, "libraries", None) or getattr(service.registry, "list", None)
    if not callable(list_fn):
        return None
    from .personal_library_publication import completed_generation

    for item in list_fn():
        try:
            manifest, _identity = completed_generation(service.index, item.library_id, service.jobs)
        except Exception:
            continue
        if manifest.sha256 in (hit_key.generation_id, hit_key.snapshot_sha256):
            return item.library_id
    return None


def resolve_personal_library_id(service, hit_key: object) -> str | None:
    """Resolve library_id from a canonical HitKey or legacy dict hit_key."""
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, dict):
        library_id = hit_key.get("library_id")
        return library_id if isinstance(library_id, str) and library_id else None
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


def verify_window_reference(service, candidate) -> object:
    """Verify a window reference candidate against its current sealed generation."""
    from .collections import VerifiedWindowReference
    from .personal_library_publication import completed_generation

    hit_key = candidate.hit_key
    library_id = resolve_personal_library_id(service, hit_key)
    if not isinstance(library_id, str) or not library_id:
        raise ValueError("INVALID_LIBRARY_ID")
    _load_online_library(service, library_id)
    _manifest, identity = completed_generation(service.index, library_id, service.jobs)
    _validate_non_synthetic_identity(identity)
    target_fp, target_occ, target_rev = _extract_hit_key_targets(hit_key)
    matched = find_sealed_window_binding(identity.expected_coverage, target_fp, target_occ)
    if matched is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    _row_idx, _window, binding = matched
    if target_rev is not None and binding["source_revision_id"] != target_rev:
        raise ValueError("SOURCE_REVISION_DRIFT")
    return VerifiedWindowReference(
        hit_key=candidate.hit_key,
        original_query=candidate.original_query,
        original_rank=candidate.original_rank,
        score=candidate.score,
        evidence_class=candidate.evidence_class,
    )


def _is_non_empty_str(value: object) -> bool:
    return type(value) is str and bool(value)


def _validate_hit_dict_shape(hit: dict) -> tuple[str, str, str, str]:
    if not _REQUIRED_HIT_DICT_KEYS.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    library_id = hit["library_id"]
    generation = hit["generation"]
    occurrence_id = hit["occurrence_id"]
    window_fingerprint = hit["window_fingerprint"]
    if not all(_is_non_empty_str(v) for v in (library_id, generation, occurrence_id, window_fingerprint)):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if not is_valid_window_timing(
        hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"],
    ):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    score_raw = hit["score"]
    if type(score_raw) not in (int, float) or not math.isfinite(score_raw):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return library_id, generation, occurrence_id, window_fingerprint


def _window_timing_matches(hit: dict, window: dict) -> bool:
    return (
        int(hit["start_pts"]) == int(window["start_pts"])
        and int(hit["end_pts_exclusive"]) == int(window["end_pts_exclusive"])
        and int(hit["timebase_num"]) == int(window["timebase_num"])
        and int(hit["timebase_den"]) == int(window["timebase_den"])
    )


def _validate_hit_query(hit: dict) -> str:
    from .collections import MAX_WINDOW_QUERY_CHARS

    raw_query = hit.get("query")
    if type(raw_query) is not str or not raw_query.strip() or "\x00" in raw_query:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    original_query = raw_query.strip()
    if len(original_query) > MAX_WINDOW_QUERY_CHARS:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return original_query


def _validate_hit_query_and_evidence(hit: dict) -> tuple[str, int, str]:
    from .collections import _EVIDENCE_CLASSES

    original_query = _validate_hit_query(hit)
    rank_raw = hit.get("rank")
    if type(rank_raw) is not int or not 1 <= rank_raw <= (1 << 63) - 1:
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


def build_candidate_from_hit_dict(service, hit: dict):
    """Validate a raw hit dictionary against the sealed generation and build a candidate."""
    from .collections import WindowReferenceCandidate
    from .personal_library_publication import completed_generation_with_inventory

    library_id, generation, occurrence_id, window_fingerprint = _validate_hit_dict_shape(hit)
    _load_online_library(service, library_id)
    manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, library_id, service.jobs,
    )
    _validate_non_synthetic_identity(identity)
    if manifest.sha256 != generation:
        raise ValueError("STALE_GENERATION")
    matched = find_sealed_window_binding(identity.expected_coverage, window_fingerprint, occurrence_id)
    if matched is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    _row_idx, window, binding = matched
    if not _window_timing_matches(hit, window):
        raise ValueError("WINDOW_TIMING_MISMATCH")
    entry = index_snapshot_entries(snapshot).get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    original_query, rank_raw, evidence_class = _validate_hit_query_and_evidence(hit)
    hit_key = _construct_hit_key(library_id, original_query, (manifest, identity, entry), matched)
    return WindowReferenceCandidate(
        hit_key=hit_key,
        original_query=original_query,
        original_rank=rank_raw,
        score=float(hit["score"]),
        evidence_class=evidence_class,
    )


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


def _resolve_verified_seek_hit(service, hit, playback_resolver) -> dict | None:
    from .personal_library_publication import completed_generation_with_inventory

    library_id = resolve_personal_library_id(service, hit)
    if not isinstance(library_id, str) or not library_id:
        return None
    item = service.registry.get(library_id)
    if not service.restore(item):
        return None
    _manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, library_id, service.jobs,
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


def resolve_collection_seek_request(
    store,
    service,
    collection_id: str,
    selection_id: str,
    *,
    playback_resolver,
) -> dict:
    """Resolve an authorized seek request for a stored collection window reference."""
    from .media_presentation_contracts import HitKey

    try:
        ref = _find_unique_window_reference(store, collection_id, selection_id)
        if ref is None or not isinstance(ref.hit_key, HitKey):
            return dict(_SEEK_DENIED_RESPONSE)
        hit = ref.hit_key
        if not is_valid_window_timing(
            hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den,
        ):
            return dict(_SEEK_DENIED_RESPONSE)
        resolved = _resolve_verified_seek_hit(service, hit, playback_resolver)
        return resolved if resolved is not None else dict(_SEEK_DENIED_RESPONSE)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return dict(_SEEK_DENIED_RESPONSE)


def _stream_indices_by_source(expected_coverage) -> dict[tuple[str, str], set[int]]:
    streams: dict[tuple[str, str], set[int]] = {}
    for window in expected_coverage:
        for binding in window["occurrence_bindings"]:
            key = (binding["occurrence_id"], binding["source_revision_id"])
            streams.setdefault(key, set()).add(window["stream_index"])
    return streams


def _collect_library_catalog_entries(manifest, identity, inventory) -> list[SimpleNamespace]:
    streams = _stream_indices_by_source(identity.expected_coverage)
    included = set(manifest.included_occurrence_ids)
    entries = []
    for entry in inventory.entries:
        candidates = streams.get((entry.occurrence_id, entry.source_revision_id), set())
        stream = next(iter(candidates)) if len(candidates) == 1 else None
        entries.append(SimpleNamespace(
            occurrence_id=entry.occurrence_id,
            revision_id=entry.source_revision_id,
            source_sha256=entry.sha256,
            selected_stream_index=stream,
            occurrence_identity_state="VERIFIED" if stream is not None else "UNKNOWN",
            display_name=Path(entry.relative_path).name,
            indexed=entry.occurrence_id in included,
        ))
    return entries


def build_catalog_context(service):
    """Project only sealed generations of libraries admitted to this desktop."""
    from .personal_library_publication import completed_generation_with_inventory

    entries = []
    generations = []
    for library in service.registry.libraries():
        if service.allowed is not None and Path(library.root_path) != service.allowed:
            continue
        if not service.restore(library):
            raise ValueError("LIBRARY_OFFLINE")
        try:
            manifest, identity, inventory = completed_generation_with_inventory(
                service.index, library.library_id, service.jobs,
            )
        except FileNotFoundError:
            if os.path.lexists(service.index / library.library_id / "current"):
                raise ValueError("LIBRARY_GENERATION_INVALID")
            continue
        generations.append((library.library_id, manifest.sha256))
        entries.extend(_collect_library_catalog_entries(manifest, identity, inventory))
    digest = hashlib.sha256(
        json.dumps(sorted(generations), separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return SimpleNamespace(manifest=SimpleNamespace(entries=tuple(entries), manifest_digest=digest))
