"""Gate 2 Challenger boundary, concurrency, and contract regression tests for Lane A & Lane B.

Strictly offline; zero real EG2 model invocations; zero user-home path literals.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import tempfile
import threading
import unittest

import numpy as np

from eg2_research.baselines import BALLET_ALIAS_TABLE, LexicalSidecarIndex
from eg2_research.contracts import ConceptSpec
from eg2_research.eg2_local_inference import (
    CeilingExceededError,
    LaneBResourceGuard,
)
from eg2_research.integration_candidates import (
    CandidateMultimodalQuery,
    CandidateRecord,
    CandidateRetrievalAdapter,
    CapabilityLevel,
    EG2InferenceProfile,
    ModalityAvailability,
    QueryEnvelope,
    QueryModality,
    ReferenceQuery,
    build_candidate_space_binding,
    calibrated_late_fuse,
)
from eg2_research.provenance import SpaceIsolationError, TemporalCoordinate

REPO_ROOT = Path(__file__).resolve().parents[2]
RESEARCH_DIR = REPO_ROOT / "docs" / "research" / "eg2-multimodal-research-2026-12-04"


class TestLaneBResourceGuardRegressions(unittest.TestCase):
    """Concurrency and corrupt-ledger fail-closed regressions for LaneBResourceGuard."""

    def test_resource_guard_concurrent_reserve_inputs_thread_safe_and_enforces_ceiling(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            guard = LaneBResourceGuard(Path(tmpdir), max_encoded_inputs=25)
            barrier = threading.Barrier(4)
            ok_count = 0
            ceiling_errors = 0
            unexpected_errors: list[tuple[str, str]] = []
            lock = threading.Lock()

            def _worker(idx: int) -> None:
                nonlocal ok_count, ceiling_errors
                barrier.wait()
                for _ in range(10):
                    try:
                        guard.reserve_inputs(1, experiment_id=f"worker_{idx}")
                        with lock:
                            ok_count += 1
                    except CeilingExceededError:
                        with lock:
                            ceiling_errors += 1
                    except Exception as exc:
                        with lock:
                            unexpected_errors.append((type(exc).__name__, str(exc)))

            threads = [threading.Thread(target=_worker, args=(i,)) for i in range(4)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            self.assertEqual(unexpected_errors, [], f"Concurrent flush/reserve raised unexpected errors: {unexpected_errors}")
            self.assertEqual(ok_count, 25)
            self.assertEqual(ceiling_errors, 15)
            self.assertEqual(guard.encoded_inputs_used, 25)

    def test_resource_guard_rejects_nan_and_negative_persisted_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)

            nan_dir = root / "nan_ledger"
            nan_dir.mkdir()
            (nan_dir / "resource_ledger.json").write_text(
                json.dumps({"encoded_inputs_used": 10, "cumulative_mps_seconds": float("nan")}),
                encoding="utf-8",
            )
            with self.assertRaises((CeilingExceededError, ValueError)):
                LaneBResourceGuard(nan_dir)

            neg_dir = root / "neg_ledger"
            neg_dir.mkdir()
            (neg_dir / "resource_ledger.json").write_text(
                json.dumps({"encoded_inputs_used": -50, "cumulative_mps_seconds": -10.0}),
                encoding="utf-8",
            )
            with self.assertRaises((CeilingExceededError, ValueError)):
                LaneBResourceGuard(neg_dir)


class TestIntegrationCandidatesRegressions(unittest.TestCase):
    """Boundary and dimension/type validation regressions for integration_candidates.py."""

    def test_adapter_rejects_candidate_and_embedder_dimension_mismatch_against_space_binding(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        self.assertEqual(sb.space.embedding_dim, 768)

        bad_cand = CandidateRecord(
            candidate_id="wrong_dim_384",
            vector=np.ones(384, dtype=np.float32),
            space_id=sb.space_id,
        )
        adapter = CandidateRetrievalAdapter(
            space_binding=sb,
            profile=profile,
            text_embedder=lambda texts: np.ones((len(texts), 384), dtype=np.float32) / math.sqrt(384.0),
        )
        with self.assertRaises((SpaceIsolationError, ValueError)):
            adapter.query(QueryEnvelope.from_text("arabesque"), [bad_cand])

    def test_calibrated_late_fuse_rejects_bool_scores(self) -> None:
        with self.assertRaises((TypeError, ValueError)):
            calibrated_late_fuse({"cand_a": True}, {"cand_a": 0.5})  # type: ignore[dict-item]
        with self.assertRaises((TypeError, ValueError)):
            calibrated_late_fuse({"cand_a": 0.5}, {"cand_a": False})  # type: ignore[dict-item]

    def test_duck_typed_executable_reference_envelope_rejected(self) -> None:
        FakeQE = type("QueryEnvelope", (), {})
        fake_env = FakeQE()
        fake_env.modality = QueryModality.IMAGE_REFERENCE
        fake_env.capability = CapabilityLevel.EXECUTABLE
        fake_env.availability = ModalityAvailability.AVAILABLE
        fake_env.to_dict = lambda: {
            "modality": "IMAGE_REFERENCE",
            "text": None,
            "reference": {
                "reference_id": "asset:1",
                "provenance_ref": "prov:1",
                "source_revision_ref": "rev:1",
                "interval": None,
            },
            "capability": "EXECUTABLE",
            "availability": "AVAILABLE",
        }
        with self.assertRaisesRegex(ValueError, "REFERENCE_MODALITY_NOT_EXECUTABLE"):
            CandidateMultimodalQuery.from_query_envelope(fake_env)  # type: ignore[arg-type]

    def test_fts5_special_characters_and_empty_candidates_across_all_modalities(self) -> None:
        profile = EG2InferenceProfile.default_bf16_140()
        sb = build_candidate_space_binding(profile)
        lex = LexicalSidecarIndex(":memory:")
        try:
            lex.add_document("c1", "g1", "arabesque ballet pose")
            adapter = CandidateRetrievalAdapter(
                space_binding=sb,
                profile=profile,
                text_embedder=lambda ts: np.ones((len(ts), 768), dtype=np.float32) / math.sqrt(768.0),
                image_embedder=lambda refs: np.ones((len(refs), 768), dtype=np.float32) / math.sqrt(768.0),
                video_embedder=lambda items: np.ones((len(items), 768), dtype=np.float32) / math.sqrt(768.0),
                lexical_index=lex,
                lexical_generation_id="g1",
            )
            res = adapter.query(
                QueryEnvelope.from_text('"arabesque" OR NOT * (test):'),
                [CandidateRecord("c1", np.ones(768, dtype=np.float32), sb.space_id)],
            )
            self.assertEqual(len(res.hits), 1)

            ref = ReferenceQuery("asset:1", "prov:1", "rev:1")
            pts = TemporalCoordinate(0, 1, 30, 0, 30, (0,))
            for q in (
                CandidateMultimodalQuery.from_text("arabesque"),
                CandidateMultimodalQuery.from_image_reference(ref),
                CandidateMultimodalQuery.from_video_reference(ref, temporal_coordinate=pts),
                CandidateMultimodalQuery.from_compound_text_image("arabesque", ref),
            ):
                empty_res = adapter.query(q, [])
                self.assertEqual(empty_res.hits, ())
        finally:
            lex.close()

    def test_calibrated_late_fuse_tie_break_insertion_order_independent(self) -> None:
        h1 = calibrated_late_fuse({"z": 0.8, "a": 0.8, "m": 0.8}, {"m": 0.5, "z": 0.5, "a": 0.5})
        h2 = calibrated_late_fuse({"a": 0.8, "m": 0.8, "z": 0.8}, {"a": 0.5, "z": 0.5, "m": 0.5})
        self.assertEqual([x.candidate_id for x in h1], ["a", "m", "z"])
        self.assertEqual([x.candidate_id for x in h2], ["a", "m", "z"])


class TestLaneACrossValidationInvariants(unittest.TestCase):
    """Cross-validation checks on ontology hard-negatives and dataset register consistency."""

    def test_ontology_v2_no_circular_or_dangling_hard_negatives(self) -> None:
        ont = json.loads((RESEARCH_DIR / "ballet_concept_ontology_v2.json").read_text(encoding="utf-8"))
        concepts = ont["concepts"]
        cids = {c["concept_id"] for c in concepts}
        valid_alias_ids = {e["concept_id"] for e in BALLET_ALIAS_TABLE.values()}

        for raw in concepts:
            spec = ConceptSpec(
                concept_id=raw["concept_id"],
                canonical_fr=raw["canonical_fr"],
                family=raw["family"],
                en_description=raw["en_description"],
                tr_aliases=tuple(raw["tr_aliases"]),
                required_visible_evidence=raw["required_visible_evidence"],
                hard_negatives=tuple(raw["hard_negatives"]),
            )
            self.assertNotIn(spec.concept_id, spec.hard_negatives)
            for hn in spec.hard_negatives:
                self.assertIn(hn, cids, f"Dangling hard_negative {hn!r} in {spec.concept_id!r}")
            for v1 in raw["v1_concept_ids"]:
                self.assertRegex(v1, r"^C(0[1-9]|1[0-9]|2[0-8])$")
            if raw["alias_table_concept_id"] is not None:
                self.assertIn(raw["alias_table_concept_id"], valid_alias_ids)

    def test_dataset_register_logical_rights_consistency(self) -> None:
        reg = json.loads((RESEARCH_DIR / "dataset_suitability_register.json").read_text(encoding="utf-8"))
        for ds in reg["datasets"]:
            did = ds["id"]
            pub = ds["publicly_documented"]
            tp = ds["training_permission_status"]
            cmd = ds["consent_minors_and_derivative_rights"]
            sci = ds["scientific_suitability"]

            if pub["documented"] is False:
                self.assertEqual(pub["primary_urls"], [], did)
            else:
                self.assertGreater(len(pub["primary_urls"]), 0, did)

            if tp["status"] == "PROHIBITED_OR_NC_CONFLICT":
                self.assertIs(tp["commercial_training_allowed"], False, did)

            if tp["commercial_training_allowed"] is False or cmd["minors_exclusion_status"] != "VERIFIED_ADULT_ONLY":
                self.assertFalse(
                    sci["practical_usefulness"] == "PRIMARY_FT1_CANDIDATE"
                    and tp["status"] == "VERIFIED_CLEARED",
                    f"Contradictory clearance on {did}",
                )

            if sci["suitability_tier"] == "UNSUITABLE":
                self.assertEqual(sci["practical_usefulness"], "REJECTED", did)


if __name__ == "__main__":
    unittest.main()
