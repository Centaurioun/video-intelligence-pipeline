"""Model-free cross-subsystem integration qualification for NT5-P6 (Ruling 080)."""

from __future__ import annotations

from dataclasses import replace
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
    MovementAnnotationManifest,
    MovementInstanceUnit,
    ObservationStatus,
    RelevanceLabel,
    VerifiedSourceOccurrenceBinding,
    map_candidate_to_movement_instances,
)
from vip_fvs.eval_metrics import (
    BootstrapConfig,
    CandidateMappingState,
    MetricPolicy,
    PairedComparisonCase,
    QueryMetricInput,
    RankedCandidate,
    RetrievalExecutionStatus,
    bootstrap_paired_components,
    compute_paired_comparison,
    compute_query_metrics,
)
from vip_fvs.eval_partitions import (
    AssetRole,
    ChallengeDefinition,
    EvalPartitionName,
    NearDuplicatePolicy,
    PartitionInventory,
    SupplementalLineageRecord,
    build_eval_partitions,
    verify_partition_manifest_commitment,
)
from vip_fvs.visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)

_SHA_1 = "1" * 64
_SHA_2 = "2" * 64
_SHA_3 = "3" * 64
_SHA_4 = "4" * 64
_UUID_1 = str(uuid.UUID("11111111-1111-4111-8111-111111111111"))


def test_end_to_end_t1_t2_t3_synthetic_integration() -> None:
    # 1. T2 Partition Manifest
    a_q = EvalAssetRecord("aq", "src-q", "rev-q", "occ-q", "evt-q", "sess-q", "perf-q", "grp-q", None, None, _SHA_1)
    a_g = EvalAssetRecord("ag", "src-g", "rev-g", "occ-g", "evt-g", "sess-g", "perf-g", "grp-g", None, None, _SHA_2)
    r_q = EvalRightsRecord("aq", True, True, False, False, True, "g1", True, True, "ret-1")
    r_g = EvalRightsRecord("ag", True, True, False, False, True, "g1", True, True, "ret-1")
    s_q = SupplementalLineageRecord("aq", _SHA_1, True, True)
    s_g = SupplementalLineageRecord("ag", _SHA_2, True, True)
    inv = PartitionInventory(
        assets=(a_q, a_g),
        rights=(r_q, r_g),
        role_assignments={"aq": AssetRole.QUERY, "ag": AssetRole.GALLERY},
        supplemental=(s_q, s_g),
        near_dup_policy=NearDuplicatePolicy("phash", "v1", 64, 4, "ndup.v1"),
    )
    pm = build_eval_partitions(inv)
    assert verify_partition_manifest_commitment(
        pm, expected_input_commitment=inv.input_commitment, expected_manifest_digest=pm.manifest_digest
    )

    # 2. T1 Movement Annotation Manifest & Canonical POINT + VIDEO_WINDOW Mapping
    unit = MovementInstanceUnit(
        source_id="src-g",
        source_sha256=_SHA_2,
        source_revision_id="rev-g",
        occurrence_id="occ-g",
        stream_index=0,
        timebase=RationalTimebase(1, 30),
        start_pts=90,
        end_pts_exclusive=180,
        coordinate_domain="SYNTHETIC_PTS",
        annotation_manifest_version="ann.v1",
        annotation_manifest_digest=_SHA_3,
        coordinate_origin="SYNTHETIC_ORIGIN_0",
    )
    binding = VerifiedSourceOccurrenceBinding("src-g", _SHA_2, "rev-g", "occ-g", "SYNTHETIC_ORIGIN_0")
    am = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,), (binding,))

    pt = PointCandidateIdentity(_SHA_3, _SHA_4, "pt-1", "rev-g", _SHA_2, "occ-g", 0, 120, RationalTimebase(1, 30))
    vid = VideoWindowCandidateIdentity(_SHA_3, _UUID_1, _SHA_4, _SHA_1, _SHA_2, _SHA_2, 0, 180, 360, RationalTimebase(1, 60), "occ-g")

    res_pt = map_candidate_to_movement_instances(pt, am, expected_manifest_digest=am.manifest_digest)
    res_vid = map_candidate_to_movement_instances(vid, am, expected_manifest_digest=am.manifest_digest)
    assert res_pt.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_vid.outcome == MappingOutcome.UNIQUE_MAPPED
    assert res_pt.matched_instance_ids == res_vid.matched_instance_ids

    mid = res_pt.matched_instance_ids[0]

    # 3. T3 Verified Metric Inputs & Paired Comparison
    policy = MetricPolicy("metrics.v1")
    gallery = frozenset({mid})
    pool = frozenset({mid})
    j_pt = EvalJudgmentRecord("q-pt", mid, JudgmentTrack.TRACK_E_EXPLORATORY, RelevanceLabel.STRICT, "ann.v1", "synth", "man-1", EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION)
    j_vid = EvalJudgmentRecord("q-vid", mid, JudgmentTrack.TRACK_E_EXPLORATORY, RelevanceLabel.STRICT, "ann.v1", "synth", "man-1", EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION)

    qi_pt = QueryMetricInput("case-1", "q-pt", JudgmentTrack.TRACK_E_EXPLORATORY, EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION, "ann.v1", "man-1", gallery, pool, (j_pt,), (RankedCandidate(1, mid),), RetrievalExecutionStatus.SUCCESS, 10, policy)
    qi_vid = QueryMetricInput("case-1", "q-vid", JudgmentTrack.TRACK_E_EXPLORATORY, EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION, "ann.v1", "man-1", gallery, pool, (j_vid,), (RankedCandidate(1, mid),), RetrievalExecutionStatus.SUCCESS, 10, policy)

    m_pt = compute_query_metrics(qi_pt, policy=policy, expected_input_commitment=qi_pt.input_commitment)
    m_vid = compute_query_metrics(qi_vid, policy=policy, expected_input_commitment=qi_vid.input_commitment)
    paired = compute_paired_comparison((PairedComparisonCase("case-1", pm.asset_to_component["ag"], m_pt, m_vid),))
    assert paired.mean_strict_rr_delta.value == pytest.approx(0.0)


