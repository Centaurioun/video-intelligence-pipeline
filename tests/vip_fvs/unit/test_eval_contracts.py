"""Unit tests for NT5-P6-T1 canonical evaluation contracts (Ruling 074)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from fractions import Fraction
import uuid

import pytest

from vip_fvs.eval_contracts import (
    EvaluationDomain,
    EvalAssetRecord,
    EvalJudgmentRecord,
    EvalRightsRecord,
    JudgmentTrack,
    MappingOutcome,
    MetricValue,
    MovementInstanceUnit,
    ObservationStatus,
    RelevanceLabel,
    VerifiedSourceOccurrenceBinding,
    map_candidate_to_movement_instances,
)
from vip_fvs.visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)

_SHA_A = "a" * 64
_SHA_B = "b" * 64
_SHA_C = "c" * 64
_SHA_D = "d" * 64
_UUID_1 = str(uuid.UUID("11111111-1111-4111-8111-111111111111"))


def _make_unit(
    *,
    source_id: str = "src-001",
    source_sha256: str = _SHA_A,
    source_revision_id: str = "rev-001",
    occurrence_id: str = "occ-001",
    stream_index: int = 0,
    timebase: RationalTimebase = RationalTimebase(1, 30),
    start_pts: int = 100,
    end_pts_exclusive: int = 200,
    coordinate_domain: str = "SYNTHETIC_PTS",
    annotation_manifest_version: str = "ann.v1",
    annotation_manifest_digest: str = _SHA_B,
) -> MovementInstanceUnit:
    return MovementInstanceUnit(
        source_id=source_id,
        source_sha256=source_sha256,
        source_revision_id=source_revision_id,
        occurrence_id=occurrence_id,
        stream_index=stream_index,
        timebase=timebase,
        start_pts=start_pts,
        end_pts_exclusive=end_pts_exclusive,
        coordinate_domain=coordinate_domain,
        annotation_manifest_version=annotation_manifest_version,
        annotation_manifest_digest=annotation_manifest_digest,
    )


def _make_point(
    *,
    source_revision_id: str = "rev-001",
    source_sha256: str = _SHA_A,
    occurrence_id: str = "occ-001",
    stream_index: int = 0,
    source_sample_pts: int = 150,
    timebase: RationalTimebase = RationalTimebase(1, 30),
    coordinate_domain: str = "SYNTHETIC_PTS",
) -> PointCandidateIdentity:
    return PointCandidateIdentity(
        generation_id=_SHA_C,
        semantic_space_id=_SHA_D,
        point_key="pt-001",
        source_revision_id=source_revision_id,
        source_sha256=source_sha256,
        occurrence_id=occurrence_id,
        selected_stream_index=stream_index,
        source_sample_pts=source_sample_pts,
        timebase=timebase,
        coordinate_domain=coordinate_domain,
    )


def _make_video(
    *,
    revision_id: str = _UUID_1,
    source_sha256: str = _SHA_A,
    occurrence_id: str = "occ-001",
    stream_index: int = 0,
    start_pts: int = 120,
    end_pts_exclusive: int = 220,
    timebase: RationalTimebase = RationalTimebase(1, 30),
    coordinate_domain: str = "SYNTHETIC_PTS",
) -> VideoWindowCandidateIdentity:
    return VideoWindowCandidateIdentity(
        generation_id=_SHA_C,
        revision_id=revision_id,
        video_space_id=_SHA_D,
        profile_fingerprint=_SHA_B,
        window_fingerprint=_SHA_C,
        source_sha256=source_sha256,
        selected_stream_index=stream_index,
        start_pts=start_pts,
        end_pts_exclusive=end_pts_exclusive,
        timebase=timebase,
        occurrence_id=occurrence_id,
        coordinate_domain=coordinate_domain,
    )


def _make_binding(
    *,
    source_id: str = "src-001",
    source_sha256: str = _SHA_A,
    source_revision_id: str = "rev-001",
    occurrence_id: str = "occ-001",
) -> VerifiedSourceOccurrenceBinding:
    return VerifiedSourceOccurrenceBinding(
        source_id=source_id,
        source_sha256=source_sha256,
        source_revision_id=source_revision_id,
        occurrence_id=occurrence_id,
    )


def test_movement_instance_identity_is_representation_independent() -> None:
    u1 = _make_unit(annotation_manifest_version="ann.v1", annotation_manifest_digest=_SHA_B)
    u2 = _make_unit(annotation_manifest_version="ann.v2", annotation_manifest_digest=_SHA_C)
    assert u1.movement_instance_id == u2.movement_instance_id
    assert u1.movement_instance_id.startswith("mov_")


def test_movement_instance_identity_is_deterministic_and_versioned() -> None:
    u1 = _make_unit()
    u2 = _make_unit()
    assert u1.movement_instance_id == u2.movement_instance_id
    assert u1.identity_schema_version == "vip.eval.movement_instance.v1"


def test_movement_instance_rejects_invalid_native_pts() -> None:
    with pytest.raises(ValueError):
        _make_unit(start_pts=-1, end_pts_exclusive=10)
    with pytest.raises(ValueError):
        _make_unit(start_pts=100, end_pts_exclusive=100)
    with pytest.raises(ValueError):
        _make_unit(start_pts=True, end_pts_exclusive=10)  # type: ignore[arg-type]


def test_point_mapping_uses_native_pts_without_fabricated_duration() -> None:
    unit = _make_unit(start_pts=100, end_pts_exclusive=200)
    pt = _make_point(source_sample_pts=150)
    res = map_candidate_to_movement_instances(
        pt,
        (unit,),
        binding=_make_binding(),
        frozen_iou_threshold=Fraction(1, 2),
    )
    assert res.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res.matched_instance_ids == (unit.movement_instance_id,)


def test_point_mapping_respects_half_open_boundaries() -> None:
    unit = _make_unit(start_pts=100, end_pts_exclusive=200)
    pt_start = _make_point(source_sample_pts=100)
    pt_end = _make_point(source_sample_pts=200)
    res_start = map_candidate_to_movement_instances(
        pt_start, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
    )
    res_end = map_candidate_to_movement_instances(
        pt_end, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
    )
    assert res_start.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_end.outcome == MappingOutcome.UNMAPPED


def test_video_mapping_uses_exact_rational_overlap() -> None:
    # Unit: [3, 6) seconds in 1/30 -> [90, 180)
    unit = _make_unit(start_pts=90, end_pts_exclusive=180, timebase=RationalTimebase(1, 30))
    # Video: [4, 7) seconds in 1/60 -> [240, 420); intersection [4,6)=2s, union [3,7)=4s -> IoU = 1/2
    vid = _make_video(start_pts=240, end_pts_exclusive=420, timebase=RationalTimebase(1, 60))
    res_pass = map_candidate_to_movement_instances(
        vid, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
    )
    res_fail = map_candidate_to_movement_instances(
        vid, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(51, 100)
    )
    assert res_pass.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_fail.outcome == MappingOutcome.UNMAPPED


def test_candidate_mapping_rejects_source_revision_mismatch() -> None:
    unit = _make_unit(source_revision_id="rev-001")
    pt = _make_point(source_revision_id="rev-002")
    res = map_candidate_to_movement_instances(
        pt, (unit,), binding=_make_binding(source_revision_id="rev-002"), frozen_iou_threshold=Fraction(1, 2)
    )
    assert res.outcome == MappingOutcome.UNMAPPED


def test_candidate_mapping_rejects_occurrence_stream_or_domain_mismatch() -> None:
    unit = _make_unit(occurrence_id="occ-001", stream_index=0, coordinate_domain="SYNTHETIC_PTS")
    pt_occ = _make_point(occurrence_id="occ-002")
    pt_stream = _make_point(stream_index=1)
    pt_dom = _make_point(coordinate_domain="SOURCE_PTS")
    assert (
        map_candidate_to_movement_instances(
            pt_occ, (unit,), binding=_make_binding(occurrence_id="occ-002"), frozen_iou_threshold=Fraction(1, 2)
        ).outcome
        == MappingOutcome.UNMAPPED
    )
    assert (
        map_candidate_to_movement_instances(
            pt_stream, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
        ).outcome
        == MappingOutcome.UNMAPPED
    )
    assert (
        map_candidate_to_movement_instances(
            pt_dom, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
        ).outcome
        == MappingOutcome.UNMAPPED
    )


def test_video_index_revision_is_not_source_revision_identity() -> None:
    unit = _make_unit(source_revision_id="rev-001")
    vid = _make_video(revision_id=_UUID_1)
    # Binding carries different source_revision_id than unit -> must not match even if UUID matches nothing
    res = map_candidate_to_movement_instances(
        vid,
        (unit,),
        binding=_make_binding(source_revision_id="rev-other"),
        frozen_iou_threshold=Fraction(1, 2),
    )
    assert res.outcome == MappingOutcome.UNMAPPED


def test_candidate_mapping_preserves_ambiguity() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200)
    u2 = _make_unit(start_pts=120, end_pts_exclusive=220)
    pt = _make_point(source_sample_pts=150)
    res = map_candidate_to_movement_instances(
        pt, (u1, u2), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
    )
    assert res.outcome == MappingOutcome.AMBIGUOUS
    assert set(res.matched_instance_ids) == {u1.movement_instance_id, u2.movement_instance_id}


def test_candidate_mapping_preserves_unmapped_state() -> None:
    unit = _make_unit(start_pts=100, end_pts_exclusive=200)
    pt = _make_point(source_sample_pts=50)
    res = map_candidate_to_movement_instances(
        pt, (unit,), binding=_make_binding(), frozen_iou_threshold=Fraction(1, 2)
    )
    assert res.outcome == MappingOutcome.UNMAPPED
    assert res.matched_instance_ids == ()


def test_eval_asset_identity_is_immutable() -> None:
    asset = EvalAssetRecord(
        asset_id="asset-1",
        source_id="src-1",
        source_revision_id="rev-1",
        occurrence_id="occ-1",
        event_id="evt-1",
        session_id="sess-1",
        performer_group_id="perf-1",
        group_id="grp-1",
        derived_from_asset_id=None,
        dup_cluster_id=None,
        exact_dup_sha256=_SHA_A,
    )
    with pytest.raises(FrozenInstanceError):
        asset.group_id = "grp-2"  # type: ignore[misc]


def test_eval_rights_rejects_non_boolean_authorization_flags() -> None:
    with pytest.raises(TypeError):
        EvalRightsRecord(
            asset_id="asset-1",
            eval_eligible="true",  # type: ignore[arg-type]
            catalogue_eligible=True,
            training_eligible=False,
            third_party_processing_eligible=False,
            minors_excluded=True,
            license_or_grant_ref="grant-1",
            derived_artifact_cleared=True,
            pii_redacted=True,
            retention_policy_ref="ret-1",
        )


def test_training_eligibility_does_not_imply_eval_eligibility() -> None:
    rights = EvalRightsRecord(
        asset_id="asset-1",
        eval_eligible=False,
        catalogue_eligible=True,
        training_eligible=True,
        third_party_processing_eligible=False,
        minors_excluded=True,
        license_or_grant_ref="grant-1",
        derived_artifact_cleared=True,
        pii_redacted=True,
        retention_policy_ref="ret-1",
    )
    assert rights.is_eval_admissible() is False


def test_unknown_lineage_identity_is_not_fabricated() -> None:
    asset = EvalAssetRecord(
        asset_id="asset-1",
        source_id="src-1",
        source_revision_id="rev-1",
        occurrence_id=None,
        event_id=None,
        session_id=None,
        performer_group_id=None,
        group_id=None,
        derived_from_asset_id=None,
        dup_cluster_id=None,
        exact_dup_sha256=_SHA_A,
    )
    assert asset.group_id is None
    assert asset.performer_group_id is None
    assert asset.session_id is None


def test_unknown_relevance_is_not_irrelevant() -> None:
    assert RelevanceLabel.UNKNOWN != RelevanceLabel.IRRELEVANT
    assert RelevanceLabel.UNKNOWN.value != RelevanceLabel.IRRELEVANT.value


def test_not_observed_is_not_a_relevance_label() -> None:
    assert ObservationStatus.NOT_OBSERVED not in tuple(RelevanceLabel)
    mv = MetricValue(status=ObservationStatus.NOT_OBSERVED, value=None)
    assert mv.status == ObservationStatus.NOT_OBSERVED
    assert mv.value is None


def test_track_e_and_track_c_judgments_remain_separate() -> None:
    assert JudgmentTrack.TRACK_E_EXPLORATORY != JudgmentTrack.TRACK_C_HUMAN_GOLD


def test_synthetic_track_c_does_not_establish_real_human_gold() -> None:
    rec = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_C_HUMAN_GOLD,
        relevance=RelevanceLabel.STRICT,
        annotation_version="ann.v1",
        provenance_ref="synth-fixture",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert rec.establishes_real_human_gold() is False


def test_judgment_manifest_identity_binds_query_instance_and_track() -> None:
    rec = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.BROAD_ONLY,
        annotation_version="ann.v1",
        provenance_ref="panel-consensus",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert rec.query_id == "q-1"
    assert rec.movement_instance_id == "mov_1234"
    assert rec.track == JudgmentTrack.TRACK_E_EXPLORATORY
    assert rec.manifest_id == "manifest-1"
