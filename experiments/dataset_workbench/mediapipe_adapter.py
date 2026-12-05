"""Optional fail-closed MediaPipe 2D geometry advisory adapter for the Dataset Workbench.

Zero `mediapipe`, `torch`, or `transformers` imports at module load.
Always pins still-image coordinates to `frame_pts=0`, `timebase_num=1`, `timebase_den=1`
and enforces `performer_identity_established=False` and `absence_claim_permitted=False`.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sqlite3
from types import MappingProxyType
from typing import Any

import numpy as np

from eg2_research.mediapipe_boundary import CropTransform, PoseObservation
from gate0.identity import opaque_id

# MediaPipe Pose 33-landmark indices
_LEFT_SHOULDER = 11
_RIGHT_SHOULDER = 12
_LEFT_HIP = 23
_RIGHT_HIP = 24
_LEFT_KNEE = 25
_RIGHT_KNEE = 26
_LEFT_ANKLE = 27
_RIGHT_ANKLE = 28
_LOWER_BODY_INDICES: tuple[int, ...] = (25, 26, 27, 28, 29, 30, 31, 32)
_BORDER_CHECK_INDICES: tuple[int, ...] = (11, 12, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)


@dataclass(frozen=True)
class GeometryAdvisoryResult:
    """Advisory pose/geometry summary bound to a full-frame still asset."""

    asset_id: str
    pose_observation: PoseObservation
    advisory_flags: tuple[str, ...]
    lower_body_visibility: float | None
    knee_angles_deg: Mapping[str, float]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _clamp01(val: float) -> float:
    return min(1.0, max(0.0, val))


def _not_observed_result(
    asset_id: str,
    *,
    db: sqlite3.Connection | None = None,
) -> GeometryAdvisoryResult:
    obs = PoseObservation(
        full_frame_sample_id=asset_id,
        frame_pts=0,
        pose_count=0,
        detection_status="NOT_OBSERVED",
        visibility_score=None,
        roi_boxes=(),
        performer_identity_established=False,
        absence_claim_permitted=False,
    )
    res = GeometryAdvisoryResult(
        asset_id=asset_id,
        pose_observation=obs,
        advisory_flags=(),
        lower_body_visibility=None,
        knee_angles_deg=MappingProxyType({}),
    )
    if db is not None:
        persist_mediapipe_advisory(db, res)
    return res


def _knee_angle_deg(
    hip: tuple[float, float],
    knee: tuple[float, float],
    ankle: tuple[float, float],
    *,
    width: int,
    height: int,
) -> float | None:
    hx, hy = hip[0] * width, hip[1] * height
    kx, ky = knee[0] * width, knee[1] * height
    ax, ay = ankle[0] * width, ankle[1] * height
    v1x, v1y = hx - kx, hy - ky
    v2x, v2y = ax - kx, ay - ky
    n1 = math.hypot(v1x, v1y)
    n2 = math.hypot(v2x, v2y)
    if n1 <= 1e-6 or n2 <= 1e-6:
        return None
    cos_theta = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (n1 * n2)))
    return round(math.degrees(math.acos(cos_theta)), 2)


def _landmark_xy_vis(lm: Any) -> tuple[float, float, float | None]:
    x = float(getattr(lm, "x"))
    y = float(getattr(lm, "y"))
    raw_vis = getattr(lm, "visibility", None)
    vis: float | None = None
    if isinstance(raw_vis, (int, float)) and not isinstance(raw_vis, bool) and math.isfinite(raw_vis):
        vis = _clamp01(float(raw_vis))
    return x, y, vis


def _pose_to_crop_transform(
    pose: Sequence[Any],
    *,
    asset_id: str,
    width: int,
    height: int,
    padding_ratio: float = 0.15,
) -> CropTransform | None:
    xs: list[float] = []
    ys: list[float] = []
    for lm in pose:
        x, y, _ = _landmark_xy_vis(lm)
        if math.isfinite(x) and math.isfinite(y):
            xs.append(_clamp01(x))
            ys.append(_clamp01(y))
    if not xs or not ys:
        return None
    raw_xmin, raw_xmax = min(xs), max(xs)
    raw_ymin, raw_ymax = min(ys), max(ys)
    span_x = max(raw_xmax - raw_xmin, 1.0 / max(1, width))
    span_y = max(raw_ymax - raw_ymin, 1.0 / max(1, height))
    pad_x = span_x * padding_ratio
    pad_y = span_y * padding_ratio
    xmin = _clamp01(raw_xmin - pad_x)
    xmax = _clamp01(raw_xmax + pad_x)
    ymin = _clamp01(raw_ymin - pad_y)
    ymax = _clamp01(raw_ymax + pad_y)
    if xmin >= xmax:
        xmin = max(0.0, min(0.99, xmin))
        xmax = min(1.0, xmin + 0.01)
    if ymin >= ymax:
        ymin = max(0.0, min(0.99, ymin))
        ymax = min(1.0, ymin + 0.01)
    return CropTransform(
        full_frame_sample_id=asset_id,
        source_width=width,
        source_height=height,
        norm_xmin=xmin,
        norm_ymin=ymin,
        norm_xmax=xmax,
        norm_ymax=ymax,
        padding_ratio=padding_ratio,
        source_frame_pts=0,
        timebase_num=1,
        timebase_den=1,
    )


def persist_mediapipe_advisory(
    db: sqlite3.Connection,
    result: GeometryAdvisoryResult,
) -> str:
    """Persist a GeometryAdvisoryResult into the mediapipe_advisory table."""
    obs = result.pose_observation
    advisory_id = opaque_id(
        "mpa",
        {
            "asset_id": result.asset_id,
            "detection_status": obs.detection_status,
            "advisory_flags": list(result.advisory_flags),
            "lower_body_visibility": result.lower_body_visibility,
        },
    )
    pose_payload = {
        "full_frame_sample_id": obs.full_frame_sample_id,
        "frame_pts": obs.frame_pts,
        "timebase_num": 1,
        "timebase_den": 1,
        "pose_count": obs.pose_count,
        "detection_status": obs.detection_status,
        "visibility_score": obs.visibility_score,
        "performer_identity_established": obs.performer_identity_established,
        "absence_claim_permitted": obs.absence_claim_permitted,
        "roi_boxes": [
            {
                "norm_xmin": b.norm_xmin,
                "norm_ymin": b.norm_ymin,
                "norm_xmax": b.norm_xmax,
                "norm_ymax": b.norm_ymax,
                "padding_ratio": b.padding_ratio,
                "source_frame_pts": b.source_frame_pts,
                "timebase_num": b.timebase_num,
                "timebase_den": b.timebase_den,
            }
            for b in obs.roi_boxes
        ],
    }
    created_at = _utc_now_iso()
    savepoint = "wb_persist_mp"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint}")
    try:
        db.execute("DELETE FROM mediapipe_advisory WHERE asset_id = ?", (result.asset_id,))
        db.execute(
            """
            INSERT INTO mediapipe_advisory (
                advisory_id, asset_id, detection_status, advisory_flags_json,
                lower_body_visibility, knee_angles_json, pose_observation_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                advisory_id,
                result.asset_id,
                obs.detection_status,
                json.dumps(list(result.advisory_flags), sort_keys=True),
                result.lower_body_visibility,
                json.dumps(dict(result.knee_angles_deg), sort_keys=True),
                json.dumps(pose_payload, sort_keys=True),
                created_at,
            ),
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
        db.execute(f"RELEASE SAVEPOINT {savepoint}")
        raise
    return advisory_id