def test_integration_negative_guards() -> None:
    # Tampered partition manifest refused
    a1 = EvalAssetRecord("a1", "src-1", "rev-1", "occ-1", "evt-1", "sess-1", "perf-1", "grp-1", None, None, _SHA_1)
    inv = PartitionInventory(
        (a1,),
        (EvalRightsRecord("a1", True, True, False, False, True, "g1", True, True, "ret-1"),),
        {"a1": AssetRole.QUERY},
        (SupplementalLineageRecord("a1", _SHA_1, True, True),),
        NearDuplicatePolicy("phash", "v1", 64, 4, "ndup.v1"),
    )
    pm = build_eval_partitions(inv)
    assert not verify_partition_manifest_commitment(
        replace(pm, primary_query_ids=()), expected_input_commitment=pm.input_commitment, expected_manifest_digest=pm.manifest_digest
    )

    # Incompatible coordinate origin refused
    unit = MovementInstanceUnit("src-1", _SHA_1, "rev-1", "occ-1", 0, RationalTimebase(1, 30), 90, 180, "SYNTHETIC_PTS", "ann.v1", _SHA_2, coordinate_origin="ORIGIN_A")
    binding = VerifiedSourceOccurrenceBinding("src-1", _SHA_1, "rev-1", "occ-1", coordinate_origin="ORIGIN_B")
    am = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2), (unit,), (binding,))
    pt = PointCandidateIdentity(_SHA_3, _SHA_4, "pt-1", "rev-1", _SHA_1, "occ-1", 0, 120, RationalTimebase(1, 30))
    assert map_candidate_to_movement_instances(pt, am, expected_manifest_digest=am.manifest_digest).outcome == MappingOutcome.UNMAPPED
