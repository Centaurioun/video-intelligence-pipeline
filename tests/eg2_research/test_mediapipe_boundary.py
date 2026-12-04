"""Acceptance tests for MediaPipe geometric/pose boundary without importing mediapipe."""
from __future__ import annotations

import sys
import unittest

from eg2_research.mediapipe_boundary import CropTransform, PoseObservation


class TestMediaPipeBoundary(unittest.TestCase):
    """Verify CropTransform bounds, full-frame provenance, and PoseObservation safety guards."""

    def test_mediapipe_not_imported_at_module_level(self) -> None:
        self.assertNotIn("mediapipe", sys.modules)

    def test_crop_transform_bounds_and_full_frame_id(self) -> None:
        crop = CropTransform(
            full_frame_sample_id="smp-frame-001",
            source_width=1920,
            source_height=1080,
            norm_xmin=0.1,
            norm_ymin=0.2,
            norm_xmax=0.6,
            norm_ymax=0.9,
            padding_ratio=0.15,
            source_frame_pts=9000,
            timebase_num=1,
            timebase_den=30,
        )
        self.assertEqual(crop.full_frame_sample_id, "smp-frame-001")

        # Out-of-[0, 1] bounds rejected
        for bad_coords in (
            (-0.01, 0.2, 0.5, 0.8),
            (0.1, 0.2, 1.05, 0.8),
            (0.5, 0.2, 0.5, 0.8),
            (0.6, 0.2, 0.4, 0.8),
            (0.1, 0.7, 0.5, 0.3),
        ):
            with self.assertRaises(ValueError):
                CropTransform(
                    full_frame_sample_id="smp-frame-001",
                    source_width=1920,
                    source_height=1080,
                    norm_xmin=bad_coords[0],
                    norm_ymin=bad_coords[1],
                    norm_xmax=bad_coords[2],
                    norm_ymax=bad_coords[3],
                    padding_ratio=0.1,
                    source_frame_pts=9000,
                    timebase_num=1,
                    timebase_den=30,
                )

        # Empty or path-like full_frame_sample_id rejected
        for bad_id in ("", "dir/smp-1"):
            with self.assertRaises(ValueError):
                CropTransform(
                    full_frame_sample_id=bad_id,
                    source_width=1920,
                    source_height=1080,
                    norm_xmin=0.1,
                    norm_ymin=0.1,
                    norm_xmax=0.5,
                    norm_ymax=0.5,
                    padding_ratio=0.1,
                    source_frame_pts=0,
                    timebase_num=1,
                    timebase_den=30,
                )

    def test_pose_observation_no_detection_cannot_claim_absence_or_identity(self) -> None:
        obs = PoseObservation(
            full_frame_sample_id="smp-frame-001",
            frame_pts=9000,
            pose_count=0,
            detection_status="NO_DETECTION",
            visibility_score=0.0,
            roi_boxes=(),
        )
        self.assertFalse(obs.absence_claim_permitted)
        self.assertFalse(obs.performer_identity_established)

        # Attempting to claim absence must fail closed with ValueError
        with self.assertRaises(ValueError):
            PoseObservation(
                full_frame_sample_id="smp-frame-001",
                frame_pts=9000,
                pose_count=0,
                detection_status="NO_DETECTION",
                visibility_score=None,
                roi_boxes=(),
                absence_claim_permitted=True,
            )

        # Single-frame detection cannot establish persistent performer identity
        crop = CropTransform(
            full_frame_sample_id="smp-frame-001",
            source_width=1920,
            source_height=1080,
            norm_xmin=0.2,
            norm_ymin=0.1,
            norm_xmax=0.5,
            norm_ymax=0.9,
            padding_ratio=0.1,
            source_frame_pts=9000,
            timebase_num=1,
            timebase_den=30,
        )
        with self.assertRaises(ValueError):
            PoseObservation(
                full_frame_sample_id="smp-frame-001",
                frame_pts=9000,
                pose_count=1,
                detection_status="DETECTED",
                visibility_score=0.92,
                roi_boxes=(crop,),
                performer_identity_established=True,
            )

    def test_pose_observation_rejects_mismatched_roi_full_frame_id(self) -> None:
        mismatched_crop = CropTransform(
            full_frame_sample_id="smp-other-frame",
            source_width=1920,
            source_height=1080,
            norm_xmin=0.1,
            norm_ymin=0.1,
            norm_xmax=0.5,
            norm_ymax=0.5,
            padding_ratio=0.1,
            source_frame_pts=0,
            timebase_num=1,
            timebase_den=30,
        )
        with self.assertRaises(ValueError):
            PoseObservation(
                full_frame_sample_id="smp-frame-001",
                frame_pts=0,
                pose_count=1,
                detection_status="DETECTED",
                visibility_score=0.8,
                roi_boxes=(mismatched_crop,),
            )


if __name__ == "__main__":
    unittest.main()
