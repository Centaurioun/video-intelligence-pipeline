"""TDD regression tests for Lane A evaluation & MNRL hardening (Architect Findings 1-6)."""
from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
import tempfile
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
import eg2_research.eval_harness as eval_harness
from eg2_research.eval_harness import (
    BootstrapCI,
    PredeclaredThresholds,
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)
import eg2_research.ft0_package as ft0_package
from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    run_ft0_dry_run,
    validate_mnrl_batches,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"
FORBIDDEN_USER_HOME_PREFIX = "/" + "Users/"


def _make_sample(
    sample_id: str,
    *,
    group_id: str,
    idx: int,
    performer_group_id: str | None = None,
    session_id: str | None = None,
    source_id: str | None = None,
    derived_from_asset_id: str | None = None,
) -> SampleRecord:
    return SampleRecord(
        sample_id=sample_id,
        source_id=source_id or f"src-{idx}",
        source_revision_sha256=f"{idx:064x}",
        group_id=group_id,
        performer_group_id=performer_group_id or f"perf-{idx}",
        session_id=session_id or f"sess-{idx}",
        derived_from_asset_id=derived_from_asset_id,
        modality="image",
        temporal=None,
        rights=RightsRecord(
            rights_cleared=True,
            training_cleared=True,
            cloud_transfer_cleared=False,
            minors_excluded=True,
            license_or_grant_ref="adult-cleared-pilot",
            pii_redacted=True,
            derived_artifact_cleared=True,
            retention_deletion_ref="ret-policy-v1",
        ),
        synthetic_only=False,
    )


def _build_powered_cluster_bundle(
    *,
    n_clusters: int = 32,
    include_critical_slices: bool = True,
    include_hard_negative_hits: bool = False,
    human_gold: bool = True,
) -> tuple[DatasetBundle, dict[str, str]]:
    """Build a group-disjoint real-shaped bundle with 1:1 query clusters."""
    samples: list[SampleRecord] = [
        _make_sample("smp-tr-1", group_id="grp-tr-1", idx=1),
        _make_sample("smp-tr-2", group_id="grp-tr-2", idx=2),
        _make_sample("smp-va-1", group_id="grp-va-1", idx=3),
    ]
    splits: dict[str, str] = {
        "smp-tr-1": "train",
        "smp-tr-2": "train",
        "smp-va-1": "val",
    }
    queries: list[QuerySpec] = []
    judgments: list[JudgmentRecord] = []
    query_cluster_map: dict[str, str] = {}

    concepts = (
        ConceptSpec(
            "arabesque",
            "arabesque",
            "static_pose",
            "Arabesque",
            ("arabesk",),
            "leg",
            ("attitude_derriere",),
        ),
        ConceptSpec(
            "attitude_derriere",
            "attitude derrière",
            "static_pose",
            "Attitude",
            ("atitüd",),
            "bent leg",
            ("arabesque",),
        ),
        ConceptSpec(
            "studio_de_danse",
            "studio de danse",
            "setting_garment",
            "Dance studio",
            ("dans stüdyosu",),
            "barre/mirror",
            (),
        ),
        ConceptSpec(
            "arabesk_music",
            "arabesk music",
            "non_ballet",
            "Turkish arabesk music",
            ("arabesk müzik",),
            "concert stage",
            ("arabesque",),
        ),
    )

    idx_counter = 10
    for c_idx in range(n_clusters):
        if include_critical_slices and c_idx == n_clusters - 2:
            cid = "studio_de_danse"
        elif include_critical_slices and c_idx == n_clusters - 1:
            cid = "arabesk_music"
        else:
            cid = "arabesque"

        pos_id = f"smp-pos-{c_idx:03d}"
        neg_id = f"smp-neg-{c_idx:03d}"
        samples.append(_make_sample(pos_id, group_id=f"grp-te-{c_idx:03d}", idx=idx_counter))
        idx_counter += 1
        samples.append(_make_sample(neg_id, group_id=f"grp-te-neg-{c_idx:03d}", idx=idx_counter))
        idx_counter += 1
        splits[pos_id] = "test"
        splits[neg_id] = "test"

        qid = f"q-{c_idx:03d}"
        queries.append(
            QuerySpec(
                qid,
                f"query text {cid} {c_idx}",
                "FR",
                cid,
                "image",
                judged_pool_complete=True,
                has_positive=True,
            )
        )
        query_cluster_map[qid] = f"cluster-{c_idx:03d}"
        judgments.append(
            JudgmentRecord(
                qid,
                pos_id,
                "rev-1",
                "STRICT",
                3,
                "VISUALLY_OBSERVED",
                "OBSERVED",
                "v1",
                False,
            )
        )
        if include_hard_negative_hits and cid == "arabesque":
            # Make neg_id a STRICT attitude_derriere sample (hard negative for arabesque)
            judgments.append(
                JudgmentRecord(
                    qid,
                    neg_id,
                    "rev-1",
                    "IRRELEVANT",
                    0,
                    "VISUALLY_OBSERVED",
                    "OBSERVED",
                    "v1",
                    False,
                )
            )
            hn_q = f"q-hn-{c_idx:03d}"
            queries.append(
                QuerySpec(
                    hn_q,
                    f"attitude query {c_idx}",
                    "FR",
                    "attitude_derriere",
                    "image",
                    judged_pool_complete=True,
                    has_positive=True,
                )
            )
            query_cluster_map[hn_q] = f"cluster-{c_idx:03d}"
            judgments.append(
                JudgmentRecord(
                    hn_q,
                    neg_id,
                    "rev-1",
                    "STRICT",
                    3,
                    "VISUALLY_OBSERVED",
                    "OBSERVED",
                    "v1",
                    False,
                )
            )
        else:
            judgments.append(
                JudgmentRecord(
                    qid,
                    neg_id,
                    "rev-1",
                    "IRRELEVANT",
                    0,
                    "VISUALLY_OBSERVED",
                    "OBSERVED",
                    "v1",
                    False,
                )
            )

    bundle = DatasetBundle(
        bundle_id="powered-cluster-bundle",
        samples=tuple(samples),
        concepts=concepts,
        queries=tuple(queries),
        judgments=tuple(judgments),
        triplets=(
            TripletRecord("t-tr-1", "arabesque", "arabesque", "smp-tr-1", "smp-tr-2", "train", "pose_confusion"),
        ),
        split_by_sample_id=splits,
        synthetic_only=False,
        human_gold_accepted=human_gold,
    )
    return bundle, query_cluster_map


