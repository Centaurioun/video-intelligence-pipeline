import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vip_fvs.discovery_service import (
    MAX_DISCOVERY_QUERY_CHARS,
    MAX_DISCOVERY_TOP_K,
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    DiscoveryRequest,
    _resolve_candidate_reference,
    discover,
)


def candidate(index, *, revision_id="revision-a", thumbnail_status="PRESENT"):
    return SimpleNamespace(
        query="  arabesk müzik  ",
        rank=index + 1,
        score=0.91 - index / 100,
        candidate_type="POINT",
        evidence_class="MATCHED",
        binding_eligible=False,
        source_sample_pts=300 + index,
        source_timebase_num=1,
        source_timebase_den=25,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED",
        revision_id=revision_id,
        occurrence_id=f"occurrence-{index}",
        generation_id="generation-a",
        space_id="space-a",
        thumbnail_status=thumbnail_status,
        source_path="/private/archive/video.mp4",
        source_sha256="b" * 64,
        thumbnail_path="/private/cache/thumb.jpg",
        inventory_digest="c" * 64,
    )


def context(*, schema_version=1, **kwargs):
    generation = kwargs.pop("generation_state", ["generation-a"])
    space = kwargs.pop("space_state", ["space-a"])
    engine = SimpleNamespace(
        build_generation_spec=lambda _space: SimpleNamespace(
            schema_version=schema_version,
            generation_id=generation[0],
            space_id=space[0],
        )
    )
    return DiscoveryExecutionContext(
        index_root=Path("/private/index"),
        manifest=SimpleNamespace(manifest_digest="manifest-a"),
        runtime=object(),
        semantic_space=object(),
        engine=engine,
        **kwargs,
    )


