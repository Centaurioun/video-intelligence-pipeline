"""Server-owned reference media admission and bounded validation (NT5-P1, F69-02, F70-02..F70-06)."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from PIL import Image

from .query_modality import QueryModality, ReferenceQuery
from .visual_rag_contracts import RationalTimebase, read_regular_file_bounded_nofollow

_SAFE_TOKEN_RE = re.compile(r"[A-Za-z0-9._:-]{1,128}\Z", re.ASCII)
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z", re.ASCII)


def _require_safe_token(value: object, code: str = "REFERENCE_IDENTITY_INVALID") -> str:
    if type(value) is not str or _SAFE_TOKEN_RE.fullmatch(value) is None or ".." in value:
        raise ValueError(code)
    return value


def _require_sha256(value: object, code: str = "REFERENCE_DIGEST_MISMATCH") -> str:
    if type(value) is not str or _SHA256_RE.fullmatch(value) is None:
        raise ValueError(code)
    return value


@dataclass(frozen=True)
class ReferenceAdmissionLimits:
    """Provisional synthetic engineering limits for reference admission (F69-02, F70-05)."""

    max_image_compressed_bytes: int = 2 * 1024 * 1024
    max_image_pixels: int = 4_194_304
    max_image_decoded_bytes: int = 16 * 1024 * 1024
    max_video_frames: int = 16
    max_video_duration_seconds: float = 10.0
    max_video_aggregate_compressed_bytes: int = 8 * 1024 * 1024
    max_video_aggregate_decoded_bytes: int = 64 * 1024 * 1024

    def __post_init__(self) -> None:
        int_fields = (
            self.max_image_compressed_bytes,
            self.max_image_pixels,
            self.max_image_decoded_bytes,
            self.max_video_frames,
            self.max_video_aggregate_compressed_bytes,
            self.max_video_aggregate_decoded_bytes,
        )
        if any(type(v) is not int or v <= 0 for v in int_fields):
            raise ValueError("REFERENCE_LIMITS_INVALID")
        if (
            type(self.max_video_duration_seconds) not in (int, float)
            or type(self.max_video_duration_seconds) is bool
            or not math.isfinite(float(self.max_video_duration_seconds))
            or float(self.max_video_duration_seconds) <= 0.0
        ):
            raise ValueError("REFERENCE_LIMITS_INVALID")
        if (
            self.max_video_aggregate_compressed_bytes < self.max_image_compressed_bytes
            or self.max_video_aggregate_decoded_bytes < self.max_image_decoded_bytes
        ):
            raise ValueError("REFERENCE_LIMITS_INVALID")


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
    source_sha256: str | None = None
    occurrence_id: str | None = None
    construction_id: str = "ordered-window-v1"


@dataclass(frozen=True)
class ServerReferenceRegistry:
    """Server-owned immutable registry of authorized reference media (F70-02, F70-03)."""

    allowed_roots: tuple[Path, ...]
    entries: Mapping[str, RegisteredReferenceEntry]

    def __post_init__(self) -> None:
        frozen_entries = dict(self.entries)
        for key, entry in frozen_entries.items():
            if not isinstance(entry, RegisteredReferenceEntry) or key != entry.reference_id:
                raise ValueError("REFERENCE_REGISTRY_INVALID")
        object.__setattr__(self, "allowed_roots", tuple(self.allowed_roots))
        object.__setattr__(self, "entries", MappingProxyType(frozen_entries))


@dataclass(frozen=True)
class AdmittedReferenceImage:
    """Verified, immutable single-frame reference image (F70-03)."""

    reference_id: str
    media_sha256: str
    decoded_input_sha256: str
    source_revision_id: str
    width: int
    height: int
    verified_image_bytes: bytes
    evidence_classification: str
    coarse_interval_is_native_pts: bool = False


@dataclass(frozen=True)
class AdmittedReferenceFrame:
    """Verified, immutable ordered video frame payload (F70-03, F70-04)."""

    frame_id: str
    pts: int
    compressed_sha256: str
    decoded_input_sha256: str
    verified_image_bytes: bytes


@dataclass(frozen=True)
class AdmittedReferenceVideoWindow:
    """Verified, immutable ordered-frame reference video window (F70-03, F70-04)."""

    reference_id: str
    media_sha256: str
    manifest_sha256: str
    source_revision_id: str
    source_sha256: str
    occurrence_id: str
    stream_index: int
    timebase: RationalTimebase
    start_pts: int
    end_pts_exclusive: int
    construction_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    ordered_frames: tuple[AdmittedReferenceFrame, ...]
    evidence_classification: str
    coordinate_domain: str = "SYNTHETIC_PTS"
    coarse_interval_is_native_pts: bool = False


def _resolve_registered_entry(
    req: ReferenceQuery,
    registry: ServerReferenceRegistry,
    expected_modality: QueryModality,
) -> RegisteredReferenceEntry:
    _require_safe_token(req.reference_id, "REFERENCE_IDENTITY_INVALID")
    _require_safe_token(req.source_revision_ref, "REFERENCE_IDENTITY_INVALID")
    _require_safe_token(req.provenance_ref, "REFERENCE_IDENTITY_INVALID")
    entry = registry.entries.get(req.reference_id)
    if entry is None:
        raise ValueError("REFERENCE_NOT_REGISTERED")
    if entry.reference_id != req.reference_id:
        raise ValueError("REFERENCE_REGISTRY_INVALID")
    if entry.modality is not expected_modality:
        raise ValueError("REFERENCE_MODALITY_MISMATCH")
    if entry.lifecycle_state != "ACTIVE":
        raise ValueError("REFERENCE_NOT_ACTIVE")
    # F70-02: Enforce authorized synthetic scope BEFORE any file I/O
    if entry.synthetic_only is not True or entry.authorization_scope != "SYNTHETIC_LOCAL_TEST_CLIENT":
        raise PermissionError("REFERENCE_SCOPE_NOT_AUTHORIZED")
    _require_safe_token(entry.source_revision_id, "REFERENCE_IDENTITY_INVALID")
    _require_safe_token(entry.provenance_ref, "REFERENCE_IDENTITY_INVALID")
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
        raise ValueError(
            "REFERENCE_LIMIT_EXCEEDED"
            if any(tok in str(last_exc) for tok in ("SIZE", "LIMIT", "BUDGET"))
            else "REFERENCE_UNREADABLE"
        ) from last_exc
    raise ValueError("REFERENCE_UNREADABLE")


def _decode_and_verify_single_image(
    raw_bytes: bytes,
    *,
    expected_sha256: str,
    limits: ReferenceAdmissionLimits,
    remaining_decoded_budget: int | None = None,
) -> tuple[str, str, int, int]:
    _require_sha256(expected_sha256, "REFERENCE_DIGEST_MISMATCH")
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
            est_decoded = w * h * 3
            if est_decoded > limits.max_image_decoded_bytes:
                raise ValueError("REFERENCE_LIMIT_EXCEEDED")
            if remaining_decoded_budget is not None and est_decoded > remaining_decoded_budget:
                raise ValueError("REFERENCE_LIMIT_EXCEEDED")
            rgb = img.convert("RGB")
            decoded_sha = hashlib.sha256(rgb.tobytes()).hexdigest()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("REFERENCE_IMAGE_MALFORMED") from exc
    return decoded_sha, actual_sha, w, h


def admit_reference_image(
    req: ReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceImage:
    """Admit a single-frame reference image from server-owned registration (F69-02, F70-02..F70-05)."""
    active_limits = limits or ReferenceAdmissionLimits()
    entry = _resolve_registered_entry(req, registry, QueryModality.IMAGE_REFERENCE)
    raw_bytes, _ = _read_under_allowed_roots(
        entry.relative_path,
        registry.allowed_roots,
        max_bytes=active_limits.max_image_compressed_bytes,
    )
    if len(raw_bytes) > active_limits.max_image_compressed_bytes:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")
    decoded_sha, actual_sha, w, h = _decode_and_verify_single_image(
        raw_bytes,
        expected_sha256=entry.expected_sha256,
        limits=active_limits,
    )
    return AdmittedReferenceImage(
        reference_id=entry.reference_id,
        media_sha256=actual_sha,
        decoded_input_sha256=decoded_sha,
        source_revision_id=entry.source_revision_id,
        width=w,
        height=h,
        verified_image_bytes=bytes(raw_bytes),
        evidence_classification="SYNTHETIC_FIXTURE",
        coarse_interval_is_native_pts=False,
    )


def admit_reference_video_window(
    req: ReferenceQuery,
    *,
    registry: ServerReferenceRegistry,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceVideoWindow:
    """Admit an ordered-frame reference video window with strict native-PTS & manifest validation (F70-04)."""
    active_limits = limits or ReferenceAdmissionLimits()
    entry = _resolve_registered_entry(req, registry, QueryModality.VIDEO_REFERENCE)
    if (
        entry.timebase is None
        or not isinstance(entry.timebase, RationalTimebase)
        or entry.timebase.num <= 0
        or entry.timebase.den <= 0
        or type(entry.stream_index) is not int
        or entry.stream_index < 0
        or type(entry.start_pts) is not int
        or type(entry.end_pts_exclusive) is not int
        or entry.start_pts < 0
        or entry.end_pts_exclusive <= entry.start_pts
        or not entry.sampling_policy_id
        or type(entry.sampling_policy_version) is not int
        or entry.sampling_policy_version <= 0
        or not entry.construction_id
        or not entry.frames
    ):
        raise ValueError("REFERENCE_VIDEO_METADATA_INVALID")
    if len(entry.frames) > active_limits.max_video_frames:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")
    duration_frac = Fraction((entry.end_pts_exclusive - entry.start_pts) * entry.timebase.num, entry.timebase.den)
    if duration_frac > Fraction(active_limits.max_video_duration_seconds).limit_denominator(1_000_000):
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")

    seen_frame_ids: set[str] = set()
    ordered: list[AdmittedReferenceFrame] = []
    prev_pts: int | None = None
    agg_compressed = 0
    agg_decoded = 0
    hasher = hashlib.sha256()

    for fspec in entry.frames:
        if type(fspec.frame_id) is not str or not fspec.frame_id or fspec.frame_id in seen_frame_ids:
            raise ValueError("REFERENCE_VIDEO_METADATA_INVALID")
        seen_frame_ids.add(fspec.frame_id)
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
        remaining_dec = active_limits.max_video_aggregate_decoded_bytes - agg_decoded
        decoded_sha, actual_sha, w, h = _decode_and_verify_single_image(
            raw_bytes,
            expected_sha256=fspec.expected_sha256,
            limits=active_limits,
            remaining_decoded_budget=remaining_dec,
        )
        agg_decoded += w * h * 3
        hasher.update(actual_sha.encode("ascii"))
        ordered.append(
            AdmittedReferenceFrame(
                frame_id=fspec.frame_id,
                pts=fspec.pts,
                compressed_sha256=actual_sha,
                decoded_input_sha256=decoded_sha,
                verified_image_bytes=bytes(raw_bytes),
            )
        )

    manifest_body = {
        "source_sha256": entry.source_sha256 or "",
        "source_revision_id": entry.source_revision_id,
        "occurrence_id": entry.occurrence_id or "",
        "stream_index": entry.stream_index,
        "timebase_num": entry.timebase.num,
        "timebase_den": entry.timebase.den,
        "start_pts": entry.start_pts,
        "end_pts_exclusive": entry.end_pts_exclusive,
        "construction_id": entry.construction_id,
        "sampling_policy_id": entry.sampling_policy_id,
        "sampling_policy_version": entry.sampling_policy_version,
        "frames": [
            {"frame_id": f.frame_id, "pts": f.pts, "compressed_sha256": f.compressed_sha256}
            for f in ordered
        ],
    }
    manifest_sha = hashlib.sha256(
        json.dumps(manifest_body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    return AdmittedReferenceVideoWindow(
        reference_id=entry.reference_id,
        media_sha256=hasher.hexdigest(),
        manifest_sha256=manifest_sha,
        source_revision_id=entry.source_revision_id,
        source_sha256=entry.source_sha256 or "",
        occurrence_id=entry.occurrence_id or "",
        stream_index=entry.stream_index,
        timebase=entry.timebase,
        start_pts=entry.start_pts,
        end_pts_exclusive=entry.end_pts_exclusive,
        construction_id=entry.construction_id,
        sampling_policy_id=entry.sampling_policy_id,
        sampling_policy_version=entry.sampling_policy_version,
        ordered_frames=tuple(ordered),
        evidence_classification="SYNTHETIC_FIXTURE",
        coordinate_domain="SYNTHETIC_PTS",
        coarse_interval_is_native_pts=False,
    )


def project_public_reference_result(
    admitted: AdmittedReferenceImage | AdmittedReferenceVideoWindow,
) -> dict[str, Any]:
    """Return a path-free public projection of an admitted reference (F70-06)."""
    ref_id = _require_safe_token(admitted.reference_id, "REFERENCE_IDENTITY_INVALID")
    src_rev = _require_safe_token(admitted.source_revision_id, "REFERENCE_IDENTITY_INVALID")
    if isinstance(admitted, AdmittedReferenceImage):
        return {
            "reference_id": ref_id,
            "modality": QueryModality.IMAGE_REFERENCE.value,
            "media_sha256": admitted.media_sha256,
            "source_revision_id": src_rev,
            "width": admitted.width,
            "height": admitted.height,
            "evidence_classification": admitted.evidence_classification,
            "coarse_interval_is_native_pts": admitted.coarse_interval_is_native_pts,
        }
    return {
        "reference_id": ref_id,
        "modality": QueryModality.VIDEO_REFERENCE.value,
        "media_sha256": admitted.media_sha256,
        "manifest_sha256": admitted.manifest_sha256,
        "source_revision_id": src_rev,
        "frame_count": len(admitted.ordered_frames),
        "stream_index": admitted.stream_index,
        "timebase_num": admitted.timebase.num,
        "timebase_den": admitted.timebase.den,
        "start_pts": admitted.start_pts,
        "end_pts_exclusive": admitted.end_pts_exclusive,
        "coordinate_domain": admitted.coordinate_domain,
        "evidence_classification": admitted.evidence_classification,
        "coarse_interval_is_native_pts": admitted.coarse_interval_is_native_pts,
    }
