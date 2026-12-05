"""Offline retrieval evaluation harness with strict UNKNOWN/UNJUDGED preservation.

Reuses:
- ``retrieval_quality.metrics.evaluate`` (canonical offline retrieval metrics)
- ``retrieval_quality.review_input`` (synthetic review constants/boundary reference)
- ``gate1.canonical_json.sha256_digest``
- ``eg2_research.contracts`` & ``eg2_research.provenance``
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
import math
import statistics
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
from gate0.split import relation_components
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
    """Cluster-level bootstrap confidence interval."""

    metric_id: str
    mean: float
    ci_low: float
    ci_high: float
    n_groups: int
    n_boot: int
    power_status: str
    observation_unit: str = "group"
    observation_independence_verified: bool = True
    observation_independence_status: str = "OBSERVATION_INDEPENDENCE_ASSUMED"
    bootstrap_floor_only: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "mean": self.mean,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "n_groups": self.n_groups,
            "n_boot": self.n_boot,
            "power_status": self.power_status,
            "observation_unit": self.observation_unit,
            "observation_independence_verified": self.observation_independence_verified,
            "observation_independence_status": self.observation_independence_status,
            "bootstrap_floor_only": self.bootstrap_floor_only,
        }


def group_bootstrap_ci(
    group_values: Sequence[float],
    *,
    metric_id: str = "P@5",
    n_boot: int = 200,
    seed: int = 20261204,
    alpha: float = 0.05,
    observation_unit: str = "group",
    observation_independence_verified: bool = True,
    observation_independence_status: str = "OBSERVATION_INDEPENDENCE_ASSUMED",
    bootstrap_floor_only: bool = True,
) -> BootstrapCI:
    """Deterministic seeded bootstrap over independent clusters (never row-level).

    Note: ``n_groups >= 10`` yields ``power_status="GROUP_BOOTSTRAP_OBSERVED"``
    as a minimum bootstrap computability floor only (``bootstrap_floor_only=True``);
    adequate statistical power requires explicit ``PowerAssumptionSpec`` via
    ``assess_statistical_power``.
    """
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
            observation_unit=observation_unit,
            observation_independence_verified=observation_independence_verified,
            observation_independence_status=observation_independence_status,
            bootstrap_floor_only=bootstrap_floor_only,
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
        observation_unit=observation_unit,
        observation_independence_verified=observation_independence_verified,
        observation_independence_status=observation_independence_status,
        bootstrap_floor_only=bootstrap_floor_only,
    )


def paired_group_bootstrap_ci(
    baseline_group_values: Mapping[str, float],
    candidate_group_values: Mapping[str, float],
    *,
    metric_id: str = "delta_P@5",
    n_boot: int = 200,
    seed: int = 20261204,
    alpha: float = 0.05,
    observation_unit: str = "explicit_query_cluster",
    observation_independence_verified: bool = False,
    observation_independence_status: str = "UNVERIFIED_QUERY_INDEPENDENCE",
) -> BootstrapCI:
    """Paired cluster-level bootstrap CI over aligned identical cluster keys."""
    if set(baseline_group_values) != set(candidate_group_values):
        raise ValueError(
            "PAIRED_CLUSTER_KEYS_MISMATCH: baseline and candidate cluster keys must match"
        )
    diffs = [
        float(candidate_group_values[key]) - float(baseline_group_values[key])
        for key in sorted(baseline_group_values)
    ]
    return group_bootstrap_ci(
        diffs,
        metric_id=metric_id,
        n_boot=n_boot,
        seed=seed,
        alpha=alpha,
        observation_unit=observation_unit,
        observation_independence_verified=observation_independence_verified,
        observation_independence_status=observation_independence_status,
        bootstrap_floor_only=True,
    )


def _compute_required_groups(
    target_delta: float,
    assumed_sigma_delta: float,
    alpha: float,
    target_power: float,
    two_sided: bool,
) -> int:
    """Compute required group count via normal approximation, failing closed on float64 edge cases."""
    alpha_tail = alpha / 2.0 if two_sided else alpha
    one_minus_alpha = 1.0 - alpha_tail
    if not (0.0 < one_minus_alpha < 1.0):
        raise ValueError(
            "alpha is too small for float64 normal quantile precision (1.0 - alpha_tail not in (0, 1))"
        )
    if not (0.0 < target_power < 1.0):
        raise ValueError("target_power must lie strictly between 0.0 and 1.0 in float64")
    normal = statistics.NormalDist()
    try:
        z_alpha = normal.inv_cdf(one_minus_alpha)
        z_beta = normal.inv_cdf(target_power)
        ratio = (z_alpha + z_beta) * assumed_sigma_delta / target_delta
        if not math.isfinite(ratio):
            raise ValueError("required_groups calculation overflowed to non-finite value")
        req_sq = ratio ** 2
    except (OverflowError, statistics.StatisticsError) as exc:
        raise ValueError(f"required_groups calculation failed: {exc}") from exc
    if not math.isfinite(req_sq):
        raise ValueError("required_groups calculation overflowed to non-finite value")
    return math.ceil(req_sq)


@dataclass(frozen=True)
class PowerAssumptionSpec:
    """Explicit variance, effect-size, and error-rate assumptions for sample-size power checks."""

    target_delta: float
    assumed_sigma_delta: float
    alpha: float = 0.05
    target_power: float = 0.80
    two_sided: bool = True
    design_effect_note: str = ""

    def __post_init__(self) -> None:
        if (
            isinstance(self.target_delta, bool)
            or not math.isfinite(float(self.target_delta))
            or float(self.target_delta) <= 0.0
        ):
            raise ValueError("target_delta must be a finite float > 0.0")
        if (
            isinstance(self.assumed_sigma_delta, bool)
            or not math.isfinite(float(self.assumed_sigma_delta))
            or float(self.assumed_sigma_delta) <= 0.0
        ):
            raise ValueError("assumed_sigma_delta must be a finite float > 0.0")
        if (
            isinstance(self.alpha, bool)
            or not math.isfinite(float(self.alpha))
            or not (0.0 < float(self.alpha) < 1.0)
        ):
            raise ValueError("alpha must lie strictly between 0.0 and 1.0")
        if (
            isinstance(self.target_power, bool)
            or not math.isfinite(float(self.target_power))
            or not (0.0 < float(self.target_power) < 1.0)
        ):
            raise ValueError("target_power must lie strictly between 0.0 and 1.0")
        if float(self.target_power) <= float(self.alpha):
            raise ValueError("target_power must be strictly greater than alpha")
        if not isinstance(self.two_sided, bool):
            raise ValueError("two_sided must be a bool")
        if not isinstance(self.design_effect_note, str):
            raise ValueError("design_effect_note must be a string")
        _compute_required_groups(
            float(self.target_delta),
            float(self.assumed_sigma_delta),
            float(self.alpha),
            float(self.target_power),
            self.two_sided,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_delta": float(self.target_delta),
            "assumed_sigma_delta": float(self.assumed_sigma_delta),
            "alpha": float(self.alpha),
            "target_power": float(self.target_power),
            "two_sided": self.two_sided,
            "design_effect_note": self.design_effect_note,
        }


@dataclass(frozen=True)
class PowerAssessment:
    """Separates minimum bootstrap floor from assumption-backed statistical power."""

    observed_groups: int
    min_bootstrap_groups: int
    required_groups: int | None
    power_status: str
    assumptions_declared: bool
    assumptions_verified: bool
    target_delta: float | None
    assumed_sigma_delta: float | None
    observed_sigma_delta: float | None
    alpha: float | None
    target_power: float | None
    two_sided: bool | None
    design_effect_note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "observed_groups": self.observed_groups,
            "min_bootstrap_groups": self.min_bootstrap_groups,
            "required_groups": self.required_groups,
            "power_status": self.power_status,
            "assumptions_declared": self.assumptions_declared,
            "assumptions_verified": self.assumptions_verified,
            "target_delta": self.target_delta,
            "assumed_sigma_delta": self.assumed_sigma_delta,
            "observed_sigma_delta": self.observed_sigma_delta,
            "alpha": self.alpha,
            "target_power": self.target_power,
            "two_sided": self.two_sided,
            "design_effect_note": self.design_effect_note,
        }


def assess_statistical_power(
    observed_groups: int,
    power_spec: PowerAssumptionSpec | None = None,
    *,
    observed_sigma_delta: float | None = None,
    min_bootstrap_groups: int = 10,
) -> PowerAssessment:
    """Evaluate sample-size power status without conflating >=10 groups with adequate power."""
    if isinstance(observed_groups, bool) or not isinstance(observed_groups, int) or observed_groups < 0:
        raise ValueError("observed_groups must be a non-negative integer")
    if isinstance(min_bootstrap_groups, bool) or not isinstance(min_bootstrap_groups, int) or min_bootstrap_groups < 1:
        raise ValueError("min_bootstrap_groups must be a positive integer")
    if observed_sigma_delta is not None:
        if (
            isinstance(observed_sigma_delta, bool)
            or not math.isfinite(float(observed_sigma_delta))
            or float(observed_sigma_delta) < 0.0
        ):
            raise ValueError("observed_sigma_delta must be None or a finite float >= 0.0")

    if power_spec is None:
        status = (
            "UNDERPOWERED_EXPLORATORY"
            if observed_groups < min_bootstrap_groups
            else "EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED"
        )
        return PowerAssessment(
            observed_groups=observed_groups,
            min_bootstrap_groups=min_bootstrap_groups,
            required_groups=None,
            power_status=status,
            assumptions_declared=False,
            assumptions_verified=False,
            target_delta=None,
            assumed_sigma_delta=None,
            observed_sigma_delta=float(observed_sigma_delta) if observed_sigma_delta is not None else None,
            alpha=None,
            target_power=None,
            two_sided=None,
            design_effect_note="",
        )

    required_groups = _compute_required_groups(
        float(power_spec.target_delta),
        float(power_spec.assumed_sigma_delta),
        float(power_spec.alpha),
        float(power_spec.target_power),
        power_spec.two_sided,
    )
    floor_and_power_met = observed_groups >= max(min_bootstrap_groups, required_groups)
    status = "CONDITIONAL_POWER_ASSUMPTIONS_MET" if floor_and_power_met else "UNDERPOWERED_EXPLORATORY"
    return PowerAssessment(
        observed_groups=observed_groups,
        min_bootstrap_groups=min_bootstrap_groups,
        required_groups=required_groups,
        power_status=status,
        assumptions_declared=True,
        assumptions_verified=floor_and_power_met,
        target_delta=float(power_spec.target_delta),
        assumed_sigma_delta=float(power_spec.assumed_sigma_delta),
        observed_sigma_delta=float(observed_sigma_delta) if observed_sigma_delta is not None else None,
        alpha=float(power_spec.alpha),
        target_power=float(power_spec.target_power),
        two_sided=power_spec.two_sided,
        design_effect_note=power_spec.design_effect_note,
    )


@dataclass(frozen=True)
class CandidateComponentDiagnostic:
    """Per-connected-component pool diagnostic restricted strictly to samples inside one component."""

    component_id: str
    sample_ids: tuple[str, ...]
    component_sample_count: int
    evaluated_query_count: int
    strict_hit_rate_at_5: float
    broad_hit_rate_at_5: float
    hard_negative_hits_top_10: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "component_id": self.component_id,
            "sample_ids": list(self.sample_ids),
            "component_sample_count": self.component_sample_count,
            "evaluated_query_count": self.evaluated_query_count,
            "strict_hit_rate_at_5": self.strict_hit_rate_at_5,
            "broad_hit_rate_at_5": self.broad_hit_rate_at_5,
            "hard_negative_hits_top_10": self.hard_negative_hits_top_10,
        }


@dataclass(frozen=True)
class CandidateClusterDiagnostics:
    """Candidate-pool diagnostics over 6-axis connected components (separate from query independence)."""

    component_count: int
    evaluated_component_count: int
    components: tuple[CandidateComponentDiagnostic, ...]
    bootstrap_strict_hit_at_5: BootstrapCI
    diagnostic_only: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "component_count": self.component_count,
            "evaluated_component_count": self.evaluated_component_count,
            "components": [c.to_dict() for c in self.components],
            "bootstrap_strict_hit_at_5": self.bootstrap_strict_hit_at_5.to_dict(),
            "diagnostic_only": self.diagnostic_only,
        }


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
    observation_independence_verified: bool = False
    observation_independence_status: str = "UNVERIFIED_QUERY_INDEPENDENCE"
    observation_unit: str = "query_id"
    query_cluster_map: dict[str, str] = field(default_factory=dict)
    strict_p_at_5_by_unit: dict[str, float] = field(default_factory=dict)
    candidate_cluster_diagnostics: CandidateClusterDiagnostics | None = None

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
            "observation_independence_verified": self.observation_independence_verified,
            "observation_independence_status": self.observation_independence_status,
            "observation_unit": self.observation_unit,
            "query_cluster_map": dict(self.query_cluster_map),
            "strict_p_at_5_by_unit": dict(self.strict_p_at_5_by_unit),
            "candidate_cluster_diagnostics": (
                self.candidate_cluster_diagnostics.to_dict()
                if self.candidate_cluster_diagnostics is not None
                else None
            ),
        }


@dataclass(frozen=True)
class PredeclaredThresholds:
    """Owner-approved efficacy and noninferiority thresholds frozen before test evaluation."""

    min_strict_p_at_5_gain: float
    max_broad_p_at_5_regression: float
    owner_approved_ref: str
    require_powered_groups: bool = True
    min_mrr_gain: float | None = None
    max_hard_negative_confusion_increase: float | None = None
    critical_slice_noninferiority_bounds: Mapping[str, float] | None = None
    require_paired_ci_positive: bool = False
    min_groups: int = 10
    power_spec: PowerAssumptionSpec | None = None
    min_r0_p_at_5_margin: float | None = None
    max_video_p_at_5_regression: float | None = None
    require_complete_predicate_matrix: bool = True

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
        if self.min_mrr_gain is not None and (
            isinstance(self.min_mrr_gain, bool)
            or not math.isfinite(float(self.min_mrr_gain))
        ):
            raise ValueError("min_mrr_gain must be None or a finite float")
        if self.max_hard_negative_confusion_increase is not None and (
            isinstance(self.max_hard_negative_confusion_increase, bool)
            or not math.isfinite(float(self.max_hard_negative_confusion_increase))
            or float(self.max_hard_negative_confusion_increase) < 0.0
        ):
            raise ValueError("max_hard_negative_confusion_increase must be None or a finite float >= 0.0")
        if self.critical_slice_noninferiority_bounds is not None:
            if not isinstance(self.critical_slice_noninferiority_bounds, Mapping):
                raise ValueError("critical_slice_noninferiority_bounds must be None or a Mapping[str, float]")
            for skey, sbound in self.critical_slice_noninferiority_bounds.items():
                if not isinstance(skey, str) or not skey.strip():
                    raise ValueError("critical_slice_noninferiority_bounds keys must be non-empty strings")
                if isinstance(sbound, bool) or not math.isfinite(float(sbound)) or float(sbound) < 0.0:
                    raise ValueError("critical_slice_noninferiority_bounds values must be finite floats >= 0.0")
        if not isinstance(self.require_paired_ci_positive, bool):
            raise ValueError("require_paired_ci_positive must be a bool")
        if isinstance(self.min_groups, bool) or not isinstance(self.min_groups, int) or self.min_groups < 1:
            raise ValueError("min_groups must be a positive integer")
        if self.power_spec is not None and not isinstance(self.power_spec, PowerAssumptionSpec):
            raise ValueError("power_spec must be None or a PowerAssumptionSpec")
        if self.min_r0_p_at_5_margin is not None and (
            isinstance(self.min_r0_p_at_5_margin, bool)
            or not math.isfinite(float(self.min_r0_p_at_5_margin))
            or float(self.min_r0_p_at_5_margin) < 0.0
        ):
            raise ValueError("min_r0_p_at_5_margin must be None or a finite float >= 0.0")
        if self.max_video_p_at_5_regression is not None and (
            isinstance(self.max_video_p_at_5_regression, bool)
            or not math.isfinite(float(self.max_video_p_at_5_regression))
            or float(self.max_video_p_at_5_regression) < 0.0
        ):
            raise ValueError("max_video_p_at_5_regression must be None or a finite float >= 0.0")
        if not isinstance(self.require_complete_predicate_matrix, bool):
            raise ValueError("require_complete_predicate_matrix must be a bool")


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
    delta_hard_negative_confusion_rate: float = 0.0
    paired_group_delta_p_at_5_ci: BootstrapCI | None = None
    predicate_results: dict[str, bool] = field(default_factory=dict)
    power_assessment: dict[str, Any] | None = None
    observation_independence_verified: bool = False
    observation_independence_status: str = "UNVERIFIED_QUERY_INDEPENDENCE"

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
            "delta_hard_negative_confusion_rate": self.delta_hard_negative_confusion_rate,
            "paired_group_delta_p_at_5_ci": (
                self.paired_group_delta_p_at_5_ci.to_dict()
                if self.paired_group_delta_p_at_5_ci is not None
                else None
            ),
            "predicate_results": dict(self.predicate_results),
            "power_assessment": (
                dict(self.power_assessment) if self.power_assessment is not None else None
            ),
            "observation_independence_verified": self.observation_independence_verified,
            "observation_independence_status": self.observation_independence_status,
        }


@dataclass(frozen=True)
class FT1PredicateMatrixReport:
    """Complete multi-arm FT1 Go/No-Go predicate evaluation across B1, FT1, B0, R0, and video."""

    accepted_efficacy_claim: bool
    b1_vs_ft1: ArmComparisonReport
    r0_vs_ft1: ArmComparisonReport | None
    video_b0_vs_ft1: ArmComparisonReport | None
    image_only_space_scoped: bool
    predicate_results: dict[str, bool]
    regression_flags: tuple[str, ...]
    power_assessment: dict[str, Any] | None
    matrix_digest: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted_efficacy_claim": self.accepted_efficacy_claim,
            "b1_vs_ft1": self.b1_vs_ft1.to_dict(),
            "r0_vs_ft1": self.r0_vs_ft1.to_dict() if self.r0_vs_ft1 is not None else None,
            "video_b0_vs_ft1": (
                self.video_b0_vs_ft1.to_dict() if self.video_b0_vs_ft1 is not None else None
            ),
            "image_only_space_scoped": self.image_only_space_scoped,
            "predicate_results": dict(self.predicate_results),
            "regression_flags": list(self.regression_flags),
            "power_assessment": (
                dict(self.power_assessment) if self.power_assessment is not None else None
            ),
            "matrix_digest": self.matrix_digest,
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
    unit_by_query: Mapping[str, str],
    *,
    bootstrap_samples: int,
    bootstrap_seed: int,
    observation_unit: str,
    observation_independence_verified: bool,
    observation_independence_status: str,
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
                observation_unit=observation_unit,
                observation_independence_verified=observation_independence_verified,
                observation_independence_status=observation_independence_status,
                bootstrap_floor_only=True,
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

        # Strict 1:1 aggregation per unit (either explicit_query_cluster or query_id; zero candidate fan-out).
        group_p5_map: dict[str, list[float]] = {}
        for d in sorted(scored, key=lambda item: item.query_id):
            m = d.strict_metrics if mode == "strict" else d.broad_metrics
            assert m is not None
            unit_key = unit_by_query.get(d.query_id, d.query_id)
            group_p5_map.setdefault(unit_key, []).append(float(m["P@5"]))
        group_means = [
            sum(vals) / len(vals)
            for _, vals in sorted(group_p5_map.items())
        ]
        ci = group_bootstrap_ci(
            group_means,
            metric_id="P@5",
            n_boot=bootstrap_samples,
            seed=bootstrap_seed,
            observation_unit=observation_unit,
            observation_independence_verified=observation_independence_verified,
            observation_independence_status=observation_independence_status,
            bootstrap_floor_only=True,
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


def _build_split_candidate_components(
    bundle: DatasetBundle,
    split: str,
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Partition split samples into 6-axis connected components using gate0.split.relation_components."""
    split_samples = [
        s for s in bundle.samples if bundle.split_by_sample_id.get(s.sample_id) == split
    ]
    if not split_samples:
        return ()

    sample_ids = sorted(s.sample_id for s in split_samples)
    split_sid_set = set(sample_ids)
    by_source_id: dict[str, list[str]] = defaultdict(list)
    by_revision_sha: dict[str, list[str]] = defaultdict(list)
    by_group_id: dict[str, list[str]] = defaultdict(list)
    by_performer_group: dict[str, list[str]] = defaultdict(list)
    by_session_id: dict[str, list[str]] = defaultdict(list)
    by_derived_from: dict[str, list[str]] = defaultdict(list)

    for sample in split_samples:
        by_source_id[sample.source_id].append(sample.sample_id)
        by_revision_sha[sample.source_revision_sha256].append(sample.sample_id)
        by_group_id[sample.group_id].append(sample.sample_id)
        by_performer_group[sample.performer_group_id].append(sample.sample_id)
        by_session_id[sample.session_id].append(sample.sample_id)
        if sample.derived_from_asset_id is not None:
            by_derived_from[sample.derived_from_asset_id].append(sample.sample_id)

    edges: list[tuple[str, str]] = []
    for bucket in (
        by_source_id,
        by_revision_sha,
        by_group_id,
        by_performer_group,
        by_session_id,
        by_derived_from,
    ):
        for members in bucket.values():
            if len(members) > 1:
                head = members[0]
                for other in members[1:]:
                    edges.append((head, other))

    for sample in split_samples:
        parent_ref = sample.derived_from_asset_id
        if parent_ref is None:
            continue
        if parent_ref in split_sid_set:
            edges.append((sample.sample_id, parent_ref))
        for source_match in by_source_id.get(parent_ref, ()):
            edges.append((sample.sample_id, source_match))

    comps = relation_components(sample_ids, edges)
    return tuple((f"cc_{idx:04d}", tuple(comp)) for idx, comp in enumerate(comps))


