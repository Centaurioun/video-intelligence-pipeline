import unittest
import hashlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vip_fvs.discovery_service import (
    MAX_DISCOVERY_QUERY_CHARS,
    MAX_DISCOVERY_TOP_K,
    DiscoveryExecutionContext,
    DiscoveryReferenceStore,
    DiscoveryRequest,
    SimilarityMode,
    SimilarityRequest,
    _public_candidate,
    _resolve_candidate_reference,
    discover,
    discover_similar,
    resolve_source_identity_playback,
)
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body
from vip_fvs.source_playback_policy import SourcePlaybackAuthorization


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
    manifest = kwargs.pop("manifest", SimpleNamespace(manifest_digest="manifest-a"))
    engine = SimpleNamespace(
        build_generation_spec=lambda _space: SimpleNamespace(
            schema_version=schema_version,
            generation_id=generation[0],
            space_id=space[0],
        )
    )
    return DiscoveryExecutionContext(
        index_root=Path("/private/index"),
        manifest=manifest,
        runtime=object(),
        semantic_space=object(),
        engine=engine,
        **kwargs,
    )


class DiscoveryRequestTests(unittest.TestCase):
    def test_verified_identity_playback_uses_the_shared_live_policy_and_digest_check(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.mp4"
            path.write_bytes(b"synthetic media bytes")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            entry = SourceManifestEntry(
                revision_id="revision-a", content_id="content-a", source_path=path,
                source_sha256=digest, selected_stream_index=0, selection_source="synthetic-test",
                inventory_digest="a" * 64, policy_decision_ref="synthetic-policy",
                custody_state="PRESERVED", occurrence_id="occurrence-a",
            )
            body = _manifest_body((entry,))
            manifest = MultiSourceManifest((entry,), hashlib.sha256(_canonical_manifest_bytes(body)).hexdigest())
            egress = "d" * 64
            policy = SourcePlaybackAuthorization(
                policy_decision_id="synthetic_playback_policy", revision_scope=("revision-a",),
                purpose="SOURCE_PLAYBACK", sensitivity_consent="SYNTHETIC",
                allowed_artifact_types=("source_media",), provider_model_boundary="LOCAL_ONLY",
                retention_class="SOURCE_REFERENCE", expires_at="2099-01-01T00:00:00Z",
                revocation_ref=None, egress_manifest_digest=egress, decision="ALLOW",
                effective_at_use=True,
            )
            trusted = context(
                manifest=manifest, source_playback_policy_resolver=lambda _: policy,
                source_playback_egress_manifest_digest=egress,
            )
            self.assertEqual(resolve_source_identity_playback(trusted, "occurrence-a"), path.resolve())
            path.write_bytes(b"replaced synthetic source")
            with self.assertRaisesRegex(ValueError, "SOURCE_PLAYBACK_UNAVAILABLE"):
                resolve_source_identity_playback(trusted, "occurrence-a")
            with self.assertRaisesRegex(ValueError, "SOURCE_PLAYBACK_UNAVAILABLE"):
                resolve_source_identity_playback(trusted, "unknown-occurrence")

    def test_qualified_interval_fields_reach_public_candidate_without_private_identity(self):
        source = candidate(0)
        source.candidate_type = "INTERVAL"
        source.interval_availability = "AVAILABLE"
        source.interval_start_pts = 12
        source.interval_end_pts_exclusive = 28
        source.interval_timebase_num = 1001
        source.interval_timebase_den = 30000
        source.interval_provenance = "RETRIEVAL_WINDOW"
        public = _public_candidate(
            source, rank=1, context=context(), identity_refs={},
            expected_generation_id="generation-a", expected_space_id="space-a",
        )
        self.assertEqual(public.candidate_type, "INTERVAL")
        self.assertEqual(public.interval_availability, "AVAILABLE")
        self.assertEqual((public.interval_start_pts, public.interval_end_pts_exclusive), (12, 28))
        self.assertEqual((public.interval_timebase_num, public.interval_timebase_den), (1001, 30000))
        self.assertEqual(public.interval_provenance, "RETRIEVAL_WINDOW")

    def test_similarity_request_is_typed_and_bounded(self):
        request = SimilarityRequest("opaque-ref", SimilarityMode.MOMENT, 3)
        self.assertEqual((request.candidate_ref, request.mode, request.top_k),
                         ("opaque-ref", SimilarityMode.MOMENT, 3))
        for values in (("", SimilarityMode.MOMENT, 1),
                       ("opaque-ref", "MOMENT", 1),
                       ("opaque-ref", SimilarityMode.VIDEO, True)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                SimilarityRequest(*values)

    def test_discovery_preserves_partial_filter_coverage_even_without_hits(self):
        from persistent_local_index.search import MetadataFilter
        raw = SimpleNamespace(candidates=(), metadata_filter_state="PARTIAL", metadata_unknown_rows=4)
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            result = discover(DiscoveryRequest("plié", metadata_filter=MetadataFilter(codec="h264")),
                              context=context())
        self.assertEqual(result.status, "NO_MATCH")
        self.assertEqual(result.metadata_filter_state, "PARTIAL")
        self.assertEqual(result.metadata_unknown_rows, 4)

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
        self.assertEqual(set(DiscoveryRequest.__dataclass_fields__), {"query", "top_k", "metadata_filter"})

    def test_filter_rejects_invalid_ranges_and_boolean_dimensions(self):
        from persistent_local_index.search import MetadataFilter
        with self.assertRaisesRegex(ValueError, "WIDTH_RANGE"):
            MetadataFilter(min_width=200, max_width=100)
        with self.assertRaisesRegex(ValueError, "MIN_WIDTH"):
            MetadataFilter(min_width=True)


class DiscoveryDelegationTests(unittest.TestCase):
    def test_similarity_rejects_unknown_reference_and_missing_seed_row(self):
        ctx = context()
        unknown = discover_similar(SimilarityRequest("old-process-ref", SimilarityMode.MOMENT), context=ctx)
        self.assertEqual(unknown.status, "ERROR")
        self.assertEqual(unknown.error_code, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        raw = SimpleNamespace(candidates=(candidate(0),))
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw):
            found = discover(DiscoveryRequest("plié"), context=ctx)
        ctx.engine.query_similar = lambda *a, **k: self.fail("missing seed row must fail before the engine")
        missing = discover_similar(SimilarityRequest(found.candidates[0].candidate_ref,
            SimilarityMode.MOMENT), context=ctx)
        self.assertEqual(missing.error_code, "SIMILARITY_SEED_UNAVAILABLE")

    def test_similarity_rejects_generation_change_after_seed_discovery(self):
        states = ["generation-a"]
        ctx = context(generation_state=states)
        seed = SimpleNamespace(**{**candidate(0).__dict__, "row_id": 2,
            "source_sha256": "b" * 64, "source_sample_pts": 300,
            "source_timebase_num": 1, "source_timebase_den": 25,
            "selected_stream_index": 0, "stream_attribution_state": "VERIFIED"})
        with patch("vip_fvs.discovery_service._retrieve_multi_source",
                   return_value=SimpleNamespace(candidates=(seed,))):
            found = discover(DiscoveryRequest("plié"), context=ctx)
        states[0] = "generation-b"
        ctx.engine.query_similar = lambda *a, **k: self.fail("stale generation must fail before ranking")
        stale = discover_similar(SimilarityRequest(found.candidates[0].candidate_ref,
            SimilarityMode.MOMENT), context=ctx)
        self.assertEqual(stale.error_code, "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")

    def test_video_similarity_expands_verified_duplicate_occurrences_then_caps(self):
        entries = (
            SimpleNamespace(revision_id="revision-a", content_id="content-x", source_path=Path("/media/a.mp4"),
                source_sha256="b" * 64, inventory_digest="c" * 64, occurrence_id="occurrence-a",
                occurrence_identity_state="VERIFIED", selected_stream_index=0),
            SimpleNamespace(revision_id="revision-b", content_id="content-x", source_path=Path("/media/b.mp4"),
                source_sha256="b" * 64, inventory_digest="c" * 64, occurrence_id="occurrence-b",
                occurrence_identity_state="VERIFIED", selected_stream_index=0),
            SimpleNamespace(revision_id="revision-c", content_id="content-y", source_path=Path("/media/c.mp4"),
                source_sha256="d" * 64, inventory_digest="c" * 64, occurrence_id="occurrence-c",
                occurrence_identity_state="VERIFIED", selected_stream_index=0),
        )
        ctx = context(manifest=SimpleNamespace(manifest_digest="manifest-a", entries=entries))
        seed = SimpleNamespace(**{**candidate(0).__dict__, "row_id": 12,
            "source_sample_pts": 300, "source_timebase_num": 1, "source_timebase_den": 25,
            "source_sha256": "b" * 64, "stream_attribution_state": "VERIFIED",
            "selected_stream_index": 0, "occurrence_id": "occurrence-a",
            "occurrence_identity_state": "VERIFIED"})
        with patch("vip_fvs.discovery_service._retrieve_multi_source",
                   return_value=SimpleNamespace(candidates=(seed,))):
            found = discover(DiscoveryRequest("plié"), context=ctx)
        hit_low = SimpleNamespace(score=0.75, row_id=13, source_sha256="b" * 64,
            pts=400, timebase_num=1, timebase_den=25, timestamp_human="00:00:16",
            thumbnail_path=None, thumbnail_status="MISSING", stream_index=0,
            registered_locations=("/media/a.mp4", "/media/b.mp4"), source_path=None)
        hit_high = SimpleNamespace(**{**hit_low.__dict__, "score": 0.8, "row_id": 14})
        hit_other = SimpleNamespace(**{**hit_low.__dict__, "score": 0.85, "row_id": 15,
            "source_sha256": "d" * 64, "registered_locations": ("/media/c.mp4",)})
        calls = []
        ctx.engine.query_similar = lambda *a, **kw: calls.append(kw) or (hit_low, hit_high, hit_other)
        result = discover_similar(SimilarityRequest(found.candidates[0].candidate_ref,
            SimilarityMode.VIDEO, top_k=1), context=ctx)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result.status, "OK")
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].query, None)
        self.assertEqual(result.candidates[0].score, 0.85)
        self.assertEqual(result.similarity_description,
                         "Videos containing moments similar to the selected reference.")
        self.assertEqual(result.candidates[0].occurrence_identity_state, "VERIFIED")
        self.assertNotEqual(result.candidates[0].source_occurrence_ref,
                            found.candidates[0].source_occurrence_ref)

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

