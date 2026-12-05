"""Live dataset coverage, agreement, epistemic abstention, audit CI, and power statistics."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field, fields, is_dataclass
import json
import sqlite3
from types import MappingProxyType
from typing import Any

from eg2_research.eval_harness import assess_statistical_power
from gate0.split import relation_components

from dataset_workbench.consensus import (
    ABSTENTION_VOTES,
    VOTE_TO_RELEVANCE,
    ConsensusConfig,
    compute_panel_consensus,
)
from dataset_workbench.profiles import DomainProfile
from dataset_workbench.queue import build_followup_and_audit_queue
from dataset_workbench.splitting import SplitAssignment


@dataclass(frozen=True)
class WorkbenchStats:
    """Comprehensive silver-dataset coverage, agreement, audit, and power summary."""

    total_assets: int
    unique_dup_clusters: int
    rights_funnel: Mapping[str, int]
    concept_counts: Mapping[str, Mapping[str, int]]
    valid_coverage_rate: float
    epistemic_abstention_rate: float
    within_family_metrics: Mapping[str, Any]
    cross_family_metrics: Mapping[str, Any]
    audit_summary: Mapping[str, Any]
    rule_conflict_rate: float
    power_assessment: Mapping[str, Any]
    dedup_compression_ratio: float = 1.0
    split_counts: Mapping[str, int] = field(
        default_factory=lambda: MappingProxyType({"train": 0, "val": 0, "test": 0})
    )
    human_gold_accepted: bool = False
    dataset_tier: str = "SILVER_EXPLORATORY"
    panel_profile_id: str = "adaptive_1x1_starter"
    rule_evaluation_count: int = 0
    rule_conflict_count: int = 0
    rule_indeterminate_count: int = 0
    mediapipe_status_counts: Mapping[str, int] = field(
        default_factory=lambda: MappingProxyType({})
    )


def _count_independent_groups(db: sqlite3.Connection) -> int:
    rows = db.execute(
        """
        SELECT asset_id, original_sha256, source_id, source_revision_sha256,
               group_id, performer_group_id, session_id, derived_from_asset_id,
               dup_cluster_id
        FROM assets
        ORDER BY asset_id ASC
        """
    ).fetchall()
    if not rows:
        return 0
    asset_ids = [str(r[0]) for r in rows]
    seen_ids = set(asset_ids)
    buckets: list[dict[str, list[str]]] = [defaultdict(list) for _ in range(8)]
    by_source = buckets[1]
    derived_refs: list[tuple[str, str]] = []

    for row in rows:
        aid = str(row[0])
        buckets[0][str(row[1])].append(aid)  # original_sha256
        buckets[1][str(row[2])].append(aid)  # source_id
        buckets[2][str(row[3])].append(aid)  # source_revision_sha256
        buckets[3][str(row[4])].append(aid)  # group_id
        buckets[4][str(row[5])].append(aid)  # performer_group_id
        buckets[5][str(row[6])].append(aid)  # session_id
        if row[7] is not None:
            parent = str(row[7])
            buckets[6][parent].append(aid)
            derived_refs.append((aid, parent))
        if row[8] is not None:
            buckets[7][str(row[8])].append(aid)

    edges: list[tuple[str, str]] = []
    for bucket in buckets:
        for members in bucket.values():
            if len(members) > 1:
                head = members[0]
                for other in members[1:]:
                    edges.append((head, other))
    for aid, parent in derived_refs:
        if parent in seen_ids:
            edges.append((aid, parent))
        for match in by_source.get(parent, ()):
            edges.append((aid, match))

    return len(relation_components(asset_ids, edges))


def _latest_split_counts(db: sqlite3.Connection) -> dict[str, int]:
    counts = {"train": 0, "val": 0, "test": 0}
    latest = db.execute(
        """
        SELECT split_version
        FROM dataset_splits
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    if latest is None:
        return counts
    rows = db.execute(
        "SELECT split_name, COUNT(*) FROM dataset_splits WHERE split_version = ? GROUP BY split_name",
        (str(latest[0]),),
    ).fetchall()
    for sname, cnt in rows:
        if str(sname) in counts:
            counts[str(sname)] = int(cnt)
    return counts


