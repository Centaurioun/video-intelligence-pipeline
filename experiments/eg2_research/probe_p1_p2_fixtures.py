"""Deterministic synthetic fixtures and pre-frozen blinded CropTransform ROI manifest
for Probes P1 (O09 Multimodal Conditioning) and P2 (O05/O11 Matched Pose/Bg & ROI).

Module-level imports are strictly Python stdlib + NumPy + local pure-Python
eg2_research/gate1 modules (zero torch, transformers, PIL, cv2, or mediapipe).
Zero hardcoded user-home path literals.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.lane_b_fixtures import (
    FRAME_HEIGHT,
    FRAME_WIDTH,
    SyntheticImageAsset,
    SyntheticVideoAsset,
    _encode_video_container,
    _paint_background,
    _render_template_frame,
    _sha256_file,
    _write_rgb_png,
    decode_video_frames_by_pts,
    load_rgb_image_array,
    probe_video_pts_manifest,
)
from eg2_research.mediapipe_boundary import CropTransform
from eg2_research.provenance import TemporalCoordinate, hash_ordered_frames
from gate1.canonical_json import sha256_digest

PROBE_P1_P2_SEED: int = 20261205
P1_P2_FRAME_COUNT: int = 16
P2_ROI_PADDING_RATIO: float = 0.15
NEUTRAL_SILHOUETTE_GRAY: tuple[int, int, int] = (148, 148, 148)

MEDIAPIPE_ACCURACY_NOTE: str = (
    "Synthetic/manual CropTransform ROI rectangles test EG2 ROI representation sensitivity ONLY "
    "and do NOT test, measure, or imply MediaPipe Pose Landmarker detector accuracy."
)


@dataclass(frozen=True)
class P1FixtureManifest:
    """Deterministic Probe P1 fixture set (2 images + 4 16f CFR videos = 6 assets)."""

    seed: int
    fixtures_dir: Path
    images: tuple[SyntheticImageAsset, ...]
    videos: tuple[SyntheticVideoAsset, ...]
    manifest_digest: str

    @property
    def total_assets(self) -> int:
        return len(self.images) + len(self.videos)

    def all_asset_ids(self) -> tuple[str, ...]:
        return tuple(im.asset_id for im in self.images) + tuple(
            vd.asset_id for vd in self.videos
        )


@dataclass(frozen=True)
class P2FixtureManifest:
    """Deterministic Probe P2 color- & container-neutralized fixture set (4 images + 6 videos = 10 assets)."""

    seed: int
    fixtures_dir: Path
    images: tuple[SyntheticImageAsset, ...]
    videos: tuple[SyntheticVideoAsset, ...]
    silhouette_rgb: tuple[int, int, int]
    tight_bounds_by_template: Mapping[str, tuple[int, int, int, int]]
    manifest_digest: str

    @property
    def total_assets(self) -> int:
        return len(self.images) + len(self.videos)

    def all_asset_ids(self) -> tuple[str, ...]:
        return tuple(im.asset_id for im in self.images) + tuple(
            vd.asset_id for vd in self.videos
        )


def _mask_circle(
    mask: np.ndarray, cx: float, cy: float, radius: float
) -> None:
    h, w = mask.shape
    yy, xx = np.ogrid[:h, :w]
    mask |= (xx - cx) ** 2 + (yy - cy) ** 2 <= radius ** 2


def _mask_segment(
    mask: np.ndarray,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    thickness: float,
) -> None:
    h, w = mask.shape
    yy, xx = np.mgrid[0:h, 0:w]
    dx = x1 - x0
    dy = y1 - y0
    denom = dx * dx + dy * dy
    if denom <= 1e-9:
        dist2 = (xx - x0) ** 2 + (yy - y0) ** 2
    else:
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / denom, 0.0, 1.0)
        proj_x = x0 + t * dx
        proj_y = y0 + t * dy
        dist2 = (xx - proj_x) ** 2 + (yy - proj_y) ** 2
    mask |= dist2 <= (thickness * 0.5) ** 2


def _silhouette_mask_for_template(
    template_id: str,
    width: int = FRAME_WIDTH,
    height: int = FRAME_HEIGHT,
) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Build exact boolean silhouette mask and tight pixel bounds (xmin, ymin, xmax, ymax)."""
    mask = np.zeros((height, width), dtype=bool)
    if template_id == "arabesque_neutral":
        _mask_circle(mask, 96, 56, 12)
        _mask_segment(mask, 96, 68, 96, 124, 16)
        _mask_segment(mask, 96, 124, 96, 184, 12)
        _mask_segment(mask, 96, 114, 192, 114, 12)
        _mask_segment(mask, 96, 82, 52, 74, 8)
    elif template_id == "attitude_neutral":
        _mask_circle(mask, 96, 56, 12)
        _mask_segment(mask, 96, 68, 96, 124, 16)
        _mask_segment(mask, 96, 124, 96, 184, 12)
        _mask_segment(mask, 96, 114, 148, 122, 12)
        _mask_segment(mask, 148, 122, 162, 72, 11)
        _mask_segment(mask, 96, 82, 58, 68, 8)
    else:
        raise ValueError(f"Unknown P2 neutral template_id: {template_id!r}")

    ys, xs = np.where(mask)
    if ys.size == 0 or xs.size == 0:
        raise RuntimeError(f"Empty silhouette mask for {template_id!r}")
    tight_bounds = (
        int(xs.min()),
        int(ys.min()),
        int(xs.max()) + 1,
        int(ys.max()) + 1,
    )
    return mask, tight_bounds


