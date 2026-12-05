"""Model-family-aware consensus, pseudo-replication safeguards, and sparse-label statistics."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields, is_dataclass
from itertools import combinations
import json
import math
import sqlite3
from types import MappingProxyType
from typing import Any

from dataset_workbench.blind_prompt import (
    PROHIBITED_CLAIM_TOKENS,
    PromptLeakageError,
)
from dataset_workbench.profiles import DomainProfile

ASSESSED_VOTES: tuple[str, ...] = (
    "present_strict",
    "present_broad_only",
    "absent",
    "uncertain",
    "not_visible_occluded",
)
ABSTENTION_VOTES: frozenset[str] = frozenset({"uncertain", "not_visible_occluded"})
RELEVANCE_STATES: tuple[str, ...] = ("STRICT", "BROAD_ONLY", "IRRELEVANT", "UNKNOWN")
ORDINAL_RELEVANCE_ORDER: tuple[str, ...] = ("IRRELEVANT", "BROAD_ONLY", "STRICT")
ORDINAL_RELEVANCE: dict[str, int] = {"IRRELEVANT": 0, "BROAD_ONLY": 1, "STRICT": 2}

VOTE_TO_RELEVANCE: dict[str, str] = {
    "present_strict": "STRICT",
    "present_broad_only": "BROAD_ONLY",
    "absent": "IRRELEVANT",
    "uncertain": "UNKNOWN",
    "not_visible_occluded": "UNKNOWN",
    "not_observed": "UNJUDGED",
}

_PRESET_SPECS: dict[str, dict[str, Any]] = {
    "adaptive_1x1_starter": {"min_families": 2, "min_sessions_per_family": 1},
    "silver_3x2": {"min_families": 2, "min_sessions_per_family": 3},
    "SILVER-MIN-3X2": {"min_families": 2, "min_sessions_per_family": 3},
    "silver_5x2": {"min_families": 2, "min_sessions_per_family": 5},
    "SILVER-TARGET-5X2": {"min_families": 2, "min_sessions_per_family": 5},
}

_CASE_INSENSITIVE_PROHIBITED_TOKENS: tuple[str, ...] = (
    "accuracy_probability",
    "overall ai accuracy",
    "human review complete",
    "10 independent experts",
)


@dataclass(frozen=True)
class ConsensusConfig:
    """Configurable panel intensity and escalation thresholds (unvalidated on human gold by default)."""

    panel_profile_id: str = "adaptive_1x1_starter"
    min_families: int = 2
    min_sessions_per_family: int = 1
    modal_share_threshold: float = 0.80
    escalation_entropy_threshold: float = 0.50
    audit_rate: float = 0.20
    min_audit_items: int = 10
    stop_trigger_overall_error: float = 0.10
    stop_trigger_concept_error: float = 0.15
    thresholds_validated_on_human_gold: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.panel_profile_id, str) or not self.panel_profile_id.strip():
            raise ValueError("panel_profile_id must be a non-empty string")
        if isinstance(self.min_families, bool) or self.min_families < 1:
            raise ValueError("min_families must be an int >= 1")
        if isinstance(self.min_sessions_per_family, bool) or self.min_sessions_per_family < 1:
            raise ValueError("min_sessions_per_family must be an int >= 1")
        if (
            isinstance(self.modal_share_threshold, bool)
            or not math.isfinite(self.modal_share_threshold)
            or self.modal_share_threshold <= 0.0
            or self.modal_share_threshold > 1.0
        ):
            raise ValueError("modal_share_threshold must be in (0.0, 1.0]")
        if (
            isinstance(self.escalation_entropy_threshold, bool)
            or not math.isfinite(self.escalation_entropy_threshold)
            or self.escalation_entropy_threshold < 0.0
        ):
            raise ValueError("escalation_entropy_threshold must be >= 0.0")
        if (
            isinstance(self.audit_rate, bool)
            or not math.isfinite(self.audit_rate)
            or self.audit_rate < 0.0
            or self.audit_rate > 1.0
        ):
            raise ValueError("audit_rate must be in [0.0, 1.0]")
        if isinstance(self.min_audit_items, bool) or self.min_audit_items < 0:
            raise ValueError("min_audit_items must be an int >= 0")
        for fname in ("stop_trigger_overall_error", "stop_trigger_concept_error"):
            val = getattr(self, fname)
            if isinstance(val, bool) or not math.isfinite(val) or val < 0.0 or val > 1.0:
                raise ValueError(f"{fname} must be in [0.0, 1.0]")
        if not isinstance(self.thresholds_validated_on_human_gold, bool):
            raise ValueError("thresholds_validated_on_human_gold must be a bool")


def consensus_config_for_preset(
    preset_id: str = "adaptive_1x1_starter",
    **overrides: Any,
) -> ConsensusConfig:
    """Build a ConsensusConfig from a named protocol preset."""
    if preset_id not in _PRESET_SPECS:
        raise ValueError(
            f"UNKNOWN_CONSENSUS_PRESET:{preset_id!r}; expected one of {sorted(_PRESET_SPECS)}"
        )
    kwargs: dict[str, Any] = {
        "panel_profile_id": preset_id,
        **_PRESET_SPECS[preset_id],
    }
    kwargs.update(overrides)
    return ConsensusConfig(**kwargs)


@dataclass(frozen=True)
class FamilyCellSummary:
    """Within-family repeated-session summary for a single (asset_id, concept_id)."""

    provider_family: str
    total_sessions: int
    valid_count: int
    missing_count: int
    missing_rate: float
    abstention_count: int
    abstention_share: float | None
    vote_counts: Mapping[str, int]
    relevance_counts: Mapping[str, int]
    modal_vote: str
    modal_relevance: str
    modal_count: int
    modal_share: float
    is_modal_tie: bool
    entropy_bits: float | None
    normalized_entropy: float | None
    observed_model_ids: tuple[str, ...]


@dataclass(frozen=True)
class CellConsensus:
    """Model-family-aware consensus result for one (asset_id, concept_id) cell."""

    asset_id: str
    concept_id: str
    consensus_status: str
    consensus_vote: str
    consensus_relevance: str
    human_gold_accepted: bool
    provisional_only: bool
    eligible_families: tuple[str, ...]
    family_summaries: Mapping[str, FamilyCellSummary]
    ordinal_gap: int | None
    conflict_flags: tuple[str, ...]
    tvd: float | None
    jsd_bits: float | None


@dataclass(frozen=True)
class ConsensusReport:
    """Complete within-family and cross-family consensus report (always silver / provisional)."""

    panel_profile_id: str
    profile_id: str
    profile_sha256: str
    cells: tuple[CellConsensus, ...]
    within_family_metrics: Mapping[str, Any]
    cross_family_metrics: Mapping[str, Any]
    config_snapshot: Mapping[str, Any]
    model_ids_by_family: Mapping[str, tuple[str, ...]]
    model_drift_detected: bool
    model_drift_families: tuple[str, ...]
    human_gold_accepted: bool = False
    provisional_only: bool = True
    independent_experts_claimed: bool = False
    dependent_repeated_sessions_notice: bool = True


def _entropy_over_relevance(rel_counts: Mapping[str, int], valid_count: int) -> tuple[float | None, float | None]:
    if valid_count <= 0:
        return None, None
    entropy = 0.0
    for rel in RELEVANCE_STATES:
        c = rel_counts.get(rel, 0)
        if c > 0:
            p = c / valid_count
            entropy -= p * math.log2(p)
    if abs(entropy) < 1e-12:
        entropy = 0.0
    # K = 4 relevance states -> log2(4) = 2.0
    return entropy, entropy / 2.0


def _tvd_and_jsd(
    counts_a: Mapping[str, int],
    n_a: int,
    counts_b: Mapping[str, int],
    n_b: int,
) -> tuple[float | None, float | None]:
    if n_a <= 0 or n_b <= 0:
        return None, None
    tvd = 0.0
    jsd = 0.0
    for rel in RELEVANCE_STATES:
        pa = counts_a.get(rel, 0) / n_a
        pb = counts_b.get(rel, 0) / n_b
        tvd += abs(pa - pb)
        m = 0.5 * (pa + pb)
        if pa > 0.0:
            jsd += 0.5 * pa * math.log2(pa / m)
        if pb > 0.0:
            jsd += 0.5 * pb * math.log2(pb / m)
    tvd *= 0.5
    if abs(jsd) < 1e-12:
        jsd = 0.0
    return tvd, jsd


def _fleiss_kappa(item_counts: Sequence[Mapping[str, int]]) -> float | None:
    """Compute Fleiss' kappa across items with >= 2 valid ratings (supports variable n_i)."""
    valid_items: list[tuple[int, dict[str, int]]] = []
    for counts in item_counts:
        n_i = sum(counts.get(rel, 0) for rel in RELEVANCE_STATES)
        if n_i >= 2:
            valid_items.append((n_i, {rel: counts.get(rel, 0) for rel in RELEVANCE_STATES}))
    if not valid_items:
        return None

    total_ratings = sum(n_i for n_i, _ in valid_items)
    p_items: list[float] = []
    cat_totals: Counter[str] = Counter()
    for n_i, cnt in valid_items:
        agree_pairs = sum(cnt[r] * (cnt[r] - 1) for r in RELEVANCE_STATES)
        p_items.append(agree_pairs / (n_i * (n_i - 1)))
        for r in RELEVANCE_STATES:
            cat_totals[r] += cnt[r]

    p_bar = sum(p_items) / len(valid_items)
    p_e = sum((cat_totals[r] / total_ratings) ** 2 for r in RELEVANCE_STATES)
    denom = 1.0 - p_e
    if denom <= 1e-12:
        return 1.0 if p_bar >= 1.0 - 1e-12 else 0.0
    return (p_bar - p_e) / denom


