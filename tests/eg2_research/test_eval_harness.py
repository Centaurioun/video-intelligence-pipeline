"""Acceptance tests for evaluation harness, UNKNOWN/UNJUDGED bridging, bootstrap CIs, and arm comparison."""
from __future__ import annotations

import unittest

from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
)
from eg2_research.eval_harness import (
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
    group_bootstrap_ci,
)


def _make_sample(sample_id: str, group_id: str, idx: int) -> SampleRecord:
    return SampleRecord(
        sample_id=sample_id,
        source_id=f"src-{idx}",
        source_revision_sha256=f"{idx:064x}",
        group_id=group_id,
        performer_group_id=f"perf-{idx}",
        session_id=f"sess-{idx}",
        derived_from_asset_id=None,
        modality="image",
        temporal=None,
        rights=RightsRecord(
            rights_cleared=True,
            training_cleared=True,
            cloud_transfer_cleared=False,
            minors_excluded=True,
            license_or_grant_ref="synthetic-fixture",
            pii_redacted=True,
        ),
        synthetic_only=True,
    )


def _build_eval_bundle() -> DatasetBundle:
    samples = (
        _make_sample("smp-tr", "grp-tr", 1),
        _make_sample("smp-va", "grp-va", 2),
        _make_sample("smp-pos-strict", "grp-te-1", 3),
        _make_sample("smp-pos-broad", "grp-te-2", 4),
        _make_sample("smp-irrel", "grp-te-3", 5),
        _make_sample("smp-unknown", "grp-te-4", 6),
    )
    splits = {
        "smp-tr": "train",
        "smp-va": "val",
        "smp-pos-strict": "test",
        "smp-pos-broad": "test",
        "smp-irrel": "test",
        "smp-unknown": "test",
    }
    concepts = (
        ConceptSpec("C01", "arabesque", "static_pose", "Arabesque", ("arabesk",), "back leg", ("attitude",)),
        ConceptSpec("C02", "pirouette", "dynamic_motion", "Pirouette", ("piruet",), "turn", ("saute",)),
    )
    queries = (
        QuerySpec("q-judged", "arabesque", "FR", "C01", "image", judged_pool_complete=True, has_positive=True),
        QuerySpec("q-unjudged", "pirouette", "EN", "C02", "image", judged_pool_complete=False, has_positive=None),
        QuerySpec("q-nopos", "nonexistent", "TR", "C02", "image", judged_pool_complete=True, has_positive=False),
    )
    judgments = (
        JudgmentRecord("q-judged", "smp-pos-strict", "rev-1", "STRICT", 3, None, "SYNTHETIC_FIXTURE", "v1", True),
        JudgmentRecord("q-judged", "smp-pos-broad", "rev-1", "BROAD_ONLY", 1, None, "SYNTHETIC_FIXTURE", "v1", True),
        JudgmentRecord("q-judged", "smp-irrel", "rev-1", "IRRELEVANT", 0, None, "SYNTHETIC_FIXTURE", "v1", True),
        JudgmentRecord("q-judged", "smp-unknown", "rev-1", "UNKNOWN", None, None, "SYNTHETIC_FIXTURE", "v1", True),
        JudgmentRecord("q-nopos", "smp-irrel", "rev-1", "IRRELEVANT", 0, None, "SYNTHETIC_FIXTURE", "v1", True),
    )
    return DatasetBundle(
        bundle_id="eval-bundle-01",
        samples=samples,
        concepts=concepts,
        queries=queries,
        judgments=judgments,
        triplets=(),
        split_by_sample_id=splits,
        synthetic_only=True,
        human_gold_accepted=False,
    )


