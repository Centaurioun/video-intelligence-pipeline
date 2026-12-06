"""Unit tests for NT5-P6-T1 canonical evaluation contracts (Ruling 074 + Ruling 075)."""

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
    MovementAnnotationManifest,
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


def _make_manifest(
    units: tuple[MovementInstanceUnit, ...],
    *,
    bindings: tuple[VerifiedSourceOccurrenceBinding, ...] | None = None,
    iou: Fraction = Fraction(1, 2),
    coordinate_domain: str = "SYNTHETIC_PTS",
    version: str = "ann.v1",
) -> MovementAnnotationManifest:
    return MovementAnnotationManifest(
        annotation_manifest_version=version,
        coordinate_domain=coordinate_domain,
        frozen_iou_threshold=iou,
        movement_units=units,
        source_bindings=bindings if bindings is not None else (_make_binding(),),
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
    m = _make_manifest((unit,))
    pt = _make_point(source_sample_pts=150)
    res = map_candidate_to_movement_instances(pt, m, expected_manifest_digest=m.manifest_digest)
    assert res.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res.matched_instance_ids == (unit.movement_instance_id,)


def test_point_mapping_respects_half_open_boundaries() -> None:
    unit = _make_unit(start_pts=100, end_pts_exclusive=200)
    m = _make_manifest((unit,))
    res_start = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=100), m, expected_manifest_digest=m.manifest_digest
    )
    res_end = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=200), m, expected_manifest_digest=m.manifest_digest
    )
    assert res_start.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_end.outcome == MappingOutcome.UNMAPPED


def test_video_mapping_uses_exact_rational_overlap() -> None:
    unit = _make_unit(start_pts=90, end_pts_exclusive=180, timebase=RationalTimebase(1, 30))
    m_pass = _make_manifest((unit,), iou=Fraction(1, 2))
    m_fail = _make_manifest((unit,), iou=Fraction(51, 100))
    vid = _make_video(start_pts=240, end_pts_exclusive=420, timebase=RationalTimebase(1, 60))
    assert (
        map_candidate_to_movement_instances(
            vid, m_pass, expected_manifest_digest=m_pass.manifest_digest
        ).outcome
        == MappingOutcome.UNIQUE_MAPPED
    )
    assert (
        map_candidate_to_movement_instances(
            vid, m_fail, expected_manifest_digest=m_fail.manifest_digest
        ).outcome
        == MappingOutcome.UNMAPPED
    )


def test_candidate_mapping_rejects_source_revision_mismatch() -> None:
    unit = _make_unit(source_revision_id="rev-001")
    m = _make_manifest((unit,))
    pt = _make_point(source_revision_id="rev-002")
    res = map_candidate_to_movement_instances(pt, m, expected_manifest_digest=m.manifest_digest)
    assert res.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_candidate_mapping_rejects_occurrence_stream_or_domain_mismatch() -> None:
    unit = _make_unit(occurrence_id="occ-001", stream_index=0, coordinate_domain="SYNTHETIC_PTS")
    m = _make_manifest((unit,))
    assert (
        map_candidate_to_movement_instances(
            _make_point(occurrence_id="occ-002"), m, expected_manifest_digest=m.manifest_digest
        ).outcome
        == MappingOutcome.INVALID_OR_INCOMPATIBLE
    )
    assert (
        map_candidate_to_movement_instances(
            _make_point(stream_index=1), m, expected_manifest_digest=m.manifest_digest
        ).outcome
        == MappingOutcome.UNMAPPED
    )
    assert (
        map_candidate_to_movement_instances(
            _make_point(coordinate_domain="SOURCE_PTS"), m, expected_manifest_digest=m.manifest_digest
        ).outcome
        == MappingOutcome.INVALID_OR_INCOMPATIBLE
    )


def test_video_index_revision_is_not_source_revision_identity() -> None:
    unit = _make_unit(source_revision_id="rev-001")
    m = _make_manifest((unit,), bindings=(_make_binding(source_revision_id="rev-other"),))
    vid = _make_video(revision_id=_UUID_1)
    res = map_candidate_to_movement_instances(vid, m, expected_manifest_digest=m.manifest_digest)
    assert res.outcome == MappingOutcome.UNMAPPED


def test_candidate_mapping_preserves_ambiguity() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200)
    u2 = _make_unit(start_pts=120, end_pts_exclusive=220)
    m = _make_manifest((u1, u2))
    res = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=150), m, expected_manifest_digest=m.manifest_digest
    )
    assert res.outcome == MappingOutcome.AMBIGUOUS
    assert set(res.matched_instance_ids) == {u1.movement_instance_id, u2.movement_instance_id}


