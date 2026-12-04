"""Offline retrieval evaluation harness with strict UNKNOWN/UNJUDGED preservation.

Reuses:
- ``retrieval_quality.metrics.evaluate`` (canonical offline retrieval metrics)
- ``retrieval_quality.review_input`` (synthetic review constants/boundary reference)
- ``gate1.canonical_json.sha256_digest``
- ``eg2_research.contracts`` & ``eg2_research.provenance``
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.baselines import R3_1_RECONCILIATION_STATUS
from eg2_research.contracts import (
    SPLIT_NAMES,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    validate_dataset_bundle,
)
from eg2_research.provenance import assert_query_candidate_compatible
from gate1.canonical_json import sha256_digest
from retrieval_quality import metrics as rq_metrics
from retrieval_quality import review_input as rq_review_input

SYNTHETIC_REVIEW_BINARY_THRESHOLD: int = rq_review_input.BINARY_RELEVANCE_THRESHOLD
_JUDGED_STATES = frozenset({"STRICT", "BROAD_ONLY", "IRRELEVANT"})
_UNKNOWN_STATES = frozenset({"UNKNOWN", "UNJUDGED"})


@dataclass(frozen=True)
class RankedRow:
    """Single ranked candidate emitted by a retrieval arm in one semantic space."""

    candidate_id: str
    rank: int
    score: float | None
    space_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_id, str) or not self.candidate_id:
            raise ValueError("candidate_id must be a non-empty string")
        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank < 1:
            raise ValueError("rank must be a positive integer")
        if self.score is not None:
            if isinstance(self.score, bool) or not isinstance(self.score, (int, float)) or not math.isfinite(float(self.score)):
                raise ValueError("score must be None or a finite float")
        if not isinstance(self.space_id, str) or not self.space_id:
            raise ValueError("space_id must be a non-empty string")


@dataclass(frozen=True)
class BootstrapCI:
    """Group-cluster bootstrap confidence interval."""

    metric_id: str
    mean: float
    ci_low: float
    ci_high: float
    n_groups: int
    n_boot: int
    power_status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "mean": self.mean,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "n_groups": self.n_groups,
            "n_boot": self.n_boot,
            "power_status": self.power_status,
        }


def group_bootstrap_ci(
    group_values: Sequence[float],
    *,
    metric_id: str = "P@5",
    n_boot: int = 200,
    seed: int = 20261204,
    alpha: float = 0.05,
) -> BootstrapCI:
    """Deterministic seeded bootstrap over ``group_id`` clusters (never row-level)."""
    if isinstance(n_boot, bool) or not isinstance(n_boot, int) or n_boot < 1:
        raise ValueError("n_boot must be a positive integer")
    if isinstance(alpha, bool) or not math.isfinite(alpha) or not (0.0 < alpha < 1.0):
        raise ValueError("alpha must lie strictly between 0 and 1")

    values = np.asarray(tuple(group_values), dtype=np.float64)
    if values.ndim != 1:
        raise ValueError("group_values must be 1-dimensional")
    if values.size > 0 and not np.isfinite(values).all():
        raise ValueError("group_values must be finite")

    n_groups = int(values.size)
    if n_groups == 0:
        return BootstrapCI(
            metric_id=metric_id,
            mean=0.0,
            ci_low=0.0,
            ci_high=0.0,
            n_groups=0,
            n_boot=n_boot,
            power_status="EMPTY_SLICE",
        )

    mean_val = float(np.mean(values))
    rng = np.random.default_rng(seed)
    indices = rng.integers(0, n_groups, size=(n_boot, n_groups))
    boot_means = np.mean(values[indices], axis=1)
    ci_low = float(np.quantile(boot_means, alpha / 2.0))
    ci_high = float(np.quantile(boot_means, 1.0 - alpha / 2.0))
    power_status = "UNDERPOWERED_EXPLORATORY" if n_groups < 10 else "GROUP_BOOTSTRAP_OBSERVED"
    return BootstrapCI(
        metric_id=metric_id,
        mean=mean_val,
        ci_low=ci_low,
        ci_high=ci_high,
        n_groups=n_groups,
        n_boot=n_boot,
        power_status=power_status,
    )


@dataclass(frozen=True)
class ModeMetrics:
    """Aggregated retrieval metrics for either ``strict`` or ``broad_inclusive`` mode."""

    mode: str
    p_at_1: float
    p_at_5: float
    p_at_10: float
    mrr: float
    ndcg_at_10: float
    recall: float | None
    ndcg_scope: str
    evaluated_query_count: int
    bootstrap_p_at_5: BootstrapCI

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "P@1": self.p_at_1,
            "P@5": self.p_at_5,
            "P@10": self.p_at_10,
            "MRR": self.mrr,
            "nDCG@10": self.ndcg_at_10,
            "recall": self.recall,
            "ndcg_scope": self.ndcg_scope,
            "evaluated_query_count": self.evaluated_query_count,
            "bootstrap_p_at_5": self.bootstrap_p_at_5.to_dict(),
        }


@dataclass(frozen=True)
class SliceEvaluation:
    """Metrics, populations, and diagnostics for a single evaluation slice."""

    slice_name: str
    query_count: int
    strict: ModeMetrics
    broad_inclusive: ModeMetrics
    broad_only_fraction: float
    hard_negative_confusion_rate: float
    source_diversity_at_10: float
    unknown_in_top_10_count: int
    populations: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "slice_name": self.slice_name,
            "query_count": self.query_count,
            "strict": self.strict.to_dict(),
            "broad_inclusive": self.broad_inclusive.to_dict(),
            "broad_only_fraction": self.broad_only_fraction,
            "hard_negative_confusion_rate": self.hard_negative_confusion_rate,
            "source_diversity_at_10": self.source_diversity_at_10,
            "unknown_in_top_10_count": self.unknown_in_top_10_count,
            "populations": dict(self.populations),
        }


@dataclass(frozen=True)
class QueryEvaluationDetail:
    """Per-query evaluation trace preserving population, rank-slots, and unknowns."""

    query_id: str
    modality: str
    concept_family: str
    query_language: str
    population_strict: str
    population_broad: str
    strict_metrics: dict[str, Any] | None
    broad_metrics: dict[str, Any] | None
    unknown_in_top_10: int
    unknown_excluded: int
    broad_only_hits_top_10: int
    broad_inclusive_hits_top_10: int
    hard_negative_hits_top_10: int
    ranked_top_10_count: int
    source_diversity_at_10: int
    ndcg_scope: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "query_id": self.query_id,
            "modality": self.modality,
            "concept_family": self.concept_family,
            "query_language": self.query_language,
            "population_strict": self.population_strict,
            "population_broad": self.population_broad,
            "strict_metrics": self.strict_metrics,
            "broad_metrics": self.broad_metrics,
            "unknown_in_top_10": self.unknown_in_top_10,
            "unknown_excluded": self.unknown_excluded,
            "broad_only_hits_top_10": self.broad_only_hits_top_10,
            "broad_inclusive_hits_top_10": self.broad_inclusive_hits_top_10,
            "hard_negative_hits_top_10": self.hard_negative_hits_top_10,
            "ranked_top_10_count": self.ranked_top_10_count,
            "source_diversity_at_10": self.source_diversity_at_10,
            "ndcg_scope": self.ndcg_scope,
        }


@dataclass(frozen=True)
class ArmEvaluationReport:
    """Complete evaluation report for one retrieval arm on a frozen split."""

    arm_id: str
    space_id: str
    query_space_id: str
    split: str
    dataset_digest: str
    split_digest: str
    query_ids: tuple[str, ...]
    synthetic_only: bool
    human_gold_accepted: bool
    r3_1_reconciliation_status: str
    overall: SliceEvaluation
    by_modality: dict[str, SliceEvaluation]
    by_concept_family: dict[str, SliceEvaluation]
    by_query_language: dict[str, SliceEvaluation]
    per_query: dict[str, QueryEvaluationDetail]
    report_digest: str

    @property
    def slices(self) -> dict[str, SliceEvaluation]:
        merged: dict[str, SliceEvaluation] = {"overall": self.overall}
        for key, val in self.by_modality.items():
            merged[f"modality:{key}"] = val
        for key, val in self.by_concept_family.items():
            merged[f"concept_family:{key}"] = val
        for key, val in self.by_query_language.items():
            merged[f"query_language:{key}"] = val
        return merged

    def to_dict(self) -> dict[str, Any]:
        return {
            "arm_id": self.arm_id,
            "space_id": self.space_id,
            "query_space_id": self.query_space_id,
            "split": self.split,
            "dataset_digest": self.dataset_digest,
            "split_digest": self.split_digest,
            "query_ids": list(self.query_ids),
            "synthetic_only": self.synthetic_only,
            "human_gold_accepted": self.human_gold_accepted,
            "r3_1_reconciliation_status": self.r3_1_reconciliation_status,
            "overall": self.overall.to_dict(),
            "by_modality": {k: v.to_dict() for k, v in self.by_modality.items()},
            "by_concept_family": {k: v.to_dict() for k, v in self.by_concept_family.items()},
            "by_query_language": {k: v.to_dict() for k, v in self.by_query_language.items()},
            "per_query": {k: v.to_dict() for k, v in self.per_query.items()},
            "report_digest": self.report_digest,
        }


@dataclass(frozen=True)
class PredeclaredThresholds:
    """Owner-approved efficacy and noninferiority thresholds frozen before test evaluation."""

    min_strict_p_at_5_gain: float
    max_broad_p_at_5_regression: float
    owner_approved_ref: str
    require_powered_groups: bool = True

    def __post_init__(self) -> None:
        if (
            isinstance(self.min_strict_p_at_5_gain, bool)
            or not math.isfinite(float(self.min_strict_p_at_5_gain))
            or float(self.min_strict_p_at_5_gain) < 0.0
        ):
            raise ValueError("min_strict_p_at_5_gain must be a finite float >= 0.0")
        if (
            isinstance(self.max_broad_p_at_5_regression, bool)
            or not math.isfinite(float(self.max_broad_p_at_5_regression))
            or float(self.max_broad_p_at_5_regression) < 0.0
        ):
            raise ValueError("max_broad_p_at_5_regression must be a finite float >= 0.0")
        if not isinstance(self.owner_approved_ref, str) or not self.owner_approved_ref.strip():
            raise ValueError("owner_approved_ref must be a non-empty string")
        if not isinstance(self.require_powered_groups, bool):
            raise ValueError("require_powered_groups must be a bool")


@dataclass(frozen=True)
class ArmComparisonReport:
    """Comparison of candidate arm vs baseline arm preserving negative/inconclusive deltas."""

    baseline_arm_id: str
    candidate_arm_id: str
    baseline_space_id: str
    candidate_space_id: str
    dataset_digest: str
    split: str
    query_ids: tuple[str, ...]
    synthetic_only: bool
    r3_1_reconciliation_status: str
    accepted_efficacy_claim: bool
    delta_p_at_5: float
    delta_ndcg_at_10: float
    delta_mrr: float
    broad_scene_delta: dict[str, float]
    slice_deltas: dict[str, dict[str, float]]
    regression_flags: tuple[str, ...]
    comparison_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_arm_id": self.baseline_arm_id,
            "candidate_arm_id": self.candidate_arm_id,
            "baseline_space_id": self.baseline_space_id,
            "candidate_space_id": self.candidate_space_id,
            "dataset_digest": self.dataset_digest,
            "split": self.split,
            "query_ids": list(self.query_ids),
            "synthetic_only": self.synthetic_only,
            "r3_1_reconciliation_status": self.r3_1_reconciliation_status,
            "accepted_efficacy_claim": self.accepted_efficacy_claim,
            "delta_p_at_5": self.delta_p_at_5,
            "delta_ndcg_at_10": self.delta_ndcg_at_10,
            "delta_mrr": self.delta_mrr,
            "broad_scene_delta": dict(self.broad_scene_delta),
            "slice_deltas": {k: dict(v) for k, v in self.slice_deltas.items()},
            "regression_flags": list(self.regression_flags),
            "comparison_digest": self.comparison_digest,
        }


def _evaluate_single_query_mode(
    query: QuerySpec,
    ranked: Sequence[RankedRow],
    judged_records: Sequence[JudgmentRecord],
    unknown_judgment_cids: set[str],
    *,
    mode: str,
    strict_fail_on_unjudged: bool,
    query_digest: str,
    generation_digest: str,
) -> tuple[str, dict[str, Any] | None, str]:
    """Bridge one query & mode to ``retrieval_quality.metrics.evaluate``.

    Never coerces ``UNKNOWN``/``UNJUDGED`` to ``grade=0`` and never shifts ranks
    when computing positional ``P@K`` and ``MRR`` over full rankings.
    """
    judged_map: dict[str, JudgmentRecord] = {rec.sample_id: rec for rec in judged_records}

    def _grade_for(rec: JudgmentRecord) -> int:
        if mode == "strict":
            return 3 if rec.relevance_state == "STRICT" else 0
        if rec.relevance_state == "STRICT":
            return 3
        if rec.relevance_state == "BROAD_ONLY":
            return 1
        return 0

    def _is_positive(rec: JudgmentRecord) -> bool:
        if mode == "strict":
            return rec.relevance_state == "STRICT"
        return rec.relevance_state in ("STRICT", "BROAD_ONLY")

    if strict_fail_on_unjudged:
        rq_queries = [
            {
                "query_id": query.query_id,
                "has_positive": query.has_positive,
                "judged_pool_complete": query.judged_pool_complete and not unknown_judgment_cids,
            }
        ]
        rq_rankings = [
            {
                "query_id": query.query_id,
                "candidate_id": row.candidate_id,
                "rank": idx,
                "query_digest": query_digest,
                "generation_digest": generation_digest,
            }
            for idx, row in enumerate(ranked, start=1)
        ]
        rq_judgments = [
            {
                "query_id": query.query_id,
                "candidate_id": rec.sample_id,
                "grade": _grade_for(rec),
                "judged": True,
                "query_digest": query_digest,
                "generation_digest": generation_digest,
            }
            for rec in judged_records
        ]
        out = rq_metrics.evaluate(
            rq_queries,
            rq_rankings,
            rq_judgments,
            query_digest=query_digest,
            generation_digest=generation_digest,
        )[query.query_id]
        return str(out["population"]), out["metrics"], "FULL_POOL"

    # Zero judged rows -> explicitly unjudged; never call metrics.evaluate on it.
    if not judged_records:
        return "unjudged", None, "NONE"

    unknown_in_ranked = [row for row in ranked if row.candidate_id not in judged_map]
    pool_has_unknown = bool(unknown_in_ranked) or bool(unknown_judgment_cids)

    # Judged-only sub-pool passed to retrieval_quality.metrics.evaluate for IDCG/nDCG & recall.
    judged_ranked = [row for row in ranked if row.candidate_id in judged_map]
    rq_queries = [
        {
            "query_id": query.query_id,
            "has_positive": query.has_positive,
            "judged_pool_complete": bool(query.judged_pool_complete and not pool_has_unknown),
        }
    ]
    rq_rankings = [
        {
            "query_id": query.query_id,
            "candidate_id": row.candidate_id,
            "rank": idx,
            "query_digest": query_digest,
            "generation_digest": generation_digest,
        }
        for idx, row in enumerate(judged_ranked, start=1)
    ]
    rq_judgments = [
        {
            "query_id": query.query_id,
            "candidate_id": rec.sample_id,
            "grade": _grade_for(rec),
            "judged": True,
            "query_digest": query_digest,
            "generation_digest": generation_digest,
        }
        for rec in judged_records
    ]
    eval_out = rq_metrics.evaluate(
        rq_queries,
        rq_rankings,
        rq_judgments,
        query_digest=query_digest,
        generation_digest=generation_digest,
    )[query.query_id]

    population = str(eval_out["population"])
    base_metrics = eval_out["metrics"]
    if base_metrics is None:
        return population, None, ("JUDGED_SUBSET_ONLY" if pool_has_unknown else "FULL_POOL")

    # Rank-slot-preserving P@1/5/10 and MRR over the full ordered ranking
    # so UNKNOWN slots occupy their true rank positions without rank shifting.
    relevant_ranks = [
        pos
        for pos, row in enumerate(ranked, start=1)
        if row.candidate_id in judged_map and _is_positive(judged_map[row.candidate_id])
    ]
    first_rel = min(relevant_ranks, default=None)
    full_metrics = {
        "P@1": sum(
            1
            for row in ranked[:1]
            if row.candidate_id in judged_map and _is_positive(judged_map[row.candidate_id])
        ) / 1.0,
        "P@5": sum(
            1
            for row in ranked[:5]
            if row.candidate_id in judged_map and _is_positive(judged_map[row.candidate_id])
        ) / 5.0,
        "P@10": sum(
            1
            for row in ranked[:10]
            if row.candidate_id in judged_map and _is_positive(judged_map[row.candidate_id])
        ) / 10.0,
        "first_relevant_rank": first_rel,
        "RR": 0.0 if first_rel is None else 1.0 / first_rel,
        "nDCG@10": float(base_metrics["nDCG@10"]),
        "recall": None if pool_has_unknown else base_metrics["recall"],
    }
    ndcg_scope = "JUDGED_SUBSET_ONLY" if pool_has_unknown else "FULL_POOL"
    return population, full_metrics, ndcg_scope


def _aggregate_slice(
    slice_name: str,
    details: Sequence[QueryEvaluationDetail],
    query_group_ids: Mapping[str, tuple[str, ...]],
    *,
    bootstrap_samples: int,
    bootstrap_seed: int,
) -> SliceEvaluation:
    populations = {
        "positive": 0,
        "unjudged": 0,
        "no_positive": 0,
        "not_found_in_ranked_pool": 0,
        "unknown_excluded": 0,
    }
    for d in details:
        if d.population_strict in populations:
            populations[d.population_strict] += 1
        populations["unknown_excluded"] += d.unknown_excluded

    def _build_mode_metrics(mode: str) -> ModeMetrics:
        scored = [
            d
            for d in details
            if (d.strict_metrics if mode == "strict" else d.broad_metrics) is not None
        ]
        if not scored:
            empty_ci = group_bootstrap_ci(
                (),
                metric_id="P@5",
                n_boot=bootstrap_samples,
                seed=bootstrap_seed,
            )
            return ModeMetrics(
                mode=mode,
                p_at_1=0.0,
                p_at_5=0.0,
                p_at_10=0.0,
                mrr=0.0,
                ndcg_at_10=0.0,
                recall=None,
                ndcg_scope="NONE",
                evaluated_query_count=0,
                bootstrap_p_at_5=empty_ci,
            )

        metric_dicts = [
            (d.strict_metrics if mode == "strict" else d.broad_metrics)
            for d in scored
        ]
        n = float(len(metric_dicts))
        p1 = sum(float(m["P@1"]) for m in metric_dicts if m is not None) / n
        p5 = sum(float(m["P@5"]) for m in metric_dicts if m is not None) / n
        p10 = sum(float(m["P@10"]) for m in metric_dicts if m is not None) / n
        mrr = sum(float(m["RR"]) for m in metric_dicts if m is not None) / n
        ndcg10 = sum(float(m["nDCG@10"]) for m in metric_dicts if m is not None) / n
        recalls = [m["recall"] for m in metric_dicts if m is not None]
        recall_val = (
            float(sum(float(r) for r in recalls) / len(recalls))
            if recalls and all(r is not None for r in recalls)
            else None
        )
        scopes = {d.ndcg_scope for d in scored}
        ndcg_scope = "JUDGED_SUBSET_ONLY" if "JUDGED_SUBSET_ONLY" in scopes else "FULL_POOL"

        # Group-level P@5 aggregation so bootstrap respects within-group correlation.
        group_p5_map: dict[str, list[float]] = {}
        for d in scored:
            m = d.strict_metrics if mode == "strict" else d.broad_metrics
            assert m is not None
            gids = query_group_ids.get(d.query_id) or (d.query_id,)
            for gid in gids:
                group_p5_map.setdefault(gid, []).append(float(m["P@5"]))
        group_means = [
            sum(vals) / len(vals)
            for _, vals in sorted(group_p5_map.items())
        ]
        ci = group_bootstrap_ci(
            group_means,
            metric_id="P@5",
            n_boot=bootstrap_samples,
            seed=bootstrap_seed,
        )
        return ModeMetrics(
            mode=mode,
            p_at_1=p1,
            p_at_5=p5,
            p_at_10=p10,
            mrr=mrr,
            ndcg_at_10=ndcg10,
            recall=recall_val,
            ndcg_scope=ndcg_scope,
            evaluated_query_count=len(scored),
            bootstrap_p_at_5=ci,
        )

    strict_metrics = _build_mode_metrics("strict")
    broad_metrics = _build_mode_metrics("broad_inclusive")

    total_broad_only = sum(d.broad_only_hits_top_10 for d in details)
    total_broad_incl = sum(d.broad_inclusive_hits_top_10 for d in details)
    broad_only_fraction = (
        float(total_broad_only) / float(total_broad_incl)
        if total_broad_incl > 0
        else 0.0
    )

    total_hard_neg = sum(d.hard_negative_hits_top_10 for d in details)
    total_top_10 = sum(d.ranked_top_10_count for d in details)
    hard_negative_confusion_rate = (
        float(total_hard_neg) / float(total_top_10)
        if total_top_10 > 0
        else 0.0
    )

    source_diversity = (
        sum(float(d.source_diversity_at_10) for d in details) / len(details)
        if details
        else 0.0
    )
    unknown_top_10 = sum(d.unknown_in_top_10 for d in details)

    return SliceEvaluation(
        slice_name=slice_name,
        query_count=len(details),
        strict=strict_metrics,
        broad_inclusive=broad_metrics,
        broad_only_fraction=broad_only_fraction,
        hard_negative_confusion_rate=hard_negative_confusion_rate,
        source_diversity_at_10=source_diversity,
        unknown_in_top_10_count=unknown_top_10,
        populations=populations,
    )


def evaluate_arm_rankings(
    bundle: DatasetBundle,
    *,
    arm_id: str,
    space_id: str,
    query_space_id: str,
    rankings_by_query: Mapping[str, Sequence[RankedRow]],
    split: str = "test",
    strict_fail_on_unjudged: bool = False,
    bootstrap_samples: int = 200,
    bootstrap_seed: int = 20261204,
) -> ArmEvaluationReport:
    """Evaluate one arm's ranked outputs against a validated group-disjoint DatasetBundle."""
    if split not in SPLIT_NAMES:
        raise ValueError(f"INVALID_SPLIT:{split!r}")
    assert_query_candidate_compatible(query_space_id, space_id)

    validation = validate_dataset_bundle(bundle, require_training_rights=False)
    if not validation.valid:
        raise ValueError(f"INVALID_DATASET_BUNDLE: {'; '.join(validation.errors)}")

    samples_by_id = {s.sample_id: s for s in bundle.samples}
    concepts_by_id = {c.concept_id: c for c in bundle.concepts}
    queries_by_id = {q.query_id: q for q in bundle.queries}

    unknown_qids = set(rankings_by_query) - set(queries_by_id)
    if unknown_qids:
        raise ValueError(f"rankings reference unknown query_id(s): {sorted(unknown_qids)}")

    # Validate every RankedRow space_id and per-query uniqueness.
    normalized_rankings: dict[str, tuple[RankedRow, ...]] = {}
    for qid, rows in rankings_by_query.items():
        seen_cids: set[str] = set()
        for row in rows:
            assert_query_candidate_compatible(row.space_id, space_id)
            if row.candidate_id in seen_cids:
                raise ValueError(f"duplicate ranked candidate {row.candidate_id!r} for query {qid!r}")
            seen_cids.add(row.candidate_id)
        normalized_rankings[qid] = tuple(sorted(rows, key=lambda r: (r.rank, r.candidate_id)))

    # Partition judgments by query_id and split membership; reject duplicate (query_id, sample_id).
    judgments_by_query_all: dict[str, list[JudgmentRecord]] = {}
    seen_judgment_pairs: set[tuple[str, str]] = set()
    for j in bundle.judgments:
        pair = (j.query_id, j.sample_id)
        if pair in seen_judgment_pairs:
            raise ValueError(f"DUPLICATE_JUDGMENT:{j.query_id}:{j.sample_id}")
        seen_judgment_pairs.add(pair)
        judgments_by_query_all.setdefault(j.query_id, []).append(j)

    eval_queries: list[QuerySpec] = []
    split_judgments_by_query: dict[str, list[JudgmentRecord]] = {}
    for q in sorted(bundle.queries, key=lambda item: item.query_id):
        all_q_judgments = judgments_by_query_all.get(q.query_id, [])
        in_split = [
            j for j in all_q_judgments
            if bundle.split_by_sample_id.get(j.sample_id) == split
        ]
        other_splits = [
            j for j in all_q_judgments
            if bundle.split_by_sample_id.get(j.sample_id) != split
        ]
        if in_split:
            eval_queries.append(q)
            split_judgments_by_query[q.query_id] = in_split
        elif not other_splits:
            # Query has zero judgments in any other split (e.g. pure UNJUDGED query).
            eval_queries.append(q)
            split_judgments_by_query[q.query_id] = []

    hard_negs_by_concept: dict[str, set[str]] = {}
    for t in bundle.triplets:
        if t.split == split:
            hard_negs_by_concept.setdefault(t.concept_id, set()).add(t.negative_sample_id)

    query_digest = validation.dataset_digest
    generation_digest = sha256_digest({"arm_id": arm_id, "space_id": space_id, "split": split})

    per_query: dict[str, QueryEvaluationDetail] = {}
    query_group_ids: dict[str, tuple[str, ...]] = {}

    for q in eval_queries:
        q_judgments = split_judgments_by_query[q.query_id]
        judged_records = [j for j in q_judgments if j.relevance_state in _JUDGED_STATES]
        unknown_judgment_cids = {
            j.sample_id for j in q_judgments if j.relevance_state in _UNKNOWN_STATES
        }
        ranked = normalized_rankings.get(q.query_id, ())

        pop_strict, strict_m, ndcg_scope_strict = _evaluate_single_query_mode(
            q,
            ranked,
            judged_records,
            unknown_judgment_cids,
            mode="strict",
            strict_fail_on_unjudged=strict_fail_on_unjudged,
            query_digest=query_digest,
            generation_digest=generation_digest,
        )
        pop_broad, broad_m, ndcg_scope_broad = _evaluate_single_query_mode(
            q,
            ranked,
            judged_records,
            unknown_judgment_cids,
            mode="broad_inclusive",
            strict_fail_on_unjudged=strict_fail_on_unjudged,
            query_digest=query_digest,
            generation_digest=generation_digest,
        )

        judged_map = {j.sample_id: j for j in judged_records}
        top_10 = ranked[:10]
        unknown_in_top_10 = sum(1 for row in top_10 if row.candidate_id not in judged_map)
        unknown_excluded = sum(1 for row in ranked if row.candidate_id not in judged_map)

        broad_only_top_10 = sum(
            1
            for row in top_10
            if row.candidate_id in judged_map and judged_map[row.candidate_id].relevance_state == "BROAD_ONLY"
        )
        broad_incl_top_10 = sum(
            1
            for row in top_10
            if row.candidate_id in judged_map
            and judged_map[row.candidate_id].relevance_state in ("STRICT", "BROAD_ONLY")
        )

        concept_hard_negs = hard_negs_by_concept.get(q.concept_id or "", set())
        # Prefer explicit split-scoped concept hard negatives when triplets exist;
        # otherwise count IRRELEVANT hits in top 10.
        if concept_hard_negs:
            hard_neg_top_10 = sum(
                1 for row in top_10 if row.candidate_id in concept_hard_negs
            )
        else:
            hard_neg_top_10 = sum(
                1
                for row in top_10
                if row.candidate_id in judged_map
                and judged_map[row.candidate_id].relevance_state == "IRRELEVANT"
            )

        distinct_sources = {
            samples_by_id[row.candidate_id].source_id
            for row in top_10
            if row.candidate_id in samples_by_id
        }

        concept = concepts_by_id.get(q.concept_id) if q.concept_id else None
        concept_family = concept.family if concept is not None else "unknown"

        # Group clusters for bootstrap: use relevant sample group_ids, else all judged sample group_ids, else query_id.
        rel_groups = sorted(
            {
                samples_by_id[j.sample_id].group_id
                for j in judged_records
                if j.relevance_state in ("STRICT", "BROAD_ONLY") and j.sample_id in samples_by_id
            }
        )
        if not rel_groups:
            rel_groups = sorted(
                {
                    samples_by_id[j.sample_id].group_id
                    for j in judged_records
                    if j.sample_id in samples_by_id
                }
            )
        query_group_ids[q.query_id] = tuple(rel_groups) if rel_groups else (q.query_id,)

        ndcg_scope = (
            "JUDGED_SUBSET_ONLY"
            if "JUDGED_SUBSET_ONLY" in (ndcg_scope_strict, ndcg_scope_broad)
            else ndcg_scope_strict
        )

        per_query[q.query_id] = QueryEvaluationDetail(
            query_id=q.query_id,
            modality=q.modality,
            concept_family=concept_family,
            query_language=q.language,
            population_strict=pop_strict,
            population_broad=pop_broad,
            strict_metrics=strict_m,
            broad_metrics=broad_m,
            unknown_in_top_10=unknown_in_top_10,
            unknown_excluded=unknown_excluded,
            broad_only_hits_top_10=broad_only_top_10,
            broad_inclusive_hits_top_10=broad_incl_top_10,
            hard_negative_hits_top_10=hard_neg_top_10,
            ranked_top_10_count=len(top_10),
            source_diversity_at_10=len(distinct_sources),
            ndcg_scope=ndcg_scope,
        )

    all_details = [per_query[q.query_id] for q in eval_queries]
    overall = _aggregate_slice(
        "overall",
        all_details,
        query_group_ids,
        bootstrap_samples=bootstrap_samples,
        bootstrap_seed=bootstrap_seed,
    )

    by_modality: dict[str, SliceEvaluation] = {}
    for mod in sorted({d.modality for d in all_details}):
        by_modality[mod] = _aggregate_slice(
            f"modality:{mod}",
            [d for d in all_details if d.modality == mod],
            query_group_ids,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
        )

    by_concept_family: dict[str, SliceEvaluation] = {}
    for fam in sorted({d.concept_family for d in all_details}):
        by_concept_family[fam] = _aggregate_slice(
            f"concept_family:{fam}",
            [d for d in all_details if d.concept_family == fam],
            query_group_ids,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
        )

    by_query_language: dict[str, SliceEvaluation] = {}
    for lang in sorted({d.query_language for d in all_details}):
        by_query_language[lang] = _aggregate_slice(
            f"query_language:{lang}",
            [d for d in all_details if d.query_language == lang],
            query_group_ids,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
        )

    query_ids_tuple = tuple(q.query_id for q in eval_queries)
    digest_payload = {
        "arm_id": arm_id,
        "space_id": space_id,
        "query_space_id": query_space_id,
        "split": split,
        "dataset_digest": validation.dataset_digest,
        "split_digest": validation.split_digest,
        "query_ids": list(query_ids_tuple),
        "overall": overall.to_dict(),
    }
    report_digest = sha256_digest(digest_payload)

    return ArmEvaluationReport(
        arm_id=arm_id,
        space_id=space_id,
        query_space_id=query_space_id,
        split=split,
        dataset_digest=validation.dataset_digest,
        split_digest=validation.split_digest,
        query_ids=query_ids_tuple,
        synthetic_only=bundle.synthetic_only,
        human_gold_accepted=bundle.human_gold_accepted,
        r3_1_reconciliation_status=R3_1_RECONCILIATION_STATUS,
        overall=overall,
        by_modality=by_modality,
        by_concept_family=by_concept_family,
        by_query_language=by_query_language,
        per_query=per_query,
        report_digest=report_digest,
    )


