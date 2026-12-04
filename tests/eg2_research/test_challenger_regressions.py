"""Adversarial & boundary regression tests authored by Gate 2 Challenger."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

from eg2_research.baselines import (
    LexicalSidecarIndex,
    expand_query_variants,
    rrf_fuse,
)
from eg2_research.cli import _build_rankings_for_bundle, load_dataset_bundle_json
from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
    TripletRecord,
    validate_dataset_bundle,
    validate_group_disjoint_splits,
)
from eg2_research.eval_harness import (
    RankedRow,
    evaluate_arm_rankings,
    group_bootstrap_ci,
)
from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    check_authorization_gate,
    run_ft0_dry_run,
    validate_mnrl_batches,
)
from eg2_research.mediapipe_boundary import PoseObservation
from eg2_research.provenance import (
    SpaceIsolationError,
    TemporalCoordinate,
    assert_space_isolated,
    build_eg2_space,
    validate_pts_manifest,
)
from eg2_research.synthetic_fixtures import build_m2_synthetic_fixture_suite


def _rights() -> RightsRecord:
    return RightsRecord(
        rights_cleared=True,
        training_cleared=True,
        cloud_transfer_cleared=False,
        minors_excluded=True,
        license_or_grant_ref="synthetic-cc0",
        pii_redacted=True,
    )


def _sample(
    sample_id: str,
    *,
    source_id: str | None = None,
    group_id: str | None = None,
    performer_group_id: str | None = None,
    session_id: str | None = None,
    derived_from_asset_id: str | None = None,
    rev_char: str = "a",
) -> SampleRecord:
    return SampleRecord(
        sample_id=sample_id,
        source_id=source_id or f"src-{sample_id}",
        source_revision_sha256=(rev_char * 64)[:64],
        group_id=group_id or f"grp-{sample_id}",
        performer_group_id=performer_group_id or f"perf-{sample_id}",
        session_id=session_id or f"sess-{sample_id}",
        derived_from_asset_id=derived_from_asset_id,
        modality="image",
        temporal=None,
        rights=_rights(),
        synthetic_only=True,
    )


class TestChallengerInvariantRegressions(unittest.TestCase):
    """Passing boundary tests locking down critical M0/M1/M2 invariants."""

    def test_transitive_multihop_leakage_across_axes_rejected(self) -> None:
        # A -> B (session_id), B -> C (performer_group_id), C -> D (derived_from_asset_id)
        s_a = _sample("sA", session_id="shared-sess", rev_char="1")
        s_b = _sample("sB", session_id="shared-sess", performer_group_id="shared-perf", rev_char="2")
        s_c = _sample("sC", performer_group_id="shared-perf", rev_char="3")
        s_d = _sample("sD", derived_from_asset_id="sC", rev_char="4")
        s_v = _sample("sV", rev_char="5")
        s_t = _sample("sT", rev_char="6")
        with self.assertRaises(SplitLeakageError):
            validate_group_disjoint_splits(
                [s_a, s_b, s_c, s_d, s_v, s_t],
                {"sA": "train", "sB": "train", "sC": "train", "sD": "test", "sV": "val", "sT": "test"},
            )

    def test_vfr_rational_precision_and_unsorted_ffprobe_ordinal_rejected(self) -> None:
        tc = TemporalCoordinate(
            stream_index=0,
            timebase_num=1001,
            timebase_den=30000,
            start_pts=300,
            end_pts_exclusive=480,
            selected_frame_pts=(300, 333, 367),
        )
        self.assertEqual(tc.pts_rational_start(), Fraction(1001, 100))
        self.assertNotEqual(Fraction(1001, 100), Fraction(300 * (1001.0 / 30000.0)))

        manifest = {
            "schema_version": 1,
            "source_sha256": "a" * 64,
            "video_stream_selector": "v:0",
            "stream_index": 0,
            "first_pts": 0,
            "width": 1920,
            "height": 1080,
            "time_base": "1/30",
            "duration": "10",
            "coverage_seconds": "10",
            "complete": True,
            "coverage_end_pts": 300,
            "frame_records": [
                {"presentation_ordinal": 0, "ffprobe_ordinal": 5, "pts": 0},
                {"presentation_ordinal": 1, "ffprobe_ordinal": 2, "pts": 0},
            ],
        }
        with self.assertRaises(ValueError):
            validate_pts_manifest(manifest)

    def test_eval_harness_unknown_unjudged_no_positive_cross_space_and_bootstrap(self) -> None:
        s_tr = _sample("s_tr", rev_char="1")
        s_va = _sample("s_va", rev_char="2")
        s_u = _sample("s_u", rev_char="3")
        s_pos = _sample("s_pos", rev_char="4")
        s_irr = _sample("s_irr", rev_char="5")
        q_unk = QuerySpec("q_unk", "arabesque", "FR", "arabesque", "image", True, True)
        q_unj = QuerySpec("q_unj", "retire", "FR", "retire", "image", False, None)
        q_nop = QuerySpec("q_nop", "non ballet", "EN", "non_ballet", "image", True, False)

        bundle = DatasetBundle(
            bundle_id="eval-probe",
            samples=(s_tr, s_va, s_u, s_pos, s_irr),
            concepts=(
                ConceptSpec("arabesque", "arabesque", "static_pose", "d", ("arabesk",), "v", ("s_irr",)),
                ConceptSpec("retire", "retiré", "static_pose", "d", ("retire",), "v", ("s_irr",)),
                ConceptSpec("non_ballet", "non ballet", "non_ballet", "d", ("nb",), "v", ()),
            ),
            queries=(q_unk, q_unj, q_nop),
            judgments=(
                JudgmentRecord("q_unk", "s_u", "r", "UNKNOWN", None, None),
                JudgmentRecord("q_unk", "s_pos", "r", "STRICT", 3, None),
                JudgmentRecord("q_unk", "s_irr", "r", "IRRELEVANT", 0, None),
                JudgmentRecord("q_unj", "s_u", "r", "UNJUDGED", None, None),
                JudgmentRecord("q_nop", "s_u", "r", "IRRELEVANT", 0, None),
                JudgmentRecord("q_nop", "s_pos", "r", "IRRELEVANT", 0, None),
                JudgmentRecord("q_nop", "s_irr", "r", "IRRELEVANT", 0, None),
            ),
            triplets=(),
            split_by_sample_id={"s_tr": "train", "s_va": "val", "s_u": "test", "s_pos": "test", "s_irr": "test"},
            synthetic_only=True,
        )
        sp = "sp-1"
        rankings = {
            "q_unk": [RankedRow("s_u", 1, 0.9, sp), RankedRow("s_pos", 2, 0.8, sp)],
            "q_unj": [RankedRow("s_u", 1, 0.9, sp)],
            "q_nop": [RankedRow("s_u", 1, 0.9, sp), RankedRow("s_pos", 2, 0.8, sp)],
        }
        rep = evaluate_arm_rankings(bundle, arm_id="B0", space_id=sp, query_space_id=sp, rankings_by_query=rankings, split="test")
        d_unk = rep.per_query["q_unk"]
        self.assertIsNotNone(d_unk.strict_metrics)
        self.assertEqual(d_unk.strict_metrics["P@1"], 0.0)
        self.assertEqual(d_unk.strict_metrics["RR"], 0.5)
        self.assertIsNone(d_unk.strict_metrics["recall"])
        self.assertEqual(d_unk.ndcg_scope, "JUDGED_SUBSET_ONLY")
        self.assertEqual(rep.per_query["q_unj"].population_strict, "unjudged")
        self.assertIsNone(rep.per_query["q_unj"].strict_metrics)
        self.assertEqual(rep.per_query["q_nop"].population_strict, "no_positive")

        with self.assertRaises(SpaceIsolationError):
            evaluate_arm_rankings(
                bundle,
                arm_id="B0",
                space_id=sp,
                query_space_id=sp,
                rankings_by_query={"q_unk": [RankedRow("s_u", 1, 0.9, sp), RankedRow("s_pos", 2, 0.8, "sp-OTHER")]},
                split="test",
            )

        with self.assertRaises(ValueError):
            evaluate_arm_rankings(
                bundle, arm_id="B0", space_id=sp, query_space_id=sp,
                rankings_by_query=rankings, split="test", strict_fail_on_unjudged=True,
            )

        self.assertEqual(group_bootstrap_ci([0.5]).power_status, "UNDERPOWERED_EXPLORATORY")
        self.assertEqual(group_bootstrap_ci([0.1] * 9).power_status, "UNDERPOWERED_EXPLORATORY")
        self.assertEqual(group_bootstrap_ci([0.1] * 10).power_status, "GROUP_BOOTSTRAP_OBSERVED")

    def test_fts5_injection_nfd_nfc_zero_match_and_rrf_determinism(self) -> None:
        with LexicalSidecarIndex(":memory:") as idx:
            idx.add_document("c1", "g1", "plié arabesque développé")
            for q in ("OR", "NOT", "NEAR", "*", '"', ":", "'", "arabesque OR NOT foo:bar* 'baz'"):
                _ = idx.search(q, generation_id="g1")
            self.assertEqual(len(idx.search("plié", generation_id="g1")), 1)
            self.assertEqual(len(idx.search("plie\u0301", generation_id="g1")), 1)
            self.assertEqual(idx.search("no_such_ballet_term_xyz", generation_id="g1"), [])
        self.assertEqual(expand_query_variants("plie\u0301").matched_concepts, ("plie",))
        fused = rrf_fuse({"a": ["x2", "x1"], "b": ["x1", "x2"]})
        self.assertEqual([c.candidate_id for c in fused], ["x1", "x2"])

    def test_ft0_every_single_gate_boolean_sha_and_cap_blocks(self) -> None:
        valid_sha = "a" * 64
        cfg = FT0Config()
        valid_auth = FT0AuthorizationPacket(
            model_download_authorized=True,
            model_revision_pinned="rev-1",
            processor_revision_pinned="proc-1",
            weights_license_verified=True,
            environment_verified=True,
            dependencies_locked=True,
            dataset_rights_cleared=True,
            cloud_transfer_authorized=True,
            training_inputs_digest=valid_sha,
            training_inputs_summary="cleared",
            split_frozen_digest=valid_sha,
            trainable_parameters_spec="image_encoder.*",
            frozen_control_parameters_spec="text_encoder.*",
            compute_budget_authorized=True,
            accelerator_type="NVIDIA_L4_BF16",
            max_cu_cap=10.0,
            local_execution_root="outputs/eg2_research/ft0_exec",
            checkpoint_destination_isolated=True,
            retention_deletion_policy_ref="r3.1-retention-90d",
            disclosure_boundary_ref="r3.1-local-only",
            gradient_smoke_passed_on_dry_run=True,
            egress_disabled_verified=True,
            stop_conditions=("loss_nan",),
            r3_1_docs_reconciled=True,
            r3_1_decision_package_sha256=valid_sha,
            r3_1_ft0_checklist_sha256=valid_sha,
        )
        self.assertTrue(check_authorization_gate(cfg, valid_auth).authorized)
        for bad in (
            replace(valid_auth, r3_1_docs_reconciled=False),
            replace(valid_auth, model_download_authorized=False),
            replace(valid_auth, environment_verified=False),
            replace(valid_auth, dependencies_locked=False),
            replace(valid_auth, dataset_rights_cleared=False),
            replace(valid_auth, cloud_transfer_authorized=False),
            replace(valid_auth, compute_budget_authorized=False),
            replace(valid_auth, checkpoint_destination_isolated=False),
            replace(valid_auth, gradient_smoke_passed_on_dry_run=False),
            replace(valid_auth, egress_disabled_verified=False),
            replace(valid_auth, training_inputs_digest="a" * 63),
            replace(valid_auth, split_frozen_digest="A" * 64),
            replace(valid_auth, r3_1_decision_package_sha256="b" * 63),
            replace(valid_auth, r3_1_ft0_checklist_sha256="B" * 64),
            replace(valid_auth, max_cu_cap=0),
            replace(valid_auth, stop_conditions=()),
        ):
            res = check_authorization_gate(cfg, bad)
            self.assertFalse(res.authorized)
            self.assertEqual(res.status, "BLOCKED")

        with self.assertRaises(ValueError):
            validate_mnrl_batches(
                [
                    TripletRecord("t1", "q1", "arabesque", "s1", "s2", "train", "hn"),
                    TripletRecord("t2", "q2", "arabesque", "s3", "s4", "train", "hn"),
                ],
                batch_size=2,
            )

        suite = build_m2_synthetic_fixture_suite()
        smap = {s.sample_id: s for s in suite.bundle.samples}
        ft0_bundle = replace(
            suite.bundle,
            triplets=tuple(
                t for t in suite.bundle.triplets
                if smap[t.positive_sample_id].modality == "image"
                and smap[t.negative_sample_id].modality == "image"
            ),
        )
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            r1 = run_ft0_dry_run(ft0_bundle, cfg, FT0AuthorizationPacket(), Path(d1))
            r2 = run_ft0_dry_run(ft0_bundle, cfg, FT0AuthorizationPacket(), Path(d2))
            self.assertEqual(r1.receipt_digest, r2.receipt_digest)

    def test_space_isolation_and_mediapipe_boundary(self) -> None:
        base_sp = build_eg2_space(
            frozen_revision="rev1", weights_sha256="0" * 64, processor_digest="1" * 64,
            image_preprocessing_digest="2" * 64, text_preprocessing_contract="prompt=Retrieval-query",
            arm_id="B0", space_role="baseline_frozen",
        )
        same_sp = build_eg2_space(
            frozen_revision="rev1", weights_sha256="0" * 64, processor_digest="1" * 64,
            image_preprocessing_digest="2" * 64, text_preprocessing_contract="prompt=Retrieval-query",
            arm_id="FT0", space_role="adapted_isolated",
        )
        with self.assertRaises(SpaceIsolationError):
            assert_space_isolated(base_sp, same_sp)
        with self.assertRaises(ValueError):
            PoseObservation("s1", 0, 0, "NO_DETECTION", None, (), absence_claim_permitted=True)
        with self.assertRaises(ValueError):
            PoseObservation("s1", 0, 1, "DETECTED", 0.9, (), performer_identity_established=True)


class TestChallengerDiscoveredBugs(unittest.TestCase):
    """Failing regression tests proving real bugs found by Gate 2 Challenger."""

    def test_ft0_gate_nan_and_inf_max_cu_cap_fail_closed_without_crashing(self) -> None:
        valid_sha = "a" * 64
        cfg = FT0Config()
        for bad_cap in (float("nan"), float("inf"), float("-inf")):
            auth = FT0AuthorizationPacket(
                model_download_authorized=True,
                model_revision_pinned="rev-1",
                environment_verified=True,
                dependencies_locked=True,
                dataset_rights_cleared=True,
                cloud_transfer_authorized=True,
                training_inputs_digest=valid_sha,
                training_inputs_summary="cleared",
                split_frozen_digest=valid_sha,
                trainable_parameters_spec="all",
                compute_budget_authorized=True,
                accelerator_type="NVIDIA_L4_BF16",
                max_cu_cap=bad_cap,
                checkpoint_destination_isolated=True,
                gradient_smoke_passed_on_dry_run=True,
                egress_disabled_verified=True,
                stop_conditions=("loss_nan",),
                r3_1_docs_reconciled=True,
                r3_1_decision_package_sha256=valid_sha,
                r3_1_ft0_checklist_sha256=valid_sha,
            )
            res = check_authorization_gate(cfg, auth)
            self.assertFalse(res.authorized)
            self.assertEqual(res.status, "BLOCKED")
            self.assertIn("INVALID_MAX_CU_CAP", res.blockers)

    def test_cli_build_rankings_handles_triplet_id_numpy_vector(self) -> None:
        suite = build_m2_synthetic_fixture_suite()
        base_id = suite.base_space.space_id
        vecs = {k: dict(v) for k, v in suite.vectors_by_space.items()}
        first_triplet = suite.bundle.triplets[0]
        vecs[base_id][first_triplet.triplet_id] = np.ones(768, dtype=np.float32) / math.sqrt(768)
        b0, b1, r0 = _build_rankings_for_bundle(
            suite.bundle,
            vectors_by_space=vecs,
            lexical_docs=suite.lexical_docs,
            base_space_id=base_id,
        )
        self.assertIn(suite.bundle.queries[0].query_id, b0)
        self.assertIn(suite.bundle.queries[0].query_id, b1)
        self.assertIn(suite.bundle.queries[0].query_id, r0)

    def test_cli_load_dataset_bundle_rejects_bool_and_float_temporal_pts(self) -> None:
        payload = {
            "bundle_id": "bad-json-pts",
            "samples": [
                {
                    "sample_id": "s1",
                    "source_id": "src1",
                    "source_revision_sha256": "a" * 64,
                    "group_id": "g1",
                    "performer_group_id": "p1",
                    "session_id": "se1",
                    "derived_from_asset_id": None,
                    "modality": "video",
                    "temporal": {
                        "stream_index": 0,
                        "timebase_num": 1,
                        "timebase_den": 30,
                        "start_pts": False,
                        "end_pts_exclusive": 30.9,
                        "selected_frame_pts": [True, 15.7],
                    },
                    "rights": {
                        "rights_cleared": True,
                        "training_cleared": True,
                        "cloud_transfer_cleared": False,
                        "minors_excluded": True,
                        "license_or_grant_ref": "cc0",
                        "pii_redacted": True,
                    },
                    "synthetic_only": True,
                }
            ],
            "concepts": [],
            "queries": [],
            "judgments": [],
            "triplets": [],
            "split_by_sample_id": {"s1": "train"},
            "synthetic_only": True,
            "human_gold_accepted": False,
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "bad.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_dataset_bundle_json(path)

    def test_validate_dataset_bundle_rejects_conflicting_duplicate_judgments(self) -> None:
        s_tr = _sample("s_tr", rev_char="1")
        s_va = _sample("s_va", rev_char="2")
        s_te = _sample("s_te", rev_char="3")
        bundle = DatasetBundle(
            bundle_id="dup-judgment-conflict",
            samples=(s_tr, s_va, s_te),
            concepts=(),
            queries=(QuerySpec("q1", "arabesque", "FR", "arabesque", "image", True, True),),
            judgments=(
                JudgmentRecord("q1", "s_te", "rev1", "STRICT", 3, None),
                JudgmentRecord("q1", "s_te", "rev2", "UNKNOWN", None, None),
            ),
            triplets=(),
            split_by_sample_id={"s_tr": "train", "s_va": "val", "s_te": "test"},
            synthetic_only=True,
        )
        rep = validate_dataset_bundle(bundle)
        self.assertFalse(rep.valid)
        self.assertTrue(any("DUPLICATE" in err or "CONFLICT" in err for err in rep.errors), rep.errors)


if __name__ == "__main__":
    unittest.main()