def test_candidate_mapping_preserves_unmapped_state() -> None:
    unit = _make_unit(start_pts=100, end_pts_exclusive=200)
    m = _make_manifest((unit,))
    res = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=50), m, expected_manifest_digest=m.manifest_digest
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


# --- Ruling 075 Acceptance Tests (F75-01, F75-02, F75-03) ---


def test_declared_real_track_c_does_not_establish_human_gold() -> None:
    rec = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_C_HUMAN_GOLD,
        relevance=RelevanceLabel.STRICT,
        annotation_version="ann.v1",
        provenance_ref="caller-declared",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.REAL_EVALUATION_AUTHORIZED,
    )
    assert rec.establishes_real_human_gold() is False


def test_synthetic_track_c_remains_unqualified() -> None:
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


def test_track_e_cannot_establish_human_gold() -> None:
    rec = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT,
        annotation_version="ann.v1",
        provenance_ref="panel",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.REAL_EVALUATION_AUTHORIZED,
    )
    assert rec.establishes_real_human_gold() is False


def test_judgment_track_and_domain_require_valid_enum_types() -> None:
    with pytest.raises(TypeError):
        EvalJudgmentRecord(
            query_id="q-1",
            movement_instance_id="mov_1234",
            track="TRACK_C_HUMAN_GOLD",  # type: ignore[arg-type]
            relevance=RelevanceLabel.STRICT,
            annotation_version="ann.v1",
            provenance_ref="panel",
            manifest_id="manifest-1",
            evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        )
    with pytest.raises(TypeError):
        EvalJudgmentRecord(
            query_id="q-1",
            movement_instance_id="mov_1234",
            track=JudgmentTrack.TRACK_E_EXPLORATORY,
            relevance=RelevanceLabel.STRICT,
            annotation_version="ann.v1",
            provenance_ref="panel",
            manifest_id="manifest-1",
            evaluation_domain="SYNTHETIC_CONTRACT_VERIFICATION",  # type: ignore[arg-type]
        )


def test_mapping_requires_verified_manifest_commitment() -> None:
    unit = _make_unit()
    m = _make_manifest((unit,))
    res = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=150), m, expected_manifest_digest=_SHA_D
    )
    assert res.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_mapping_rejects_changed_manifest_with_stale_commitment() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200)
    u2 = _make_unit(start_pts=100, end_pts_exclusive=210)
    m1 = _make_manifest((u1,))
    m2 = _make_manifest((u2,))
    res = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=150), m2, expected_manifest_digest=m1.manifest_digest
    )
    assert res.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_mapping_rejects_mixed_annotation_manifest_versions() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200, annotation_manifest_version="ann.v1")
    u2 = _make_unit(start_pts=200, end_pts_exclusive=300, annotation_manifest_version="ann.v2")
    with pytest.raises(ValueError):
        _make_manifest((u1, u2), version="ann.v1")


def test_mapping_rejects_duplicate_movement_instance_ids() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200)
    u2 = _make_unit(start_pts=100, end_pts_exclusive=200)
    with pytest.raises(ValueError):
        _make_manifest((u1, u2))


def test_mapping_rejects_unbound_source_occurrence_identity() -> None:
    unit = _make_unit()
    m = _make_manifest((unit,), bindings=(_make_binding(occurrence_id="occ-other"),))
    res = map_candidate_to_movement_instances(
        _make_point(occurrence_id="occ-001"), m, expected_manifest_digest=m.manifest_digest
    )
    assert res.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_mapping_rejects_unestablished_coordinate_origin() -> None:
    unit = _make_unit(coordinate_domain="SYNTHETIC_PTS")
    m = _make_manifest((unit,), coordinate_domain="SYNTHETIC_PTS")
    res = map_candidate_to_movement_instances(
        _make_point(coordinate_domain="SOURCE_PTS"), m, expected_manifest_digest=m.manifest_digest
    )
    assert res.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_ambiguous_mapping_order_is_deterministic() -> None:
    u1 = _make_unit(start_pts=100, end_pts_exclusive=200)
    u2 = _make_unit(start_pts=120, end_pts_exclusive=220)
    m_a = _make_manifest((u1, u2))
    m_b = _make_manifest((u2, u1))
    res_a = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=150), m_a, expected_manifest_digest=m_a.manifest_digest
    )
    res_b = map_candidate_to_movement_instances(
        _make_point(source_sample_pts=150), m_b, expected_manifest_digest=m_b.manifest_digest
    )
    assert res_a.outcome == MappingOutcome.AMBIGUOUS
    assert res_a.matched_instance_ids == res_b.matched_instance_ids
    assert res_a.matched_instance_ids == tuple(sorted(res_a.matched_instance_ids))


