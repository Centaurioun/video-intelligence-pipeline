"""NT5-P6-T3 retrieval metrics and paired evaluation (Ruling 078)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
import math
import random
from types import MappingProxyType
from typing import Mapping

from gate0.identity import digest_json
from vip_fvs.eval_contracts import (
    EvaluationDomain,
    EvalJudgmentRecord,
    JudgmentTrack,
    MetricValue,
    ObservationStatus,
    RelevanceLabel,
)

METRIC_INPUT_SCHEMA_VERSION = "vip.eval.metric_input.v1"


class RetrievalExecutionStatus(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    UNEXECUTED = "UNEXECUTED"


class CandidateMappingState(str, Enum):
    MAPPED = "MAPPED"
    UNMAPPED = "UNMAPPED"
    AMBIGUOUS = "AMBIGUOUS"
    INVALID_OR_INCOMPATIBLE = "INVALID_OR_INCOMPATIBLE"


class QueryPopulationClass(str, Enum):
    KNOWN_POSITIVE = "KNOWN_POSITIVE"
    CONFIRMED_NO_POSITIVE = "CONFIRMED_NO_POSITIVE"
    INSUFFICIENT_JUDGMENT = "INSUFFICIENT_JUDGMENT"


@dataclass(frozen=True)
class MetricPolicy:
    policy_version: str
    k_values: tuple[int, ...] = (1, 5, 10)
    max_evaluated_depth: int = 10
    tie_breaking_policy: str = "upstream_score_desc_id_asc"

    def __post_init__(self) -> None:
        if type(self.policy_version) is not str or not self.policy_version.strip():
            raise ValueError("policy_version must be non-empty")
        if type(self.k_values) is not tuple or not self.k_values or any(type(k) is not int or k <= 0 for k in self.k_values):
            raise ValueError("k_values must be a non-empty tuple of positive ints")
        if type(self.max_evaluated_depth) is not int or self.max_evaluated_depth <= 0:
            raise ValueError("max_evaluated_depth must be a positive int")


@dataclass(frozen=True)
class RankedCandidate:
    rank: int
    movement_instance_id: str | None
    mapping_state: CandidateMappingState = CandidateMappingState.MAPPED

    def __post_init__(self) -> None:
        if type(self.rank) is not int or self.rank <= 0:
            raise ValueError("rank must be a positive integer (bool rejected)")
        if not isinstance(self.mapping_state, CandidateMappingState):
            raise TypeError("mapping_state must be CandidateMappingState")
        if self.mapping_state == CandidateMappingState.INVALID_OR_INCOMPATIBLE:
            raise ValueError("INVALID_OR_INCOMPATIBLE candidate refuses scoring")
        if self.mapping_state == CandidateMappingState.MAPPED:
            if type(self.movement_instance_id) is not str or not self.movement_instance_id.strip():
                raise ValueError("MAPPED candidate requires movement_instance_id")


@dataclass(frozen=True)
class QueryMetricInput:
    evaluation_case_id: str
    query_id: str
    track: JudgmentTrack
    evaluation_domain: EvaluationDomain
    annotation_version: str
    judgment_manifest_id: str
    gallery_universe: frozenset[str]
    frozen_judgment_pool: frozenset[str]
    judgments: tuple[EvalJudgmentRecord, ...]
    submitted_ranking: tuple[RankedCandidate, ...]
    execution_status: RetrievalExecutionStatus
    declared_ranking_depth: int
    policy: MetricPolicy
    schema_version: str = METRIC_INPUT_SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not self.frozen_judgment_pool.issubset(self.gallery_universe):
            raise ValueError("frozen_judgment_pool must be a subset of gallery_universe")
        seen_mid: set[str] = set()
        for j in self.judgments:
            if j.query_id != self.query_id or j.track != self.track or j.annotation_version != self.annotation_version:
                raise ValueError("judgment record mismatch with QueryMetricInput")
            if j.movement_instance_id in seen_mid:
                raise ValueError(f"duplicate judgment for {j.movement_instance_id}")
            seen_mid.add(j.movement_instance_id)

        expected_rank = 1
        for rc in self.submitted_ranking:
            if rc.rank != expected_rank:
                raise ValueError("submitted_ranking must have contiguous ranks starting at 1")
            expected_rank += 1

    @property
    def input_commitment(self) -> str:
        body = {
            "schema_version": self.schema_version,
            "evaluation_case_id": self.evaluation_case_id,
            "query_id": self.query_id,
            "track": self.track.value,
            "evaluation_domain": self.evaluation_domain.value,
            "annotation_version": self.annotation_version,
            "judgment_manifest_id": self.judgment_manifest_id,
            "gallery_universe": sorted(self.gallery_universe),
            "frozen_judgment_pool": sorted(self.frozen_judgment_pool),
            "judgments": [j.judgment_digest for j in sorted(self.judgments, key=lambda x: x.movement_instance_id)],
            "submitted_ranking": [
                {"rank": r.rank, "mid": r.movement_instance_id, "state": r.mapping_state.value}
                for r in self.submitted_ranking
            ],
            "execution_status": self.execution_status.value,
            "declared_ranking_depth": self.declared_ranking_depth,
            "policy_version": self.policy.policy_version,
        }
        return digest_json(body)


def verify_metric_input_commitment(validated_input: QueryMetricInput, *, expected_commitment: str) -> bool:
    if not isinstance(validated_input, QueryMetricInput):
        return False
    return validated_input.input_commitment == expected_commitment


@dataclass(frozen=True)
class QueryMetricsResult:
    evaluation_case_id: str
    query_id: str
    track: JudgmentTrack
    execution_status: RetrievalExecutionStatus
    strict_population: QueryPopulationClass
    broad_population: QueryPopulationClass
    strict_precision_at: Mapping[int, MetricValue]
    broad_precision_at: Mapping[int, MetricValue]
    strict_pooled_recall_at: Mapping[int, MetricValue]
    broad_pooled_recall_at: Mapping[int, MetricValue]
    strict_exhaustive_recall_at: Mapping[int, MetricValue]
    broad_exhaustive_recall_at: Mapping[int, MetricValue]
    strict_rr: MetricValue
    broad_rr: MetricValue
    pooled_ndcg_at_10: MetricValue
    exhaustive_ndcg_at_10: MetricValue
    retrieved_judgment_coverage: float | None
    unknown_rank_coverage: float | None
    pool_judgment_coverage: float | None
    gallery_judgment_coverage: float | None
    duplicate_hit_count: int
    unmapped_rank_count: int
    ambiguous_rank_count: int


def _not_observed_map(k_values: tuple[int, ...]) -> Mapping[int, MetricValue]:
    return MappingProxyType({k: MetricValue(ObservationStatus.NOT_OBSERVED, None) for k in k_values})


def compute_query_metrics(validated_input: QueryMetricInput, *, policy: MetricPolicy) -> QueryMetricsResult:
    """Pure function computing UNKNOWN-preserving, duplicate-credit-once query metrics."""
    judgments_by_mid = {j.movement_instance_id: j.relevance for j in validated_input.judgments}
    strict_positives = {mid for mid, rel in judgments_by_mid.items() if rel == RelevanceLabel.STRICT}
    broad_positives = {mid for mid, rel in judgments_by_mid.items() if rel in (RelevanceLabel.STRICT, RelevanceLabel.BROAD_ONLY)}

    gallery_complete = len(validated_input.gallery_universe) > 0 and validated_input.gallery_universe.issubset(judgments_by_mid.keys())

    def _pop(pos_set: set[str]) -> QueryPopulationClass:
        if len(pos_set) > 0:
            return QueryPopulationClass.KNOWN_POSITIVE
        if gallery_complete:
            return QueryPopulationClass.CONFIRMED_NO_POSITIVE
        return QueryPopulationClass.INSUFFICIENT_JUDGMENT

    strict_pop = _pop(strict_positives)
    broad_pop = _pop(broad_positives)

    if validated_input.execution_status != RetrievalExecutionStatus.SUCCESS:
        no_k = _not_observed_map(policy.k_values)
        no_v = MetricValue(ObservationStatus.NOT_OBSERVED, None)
        return QueryMetricsResult(
            evaluation_case_id=validated_input.evaluation_case_id,
            query_id=validated_input.query_id,
            track=validated_input.track,
            execution_status=validated_input.execution_status,
            strict_population=strict_pop,
            broad_population=broad_pop,
            strict_precision_at=no_k,
            broad_precision_at=no_k,
            strict_pooled_recall_at=no_k,
            broad_pooled_recall_at=no_k,
            strict_exhaustive_recall_at=no_k,
            broad_exhaustive_recall_at=no_k,
            strict_rr=no_v,
            broad_rr=no_v,
            pooled_ndcg_at_10=no_v,
            exhaustive_ndcg_at_10=no_v,
            retrieved_judgment_coverage=None,
            unknown_rank_coverage=None,
            pool_judgment_coverage=len(judgments_by_mid.keys() & validated_input.frozen_judgment_pool) / len(validated_input.frozen_judgment_pool) if validated_input.frozen_judgment_pool else None,
            gallery_judgment_coverage=len(judgments_by_mid.keys() & validated_input.gallery_universe) / len(validated_input.gallery_universe) if validated_input.gallery_universe else None,
            duplicate_hit_count=0,
            unmapped_rank_count=0,
            ambiguous_rank_count=0,
        )

    # Track first-occurrence credit & diagnostics
    seen_mids: set[str] = set()
    dup_count = 0
    unmapped_count = 0
    ambiguous_count = 0
    judged_ranks = 0
    credited_strict_ranks: list[int] = []
    credited_broad_ranks: list[int] = []
    dcg_10 = 0.0

    for rc in validated_input.submitted_ranking:
        if rc.mapping_state == CandidateMappingState.UNMAPPED:
            unmapped_count += 1
            continue
        if rc.mapping_state == CandidateMappingState.AMBIGUOUS:
            ambiguous_count += 1
            continue
        mid = rc.movement_instance_id
        assert mid is not None
        if mid in seen_mids:
            dup_count += 1
            continue
        seen_mids.add(mid)
        rel = judgments_by_mid.get(mid, RelevanceLabel.UNKNOWN)
        if rel != RelevanceLabel.UNKNOWN:
            judged_ranks += 1
        if rel == RelevanceLabel.STRICT:
            credited_strict_ranks.append(rc.rank)
            credited_broad_ranks.append(rc.rank)
            if rc.rank <= 10:
                dcg_10 += 3.0 / math.log2(rc.rank + 1)
        elif rel == RelevanceLabel.BROAD_ONLY:
            credited_broad_ranks.append(rc.rank)
            if rc.rank <= 10:
                dcg_10 += 1.0 / math.log2(rc.rank + 1)

    n_ret = len(validated_input.submitted_ranking)
    ret_cov = judged_ranks / n_ret if n_ret > 0 else None
    unk_cov = (1.0 - ret_cov) if ret_cov is not None else None
    pool_cov = len(judgments_by_mid.keys() & validated_input.frozen_judgment_pool) / len(validated_input.frozen_judgment_pool) if validated_input.frozen_judgment_pool else None
    gal_cov = len(judgments_by_mid.keys() & validated_input.gallery_universe) / len(validated_input.gallery_universe) if validated_input.gallery_universe else None

    s_p: dict[int, MetricValue] = {}
    b_p: dict[int, MetricValue] = {}
    s_pr: dict[int, MetricValue] = {}
    b_pr: dict[int, MetricValue] = {}
    s_er: dict[int, MetricValue] = {}
    b_er: dict[int, MetricValue] = {}

    for k in policy.k_values:
        s_hits = sum(1 for r in credited_strict_ranks if r <= k)
        b_hits = sum(1 for r in credited_broad_ranks if r <= k)
        s_p[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / k)
        b_p[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / k)
        s_pr[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / len(strict_positives)) if strict_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_pr[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / len(broad_positives)) if broad_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        s_er[k] = MetricValue(ObservationStatus.OBSERVED, s_hits / len(strict_positives)) if (gallery_complete and strict_positives) else MetricValue(ObservationStatus.NOT_OBSERVED, None)
        b_er[k] = MetricValue(ObservationStatus.OBSERVED, b_hits / len(broad_positives)) if (gallery_complete and broad_positives) else MetricValue(ObservationStatus.NOT_OBSERVED, None)

    s_rr = MetricValue(ObservationStatus.OBSERVED, 1.0 / credited_strict_ranks[0]) if credited_strict_ranks else (MetricValue(ObservationStatus.OBSERVED, 0.0) if strict_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None))
    b_rr = MetricValue(ObservationStatus.OBSERVED, 1.0 / credited_broad_ranks[0]) if credited_broad_ranks else (MetricValue(ObservationStatus.OBSERVED, 0.0) if broad_positives else MetricValue(ObservationStatus.NOT_OBSERVED, None))

    grades = sorted([2 if rel == RelevanceLabel.STRICT else 1 for rel in judgments_by_mid.values() if rel in (RelevanceLabel.STRICT, RelevanceLabel.BROAD_ONLY)], reverse=True)[:10]
    idcg_10 = sum(((2 ** g) - 1) / math.log2(idx + 2) for idx, g in enumerate(grades))
    pooled_ndcg = MetricValue(ObservationStatus.OBSERVED, dcg_10 / idcg_10) if idcg_10 > 0 else MetricValue(ObservationStatus.NOT_OBSERVED, None)
    exh_ndcg = pooled_ndcg if gallery_complete else MetricValue(ObservationStatus.NOT_OBSERVED, None)

    return QueryMetricsResult(
        evaluation_case_id=validated_input.evaluation_case_id,
        query_id=validated_input.query_id,
        track=validated_input.track,
        execution_status=validated_input.execution_status,
        strict_population=strict_pop,
        broad_population=broad_pop,
        strict_precision_at=MappingProxyType(s_p),
        broad_precision_at=MappingProxyType(b_p),
        strict_pooled_recall_at=MappingProxyType(s_pr),
        broad_pooled_recall_at=MappingProxyType(b_pr),
        strict_exhaustive_recall_at=MappingProxyType(s_er),
        broad_exhaustive_recall_at=MappingProxyType(b_er),
        strict_rr=s_rr,
        broad_rr=b_rr,
        pooled_ndcg_at_10=pooled_ndcg,
        exhaustive_ndcg_at_10=exh_ndcg,
        retrieved_judgment_coverage=ret_cov,
        unknown_rank_coverage=unk_cov,
        pool_judgment_coverage=pool_cov,
        gallery_judgment_coverage=gal_cov,
        duplicate_hit_count=dup_count,
        unmapped_rank_count=unmapped_count,
        ambiguous_rank_count=ambiguous_count,
    )


@dataclass(frozen=True)
class AggregateMetricsReport:
    total_queries: int
    observed_strict_rr_count: int
    strict_mrr: MetricValue


def aggregate_query_metrics(results: tuple[QueryMetricsResult, ...]) -> AggregateMetricsReport:
    obs = [r.strict_rr.value for r in results if r.strict_rr.status == ObservationStatus.OBSERVED and r.strict_rr.value is not None]
    mrr = MetricValue(ObservationStatus.OBSERVED, sum(obs) / len(obs)) if obs else MetricValue(ObservationStatus.NOT_OBSERVED, None)
    return AggregateMetricsReport(total_queries=len(results), observed_strict_rr_count=len(obs), strict_mrr=mrr)


@dataclass(frozen=True)
class PairedComparisonCase:
    evaluation_case_id: str
    component_id: str
    arm_a: QueryMetricsResult
    arm_b: QueryMetricsResult

    def __post_init__(self) -> None:
        if self.arm_a.evaluation_case_id != self.evaluation_case_id or self.arm_b.evaluation_case_id != self.evaluation_case_id:
            raise ValueError("paired arms must share evaluation_case_id")
        if self.arm_a.track != self.arm_b.track:
            raise ValueError("paired arms must share JudgmentTrack")


@dataclass(frozen=True)
class PairedComparisonReport:
    observed_case_count: int
    excluded_case_count: int
    mean_strict_rr_delta: MetricValue


def compute_paired_comparison(cases: tuple[PairedComparisonCase, ...]) -> PairedComparisonReport:
    deltas: list[float] = []
    excluded = 0
    for c in cases:
        if (
            c.arm_a.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_b.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_a.strict_rr.value is not None
            and c.arm_b.strict_rr.value is not None
        ):
            deltas.append(float(c.arm_a.strict_rr.value) - float(c.arm_b.strict_rr.value))
        else:
            excluded += 1
    mean_delta = MetricValue(ObservationStatus.OBSERVED, sum(deltas) / len(deltas)) if deltas else MetricValue(ObservationStatus.NOT_OBSERVED, None)
    return PairedComparisonReport(observed_case_count=len(deltas), excluded_case_count=excluded, mean_strict_rr_delta=mean_delta)


@dataclass(frozen=True)
class BootstrapConfig:
    num_resamples: int = 1000
    seed: int = 0
    confidence_level: float = 0.95
    min_independent_components: int = 4


@dataclass(frozen=True)
class BootstrapUncertaintyReport:
    independent_component_count: int
    ci_low: MetricValue
    ci_high: MetricValue


def bootstrap_paired_components(
    cases: tuple[PairedComparisonCase, ...],
    *,
    config: BootstrapConfig,
) -> BootstrapUncertaintyReport:
    """Paired connected-component bootstrap (Ruling 078, T3-06)."""
    by_comp: dict[str, list[float]] = defaultdict(list)
    for c in cases:
        if (
            c.arm_a.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_b.strict_rr.status == ObservationStatus.OBSERVED
            and c.arm_a.strict_rr.value is not None
            and c.arm_b.strict_rr.value is not None
        ):
            by_comp[c.component_id].append(float(c.arm_a.strict_rr.value) - float(c.arm_b.strict_rr.value))

    comp_ids = sorted(by_comp.keys())
    n_comp = len(comp_ids)
    if n_comp < config.min_independent_components or n_comp == 0:
        return BootstrapUncertaintyReport(
            independent_component_count=n_comp,
            ci_low=MetricValue(ObservationStatus.NOT_OBSERVED, None),
            ci_high=MetricValue(ObservationStatus.NOT_OBSERVED, None),
        )

    rng = random.Random(config.seed)
    means: list[float] = []
    for _ in range(config.num_resamples):
        sampled = [comp_ids[rng.randrange(n_comp)] for _ in range(n_comp)]
        vals = [v for cid in sampled for v in by_comp[cid]]
        means.append(sum(vals) / len(vals))
    means.sort()
    alpha = (1.0 - config.confidence_level) / 2.0
    lo_idx = max(0, int(math.floor(alpha * len(means))))
    hi_idx = min(len(means) - 1, int(math.ceil((1.0 - alpha) * len(means)) - 1))
    return BootstrapUncertaintyReport(
        independent_component_count=n_comp,
        ci_low=MetricValue(ObservationStatus.OBSERVED, means[lo_idx]),
        ci_high=MetricValue(ObservationStatus.OBSERVED, means[hi_idx]),
    )
