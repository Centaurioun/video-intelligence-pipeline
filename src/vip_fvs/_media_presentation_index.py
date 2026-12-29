"""Indexed frame/catalog projection and batch-publish helpers for media presentation."""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from gate0.canonical_json import canonical_bytes

from .media_presentation_contracts import MediaSample, MediaScope, MediaState

_REQUIRED_SAMPLE_ENTRY_FIELDS = (
    "artifact_sha256",
    "byte_length",
    "width",
    "height",
    "mime",
    "render",
    "relative_path",
    "evidence_domain",
    "expires_at",
)


def build_frame_indexes(
    authority: Any,
) -> tuple[
    dict[str, tuple[dict[str, Any], dict[str, Any]]],
    dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]],
]:
    by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    by_window: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] = {}
    for row in authority.workload.manifest["windows"]:
        window_fp = row["window_fingerprint"]
        for frame in row["frames"]:
            by_id.setdefault(frame["frame_id"], (row, frame))
            by_window.setdefault((window_fp, frame["frame_id"]), (row, frame))
    return by_id, by_window


def compute_parent_commitment(
    authority: Any,
    row: dict[str, Any],
    frame: dict[str, Any],
    source_dict: dict[str, Any],
) -> str:
    return hashlib.sha256(
        canonical_bytes(
            {
                "source": source_dict,
                "window": row["window_fingerprint"],
                "frame": frame,
                "workload": authority.workload.sha256,
                "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
            }
        )
    ).hexdigest()


def _all_strings(values: tuple[object, ...]) -> bool:
    return all(type(part) is str for part in values)


def _extract_lookup_key(
    entry: object,
    source_dict: dict[str, Any],
) -> tuple[str, str, str, str] | None:
    if type(entry) is not dict or entry.get("source") != source_dict:
        return None
    lookup_key = (
        entry.get("window"),
        entry.get("sample_id"),
        entry.get("parent_commitment_sha256"),
        entry.get("profile"),
    )
    return lookup_key if _all_strings(lookup_key) else None


def index_catalog_entries(
    entries: dict[str, Any],
    source_dict: dict[str, Any],
) -> dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]]:
    index: dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]] = {}
    for key, entry in entries.items():
        lookup_key = _extract_lookup_key(entry, source_dict)
        if lookup_key is not None:
            index.setdefault(lookup_key, []).append((key, entry))
    return index


def _is_hex_sha256(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return all(ch in "0123456789abcdef" for ch in value)


def _entry_dimensions_valid(
    authority: Any,
    entry: dict[str, Any],
    profile: str,
) -> bool:
    from .media_derivatives import _profile_allows_dimensions

    width, height = entry["width"], entry["height"]
    if not _profile_allows_dimensions(profile, width, height):
        return False
    return width * height <= authority.max_decoded_pixels


def _byte_length_valid(authority: Any, value: object) -> bool:
    if type(value) is not int:
        return False
    return 0 < value <= authority.max_encoded_bytes


def is_ready_catalog_entry(
    authority: Any,
    derivative_id: str,
    entry: dict[str, Any],
    identity_base: dict[str, Any],
) -> bool:
    if not all(key in entry for key in _REQUIRED_SAMPLE_ENTRY_FIELDS):
        return False
    render = {key: entry[key] for key in ("mime", "width", "height", "artifact_sha256")}
    expected_id = hashlib.sha256(
        canonical_bytes({**identity_base, "render": render})
    ).hexdigest()
    checks = (
        _is_hex_sha256(entry["artifact_sha256"]),
        derivative_id == expected_id,
        entry["render"] == render,
        entry["relative_path"] == f"{expected_id}.jpg",
        entry["evidence_domain"] == authority.evidence_domain,
        entry["expires_at"] == authority.expires_at,
        _byte_length_valid(authority, entry["byte_length"]),
        entry["mime"] == "image/jpeg",
        _entry_dimensions_valid(authority, entry, identity_base["profile"]),
    )
    return all(checks)


def _build_ready_sample(
    frame: dict[str, Any],
    win: dict[str, Any],
    parent: str,
    ready_pair: tuple[str, str, dict[str, Any]],
) -> dict[str, object]:
    profile, derivative_id, entry = ready_pair
    return MediaSample(
        sample_id=frame["frame_id"],
        pts=frame["pts"],
        timebase_num=win["timebase_num"],
        timebase_den=win["timebase_den"],
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
        media_state=MediaState.READY,
        derivative_id=derivative_id,
        profile=profile,
        artifact_sha256=entry["artifact_sha256"],
        mime=entry["mime"],
        byte_length=entry["byte_length"],
        width=entry["width"],
        height=entry["height"],
        parent_commitment_sha256=parent,
    ).to_dict()


def _build_missing_sample(
    frame: dict[str, Any],
    win: dict[str, Any],
    parent: str,
    profile: str,
) -> dict[str, object]:
    return MediaSample(
        sample_id=frame["frame_id"],
        pts=frame["pts"],
        timebase_num=win["timebase_num"],
        timebase_den=win["timebase_den"],
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
        media_state=MediaState.MISSING,
        derivative_id=None,
        profile=profile,
        artifact_sha256=None,
        mime=None,
        byte_length=None,
        width=None,
        height=None,
        parent_commitment_sha256=parent,
    ).to_dict()


def _sample_from_match(
    authority: Any,
    window: dict[str, Any],
    frame_info: tuple[dict[str, Any], str, str],
    match_pair: tuple[str, dict[str, Any]],
) -> dict[str, object]:
    frame, parent, profile = frame_info
    derivative_id, entry = match_pair
    identity_base = {
        "source": authority.source_key.to_dict(),
        "window": window["window_fingerprint"],
        "sample_id": frame["frame_id"],
        "parent_commitment_sha256": parent,
        "profile": profile,
    }
    if is_ready_catalog_entry(authority, derivative_id, entry, identity_base):
        return _build_ready_sample(frame, window["window"], parent, (profile, derivative_id, entry))
    return _build_missing_sample(frame, window["window"], parent, profile)


def _project_profile_sample(
    authority: Any,
    window: dict[str, Any],
    frame_info: tuple[dict[str, Any], str, str],
    matches: Sequence[tuple[str, dict[str, Any]]],
) -> dict[str, object]:
    from .media_presentation import MediaPresentationDenied

    if len(matches) > 1:
        raise MediaPresentationDenied("MEDIA_CATALOG_RENDITION_AMBIGUOUS")
    if not matches:
        frame, parent, profile = frame_info
        return _build_missing_sample(frame, window["window"], parent, profile)
    return _sample_from_match(authority, window, frame_info, matches[0])


def _append_window_samples(
    authority: Any,
    window: dict[str, Any],
    indexes: tuple[dict[str, Any], dict[Any, Any], dict[str, Any]],
    samples: list[dict[str, object]],
) -> None:
    by_id, catalog_index, source_dict = indexes
    window_fp = window["window_fingerprint"]
    for frame in window["frames"]:
        parent_row, parent_frame = by_id[frame["frame_id"]]
        parent = compute_parent_commitment(authority, parent_row, parent_frame, source_dict)
        for profile in authority.profiles:
            matches = catalog_index.get((window_fp, frame["frame_id"], parent, profile), ())
            sample = _project_profile_sample(authority, window, (frame, parent, profile), matches)
            samples.append(sample)


def build_manifest_samples(
    authority: Any,
    scope: MediaScope,
    catalog_entries: dict[str, Any],
    by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]],
) -> list[dict[str, object]]:
    from .media_presentation import _scope_matches_window

    source_dict = authority.source_key.to_dict()
    catalog_index = index_catalog_entries(catalog_entries, source_dict)
    indexes = (by_id, catalog_index, source_dict)
    samples: list[dict[str, object]] = []
    for window in authority.workload.manifest["windows"]:
        if _scope_matches_window(scope, authority.source_key, window):
            _append_window_samples(authority, window, indexes, samples)
    samples.sort(
        key=lambda row: (row["pts"], row["sample_id"], 0 if row["profile"] == "CARD" else 1)
    )
    return samples