def render_neutral_pose_frame(
    template_id: str,
    background_id: str,
    *,
    seed: int = PROBE_P1_P2_SEED,
) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Render an achromatic luminance-matched neutral gray silhouette on studio_light or stage_dark."""
    canvas = _paint_background(background_id, width=FRAME_WIDTH, height=FRAME_HEIGHT)
    mask, tight_bounds = _silhouette_mask_for_template(
        template_id, width=FRAME_WIDTH, height=FRAME_HEIGHT
    )
    canvas[mask] = NEUTRAL_SILHOUETTE_GRAY
    tag = hashlib.sha256(f"{seed}:{template_id}:{background_id}".encode("utf-8")).digest()
    canvas[4:8, 4:8, 0] = (int(canvas[4, 4, 0]) ^ tag[0]) & 0xFF
    return canvas, tight_bounds


def _padded_norm_box(
    tight_bounds: tuple[int, int, int, int],
    *,
    width: int = FRAME_WIDTH,
    height: int = FRAME_HEIGHT,
    padding_ratio: float = P2_ROI_PADDING_RATIO,
) -> tuple[float, float, float, float]:
    xmin, ymin, xmax, ymax = tight_bounds
    bw = float(xmax - xmin)
    bh = float(ymax - ymin)
    pad_x = float(padding_ratio) * bw
    pad_y = float(padding_ratio) * bh
    norm_xmin = max(0.0, (float(xmin) - pad_x) / float(width))
    norm_ymin = max(0.0, (float(ymin) - pad_y) / float(height))
    norm_xmax = min(1.0, (float(xmax) + pad_x) / float(width))
    norm_ymax = min(1.0, (float(ymax) + pad_y) / float(height))
    return (
        round(norm_xmin, 6),
        round(norm_ymin, 6),
        round(norm_xmax, 6),
        round(norm_ymax, 6),
    )


def _build_16f_video_asset(
    *,
    vid_dir: Path,
    asset_id: str,
    concept_id: str,
    template_id: str,
    background_id: str,
    motion_kind: str,
    container_mode: str,
    description: str,
    frames: Sequence[np.ndarray],
) -> SyntheticVideoAsset:
    frame_list = [np.ascontiguousarray(f, dtype=np.uint8) for f in frames]
    frames_sha = hash_ordered_frames(frame_list)
    ext = "mkv" if container_mode == "vfr_mkv" else "mp4"
    out_path = vid_dir / f"{asset_id}.{ext}"
    _encode_video_container(frame_list, out_path, container_mode=container_mode)
    src_sha = _sha256_file(out_path)
    pts_manifest = probe_video_pts_manifest(out_path, source_sha256=src_sha)
    all_pts = [int(r["pts"]) for r in pts_manifest["frame_records"]]
    if len(all_pts) != len(frame_list):
        raise RuntimeError(
            f"Encoded video {asset_id} frame count {len(all_pts)} != {len(frame_list)}"
        )
    tb = Fraction(pts_manifest["time_base"])
    selected_pts = tuple(all_pts)
    t_coord = TemporalCoordinate(
        stream_index=int(pts_manifest["stream_index"]),
        timebase_num=tb.numerator,
        timebase_den=tb.denominator,
        start_pts=int(pts_manifest["first_pts"]),
        end_pts_exclusive=int(pts_manifest["coverage_end_pts"]),
        selected_frame_pts=selected_pts,
        allow_duplicate_pts=False,
        time_domain="SOURCE_PTS",
    )
    return SyntheticVideoAsset(
        asset_id=asset_id,
        concept_id=concept_id,
        template_id=template_id,
        background_id=background_id,
        motion_kind=motion_kind,
        container_mode=container_mode,
        description=description,
        file_path=out_path,
        source_sha256=src_sha,
        source_frames_sha256=frames_sha,
        frame_count=len(all_pts),
        pts_manifest=pts_manifest,
        temporal_coordinate=t_coord,
    )


def generate_p1_fixtures(
    fixtures_dir: Path,
    *,
    seed: int = PROBE_P1_P2_SEED,
) -> P1FixtureManifest:
    """Generate 6 deterministic P1 assets (2 images + 4 16f CFR MP4 videos)."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an exact integer")
    root = Path(fixtures_dir)
    img_dir = root / "p1_images"
    vid_dir = root / "p1_videos"
    img_dir.mkdir(parents=True, exist_ok=True)
    vid_dir.mkdir(parents=True, exist_ok=True)

    image_specs = (
        (
            "p1_img_arabesque_studio",
            "arabesque",
            "right_extended_silhouette_pose",
            "studio_light",
            "P1 synthetic arabesque silhouette on bright studio background",
        ),
        (
            "p1_img_arabesque_stage",
            "arabesque",
            "right_extended_silhouette_pose",
            "stage_dark",
            "P1 synthetic arabesque silhouette on dark stage background",
        ),
    )
    images: list[SyntheticImageAsset] = []
    for asset_id, concept_id, template_id, bg_id, desc in image_specs:
        rgb = _render_template_frame(template_id, bg_id, progress=0.0, seed=seed)
        out_path = img_dir / f"{asset_id}.png"
        _write_rgb_png(out_path, rgb)
        images.append(
            SyntheticImageAsset(
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                description=desc,
                file_path=out_path,
                source_sha256=_sha256_file(out_path),
                pixels_sha256=hash_ordered_frames([rgb]),
                width=FRAME_WIDTH,
                height=FRAME_HEIGHT,
            )
        )

    video_specs = (
        (
            "p1_vid_arabesque_studio_cfr",
            "arabesque",
            "right_extended_silhouette_pose",
            "studio_light",
            "P1 synthetic arabesque studio 16f CFR",
        ),
        (
            "p1_vid_arabesque_stage_cfr",
            "arabesque",
            "right_extended_silhouette_pose",
            "stage_dark",
            "P1 synthetic arabesque dark stage 16f CFR",
        ),
        (
            "p1_vid_attitude_studio_cfr",
            "attitude_derriere",
            "bent_rear_silhouette_pose",
            "studio_light",
            "P1 synthetic attitude studio 16f CFR",
        ),
        (
            "p1_vid_retire_stage_cfr",
            "retire",
            "retire_silhouette",
            "stage_dark",
            "P1 synthetic retire dark stage 16f CFR",
        ),
    )
    videos: list[SyntheticVideoAsset] = []
    for asset_id, concept_id, template_id, bg_id, desc in video_specs:
        frames = [
            _render_template_frame(
                template_id,
                bg_id,
                progress=idx / max(1, P1_P2_FRAME_COUNT - 1),
                seed=seed,
            )
            for idx in range(P1_P2_FRAME_COUNT)
        ]
        videos.append(
            _build_16f_video_asset(
                vid_dir=vid_dir,
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                motion_kind="static_pose",
                container_mode="cfr_30_mp4",
                description=desc,
                frames=frames,
            )
        )

    digest = sha256_digest(
        {
            "seed": seed,
            "images": [
                {
                    "asset_id": im.asset_id,
                    "pixels_sha256": im.pixels_sha256,
                    "source_sha256": im.source_sha256,
                }
                for im in images
            ],
            "videos": [
                {
                    "asset_id": vd.asset_id,
                    "source_frames_sha256": vd.source_frames_sha256,
                    "time_base": vd.pts_manifest["time_base"],
                    "pts_sequence": [r["pts"] for r in vd.pts_manifest["frame_records"]],
                }
                for vd in videos
            ],
        }
    )
    return P1FixtureManifest(
        seed=seed,
        fixtures_dir=root,
        images=tuple(images),
        videos=tuple(videos),
        manifest_digest=digest,
    )


