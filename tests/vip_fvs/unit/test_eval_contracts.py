"""Unit tests for NT5-P6-T1 canonical evaluation contracts (Ruling 074 + Ruling 075)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from dataclasses import replace
from fractions import Fraction
import uuid

import pytest

from vip_fvs.eval_contracts import (
    EvaluationDomain,
    CoordinateOriginAuthority,
    FrozenJudgmentPool,
    JudgmentManifest,
    EvalAssetRecord,
    EvalJudgmentRecord,
    EvalJudgmentRecordV2,
    EvalRightsRecord,
    JudgmentTrack,
    MappingOutcome,
    MetricValue,
    MovementAnnotationManifest,
    MovementInstanceUnit,
    ObservationStatus,
    RelevanceLabel,
    MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
    VerifiedSourceOccurrenceBinding,
    map_candidate_to_movement_instances,
    map_candidate_to_movement_instances_v3,
    verify_judgment_authorities,
    verify_movement_annotation_manifest,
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
_JUDGMENT_MANIFEST_COMMITMENT = "0c184e40baf6554fa2c9a96b4be45fc3d4cee867c8f00ec2c5053f1ff7320c09"
_JUDGMENT_POOL_COMMITMENT = "b6e27cb3fd0f813125e2905c6ddb991eaa9a7e8ee19c28ddf4387b4e767836b0"
_JUDGMENT_RECORD_V1_FIXTURE_DIGEST = "839629f9410f5edb8205e2ed1615374a42727730438c0dfebbc86e947685bb32"
_JUDGMENT_RECORD_V2_FIXTURE_DIGEST = "1264cbe24c0ef4cc240978361ef5130940568359d5cba2cd0a0a466a027b6001"
_ANNOTATION_V3_COMMITMENT = "e0aad0e239a0a23758d6d56ef7c0cd261f20a97b13de9582834dc6a0c45d2a22"
_CANDIDATE_ORIGIN_AUTHORITY_COMMITMENT = "2d8d551fd3b363b74527ba1bb6b3ec3b47384d931d589149627090c407d0aa99"
_ANNOTATION_V3_COMMITMENTS_BY_ORIGIN = {
    "origin-explicit-1": _ANNOTATION_V3_COMMITMENT,
    "origin-A": "42b93b1565c1a92dd056e73969b07340aa4e9da20d656f986886114e0bdbd2d8",
    "origin-B": "4206e43cb1453ddf80a658516de5a1b2e359c45a00bd9a3c98dfcc00d39a13e9",
    "SYNTHETIC_ORIGIN_0": "ed8687125327d6fc929d8eb23352d781d38351db03139ee63e4ee551ff7487d2",
}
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


def _make_v3_manifest(*, origin: str = "origin-explicit-1", timebase: RationalTimebase = RationalTimebase(1, 30)):
    authority = CoordinateOriginAuthority("src-001", _SHA_A, "rev-001", "occ-001", 0, timebase,
        "SYNTHETIC_PTS", origin, "fixture-probe")
    unit = replace(_make_unit(timebase=timebase), coordinate_origin=origin,
        identity_schema_version="vip.eval.movement_instance.v2",
        origin_authority_commitment=authority.commitment)
    binding = replace(_make_binding(), coordinate_origin=origin,
        origin_authority_commitment=authority.commitment, selected_stream_index=0, timebase=timebase)
    manifest = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2),
        (unit,), (binding,), schema_version=MOVEMENT_ANNOTATION_MANIFEST_V3_SCHEMA_VERSION,
        origin_authorities=(authority,))
    verified = verify_movement_annotation_manifest(manifest,
        expected_manifest_digest=_ANNOTATION_V3_COMMITMENTS_BY_ORIGIN[origin])
    return authority, manifest, verified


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


def test_judgment_record_v1_projection_remains_historical() -> None:
    record = EvalJudgmentRecord(
        query_id="q-1", movement_instance_id="mov-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT, annotation_version="ann.v1", provenance_ref="fixture",
        manifest_id="manifest-1", evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert record.schema_version == "vip.eval.judgment_record.v1"
    assert record.judgment_digest == _JUDGMENT_RECORD_V1_FIXTURE_DIGEST


def test_judgment_record_v2_projection_has_frozen_schema_identifier() -> None:
    from vip_fvs import eval_contracts as contracts
    assert getattr(contracts, "JUDGMENT_RECORD_V2_SCHEMA_VERSION", None) == "vip.eval.judgment_record.v2"
    record = contracts.EvalJudgmentRecordV2(
        query_id="q-1", movement_instance_id="mov-1", track=contracts.JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=contracts.RelevanceLabel.STRICT, annotation_version="ann.v1", provenance_ref="fixture",
        manifest_id="manifest-1", evaluation_domain=contracts.EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert record.schema_version == "vip.eval.judgment_record.v2"


def test_judgment_record_v2_digest_includes_versioned_projection() -> None:
    record = EvalJudgmentRecordV2(
        query_id="q-1", movement_instance_id="mov-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT, annotation_version="ann.v1", provenance_ref="fixture",
        manifest_id="manifest-1", evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    assert record.judgment_digest == _JUDGMENT_RECORD_V2_FIXTURE_DIGEST
    assert record.judgment_digest != _JUDGMENT_RECORD_V1_FIXTURE_DIGEST


def test_judgment_manifest_rejects_legacy_v1_records() -> None:
    from vip_fvs import eval_contracts as contracts
    assert hasattr(contracts, "JudgmentManifest")
    legacy = contracts.EvalJudgmentRecord(
        query_id="q-1", movement_instance_id="mov-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT, annotation_version="ann.v1", provenance_ref="fixture",
        manifest_id="manifest-1", evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    with pytest.raises(ValueError, match="EvalJudgmentRecordV2"):
        contracts.JudgmentManifest("eval-1", legacy.track, "ann.v1", "manifest-1", ("q-1",),
            (legacy,), _JUDGMENT_POOL_COMMITMENT)


def test_candidate_origin_authority_fixture_commitment_is_independent() -> None:
    from vip_fvs import eval_contracts as contracts
    assert hasattr(contracts, "CoordinateOriginAuthority")
    authority = contracts.CoordinateOriginAuthority(
        "src-001", "a" * 64, "rev-001", "occ-001", 0, RationalTimebase(1, 30),
        "SYNTHETIC_PTS", "origin-explicit-1", "fixture-probe"
    )
    expected = "2d8d551fd3b363b74527ba1bb6b3ec3b47384d931d589149627090c407d0aa99"
    assert authority.commitment == expected


def test_origin_authority_binds_selected_stream_and_timebase() -> None:
    base = CoordinateOriginAuthority("src-001", _SHA_A, "rev-001", "occ-001", 0,
        RationalTimebase(1, 30), "SYNTHETIC_PTS", "origin-explicit-1", "fixture-probe")
    other_stream = replace(base, selected_stream_index=1)
    other_timebase = replace(base, timebase=RationalTimebase(1, 60))
    assert base.commitment == "2d8d551fd3b363b74527ba1bb6b3ec3b47384d931d589149627090c407d0aa99"
    assert base.commitment != other_stream.commitment
    assert base.commitment != other_timebase.commitment


@pytest.mark.parametrize("mismatch", ["stream", "timebase"])
def test_candidate_stream_timebase_mismatch_rejected_before_fraction_conversion(mismatch, monkeypatch) -> None:
    authority, _, verified = _make_v3_manifest()
    candidate = _make_point(
        stream_index=1 if mismatch == "stream" else 0,
        timebase=RationalTimebase(1, 60) if mismatch == "timebase" else RationalTimebase(1, 30),
    )
    monkeypatch.setattr("vip_fvs.eval_contracts.Fraction",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("conversion ran before authority refusal")))
    result = map_candidate_to_movement_instances_v3(candidate, verified,
        candidate_origin_authority=authority,
        expected_candidate_origin_authority_commitment="2d8d551fd3b363b74527ba1bb6b3ec3b47384d931d589149627090c407d0aa99")
    assert result.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


@pytest.mark.parametrize("mismatch", ["stream", "timebase"])
def test_annotated_movement_stream_timebase_mismatch_is_rejected(mismatch) -> None:
    _, manifest, _ = _make_v3_manifest()
    changed = replace(manifest.movement_units[0],
        stream_index=1 if mismatch == "stream" else 0,
        timebase=RationalTimebase(1, 60) if mismatch == "timebase" else RationalTimebase(1, 30))
    with pytest.raises(ValueError, match="origin authority"):
        replace(manifest, movement_units=(changed,))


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


def test_temporal_mapping_requires_committed_origin_authority_on_both_sides() -> None:
    authority, manifest, verified = _make_v3_manifest()
    assert map_candidate_to_movement_instances(_make_point(), manifest,
        expected_manifest_digest=manifest.manifest_digest).outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE
    assert map_candidate_to_movement_instances_v3(_make_point(), verified,
        candidate_origin_authority=authority,
        expected_candidate_origin_authority_commitment=_SHA_D).outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE
    assert map_candidate_to_movement_instances_v3(_make_point(), verified,
        candidate_origin_authority=authority,
        expected_candidate_origin_authority_commitment=_CANDIDATE_ORIGIN_AUTHORITY_COMMITMENT).outcome == MappingOutcome.UNIQUE_MAPPED
    assert authority.commitment == _CANDIDATE_ORIGIN_AUTHORITY_COMMITMENT


def test_rational_convertibility_without_origin_compatibility_is_rejected() -> None:
    authority, _, verified = _make_v3_manifest()
    incompatible = CoordinateOriginAuthority("src-001", _SHA_A, "rev-001", "occ-001", 0,
        RationalTimebase(1, 30), "SYNTHETIC_PTS", "different-origin", "fixture-probe")
    candidate = _make_point(source_sample_pts=300, timebase=RationalTimebase(1, 60))
    result = map_candidate_to_movement_instances_v3(candidate, verified,
        candidate_origin_authority=incompatible,
        expected_candidate_origin_authority_commitment=incompatible.commitment)
    assert result.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE
    assert authority.coordinate_origin != incompatible.coordinate_origin


def test_annotation_digest_commits_unit_and_binding_origin_and_origin_authority() -> None:
    _, manifest_a, _ = _make_v3_manifest(origin="origin-A")
    _, manifest_b, _ = _make_v3_manifest(origin="origin-B")
    assert manifest_a.manifest_digest != manifest_b.manifest_digest
    assert verify_movement_annotation_manifest(manifest_a,
        expected_manifest_digest="42b93b1565c1a92dd056e73969b07340aa4e9da20d656f986886114e0bdbd2d8").commitment == manifest_a.manifest_digest
    assert verify_movement_annotation_manifest(manifest_b,
        expected_manifest_digest="4206e43cb1453ddf80a658516de5a1b2e359c45a00bd9a3c98dfcc00d39a13e9").commitment == manifest_b.manifest_digest


def test_movement_identity_changes_when_coordinate_origin_changes() -> None:
    auth_a = CoordinateOriginAuthority("src-001", _SHA_A, "rev-001", "occ-001", 0, RationalTimebase(1, 30), "SYNTHETIC_PTS", "origin-A", "fixture-probe")
    auth_b = CoordinateOriginAuthority("src-001", _SHA_A, "rev-001", "occ-001", 0, RationalTimebase(1, 30), "SYNTHETIC_PTS", "origin-B", "fixture-probe")
    unit_a = replace(_make_unit(), coordinate_origin="origin-A", identity_schema_version="vip.eval.movement_instance.v2",
        origin_authority_commitment=auth_a.commitment)
    unit_b = replace(_make_unit(), coordinate_origin="origin-B", identity_schema_version="vip.eval.movement_instance.v2",
        origin_authority_commitment=auth_b.commitment)
    assert unit_a.movement_instance_id != unit_b.movement_instance_id


def test_default_only_legacy_origin_cannot_map_candidate() -> None:
    _, manifest, verified = _make_v3_manifest(origin="SYNTHETIC_ORIGIN_0")
    # The historical mapping entrypoint is intentionally v2-only; a default on old
    # candidate/manifest objects cannot stand in for the new committed authority.
    assert map_candidate_to_movement_instances(_make_point(), manifest,
        expected_manifest_digest=manifest.manifest_digest).outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE
    assert map_candidate_to_movement_instances_v3(_make_point(), verified,
        candidate_origin_authority=None,  # type: ignore[arg-type]
        expected_candidate_origin_authority_commitment=_SHA_D).outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_origin_authority_scope_mismatch_is_incompatible() -> None:
    _, _, verified = _make_v3_manifest()
    wrong_scope = CoordinateOriginAuthority("src-other", _SHA_A, "rev-001", "occ-001",
        0, RationalTimebase(1, 30), "SYNTHETIC_PTS", "origin-explicit-1", "fixture-probe")
    result = map_candidate_to_movement_instances_v3(_make_point(), verified,
        candidate_origin_authority=wrong_scope,
        expected_candidate_origin_authority_commitment=wrong_scope.commitment)
    assert result.outcome == MappingOutcome.INVALID_OR_INCOMPATIBLE


def test_mapping_requires_external_expected_annotation_commitment() -> None:
    _, manifest, _ = _make_v3_manifest()
    with pytest.raises(ValueError, match="commitment mismatch"):
        verify_movement_annotation_manifest(manifest, expected_manifest_digest=_SHA_D)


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


def _judgment_authorities():
    pool = FrozenJudgmentPool(
        evaluation_id="eval-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        query_id="q-1", annotation_version="ann.v1", gallery_universe_id="gallery-1",
        eligible_movement_instance_ids=("mov-1",), membership_policy="frozen-fixture-membership-v1",
    )
    record = EvalJudgmentRecordV2(
        query_id="q-1", movement_instance_id="mov-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        relevance=RelevanceLabel.STRICT, annotation_version="ann.v1", provenance_ref="fixture",
        manifest_id="manifest-1", evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )
    manifest = JudgmentManifest(
        evaluation_id="eval-1", track=JudgmentTrack.TRACK_E_EXPLORATORY,
        annotation_identity="ann.v1", manifest_id="manifest-1",
        ordered_query_ids=("q-1",), judgments=(record,),
        frozen_pool_commitment=pool.commitment,
    )
    assert manifest.commitment == _JUDGMENT_MANIFEST_COMMITMENT
    assert pool.commitment == _JUDGMENT_POOL_COMMITMENT
    return manifest, pool, (record,)


def test_judgment_manifest_verifier_rejects_content_tamper() -> None:
    manifest, pool, _ = _judgment_authorities()
    tampered = replace(manifest, judgments=(replace(manifest.judgments[0], relevance=RelevanceLabel.BROAD_ONLY),))
    assert verify_judgment_authorities(tampered.judgments, tampered, pool,
        expected_manifest_commitment=_JUDGMENT_MANIFEST_COMMITMENT,
        expected_pool_commitment=_JUDGMENT_POOL_COMMITMENT) is None


def test_frozen_judgment_pool_verifier_rejects_membership_tamper() -> None:
    manifest, pool, records = _judgment_authorities()
    tampered = replace(pool, eligible_movement_instance_ids=("mov-1", "mov-2"))
    assert verify_judgment_authorities(records, manifest, tampered,
        expected_manifest_commitment=_JUDGMENT_MANIFEST_COMMITMENT,
        expected_pool_commitment=_JUDGMENT_POOL_COMMITMENT) is None


def test_judgment_authority_verifier_rejects_external_expected_commitment_mismatch() -> None:
    manifest, pool, records = _judgment_authorities()
    assert verify_judgment_authorities(records, manifest, pool, expected_manifest_commitment=_SHA_D,
        expected_pool_commitment=_JUDGMENT_POOL_COMMITMENT) is None


def test_judgment_authorities_verifier_returns_only_scope_validated_output() -> None:
    manifest, pool, records = _judgment_authorities()
    verified = verify_judgment_authorities(records, manifest, pool,
        expected_manifest_commitment=_JUDGMENT_MANIFEST_COMMITMENT,
        expected_pool_commitment=_JUDGMENT_POOL_COMMITMENT)
    assert verified is not None
    assert verified.records == records
    assert verified.manifest_commitment == _JUDGMENT_MANIFEST_COMMITMENT


def test_judgment_authorities_verifier_rejects_manifest_pool_scope_mismatch() -> None:
    manifest, pool, records = _judgment_authorities()
    mismatched = replace(manifest, evaluation_id="different-evaluation")
    assert verify_judgment_authorities(records, mismatched, pool,
        expected_manifest_commitment=mismatched.commitment,
        expected_pool_commitment=_JUDGMENT_POOL_COMMITMENT) is None


# --- Task 080 T1 RED Reproduction (F76-01) ---


def test_mutating_annotation_provenance_changes_manifest_commitment() -> None:
    u1 = _make_unit(annotation_manifest_digest=_SHA_B)
    u2 = _make_unit(annotation_manifest_digest=_SHA_C)
    m1 = _make_manifest((u1,))
    m2 = _make_manifest((u2,))
    assert m1.manifest_digest != m2.manifest_digest
