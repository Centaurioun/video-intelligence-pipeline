"""Bounded, fail-closed Personal MCP frame-evidence delivery helpers."""
from __future__ import annotations

from fractions import Fraction
import json
import os
from pathlib import Path
from typing import Any


_PERSONAL_FRAME_MAX_FRAMES = 4
_DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES = 256 * 1024
_PERSONAL_FRAME_ALLOWED_ARGS = frozenset({
    "library_id",
    "source_ref",
    "source_sha256",
    "window_fingerprint",
    "timestamp_ms",
    "max_frames",
    "profile",
})


def _is_valid_opaque_id(value: object) -> bool:
    if type(value) is not str:
        return False
    if not value.strip():
        return False
    return len(value.encode("utf-8")) <= 256


def _validate_optional_opaque_id(value: object) -> str | None:
    if value is None:
        return None
    if not _is_valid_opaque_id(value):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return str(value)


def _validate_timestamp_ms(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return value


def _validate_max_frames(value: object) -> int:
    if type(value) is not int or not 1 <= value <= _PERSONAL_FRAME_MAX_FRAMES:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return value


def _validate_profile(value: object) -> str:
    if type(value) is not str or value not in {"CARD", "SELECTED"}:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return value


def _validate_frame_bounds(args: dict[str, object]) -> tuple[int | None, int, str]:
    return (
        _validate_timestamp_ms(args.get("timestamp_ms")),
        _validate_max_frames(args.get("max_frames", 1)),
        _validate_profile(args.get("profile", "CARD")),
    )


def _validate_personal_frame_args(args: object) -> dict[str, object]:
    if type(args) is not dict or set(args) - _PERSONAL_FRAME_ALLOWED_ARGS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    library_id = args.get("library_id")
    if not _is_valid_opaque_id(library_id):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    source_ref = _validate_optional_opaque_id(args.get("source_ref"))
    source_sha256 = _validate_optional_opaque_id(args.get("source_sha256"))
    window_fingerprint = _validate_optional_opaque_id(args.get("window_fingerprint"))
    if source_ref is None and source_sha256 is None:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    timestamp_ms, max_frames, profile = _validate_frame_bounds(args)
    return {
        "library_id": str(library_id),
        "source_ref": source_ref,
        "source_sha256": source_sha256,
        "window_fingerprint": window_fingerprint,
        "timestamp_ms": timestamp_ms,
        "max_frames": max_frames,
        "profile": profile,
    }


def _serialized_frame_envelope_bytes(
    bundle: dict[str, object],
    images: list[dict[str, str]],
) -> int:
    bundle_text = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    envelope: list[dict[str, str]] = [{"type": "text", "text": bundle_text}]
    for img in images:
        envelope.append({
            "type": "image",
            "data": img["data_base64"],
            "mimeType": img["mime_type"],
        })
    encoded = json.dumps(envelope, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return len(encoded.encode("utf-8"))


def _authorize_frame_library(
    view: Any,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    library_id: str,
) -> bool:
    from .personal_library_registry import LibraryId

    try:
        LibraryId(library_id)
    except ValueError:
        return False
    if library_id not in frozenset(authorized_ids):
        return False
    try:
        item = view.registry.get(library_id)
    except KeyError:
        return False
    if view.allowed is not None and Path(item.root_path) != view.allowed:
        return False
    return bool(view.restore(item))


def _load_verified_generation(
    view: Any,
    library_id: str,
) -> tuple[object, object, object] | dict[str, object]:
    from .personal_delivery import _is_synthetic_identity
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity

    try:
        manifest, identity, snapshot = completed_generation_with_inventory(
            view.index, library_id, view.jobs,
        )
    except FileNotFoundError:
        pointer = view.index / library_id / "current"
        code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
        return {"status": "ERROR", "error_code": code}
    except (ValueError, OSError, TypeError, KeyError):
        return {"status": "ERROR", "error_code": "LIBRARY_GENERATION_INVALID"}

    if not _is_synthetic_identity(identity):
        validate_identity(identity)
    return manifest, identity, snapshot


def _window_time_bounds_ms(window: dict[str, Any]) -> tuple[Fraction, Fraction]:
    num = int(window["timebase_num"]) * 1000
    den = int(window["timebase_den"])
    start_ms = Fraction(int(window["start_pts"]) * num, den)
    end_ms = Fraction(int(window["end_pts_exclusive"]) * num, den)
    return start_ms, end_ms


def _binding_entry_if_matched(
    binding: dict[str, Any],
    entries_by_key: dict[tuple[str, str], Any],
    source_ref: str | None,
    source_sha256: str | None,
) -> Any | None:
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        return None
    if source_ref is not None and binding["occurrence_id"] != source_ref:
        return None
    if source_sha256 is not None and entry.sha256 != source_sha256:
        return None
    return entry


def _matching_window_bindings(
    window: dict[str, Any],
    entries_by_key: dict[tuple[str, str], Any],
    source_ref: str | None,
    source_sha256: str | None,
) -> list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]]:
    matched: list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]] = []
    start_ms, end_ms = _window_time_bounds_ms(window)
    for binding in window["occurrence_bindings"]:
        entry = _binding_entry_if_matched(binding, entries_by_key, source_ref, source_sha256)
        if entry is not None:
            matched.append((start_ms, end_ms, window, binding, entry))
    return matched


