"""Bounded, fail-closed Personal MCP frame-evidence delivery helpers."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import json
import os
import subprocess
from pathlib import Path
from typing import Any


_PERSONAL_FRAME_MAX_FRAMES = 4
_DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES = 256 * 1024
_PERSONAL_FRAME_ALLOWED_ARGS = frozenset({
    "library_id",
    "source_ref",
    "source_sha256",
    "window_fingerprint",
    "motion_peak",
    "motion_offset_ms",
    "context_generation",
    "timestamp_ms",
    "max_frames",
    "profile",
})


@dataclass(frozen=True)
class FrameDisclosurePolicy:
    """Explicit opt-in policy and byte budget for Personal MCP frame evidence."""

    allow_frame_disclosure: bool = False
    max_serialized_response_bytes: int = _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES


@dataclass(frozen=True)
class _SourceSelector:
    source_ref: str | None
    source_sha256: str | None
    window_fingerprint: str | None


@dataclass(frozen=True)
class _FrameLookupContext:
    library_id: str
    generation_sha: str
    profile: str


@dataclass(frozen=True)
class _MatchedWindowCandidate:
    start_ms: Fraction
    end_ms: Fraction
    window: dict[str, Any]
    binding: dict[str, Any]
    entry: Any


def _is_valid_opaque_id(value: object) -> bool:
    if type(value) is not str:
        return False
    if not value.strip():
        return False
    return len(value.encode("utf-8")) <= 256


def _validate_required_opaque_id(value: object) -> str:
    if not _is_valid_opaque_id(value):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return str(value)


def _validate_optional_opaque_id(value: object) -> str | None:
    if value is None:
        return None
    if not _is_valid_opaque_id(value):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return str(value)


def _validate_source_selectors(args: dict[str, object]) -> _SourceSelector:
    source_ref = _validate_optional_opaque_id(args.get("source_ref"))
    source_sha256 = _validate_optional_opaque_id(args.get("source_sha256"))
    window_fingerprint = _validate_optional_opaque_id(args.get("window_fingerprint"))
    if source_ref is None and source_sha256 is None:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return _SourceSelector(source_ref, source_sha256, window_fingerprint)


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


def _motion_options(args):
    peak = args.get("motion_peak", False)
    if type(peak) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if "motion_offset_ms" not in args:
        if peak:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        return None, False
    return _motion_offset(args), peak


def _motion_offset(args):
    offset = args["motion_offset_ms"]
    if type(offset) is not int or not 0 <= offset <= 86400000:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if "context_generation" not in args:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return offset


def _validate_personal_frame_args(args: object) -> dict[str, object]:
    if type(args) is not dict or set(args) - _PERSONAL_FRAME_ALLOWED_ARGS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    library_id = _validate_required_opaque_id(args.get("library_id"))
    selector = _validate_source_selectors(args)
    timestamp_ms, max_frames, profile = _validate_frame_bounds(args)
    offset, peak = _motion_options(args)
    generation = None
    if "context_generation" in args:
        generation = _validate_required_opaque_id(args["context_generation"])
        if not selector.source_ref or not selector.window_fingerprint:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
        expected_frames = 4 if offset is not None else 3
        if timestamp_ms is not None or max_frames != expected_frames:
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return {
        "motion_peak": peak,
        "motion_offset_ms": offset,
        "context_generation": generation,
        "library_id": library_id,
        "selector": selector,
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


def _finalize_generation_entry(
    library_id: str,
    loaded: tuple[Any, Any, Any],
) -> Any:
    from .personal_delivery import _is_synthetic_identity
    from .personal_production import validate_identity
    from .personal_read_cache import build_generation_entry

    manifest, identity, _snapshot = loaded
    if not _is_synthetic_identity(identity):
        validate_identity(identity)
    return build_generation_entry(library_id, manifest.sha256, loaded, validated=True)


def _load_verified_generation_entry(
    view: Any,
    library_id: str,
) -> Any | dict[str, object]:
    from .personal_library_publication import completed_generation_with_inventory

    cache = getattr(view, "generation_cache", None)
    try:
        if cache is not None:
            return cache.get_or_load(view.index, library_id, view.jobs)
        loaded = completed_generation_with_inventory(view.index, library_id, view.jobs)
    except FileNotFoundError:
        pointer = view.index / library_id / "current"
        code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
        return {"status": "ERROR", "error_code": code}
    except (ValueError, OSError, TypeError, KeyError):
        return {"status": "ERROR", "error_code": "LIBRARY_GENERATION_INVALID"}

    return _finalize_generation_entry(library_id, loaded)


def _load_verified_generation(
    view: Any,
    library_id: str,
) -> tuple[object, object, object] | dict[str, object]:
    loaded = _load_verified_generation_entry(view, library_id)
    if isinstance(loaded, dict):
        return loaded
    return loaded.manifest, loaded.identity, loaded.snapshot


def _window_time_bounds_ms(window: dict[str, Any]) -> tuple[Fraction, Fraction]:
    num = int(window["timebase_num"]) * 1000
    den = int(window["timebase_den"])
    start_ms = Fraction(int(window["start_pts"]) * num, den)
    end_ms = Fraction(int(window["end_pts_exclusive"]) * num, den)
    return start_ms, end_ms


def _binding_entry_if_matched(
    binding: dict[str, Any],
    entries_by_key: dict[tuple[str, str], Any],
    selector: _SourceSelector,
) -> Any | None:
    entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
    if entry is None:
        return None
    if selector.source_ref is not None and binding["occurrence_id"] != selector.source_ref:
        return None
    if selector.source_sha256 is not None and entry.sha256 != selector.source_sha256:
        return None
    return entry


def _matching_window_bindings(
    window: dict[str, Any],
    entries_by_key: dict[tuple[str, str], Any],
    selector: _SourceSelector,
) -> list[_MatchedWindowCandidate]:
    matched: list[_MatchedWindowCandidate] = []
    start_ms, end_ms = _window_time_bounds_ms(window)
    for binding in window["occurrence_bindings"]:
        entry = _binding_entry_if_matched(binding, entries_by_key, selector)
        if entry is not None:
            matched.append(_MatchedWindowCandidate(start_ms, end_ms, window, binding, entry))
    return matched


def _entries_by_occurrence_revision(
    snapshot: Any,
    cached_entry: Any,
) -> dict[tuple[str, str], Any]:
    if cached_entry is not None:
        return cached_entry.entry_by_occ_rev
    return {(e.occurrence_id, e.source_revision_id): e for e in snapshot.entries}


def _cached_window_key(
    cached_entry: Any,
    selector: _SourceSelector,
) -> tuple[str, str] | None:
    if cached_entry is None:
        return None
    if selector.window_fingerprint is None:
        return None
    if selector.source_ref is None:
        return None
    return selector.window_fingerprint, selector.source_ref


def _lookup_cached_window_candidate(
    cached_entry: Any,
    entries_by_key: dict[tuple[str, str], Any],
    selector: _SourceSelector,
) -> list[_MatchedWindowCandidate] | None:
    cache_key = _cached_window_key(cached_entry, selector)
    if cache_key is None:
        return None
    matched = cached_entry.window_by_fp_occ.get(cache_key)
    if matched is None:
        return []
    _row_idx, window, binding = matched
    entry = _binding_entry_if_matched(binding, entries_by_key, selector)
    if entry is None:
        return []
    start_ms, end_ms = _window_time_bounds_ms(window)
    return [_MatchedWindowCandidate(start_ms, end_ms, window, binding, entry)]


def _scan_matching_windows(
    identity: Any,
    entries_by_key: dict[tuple[str, str], Any],
    selector: _SourceSelector,
) -> list[_MatchedWindowCandidate]:
    candidates: list[_MatchedWindowCandidate] = []
    target_fp = selector.window_fingerprint
    for window in identity.expected_coverage:
        if target_fp is not None and window["window_fingerprint"] != target_fp:
            continue
        candidates.extend(_matching_window_bindings(window, entries_by_key, selector))
    return candidates


def _collect_matching_windows(
    identity: Any,
    snapshot: Any,
    selector: _SourceSelector,
    cached_entry: Any = None,
) -> list[_MatchedWindowCandidate]:
    entries_by_key = _entries_by_occurrence_revision(snapshot, cached_entry)
    cached_match = _lookup_cached_window_candidate(cached_entry, entries_by_key, selector)
    if cached_match is not None:
        return cached_match
    return _scan_matching_windows(identity, entries_by_key, selector)


def _sort_window_candidates(
    candidates: list[_MatchedWindowCandidate],
    timestamp_ms: int | None,
) -> list[_MatchedWindowCandidate]:
    if timestamp_ms is None:
        return sorted(
            candidates,
            key=lambda c: (
                c.start_ms,
                c.end_ms,
                str(c.window["window_fingerprint"]),
                str(c.binding["occurrence_id"]),
            ),
        )
    target = Fraction(int(timestamp_ms), 1)
    return sorted(
        candidates,
        key=lambda c: (
            0 if c.start_ms <= target < c.end_ms else 1,
            abs(target - c.start_ms),
            c.start_ms,
            str(c.window["window_fingerprint"]),
            str(c.binding["occurrence_id"]),
        ),
    )


def _format_frame_metadata(
    ctx: _FrameLookupContext,
    candidate: _MatchedWindowCandidate,
    sample: dict[str, Any],
    byte_length: int,
) -> dict[str, object]:
    return {
        "library_id": ctx.library_id,
        "generation": ctx.generation_sha,
        "source_ref": candidate.binding["occurrence_id"],
        "source_revision_id": candidate.binding["source_revision_id"],
        "source_sha256": candidate.entry.sha256,
        "window_fingerprint": candidate.window["window_fingerprint"],
        "derivative_id": sample["derivative_id"],
        "artifact_sha256": sample["artifact_sha256"],
        "profile": sample["profile"],
        "mime_type": "image/jpeg",
        "byte_length": byte_length,
        "width": int(sample["width"]),
        "height": int(sample["height"]),
        "stream_index": int(candidate.window["stream_index"]),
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


def _load_legacy_preview_image(
    preview_service: Any,
    scope_obj: Any,
    profile: str,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    sample = _select_ready_sample(preview_service, scope_obj, profile)
    if sample is None or sample.get("mime") != "image/jpeg":
        return None
    try:
        img_res = preview_service.personal_image(scope_obj, sample["derivative_id"])
    except ValueError:
        return None
    return sample, img_res


def _load_ready_preview_image(
    preview_service: Any,
    scope_obj: Any,
    profile: str,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    ready_loader = getattr(preview_service, "personal_ready_image", None)
    if callable(ready_loader):
        try:
            return ready_loader(scope_obj, profile)
        except ValueError:
            return None
    return _load_legacy_preview_image(preview_service, scope_obj, profile)


def _load_window_frame_sample(
    preview_service: Any,
    ctx: _FrameLookupContext,
    candidate: _MatchedWindowCandidate,
) -> tuple[dict[str, object], dict[str, str]] | None:
    from .media_presentation_contracts import MediaScope
    from .personal_preview_adapter import PREVIEW_MAX_BYTES

    scope_obj = MediaScope.from_dict({
        "kind": "RETAINED_WINDOW",
        "selection_id": (
            f"personal:{ctx.library_id}:{ctx.generation_sha}:"
            f"{candidate.binding['occurrence_id']}:{candidate.window['window_fingerprint']}"
        ),
    })
    loaded_image = _load_ready_preview_image(preview_service, scope_obj, ctx.profile)
    if loaded_image is None:
        return None
    sample, img_res = loaded_image
    byte_len = int(img_res["image_byte_length"])
    if not 0 < byte_len <= PREVIEW_MAX_BYTES:
        return None
    meta = _format_frame_metadata(ctx, candidate, sample, byte_len)
    image = {"data_base64": str(img_res["image_bytes_base64"]), "mime_type": "image/jpeg"}
    return meta, image


def _collect_frame_samples(
    preview_service: Any,
    ctx: _FrameLookupContext,
    selected: list[_MatchedWindowCandidate],
) -> tuple[list[dict[str, object]], list[dict[str, str]]]:
    frames: list[dict[str, object]] = []
    images: list[dict[str, str]] = []
    for candidate in selected:
        loaded_sample = _load_window_frame_sample(preview_service, ctx, candidate)
        if loaded_sample is not None:
            frames.append(loaded_sample[0])
            images.append(loaded_sample[1])
    return frames, images


def _context_samples(service, ctx, anchor, candidates):
    # Only non-overlapping windows on the identical revision and stream.
    peers = [c for c in candidates if
             c.binding["source_revision_id"] == anchor.binding["source_revision_id"]
             and c.binding["occurrence_id"] == anchor.binding["occurrence_id"]
             and c.window["stream_index"] == anchor.window["stream_index"]]
    before = max((c for c in peers if c.end_ms <= anchor.start_ms),
                 key=lambda c: c.end_ms, default=None)
    after = min((c for c in peers if c.start_ms >= anchor.end_ms),
                key=lambda c: c.start_ms, default=None)
    frames, images = [], []
    for position, candidate in (("before", before), ("hit", anchor), ("after", after)):
        if candidate is None:
            continue
        sample = _load_window_frame_sample(service, ctx, candidate)
        if sample is None:
            continue
        meta, image = sample
        stamp = Fraction(meta["pts"] * meta["timebase_num"] * 1000, meta["timebase_den"])
        if not candidate.start_ms <= stamp < candidate.end_ms:
            continue
        frames.append(dict(meta, position=position))
        images.append(image)
    if not any(frame["position"] == "hit" for frame in frames):
        return [], []
    return frames, images


def _build_frame_evidence_response(
    ctx: _FrameLookupContext,
    frames: list[dict[str, object]],
    images: list[dict[str, str]],
    max_serialized_response_bytes: int,
) -> dict[str, object]:
    from .personal_preview_adapter import PREVIEW_MAX_BYTES

    bundle: dict[str, object] = {
        "status": "OK",
        "library_id": ctx.library_id,
        "generation": ctx.generation_sha,
        "frame_count": len(frames),
        "frames": frames,
        "budget": {
            "max_frames": _PERSONAL_FRAME_MAX_FRAMES,
            "max_frame_bytes": PREVIEW_MAX_BYTES,
            "max_serialized_response_bytes": max_serialized_response_bytes,
        },
    }
    if frames and "slot" in frames[0]:
        bundle["missing_slots"] = sorted(set(range(4)) - {f["slot"] for f in frames})
    if frames and "position" in frames[0]:
        present = {frame["position"] for frame in frames}
        bundle["missing_positions"] = [p for p in ("before", "after") if p not in present]
    if _serialized_frame_envelope_bytes(bundle, images) > max_serialized_response_bytes:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
    return {"status": "OK", "bundle": bundle, "images": images}


def _authorize_and_validate_frame_request(
    view: Any,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    args: dict[str, object],
    policy: FrameDisclosurePolicy,
) -> tuple[str, dict[str, object]] | dict[str, object]:
    if policy.allow_frame_disclosure is not True:
        return {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}
    validated = _validate_personal_frame_args(args)
    budget = policy.max_serialized_response_bytes
    if type(budget) is not int or budget <= 0:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}
    library_id = str(validated["library_id"])
    if not _authorize_frame_library(view, authorized_ids, library_id):
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}
    return library_id, validated


def inspect_personal_frame_evidence(
    view: Any,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    args: dict[str, object],
    policy: FrameDisclosurePolicy | None = None,
) -> dict[str, object]:
    """Return bounded JPEG frame evidence for an authorized personal library.

    Fails closed unless ``policy.allow_frame_disclosure is True``. Never
    discloses raw filesystem paths, library names, or existence for
    unauthorized/revoked libraries, and never writes preview derivatives into
    ``index/``.
    """
    from .personal_preview_adapter import PersonalPreviewService

    effective_policy = policy if policy is not None else FrameDisclosurePolicy()
    prepared = _authorize_and_validate_frame_request(
        view, authorized_ids, args, effective_policy,
    )
    if isinstance(prepared, dict):
        return prepared
    library_id, validated = prepared

    loaded = _load_verified_generation_entry(view, library_id)
    if isinstance(loaded, dict):
        return loaded
    manifest, identity, snapshot = loaded.manifest, loaded.identity, loaded.snapshot

    generation = validated["context_generation"]
    if generation and generation != manifest.sha256:
        return {"status": "ERROR", "error_code": "STALE_FRAME_GENERATION"}
    selector = validated["selector"]
    candidates = _collect_matching_windows(identity, snapshot, selector, cached_entry=loaded)
    if not candidates:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_NOT_FOUND"}

    ordered = _sort_window_candidates(candidates, validated["timestamp_ms"])
    selected = ordered[:int(validated["max_frames"])]
    preview_service = view.preview_service or PersonalPreviewService(view.state, service=view)
    ctx = _FrameLookupContext(library_id, manifest.sha256, str(validated["profile"]))
    if validated["motion_offset_ms"] is not None:
        from .personal_motion import motion_samples
        if len(candidates) != 1:
            return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_NOT_FOUND"}
        try:
            frames, images = motion_samples(preview_service, ctx, candidates[0], validated)
        except (OSError, ValueError, subprocess.SubprocessError):
            return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}
    elif generation:
        if len(candidates) != 1:
            return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_NOT_FOUND"}
        peers = _collect_matching_windows(
            identity, snapshot, _SourceSelector(selector.source_ref, selector.source_sha256, None),
            cached_entry=loaded,
        )
        frames, images = _context_samples(preview_service, ctx, candidates[0], peers)
    else:
        frames, images = _collect_frame_samples(preview_service, ctx, selected)
    if not frames:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}

    return _build_frame_evidence_response(
        ctx, frames, images, effective_policy.max_serialized_response_bytes,
    )