def compute_workbench_stats(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    split_assignment: SplitAssignment | None = None,
    consensus_config: ConsensusConfig | None = None,
    audit_seed: str | int = "stats_audit_v1",
) -> WorkbenchStats:
    """Compute live dataset statistics, family-aware agreement, audit CI, and statistical power."""
    cfg = consensus_config if consensus_config is not None else ConsensusConfig()
    if not isinstance(cfg, ConsensusConfig):
        raise TypeError("consensus_config must be a ConsensusConfig or None")

    asset_rows = db.execute(
        """
        SELECT a.asset_id, a.dup_cluster_id,
               COALESCE(r.catalogue_eligible, 1) AS catalogue_eligible,
               COALESCE(r.eval_eligible, 0) AS eval_eligible,
               COALESCE(r.third_party_ai_processing_eligible, 0) AS ai_eligible,
               COALESCE(r.training_eligible, 0) AS training_eligible,
               COALESCE(r.minors_excluded, 0) AS minors_excluded,
               COALESCE(r.pii_redacted, 1) AS pii_redacted,
               COALESCE(r.derived_artifact_cleared, 0) AS derived_artifact_cleared
        FROM assets a
        LEFT JOIN asset_rights r ON a.asset_id = r.asset_id
        ORDER BY a.asset_id ASC
        """
    ).fetchall()

    total_assets = len(asset_rows)
    cluster_keys: set[str] = set()
    rights_funnel = {
        "total_assets": total_assets,
        "catalogue_eligible": 0,
        "eval_eligible": 0,
        "third_party_ai_processing_eligible": 0,
        "training_eligible": 0,
        "minors_excluded": 0,
        "pii_redacted": 0,
        "derived_artifact_cleared": 0,
    }
    asset_ids: list[str] = []
    for row in asset_rows:
        aid = str(row[0])
        asset_ids.append(aid)
        dup_cid = str(row[1]) if row[1] else f"singleton_{aid}"
        cluster_keys.add(dup_cid)
        if bool(row[2]):
            rights_funnel["catalogue_eligible"] += 1
        if bool(row[3]):
            rights_funnel["eval_eligible"] += 1
        if bool(row[4]):
            rights_funnel["third_party_ai_processing_eligible"] += 1
        if bool(row[5]):
            rights_funnel["training_eligible"] += 1
        if bool(row[6]):
            rights_funnel["minors_excluded"] += 1
        if bool(row[7]):
            rights_funnel["pii_redacted"] += 1
        if bool(row[8]):
            rights_funnel["derived_artifact_cleared"] += 1

    unique_dup_clusters = len(cluster_keys)
    dedup_compression_ratio = (
        round(total_assets / unique_dup_clusters, 4) if unique_dup_clusters > 0 else 1.0
    )

    consensus_report = compute_panel_consensus(db, profile, config=cfg)
    queue_report = build_followup_and_audit_queue(
        db,
        profile,
        audit_seed=audit_seed,
        config=cfg,
        consensus_report=consensus_report,
    )

    # Human adjudications override cell state for coverage/concept counts
    human_adj: dict[tuple[str, str], str] = {}
    for aid, cid, rel_state in db.execute(
        """
        SELECT asset_id, concept_id, relevance_state
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        human_adj[(str(aid), str(cid))] = str(rel_state)

    still_concepts = profile.still_frame_concepts()
    cell_by_pair = {(c.asset_id, c.concept_id): c for c in consensus_report.cells}
    active_concepts = [
        cid
        for cid in still_concepts
        if any(c.concept_id == cid for c in consensus_report.cells)
        or any(k_cid == cid for _, k_cid in human_adj)
    ]

    concept_counts_mut: dict[str, dict[str, int]] = {}
    total_cells = 0
    valid_resolved_cells = 0
    unknown_cells = 0

    for cid in active_concepts:
        counts = {
            "STRICT": 0,
            "BROAD_ONLY": 0,
            "IRRELEVANT": 0,
            "UNKNOWN": 0,
            "UNJUDGED": 0,
            "human_adjudicated": 0,
            "ai_provisional": 0,
            "escalated": 0,
        }
        for aid in asset_ids:
            total_cells += 1
            pair = (aid, cid)
            if pair in human_adj:
                rel = human_adj[pair]
                counts[rel if rel in counts else "UNKNOWN"] += 1
                counts["human_adjudicated"] += 1
            elif pair in cell_by_pair:
                cell = cell_by_pair[pair]
                rel = cell.consensus_relevance
                counts[rel if rel in counts else "UNKNOWN"] += 1
                if cell.consensus_status == "AI_CONSENSUS_PROVISIONAL":
                    counts["ai_provisional"] += 1
                elif cell.consensus_status == "ESCALATED_PENDING_REVIEW":
                    counts["escalated"] += 1
            else:
                rel = "UNJUDGED"
                counts["UNJUDGED"] += 1

            if rel in ("STRICT", "BROAD_ONLY", "IRRELEVANT"):
                valid_resolved_cells += 1
            elif rel == "UNKNOWN":
                unknown_cells += 1
        concept_counts_mut[cid] = counts

    valid_coverage_rate = (
        round(valid_resolved_cells / total_cells, 6) if total_cells > 0 else 0.0
    )

    # Epistemic abstention rate across committed AI concept votes (falls back to UNKNOWN cell share)
    ai_valid_votes = 0
    ai_abstain_votes = 0
    still_set = set(still_concepts)
    for concepts_json, in db.execute(
        "SELECT concepts_json FROM ai_tile_observations WHERE status = 'COMMITTED'"
    ).fetchall():
        try:
            parsed = json.loads(str(concepts_json or "{}"))
        except Exception:
            parsed = {}
        if not isinstance(parsed, Mapping):
            continue
        for cid, vote in parsed.items():
            if str(cid) not in still_set:
                continue
            v_str = str(vote)
            if v_str in VOTE_TO_RELEVANCE and v_str != "not_observed":
                ai_valid_votes += 1
                if v_str in ABSTENTION_VOTES:
                    ai_abstain_votes += 1

    if ai_valid_votes > 0:
        epistemic_abstention_rate = round(ai_abstain_votes / ai_valid_votes, 6)
    elif total_cells > 0:
        epistemic_abstention_rate = round(unknown_cells / total_cells, 6)
    else:
        epistemic_abstention_rate = 0.0

    # Rule evaluations summary
    rule_outcomes = Counter(
        str(r[0]) for r in db.execute("SELECT rule_outcome FROM rule_evaluations").fetchall()
    )
    rule_eval_total = sum(rule_outcomes.values())
    rule_conflict_count = rule_outcomes.get("RULE_CONFLICT", 0) + rule_outcomes.get("FAIL", 0)
    rule_indeterminate_count = rule_outcomes.get("INDETERMINATE", 0)
    rule_conflict_rate = (
        round(rule_conflict_count / rule_eval_total, 6) if rule_eval_total > 0 else 0.0
    )

    # MediaPipe status counts
    mp_counts = Counter(
        str(r[0]) for r in db.execute("SELECT detection_status FROM mediapipe_advisory").fetchall()
    )

    # Split counts & independent-group power assessment
    if split_assignment is not None:
        split_counts = {
            "train": sum(1 for v in split_assignment.split_by_sample_id.values() if v == "train"),
            "val": sum(1 for v in split_assignment.split_by_sample_id.values() if v == "val"),
            "test": sum(1 for v in split_assignment.split_by_sample_id.values() if v == "test"),
        }
        observed_groups = len(set(split_assignment.component_by_sample_id.values()))
    else:
        split_counts = _latest_split_counts(db)
        observed_groups = _count_independent_groups(db)

    power_assessment = assess_statistical_power(
        observed_groups,
        power_spec=None,
        min_bootstrap_groups=10,
    ).to_dict()

    frozen_concept_counts = MappingProxyType(
        {cid: MappingProxyType(cnts) for cid, cnts in concept_counts_mut.items()}
    )

    return WorkbenchStats(
        total_assets=total_assets,
        unique_dup_clusters=unique_dup_clusters,
        rights_funnel=MappingProxyType(rights_funnel),
        concept_counts=frozen_concept_counts,
        valid_coverage_rate=valid_coverage_rate,
        epistemic_abstention_rate=epistemic_abstention_rate,
        within_family_metrics=consensus_report.within_family_metrics,
        cross_family_metrics=consensus_report.cross_family_metrics,
        audit_summary=queue_report.audit_summary,
        rule_conflict_rate=rule_conflict_rate,
        power_assessment=MappingProxyType(power_assessment),
        dedup_compression_ratio=dedup_compression_ratio,
        split_counts=MappingProxyType(split_counts),
        human_gold_accepted=False,
        dataset_tier="SILVER_EXPLORATORY",
        panel_profile_id=cfg.panel_profile_id,
        rule_evaluation_count=rule_eval_total,
        rule_conflict_count=rule_conflict_count,
        rule_indeterminate_count=rule_indeterminate_count,
        mediapipe_status_counts=MappingProxyType(dict(sorted(mp_counts.items()))),
    )


def _json_ready(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(k): _json_ready(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(v) for v in value]
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _json_ready(getattr(value, f.name)) for f in fields(value)}
    return value


def stats_to_dict(stats: WorkbenchStats) -> dict[str, Any]:
    """Serialize WorkbenchStats into a JSON-safe dictionary."""
    payload = _json_ready(stats)
    assert isinstance(payload, dict)
    return payload


__all__ = [
    "WorkbenchStats",
    "compute_workbench_stats",
    "stats_to_dict",
]