def _resolve_hard_negatives_by_concept(
    bundle: DatasetBundle,
    split: str,
    split_judgments_by_query: Mapping[str, Sequence[JudgmentRecord]],
    explicit_overrides: Mapping[str, AbstractSet[str]] | None,
) -> dict[str, set[str]]:
    """Resolve hard-negative sample IDs per concept_id on ``split`` in priority order.

    1. Explicit ``hard_negative_sample_ids_by_concept[c_id]`` override.
    2. Split-scoped ``TripletRecord.negative_sample_id`` (``t.split == split``).
    3. ``ConceptSpec.hard_negatives`` (direct sample_id in split, or concept_id/canonical_fr
       resolved to split samples carrying STRICT/BROAD_ONLY judgments on that concept).
    """
    samples_in_split = {
        s.sample_id for s in bundle.samples if bundle.split_by_sample_id.get(s.sample_id) == split
    }
    concepts_by_id = {c.concept_id: c for c in bundle.concepts}
    concept_id_by_fr = {c.canonical_fr: c.concept_id for c in bundle.concepts}

    positive_samples_by_concept: dict[str, set[str]] = defaultdict(set)
    for q in bundle.queries:
        if not q.concept_id:
            continue
        for j in split_judgments_by_query.get(q.query_id, ()):
            if j.sample_id in samples_in_split and j.relevance_state in ("STRICT", "BROAD_ONLY"):
                positive_samples_by_concept[q.concept_id].add(j.sample_id)

    split_triplet_negs: dict[str, set[str]] = defaultdict(set)
    for t in bundle.triplets:
        if t.split == split:
            split_triplet_negs[t.concept_id].add(t.negative_sample_id)

    resolved: dict[str, set[str]] = {}
    all_cids = set(concepts_by_id) | set(split_triplet_negs)
    if explicit_overrides:
        all_cids |= set(explicit_overrides)

    for cid in all_cids:
        if explicit_overrides and cid in explicit_overrides and explicit_overrides[cid]:
            resolved[cid] = set(explicit_overrides[cid])
            continue
        if split_triplet_negs.get(cid):
            resolved[cid] = set(split_triplet_negs[cid])
            continue
        concept = concepts_by_id.get(cid)
        if concept is None:
            continue
        hn_set: set[str] = set()
        for entry in concept.hard_negatives:
            if entry in samples_in_split:
                hn_set.add(entry)
            else:
                target_cid = (
                    entry
                    if entry in concepts_by_id
                    else concept_id_by_fr.get(entry)
                )
                if target_cid:
                    hn_set.update(positive_samples_by_concept.get(target_cid, ()))
        if hn_set:
            resolved[cid] = hn_set

    return resolved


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
    query_group_ids: Mapping[str, str] | None = None,
    hard_negative_sample_ids_by_concept: Mapping[str, AbstractSet[str]] | None = None,
    required_splits: frozenset[str] = SPLIT_NAMES,
    extra_group_axes: Mapping[str, Mapping[str, str]] | None = None,
) -> ArmEvaluationReport:
    """Evaluate one arm's ranked outputs against a validated group-disjoint DatasetBundle."""
    if split not in SPLIT_NAMES:
        raise ValueError(f"INVALID_SPLIT:{split!r}")
    assert_query_candidate_compatible(query_space_id, space_id)

    validation = validate_dataset_bundle(
        bundle,
        require_training_rights=False,
        required_splits=required_splits,
        extra_group_axes=extra_group_axes,
    )
    if not validation.valid:
        raise ValueError(f"INVALID_DATASET_BUNDLE: {'; '.join(validation.errors)}")

    if query_group_ids is not None:
        if not isinstance(query_group_ids, Mapping):
            raise ValueError(
                "INVALID_QUERY_GROUP_IDS: query_group_ids must be a Mapping[str, str]"
            )
        for q_key, cluster_val in query_group_ids.items():
            if not isinstance(q_key, str) or not q_key.strip():
                raise ValueError(
                    "INVALID_QUERY_GROUP_IDS: query_group_ids keys must be non-empty strings"
                )
            if not isinstance(cluster_val, str) or not cluster_val.strip():
                raise ValueError(
                    f"INVALID_QUERY_GROUP_IDS: cluster ID for {q_key!r} must be a non-empty string, got {type(cluster_val).__name__}"
                )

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

    hard_negs_by_concept = _resolve_hard_negatives_by_concept(
        bundle,
        split,
        split_judgments_by_query,
        hard_negative_sample_ids_by_concept,
    )

    query_digest = validation.dataset_digest
    generation_digest = sha256_digest({"arm_id": arm_id, "space_id": space_id, "split": split})

    per_query: dict[str, QueryEvaluationDetail] = {}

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
        # Prefer explicit override / split triplets / ConceptSpec hard negatives when present;
        # otherwise fall back to IRRELEVANT hits in top 10.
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
    split_components = _build_split_candidate_components(bundle, split)
    comp_id_by_sid = {
        sid: comp_id
        for comp_id, comp_sids in split_components
        for sid in comp_sids
    }

    # Build separate CandidateClusterDiagnostics over 6-axis connected components.
    comp_diags: list[CandidateComponentDiagnostic] = []
    for comp_id, comp_sids in split_components:
        comp_sid_set = set(comp_sids)
        comp_eval_count = 0
        comp_strict_hits = 0
        comp_broad_hits = 0
        comp_hn_hits = 0
        for q in eval_queries:
            comp_judged_records = [
                j
                for j in split_judgments_by_query[q.query_id]
                if j.sample_id in comp_sid_set and j.relevance_state in _JUDGED_STATES
            ]
            if not comp_judged_records:
                continue
            comp_eval_count += 1
            comp_judged_map = {j.sample_id: j for j in comp_judged_records}
            comp_ranked = [
                r for r in normalized_rankings.get(q.query_id, ()) if r.candidate_id in comp_sid_set
            ]
            if any(
                r.candidate_id in comp_judged_map
                and comp_judged_map[r.candidate_id].relevance_state == "STRICT"
                for r in comp_ranked[:5]
            ):
                comp_strict_hits += 1
            if any(
                r.candidate_id in comp_judged_map
                and comp_judged_map[r.candidate_id].relevance_state in ("STRICT", "BROAD_ONLY")
                for r in comp_ranked[:5]
            ):
                comp_broad_hits += 1
            concept_hard_negs = hard_negs_by_concept.get(q.concept_id or "", set())
            if concept_hard_negs:
                comp_hn_hits += sum(
                    1 for r in comp_ranked[:10] if r.candidate_id in concept_hard_negs
                )
            else:
                comp_hn_hits += sum(
                    1
                    for r in comp_ranked[:10]
                    if r.candidate_id in comp_judged_map
                    and comp_judged_map[r.candidate_id].relevance_state == "IRRELEVANT"
                )
        comp_diags.append(
            CandidateComponentDiagnostic(
                component_id=comp_id,
                sample_ids=comp_sids,
                component_sample_count=len(comp_sids),
                evaluated_query_count=comp_eval_count,
                strict_hit_rate_at_5=(
                    float(comp_strict_hits) / float(comp_eval_count)
                    if comp_eval_count > 0
                    else 0.0
                ),
                broad_hit_rate_at_5=(
                    float(comp_broad_hits) / float(comp_eval_count)
                    if comp_eval_count > 0
                    else 0.0
                ),
                hard_negative_hits_top_10=comp_hn_hits,
            )
        )
    eval_comp_rates = [c.strict_hit_rate_at_5 for c in comp_diags if c.evaluated_query_count > 0]
    candidate_cluster_diagnostics = CandidateClusterDiagnostics(
        component_count=len(comp_diags),
        evaluated_component_count=len(eval_comp_rates),
        components=tuple(comp_diags),
        bootstrap_strict_hit_at_5=group_bootstrap_ci(
            eval_comp_rates,
            metric_id="component_strict_hit@5",
            n_boot=bootstrap_samples,
            seed=bootstrap_seed,
            observation_unit="candidate_connected_component",
            observation_independence_verified=False,
            observation_independence_status="CANDIDATE_CLUSTER_POOL_DIAGNOSTIC_ONLY",
            bootstrap_floor_only=True,
        ),
        diagnostic_only=True,
    )

    scored_qids = {
        d.query_id
        for d in all_details
        if d.strict_metrics is not None or d.broad_metrics is not None
    }
    if query_group_ids is not None:
        missing_qids = sorted(scored_qids - set(query_group_ids))
        if missing_qids:
            raise ValueError(
                f"INVALID_QUERY_GROUP_IDS: missing cluster assignment for scored query_id(s): {missing_qids}"
            )
        unit_by_query = {
            d.query_id: query_group_ids[d.query_id].strip()
            for d in all_details
            if d.query_id in query_group_ids
        }
        observation_independence_verified = True
        observation_unit = "explicit_query_cluster"
        observation_independence_status = "EXPLICIT_QUERY_CLUSTER_MAP"
        query_cluster_map = {
            qid: unit_by_query[qid]
            for qid in sorted(unit_by_query)
        }
    else:
        unit_by_query = {d.query_id: d.query_id for d in all_details}
        observation_independence_verified = False
        observation_unit = "query_id"
        comps_per_query: dict[str, set[str]] = defaultdict(set)
        queries_per_sample: dict[str, set[str]] = defaultdict(set)
        for qid in scored_qids:
            for j in split_judgments_by_query.get(qid, ()):
                if j.relevance_state not in _JUDGED_STATES:
                    continue
                queries_per_sample[j.sample_id].add(qid)
                if j.sample_id in comp_id_by_sid:
                    comps_per_query[qid].add(comp_id_by_sid[j.sample_id])
        has_multi_component_fanout = any(len(cids) > 1 for cids in comps_per_query.values())
        has_shared_candidate_pool = any(len(qids) > 1 for qids in queries_per_sample.values())
        observation_independence_status = (
            "SHARED_POOL_MULTI_GROUP_FANOUT_BLOCKED"
            if (has_multi_component_fanout or has_shared_candidate_pool)
            else "UNVERIFIED_QUERY_INDEPENDENCE"
        )
        query_cluster_map = {}

    overall = _aggregate_slice(
        "overall",
        all_details,
        unit_by_query,
        bootstrap_samples=bootstrap_samples,
        bootstrap_seed=bootstrap_seed,
        observation_unit=observation_unit,
        observation_independence_verified=observation_independence_verified,
        observation_independence_status=observation_independence_status,
    )

    unit_p5_vals: dict[str, list[float]] = {}
    for d in sorted(all_details, key=lambda item: item.query_id):
        if d.strict_metrics is not None:
            unit_key = unit_by_query.get(d.query_id, d.query_id)
            unit_p5_vals.setdefault(unit_key, []).append(float(d.strict_metrics["P@5"]))
    strict_p_at_5_by_unit = {
        unit_key: sum(vals) / len(vals)
        for unit_key, vals in sorted(unit_p5_vals.items())
    }

    by_modality: dict[str, SliceEvaluation] = {}
    for mod in sorted({d.modality for d in all_details}):
        by_modality[mod] = _aggregate_slice(
            f"modality:{mod}",
            [d for d in all_details if d.modality == mod],
            unit_by_query,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
            observation_unit=observation_unit,
            observation_independence_verified=observation_independence_verified,
            observation_independence_status=observation_independence_status,
        )

    by_concept_family: dict[str, SliceEvaluation] = {}
    for fam in sorted({d.concept_family for d in all_details}):
        by_concept_family[fam] = _aggregate_slice(
            f"concept_family:{fam}",
            [d for d in all_details if d.concept_family == fam],
            unit_by_query,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
            observation_unit=observation_unit,
            observation_independence_verified=observation_independence_verified,
            observation_independence_status=observation_independence_status,
        )

    by_query_language: dict[str, SliceEvaluation] = {}
    for lang in sorted({d.query_language for d in all_details}):
        by_query_language[lang] = _aggregate_slice(
            f"query_language:{lang}",
            [d for d in all_details if d.query_language == lang],
            unit_by_query,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=bootstrap_seed,
            observation_unit=observation_unit,
            observation_independence_verified=observation_independence_verified,
            observation_independence_status=observation_independence_status,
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
        observation_independence_verified=observation_independence_verified,
        observation_independence_status=observation_independence_status,
        observation_unit=observation_unit,
        query_cluster_map=query_cluster_map,
        strict_p_at_5_by_unit=strict_p_at_5_by_unit,
        candidate_cluster_diagnostics=candidate_cluster_diagnostics,
    )