def _load_verified_parent(
    authority: Any,
    frame_id: str,
    cache: dict[str, bytes],
    read_parent_fn: Callable[..., bytes],
) -> bytes:
    cached = cache.get(frame_id)
    if cached is not None:
        return cached
    source_scope = MediaScope("SOURCE", source=authority.source_key)
    parent_raw = read_parent_fn(
        authority.workload, Path(authority.prepared_root), frame_id, source_scope
    )
    cache[frame_id] = parent_raw
    return parent_raw


def _require_presentation(condition: bool, code: str) -> None:
    if not condition:
        from .media_presentation import MediaPresentationDenied

        raise MediaPresentationDenied(code)


def _build_publish_item(
    authority: Any,
    item: tuple[str, str, bytes],
    state: tuple[dict[str, Any], dict[str, Any], dict[str, bytes]],
    read_parent_fn: Callable[..., bytes],
) -> Any:
    from .media_derivatives import DerivativePublishItem

    by_id, source_dict, cache = state
    frame_id, profile, raw = item
    parent_raw = _load_verified_parent(authority, frame_id, cache, read_parent_fn)
    _require_presentation(raw == parent_raw, "MEDIA_PARENT_BYTES_MISMATCH")
    located = by_id.get(frame_id)
    _require_presentation(located is not None, "MEDIA_SAMPLE_UNKNOWN")
    row, frame = located
    parent = compute_parent_commitment(authority, row, frame, source_dict)
    return DerivativePublishItem(frame_id, profile, raw, parent)


def prepare_publish_batch(
    authority: Any,
    items: Sequence[tuple[str, str, bytes]],
    read_parent_fn: Callable[..., bytes],
) -> list[Any]:
    by_id, _by_window = build_frame_indexes(authority)
    state = (by_id, authority.source_key.to_dict(), {})
    return [_build_publish_item(authority, item, state, read_parent_fn) for item in items]


def deliver_matched_sample(
    authority: Any,
    scope: MediaScope,
    match: dict[str, object],
    projection: tuple[str, dict[str, Any]],
) -> dict[str, object]:
    from .media_derivatives import ReadDerivativeContext, read_derivative

    commitment, capture = projection
    derivative_id = match["derivative_id"]
    entries = capture.get("entries")
    catalog_entry = entries.get(derivative_id) if type(entries) is dict else None
    context = ReadDerivativeContext(
        catalog_entry=catalog_entry,
        frame_index=capture.get("frame_index"),
    )
    raw = read_derivative(authority, derivative_id, scope, context)
    return {
        "scope": scope.to_dict(),
        "sample": match,
        "manifest_commitment_sha256": commitment,
        "image_bytes": raw,
        "artifact_sha256": hashlib.sha256(raw).hexdigest(),
    }
