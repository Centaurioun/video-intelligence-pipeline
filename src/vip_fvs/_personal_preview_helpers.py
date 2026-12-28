"""Low-complexity preview manifest and frame-evidence helpers."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from .personal_preview_adapter import PREVIEW_MAX_BYTES, PREVIEW_MAX_DECODED_PIXELS


def _commitment_sha256(payload: object) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _require_entry(entries_by_key: dict[tuple[str, str], Any], binding: dict[str, Any]) -> Any:
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        raise ValueError("PREVIEW_SOURCE_UNAVAILABLE")
    return entry


def _match_binding_in_window(
    window: dict[str, Any],
    entries_by_key: dict[tuple[str, str], Any],
    occurrence_id: str,
) -> tuple[dict[str, Any], Any] | None:
    binding = next((b for b in window["occurrence_bindings"] if b["occurrence_id"] == occurrence_id), None)
    if binding is None:
        return None
    return binding, _require_entry(entries_by_key, binding)


def _entries_by_key(snapshot: Any) -> dict[tuple[str, str], Any]:
    return {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}


def find_window_binding(
    identity: Any,
    snapshot: Any,
    occurrence_id: str,
    window_fingerprint: str,
) -> tuple[dict[str, Any], dict[str, Any], Any]:
    """Locate one verified (window, binding, entry) tuple in a generation."""
    entries = _entries_by_key(snapshot)
    for window in identity.expected_coverage:
        if window["window_fingerprint"] == window_fingerprint:
            matched = _match_binding_in_window(window, entries, occurrence_id)
            if matched is not None:
                return window, matched[0], matched[1]
    raise ValueError("PREVIEW_WINDOW_NOT_FOUND")


def _record_dimensions_valid(record: Any) -> bool:
    if record.width <= 0 or record.height <= 0:
        return False
    return record.width * record.height <= PREVIEW_MAX_DECODED_PIXELS


def _record_timing_valid(record: Any, window: dict[str, Any]) -> bool:
    win_tb = (int(window["timebase_num"]), int(window["timebase_den"]))
    if (int(record.timebase_num), int(record.timebase_den)) != win_tb:
        return False
    return int(window["start_pts"]) <= int(record.pts) < int(window["end_pts_exclusive"])


def is_verified_preview_record(record: Any, window: dict[str, Any]) -> bool:
    """Check dimensions, sample_id, timebase, and PTS bounds for one preview record."""
    if not record.sample_id:
        return False
    if not _record_dimensions_valid(record):
        return False
    return _record_timing_valid(record, window)


def collect_verified_profiles(records: list[Any], window: dict[str, Any]) -> dict[str, Any]:
    """Index verified preview records by profile name."""
    by_profile: dict[str, Any] = {}
    for rec in records:
        if is_verified_preview_record(rec, window):
            by_profile[rec.profile] = rec
    return by_profile


def _ready_sample(profile: str, rec: Any, parent_commitment: str) -> dict[str, Any]:
    return {
        "sample_id": rec.sample_id,
        "pts": int(rec.pts),
        "timebase_num": int(rec.timebase_num),
        "timebase_den": int(rec.timebase_den),
        "timing_basis": "SOURCE_NATIVE_PTS",
        "requested_position": None,
        "media_state": "READY",
        "derivative_id": rec.derivative_id,
        "profile": profile,
        "artifact_sha256": rec.render_sha256,
        "mime": "image/jpeg",
        "byte_length": int(rec.size_bytes),
        "width": int(rec.width),
        "height": int(rec.height),
        "parent_commitment_sha256": parent_commitment,
    }


def _unavailable_sample(
    profile: str,
    window: dict[str, Any],
    default_sample_id: str,
    parent_commitment: str,
) -> dict[str, Any]:
    return {
        "sample_id": default_sample_id,
        "pts": int(window["start_pts"]),
        "timebase_num": int(window["timebase_num"]),
        "timebase_den": int(window["timebase_den"]),
        "timing_basis": "SOURCE_NATIVE_PTS",
        "requested_position": None,
        "media_state": "UNAVAILABLE",
        "derivative_id": None,
        "profile": profile,
        "artifact_sha256": None,
        "mime": None,
        "byte_length": None,
        "width": None,
        "height": None,
        "parent_commitment_sha256": parent_commitment,
    }


def build_manifest_samples(
    by_profile: dict[str, Any],
    window: dict[str, Any],
    window_fingerprint: str,
    parent_commitment: str,
) -> list[dict[str, Any]]:
    """Build CARD and SELECTED sample descriptors for a preview manifest."""
    default_sample_id = f"w-{window_fingerprint[:16]}-p{int(window['start_pts'])}"
    samples: list[dict[str, Any]] = []
    for profile in ("CARD", "SELECTED"):
        rec = by_profile.get(profile)
        if rec is not None:
            samples.append(_ready_sample(profile, rec, parent_commitment))
        else:
            samples.append(_unavailable_sample(profile, window, default_sample_id, parent_commitment))
    return samples


def build_manifest_response(
    scope: Any,
    all_samples: list[dict[str, Any]],
    limit: int,
    offset: int,
) -> dict[str, Any]:
    """Assemble a paginated preview manifest response with commitment digest."""
    scope_dict = scope.to_dict()
    manifest_commitment = _commitment_sha256({"scope": scope_dict, "samples": all_samples})
    page = all_samples[offset : offset + limit]
    next_offset = offset + len(page) if offset + len(page) < len(all_samples) else None
    return {
        "status": "OK",
        "scope": scope_dict,
        "samples": page,
        "manifest_commitment_sha256": manifest_commitment,
        "physical_sample_count": 1,
        "rendition_count": len(all_samples),
        "limit": limit,
        "offset": offset,
        "next_offset": next_offset,
    }


def validate_preview_bytes(raw: object, expected_sha256: str) -> bytes:
    """Validate bounded non-empty preview image bytes and SHA-256 digest."""
    if type(raw) is not bytes:
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    if not 0 < len(raw) <= PREVIEW_MAX_BYTES:
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("MEDIA_RENDITION_UNAVAILABLE")
    return raw


def _is_ready_jpeg(sample: dict[str, Any], profile: str) -> bool:
    if sample.get("profile") != profile:
        return False
    if sample.get("media_state") != "READY":
        return False
    return sample.get("mime") == "image/jpeg"


def select_ready_jpeg_sample(manifest_res: dict[str, Any], profile: str) -> dict[str, Any] | None:
    """Select the READY JPEG rendition for profile from a preview manifest."""
    for sample in manifest_res["samples"]:
        if _is_ready_jpeg(sample, profile):
            return sample
    return None


def _item_within_allowed_root(view: Any, item: Any) -> bool:
    if view.allowed is None:
        return True
    return Path(item.root_path) == view.allowed


def _restore_via_scope(view: Any, request_scope: Any, library_id: str) -> bool:
    try:
        item, restored = request_scope.ensure_restored(library_id)
    except ValueError:
        return False
    return _item_within_allowed_root(view, item) and restored


def restore_authorized_item(view: Any, library_id: str) -> bool:
    """Verify allowed-root binding and restore library via RequestGenerationScope if present."""
    request_scope = getattr(view, "_request_scope", None)
    if request_scope is not None:
        return _restore_via_scope(view, request_scope, library_id)
    try:
        item = view.registry.get(library_id)
    except KeyError:
        return False
    return _item_within_allowed_root(view, item) and bool(view.restore(item))


def _missing_generation_error(view: Any, library_id: str) -> dict[str, object]:
    pointer = view.index / library_id / "current"
    code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
    return {"status": "ERROR", "error_code": code}


def _load_generation_tuple(view: Any, library_id: str) -> tuple[object, object, object]:
    request_scope = getattr(view, "_request_scope", None)
    if request_scope is not None:
        gen = request_scope.load_generation(library_id, require_online=True)
        return gen.manifest, gen.identity, gen.snapshot
    from .personal_delivery import _is_synthetic_identity
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    manifest, identity, snapshot = completed_generation_with_inventory(
        view.index, library_id, view.jobs,
    )
    if not _is_synthetic_identity(identity):
        validate_identity(identity)
    return manifest, identity, snapshot


def load_frame_generation(
    view: Any,
    library_id: str,
) -> tuple[object, object, object] | dict[str, object]:
    """Load verified generation tuple or return a fail-closed error envelope."""
    try:
        return _load_generation_tuple(view, library_id)
    except FileNotFoundError:
        return _missing_generation_error(view, library_id)
    except (ValueError, OSError, TypeError, KeyError):
        return {"status": "ERROR", "error_code": "LIBRARY_GENERATION_INVALID"}


def _entry_matches_sha(entry: Any, expected_sha256: str | None) -> bool:
    if entry is None:
        return False
    return expected_sha256 is None or entry.sha256 == expected_sha256


def _lookup_scoped_window(
    request_scope: Any,
    library_id: str,
    selector: Any,
) -> tuple[dict[str, Any], dict[str, Any], Any] | None:
    gen = request_scope.load_generation(library_id, require_online=True)
    found = gen.window_map.get((selector.window_fingerprint, selector.source_ref))
    if found is None:
        return None
    _row_idx, window, binding, entry = found
    if not _entry_matches_sha(entry, selector.source_sha256):
        return None
    return window, binding, entry


def _can_use_scoped_lookup(request_scope: Any, selector: Any) -> bool:
    if request_scope is None:
        return False
    return selector.window_fingerprint is not None and selector.source_ref is not None


def resolve_frame_candidates(
    view: Any,
    loaded: tuple[Any, Any],
    library_id: str,
    selector: Any,
) -> list[Any]:
    """Resolve matching window candidates in O(1) when scoped, else scan snapshot."""
    from .personal_frame_evidence import (
        _MatchedWindowCandidate,
        _collect_matching_windows,
        _window_time_bounds_ms,
    )

    request_scope = getattr(view, "_request_scope", None)
    if _can_use_scoped_lookup(request_scope, selector):
        matched = _lookup_scoped_window(request_scope, library_id, selector)
        if matched is None:
            return []
        window, binding, entry = matched
        start_ms, end_ms = _window_time_bounds_ms(window)
        return [_MatchedWindowCandidate(start_ms, end_ms, window, binding, entry)]
    identity, snapshot = loaded
    return _collect_matching_windows(identity, snapshot, selector)


def _fetch_legacy_preview_image(
    preview_service: Any,
    scope_obj: Any,
    profile: str,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    from .personal_frame_evidence import _select_ready_sample

    sample = _select_ready_sample(preview_service, scope_obj, profile)
    if sample is None or sample.get("mime") != "image/jpeg":
        return None
    try:
        return sample, preview_service.personal_image(scope_obj, sample["derivative_id"])
    except ValueError:
        return None


def fetch_preview_sample_and_image(
    preview_service: Any,
    scope_obj: Any,
    profile: str,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """Resolve preview sample metadata and JPEG payload in a single pass when supported."""
    single_pass = getattr(preview_service, "personal_frame_image", None)
    if not callable(single_pass):
        return _fetch_legacy_preview_image(preview_service, scope_obj, profile)
    try:
        return single_pass(scope_obj, profile=profile)
    except ValueError:
        return None
