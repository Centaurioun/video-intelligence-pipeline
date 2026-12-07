"""Server-owned reference media admission and bounded validation (NT5-P1, F69-02, F70-02..F70-06, F71-01..F71-05)."""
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
_SAFE_ERROR_CODE_RE = re.compile(r"[A-Z][A-Z0-9_]{1,63}\Z", re.ASCII)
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
    """Server-registered reference media entry with expected digests and bound root (F71-01..F71-03)."""

    reference_id: str
    modality: QueryModality
    relative_path: str
    expected_sha256: str
    source_revision_id: str
    provenance_ref: str
    authorization_scope: str
    lifecycle_state: str = "ACTIVE"
    synthetic_only: bool = True
    root_id: str = "root_0"
    expected_manifest_sha256: str | None = None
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

    def __post_init__(self) -> None:
        if type(self.frames) is not tuple:
            raise ValueError("REFERENCE_FRAMES_MUST_BE_TUPLE")


@dataclass(frozen=True)
class ServerReferenceRegistry:
    """Server-owned immutable registry of authorized reference media (F70-02, F70-03, F71-03)."""

    allowed_roots: Mapping[str, Path] | tuple[Path, ...]
    entries: Mapping[str, RegisteredReferenceEntry]

    def __post_init__(self) -> None:
        if isinstance(self.allowed_roots, Mapping):
            roots_map = {str(k): Path(v) for k, v in self.allowed_roots.items()}
        else:
            roots_map = {f"root_{i}": Path(p) for i, p in enumerate(self.allowed_roots)}
        frozen_entries = dict(self.entries)
        for key, entry in frozen_entries.items():
            if not isinstance(entry, RegisteredReferenceEntry) or key != entry.reference_id:
                raise ValueError("REFERENCE_REGISTRY_INVALID")
        object.__setattr__(self, "allowed_roots", MappingProxyType(roots_map))
        object.__setattr__(self, "entries", MappingProxyType(frozen_entries))


