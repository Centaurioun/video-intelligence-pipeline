"""Manifest projection, rendition readiness, and direct lookup helpers."""
from __future__ import annotations

import hashlib
import threading
from typing import Any, NoReturn

from gate0.canonical_json import canonical_bytes

from ._media_catalog_sqlite import (
    close_catalog_pool_for_authority,
    load_all_catalog_entries,
    lookup_catalog_entry,
)
from .media_presentation_contracts import MediaSample, MediaScope, MediaState

_AUTHORITY_FRAME_INDEX: dict[int, dict[str, tuple[dict[str, Any], dict[str, Any], str]]] = {}
_AUTHORITY_COMMITMENTS: dict[int, dict[tuple[bytes, str], str]] = {}
_AUTHORITY_CACHE_LOCK = threading.Lock()
_MAX_COMMITMENTS_PER_AUTHORITY = 16
_HEX_CHARS = frozenset("0123456789abcdef")
_READY_REQUIRED_FIELDS = frozenset({
    "artifact_sha256",
    "byte_length",
    "width",
    "height",
    "mime",
    "render",
    "relative_path",
    "evidence_domain",
    "expires_at",
})


def _deny(code: str) -> NoReturn:
    from .media_presentation import MediaPresentationDenied

    raise MediaPresentationDenied(code)


def _require(condition: bool, code: str) -> None:
    if not condition:
        _deny(code)


def clear_authority_caches(authority_id: int) -> None:
    with _AUTHORITY_CACHE_LOCK:
        _AUTHORITY_FRAME_INDEX.pop(authority_id, None)
        _AUTHORITY_COMMITMENTS.pop(authority_id, None)
    close_catalog_pool_for_authority(authority_id)


def _parent_commitment_digest(
    source_dict: dict[str, object],
    window_fp: str,
    frame: dict[str, Any],
    workload_hashes: tuple[str, str],
) -> str:
    workload_sha, pts_sha = workload_hashes
    return hashlib.sha256(canonical_bytes({
        "source": source_dict,
        "window": window_fp,
        "frame": frame,
        "workload": workload_sha,
        "pts_timebase": pts_sha,
    })).hexdigest()


def _index_window_frames(
    row: dict[str, Any],
    source_dict: dict[str, object],
    workload_hashes: tuple[str, str],
    index: dict[str, tuple[dict[str, Any], dict[str, Any], str]],
) -> None:
    window_fp = row["window_fingerprint"]
    for frame in row["frames"]:
        frame_id = frame["frame_id"]
        if frame_id in index:
            continue
        parent = _parent_commitment_digest(source_dict, window_fp, frame, workload_hashes)
        index[frame_id] = (row, frame, parent)


def _frame_index_for_authority(
    authority: object,
) -> dict[str, tuple[dict[str, Any], dict[str, Any], str]]:
    authority_id = id(authority)
    with _AUTHORITY_CACHE_LOCK:
        cached = _AUTHORITY_FRAME_INDEX.get(authority_id)
        if cached is not None:
            return cached
    source_dict = authority.source_key.to_dict()
    workload_hashes = (authority.workload.sha256, authority.workload.pts_timebase_evidence_sha256)
    index: dict[str, tuple[dict[str, Any], dict[str, Any], str]] = {}
    for row in authority.workload.manifest["windows"]:
        _index_window_frames(row, source_dict, workload_hashes, index)
    with _AUTHORITY_CACHE_LOCK:
        _AUTHORITY_FRAME_INDEX[authority_id] = index
    return index


