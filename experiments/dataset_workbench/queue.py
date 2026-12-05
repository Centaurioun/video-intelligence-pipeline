"""5-tier follow-up review queue, seeded stratified random audit, Wilson CI, and human adjudication."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
import random
import sqlite3
from types import MappingProxyType
from typing import Any

from gate0.identity import opaque_id

from dataset_workbench.consensus import (
    CellConsensus,
    ConsensusConfig,
    ConsensusReport,
    compute_panel_consensus,
)
from dataset_workbench.profiles import DomainProfile

TIER_LABELS: dict[int, str] = {
    1: "OPPOSED_FAMILY_CONSENSUS",
    2: "WITHIN_FAMILY_INSTABILITY_OR_RULE_CONFLICT",
    3: "UNCERTAIN_OR_OCCLUDED_CUES",
    4: "HARD_NEGATIVE_COLLISION",
    5: "RANDOM_CONSENSUS_AUDIT",
}

VALID_ADJUDICATION_STATES: frozenset[str] = frozenset(
    {"STRICT", "BROAD_ONLY", "IRRELEVANT", "UNKNOWN"}
)

_WILSON_Z_95 = 1.959963984540054


@dataclass(frozen=True)
class HumanAdjudicationRecord:
    """Persisted blind human adjudication record."""

    adjudication_id: str
    asset_id: str
    concept_id: str
    relevance_state: str
    queue_origin: str
    reviewer_id: str
    blind_mode: bool
    notes: str | None
    created_at: str


@dataclass(frozen=True)
class QueueItem:
    """Single prioritized (asset_id, concept_id) item in the 5-tier follow-up queue."""

    asset_id: str
    concept_id: str
    tier: int
    tier_label: str
    queue_reasons: tuple[str, ...]
    consensus_status: str
    consensus_relevance: str
    severity_score: float
    human_review_state: str = "HUMAN_PENDING"
    advisory_flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class FollowupQueueReport:
    """5-tier follow-up queue, seeded random audit summary, Wilson 95% CI, and stop triggers."""

    items: tuple[QueueItem, ...]
    audit_sample_ids: tuple[str, ...]
    unanimous_error_rate: float | None
    wilson_ci_95: tuple[float, float] | None
    recalibration_required: bool
    audit_sample_keys: tuple[tuple[str, str], ...] = ()
    recalibration_concepts: tuple[str, ...] = ()
    concept_audit_metrics: Mapping[str, Mapping[str, Any]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    audit_summary: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def wilson_ci_95(errors: int, total: int) -> tuple[float, float] | None:
    """Compute the 95% Wilson score confidence interval for k errors in n trials."""
    if total <= 0:
        return None
    if errors < 0 or errors > total:
        raise ValueError(f"errors ({errors}) must be in [0, total ({total})]")
    p_hat = errors / total
    z2 = _WILSON_Z_95 * _WILSON_Z_95
    denom = 1.0 + z2 / total
    center = (p_hat + z2 / (2.0 * total)) / denom
    margin = (_WILSON_Z_95 * math.sqrt((p_hat * (1.0 - p_hat)) / total + z2 / (4.0 * total * total))) / denom
    lo = max(0.0, center - margin)
    hi = min(1.0, center + margin)
    return (round(lo, 9), round(hi, 9))


def record_human_adjudication(
    db: sqlite3.Connection,
    *,
    asset_id: str,
    concept_id: str,
    relevance_state: str,
    queue_origin: str = "MANUAL_REVIEW",
    reviewer_id: str = "owner_local",
    blind_mode: bool = True,
    notes: str | None = None,
    profile: DomainProfile | None = None,
) -> HumanAdjudicationRecord:
    """Validate and persist a human adjudication into `human_adjudications`."""
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("asset_id must be a non-empty string")
    if not isinstance(concept_id, str) or not concept_id.strip():
        raise ValueError("concept_id must be a non-empty string")
    if relevance_state not in VALID_ADJUDICATION_STATES:
        raise ValueError(
            f"INVALID_RELEVANCE_STATE:{relevance_state!r}; expected one of {sorted(VALID_ADJUDICATION_STATES)}"
        )
    if not isinstance(queue_origin, str) or not queue_origin.strip():
        raise ValueError("queue_origin must be a non-empty string")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        raise ValueError("reviewer_id must be a non-empty string")
    if not isinstance(blind_mode, bool):
        raise ValueError("blind_mode must be a bool")
    if notes is not None and not isinstance(notes, str):
        raise ValueError("notes must be str or None")
    if profile is not None:
        still_set = set(profile.still_frame_concepts())
        if concept_id not in still_set:
            raise ValueError(f"CONCEPT_NOT_IN_STILL_FRAME_PROFILE:{concept_id}")

    exists = db.execute("SELECT 1 FROM assets WHERE asset_id = ?", (asset_id,)).fetchone()
    if exists is None:
        raise ValueError(f"UNKNOWN_ASSET_ID:{asset_id}")

    created_at = _utc_now_iso()
    attempt = 0
    savepoint = "wb_record_adj"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint}")
    try:
        while True:
            adjudication_id = opaque_id(
                "adj",
                {
                    "asset_id": asset_id,
                    "concept_id": concept_id,
                    "relevance_state": relevance_state,
                    "queue_origin": queue_origin,
                    "reviewer_id": reviewer_id,
                    "created_at": created_at,
                    "attempt": attempt,
                },
            )
            clash = db.execute(
                "SELECT 1 FROM human_adjudications WHERE adjudication_id = ?",
                (adjudication_id,),
            ).fetchone()
            if clash is None:
                break
            attempt += 1

        db.execute(
            """
            INSERT INTO human_adjudications (
                adjudication_id, asset_id, concept_id, relevance_state,
                queue_origin, reviewer_id, blind_mode, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                adjudication_id,
                asset_id,
                concept_id,
                relevance_state,
                queue_origin,
                reviewer_id,
                int(blind_mode),
                notes,
                created_at,
            ),
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
        db.execute(f"RELEASE SAVEPOINT {savepoint}")
        raise

    return HumanAdjudicationRecord(
        adjudication_id=adjudication_id,
        asset_id=asset_id,
        concept_id=concept_id,
        relevance_state=relevance_state,
        queue_origin=queue_origin,
        reviewer_id=reviewer_id,
        blind_mode=blind_mode,
        notes=notes,
        created_at=created_at,
    )