def generate_p2_fixtures(
    fixtures_dir: Path,
    *,
    seed: int = PROBE_P1_P2_SEED,
) -> P2FixtureManifest:
    """Generate 10 deterministic color- & container-neutralized P2 assets (4 images + 6 videos)."""
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an exact integer")
    root = Path(fixtures_dir)
    img_dir = root / "p2_images"
    vid_dir = root / "p2_videos"
    img_dir.mkdir(parents=True, exist_ok=True)
    vid_dir.mkdir(parents=True, exist_ok=True)

    tight_bounds_by_template: dict[str, tuple[int, int, int, int]] = {}
    for tpl in ("arabesque_neutral", "attitude_neutral"):
        _, tb_rect = _silhouette_mask_for_template(tpl)
        tight_bounds_by_template[tpl] = tb_rect

    image_specs = (
        (
            "p2_img_arabesque_studio",
            "arabesque",
            "arabesque_neutral",
            "studio_light",
            "P2 color-neutralized arabesque silhouette on bright studio",
        ),
        (
            "p2_img_arabesque_stage",
            "arabesque",
            "arabesque_neutral",
            "stage_dark",
            "P2 color-neutralized arabesque silhouette on dark stage",
        ),
        (
            "p2_img_attitude_studio",
            "attitude_derriere",
            "attitude_neutral",
            "studio_light",
            "P2 color-neutralized attitude silhouette on bright studio",
        ),
        (
            "p2_img_attitude_stage",
            "attitude_derriere",
            "attitude_neutral",
            "stage_dark",
            "P2 color-neutralized attitude silhouette on dark stage",
        ),
    )
    images: list[SyntheticImageAsset] = []
    for asset_id, concept_id, template_id, bg_id, desc in image_specs:
        rgb, _ = render_neutral_pose_frame(template_id, bg_id, seed=seed)
        out_path = img_dir / f"{asset_id}.png"
        _write_rgb_png(out_path, rgb)
        images.append(
            SyntheticImageAsset(
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                description=desc,
                file_path=out_path,
                source_sha256=_sha256_file(out_path),
                pixels_sha256=hash_ordered_frames([rgb]),
                width=FRAME_WIDTH,
                height=FRAME_HEIGHT,
            )
        )

    video_specs = (
        (
            "p2_vid_arabesque_studio_cfr",
            "arabesque",
            "arabesque_neutral",
            "studio_light",
            "cfr_30_mp4",
            "P2 color-neutralized arabesque studio 16f CFR",
        ),
        (
            "p2_vid_arabesque_stage_cfr",
            "arabesque",
            "arabesque_neutral",
            "stage_dark",
            "cfr_30_mp4",
            "P2 color-neutralized arabesque stage 16f CFR",
        ),
        (
            "p2_vid_attitude_studio_cfr",
            "attitude_derriere",
            "attitude_neutral",
            "studio_light",
            "cfr_30_mp4",
            "P2 color-neutralized attitude studio 16f CFR",
        ),
        (
            "p2_vid_attitude_stage_cfr",
            "attitude_derriere",
            "attitude_neutral",
            "stage_dark",
            "cfr_30_mp4",
            "P2 color-neutralized attitude stage 16f CFR",
        ),
        (
            "p2_vid_arabesque_stage_vfr",
            "arabesque",
            "arabesque_neutral",
            "stage_dark",
            "vfr_mkv",
            "P2 color-neutralized arabesque stage 16f VFR MKV container control",
        ),
        (
            "p2_vid_attitude_stage_vfr",
            "attitude_derriere",
            "attitude_neutral",
            "stage_dark",
            "vfr_mkv",
            "P2 color-neutralized attitude stage 16f VFR MKV container control",
        ),
    )

    frame_cache: dict[tuple[str, str], list[np.ndarray]] = {}
    videos: list[SyntheticVideoAsset] = []
    for asset_id, concept_id, template_id, bg_id, container_mode, desc in video_specs:
        key = (template_id, bg_id)
        if key not in frame_cache:
            base_frame, _ = render_neutral_pose_frame(template_id, bg_id, seed=seed)
            frame_cache[key] = [base_frame.copy() for _ in range(P1_P2_FRAME_COUNT)]
        videos.append(
            _build_16f_video_asset(
                vid_dir=vid_dir,
                asset_id=asset_id,
                concept_id=concept_id,
                template_id=template_id,
                background_id=bg_id,
                motion_kind="static_pose",
                container_mode=container_mode,
                description=desc,
                frames=frame_cache[key],
            )
        )

    digest = sha256_digest(
        {
            "seed": seed,
            "silhouette_rgb": list(NEUTRAL_SILHOUETTE_GRAY),
            "images": [
                {
                    "asset_id": im.asset_id,
                    "pixels_sha256": im.pixels_sha256,
                    "source_sha256": im.source_sha256,
                }
                for im in images
            ],
            "videos": [
                {
                    "asset_id": vd.asset_id,
                    "source_frames_sha256": vd.source_frames_sha256,
                    "time_base": vd.pts_manifest["time_base"],
                    "pts_sequence": [r["pts"] for r in vd.pts_manifest["frame_records"]],
                }
                for vd in videos
            ],
        }
    )
    return P2FixtureManifest(
        seed=seed,
        fixtures_dir=root,
        images=tuple(images),
        videos=tuple(videos),
        silhouette_rgb=NEUTRAL_SILHOUETTE_GRAY,
        tight_bounds_by_template=tight_bounds_by_template,
        manifest_digest=digest,
    )