def compare_arms(
    baseline_report: ArmEvaluationReport,
    candidate_report: ArmEvaluationReport,
    *,
    predeclared_thresholds: PredeclaredThresholds | None = None,
) -> ArmComparisonReport:
    """Compare two arm evaluations over identical frozen dataset/split/queries.

    Preserves negative and inconclusive deltas without dropping regressions.
    Fails closed on synthetic data, unverified observation independence,
    unreconciled R3.1 status, missing predeclared thresholds, incomplete FT1
    predicate matrix, unverified statistical power assumptions, or regressions
    across MRR, hard-negative confusion, or critical slices.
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
    delta_hard_negative_confusion_rate = (
        candidate_report.overall.hard_negative_confusion_rate
        - baseline_report.overall.hard_negative_confusion_rate
    )

    broad_scene_delta = {
        "delta_broad_p_at_5": candidate_report.overall.broad_inclusive.p_at_5 - baseline_report.overall.broad_inclusive.p_at_5,
        "delta_broad_ndcg_at_10": candidate_report.overall.broad_inclusive.ndcg_at_10 - baseline_report.overall.broad_inclusive.ndcg_at_10,
        "delta_broad_mrr": candidate_report.overall.broad_inclusive.mrr - baseline_report.overall.broad_inclusive.mrr,
        "delta_broad_only_fraction": candidate_report.overall.broad_only_fraction - baseline_report.overall.broad_only_fraction,
    }

    obs_indep_verified = bool(
        baseline_report.observation_independence_verified
        and candidate_report.observation_independence_verified
    )
    if (
        baseline_report.observation_independence_status
        == candidate_report.observation_independence_status
    ):
        obs_indep_status = candidate_report.observation_independence_status
    elif obs_indep_verified:
        obs_indep_status = candidate_report.observation_independence_status
    else:
        obs_indep_status = (
            f"MIXED:{baseline_report.observation_independence_status}"
            f"|{candidate_report.observation_independence_status}"
        )

    cluster_map_mismatch = (
        (
            obs_indep_verified
            and baseline_report.query_cluster_map != candidate_report.query_cluster_map
        )
        or (
            (bool(baseline_report.query_cluster_map) or bool(candidate_report.query_cluster_map))
            and baseline_report.query_cluster_map != candidate_report.query_cluster_map
        )
    )

    paired_ci: BootstrapCI | None = None
    if (
        not cluster_map_mismatch
        and baseline_report.strict_p_at_5_by_unit
        and candidate_report.strict_p_at_5_by_unit
        and set(baseline_report.strict_p_at_5_by_unit) == set(candidate_report.strict_p_at_5_by_unit)
    ):
        paired_ci = paired_group_bootstrap_ci(
            baseline_report.strict_p_at_5_by_unit,
            candidate_report.strict_p_at_5_by_unit,
            metric_id="delta_P@5",
            n_boot=candidate_report.overall.strict.bootstrap_p_at_5.n_boot,
            observation_unit=candidate_report.observation_unit,
            observation_independence_verified=obs_indep_verified,
            observation_independence_status=obs_indep_status,
        )

    baseline_slices = baseline_report.slices
    candidate_slices = candidate_report.slices
    slice_deltas: dict[str, dict[str, float]] = {}
    regression_flags: list[str] = []
    if cluster_map_mismatch:
        regression_flags.append("QUERY_CLUSTER_MAP_MISMATCH")

    for slice_key in sorted(set(baseline_slices) & set(candidate_slices)):
        b_slice = baseline_slices[slice_key]
        c_slice = candidate_slices[slice_key]
        d_p5 = c_slice.strict.p_at_5 - b_slice.strict.p_at_5
        d_ndcg = c_slice.strict.ndcg_at_10 - b_slice.strict.ndcg_at_10
        d_mrr = c_slice.strict.mrr - b_slice.strict.mrr
        d_broad_p5 = c_slice.broad_inclusive.p_at_5 - b_slice.broad_inclusive.p_at_5
        d_hn = c_slice.hard_negative_confusion_rate - b_slice.hard_negative_confusion_rate
        slice_deltas[slice_key] = {
            "delta_p_at_5": d_p5,
            "delta_ndcg_at_10": d_ndcg,
            "delta_mrr": d_mrr,
            "delta_broad_p_at_5": d_broad_p5,
            "delta_hard_negative_confusion_rate": d_hn,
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
    accepted_efficacy_claim = False
    r3_1_reconciled = r3_1_status in {"RECONCILED", "SUBSTANTIVE_TEXT_EXPORT_RECONCILED"}
    predicate_results: dict[str, bool] = {}
    power_assessment_dict: dict[str, Any] | None = None

    if predeclared_thresholds is None:
        regression_flags.append("THRESHOLDS_NOT_PREDECLARED")
        if delta_hard_negative_confusion_rate > 0.0:
            regression_flags.append(
                f"REGRESSION_HARD_NEGATIVE_CONFUSION:{delta_hard_negative_confusion_rate:+.4f}"
            )
    else:
        base_groups = baseline_report.overall.strict.bootstrap_p_at_5.n_groups
        cand_groups = candidate_report.overall.strict.bootstrap_p_at_5.n_groups
        base_power = assess_statistical_power(
            base_groups,
            predeclared_thresholds.power_spec,
            min_bootstrap_groups=predeclared_thresholds.min_groups,
        )
        cand_power = assess_statistical_power(
            cand_groups,
            predeclared_thresholds.power_spec,
            min_bootstrap_groups=predeclared_thresholds.min_groups,
        )
        power_assessment_dict = {
            "baseline": base_power.to_dict(),
            "candidate": cand_power.to_dict(),
        }

        predicate_results["non_synthetic"] = not synthetic_only
        predicate_results["human_gold_accepted"] = bool(
            baseline_report.human_gold_accepted and candidate_report.human_gold_accepted
        )
        predicate_results["r3_1_reconciled"] = r3_1_reconciled
        predicate_results["observation_independence_verified"] = obs_indep_verified and not cluster_map_mismatch
        predicate_results["query_cluster_map_aligned"] = not cluster_map_mismatch
        if not obs_indep_verified:
            regression_flags.append("UNVERIFIED_OBSERVATION_INDEPENDENCE_BLOCKS_PROMOTION")

        power_gate_ok = True
        if predeclared_thresholds.require_powered_groups:
            cand_under = (
                cand_groups < predeclared_thresholds.min_groups
                or candidate_report.overall.strict.bootstrap_p_at_5.power_status == "UNDERPOWERED_EXPLORATORY"
                or cand_power.power_status == "UNDERPOWERED_EXPLORATORY"
            )
            base_under = (
                base_groups < predeclared_thresholds.min_groups
                or baseline_report.overall.strict.bootstrap_p_at_5.power_status == "UNDERPOWERED_EXPLORATORY"
                or base_power.power_status == "UNDERPOWERED_EXPLORATORY"
            )
            if cand_under:
                regression_flags.append("UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION")
                power_gate_ok = False
            if base_under:
                regression_flags.append("BASELINE_UNDERPOWERED_BLOCKS_PROMOTION")
                power_gate_ok = False
            if (
                base_power.power_status != "CONDITIONAL_POWER_ASSUMPTIONS_MET"
                or cand_power.power_status != "CONDITIONAL_POWER_ASSUMPTIONS_MET"
            ):
                regression_flags.append("POWER_ASSUMPTIONS_UNVERIFIED_BLOCKS_PROMOTION")
                power_gate_ok = False
        predicate_results["powered_independent_groups"] = power_gate_ok

        primary_ok = delta_p_at_5 >= float(predeclared_thresholds.min_strict_p_at_5_gain)
        predicate_results["primary_strict_p_at_5_gain"] = primary_ok

        paired_ci_ok = True
        if predeclared_thresholds.require_paired_ci_positive:
            paired_ci_ok = paired_ci is not None and paired_ci.ci_low > 0.0
            if not paired_ci_ok:
                regression_flags.append("PAIRED_CI_NOT_POSITIVE")
        predicate_results["paired_group_ci_positive"] = paired_ci_ok

        ndcg_ok = delta_ndcg_at_10 >= 0.0
        predicate_results["ndcg_at_10_non_regression"] = ndcg_ok

        mrr_ok = True
        if predeclared_thresholds.min_mrr_gain is not None:
            mrr_ok = delta_mrr >= float(predeclared_thresholds.min_mrr_gain)
            if not mrr_ok:
                regression_flags.append("MRR_GAIN_BELOW_THRESHOLD")
        predicate_results["mrr_gain"] = mrr_ok

        overall_broad_ok = (
            broad_scene_delta["delta_broad_p_at_5"]
            >= -float(predeclared_thresholds.max_broad_p_at_5_regression)
        )
        predicate_results["overall_broad_noninferiority"] = overall_broad_ok

        critical_slices_ok = True
        if predeclared_thresholds.critical_slice_noninferiority_bounds:
            for slice_key, max_reg in sorted(
                predeclared_thresholds.critical_slice_noninferiority_bounds.items()
            ):
                if (
                    slice_key not in baseline_slices
                    or slice_key not in candidate_slices
                    or baseline_slices[slice_key].broad_inclusive.evaluated_query_count == 0
                    or candidate_slices[slice_key].broad_inclusive.evaluated_query_count == 0
                ):
                    regression_flags.append(f"MISSING_CRITICAL_SLICE:{slice_key}")
                    critical_slices_ok = False
                elif slice_deltas[slice_key]["delta_broad_p_at_5"] < -float(max_reg):
                    regression_flags.append(f"CRITICAL_SLICE_REGRESSION:{slice_key}")
                    critical_slices_ok = False
        predicate_results["critical_slices_noninferiority"] = critical_slices_ok

        max_hn_inc = predeclared_thresholds.max_hard_negative_confusion_increase
        hn_ok = True
        if max_hn_inc is not None:
            if delta_hard_negative_confusion_rate > float(max_hn_inc):
                regression_flags.append(
                    f"REGRESSION_HARD_NEGATIVE_CONFUSION:{delta_hard_negative_confusion_rate:+.4f}"
                )
                hn_ok = False
        elif delta_hard_negative_confusion_rate > 0.0:
            regression_flags.append(
                f"REGRESSION_HARD_NEGATIVE_CONFUSION:{delta_hard_negative_confusion_rate:+.4f}"
            )
            hn_ok = False
        predicate_results["hard_negative_confusion_guard"] = hn_ok

        pairwise_matrix_complete = (
            predeclared_thresholds.min_mrr_gain is not None
            and predeclared_thresholds.max_hard_negative_confusion_increase is not None
            and bool(predeclared_thresholds.critical_slice_noninferiority_bounds)
            and predeclared_thresholds.require_paired_ci_positive
            and (
                predeclared_thresholds.power_spec is not None
                or not predeclared_thresholds.require_powered_groups
            )
        )
        if predeclared_thresholds.require_complete_predicate_matrix:
            if not pairwise_matrix_complete:
                regression_flags.append("INCOMPLETE_FT1_PREDICATE_MATRIX")
            regression_flags.append("MULTI_ARM_PREDICATES_REQUIRE_MATRIX_EVALUATOR")
            predicate_results["pairwise_predicate_matrix_complete"] = pairwise_matrix_complete
            predicate_results["multi_arm_matrix_evaluated"] = False
            accepted_efficacy_claim = False
        else:
            accepted_efficacy_claim = all(predicate_results.values())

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
        "delta_hard_negative_confusion_rate": delta_hard_negative_confusion_rate,
        "broad_scene_delta": broad_scene_delta,
        "slice_deltas": slice_deltas,
        "paired_group_delta_p_at_5_ci": (
            paired_ci.to_dict() if paired_ci is not None else None
        ),
        "predicate_results": predicate_results,
        "power_assessment": power_assessment_dict,
        "observation_independence_verified": obs_indep_verified,
        "observation_independence_status": obs_indep_status,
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
        delta_hard_negative_confusion_rate=delta_hard_negative_confusion_rate,
        paired_group_delta_p_at_5_ci=paired_ci,
        predicate_results=predicate_results,
        power_assessment=power_assessment_dict,
        observation_independence_verified=obs_indep_verified,
        observation_independence_status=obs_indep_status,
    )


def evaluate_ft1_predicate_matrix(
    b1_report: ArmEvaluationReport,
    ft1_report: ArmEvaluationReport,
    *,
    predeclared_thresholds: PredeclaredThresholds | None,
    b0_report: ArmEvaluationReport | None = None,
    r0_report: ArmEvaluationReport | None = None,
    video_baseline_report: ArmEvaluationReport | None = None,
    video_candidate_report: ArmEvaluationReport | None = None,
    image_only_space_scoped: bool = False,
) -> FT1PredicateMatrixReport:
    """Evaluate all 7 proposed FT1 Go / No-Go predicates across B1, FT1, optional B0, R0, and video."""
    from dataclasses import replace

    flags: list[str] = []
    if predeclared_thresholds is None:
        b1_vs_ft1 = compare_arms(b1_report, ft1_report, predeclared_thresholds=None)
        flags.extend(b1_vs_ft1.regression_flags)
        pred_results = {"thresholds_predeclared": False}
        payload = {
            "accepted_efficacy_claim": False,
            "b1_vs_ft1": b1_vs_ft1.comparison_digest,
            "r0_vs_ft1": None,
            "video_b0_vs_ft1": None,
            "image_only_space_scoped": image_only_space_scoped,
            "predicate_results": pred_results,
            "regression_flags": flags,
        }
        return FT1PredicateMatrixReport(
            accepted_efficacy_claim=False,
            b1_vs_ft1=b1_vs_ft1,
            r0_vs_ft1=None,
            video_b0_vs_ft1=None,
            image_only_space_scoped=image_only_space_scoped,
            predicate_results=pred_results,
            regression_flags=tuple(flags),
            power_assessment=None,
            matrix_digest=sha256_digest(payload),
        )

    pairwise_thresh = replace(predeclared_thresholds, require_complete_predicate_matrix=False)
    b1_vs_ft1 = compare_arms(b1_report, ft1_report, predeclared_thresholds=pairwise_thresh)
    flags.extend(b1_vs_ft1.regression_flags)
    pred_results = dict(b1_vs_ft1.predicate_results)

    pairwise_complete = (
        predeclared_thresholds.min_mrr_gain is not None
        and predeclared_thresholds.max_hard_negative_confusion_increase is not None
        and bool(predeclared_thresholds.critical_slice_noninferiority_bounds)
        and predeclared_thresholds.require_paired_ci_positive
        and (
            predeclared_thresholds.power_spec is not None
            or not predeclared_thresholds.require_powered_groups
        )
    )
    if predeclared_thresholds.require_complete_predicate_matrix and not pairwise_complete:
        flags.append("INCOMPLETE_FT1_PREDICATE_MATRIX")
        pred_results["pairwise_predicate_matrix_complete"] = False

    if b0_report is not None:
        b0_vs_ft1 = compare_arms(b0_report, ft1_report, predeclared_thresholds=pairwise_thresh)
        b0_ranking_ok = (
            b0_vs_ft1.delta_ndcg_at_10 >= 0.0
            and (
                predeclared_thresholds.min_mrr_gain is None
                or b0_vs_ft1.delta_mrr >= float(predeclared_thresholds.min_mrr_gain)
            )
        )
        if not b0_ranking_ok:
            flags.append("B0_RANKING_NONREGRESSION_FAILED")
        pred_results["b0_ranking_quality"] = b0_ranking_ok
        if not b0_vs_ft1.predicate_results.get("critical_slices_noninferiority", True):
            flags.append("B0_CRITICAL_SLICE_REGRESSION")
            pred_results["b0_critical_slices_noninferiority"] = False

    r0_vs_ft1: ArmComparisonReport | None = None
    if predeclared_thresholds.min_r0_p_at_5_margin is None:
        if predeclared_thresholds.require_complete_predicate_matrix:
            flags.append("MISSING_R0_MARGIN_THRESHOLD")
            pred_results["r0_cost_justification_gate"] = False
    elif r0_report is None:
        flags.append("MISSING_R0_COMPARATOR_REPORT")
        pred_results["r0_cost_justification_gate"] = False
    else:
        r0_vs_ft1 = compare_arms(r0_report, ft1_report, predeclared_thresholds=None)
        r0_margin_ok = r0_vs_ft1.delta_p_at_5 >= float(predeclared_thresholds.min_r0_p_at_5_margin)
        if not r0_margin_ok:
            flags.append("R0_MARGIN_BELOW_THRESHOLD")
        if not r0_report.observation_independence_verified:
            flags.append("R0_UNVERIFIED_OBSERVATION_INDEPENDENCE")
            r0_margin_ok = False
        pred_results["r0_cost_justification_gate"] = r0_margin_ok

    video_b0_vs_ft1: ArmComparisonReport | None = None
    if image_only_space_scoped:
        pred_results["cross_modal_video_guard"] = True
    elif (
        video_baseline_report is not None
        and video_candidate_report is not None
        and predeclared_thresholds.max_video_p_at_5_regression is not None
    ):
        video_b0_vs_ft1 = compare_arms(
            video_baseline_report,
            video_candidate_report,
            predeclared_thresholds=None,
        )
        vid_ok = video_b0_vs_ft1.delta_p_at_5 >= -float(
            predeclared_thresholds.max_video_p_at_5_regression
        )
        if not vid_ok:
            flags.append("VIDEO_NONREGRESSION_FAILED")
        pred_results["cross_modal_video_guard"] = vid_ok
    else:
        flags.append("VIDEO_NONREGRESSION_NOT_VERIFIED")
        pred_results["cross_modal_video_guard"] = False

    dedup_flags = tuple(dict.fromkeys(flags))
    accepted = bool(pred_results) and all(pred_results.values())
    payload = {
        "accepted_efficacy_claim": accepted,
        "b1_vs_ft1": b1_vs_ft1.comparison_digest,
        "r0_vs_ft1": r0_vs_ft1.comparison_digest if r0_vs_ft1 is not None else None,
        "video_b0_vs_ft1": (
            video_b0_vs_ft1.comparison_digest if video_b0_vs_ft1 is not None else None
        ),
        "image_only_space_scoped": image_only_space_scoped,
        "predicate_results": pred_results,
        "regression_flags": list(dedup_flags),
    }
    return FT1PredicateMatrixReport(
        accepted_efficacy_claim=accepted,
        b1_vs_ft1=b1_vs_ft1,
        r0_vs_ft1=r0_vs_ft1,
        video_b0_vs_ft1=video_b0_vs_ft1,
        image_only_space_scoped=image_only_space_scoped,
        predicate_results=pred_results,
        regression_flags=dedup_flags,
        power_assessment=b1_vs_ft1.power_assessment,
        matrix_digest=sha256_digest(payload),
    )


__all__ = [
    "ArmComparisonReport",
    "ArmEvaluationReport",
    "BootstrapCI",
    "CandidateClusterDiagnostics",
    "CandidateComponentDiagnostic",
    "FT1PredicateMatrixReport",
    "ModeMetrics",
    "PowerAssessment",
    "PowerAssumptionSpec",
    "PredeclaredThresholds",
    "QueryEvaluationDetail",
    "RankedRow",
    "SYNTHETIC_REVIEW_BINARY_THRESHOLD",
    "SliceEvaluation",
    "assess_statistical_power",
    "compare_arms",
    "evaluate_arm_rankings",
    "evaluate_ft1_predicate_matrix",
    "group_bootstrap_ci",
    "paired_group_bootstrap_ci",
]
