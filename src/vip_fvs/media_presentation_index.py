"""Pure indexing and manifest projection helpers for local media presentation."""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes

from .media_presentation_contracts import MediaSample, MediaScope, MediaState

_READY_ENTRY_REQUIRED_KEYS = frozenset({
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
_HEX_CHARS = frozenset("0123456789abcdef")


@dataclass(frozen=True)
class _ProjectionContext:
    source_dict: dict[str, Any]
    frame_by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]]
    catalog_index: dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]]
    denied_cls: type[Exception]


def build_frame_indexes(
    authority: Any,
) -> tuple[
    dict[str, tuple[dict[str, Any], dict[str, Any]]],
    dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]],
]:
    by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    by_window_sample: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] = {}
    for row in authority.workload.manifest["windows"]:
        window_fp = row["window_fingerprint"]
        for frame in row["frames"]:
            frame_id = frame["frame_id"]
            by_id.setdefault(frame_id, (row, frame))
            by_window_sample.setdefault((window_fp, frame_id), (row, frame))
    return by_id, by_window_sample


def compute_parent_commitment(
    authority: Any,
    row: dict[str, Any],
    frame: dict[str, Any],
    source_dict: dict[str, Any],
) -> str:
    return hashlib.sha256(
        canonical_bytes({
            "source": source_dict,
            "window": row["window_fingerprint"],
            "frame": frame,
            "workload": authority.workload.sha256,
            "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
        })
    ).hexdigest()


def _extract_str_key(entry: dict[str, Any]) -> tuple[str, str, str, str] | None:
    key = (
        entry.get("window"),
        entry.get("sample_id"),
        entry.get("parent_commitment_sha256"),
        entry.get("profile"),
    )
    if not all(type(part) is str for part in key):
        return None
    return key


def _catalog_entry_key(
    entry: object,
    source_dict: dict[str, Any],
) -> tuple[str, str, str, str] | None:
    if type(entry) is not dict or entry.get("source") != source_dict:
        return None
    return _extract_str_key(entry)


def index_catalog_entries(
    entries: dict[str, Any],
    source_dict: dict[str, Any],
) -> dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]]:
    indexed: dict[tuple[str, str, str, str], list[tuple[str, dict[str, Any]]]] = {}
    for key, entry in entries.items():
        lookup_key = _catalog_entry_key(entry, source_dict)
        if lookup_key is not None:
            indexed.setdefault(lookup_key, []).append((key, entry))
    return indexed


