"""Acceptance tests for source-native PTS provenance, semantic spaces, and manifests."""
from __future__ import annotations

from fractions import Fraction
import unittest

from eg2_research.provenance import (
    DEFAULT_EG2_PROFILES,
    ExperimentManifest,
    SpaceIsolationError,
    TemporalCoordinate,
    assert_query_candidate_compatible,
    assert_space_isolated,
    build_eg2_space,
    validate_pts_manifest,
)


class TestTemporalCoordinate(unittest.TestCase):
    """Verify exact integer PTS, rational timebases, and duplicate-PTS fail-closed rules."""

    def test_valid_cfr_and_vfr_rational_coordinates(self) -> None:
        cfr = TemporalCoordinate(
            stream_index=0,
            timebase_num=1,
            timebase_den=90000,
            start_pts=90000,
            end_pts_exclusive=180000,
            selected_frame_pts=(90000, 120000, 150000),
            time_domain="SOURCE_PTS",
        )
        self.assertEqual(cfr.pts_rational_start(), Fraction(1, 1))
        self.assertEqual(cfr.pts_rational_end(), Fraction(2, 1))

        vfr = TemporalCoordinate(
            stream_index=0,
            timebase_num=1001,
            timebase_den=30000,
            start_pts=30,
            end_pts_exclusive=90,
            selected_frame_pts=(30, 45, 60),
            time_domain="SOURCE_PTS",
        )
        self.assertEqual(vfr.pts_rational_start(), Fraction(30030, 30000))
        self.assertEqual(vfr.pts_rational_end(), Fraction(90090, 30000))

    def test_rejects_bool_or_float_pts_and_invalid_bounds(self) -> None:
        for bad_start in (True, False, 1.5):
            with self.assertRaises((TypeError, ValueError)):
                TemporalCoordinate(
                    stream_index=0,
                    timebase_num=1,
                    timebase_den=30,
                    start_pts=bad_start,  # type: ignore[arg-type]
                    end_pts_exclusive=30,
                    selected_frame_pts=(10,),
                    time_domain="SOURCE_PTS",
                )

        with self.assertRaises((TypeError, ValueError)):
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=0,
                end_pts_exclusive=30.0,  # type: ignore[arg-type]
                selected_frame_pts=(0, 10),
                time_domain="SOURCE_PTS",
            )

        with self.assertRaises((TypeError, ValueError)):
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=0,
                end_pts_exclusive=30,
                selected_frame_pts=(0, 10.0),  # type: ignore[arg-type]
                time_domain="SOURCE_PTS",
            )

        with self.assertRaises(ValueError):
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=30,
                end_pts_exclusive=30,
                selected_frame_pts=(),
                time_domain="SOURCE_PTS",
            )

        with self.assertRaises(ValueError):
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=0,
                end_pts_exclusive=30,
                selected_frame_pts=(0, 30),  # end is exclusive
                time_domain="SOURCE_PTS",
            )

        with self.assertRaises(ValueError):
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=0,
                end_pts_exclusive=30,
                selected_frame_pts=(0, 10),
                time_domain="INVALID_TIME_DOMAIN",
            )

    def test_duplicate_pts_rejected_by_default_and_allowed_when_opted_in(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            TemporalCoordinate(
                stream_index=0,
                timebase_num=1,
                timebase_den=30,
                start_pts=0,
                end_pts_exclusive=30,
                selected_frame_pts=(5, 5, 10),
                allow_duplicate_pts=False,
                time_domain="SOURCE_PTS",
            )
        self.assertIn("DUPLICATE_PTS_AMBIGUOUS", str(ctx.exception))

        allowed = TemporalCoordinate(
            stream_index=0,
            timebase_num=1,
            timebase_den=30,
            start_pts=0,
            end_pts_exclusive=30,
            selected_frame_pts=(5, 5, 10),
            allow_duplicate_pts=True,
            time_domain="SOURCE_PTS",
        )
        self.assertEqual(allowed.selected_frame_pts, (5, 5, 10))


class TestProfilesSpacesAndManifests(unittest.TestCase):
    """Verify EG2 profiles, semantic-space isolation, and PTS manifest validation."""

    def test_default_eg2_profiles_match_spec(self) -> None:
        self.assertEqual(set(DEFAULT_EG2_PROFILES.keys()), {"FINE", "ACTION", "CONTEXT"})
        self.assertEqual(DEFAULT_EG2_PROFILES["FINE"].requested_frames, 32)
        self.assertEqual(DEFAULT_EG2_PROFILES["ACTION"].requested_frames, 40)
        self.assertEqual(DEFAULT_EG2_PROFILES["CONTEXT"].requested_frames, 32)
        for profile in DEFAULT_EG2_PROFILES.values():
            self.assertEqual(profile.vision_tokens_per_frame, 140)
            self.assertIsInstance(profile.segment_seconds, Fraction)
            self.assertIsInstance(profile.stride_seconds, Fraction)

    def test_space_isolation_and_query_candidate_compatibility(self) -> None:
        common = dict(
            model_identity="google/embeddinggemma-2",
            frozen_revision="rev-001",
            weights_sha256="a" * 64,
            processor_digest="b" * 64,
            image_preprocessing_digest="c" * 64,
            text_preprocessing_contract="padding=max_length",
            embedding_dim=768,
            dtype="float32",
            normalization="l2",
        )
        baseline = build_eg2_space(**common, arm_id="B0", space_role="baseline_frozen")
        adapted_same = build_eg2_space(**common, arm_id="FT0", space_role="adapted_isolated")
        with self.assertRaises(SpaceIsolationError):
            assert_space_isolated(baseline, adapted_same)

        adapted_distinct = build_eg2_space(
            **{**common, "weights_sha256": "d" * 64},
            arm_id="FT0",
            space_role="adapted_isolated",
            base_space_id=baseline.space_id,
            checkpoint_sha256="e" * 64,
        )
        assert_space_isolated(baseline, adapted_distinct)

        assert_query_candidate_compatible(baseline.space_id, baseline.space_id)
        with self.assertRaises(SpaceIsolationError):
            assert_query_candidate_compatible(baseline.space_id, adapted_distinct.space_id)

    def test_experiment_manifest_synthetic_status_and_digest_determinism(self) -> None:
        kwargs = dict(
            manifest_id="man-001",
            run_id="run-001",
            arm_id="B0",
            space_id="space-001",
            profile_id="ACTION",
            code_sha256="1" * 64,
            dataset_digest="2" * 64,
            split_digest="3" * 64,
            synthetic_only=True,
            execution_status="SYNTHETIC_ONLY",
            evidence_class=None,
            temporal_coordinates_verified=True,
            negative_results_preserved=True,
        )
        m1 = ExperimentManifest(**kwargs)
        m2 = ExperimentManifest(**kwargs)
        self.assertEqual(m1.r3_1_reconciliation_status, "PENDING_OWNER_R3_1_DOCS")
        self.assertEqual(m1.config_digest, m2.config_digest)
        self.assertEqual(len(m1.config_digest), 64)

    def test_validate_pts_manifest_accepts_valid_and_rejects_violations(self) -> None:
        valid = {
            "schema_version": 1,
            "source_sha256": "a" * 64,
            "video_stream_selector": "v:0",
            "stream_index": 0,
            "first_pts": 0,
            "width": 1920,
            "height": 1080,
            "time_base": "1/30",
            "duration": "2/1",
            "coverage_seconds": "2/1",
            "complete": True,
            "coverage_end_pts": 60,
            "frame_records": [
                {"pts": 0, "ffprobe_ordinal": 0, "presentation_ordinal": 0},
                {"pts": 30, "ffprobe_ordinal": 1, "presentation_ordinal": 1},
                {"pts": 45, "ffprobe_ordinal": 2, "presentation_ordinal": 2},
            ],
        }
        validate_pts_manifest(valid)

        # Duplicate PTS
        dup = {
            **valid,
            "frame_records": [
                {"pts": 0, "ffprobe_ordinal": 0, "presentation_ordinal": 0},
                {"pts": 0, "ffprobe_ordinal": 1, "presentation_ordinal": 1},
            ],
        }
        with self.assertRaises(ValueError):
            validate_pts_manifest(dup)

        # Unsorted PTS
        unsorted = {
            **valid,
            "frame_records": [
                {"pts": 30, "ffprobe_ordinal": 0, "presentation_ordinal": 0},
                {"pts": 0, "ffprobe_ordinal": 1, "presentation_ordinal": 1},
            ],
        }
        with self.assertRaises(ValueError):
            validate_pts_manifest(unsorted)

        # Bad coverage > duration
        bad_cov = {**valid, "coverage_seconds": "5/2", "coverage_end_pts": 75}
        with self.assertRaises(ValueError):
            validate_pts_manifest(bad_cov)

        # Bad presentation ordinal
        bad_ord = {
            **valid,
            "frame_records": [
                {"pts": 0, "ffprobe_ordinal": 0, "presentation_ordinal": 0},
                {"pts": 30, "ffprobe_ordinal": 1, "presentation_ordinal": 2},
            ],
        }
        with self.assertRaises(ValueError):
            validate_pts_manifest(bad_ord)


if __name__ == "__main__":
    unittest.main()
