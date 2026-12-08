"""Synthetic composition checks for the four accepted retrieval routes."""

from __future__ import annotations

from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class _Hit:
    rank: int
    score: float
    identity: object


def test_one_rank_with_multiple_occurrence_bindings_is_ambiguous_not_expanded() -> None:
    """A video window bound to two source occurrences must not become two ranks."""
    try:
        from vip_fvs.eval_runner import compose_candidate_projection
    except ImportError:
        pytest.fail(
            "composition seam is missing: one route rank must remain one candidate",
            pytrace=False,
        )

    window = {
        "generation_id": "a" * 64,
        "revision_id": "11111111-1111-4111-8111-111111111111",
        "video_space_id": "b" * 64,
        "profile_fingerprint": "c" * 64,
        "window_fingerprint": "d" * 64,
        "source_sha256": "e" * 64,
        "stream_index": 0,
        "start_pts": 90,
        "end_pts_exclusive": 180,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": (
            {"source_id": "source-a", "source_revision_id": "revision-a",
             "occurrence_id": "occurrence-a", "occurrence_identity_state": "VERIFIED"},
            {"source_id": "source-b", "source_revision_id": "revision-b",
             "occurrence_id": "occurrence-b", "occurrence_identity_state": "VERIFIED"},
        ),
    }
    route_result = {"status": "OK", "hits": [_Hit(rank=1, score=0.9, identity=window)]}

    projection = compose_candidate_projection(
        route_result,
        query_modality="TEXT",
        target_representation="VIDEO_WINDOW",
    )

    assert len(projection.candidates) == 1
    assert projection.candidates[0].rank == 1
    assert projection.candidates[0].mapping_state.value == "AMBIGUOUS"
    assert projection.candidates[0].movement_instance_id is None


def test_actual_image_route_candidate_maps_with_independent_v3_origin(tmp_path) -> None:
    """The actual IMAGE→POINT route result maps through a separately prepared V3 authority."""
    try:
        from vip_fvs.eval_runner import compose_candidate_projection
    except ImportError:
        pytest.fail("composition seam is missing: actual route identity cannot reach V3 mapping", pytrace=False)

    from fractions import Fraction

    from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
    from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture
    from vip_fvs.eval_contracts import (
        COORDINATE_ORIGIN_AUTHORITY_SCHEMA_VERSION,
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        CoordinateOriginAuthority,
        MovementAnnotationManifest,
        MovementInstanceUnit,
        VerifiedSourceOccurrenceBinding,
        verify_movement_annotation_manifest,
    )
    from vip_fvs.mcp_tools import build_search_by_image_tool
    from vip_fvs.visual_rag_contracts import RationalTimebase

    fx = _persisted_fixture(tmp_path)
    timebase = RationalTimebase(1, 30)
    origin = "synthetic-origin-image-1"
    authority = CoordinateOriginAuthority(
        "candidate-source-1", fx["candidate_sha"], "candidate-revision-1",
        "candidate-occurrence-1", 2, timebase, "SYNTHETIC_PTS", origin,
        "fixture-authority-image-1", COORDINATE_ORIGIN_AUTHORITY_SCHEMA_VERSION,
    )
    unit = MovementInstanceUnit(
        "candidate-source-1", fx["candidate_sha"], "candidate-revision-1",
        "candidate-occurrence-1", 2, timebase, 0, 90, "SYNTHETIC_PTS",
        "ann.image.synthetic.v1", "1" * 64, origin,
        "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        "candidate-source-1", fx["candidate_sha"], "candidate-revision-1",
        "candidate-occurrence-1", origin, authority.commitment, 2, timebase,
    )
    manifest = MovementAnnotationManifest(
        "ann.image.synthetic.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,),
        (binding,), MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION, (authority,),
    )
    verified = verify_movement_annotation_manifest(
        manifest, expected_manifest_digest=manifest.manifest_digest,
    )
    # These caller-held roots are fixed before the route call and remain separate
    # from the result object being projected.
    expected_origin_roots = (authority.commitment,)
    expected_manifest_root = verified.commitment

    route = build_search_by_image_tool(_serving_context(fx))
    route_result = route(reference_id="reference-image-1", top_k=3)
    assert route_result["status"] == "OK"
    assert route_result["query_modality"] == "IMAGE_REFERENCE"

    projection = compose_candidate_projection(
        route_result,
        query_modality="IMAGE",
        target_representation="POINT",
        verified_manifest=verified,
        expected_manifest_commitment=expected_manifest_root,
        candidate_origin_authorities=(authority,),
        expected_candidate_origin_authority_commitments=expected_origin_roots,
    )

    assert [candidate.rank for candidate in projection.candidates] == [1, 2, 3]
    assert [candidate.mapping_state.value for candidate in projection.candidates] == ["MAPPED"] * 3
    assert {candidate.movement_instance_id for candidate in projection.candidates} == {
        unit.movement_instance_id,
    }
    assert [candidate.identity.source_sample_pts for candidate in projection.candidates] == [0, 30, 60]


