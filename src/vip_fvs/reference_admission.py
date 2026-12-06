"""Server-owned reference media admission and bounded validation (NT5-P1, F69-02)."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
from pathlib import Path
from typing import Any, Mapping, Sequence

from PIL import Image

from .eg2_runtime import OrderedVideoFrame
from .query_modality import QueryModality, ReferenceQuery
from .visual_rag_contracts import RationalTimebase, read_regular_file_bounded_nofollow


@dataclass(frozen=True)
class ReferenceAdmissionLimits:
    """Provisional synthetic engineering limits for reference admission (F69-02)."""

    max_image_compressed_bytes: int = 2 * 1024 * 1024
    max_image_pixels: int = 4_194_304
    max_image_decoded_bytes: int = 16 * 1024 * 1024
    max_video_frames: int = 16
    max_video_duration_seconds: float = 10.0
    max_video_aggregate_compressed_bytes: int = 8 * 1024 * 1024
    max_video_aggregate_decoded_bytes: int = 64 * 1024 * 1024


@dataclass(frozen=True)
class ReferenceFrameSpec:
    """Registered native-PTS frame entry for a video reference."""

    frame_id: str
    relative_path: str
    expected_sha256: str
    pts: int


@dataclass(frozen=True)
class RegisteredReferenceEntry:
    """Server-registered reference media entry with expected digests and scope."""

    reference_id: str
    modality: QueryModality
    relative_path: str
    expected_sha256: str
    source_revision_id: str
    provenance_ref: str
    authorization_scope: str
    lifecycle_state: str = "ACTIVE"
    synthetic_only: bool = True
    stream_index: int = 0
    timebase: RationalTimebase | None = None
    start_pts: int | None = None
    end_pts_exclusive: int | None = None
    sampling_policy_id: str | None = None
    sampling_policy_version: int | None = None
    frames: tuple[ReferenceFrameSpec, ...] = ()


@dataclass(frozen=True)
class ServerReferenceRegistry:
    """Server-owned registry of authorized reference media."""

    allowed_roots: tuple[Path, ...]
    entries: Mapping[str, RegisteredReferenceEntry]


@dataclass(frozen=True)
class AdmittedReferenceImage:
    """Verified, immutable single-frame reference image."""

    reference_id: str
    media_sha256: str
    source_revision_id: str
    width: int
    height: int
    image: Image.Image
    evidence_classification: str
    coarse_interval_is_native_pts: bool = False


@dataclass(frozen=True)
class AdmittedReferenceVideoWindow:
    """Verified, immutable ordered-frame reference video window."""

    reference_id: str
    media_sha256: str
    source_revision_id: str
    stream_index: int
    timebase: RationalTimebase
    start_pts: int
    end_pts_exclusive: int
    sampling_policy_id: str
    sampling_policy_version: int
    ordered_frames: tuple[OrderedVideoFrame, ...]
    evidence_classification: str
    coarse_interval_is_native_pts: bool = False


def _resolve_registered_entry(
    req: ReferenceQuery,
    registry: ServerReferenceRegistry,
    expected_modality: QueryModality,
) -> RegisteredReferenceEntry:
    entry = registry.entries.get(req.reference_id)
    if entry is None:
        raise ValueError("REFERENCE_NOT_REGISTERED")
    if entry.modality is not expected_modality:
        raise ValueError("REFERENCE_MODALITY_MISMATCH")
    if entry.lifecycle_state != "ACTIVE":
        raise ValueError("REFERENCE_NOT_ACTIVE")
    if entry.source_revision_id != req.source_revision_ref or entry.provenance_ref != req.provenance_ref:
        raise ValueError("REFERENCE_PROVENANCE_MISMATCH")
    if not registry.allowed_roots:
        raise ValueError("REFERENCE_ALLOWED_ROOT_REQUIRED")
    return entry


def _read_under_allowed_roots(
    rel_path: str,
    allowed_roots: Sequence[Path],
    *,
    max_bytes: int,
) -> tuple[bytes, int]:
    if Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
        raise ValueError("REFERENCE_PATH_ESCAPE_REFUSED")
    last_exc: Exception | None = None
    for root in allowed_roots:
        try:
            return read_regular_file_bounded_nofollow(
                Path(root) / rel_path,
                allowed_root=Path(root),
                max_bytes=max_bytes,
            )
        except ValueError as exc:
            msg = str(exc)
            if "SYMLINK" in msg or "ESCAPE" in msg:
                raise
            last_exc = exc
        except OSError as exc:
            last_exc = exc
    if last_exc is not None:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED" if any(tok in str(last_exc) for tok in ("SIZE", "LIMIT", "BUDGET")) else "REFERENCE_UNREADABLE") from last_exc
    raise ValueError("REFERENCE_UNREADABLE")


def _decode_and_verify_single_image(
    raw_bytes: bytes,
    *,
    expected_sha256: str,
    limits: ReferenceAdmissionLimits,
) -> tuple[Image.Image, str, int, int]:
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != expected_sha256:
        raise ValueError("REFERENCE_DIGEST_MISMATCH")
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img_v:
            img_v.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if getattr(img, "n_frames", 1) != 1 or getattr(img, "is_animated", False):
                raise ValueError("REFERENCE_IMAGE_MULTIFRAME_REFUSED")
            w, h = img.size
            if w <= 0 or h <= 0 or (w * h) > limits.max_image_pixels:
                raise ValueError("REFERENCE_LIMIT_EXCEEDED")
            if (w * h * 3) > limits.max_image_decoded_bytes:
                raise ValueError("REFERENCE_LIMIT_EXCEEDED")
            rgb = img.convert("RGB")
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("REFERENCE_IMAGE_MALFORMED") from exc
    return rgb, actual_sha, w, h


def admit_reference_image(
    req: ReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceImage:
    """Admit a single-frame reference image from server-owned registration (F69-02)."""
    active_limits = limits or ReferenceAdmissionLimits()
    entry = _resolve_registered_entry(req, registry, QueryModality.IMAGE_REFERENCE)
    try:
        raw_bytes, _ = _read_under_allowed_roots(
            entry.relative_path,
            registry.allowed_roots,
            max_bytes=active_limits.max_image_compressed_bytes,
        )
    except ValueError as exc:
        if "VISUAL_EVIDENCE_SIZE" in str(exc) or "LIMIT" in str(exc):
            raise ValueError("REFERENCE_LIMIT_EXCEEDED") from exc
        raise
    if len(raw_bytes) > active_limits.max_image_compressed_bytes:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")
    rgb, actual_sha, w, h = _decode_and_verify_single_image(
        raw_bytes,
        expected_sha256=entry.expected_sha256,
        limits=active_limits,
    )
    return AdmittedReferenceImage(
        reference_id=entry.reference_id,
        media_sha256=actual_sha,
        source_revision_id=entry.source_revision_id,
        width=w,
        height=h,
        image=rgb,
        evidence_classification="SYNTHETIC_FIXTURE" if entry.synthetic_only else "NOT_OBSERVED",
        coarse_interval_is_native_pts=False,
    )


def admit_reference_video_window(
    req: ReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceVideoWindow:
    """Admit an ordered-frame reference video window with strict native-PTS validation (F69-02)."""
    active_limits = limits or ReferenceAdmissionLimits()
    entry = _resolve_registered_entry(req, registry, QueryModality.VIDEO_REFERENCE)
    if (
        entry.timebase is None
        or not isinstance(entry.timebase, RationalTimebase)
        or entry.timebase.num <= 0
        or entry.timebase.den <= 0
        or type(entry.start_pts) is not int
        or type(entry.end_pts_exclusive) is not int
        or entry.start_pts < 0
        or entry.end_pts_exclusive <= entry.start_pts
        or not entry.sampling_policy_id
        or type(entry.sampling_policy_version) is not int
        or not entry.frames
    ):
        raise ValueError("REFERENCE_VIDEO_METADATA_INVALID")
    if len(entry.frames) > active_limits.max_video_frames:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")
    duration_sec = ((entry.end_pts_exclusive - entry.start_pts) * entry.timebase.num) / entry.timebase.den
    if duration_sec > active_limits.max_video_duration_seconds:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")

    ordered: list[OrderedVideoFrame] = []
    prev_pts: int | None = None
    agg_compressed = 0
    agg_decoded = 0
    hasher = hashlib.sha256()
    for fspec in entry.frames:
        if type(fspec.pts) is not int or fspec.pts < entry.start_pts or fspec.pts >= entry.end_pts_exclusive:
            raise ValueError("REFERENCE_VIDEO_PTS_INVALID")
        if prev_pts is not None and fspec.pts <= prev_pts:
            raise ValueError("REFERENCE_VIDEO_PTS_INVALID")
        prev_pts = fspec.pts

        remaining_comp = active_limits.max_video_aggregate_compressed_bytes - agg_compressed
        raw_bytes, size = _read_under_allowed_roots(
            fspec.relative_path,
            registry.allowed_roots,
            max_bytes=min(active_limits.max_image_compressed_bytes, remaining_comp),
        )
        agg_compressed += size
        rgb, actual_sha, w, h = _decode_and_verify_single_image(
            raw_bytes,
            expected_sha256=fspec.expected_sha256,
            limits=active_limits,
        )
        agg_decoded += w * h * 3
        if agg_decoded > active_limits.max_video_aggregate_decoded_bytes:
            raise ValueError("REFERENCE_LIMIT_EXCEEDED")
        hasher.update(actual_sha.encode("ascii"))
        ordered.append(
            OrderedVideoFrame(
                frame_id=fspec.frame_id,
                pts=fspec.pts,
                decoded_input_sha256=actual_sha,
                payload=rgb,
            )
        )

    return AdmittedReferenceVideoWindow(
        reference_id=entry.reference_id,
        media_sha256=hasher.hexdigest(),
        source_revision_id=entry.source_revision_id,
        stream_index=entry.stream_index,
        timebase=entry.timebase,
        start_pts=entry.start_pts,
        end_pts_exclusive=entry.end_pts_exclusive,
        sampling_policy_id=entry.sampling_policy_id,
        sampling_policy_version=entry.sampling_policy_version,
        ordered_frames=tuple(ordered),
        evidence_classification="SYNTHETIC_FIXTURE" if entry.synthetic_only else "NOT_OBSERVED",
        coarse_interval_is_native_pts=False,
    )


def project_public_reference_result(
    admitted: AdmittedReferenceImage | AdmittedReferenceVideoWindow,
) -> dict[str, Any]:
    """Return a path-free public projection of an admitted reference."""
    if isinstance(admitted, AdmittedReferenceImage):
        return {
            "reference_id": admitted.reference_id,
            "modality": QueryModality.IMAGE_REFERENCE.value,
            "media_sha256": admitted.media_sha256,
            "source_revision_id": admitted.source_revision_id,
            "width": admitted.width,
            "height": admitted.height,
            "evidence_classification": admitted.evidence_classification,
            "coarse_interval_is_native_pts": admitted.coarse_interval_is_native_pts,
        }
    return {
        "reference_id": admitted.reference_id,
        "modality": QueryModality.VIDEO_REFERENCE.value,
        "media_sha256": admitted.media_sha256,
        "source_revision_id": admitted.source_revision_id,
        "frame_count": len(admitted.ordered_frames),
        "stream_index": admitted.stream_index,
        "timebase_num": admitted.timebase.num,
        "timebase_den": admitted.timebase.den,
        "start_pts": admitted.start_pts,
        "end_pts_exclusive": admitted.end_pts_exclusive,
        "evidence_classification": admitted.evidence_classification,
        "coarse_interval_is_native_pts": admitted.coarse_interval_is_native_pts,
    }