def _cohens_kappa(pairs: Sequence[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    counts_a = Counter(a for a, _ in pairs)
    counts_b = Counter(b for _, b in pairs)
    p_o = sum(1 for a, b in pairs if a == b) / n
    cats = set(counts_a.keys()) | set(counts_b.keys())
    p_e = sum((counts_a[c] / n) * (counts_b[c] / n) for c in cats)
    denom = 1.0 - p_e
    if denom <= 1e-12:
        return 1.0 if p_o >= 1.0 - 1e-12 else 0.0
    return (p_o - p_e) / denom


def _binary_sparse_metrics(
    pairs: Sequence[tuple[str, str]],
    *,
    positive_label: str = "STRICT",
) -> dict[str, Any]:
    n = len(pairs)
    if n == 0:
        return {
            "n": 0,
            "raw_agreement": None,
            "pabak": None,
            "pi": None,
            "pi_abs": None,
            "bi": None,
            "bi_abs": None,
            "jaccard": None,
            "f1": None,
            "prevalence": None,
            "both_count": 0,
            "support_a": 0,
            "support_b": 0,
        }
    a = sum(1 for x, y in pairs if x == positive_label and y == positive_label)
    b = sum(1 for x, y in pairs if x == positive_label and y != positive_label)
    c = sum(1 for x, y in pairs if x != positive_label and y == positive_label)
    d = sum(1 for x, y in pairs if x != positive_label and y != positive_label)
    p_o = (a + d) / n
    pabak = 2.0 * p_o - 1.0
    pi = (a - d) / n
    bi = (b - c) / n
    union = a + b + c
    jaccard = (a / union) if union > 0 else None
    f1_denom = 2 * a + b + c
    f1 = ((2.0 * a) / f1_denom) if f1_denom > 0 else None
    prevalence = (a + 0.5 * (b + c)) / n
    return {
        "n": n,
        "raw_agreement": p_o,
        "pabak": pabak,
        "pi": pi,
        "pi_abs": abs(pi),
        "bi": bi,
        "bi_abs": abs(bi),
        "jaccard": jaccard,
        "f1": f1,
        "prevalence": prevalence,
        "both_count": a,
        "support_a": a + b,
        "support_b": a + c,
    }


def _krippendorff_alpha_nominal(units: Sequence[Sequence[str]]) -> float | None:
    valid_units = [list(u) for u in units if len(u) >= 2]
    if not valid_units:
        return None
    n = sum(len(u) for u in valid_units)
    if n < 2:
        return None

    cat_counts: Counter[str] = Counter()
    d_o_sum = 0.0
    for u in valid_units:
        m_u = len(u)
        for val in u:
            cat_counts[val] += 1
        disagreements = sum(1 for i in range(m_u) for j in range(m_u) if u[i] != u[j])
        d_o_sum += disagreements / (m_u - 1)
    d_o = d_o_sum / n

    cats = list(cat_counts.keys())
    d_e_sum = 0.0
    for c1 in cats:
        for c2 in cats:
            if c1 != c2:
                d_e_sum += cat_counts[c1] * cat_counts[c2]
    d_e = d_e_sum / (n * (n - 1))
    if d_e <= 1e-12:
        return 1.0 if d_o <= 1e-12 else 0.0
    return 1.0 - (d_o / d_e)


def _krippendorff_alpha_ordinal(units: Sequence[Sequence[str]]) -> float | None:
    ordinal_units = [
        [v for v in u if v in ORDINAL_RELEVANCE]
        for u in units
    ]
    valid_units = [u for u in ordinal_units if len(u) >= 2]
    if not valid_units:
        return None
    n = sum(len(u) for u in valid_units)
    if n < 2:
        return None

    cat_counts: Counter[str] = Counter()
    for u in valid_units:
        for val in u:
            cat_counts[val] += 1

    def _delta_sq(c1: str, c2: str) -> float:
        if c1 == c2:
            return 0.0
        r1, r2 = ORDINAL_RELEVANCE[c1], ORDINAL_RELEVANCE[c2]
        lo, hi = min(r1, r2), max(r1, r2)
        cum = sum(cat_counts[ORDINAL_RELEVANCE_ORDER[idx]] for idx in range(lo, hi + 1))
        diff = cum - 0.5 * (cat_counts[c1] + cat_counts[c2])
        return diff * diff

    d_o_sum = 0.0
    for u in valid_units:
        m_u = len(u)
        disagreements = sum(_delta_sq(u[i], u[j]) for i in range(m_u) for j in range(m_u))
        d_o_sum += disagreements / (m_u - 1)
    d_o = d_o_sum / n

    d_e_sum = 0.0
    for c1 in ORDINAL_RELEVANCE_ORDER:
        for c2 in ORDINAL_RELEVANCE_ORDER:
            if c1 != c2:
                d_e_sum += cat_counts[c1] * cat_counts[c2] * _delta_sq(c1, c2)
    d_e = d_e_sum / (n * (n - 1))
    if d_e <= 1e-12:
        return 1.0 if d_o <= 1e-12 else 0.0
    return 1.0 - (d_o / d_e)


def _summarize_family_cell(
    family: str,
    observations: Sequence[tuple[str, str, str | None]],
) -> FamilyCellSummary:
    """Summarize within-family observations for a single (asset_id, concept_id).

    Each item in ``observations`` is ``(session_id, observed_model_id, vote_or_none)``.
    Ties strictly break to ``uncertain`` / ``UNKNOWN`` — never ``present_strict`` / ``STRICT``.
    """
    vote_counts: dict[str, int] = {v: 0 for v in ASSESSED_VOTES}
    rel_counts: dict[str, int] = {r: 0 for r in RELEVANCE_STATES}
    valid_count = 0
    missing_count = 0
    abstention_count = 0
    model_ids: set[str] = set()

    for _, model_id, vote in observations:
        if model_id and model_id != "NOT_OBSERVED":
            model_ids.add(model_id)
        if vote is None or vote == "not_observed" or vote not in VOTE_TO_RELEVANCE:
            missing_count += 1
            continue
        valid_count += 1
        vote_counts[vote] += 1
        rel = VOTE_TO_RELEVANCE[vote]
        rel_counts[rel] += 1
        if vote in ABSTENTION_VOTES:
            abstention_count += 1

    total_sessions = len(observations)
    missing_rate = (missing_count / total_sessions) if total_sessions > 0 else 1.0
    abstention_share = (abstention_count / valid_count) if valid_count > 0 else None

    if valid_count == 0:
        modal_vote = "not_observed"
        modal_relevance = "UNJUDGED"
        modal_count = 0
        modal_share = 0.0
        is_tie = False
    else:
        max_rel = max(rel_counts[r] for r in RELEVANCE_STATES)
        top_rels = [r for r in RELEVANCE_STATES if rel_counts[r] == max_rel]
        modal_count = max_rel
        modal_share = max_rel / valid_count
        if len(top_rels) > 1:
            is_tie = True
            modal_relevance = "UNKNOWN"
            modal_vote = "uncertain"
        else:
            is_tie = False
            modal_relevance = top_rels[0]
            if modal_relevance == "STRICT":
                modal_vote = "present_strict"
            elif modal_relevance == "BROAD_ONLY":
                modal_vote = "present_broad_only"
            elif modal_relevance == "IRRELEVANT":
                modal_vote = "absent"
            else:
                modal_vote = (
                    "not_visible_occluded"
                    if vote_counts["not_visible_occluded"] > vote_counts["uncertain"]
                    else "uncertain"
                )

    entropy_bits, norm_entropy = _entropy_over_relevance(rel_counts, valid_count)
    return FamilyCellSummary(
        provider_family=family,
        total_sessions=total_sessions,
        valid_count=valid_count,
        missing_count=missing_count,
        missing_rate=missing_rate,
        abstention_count=abstention_count,
        abstention_share=abstention_share,
        vote_counts=MappingProxyType(vote_counts),
        relevance_counts=MappingProxyType(rel_counts),
        modal_vote=modal_vote,
        modal_relevance=modal_relevance,
        modal_count=modal_count,
        modal_share=modal_share,
        is_modal_tie=is_tie,
        entropy_bits=entropy_bits,
        normalized_entropy=norm_entropy,
        observed_model_ids=tuple(sorted(model_ids)),
    )


def _compute_cross_family_block(
    cells: Sequence[CellConsensus],
    families: Sequence[str],
) -> dict[str, Any]:
    paired_cells = [
        c
        for c in cells
        if sum(1 for f in families if f in c.family_summaries and c.family_summaries[f].valid_count > 0) >= 2
    ]
    paired_count = len(paired_cells)

    if paired_count == 0:
        return {
            "families": list(families),
            "family_count": len(families),
            "paired_cell_count": 0,
            "exact_modal_match_rate": None,
            "cohens_kappa_pairwise": {},
            "mean_pairwise_cohens_kappa": None,
            "krippendorff_alpha_nominal": None,
            "krippendorff_alpha_ordinal": None,
            "polarized_conflict_count": 0,
            "polarized_conflict_rate": None,
            "pabak": None,
            "pi": None,
            "pi_abs": None,
            "bi": None,
            "bi_abs": None,
            "positive_jaccard": None,
            "positive_f1": None,
            "positive_prevalence": None,
            "positive_raw_agreement": None,
            "by_label": {},
            "pairwise": {},
        }

    exact_matches = 0
    polarized_count = 0
    alpha_units: list[list[str]] = []
    for c in paired_cells:
        modals = [
            c.family_summaries[f].modal_relevance
            for f in families
            if f in c.family_summaries and c.family_summaries[f].valid_count > 0
        ]
        alpha_units.append(modals)
        if len(set(modals)) == 1:
            exact_matches += 1
        if "STRICT" in modals and "IRRELEVANT" in modals:
            polarized_count += 1

    exact_modal_match_rate = exact_matches / paired_count
    polarized_conflict_rate = polarized_count / paired_count
    alpha_nom = _krippendorff_alpha_nominal(alpha_units)
    alpha_ord = _krippendorff_alpha_ordinal(alpha_units)

    cohens_pairwise: dict[str, float | None] = {}
    pairwise_details: dict[str, dict[str, Any]] = {}
    kappa_vals: list[float] = []
    pos_metrics_list: list[dict[str, Any]] = []
    by_label_accum: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for f1, f2 in combinations(families, 2):
        pair_key = f"{f1}__vs__{f2}"
        pairs = [
            (c.family_summaries[f1].modal_relevance, c.family_summaries[f2].modal_relevance)
            for c in paired_cells
            if (
                f1 in c.family_summaries
                and f2 in c.family_summaries
                and c.family_summaries[f1].valid_count > 0
                and c.family_summaries[f2].valid_count > 0
            )
        ]
        kappa = _cohens_kappa(pairs)
        cohens_pairwise[pair_key] = kappa
        if kappa is not None:
            kappa_vals.append(kappa)

        strict_metrics = _binary_sparse_metrics(pairs, positive_label="STRICT")
        if strict_metrics["n"] > 0:
            pos_metrics_list.append(strict_metrics)
        label_map: dict[str, Any] = {}
        for lbl in RELEVANCE_STATES:
            m = _binary_sparse_metrics(pairs, positive_label=lbl)
            label_map[lbl] = m
            if m["n"] > 0:
                by_label_accum[lbl].append(m)
        pairwise_details[pair_key] = {
            "n": len(pairs),
            "cohens_kappa": kappa,
            "strict_positive": strict_metrics,
            "by_label": label_map,
        }

    def _avg_optional(items: Sequence[dict[str, Any]], key: str) -> float | None:
        vals = [float(item[key]) for item in items if item.get(key) is not None]
        return (sum(vals) / len(vals)) if vals else None

    by_label_summary: dict[str, Any] = {}
    for lbl in RELEVANCE_STATES:
        lbl_items = by_label_accum.get(lbl, [])
        if lbl_items:
            by_label_summary[lbl] = {
                "pabak": _avg_optional(lbl_items, "pabak"),
                "pi": _avg_optional(lbl_items, "pi"),
                "pi_abs": _avg_optional(lbl_items, "pi_abs"),
                "bi": _avg_optional(lbl_items, "bi"),
                "bi_abs": _avg_optional(lbl_items, "bi_abs"),
                "jaccard": _avg_optional(lbl_items, "jaccard"),
                "f1": _avg_optional(lbl_items, "f1"),
                "prevalence": _avg_optional(lbl_items, "prevalence"),
            }

    return {
        "families": list(families),
        "family_count": len(families),
        "paired_cell_count": paired_count,
        "exact_modal_match_rate": exact_modal_match_rate,
        "cohens_kappa_pairwise": cohens_pairwise,
        "mean_pairwise_cohens_kappa": (sum(kappa_vals) / len(kappa_vals)) if kappa_vals else None,
        "krippendorff_alpha_nominal": alpha_nom,
        "krippendorff_alpha_ordinal": alpha_ord,
        "polarized_conflict_count": polarized_count,
        "polarized_conflict_rate": polarized_conflict_rate,
        "pabak": _avg_optional(pos_metrics_list, "pabak"),
        "pi": _avg_optional(pos_metrics_list, "pi"),
        "pi_abs": _avg_optional(pos_metrics_list, "pi_abs"),
        "bi": _avg_optional(pos_metrics_list, "bi"),
        "bi_abs": _avg_optional(pos_metrics_list, "bi_abs"),
        "positive_jaccard": _avg_optional(pos_metrics_list, "jaccard"),
        "positive_f1": _avg_optional(pos_metrics_list, "f1"),
        "positive_prevalence": _avg_optional(pos_metrics_list, "prevalence"),
        "positive_raw_agreement": _avg_optional(pos_metrics_list, "raw_agreement"),
        "by_label": by_label_summary,
        "pairwise": pairwise_details,
    }


def compute_panel_consensus(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    config: ConsensusConfig | None = None,
    asset_ids: Sequence[str] | None = None,
    concept_ids: Sequence[str] | None = None,
) -> ConsensusReport:
    """Compute model-family-aware within-family and cross-family panel consensus."""
    cfg = config if config is not None else ConsensusConfig()
    if not isinstance(cfg, ConsensusConfig):
        raise TypeError("config must be a ConsensusConfig or None")

    config_snapshot = {
        "panel_profile_id": cfg.panel_profile_id,
        "min_families": cfg.min_families,
        "min_sessions_per_family": cfg.min_sessions_per_family,
        "modal_share_threshold": cfg.modal_share_threshold,
        "escalation_entropy_threshold": cfg.escalation_entropy_threshold,
        "audit_rate": cfg.audit_rate,
        "min_audit_items": cfg.min_audit_items,
        "stop_trigger_overall_error": cfg.stop_trigger_overall_error,
        "stop_trigger_concept_error": cfg.stop_trigger_concept_error,
        "thresholds_validated_on_human_gold": cfg.thresholds_validated_on_human_gold,
        "unvalidated_config_default": not cfg.thresholds_validated_on_human_gold,
    }

    obs_rows = db.execute(
        """
        SELECT o.session_id, s.provider_family, s.observed_model_id,
               o.asset_id, o.status, o.concepts_json
        FROM ai_tile_observations o
        JOIN ai_review_sessions s ON o.session_id = s.session_id
        ORDER BY s.created_at ASC, o.rowid ASC
        """
    ).fetchall()

    asset_filter = set(asset_ids) if asset_ids is not None else None
    still_concepts = profile.still_frame_concepts()
    still_set = set(still_concepts)

    observed_assets: set[str] = set()
    observed_concepts: set[str] = set()
    families_present: set[str] = set()
    models_by_family: dict[str, set[str]] = defaultdict(set)
    sessions_by_family: dict[str, set[str]] = defaultdict(set)

    # (asset_id, family) -> list of (session_id, observed_model_id, status, concepts_dict)
    asset_family_obs: dict[tuple[str, str], list[tuple[str, str, str, dict[str, str]]]] = defaultdict(list)

    for session_id, provider_family, observed_model_id, aid, status, concepts_json in obs_rows:
        aid_str = str(aid)
        if asset_filter is not None and aid_str not in asset_filter:
            continue
        fam_str = str(provider_family)
        sess_str = str(session_id)
        mod_str = str(observed_model_id or "NOT_OBSERVED")
        status_str = str(status)

        try:
            parsed_concepts = json.loads(str(concepts_json))
        except Exception:
            parsed_concepts = {}
        clean_concepts: dict[str, str] = {}
        if isinstance(parsed_concepts, Mapping):
            for cid, vote in parsed_concepts.items():
                cid_str = str(cid)
                if cid_str in still_set:
                    clean_concepts[cid_str] = str(vote)
                    observed_concepts.add(cid_str)

        observed_assets.add(aid_str)
        families_present.add(fam_str)
        sessions_by_family[fam_str].add(sess_str)
        if mod_str != "NOT_OBSERVED":
            models_by_family[fam_str].add(mod_str)

        asset_family_obs[(aid_str, fam_str)].append((sess_str, mod_str, status_str, clean_concepts))

    # Optional pre-existing rule evaluations / mediapipe advisories from DB
    rule_conflicts_by_pair: dict[tuple[str, str], list[str]] = defaultdict(list)
    for aid, cid, outcome in db.execute(
        "SELECT asset_id, concept_id, rule_outcome FROM rule_evaluations"
    ).fetchall():
        if str(outcome) in ("RULE_CONFLICT", "INDETERMINATE", "FAIL"):
            rule_conflicts_by_pair[(str(aid), str(cid))].append(str(outcome))

    target_assets = sorted(asset_filter) if asset_filter is not None else sorted(observed_assets)
    if concept_ids is not None:
        target_concepts = [c for c in concept_ids if c in still_set]
    else:
        target_concepts = [c for c in still_concepts if c in observed_concepts]

    sorted_families = tuple(sorted(families_present))

    if not target_assets or not target_concepts:
        empty_cross = _compute_cross_family_block((), sorted_families)
        empty_cross["by_concept"] = {}
        return ConsensusReport(
            panel_profile_id=cfg.panel_profile_id,
            profile_id=profile.profile_id,
            profile_sha256=profile.profile_sha256,
            cells=(),
            within_family_metrics={},
            cross_family_metrics=empty_cross,
            config_snapshot=MappingProxyType(config_snapshot),
            model_ids_by_family=MappingProxyType(
                {f: tuple(sorted(models_by_family.get(f, set()))) for f in sorted_families}
            ),
            model_drift_detected=False,
            model_drift_families=(),
        )

    # Track per-family aggregates across all evaluated cells
    family_cell_rel_counts: dict[str, list[dict[str, int]]] = defaultdict(list)
    family_modal_shares: dict[str, list[float]] = defaultdict(list)
    family_norm_entropies: dict[str, list[float]] = defaultdict(list)
    family_abstentions_total: Counter[str] = Counter()
    family_valid_total: Counter[str] = Counter()
    family_missing_total: Counter[str] = Counter()
    family_expected_total: Counter[str] = Counter()
    family_tie_count: Counter[str] = Counter()
    family_assessed_cell_count: Counter[str] = Counter()
    # Model stratification: family -> model_id -> stats
    model_strat_sessions: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    model_strat_rel_counts: dict[str, dict[str, Counter[str]]] = defaultdict(lambda: defaultdict(Counter))

    cells: list[CellConsensus] = []
    for aid in target_assets:
        for cid in target_concepts:
            fam_summaries: dict[str, FamilyCellSummary] = {}
            for fam in sorted_families:
                raw_obs = asset_family_obs.get((aid, fam), ())
                cell_obs: list[tuple[str, str, str | None]] = []
                for sess_id, mod_id, tile_status, c_dict in raw_obs:
                    model_strat_sessions[fam][mod_id].add(sess_id)
                    if tile_status != "COMMITTED":
                        cell_obs.append((sess_id, mod_id, None))
                    else:
                        vote = c_dict.get(cid)
                        cell_obs.append((sess_id, mod_id, vote))
                        if vote in VOTE_TO_RELEVANCE and vote != "not_observed":
                            model_strat_rel_counts[fam][mod_id][VOTE_TO_RELEVANCE[vote]] += 1
                fs = _summarize_family_cell(fam, cell_obs)
                fam_summaries[fam] = fs

                family_expected_total[fam] += fs.total_sessions
                family_missing_total[fam] += fs.missing_count
                family_valid_total[fam] += fs.valid_count
                family_abstentions_total[fam] += fs.abstention_count
                if fs.valid_count > 0:
                    family_assessed_cell_count[fam] += 1
                    family_modal_shares[fam].append(fs.modal_share)
                    if fs.normalized_entropy is not None:
                        family_norm_entropies[fam].append(fs.normalized_entropy)
                    if fs.is_modal_tie:
                        family_tie_count[fam] += 1
                if fs.valid_count >= 2:
                    family_cell_rel_counts[fam].append(dict(fs.relevance_counts))

            eligible_families = tuple(
                fam
                for fam in sorted_families
                if fam_summaries[fam].valid_count >= cfg.min_sessions_per_family
            )
            any_valid_families = tuple(
                fam for fam in sorted_families if fam_summaries[fam].valid_count > 0
            )

            conflict_flags: list[str] = []
            # Compute pairwise TVD / JSD across assessed families (max across pairs)
            max_tvd: float | None = None
            max_jsd: float | None = None
            for f1, f2 in combinations(any_valid_families, 2):
                s1, s2 = fam_summaries[f1], fam_summaries[f2]
                t_val, j_val = _tvd_and_jsd(
                    s1.relevance_counts, s1.valid_count, s2.relevance_counts, s2.valid_count
                )
                if t_val is not None:
                    max_tvd = t_val if max_tvd is None else max(max_tvd, t_val)
                if j_val is not None:
                    max_jsd = j_val if max_jsd is None else max(max_jsd, j_val)

            # Compute ordinal gap across assessed families
            assessed_ordinals = [
                ORDINAL_RELEVANCE[fam_summaries[f].modal_relevance]
                for f in any_valid_families
                if fam_summaries[f].modal_relevance in ORDINAL_RELEVANCE
            ]
            ordinal_gap: int | None = (
                (max(assessed_ordinals) - min(assessed_ordinals))
                if len(assessed_ordinals) >= 2
                else None
            )

            # Collect within-family stability and tie flags across eligible families
            within_unstable = False
            for fam in eligible_families:
                fs = fam_summaries[fam]
                if fs.is_modal_tie:
                    within_unstable = True
                    if "WITHIN_FAMILY_TIE" not in conflict_flags:
                        conflict_flags.append("WITHIN_FAMILY_TIE")
                if fs.modal_share < cfg.modal_share_threshold:
                    within_unstable = True
                    if "LOW_WITHIN_FAMILY_MODAL_SHARE" not in conflict_flags:
                        conflict_flags.append("LOW_WITHIN_FAMILY_MODAL_SHARE")
                if (
                    fs.normalized_entropy is not None
                    and fs.normalized_entropy > cfg.escalation_entropy_threshold
                ):
                    within_unstable = True
                    if "HIGH_WITHIN_FAMILY_ENTROPY" not in conflict_flags:
                        conflict_flags.append("HIGH_WITHIN_FAMILY_ENTROPY")

            # Also note rule conflicts from DB if present
            rule_outcomes = rule_conflicts_by_pair.get((aid, cid), [])
            for ro in rule_outcomes:
                if ro not in conflict_flags:
                    conflict_flags.append(ro)

            total_valid = sum(fam_summaries[f].valid_count for f in sorted_families)
            if total_valid == 0:
                consensus_status = "UNKNOWN"
                consensus_vote = "not_observed"
                consensus_relevance = "UNJUDGED"
            elif len(eligible_families) < cfg.min_families:
                # Insufficient eligible families/sessions
                conflict_flags.append("INSUFFICIENT_FAMILIES_OR_SESSIONS")
                all_unknown = all(
                    fam_summaries[f].modal_relevance == "UNKNOWN" for f in any_valid_families
                )
                if all_unknown:
                    consensus_status = "UNKNOWN"
                    consensus_vote = "uncertain"
                    consensus_relevance = "UNKNOWN"
                else:
                    consensus_status = "ESCALATED_PENDING_REVIEW"
                    consensus_vote = "uncertain"
                    consensus_relevance = "UNKNOWN"
            else:
                elig_rels = {fam_summaries[f].modal_relevance for f in eligible_families}
                elig_votes = {fam_summaries[f].modal_vote for f in eligible_families}

                if "STRICT" in elig_rels and "IRRELEVANT" in elig_rels:
                    conflict_flags.append("CRITICAL_CROSS_FAMILY_CONFLICT")
                    consensus_status = "ESCALATED_PENDING_REVIEW"
                    consensus_vote = "uncertain"
                    consensus_relevance = "UNKNOWN"
                elif len(elig_rels) > 1:
                    conflict_flags.append("CROSS_FAMILY_DISAGREEMENT")
                    if ordinal_gap == 1:
                        conflict_flags.append("ADJACENT_CROSS_FAMILY_CONFLICT")
                    consensus_status = "ESCALATED_PENDING_REVIEW"
                    consensus_vote = "uncertain"
                    consensus_relevance = "UNKNOWN"
                else:
                    agreed_rel = next(iter(elig_rels))
                    if agreed_rel == "UNKNOWN":
                        if within_unstable and "WITHIN_FAMILY_TIE" in conflict_flags:
                            consensus_status = "ESCALATED_PENDING_REVIEW"
                            consensus_vote = "uncertain"
                            consensus_relevance = "UNKNOWN"
                        else:
                            consensus_status = "UNKNOWN"
                            consensus_vote = (
                                next(iter(elig_votes)) if len(elig_votes) == 1 else "uncertain"
                            )
                            consensus_relevance = "UNKNOWN"
                    elif within_unstable or rule_outcomes:
                        consensus_status = "ESCALATED_PENDING_REVIEW"
                        consensus_vote = "uncertain"
                        consensus_relevance = "UNKNOWN"
                    else:
                        consensus_status = "AI_CONSENSUS_PROVISIONAL"
                        consensus_relevance = agreed_rel
                        consensus_vote = next(iter(elig_votes))

            cells.append(
                CellConsensus(
                    asset_id=aid,
                    concept_id=cid,
                    consensus_status=consensus_status,
                    consensus_vote=consensus_vote,
                    consensus_relevance=consensus_relevance,
                    human_gold_accepted=False,
                    provisional_only=True,
                    eligible_families=eligible_families,
                    family_summaries=MappingProxyType(fam_summaries),
                    ordinal_gap=ordinal_gap,
                    conflict_flags=tuple(conflict_flags),
                    tvd=max_tvd,
                    jsd_bits=max_jsd,
                )
            )

    # Assemble within-family metrics (strictly separating families — never pooling across families)
    within_family_metrics: dict[str, Any] = {}
    drift_families: list[str] = []
    for fam in sorted_families:
        obs_mods = tuple(sorted(models_by_family.get(fam, set())))
        has_drift = len(obs_mods) > 1
        if has_drift:
            drift_families.append(fam)
        shares = family_modal_shares[fam]
        ents = family_norm_entropies[fam]
        v_tot = family_valid_total[fam]
        exp_tot = family_expected_total[fam]
        assessed_n = family_assessed_cell_count[fam]
        strat = {
            mod_id: {
                "session_count": len(sids),
                "relevance_counts": dict(model_strat_rel_counts[fam][mod_id]),
            }
            for mod_id, sids in sorted(model_strat_sessions[fam].items())
        }
        within_family_metrics[fam] = {
            "session_count": len(sessions_by_family[fam]),
            "observed_model_ids": list(obs_mods),
            "model_drift_detected": has_drift,
            "fleiss_kappa": _fleiss_kappa(family_cell_rel_counts[fam]),
            "mean_modal_share": (sum(shares) / len(shares)) if shares else None,
            "mean_normalized_entropy": (sum(ents) / len(ents)) if ents else None,
            "abstention_share": (family_abstentions_total[fam] / v_tot) if v_tot > 0 else None,
            "missing_rate": (family_missing_total[fam] / exp_tot) if exp_tot > 0 else 1.0,
            "tie_rate": (family_tie_count[fam] / assessed_n) if assessed_n > 0 else None,
            "effective_independent_raters_note": (
                "DEPENDENT_WITHIN_FAMILY_SESSIONS_NOT_INDEPENDENT_RATERS"
            ),
            "model_stratified": strat,
        }

    cross_family_metrics = _compute_cross_family_block(cells, sorted_families)
    by_concept: dict[str, Any] = {}
    for cid in target_concepts:
        c_cells = [c for c in cells if c.concept_id == cid]
        by_concept[cid] = _compute_cross_family_block(c_cells, sorted_families)
    cross_family_metrics["by_concept"] = by_concept

    return ConsensusReport(
        panel_profile_id=cfg.panel_profile_id,
        profile_id=profile.profile_id,
        profile_sha256=profile.profile_sha256,
        cells=tuple(cells),
        within_family_metrics=MappingProxyType(within_family_metrics),
        cross_family_metrics=MappingProxyType(cross_family_metrics),
        config_snapshot=MappingProxyType(config_snapshot),
        model_ids_by_family=MappingProxyType(
            {f: tuple(sorted(models_by_family.get(f, set()))) for f in sorted_families}
        ),
        model_drift_detected=bool(drift_families),
        model_drift_families=tuple(sorted(drift_families)),
        human_gold_accepted=False,
        provisional_only=True,
        independent_experts_claimed=False,
        dependent_repeated_sessions_notice=True,
    )


def _json_ready(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _json_ready(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(v) for v in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _json_ready(getattr(value, f.name)) for f in fields(value)}
    return value


def report_to_dict(report: ConsensusReport) -> dict[str, Any]:
    """Serialize ConsensusReport to a JSON-safe dict with prohibited-claim guard."""
    payload = _json_ready(report)
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    lowered = serialized.lower()
    for token in PROHIBITED_CLAIM_TOKENS:
        if token in serialized:
            raise PromptLeakageError(
                f"prohibited claim token '{token}' in consensus report",
                code="PROHIBITED_CLAIM",
            )
    for token_ci in _CASE_INSENSITIVE_PROHIBITED_TOKENS:
        if token_ci in lowered:
            raise PromptLeakageError(
                f"prohibited claim token '{token_ci}' in consensus report",
                code="PROHIBITED_CLAIM",
            )
    return dict(payload)


__all__ = [
    "ABSTENTION_VOTES",
    "ASSESSED_VOTES",
    "CellConsensus",
    "ConsensusConfig",
    "ConsensusReport",
    "FamilyCellSummary",
    "ORDINAL_RELEVANCE",
    "RELEVANCE_STATES",
    "VOTE_TO_RELEVANCE",
    "compute_panel_consensus",
    "consensus_config_for_preset",
    "report_to_dict",
]