def _crop_transform_to_record(ct: CropTransform) -> dict[str, Any]:
    d = asdict(ct)
    d["time_domain"] = "SOURCE_PTS"
    d["pixel_bounds"] = list(ct.to_pixel_bounds())
    return d


def build_and_freeze_p2_roi_manifest(
    p2_manifest: P2FixtureManifest,
    output_path: Path,
) -> tuple[dict[str, Any], str]:
    """Build, serialize, and SHA-256 hash blinded CropTransform manifest BEFORE model load/scoring."""
    entries_by_asset: dict[str, list[dict[str, Any]]] = {}

    for im in p2_manifest.images:
        tight = p2_manifest.tight_bounds_by_template[im.template_id]
        n_xmin, n_ymin, n_xmax, n_ymax = _padded_norm_box(
            tight, width=im.width, height=im.height, padding_ratio=P2_ROI_PADDING_RATIO
        )
        ct = CropTransform(
            full_frame_sample_id=im.asset_id,
            source_width=im.width,
            source_height=im.height,
            norm_xmin=n_xmin,
            norm_ymin=n_ymin,
            norm_xmax=n_xmax,
            norm_ymax=n_ymax,
            padding_ratio=P2_ROI_PADDING_RATIO,
            source_frame_pts=0,
            timebase_num=1,
            timebase_den=1,
        )
        entries_by_asset[im.asset_id] = [_crop_transform_to_record(ct)]

    for vd in p2_manifest.videos:
        tight = p2_manifest.tight_bounds_by_template[vd.template_id]
        n_xmin, n_ymin, n_xmax, n_ymax = _padded_norm_box(
            tight,
            width=FRAME_WIDTH,
            height=FRAME_HEIGHT,
            padding_ratio=P2_ROI_PADDING_RATIO,
        )
        tc = vd.temporal_coordinate
        per_frame_entries: list[dict[str, Any]] = []
        for pts in tc.selected_frame_pts:
            ct = CropTransform(
                full_frame_sample_id=vd.asset_id,
                source_width=FRAME_WIDTH,
                source_height=FRAME_HEIGHT,
                norm_xmin=n_xmin,
                norm_ymin=n_ymin,
                norm_xmax=n_xmax,
                norm_ymax=n_ymax,
                padding_ratio=P2_ROI_PADDING_RATIO,
                source_frame_pts=int(pts),
                timebase_num=tc.timebase_num,
                timebase_den=tc.timebase_den,
            )
            per_frame_entries.append(_crop_transform_to_record(ct))
        entries_by_asset[vd.asset_id] = per_frame_entries

    manifest_payload = {
        "schema_version": 1,
        "seed": p2_manifest.seed,
        "p2_fixture_manifest_digest": p2_manifest.manifest_digest,
        "padding_ratio": P2_ROI_PADDING_RATIO,
        "time_domain": "SOURCE_PTS",
        "blinded_pre_freeze": True,
        "performer_identity_established": False,
        "absence_claim_permitted": False,
        "mediapipe_detector_accuracy_tested": False,
        "mediapipe_accuracy_note": MEDIAPIPE_ACCURACY_NOTE,
        "entries_by_asset": entries_by_asset,
    }
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(manifest_payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    roi_manifest_sha256 = _sha256_file(out)
    return manifest_payload, roi_manifest_sha256


def verify_roi_manifest_unchanged(manifest_path: Path, expected_sha256: str) -> str:
    """Fail closed if roi_manifest.json changed after pre-run freeze."""
    actual = _sha256_file(Path(manifest_path))
    if actual != expected_sha256:
        raise RuntimeError(
            f"ROI_MANIFEST_MUTATED_POST_FREEZE:{actual}!={expected_sha256}"
        )
    return actual


def crop_array_with_transform(frame: np.ndarray, record: Mapping[str, Any]) -> np.ndarray:
    """Crop an RGB frame array using CropTransform.to_pixel_bounds() without re-decoding."""
    ct = CropTransform(
        full_frame_sample_id=str(record["full_frame_sample_id"]),
        source_width=int(record["source_width"]),
        source_height=int(record["source_height"]),
        norm_xmin=float(record["norm_xmin"]),
        norm_ymin=float(record["norm_ymin"]),
        norm_xmax=float(record["norm_xmax"]),
        norm_ymax=float(record["norm_ymax"]),
        padding_ratio=float(record["padding_ratio"]),
        source_frame_pts=int(record["source_frame_pts"]),
        timebase_num=int(record["timebase_num"]),
        timebase_den=int(record["timebase_den"]),
    )
    xmin, ymin, xmax, ymax = ct.to_pixel_bounds()
    arr = np.ascontiguousarray(frame, dtype=np.uint8)
    return np.ascontiguousarray(arr[ymin:ymax, xmin:xmax, :], dtype=np.uint8)


__all__ = [
    "MEDIAPIPE_ACCURACY_NOTE",
    "NEUTRAL_SILHOUETTE_GRAY",
    "P1FixtureManifest",
    "P1_P2_FRAME_COUNT",
    "P2FixtureManifest",
    "P2_ROI_PADDING_RATIO",
    "PROBE_P1_P2_SEED",
    "build_and_freeze_p2_roi_manifest",
    "crop_array_with_transform",
    "decode_video_frames_by_pts",
    "generate_p1_fixtures",
    "generate_p2_fixtures",
    "load_rgb_image_array",
    "render_neutral_pose_frame",
    "verify_roi_manifest_unchanged",
]