class TestFinding1PredicateMatrixAndCompareArms(unittest.TestCase):
    """Finding 1: compare_arms must enforce the full FT1 predicate matrix & fail closed."""

    def test_unmodified_compare_arms_gaps_when_mrr_critical_slices_hn_regress(self) -> None:
        # Reproduce Finding 1: even when strict P@5 improves, regressing MRR / critical slice / HN
        # must NOT be accepted as an efficacy claim.
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=12, include_critical_slices=True)
        b_rank = {}
        c_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.concept_id == "arabesque":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1"), RankedRow(neg_id, 2, 0.2, "sp-ft1")]
            else:
                # Critical slices: B1 gets rank 1 (broad P@5=0.2), FT1 drops to missing (broad P@5=0.0 -> -0.20 regression!)
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test",
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test",
        )
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.05,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-ref-1",
            require_powered_groups=True,
        )
        cmp_rep = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh)
        self.assertFalse(cmp_rep.accepted_efficacy_claim)

    def test_predeclared_thresholds_supports_full_ft1_predicates_and_compare_arms_blocks_incomplete(self) -> None:
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=32, include_critical_slices=True)
        b_rank = {}
        c_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.concept_id == "arabesque":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1"), RankedRow(pos_id, 2, 0.5, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1"), RankedRow(neg_id, 2, 0.4, "sp-ft1")]
            else:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test", query_group_ids=qmap,
        )

        # Incomplete PredeclaredThresholds (legacy 4-arg) must fail closed under default require_complete_predicate_matrix=True
        legacy_thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.0,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-ref-1",
            require_powered_groups=True,
        )
        cmp_incomplete = compare_arms(r_b1, r_ft1, predeclared_thresholds=legacy_thresh)
        self.assertFalse(cmp_incomplete.accepted_efficacy_claim)
        self.assertIn("INCOMPLETE_FT1_PREDICATE_MATRIX", cmp_incomplete.regression_flags)

    def test_compare_arms_enforces_mrr_critical_slices_hn_and_matrix_evaluator(self) -> None:
        self.assertTrue(
            hasattr(eval_harness, "evaluate_ft1_predicate_matrix"),
            "evaluate_ft1_predicate_matrix must exist in eval_harness",
        )
        self.assertTrue(
            hasattr(eval_harness, "PowerAssumptionSpec"),
            "PowerAssumptionSpec must exist in eval_harness",
        )
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=32, include_critical_slices=True)
        b_rank = {}
        c_rank_bad_mrr_and_slice = {}
        r0_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            # B1 gets pos at rank 2 (P@5=0.2, MRR=0.5) except critical slice gets rank 1
            if q.concept_id == "arabesque":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1"), RankedRow(pos_id, 2, 0.8, "sp-b1")]
                r0_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-r0"), RankedRow(pos_id, 2, 0.8, "sp-r0")]
                # FT1 puts pos at rank 1 -> higher P@5? No, both P@5=0.2; let's vary MRR and regress critical slice!
                c_rank_bad_mrr_and_slice[q.query_id] = [
                    RankedRow(neg_id, 1, 0.9, "sp-ft1"),
                    RankedRow(pos_id, 2, 0.8, "sp-ft1"),
                ]
            else:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                r0_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-r0")]
                c_rank_bad_mrr_and_slice[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_r0 = evaluate_arm_rankings(
            bundle, arm_id="R0", space_id="sp-r0", query_space_id="sp-r0",
            rankings_by_query=r0_rank, split="test", query_group_ids=qmap,
        )
        r_ft1_bad = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank_bad_mrr_and_slice, split="test", query_group_ids=qmap,
        )

        power_spec = eval_harness.PowerAssumptionSpec(
            target_delta=0.10,
            assumed_sigma_delta=0.20,
            alpha=0.05,
            target_power=0.80,
            two_sided=True,
        )
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.0,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-ref-test",
            require_powered_groups=True,
            min_mrr_gain=0.05,
            max_hard_negative_confusion_increase=0.0,
            critical_slice_noninferiority_bounds={
                "concept_family:setting_garment": 0.05,
                "concept_family:non_ballet": 0.05,
            },
            require_paired_ci_positive=True,
            min_groups=10,
            power_spec=power_spec,
            min_r0_p_at_5_margin=0.05,
            max_video_p_at_5_regression=0.03,
            require_complete_predicate_matrix=True,
        )
        matrix_rep = eval_harness.evaluate_ft1_predicate_matrix(
            r_b1,
            r_ft1_bad,
            predeclared_thresholds=thresh,
            r0_report=r_r0,
            image_only_space_scoped=True,
        )
        self.assertFalse(matrix_rep.accepted_efficacy_claim)
        self.assertIn("MRR_GAIN_BELOW_THRESHOLD", matrix_rep.regression_flags)
        self.assertIn("CRITICAL_SLICE_REGRESSION:concept_family:setting_garment", matrix_rep.regression_flags)
        self.assertIn("CRITICAL_SLICE_REGRESSION:concept_family:non_ballet", matrix_rep.regression_flags)
        self.assertIn("R0_MARGIN_BELOW_THRESHOLD", matrix_rep.regression_flags)

    def test_evaluate_ft1_predicate_matrix_accepts_only_when_all_7_predicates_pass_and_checks_video(self) -> None:
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=32, include_critical_slices=True)
        b_rank = {}
        r0_rank = {}
        c_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.concept_id == "arabesque":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1")]
                r0_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-r0")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1")]
            else:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                r0_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-r0")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_r0 = evaluate_arm_rankings(
            bundle, arm_id="R0", space_id="sp-r0", query_space_id="sp-r0",
            rankings_by_query=r0_rank, split="test", query_group_ids=qmap,
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test", query_group_ids=qmap,
        )

        power_spec = eval_harness.PowerAssumptionSpec(
            target_delta=0.10,
            assumed_sigma_delta=0.20,
            alpha=0.05,
            target_power=0.80,
            two_sided=True,
        )
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.10,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-ref-full",
            require_powered_groups=True,
            min_mrr_gain=0.05,
            max_hard_negative_confusion_increase=0.0,
            critical_slice_noninferiority_bounds={
                "concept_family:setting_garment": 0.05,
                "concept_family:non_ballet": 0.05,
            },
            require_paired_ci_positive=True,
            min_groups=10,
            power_spec=power_spec,
            min_r0_p_at_5_margin=0.05,
            max_video_p_at_5_regression=0.03,
            require_complete_predicate_matrix=True,
        )
        # Standalone compare_arms still withholds full FT1 claim because R0 + video require matrix evaluator
        cmp_standalone = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh)
        self.assertFalse(cmp_standalone.accepted_efficacy_claim)
        self.assertIn("MULTI_ARM_PREDICATES_REQUIRE_MATRIX_EVALUATOR", cmp_standalone.regression_flags)

        # Scoped pairwise compare_arms with require_complete_predicate_matrix=False passes
        thresh_pairwise = replace(thresh, require_complete_predicate_matrix=False)
        cmp_pairwise = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh_pairwise)
        self.assertTrue(cmp_pairwise.accepted_efficacy_claim, cmp_pairwise.regression_flags)

        # Full matrix without video reports and without image_only_space_scoped fails closed
        m_no_vid = eval_harness.evaluate_ft1_predicate_matrix(
            r_b1, r_ft1, predeclared_thresholds=thresh, r0_report=r_r0, image_only_space_scoped=False,
        )
        self.assertFalse(m_no_vid.accepted_efficacy_claim)
        self.assertIn("VIDEO_NONREGRESSION_NOT_VERIFIED", m_no_vid.regression_flags)

        # Full matrix with video regression > 0.03 fails closed
        m_bad_vid = eval_harness.evaluate_ft1_predicate_matrix(
            r_b1, r_ft1,
            predeclared_thresholds=thresh,
            r0_report=r_r0,
            video_baseline_report=r_ft1,
            video_candidate_report=r_b1,
            image_only_space_scoped=False,
        )
        self.assertFalse(m_bad_vid.accepted_efficacy_claim)
        self.assertIn("VIDEO_NONREGRESSION_FAILED", m_bad_vid.regression_flags)

        # Full matrix with image_only_space_scoped=True passes all 7 predicates
        m_ok = eval_harness.evaluate_ft1_predicate_matrix(
            r_b1, r_ft1, predeclared_thresholds=thresh, r0_report=r_r0, image_only_space_scoped=True,
        )
        self.assertTrue(m_ok.accepted_efficacy_claim, m_ok.regression_flags)
        self.assertTrue(all(m_ok.predicate_results.values()), m_ok.predicate_results)


