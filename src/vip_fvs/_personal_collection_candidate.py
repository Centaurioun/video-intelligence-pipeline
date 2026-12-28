"""Low-complexity window-reference validation and verification helpers."""
from __future__ import annotations

import hashlib
import math
from typing import Any

from ._personal_request_scope import WindowLookupKey

_REQUIRED_HIT_FIELDS = frozenset({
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
_TIMING_FIELDS = ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")


def _extract_hit_key_targets(hit_key: object) -> tuple[Any, Any, Any]:
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, HitKey):
        return hit_key.window_fingerprint, hit_key.occurrence_id, hit_key.source_revision_id
    if isinstance(hit_key, dict):
        return hit_key.get("window_fingerprint"), hit_key.get("occurrence_id"), hit_key.get("source_revision_id")
    raise ValueError("INVALID_HIT_KEY")


def _make_verified_reference(candidate: Any) -> Any:
    from .collections import VerifiedWindowReference

    return VerifiedWindowReference(
        hit_key=candidate.hit_key,
        original_query=candidate.original_query,
        original_rank=candidate.original_rank,
        score=candidate.score,
        evidence_class=candidate.evidence_class,
    )


def _verify_via_request_scope(
    request_scope: Any,
    library_id: str,
    targets: tuple[Any, Any, Any],
    candidate: Any,
) -> Any:
    target_fp, target_occ, target_rev = targets
    gen = request_scope.load_generation(library_id, require_online=True)
    found = gen.window_map.get((target_fp, target_occ))
    if found is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    _assert_revision_matches(found[2], target_rev)
    return _make_verified_reference(candidate)


def _find_binding_in_window(window: dict[str, Any], target_occ: Any) -> dict[str, Any] | None:
    return next((b for b in window["occurrence_bindings"] if b["occurrence_id"] == target_occ), None)


def _matching_window_rows(identity: Any, target_fp: Any) -> list[tuple[int, dict[str, Any]]]:
    return [
        (row_idx, window)
        for row_idx, window in enumerate(identity.expected_coverage)
        if window["window_fingerprint"] == target_fp
    ]


def _find_window_binding(
    identity: Any,
    target_fp: Any,
    target_occ: Any,
) -> tuple[int, dict[str, Any], dict[str, Any]]:
    for row_idx, window in _matching_window_rows(identity, target_fp):
        binding = _find_binding_in_window(window, target_occ)
        if binding is not None:
            return row_idx, window, binding
    raise ValueError("WINDOW_REFERENCE_NOT_FOUND")


def _get_library_item(service: Any, library_id: str) -> Any:
    try:
        return service.registry.get(library_id)
    except KeyError as exc:
        raise ValueError("LIBRARY_NOT_FOUND") from exc


def _ensure_library_online(service: Any, library_id: str) -> None:
    item = _get_library_item(service, library_id)
    if not service.restore(item):
        raise ValueError("LIBRARY_OFFLINE")


def _validate_identity_if_real(identity: Any) -> None:
    from .personal_delivery import _is_synthetic_identity
    from .personal_production import validate_identity

    if not _is_synthetic_identity(identity):
        validate_identity(identity)


def _load_service_identity(service: Any, library_id: str) -> Any:
    from .personal_library_publication import completed_generation

    _ensure_library_online(service, library_id)
    _manifest, identity = completed_generation(service.index, library_id, service.jobs)
    _validate_identity_if_real(identity)
    return identity


def _assert_revision_matches(binding: dict[str, Any], target_rev: Any) -> None:
    if target_rev is not None and binding["source_revision_id"] != target_rev:
        raise ValueError("SOURCE_REVISION_DRIFT")


def _require_library_id(service: Any, hit_key: object) -> str:
    from .personal_delivery import _resolve_personal_library_id

    library_id = _resolve_personal_library_id(service, hit_key)
    if not isinstance(library_id, str) or not library_id:
        raise ValueError("INVALID_LIBRARY_ID")
    return library_id


def verify_window_reference_candidate(service: Any, candidate: Any) -> Any:
    """Verify a WindowReferenceCandidate against the library's current sealed generation."""
    library_id = _require_library_id(service, candidate.hit_key)
    targets = _extract_hit_key_targets(candidate.hit_key)
    request_scope = getattr(service, "_request_scope", None)
    if request_scope is not None:
        return _verify_via_request_scope(request_scope, library_id, targets, candidate)
    identity = _load_service_identity(service, library_id)
    _row_idx, _window, binding = _find_window_binding(identity, targets[0], targets[1])
    _assert_revision_matches(binding, targets[2])
    return _make_verified_reference(candidate)


def _require_nonempty_str(hit: dict[str, Any], key: str) -> str:
    val = hit[key]
    if type(val) is not str or not val:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return val


def _validate_hit_identifiers(hit: dict[str, Any]) -> tuple[str, str, str, str]:
    if not _REQUIRED_HIT_FIELDS.issubset(hit):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return (
        _require_nonempty_str(hit, "library_id"),
        _require_nonempty_str(hit, "generation"),
        _require_nonempty_str(hit, "occurrence_id"),
        _require_nonempty_str(hit, "window_fingerprint"),
    )


def _validate_timebase(tb_num: int, tb_den: int) -> None:
    if min(tb_num, tb_den) <= 0 or math.gcd(tb_num, tb_den) != 1:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _require_int_timing_fields(hit: dict[str, Any]) -> None:
    if any(type(hit[key]) is not int for key in _TIMING_FIELDS):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _validate_hit_timing(hit: dict[str, Any]) -> None:
    _require_int_timing_fields(hit)
    _validate_timebase(hit["timebase_num"], hit["timebase_den"])
    if hit["end_pts_exclusive"] <= hit["start_pts"]:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")


def _validate_hit_score(hit: dict[str, Any]) -> float:
    score_raw = hit["score"]
    if type(score_raw) not in (int, float) or not math.isfinite(score_raw):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return float(score_raw)


def _require_raw_query(hit: dict[str, Any]) -> str:
    raw_query = hit.get("query")
    if type(raw_query) is not str or "\x00" in raw_query:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return raw_query


def _validate_hit_query(hit: dict[str, Any]) -> str:
    from .collections import MAX_WINDOW_QUERY_CHARS

    original_query = _require_raw_query(hit).strip()
    if not original_query or len(original_query) > MAX_WINDOW_QUERY_CHARS:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return original_query


def _validate_hit_rank(hit: dict[str, Any]) -> int:
    rank_raw = hit.get("rank")
    if type(rank_raw) is not int or not 1 <= rank_raw <= (1 << 63) - 1:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return rank_raw


def _validate_hit_evidence(hit: dict[str, Any]) -> str:
    from .collections import _EVIDENCE_CLASSES

    evidence_class = hit.get("evidence_class")
    if type(evidence_class) is not str or evidence_class not in _EVIDENCE_CLASSES:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return evidence_class


def _entries_by_key(snapshot: Any) -> dict[tuple[str, str], Any]:
    return {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}


def _find_window_row_in_snapshot(
    identity: Any,
    snapshot: Any,
    window_fingerprint: str,
    occurrence_id: str,
) -> tuple[int, dict[str, Any], dict[str, Any], Any]:
    entries = _entries_by_key(snapshot)
    row_idx, window, binding = _find_window_binding(identity, window_fingerprint, occurrence_id)
    entry = entries.get((binding["occurrence_id"], binding["source_revision_id"]))
    return row_idx, window, binding, entry


def _load_restored_generation(service: Any, library_id: str) -> tuple[Any, Any, Any]:
    from .personal_library_publication import completed_generation_with_inventory

    _ensure_library_online(service, library_id)
    manifest, identity, snapshot = completed_generation_with_inventory(
        service.index, library_id, service.jobs,
    )
    _validate_identity_if_real(identity)
    return manifest, identity, snapshot


def _resolve_candidate_window_fallback(
    service: Any,
    key: WindowLookupKey,
) -> tuple[Any, Any, int, dict[str, Any], dict[str, Any], Any]:
    manifest, identity, snapshot = _load_restored_generation(service, key.library_id)
    if manifest.sha256 != key.generation_id:
        raise ValueError("STALE_GENERATION")
    row_idx, window, binding, entry = _find_window_row_in_snapshot(
        identity, snapshot, key.window_fingerprint, key.occurrence_id,
    )
    return manifest, identity, row_idx, window, binding, entry


def _resolve_candidate_window(
    service: Any,
    key: WindowLookupKey,
) -> tuple[Any, Any, int, dict[str, Any], dict[str, Any], Any]:
    request_scope = getattr(service, "_request_scope", None)
    if request_scope is not None:
        gen, row_idx, window, binding, entry = request_scope.lookup_window(key)
        return gen.manifest, gen.identity, row_idx, window, binding, entry
    return _resolve_candidate_window_fallback(service, key)


def _assert_window_timing_matches(hit: dict[str, Any], window: dict[str, Any]) -> None:
    if any(int(hit[k]) != int(window[k]) for k in _TIMING_FIELDS):
        raise ValueError("WINDOW_TIMING_MISMATCH")


def _build_hit_key(
    library_id: str,
    original_query: str,
    resolved: tuple[Any, Any, int, dict[str, Any], dict[str, Any], Any],
) -> Any:
    from .media_presentation_contracts import HitKey

    manifest, identity, row_idx, window, binding, entry = resolved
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


def _resolve_verified_hit_row(
    service: Any,
    hit: dict[str, Any],
    key: WindowLookupKey,
) -> tuple[Any, Any, int, dict[str, Any], dict[str, Any], Any]:
    resolved = _resolve_candidate_window(service, key)
    _assert_window_timing_matches(hit, resolved[3])
    if resolved[5] is None:
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
    return resolved


def _build_candidate_from_dict(service: Any, hit: dict[str, Any]) -> Any:
    from .collections import WindowReferenceCandidate

    library_id, generation, occurrence_id, window_fingerprint = _validate_hit_identifiers(hit)
    _validate_hit_timing(hit)
    score = _validate_hit_score(hit)
    key = WindowLookupKey(library_id, generation, occurrence_id, window_fingerprint)
    resolved = _resolve_verified_hit_row(service, hit, key)
    original_query = _validate_hit_query(hit)
    return WindowReferenceCandidate(
        hit_key=_build_hit_key(library_id, original_query, resolved),
        original_query=original_query,
        original_rank=_validate_hit_rank(hit),
        score=score,
        evidence_class=_validate_hit_evidence(hit),
    )


def build_window_reference_candidate(service: Any, hit: object) -> Any:
    """Validate a personal hit payload and build a WindowReferenceCandidate."""
    from .collections import WindowReferenceCandidate

    if isinstance(hit, WindowReferenceCandidate):
        return hit
    is_dict = isinstance(hit, dict)
    if not is_dict:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
    return _build_candidate_from_dict(service, hit)