def _is_hex_digest(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return set(value).issubset(_HEX_CHARS)


def _positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _rendition_dimensions_valid(authority: object, profile: str, entry: dict[str, Any]) -> bool:
    from .media_derivatives import _profile_allows_dimensions

    width, height = entry["width"], entry["height"]
    if not (_positive_int(width) and _positive_int(height)):
        return False
    if width * height > authority.max_decoded_pixels:
        return False
    return _profile_allows_dimensions(profile, width, height)


def _expected_derivative_id(
    authority: object,
    expected_key: tuple[str, str, str, str],
    render: dict[str, Any],
) -> str:
    window_fp, frame_id, parent, profile = expected_key
    return hashlib.sha256(canonical_bytes({
        "source": authority.source_key.to_dict(),
        "window": window_fp,
        "sample_id": frame_id,
        "parent_commitment_sha256": parent,
        "profile": profile,
        "render": render,
    })).hexdigest()


def _valid_byte_length(authority: object, value: object) -> bool:
    return type(value) is int and 0 < value <= authority.max_encoded_bytes


def _rendition_metadata_valid(
    authority: object,
    expected_id: str,
    entry: dict[str, Any],
) -> bool:
    return all((
        _is_hex_digest(entry["artifact_sha256"]),
        entry["mime"] == "image/jpeg",
        entry["evidence_domain"] == authority.evidence_domain,
        entry["expires_at"] == authority.expires_at,
        _valid_byte_length(authority, entry["byte_length"]),
        entry["relative_path"] == f"{expected_id}.jpg",
    ))


def _entry_render_dict(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "mime": entry["mime"],
        "width": entry["width"],
        "height": entry["height"],
        "artifact_sha256": entry["artifact_sha256"],
    }


def _rendition_identity_matches(
    authority: object,
    expected_key: tuple[str, str, str, str],
    derivative_id: str,
    entry: dict[str, Any],
) -> bool:
    render = _entry_render_dict(entry)
    expected_id = _expected_derivative_id(authority, expected_key, render)
    return all((
        derivative_id == expected_id,
        entry["render"] == render,
        _rendition_metadata_valid(authority, expected_id, entry),
        _rendition_dimensions_valid(authority, expected_key[3], entry),
    ))


def _rendition_entry_ready(
    authority: object,
    expected_key: tuple[str, str, str, str],
    derivative_id: str | None,
    entry: dict[str, Any] | None,
) -> bool:
    if entry is None or derivative_id is None:
        return False
    if not _READY_REQUIRED_FIELDS.issubset(entry):
        return False
    return _rendition_identity_matches(authority, expected_key, derivative_id, entry)


def _index_catalog_entries(
    source_dict: dict[str, object],
    entries: dict[str, dict[str, object]],
) -> dict[tuple[object, object, object, object], tuple[str, dict[str, object]]]:
    indexed: dict[tuple[object, object, object, object], tuple[str, dict[str, object]]] = {}
    for derivative_id, entry in entries.items():
        if type(entry) is not dict or entry.get("source") != source_dict:
            continue
        key = (
            entry.get("window"),
            entry.get("sample_id"),
            entry.get("parent_commitment_sha256"),
            entry.get("profile"),
        )
        _require(key not in indexed, "MEDIA_CATALOG_RENDITION_AMBIGUOUS")
        indexed[key] = (derivative_id, entry)
    return indexed


def _build_media_sample(
    frame: dict[str, Any],
    win: dict[str, Any],
    profile_and_parent: tuple[str, str],
    rendition: tuple[str | None, dict[str, Any] | None, bool],
) -> dict[str, object]:
    profile, parent = profile_and_parent
    derivative_id, entry, ready = rendition
    fields = entry if ready and entry is not None else {}
    return MediaSample(
        sample_id=frame["frame_id"],
        pts=frame["pts"],
        timebase_num=win["timebase_num"],
        timebase_den=win["timebase_den"],
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
        media_state=MediaState.READY if ready else MediaState.MISSING,
        derivative_id=derivative_id if ready else None,
        profile=profile,
        artifact_sha256=fields.get("artifact_sha256"),
        mime=fields.get("mime"),
        byte_length=fields.get("byte_length"),
        width=fields.get("width"),
        height=fields.get("height"),
        parent_commitment_sha256=parent,
    ).to_dict()


def _store_commitment(authority_id: int, cache_key: tuple[bytes, str], commitment: str) -> None:
    with _AUTHORITY_CACHE_LOCK:
        bucket = _AUTHORITY_COMMITMENTS.setdefault(authority_id, {})
        if len(bucket) >= _MAX_COMMITMENTS_PER_AUTHORITY and cache_key not in bucket:
            bucket.pop(next(iter(bucket)))
        bucket[cache_key] = commitment


def _lookup_cached_commitment(authority_id: int, cache_key: tuple[bytes, str]) -> str | None:
    with _AUTHORITY_CACHE_LOCK:
        bucket = _AUTHORITY_COMMITMENTS.get(authority_id)
        if bucket is None:
            return None
        return bucket.get(cache_key)


def _append_frame_samples(
    authority: object,
    window: dict[str, Any],
    frame_and_parent: tuple[dict[str, Any], str],
    by_key_and_samples: tuple[
        dict[tuple[object, object, object, object], tuple[str, dict[str, object]]],
        list[dict[str, object]],
    ],
) -> None:
    frame, parent = frame_and_parent
    by_key, samples = by_key_and_samples
    win = window["window"]
    window_fp = window["window_fingerprint"]
    for profile in authority.profiles:
        expected_key = (window_fp, frame["frame_id"], parent, profile)
        derivative_id, entry = by_key.get(expected_key, (None, None))
        ready = _rendition_entry_ready(authority, expected_key, derivative_id, entry)
        samples.append(_build_media_sample(
            frame, win, (profile, parent), (derivative_id, entry, ready),
        ))


def _validate_readable_scope(authority: object, scope: MediaScope) -> None:
    from .media_presentation import _scope_matches_any

    _require(type(scope) is MediaScope, "MEDIA_SCOPE_MISMATCH")
    _require(scope.kind != "RETAINED_WINDOW", "MEDIA_SCOPE_MISMATCH")
    _require(_scope_matches_any(scope, authority), "MEDIA_SCOPE_MISMATCH")


def _sample_sort_key(row: dict[str, object]) -> tuple[object, object, int]:
    rank = 0 if row["profile"] == "CARD" else 1
    return (row["pts"], row["sample_id"], rank)


def _append_window_samples(
    authority: object,
    window: dict[str, Any],
    frame_index: dict[str, tuple[dict[str, Any], dict[str, Any], str]],
    by_key_and_samples: tuple[
        dict[tuple[object, object, object, object], tuple[str, dict[str, object]]],
        list[dict[str, object]],
    ],
) -> None:
    for frame in window["frames"]:
        parent = frame_index[frame["frame_id"]][2]
        _append_frame_samples(authority, window, (frame, parent), by_key_and_samples)


def project_manifest(
    authority: object,
    scope: MediaScope,
) -> tuple[list[dict[str, object]], str]:
    from .media_presentation import _scope_matches_window

    _validate_readable_scope(authority, scope)
    entries, head_seal = load_all_catalog_entries(authority)
    by_key = _index_catalog_entries(authority.source_key.to_dict(), entries)
    frame_index = _frame_index_for_authority(authority)
    samples: list[dict[str, object]] = []
    for window in authority.workload.manifest["windows"]:
        if not _scope_matches_window(scope, authority.source_key, window):
            continue
        _append_window_samples(authority, window, frame_index, (by_key, samples))
    samples.sort(key=_sample_sort_key)
    scope_dict = scope.to_dict()
    commitment = hashlib.sha256(canonical_bytes({"scope": scope_dict, "samples": samples})).hexdigest()
    _store_commitment(id(authority), (canonical_bytes(scope_dict), head_seal), commitment)
    return samples, commitment


def _resolve_direct_rendition(
    authority: object,
    scope: MediaScope,
    derivative_id: str,
    entry: dict[str, Any] | None,
) -> tuple[dict[str, Any], dict[str, Any], str, str]:
    from .media_presentation import _scope_matches_window

    _require(entry is not None, "MEDIA_RENDITION_UNAVAILABLE")
    indexed = _frame_index_for_authority(authority).get(entry.get("sample_id"))
    _require(indexed is not None, "MEDIA_RENDITION_UNAVAILABLE")
    window_row, frame, parent = indexed
    _require(_scope_matches_window(scope, authority.source_key, window_row), "MEDIA_RENDITION_UNAVAILABLE")
    profile = entry.get("profile")
    _require(profile in authority.profiles, "MEDIA_RENDITION_UNAVAILABLE")
    expected_key = (window_row["window_fingerprint"], frame["frame_id"], parent, profile)
    ready = _rendition_entry_ready(authority, expected_key, derivative_id, entry)
    _require(ready, "MEDIA_RENDITION_UNAVAILABLE")
    return window_row, frame, parent, profile


def _direct_manifest_commitment(
    authority: object,
    scope_dict: dict[str, object],
    head_seal: str,
) -> str:
    cached = _lookup_cached_commitment(id(authority), (canonical_bytes(scope_dict), head_seal))
    if cached is not None:
        return cached
    return hashlib.sha256(canonical_bytes({
        "scope": scope_dict,
        "workload_sha256": authority.workload.sha256,
        "catalog_head_seal_sha256": head_seal,
    })).hexdigest()


def read_image_by_derivative_id(
    authority: object,
    scope: MediaScope,
    derivative_id: str,
) -> dict[str, object]:
    from .media_derivatives import read_derivative

    _validate_readable_scope(authority, scope)
    _require(type(derivative_id) is str and bool(derivative_id), "MEDIA_DERIVATIVE_ID_INVALID")
    entry, head_seal = lookup_catalog_entry(authority, derivative_id)
    window_row, frame, parent, profile = _resolve_direct_rendition(authority, scope, derivative_id, entry)
    raw = read_derivative(authority, derivative_id, scope)
    sample = _build_media_sample(
        frame, window_row["window"], (profile, parent), (derivative_id, entry, True),
    )
    scope_dict = scope.to_dict()
    return {
        "scope": scope_dict,
        "sample": sample,
        "manifest_commitment_sha256": _direct_manifest_commitment(authority, scope_dict, head_seal),
        "image_bytes": raw,
        "artifact_sha256": hashlib.sha256(raw).hexdigest(),
    }