def compute_registry_snapshot_sha256(registry: ServerReferenceRegistry) -> str:
    """Compute canonical SHA-256 commitment over a ServerReferenceRegistry snapshot (F71-03)."""
    payload = {
        "schema_id": "vip07.reference-registry-snapshot.v1",
        "allowed_roots": {k: str(v) for k, v in sorted(registry.allowed_roots.items())},
        "entries": {
            k: {
                "reference_id": e.reference_id,
                "modality": e.modality.value,
                "relative_path": e.relative_path,
                "expected_sha256": e.expected_sha256,
                "expected_manifest_sha256": e.expected_manifest_sha256,
                "source_revision_id": e.source_revision_id,
                "provenance_ref": e.provenance_ref,
                "authorization_scope": e.authorization_scope,
                "lifecycle_state": e.lifecycle_state,
                "synthetic_only": e.synthetic_only,
                "root_id": e.root_id,
            }
            for k, e in sorted(registry.entries.items())
        },
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def verify_registry_snapshot(registry: ServerReferenceRegistry, *, expected_snapshot_sha256: str) -> None:
    """Verify ServerReferenceRegistry against an independently trusted expected commitment (F71-03)."""
    expected = _require_sha256(expected_snapshot_sha256, "REFERENCE_REGISTRY_DIGEST_MISMATCH")
    if compute_registry_snapshot_sha256(registry) != expected:
        raise ValueError("REFERENCE_REGISTRY_DIGEST_MISMATCH")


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
    """Verified, immutable ordered-frame reference video window (F70-03, F70-04, F71-01, F71-02)."""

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


def compute_video_reference_manifest_sha256(
    *,
    source_sha256: str,
    source_revision_id: str,
    occurrence_id: str,
    stream_index: int,
    timebase: RationalTimebase,
    start_pts: int,
    end_pts_exclusive: int,
    construction_id: str,
    sampling_policy_id: str,
    sampling_policy_version: int,
    frames: Sequence[ReferenceFrameSpec],
) -> str:
    """Compute canonical versioned manifest commitment for a VIDEO_REFERENCE window (F71-01)."""
    manifest_body = {
        "schema_id": "vip07.reference-video-manifest.v1",
        "coordinate_domain": "SYNTHETIC_PTS",
        "source_sha256": source_sha256,
        "source_revision_id": source_revision_id,
        "occurrence_id": occurrence_id,
        "stream_index": stream_index,
        "timebase_num": timebase.num,
        "timebase_den": timebase.den,
        "start_pts": start_pts,
        "end_pts_exclusive": end_pts_exclusive,
        "construction_id": construction_id,
        "sampling_policy_id": sampling_policy_id,
        "sampling_policy_version": sampling_policy_version,
        "frames": [
            {"frame_id": f.frame_id, "pts": f.pts, "expected_sha256": f.expected_sha256}
            for f in frames
        ],
    }
    return hashlib.sha256(
        json.dumps(manifest_body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _resolve_registered_entry(
    req: ReferenceQuery,
    registry: ServerReferenceRegistry,
    expected_modality: QueryModality,
) -> tuple[RegisteredReferenceEntry, Path]:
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
    if entry.synthetic_only is not True or entry.authorization_scope != "SYNTHETIC_LOCAL_TEST_CLIENT":
        raise PermissionError("REFERENCE_SCOPE_NOT_AUTHORIZED")
    _require_safe_token(entry.source_revision_id, "REFERENCE_IDENTITY_INVALID")
    _require_safe_token(entry.provenance_ref, "REFERENCE_IDENTITY_INVALID")
    if entry.source_revision_id != req.source_revision_ref or entry.provenance_ref != req.provenance_ref:
        raise ValueError("REFERENCE_PROVENANCE_MISMATCH")
    bound_root = registry.allowed_roots.get(entry.root_id)
    if bound_root is None:
        raise ValueError("REFERENCE_ALLOWED_ROOT_REQUIRED")
    return entry, bound_root


def _read_from_bound_root(
    rel_path: str,
    bound_root: Path,
    *,
    max_bytes: int,
) -> tuple[bytes, int]:
    if Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
        raise ValueError("REFERENCE_PATH_ESCAPE_REFUSED")
    try:
        return read_regular_file_bounded_nofollow(
            Path(bound_root) / rel_path,
            allowed_root=Path(bound_root),
            max_bytes=max_bytes,
        )
    except ValueError as exc:
        msg = str(exc)
        if "SYMLINK" in msg or "ESCAPE" in msg:
            raise
        raise ValueError(
            "REFERENCE_LIMIT_EXCEEDED"
            if any(tok in msg for tok in ("SIZE", "LIMIT", "BUDGET"))
            else "REFERENCE_UNREADABLE"
        ) from exc
    except OSError as exc:
        raise ValueError("REFERENCE_UNREADABLE") from exc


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
    expected_registry_snapshot_sha256: str,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceImage:
    """Admit a single-frame reference image after mandatory registry commitment verification (F72-01)."""
    verify_registry_snapshot(registry, expected_snapshot_sha256=expected_registry_snapshot_sha256)
    active_limits = limits or ReferenceAdmissionLimits()
    entry, bound_root = _resolve_registered_entry(req, registry, QueryModality.IMAGE_REFERENCE)
    raw_bytes, _ = _read_from_bound_root(
        entry.relative_path,
        bound_root,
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
    expected_registry_snapshot_sha256: str,
    limits: ReferenceAdmissionLimits | None = None,
) -> AdmittedReferenceVideoWindow:
    """Admit an ordered-frame reference video window after mandatory registry & manifest verification (F72-01, F72-03)."""
    verify_registry_snapshot(registry, expected_snapshot_sha256=expected_registry_snapshot_sha256)
    active_limits = limits or ReferenceAdmissionLimits()
    entry, bound_root = _resolve_registered_entry(req, registry, QueryModality.VIDEO_REFERENCE)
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
        or type(entry.sampling_policy_id) is not str
        or not entry.sampling_policy_id.strip()
        or type(entry.sampling_policy_version) is not int
        or entry.sampling_policy_version <= 0
        or type(entry.construction_id) is not str
        or not entry.construction_id.strip()
        or not entry.frames
        or type(entry.source_sha256) is not str
        or _SHA256_RE.fullmatch(entry.source_sha256) is None
        or type(entry.occurrence_id) is not str
        or _SAFE_TOKEN_RE.fullmatch(entry.occurrence_id) is None
    ):
        raise ValueError("REFERENCE_VIDEO_METADATA_INVALID")
    if not entry.expected_manifest_sha256:
        raise ValueError("REFERENCE_MANIFEST_COMMITMENT_REQUIRED")
    expected_manifest = _require_sha256(entry.expected_manifest_sha256, "REFERENCE_MANIFEST_DIGEST_MISMATCH")

    if len(entry.frames) > active_limits.max_video_frames:
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")
    duration_frac = Fraction((entry.end_pts_exclusive - entry.start_pts) * entry.timebase.num, entry.timebase.den)
    if duration_frac > Fraction(active_limits.max_video_duration_seconds).limit_denominator(1_000_000):
        raise ValueError("REFERENCE_LIMIT_EXCEEDED")

    seen_frame_ids: set[str] = set()
    prev_pts: int | None = None
    for fspec in entry.frames:
        if type(fspec.frame_id) is not str or not fspec.frame_id.strip() or fspec.frame_id in seen_frame_ids:
            raise ValueError("REFERENCE_VIDEO_METADATA_INVALID")
        seen_frame_ids.add(fspec.frame_id)
        if type(fspec.pts) is not int or fspec.pts < entry.start_pts or fspec.pts >= entry.end_pts_exclusive:
            raise ValueError("REFERENCE_VIDEO_PTS_INVALID")
        if prev_pts is not None and fspec.pts <= prev_pts:
            raise ValueError("REFERENCE_VIDEO_PTS_INVALID")
        prev_pts = fspec.pts

    # F71-01: Verify canonical manifest commitment BEFORE any frame file I/O or decoding
    computed_manifest_sha = compute_video_reference_manifest_sha256(
        source_sha256=entry.source_sha256,
        source_revision_id=entry.source_revision_id,
        occurrence_id=entry.occurrence_id,
        stream_index=entry.stream_index,
        timebase=entry.timebase,
        start_pts=entry.start_pts,
        end_pts_exclusive=entry.end_pts_exclusive,
        construction_id=entry.construction_id,
        sampling_policy_id=entry.sampling_policy_id,
        sampling_policy_version=entry.sampling_policy_version,
        frames=entry.frames,
    )
    if computed_manifest_sha != expected_manifest:
        raise ValueError("REFERENCE_MANIFEST_DIGEST_MISMATCH")

    ordered: list[AdmittedReferenceFrame] = []
    agg_compressed = 0
    agg_decoded = 0
    hasher = hashlib.sha256()
    for fspec in entry.frames:
        remaining_comp = active_limits.max_video_aggregate_compressed_bytes - agg_compressed
        raw_bytes, size = _read_from_bound_root(
            fspec.relative_path,
            bound_root,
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

    return AdmittedReferenceVideoWindow(
        reference_id=entry.reference_id,
        media_sha256=hasher.hexdigest(),
        manifest_sha256=computed_manifest_sha,
        source_revision_id=entry.source_revision_id,
        source_sha256=entry.source_sha256,
        occurrence_id=entry.occurrence_id,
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


_ALLOWED_PUBLIC_ERROR_CODES = frozenset({
    "REFERENCE_NOT_REGISTERED",
    "REFERENCE_MODALITY_MISMATCH",
    "REFERENCE_NOT_ACTIVE",
    "REFERENCE_SCOPE_NOT_AUTHORIZED",
    "REFERENCE_IDENTITY_INVALID",
    "REFERENCE_PROVENANCE_MISMATCH",
    "REFERENCE_ALLOWED_ROOT_REQUIRED",
    "REFERENCE_PATH_ESCAPE_REFUSED",
    "REFERENCE_UNREADABLE",
    "REFERENCE_LIMIT_EXCEEDED",
    "REFERENCE_DIGEST_MISMATCH",
    "REFERENCE_IMAGE_MULTIFRAME_REFUSED",
    "REFERENCE_IMAGE_MALFORMED",
    "REFERENCE_VIDEO_METADATA_INVALID",
    "REFERENCE_VIDEO_PTS_INVALID",
    "REFERENCE_MANIFEST_COMMITMENT_REQUIRED",
    "REFERENCE_MANIFEST_DIGEST_MISMATCH",
    "REFERENCE_REGISTRY_DIGEST_MISMATCH",
    "REFERENCE_REGISTRY_INVALID",
    "VISUAL_EVIDENCE_SYMLINK_REFUSED",
})


def project_public_reference_result(
    admitted: AdmittedReferenceImage | AdmittedReferenceVideoWindow,
) -> dict[str, Any]:
    """Return a path-free public projection of an admitted reference (F70-06, F71-05, F72-04)."""
    ref_id = _require_safe_token(admitted.reference_id, "REFERENCE_IDENTITY_INVALID")
    src_rev = _require_safe_token(admitted.source_revision_id, "REFERENCE_IDENTITY_INVALID")
    media_sha = _require_sha256(admitted.media_sha256, "REFERENCE_DIGEST_MISMATCH")
    if isinstance(admitted, AdmittedReferenceImage):
        return {
            "reference_id": ref_id,
            "modality": QueryModality.IMAGE_REFERENCE.value,
            "media_sha256": media_sha,
            "source_revision_id": src_rev,
            "width": admitted.width,
            "height": admitted.height,
            "evidence_classification": admitted.evidence_classification,
            "coarse_interval_is_native_pts": admitted.coarse_interval_is_native_pts,
        }
    manifest_sha = _require_sha256(admitted.manifest_sha256, "REFERENCE_DIGEST_MISMATCH")
    return {
        "reference_id": ref_id,
        "modality": QueryModality.VIDEO_REFERENCE.value,
        "media_sha256": media_sha,
        "manifest_sha256": manifest_sha,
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


def project_public_reference_error(exc: Exception) -> dict[str, str]:
    """Return a path-free public error projection using a closed allowlist (F71-05, F72-04)."""
    msg = str(exc).partition(":")[0].strip()
    code = msg if msg in _ALLOWED_PUBLIC_ERROR_CODES else "REFERENCE_ADMISSION_FAILED"
    return {"status": "ERROR", "error_code": code}


# --- NT5-P1 Coherent Consumption Operation (Ruling 083, A83-01..A83-05) ---


@dataclass(frozen=True)
class TrustedServerStartupContext:
    """Server-owned authorization and target compatibility context (A83-02)."""

    operational_domain: str
    expected_registry_snapshot_sha256: str
    expected_runtime_implementation_id: str
    expected_profile_fingerprint: str
    expected_space_id: str
    expected_generation_id: str
    expected_video_revision_id: str | None = None
    allow_image_reference: bool = False
    allow_video_reference: bool = False
    generation_spec: object | None = None
    video_build_spec: object | None = None

    def __post_init__(self) -> None:
        if self.operational_domain != "SYNTHETIC_ONLY":
            raise ValueError("REFERENCE_CONSUMPTION_SYNTHETIC_ONLY")
        if type(self.allow_image_reference) is not bool or type(self.allow_video_reference) is not bool:
            raise TypeError("allow_image_reference and allow_video_reference must be strict bool")
        _require_sha256(self.expected_registry_snapshot_sha256, "REFERENCE_REGISTRY_COMMITMENT_INVALID")
        _require_safe_token(self.expected_runtime_implementation_id, "REFERENCE_RUNTIME_IDENTITY_INVALID")
        _require_sha256(self.expected_profile_fingerprint, "REFERENCE_PROFILE_FINGERPRINT_INVALID")
        _require_sha256(self.expected_space_id, "REFERENCE_SPACE_ID_INVALID")
        _require_sha256(self.expected_generation_id, "REFERENCE_GENERATION_ID_INVALID")
        if self.expected_video_revision_id is not None:
            _require_safe_token(self.expected_video_revision_id, "REFERENCE_VIDEO_REVISION_INVALID")


@dataclass(frozen=True)
class PreparedReferenceEmbeddingResult:
    """Path-free provenance-bound result from prepare_and_consume_reference_query (A83-03)."""

    reference_id: str
    modality: str
    target_representation: str
    expected_registry_snapshot_sha256: str
    reference_media_sha256: str
    source_revision_id: str
    decoded_content_sha256: str | None
    ordered_frame_digests: tuple[str, ...]
    ordered_frame_pts: tuple[int, ...]
    source_sha256: str | None
    runtime_implementation_id: str
    profile_fingerprint: str
    space_id: str
    generation_id: str
    video_revision_id: str | None
    video_manifest_sha256: str | None
    embedding: tuple[float, ...]
    embedding_dim: int
    processor_receipt: object | None
    is_synthetic_double: bool


def _validate_singleton_embedding(vectors: object, *, expected_dim: int | None = None) -> tuple[float, ...]:
    import math
    import numpy as np

    arr = np.asarray(vectors)
    if arr.ndim != 2 or arr.shape[0] != 1:
        raise ValueError("REFERENCE_EMBEDDING_ROW_COUNT_INVALID")
    if arr.dtype != np.float32:
        raise ValueError("REFERENCE_EMBEDDING_DTYPE_INVALID")
    if expected_dim is not None and arr.shape[1] != expected_dim:
        raise ValueError("REFERENCE_EMBEDDING_DIM_INVALID")
    row = arr[0]
    if not np.all(np.isfinite(row)):
        raise ValueError("REFERENCE_EMBEDDING_NONFINITE")
    norm = float(np.linalg.norm(row))
    if not math.isfinite(norm) or abs(norm - 1.0) > 1e-4:
        raise ValueError("REFERENCE_EMBEDDING_UNNORMALIZED")
    return tuple(float(x) for x in row.tolist())


def prepare_and_consume_reference_query(
    request: object,
    *,
    registry: ServerReferenceRegistry,
    startup_context: TrustedServerStartupContext,
    runtime: object,
) -> PreparedReferenceEmbeddingResult:
    """Single server-owned preparation-to-consumption operation (Alternative A, Ruling 083)."""
    import hashlib
    import math
    from io import BytesIO
    from PIL import Image
    from persistent_local_index.model_space import (
        SAMPLING_POLICY_ID,
        SAMPLING_POLICY_VERSION,
        SELECTED_STREAM_POLICY,
        GenerationSpec,
        generation_id_for,
        semantic_space_id,
    )
    from persistent_local_index.video_persistence import build_video_identity
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    from vip_fvs.local_semantic import (
        CheckedRealEG2Runtime,
        CheckedSyntheticEG2Runtime,
        is_controlled_real_runtime,
        semantic_space_for_real_eg2_profile,
    )
    from vip_fvs.query_modality import ActivatedReferenceQuery, QueryModality

    if not isinstance(request, ActivatedReferenceQuery):
        raise ValueError("REFERENCE_DESCRIPTOR_REQUIRED")
    if not isinstance(startup_context, TrustedServerStartupContext):
        raise PermissionError("REFERENCE_TRUSTED_CONTEXT_REQUIRED")
    if not isinstance(registry, ServerReferenceRegistry):
        raise ValueError("REFERENCE_REGISTRY_REQUIRED")

    if request.modality == QueryModality.IMAGE_REFERENCE:
        if not startup_context.allow_image_reference:
            raise PermissionError("IMAGE_REFERENCE_DISABLED")
        if not isinstance(runtime, CheckedRealEG2Runtime):
            raise TypeError("POINT_REQUIRES_CHECKED_REAL_EG2_RUNTIME")
        if is_controlled_real_runtime(runtime) or runtime.is_test_double is not True:
            raise PermissionError("CONTROLLED_REAL_RUNTIME_UNAUTHORIZED_IN_P1")
        if runtime.image_encoder is None or not callable(runtime.image_encoder):
            raise ValueError("POINT_IMAGE_ENCODER_NOT_CALLABLE")
        if runtime.profile.runtime_identity != startup_context.expected_runtime_implementation_id:
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")
        if runtime.profile.profile_fingerprint != startup_context.expected_profile_fingerprint:
            raise ValueError("REFERENCE_PROFILE_FINGERPRINT_MISMATCH")
        derived_space = semantic_space_id(semantic_space_for_real_eg2_profile(runtime.profile))
        if derived_space != startup_context.expected_space_id:
            raise ValueError("REFERENCE_SPACE_ID_MISMATCH")
        gs = startup_context.generation_spec
        if not isinstance(gs, GenerationSpec):
            raise ValueError("POINT_GENERATION_SPEC_REQUIRED")
        if gs.sampling_policy_id != SAMPLING_POLICY_ID:
            raise ValueError("UNSUPPORTED_SAMPLING_POLICY_ID")
        if gs.sampling_policy_version != SAMPLING_POLICY_VERSION:
            raise ValueError("UNSUPPORTED_SAMPLING_POLICY_VERSION")
        if gs.selected_stream_policy != SELECTED_STREAM_POLICY:
            raise ValueError("UNSUPPORTED_SELECTED_STREAM_POLICY")
        if not math.isfinite(gs.sampling_interval_seconds) or gs.sampling_interval_seconds <= 0:
            raise ValueError("INVALID_SAMPLING_INTERVAL")
        if gs.schema_version not in (1, 2):
            raise ValueError("UNSUPPORTED_SCHEMA_VERSION")
        if gs.schema_version == 1 and gs.provenance_contract_version is not None:
            raise ValueError("PROVENANCE_VERSION_REQUIRES_SCHEMA_V2")
        if gs.schema_version == 2 and gs.provenance_contract_version != 1:
            raise ValueError("SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1")
        if semantic_space_id(gs.space) != derived_space or gs.space_id != derived_space:
            raise ValueError("REFERENCE_GENERATION_SPACE_MISMATCH")
        computed_generation_id = generation_id_for(
            space_id=derived_space,
            schema_version=gs.schema_version,
            sampling_policy_id=gs.sampling_policy_id,
            sampling_policy_version=gs.sampling_policy_version,
            sampling_interval_seconds=gs.sampling_interval_seconds,
            selected_stream_policy=gs.selected_stream_policy,
            provenance_contract_version=gs.provenance_contract_version,
        )
        if computed_generation_id != gs.generation_id or computed_generation_id != startup_context.expected_generation_id:
            raise ValueError("REFERENCE_GENERATION_ID_MISMATCH")

        admitted = admit_reference_image(
            request.reference,
            registry=registry,
            expected_registry_snapshot_sha256=startup_context.expected_registry_snapshot_sha256,
        )
        with Image.open(BytesIO(admitted.verified_image_bytes)) as img:
            rgb = img.convert("RGB")
            decoded_sha = hashlib.sha256(rgb.tobytes()).hexdigest()
            if decoded_sha != admitted.decoded_input_sha256:
                raise ValueError("REFERENCE_DECODED_DIGEST_MISMATCH")
            batch = runtime.embed_images([rgb])

        vec = _validate_singleton_embedding(batch, expected_dim=runtime.profile.dimension)
        return PreparedReferenceEmbeddingResult(
            reference_id=admitted.reference_id,
            modality=QueryModality.IMAGE_REFERENCE.value,
            target_representation="POINT",
            expected_registry_snapshot_sha256=startup_context.expected_registry_snapshot_sha256,
            reference_media_sha256=admitted.media_sha256,
            source_revision_id=admitted.source_revision_id,
            decoded_content_sha256=decoded_sha,
            ordered_frame_digests=(),
            ordered_frame_pts=(),
            source_sha256=None,
            runtime_implementation_id=runtime.profile.runtime_identity,
            profile_fingerprint=runtime.profile.profile_fingerprint,
            space_id=derived_space,
            generation_id=startup_context.expected_generation_id,
            video_revision_id=None,
            video_manifest_sha256=None,
            embedding=vec,
            embedding_dim=len(vec),
            processor_receipt=None,
            is_synthetic_double=True,
        )

    if request.modality == QueryModality.VIDEO_REFERENCE:
        if not startup_context.allow_video_reference:
            raise PermissionError("VIDEO_REFERENCE_DISABLED")
        if not isinstance(runtime, CheckedSyntheticEG2Runtime):
            raise TypeError("VIDEO_WINDOW_REQUIRES_CHECKED_SYNTHETIC_EG2_RUNTIME")
        if runtime.profile.profile_id != startup_context.expected_runtime_implementation_id:
            raise ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")
        if runtime.profile.profile_fingerprint != startup_context.expected_profile_fingerprint:
            raise ValueError("REFERENCE_PROFILE_FINGERPRINT_MISMATCH")
        if startup_context.expected_video_revision_id is None:
            raise ValueError("REFERENCE_VIDEO_REVISION_REQUIRED")
        if startup_context.video_build_spec is not None:
            bound_spec = runtime.bind_video_build_spec(startup_context.video_build_spec)
            vid_id = build_video_identity(bound_spec)
            if vid_id.video_space_id != startup_context.expected_space_id:
                raise ValueError("REFERENCE_VIDEO_SPACE_MISMATCH")
            if vid_id.video_generation_id != startup_context.expected_generation_id:
                raise ValueError("REFERENCE_VIDEO_GENERATION_MISMATCH")
            if vid_id.video_revision_id != startup_context.expected_video_revision_id:
                raise ValueError("REFERENCE_VIDEO_REVISION_MISMATCH")

        admitted_vid = admit_reference_video_window(
            request.reference,
            registry=registry,
            expected_registry_snapshot_sha256=startup_context.expected_registry_snapshot_sha256,
        )
        decoded_frames: list[OrderedVideoFrame] = []
        for f in admitted_vid.ordered_frames:
            with Image.open(BytesIO(f.verified_image_bytes)) as img:
                rgb = img.convert("RGB")
                rgb_bytes = rgb.tobytes()
                if hashlib.sha256(rgb_bytes).hexdigest() != f.decoded_input_sha256:
                    raise ValueError("REFERENCE_FRAME_DECODED_DIGEST_MISMATCH")
                decoded_frames.append(
                    OrderedVideoFrame(
                        frame_id=f.frame_id,
                        pts=f.pts,
                        decoded_input_sha256=f.decoded_input_sha256,
                        payload=rgb_bytes,
                    )
                )
        ordered_frames = tuple(decoded_frames)
        window = OrderedVideoWindow(
            source_sha256=admitted_vid.source_sha256,
            stream_index=admitted_vid.stream_index,
            start_pts=admitted_vid.start_pts,
            end_pts_exclusive=admitted_vid.end_pts_exclusive,
            timebase_num=admitted_vid.timebase.num,
            timebase_den=admitted_vid.timebase.den,
            construction_id=admitted_vid.construction_id,
            sampling_policy_id=admitted_vid.sampling_policy_id,
            sampling_policy_version=admitted_vid.sampling_policy_version,
            frames=ordered_frames,
        )
        batch = runtime.encode_video_windows([window])
        vecs = batch.batch.vectors if hasattr(batch, "batch") else batch.vectors
        vec = _validate_singleton_embedding(vecs, expected_dim=runtime.profile.dimension)
        receipt = batch.receipts[0] if getattr(batch, "receipts", None) else None
        if receipt is None or getattr(receipt, "evidence_scope", None) != "preflight":
            raise ValueError("REFERENCE_VIDEO_PREFLIGHT_RECEIPT_REQUIRED")
        return PreparedReferenceEmbeddingResult(
            reference_id=admitted_vid.reference_id,
            modality=QueryModality.VIDEO_REFERENCE.value,
            target_representation="VIDEO_WINDOW",
            expected_registry_snapshot_sha256=startup_context.expected_registry_snapshot_sha256,
            reference_media_sha256=admitted_vid.media_sha256,
            source_revision_id=admitted_vid.source_revision_id,
            decoded_content_sha256=None,
            ordered_frame_digests=tuple(f.decoded_input_sha256 for f in ordered_frames),
            ordered_frame_pts=tuple(f.pts for f in ordered_frames),
            source_sha256=admitted_vid.source_sha256,
            runtime_implementation_id=runtime.profile.runtime_identity,
            profile_fingerprint=runtime.profile.profile_fingerprint,
            space_id=startup_context.expected_space_id,
            generation_id=startup_context.expected_generation_id,
            video_revision_id=startup_context.expected_video_revision_id,
            video_manifest_sha256=admitted_vid.manifest_sha256,
            embedding=vec,
            embedding_dim=len(vec),
            processor_receipt=receipt,
            is_synthetic_double=True,
        )

    raise ValueError("REFERENCE_MODALITY_UNSUPPORTED")
