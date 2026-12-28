import unittest
from pathlib import Path
from types import SimpleNamespace

from unittest.mock import patch

from vip_fvs.discovery_service import (DiscoveryExecutionContext, DiscoveryRequest,
    SimilarityMode, SimilarityRequest, discover)
from vip_fvs.mcp_tools import build_candidate_detail_tool, build_search_tool, build_similarity_tool


def candidate(ref):
    return SimpleNamespace(
        candidate_ref=ref,
        generation_ref="opaque-generation-ref",
        semantic_space_ref="opaque-space-ref",
        source_revision_ref="opaque-revision-ref",
        source_occurrence_ref="opaque-occurrence-ref",
        query="plié, arabesque",
        rank=1,
        score=0.875,
        candidate_type="POINT",
        interval_availability="UNAVAILABLE",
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
        revision_id="revision-id-private",
        occurrence_id="occurrence-id-private",
        generation_id="generation-id-private",
        space_id="semantic-space-id-private",
        thumbnail_status="MISSING",
        source_path="/private/archive/source.mp4",
        source_sha256="a" * 64,
        manifest_digest="b" * 64,
    )


class SearchToolTests(unittest.TestCase):
    def test_search_projects_native_interval_contract(self):
        result_candidate = candidate("opaque-interval")
        result_candidate.candidate_type = "INTERVAL"
        result_candidate.interval_availability = "AVAILABLE"
        result_candidate.interval_start_pts = 101
        result_candidate.interval_end_pts_exclusive = 155
        result_candidate.interval_timebase_num = 1001
        result_candidate.interval_timebase_den = 30000
        result_candidate.interval_provenance = "EDITORIAL_BOUNDARY"
        output = build_search_tool(
            object(), discover_candidates=lambda *_args, **_kwargs: SimpleNamespace(
                status="OK", index_availability="AVAILABLE", error_code=None,
                candidates=(result_candidate,), manifest_digest="private-manifest",
            ),
        )("plié")
        projected = output["candidates"][0]
        self.assertEqual(projected["candidate_type"], "INTERVAL")
        self.assertEqual(projected["interval_availability"], "AVAILABLE")
        self.assertEqual((projected["interval_start_pts"], projected["interval_end_pts_exclusive"]), (101, 155))
        self.assertEqual((projected["interval_timebase_num"], projected["interval_timebase_den"]), (1001, 30000))
        self.assertEqual(projected["interval_provenance"], "EDITORIAL_BOUNDARY")
        self.assertNotIn("manifest_digest", projected)

    def test_similarity_tool_projects_shared_service_results(self):
        candidate_result = candidate("opaque-result")
        result = SimpleNamespace(status="OK", index_availability="AVAILABLE", operation="SIMILARITY",
            similarity_mode="MOMENT", seed_candidate_ref="opaque-seed", error_code=None,
            candidates=(candidate_result,))
        with patch("vip_fvs.mcp_tools.discover_similar", return_value=result) as call:
            output = build_similarity_tool(object())("opaque-seed", "moment", 2)
        self.assertEqual(output["status"], "OK")
        self.assertEqual(output["operation"], "SIMILARITY")
        self.assertEqual(output["seed_candidate_ref"], "opaque-seed")
        request = call.call_args.args[0]
        self.assertEqual(request, SimilarityRequest("opaque-seed", SimilarityMode.MOMENT, 2))

    def test_similarity_tool_rejects_unknown_mode(self):
        with patch("vip_fvs.mcp_tools.discover_similar") as call:
            result = build_similarity_tool(object())("opaque-seed", "novel", 2)
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "SIMILARITY_MODE_INVALID")
        call.assert_not_called()

    def test_search_tool_rejects_unknown_filter_fields_explicitly(self):
        result = build_search_tool(object())("plié", metadata_filter={"raw_sql": "1=1"})
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "INVALID_METADATA_FILTER")

    def test_search_delegates_to_shared_service_and_projects_safe_candidates(self):
        context = object()
        observed = []

        def discover(request, *, context):
            observed.append((request, context))
            return SimpleNamespace(
                status="OK",
                index_availability="AVAILABLE",
                error_code=None,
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
        self.assertIsNone(result["error_code"])
        self.assertEqual(len(result["candidates"]), 1)
        projected = result["candidates"][0]
        self.assertEqual(
            set(projected),
            {
                "candidate_ref", "generation_ref", "semantic_space_ref",
                "source_revision_ref", "source_occurrence_ref", "query", "rank",
                "score", "candidate_type", "interval_availability",
                "interval_start_pts", "interval_end_pts_exclusive",
                "interval_timebase_num", "interval_timebase_den", "interval_provenance",
                "evidence_class", "binding_eligible", "source_sample_pts",
                "source_timebase_num", "source_timebase_den", "selected_stream_index",
                "stream_attribution_state", "occurrence_identity_state",
                "source_availability", "source_availability_evidence", "preview_availability",
            },
        )
        self.assertEqual(projected["source_sample_pts"], 9001)
        self.assertEqual(projected["interval_availability"], "UNAVAILABLE")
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
            with self.subTest(top_k=top_k):
                result = search("plié", top_k=top_k)
                self.assertEqual(result["status"], "ERROR")
                self.assertIn(result["error_code"], {"INVALID_TOP_K", "DISCOVERY_FAILED"})

        self.assertEqual(called, [])

    def test_service_error_code_is_preserved_without_claiming_no_match(self):
        search = build_search_tool(
            object(),
            discover_candidates=lambda *a, **k: SimpleNamespace(
                status="ERROR", index_availability="NOT_OBSERVED",
                error_code="GENERATION_ATTESTATION_REQUIRED", candidates=(),
            ),
        )
        result = search("plié")
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "GENERATION_ATTESTATION_REQUIRED")
        self.assertEqual(result["candidates"], [])

    def test_unexpected_error_details_are_sanitized(self):
        def fail(*_args, **_kwargs):
            raise RuntimeError("/private/archive/manifest.json")

        result = build_search_tool(object(), discover_candidates=fail)("plié")
        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "DISCOVERY_FAILED")
        self.assertNotIn("/private", repr(result))

    def test_error_code_shape_does_not_make_untrusted_exception_text_safe(self):
        def fail(*_args, **_kwargs):
            raise RuntimeError("PRIVATE_TOKEN: /private/archive/manifest.json")

        result = build_search_tool(object(), discover_candidates=fail)("plié")
        self.assertEqual(result["error_code"], "DISCOVERY_FAILED")

    def test_untrusted_service_error_code_is_not_reflected(self):
        result = build_search_tool(
            object(),
            discover_candidates=lambda *a, **k: SimpleNamespace(
                status="ERROR", index_availability="NOT_OBSERVED",
                error_code="PRIVATE_TOKEN", candidates=(),
            ),
        )("plié")
        self.assertEqual(result["error_code"], "DISCOVERY_FAILED")

    def test_candidate_detail_resolves_transient_ref_and_projects_allowlist(self):
        view = candidate("opaque-ref")
        with patch(
            "vip_fvs.mcp_tools._resolve_candidate_reference",
            return_value=SimpleNamespace(candidate=object(), public_candidate=view),
        ) as resolve:
            result = build_candidate_detail_tool(object())("opaque-ref")

        resolve.assert_called_once()
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["candidate"]["candidate_ref"], "opaque-ref")
        self.assertNotIn("source_path", result["candidate"])
        self.assertNotIn("source_sha256", result["candidate"])

    def test_candidate_detail_resolves_real_context_local_reference(self):
        context = DiscoveryExecutionContext(
            index_root=Path("/private/index"),
            manifest=SimpleNamespace(manifest_digest="private-manifest-digest"),
            runtime=object(),
            semantic_space=object(),
            engine=SimpleNamespace(
                build_generation_spec=lambda _space: SimpleNamespace(
                    schema_version=1,
                    generation_id="generation-id-private",
                    space_id="semantic-space-id-private",
                )
            ),
        )
        internal = candidate("unused")
        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            return_value=SimpleNamespace(candidates=(internal,)),
        ):
            result = discover(DiscoveryRequest("plié"), context=context)

        detail = build_candidate_detail_tool(context)(result.candidates[0].candidate_ref)
        self.assertEqual(detail["status"], "OK")
        self.assertEqual(detail["candidate"]["candidate_ref"], result.candidates[0].candidate_ref)
        self.assertEqual(detail["candidate"]["source_sample_pts"], 9001)
        self.assertEqual(detail["candidate"]["source_timebase_den"], 90000)
        self.assertNotIn("source_path", repr(detail))
        self.assertNotIn("source_sha256", repr(detail))
        for private_id in (
            "revision-id-private", "occurrence-id-private",
            "generation-id-private", "semantic-space-id-private",
            "private-manifest-digest",
        ):
            self.assertNotIn(private_id, repr(detail))

    def test_unknown_candidate_detail_ref_is_refused(self):
        with patch(
            "vip_fvs.mcp_tools._resolve_candidate_reference",
            side_effect=ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"),
        ):
            result = build_candidate_detail_tool(object())("unknown")

        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        self.assertIsNone(result["candidate"])

    def test_candidate_detail_preserves_scope_change_refusal_code(self):
        with patch(
            "vip_fvs.mcp_tools._resolve_candidate_reference",
            side_effect=ValueError("DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION"),
        ):
            result = build_candidate_detail_tool(object())("opaque-ref")

        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["error_code"], "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION")
        self.assertIsNone(result["candidate"])


if __name__ == "__main__":
    unittest.main()
