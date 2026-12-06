"""Offline O09 constraint-aware fusion contracts (pure Python/NumPy, 0 MPS).

Implements the offline Track 1 contracts from:
``docs/research/wp-nt-4-capability-frontier-2026-12-06/03_O09_FUSION_FOLLOWUP_DESIGN.md``

Hard invariants:
- Zero ``torch``, ``transformers``, or ``sentence_transformers`` imports.
- Per-query normalization executes strictly over observed arm scores BEFORE
  ``arm_min_penalty`` (``zero_legacy`` is forbidden when normalized).
- Dual-scale enforcement: within-query ``minmax`` scores are forbidden inside
  ``conjunctive_threshold_gated`` thresholds or weak-arm abstention gates.
- 3-valued attribute gating (``MATCHED_PRESENT``, ``CONTRADICTED_ABSENT``,
  ``UNKNOWN``) never coerces ``UNKNOWN``/``NOT_OBSERVED`` to ``0.0`` or
  ``IRRELEVANT``.
- ``CALIBRATION_LEAKAGE_FORBIDDEN`` firewall blocks ``split="test"`` or
  ``eval_only=True`` bundles from calibration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import math
from typing import Any, Mapping, Sequence

import numpy as np

NORM_EPS: float = 1e-8
DEFAULT_CALIBRATION_STATUS: str = "UNVALIDATED_HEURISTIC_DEFAULT"
REAL_EVAL_STATUS: str = "BLOCKED_PENDING_O22_REAL_LABELED_DATA"

SUPPORTED_NORMALIZATION_METHODS: tuple[str, ...] = ("none", "zscore", "minmax")
SUPPORTED_ATTRIBUTE_GATE_MODES: tuple[str, ...] = ("exclude", "demote", "demote_uncertain")
SUPPORTED_INTENTS: tuple[str, ...] = ("REINFORCE", "SCENE_CONSTRAINT", "OVERRIDE_ATTRIBUTE")
ARM_IDS: tuple[str, ...] = (
    "A0_image_only",
    "A1_text_b1",
    "A2_raw_linear_fuse",
    "A3_norm_linear_fuse",
    "A4_weighted_rrf",
    "A5_query_dep_conjunctive",
)

# Frozen deterministic lexicon for zero-LLM compound intent classification.
_OVERRIDE_ATTRIBUTE_TERMS: tuple[str, ...] = (
    "tutu",
    "costume",
    "leotard",
    "pointe",
    "two figures",
    "solo",
    "ensemble",
    "instead of",
    "without ",
)
_SCENE_CONSTRAINT_TERMS: tuple[str, ...] = (
    "dark stage",
    "bright studio",
    "theatre",
    "theater",
    "studio",
    "stage",
    "barre",
    "spotlight",
)
_CLASSIFIER_LEXICON_PAYLOAD = json.dumps(
    {
        "version": "o09_intent_classifier_v1",
        "override_attribute_terms": _OVERRIDE_ATTRIBUTE_TERMS,
        "scene_constraint_terms": _SCENE_CONSTRAINT_TERMS,
    },
    sort_keys=True,
    separators=(",", ":"),
)
CONSTRAINT_CLASSIFIER_SHA256: str = hashlib.sha256(
    _CLASSIFIER_LEXICON_PAYLOAD.encode("utf-8")
).hexdigest()


@dataclass(frozen=True)
class NormalizationResult:
    """Result of per-query observed-score normalization for a single arm."""

    scores: dict[str, float]
    method: str
    gated_out: bool
    status: str
    mean: float | None = None
    std: float | None = None
    min_val: float | None = None
    max_val: float | None = None
    span: float | None = None


@dataclass(frozen=True)
class IntentClassification:
    """Deterministic compound-query intent classification."""

    intent: str
    matched_constraints: tuple[str, ...]
    constraint_classifier_sha256: str = CONSTRAINT_CLASSIFIER_SHA256


@dataclass(frozen=True)
class AttributeGateResult:
    """3-valued attribute gate evaluation result."""

    status: str  # "MATCHED_PRESENT" | "CONTRADICTED_ABSENT" | "UNKNOWN"
    conjunctive_satisfied: bool | None
    abstention_state: str  # "NONE" | "ABSTAIN_UNKNOWN_ATTRIBUTE"


@dataclass(frozen=True)
class FollowUpFusionConfig:
    """Offline configuration for O09 follow-up fusion contracts."""

    image_weight: float = 0.70
    text_weight: float = 0.30
    score_normalization: str = "zscore"  # "none" | "zscore" | "minmax"
    missing_candidate_policy: str = "arm_min_penalty"  # "arm_min_penalty" | "require_intersection" | "zero_legacy"
    gate_constant_arm: bool = True
    rrf_k: int = 60
    top_k: int = 10
    conjunctive_min_image_score: float = 0.0
    conjunctive_min_text_score: float = 0.0
    attribute_gate_mode: str = "demote_uncertain"  # "exclude" | "demote" | "demote_uncertain"
    is_empirically_calibrated: bool = False
    calibration_status: str = DEFAULT_CALIBRATION_STATUS
    real_eval_status: str = REAL_EVAL_STATUS

    def __post_init__(self) -> None:
        if self.score_normalization not in SUPPORTED_NORMALIZATION_METHODS:
            raise ValueError(f"UNSUPPORTED_NORMALIZATION_METHOD:{self.score_normalization!r}")
        if self.missing_candidate_policy not in ("arm_min_penalty", "require_intersection", "zero_legacy"):
            raise ValueError(f"UNSUPPORTED_MISSING_CANDIDATE_POLICY:{self.missing_candidate_policy!r}")
        forbid_zero_legacy_with_normalization(self.score_normalization, self.missing_candidate_policy)
        if self.attribute_gate_mode not in SUPPORTED_ATTRIBUTE_GATE_MODES:
            raise ValueError(f"UNSUPPORTED_ATTRIBUTE_GATE_MODE:{self.attribute_gate_mode!r}")
        if self.is_empirically_calibrated and self.calibration_status == DEFAULT_CALIBRATION_STATUS:
            raise ValueError(
                "INVALID_CALIBRATION_PROVENANCE: is_empirically_calibrated=True requires non-default calibration_status"
            )


@dataclass(frozen=True)
class FollowUpFusionHit:
    """Ranked candidate hit from an O09 fusion arm."""

    candidate_id: str
    arm_id: str
    score: float
    rank: int
    image_score: float | None
    text_score: float | None
    intent: str
    attribute_gate_status: str
    conjunctive_satisfied: bool | None
    abstention_state: str
    is_empirically_calibrated: bool = False
    calibration_status: str = DEFAULT_CALIBRATION_STATUS
    real_eval_status: str = REAL_EVAL_STATUS


def forbid_zero_legacy_with_normalization(score_normalization: str, missing_candidate_policy: str) -> None:
    """Fail closed if ``zero_legacy`` is combined with score normalization."""
    if score_normalization != "none" and missing_candidate_policy == "zero_legacy":
        raise ValueError(
            "ZERO_LEGACY_FORBIDDEN_WITH_NORMALIZATION: missing_candidate_policy='zero_legacy' "
            "cannot be used when score_normalization != 'none'"
        )


def scale_safe_missing_penalty(observed_scores: Mapping[str, float]) -> float:
    """Return a finite penalty strictly below ``min(observed_scores.values())`` and ``0.0``."""
    if not observed_scores:
        raise ValueError("FINITE_MISSING_PENALTY_UNAVAILABLE:empty_observed_scores")
    min_val = min(float(v) for v in observed_scores.values())
    base = min(0.0, min_val)
    next_down = math.nextafter(base, -math.inf)
    step_down = base - max(1e-6, abs(base) * 1e-6)
    finite_candidates = [x for x in (next_down, step_down) if math.isfinite(x) and x < base]
    if not finite_candidates:
        raise ValueError(f"FINITE_MISSING_PENALTY_UNAVAILABLE:min_score={min_val!r}")
    return min(finite_candidates)


def normalize_arm_scores(
    scores: Mapping[str, float],
    method: str = "zscore",
    *,
    gate_constant_arm: bool = True,
    eps: float = NORM_EPS,
) -> NormalizationResult:
    """Normalize observed arm scores strictly BEFORE ``arm_min_penalty``."""
    if method not in SUPPORTED_NORMALIZATION_METHODS:
        raise ValueError(f"UNSUPPORTED_NORMALIZATION_METHOD:{method!r}")

    n = len(scores)
    if n == 0:
        return NormalizationResult(scores={}, method=method, gated_out=True, status="EMPTY_ARM")

    clean = {str(cid): float(val) for cid, val in scores.items()}
    for cid, val in clean.items():
        if not math.isfinite(val):
            raise ValueError(f"NON_FINITE_ARM_SCORE:{cid!r}={val!r}")

    vals = np.array(list(clean.values()), dtype=np.float64)
    min_val = float(np.min(vals))
    max_val = float(np.max(vals))
    span = max_val - min_val
    mean = float(np.mean(vals))
    std = float(np.std(vals, ddof=0))

    if method == "none":
        if n > 1 and (span <= eps or std <= eps) and gate_constant_arm:
            return NormalizationResult(
                scores={},
                method=method,
                gated_out=True,
                status="CONSTANT_ARM_SPREAD",
                mean=mean,
                std=std,
                min_val=min_val,
                max_val=max_val,
                span=span,
            )
        return NormalizationResult(
            scores=clean,
            method=method,
            gated_out=False,
            status="OK",
            mean=mean,
            std=std,
            min_val=min_val,
            max_val=max_val,
            span=span,
        )

    if n == 1:
        only_cid = next(iter(clean))
        return NormalizationResult(
            scores={only_cid: 0.0},
            method=method,
            gated_out=False,
            status="DEGENERATE_SINGLE_ITEM_ZERO_SHIFT",
            mean=mean,
            std=std,
            min_val=min_val,
            max_val=max_val,
            span=span,
        )

    if span <= eps or std <= eps:
        if gate_constant_arm:
            return NormalizationResult(
                scores={},
                method=method,
                gated_out=True,
                status="CONSTANT_ARM_SPREAD",
                mean=mean,
                std=std,
                min_val=min_val,
                max_val=max_val,
                span=span,
            )
        return NormalizationResult(
            scores={cid: 0.0 for cid in clean},
            method=method,
            gated_out=False,
            status="DEGENERATE_FLAT_ARM_ZERO_SHIFT",
            mean=mean,
            std=std,
            min_val=min_val,
            max_val=max_val,
            span=span,
        )

    if method == "zscore":
        normed = {cid: (val - mean) / std for cid, val in clean.items()}
    else:  # minmax
        normed = {cid: (val - min_val) / span for cid, val in clean.items()}

    return NormalizationResult(
        scores=normed,
        method=method,
        gated_out=False,
        status="OK",
        mean=mean,
        std=std,
        min_val=min_val,
        max_val=max_val,
        span=span,
    )


def validate_dual_scale_gate_inputs(gate_scale_source: str) -> None:
    """Fail closed if within-query ``minmax`` scores are passed to conjunctive/abstention gates."""
    if gate_scale_source == "within_query_minmax":
        raise ValueError(
            "CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE: within-query minmax scores "
            "cannot be used for conjunctive thresholds or weak-arm abstention gates"
        )


def classify_compound_intent(query: str) -> IntentClassification:
    """Deterministically classify a compound query into REINFORCE / SCENE_CONSTRAINT / OVERRIDE_ATTRIBUTE."""
    q_lower = query.strip().lower()
    override_hits = tuple(term.strip() for term in _OVERRIDE_ATTRIBUTE_TERMS if term in q_lower)
    if override_hits:
        return IntentClassification(
            intent="OVERRIDE_ATTRIBUTE",
            matched_constraints=override_hits,
            constraint_classifier_sha256=CONSTRAINT_CLASSIFIER_SHA256,
        )
    scene_hits = tuple(term.strip() for term in _SCENE_CONSTRAINT_TERMS if term in q_lower)
    if scene_hits:
        return IntentClassification(
            intent="SCENE_CONSTRAINT",
            matched_constraints=scene_hits,
            constraint_classifier_sha256=CONSTRAINT_CLASSIFIER_SHA256,
        )
    return IntentClassification(
        intent="REINFORCE",
        matched_constraints=(),
        constraint_classifier_sha256=CONSTRAINT_CLASSIFIER_SHA256,
    )


def evaluate_attribute_gate(
    required_constraints: Sequence[str],
    candidate_attributes: Mapping[str, Any] | None,
    *,
    attribute_gate_mode: str = "demote_uncertain",
) -> AttributeGateResult:
    """Evaluate 3-valued attribute gating without coercing UNKNOWN to 0.0 or IRRELEVANT."""
    if attribute_gate_mode not in SUPPORTED_ATTRIBUTE_GATE_MODES:
        raise ValueError(f"UNSUPPORTED_ATTRIBUTE_GATE_MODE:{attribute_gate_mode!r}")

    if not required_constraints:
        return AttributeGateResult(
            status="MATCHED_PRESENT",
            conjunctive_satisfied=True,
            abstention_state="NONE",
        )

    if candidate_attributes is None or candidate_attributes.get("evidence_status") == "NOT_OBSERVED":
        return AttributeGateResult(
            status="UNKNOWN",
            conjunctive_satisfied=None,
            abstention_state="ABSTAIN_UNKNOWN_ATTRIBUTE",
        )

    saw_unknown = False
    for constraint in required_constraints:
        val = candidate_attributes.get(constraint)
        if val is None or val in ("UNKNOWN", "UNJUDGED", "NOT_OBSERVED"):
            saw_unknown = True
        elif val is False or val == "CONTRADICTED_ABSENT":
            return AttributeGateResult(
                status="CONTRADICTED_ABSENT",
                conjunctive_satisfied=False,
                abstention_state="NONE",
            )

    if saw_unknown:
        return AttributeGateResult(
            status="UNKNOWN",
            conjunctive_satisfied=None,
            abstention_state="ABSTAIN_UNKNOWN_ATTRIBUTE",
        )

    return AttributeGateResult(
        status="MATCHED_PRESENT",
        conjunctive_satisfied=True,
        abstention_state="NONE",
    )


def assert_calibration_split_allowed(split: str, *, eval_only: bool = False) -> None:
    """Enforce CALIBRATION_LEAKAGE_FORBIDDEN: only non-eval-only ``val`` split may calibrate."""
    if eval_only or split == "test" or split != "val":
        raise ValueError(
            f"CALIBRATION_LEAKAGE_FORBIDDEN: split={split!r}, eval_only={eval_only!r} "
            "is not permitted for O09 calibration (requires split='val' and eval_only=False)"
        )


def _rank_scores(scores: Mapping[str, float]) -> dict[str, int]:
    ordered = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
    return {cid: idx + 1 for idx, (cid, _) in enumerate(ordered)}


def run_six_arm_comparison(
    image_scores: Mapping[str, float],
    text_scores: Mapping[str, float],
    *,
    query: str,
    candidate_attributes: Mapping[str, Mapping[str, Any]] | None = None,
    config: FollowUpFusionConfig | None = None,
    gate_scale_source: str = "absolute_or_val",
) -> dict[str, list[FollowUpFusionHit]]:
    """Run all 6 offline comparison arms (A0-A5) on synthetic score dicts (0 MPS)."""
    cfg = config or FollowUpFusionConfig()
    validate_dual_scale_gate_inputs(gate_scale_source)

    intent_res = classify_compound_intent(query)
    all_cids = sorted(set(image_scores.keys()) | set(text_scores.keys()))

    def _build_hits(arm_id: str, scored: list[tuple[str, float, AttributeGateResult]]) -> list[FollowUpFusionHit]:
        hits: list[FollowUpFusionHit] = []
        for idx, (cid, sc, attr_res) in enumerate(scored[: cfg.top_k], start=1):
            hits.append(
                FollowUpFusionHit(
                    candidate_id=cid,
                    arm_id=arm_id,
                    score=sc,
                    rank=idx,
                    image_score=image_scores.get(cid),
                    text_score=text_scores.get(cid),
                    intent=intent_res.intent,
                    attribute_gate_status=attr_res.status,
                    conjunctive_satisfied=attr_res.conjunctive_satisfied,
                    abstention_state=attr_res.abstention_state,
                    is_empirically_calibrated=cfg.is_empirically_calibrated,
                    calibration_status=cfg.calibration_status,
                    real_eval_status=cfg.real_eval_status,
                )
            )
        return hits

    default_attr = AttributeGateResult(status="MATCHED_PRESENT", conjunctive_satisfied=True, abstention_state="NONE")

    # A0: image only
    a0_scored = sorted(
        [(cid, float(sc), default_attr) for cid, sc in image_scores.items()],
        key=lambda x: (-x[1], x[0]),
    )

    # A1: text only
    a1_scored = sorted(
        [(cid, float(sc), default_attr) for cid, sc in text_scores.items()],
        key=lambda x: (-x[1], x[0]),
    )

    # A2: raw linear fuse
    img_pen_raw = scale_safe_missing_penalty(image_scores) if image_scores else 0.0
    txt_pen_raw = scale_safe_missing_penalty(text_scores) if text_scores else 0.0
    a2_scored = sorted(
        [
            (
                cid,
                cfg.image_weight * float(image_scores.get(cid, img_pen_raw))
                + cfg.text_weight * float(text_scores.get(cid, txt_pen_raw)),
                default_attr,
            )
            for cid in all_cids
        ],
        key=lambda x: (-x[1], x[0]),
    )

    # A3: normalized linear fuse (normalization strictly BEFORE arm_min_penalty)
    norm_img = normalize_arm_scores(image_scores, cfg.score_normalization, gate_constant_arm=cfg.gate_constant_arm)
    norm_txt = normalize_arm_scores(text_scores, cfg.score_normalization, gate_constant_arm=cfg.gate_constant_arm)
    img_pen_norm = scale_safe_missing_penalty(norm_img.scores) if norm_img.scores else 0.0
    txt_pen_norm = scale_safe_missing_penalty(norm_txt.scores) if norm_txt.scores else 0.0
    a3_scored = sorted(
        [
            (
                cid,
                cfg.image_weight * float(norm_img.scores.get(cid, img_pen_norm))
                + cfg.text_weight * float(norm_txt.scores.get(cid, txt_pen_norm)),
                default_attr,
            )
            for cid in all_cids
        ],
        key=lambda x: (-x[1], x[0]),
    )

    # A4: weighted RRF
    img_ranks = _rank_scores(image_scores)
    txt_ranks = _rank_scores(text_scores)
    a4_scored = sorted(
        [
            (
                cid,
                (cfg.image_weight / (cfg.rrf_k + img_ranks[cid]) if cid in img_ranks else 0.0)
                + (cfg.text_weight / (cfg.rrf_k + txt_ranks[cid]) if cid in txt_ranks else 0.0),
                default_attr,
            )
            for cid in all_cids
        ],
        key=lambda x: (-x[1], x[0]),
    )

    # A5: query-dependent weights + dual-scale conjunctive + 3-valued attribute gating
    if intent_res.intent == "OVERRIDE_ATTRIBUTE":
        w_img, w_txt = 0.25, 0.75
    elif intent_res.intent == "SCENE_CONSTRAINT":
        w_img, w_txt = 0.40, 0.60
    else:
        w_img, w_txt = cfg.image_weight, cfg.text_weight

    a5_raw: list[tuple[int, float, str, AttributeGateResult]] = []
    for cid in all_cids:
        attr_map = candidate_attributes.get(cid) if candidate_attributes else None
        attr_res = evaluate_attribute_gate(
            intent_res.matched_constraints,
            attr_map,
            attribute_gate_mode=cfg.attribute_gate_mode,
        )
        abs_img = image_scores.get(cid)
        abs_txt = text_scores.get(cid)
        thresh_ok = (
            abs_img is not None
            and abs_txt is not None
            and abs_img >= cfg.conjunctive_min_image_score
            and abs_txt >= cfg.conjunctive_min_text_score
        )
        if attr_res.status == "CONTRADICTED_ABSENT" or not thresh_ok:
            if cfg.attribute_gate_mode == "exclude":
                continue
            tier = 2
            eff_attr = AttributeGateResult(
                status=attr_res.status if attr_res.status == "CONTRADICTED_ABSENT" else "CONTRADICTED_ABSENT",
                conjunctive_satisfied=False,
                abstention_state=attr_res.abstention_state,
            )
        elif attr_res.status == "UNKNOWN":
            if cfg.attribute_gate_mode == "exclude":
                continue
            tier = 1
            eff_attr = attr_res
        else:
            tier = 0
            eff_attr = attr_res

        blend = w_img * float(norm_img.scores.get(cid, img_pen_norm)) + w_txt * float(
            norm_txt.scores.get(cid, txt_pen_norm)
        )
        a5_raw.append((tier, -blend, cid, eff_attr))

    a5_raw.sort(key=lambda x: (x[0], x[1], x[2]))
    a5_scored = [(cid, -neg_blend, eff_attr) for _, neg_blend, cid, eff_attr in a5_raw]

    return {
        "A0_image_only": _build_hits("A0_image_only", a0_scored),
        "A1_text_b1": _build_hits("A1_text_b1", a1_scored),
        "A2_raw_linear_fuse": _build_hits("A2_raw_linear_fuse", a2_scored),
        "A3_norm_linear_fuse": _build_hits("A3_norm_linear_fuse", a3_scored),
        "A4_weighted_rrf": _build_hits("A4_weighted_rrf", a4_scored),
        "A5_query_dep_conjunctive": _build_hits("A5_query_dep_conjunctive", a5_scored),
    }


__all__ = [
    "ARM_IDS",
    "AttributeGateResult",
    "CONSTRAINT_CLASSIFIER_SHA256",
    "DEFAULT_CALIBRATION_STATUS",
    "FollowUpFusionConfig",
    "FollowUpFusionHit",
    "IntentClassification",
    "NORM_EPS",
    "NormalizationResult",
    "REAL_EVAL_STATUS",
    "assert_calibration_split_allowed",
    "classify_compound_intent",
    "evaluate_attribute_gate",
    "forbid_zero_legacy_with_normalization",
    "normalize_arm_scores",
    "run_six_arm_comparison",
    "scale_safe_missing_penalty",
    "validate_dual_scale_gate_inputs",
]
