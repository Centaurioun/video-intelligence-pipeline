"""Unit tests for NT5-P6-T3 retrieval metrics and paired evaluation (Ruling 078)."""

from __future__ import annotations

import math
from dataclasses import replace
from fractions import Fraction

import pytest
from gate0.identity import digest_json

from vip_fvs.eval_contracts import (
    CoordinateOriginAuthority,
    EvalAssetRecord,
    EvaluationDomain,
    EvalJudgmentRecord,
    EvalJudgmentRecordV2,
    EvalRightsRecord,
    FrozenJudgmentPool,
    JudgmentTrack,
    JudgmentManifest,
    MovementAnnotationManifest,
    MovementInstanceUnit,
    MetricValue,
    ObservationStatus,
    RelevanceLabel,
    VerifiedSourceOccurrenceBinding,
    verify_judgment_authorities,
    verify_movement_annotation_manifest,
)
from vip_fvs.eval_partitions import (
    AssetRole,
    NearDuplicatePolicy,
    PartitionInventory,
    SupplementalLineageRecord,
    build_eval_partitions,
    derive_primary_metric_universe,
    verify_partition_manifest,
)
from vip_fvs.eval_metrics import (
    ArmIdentity,
    RankPrefixSupport,
    BootstrapConfig,
    CandidateMappingState,
    MetricPolicy,
    MetricAuthorityBinding,
    PairedComparisonCase,
    QueryMetricInput,
    QueryPopulationClass,
    RankedCandidate,
    RetrievalExecutionStatus,
    aggregate_query_metrics,
    bootstrap_paired_components,
    compute_paired_comparison,
    compute_query_metrics,
    verify_metric_input_commitment,
    verify_aggregate_report,
    query_metrics_result_commitment,
    verify_query_metrics_result,
)
from vip_fvs.visual_rag_contracts import RationalTimebase


def _j(
    qid: str,
    mid: str,
    rel: RelevanceLabel,
    *,
    track: JudgmentTrack = JudgmentTrack.TRACK_E_EXPLORATORY,
    ann_ver: str = "ann.v1",
    manifest_id: str = "man-1",
) -> EvalJudgmentRecord:
    return EvalJudgmentRecord(
        query_id=qid,
        movement_instance_id=mid,
        track=track,
        relevance=rel,
        annotation_version=ann_ver,
        provenance_ref="synth",
        manifest_id=manifest_id,
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
    )


def _rc(
    rank: int,
    mid: str | None,
    state: CandidateMappingState = CandidateMappingState.MAPPED,
) -> RankedCandidate:
    return RankedCandidate(rank=rank, movement_instance_id=mid, mapping_state=state)


def _policy(*, k_values: tuple[int, ...] = (1, 5, 10), max_k: int = 10) -> MetricPolicy:
    return MetricPolicy(
        policy_version="metrics.v1",
        k_values=k_values,
        max_evaluated_depth=max_k,
        tie_breaking_policy="upstream_score_desc_id_asc",
    )


def _qinput(
    qid: str,
    ranking: tuple[RankedCandidate, ...],
    judgments: tuple[EvalJudgmentRecord, ...],
    gallery: frozenset[str],
    pool: frozenset[str],
    *,
    status: RetrievalExecutionStatus = RetrievalExecutionStatus.SUCCESS,
    case_id: str | None = None,
    track: JudgmentTrack = JudgmentTrack.TRACK_E_EXPLORATORY,
    declared_depth: int = 10,
    manifest_id: str = "man-1",
) -> QueryMetricInput:
    return QueryMetricInput(
        evaluation_case_id=case_id or f"case-{qid}",
        query_id=qid,
        track=track,
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        annotation_version="ann.v1",
        judgment_manifest_id=manifest_id,
        gallery_universe=gallery,
        frozen_judgment_pool=pool,
        judgments=judgments,
        submitted_ranking=ranking,
        execution_status=status,
        declared_ranking_depth=declared_depth,
        policy=_policy(),
    )


def _scope_authority_kwargs(base: QueryMetricInput) -> dict[str, object]:
    """Frozen synthetic external roots for evidence-qualified metric fixtures."""
    root = digest_json({"fixture_authority": "task5-scope-v1"})
    return {
        "expected_partition_commitment": root,
        "verified_partition_commitment": root,
        "expected_annotation_commitment": root,
        "verified_annotation_commitment": root,
        "query_population_commitment": digest_json([base.query_id]),
        "ordered_query_ids": (base.query_id,),
        "ordered_gallery_ids": tuple(sorted(base.gallery_universe)),
        "ordered_pool_membership": tuple(sorted(base.frozen_judgment_pool)),
        "judgment_content_commitment": root,
        "component_leakage_assignment_commitment": root,
    }


def _verified_multi_query_binding() -> tuple[MetricAuthorityBinding, tuple[tuple[str, tuple[EvalJudgmentRecordV2, ...]], ...]]:
    asset_ids = ("asset-q1", "asset-q2", "asset-g1", "asset-g2")
    roles = {asset_ids[0]: AssetRole.QUERY, asset_ids[1]: AssetRole.QUERY,
             asset_ids[2]: AssetRole.GALLERY, asset_ids[3]: AssetRole.GALLERY}
    assets = []
    rights = []
    supplemental = []
    units = []
    bindings = []
    origin_authorities = []
    sha_by_asset = {aid: str(i + 1) * 64 for i, aid in enumerate(asset_ids)}
    tb = RationalTimebase(1, 30)
    for aid in asset_ids:
        sha = sha_by_asset[aid]
        source, revision, occurrence = f"src-{aid}", f"rev-{aid}", f"occ-{aid}"
        assets.append(EvalAssetRecord(aid, source, revision, occurrence, f"event-{aid}", f"session-{aid}",
            f"performer-{aid}", f"group-{aid}", None, None, sha))
        rights.append(EvalRightsRecord(aid, True, True, False, False, True, "synthetic-grant", True, True, "synthetic-retention"))
        supplemental.append(SupplementalLineageRecord(aid, sha, True, True))
        origin = f"origin-{aid}"
        authority = CoordinateOriginAuthority(source, sha, revision, occurrence, 0, tb,
            "SYNTHETIC_PTS", origin, f"fixture-{aid}")
        origin_authorities.append(authority)
        unit = MovementInstanceUnit(source, sha, revision, occurrence, 0, tb, 0, 30,
            "SYNTHETIC_PTS", "ann.v1", digest_json({"unit": aid}), coordinate_origin=origin,
            identity_schema_version="vip.eval.movement_instance.v2",
            origin_authority_commitment=authority.commitment)
        units.append(unit)
        bindings.append(VerifiedSourceOccurrenceBinding(source, sha, revision, occurrence,
            coordinate_origin=origin, origin_authority_commitment=authority.commitment,
            selected_stream_index=0, timebase=tb))
    partition = build_eval_partitions(PartitionInventory(tuple(assets), tuple(rights), roles,
        tuple(supplemental), NearDuplicatePolicy("phash", "v1", 64, 4, "synthetic-v1")))
    verified_partition = verify_partition_manifest(partition,
        expected_input_commitment=partition.input_commitment, expected_manifest_digest=partition.manifest_digest)
    annotation = MovementAnnotationManifest("ann.v1", "SYNTHETIC_PTS", Fraction(1, 2),
        tuple(units), tuple(bindings), schema_version="vip.eval.movement_annotation_manifest.v3",
        origin_authorities=tuple(origin_authorities))
    verified_annotation = verify_movement_annotation_manifest(annotation, expected_manifest_digest=annotation.manifest_digest)
    universe = derive_primary_metric_universe(verified_partition, verified_annotation)
    gallery_ids = universe.gallery_movement_instance_ids
    gallery_id = digest_json(list(gallery_ids))
    authorities = []
    expected = []
    judgments_by_query = []
    for query_index, query_id in enumerate(partition.primary_query_ids):
        eligible_pool = (gallery_ids[query_index % len(gallery_ids)],)
        pool = FrozenJudgmentPool("eval-authority", JudgmentTrack.TRACK_E_EXPLORATORY,
            query_id, "ann.v1", gallery_id, eligible_pool, "query-specific-primary-pool")
        manifest_id = f"manifest-{query_id}"
        record = EvalJudgmentRecordV2(query_id, eligible_pool[0], JudgmentTrack.TRACK_E_EXPLORATORY,
            RelevanceLabel.STRICT, "ann.v1", f"synthetic-{query_id}", manifest_id,
            EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION)
        manifest = JudgmentManifest("eval-authority", JudgmentTrack.TRACK_E_EXPLORATORY,
            "ann.v1", manifest_id, (query_id,), (record,), pool.commitment)
        verified = verify_judgment_authorities((record,), manifest, pool,
            expected_manifest_commitment=manifest.commitment, expected_pool_commitment=pool.commitment)
        assert verified is not None
        authorities.append(verified)
        expected.append((manifest.commitment, pool.commitment))
        judgments_by_query.append((query_id, (record,)))
    binding = MetricAuthorityBinding(verified_partition, partition.input_commitment, partition.manifest_digest,
        verified_annotation, annotation.manifest_digest, universe, tuple(authorities), tuple(expected))
    return binding, tuple(judgments_by_query)