def compare_arms(
    baseline_report: ArmEvaluationReport,
    candidate_report: ArmEvaluationReport,
    *,
    predeclared_thresholds: PredeclaredThresholds | None = None,
) -> ArmComparisonReport:
    """Compare two arm evaluations over identical frozen dataset/split/queries.

    Preserves negative and inconclusive deltas without dropping regressions.
    Forces ``accepted_efficacy_claim = False`` whenever ``synthetic_only=True``,
    ``r3_1_reconciliation_status`` is not reconciled, ``predeclared_thresholds``
    is ``None``, or group counts are underpowered.
    """
    if baseline_report.dataset_digest != candidate_report.dataset_digest:
        raise ValueError("DATASET_DIGEST_MISMATCH between baseline and candidate reports")
    if baseline_report.split != candidate_report.split:
        raise ValueError("SPLIT_MISMATCH between baseline and candidate reports")
    if baseline_report.query_ids != candidate_report.query_ids:
        raise ValueError("QUERY_IDS_MISMATCH between baseline and candidate reports")

    delta_p_at_5 = candidate_report.overall.strict.p_at_5 - baseline_report.overall.strict.p_at_5
    delta_ndcg_at_10 = candidate_report.overall.strict.ndcg_at_10 - baseline_report.overall.strict.ndcg_at_10
    delta_mrr = candidate_report.overall.strict.mrr - baseline_report.overall.strict.mrr

    broad_scene_delta = {
        "delta_broad_p_at_5": candidate_report.overall.broad_inclusive.p_at_5 - baseline_report.overall.broad_inclusive.p_at_5,
        "delta_broad_ndcg_at_10": candidate_report.overall.broad_inclusive.ndcg_at_10 - baseline_report.overall.broad_inclusive.ndcg_at_10,
        "delta_broad_mrr": candidate_report.overall.broad_inclusive.mrr - baseline_report.overall.broad_inclusive.mrr,
        "delta_broad_only_fraction": candidate_report.overall.broad_only_fraction - baseline_report.overall.broad_only_fraction,
    }

    baseline_slices = baseline_report.slices
    candidate_slices = candidate_report.slices
    slice_deltas: dict[str, dict[str, float]] = {}
    regression_flags: list[str] = []

    for slice_key in sorted(set(baseline_slices) & set(candidate_slices)):
        b_slice = baseline_slices[slice_key]
        c_slice = candidate_slices[slice_key]
        d_p5 = c_slice.strict.p_at_5 - b_slice.strict.p_at_5
        d_ndcg = c_slice.strict.ndcg_at_10 - b_slice.strict.ndcg_at_10
        d_mrr = c_slice.strict.mrr - b_slice.strict.mrr
        d_broad_p5 = c_slice.broad_inclusive.p_at_5 - b_slice.broad_inclusive.p_at_5
        slice_deltas[slice_key] = {
            "delta_p_at_5": d_p5,
            "delta_ndcg_at_10": d_ndcg,
            "delta_mrr": d_mrr,
            "delta_broad_p_at_5": d_broad_p5,
        }
        if d_p5 < 0.0:
            regression_flags.append(f"REGRESSION_P_AT_5:{slice_key}:{d_p5:+.4f}")
        if d_ndcg < 0.0:
            regression_flags.append(f"REGRESSION_NDCG_AT_10:{slice_key}:{d_ndcg:+.4f}")
        if d_broad_p5 < 0.0:
            regression_flags.append(f"REGRESSION_BROAD_P_AT_5:{slice_key}:{d_broad_p5:+.4f}")

    if delta_p_at_5 == 0.0 and delta_ndcg_at_10 == 0.0 and delta_mrr == 0.0:
        regression_flags.append("INCONCLUSIVE_ZERO_DELTA")

    synthetic_only = baseline_report.synthetic_only or candidate_report.synthetic_only
    r3_1_status = (
        candidate_report.r3_1_reconciliation_status
        if candidate_report.r3_1_reconciliation_status == baseline_report.r3_1_reconciliation_status
        else R3_1_RECONCILIATION_STATUS
    )
    # Never accept efficacy claims on synthetic data, without predeclared thresholds,
    # or when group counts are underpowered.
    accepted_efficacy_claim = False
    r3_1_reconciled = r3_1_status in {"RECONCILED", "SUBSTANTIVE_TEXT_EXPORT_RECONCILED"}
    if predeclared_thresholds is None:
        regression_flags.append("THRESHOLDS_NOT_PREDECLARED")
    else:
        cand_power = candidate_report.overall.strict.bootstrap_p_at_5.power_status
        if predeclared_thresholds.require_powered_groups and cand_power == "UNDERPOWERED_EXPLORATORY":
            regression_flags.append("UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION")
        elif (
            not synthetic_only
            and baseline_report.human_gold_accepted
            and candidate_report.human_gold_accepted
            and r3_1_reconciled
            and delta_p_at_5 >= float(predeclared_thresholds.min_strict_p_at_5_gain)
            and delta_ndcg_at_10 >= 0.0
            and broad_scene_delta["delta_broad_p_at_5"]
            >= -float(predeclared_thresholds.max_broad_p_at_5_regression)
        ):
            accepted_efficacy_claim = True

    payload = {
        "baseline_arm_id": baseline_report.arm_id,
        "candidate_arm_id": candidate_report.arm_id,
        "baseline_space_id": baseline_report.space_id,
        "candidate_space_id": candidate_report.space_id,
        "dataset_digest": baseline_report.dataset_digest,
        "split": baseline_report.split,
        "query_ids": list(baseline_report.query_ids),
        "synthetic_only": synthetic_only,
        "r3_1_reconciliation_status": r3_1_status,
        "accepted_efficacy_claim": accepted_efficacy_claim,
        "delta_p_at_5": delta_p_at_5,
        "delta_ndcg_at_10": delta_ndcg_at_10,
        "delta_mrr": delta_mrr,
        "broad_scene_delta": broad_scene_delta,
        "slice_deltas": slice_deltas,
        "regression_flags": regression_flags,
    }
    return ArmComparisonReport(
        baseline_arm_id=baseline_report.arm_id,
        candidate_arm_id=candidate_report.arm_id,
        baseline_space_id=baseline_report.space_id,
        candidate_space_id=candidate_report.space_id,
        dataset_digest=baseline_report.dataset_digest,
        split=baseline_report.split,
        query_ids=baseline_report.query_ids,
        synthetic_only=synthetic_only,
        r3_1_reconciliation_status=r3_1_status,
        accepted_efficacy_claim=accepted_efficacy_claim,
        delta_p_at_5=delta_p_at_5,
        delta_ndcg_at_10=delta_ndcg_at_10,
        delta_mrr=delta_mrr,
        broad_scene_delta=broad_scene_delta,
        slice_deltas=slice_deltas,
        regression_flags=tuple(regression_flags),
        comparison_digest=sha256_digest(payload),
    )


__all__ = [
    "ArmComparisonReport",
    "ArmEvaluationReport",
    "BootstrapCI",
    "ModeMetrics",
    "PredeclaredThresholds",
    "QueryEvaluationDetail",
    "RankedRow",
    "SYNTHETIC_REVIEW_BINARY_THRESHOLD",
    "SliceEvaluation",
    "compare_arms",
    "evaluate_arm_rankings",
    "group_bootstrap_ci",
]
