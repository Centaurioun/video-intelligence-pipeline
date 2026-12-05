"""TDD regression and contract tests for Milestone M-LaneC-Code.

Covers:
1. All four demonstrated `calibrated_late_fuse` defects & provenance fixes:
   - Uncalibrated heuristic default disclosure (0.70 / 0.30)
   - Constant/flat text-arm gating & explicit default-threshold non-protection
   - Negative-score missing-candidate handling, inactive/gated-out arm exclusion,
     single-active-arm normalization, and `require_intersection` / `weighted_rrf` parity
   - Compensatory weighted ranking vs. verified conjunctive constraint satisfaction
2. O06 source-family independence helpers (`CandidateRecord` metadata,
   `exclude_same_source_candidates`, `assert_reference_query_source_disjoint`,
   including 6-axis `DatasetBundle` connected components)
3. Offline design-only bounded probe spec builders (`ProbeBudgetSpec`, P1/P2/P3)
4. Zero user-home path literals & zero heavy module-level imports.

Runs 100% offline on system python3; zero real model execution.
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np

from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    RightsRecord,
    SampleRecord,
)
from eg2_research.integration_candidates import (
    CalibratedFusionConfig,
    CandidateMultimodalQuery,
    CandidateRecord,
    CandidateRetrievalAdapter,
    EG2InferenceProfile,
    ProbeBudgetSpec,
    ReferenceQuery,
    TemporalDirectionUnsupportedError,
    assert_reference_query_source_disjoint,
    build_candidate_space_binding,
    build_o05_matched_query_roi_probe_spec,
    build_o06_source_disjoint_probe_spec,
    build_o09_diagnostic_probe_spec,
    calibrated_late_fuse,
    exclude_same_source_candidates,
    validate_probe_spec,
)
from eg2_research.provenance import TemporalCoordinate


REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"


def _unit_vec(tag: str, dim: int = 768) -> np.ndarray:
    digest = hashlib.sha256(tag.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    arr = rng.normal(0.0, 1.0, size=dim).astype(np.float32)
    return arr / np.linalg.norm(arr)


def _dummy_rights() -> RightsRecord:
    return RightsRecord(
        rights_cleared=True,
        training_cleared=False,
        cloud_transfer_cleared=False,
        minors_excluded=True,
        license_or_grant_ref="synthetic-offline-test",
        pii_redacted=True,
    )


class TestCalibratedLateFuseRegressions(unittest.TestCase):
    """Regression tests reproducing each defect in calibrated_late_fuse."""

    def test_uncalibrated_heuristic_defaults_explicitly_marked(self) -> None:
        cfg = CalibratedFusionConfig()
        self.assertFalse(cfg.is_empirically_calibrated)
        self.assertEqual(cfg.calibration_status, "UNVALIDATED_HEURISTIC_DEFAULT")
        self.assertAlmostEqual(cfg.image_weight, 0.70)
        self.assertAlmostEqual(cfg.text_weight, 0.30)

        hits = calibrated_late_fuse({"c1": 0.90, "c2": 0.80}, {"c1": 0.70, "c2": 0.85}, config=cfg)
        self.assertTrue(hits)
        for hit in hits:
            self.assertFalse(hit.is_empirically_calibrated)
            self.assertEqual(hit.calibration_status, "UNVALIDATED_HEURISTIC_DEFAULT")
            self.assertEqual(hit.fusion_semantics, "compensatory_weighted_ranking")

        # Cannot claim empirical calibration while retaining UNVALIDATED_HEURISTIC_DEFAULT label
        with self.assertRaises(ValueError):
            CalibratedFusionConfig(is_empirically_calibrated=True)

        # Adapter provenance surfaces uncalibrated heuristic status and default-threshold non-gating
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        v1 = _unit_vec("cand-1")
        v2 = _unit_vec("cand-2")
        adapter = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            text_embedder=lambda ts: np.stack([v2 for _ in ts], axis=0),
            image_embedder=lambda rs: np.stack([v1 for _ in rs], axis=0),
        )
        q = CandidateMultimodalQuery.from_compound_text_image(
            "dark stage background",
            ReferenceQuery("asset-ref:q1", "ingest:r1", "rev:1"),
        )
        res = adapter.query(
            q,
            [
                CandidateRecord("c1", v1, sb.space_id),
                CandidateRecord("c2", v2, sb.space_id),
            ],
        )
        self.assertFalse(res.provenance["is_empirically_calibrated"])
        self.assertEqual(res.provenance["calibration_status"], "UNVALIDATED_HEURISTIC_DEFAULT")
        self.assertEqual(res.provenance["fusion_semantics"], "compensatory_weighted_ranking")
        self.assertTrue(res.provenance["default_thresholds_provide_no_magnitude_gate"])

    def test_constant_text_arm_gated_out_and_default_threshold_non_protection_exposed(self) -> None:
        # Flat/constant text arm across >=2 candidates carries zero ranking signal and must be gated out
        image_scores = {"img_best": 0.92, "img_second": 0.81}
        constant_text_scores = {"img_best": 0.55, "img_second": 0.55}

        hits = calibrated_late_fuse(image_scores, constant_text_scores)
        self.assertEqual([h.candidate_id for h in hits], ["img_best", "img_second"])
        self.assertTrue(hits[0].text_arm_gated_out)
        self.assertTrue(hits[0].gating_active)
        self.assertEqual(hits[0].text_gating_reason, "CONSTANT_TEXT_SPREAD")
        self.assertEqual(hits[0].effective_text_weight, 0.0)
        # Single-active-arm normalization: fused_score equals observed image score (0.92), not 0.7*0.92 + 0.3*0.55
        self.assertAlmostEqual(hits[0].fused_score, 0.92)

        # Informative non-constant text under default (-1.0, 0.0) thresholds exposes no-magnitude-gate reason
        informative_hits = calibrated_late_fuse(
            {"a": 0.90, "b": 0.85},
            {"a": 0.20, "b": 0.95},
        )
        self.assertFalse(informative_hits[0].text_arm_gated_out)
        self.assertFalse(informative_hits[0].gating_active)
        self.assertEqual(informative_hits[0].text_gating_reason, "DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE")

    def test_negative_scores_and_gated_or_zero_weight_arms_never_fabricate_zero(self) -> None:
        # Regression 3a: negative observed scores must NOT be outranked by missing candidates receiving 0.0!
        image_scores = {"obs_good": -0.10, "obs_bad": -0.50}
        text_scores = {"obs_good": 0.40, "obs_bad": 0.40, "missing_from_img": 0.45}
        # Disable constant-text gating here to isolate missing-candidate penalty with both arms active
        text_scores_varied = {"obs_good": 0.40, "obs_bad": 0.35, "missing_from_img": 0.45}
        hits = calibrated_late_fuse(
            image_scores,
            text_scores_varied,
            config=CalibratedFusionConfig(image_weight=0.70, text_weight=0.30),
        )
        by_id = {h.candidate_id: h for h in hits}
        self.assertIn("missing_from_img", by_id)
        self.assertIsNone(by_id["missing_from_img"].image_score)
        # missing_from_img must rank strictly BELOW obs_bad (-0.50) on image arm contribution, not outrank obs_good (-0.10)!
        self.assertGreater(by_id["obs_good"].fused_score, by_id["missing_from_img"].fused_score)
        self.assertEqual(hits[0].candidate_id, "obs_good")

        # Extreme negative float scale safety (float64 ULP check)
        extreme_hits = calibrated_late_fuse(
            {"obs_extreme": -1e16},
            {"obs_extreme": 0.50, "missing_img": 0.51},
            config=CalibratedFusionConfig(image_weight=0.70, text_weight=0.30),
        )
        self.assertEqual(extreme_hits[0].candidate_id, "obs_extreme")

        # Near-min finite float where step_down overflows but nextafter remains finite
        near_min_hits = calibrated_late_fuse(
            {"obs_near_min": -1.797693e308},
            {"obs_near_min": 0.50, "missing_img": 0.90},
            config=CalibratedFusionConfig(image_weight=0.70, text_weight=0.30),
        )
        self.assertEqual(near_min_hits[0].candidate_id, "obs_near_min")
        self.assertTrue(all(math.isfinite(h.fused_score) for h in near_min_hits))

        # At exact -sys.float_info.max, no strictly smaller finite float64 exists -> must fail closed!
        with self.assertRaisesRegex(ValueError, "FINITE_MISSING_PENALTY_UNAVAILABLE"):
            calibrated_late_fuse(
                {"a": -sys.float_info.max},
                {"a": 0.5, "b": 0.9},
            )

        # Regression 3b: gated-out or zero-weight text arm must NOT inject text-only candidates into all_cids
        gated_hits = calibrated_late_fuse(
            {"obs_neg_img": -0.25},
            {"text_only_stranger": 0.10, "obs_neg_img": 0.05},
            config=CalibratedFusionConfig(min_text_top_score=0.50),
        )
        self.assertEqual([h.candidate_id for h in gated_hits], ["obs_neg_img"])
        self.assertTrue(gated_hits[0].text_arm_gated_out)
        self.assertAlmostEqual(gated_hits[0].fused_score, -0.25)

        # Regression 3c: if both arms are inactive (e.g., empty image + gated text), return []
        empty_active = calibrated_late_fuse(
            {},
            {"c1": 0.20, "c2": 0.10},
            config=CalibratedFusionConfig(min_text_top_score=0.50),
        )
        self.assertEqual(empty_active, [])

        # Regression 3d: zero text_weight excludes text-only candidates
        img_only_weight = calibrated_late_fuse(
            {"img_a": -0.20, "img_b": -0.40},
            {"txt_only": 0.99, "img_a": 0.10},
            config=CalibratedFusionConfig(image_weight=1.0, text_weight=0.0),
        )
        self.assertEqual([h.candidate_id for h in img_only_weight], ["img_a", "img_b"])
        self.assertAlmostEqual(img_only_weight[0].fused_score, -0.20)

    def test_require_intersection_and_linear_weighted_vs_rrf_parity(self) -> None:
        image_scores = {"both": 0.85, "img_only": 0.99}
        text_scores = {"both": 0.80, "txt_only": 0.95}

        # require_intersection keeps only candidates present in both active arms
        inter_score = calibrated_late_fuse(
            image_scores,
            text_scores,
            config=CalibratedFusionConfig(
                strategy="linear_weighted",
                missing_candidate_policy="require_intersection",
            ),
        )
        self.assertEqual([h.candidate_id for h in inter_score], ["both"])

        inter_rrf = calibrated_late_fuse(
            image_scores,
            text_scores,
            config=CalibratedFusionConfig(
                strategy="weighted_rrf",
                missing_candidate_policy="require_intersection",
            ),
        )
        self.assertEqual([h.candidate_id for h in inter_rrf], ["both"])

        # Disjoint active arms with require_intersection returns []
        disjoint = calibrated_late_fuse(
            {"a": 0.9, "b": 0.8},
            {"c": 0.9, "d": 0.8},
            config=CalibratedFusionConfig(missing_candidate_policy="require_intersection"),
        )
        self.assertEqual(disjoint, [])

        # weighted_rrf with arm_min_penalty ranks intersection candidate above single-arm missing candidate
        rrf_pen = calibrated_late_fuse(
            {"both": 0.80, "img_only": 0.81},
            {"both": 0.70, "txt_only": 0.71},
            config=CalibratedFusionConfig(strategy="weighted_rrf", image_weight=0.70, text_weight=0.30, rrf_k=60),
        )
        self.assertEqual(rrf_pen[0].candidate_id, "both")

    def test_conjunctive_threshold_gated_distinguishes_compensatory_ranking(self) -> None:
        # Classic compensatory trap: studio arabesque has 0.98 image + 0.20 text ("dark stage" fails!)
        # Stage arabesque satisfies BOTH constraints (0.85 image >= 0.80 AND 0.82 text >= 0.70)
        image_scores = {"studio_arabesque": 0.98, "stage_arabesque": 0.85}
        text_scores = {"studio_arabesque": 0.20, "stage_arabesque": 0.82}

        # Compensatory weighted ranking (0.90/0.10) lets high image score compensate for failing text!
        comp_hits = calibrated_late_fuse(
            image_scores,
            text_scores,
            config=CalibratedFusionConfig(
                image_weight=0.90,
                text_weight=0.10,
                fusion_semantics="compensatory_weighted_ranking",
            ),
        )
        self.assertEqual(comp_hits[0].candidate_id, "studio_arabesque")
        self.assertIsNone(comp_hits[0].conjunctive_satisfied)

        # Conjunctive exclude mode rejects candidates failing either threshold
        conj_excl = calibrated_late_fuse(
            image_scores,
            text_scores,
            config=CalibratedFusionConfig(
                image_weight=0.90,
                text_weight=0.10,
                fusion_semantics="conjunctive_threshold_gated",
                conjunctive_min_image_score=0.80,
                conjunctive_min_text_score=0.70,
                conjunctive_filter_mode="exclude",
            ),
        )
        self.assertEqual([h.candidate_id for h in conj_excl], ["stage_arabesque"])
        self.assertTrue(conj_excl[0].conjunctive_satisfied)

        # Conjunctive demote mode retains non-satisfied candidates below satisfied ones with explicit False flag
        conj_demote = calibrated_late_fuse(
            image_scores,
            text_scores,
            config=CalibratedFusionConfig(
                image_weight=0.90,
                text_weight=0.10,
                fusion_semantics="conjunctive_threshold_gated",
                conjunctive_min_image_score=0.80,
                conjunctive_min_text_score=0.70,
                conjunctive_filter_mode="demote",
            ),
        )
        self.assertEqual([h.candidate_id for h in conj_demote], ["stage_arabesque", "studio_arabesque"])
        self.assertTrue(conj_demote[0].conjunctive_satisfied)
        self.assertFalse(conj_demote[1].conjunctive_satisfied)

        # Gated-out text arm cannot satisfy conjunctive text+image semantics
        conj_gated_txt = calibrated_late_fuse(
            image_scores,
            {"studio_arabesque": 0.50, "stage_arabesque": 0.50},
            config=CalibratedFusionConfig(
                fusion_semantics="conjunctive_threshold_gated",
                conjunctive_min_image_score=0.80,
                conjunctive_min_text_score=0.40,
                conjunctive_filter_mode="exclude",
            ),
        )
        self.assertEqual(conj_gated_txt, [])


class TestO06SourceFamilyIndependence(unittest.TestCase):
    """Verify O06 same-source phase-variant exclusion and 6-axis connected-component check."""

    def test_exclude_and_assert_same_source_candidates_direct_and_bundle_axes(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)

        sha_retire = "a" * 64
        sha_plie = "b" * 64
        sha_other = "c" * 64

        ref_q = ReferenceQuery(
            reference_id="q_vid_retire_phase1",
            provenance_ref="src-vid_retire_stage_cfr",
            source_revision_ref=sha_retire,
        )

        cand_same_sha = CandidateRecord(
            candidate_id="vid_retire_stage_cfr",
            vector=_unit_vec("retire"),
            space_id=sb.space_id,
            source_sha256=sha_retire,
            source_id="src-vid_retire_stage_cfr",
            group_id="grp-retire",
        )
        cand_same_performer_diff_sha = CandidateRecord(
            candidate_id="vid_retire_stage_alt_encode",
            vector=_unit_vec("retire-alt"),
            space_id=sb.space_id,
            source_sha256=sha_plie,
            source_id="src-other",
            group_id="grp-other",
            performer_group_id="perf-dancer-1",
            session_id="sess-recital-9",
        )
        cand_independent = CandidateRecord(
            candidate_id="vid_arabesque_other",
            vector=_unit_vec("arab"),
            space_id=sb.space_id,
            source_sha256=sha_other,
            source_id="src-arab",
            group_id="grp-arab",
            performer_group_id="perf-dancer-2",
            session_id="sess-studio-2",
        )

        # Direct SHA / provenance_ref / reference_id detection (mirrors O06 q_vid_retire_phase1 vs vid_retire_stage_cfr)
        filtered = exclude_same_source_candidates(ref_q, [cand_same_sha, cand_independent])
        self.assertEqual([c.candidate_id for c in filtered], ["vid_arabesque_other"])

        with self.assertRaisesRegex(ValueError, "SAME_SOURCE_VARIANT_DETECTED"):
            assert_reference_query_source_disjoint(ref_q, [cand_same_sha, cand_independent])

        # Clean disjoint candidate passes assertion
        kept = assert_reference_query_source_disjoint(ref_q, [cand_independent])
        self.assertEqual([c.candidate_id for c in kept], ["vid_arabesque_other"])

        # Transitive 6-axis connected component detection via DatasetBundle
        rights = _dummy_rights()
        samples = (
            SampleRecord(
                sample_id="q_vid_retire_phase1",
                source_id="src-retire-q",
                source_revision_sha256=sha_retire,
                group_id="grp-q",
                performer_group_id="perf-dancer-1",
                session_id="sess-recital-9",
                derived_from_asset_id=None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=True,
            ),
            SampleRecord(
                sample_id="vid_retire_stage_alt_encode",
                source_id="src-other",
                source_revision_sha256=sha_plie,
                group_id="grp-other",
                performer_group_id="perf-dancer-1",
                session_id="sess-other",
                derived_from_asset_id=None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=True,
            ),
            SampleRecord(
                sample_id="vid_arabesque_other",
                source_id="src-arab",
                source_revision_sha256=sha_other,
                group_id="grp-arab",
                performer_group_id="perf-dancer-2",
                session_id="sess-studio-2",
                derived_from_asset_id=None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=True,
            ),
        )
        bundle = DatasetBundle(
            bundle_id="o06-disjoint-check",
            samples=samples,
            concepts=(
                ConceptSpec("retire", "retiré", "static_pose", "retire pose", ("retire",), "foot at knee", ("arabesque",)),
            ),
            queries=(),
            judgments=(),
            triplets=(),
            split_by_sample_id={
                "q_vid_retire_phase1": "test",
                "vid_retire_stage_alt_encode": "test",
                "vid_arabesque_other": "test",
            },
            synthetic_only=True,
            human_gold_accepted=False,
        )
        filtered_cc = exclude_same_source_candidates(
            ref_q,
            [cand_same_performer_diff_sha, cand_independent],
            bundle=bundle,
            reference_sample_id="q_vid_retire_phase1",
        )
        self.assertEqual([c.candidate_id for c in filtered_cc], ["vid_arabesque_other"])

        with self.assertRaisesRegex(ValueError, "SAME_SOURCE_VARIANT_DETECTED"):
            assert_reference_query_source_disjoint(
                ref_q,
                [cand_same_performer_diff_sha, cand_independent],
                bundle=bundle,
                reference_sample_id="q_vid_retire_phase1",
            )


class TestBoundedProbeSpecBuilders(unittest.TestCase):
    """Verify offline design-only P1/P2/P3 probe spec builders fail closed on unauthorized execution."""

    def test_probe_specs_are_proposal_only_and_fail_closed_on_execution_or_timestamps(self) -> None:
        p1 = build_o09_diagnostic_probe_spec()
        p2 = build_o05_matched_query_roi_probe_spec()
        p3 = build_o06_source_disjoint_probe_spec()

        for spec in (p1, p2, p3):
            validated = validate_probe_spec(spec)
            self.assertFalse(validated.execution_authorized)
            self.assertTrue(validated.proposal_only)
            self.assertFalse(validated.budget.execution_authorized)
            self.assertTrue(validated.budget.proposal_only)
            self.assertFalse(validated.budget.add_timestamps)
            self.assertFalse(validated.budget.do_sample_frames)
            self.assertFalse(validated.budget.network_egress_allowed)
            self.assertFalse(validated.budget.training_allowed)
            self.assertTrue(validated.stop_conditions)
            self.assertTrue(validated.owner_grant_prerequisites)

        self.assertEqual(p1.opportunity_id, "O09")
        self.assertLessEqual(p1.budget.max_encoded_inputs, 36)
        self.assertEqual(p2.opportunity_id, "O05")
        self.assertLessEqual(p2.budget.max_encoded_inputs, 32)
        self.assertEqual(p3.opportunity_id, "O06")
        self.assertLessEqual(p3.budget.max_encoded_inputs, 32)

        # Must fail closed on unauthorized execution, network, timestamps, or budget overflow
        with self.assertRaisesRegex(ValueError, "EXECUTION_NOT_AUTHORIZED"):
            ProbeBudgetSpec(
                probe_id="p_bad",
                opportunity_id="O09",
                max_encoded_inputs=10,
                max_mps_seconds=30.0,
                execution_authorized=True,
            )
        with self.assertRaisesRegex(ValueError, "PROPOSAL_ONLY_REQUIRED"):
            ProbeBudgetSpec(
                probe_id="p_bad",
                opportunity_id="O09",
                max_encoded_inputs=10,
                max_mps_seconds=30.0,
                proposal_only=False,
            )
        with self.assertRaises(TemporalDirectionUnsupportedError):
            ProbeBudgetSpec(
                probe_id="p_bad",
                opportunity_id="O05",
                max_encoded_inputs=10,
                max_mps_seconds=30.0,
                add_timestamps=True,
            )
        with self.assertRaises(ValueError):
            build_o09_diagnostic_probe_spec(max_encoded_inputs=100)
        with self.assertRaises(ValueError):
            build_o05_matched_query_roi_probe_spec(max_encoded_inputs=64)
        with self.assertRaises(ValueError):
            build_o06_source_disjoint_probe_spec(max_encoded_inputs=64)

        # Probe builders must enforce max_mps_seconds ceilings matching their stop_conditions (120, 120, 180)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o09_diagnostic_probe_spec(max_mps_seconds=99999.0)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o05_matched_query_roi_probe_spec(max_mps_seconds=99999.0)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o06_source_disjoint_probe_spec(max_mps_seconds=99999.0)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o09_diagnostic_probe_spec(max_mps_seconds=120.1)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o05_matched_query_roi_probe_spec(max_mps_seconds=120.1)
        with self.assertRaisesRegex(ValueError, "PROBE_BUDGET_EXCEEDS_CAP"):
            build_o06_source_disjoint_probe_spec(max_mps_seconds=180.1)


class TestLaneCHygiene(unittest.TestCase):
    """Verify zero user-home path literals and zero heavy top-level imports."""

    def test_integration_candidates_imports_without_heavy_packages(self) -> None:
        code = (
            "import sys; "
            "import eg2_research.integration_candidates; "
            "heavy = [m for m in ('torch','transformers','sentence_transformers','PIL','cv2','mediapipe','vip_embed_spike') if m in sys.modules]; "
            "assert not heavy, f'Unexpected heavy top-level imports: {heavy}'"
        )
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{REPO_ROOT / 'src'}:{REPO_ROOT / 'experiments'}"
        proc = subprocess.run(
            [sys.executable, "-c", code],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Import hygiene check failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}",
        )

    def test_zero_hardcoded_users_literals_across_lane_c_files(self) -> None:
        targets = (
            REPO_ROOT / "experiments" / "eg2_research" / "integration_candidates.py",
            REPO_ROOT / "tests" / "eg2_research" / "test_lane_c_fusion_and_probes.py",
            RESEARCH_DIR / "12_M2_LANE_B_FEASIBILITY_REPORT.md",
            RESEARCH_DIR / "13_INTEGRATION_CANDIDATES.md",
            RESEARCH_DIR / "16_LANE_C_MULTIMODAL_RECONCILIATION_AND_PROBES.md",
        )
        forbidden = "/" + "Users/"
        for path in targets:
            with self.subTest(path=str(path)):
                self.assertTrue(path.is_file(), f"Missing Lane C file: {path}")
                content = path.read_text(encoding="utf-8")
                self.assertNotIn(forbidden, content, f"Forbidden hardcoded user path literal in {path}")


if __name__ == "__main__":
    unittest.main()
