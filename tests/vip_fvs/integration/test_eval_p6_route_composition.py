"""Synthetic composition checks for the four accepted retrieval routes."""

from __future__ import annotations

from dataclasses import dataclass

import pytest


@dataclass(frozen=True)
class _Hit:
    rank: int
    score: float
    identity: object


def _p6_input_for_candidate_annotation(verified_candidate_annotation, *, arm):
    """Freeze a synthetic query/gallery evaluation before invoking the actual route."""
    from dataclasses import replace

    from gate0.identity import digest_json
    from tests.vip_fvs.unit.test_eval_metrics import _policy
    from vip_fvs.eval_contracts import (
        CoordinateOriginAuthority, EvalAssetRecord, EvalJudgmentRecordV2,
        EvalRightsRecord, EvaluationDomain, FrozenJudgmentPool,
        JudgmentManifest, JudgmentTrack,
        MovementInstanceUnit, RelevanceLabel, VerifiedSourceOccurrenceBinding,
        verify_judgment_authorities, verify_movement_annotation_manifest,
    )
    from vip_fvs.eval_metrics import (
        MetricAuthorityBinding, QueryMetricInput, RankPrefixSupport, RetrievalExecutionStatus,
    )
    from vip_fvs.eval_partitions import (
        AssetRole, NearDuplicatePolicy, PartitionInventory, SupplementalLineageRecord,
        build_eval_partitions, derive_primary_metric_universe, verify_partition_manifest,
    )

    candidate_manifest = verified_candidate_annotation.manifest
    candidate_unit = candidate_manifest.movement_units[0]
    domain = candidate_manifest.coordinate_domain
    timebase = candidate_unit.timebase
    query_authority = CoordinateOriginAuthority(
        "metric-query-source", "0" * 64, "metric-query-revision", "metric-query-occurrence",
        0, timebase, domain, "metric-query-origin", "pre-route-metric-query-authority",
    )
    query_unit = MovementInstanceUnit(
        query_authority.source_id, query_authority.source_sha256,
        query_authority.source_revision_id, query_authority.occurrence_id,
        query_authority.selected_stream_index, timebase, 0, 30, domain,
        candidate_manifest.annotation_manifest_version, digest_json({"query": "frozen"}),
        query_authority.coordinate_origin, "vip.eval.movement_instance.v2",
        query_authority.commitment,
    )
    query_binding = VerifiedSourceOccurrenceBinding(
        query_authority.source_id, query_authority.source_sha256,
        query_authority.source_revision_id, query_authority.occurrence_id,
        query_authority.coordinate_origin, query_authority.commitment,
        query_authority.selected_stream_index, timebase,
    )
    annotation_manifest = replace(
        candidate_manifest,
        movement_units=(*candidate_manifest.movement_units, query_unit),
        source_bindings=(*candidate_manifest.source_bindings, query_binding),
        origin_authorities=(*candidate_manifest.origin_authorities, query_authority),
    )
    verified_annotation = verify_movement_annotation_manifest(
        annotation_manifest, expected_manifest_digest=annotation_manifest.manifest_digest,
    )

    candidate_asset = "asset-candidate"
    query_asset = "asset-query"
    units_by_asset = ((candidate_asset, candidate_unit), (query_asset, query_unit))
    assets = tuple(EvalAssetRecord(
        asset_id, unit.source_id, unit.source_revision_id, unit.occurrence_id,
        f"event-{asset_id}", f"session-{asset_id}", f"performer-{asset_id}",
        f"group-{asset_id}", None, None, unit.source_sha256,
    ) for asset_id, unit in units_by_asset)
    rights = tuple(EvalRightsRecord(
        asset_id, True, True, False, False, True, "synthetic-grant", True, True,
        "synthetic-retention",
    ) for asset_id, _ in units_by_asset)
    supplemental = tuple(SupplementalLineageRecord(asset_id, unit.source_sha256, True, True)
        for asset_id, unit in units_by_asset)
    partition = build_eval_partitions(PartitionInventory(
        assets, rights,
        {candidate_asset: AssetRole.GALLERY, query_asset: AssetRole.QUERY},
        supplemental, NearDuplicatePolicy("phash", "v1", 64, 4, "synthetic-v1"),
    ))
    verified_partition = verify_partition_manifest(
        partition, expected_input_commitment=partition.input_commitment,
        expected_manifest_digest=partition.manifest_digest,
    )
    universe = derive_primary_metric_universe(verified_partition, verified_annotation)
    gallery = universe.gallery_movement_instance_ids
    pool = FrozenJudgmentPool(
        "route-eval", JudgmentTrack.TRACK_E_EXPLORATORY, query_asset,
        annotation_manifest.annotation_manifest_version, digest_json(list(gallery)), gallery,
        "all-single-candidate-synthetic-gallery",
    )
    judgment_manifest_id = "route-eval-query-judgments"
    judgment = EvalJudgmentRecordV2(
        query_asset, candidate_unit.movement_instance_id, JudgmentTrack.TRACK_E_EXPLORATORY,
        RelevanceLabel.STRICT, annotation_manifest.annotation_manifest_version,
        "synthetic-independent-route-fixture-judgment", judgment_manifest_id,
        EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    judgment_manifest = JudgmentManifest(
        "route-eval", JudgmentTrack.TRACK_E_EXPLORATORY,
        annotation_manifest.annotation_manifest_version, judgment_manifest_id,
        (query_asset,), (judgment,), pool.commitment,
    )
    verified_judgment = verify_judgment_authorities(
        (judgment,), judgment_manifest, pool,
        expected_manifest_commitment=judgment_manifest.commitment,
        expected_pool_commitment=pool.commitment,
    )
    assert verified_judgment is not None
    authority_binding = MetricAuthorityBinding(
        verified_partition, partition.input_commitment, partition.manifest_digest,
        verified_annotation, annotation_manifest.manifest_digest, universe,
        (verified_judgment,), ((judgment_manifest.commitment, pool.commitment),),
    )
    eligible_universe_digest = digest_json({"route-eval": list(gallery)})
    metric_input = QueryMetricInput(
        evaluation_case_id="route-eval-query-case", query_id=query_asset,
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        annotation_version=annotation_manifest.annotation_manifest_version,
        judgment_manifest_id=judgment_manifest_id,
        gallery_universe=frozenset(gallery), frozen_judgment_pool=frozenset(gallery),
        judgments=(judgment,), submitted_ranking=(),
        execution_status=RetrievalExecutionStatus.SUCCESS,
        declared_ranking_depth=10, policy=_policy(), schema_version="vip.eval.metric_input.v3",
        rank_prefix_support=RankPrefixSupport(0, 0, eligible_universe_digest),
        eligible_universe_digest=eligible_universe_digest, arm_identity=arm,
        evaluation_id="route-eval", partition_manifest_id=partition.manifest_digest,
        expected_partition_commitment=partition.manifest_digest,
        verified_partition_commitment=partition.manifest_digest,
        annotation_identity_schema=annotation_manifest.schema_version,
        expected_annotation_commitment=annotation_manifest.manifest_digest,
        verified_annotation_commitment=annotation_manifest.manifest_digest,
        query_population_commitment=digest_json([query_asset]),
        ordered_query_ids=(query_asset,), ordered_gallery_ids=gallery,
        ordered_pool_membership=gallery, judgment_manifest_schema=judgment_manifest.schema_version,
        judgment_content_commitment=judgment_manifest.commitment,
        component_leakage_assignment_commitment=digest_json({"component": "route-eval"}),
        authority_binding=authority_binding,
    )
    return verified_annotation, metric_input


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
    from tests.vip_fvs.unit.test_eval_metrics import _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution

    context = _serving_context(fx)
    route = build_search_by_image_tool(context)
    arm = ArmIdentity(
        "image-point", "IMAGE", "POINT", "route-v1", fx["spec"].generation_id,
        f"{fx['spec'].space_id}:{fx['scope'].runtime_identity}",
    )
    verified, metric_template = _p6_input_for_candidate_annotation(verified, arm=arm)
    authorities = verified.manifest.origin_authorities
    roots = tuple(item.commitment for item in authorities)
    record = compose_route_execution(
        route, route_arguments={"reference_id": "reference-image-1", "top_k": 3},
        query_metric_input=metric_template, arm_identity=arm, policy=_policy(),
        expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )

    assert record.error_code is None, record.candidates
    assert record.route_result["status"] == "OK"
    assert record.route_result["query_modality"] == "IMAGE_REFERENCE"
    assert [candidate.rank for candidate in record.candidates.candidates] == [1, 2, 3]
    assert [candidate.mapping_state.value for candidate in record.candidates.candidates] == ["MAPPED"] * 3
    assert {candidate.movement_instance_id for candidate in record.candidates.candidates} == {
        unit.movement_instance_id,
    }
    assert [candidate.identity.source_sample_pts for candidate in record.candidates.candidates] == [0, 30, 60]
    assert record.query_metric_input.schema_version == "vip.eval.metric_input.v3"
    assert record.metric_result is not None
    rejected = compose_route_execution(
        lambda: record.route_result, query_metric_input=metric_template,
        arm_identity=ArmIdentity("text-video", "TEXT", "VIDEO_WINDOW", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(), expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )
    assert rejected.error_code == "ROUTE_ARM_IDENTITY_MISMATCH"


def test_text_video_window_requires_coordinate_domain_from_matching_origin_authority() -> None:
    """A window without a domain may use only its uniquely bound V3 origin authority."""
    from fractions import Fraction

    from vip_fvs.eval_contracts import (
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        CoordinateOriginAuthority,
        MovementAnnotationManifest,
        MovementInstanceUnit,
        VerifiedSourceOccurrenceBinding,
        verify_movement_annotation_manifest,
    )
    from vip_fvs.eval_runner import compose_candidate_projection
    from vip_fvs.visual_rag_contracts import RationalTimebase

    timebase = RationalTimebase(1, 30)
    authority = CoordinateOriginAuthority(
        "source-1", "e" * 64, "11111111-1111-4111-8111-111111111111", "occurrence-1", 2, timebase,
        "SOURCE_PTS", "origin-1", "independent-origin-evidence-1",
    )
    unit = MovementInstanceUnit(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.selected_stream_index, timebase,
        30, 60, "SOURCE_PTS", "ann.source-pts.v1", "5" * 64,
        authority.coordinate_origin, "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.coordinate_origin, authority.commitment,
        authority.selected_stream_index, timebase,
    )
    manifest = MovementAnnotationManifest(
        "ann.source-pts.v1", "SOURCE_PTS", Fraction(1, 2), (unit,), (binding,),
        MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION, (authority,),
    )
    verified = verify_movement_annotation_manifest(
        manifest, expected_manifest_digest=manifest.manifest_digest,
    )
    identity = {
        "generation_id": "a" * 64, "revision_id": authority.source_revision_id,
        "video_space_id": "b" * 64, "profile_fingerprint": "c" * 64,
        "window_fingerprint": "d" * 64, "source_sha256": authority.source_sha256,
        "stream_index": authority.selected_stream_index, "start_pts": 30,
        "end_pts_exclusive": 60, "timebase_num": 1, "timebase_den": 30,
        "occurrence_bindings": ({
            "source_id": authority.source_id,
            "source_revision_id": authority.source_revision_id,
            "occurrence_id": authority.occurrence_id,
            "occurrence_identity_state": "VERIFIED",
        },),
    }

    projection = compose_candidate_projection(
        {"status": "OK", "operation": "query-video", "query": "turn",
         "representation_kind": "VIDEO_WINDOW", "hits": [
             {"rank": 1, "score": 0.9, "identity": identity},
         ]},
        query_modality="TEXT", target_representation="VIDEO_WINDOW",
        verified_manifest=verified, expected_manifest_commitment=verified.commitment,
        candidate_origin_authorities=(authority,),
        expected_candidate_origin_authority_commitments=(authority.commitment,),
    )

    assert projection.scoring_refused is False
    assert projection.candidates[0].mapping_state.value == "MAPPED"
    assert projection.candidates[0].identity.coordinate_domain == "SOURCE_PTS"

    refused = compose_candidate_projection(
        {"status": "OK", "hits": [{"rank": 1, "score": 0.9, "identity": identity}]},
        query_modality="TEXT", target_representation="VIDEO_WINDOW",
        verified_manifest=verified, expected_manifest_commitment=verified.commitment,
    )
    assert refused.scoring_refused is True
    assert refused.candidates[0].mapping_state.value == "INVALID_OR_INCOMPATIBLE"


def test_actual_route_result_cannot_be_scored_under_another_arm(tmp_path) -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution

    _, inputs = _authority_metric_inputs()
    result = {
        "status": "OK", "operation": "search-by-image",
        "query_modality": "IMAGE_REFERENCE", "target": {"representation": "POINT"},
        "reference": {"reference_id": "synthetic-ref", "media_sha256": "f" * 64},
        "hits": [],
    }
    record = compose_route_execution(
        lambda: result, query_metric_input=inputs[0],
        arm_identity=ArmIdentity("text-video", "TEXT", "VIDEO_WINDOW", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(), expected_eligible_universe_digest=inputs[0].eligible_universe_digest,
    )

    assert record.error_code == "ROUTE_ARM_IDENTITY_MISMATCH"
    assert record.metric_result is None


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
        lambda **_kwargs: {"status": "OK", "operation": "search-by-image",
                 "query_modality": "IMAGE_REFERENCE", "target": {"representation": "POINT"},
                 "reference": {"reference_id": "synthetic-ref"},
                 "hits": [_Hit(1, 0.9, {"candidate_ref": "opaque-ref"})]},
        query_metric_input=inputs[0],
        arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(),
        expected_eligible_universe_digest=inputs[0].eligible_universe_digest,
        route_arguments={"reference_id": "synthetic-ref"},
    )

    assert record.metric_result is None
    assert record.error_code == "ROUTE_EXECUTION_IDENTITY_MISMATCH"


def test_unbound_route_callable_cannot_be_scored_as_evidence_qualified() -> None:
    from tests.vip_fvs.unit.test_eval_metrics import _authority_metric_inputs, _policy
    from vip_fvs.eval_metrics import ArmIdentity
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

    def image_route(**_kwargs):
        route_calls.append("search_by_image")
        return {
            "status": "OK",
            "operation": "search-by-image",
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
        route_arguments={"reference_id": "synthetic-ref"},
    )

    assert route_calls == ["search_by_image"]
    assert record.error_code == "ROUTE_EXECUTION_IDENTITY_MISMATCH"
    assert record.query_metric_input is None
    assert record.metric_result is None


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
    from tests.vip_fvs.unit.test_eval_metrics import _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution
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
    route = build_video_search_tool(
        index_root=index_root,
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        admission_receipt_sha256=trust.admission_receipt_sha256,
        runtime=runtime,
    )
    arm = ArmIdentity(
        "text-video-window", "TEXT", "VIDEO_WINDOW", "route-v1",
        identity.video_generation_id, f"{identity.video_space_id}:{profile.profile_fingerprint}",
    )
    verified, metric_template = _p6_input_for_candidate_annotation(verified, arm=arm)
    authorities = verified.manifest.origin_authorities
    roots = tuple(item.commitment for item in authorities)
    record = compose_route_execution(
        route, route_arguments={"query": "a dancer turns", "top_k": 5},
        query_metric_input=metric_template, arm_identity=arm, policy=_policy(),
        expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )

    assert record.error_code is None, record.candidates
    assert record.route_result["status"] == "OK"
    assert record.route_result["representation_kind"] == "VIDEO_WINDOW"
    assert len(record.candidates.candidates) == 1
    candidate = record.candidates.candidates[0]
    assert candidate.mapping_state.value == "MAPPED"
    assert candidate.movement_instance_id == unit.movement_instance_id
    assert candidate.identity.source_sha256 == authority.source_sha256
    assert candidate.identity.occurrence_id == authority.occurrence_id
    assert candidate.identity.selected_stream_index == authority.selected_stream_index
    assert candidate.identity.timebase == timebase
    assert (candidate.identity.start_pts, candidate.identity.end_pts_exclusive) == (
        expected_window["start_pts"], expected_window["end_pts_exclusive"],
    )
    assert record.query_metric_input.schema_version == "vip.eval.metric_input.v3"
    assert record.metric_result is not None
    rejected = compose_route_execution(
        lambda: record.route_result, query_metric_input=metric_template,
        arm_identity=ArmIdentity("video-window", "VIDEO", "VIDEO_WINDOW", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(), expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )
    assert rejected.error_code == "ROUTE_ARM_IDENTITY_MISMATCH"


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
    from tests.vip_fvs.unit.test_eval_metrics import _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution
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
    history = VideoReferenceSessionHistory()
    resolver_history = {}
    context = _make_service_context(fixture)
    route = build_search_by_video_reference_tool(
        context, session_history=history,
        session_key=history.session_key, resolver_history=resolver_history,
    )
    startup = context.startup_context
    arm = ArmIdentity(
        "video-reference-window", "VIDEO", "VIDEO_WINDOW", "route-v1",
        startup.expected_generation_id,
        f"{startup.expected_space_id}:{startup.expected_profile_fingerprint}",
    )
    verified, metric_template = _p6_input_for_candidate_annotation(verified, arm=arm)
    authorities = verified.manifest.origin_authorities
    roots = tuple(item.commitment for item in authorities)
    record = compose_route_execution(
        route, route_arguments={"reference_id": "p3-video-reference-9", "top_k": 1},
        query_metric_input=metric_template, arm_identity=arm, policy=_policy(),
        expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )
    route.commit_session_history()
    assert record.error_code is None, record.candidates
    assert record.route_result["status"] == "OK"
    assert record.route_result["query_modality"] == "VIDEO_REFERENCE"

    candidate = record.candidates.candidates[0]
    assert candidate.mapping_state.value == "MAPPED"
    assert candidate.identity.source_sha256 == authority.source_sha256
    query_digest = fixture["registry"].entries["p3-video-reference-9"].expected_sha256
    assert record.route_result["query_provenance"]["query_media_sha256"] == query_digest
    assert query_digest != candidate.identity.source_sha256
    assert candidate.identity.timebase == timebase
    assert record.query_metric_input.schema_version == "vip.eval.metric_input.v3"
    assert record.metric_result is not None
    rejected = compose_route_execution(
        lambda: record.route_result, query_metric_input=metric_template,
        arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(), expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
    )
    assert rejected.error_code == "ROUTE_ARM_IDENTITY_MISMATCH"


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
    from tests.vip_fvs.unit.test_eval_metrics import _policy
    from vip_fvs.eval_metrics import ArmIdentity
    from vip_fvs.eval_runner import compose_route_execution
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
        entry.selected_stream_index, timebase, "SOURCE_PTS", origin,
        "fixture-authority-text-point-1",
    )
    unit = MovementInstanceUnit(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, authority.selected_stream_index, timebase,
        0, 3000, "SOURCE_PTS", "ann.text-point.synthetic.v1", "4" * 64,
        origin, "vip.eval.movement_instance.v2", authority.commitment,
    )
    binding = VerifiedSourceOccurrenceBinding(
        authority.source_id, authority.source_sha256, authority.source_revision_id,
        authority.occurrence_id, origin, authority.commitment,
        authority.selected_stream_index, timebase,
    )
    annotation = MovementAnnotationManifest(
        "ann.text-point.synthetic.v1", "SOURCE_PTS", Fraction(1, 2),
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
    assert route.__module__ == "vip_fvs.mcp_tools"
    assert route.__qualname__ == "build_search_tool.<locals>.search"
    spec = context.active_generation_spec or context.engine.build_generation_spec(context.semantic_space)
    from vip_fvs.point_metadata_snapshot import _runtime_identity
    arm = ArmIdentity(
        "text-point", "TEXT", "POINT", "route-v1", spec.generation_id,
        f"{spec.space_id}:{_runtime_identity(context.runtime)}",
    )
    verified, metric_template = _p6_input_for_candidate_annotation(verified, arm=arm)
    authorities = verified.manifest.origin_authorities
    roots = tuple(item.commitment for item in authorities)
    record = compose_route_execution(
        route, route_arguments={"query": "arabesque", "top_k": 5, "metadata_filter": None},
        query_metric_input=metric_template, arm_identity=arm, policy=_policy(),
        expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
        candidate_reference_context=context,
    )
    assert record.error_code is None, record.candidates
    route_result = record.route_result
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

    assert [candidate.rank for candidate in record.candidates.candidates] == [
        candidate["rank"] for candidate in route_result["candidates"]
    ]
    assert all(candidate.mapping_state.value == "MAPPED" for candidate in record.candidates.candidates), record.candidates
    assert {candidate.movement_instance_id for candidate in record.candidates.candidates} == {
        unit.movement_instance_id,
    }
    assert all(candidate.identity.source_sha256 == entry.source_sha256
               for candidate in record.candidates.candidates)
    assert all(candidate.identity.occurrence_id == occurrence_id
               for candidate in record.candidates.candidates)
    assert all(candidate.identity.coordinate_domain == "SOURCE_PTS"
               for candidate in record.candidates.candidates)
    assert record.query_metric_input.schema_version == "vip.eval.metric_input.v3"
    assert record.metric_result is not None
    from dataclasses import replace
    spoofed_arm = ArmIdentity("text-point", "TEXT", "POINT", "route-v1", "caller-generation", "caller-profile")
    spoofed_template = replace(metric_template, arm_identity=spoofed_arm)
    spoofed = compose_route_execution(
        route, route_arguments={"query": "arabesque", "top_k": 5, "metadata_filter": None},
        query_metric_input=spoofed_template, arm_identity=spoofed_arm, policy=_policy(),
        expected_eligible_universe_digest=spoofed_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
        candidate_reference_context=context,
    )
    assert spoofed.error_code == "ROUTE_EXECUTION_IDENTITY_MISMATCH"
    assert spoofed.metric_result is None
    assert record.query_provenance == {
        "evaluation_case_id": metric_template.evaluation_case_id,
        "query_id": metric_template.query_id,
        "query_modality": "TEXT",
        "query": "arabesque",
    }
    from vip_fvs.eval_runner import _route_query_provenance
    mismatched_result = dict(route_result)
    mismatched_result["candidates"] = [
        {**route_result["candidates"][0], "query": "different query"},
        *route_result["candidates"][1:],
    ]
    assert _route_query_provenance(
        mismatched_result, "TEXT", {"query": "arabesque"}, metric_template,
    ) is None

    rejected = compose_route_execution(
        lambda: route_result, query_metric_input=metric_template,
        arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route-v1", "gen-v1", "space-v1"),
        policy=_policy(), expected_eligible_universe_digest=metric_template.eligible_universe_digest,
        verified_manifest=verified, candidate_origin_authorities=authorities,
        expected_candidate_origin_authority_commitments=roots,
        candidate_reference_context=context,
    )
    assert rejected.error_code == "ROUTE_ARM_IDENTITY_MISMATCH"