# --- T3-02: Original rank preservation and duplicate credit ---


def test_unknown_before_relevant_hit_preserves_original_rank() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-02")),
        (_j("q1", "M-02", RelevanceLabel.STRICT),),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_rr.value == pytest.approx(0.5)


def test_duplicate_movement_hits_receive_credit_once() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01", "M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-01"), _rc(3, "M-02")),
        (_j("q1", "M-01", RelevanceLabel.STRICT), _j("q1", "M-02", RelevanceLabel.STRICT)),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].value == pytest.approx(2 / 5)
    assert res.duplicate_hit_count == 1


def test_duplicate_hits_do_not_compress_later_ranks() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01", "M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-01"), _rc(3, "M-02")),
        (_j("q1", "M-01", RelevanceLabel.IRRELEVANT), _j("q1", "M-02", RelevanceLabel.STRICT)),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_rr.value == pytest.approx(1 / 3)


def test_unmapped_and_ambiguous_hits_remain_distinct_from_irrelevant() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput(
        "q1",
        (
            _rc(1, None, CandidateMappingState.UNMAPPED),
            _rc(2, None, CandidateMappingState.AMBIGUOUS),
            _rc(3, "M-01", CandidateMappingState.MAPPED),
        ),
        (_j("q1", "M-01", RelevanceLabel.STRICT),),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.unmapped_rank_count == 1
    assert res.ambiguous_rank_count == 1
    assert res.strict_rr.value == pytest.approx(1 / 3)


def test_invalid_mapping_state_refuses_scoring() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    with pytest.raises(ValueError, match="INVALID_OR_INCOMPATIBLE"):
        _qinput(
            "q1",
            (_rc(1, None, CandidateMappingState.INVALID_OR_INCOMPATIBLE),),
            (_j("q1", "M-01", RelevanceLabel.STRICT),),
            gallery,
            pool,
        )


def test_duplicate_or_noncontiguous_ranks_are_refused() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01", "M-02"})
    with pytest.raises(ValueError, match="contiguous"):
        _qinput(
            "q1",
            (_rc(1, "M-01"), _rc(3, "M-02")),
            (_j("q1", "M-01", RelevanceLabel.STRICT),),
            gallery,
            pool,
        )
    with pytest.raises(ValueError, match="contiguous"):
        _qinput(
            "q1",
            (_rc(1, "M-01"), _rc(1, "M-02")),
            (_j("q1", "M-01", RelevanceLabel.STRICT),),
            gallery,
            pool,
        )


def test_metric_engine_does_not_rerank_submitted_candidates() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01", "M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-02")),
        (_j("q1", "M-01", RelevanceLabel.IRRELEVANT), _j("q1", "M-02", RelevanceLabel.STRICT)),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_rr.value == pytest.approx(0.5)


# --- T3-03 & T3-07: Query-level metrics & independent numerical oracle ---


def test_combined_numerical_oracle_matches_independently_calculated_values() -> None:
    # Ruling 078 Section 10 combined example:
    # Rank 1: M-01 (UNKNOWN), Rank 2: M-02 (STRICT), Rank 3: M-02 (dup), Rank 4: M-03 (BROAD_ONLY), Rank 5: M-04 (IRRELEVANT)
    gallery = frozenset({"M-01", "M-02", "M-03", "M-04", "M-05"})
    pool = frozenset({"M-02", "M-03", "M-04", "M-05"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-02"), _rc(3, "M-02"), _rc(4, "M-03"), _rc(5, "M-04")),
        (
            _j("q1", "M-02", RelevanceLabel.STRICT),
            _j("q1", "M-03", RelevanceLabel.BROAD_ONLY),
            _j("q1", "M-04", RelevanceLabel.IRRELEVANT),
            _j("q1", "M-05", RelevanceLabel.STRICT),
        ),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].value == pytest.approx(0.20)
    assert res.broad_precision_at[5].value == pytest.approx(0.40)
    assert res.strict_rr.value == pytest.approx(0.50)
    assert res.broad_rr.value == pytest.approx(0.50)
    # Pooled recall: M-02 and M-05 are STRICT (2); M-02, M-03, M-05 are BROAD (3)
    assert res.strict_pooled_recall_at[5].value == pytest.approx(1 / 2)
    assert res.broad_pooled_recall_at[5].value == pytest.approx(2 / 3)
    # DCG@5 = 3/log2(3) + 1/log2(5); IDCG@5 over pool (M-02:2, M-05:2, M-03:1) = 3/log2(2) + 3/log2(3) + 1/log2(4)
    expected_dcg = 3.0 / math.log2(3) + 1.0 / math.log2(5)
    expected_idcg = 3.0 / math.log2(2) + 3.0 / math.log2(3) + 1.0 / math.log2(4)
    assert res.pooled_ndcg_at_10.value == pytest.approx(expected_dcg / expected_idcg)


def test_precision_uses_fixed_k_for_short_successful_ranking() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"),),
        (_j("q1", "M-01", RelevanceLabel.STRICT),),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].value == pytest.approx(1 / 5)
    assert res.strict_precision_at[10].value == pytest.approx(1 / 10)


def test_exhaustive_recall_requires_full_gallery_judgments() -> None:
    gallery = frozenset({"M-01", "M-02", "M-03"})
    pool = frozenset({"M-01", "M-02"})  # M-03 unjudged -> incomplete gallery
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-02")),
        (_j("q1", "M-01", RelevanceLabel.STRICT), _j("q1", "M-02", RelevanceLabel.IRRELEVANT)),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.retrieved_judgment_coverage == pytest.approx(1.0)
    assert res.strict_exhaustive_recall_at[10].status == ObservationStatus.NOT_OBSERVED
    assert res.exhaustive_ndcg_at_10.status == ObservationStatus.NOT_OBSERVED


# --- T3-04: Execution state, populations and coverage ---


def test_successful_empty_retrieval_with_known_positives_scores_zero() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput("q1", (), (_j("q1", "M-01", RelevanceLabel.STRICT),), gallery, pool)
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].value == pytest.approx(0.0)
    assert res.strict_rr.value == pytest.approx(0.0)


@pytest.mark.parametrize("bad_status", [RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED])
def test_failed_or_unexecuted_retrieval_is_not_observed(bad_status: RetrievalExecutionStatus) -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput("q1", (), (_j("q1", "M-01", RelevanceLabel.STRICT),), gallery, pool, status=bad_status)
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].status == ObservationStatus.NOT_OBSERVED
    assert res.strict_rr.status == ObservationStatus.NOT_OBSERVED


def test_zero_known_positives_does_not_imply_confirmed_no_positive() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01"})  # incomplete gallery
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.IRRELEVANT),), gallery, pool)
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_population == QueryPopulationClass.INSUFFICIENT_JUDGMENT


def test_complete_gallery_can_establish_confirmed_no_positive() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.IRRELEVANT),), gallery, pool)
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_population == QueryPopulationClass.CONFIRMED_NO_POSITIVE


def test_aggregate_reports_per_metric_denominators_and_unobserved_reasons() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    known = compute_query_metrics(_qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g, p), policy=_policy(), expected_input_commitment=_qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g, p).input_commitment)
    unobserved = compute_query_metrics(_qinput("qb", (), (), g, p, status=RetrievalExecutionStatus.UNEXECUTED), policy=_policy(), expected_input_commitment=_qinput("qb", (), (), g, p, status=RetrievalExecutionStatus.UNEXECUTED).input_commitment)
    report = aggregate_query_metrics((known, unobserved))
    assert report.total_queries == 2
    assert report.observed_strict_rr_count == 1
    assert report.unobserved_strict_rr_count == 1
    assert report.metric_summaries["strict_rr"].denominator == 1
    assert report.metric_summaries["strict_rr"].unobserved_reasons["EXECUTION_UNAVAILABLE"] == 1
    assert len(report.ordered_query_commitments) == 2
    assert verify_aggregate_report(report, expected_commitment=report.report_commitment)
    assert not verify_aggregate_report(replace(report, total_queries=1), expected_commitment=report.report_commitment)


def test_exhaustive_recall_requires_all_gallery_judgments() -> None:
    qi = _qinput("q", (_rc(1, "M-01"),), (_j("q", "M-01", RelevanceLabel.STRICT),), frozenset({"M-01", "M-02"}), frozenset({"M-01", "M-02"}))
    result = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert result.strict_exhaustive_recall_at[5].status == ObservationStatus.NOT_OBSERVED


def test_no_observed_population_returns_not_observed_not_zero() -> None:
    qi = _qinput("q", (), (), frozenset({"M-01"}), frozenset({"M-01"}), status=RetrievalExecutionStatus.UNEXECUTED)
    result = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    report = aggregate_query_metrics((result,))
    assert report.strict_mrr.status == ObservationStatus.NOT_OBSERVED
    assert report.strict_mrr.value is None


