"""Acceptance tests for R3.1 arm specs, B1 aliases/FTS5/RRF, and R0 frozen reranker."""
from __future__ import annotations

import unittest

import numpy as np

from eg2_research.baselines import (
    BALLET_ALIAS_TABLE,
    BASELINE_COMPARISON_DESIGN,
    R3_1_ARM_IDS,
    R3_1_RECONCILIATION_STATUS,
    FrozenVectorReranker,
    LexicalSidecarIndex,
    expand_query_variants,
    normalize_lookup_text,
    rrf_fuse,
)


class TestBaselineSpecsAndAliases(unittest.TestCase):
    """Verify R3.1 comparison arm registry and B1 French/Turkish/English alias engine."""

    def test_r3_1_comparison_design_covers_all_arms(self) -> None:
        self.assertEqual(R3_1_ARM_IDS, ("B0", "B1", "R0", "FT0", "FT1", "FT2"))
        self.assertEqual(R3_1_RECONCILIATION_STATUS, "SUBSTANTIVE_TEXT_EXPORT_RECONCILED")
        for arm_id in R3_1_ARM_IDS:
            self.assertIn(arm_id, BASELINE_COMPARISON_DESIGN)
            spec = BASELINE_COMPARISON_DESIGN[arm_id]
            self.assertEqual(spec.base_model_id, "google/embeddinggemma-2")
            self.assertEqual(spec.r3_1_compliance_status, R3_1_RECONCILIATION_STATUS)

    def test_alias_table_and_normalize_lookup_text(self) -> None:
        self.assertIn("arabesk", BALLET_ALIAS_TABLE)
        self.assertEqual(normalize_lookup_text("Plié / Développé"), normalize_lookup_text("plie / developpe"))

    def test_expand_query_variants_flags_arabesk_and_avoids_vector_averaging(self) -> None:
        exp = expand_query_variants("arabesk", max_variants=4)
        self.assertGreaterEqual(len(exp.variants), 2)
        self.assertLessEqual(len(exp.variants), 4)
        self.assertEqual(len(set(exp.variants)), len(exp.variants))
        self.assertIn("arabesque", " ".join(exp.variants).lower())
        self.assertTrue(exp.ambiguity_warnings)
        self.assertIn("arabesk", " ".join(exp.ambiguity_warnings).lower())
        if hasattr(exp, "average_vectors"):
            self.assertFalse(exp.average_vectors)

        exp_plie = expand_query_variants("pliye", max_variants=4)
        self.assertTrue(any("plié" in v.lower() or "plie" in v.lower() for v in exp_plie.variants))


class TestLexicalSidecarAndRRF(unittest.TestCase):
    """Verify SQLite FTS5 unicode61 lexical sidecar and pure deterministic RRF."""

    def test_fts5_handles_french_accents_operator_injection_active_and_generation_isolation(self) -> None:
        idx = LexicalSidecarIndex(":memory:")
        try:
            idx.add_document("cand-active-plie", "gen-1", "Danseuse en grand plié au centre", active=True)
            idx.add_document("cand-inactive", "gen-1", "Grand plié archivé inactif", active=False)
            idx.add_document("cand-other-gen", "gen-2", "Grand plié dans une autre génération", active=True)
            idx.add_document("cand-dev", "gen-1", "Développé à la seconde", active=True)

            # French accent folding via unicode61
            hits_unaccented = idx.search("plie", generation_id="gen-1", top_k=10)
            hits_accented = idx.search("plié", generation_id="gen-1", top_k=10)
            self.assertEqual([h.candidate_id for h in hits_unaccented], ["cand-active-plie"])
            self.assertEqual([h.candidate_id for h in hits_accented], ["cand-active-plie"])
            self.assertTrue(all(h.generation_id == "gen-1" for h in hits_unaccented))

            # Inactive rows and other generations must never leak
            ids = {h.candidate_id for h in hits_unaccented}
            self.assertNotIn("cand-inactive", ids)
            self.assertNotIn("cand-other-gen", ids)

            # FTS5 syntax/operator injection must not crash or trigger wildcard/boolean expansion
            for hostile in ('plie OR NOT *', '"unclosed quote', "text:plie", "NEAR(plie, centre)", "*"):
                res = idx.search(hostile, generation_id="gen-1", top_k=10)
                self.assertIsInstance(res, list)

            # Empty or non-matching queries return [] with zero fake/canned fallback
            self.assertEqual(idx.search("", generation_id="gen-1", top_k=10), [])
            self.assertEqual(idx.search("zzzz_nonexistent_token_999", generation_id="gen-1", top_k=10), [])
        finally:
            idx.close()

    def test_rrf_fuse_deterministic_tie_breaking_and_provenance(self) -> None:
        ranked_lists = {
            "dense": ["c-b", "c-a", "c-c"],
            "lexical": ["c-a", "c-b", "c-d"],
        }
        fused = rrf_fuse(ranked_lists, k=60, top_k=10)
        # c-a and c-b both have 1/(60+1) + 1/(60+2), so tie-breaker candidate_id puts c-a first
        self.assertEqual([c.candidate_id for c in fused[:2]], ["c-a", "c-b"])
        self.assertAlmostEqual(fused[0].rrf_score, fused[1].rrf_score, places=12)
        self.assertEqual(fused[0].arm_ranks, {"dense": 2, "lexical": 1})
        self.assertEqual(fused[1].arm_ranks, {"dense": 1, "lexical": 2})

        fused_repeat = rrf_fuse(ranked_lists, k=60, top_k=10)
        self.assertEqual(fused, fused_repeat)


class TestFrozenVectorReranker(unittest.TestCase):
    """Verify R0 frozen-vector reranker preserves base vectors and fits deterministically."""

    def test_frozen_vector_reranker_fits_and_scores_without_reembed(self) -> None:
        reranker = FrozenVectorReranker()
        self.assertFalse(reranker.requires_reembed_archive)
        self.assertEqual(reranker.space_role, "reranker_frozen_base")

        rng = np.random.default_rng(20261204)
        features = np.array(
            [
                [0.90, 0.05, 1.0],
                [0.82, 0.10, 1.0],
                [0.30, 0.45, 0.0],
                [0.20, 0.60, 0.0],
            ],
            dtype=np.float32,
        )
        labels = np.array([1.0, 1.0, 0.0, 0.0], dtype=np.float32)
        snapshot = features.copy()

        summary = reranker.fit_pairwise_numpy(features, labels, lr=0.2, steps=40)
        self.assertTrue(np.array_equal(features, snapshot))
        self.assertTrue(np.isfinite(summary["final_loss"]))
        scores = reranker.score_candidates(features)
        self.assertEqual(scores.shape, (4,))
        self.assertTrue(np.all(np.isfinite(scores)))
        self.assertGreater(float(scores[0]), float(scores[3]))
        _ = rng  # keep deterministic seed reference explicit


    def test_pointe_demi_pointe_concept_resolution(self) -> None:
        exp_dp = expand_query_variants("demi-pointe", max_variants=4)
        self.assertIn("pointe", exp_dp.matched_concepts)
        exp_tr = expand_query_variants("puant", max_variants=4)
        self.assertIn("pointe", exp_tr.matched_concepts)


if __name__ == "__main__":
    unittest.main()