class TestFinding2GroupBootstrapIndependence(unittest.TestCase):
    """Finding 2: Eliminate 1:N query-to-group fan-out & verify observation independence."""

    def test_no_query_to_group_fanout_when_query_group_ids_none(self) -> None:
        # 2 queries each matching 3 different candidate groups: must NOT produce n_groups = 6!
        samples = [
            _make_sample("smp-tr", group_id="grp-tr", idx=1),
            _make_sample("smp-va", group_id="grp-va", idx=2),
        ]
        splits = {"smp-tr": "train", "smp-va": "val"}
        judgments = []
        for g in range(6):
            sid = f"smp-te-{g}"
            samples.append(_make_sample(sid, group_id=f"grp-te-{g}", idx=10 + g))
            splits[sid] = "test"
            qid = "q-1" if g < 3 else "q-2"
            judgments.append(
                JudgmentRecord(qid, sid, "rev-1", "STRICT", 3, "VISUALLY_OBSERVED", "OBSERVED", "v1", False)
            )
        # Shared irrelevant candidate across both queries
        samples.append(_make_sample("smp-shared", group_id="grp-shared", idx=99))
        splits["smp-shared"] = "test"
        judgments.append(JudgmentRecord("q-1", "smp-shared", "rev-1", "IRRELEVANT", 0, "VISUALLY_OBSERVED", "OBSERVED", "v1", False))
        judgments.append(JudgmentRecord("q-2", "smp-shared", "rev-1", "IRRELEVANT", 0, "VISUALLY_OBSERVED", "OBSERVED", "v1", False))

        bundle = DatasetBundle(
            bundle_id="fanout-check",
            samples=tuple(samples),
            concepts=(ConceptSpec("arabesque", "arabesque", "static_pose", "d", ("arabesk",), "v", ()),),
            queries=(
                QuerySpec("q-1", "arabesque one", "FR", "arabesque", "image", True, True),
                QuerySpec("q-2", "arabesque two", "EN", "arabesque", "image", True, True),
            ),
            judgments=tuple(judgments),
            triplets=(),
            split_by_sample_id=splits,
            synthetic_only=False,
            human_gold_accepted=True,
        )
        rep = evaluate_arm_rankings(
            bundle,
            arm_id="B0",
            space_id="sp-b0",
            query_space_id="sp-b0",
            rankings_by_query={
                "q-1": [RankedRow("smp-te-0", 1, 0.9, "sp-b0")],
                "q-2": [RankedRow("smp-te-3", 1, 0.9, "sp-b0")],
            },
            split="test",
        )
        # Must aggregate 1 unit per query_id (2, NOT 6 or 7)
        self.assertEqual(rep.overall.strict.bootstrap_p_at_5.n_groups, 2)
        self.assertFalse(rep.observation_independence_verified)
        self.assertEqual(rep.observation_independence_status, "SHARED_POOL_MULTI_GROUP_FANOUT_BLOCKED")
        self.assertIsNotNone(rep.candidate_cluster_diagnostics)
        self.assertGreaterEqual(rep.candidate_cluster_diagnostics.component_count, 7)

    def test_explicit_query_group_ids_rejects_fanout_collections_and_missing_keys(self) -> None:
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=10, include_critical_slices=False)
        rankings = {
            q.query_id: [RankedRow(f"smp-pos-{int(q.query_id.split('-')[-1]):03d}", 1, 0.9, "sp-b0")]
            for q in bundle.queries
        }
        with self.assertRaisesRegex(ValueError, "INVALID_QUERY_GROUP_IDS"):
            evaluate_arm_rankings(
                bundle, arm_id="B0", space_id="sp-b0", query_space_id="sp-b0",
                rankings_by_query=rankings, split="test",
                query_group_ids={"q-000": ("g1", "g2")},  # type: ignore[arg-type]
            )
        bad_missing = {k: v for k, v in qmap.items() if k != "q-000"}
        with self.assertRaisesRegex(ValueError, "INVALID_QUERY_GROUP_IDS"):
            evaluate_arm_rankings(
                bundle, arm_id="B0", space_id="sp-b0", query_space_id="sp-b0",
                rankings_by_query=rankings, split="test",
                query_group_ids=bad_missing,
            )