def test_unavailable_invocation_is_recorded_as_failed_without_metrics() -> None:
    try:
        from vip_fvs.eval_runner import compose_route_execution
    except ImportError:
        pytest.fail("composition runner is missing: unavailable route must remain an explicit failure", pytrace=False)

    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    from vip_fvs.eval_metrics import ArmIdentity, RetrievalExecutionStatus

    _, inputs = _authority_metric_inputs()
    template = inputs[0]
    calls = []

    def unavailable_route():
        calls.append("called")
        return {"status": "UNAVAILABLE", "error_code": "INDEX_UNAVAILABLE", "hits": []}

    record = compose_route_execution(
        unavailable_route,
        query_metric_input=template,
        arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(),
        expected_eligible_universe_digest=template.eligible_universe_digest,
    )

    assert calls == ["called"]
    assert record.execution_status is RetrievalExecutionStatus.FAILED
    assert record.error_code == "INDEX_UNAVAILABLE"
    assert record.query_metric_input is None
    assert record.metric_result is None


def test_successful_candidates_without_v3_origin_authority_are_not_scored() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution

    _, inputs = _authority_metric_inputs()
    record = compose_route_execution(
        lambda: {"status": "OK", "hits": [_Hit(1, 0.9, {"candidate_ref": "opaque-ref"})]},
        query_metric_input=inputs[0],
        arm_identity=ArmIdentity("text-point", "TEXT", "POINT", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(),
        expected_eligible_universe_digest=inputs[0].eligible_universe_digest,
    )

    assert record.metric_result is None
    assert record.error_code == "CANDIDATE_ORIGIN_AUTHORITY_UNAVAILABLE"


def test_evidence_qualified_metric_is_built_from_mapped_ranked_route_result() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    from vip_fvs.eval_metrics import ArmIdentity, RetrievalExecutionStatus
    from vip_fvs.eval_runner import compose_route_execution
    from vip_fvs.visual_rag_contracts import PointCandidateIdentity

    authority_binding, inputs = _authority_metric_inputs()
    annotation = authority_binding.verified_annotation
    unit = annotation.manifest.movement_units[0]
    template = next(qi for qi in inputs if unit.movement_instance_id in qi.frozen_judgment_pool)
    identity = PointCandidateIdentity(
        "a" * 64, "b" * 64, "synthetic-point-key", unit.source_revision_id,
        unit.source_sha256, unit.occurrence_id, unit.stream_index, unit.start_pts,
        unit.timebase,
    )
    authorities = annotation.manifest.origin_authorities
    roots = tuple(item.commitment for item in authorities)
    route_calls = []

    def image_route():
        route_calls.append("search_by_image")
        return {
            "status": "OK",
            "query_modality": "IMAGE_REFERENCE",
            "reference": {"reference_id": "synthetic-ref", "media_sha256": "f" * 64},
            "target": {"representation": "POINT"},
            "hits": [{"rank": 1, "dense_score": 0.99, "candidate_identity": identity}],
        }

    arm = ArmIdentity("image-point", "IMAGE", "POINT", "route-v1", "gen-v1", "space-v1")
    record = compose_route_execution(
        image_route,
        query_metric_input=template,
        arm_identity=arm,
        policy=_policy(),
        expected_eligible_universe_digest=template.eligible_universe_digest,
        verified_manifest=annotation,
        candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )

    assert route_calls == ["search_by_image"]
    assert record.error_code is None, record.candidates
    assert record.execution_status is RetrievalExecutionStatus.SUCCESS_TRUNCATED
    assert record.query_metric_input is not None
    assert record.query_metric_input.schema_version == "vip.eval.metric_input.v3"
    assert record.query_metric_input.arm_identity == arm
    assert record.query_metric_input.submitted_ranking[0].movement_instance_id == unit.movement_instance_id
    assert record.metric_result is not None


def test_actual_text_video_window_route_preserves_native_identity_and_maps(tmp_path) -> None:
    from fractions import Fraction

    from tests.vip_fvs.integration.test_video_serving import _persist_admitted_synthetic_revision
    from vip_fvs.eval_contracts import (
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        CoordinateOriginAuthority,
        MovementAnnotationManifest,
        MovementInstanceUnit,
        VerifiedSourceOccurrenceBinding,
        verify_movement_annotation_manifest,
    )
    from vip_fvs.eval_runner import compose_candidate_projection
    from vip_fvs.local_semantic import fake_text_embedder, resolve_synthetic_eg2_runtime
    from vip_fvs.mcp_tools import build_video_search_tool
    from vip_fvs.visual_rag_contracts import RationalTimebase

    index_root = tmp_path / "admitted-video"
    profile, identity, trust = _persist_admitted_synthetic_revision(index_root)
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder,
        video_encoder=lambda _windows: None,
    )
    expected_window = identity.expected_coverage[0]
    occurrence = expected_window["occurrence_bindings"][0]
    timebase = RationalTimebase(expected_window["timebase_num"], expected_window["timebase_den"])
    origin = "synthetic-origin-video-1"
    authority = CoordinateOriginAuthority(
        "video-source-1", expected_window["source_sha256"], occurrence["source_revision_id"],
        occurrence["occurrence_id"], expected_window["stream_index"], timebase,
        "SYNTHETIC_PTS", origin, "fixture-authority-video-1",
    )
    unit = MovementInstanceUnit(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.selected_stream_index, timebase,
        expected_window["start_pts"], expected_window["end_pts_exclusive"],
        "SYNTHETIC_PTS", "ann.video.synthetic.v1", "2" * 64, origin,
        "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, origin, authority.commitment,
        authority.selected_stream_index, timebase,
    )
    manifest = MovementAnnotationManifest(
        "ann.video.synthetic.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,),
        (binding,), MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION, (authority,),
    )
    verified = verify_movement_annotation_manifest(
        manifest, expected_manifest_digest=manifest.manifest_digest,
    )
    expected_origin_roots = (authority.commitment,)

    route = build_video_search_tool(
        index_root=index_root,
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        admission_receipt_sha256=trust.admission_receipt_sha256,
        runtime=runtime,
    )
    route_result = route(query="a dancer turns", top_k=5)
    assert route_result["status"] == "OK"
    assert route_result["representation_kind"] == "VIDEO_WINDOW"

    projection = compose_candidate_projection(
        route_result,
        query_modality="TEXT",
        target_representation="VIDEO_WINDOW",
        verified_manifest=verified,
        expected_manifest_commitment=verified.commitment,
        candidate_origin_authorities=(authority,),
        expected_candidate_origin_authority_commitments=expected_origin_roots,
    )

    assert len(projection.candidates) == 1
    candidate = projection.candidates[0]
    assert candidate.mapping_state.value == "MAPPED"
    assert candidate.movement_instance_id == unit.movement_instance_id
    assert candidate.identity.source_sha256 == authority.source_sha256
    assert candidate.identity.occurrence_id == authority.occurrence_id
    assert candidate.identity.selected_stream_index == authority.selected_stream_index
    assert candidate.identity.timebase == timebase
    assert (candidate.identity.start_pts, candidate.identity.end_pts_exclusive) == (
        expected_window["start_pts"], expected_window["end_pts_exclusive"],
    )