def _is_valid_sha256_hex(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return set(value).issubset(_HEX_CHARS)


def _is_valid_byte_length(value: object, max_encoded_bytes: int) -> bool:
    return type(value) is int and 0 < value <= max_encoded_bytes


def _has_valid_entry_dimensions(
    authority: Any,
    profile: str,
    entry: dict[str, Any],
) -> bool:
    from .media_derivatives import _profile_allows_dimensions

    width = entry["width"]
    height = entry["height"]
    if not _profile_allows_dimensions(profile, width, height):
        return False
    return width * height <= authority.max_decoded_pixels


def _has_valid_entry_metadata(
    authority: Any,
    entry: dict[str, Any],
    expected_id: str,
    render: dict[str, Any],
) -> bool:
    expected_fields = (
        render,
        authority.evidence_domain,
        authority.expires_at,
        "image/jpeg",
        f"{expected_id}.jpg",
    )
    actual_fields = (
        entry["render"],
        entry["evidence_domain"],
        entry["expires_at"],
        entry["mime"],
        entry["relative_path"],
    )
    if actual_fields != expected_fields:
        return False
    if not _is_valid_sha256_hex(entry["artifact_sha256"]):
        return False
    return _is_valid_byte_length(entry["byte_length"], authority.max_encoded_bytes)


def _expected_derivative_id(
    target: tuple[dict[str, Any], str, str, str, str],
    render: dict[str, Any],
) -> str:
    source_dict, window_fp, frame_id, parent, profile = target
    return hashlib.sha256(
        canonical_bytes({
            "source": source_dict,
            "window": window_fp,
            "sample_id": frame_id,
            "parent_commitment_sha256": parent,
            "profile": profile,
            "render": render,
        })
    ).hexdigest()


def is_ready_catalog_entry(
    authority: Any,
    target: tuple[dict[str, Any], str, str, str, str],
    derivative_id: str,
    entry: dict[str, Any],
) -> bool:
    if not _READY_ENTRY_REQUIRED_KEYS.issubset(entry):
        return False
    render = {
        "mime": entry["mime"],
        "width": entry["width"],
        "height": entry["height"],
        "artifact_sha256": entry["artifact_sha256"],
    }
    expected_id = _expected_derivative_id(target, render)
    if derivative_id != expected_id:
        return False
    if not _has_valid_entry_metadata(authority, entry, expected_id, render):
        return False
    return _has_valid_entry_dimensions(authority, target[4], entry)


def _build_sample_dict(
    frame: dict[str, Any],
    win: dict[str, Any],
    parent: str,
    rendition: tuple[str, bool, str | None, dict[str, Any] | None],
) -> dict[str, object]:
    profile, ready, derivative_id, entry = rendition
    if ready and entry is not None:
        state = MediaState.READY
        active_id: str | None = derivative_id
        fields: dict[str, Any] = entry
    else:
        state = MediaState.MISSING
        active_id = None
        fields = {}
    return MediaSample(
        sample_id=frame["frame_id"],
        pts=frame["pts"],
        timebase_num=win["timebase_num"],
        timebase_den=win["timebase_den"],
        timing_basis="SOURCE_NATIVE_PTS",
        requested_position=None,
        media_state=state,
        derivative_id=active_id,
        profile=profile,
        artifact_sha256=fields.get("artifact_sha256"),
        mime=fields.get("mime"),
        byte_length=fields.get("byte_length"),
        width=fields.get("width"),
        height=fields.get("height"),
        parent_commitment_sha256=parent,
    ).to_dict()


def _resolve_profile_rendition(
    authority: Any,
    context: _ProjectionContext,
    target: tuple[dict[str, Any], str, str, str, str],
) -> tuple[str, bool, str | None, dict[str, Any] | None]:
    _source_dict, window_fp, frame_id, parent, profile = target
    matches = context.catalog_index.get((window_fp, frame_id, parent, profile))
    if not matches:
        return profile, False, None, None
    if len(matches) > 1:
        raise context.denied_cls("MEDIA_CATALOG_RENDITION_AMBIGUOUS")
    derivative_id, entry = matches[0]
    ready = is_ready_catalog_entry(authority, target, derivative_id, entry)
    return profile, ready, derivative_id, entry


def _project_frame_samples(
    authority: Any,
    context: _ProjectionContext,
    window: dict[str, Any],
    frame: dict[str, Any],
) -> list[dict[str, object]]:
    win = window["window"]
    window_fp = window["window_fingerprint"]
    frame_id = frame["frame_id"]
    parent_row, parent_frame = context.frame_by_id[frame_id]
    parent = compute_parent_commitment(authority, parent_row, parent_frame, context.source_dict)
    rows: list[dict[str, object]] = []
    for profile in authority.profiles:
        target = (context.source_dict, window_fp, frame_id, parent, profile)
        rendition = _resolve_profile_rendition(authority, context, target)
        rows.append(_build_sample_dict(frame, win, parent, rendition))
    return rows


def _sample_sort_key(row: dict[str, object]) -> tuple[Any, Any, int]:
    return (row["pts"], row["sample_id"], 0 if row["profile"] == "CARD" else 1)


def project_manifest_samples(
    authority: Any,
    scope: MediaScope,
    catalog_entries: dict[str, Any],
    hooks: tuple[Callable[[MediaScope, Any, dict[str, Any]], bool], type[Exception]],
) -> tuple[
    list[dict[str, object]],
    str,
    dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]],
]:
    scope_matches_window, denied_cls = hooks
    source_dict = authority.source_key.to_dict()
    frame_by_id, frame_by_window_sample = build_frame_indexes(authority)
    context = _ProjectionContext(
        source_dict=source_dict,
        frame_by_id=frame_by_id,
        catalog_index=index_catalog_entries(catalog_entries, source_dict),
        denied_cls=denied_cls,
    )
    samples: list[dict[str, object]] = []
    for window in authority.workload.manifest["windows"]:
        if not scope_matches_window(scope, authority.source_key, window):
            continue
        for frame in window["frames"]:
            samples.extend(_project_frame_samples(authority, context, window, frame))
    samples.sort(key=_sample_sort_key)
    commitment = hashlib.sha256(
        canonical_bytes({"scope": scope.to_dict(), "samples": samples})
    ).hexdigest()
    return samples, commitment, frame_by_window_sample