class TestFinding3StatisticalPowerSeparation(unittest.TestCase):
    """Finding 3: Separate >= 10 bootstrap floor from assumption-backed statistical power."""

    def test_assess_statistical_power_distinguishes_statuses_and_compare_arms_blocks_unverified_power(self) -> None:
        self.assertTrue(hasattr(eval_harness, "assess_statistical_power"))
        self.assertTrue(hasattr(eval_harness, "PowerAssumptionSpec"))

        under = eval_harness.assess_statistical_power(9, None)
        self.assertEqual(under.power_status, "UNDERPOWERED_EXPLORATORY")

        unverified = eval_harness.assess_statistical_power(28, None)
        self.assertEqual(unverified.power_status, "EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED")

        spec = eval_harness.PowerAssumptionSpec(
            target_delta=0.10,
            assumed_sigma_delta=0.20,
            alpha=0.05,
            target_power=0.80,
            two_sided=True,
        )
        # Two-sided sigma=0.20, delta=0.10 requires 32 groups, so 28 is UNDERPOWERED_EXPLORATORY!
        too_few = eval_harness.assess_statistical_power(28, spec)
        self.assertEqual(too_few.required_groups, 32)
        self.assertEqual(too_few.power_status, "UNDERPOWERED_EXPLORATORY")

        met = eval_harness.assess_statistical_power(32, spec)
        self.assertEqual(met.power_status, "CONDITIONAL_POWER_ASSUMPTIONS_MET")

        # compare_arms must block promotion when n_groups=12 (>10) but power_spec is None
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=12, include_critical_slices=True)
        b_rank = {
            q.query_id: [RankedRow(f"smp-neg-{int(q.query_id.split('-')[-1]):03d}", 1, 0.9, "sp-b1")]
            for q in bundle.queries
        }
        c_rank = {
            q.query_id: [RankedRow(f"smp-pos-{int(q.query_id.split('-')[-1]):03d}", 1, 0.9, "sp-ft1")]
            for q in bundle.queries
        }
        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test", query_group_ids=qmap,
        )
        thresh_no_power = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.10,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-ref-no-power",
            require_powered_groups=True,
            min_mrr_gain=0.05,
            max_hard_negative_confusion_increase=0.0,
            critical_slice_noninferiority_bounds={
                "concept_family:setting_garment": 0.05,
                "concept_family:non_ballet": 0.05,
            },
            require_paired_ci_positive=True,
            require_complete_predicate_matrix=False,
        )
        cmp_rep = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh_no_power)
        self.assertFalse(cmp_rep.accepted_efficacy_claim)
        self.assertIn("POWER_ASSUMPTIONS_UNVERIFIED_BLOCKS_PROMOTION", cmp_rep.regression_flags)