def _stratified_audit_sample(
    provisional_cells: list[CellConsensus],
    *,
    audit_seed: str | int,
    audit_rate: float,
    min_audit_items: int,
) -> tuple[tuple[str, str], ...]:
    if not provisional_cells or audit_rate <= 0.0:
        return ()
    total_eligible = len(provisional_cells)
    effective_min = min_audit_items if total_eligible >= 50 else 1
    target_k = min(total_eligible, max(effective_min, math.ceil(total_eligible * float(audit_rate))))
    if target_k <= 0:
        return ()

    strata: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for cell in provisional_cells:
        strata[(cell.concept_id, cell.consensus_relevance)].append(
            (cell.asset_id, cell.concept_id)
        )
    for key in strata:
        strata[key].sort()

    ordered_strata = sorted(strata.keys())
    rng = random.Random(audit_seed)

    # Largest-remainder (Hamilton) allocation across strata
    quotas: dict[tuple[str, str], int] = {}
    remainders: list[tuple[float, float, tuple[str, str]]] = []
    assigned = 0
    for stratum_key in ordered_strata:
        n_s = len(strata[stratum_key])
        exact = (n_s * target_k) / total_eligible
        base = min(n_s, int(math.floor(exact)))
        quotas[stratum_key] = base
        assigned += base
        remainders.append((exact - base, rng.random(), stratum_key))

    remaining = target_k - assigned
    if remaining > 0:
        remainders.sort(key=lambda item: (-item[0], -item[1], item[2]))
        for _, _, stratum_key in remainders:
            if remaining <= 0:
                break
            if quotas[stratum_key] < len(strata[stratum_key]):
                quotas[stratum_key] += 1
                remaining -= 1

    sampled: list[tuple[str, str]] = []
    for stratum_key in ordered_strata:
        k_s = quotas[stratum_key]
        if k_s > 0:
            sampled.extend(rng.sample(strata[stratum_key], k_s))
    return tuple(sorted(sampled))