def _collect_matching_windows(
    identity: Any,
    snapshot: Any,
    validated: dict[str, object],
) -> list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]]:
    entries_by_key = {
        (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
    }
    window_fingerprint = validated["window_fingerprint"]
    source_ref = validated["source_ref"]
    source_sha256 = validated["source_sha256"]
    candidates: list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]] = []
    for window in identity.expected_coverage:
        if window_fingerprint is not None and window["window_fingerprint"] != window_fingerprint:
            continue
        candidates.extend(
            _matching_window_bindings(
                window,
                entries_by_key,
                str(source_ref) if source_ref is not None else None,
                str(source_sha256) if source_sha256 is not None else None,
            )
        )
    return candidates


def _sort_window_candidates(
    candidates: list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]],
    timestamp_ms: int | None,
) -> list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]]:
    if timestamp_ms is None:
        return sorted(
            candidates,
            key=lambda c: (c[0], c[1], str(c[2]["window_fingerprint"]), str(c[3]["occurrence_id"])),
        )
    target = Fraction(int(timestamp_ms), 1)
    return sorted(
        candidates,
        key=lambda c: (
            0 if c[0] <= target < c[1] else 1,
            abs(target - c[0]),
            c[0],
            str(c[2]["window_fingerprint"]),
            str(c[3]["occurrence_id"]),
        ),
    )


def _format_frame_metadata(
    *,
    library_id: str,
    generation_sha: str,
    window: dict[str, Any],
    binding: dict[str, Any],
    entry: Any,
    sample: dict[str, Any],
    byte_length: int,
) -> dict[str, object]:
    return {
        "library_id": library_id,
        "generation": generation_sha,
        "source_ref": binding["occurrence_id"],
        "source_revision_id": binding["source_revision_id"],
        "source_sha256": entry.sha256,
        "window_fingerprint": window["window_fingerprint"],
        "derivative_id": sample["derivative_id"],
        "artifact_sha256": sample["artifact_sha256"],
        "profile": sample["profile"],
        "mime_type": "image/jpeg",
        "byte_length": byte_length,
        "width": int(sample["width"]),
        "height": int(sample["height"]),
        "stream_index": int(window["stream_index"]),
        "pts": int(sample["pts"]),
        "timebase_num": int(sample["timebase_num"]),
        "timebase_den": int(sample["timebase_den"]),
        "timing_basis": "SOURCE_NATIVE_PTS",
        "evidence_class": "VISUALLY_OBSERVED",
    }


def _select_ready_sample(
    preview_service: Any,
    scope_obj: Any,
    profile: str,
) -> dict[str, Any] | None:
    try:
        manifest_res = preview_service.personal_manifest(scope_obj, limit=8, offset=0)
    except ValueError:
        return None
    for sample in manifest_res["samples"]:
        if sample.get("profile") == profile and sample.get("media_state") == "READY":
            return sample
    return None


def _load_window_frame_sample(
    preview_service: Any,
    *,
    library_id: str,
    generation_sha: str,
    window: dict[str, Any],
    binding: dict[str, Any],
    entry: Any,
    profile: str,
) -> tuple[dict[str, object], dict[str, str]] | None:
    from .media_presentation_contracts import MediaScope
    from .personal_preview_adapter import PREVIEW_MAX_BYTES

    scope_obj = MediaScope.from_dict({
        "kind": "RETAINED_WINDOW",
        "selection_id": (
            f"personal:{library_id}:{generation_sha}:"
            f"{binding['occurrence_id']}:{window['window_fingerprint']}"
        ),
    })
    sample = _select_ready_sample(preview_service, scope_obj, profile)
    if sample is None or sample.get("mime") != "image/jpeg":
        return None
    try:
        img_res = preview_service.personal_image(scope_obj, sample["derivative_id"])
    except ValueError:
        return None
    byte_len = int(img_res["image_byte_length"])
    if not 0 < byte_len <= PREVIEW_MAX_BYTES:
        return None
    meta = _format_frame_metadata(
        library_id=library_id,
        generation_sha=generation_sha,
        window=window,
        binding=binding,
        entry=entry,
        sample=sample,
        byte_length=byte_len,
    )
    image = {"data_base64": str(img_res["image_bytes_base64"]), "mime_type": "image/jpeg"}
    return meta, image


