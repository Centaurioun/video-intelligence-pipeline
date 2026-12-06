"""Offline TDD unit tests for O09 fusion follow-up contracts (0 MPS)."""

from __future__ import annotations

import math
import sys
import unittest

from eg2_research.fusion_follow_up import (
    ARM_IDS,
    CONSTRAINT_CLASSIFIER_SHA256,
    DEFAULT_CALIBRATION_STATUS,
    REAL_EVAL_STATUS,
    FollowUpFusionConfig,
    assert_calibration_split_allowed,
    classify_compound_intent,
    evaluate_attribute_gate,
    normalize_arm_scores,
    run_six_arm_comparison,
    scale_safe_missing_penalty,
    validate_dual_scale_gate_inputs,
)


class TestO09FusionContracts(unittest.TestCase):
    def test_zero_heavy_ml_imports(self) -> None:
        for forbidden in ("torch", "transformers", "sentence_transformers"):
            self.assertNotIn(forbidden, sys.modules)

    def test_normalization_edge_cases_and_pre_penalty_order(self) -> None:
        empty = normalize_arm_scores({}, "zscore")
        self.assertTrue(empty.gated_out)
        self.assertEqual(empty.status, "EMPTY_ARM")
        self.assertEqual(empty.scores, {})

        single = normalize_arm_scores({"c1": 0.91}, "zscore")
        self.assertFalse(single.gated_out)
        self.assertEqual(single.status, "DEGENERATE_SINGLE_ITEM_ZERO_SHIFT")
        self.assertEqual(single.scores, {"c1": 0.0})

        flat_gated = normalize_arm_scores({"c1": 0.5, "c2": 0.5 + 1e-10}, "minmax", gate_constant_arm=True)
        self.assertTrue(flat_gated.gated_out)
        self.assertEqual(flat_gated.status, "CONSTANT_ARM_SPREAD")

        flat_ungated = normalize_arm_scores({"c1": 0.5, "c2": 0.5}, "zscore", gate_constant_arm=False)
        self.assertFalse(flat_ungated.gated_out)
        self.assertEqual(flat_ungated.status, "DEGENERATE_FLAT_ARM_ZERO_SHIFT")
        self.assertEqual(flat_ungated.scores, {"c1": 0.0, "c2": 0.0})

        z = normalize_arm_scores({"c1": 0.84, "c2": 0.96}, "zscore")
        self.assertEqual(z.status, "OK")
        self.assertAlmostEqual(z.scores["c1"], -1.0, places=6)
        self.assertAlmostEqual(z.scores["c2"], 1.0, places=6)
        penalty = scale_safe_missing_penalty(z.scores)
        self.assertTrue(math.isfinite(penalty))
        self.assertLess(penalty, min(z.scores.values()))

        with self.assertRaisesRegex(ValueError, "ZERO_LEGACY_FORBIDDEN_WITH_NORMALIZATION"):
            FollowUpFusionConfig(score_normalization="zscore", missing_candidate_policy="zero_legacy")

    def test_dual_scale_rejects_within_query_minmax_for_conjunctive_gates(self) -> None:
        with self.assertRaisesRegex(ValueError, "CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE"):
            validate_dual_scale_gate_inputs("within_query_minmax")

        with self.assertRaisesRegex(ValueError, "CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE"):
            run_six_arm_comparison(
                {"c1": 0.9, "c2": 0.8},
                {"c1": 0.6, "c2": 0.5},
                query="arabesque on dark stage",
                gate_scale_source="within_query_minmax",
            )

    def test_deterministic_intent_classifier(self) -> None:
        r1 = classify_compound_intent("arabesque pose")
        r2 = classify_compound_intent("arabesque on dark stage")
        r3 = classify_compound_intent("arabesque in white tutu")
        self.assertEqual(r1.intent, "REINFORCE")
        self.assertEqual(r2.intent, "SCENE_CONSTRAINT")
        self.assertEqual(r3.intent, "OVERRIDE_ATTRIBUTE")
        self.assertEqual(r1.constraint_classifier_sha256, CONSTRAINT_CLASSIFIER_SHA256)
        self.assertEqual(r2.constraint_classifier_sha256, CONSTRAINT_CLASSIFIER_SHA256)
        self.assertEqual(r3.constraint_classifier_sha256, CONSTRAINT_CLASSIFIER_SHA256)

    def test_three_valued_unknown_attribute_gating(self) -> None:
        matched = evaluate_attribute_gate(["tutu"], {"tutu": True}, attribute_gate_mode="demote_uncertain")
        self.assertEqual(matched.status, "MATCHED_PRESENT")
        self.assertTrue(matched.conjunctive_satisfied)

        contradicted = evaluate_attribute_gate(["tutu"], {"tutu": False}, attribute_gate_mode="demote_uncertain")
        self.assertEqual(contradicted.status, "CONTRADICTED_ABSENT")
        self.assertFalse(contradicted.conjunctive_satisfied)

        unknown = evaluate_attribute_gate(
            ["tutu"],
            {"evidence_status": "NOT_OBSERVED"},
            attribute_gate_mode="demote_uncertain",
        )
        self.assertEqual(unknown.status, "UNKNOWN")
        self.assertIsNone(unknown.conjunctive_satisfied)
        self.assertEqual(unknown.abstention_state, "ABSTAIN_UNKNOWN_ATTRIBUTE")

    def test_calibration_leakage_firewall_and_offline_defaults(self) -> None:
        cfg = FollowUpFusionConfig()
        self.assertFalse(cfg.is_empirically_calibrated)
        self.assertEqual(cfg.calibration_status, DEFAULT_CALIBRATION_STATUS)
        self.assertEqual(cfg.real_eval_status, REAL_EVAL_STATUS)

        with self.assertRaisesRegex(ValueError, "INVALID_CALIBRATION_PROVENANCE"):
            FollowUpFusionConfig(is_empirically_calibrated=True)

        with self.assertRaisesRegex(ValueError, "CALIBRATION_LEAKAGE_FORBIDDEN"):
            assert_calibration_split_allowed("test")

        with self.assertRaisesRegex(ValueError, "CALIBRATION_LEAKAGE_FORBIDDEN"):
            assert_calibration_split_allowed("val", eval_only=True)

        assert_calibration_split_allowed("val", eval_only=False)

    def test_six_arms_synthetic_comparison_and_demote_uncertain_order(self) -> None:
        img_scores = {"c_match": 0.88, "c_unknown": 0.90, "c_contra": 0.95}
        txt_scores = {"c_match": 0.65, "c_unknown": 0.62, "c_contra": 0.52}
        attrs = {
            "c_match": {"dark stage": True},
            "c_unknown": {"evidence_status": "NOT_OBSERVED"},
            "c_contra": {"dark stage": False},
        }
        results = run_six_arm_comparison(
            img_scores,
            txt_scores,
            query="arabesque on dark stage",
            candidate_attributes=attrs,
            config=FollowUpFusionConfig(
                conjunctive_min_image_score=0.50,
                conjunctive_min_text_score=0.50,
                attribute_gate_mode="demote_uncertain",
            ),
        )
        self.assertEqual(tuple(results.keys()), ARM_IDS)
        a5_hits = results["A5_query_dep_conjunctive"]
        self.assertEqual([h.candidate_id for h in a5_hits], ["c_match", "c_unknown", "c_contra"])
        self.assertEqual(a5_hits[1].attribute_gate_status, "UNKNOWN")
        self.assertIsNone(a5_hits[1].conjunctive_satisfied)
        self.assertEqual(a5_hits[1].abstention_state, "ABSTAIN_UNKNOWN_ATTRIBUTE")
        self.assertFalse(a5_hits[0].is_empirically_calibrated)
        self.assertEqual(a5_hits[0].real_eval_status, REAL_EVAL_STATUS)


if __name__ == "__main__":
    unittest.main()
