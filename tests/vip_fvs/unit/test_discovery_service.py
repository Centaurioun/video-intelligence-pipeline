import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vip_fvs.discovery_service import (
    MAX_DISCOVERY_TOP_K,
    DiscoveryExecutionContext,
    DiscoveryRequest,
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
        thumbnail_status=thumbnail_status,
        source_path="/private/archive/video.mp4",
        source_sha256="b" * 64,
        thumbnail_path="/private/cache/thumb.jpg",
        inventory_digest="c" * 64,
    )


def context(*, schema_version=1, **kwargs):
    engine = SimpleNamespace(
        build_generation_spec=lambda _space: SimpleNamespace(schema_version=schema_version)
    )
    return DiscoveryExecutionContext(
        index_root=Path("/private/index"),
        manifest=object(),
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

    def test_search_request_cannot_supply_execution_authority(self):
        self.assertEqual(set(DiscoveryRequest.__dataclass_fields__), {"query", "top_k"})


class DiscoveryDelegationTests(unittest.TestCase):
    def test_schema_v2_requires_attestation_before_retrieval(self):
        with patch("vip_fvs.discovery_service._retrieve_multi_source") as retrieve:
            with self.assertRaisesRegex(ValueError, "GENERATION_ATTESTATION_REQUIRED"):
                discover(DiscoveryRequest("plié"), context=context(schema_version=2))
        retrieve.assert_not_called()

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
        ) as call, patch("vip_fvs.discovery_service.secrets.token_urlsafe", side_effect=["ref-a", "ref-b"]):
            result = discover(request, context=ctx)

        self.assertEqual(len(result.candidates), 2)
        self.assertEqual([item.candidate_ref for item in result.candidates], ["ref-a", "ref-b"])
        self.assertEqual([item.rank for item in result.candidates], [1, 2])
        self.assertEqual(result.candidates[0].query, request.query)
        self.assertEqual(result.index_availability, "AVAILABLE")
        self.assertEqual(result.candidates[0].source_availability, "UNAVAILABLE")
        self.assertEqual(result.candidates[0].preview_availability, "AVAILABLE")
        self.assertFalse(hasattr(result.candidates[0], "source_path"))
        self.assertFalse(hasattr(result.candidates[0], "source_sha256"))
        self.assertFalse(hasattr(result.candidates[0], "thumbnail_path"))
        self.assertFalse(hasattr(result, "manifest_digest"))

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
        with patch("vip_fvs.discovery_service._retrieve_multi_source", return_value=raw), patch(
            "vip_fvs.discovery_service.secrets.token_urlsafe", return_value="ref-a"
        ):
            result = discover(DiscoveryRequest("plié"), context=context())

        self.assertEqual(result.candidates[0].source_availability, "NOT_OBSERVED")
        self.assertEqual(result.candidates[0].preview_availability, "UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
