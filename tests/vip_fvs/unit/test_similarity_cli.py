from types import SimpleNamespace
import unittest

from vip_fvs.cli import _similar_multi_discovery


class SimilarMultiCliTests(unittest.TestCase):
    def test_valid_rank_runs_similarity_with_transient_reference_and_separate_scores(self):
        context = object()
        seed = SimpleNamespace(candidate_ref="opaque-seed", rank=2, score=0.93)
        candidate = SimpleNamespace(rank=1, score=0.81, candidate_ref="opaque-result",
            source_revision_ref="opaque-revision", source_occurrence_ref="opaque-occurrence",
            source_sample_pts=10, source_timebase_num=1, source_timebase_den=1000)
        calls = []

        def discover(request, *, context):
            self.assertEqual(request.query, "dance")
            self.assertEqual(request.top_k, 3)
            return SimpleNamespace(status="OK", candidates=(SimpleNamespace(), seed))

        def similar(request, *, context):
            calls.append((request, context))
            return SimpleNamespace(status="OK", error_code=None, similarity_mode="MOMENT",
                                   candidates=(candidate,))

        args = SimpleNamespace(seed_top_k=3, seed_rank=2, mode="moment", top_k=1)
        result = _similar_multi_discovery(args, "dance", context=context,
                                          discover_candidates=discover, similarity=similar)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0].candidate_ref, "opaque-seed")
        self.assertEqual(calls[0][0].mode.value, "MOMENT")
        self.assertIs(calls[0][1], context)
        self.assertEqual(result["seed_discovery_score"], 0.93)
        self.assertEqual(result["similarity_candidates"][0]["score"], 0.81)

    def test_out_of_range_seed_rank_never_substitutes_a_candidate(self):
        calls = []
        args = SimpleNamespace(seed_top_k=1, seed_rank=2, mode="moment", top_k=5)
        result = _similar_multi_discovery(args, "dance", context=object(),
            discover_candidates=lambda *a, **k: SimpleNamespace(status="OK", candidates=(object(),)),
            similarity=lambda *a, **k: calls.append(True))
        self.assertEqual(result["error_code"], "SIMILARITY_SEED_SELECTION_FAILED")
        self.assertEqual(calls, [])

    def test_seed_discovery_failure_is_distinct_and_skips_similarity(self):
        calls = []
        args = SimpleNamespace(seed_top_k=2, seed_rank=1, mode="video", top_k=4)
        result = _similar_multi_discovery(args, "dance", context=object(),
            discover_candidates=lambda *a, **k: SimpleNamespace(status="UNAVAILABLE", candidates=()),
            similarity=lambda *a, **k: calls.append(True))
        self.assertEqual(result["error_code"], "SIMILARITY_SEED_DISCOVERY_FAILED")
        self.assertEqual(calls, [])