class DiscoveryRequestTests(unittest.TestCase):
    def test_request_bounds_user_controlled_top_k(self):
        self.assertEqual(DiscoveryRequest("plié").top_k, 5)
        self.assertEqual(DiscoveryRequest("plié", MAX_DISCOVERY_TOP_K).top_k, MAX_DISCOVERY_TOP_K)
        for value in (0, MAX_DISCOVERY_TOP_K + 1, True, 1.5):
            with self.subTest(value=value), self.assertRaises(ValueError):
                DiscoveryRequest("plié", value)

    def test_request_rejects_blank_query(self):
        for value in ("", "  ", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                DiscoveryRequest(value)

    def test_request_bounds_query_length_without_rewriting_text(self):
        query = "é" * MAX_DISCOVERY_QUERY_CHARS
        self.assertEqual(DiscoveryRequest(query).query, query)
        with self.assertRaisesRegex(ValueError, "DISCOVERY_QUERY_TOO_LONG"):
            DiscoveryRequest(query + "é")

    def test_search_request_cannot_supply_execution_authority(self):
        self.assertEqual(set(DiscoveryRequest.__dataclass_fields__), {"query", "top_k"})


class DiscoveryDelegationTests(unittest.TestCase):
    def test_schema_v2_requires_attestation_before_retrieval(self):
        with patch("vip_fvs.discovery_service._retrieve_multi_source") as retrieve:
            result = discover(DiscoveryRequest("plié"), context=context(schema_version=2))
        self.assertEqual(result.status, "ERROR")
        self.assertEqual(result.error_code, "GENERATION_ATTESTATION_REQUIRED")
        retrieve.assert_not_called()

    def test_generation_spec_exception_is_sanitized_at_discovery_boundary(self):
        ctx = context()
        ctx.engine.build_generation_spec = lambda _space: (_ for _ in ()).throw(
            RuntimeError("/private/index/attestation.json")
        )
        result = discover(DiscoveryRequest("plié"), context=ctx)
        self.assertEqual(result.status, "ERROR")
        self.assertEqual(result.error_code, "DISCOVERY_FAILED")
        self.assertNotIn("/private", repr(result))

    def test_attestation_does_not_enable_occurrence_expansion(self):
        ctx = context(expected_attestation_sha256="a" * 64)
        self.assertFalse(ctx.allow_verified_multi_occurrence_attribution)

    def test_delegates_attested_trusted_inputs_and_returns_safe_bounded_view(self):
        request = DiscoveryRequest("  arabesk müzik  ", top_k=2)
        ctx = context(
            schema_version=2,
            expected_attestation_sha256="a" * 64,
            inventory_payloads=(object(),),
            source_manifest_paths=("/private/inventory.json",),
            allowed_inventory_root="/private",
            source_availability_by_revision={"revision-a": "UNAVAILABLE"},
        )
        raw = SimpleNamespace(candidates=tuple(candidate(i) for i in range(4)))
        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source", return_value=raw
        ) as call:
            result = discover(request, context=ctx)

        self.assertEqual(len(result.candidates), 2)
        self.assertNotEqual(result.candidates[0].candidate_ref, result.candidates[1].candidate_ref)
        self.assertEqual(result.candidates[0].generation_ref, result.candidates[1].generation_ref)
        self.assertEqual(result.candidates[0].semantic_space_ref, result.candidates[1].semantic_space_ref)
        self.assertEqual(result.candidates[0].source_revision_ref, result.candidates[1].source_revision_ref)
        self.assertNotEqual(result.candidates[0].source_occurrence_ref, result.candidates[1].source_occurrence_ref)
        self.assertEqual([item.rank for item in result.candidates], [1, 2])
        self.assertEqual(result.candidates[0].query, request.query)
        self.assertEqual(result.candidates[0].candidate_type, "POINT")
        self.assertEqual(result.candidates[0].interval_availability, "UNAVAILABLE")
        self.assertEqual(result.index_availability, "AVAILABLE")
        self.assertEqual(result.candidates[0].source_availability, "UNAVAILABLE")
        self.assertEqual(result.candidates[0].preview_availability, "AVAILABLE")
        self.assertFalse(hasattr(result.candidates[0], "source_path"))
        self.assertFalse(hasattr(result.candidates[0], "source_sha256"))
        self.assertFalse(hasattr(result.candidates[0], "thumbnail_path"))
        self.assertFalse(hasattr(result, "manifest_digest"))
        binding = _resolve_candidate_reference(ctx, result.candidates[0].candidate_ref)
        self.assertEqual(binding.generation_id, "generation-a")
        self.assertEqual(binding.semantic_space_id, "space-a")
        self.assertEqual(binding.source_revision_id, "revision-a")
        self.assertEqual(binding.source_occurrence_id, "occurrence-0")
        self.assertIs(binding.candidate, raw.candidates[0])
        self.assertIs(binding.public_candidate, result.candidates[0])
        with self.assertRaisesRegex(ValueError, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
            _resolve_candidate_reference(ctx, "unknown-reference")

        args, kwargs = call.call_args
        self.assertEqual(args, (ctx.index_root, ctx.manifest, request.query))
        self.assertIs(kwargs["runtime"], ctx.runtime)
        self.assertIs(kwargs["semantic_space"], ctx.semantic_space)
        self.assertIs(kwargs["engine"], ctx.engine)
        self.assertEqual(kwargs["top_k"], 2)
        self.assertEqual(kwargs["expected_attestation_sha256"], "a" * 64)
        self.assertFalse(kwargs["allow_verified_multi_occurrence_attribution"])
        self.assertEqual(kwargs["source_manifest_paths"], ctx.source_manifest_paths)

    def test_missing_preview_and_source_state_remain_explicit(self):
        raw = SimpleNamespace(candidates=(candidate(0, thumbnail_status="MISSING"),))
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            result = discover(DiscoveryRequest("plié"), context=context())

        self.assertEqual(result.candidates[0].source_availability, "NOT_OBSERVED")
        self.assertEqual(result.candidates[0].preview_availability, "UNAVAILABLE")

    def test_reference_store_evicts_old_bindings_and_clear_invalidates_all(self):
        store = DiscoveryReferenceStore(max_candidates=1)
        ctx = context(reference_store=store)
        raw = SimpleNamespace(candidates=(candidate(0), candidate(1)))
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            result = discover(DiscoveryRequest("plié", top_k=2), context=ctx)

        with self.assertRaisesRegex(ValueError, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
            _resolve_candidate_reference(ctx, result.candidates[0].candidate_ref)
        self.assertIs(
            _resolve_candidate_reference(ctx, result.candidates[1].candidate_ref).candidate,
            raw.candidates[1],
        )
        store.clear()
        with self.assertRaisesRegex(ValueError, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
            _resolve_candidate_reference(ctx, result.candidates[1].candidate_ref)

    def test_generation_change_invalidates_previous_candidate_references(self):
        generation = ["generation-a"]
        ctx = context(generation_state=generation)
        raw = SimpleNamespace(candidates=(candidate(0),))
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            result = discover(DiscoveryRequest("plié"), context=ctx)

        generation[0] = "generation-b"
        with self.assertRaisesRegex(ValueError, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"):
            _resolve_candidate_reference(ctx, result.candidates[0].candidate_ref)

    def test_scope_change_during_reference_resolution_refuses_stale_candidate(self):
        ctx = context()
        raw = SimpleNamespace(candidates=(candidate(0),))
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            result = discover(DiscoveryRequest("plié"), context=ctx)

        resolve = ctx.reference_store.resolve

        def change_scope_after_lookup(candidate_ref, **kwargs):
            binding = resolve(candidate_ref, **kwargs)
            ctx.reference_store.activate_scope(("generation-b",))
            return binding

        with patch.object(ctx.reference_store, "resolve", side_effect=change_scope_after_lookup):
            with self.assertRaisesRegex(ValueError, "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION"):
                _resolve_candidate_reference(ctx, result.candidates[0].candidate_ref)

    def test_concurrent_scope_change_refuses_to_register_old_search_results(self):
        ctx = context()
        raw = SimpleNamespace(candidates=(candidate(0),))

        def change_scope_during_search(*_args, **_kwargs):
            ctx.reference_store.activate_scope(("new-generation",))
            return raw

        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            side_effect=change_scope_during_search,
        ):
            result = discover(DiscoveryRequest("plié"), context=ctx)

        self.assertEqual(result.status, "ERROR")
        self.assertEqual(result.error_code, "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        self.assertEqual(result.candidates, ())

    def test_empty_search_also_checks_scope_before_returning_no_match(self):
        ctx = context()

        def change_scope_during_empty_search(*_args, **_kwargs):
            ctx.reference_store.activate_scope(("new-generation",))
            return SimpleNamespace(candidates=())

        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            side_effect=change_scope_during_empty_search,
        ):
            result = discover(DiscoveryRequest("plié"), context=ctx)

        self.assertEqual(result.status, "ERROR")
        self.assertEqual(result.error_code, "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH")
        self.assertEqual(result.candidates, ())

    def test_retrieval_failures_return_typed_sanitized_outcomes(self):
        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            side_effect=ValueError("INDEX_FILE_MISSING:/private/index/vectors.f32"),
        ):
            unavailable = discover(DiscoveryRequest("plié"), context=context())
        self.assertEqual(unavailable.status, "UNAVAILABLE")
        self.assertEqual(unavailable.index_availability, "UNAVAILABLE")
        self.assertEqual(unavailable.error_code, "INDEX_FILE_MISSING")
        self.assertNotIn("/private", repr(unavailable))

        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            side_effect=ValueError("SOURCE_OCCURRENCE_AMBIGUOUS"),
        ):
            error = discover(DiscoveryRequest("plié"), context=context())
        self.assertEqual(error.status, "ERROR")
        self.assertEqual(error.index_availability, "NOT_OBSERVED")
        self.assertEqual(error.error_code, "SOURCE_OCCURRENCE_AMBIGUOUS")

    def test_storage_error_does_not_leak_os_path_or_claim_index_state(self):
        with patch(
            "vip_fvs.discovery_service._retrieve_multi_source",
            side_effect=PermissionError("/private/inventory/source_manifest.json"),
        ):
            result = discover(DiscoveryRequest("plié"), context=context())
        self.assertEqual(result.status, "UNAVAILABLE")
        self.assertEqual(result.index_availability, "NOT_OBSERVED")
        self.assertEqual(result.error_code, "DISCOVERY_STORAGE_UNAVAILABLE")
        self.assertNotIn("/private", repr(result))


if __name__ == "__main__":
    unittest.main()

