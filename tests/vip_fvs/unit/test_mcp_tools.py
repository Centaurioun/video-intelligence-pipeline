import unittest
from types import SimpleNamespace

from vip_fvs.mcp_tools import build_search_tool


def candidate(ref):
    return SimpleNamespace(
        candidate_ref=ref,
        query="plié, arabesque",
        rank=1,
        score=0.875,
        candidate_type="POINT",
        evidence_class="MATCHED",
        binding_eligible=False,
        source_sample_pts=9001,
        source_timebase_num=1,
        source_timebase_den=90000,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED",
        source_availability="AVAILABLE",
        preview_availability="NOT_OBSERVED",
        source_path="/private/archive/source.mp4",
        source_sha256="a" * 64,
        manifest_digest="b" * 64,
    )


class SearchToolTests(unittest.TestCase):
    def test_search_delegates_to_shared_service_and_projects_safe_candidates(self):
        context = object()
        observed = []

        def discover(request, *, context):
            observed.append((request, context))
            return SimpleNamespace(
                status="OK",
                index_availability="AVAILABLE",
                candidates=(candidate("opaque-ref-1"), candidate("opaque-ref-2")),
                manifest_digest="c" * 64,
            )

        search = build_search_tool(context, discover_candidates=discover)
        result = search("plié, arabesque", top_k=1)

        self.assertEqual(len(observed), 1)
        self.assertEqual(observed[0][0].query, "plié, arabesque")
        self.assertEqual(observed[0][0].top_k, 1)
        self.assertIs(observed[0][1], context)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["index_availability"], "AVAILABLE")
        self.assertEqual(len(result["candidates"]), 1)
        projected = result["candidates"][0]
        self.assertEqual(
            set(projected),
            {
                "candidate_ref", "query", "rank", "score", "candidate_type",
                "evidence_class", "binding_eligible", "source_sample_pts",
                "source_timebase_num", "source_timebase_den", "selected_stream_index",
                "stream_attribution_state", "occurrence_identity_state",
                "source_availability", "preview_availability",
            },
        )
        self.assertEqual(projected["source_sample_pts"], 9001)
        self.assertEqual((projected["source_timebase_num"], projected["source_timebase_den"]), (1, 90000))
        self.assertEqual(projected["evidence_class"], "MATCHED")
        self.assertFalse(projected["binding_eligible"])
        self.assertEqual(projected["selected_stream_index"], 0)
        self.assertEqual(projected["stream_attribution_state"], "VERIFIED")
        self.assertEqual(projected["occurrence_identity_state"], "VERIFIED")
        self.assertEqual(projected["source_availability"], "AVAILABLE")
        self.assertEqual(projected["preview_availability"], "NOT_OBSERVED")
        self.assertNotIn("manifest_digest", result)

    def test_invalid_bounds_fail_before_discovery(self):
        called = []
        search = build_search_tool(
            object(), discover_candidates=lambda *a, **k: called.append(True)
        )

        for top_k in (0, 101, True):
            with self.subTest(top_k=top_k), self.assertRaises(ValueError):
                search("plié", top_k=top_k)

        self.assertEqual(called, [])


if __name__ == "__main__":
    unittest.main()