def run_optional_geometry_advisory(
    rgb: np.ndarray,
    *,
    asset_id: str,
    model_path: Path | None = None,
    frame_pts: int = 0,
    timebase_num: int = 1,
    timebase_den: int = 1,
    db: sqlite3.Connection | None = None,
) -> GeometryAdvisoryResult:
    """Run optional fail-closed MediaPipe geometry advisory on an RGB still image."""
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("asset_id must be a non-empty string")
    if type(frame_pts) is not int or frame_pts != 0:
        raise ValueError("STILL_IMAGE_PTS_PINNED_ZERO: frame_pts must be 0 for still images")
    if type(timebase_num) is not int or timebase_num != 1:
        raise ValueError("STILL_IMAGE_TIMEBASE_PINNED: timebase_num must be 1 for still images")
    if type(timebase_den) is not int or timebase_den != 1:
        raise ValueError("STILL_IMAGE_TIMEBASE_PINNED: timebase_den must be 1 for still images")
    if not isinstance(rgb, np.ndarray) or rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("rgb must be a 3D HxWx3 numpy array")
    height, width = int(rgb.shape[0]), int(rgb.shape[1])
    if height <= 0 or width <= 0:
        raise ValueError("rgb image dimensions must be positive")

    if model_path is None:
        return _not_observed_result(asset_id, db=db)

    resolved_model = Path(model_path)
    if not resolved_model.is_file():
        return _not_observed_result(asset_id, db=db)

    try:
        import mediapipe as mp  # noqa: PLC0415
    except ImportError:
        return _not_observed_result(asset_id, db=db)

    if mp is None:
        return _not_observed_result(asset_id, db=db)

    try:
        vision = mp.tasks.python.vision
        base_options = mp.tasks.python.BaseOptions(model_asset_path=str(resolved_model))
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
        )
        rgb_u8 = np.ascontiguousarray(rgb, dtype=np.uint8)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_u8)
        with vision.PoseLandmarker.create_from_options(options) as landmarker:
            detection_result = landmarker.detect(mp_image)
    except Exception:
        return _not_observed_result(asset_id, db=db)

    raw_poses = list(getattr(detection_result, "pose_landmarks", None) or ())
    if not raw_poses:
        obs = PoseObservation(
            full_frame_sample_id=asset_id,
            frame_pts=0,
            pose_count=0,
            detection_status="NO_DETECTION",
            visibility_score=None,
            roi_boxes=(),
            performer_identity_established=False,
            absence_claim_permitted=False,
        )
        res = GeometryAdvisoryResult(
            asset_id=asset_id,
            pose_observation=obs,
            advisory_flags=("ADVISORY_MEDIAPIPE_NO_DETECTION",),
            lower_body_visibility=None,
            knee_angles_deg=MappingProxyType({}),
        )
        if db is not None:
            persist_mediapipe_advisory(db, res)
        return res

    roi_boxes: list[CropTransform] = []
    for pose in raw_poses:
        crop = _pose_to_crop_transform(pose, asset_id=asset_id, width=width, height=height)
        if crop is not None:
            roi_boxes.append(crop)

    primary = list(raw_poses[0])
    all_vis: list[float] = []
    lower_vis: list[float] = []
    border_risk = False

    for idx, lm in enumerate(primary):
        x, y, vis = _landmark_xy_vis(lm)
        if vis is not None:
            all_vis.append(vis)
            if idx in _LOWER_BODY_INDICES:
                lower_vis.append(vis)
        if idx in _BORDER_CHECK_INDICES:
            if not math.isfinite(x) or not math.isfinite(y) or x <= 0.02 or x >= 0.98 or y <= 0.02 or y >= 0.98:
                border_risk = True

    overall_vis = round(sum(all_vis) / len(all_vis), 4) if all_vis else None
    lower_body_vis = (
        round(sum(lower_vis) / len(lower_vis), 4)
        if lower_vis
        else overall_vis
    )

    knee_angles: dict[str, float] = {}
    if len(primary) > _RIGHT_ANKLE:
        l_hip = _landmark_xy_vis(primary[_LEFT_HIP])[:2]
        l_knee = _landmark_xy_vis(primary[_LEFT_KNEE])[:2]
        l_ankle = _landmark_xy_vis(primary[_LEFT_ANKLE])[:2]
        l_ang = _knee_angle_deg(l_hip, l_knee, l_ankle, width=width, height=height)
        if l_ang is not None:
            knee_angles["left_knee_deg"] = l_ang

        r_hip = _landmark_xy_vis(primary[_RIGHT_HIP])[:2]
        r_knee = _landmark_xy_vis(primary[_RIGHT_KNEE])[:2]
        r_ankle = _landmark_xy_vis(primary[_RIGHT_ANKLE])[:2]
        r_ang = _knee_angle_deg(r_hip, r_knee, r_ankle, width=width, height=height)
        if r_ang is not None:
            knee_angles["right_knee_deg"] = r_ang

    flags: list[str] = []
    if lower_body_vis is not None and lower_body_vis < 0.50:
        flags.append("ADVISORY_LOW_FOOT_VISIBILITY")
    if border_risk:
        flags.append("ADVISORY_BORDER_CROP_RISK")
    if len(raw_poses) > 1:
        flags.append("ADVISORY_MULTI_PERSON_AMBIGUITY")

    is_occluded = (
        (lower_body_vis is not None and lower_body_vis < 0.30)
        or (overall_vis is not None and overall_vis < 0.30)
    )
    detection_status = "OCCLUDED" if is_occluded else "DETECTED"

    obs = PoseObservation(
        full_frame_sample_id=asset_id,
        frame_pts=0,
        pose_count=len(roi_boxes) if roi_boxes else len(raw_poses),
        detection_status=detection_status,  # type: ignore[arg-type]
        visibility_score=overall_vis,
        roi_boxes=tuple(roi_boxes),
        performer_identity_established=False,
        absence_claim_permitted=False,
    )
    res = GeometryAdvisoryResult(
        asset_id=asset_id,
        pose_observation=obs,
        advisory_flags=tuple(flags),
        lower_body_visibility=lower_body_vis,
        knee_angles_deg=MappingProxyType(knee_angles),
    )
    if db is not None:
        persist_mediapipe_advisory(db, res)
    return res


__all__ = [
    "GeometryAdvisoryResult",
    "persist_mediapipe_advisory",
    "run_optional_geometry_advisory",
]