def test_actual_video_reference_route_keeps_query_provenance_separate_from_candidate_origin(tmp_path) -> None:
    from fractions import Fraction

    from tests.vip_fvs.integration.test_video_reference_retrieval import (
        _make_reference_fixture,
        _make_service_context,
    )
    from vip_fvs.eval_contracts import (
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        CoordinateOriginAuthority,
        MovementAnnotationManifest,
        MovementInstanceUnit,
        VerifiedSourceOccurrenceBinding,
        verify_movement_annotation_manifest,
    )
    from vip_fvs.eval_runner import compose_candidate_projection
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    from vip_fvs.visual_rag_contracts import RationalTimebase

    fixture = _make_reference_fixture(tmp_path / "video-reference")
    expected_window = fixture["identity"].expected_coverage[0]
    occurrence = expected_window["occurrence_bindings"][0]
    timebase = RationalTimebase(expected_window["timebase_num"], expected_window["timebase_den"])
    origin = "synthetic-origin-video-reference-1"
    authority = CoordinateOriginAuthority(
        "video-source-reference-1", expected_window["source_sha256"],
        occurrence["source_revision_id"], occurrence["occurrence_id"],
        expected_window["stream_index"], timebase, "SYNTHETIC_PTS", origin,
        "fixture-authority-video-reference-1",
    )
    unit = MovementInstanceUnit(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.selected_stream_index, timebase,
        expected_window["start_pts"], expected_window["end_pts_exclusive"],
        "SYNTHETIC_PTS", "ann.video-reference.synthetic.v1", "3" * 64,
        origin, "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, origin, authority.commitment,
        authority.selected_stream_index, timebase,
    )
    manifest = MovementAnnotationManifest(
        "ann.video-reference.synthetic.v1", "SYNTHETIC_PTS", Fraction(1, 2),
        (unit,), (binding,), MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        (authority,),
    )
    verified = verify_movement_annotation_manifest(
        manifest, expected_manifest_digest=manifest.manifest_digest,
    )
    roots = (authority.commitment,)
    history = VideoReferenceSessionHistory()
    resolver_history = {}
    route = build_search_by_video_reference_tool(
        _make_service_context(fixture), session_history=history,
        session_key=history.session_key, resolver_history=resolver_history,
    )
    route_result = route(reference_id="p3-video-reference-9", top_k=1)
    route.commit_session_history()
    assert route_result["status"] == "OK"
    assert route_result["query_modality"] == "VIDEO_REFERENCE"

    projection = compose_candidate_projection(
        route_result,
        query_modality="VIDEO",
        target_representation="VIDEO_WINDOW",
        verified_manifest=verified,
        expected_manifest_commitment=verified.commitment,
        candidate_origin_authorities=(authority,),
        expected_candidate_origin_authority_commitments=roots,
    )

    candidate = projection.candidates[0]
    assert candidate.mapping_state.value == "MAPPED"
    assert candidate.identity.source_sha256 == authority.source_sha256
    query_digest = fixture["registry"].entries["p3-video-reference-9"].expected_sha256
    assert route_result["query_provenance"]["query_media_sha256"] == query_digest
    assert query_digest != candidate.identity.source_sha256
    assert candidate.identity.timebase == timebase