def _collect_frame_samples(
    preview_service: Any,
    *,
    library_id: str,
    generation_sha: str,
    selected: list[tuple[Fraction, Fraction, dict[str, Any], dict[str, Any], Any]],
    profile: str,
) -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    frames: list[dict[str, object]] = []
    images: list[dict[str, str]] = []
    for _start_ms, _end_ms, window, binding, entry in selected:
        loaded_sample = _load_window_frame_sample(
            preview_service,
            library_id=library_id,
            generation_sha=generation_sha,
            window=window,
            binding=binding,
            entry=entry,
            profile=profile,
        )
        if loaded_sample is not None:
            frames.append(loaded_sample[0])
            images.append(loaded_sample[1])
    return frames, images


def _build_frame_evidence_response(
    *,
    library_id: str,
    generation_sha: str,
    frames: list[dict[str, object]],
    images: list[dict[str, str]],
    max_serialized_response_bytes: int,
) -> dict[str, object]:
    from .personal_preview_adapter import PREVIEW_MAX_BYTES

    bundle: dict[str, object] = {
        "status": "OK",
        "library_id": library_id,
        "generation": generation_sha,
        "frame_count": len(frames),
        "frames": frames,
        "budget": {
            "max_frames": _PERSONAL_FRAME_MAX_FRAMES,
            "max_frame_bytes": PREVIEW_MAX_BYTES,
            "max_serialized_response_bytes": max_serialized_response_bytes,
        },
    }
    if _serialized_frame_envelope_bytes(bundle, images) > max_serialized_response_bytes:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
    return {"status": "OK", "bundle": bundle, "images": images}


def _authorize_and_validate_frame_request(
    view: Any,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    args: dict[str, object],
    *,
    allow_frame_disclosure: bool,
    max_serialized_response_bytes: int,
) -> tuple[str, dict[str, object]] | dict[str, object]:
    if allow_frame_disclosure is not True:
        return {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}
    validated = _validate_personal_frame_args(args)
    if type(max_serialized_response_bytes) is not int or max_serialized_response_bytes <= 0:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
    library_id = str(validated["library_id"])
    if not _authorize_frame_library(view, authorized_ids, library_id):
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}
    return library_id, validated


def inspect_personal_frame_evidence(
    view: Any,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    args: dict[str, object],
    *,
    allow_frame_disclosure: bool = False,
    max_serialized_response_bytes: int = _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES,
) -> dict[str, object]:
    """Return bounded JPEG frame evidence for an authorized personal library.

    Fails closed unless ``allow_frame_disclosure is True``. Never discloses
    raw filesystem paths, library names, or existence for unauthorized/revoked
    libraries, and never writes preview derivatives into ``index/``.
    """
    from .personal_preview_adapter import PersonalPreviewService

    prepared = _authorize_and_validate_frame_request(
        view,
        authorized_ids,
        args,
        allow_frame_disclosure=allow_frame_disclosure,
        max_serialized_response_bytes=max_serialized_response_bytes,
    )
    if isinstance(prepared, dict):
        return prepared
    library_id, validated = prepared

    loaded = _load_verified_generation(view, library_id)
    if isinstance(loaded, dict):
        return loaded
    manifest, identity, snapshot = loaded

    candidates = _collect_matching_windows(identity, snapshot, validated)
    if not candidates:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_NOT_FOUND"}

    ordered = _sort_window_candidates(candidates, validated["timestamp_ms"])
    selected = ordered[:int(validated["max_frames"])]
    preview_service = view.preview_service or PersonalPreviewService(view.state, service=view)
    frames, images = _collect_frame_samples(
        preview_service,
        library_id=library_id,
        generation_sha=manifest.sha256,
        selected=selected,
        profile=str(validated["profile"]),
    )
    if not frames:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}

    return _build_frame_evidence_response(
        library_id=library_id,
        generation_sha=manifest.sha256,
        frames=frames,
        images=images,
        max_serialized_response_bytes=max_serialized_response_bytes,
    )
