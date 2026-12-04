"""Acceptance tests for M2 non-interfering deterministic synthetic fixture suite."""
from __future__ import annotations

from fractions import Fraction
import unittest

from eg2_research.contracts import validate_dataset_bundle
from eg2_research.synthetic_fixtures import (
    build_m2_synthetic_fixture_suite,
    verify_m2_synthetic_suite,
)


class TestM2SyntheticFixtures(unittest.TestCase):
    """Verify M2 synthetic multi-video corpus invariants and bit-identical reproducibility."""

    def test_m2_suite_structure_timebases_derived_pinning_and_spaces(self) -> None:
        suite = build_m2_synthetic_fixture_suite(seed=20261204)
        report = validate_dataset_bundle(suite.bundle, require_training_rights=True)
        self.assertTrue(report.valid, f"Unexpected bundle errors: {report.errors}")
        self.assertTrue(suite.bundle.synthetic_only)
        self.assertFalse(suite.bundle.human_gold_accepted)

        groups = {s.group_id for s in suite.bundle.samples}
        sources = {s.source_id for s in suite.bundle.samples}
        self.assertGreaterEqual(len(groups), 12)
        self.assertGreaterEqual(len(sources), 18)

        # Verify CFR + VFR rational timebases and non-zero start_pts
        video_samples = [s for s in suite.bundle.samples if s.modality == "video"]
        self.assertTrue(video_samples)
        timebases = {Fraction(s.temporal.timebase_num, s.temporal.timebase_den) for s in video_samples if s.temporal}
        self.assertIn(Fraction(1001, 30000), timebases)
        self.assertTrue(any(tb in timebases for tb in (Fraction(1, 30), Fraction(1, 90000))))
        self.assertTrue(any(s.temporal.start_pts > 0 for s in video_samples if s.temporal))

        # Verify derived_from_asset_id links exist and share split with parent
        sample_by_id = {s.sample_id: s for s in suite.bundle.samples}
        derived = [s for s in suite.bundle.samples if s.derived_from_asset_id is not None]
        self.assertTrue(derived)
        for child in derived:
            self.assertIn(child.derived_from_asset_id, sample_by_id)
            self.assertEqual(
                suite.bundle.split_by_sample_id[child.sample_id],
                suite.bundle.split_by_sample_id[child.derived_from_asset_id],
            )

        # Verify UNKNOWN, UNJUDGED, NO_POSITIVE, and multilingual FR/EN/TR coverage
        languages = {q.language for q in suite.bundle.queries}
        self.assertTrue({"FR", "EN", "TR"}.issubset(languages))
        rel_states = {j.relevance_state for j in suite.bundle.judgments}
        self.assertIn("UNKNOWN", rel_states)
        self.assertIn("STRICT", rel_states)
        self.assertIn("BROAD_ONLY", rel_states)
        self.assertTrue(any(q.has_positive is False for q in suite.bundle.queries))
        judged_qids = {j.query_id for j in suite.bundle.judgments if j.relevance_state in {"STRICT", "BROAD_ONLY", "IRRELEVANT"}}
        self.assertTrue(any(q.query_id not in judged_qids for q in suite.bundle.queries))

        # Verify isolated spaces
        self.assertNotEqual(suite.base_space.space_id, suite.adapted_space.space_id)
        self.assertIn(suite.base_space.space_id, suite.vectors_by_space)
        self.assertIn(suite.adapted_space.space_id, suite.vectors_by_space)
        self.assertGreaterEqual(len(suite.vectors_by_space), 2)

    def test_verify_m2_synthetic_suite_is_bit_identical_across_calls(self) -> None:
        r1 = verify_m2_synthetic_suite(seed=20261204)
        r2 = verify_m2_synthetic_suite(seed=20261204)
        self.assertTrue(r1.valid)
        self.assertTrue(r1.deterministic_digest_match)
        self.assertTrue(r1.synthetic_only)
        self.assertEqual(r1.execution_status, "SYNTHETIC_ONLY")
        self.assertEqual(r1.suite_digest, r2.suite_digest)
        self.assertEqual(r1.baseline_report_digest, r2.baseline_report_digest)
        self.assertEqual(r1.b1_report_digest, r2.b1_report_digest)
        self.assertEqual(r1.ft0_dry_run_digest, r2.ft0_dry_run_digest)


if __name__ == "__main__":
    unittest.main()