def test_verified_point_and_video_map_to_same_movement_instance() -> None:
    unit = _make_unit(start_pts=90, end_pts_exclusive=180, timebase=RationalTimebase(1, 30))
    m = _make_manifest((unit,), iou=Fraction(1, 2))
    pt = _make_point(source_sample_pts=120, timebase=RationalTimebase(1, 30))
    vid = _make_video(start_pts=180, end_pts_exclusive=360, timebase=RationalTimebase(1, 60))
    res_pt = map_candidate_to_movement_instances(pt, m, expected_manifest_digest=m.manifest_digest)
    res_vid = map_candidate_to_movement_instances(vid, m, expected_manifest_digest=m.manifest_digest)
    assert res_pt.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_vid.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_pt.matched_instance_ids == res_vid.matched_instance_ids == (unit.movement_instance_id,)


@pytest.mark.parametrize("bad_id", ["", "   ", None, 123])
def test_eval_asset_rejects_invalid_required_identity(bad_id: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        EvalAssetRecord(
            asset_id=bad_id,  # type: ignore[arg-type]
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


def test_eval_asset_rejects_invalid_digest() -> None:
    with pytest.raises(ValueError):
        EvalAssetRecord(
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
            exact_dup_sha256="not-a-sha256",
        )


def test_eval_asset_rejects_mutable_or_invalid_lineage_fields() -> None:
    with pytest.raises((TypeError, ValueError)):
        EvalAssetRecord(
            asset_id="asset-1",
            source_id="src-1",
            source_revision_id="rev-1",
            occurrence_id=None,
            event_id=None,
            session_id=["bad-list"],  # type: ignore[arg-type]
            performer_group_id=None,
            group_id=None,
            derived_from_asset_id=None,
            dup_cluster_id=None,
            exact_dup_sha256=_SHA_A,
        )


def test_eval_asset_preserves_explicit_unknown_lineage() -> None:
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
    assert asset.occurrence_id is None
    assert asset.event_id is None
    assert asset.session_id is None
    assert asset.group_id is None


def test_eval_judgment_rejects_invalid_fields() -> None:
    with pytest.raises(ValueError):
        EvalJudgmentRecord(
            query_id="",
            movement_instance_id="mov_1234",
            track=JudgmentTrack.TRACK_E_EXPLORATORY,
            relevance=RelevanceLabel.STRICT,
            annotation_version="ann.v1",
            provenance_ref="panel",
            manifest_id="manifest-1",
            evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        )


def test_judgment_identity_changes_with_bound_fields() -> None:
    base = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT,
        annotation_version="ann.v1",
        provenance_ref="panel",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    diff_q = EvalJudgmentRecord(
        query_id="q-2",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT,
        annotation_version="ann.v1",
        provenance_ref="panel",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    diff_rel = EvalJudgmentRecord(
        query_id="q-1",
        movement_instance_id="mov_1234",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.BROAD_ONLY,
        annotation_version="ann.v1",
        provenance_ref="panel",
        manifest_id="manifest-1",
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert base.judgment_digest != diff_q.judgment_digest
    assert base.judgment_digest != diff_rel.judgment_digest


def test_metric_not_observed_rejects_numeric_value() -> None:
    with pytest.raises(ValueError):
        MetricValue(status=ObservationStatus.NOT_OBSERVED, value=0.95)


def test_metric_observed_requires_finite_numeric_value() -> None:
    with pytest.raises((TypeError, ValueError)):
        MetricValue(status=ObservationStatus.OBSERVED, value=None)
    with pytest.raises((TypeError, ValueError)):
        MetricValue(status=ObservationStatus.OBSERVED, value=True)  # type: ignore[arg-type]
    with pytest.raises((TypeError, ValueError)):
        MetricValue(status=ObservationStatus.OBSERVED, value=float("nan"))
    with pytest.raises((TypeError, ValueError)):
        MetricValue(status=ObservationStatus.OBSERVED, value=float("inf"))


def test_metric_value_supports_finite_signed_deltas() -> None:
    neg = MetricValue(status=ObservationStatus.OBSERVED, value=-0.25)
    pos = MetricValue(status=ObservationStatus.OBSERVED, value=0.5)
    assert neg.value == -0.25
    assert pos.value == 0.5


# --- Task 080 T1 RED Reproduction (F76-01) ---


def test_mutating_annotation_provenance_changes_manifest_commitment() -> None:
    u1 = _make_unit(annotation_manifest_digest=_SHA_B)
    u2 = _make_unit(annotation_manifest_digest=_SHA_C)
    m1 = _make_manifest((u1,))
    m2 = _make_manifest((u2,))
    assert m1.manifest_digest != m2.manifest_digest