class TestEvalHarnessAndBridging(unittest.TestCase):
    """Verify rank-slot preservation for UNKNOWN, UNJUDGED handling, space isolation, and arm comparison."""

    def test_unknown_at_rank_1_preserves_slots_and_sets_judged_subset_ndcg_scope(self) -> None:
        bundle = _build_eval_bundle()
        space_id = "space-b0-001"
        rankings = {
            # UNKNOWN at rank 1 must NOT shift smp-pos-strict (rank 2) into rank 1!
            "q-judged": [
                RankedRow("smp-unknown", 1, 0.99, space_id),
                RankedRow("smp-pos-strict", 2, 0.90, space_id),
                RankedRow("smp-pos-broad", 3, 0.80, space_id),
                RankedRow("smp-irrel", 4, 0.50, space_id),
            ],
            "q-unjudged": [
                RankedRow("smp-unknown", 1, 0.70, space_id),
            ],
            "q-nopos": [
                RankedRow("smp-irrel", 1, 0.40, space_id),
            ],
        }
        report = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id=space_id,
            query_space_id=space_id,
            rankings_by_query=rankings,
            split="test",
            strict_fail_on_unjudged=False,
        )

        # Rank 1 is UNKNOWN so strict P@1 MUST be 0.0 and MRR MUST be 0.5 (rank 2)
        strict_overall = report.overall.strict
        self.assertAlmostEqual(strict_overall.p_at_1, 0.0, places=9)
        self.assertAlmostEqual(strict_overall.mrr, 0.5, places=9)
        self.assertAlmostEqual(strict_overall.p_at_5, 0.2, places=9)
        self.assertIsNone(strict_overall.recall)
        self.assertEqual(strict_overall.ndcg_scope, "JUDGED_SUBSET_ONLY")
        self.assertGreaterEqual(report.overall.unknown_in_top_10_count, 1)
        self.assertEqual(report.overall.populations["unjudged"], 1)
        self.assertEqual(report.overall.populations["no_positive"], 1)
        self.assertEqual(report.overall.populations["positive"], 1)

        # Slices exist for modality, concept_family, query_language
        self.assertIn("image", report.by_modality)
        self.assertIn("static_pose", report.by_concept_family)
        self.assertIn("FR", report.by_query_language)

    def test_strict_fail_on_unjudged_raises_value_error(self) -> None:
        bundle = _build_eval_bundle()
        space_id = "space-b0-001"
        rankings = {
            "q-judged": [RankedRow("smp-pos-strict", 1, 0.9, space_id)],
            "q-unjudged": [RankedRow("smp-unknown", 1, 0.8, space_id)],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.4, space_id)],
        }
        with self.assertRaises(ValueError):
            evaluate_arm_rankings(
                bundle,
                arm_id="B0",
                space_id=space_id,
                query_space_id=space_id,
                rankings_by_query=rankings,
                split="test",
                strict_fail_on_unjudged=True,
            )

    def test_cross_space_rankings_rejected(self) -> None:
        bundle = _build_eval_bundle()
        with self.assertRaises(ValueError):
            evaluate_arm_rankings(
                bundle,
                arm_id="B0",
                space_id="space-b0",
                query_space_id="space-ft0",
                rankings_by_query={"q-judged": [RankedRow("smp-pos-strict", 1, 0.9, "space-b0")]},
                split="test",
            )

        with self.assertRaises(ValueError):
            evaluate_arm_rankings(
                bundle,
                arm_id="B0",
                space_id="space-b0",
                query_space_id="space-b0",
                rankings_by_query={"q-judged": [RankedRow("smp-pos-strict", 1, 0.9, "space-ft0")]},
                split="test",
            )

    def test_group_bootstrap_ci_power_status_and_determinism(self) -> None:
        underpowered = group_bootstrap_ci([0.2, 0.4, 0.0, 0.2, 0.4], metric_id="P@5", n_boot=100, seed=42)
        self.assertEqual(underpowered.power_status, "UNDERPOWERED_EXPLORATORY")
        self.assertEqual(underpowered.n_groups, 5)
        self.assertLessEqual(underpowered.ci_low, underpowered.mean)
        self.assertGreaterEqual(underpowered.ci_high, underpowered.mean)

        underpowered_repeat = group_bootstrap_ci([0.2, 0.4, 0.0, 0.2, 0.4], metric_id="P@5", n_boot=100, seed=42)
        self.assertEqual(underpowered, underpowered_repeat)

        powered = group_bootstrap_ci([0.2] * 10, metric_id="P@5", n_boot=100, seed=42)
        self.assertEqual(powered.power_status, "GROUP_BOOTSTRAP_OBSERVED")

    def test_compare_arms_preserves_negative_deltas_and_blocks_synthetic_efficacy_claims(self) -> None:
        bundle = _build_eval_bundle()
        base_rankings = {
            "q-judged": [
                RankedRow("smp-pos-strict", 1, 0.95, "space-b0"),
                RankedRow("smp-pos-broad", 2, 0.85, "space-b0"),
                RankedRow("smp-irrel", 3, 0.50, "space-b0"),
            ],
            "q-unjudged": [],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.40, "space-b0")],
        }
        worse_rankings = {
            "q-judged": [
                RankedRow("smp-irrel", 1, 0.95, "space-ft0"),
                RankedRow("smp-pos-broad", 2, 0.85, "space-ft0"),
                RankedRow("smp-pos-strict", 3, 0.50, "space-ft0"),
            ],
            "q-unjudged": [],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.40, "space-ft0")],
        }
        r_base = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id="space-b0",
            query_space_id="space-b0",
            rankings_by_query=base_rankings,
            split="test",
        )
        r_cand = evaluate_arm_rankings(
            bundle,
            arm_id="FT0",
            space_id="space-ft0",
            query_space_id="space-ft0",
            rankings_by_query=worse_rankings,
            split="test",
        )
        cmp_rep = compare_arms(r_base, r_cand)
        self.assertFalse(cmp_rep.accepted_efficacy_claim)
        self.assertLess(cmp_rep.delta_mrr, 0.0)
        self.assertTrue(cmp_rep.regression_flags)

    def test_hard_negative_confusion_rate_nonzero_when_train_triplet_and_test_irrelevant_in_top_10(self) -> None:
        base_bundle = _build_eval_bundle()
        extra_train_neg = _make_sample("smp-tr-neg", "grp-tr-neg", 99)
        bundle = DatasetBundle(
            bundle_id="eval-bundle-hn-01",
            samples=base_bundle.samples + (extra_train_neg,),
            concepts=base_bundle.concepts,
            queries=base_bundle.queries,
            judgments=base_bundle.judgments,
            triplets=(
                TripletRecord(
                    triplet_id="t-c01-hn",
                    anchor_query="arabesque",
                    concept_id="C01",
                    positive_sample_id="smp-tr",
                    negative_sample_id="smp-tr-neg",
                    split="train",
                    hard_negative_type="pose_confusion",
                ),
            ),
            split_by_sample_id={**base_bundle.split_by_sample_id, "smp-tr-neg": "train"},
            synthetic_only=True,
            human_gold_accepted=False,
        )
        rankings = {
            "q-judged": [
                RankedRow("smp-irrel", 1, 0.95, "space-b0"),
                RankedRow("smp-pos-strict", 2, 0.90, "space-b0"),
            ],
            "q-unjudged": [],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.40, "space-b0")],
        }
        report = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id="space-b0",
            query_space_id="space-b0",
            rankings_by_query=rankings,
            split="test",
        )
        self.assertGreater(report.overall.hard_negative_confusion_rate, 0.0)

    def test_compare_arms_requires_predeclared_thresholds_and_powered_groups(self) -> None:
        from dataclasses import replace
        from eg2_research.eval_harness import PredeclaredThresholds

        bundle = _build_eval_bundle()
        base_rankings = {
            "q-judged": [
                RankedRow("smp-irrel", 1, 0.9, "space-b0"),
                RankedRow("smp-pos-strict", 2, 0.8, "space-b0"),
            ],
            "q-unjudged": [],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.4, "space-b0")],
        }
        cand_rankings = {
            "q-judged": [
                RankedRow("smp-pos-strict", 1, 0.95, "space-ft1"),
                RankedRow("smp-irrel", 2, 0.5, "space-ft1"),
            ],
            "q-unjudged": [],
            "q-nopos": [RankedRow("smp-irrel", 1, 0.4, "space-ft1")],
        }
        r_base = replace(
            evaluate_arm_rankings(
                bundle, arm_id="B0", space_id="space-b0", query_space_id="space-b0",
                rankings_by_query=base_rankings, split="test",
            ),
            synthetic_only=False,
            human_gold_accepted=True,
            r3_1_reconciliation_status="SUBSTANTIVE_TEXT_EXPORT_RECONCILED",
        )
        r_cand = replace(
            evaluate_arm_rankings(
                bundle, arm_id="FT1", space_id="space-ft1", query_space_id="space-ft1",
                rankings_by_query=cand_rankings, split="test",
            ),
            synthetic_only=False,
            human_gold_accepted=True,
            r3_1_reconciliation_status="SUBSTANTIVE_TEXT_EXPORT_RECONCILED",
        )

        # Default predeclared_thresholds=None must NOT promote
        cmp_none = compare_arms(r_base, r_cand)
        self.assertFalse(cmp_none.accepted_efficacy_claim)
        self.assertIn("THRESHOLDS_NOT_PREDECLARED", cmp_none.regression_flags)

        # Underpowered groups with require_powered_groups=True must NOT promote
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.05,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-thresh-v1",
            require_powered_groups=True,
        )
        cmp_underpowered = compare_arms(r_base, r_cand, predeclared_thresholds=thresh)
        self.assertFalse(cmp_underpowered.accepted_efficacy_claim)
        self.assertIn("UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION", cmp_underpowered.regression_flags)


if __name__ == "__main__":
    unittest.main()