def build_followup_and_audit_queue(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    audit_seed: str | int,
    config: ConsensusConfig | None = None,
    consensus_report: ConsensusReport | None = None,
) -> FollowupQueueReport:
    """Build 5-tier follow-up queue, seeded 15-20% stratified random audit, Wilson CI, and stop triggers."""
    cfg = config if config is not None else ConsensusConfig()
    if not isinstance(cfg, ConsensusConfig):
        raise TypeError("config must be a ConsensusConfig or None")
    if isinstance(audit_seed, bool) or not isinstance(audit_seed, (str, int)):
        raise ValueError("audit_seed must be str or int")

    report = (
        consensus_report
        if consensus_report is not None
        else compute_panel_consensus(db, profile, config=cfg)
    )

    # Load rule evaluations
    rules_by_pair: dict[tuple[str, str], tuple[str, tuple[str, ...], tuple[str, ...]]] = {}
    for aid, cid, outcome, checks_json, flags_json in db.execute(
        """
        SELECT asset_id, concept_id, rule_outcome, triggered_checks_json, advisory_flags_json
        FROM rule_evaluations
        """
    ).fetchall():
        try:
            checks = tuple(str(x) for x in json.loads(str(checks_json or "[]")))
        except Exception:
            checks = ()
        try:
            flags = tuple(str(x) for x in json.loads(str(flags_json or "[]")))
        except Exception:
            flags = ()
        rules_by_pair[(str(aid), str(cid))] = (str(outcome), checks, flags)

    # Load MediaPipe advisories
    mp_by_asset: dict[str, tuple[str, tuple[str, ...], float | None]] = {}
    for aid, status, flags_json, lower_vis in db.execute(
        """
        SELECT asset_id, detection_status, advisory_flags_json, lower_body_visibility
        FROM mediapipe_advisory
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        try:
            flags = tuple(str(x) for x in json.loads(str(flags_json or "[]")))
        except Exception:
            flags = ()
        mp_by_asset[str(aid)] = (
            str(status),
            flags,
            float(lower_vis) if lower_vis is not None else None,
        )

    # Load asset flags (dup_cluster_id, text overlay) & low-res tile flags
    dup_by_asset: dict[str, str | None] = {}
    overlay_by_asset: dict[str, bool] = {}
    for aid, dup_cid, text_overlay in db.execute(
        "SELECT asset_id, dup_cluster_id, has_burned_in_text_overlay FROM assets"
    ).fetchall():
        dup_by_asset[str(aid)] = str(dup_cid) if dup_cid else None
        overlay_by_asset[str(aid)] = bool(text_overlay)

    low_res_assets: set[str] = {
        str(r[0])
        for r in db.execute(
            "SELECT DISTINCT asset_id FROM contact_sheet_tiles WHERE low_source_resolution = 1"
        ).fetchall()
    }

    # Observation-level uncertainty / unobserved flags
    unjudged_assets: set[str] = set()
    uncertain_pairs: set[tuple[str, str]] = set()
    positive_pairs: set[tuple[str, str]] = set()
    for aid, img_obs, status, concepts_json in db.execute(
        "SELECT asset_id, image_observed, status, concepts_json FROM ai_tile_observations"
    ).fetchall():
        aid_s = str(aid)
        if str(status) != "COMMITTED" or not bool(img_obs):
            unjudged_assets.add(aid_s)
        try:
            c_map = json.loads(str(concepts_json or "{}"))
        except Exception:
            c_map = {}
        if isinstance(c_map, Mapping):
            for cid, vote in c_map.items():
                v_s = str(vote)
                if v_s in ("uncertain", "not_visible_occluded", "not_observed"):
                    uncertain_pairs.add((aid_s, str(cid)))
                elif v_s in ("present_strict", "present_broad_only"):
                    positive_pairs.add((aid_s, str(cid)))

    # Load latest human adjudications
    human_adj_by_pair: dict[tuple[str, str], tuple[str, str, str]] = {}
    for adj_id, aid, cid, rel_state, q_origin in db.execute(
        """
        SELECT adjudication_id, asset_id, concept_id, relevance_state, queue_origin
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        human_adj_by_pair[(str(aid), str(cid))] = (
            str(adj_id),
            str(rel_state),
            str(q_origin),
        )

    # Seeded stratified random audit from AI_CONSENSUS_PROVISIONAL cells
    provisional_cells = [
        c for c in report.cells if c.consensus_status == "AI_CONSENSUS_PROVISIONAL"
    ]
    audit_sample_keys = _stratified_audit_sample(
        provisional_cells,
        audit_seed=audit_seed,
        audit_rate=cfg.audit_rate,
        min_audit_items=cfg.min_audit_items,
    )
    audit_set = set(audit_sample_keys)
    audit_sample_ids = tuple(dict.fromkeys(aid for aid, _ in audit_sample_keys))

    # Compute audit empirical error, Wilson 95% CI, and recalibration stop triggers
    provisional_by_key = {(c.asset_id, c.concept_id): c for c in provisional_cells}
    audited_total = 0
    audited_errors = 0
    concept_audited: dict[str, int] = defaultdict(int)
    concept_errors: dict[str, int] = defaultdict(int)

    for key, cell in sorted(provisional_by_key.items()):
        adj = human_adj_by_pair.get(key)
        if adj is None:
            continue
        _, human_rel, q_origin = adj
        if q_origin == "RANDOM_AUDIT" or key in audit_set:
            audited_total += 1
            concept_audited[cell.concept_id] += 1
            if human_rel != cell.consensus_relevance:
                audited_errors += 1
                concept_errors[cell.concept_id] += 1

    unanimous_error_rate: float | None = (
        round(audited_errors / audited_total, 9) if audited_total > 0 else None
    )
    ci_95 = wilson_ci_95(audited_errors, audited_total)

    concept_audit_metrics: dict[str, Mapping[str, Any]] = {}
    recal_concepts: list[str] = []
    for cid in sorted(concept_audited.keys()):
        n_c = concept_audited[cid]
        e_c = concept_errors[cid]
        err_c = round(e_c / n_c, 9)
        recal_c = err_c > cfg.stop_trigger_concept_error
        if recal_c:
            recal_concepts.append(cid)
        concept_audit_metrics[cid] = MappingProxyType(
            {
                "audited_count": n_c,
                "error_count": e_c,
                "error_rate": err_c,
                "wilson_ci_95": wilson_ci_95(e_c, n_c),
                "recalibration_required": recal_c,
            }
        )

    recalibration_required = bool(
        (unanimous_error_rate is not None and unanimous_error_rate > cfg.stop_trigger_overall_error)
        or recal_concepts
    )

    # Index cell relevance by asset and by dup_cluster_id for P4 checks
    cell_by_pair = {(c.asset_id, c.concept_id): c for c in report.cells}
    cluster_concept_rels: dict[tuple[str, str], set[str]] = defaultdict(set)
    for c in report.cells:
        d_cid = dup_by_asset.get(c.asset_id)
        if d_cid and c.consensus_relevance in ("STRICT", "BROAD_ONLY", "IRRELEVANT"):
            cluster_concept_rels[(d_cid, c.concept_id)].add(c.consensus_relevance)

    queue_items: list[QueueItem] = []
    for cell in report.cells:
        key = (cell.asset_id, cell.concept_id)
        tiers_and_reasons: list[tuple[int, str]] = []
        advisory_flags: list[str] = []

        rule_info = rules_by_pair.get(key)
        rule_outcome = rule_info[0] if rule_info is not None else None
        if rule_info is not None:
            for fl in rule_info[2]:
                if fl not in advisory_flags:
                    advisory_flags.append(fl)

        mp_info = mp_by_asset.get(cell.asset_id)
        mp_status = mp_info[0] if mp_info is not None else "NOT_OBSERVED"
        mp_flags = mp_info[1] if mp_info is not None else ()
        for fl in mp_flags:
            if fl not in advisory_flags:
                advisory_flags.append(fl)

        # Tier 1: OPPOSED_FAMILY_CONSENSUS
        if (
            "CRITICAL_CROSS_FAMILY_CONFLICT" in cell.conflict_flags
            or cell.ordinal_gap == 2
        ):
            tiers_and_reasons.append((1, "OPPOSED_FAMILY_CONSENSUS"))

        # Tier 2: WITHIN_FAMILY_INSTABILITY_OR_RULE_CONFLICT
        has_geom_conflict = any(
            fl.startswith("ADVISORY_GEOMETRY_CONFLICT:") for fl in advisory_flags
        )
        if (
            any(
                flag in cell.conflict_flags
                for flag in (
                    "WITHIN_FAMILY_TIE",
                    "LOW_WITHIN_FAMILY_MODAL_SHARE",
                    "HIGH_WITHIN_FAMILY_ENTROPY",
                    "CROSS_FAMILY_DISAGREEMENT",
                    "ADJACENT_CROSS_FAMILY_CONFLICT",
                    "RULE_CONFLICT",
                )
            )
            or cell.ordinal_gap == 1
            or rule_outcome in ("RULE_CONFLICT", "FAIL")
            or has_geom_conflict
        ):
            tiers_and_reasons.append((2, "WITHIN_FAMILY_INSTABILITY_OR_RULE_CONFLICT"))

        # Tier 3: UNCERTAIN_OR_OCCLUDED_CUES
        cell_model_drift = any(
            len(fs.observed_model_ids) > 1 for fs in cell.family_summaries.values()
        )
        if (
            rule_outcome == "INDETERMINATE"
            or "INDETERMINATE" in cell.conflict_flags
            or "INSUFFICIENT_FAMILIES_OR_SESSIONS" in cell.conflict_flags
            or cell.consensus_status == "UNKNOWN"
            or cell.consensus_relevance == "UNKNOWN"
            or key in uncertain_pairs
            or cell.asset_id in unjudged_assets
            or cell.asset_id in low_res_assets
            or overlay_by_asset.get(cell.asset_id, False)
            or mp_status == "OCCLUDED"
            or "ADVISORY_LOW_FOOT_VISIBILITY" in mp_flags
            or "ADVISORY_BORDER_CROP_RISK" in mp_flags
            or cell_model_drift
        ):
            tiers_and_reasons.append((3, "UNCERTAIN_OR_OCCLUDED_CUES"))

        # Tier 4: HARD_NEGATIVE_COLLISION
        has_hn_collision = False
        try:
            concept_spec = profile.concept_by_id(cell.concept_id)
        except KeyError:
            concept_spec = None

        if concept_spec is not None and (
            cell.consensus_relevance in ("STRICT", "BROAD_ONLY", "UNKNOWN")
            or key in positive_pairs
        ):
            for hn_cid in concept_spec.hard_negatives:
                hn_key = (cell.asset_id, hn_cid)
                hn_cell = cell_by_pair.get(hn_key)
                if hn_key in positive_pairs or (
                    hn_cell is not None and hn_cell.consensus_relevance in ("STRICT", "BROAD_ONLY")
                ):
                    has_hn_collision = True
                    advisory_flags.append(f"HARD_NEGATIVE_COLLISION:{hn_cid}")
                    break

        d_cid = dup_by_asset.get(cell.asset_id)
        if d_cid and len(cluster_concept_rels.get((d_cid, cell.concept_id), set())) > 1:
            has_hn_collision = True
            advisory_flags.append(f"DUP_CLUSTER_LABEL_COLLISION:{d_cid}")

        if has_hn_collision:
            tiers_and_reasons.append((4, "HARD_NEGATIVE_COLLISION"))

        # Tier 5: RANDOM_CONSENSUS_AUDIT
        if key in audit_set:
            tiers_and_reasons.append((5, "RANDOM_CONSENSUS_AUDIT"))

        if not tiers_and_reasons:
            continue

        best_tier = min(t for t, _ in tiers_and_reasons)
        reasons = tuple(
            r for _, r in sorted(tiers_and_reasons, key=lambda pair: (pair[0], pair[1]))
        )
        max_ent = max(
            (fs.entropy_bits or 0.0 for fs in cell.family_summaries.values()),
            default=0.0,
        )
        severity_score = round(
            (cell.tvd or 0.0)
            + max_ent
            + float(cell.ordinal_gap or 0)
            + (1.0 if best_tier <= 2 else 0.0),
            6,
        )
        review_state = "HUMAN_ADJUDICATED" if key in human_adj_by_pair else "HUMAN_PENDING"

        queue_items.append(
            QueueItem(
                asset_id=cell.asset_id,
                concept_id=cell.concept_id,
                tier=best_tier,
                tier_label=TIER_LABELS[best_tier],
                queue_reasons=reasons,
                consensus_status=cell.consensus_status,
                consensus_relevance=cell.consensus_relevance,
                severity_score=severity_score,
                human_review_state=review_state,
                advisory_flags=tuple(dict.fromkeys(advisory_flags)),
            )
        )

    queue_items.sort(
        key=lambda item: (item.tier, -item.severity_score, item.asset_id, item.concept_id)
    )

    audit_summary = MappingProxyType(
        {
            "audit_seed": audit_seed,
            "audit_rate": float(cfg.audit_rate),
            "min_audit_items": int(cfg.min_audit_items),
            "eligible_count": len(provisional_cells),
            "sampled_count": len(audit_sample_keys),
            "audited_count": audited_total,
            "error_count": audited_errors,
            "unanimous_error_rate": unanimous_error_rate,
            "wilson_ci_95": list(ci_95) if ci_95 is not None else None,
            "stop_trigger_overall_error": float(cfg.stop_trigger_overall_error),
            "stop_trigger_concept_error": float(cfg.stop_trigger_concept_error),
            "recalibration_required": recalibration_required,
            "recalibration_concepts": list(recal_concepts),
        }
    )

    return FollowupQueueReport(
        items=tuple(queue_items),
        audit_sample_ids=audit_sample_ids,
        unanimous_error_rate=unanimous_error_rate,
        wilson_ci_95=ci_95,
        recalibration_required=recalibration_required,
        audit_sample_keys=audit_sample_keys,
        recalibration_concepts=tuple(recal_concepts),
        concept_audit_metrics=MappingProxyType(concept_audit_metrics),
        audit_summary=audit_summary,
    )


__all__ = [
    "FollowupQueueReport",
    "HumanAdjudicationRecord",
    "QueueItem",
    "TIER_LABELS",
    "VALID_ADJUDICATION_STATES",
    "build_followup_and_audit_queue",
    "record_human_adjudication",
    "wilson_ci_95",
]