def test_aggregate_reports_complete_query_population_classes() -> None:
    qi = _qinput("q", (_rc(1, "M-01"),), (_j("q", "M-01", RelevanceLabel.IRRELEVANT),), frozenset({"M-01"}), frozenset({"M-01"}))
    result = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    report = aggregate_query_metrics((result,))
    assert report.strict_confirmed_no_positive_count == 1
    assert report.strict_known_positive_count == 0
    assert report.population_counts[f"strict:{QueryPopulationClass.CONFIRMED_NO_POSITIVE.value}"] == 1
    assert report.population_counts[f"broad:{QueryPopulationClass.CONFIRMED_NO_POSITIVE.value}"] == 1


def test_query_input_commitment_binds_arm_identity() -> None:
    base = _qinput("q", (), (), frozenset({"M-01"}), frozenset({"M-01"}))
    other = replace(base, arm_identity=ArmIdentity("synthetic-other", "VIDEO", "VIDEO_WINDOW", "fixture-route.v1", "gen.v1", "space.v1"))
    assert base.input_commitment != other.input_commitment


def test_query_and_report_commitments_bind_content_order_and_arm() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    a_in = _qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g, p)
    b_in = _qinput("qb", (), (_j("qb", "M-01", RelevanceLabel.STRICT),), g, p)
    a = compute_query_metrics(a_in, policy=_policy(), expected_input_commitment=a_in.input_commitment)
    b = compute_query_metrics(b_in, policy=_policy(), expected_input_commitment=b_in.input_commitment)
    root = query_metrics_result_commitment(a)
    assert verify_query_metrics_result(a, expected_commitment=root)
    assert not verify_query_metrics_result(replace(a, emitted_candidate_count=0), expected_commitment=root)
    report = aggregate_query_metrics((a, b))
    reordered = aggregate_query_metrics((b, a))
    assert report.report_commitment != reordered.report_commitment
    different_arm = replace(a, comparison_scope=replace(a.comparison_scope, arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route.v1", "generation.v1", "space.v1")))
    with pytest.raises(ValueError, match="incompatible metric scopes"):
        aggregate_query_metrics((a, different_arm))
    assert report.shared_scope_projection["gallery_universe_digest"] == a.comparison_scope.gallery_universe_digest
    assert dict(report.arm_identity_projection) == a.comparison_scope.arm_identity.projection()
    assert not verify_aggregate_report(
        replace(report, shared_scope_projection={**report.shared_scope_projection, "partition_commitment": "tampered"}),
        expected_commitment=report.report_commitment,
    )


def _authority_metric_inputs() -> tuple[MetricAuthorityBinding, tuple[QueryMetricInput, ...]]:
    binding, per_query_judgments = _verified_multi_query_binding()
    gallery = frozenset(binding.primary_metric_universe.gallery_movement_instance_ids)
    inputs = []
    for index, (qid, judgments) in enumerate(per_query_judgments):
        pool = frozenset(binding.verified_judgment_authorities[index].pool.eligible_movement_instance_ids)
        base = _qinput(qid, (_rc(1, next(iter(pool))),), judgments, gallery, pool,
            case_id=f"case-{qid}", manifest_id=f"manifest-{qid}")
        metric_input = replace(base, schema_version="vip.eval.metric_input.v3",
            rank_prefix_support=RankPrefixSupport(1, 1, "4" * 64), eligible_universe_digest="4" * 64,
            evaluation_id="eval-authority", judgment_manifest_id=f"manifest-{qid}",
            authority_binding=binding, **_scope_authority_kwargs(base))
        inputs.append(metric_input)
    return binding, tuple(inputs)


def test_authority_bound_aggregate_accepts_distinct_query_authorities_and_enforces_order() -> None:
    _, metric_inputs = _authority_metric_inputs()
    query_ids = tuple(qi.query_id for qi in metric_inputs)
    results = []
    for metric_input in metric_inputs:
        result = compute_query_metrics(metric_input, policy=_policy(), expected_input_commitment=metric_input.input_commitment)
        results.append(result)
    report = aggregate_query_metrics(tuple(results))
    assert report.total_queries == 2
    assert len(report.ordered_query_commitments) == 2
    with pytest.raises(ValueError, match="ordered primary query population"):
        aggregate_query_metrics(tuple(reversed(results)))
    with pytest.raises(ValueError, match="ordered primary query population"):
        aggregate_query_metrics(tuple(results[:1]))


def test_authority_binding_rejects_forged_universe_even_with_copied_roots() -> None:
    binding, inputs = _authority_metric_inputs()
    forged = replace(binding.primary_metric_universe, query_movement_instance_ids=("forged-movement",))
    with pytest.raises(ValueError, match="freshly derived universe"):
        replace(inputs[0], authority_binding=replace(binding, primary_metric_universe=forged))


@pytest.mark.parametrize("field", ["partition", "annotation", "judgment"])
def test_authority_binding_rejects_independent_root_substitution(field: str) -> None:
    binding, inputs = _authority_metric_inputs()
    if field == "partition":
        changed = replace(binding, expected_partition_commitment="f" * 64)
    elif field == "annotation":
        changed = replace(binding, expected_annotation_commitment="f" * 64)
    else:
        roots = list(binding.judgment_expected_commitments)
        roots[0] = (roots[0][0], "f" * 64)
        changed = replace(binding, judgment_expected_commitments=tuple(roots))
    with pytest.raises(ValueError):
        replace(inputs[0], authority_binding=changed)


@pytest.mark.parametrize("mutation", ["judgment", "pool"])
def test_authority_binding_rejects_judgment_or_pool_substitution_with_copied_roots(mutation: str) -> None:
    binding, inputs = _authority_metric_inputs()
    authorities = list(binding.verified_judgment_authorities)
    current = authorities[0]
    if mutation == "judgment":
        substituted_record = replace(current.records[0], relevance=RelevanceLabel.IRRELEVANT)
        authorities[0] = replace(current, records=(substituted_record,))
    else:
        other_gallery_member = next(mid for mid in binding.primary_metric_universe.gallery_movement_instance_ids
            if mid not in current.pool.eligible_movement_instance_ids)
        authorities[0] = replace(current, pool=replace(current.pool,
            eligible_movement_instance_ids=(other_gallery_member,)))
    changed = replace(binding, verified_judgment_authorities=tuple(authorities))
    with pytest.raises(ValueError, match="failed independent verification"):
        replace(inputs[0], authority_binding=changed)


def test_authority_bound_aggregate_rejects_component_scope_tampering() -> None:
    _, inputs = _authority_metric_inputs()
    results = [compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
        for qi in inputs]
    tampered = replace(results[0], comparison_scope=replace(
        results[0].comparison_scope, component_leakage_assignment_commitment="f" * 64))
    with pytest.raises(ValueError, match="verified authority content"):
        aggregate_query_metrics((tampered, results[1]))


def test_authority_binding_rejects_incompatible_derived_gallery() -> None:
    _, inputs = _authority_metric_inputs()
    qi = inputs[0]
    with pytest.raises(ValueError):
        replace(qi, gallery_universe=frozenset({"unrelated-gallery"}))


def test_paired_arms_match_complete_shared_scope_and_keep_distinct_arm_identity() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    arm_a_identity = ArmIdentity("text-point", "TEXT", "POINT", "route-a.v1", "gen-a", "space-a")
    arm_b_identity = ArmIdentity("image-point", "IMAGE", "POINT", "route-b.v1", "gen-b", "space-b")
    input_a = replace(
        _qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), gallery, pool, case_id="case"),
        arm_identity=arm_a_identity,
    )
    input_b = replace(
        _qinput("qb", (), (_j("qb", "M-01", RelevanceLabel.STRICT),), gallery, pool, case_id="case"),
        arm_identity=arm_b_identity,
    )
    result_a = compute_query_metrics(input_a, policy=_policy(), expected_input_commitment=input_a.input_commitment)
    result_b = compute_query_metrics(input_b, policy=_policy(), expected_input_commitment=input_b.input_commitment)
    pair = PairedComparisonCase("case", "component", result_a, result_b)
    assert pair.arm_a.comparison_scope.arm_identity == arm_a_identity
    assert pair.arm_b.comparison_scope.arm_identity == arm_b_identity
    assert pair.arm_a.comparison_scope.shared_projection() == pair.arm_b.comparison_scope.shared_projection()


# --- T3-05 & T3-06: Aggregate, paired comparison, and group-aware bootstrap ---


def test_mrr_is_aggregate_of_eligible_query_reciprocal_ranks() -> None:
    g = frozenset({"M-01", "M-02"})
    p = frozenset({"M-01", "M-02"})
    r1 = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.STRICT),), g, p))
    r2 = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("q2", (_rc(1, "M-02"), _rc(2, "M-01")), (_j("q2", "M-01", RelevanceLabel.STRICT), _j("q2", "M-02", RelevanceLabel.IRRELEVANT)), g, p))
    agg = aggregate_query_metrics((r1, r2))
    assert agg.strict_mrr.value == pytest.approx(0.75)