def test_actual_text_point_route_resolves_private_candidate_reference_and_maps(tmp_path) -> None:
    from fractions import Fraction

    from tests.vip_fvs.integration.test_desktop_shared_retrieval import _build_desktop_fixtures
    from vip_fvs import cli
    from vip_fvs.eval_contracts import (
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        CoordinateOriginAuthority,
        MovementAnnotationManifest,
        MovementInstanceUnit,
        VerifiedSourceOccurrenceBinding,
        verify_movement_annotation_manifest,
    )
    from vip_fvs.eval_runner import compose_candidate_projection
    from vip_fvs.mcp_tools import build_search_tool
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import load_multi_source_manifest
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context
    from vip_fvs.visual_rag_contracts import RationalTimebase

    fixtures = _build_desktop_fixtures(tmp_path)
    runtime = cli._fake_runtime()
    manifest = load_multi_source_manifest(fixtures["manifest_path"])
    entry = manifest.entries[0]
    occurrence_id = "occ-ballet-1"
    timebase = RationalTimebase(1, 1000)
    origin = "synthetic-origin-text-point-1"
    authority = CoordinateOriginAuthority(
        "ballet-source-1", entry.source_sha256, entry.revision_id, occurrence_id,
        entry.selected_stream_index, timebase, "SYNTHETIC_PTS", origin,
        "fixture-authority-text-point-1",
    )
    unit = MovementInstanceUnit(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.selected_stream_index, timebase,
        0, 3000, "SYNTHETIC_PTS", "ann.text-point.synthetic.v1", "4" * 64,
        origin, "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, origin, authority.commitment,
        authority.selected_stream_index, timebase,
    )
    annotation = MovementAnnotationManifest(
        "ann.text-point.synthetic.v1", "SYNTHETIC_PTS", Fraction(1, 2),
        (unit,), (binding,), MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        (authority,),
    )
    verified = verify_movement_annotation_manifest(
        annotation, expected_manifest_digest=annotation.manifest_digest,
    )
    context = build_trusted_discovery_context(
        index_root=fixtures["index_root"], manifest=manifest, runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(fixtures["source_manifest_path"],),
    )
    route = build_search_tool(context)
    route_result = route(query="arabesque", top_k=5, metadata_filter=None)
    assert route_result["status"] == "OK"
    assert route_result["candidates"]
    from vip_fvs.discovery_service import _resolve_candidate_reference
    resolved = _resolve_candidate_reference(
        context, route_result["candidates"][0]["candidate_ref"],
    ).candidate
    assert (resolved.source_sha256, resolved.revision_id, resolved.occurrence_id,
            resolved.selected_stream_index, resolved.source_timebase_num,
            resolved.source_timebase_den, resolved.source_sample_pts,
            resolved.occurrence_identity_state, resolved.stream_attribution_state) == (
        entry.source_sha256, entry.revision_id, occurrence_id, 0, 1, 1000,
        resolved.source_sample_pts, "VERIFIED", "VERIFIED",
    )

    projection = compose_candidate_projection(
        route_result,
        query_modality="TEXT",
        target_representation="POINT",
        verified_manifest=verified,
        expected_manifest_commitment=verified.commitment,
        candidate_origin_authorities=(authority,),
        expected_candidate_origin_authority_commitments=(authority.commitment,),
        candidate_reference_context=context,
    )

    assert [candidate.rank for candidate in projection.candidates] == [
        candidate["rank"] for candidate in route_result["candidates"]
    ]
    assert all(candidate.mapping_state.value == "MAPPED" for candidate in projection.candidates), projection
    assert {candidate.movement_instance_id for candidate in projection.candidates} == {
        unit.movement_instance_id,
    }
    assert all(candidate.identity.source_sha256 == entry.source_sha256
               for candidate in projection.candidates)
    assert all(candidate.identity.occurrence_id == occurrence_id
               for candidate in projection.candidates)
