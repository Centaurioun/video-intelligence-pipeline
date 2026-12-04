"""Pure-Python MediaPipe geometric/pose evidence boundary contracts.

Zero `mediapipe` import at module level. Enforces full-frame provenance,
reversible ROI crop coordinates, absence-claim prohibition, and non-identity
constraints for single-frame pose detections.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Any, Literal

from persistent_local_index.search import pts_instant

_DETECTION_STATUSES = frozenset(
    {"DETECTED", "NO_DETECTION", "OCCLUDED", "NOT_OBSERVED"}
)


def _is_exact_int(value: Any) -> bool:
    return type(value) is int


def _is_finite_real(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_opaque_sample_id(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field_name} must be a non-empty opaque string")
    if "/" in value or "\\" in value or value.startswith("file:") or ".." in value:
        raise ValueError(f"NON_OPAQUE_ID:{field_name}:{value!r}")


@dataclass(frozen=True)
class CropTransform:
    """Reversible normalized ROI bounding box bound to full-frame source PTS."""

    full_frame_sample_id: str
    source_width: int
    source_height: int
    norm_xmin: float
    norm_ymin: float
    norm_xmax: float
    norm_ymax: float
    padding_ratio: float
    source_frame_pts: int
    timebase_num: int
    timebase_den: int

    def __post_init__(self) -> None:
        _validate_opaque_sample_id(self.full_frame_sample_id, "full_frame_sample_id")
        if not _is_exact_int(self.source_width) or self.source_width <= 0:
            raise ValueError("source_width must be a positive integer")
        if not _is_exact_int(self.source_height) or self.source_height <= 0:
            raise ValueError("source_height must be a positive integer")
        for coord_name in ("norm_xmin", "norm_ymin", "norm_xmax", "norm_ymax"):
            val = getattr(self, coord_name)
            if not _is_finite_real(val) or not (0.0 <= float(val) <= 1.0):
                raise ValueError(f"{coord_name} must be finite and within [0.0, 1.0]")
        if not (float(self.norm_xmin) < float(self.norm_xmax)):
            raise ValueError("norm_xmin must be strictly less than norm_xmax")
        if not (float(self.norm_ymin) < float(self.norm_ymax)):
            raise ValueError("norm_ymin must be strictly less than norm_ymax")
        if not _is_finite_real(self.padding_ratio) or float(self.padding_ratio) < 0.0:
            raise ValueError("padding_ratio must be finite and >= 0.0")
        if not _is_exact_int(self.source_frame_pts):
            raise ValueError("source_frame_pts must be an exact integer")
        if not _is_exact_int(self.timebase_num) or self.timebase_num <= 0:
            raise ValueError("timebase_num must be a positive integer")
        if not _is_exact_int(self.timebase_den) or self.timebase_den <= 0:
            raise ValueError("timebase_den must be a positive integer")

    def pts_rational(self) -> Fraction:
        return pts_instant(self.source_frame_pts, self.timebase_num, self.timebase_den)

    def to_pixel_bounds(self) -> tuple[int, int, int, int]:
        """Inverse-map normalized ROI bounds back to source pixel (xmin, ymin, xmax, ymax)."""
        return (
            int(round(float(self.norm_xmin) * self.source_width)),
            int(round(float(self.norm_ymin) * self.source_height)),
            int(round(float(self.norm_xmax) * self.source_width)),
            int(round(float(self.norm_ymax) * self.source_height)),
        )


@dataclass(frozen=True)
class PoseObservation:
    """Auxiliary single-frame pose observation bound to a full-frame source sample."""

    full_frame_sample_id: str
    frame_pts: int
    pose_count: int
    detection_status: Literal["DETECTED", "NO_DETECTION", "OCCLUDED", "NOT_OBSERVED"]
    visibility_score: float | None
    roi_boxes: tuple[CropTransform, ...]
    performer_identity_established: bool = False
    absence_claim_permitted: bool = False

    def __post_init__(self) -> None:
        _validate_opaque_sample_id(self.full_frame_sample_id, "full_frame_sample_id")
        if not _is_exact_int(self.frame_pts):
            raise ValueError("frame_pts must be an exact integer")
        if not _is_exact_int(self.pose_count) or self.pose_count < 0:
            raise ValueError("pose_count must be a non-negative integer")
        if self.detection_status not in _DETECTION_STATUSES:
            raise ValueError(f"INVALID_DETECTION_STATUS:{self.detection_status!r}")
        if self.detection_status == "DETECTED" and self.pose_count < 1:
            raise ValueError("DETECTED status requires pose_count >= 1")
        if self.detection_status in {"NO_DETECTION", "NOT_OBSERVED"} and self.pose_count != 0:
            raise ValueError(
                f"{self.detection_status} status requires pose_count == 0"
            )
        if self.visibility_score is not None:
            if not _is_finite_real(self.visibility_score) or not (
                0.0 <= float(self.visibility_score) <= 1.0
            ):
                raise ValueError(
                    "visibility_score must be finite within [0.0, 1.0] or None"
                )
        if not isinstance(self.roi_boxes, tuple):
            raise ValueError("roi_boxes must be a tuple of CropTransform")
        for box in self.roi_boxes:
            if not isinstance(box, CropTransform):
                raise ValueError("roi_boxes entries must be CropTransform instances")
            if box.full_frame_sample_id != self.full_frame_sample_id:
                raise ValueError(
                    "ROI_PROVENANCE_MISMATCH: CropTransform.full_frame_sample_id must match PoseObservation"
                )
            if box.source_frame_pts != self.frame_pts:
                raise ValueError(
                    "ROI_PTS_MISMATCH: CropTransform.source_frame_pts must match PoseObservation.frame_pts"
                )
        if self.performer_identity_established is not False:
            raise ValueError(
                "PERFORMER_IDENTITY_NOT_ESTABLISHED: raw pose detection cannot establish performer identity"
            )
        if self.absence_claim_permitted is not False:
            raise ValueError(
                "ABSENCE_CLAIM_NOT_PERMITTED: zero/missed pose detection never proves absence"
            )


__all__ = [
    "CropTransform",
    "PoseObservation",
]