def test_paired_comparison_and_bootstrap_with_component_resampling() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    cases = []
    for i in range(4):
        cid = f"case-{i}"
        arm_a = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput(f"qa-{i}", (_rc(1, "M-01"),), (_j(f"qa-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid))
        arm_b = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput(f"qb-{i}", (), (_j(f"qb-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid))
        cases.append(PairedComparisonCase(evaluation_case_id=cid, component_id=f"comp-{i}", arm_a=arm_a, arm_b=arm_b))

    paired = compute_paired_comparison(tuple(cases))
    assert paired.mean_strict_rr_delta.value == pytest.approx(1.0)

    boot = bootstrap_paired_components(
        tuple(cases),
        config=BootstrapConfig(num_resamples=100, seed=42, min_independent_components=4),
    )
    assert boot.ci_low.status == ObservationStatus.OBSERVED
    assert boot.ci_low.value == pytest.approx(1.0)
    assert boot.ci_high.value == pytest.approx(1.0)

    boot_insuff = bootstrap_paired_components(
        tuple(cases[:2]),
        config=BootstrapConfig(num_resamples=100, seed=42, min_independent_components=4),
    )
    assert boot_insuff.ci_low.status == ObservationStatus.NOT_OBSERVED


def test_verify_metric_input_commitment_recomputes_content() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.STRICT),), g, p)
    assert verify_metric_input_commitment(qi, expected_commitment=qi.input_commitment)
    assert not verify_metric_input_commitment(qi, expected_commitment="0" * 64)


# --- Task 079 Behavior-Specific RED Reproduction Tests (F79-01..F79-06) ---


def test_explicit_unknown_does_not_establish_complete_gallery() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01", "M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"), _rc(2, "M-02")),
        (_j("q1", "M-01", RelevanceLabel.STRICT), _j("q1", "M-02", RelevanceLabel.UNKNOWN)),
        gallery,
        pool,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_exhaustive_recall_at[10].status == ObservationStatus.NOT_OBSERVED


def test_judgment_outside_frozen_pool_is_refused() -> None:
    gallery = frozenset({"M-01", "M-02"})
    pool = frozenset({"M-01"})
    with pytest.raises(ValueError, match="frozen_judgment_pool"):
        _qinput(
            "q1",
            (_rc(1, "M-01"),),
            (_j("q1", "M-01", RelevanceLabel.STRICT), _j("q1", "M-02", RelevanceLabel.STRICT)),
            gallery,
            pool,
        )


def test_calculation_rejects_policy_mismatch() -> None:
    gallery = frozenset({"M-01"})
    pool = frozenset({"M-01"})
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.STRICT),), gallery, pool)
    with pytest.raises(ValueError, match="policy"):
        compute_query_metrics(qi, policy=_policy(k_values=(1, 3, 5)), expected_input_commitment=qi.input_commitment)


def test_paired_comparison_refuses_different_gallery_universes() -> None:
    g1 = frozenset({"M-01"})
    g2 = frozenset({"M-01", "M-02"})
    p1 = frozenset({"M-01"})
    r1 = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g1, p1, case_id="c1"))
    r2 = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("qb", (_rc(1, "M-01"),), (_j("qb", "M-01", RelevanceLabel.STRICT),), g2, p1, case_id="c1"))
    with pytest.raises(ValueError, match="gallery"):
        PairedComparisonCase(evaluation_case_id="c1", component_id="comp-1", arm_a=r1, arm_b=r2)


def test_metric_commitment_changes_on_policy_k_values_mutation() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    qi1 = QueryMetricInput(
        evaluation_case_id="c1",
        query_id="q1",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        annotation_version="ann.v1",
        judgment_manifest_id="man-1",
        gallery_universe=g,
        frozen_judgment_pool=p,
        judgments=(_j("q1", "M-01", RelevanceLabel.STRICT),),
        submitted_ranking=(_rc(1, "M-01"),),
        execution_status=RetrievalExecutionStatus.SUCCESS,
        declared_ranking_depth=10,
        policy=_policy(k_values=(1, 5, 10)),
    )
    qi2 = QueryMetricInput(
        evaluation_case_id="c1",
        query_id="q1",
        track=JudgmentTrack.TRACK_E_EXPLORATORY,
        evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
        annotation_version="ann.v1",
        judgment_manifest_id="man-1",
        gallery_universe=g,
        frozen_judgment_pool=p,
        judgments=(_j("q1", "M-01", RelevanceLabel.STRICT),),
        submitted_ranking=(_rc(1, "M-01"),),
        execution_status=RetrievalExecutionStatus.SUCCESS,
        declared_ranking_depth=10,
        policy=_policy(k_values=(1, 3, 10)),
    )
    assert qi1.input_commitment != qi2.input_commitment


def test_metric_engine_refuses_real_evaluation_domain() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    with pytest.raises(ValueError, match="SYNTHETIC_CONTRACT_VERIFICATION"):
        QueryMetricInput(
            evaluation_case_id="c1",
            query_id="q1",
            track=JudgmentTrack.TRACK_E_EXPLORATORY,
            evaluation_domain=EvaluationDomain.REAL_EVALUATION_AUTHORIZED,
            annotation_version="ann.v1",
            judgment_manifest_id="man-1",
            gallery_universe=g,
            frozen_judgment_pool=p,
            judgments=(),
            submitted_ranking=(),
            execution_status=RetrievalExecutionStatus.SUCCESS,
            declared_ranking_depth=10,
            policy=_policy(),
        )


def test_truncated_ranking_does_not_establish_unavailable_cutoff_metrics() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"),),
        (_j("q1", "M-01", RelevanceLabel.STRICT),),
        g,
        p,
        status=RetrievalExecutionStatus.SUCCESS_TRUNCATED,
        declared_depth=1,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[1].value == pytest.approx(1.0)
    assert res.strict_precision_at[5].status == ObservationStatus.NOT_OBSERVED
    assert res.strict_precision_at[10].status == ObservationStatus.NOT_OBSERVED


def test_metric_engine_refuses_stale_expected_commitment() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.STRICT),), g, p)
    with pytest.raises(ValueError, match="commitment"):
        compute_query_metrics(qi, policy=_policy(), expected_input_commitment="0" * 64)