class TestFinding4PairedCIAndHardNegativeResolution(unittest.TestCase):
    """Finding 4: paired_group_bootstrap_ci, ConceptSpec.hard_negatives resolution, and HN delta."""

    def test_paired_bootstrap_ci_and_concept_hard_negatives_on_test(self) -> None:
        self.assertTrue(hasattr(eval_harness, "paired_group_bootstrap_ci"))
        ci = eval_harness.paired_group_bootstrap_ci(
            {f"c{i}": 0.0 for i in range(12)},
            {f"c{i}": 0.2 for i in range(12)},
        )
        self.assertAlmostEqual(ci.mean, 0.2, places=6)
        self.assertGreater(ci.ci_low, 0.0)

        bundle, qmap = _build_powered_cluster_bundle(
            n_clusters=10,
            include_critical_slices=False,
            include_hard_negative_hits=True,
        )
        # Note: triplets exist ONLY on train; attitude_derriere sample smp-neg-000 is STRICT for attitude_derriere,
        # and ConceptSpec("arabesque").hard_negatives = ("attitude_derriere",).
        # Even if we omit IRRELEVANT judgment or use ConceptSpec resolution, let's test a bundle where
        # smp-neg-000 is NOT judged on q-000 directly (or is judged BROAD_ONLY/UNKNOWN) while being STRICT on attitude_derriere:
        filtered_judgments = tuple(
            j for j in bundle.judgments
            if not (j.query_id == "q-000" and j.sample_id == "smp-neg-000")
        )
        bundle_no_irrel = replace(bundle, judgments=filtered_judgments)
        rankings_bad = {}
        rankings_good = {}
        for q in bundle_no_irrel.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.query_id == "q-000":
                rankings_bad[q.query_id] = [RankedRow(neg_id, 1, 0.99, "sp-b"), RankedRow(pos_id, 2, 0.5, "sp-b")]
                rankings_good[q.query_id] = [RankedRow(pos_id, 1, 0.99, "sp-c")]
            elif q.concept_id == "arabesque":
                rankings_bad[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b")]
                rankings_good[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-c")]
            else:
                rankings_bad[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b")]
                rankings_good[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-c")]

        rep_bad = evaluate_arm_rankings(
            bundle_no_irrel, arm_id="B1", space_id="sp-b", query_space_id="sp-b",
            rankings_by_query=rankings_bad, split="test", query_group_ids=qmap,
        )
        rep_good = evaluate_arm_rankings(
            bundle_no_irrel, arm_id="FT1", space_id="sp-c", query_space_id="sp-c",
            rankings_by_query=rankings_good, split="test", query_group_ids=qmap,
        )
        self.assertGreater(rep_bad.overall.hard_negative_confusion_rate, 0.0)
        self.assertEqual(rep_good.overall.hard_negative_confusion_rate, 0.0)
        cmp_hn = compare_arms(rep_good, rep_bad)
        self.assertGreater(cmp_hn.delta_hard_negative_confusion_rate, 0.0)
        self.assertTrue(
            any(f.startswith("REGRESSION_HARD_NEGATIVE_CONFUSION:") for f in cmp_hn.regression_flags),
            cmp_hn.regression_flags,
        )


class TestFinding5MNRLMultiLabelCompatibility(unittest.TestCase):
    """Finding 5: validate_mnrl_batches multi-label positive/negative/unknown compatibility."""

    def test_validate_mnrl_batches_rejects_multilabel_false_negatives_and_unknowns(self) -> None:
        self.assertTrue(hasattr(ft0_package, "build_sample_concept_maps"))

        t_arabesque = TripletRecord("t-1", "arabesque", "arabesque", "smp-multi", "smp-neg-a", "train", "hard_neg")
        t_pointe = TripletRecord("t-2", "pointe", "pointe_demi_pointe", "smp-pointe-only", "smp-neg-p", "train", "hard_neg")

        # smp-multi satisfies BOTH arabesque AND pointe_demi_pointe!
        pos_map = {
            "smp-multi": {"arabesque", "pointe_demi_pointe"},
            "smp-pointe-only": {"pointe_demi_pointe"},
        }
        with self.assertRaisesRegex(ValueError, "MNRL_MULTILABEL_IN_BATCH_FALSE_NEGATIVE"):
            validate_mnrl_batches(
                [t_arabesque, t_pointe],
                batch_size=2,
                sample_positive_concepts=pos_map,
            )

        # Duplicate positive_sample_id across different concepts in batch > 1
        t_other = TripletRecord("t-3", "tutu", "tutu", "smp-multi", "smp-neg-t", "train", "hard_neg")
        with self.assertRaisesRegex(ValueError, "MNRL_IN_BATCH_DUPLICATE_POSITIVE"):
            validate_mnrl_batches(
                [t_arabesque, t_other],
                batch_size=2,
                sample_positive_concepts={"smp-multi": {"arabesque"}, "smp-neg-a": set()},
            )

        # Explicit negative that is UNKNOWN for concept must fail even at batch_size=1
        with self.assertRaisesRegex(ValueError, "MNRL_EXPLICIT_NEGATIVE_UNKNOWN"):
            validate_mnrl_batches(
                [t_arabesque],
                batch_size=1,
                sample_unknown_concepts={"smp-neg-a": {"arabesque"}},
            )

        # Explicit negative unverified when require_explicit_negative_verified=True
        with self.assertRaisesRegex(ValueError, "MNRL_EXPLICIT_NEGATIVE_UNVERIFIED"):
            validate_mnrl_batches(
                [t_arabesque],
                batch_size=1,
                sample_negative_concepts={},
                require_explicit_negative_verified=True,
            )

    def test_build_sample_concept_maps_wired_into_run_ft0_dry_run(self) -> None:
        samples = (
            _make_sample("smp-tr-1", group_id="g1", idx=1),
            _make_sample("smp-tr-2", group_id="g2", idx=2),
            _make_sample("smp-va-1", group_id="g3", idx=3),
            _make_sample("smp-te-1", group_id="g4", idx=4),
        )
        splits = {"smp-tr-1": "train", "smp-tr-2": "train", "smp-va-1": "val", "smp-te-1": "test"}
        concepts = (
            ConceptSpec("arabesque", "arabesque", "static_pose", "d", ("arabesk",), "v", ()),
            ConceptSpec("pointe_demi_pointe", "pointe", "static_pose", "d", ("puant",), "v", ()),
        )
        queries = (QuerySpec("q-p", "pointe", "FR", "pointe_demi_pointe", "image", True, True),)
        # t-1 uses smp-tr-2 as explicit negative for arabesque, while t-2 uses smp-tr-2 as positive for pointe;
        # AND smp-tr-2 is judged STRICT positive for arabesque in judgments -> run_ft0_dry_run must reject!
        judgments = (
            JudgmentRecord("q-p", "smp-te-1", "rev-1", "STRICT", 3, "VISUALLY_OBSERVED", "OBSERVED", "v1", False),
            JudgmentRecord("q-p", "smp-tr-2", "rev-1", "UNKNOWN", None, "VISUALLY_OBSERVED", "OBSERVED", "v1", False),
        )
        triplets = (
            TripletRecord("t-1", "pointe", "pointe_demi_pointe", "smp-tr-1", "smp-tr-2", "train", "hard_neg"),
        )
        bundle = DatasetBundle(
            bundle_id="ft0-collision-bundle",
            samples=samples,
            concepts=concepts,
            queries=queries,
            judgments=judgments,
            triplets=triplets,
            split_by_sample_id=splits,
            synthetic_only=False,
            human_gold_accepted=True,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaisesRegex(ValueError, "MNRL_EXPLICIT_NEGATIVE_UNKNOWN"):
                run_ft0_dry_run(
                    bundle,
                    FT0Config(isolated_output_dir=str(Path(tmpdir) / "ckpt")),
                    FT0AuthorizationPacket(),
                    Path(tmpdir),
                )


class TestFinding6GradientAccumulationNegativePool(unittest.TestCase):
    """Finding 6: Gradient accumulation does NOT expand the per-anchor contrastive negative pool."""

    def test_describe_mnrl_negative_pool_separates_effective_batch_from_negatives(self) -> None:
        self.assertTrue(hasattr(ft0_package, "describe_mnrl_negative_pool"))
        s1 = ft0_package.describe_mnrl_negative_pool(
            per_device_train_batch_size=6,
            gradient_accumulation_steps=1,
            explicit_negatives_per_triplet=1,
        )
        s4 = ft0_package.describe_mnrl_negative_pool(
            per_device_train_batch_size=6,
            gradient_accumulation_steps=4,
            explicit_negatives_per_triplet=1,
        )
        self.assertEqual(s1.optimizer_effective_batch_size, 6)
        self.assertEqual(s4.optimizer_effective_batch_size, 24)
        self.assertEqual(s1.in_batch_negatives_per_anchor, 5)
        self.assertEqual(s4.in_batch_negatives_per_anchor, 5)
        self.assertEqual(s4.contrastive_negatives_per_anchor, 6)
        self.assertFalse(s4.gradient_accumulation_expands_negative_pool)


class TestChallengerGate2BoundaryDefects(unittest.TestCase):
    """Regression tests for Gate 2 Empirical Challenger boundary defects."""

    def test_compare_arms_blocks_hard_negative_regression_even_when_max_hn_none(self) -> None:
        bundle, qmap = _build_powered_cluster_bundle(
            n_clusters=32,
            include_critical_slices=True,
            include_hard_negative_hits=True,
        )
        b_rank = {}
        c_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.concept_id == "arabesque":
                # Baseline has pos at rank 2 (no HN in top 1? Wait: put pos at rank 1 and no neg in baseline,
                # vs candidate puts pos at rank 1 PLUS neg (hard negative) at rank 2 -> candidate has higher HN confusion!)
                # Better: Baseline puts unrelated/no rank-10 neg, or baseline puts pos at rank 2 without neg, candidate puts pos at rank 1 + neg at rank 2.
                #Wait: to make delta_p_at_5 > 0 too:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1"), RankedRow(neg_id, 2, 0.8, "sp-ft1")]
            elif q.concept_id == "attitude_derriere":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-ft1")]
            else:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test", query_group_ids=qmap,
        )
        power_spec = eval_harness.PowerAssumptionSpec(
            target_delta=0.10,
            assumed_sigma_delta=0.20,
            alpha=0.05,
            target_power=0.80,
            two_sided=True,
        )
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.0,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-hn-none",
            require_powered_groups=True,
            min_mrr_gain=0.0,
            max_hard_negative_confusion_increase=None,
            critical_slice_noninferiority_bounds={
                "concept_family:setting_garment": 0.05,
                "concept_family:non_ballet": 0.05,
            },
            require_paired_ci_positive=False,
            power_spec=power_spec,
            require_complete_predicate_matrix=False,
        )
        cmp_rep = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh)
        self.assertGreater(cmp_rep.delta_hard_negative_confusion_rate, 0.0)
        self.assertTrue(
            any(f.startswith("REGRESSION_HARD_NEGATIVE_CONFUSION:") for f in cmp_rep.regression_flags)
        )
        self.assertFalse(cmp_rep.predicate_results["hard_negative_confusion_guard"])
        self.assertFalse(cmp_rep.accepted_efficacy_claim)

    def test_compare_arms_blocks_swapped_query_cluster_maps(self) -> None:
        bundle, qmap = _build_powered_cluster_bundle(n_clusters=32, include_critical_slices=True)
        # Swap two cluster assignments in candidate map while keeping exact same cluster ID set
        qmap_swapped = dict(qmap)
        qmap_swapped["q-000"], qmap_swapped["q-001"] = qmap["q-001"], qmap["q-000"]

        b_rank = {}
        c_rank = {}
        for q in bundle.queries:
            c_idx = int(q.query_id.split("-")[-1])
            pos_id = f"smp-pos-{c_idx:03d}"
            neg_id = f"smp-neg-{c_idx:03d}"
            if q.concept_id == "arabesque":
                b_rank[q.query_id] = [RankedRow(neg_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1")]
            else:
                b_rank[q.query_id] = [RankedRow(pos_id, 1, 0.9, "sp-b1")]
                c_rank[q.query_id] = [RankedRow(pos_id, 1, 0.95, "sp-ft1")]

        r_b1 = evaluate_arm_rankings(
            bundle, arm_id="B1", space_id="sp-b1", query_space_id="sp-b1",
            rankings_by_query=b_rank, split="test", query_group_ids=qmap,
        )
        r_ft1 = evaluate_arm_rankings(
            bundle, arm_id="FT1", space_id="sp-ft1", query_space_id="sp-ft1",
            rankings_by_query=c_rank, split="test", query_group_ids=qmap_swapped,
        )
        power_spec = eval_harness.PowerAssumptionSpec(0.10, 0.20, 0.05, 0.80, True)
        thresh = PredeclaredThresholds(
            min_strict_p_at_5_gain=0.10,
            max_broad_p_at_5_regression=0.05,
            owner_approved_ref="owner-cluster-parity",
            require_powered_groups=True,
            min_mrr_gain=0.05,
            max_hard_negative_confusion_increase=0.0,
            critical_slice_noninferiority_bounds={
                "concept_family:setting_garment": 0.05,
                "concept_family:non_ballet": 0.05,
            },
            require_paired_ci_positive=True,
            power_spec=power_spec,
            require_complete_predicate_matrix=False,
        )
        cmp_rep = compare_arms(r_b1, r_ft1, predeclared_thresholds=thresh)
        self.assertIn("QUERY_CLUSTER_MAP_MISMATCH", cmp_rep.regression_flags)
        self.assertIsNone(cmp_rep.paired_group_delta_p_at_5_ci)
        self.assertFalse(cmp_rep.accepted_efficacy_claim)

    def test_power_assumption_spec_rejects_extreme_underflow_overflow_and_power_le_alpha(self) -> None:
        with self.assertRaises(ValueError):
            eval_harness.assess_statistical_power(
                32, eval_harness.PowerAssumptionSpec(0.1, 0.2, alpha=1e-17)
            )
        with self.assertRaises(ValueError):
            eval_harness.assess_statistical_power(
                32, eval_harness.PowerAssumptionSpec(1e-10, 1e300)
            )
        with self.assertRaises(ValueError):
            eval_harness.PowerAssumptionSpec(0.1, 0.2, alpha=0.10, target_power=0.05, two_sided=True)
        with self.assertRaises(ValueError):
            eval_harness.PowerAssumptionSpec(0.1, 0.2, alpha=0.90, target_power=0.10)

    def test_validate_mnrl_batches_rejects_irrelevant_positive(self) -> None:
        t1 = TripletRecord("t1", "a1", "arabesque", "smp-1", "smp-2", "train", "hn")
        with self.assertRaisesRegex(ValueError, "MNRL_POSITIVE_IS_IRRELEVANT"):
            validate_mnrl_batches(
                [t1],
                1,
                sample_negative_concepts={"smp-1": {"arabesque"}, "smp-2": {"arabesque"}},
                require_explicit_negative_verified=True,
            )


class TestLaneAPathAndImportHygiene(unittest.TestCase):
    """Path hygiene (zero user-home literals) and stdlib+NumPy-only import hygiene."""

    def test_zero_hardcoded_users_literals(self) -> None:
        targets = (
            REPO_ROOT / "experiments" / "eg2_research" / "eval_harness.py",
            REPO_ROOT / "experiments" / "eg2_research" / "ft0_package.py",
            RESEARCH_DIR / "11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md",
            RESEARCH_DIR / "15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md",
            Path(__file__),
        )
        for path in targets:
            with self.subTest(path=str(path)):
                self.assertTrue(path.is_file(), f"Missing target file: {path}")
                content = path.read_text(encoding="utf-8")
                self.assertNotIn(
                    FORBIDDEN_USER_HOME_PREFIX,
                    content,
                    f"Hardcoded user-home literal found in {path}",
                )

    def test_fresh_subprocess_import_hygiene(self) -> None:
        code = (
            "import sys; "
            "import eg2_research.eval_harness; "
            "import eg2_research.ft0_package; "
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


if __name__ == "__main__":
    unittest.main()
