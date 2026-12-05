"""Unit tests for Deliverable 9 evidence-gated integration candidates.

Runs 100% offline on system python3 without torch, transformers, sentence_transformers,
PIL, cv2, or model weights.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest

import numpy as np

from eg2_research.baselines import LexicalSidecarIndex
from eg2_research.integration_candidates import (
    BACKGROUND_OVER_POSE_BIAS_WARNING,
    DIRECTIONAL_MOTION_UNSUPPORTED_WARNING,
    PROPOSED_VIP_FVS_EXTENSIONS,
    CalibratedFusionConfig,
    CandidateModalityNotExecutableError,
    CandidateMultimodalQuery,
    CandidateQueryModality,
    CandidateRecord,
    CandidateRetrievalAdapter,
    CapabilityLevel,
    CoarseReferenceInterval,
    EG2InferenceProfile,
    ModalityAvailability,
    QueryEnvelope,
    QueryModality,
    ReferenceQuery,
    SingleVectorInterleavingRejectedError,
    TemporalDirectionUnsupportedError,
    build_candidate_space_binding,
    calibrated_late_fuse,
    validate_video_processor_options,
)
from eg2_research.provenance import SpaceIsolationError, TemporalCoordinate


REPO_ROOT = Path(__file__).resolve().parents[2]


def _unit_vec(seed_tag: str, dim: int = 768) -> np.ndarray:
    digest = hashlib.sha256(seed_tag.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    arr = rng.normal(0.0, 1.0, size=dim).astype(np.float32)
    return arr / np.linalg.norm(arr)


def _sample_pts_coord() -> TemporalCoordinate:
    return TemporalCoordinate(
        stream_index=0,
        timebase_num=1,
        timebase_den=1000,
        start_pts=100,
        end_pts_exclusive=4100,
        selected_frame_pts=(100, 600, 1100, 1600, 2100, 2600, 3100, 3600),
        time_domain="SOURCE_PTS",
    )


class TestImportAndPathHygiene(unittest.TestCase):
    """Verify stdlib+NumPy-only module imports and zero hardcoded user paths."""

    def test_module_imports_without_heavy_packages_on_system_python(self) -> None:
        code = (
            "import sys; "
            "import eg2_research.integration_candidates; "
            "heavy = [m for m in ('torch','transformers','sentence_transformers','PIL','cv2','vip_embed_spike') if m in sys.modules]; "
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

    def test_zero_hardcoded_users_path_literals_in_deliverable_9_files(self) -> None:
        targets = (
            REPO_ROOT / "experiments" / "eg2_research" / "integration_candidates.py",
            REPO_ROOT / "tests" / "eg2_research" / "test_integration_candidates.py",
            REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04" / "13_INTEGRATION_CANDIDATES.md",
        )
        forbidden = "/" + "Users/"
        for path in targets:
            self.assertTrue(path.is_file(), f"Missing Deliverable 9 file: {path}")
            content = path.read_text(encoding="utf-8")
            self.assertNotIn(
                forbidden,
                content,
                f"Forbidden hardcoded user path literal found in {path}",
            )


class TestProfilesAndSpaceIsolation(unittest.TestCase):
    """Verify BF16/140 default, explicit opt-in for 280/FP32, and SpaceBinding isolation."""

    def test_default_vs_experimental_profiles_and_distinct_space_bindings(self) -> None:
        p_default = EG2InferenceProfile.default_bf16_140()
        self.assertEqual(p_default.dtype, "bfloat16")
        self.assertEqual(p_default.vision_tokens_per_frame, 140)
        self.assertFalse(p_default.do_sample_frames)
        self.assertFalse(p_default.add_timestamps)

        # 280 tokens or FP32 without experimental_opt_in=True must fail closed
        with self.assertRaisesRegex(ValueError, "EXPERIMENTAL_OPT_IN_REQUIRED"):
            EG2InferenceProfile(vision_tokens_per_frame=280, experimental_opt_in=False)
        with self.assertRaisesRegex(ValueError, "EXPERIMENTAL_OPT_IN_REQUIRED"):
            EG2InferenceProfile(dtype="float32", experimental_opt_in=False)
        with self.assertRaisesRegex(ValueError, "FP16_FORBIDDEN"):
            EG2InferenceProfile(dtype="float16", experimental_opt_in=True)
        with self.assertRaisesRegex(ValueError, "DO_SAMPLE_FRAMES_MUST_BE_FALSE"):
            EG2InferenceProfile(do_sample_frames=True)

        p_280 = EG2InferenceProfile.experimental_bf16_280()
        p_fp32 = EG2InferenceProfile.experimental_fp32_140()

        sb_140 = build_candidate_space_binding(p_default)
        sb_280 = build_candidate_space_binding(p_280)
        sb_fp32 = build_candidate_space_binding(p_fp32)

        self.assertEqual(len({sb_140.space_id, sb_280.space_id, sb_fp32.space_id}), 3)

        # Adapter rejects mismatched profile vs SpaceBinding
        with self.assertRaises(SpaceIsolationError):
            CandidateRetrievalAdapter(space_binding=sb_280, profile=p_default)

        # Cross-space candidate pool fails closed
        adapter = CandidateRetrievalAdapter(
            space_binding=sb_140,
            profile=p_default,
            text_embedder=lambda texts: np.stack([_unit_vec(t) for t in texts], axis=0),
        )
        foreign_candidate = CandidateRecord(
            candidate_id="vid_280",
            vector=_unit_vec("vid_280"),
            space_id=sb_280.space_id,
        )
        with self.assertRaises(SpaceIsolationError):
            adapter.query(QueryEnvelope.from_text("arabesque"), [foreign_candidate])

    def test_video_processor_options_enforce_100pct_retention_and_no_timestamps(self) -> None:
        opts = validate_video_processor_options(16)
        self.assertEqual(
            opts,
            {
                "do_sample_frames": False,
                "max_frames": 16,
                "max_soft_tokens": 140,
                "add_timestamps": False,
            },
        )
        with self.assertRaises(ValueError):
            validate_video_processor_options(16, do_sample_frames=True)
        with self.assertRaises(TemporalDirectionUnsupportedError):
            validate_video_processor_options(16, add_timestamps=True)


class TestTextB1AndEngineBridge(unittest.TestCase):
    """Verify TEXT QueryEnvelope bridging, B1 hybrid expansion/RRF, dense fallback, and engine delegation."""

    def test_text_envelope_b1_hybrid_expansion_arabesk_warning_and_tie_break(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)

        # Make dense embeddings intentionally weak for "arabesk" so FTS5+RRF rescues it (mirroring Lane B O02/O04)
        vec_arabesque = _unit_vec("cand:arabesque")
        vec_plie = _unit_vec("cand:plie")
        vec_noise = _unit_vec("cand:noise")

        def text_embedder(texts: list[str]) -> np.ndarray:
            rows = []
            for t in texts:
                if "dancer standing on one supporting leg" in t.lower():
                    rows.append(vec_arabesque)
                elif "arabesk" in t.lower():
                    rows.append(vec_noise)  # Bare TR fails in dense, matching Lane B B0=0.0
                else:
                    rows.append(vec_plie)
            return np.stack(rows, axis=0)

        lexical = LexicalSidecarIndex(":memory:")
        try:
            lexical.add_document("vid_arabesque", "gen-b1", "arabesque ballet dancer extended leg behind", active=True)
            lexical.add_document("vid_plie", "gen-b1", "plie bending both knees", active=True)
            lexical.add_document("vid_noise", "gen-b1", "ambient stage lighting", active=True)

            candidates = [
                CandidateRecord(candidate_id="vid_noise", vector=vec_noise, space_id=sb.space_id, source_sha256="a" * 64),
                CandidateRecord(candidate_id="vid_plie", vector=vec_plie, space_id=sb.space_id, source_sha256="b" * 64),
                CandidateRecord(candidate_id="vid_arabesque", vector=vec_arabesque, space_id=sb.space_id, source_sha256="c" * 64),
            ]
            adapter = CandidateRetrievalAdapter(
                space_binding=sb,
                profile=profile,
                text_embedder=text_embedder,
                lexical_index=lexical,
                lexical_generation_id="gen-b1",
            )
            env = QueryEnvelope.from_text("arabesk")
            res = adapter.query(env, candidates, top_k=3)

            self.assertEqual(res.arm_id, "B1")
            self.assertFalse(res.experimental_candidate)
            self.assertEqual(res.lexical_fallback_mode, "hybrid_fts5_rrf")
            self.assertIsNotNone(res.expansion)
            assert res.expansion is not None
            self.assertLessEqual(len(res.expansion.variants), 4)
            self.assertFalse(res.expansion.vector_averaging_enabled)
            self.assertTrue(
                any("AMBIGUOUS_TERM:arabesk" in w for w in res.ambiguity_warnings),
                f"Expected arabesk ambiguity warning, got {res.ambiguity_warnings}",
            )
            self.assertEqual(res.hits[0].candidate_id, "vid_arabesque")
            self.assertIn("dense_v0", res.hits[0].arm_ranks or {})
        finally:
            lexical.close()

    def test_b1_falls_back_gracefully_to_dense_when_lexical_metadata_absent(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        vec_a = _unit_vec("a")
        vec_b = _unit_vec("b")

        candidates = [
            CandidateRecord(candidate_id="c_b", vector=vec_b, space_id=sb.space_id),
            CandidateRecord(candidate_id="c_a", vector=vec_a, space_id=sb.space_id),
        ]

        # 1) No LexicalSidecarIndex provided
        adapter_none = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            text_embedder=lambda texts: np.stack([vec_a for _ in texts], axis=0),
            lexical_index=None,
        )
        res_none = adapter_none.query(QueryEnvelope.from_text("unindexed ballet phrase"), candidates, top_k=2)
        self.assertEqual(res_none.lexical_fallback_mode, "dense_only_no_lexical_metadata")
        self.assertEqual([h.candidate_id for h in res_none.hits], ["c_a", "c_b"])
        self.assertTrue(any("LEXICAL_FALLBACK:dense_only_no_lexical_metadata" in w for w in res_none.warnings))

        # 2) Empty LexicalSidecarIndex (zero metadata docs for generation)
        empty_lex = LexicalSidecarIndex(":memory:")
        try:
            adapter_empty = CandidateRetrievalAdapter(
                space_binding=sb,
                profile=profile,
                text_embedder=lambda texts: np.stack([vec_a for _ in texts], axis=0),
                lexical_index=empty_lex,
                lexical_generation_id="gen-empty",
            )
            res_empty = adapter_empty.query(QueryEnvelope.from_text("arabesk"), candidates, top_k=2)
            self.assertEqual(res_empty.lexical_fallback_mode, "dense_only_no_lexical_metadata")
            self.assertEqual([h.candidate_id for h in res_empty.hits], ["c_a", "c_b"])
            self.assertTrue(res_empty.ambiguity_warnings)
        finally:
            empty_lex.close()

    def test_engine_bridge_delegates_without_duplicating_persistent_engine(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        calls: list[tuple] = []

        class _FakeEngine:
            def build_generation_spec(self, space):
                calls.append(("build", space.model_identity))
                return SimpleNamespace(generation_id="gen-eng-1", space_id=sb.space_id)

            def query(self, index_root, spec, texts, text_embedder, *, top_k):
                calls.append(("query", Path(index_root), spec.generation_id, tuple(texts), top_k))
                vecs = text_embedder(texts)
                assert vecs.shape == (len(texts), 768)
                hit = SimpleNamespace(
                    source_sha256="d" * 64,
                    pts=120,
                    timebase_num=1,
                    timebase_den=30,
                    score=0.91,
                )
                return {t: (hit,) for t in texts}

        adapter = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            text_embedder=lambda texts: np.stack([_unit_vec(t) for t in texts], axis=0),
        )
        res = adapter.query_engine_text_b1(
            engine=_FakeEngine(),
            index_root=Path("unused_index"),
            envelope=QueryEnvelope.from_text("plié"),
            top_k=5,
        )
        self.assertEqual(calls[0][0], "build")
        self.assertEqual(calls[1][0], "query")
        self.assertGreaterEqual(len(calls[1][3]), 2)
        self.assertEqual(res.arm_id, "B1_engine_bridge")
        self.assertEqual(res.hits[0].source_sha256, "d" * 64)
        self.assertEqual(res.hits[0].provenance["pts"], 120)


class TestExperimentalImageAndVideoReference(unittest.TestCase):
    """Verify O05/O06 experimental wrappers preserve QueryEnvelope fail-closed invariants."""

    def test_query_envelope_fail_closed_invariant_is_untouched(self) -> None:
        ref = ReferenceQuery("asset-ref:img-1", "ingest-run:r1", "source-revision:rev1")
        with self.assertRaisesRegex(ValueError, "REFERENCE_MODALITY_NOT_EXECUTABLE"):
            QueryEnvelope(
                modality=QueryModality.IMAGE_REFERENCE,
                reference=ref,
                capability=CapabilityLevel.EXECUTABLE,
                availability=ModalityAvailability.AVAILABLE,
            )
        with self.assertRaisesRegex(ValueError, "REFERENCE_MODALITY_NOT_EXECUTABLE"):
            QueryEnvelope(
                modality=QueryModality.VIDEO_REFERENCE,
                reference=ref,
                capability=CapabilityLevel.EXECUTABLE,
                availability=ModalityAvailability.AVAILABLE,
            )

    def test_image_reference_and_video_reference_candidate_execution(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        img_ref = ReferenceQuery(
            "asset-ref:arabesque-studio",
            "ingest-run:lane-b",
            "source-revision:rev-1",
        )
        vid_ref = ReferenceQuery(
            "asset-ref:arabesque-stage-vfr",
            "ingest-run:lane-b",
            "source-revision:rev-2",
            interval=CoarseReferenceInterval(0.1, 4.1),
        )
        pts_coord = _sample_pts_coord()

        # Non-experimental flag fails closed
        with self.assertRaises(CandidateModalityNotExecutableError):
            CandidateMultimodalQuery.from_image_reference(img_ref, experimental_candidate=False)
        with self.assertRaises(CandidateModalityNotExecutableError):
            CandidateMultimodalQuery.from_video_reference(
                vid_ref, temporal_coordinate=pts_coord, experimental_candidate=False
            )

        # Lifting DECLARED VIDEO_REFERENCE envelope without SOURCE_PTS fails closed
        decl_vid_env = QueryEnvelope.from_reference(QueryModality.VIDEO_REFERENCE, vid_ref)
        with self.assertRaisesRegex(ValueError, "VIDEO_REFERENCE_SOURCE_PTS_REQUIRED"):
            CandidateMultimodalQuery.from_query_envelope(decl_vid_env)

        # Valid experimental IMAGE_REFERENCE & VIDEO_REFERENCE queries keep declared envelope non-executable
        q_img = CandidateMultimodalQuery.from_query_envelope(
            QueryEnvelope.from_reference(QueryModality.IMAGE_REFERENCE, img_ref)
        )
        assert q_img.declared_reference_envelope is not None
        self.assertFalse(q_img.declared_reference_envelope.executable)
        self.assertIn(BACKGROUND_OVER_POSE_BIAS_WARNING, q_img.metadata_warnings)

        q_vid = CandidateMultimodalQuery.from_video_reference(vid_ref, temporal_coordinate=pts_coord)
        assert q_vid.declared_reference_envelope is not None
        self.assertFalse(q_vid.declared_reference_envelope.executable)
        self.assertIn(DIRECTIONAL_MOTION_UNSUPPORTED_WARNING, q_vid.metadata_warnings)

        vec_target = _unit_vec("target-arabesque")
        vec_other = _unit_vec("other-attitude")
        candidates = [
            CandidateRecord(
                candidate_id="vid_target",
                vector=vec_target,
                space_id=sb.space_id,
                source_sha256="e" * 64,
                temporal_coordinate=pts_coord,
            ),
            CandidateRecord(
                candidate_id="vid_other",
                vector=vec_other,
                space_id=sb.space_id,
                source_sha256="f" * 64,
                temporal_coordinate=pts_coord,
            ),
        ]

        adapter = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            image_embedder=lambda refs: np.stack([vec_target for _ in refs], axis=0),
            video_embedder=lambda items: np.stack([vec_target for _ in items], axis=0),
        )

        res_img = adapter.query(q_img, candidates, top_k=2)
        self.assertTrue(res_img.experimental_candidate)
        self.assertEqual(res_img.arm_id, "O05_experimental")
        self.assertEqual(res_img.hits[0].candidate_id, "vid_target")
        self.assertIn(BACKGROUND_OVER_POSE_BIAS_WARNING, res_img.warnings)

        res_vid = adapter.query(q_vid, candidates, top_k=2)
        self.assertTrue(res_vid.experimental_candidate)
        self.assertEqual(res_vid.arm_id, "O06_experimental")
        self.assertEqual(res_vid.hits[0].candidate_id, "vid_target")
        self.assertEqual(res_vid.hits[0].temporal_coordinate, pts_coord)
        self.assertEqual(res_vid.provenance["processor_options"]["add_timestamps"], False)
        self.assertEqual(res_vid.provenance["processor_options"]["do_sample_frames"], False)
        self.assertEqual(res_vid.provenance["processor_options"]["max_frames"], 8)


class TestO09RejectionAndCalibratedLateFusion(unittest.TestCase):
    """Verify fail-closed O09 single-vector rejection and calibrated late fusion."""

    def test_single_vector_interleaving_rejected_fail_closed(self) -> None:
        ref = ReferenceQuery("asset-ref:img-studio", "ingest-run:r1", "source-revision:rev1")
        with self.assertRaises(SingleVectorInterleavingRejectedError):
            CandidateMultimodalQuery(
                modality=CandidateQueryModality.INTERLEAVED_SINGLE_VECTOR,
                text="dark stage background",
                reference=ref,
            )
        with self.assertRaises(SingleVectorInterleavingRejectedError):
            CandidateMultimodalQuery.from_compound_text_image(
                "dark stage background",
                ref,
                fusion_mode="single_vector_interleaved",
            )

    def test_calibrated_late_fusion_resolves_scene_override_and_gates_weak_text(self) -> None:
        # Scenario A (mirroring Lane B o09_q1): informative text resolves stage vs studio tie/bias
        image_scores_q1 = {
            "vid_arabesque_studio_cfr": 0.96,
            "vid_arabesque_stage_vfr": 0.90,
            "vid_ensemble_stage_cfr": 0.70,
        }
        text_scores_q1 = {
            "vid_arabesque_stage_vfr": 0.88,
            "vid_ensemble_stage_cfr": 0.89,
            "vid_arabesque_studio_cfr": 0.55,
        }
        hits_q1 = calibrated_late_fuse(
            image_scores_q1,
            text_scores_q1,
            config=CalibratedFusionConfig(image_weight=0.65, text_weight=0.35),
        )
        self.assertEqual(hits_q1[0].candidate_id, "vid_arabesque_stage_vfr")
        self.assertFalse(hits_q1[0].text_arm_gated_out)

        # Scenario B (mirroring Lane B o09_q4/q5): weak/flat text arm must NOT degrade strong image_only top-1
        image_scores_q4 = {
            "vid_retire_stage_cfr": 0.95,
            "vid_ensemble_stage_cfr": 0.72,
            "vid_arabesque_stage_vfr": 0.70,
        }
        text_scores_q4_weak = {
            "vid_ensemble_stage_cfr": 0.42,
            "vid_arabesque_stage_vfr": 0.41,
            "vid_retire_stage_cfr": 0.40,
        }
        hits_q4 = calibrated_late_fuse(
            image_scores_q4,
            text_scores_q4_weak,
            config=CalibratedFusionConfig(
                image_weight=0.70,
                text_weight=0.30,
                min_text_top_score=0.60,  # gates out low-confidence text arm
            ),
        )
        self.assertEqual(hits_q4[0].candidate_id, "vid_retire_stage_cfr")
        self.assertTrue(hits_q4[0].text_arm_gated_out)
        self.assertEqual(hits_q4[0].effective_text_weight, 0.0)

        # Weighted RRF also protects strong image_only top-1 from weak text_only
        hits_q4_rrf = calibrated_late_fuse(
            image_scores_q4,
            text_scores_q4_weak,
            config=CalibratedFusionConfig(
                image_weight=0.75,
                text_weight=0.25,
                strategy="weighted_rrf",
                rrf_k=60,
            ),
        )
        self.assertEqual(hits_q4_rrf[0].candidate_id, "vid_retire_stage_cfr")

        # Also test end-to-end through CandidateRetrievalAdapter with COMPOUND_TEXT_IMAGE
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        vec_stage_arab = _unit_vec("stage-arab")
        vec_studio_arab = _unit_vec("studio-arab")
        # Construct query vectors so image matches studio slightly more, text strongly prefers stage
        img_q_vec = 0.75 * vec_studio_arab + 0.65 * vec_stage_arab
        txt_q_vec = vec_stage_arab
        candidates = [
            CandidateRecord(candidate_id="vid_arabesque_studio_cfr", vector=vec_studio_arab, space_id=sb.space_id),
            CandidateRecord(candidate_id="vid_arabesque_stage_vfr", vector=vec_stage_arab, space_id=sb.space_id),
        ]
        adapter = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            text_embedder=lambda texts: np.stack([txt_q_vec for _ in texts], axis=0),
            image_embedder=lambda refs: np.stack([img_q_vec for _ in refs], axis=0),
        )
        compound = CandidateMultimodalQuery.from_compound_text_image(
            "dark stage background",
            ReferenceQuery("asset-ref:arab-studio", "ingest-run:r1", "source-revision:rev1"),
        )
        res = adapter.query(
            compound,
            candidates,
            fusion_config=CalibratedFusionConfig(image_weight=0.6, text_weight=0.4, top_k=2),
        )
        self.assertEqual(res.arm_id, "O09_calibrated_late_fusion")
        self.assertTrue(res.provenance["single_vector_interleaving_rejected"])
        self.assertEqual(res.hits[0].candidate_id, "vid_arabesque_stage_vfr")

        # Reviewer Minor #2: adapter.query(..., top_k=12) overrides CalibratedFusionConfig default top_k=10
        many_candidates = [
            CandidateRecord(candidate_id=f"cand_{i:02d}", vector=_unit_vec(f"cand_{i:02d}"), space_id=sb.space_id)
            for i in range(12)
        ]
        res_12 = adapter.query(
            compound,
            many_candidates,
            top_k=12,
            fusion_config=CalibratedFusionConfig(image_weight=0.6, text_weight=0.4),
        )
        self.assertEqual(len(res_12.hits), 12)

        # Reviewer Minor #3: adapter.query refuses executing single_vector_interleaved even with override=True
        overridden = CandidateMultimodalQuery.from_compound_text_image(
            "dark stage background",
            ReferenceQuery("asset-ref:arab-studio", "ingest-run:r1", "source-revision:rev1"),
            fusion_mode="single_vector_interleaved",
            allow_rejected_single_vector_override=True,
        )
        with self.assertRaises(SingleVectorInterleavingRejectedError):
            adapter.query(overridden, candidates)


class TestO10O12TemporalGating(unittest.TestCase):
    """Verify fail-closed gating for add_timestamps=True and temporal-direction claims."""

    def test_add_timestamps_and_directional_claims_fail_closed(self) -> None:
        ref = ReferenceQuery("asset-ref:motion-rise", "ingest-run:r1", "source-revision:rev1")
        pts = _sample_pts_coord()

        with self.assertRaises(TemporalDirectionUnsupportedError):
            EG2InferenceProfile(add_timestamps=True)

        with self.assertRaises(TemporalDirectionUnsupportedError):
            CandidateMultimodalQuery.from_video_reference(
                ref, temporal_coordinate=pts, add_timestamps=True
            )

        with self.assertRaises(TemporalDirectionUnsupportedError):
            CandidateMultimodalQuery.from_video_reference(
                ref, temporal_coordinate=pts, directional_motion_claim=True
            )

        with self.assertRaises(TemporalDirectionUnsupportedError):
            CandidateMultimodalQuery(
                modality=CandidateQueryModality.TEXT,
                text="figure rising upward",
                directional_motion_claim=True,
            )

        self.assertIn("O09_single_vector_interleaved", PROPOSED_VIP_FVS_EXTENSIONS["rejected_or_held"])
        self.assertIn("O10_O12_directional_motion_and_add_timestamps", PROPOSED_VIP_FVS_EXTENSIONS["rejected_or_held"])


if __name__ == "__main__":
    unittest.main()
