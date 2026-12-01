"""Synthetic contract checks for bounded multi-query retrieval and fusion."""
from __future__ import annotations

import sys
import types
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, "src")
package = types.ModuleType("vip_fvs")
package.__path__ = ["src/vip_fvs"]
sys.modules.setdefault("vip_fvs", package)

from vip_fvs.discovery_service import DiscoveryCandidate, DiscoveryResult
from vip_fvs.multi_query import discover_multi_query


def candidate(ref: str, rank: int, score: float, pts: int) -> DiscoveryCandidate:
    return DiscoveryCandidate(
        candidate_ref=ref, generation_ref="g", semantic_space_ref="s",
        source_revision_ref="r", source_occurrence_ref=None,
        query="", rank=rank, score=score, candidate_type="POINT",
        evidence_class="MATCHED", binding_eligible=False,
        source_sample_pts=pts, source_timebase_num=1, source_timebase_den=90000,
        selected_stream_index=0, stream_attribution_state="NOT_OBSERVED",
        occurrence_identity_state="NOT_OBSERVED", source_availability="AVAILABLE",
        preview_availability="NOT_OBSERVED",
    )


class MultiQueryTests(unittest.TestCase):
    def setUp(self):
        self.context = SimpleNamespace(
            semantic_space=object(),
            engine=SimpleNamespace(build_generation_spec=lambda _space:
                                   SimpleNamespace(generation_id="g", space_id="s")),
        )

    def test_rrf_deduplicates_points_stably_and_keeps_raw_query_scores(self):
        per_query = {
            "q1": DiscoveryResult("OK", "AVAILABLE", (candidate("a1", 1, .91, 100), candidate("b1", 2, .82, 200))),
            "q2": DiscoveryResult("OK", "AVAILABLE", (candidate("a2", 1, .66, 100), candidate("b2", 2, .77, 200))),
        }
        def fake_discover(request, *, context):
            result = per_query[request.query]
            return DiscoveryResult(result.status, result.index_availability,
                                   tuple(types.SimpleNamespace(**{**c.__dict__, "query": request.query})
                                         for c in result.candidates))
        def resolve(context, ref):
            pts = {c.candidate_ref: c.source_sample_pts for result in per_query.values() for c in result.candidates}[ref]
            return SimpleNamespace(candidate=SimpleNamespace(source_sample_pts=pts,
                                   source_timebase_num=1, source_timebase_den=90000,
                                   selected_stream_index=0), source_revision_id="rev", source_occurrence_id=None,
                                   generation_id="g", semantic_space_id="s")
        with patch("vip_fvs.multi_query.discover", side_effect=fake_discover), \
             patch("vip_fvs.multi_query._resolve_candidate_reference", side_effect=resolve):
            result = discover_multi_query(("q1", "q2"), context=self.context)
        self.assertEqual(result.queries, ("q1", "q2"))
        self.assertEqual([c.candidate.source_sample_pts for c in result.candidates], [100, 200])
        self.assertEqual([(s.query, s.rank, s.raw_score) for s in result.candidates[0].query_scores],
                         [("q1", 1, .91), ("q2", 1, .66)])
        self.assertGreater(result.candidates[0].fused_score, result.candidates[1].fused_score)
        self.assertEqual([c.rank for c in result.candidates], [1, 2])

    def test_distinct_pts_in_same_occurrence_remain_distinct(self):
        found = DiscoveryResult("OK", "AVAILABLE", (
            candidate("moment-1", 1, .9, 100), candidate("moment-2", 2, .8, 200),
        ))
        def resolve(_context, ref):
            pts = 100 if ref == "moment-1" else 200
            return SimpleNamespace(candidate=SimpleNamespace(source_sample_pts=pts,
                                   source_timebase_num=1, source_timebase_den=90000,
                                   selected_stream_index=0), source_revision_id="rev",
                                   source_occurrence_id="occ", generation_id="g", semantic_space_id="s")
        with patch("vip_fvs.multi_query.discover", return_value=found), \
             patch("vip_fvs.multi_query._resolve_candidate_reference", side_effect=resolve):
            result = discover_multi_query(("q1",), context=self.context)
        self.assertEqual(len(result.candidates), 2)

    def test_duplicate_identity_within_query_contributes_once(self):
        found = DiscoveryResult("OK", "AVAILABLE", (
            candidate("first", 1, .9, 100), candidate("duplicate", 2, .8, 100),
        ))
        def resolve(_context, _ref):
            return SimpleNamespace(candidate=SimpleNamespace(source_sample_pts=100,
                                   source_timebase_num=1, source_timebase_den=90000,
                                   selected_stream_index=0), source_revision_id="rev",
                                   source_occurrence_id="occ", generation_id="g", semantic_space_id="s")
        with patch("vip_fvs.multi_query.discover", return_value=found), \
             patch("vip_fvs.multi_query._resolve_candidate_reference", side_effect=resolve):
            result = discover_multi_query(("q1",), context=self.context)
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual([(score.query, score.rank, score.raw_score)
                          for score in result.candidates[0].query_scores], [("q1", 1, .9)])

    def test_generation_change_abstains_even_when_subsequent_query_has_no_hits(self):
        states = iter(("g", "g", "new-g"))
        engine = SimpleNamespace(build_generation_spec=lambda _space:
                                 SimpleNamespace(generation_id=next(states), space_id="s"))
        context = SimpleNamespace(semantic_space=object(), engine=engine)
        with patch("vip_fvs.multi_query.discover", return_value=DiscoveryResult("NO_MATCH", "AVAILABLE", ())):
            result = discover_multi_query(("q1", "q2"), context=context)
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.error_code, "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")

    def test_retrieval_error_abstains_instead_of_returning_empty(self):
        with patch("vip_fvs.multi_query.discover", return_value=DiscoveryResult(
                "ERROR", "NOT_OBSERVED", (), "GENERATION_ATTESTATION_REQUIRED")):
            result = discover_multi_query(("q1",), context=self.context)
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.error_code, "GENERATION_ATTESTATION_REQUIRED")
        self.assertEqual(result.candidates, ())

    def test_preflight_exception_abstains_with_sanitized_code(self):
        with patch("vip_fvs.multi_query.discover", side_effect=ValueError("GENERATION_ATTESTATION_REQUIRED: private path")):
            result = discover_multi_query(("q1",), context=self.context)
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.error_code, "GENERATION_ATTESTATION_REQUIRED")
        self.assertNotIn("private path", result.error_code)

    def test_reference_scope_race_abstains_instead_of_returning_candidates(self):
        found = DiscoveryResult("OK", "AVAILABLE", (candidate("expired", 1, .5, 100),))
        with patch("vip_fvs.multi_query.discover", return_value=found), \
             patch("vip_fvs.multi_query._resolve_candidate_reference", side_effect=ValueError("private detail")):
            result = discover_multi_query(("q1",), context=self.context)
        self.assertEqual(result.status, "ABSTAIN")
        self.assertEqual(result.error_code, "DISCOVERY_REFERENCE_UNRESOLVABLE")
        self.assertEqual(result.candidates, ())

    def test_fanout_and_duplicate_query_inputs_are_rejected(self):
        for queries in ((), "query", ("q", "q"), ("1", "2", "3", "4", "5"), iter(("q1", "q2"))):
            with self.subTest(queries=queries), self.assertRaises(ValueError):
                discover_multi_query(queries, context=self.context)


if __name__ == "__main__":
    unittest.main()