def test_bootstrap_preserves_query_weighted_estimand_on_unequal_components() -> None:
    # Component A: 3 paired deltas (+1 each); Component B: 1 paired delta (-1)
    # Query-weighted observed mean = (1 + 1 + 1 - 1) / 4 = 0.5
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    cases = []
    for i in range(3):
        cid = f"case-a-{i}"
        arm_a = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput(f"qa-{i}", (_rc(1, "M-01"),), (_j(f"qa-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid))
        arm_b = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput(f"qb-{i}", (), (_j(f"qb-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid))
        cases.append(PairedComparisonCase(evaluation_case_id=cid, component_id="comp-A", arm_a=arm_a, arm_b=arm_b))
    arm_a_b = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("qa-b", (), (_j("qa-b", "M-01", RelevanceLabel.STRICT),), g, p, case_id="case-b-0"))
    arm_b_b = (lambda _qi: compute_query_metrics(_qi, policy=_policy(), expected_input_commitment=_qi.input_commitment))(_qinput("qb-b", (_rc(1, "M-01"),), (_j("qb-b", "M-01", RelevanceLabel.STRICT),), g, p, case_id="case-b-0"))
    cases.append(PairedComparisonCase(evaluation_case_id="case-b-0", component_id="comp-B", arm_a=arm_a_b, arm_b=arm_b_b))

    paired = compute_paired_comparison(tuple(cases))
    assert paired.mean_strict_rr_delta.value == pytest.approx(0.5)

    boot = bootstrap_paired_components(
        tuple(cases),
        config=BootstrapConfig(num_resamples=200, seed=7, min_independent_components=2),
    )
    assert boot.ci_low.status == ObservationStatus.OBSERVED
    assert boot.ci_low.value <= 0.5 <= boot.ci_high.value


def test_paired_uncertainty_requires_matching_case_component_and_scope() -> None:
    g = frozenset({"M-01"}); p = g
    a = _qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g, p, case_id="case")
    b = _qinput("qb", (), (_j("qb", "M-01", RelevanceLabel.STRICT),), g, p, case_id="case")
    ra = compute_query_metrics(a, policy=_policy(), expected_input_commitment=a.input_commitment)
    rb = compute_query_metrics(b, policy=_policy(), expected_input_commitment=b.input_commitment)
    with pytest.raises(ValueError, match="complete comparison scope"):
        PairedComparisonCase("case", "component-1", ra, replace(rb, comparison_scope=replace(rb.comparison_scope, evaluation_id="other")))
    with pytest.raises(ValueError, match="component"):
        PairedComparisonCase("case", "", ra, rb)


def test_bootstrap_uses_shared_component_draws_and_query_weighted_estimand() -> None:
    g = frozenset({"M-01"}); cases = []
    for cid, comp, a_hits, b_hits in (("a1", "A", True, False), ("a2", "A", True, False), ("a3", "A", True, False), ("b1", "B", False, True)):
        ja = _j(f"qa-{cid}", "M-01", RelevanceLabel.STRICT); jb = _j(f"qb-{cid}", "M-01", RelevanceLabel.STRICT)
        ia = _qinput(f"qa-{cid}", (_rc(1, "M-01"),) if a_hits else (), (ja,), g, g, case_id=cid)
        ib = _qinput(f"qb-{cid}", (_rc(1, "M-01"),) if b_hits else (), (jb,), g, g, case_id=cid)
        cases.append(PairedComparisonCase(cid, comp, compute_query_metrics(ia, policy=_policy(), expected_input_commitment=ia.input_commitment), compute_query_metrics(ib, policy=_policy(), expected_input_commitment=ib.input_commitment)))
    config = BootstrapConfig(num_resamples=100, seed=41, min_independent_components=2)
    first = bootstrap_paired_components(tuple(cases), config=config)
    second = bootstrap_paired_components(tuple(cases), config=config)
    assert first.metric_summaries["strict_rr"].eligible_case_ids == ("a1", "a2", "a3", "b1")
    assert first.ci_low.status == ObservationStatus.OBSERVED
    assert first.report_commitment == second.report_commitment


def test_insufficient_components_reports_typed_not_observed_reason() -> None:
    # Reuse the established four-component fixture with a higher bound threshold.
    g = frozenset({"M-01"}); p = g; cases = []
    for i in range(2):
        cid = f"small-{i}"
        a = _qinput(f"qa-{i}", (_rc(1, "M-01"),), (_j(f"qa-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid)
        b = _qinput(f"qb-{i}", (), (_j(f"qb-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid)
        cases.append(PairedComparisonCase(cid, f"component-{i}", compute_query_metrics(a, policy=_policy(), expected_input_commitment=a.input_commitment), compute_query_metrics(b, policy=_policy(), expected_input_commitment=b.input_commitment)))
    report = bootstrap_paired_components(tuple(cases), config=BootstrapConfig(min_independent_components=3))
    assert report.ci_low.status == ObservationStatus.NOT_OBSERVED
    assert report.unobserved_reason == "INSUFFICIENT_INDEPENDENT_COMPONENTS"


def test_bootstrap_authority_is_precommitted_before_results() -> None:
    from vip_fvs.eval_metrics import BootstrapAuthority
    with pytest.raises(ValueError, match="precommitted"):
        BootstrapAuthority(population_commitment="0" * 64, metric_policy_commitments=(), nominal_partition_scope="PRIMARY", confidence_level=0.95, seed=1, num_resamples=10, estimand="query_weighted_paired_mean_delta", min_independent_components=2)
    g = frozenset({"M-01"})
    inputs = [_qinput("qa", (_rc(1, "M-01"),), (_j("qa", "M-01", RelevanceLabel.STRICT),), g, g, case_id="bound"),
              _qinput("qb", (), (_j("qb", "M-01", RelevanceLabel.STRICT),), g, g, case_id="bound")]
    results = [compute_query_metrics(q, policy=_policy(), expected_input_commitment=q.input_commitment) for q in inputs]
    scope = results[0].comparison_scope
    kwargs = dict(population_commitment=digest_json(scope.population_projection()),
        metric_policy_commitments=(("broad_rr", scope.policy_digest), ("strict_rr", scope.policy_digest)),
        nominal_partition_scope=scope.partition_class, confidence_level=0.95, seed=2, num_resamples=20,
        estimand="query_weighted_paired_mean_delta", min_independent_components=1)
    authority = BootstrapAuthority(**kwargs)
    config = BootstrapConfig(num_resamples=20, seed=2, min_independent_components=1, authority=authority)
    pair = (PairedComparisonCase("bound", "component", *results),)
    report = bootstrap_paired_components(pair, config=config)
    assert report.authority_commitment == authority.commitment
    mismatched = BootstrapAuthority(**{**kwargs, "population_commitment": "f" * 64})
    with pytest.raises(ValueError, match="precommitted bootstrap authority"):
        bootstrap_paired_components(pair, config=BootstrapConfig(num_resamples=20, seed=2, min_independent_components=1, authority=mismatched))


def test_minimum_components_applies_per_metric_eligible_paired_population() -> None:
    g = frozenset({"M-01", "M-02"}); cases = []
    for i in range(3):
        cid = f"metric-{i}"
        label = RelevanceLabel.STRICT if i < 2 else RelevanceLabel.BROAD_ONLY
        ja = (_j(f"qa-{i}", "M-01", label), _j(f"qa-{i}", "M-02", RelevanceLabel.STRICT))
        jb = (_j(f"qb-{i}", "M-01", label), _j(f"qb-{i}", "M-02", RelevanceLabel.STRICT))
        ia = _qinput(f"qa-{i}", (_rc(1, "M-02"),), ja, g, g, case_id=cid)
        ib = _qinput(f"qb-{i}", (), jb, g, g, case_id=cid)
        cases.append(PairedComparisonCase(cid, f"component-{i}", compute_query_metrics(ia, policy=_policy(), expected_input_commitment=ia.input_commitment), compute_query_metrics(ib, policy=_policy(), expected_input_commitment=ib.input_commitment)))
    report = bootstrap_paired_components(tuple(cases), config=BootstrapConfig(min_independent_components=3))
    assert report.metric_summaries["strict_rr"].independent_component_count == 3
    assert report.metric_summaries["broad_rr"].independent_component_count == 3


def test_bootstrap_preserves_sampled_component_multiplicity_and_query_weighting() -> None:
    import random
    g = frozenset({"M-01"}); cases = []
    for i in range(3):
        cid = f"multi-a-{i}"
        ia = _qinput(f"qa-{i}", (_rc(1, "M-01"),), (_j(f"qa-{i}", "M-01", RelevanceLabel.STRICT),), g, g, case_id=cid)
        ib = _qinput(f"qb-{i}", (), (_j(f"qb-{i}", "M-01", RelevanceLabel.STRICT),), g, g, case_id=cid)
        cases.append(PairedComparisonCase(cid, "A", compute_query_metrics(ia, policy=_policy(), expected_input_commitment=ia.input_commitment), compute_query_metrics(ib, policy=_policy(), expected_input_commitment=ib.input_commitment)))
    cid = "multi-b"
    ia = _qinput("qa-b", (), (_j("qa-b", "M-01", RelevanceLabel.STRICT),), g, g, case_id=cid)
    ib = _qinput("qb-b", (_rc(1, "M-01"),), (_j("qb-b", "M-01", RelevanceLabel.STRICT),), g, g, case_id=cid)
    cases.append(PairedComparisonCase(cid, "B", compute_query_metrics(ia, policy=_policy(), expected_input_commitment=ia.input_commitment), compute_query_metrics(ib, policy=_policy(), expected_input_commitment=ib.input_commitment)))
    config = BootstrapConfig(num_resamples=80, seed=13, min_independent_components=2)
    report = bootstrap_paired_components(tuple(cases), config=config)
    rng = random.Random(config.seed)
    expected = []
    for _ in range(config.num_resamples):
        sampled = [("A", "B")[rng.randrange(2)] for _ in range(2)]
        sampled_values = [value for component in sampled for value in ([1.0] * 3 if component == "A" else [-1.0])]
        expected.append(sum(sampled_values) / len(sampled_values))
    assert report.bootstrap_means == tuple(sorted(expected))
    assert 1.0 in report.bootstrap_means  # A drawn twice retains both occurrences and all its queries.


def test_paired_report_does_not_substitute_nominal_partition_population() -> None:
    g = frozenset({"M-01"}); p = g; cases = []
    for i in range(2):
        cid = f"partial-{i}"
        a = _qinput(f"qa-{i}", (_rc(1, "M-01"),), (_j(f"qa-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid)
        b = _qinput(f"qb-{i}", (), (_j(f"qb-{i}", "M-01", RelevanceLabel.STRICT),), g, p, case_id=cid)
        ra = compute_query_metrics(a, policy=_policy(), expected_input_commitment=a.input_commitment)
        rb = compute_query_metrics(b, policy=_policy(), expected_input_commitment=b.input_commitment)
        cases.append(PairedComparisonCase(cid, f"component-{i}", ra, rb))
    cid = "partial-unobserved"
    a = _qinput("qa-u", (), (_j("qa-u", "M-01", RelevanceLabel.IRRELEVANT),), g, p, case_id=cid)
    b = _qinput("qb-u", (), (_j("qb-u", "M-01", RelevanceLabel.IRRELEVANT),), g, p, case_id=cid)
    cases.append(PairedComparisonCase(cid, "component-u", compute_query_metrics(a, policy=_policy(), expected_input_commitment=a.input_commitment), compute_query_metrics(b, policy=_policy(), expected_input_commitment=b.input_commitment)))
    report = compute_paired_comparison(tuple(cases))
    assert report.observed_case_count == 2
    assert report.nominal_case_count == 3
    assert report.eligible_case_ids == ("partial-0", "partial-1")
    assert report.excluded_case_ids == ("partial-unobserved",)


def _authority_paired_cases(*, unavailable: tuple[int, ...] = ()) -> tuple[MetricAuthorityBinding, tuple[PairedComparisonCase, ...]]:
    binding, inputs = _authority_metric_inputs()
    components = binding.verified_partition.manifest.asset_to_component
    cases = []
    policy = replace(_policy(), rr_cutoff=1)
    for i, qi in enumerate(inputs):
        arm_a_input = replace(qi, policy=policy, arm_identity=ArmIdentity("text-point", "TEXT", "POINT", "route-a", "gen-a", "space-a"))
        arm_b_input = replace(qi, policy=policy, arm_identity=ArmIdentity("image-point", "IMAGE", "POINT", "route-b", "gen-b", "space-b"))
        if i in unavailable:
            arm_a_input = replace(arm_a_input, execution_status=RetrievalExecutionStatus.FAILED, submitted_ranking=(), rank_prefix_support=RankPrefixSupport(0, 0, "4" * 64))
            arm_b_input = replace(arm_b_input, execution_status=RetrievalExecutionStatus.FAILED, submitted_ranking=(), rank_prefix_support=RankPrefixSupport(0, 0, "4" * 64))
        a = compute_query_metrics(arm_a_input, policy=policy, expected_input_commitment=arm_a_input.input_commitment)
        b = compute_query_metrics(arm_b_input, policy=policy, expected_input_commitment=arm_b_input.input_commitment)
        cases.append(PairedComparisonCase(a.evaluation_case_id, components[qi.query_id], a, b,
            query_metrics_result_commitment(a), query_metrics_result_commitment(b)))
    return binding, tuple(cases)


def _authority_bootstrap_config(cases: tuple[PairedComparisonCase, ...], *, minimum: int) -> BootstrapConfig:
    from vip_fvs.eval_metrics import BootstrapAuthority

    scope = cases[0].arm_a.comparison_scope
    authority = BootstrapAuthority(
        population_commitment=digest_json(scope.population_projection()),
        metric_policy_commitments=(("broad_rr", scope.policy_digest), ("strict_rr", scope.policy_digest)),
        nominal_partition_scope=scope.partition_class,
        confidence_level=0.95, seed=0, num_resamples=1000,
        estimand="query_weighted_paired_mean_delta", min_independent_components=minimum,
    )
    return BootstrapConfig(min_independent_components=minimum, authority=authority)


def test_paired_authority_rejects_nonempty_forged_component_id() -> None:
    _, cases = _authority_paired_cases()
    forged = replace(cases[0], component_id="forged-but-nonempty")
    candidate = (forged, *cases[1:])
    with pytest.raises(ValueError, match="verified component assignment"):
        compute_paired_comparison(candidate)


def test_paired_authority_component_substitution_cannot_inflate_independence() -> None:
    _, cases = _authority_paired_cases()
    substituted = tuple(replace(case, component_id=f"fake-{i}") for i, case in enumerate(cases))
    with pytest.raises(ValueError, match="verified component assignment"):
        bootstrap_paired_components(substituted, config=_authority_bootstrap_config(substituted, minimum=1))


def test_paired_authority_rejects_strict_subset() -> None:
    _, cases = _authority_paired_cases()
    with pytest.raises(ValueError, match="complete ordered evaluation population"):
        compute_paired_comparison(cases[:1])


@pytest.mark.parametrize("mutation", ["reorder", "duplicate", "substitute"])
def test_paired_authority_rejects_population_order_duplicates_and_substitutions(mutation: str) -> None:
    _, cases = _authority_paired_cases()
    if mutation == "reorder":
        candidate = tuple(reversed(cases))
    elif mutation == "duplicate":
        candidate = (cases[0], cases[0])
    else:
        with pytest.raises(ValueError, match="evaluation_case_id"):
            replace(cases[0], evaluation_case_id="substituted-case")
        return
    with pytest.raises(ValueError, match="complete ordered evaluation population"):
        bootstrap_paired_components(candidate, config=_authority_bootstrap_config(candidate, minimum=1))


def test_paired_authority_rejects_mismatched_query_judgment_or_pool_authority() -> None:
    _, cases = _authority_paired_cases()
    second_a = cases[1].arm_a
    changed_scope = replace(second_a.comparison_scope, judgment_content_commitment="f" * 64)
    second_b = cases[1].arm_b
    changed_b_scope = replace(second_b.comparison_scope, judgment_content_commitment="f" * 64)
    arm_a = replace(second_a, comparison_scope=changed_scope)
    arm_b = replace(second_b, comparison_scope=changed_b_scope)
    object.__setattr__(arm_a, "result_integrity_commitment", query_metrics_result_commitment(arm_a))
    object.__setattr__(arm_b, "result_integrity_commitment", query_metrics_result_commitment(arm_b))
    altered = replace(cases[1], arm_a=arm_a, arm_b=arm_b,
        arm_a_expected_commitment=query_metrics_result_commitment(arm_a),
        arm_b_expected_commitment=query_metrics_result_commitment(arm_b))
    with pytest.raises(ValueError, match="verified judgment/pool authority"):
        compute_paired_comparison((cases[0], altered))


def test_paired_authority_full_population_retains_unavailable_observations() -> None:
    _, cases = _authority_paired_cases(unavailable=(1,))
    report = compute_paired_comparison(cases)
    assert report.nominal_case_count == len(cases)
    assert report.nominal_case_count == len(cases)
    assert report.excluded_case_ids == tuple(case.evaluation_case_id for case in cases if case.evaluation_case_id == cases[1].evaluation_case_id)
    assert report.exclusion_reasons == ((cases[1].evaluation_case_id, "EXECUTION_UNAVAILABLE"),)


def test_paired_authority_metric_eligible_components_are_thresholded_separately() -> None:
    _, cases = _authority_paired_cases()
    # Make the last query unavailable only for broad RR in both arms. The strict
    # and broad metrics therefore have different actual component populations.
    last = cases[-1]
    no_broad = MetricValue(ObservationStatus.NOT_OBSERVED, None)
    arm_a = replace(last.arm_a, broad_rr=no_broad)
    arm_b = replace(last.arm_b, broad_rr=no_broad)
    object.__setattr__(arm_a, "result_integrity_commitment", query_metrics_result_commitment(arm_a))
    object.__setattr__(arm_b, "result_integrity_commitment", query_metrics_result_commitment(arm_b))
    adjusted = replace(last, arm_a=arm_a, arm_b=arm_b,
        arm_a_expected_commitment=query_metrics_result_commitment(arm_a),
        arm_b_expected_commitment=query_metrics_result_commitment(arm_b))
    cases = (*cases[:-1], adjusted)
    result = bootstrap_paired_components(cases, config=_authority_bootstrap_config(cases, minimum=2))
    strict = result.metric_summaries["strict_rr"]
    broad = result.metric_summaries["broad_rr"]
    assert strict.independent_component_count == len(cases)
    assert broad.independent_component_count == len(cases) - 1
    assert strict.unobserved_reason is None
    assert broad.unobserved_reason == "INSUFFICIENT_INDEPENDENT_COMPONENTS"
    assert broad.exclusion_reasons == ((cases[-1].evaluation_case_id, "METRIC_NOT_OBSERVED"),)


def _strip_evidence_result(result):
    from vip_fvs.eval_metrics import MetricInputContract

    scope = replace(result.comparison_scope,
        evaluation_id="", partition_manifest_id="", partition_commitment="",
        annotation_identity_schema="", annotation_commitment="", query_population_commitment="",
        ordered_query_ids=(), ordered_gallery_ids=(), ordered_pool_membership=(),
        judgment_manifest_schema="", judgment_content_commitment="",
        component_leakage_assignment_commitment="")
    downgraded = replace(result)
    object.__setattr__(downgraded, "authority_binding", None)
    object.__setattr__(downgraded, "authority_binding_required", False)
    object.__setattr__(downgraded, "input_contract", MetricInputContract.LEGACY_SYNTHETIC)
    object.__setattr__(downgraded, "comparison_scope", scope)
    return downgraded


def _corrupt_pair_after_construction(case, arm_a, arm_b):
    corrupted = object.__new__(PairedComparisonCase)
    for name in ("evaluation_case_id", "component_id", "arm_a_expected_commitment", "arm_b_expected_commitment"):
        object.__setattr__(corrupted, name, getattr(case, name))
    object.__setattr__(corrupted, "arm_a", arm_a)
    object.__setattr__(corrupted, "arm_b", arm_b)
    return corrupted


def test_r141_paired_comparison_rejects_authority_stripping() -> None:
    _, cases = _authority_paired_cases()
    stripped = tuple(_corrupt_pair_after_construction(case, _strip_evidence_result(case.arm_a), _strip_evidence_result(case.arm_b)) for case in cases)
    with pytest.raises(ValueError, match="classification|input schema|authority"):
        compute_paired_comparison(stripped)


def test_r141_bootstrap_rejects_authority_stripping() -> None:
    _, cases = _authority_paired_cases()
    stripped = tuple(_corrupt_pair_after_construction(case, _strip_evidence_result(case.arm_a), _strip_evidence_result(case.arm_b)) for case in cases)
    with pytest.raises(ValueError, match="classification|input schema|authority"):
        bootstrap_paired_components(stripped, config=BootstrapConfig())


def test_r141_aggregate_rejects_authority_downgrade() -> None:
    _, cases = _authority_paired_cases()
    stripped = tuple(_strip_evidence_result(case.arm_a) for case in cases)
    with pytest.raises(ValueError, match="classification|input schema|authority"):
        aggregate_query_metrics(stripped)


def test_r141_aggregate_rejects_mixed_input_contracts() -> None:
    _, cases = _authority_paired_cases()
    legacy_input = _qinput("legacy-q", (_rc(1, "M-01"),), (_j("legacy-q", "M-01", RelevanceLabel.STRICT),), frozenset({"M-01"}), frozenset({"M-01"}))
    legacy = compute_query_metrics(legacy_input, policy=_policy(), expected_input_commitment=legacy_input.input_commitment)
    with pytest.raises(ValueError, match="mix legacy and evidence-qualified"):
        aggregate_query_metrics((legacy, cases[0].arm_a))


@pytest.mark.parametrize("field,value", [
    ("ordered_gallery_ids", ("forged-gallery",)),
    ("partition_manifest_id", "forged-partition"),
    ("case_relevance_digest", "f" * 64),
    ("frozen_pool_digest", "e" * 64),
    ("ordered_pool_membership", ("forged-pool-member",)),
])
def test_r141_identically_tampered_arm_scope_rejected(field: str, value) -> None:
    _, cases = _authority_paired_cases()
    case = cases[0]
    scope_a = replace(case.arm_a.comparison_scope, **{field: value})
    scope_b = replace(case.arm_b.comparison_scope, **{field: value})
    arm_a = replace(case.arm_a, comparison_scope=scope_a)
    arm_b = replace(case.arm_b, comparison_scope=scope_b)
    object.__setattr__(arm_a, "result_integrity_commitment", query_metrics_result_commitment(arm_a))
    object.__setattr__(arm_b, "result_integrity_commitment", query_metrics_result_commitment(arm_b))
    altered = replace(case, arm_a=arm_a, arm_b=arm_b,
        arm_a_expected_commitment=query_metrics_result_commitment(arm_a),
        arm_b_expected_commitment=query_metrics_result_commitment(arm_b))
    with pytest.raises(ValueError, match="verified|authority"):
        compute_paired_comparison((altered, *cases[1:]))


def test_r141_arm_identity_must_remain_stable_across_population() -> None:
    _, cases = _authority_paired_cases()
    case = cases[1]
    identity = ArmIdentity("replacement-arm", "IMAGE", "POINT", "route-x", "gen-x", "space-x")
    changed_scope = replace(case.arm_b.comparison_scope, arm_identity=identity)
    changed = replace(case.arm_b, comparison_scope=changed_scope)
    object.__setattr__(changed, "result_integrity_commitment", query_metrics_result_commitment(changed))
    changed_case = replace(case, arm_b=changed, arm_b_expected_commitment=query_metrics_result_commitment(changed))
    with pytest.raises(ValueError, match="stable across the complete query population"):
        compute_paired_comparison((cases[0], changed_case))


def test_r141_pair_report_verifier_rejects_mutation_and_reordering() -> None:
    from vip_fvs.eval_metrics import verify_paired_comparison_report
    _, cases = _authority_paired_cases()
    report = compute_paired_comparison(cases)
    assert verify_paired_comparison_report(report, expected_commitment=report.report_commitment)
    assert not verify_paired_comparison_report(replace(report, mean_strict_rr_delta=MetricValue(ObservationStatus.OBSERVED, 9.0)), expected_commitment=report.report_commitment)
    assert not verify_paired_comparison_report(replace(report, input_commitments=tuple(reversed(report.input_commitments))), expected_commitment=report.report_commitment)
    records = list(report.paired_case_records)
    fields = list(records[0]); fields[4] = "substituted-arm"
    records[0] = tuple(fields)
    assert not verify_paired_comparison_report(replace(report, paired_case_records=tuple(records)), expected_commitment=report.report_commitment)


def test_r141_bootstrap_report_verifier_rejects_mutation_and_arm_substitution() -> None:
    from vip_fvs.eval_metrics import verify_bootstrap_uncertainty_report
    _, cases = _authority_paired_cases()
    report = bootstrap_paired_components(cases, config=_authority_bootstrap_config(cases, minimum=1))
    assert verify_bootstrap_uncertainty_report(report, expected_commitment=report.report_commitment)
    assert not verify_bootstrap_uncertainty_report(replace(report, ci_low=MetricValue(ObservationStatus.OBSERVED, -9.0)), expected_commitment=report.report_commitment)
    changed = replace(report, input_commitments=tuple(reversed(report.input_commitments)))
    assert not verify_bootstrap_uncertainty_report(changed, expected_commitment=report.report_commitment)
    records = list(report.paired_case_records)
    fields = list(records[0]); fields[5] = "substituted-arm"
    records[0] = tuple(fields)
    assert not verify_bootstrap_uncertainty_report(replace(report, paired_case_records=tuple(records)), expected_commitment=report.report_commitment)


# --- Task 080 T3 RED Reproduction (F80-01, F80-02) ---


def test_scoring_requires_mandatory_expected_commitment() -> None:
    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    qi = _qinput("q1", (_rc(1, "M-01"),), (_j("q1", "M-01", RelevanceLabel.STRICT),), g, p)
    with pytest.raises(TypeError):
        compute_query_metrics(qi, policy=_policy())  # type: ignore[call-arg]


def test_truncated_one_rank_negative_returns_not_observed_for_rr_and_ndcg() -> None:
    g = frozenset({"M-01", "M-02"})
    p = frozenset({"M-01", "M-02"})
    qi = _qinput(
        "q1",
        (_rc(1, "M-01"),),
        (_j("q1", "M-01", RelevanceLabel.IRRELEVANT), _j("q1", "M-02", RelevanceLabel.STRICT)),
        g,
        p,
        status=RetrievalExecutionStatus.SUCCESS_TRUNCATED,
        declared_depth=1,
    )
    res = compute_query_metrics(qi, policy=_policy(), expected_input_commitment=qi.input_commitment)
    assert res.strict_rr.status == ObservationStatus.NOT_OBSERVED
    assert res.pooled_ndcg_at_10.status == ObservationStatus.NOT_OBSERVED


# --- Ruling 119 T3.4: evidence-qualified result support and per-cutoff status ---

def _evidence_input(*, status, ranking, declared_depth=10, prefix=None, exhausted=False):
    from dataclasses import replace
    from vip_fvs.eval_metrics import RankPrefixSupport

    gallery = frozenset(f"M-{i:02d}" for i in range(1, 11))
    base = _qinput(
        "q1", ranking, (_j("q1", "M-01", RelevanceLabel.STRICT),), gallery,
        frozenset({"M-01"}), status=status, declared_depth=declared_depth,
    )
    universe_digest = digest_json(sorted(gallery))
    support = RankPrefixSupport(
        emitted_candidate_count=len(ranking), complete_prefix_length=prefix,
        eligible_universe_digest=universe_digest,
        exhaustion_verified=exhausted,
    )
    return replace(base, schema_version="vip.eval.metric_input.v3", rank_prefix_support=support, eligible_universe_digest=universe_digest, **_scope_authority_kwargs(base))


def test_declared_depth_does_not_establish_cutoff_support() -> None:
    qi = _evidence_input(status=RetrievalExecutionStatus.SUCCESS, ranking=(_rc(1, "M-01"),), declared_depth=10)
    res = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[1].status == ObservationStatus.NOT_OBSERVED
    assert res.strict_precision_at[5].status == ObservationStatus.NOT_OBSERVED


def test_supported_prefix_accepts_complete_k_prefix_or_proven_short_exhaustion() -> None:
    ranking = tuple(_rc(i, f"M-{i:02d}") for i in range(1, 6))
    qi = _evidence_input(status=RetrievalExecutionStatus.SUCCESS, ranking=ranking, prefix=5)
    res = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].status == ObservationStatus.OBSERVED
    short = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_EXHAUSTED, ranking=(_rc(1, "M-01"),), exhausted=True)
    short_res = compute_query_metrics(short, policy=short.policy, expected_input_commitment=short.input_commitment)
    assert short_res.strict_precision_at[5].status == ObservationStatus.OBSERVED


def test_status_enum_alone_does_not_prove_exhaustion() -> None:
    qi = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_EXHAUSTED, ranking=(_rc(1, "M-01"),))
    res = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert res.strict_precision_at[5].status == ObservationStatus.NOT_OBSERVED


def test_emitted_candidate_count_is_distinct_from_unique_movement_count() -> None:
    ranking = (_rc(1, "M-01"), _rc(2, "M-01"))
    qi = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_TRUNCATED, ranking=ranking, prefix=2)
    res = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert res.emitted_candidate_count == 2
    assert res.unique_movement_count == 1


@pytest.mark.parametrize("status", [RetrievalExecutionStatus.FAILED, RetrievalExecutionStatus.UNEXECUTED])
def test_result_status_cutoff_acceptance_matrix(status: RetrievalExecutionStatus) -> None:
    legacy = _qinput("q1", (), (_j("q1", "M-01", RelevanceLabel.STRICT),), frozenset({"M-01"}), frozenset({"M-01"}))
    legacy_result = compute_query_metrics(legacy, policy=legacy.policy, expected_input_commitment=legacy.input_commitment)
    assert legacy_result.strict_precision_at[1].value == 0.0
    empty = _evidence_input(status=RetrievalExecutionStatus.SUCCESS, ranking=())
    empty_result = compute_query_metrics(empty, policy=empty.policy, expected_input_commitment=empty.input_commitment)
    assert empty_result.strict_precision_at[1].status == ObservationStatus.NOT_OBSERVED
    exhausted = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_EXHAUSTED, ranking=(), exhausted=True)
    exhausted_result = compute_query_metrics(exhausted, policy=exhausted.policy, expected_input_commitment=exhausted.input_commitment)
    assert exhausted_result.strict_precision_at[1].status == ObservationStatus.OBSERVED
    failed = _evidence_input(status=status, ranking=(_rc(1, "M-01"),), prefix=1, exhausted=True)
    failed_result = compute_query_metrics(failed, policy=failed.policy, expected_input_commitment=failed.input_commitment)
    assert all(v.status == ObservationStatus.NOT_OBSERVED for v in failed_result.strict_precision_at.values())
    assert all(v.status == ObservationStatus.NOT_OBSERVED for v in failed_result.strict_pooled_recall_at.values())
    assert all(v.status == ObservationStatus.NOT_OBSERVED for v in failed_result.strict_exhaustive_recall_at.values())


def test_evidence_qualified_cutoff_requires_prefix_or_valid_short_exhaustion() -> None:
    full = _evidence_input(status=RetrievalExecutionStatus.SUCCESS, ranking=tuple(_rc(i, f"M-{i:02d}") for i in range(1, 6)), prefix=5)
    result = compute_query_metrics(full, policy=full.policy, expected_input_commitment=full.input_commitment)
    assert result.strict_precision_at[1].status == ObservationStatus.OBSERVED
    assert result.strict_precision_at[5].status == ObservationStatus.OBSERVED
    truncated = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_TRUNCATED, ranking=(_rc(1, "M-01"),), prefix=1)
    truncated_result = compute_query_metrics(truncated, policy=truncated.policy, expected_input_commitment=truncated.input_commitment)
    assert truncated_result.strict_precision_at[1].status == ObservationStatus.OBSERVED
    assert truncated_result.strict_precision_at[5].status == ObservationStatus.NOT_OBSERVED
    zero_prefix = _evidence_input(status=RetrievalExecutionStatus.SUCCESS_TRUNCATED, ranking=(), prefix=0)
    zero_result = compute_query_metrics(zero_prefix, policy=zero_prefix.policy, expected_input_commitment=zero_prefix.input_commitment)
    assert zero_result.strict_precision_at[1].status == ObservationStatus.NOT_OBSERVED


def test_success_response_alone_does_not_establish_prefix_completeness() -> None:
    qi = _evidence_input(status=RetrievalExecutionStatus.SUCCESS, ranking=(_rc(1, "M-01"),))
    result = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert result.strict_precision_at[1].status == ObservationStatus.NOT_OBSERVED
    from vip_fvs.eval_metrics import CutoffSupportReason
    assert result.rank_cutoff_support[1] == CutoffSupportReason.PREFIX_TOO_SHORT


def test_exhaustion_receipt_rejects_unbound_or_incomplete_universe() -> None:
    from dataclasses import replace
    from vip_fvs.eval_metrics import RankPrefixSupport
    base = _qinput("q1", (), (_j("q1", "M-01", RelevanceLabel.STRICT),), frozenset({"M-01"}), frozenset({"M-01"}), status=RetrievalExecutionStatus.SUCCESS_EXHAUSTED)
    universe_digest = digest_json(["M-01"])
    bad = replace(base, schema_version="vip.eval.metric_input.v3", rank_prefix_support=RankPrefixSupport(emitted_candidate_count=0, eligible_universe_digest=universe_digest), eligible_universe_digest=universe_digest, **_scope_authority_kwargs(base))
    result = compute_query_metrics(bad, policy=bad.policy, expected_input_commitment=bad.input_commitment)
    assert result.strict_precision_at[1].status == ObservationStatus.NOT_OBSERVED
    with pytest.raises(ValueError, match="bind the committed eligible universe"):
        replace(
            bad,
            rank_prefix_support=RankPrefixSupport(
                emitted_candidate_count=0,
                eligible_universe_digest="b" * 64,
                exhaustion_verified=True,
            ),
        )


def test_exhaustive_recall_at_k_requires_complete_gallery_judgments_and_positive_denominator_without_full_search_exhaustion() -> None:
    gallery = frozenset(f"M-{i:02d}" for i in range(1, 6))
    judgments = tuple(_j("q1", mid, RelevanceLabel.STRICT if mid == "M-01" else RelevanceLabel.IRRELEVANT) for mid in sorted(gallery))
    ranking = tuple(_rc(i, mid) for i, mid in enumerate(sorted(gallery), 1))
    from dataclasses import replace
    from vip_fvs.eval_metrics import RankPrefixSupport
    base = _qinput("q1", ranking, judgments, gallery, gallery)
    universe_digest = digest_json(sorted(gallery))
    qi = replace(base, schema_version="vip.eval.metric_input.v3", rank_prefix_support=RankPrefixSupport(emitted_candidate_count=5, complete_prefix_length=5, eligible_universe_digest=universe_digest), eligible_universe_digest=universe_digest, **_scope_authority_kwargs(base))
    result = compute_query_metrics(qi, policy=qi.policy, expected_input_commitment=qi.input_commitment)
    assert result.strict_exhaustive_recall_at[5].status == ObservationStatus.OBSERVED

# R119 §3.1 scope authority regressions (Task5 scope repair).
def test_evidence_input_rejects_independently_expected_partition_root_mismatch() -> None:
    import hashlib

    g = frozenset({"M-01"})
    p = frozenset({"M-01"})
    root = lambda value: hashlib.sha256(value.encode()).hexdigest()
    with pytest.raises(ValueError, match="partition commitment"):
        QueryMetricInput(
            evaluation_case_id="case-q", query_id="q", track=JudgmentTrack.TRACK_E_EXPLORATORY,
            evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
            annotation_version="ann.v1", judgment_manifest_id="man-1", gallery_universe=g,
            frozen_judgment_pool=p, judgments=(), submitted_ranking=(),
            execution_status=RetrievalExecutionStatus.SUCCESS, declared_ranking_depth=1,
            policy=_policy(k_values=(1,)), schema_version="vip.eval.metric_input.v3",
            rank_prefix_support=RankPrefixSupport(0, 0, root("eligible")), eligible_universe_digest=root("eligible"),
            evaluation_id="evaluation", partition_manifest_id="partition",
            expected_partition_commitment=root("expected"), verified_partition_commitment=root("verified"),
            expected_annotation_commitment=root("annotation"), verified_annotation_commitment=root("annotation"),
            query_population_commitment=digest_json(["q"]), ordered_query_ids=("q",),
            ordered_gallery_ids=("M-01",), ordered_pool_membership=("M-01",),
            judgment_content_commitment=root("judgments"), component_leakage_assignment_commitment=root("components"),
        )


def test_evidence_input_requires_ordered_gallery_and_pool_to_match_membership() -> None:
    import hashlib

    g = frozenset({"M-01", "M-02"})
    p = frozenset({"M-01"})
    root = lambda value: hashlib.sha256(value.encode()).hexdigest()
    with pytest.raises(ValueError, match="ordered_gallery_ids"):
        QueryMetricInput(
            evaluation_case_id="case-q", query_id="q", track=JudgmentTrack.TRACK_E_EXPLORATORY,
            evaluation_domain=EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION,
            annotation_version="ann.v1", judgment_manifest_id="man-1", gallery_universe=g,
            frozen_judgment_pool=p, judgments=(), submitted_ranking=(),
            execution_status=RetrievalExecutionStatus.SUCCESS, declared_ranking_depth=1,
            policy=_policy(k_values=(1,)), schema_version="vip.eval.metric_input.v3",
            rank_prefix_support=RankPrefixSupport(0, 0, root("eligible")), eligible_universe_digest=root("eligible"),
            evaluation_id="evaluation", partition_manifest_id="partition",
            expected_partition_commitment=root("partition"), verified_partition_commitment=root("partition"),
            expected_annotation_commitment=root("annotation"), verified_annotation_commitment=root("annotation"),
            query_population_commitment=digest_json(["q"]), ordered_query_ids=("q",),
            ordered_gallery_ids=("M-01",), ordered_pool_membership=("M-01",),
            judgment_content_commitment=root("judgments"), component_leakage_assignment_commitment=root("components"),
        )
