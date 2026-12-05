"""EG2-compatible DatasetBundle exporter, 6 typed silver sidecars & manifest (FT1-SILVER firewall)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from types import MappingProxyType
from typing import Any, Literal, Mapping

from eg2_research.contracts import (
    SPLIT_NAMES,
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
    validate_dataset_bundle,
)
from gate0.identity import opaque_id
from gate1.canonical_json import sha256_digest

from dataset_workbench.consensus import (
    ConsensusConfig,
    ConsensusReport,
    compute_panel_consensus,
    report_to_dict,
)
from dataset_workbench.curation import CuratedTripletPlan, generate_mnrl_candidates
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.splitting import SplitAssignment, compute_source_aware_split
from dataset_workbench.stats import compute_workbench_stats, stats_to_dict

_SAFE_BUNDLE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$", re.ASCII)

_RELEVANCE_TO_GRADE: dict[str, int | None] = {
    "STRICT": 3,
    "BROAD_ONLY": 1,
    "IRRELEVANT": 0,
    "UNKNOWN": None,
    "UNJUDGED": None,
}

SILVER_SIDECAR_NAMES: tuple[str, ...] = (
    "silver_rights_ledger.json",
    "silver_dedup_clusters.json",
    "silver_contact_sheets.json",
    "silver_ai_sessions.jsonl",
    "silver_consensus_and_metrics.json",
    "silver_mediapipe_advisories.jsonl",
)


@dataclass(frozen=True)
class ExportPreview:
    """Validation receipt, digests, and sidecar paths for an exported FT1-SILVER DatasetBundle."""

    bundle_id: str
    bundle_path: str
    validation_valid: bool
    human_gold_accepted: bool
    dataset_digest: str
    split_digest: str
    split_counts: Mapping[str, int]
    errors: tuple[str, ...]
    bundle_dir: str = ""
    manifest_path: str = ""
    sidecars: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    triplet_count: int = 0
    mnrl_batch_sizes: tuple[int, ...] = ()
    recalibration_halted: bool = False
    halted_concepts: tuple[str, ...] = ()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_safe(value: Any) -> Any:
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, tuple):
        return [_json_safe(item) for item in value]
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, Mapping):
        return {str(k): _json_safe(v) for k, v in sorted(value.items())}
    if hasattr(value, "__dataclass_fields__"):
        return _json_safe(asdict(value))
    return value


def _atomic_write_text(dest: Path, text: str) -> tuple[str, int]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = text.encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".wb_exp_", dir=str(dest.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        tmp_path.write_bytes(raw)
        os.replace(tmp_path, dest)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    return hashlib.sha256(raw).hexdigest(), len(raw)


def serialize_domain_profile(profile: DomainProfile) -> str:
    """Serialize a DomainProfile to canonical JSON suitable for domain_profiles persistence."""
    payload = {
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "concepts": [
            {
                "concept_id": c.concept_id,
                "canonical_fr": c.canonical_fr,
                "family": c.family,
                "en_description": c.en_description,
                "tr_aliases": list(c.tr_aliases),
                "required_visible_evidence": c.required_visible_evidence,
                "hard_negatives": list(c.hard_negatives),
                "experiment_scope": profile.concept_scopes.get(c.concept_id, "FT1_STATIC_IMAGE"),
                "still_frame_sufficient": bool(
                    profile.still_frame_sufficient_by_concept.get(c.concept_id, False)
                ),
            }
            for c in profile.concepts
        ],
        "anatomical_cue_schema": {
            str(k): list(v) if isinstance(v, (list, tuple)) else v
            for k, v in profile.anatomical_cue_schema.items()
        },
        "rule_definitions": [dict(r) for r in profile.rule_definitions],
    }
    return json.dumps(payload, sort_keys=True, ensure_ascii=False)


def load_workspace_profile(db: sqlite3.Connection) -> DomainProfile:
    """Load the initialized DomainProfile from workspace SQLite custody DB."""
    row = db.execute(
        """
        SELECT profile_id, profile_version, profile_sha256, profile_json
        FROM domain_profiles
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """
    ).fetchone()
    if row is None:
        raise ValueError("WORKSPACE_PROFILE_NOT_INITIALIZED: run 'init' first")

    profile_id, profile_version, profile_sha256, profile_json = row
    if str(profile_id) == "ballet_v2":
        profile = load_domain_profile("ballet_v2")
        if profile.profile_sha256 == str(profile_sha256):
            return profile

    data = json.loads(str(profile_json))
    concepts: list[ConceptSpec] = []
    scopes: dict[str, str] = {}
    still_flags: dict[str, bool] = {}
    for item in data["concepts"]:
        cid = str(item["concept_id"])
        concepts.append(
            ConceptSpec(
                concept_id=cid,
                canonical_fr=str(item["canonical_fr"]),
                family=item["family"],
                en_description=str(item["en_description"]),
                tr_aliases=tuple(str(x) for x in item.get("tr_aliases", ())),
                required_visible_evidence=str(item["required_visible_evidence"]),
                hard_negatives=tuple(str(x) for x in item.get("hard_negatives", ())),
            )
        )
        scopes[cid] = str(item.get("experiment_scope", "FT1_STATIC_IMAGE"))
        still_flags[cid] = bool(item.get("still_frame_sufficient", True))

    return DomainProfile(
        profile_id=str(profile_id),
        profile_version=str(profile_version),
        profile_sha256=str(profile_sha256),
        concepts=tuple(concepts),
        concept_scopes=MappingProxyType(scopes),
        anatomical_cue_schema=MappingProxyType(dict(data.get("anatomical_cue_schema", {}))),
        rule_definitions=tuple(MappingProxyType(dict(r)) for r in data.get("rule_definitions", ())),
        still_frame_sufficient_by_concept=MappingProxyType(still_flags),
    )


def _build_sidecars(
    db: sqlite3.Connection,
    profile: DomainProfile,
    *,
    bundle_id: str,
    exported_samples: list[SampleRecord],
    split_assignment: SplitAssignment,
    consensus_report: ConsensusReport,
    triplet_plan: CuratedTripletPlan,
    stats_dict: Mapping[str, Any],
    created_at: str,
) -> dict[str, str]:
    sample_id_set = {s.sample_id for s in exported_samples}
    split_by_sid = split_assignment.split_by_sample_id

    # 1. silver_rights_ledger.json
    rights_rows = db.execute(
        """
        SELECT a.asset_id, a.source_id, a.source_domain,
               r.catalogue_eligible, r.eval_eligible,
               r.third_party_ai_processing_eligible, r.training_eligible,
               r.minors_excluded, r.pii_redacted, r.derived_artifact_cleared,
               r.license_or_grant_ref, r.retention_deletion_ref, r.updated_at
        FROM assets a
        JOIN asset_rights r ON a.asset_id = r.asset_id
        ORDER BY a.asset_id ASC
        """
    ).fetchall()
    rights_records = []
    for row in rights_rows:
        aid = str(row[0])
        if aid not in sample_id_set:
            continue
        rights_records.append(
            {
                "asset_id": aid,
                "source_id": str(row[1]),
                "source_domain": str(row[2]),
                "split": split_by_sid.get(aid),
                "catalogue_eligible": bool(row[3]),
                "eval_eligible": bool(row[4]),
                "third_party_ai_processing_eligible": bool(row[5]),
                "training_eligible": bool(row[6]),
                "minors_excluded": bool(row[7]),
                "pii_redacted": bool(row[8]),
                "derived_artifact_cleared": bool(row[9]),
                "license_or_grant_ref": str(row[10]),
                "retention_deletion_ref": str(row[11]) if row[11] else None,
                "updated_at": str(row[12]),
            }
        )
    rights_ledger_doc = {
        "schema_version": "silver_rights_ledger.v1",
        "bundle_id": bundle_id,
        "dataset_tier": "SILVER_EXPLORATORY",
        "human_gold_accepted": False,
        "generated_at": created_at,
        "record_count": len(rights_records),
        "records": rights_records,
    }

    # 2. silver_dedup_clusters.json
    dedup_rows = db.execute(
        """
        SELECT asset_id, original_sha256, canonical_pixel_sha256,
               phash_hex, dhash_hex, ahash_hex,
               source_id, group_id, performer_group_id, session_id, dup_cluster_id
        FROM assets
        ORDER BY asset_id ASC
        """
    ).fetchall()
    clusters_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in dedup_rows:
        aid = str(row[0])
        if aid not in sample_id_set:
            continue
        cid = str(row[10]) if row[10] else f"unclustered_{aid}"
        clusters_map[cid].append(
            {
                "asset_id": aid,
                "original_sha256": str(row[1]),
                "canonical_pixel_sha256": str(row[2]) if row[2] else None,
                "phash_hex": str(row[3]) if row[3] else None,
                "dhash_hex": str(row[4]) if row[4] else None,
                "ahash_hex": str(row[5]) if row[5] else None,
                "source_id": str(row[6]),
                "group_id": str(row[7]),
                "performer_group_id": str(row[8]),
                "session_id": str(row[9]),
                "split": split_by_sid.get(aid),
            }
        )
    cluster_entries = [
        {
            "dup_cluster_id": cid,
            "member_count": len(members),
            "is_duplicate_cluster": len(members) > 1,
            "asset_ids": [m["asset_id"] for m in members],
            "members": members,
        }
        for cid, members in sorted(clusters_map.items())
    ]
    dedup_doc = {
        "schema_version": "silver_dedup_clusters.v1",
        "bundle_id": bundle_id,
        "generated_at": created_at,
        "total_assets": len(sample_id_set),
        "unique_clusters": len(cluster_entries),
        "duplicate_clusters": sum(1 for c in cluster_entries if c["is_duplicate_cluster"]),
        "redundant_assets": sum(c["member_count"] - 1 for c in cluster_entries if c["is_duplicate_cluster"]),
        "clusters": cluster_entries,
    }

    # 3. silver_contact_sheets.json
    sheet_rows = db.execute(
        """
        SELECT sheet_id, profile_id, profile_sha256, grid_size,
               presentation_seed, session_variant_id, sheet_sha256, prompt_sha256, created_at
        FROM contact_sheets
        ORDER BY created_at ASC, sheet_id ASC
        """
    ).fetchall()
    sheets_entries: list[dict[str, Any]] = []
    for srow in sheet_rows:
        sid = str(srow[0])
        tiles = db.execute(
            """
            SELECT slot_id, tile_index, asset_id, low_source_resolution
            FROM contact_sheet_tiles
            WHERE sheet_id = ?
            ORDER BY tile_index ASC
            """,
            (sid,),
        ).fetchall()
        exported_tiles = [
            {
                "slot_id": str(t[0]),
                "tile_index": int(t[1]),
                "asset_id": str(t[2]),
                "low_source_resolution": bool(t[3]),
            }
            for t in tiles
            if str(t[2]) in sample_id_set
        ]
        if exported_tiles:
            sheets_entries.append(
                {
                    "sheet_id": sid,
                    "profile_id": str(srow[1]),
                    "profile_sha256": str(srow[2]),
                    "grid_size": int(srow[3]),
                    "presentation_seed": srow[4],
                    "session_variant_id": srow[5],
                    "sheet_sha256": str(srow[6]),
                    "prompt_sha256": srow[7],
                    "created_at": str(srow[8]),
                    "tiles": exported_tiles,
                }
            )
    sheets_doc = {
        "schema_version": "silver_contact_sheets.v1",
        "bundle_id": bundle_id,
        "generated_at": created_at,
        "sheet_count": len(sheets_entries),
        "sheets": sheets_entries,
    }

    # 4. silver_ai_sessions.jsonl
    sess_cols = {
        str(r[1])
        for r in db.execute("PRAGMA table_info(ai_review_sessions)").fetchall()
    }
    has_followup_col = "followup_id" in sess_cols
    if has_followup_col:
        sess_rows = db.execute(
            """
            SELECT session_id, sheet_id, provider_family, observed_model_id,
                   profile_sha256, prompt_sha256, sheet_sha256,
                   raw_response_sha256, execution_mode, import_status, is_ai_silver, created_at,
                   followup_id
            FROM ai_review_sessions
            ORDER BY created_at ASC, session_id ASC
            """
        ).fetchall()
    else:
        sess_rows = db.execute(
            """
            SELECT session_id, sheet_id, provider_family, observed_model_id,
                   profile_sha256, prompt_sha256, sheet_sha256,
                   raw_response_sha256, execution_mode, import_status, is_ai_silver, created_at
            FROM ai_review_sessions
            ORDER BY created_at ASC, session_id ASC
            """
        ).fetchall()
    ai_session_lines: list[str] = []
    for sr in sess_rows:
        sess_id = str(sr[0])
        tile_obs_rows = db.execute(
            """
            SELECT observation_id, slot_id, asset_id, image_observed, camera_angle,
                   visibility_flags_json, anatomical_observations_json, concepts_json,
                   abstention_reason, brief_visual_evidence, status, created_at
            FROM ai_tile_observations
            WHERE session_id = ?
            ORDER BY slot_id ASC
            """,
            (sess_id,),
        ).fetchall()
        obs_list = [
            {
                "observation_id": str(tr[0]),
                "slot_id": str(tr[1]),
                "asset_id": str(tr[2]),
                "image_observed": bool(tr[3]),
                "camera_angle": tr[4],
                "visibility_flags": json.loads(str(tr[5] or "[]")),
                "anatomical_observations": json.loads(str(tr[6] or "{}")),
                "concepts": json.loads(str(tr[7] or "{}")),
                "abstention_reason": str(tr[8]),
                "brief_visual_evidence": str(tr[9] or ""),
                "status": str(tr[10]),
                "created_at": str(tr[11]),
            }
            for tr in tile_obs_rows
            if str(tr[2]) in sample_id_set
        ]
        if not obs_list:
            continue
        rec = {
            "schema_version": "silver_ai_session.v1",
            "bundle_id": bundle_id,
            "session_id": sess_id,
            "sheet_id": str(sr[1]) if sr[1] is not None else None,
            "followup_id": (str(sr[12]) if has_followup_col and sr[12] is not None else None),
            "provider_family": str(sr[2]),
            "observed_model_id": str(sr[3]),
            "profile_sha256": str(sr[4]),
            "prompt_sha256": str(sr[5]),
            "sheet_sha256": str(sr[6]),
            "raw_response_sha256": str(sr[7]),
            "execution_mode": str(sr[8]),
            "import_status": str(sr[9]),
            "is_ai_silver": bool(sr[10]),
            "human_gold_accepted": False,
            "created_at": str(sr[11]),
            "tiles": obs_list,
        }
        ai_session_lines.append(json.dumps(rec, sort_keys=True, ensure_ascii=False))
    ai_sessions_jsonl = ("\n".join(ai_session_lines) + "\n") if ai_session_lines else ""

    # 5. silver_consensus_and_metrics.json
    consensus_payload = report_to_dict(consensus_report)
    consensus_doc = {
        "schema_version": "silver_consensus_and_metrics.v1",
        "bundle_id": bundle_id,
        "dataset_tier": "SILVER_EXPLORATORY",
        "human_gold_accepted": False,
        "generated_at": created_at,
        "profile_id": profile.profile_id,
        "profile_sha256": profile.profile_sha256,
        "consensus_report": consensus_payload,
        "workbench_stats": stats_dict,
        "mnrl_summary": {
            "triplet_count": len(triplet_plan.triplets),
            "positive_count": triplet_plan.positive_count,
            "easy_negative_count": triplet_plan.easy_negative_count,
            "hard_negative_count": triplet_plan.hard_negative_count,
            "packed_batch_counts": {
                str(bs): len(batches)
                for bs, batches in sorted(triplet_plan.packed_batches.items())
            },
        },
    }

    # 6. silver_mediapipe_advisories.jsonl
    mp_by_asset: dict[str, dict[str, Any]] = {}
    for row in db.execute(
        """
        SELECT advisory_id, asset_id, detection_status, advisory_flags_json,
               lower_body_visibility, knee_angles_json, pose_observation_json, created_at
        FROM mediapipe_advisory
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall():
        aid = str(row[1])
        if aid not in sample_id_set:
            continue
        mp_by_asset[aid] = {
            "schema_version": "silver_mediapipe_advisory.v1",
            "bundle_id": bundle_id,
            "advisory_id": str(row[0]),
            "asset_id": aid,
            "detection_status": str(row[2]),
            "advisory_flags": json.loads(str(row[3] or "[]")),
            "lower_body_visibility": row[4],
            "knee_angles_deg": json.loads(str(row[5] or "{}")),
            "pose_observation": json.loads(str(row[6] or "{}")),
            "performer_identity_established": False,
            "absence_claim_permitted": False,
            "created_at": str(row[7]),
        }

    mp_lines: list[str] = []
    for sample in exported_samples:
        aid = sample.sample_id
        rec = mp_by_asset.get(aid)
        if rec is None:
            rec = {
                "schema_version": "silver_mediapipe_advisory.v1",
                "bundle_id": bundle_id,
                "advisory_id": None,
                "asset_id": aid,
                "detection_status": "NOT_OBSERVED",
                "advisory_flags": [],
                "lower_body_visibility": None,
                "knee_angles_deg": {},
                "pose_observation": {
                    "full_frame_sample_id": aid,
                    "frame_pts": 0,
                    "timebase_num": 1,
                    "timebase_den": 1,
                    "pose_count": 0,
                    "detection_status": "NOT_OBSERVED",
                    "visibility_score": None,
                    "performer_identity_established": False,
                    "absence_claim_permitted": False,
                    "roi_boxes": [],
                },
                "performer_identity_established": False,
                "absence_claim_permitted": False,
                "created_at": created_at,
            }
        mp_lines.append(json.dumps(rec, sort_keys=True, ensure_ascii=False))
    mediapipe_jsonl = "\n".join(mp_lines) + "\n"

    return {
        "silver_rights_ledger.json": json.dumps(rights_ledger_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        "silver_dedup_clusters.json": json.dumps(dedup_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        "silver_contact_sheets.json": json.dumps(sheets_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        "silver_ai_sessions.jsonl": ai_sessions_jsonl,
        "silver_consensus_and_metrics.json": json.dumps(consensus_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        "silver_mediapipe_advisories.jsonl": mediapipe_jsonl,
    }


def export_silver_bundle(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    bundle_id: str,
    split_mode: Literal["eval_only", "three_split"] = "eval_only",
    synthetic_only: bool = False,
    split_seed: str = "split_v1",
    mnrl_batch_size: int = 4,
    consensus_config: ConsensusConfig | None = None,
    audit_seed: str | int = "audit_v1",
    gold_exclusion_bundle: DatasetBundle | None = None,
    require_training_rights: bool = False,
) -> ExportPreview:
    """Export an FT1-SILVER DatasetBundle, 6 typed silver sidecars, and versioned manifest."""
    if not isinstance(bundle_id, str) or not _SAFE_BUNDLE_ID_RE.fullmatch(bundle_id):
        raise ValueError(f"INVALID_BUNDLE_ID:{bundle_id!r}")
    if split_mode not in ("eval_only", "three_split"):
        raise ValueError(f"INVALID_SPLIT_MODE:{split_mode!r}")
    if not isinstance(synthetic_only, bool):
        raise ValueError("synthetic_only must be a bool")

    rows = db.execute(
        """
        SELECT a.asset_id, a.source_id, a.source_revision_sha256,
               a.group_id, a.performer_group_id, a.session_id,
               a.derived_from_asset_id, a.dup_cluster_id,
               r.eval_eligible, r.training_eligible,
               r.third_party_ai_processing_eligible, r.minors_excluded,
               r.pii_redacted, r.derived_artifact_cleared,
               r.license_or_grant_ref, r.retention_deletion_ref
        FROM assets a
        JOIN asset_rights r ON a.asset_id = r.asset_id
        WHERE r.eval_eligible = 1 OR r.training_eligible = 1
        ORDER BY a.asset_id ASC
        """
    ).fetchall()
    if not rows:
        raise ValueError("NO_ELIGIBLE_ASSETS_FOR_EXPORT")

    samples: list[SampleRecord] = []
    dup_clusters: dict[str, str] = {}
    for row in rows:
        (
            asset_id,
            source_id,
            rev_sha,
            group_id,
            perf_group_id,
            sess_id,
            derived_from,
            dup_cluster_id,
            eval_ok,
            train_ok,
            ai_ok,
            minors_ok,
            pii_ok,
            derived_ok,
            license_ref,
            retention_ref,
        ) = row
        aid = str(asset_id)
        rights = RightsRecord(
            rights_cleared=bool(eval_ok or train_ok),
            training_cleared=bool(train_ok),
            cloud_transfer_cleared=bool(ai_ok),
            minors_excluded=bool(minors_ok),
            license_or_grant_ref=str(license_ref),
            pii_redacted=bool(pii_ok),
            derived_artifact_cleared=bool(derived_ok),
            retention_deletion_ref=str(retention_ref) if retention_ref else None,
        )
        samples.append(
            SampleRecord(
                sample_id=aid,
                source_id=str(source_id),
                source_revision_sha256=str(rev_sha),
                group_id=str(group_id),
                performer_group_id=str(perf_group_id),
                session_id=str(sess_id),
                derived_from_asset_id=str(derived_from) if derived_from else None,
                modality="image",
                temporal=None,
                rights=rights,
                synthetic_only=synthetic_only,
            )
        )
        if dup_cluster_id:
            dup_clusters[aid] = str(dup_cluster_id)

    cfg = consensus_config if consensus_config is not None else ConsensusConfig()
    split_assignment = compute_source_aware_split(
        db,
        split_mode=split_mode,
        seed=split_seed,
        gold_exclusion_bundle=gold_exclusion_bundle,
        eligible_only=True,
    )
    split_by_sample_id = dict(split_assignment.split_by_sample_id)
    required_splits = frozenset({"test"}) if split_mode == "eval_only" else SPLIT_NAMES

    consensus_report = compute_panel_consensus(
        db,
        profile,
        config=cfg,
        asset_ids=[s.sample_id for s in samples],
    )
    cell_by_pair = {(c.asset_id, c.concept_id): c for c in consensus_report.cells}

    # Collect human adjudications (latest per asset_id, concept_id)
    human_adj_by_pair: dict[tuple[str, str], dict[str, str]] = {}
    adj_rows = db.execute(
        """
        SELECT adjudication_id, asset_id, concept_id, relevance_state, reviewer_id
        FROM human_adjudications
        ORDER BY created_at ASC, rowid ASC
        """
    ).fetchall()
    observed_concepts: set[str] = {c.concept_id for c in consensus_report.cells}
    for adj_id, asset_id, concept_id, rel_state, reviewer_id in adj_rows:
        human_adj_by_pair[(str(asset_id), str(concept_id))] = {
            "adjudication_id": str(adj_id),
            "relevance_state": str(rel_state),
            "reviewer_id": str(reviewer_id),
        }
        observed_concepts.add(str(concept_id))

    still_concepts = profile.still_frame_concepts()
    active_concept_ids = [cid for cid in still_concepts if cid in observed_concepts]
    if not active_concept_ids:
        static_only = profile.still_frame_concepts("FT1_STATIC_IMAGE")
        active_concept_ids = list(static_only[:1] if static_only else still_concepts[:1])

    queries: list[QuerySpec] = []
    judgments: list[JudgmentRecord] = []
    for cid in active_concept_ids:
        concept = profile.concept_by_id(cid)
        query_id = opaque_id(
            "qry",
            {"profile_id": profile.profile_id, "concept_id": cid},
        )
        q_judgments: list[JudgmentRecord] = []
        for sample in samples:
            pair_key = (sample.sample_id, cid)
            adj = human_adj_by_pair.get(pair_key)
            if adj is not None:
                rel_state = adj["relevance_state"]
                grade = _RELEVANCE_TO_GRADE[rel_state]
                reviewer_id = adj["reviewer_id"]
                adjudication_ref: str | None = adj["adjudication_id"]
                uncertainty: str | None = (
                    None if rel_state not in ("UNKNOWN", "UNJUDGED") else "HUMAN_ABSTAINED"
                )
                is_human = True
            else:
                cell = cell_by_pair.get(pair_key)
                reviewer_id = "ai_silver_consensus"
                adjudication_ref = None
                is_human = False
                if cell is None:
                    rel_state = "UNJUDGED"
                    grade = None
                    uncertainty = "NOT_OBSERVED"
                elif cell.consensus_status == "AI_CONSENSUS_PROVISIONAL":
                    rel_state = cell.consensus_relevance
                    grade = _RELEVANCE_TO_GRADE[rel_state]
                    uncertainty = None
                elif cell.consensus_status == "ESCALATED_PENDING_REVIEW":
                    rel_state = "UNKNOWN"
                    grade = None
                    uncertainty = (
                        "|".join(cell.conflict_flags)
                        if cell.conflict_flags
                        else "ESCALATED_PENDING_REVIEW"
                    )
                else:
                    rel_state = cell.consensus_relevance
                    grade = _RELEVANCE_TO_GRADE[rel_state]
                    uncertainty = (
                        cell.consensus_vote
                        if rel_state == "UNKNOWN"
                        else "NOT_OBSERVED"
                    )

            if synthetic_only:
                evidence_class = "EDITORIAL_INFERENCE"
                evidence_status = "SYNTHETIC_FIXTURE"
            else:
                evidence_class = "VISUALLY_OBSERVED" if is_human else "EDITORIAL_INFERENCE"
                evidence_status = (
                    "NOT_OBSERVED" if rel_state in ("UNKNOWN", "UNJUDGED") else "OBSERVED"
                )

            jrec = JudgmentRecord(
                query_id=query_id,
                sample_id=sample.sample_id,
                reviewer_id=reviewer_id,
                relevance_state=rel_state,
                grade=grade,
                evidence_class=evidence_class,
                evidence_status=evidence_status,
                rubric_version="v1",
                synthetic_only=synthetic_only,
                uncertainty=uncertainty,
                adjudication_ref=adjudication_ref,
            )
            q_judgments.append(jrec)
            judgments.append(jrec)

        judged_complete = all(
            j.relevance_state in ("STRICT", "BROAD_ONLY", "IRRELEVANT") for j in q_judgments
        )
        has_positive = any(
            j.relevance_state in ("STRICT", "BROAD_ONLY") for j in q_judgments
        )
        queries.append(
            QuerySpec(
                query_id=query_id,
                text=concept.canonical_fr,
                language="FR",
                concept_id=cid,
                modality="image",
                judged_pool_complete=judged_complete,
                has_positive=has_positive,
            )
        )

    export_concepts = tuple(profile.concept_by_id(cid) for cid in still_concepts)

    if split_mode == "three_split":
        triplet_plan = generate_mnrl_candidates(
            db,
            profile,
            split_assignment,
            mnrl_batch_size=mnrl_batch_size,
            consensus_config=cfg,
            require_training_rights=require_training_rights,
            audit_seed=audit_seed,
        )
    else:
        triplet_plan = CuratedTripletPlan(
            triplets=(),
            packed_batches=MappingProxyType({1: []}),
            positive_count=0,
            easy_negative_count=0,
            hard_negative_count=0,
        )

    # Epistemic firewall: ALWAYS False for FT1-SILVER exports.
    human_gold_accepted = False
    bundle = DatasetBundle(
        bundle_id=bundle_id,
        samples=tuple(samples),
        concepts=export_concepts,
        queries=tuple(queries),
        judgments=tuple(judgments),
        triplets=triplet_plan.triplets,
        split_by_sample_id=split_by_sample_id,
        synthetic_only=synthetic_only,
        human_gold_accepted=human_gold_accepted,
    )

    extra_axes = {"dup_cluster_id": dup_clusters} if dup_clusters else None
    report = validate_dataset_bundle(
        bundle,
        require_training_rights=require_training_rights,
        required_splits=required_splits,
        extra_group_axes=extra_axes,
    )
    valid = report.valid
    dataset_digest = report.dataset_digest
    split_digest = report.split_digest
    split_counts = dict(report.split_counts)
    errors = report.errors

    wb_stats = compute_workbench_stats(
        db,
        profile,
        split_assignment=split_assignment,
        consensus_config=cfg,
        audit_seed=audit_seed,
    )
    stats_dict = stats_to_dict(wb_stats)

    created_at = _utc_now_iso()
    ws = Path(workspace_dir)
    bundle_dir_rel = Path("exports/eg2_bundles") / bundle_id
    bundle_dir_abs = ws / bundle_dir_rel
    bundle_dir_abs.mkdir(parents=True, exist_ok=True)

    bundle_relpath = bundle_dir_rel / "dataset_bundle.json"
    manifest_relpath = bundle_dir_rel / "manifest.json"

    mnrl_packed_triplet_counts = {
        str(bs): sum(len(batch) for batch in batches)
        for bs, batches in sorted(triplet_plan.packed_batches.items())
    }
    if mnrl_batch_size > 1:
        packed_prefix_count = sum(
            len(batch) for batch in triplet_plan.packed_batches.get(mnrl_batch_size, ())
        )
        mnrl_leftover_triplet_count = max(0, len(triplet_plan.triplets) - packed_prefix_count)
    else:
        mnrl_leftover_triplet_count = 0

    bundle_doc = {
        "bundle_id": bundle.bundle_id,
        "dataset_tier": "SILVER_EXPLORATORY",
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "split_mode": split_mode,
        "split_version": split_assignment.split_version,
        "synthetic_only": bundle.synthetic_only,
        "human_gold_accepted": False,
        "validation_valid": valid,
        "dataset_digest": dataset_digest,
        "split_digest": split_digest,
        "split_counts": split_counts,
        "errors": list(errors),
        "samples": _json_safe(bundle.samples),
        "concepts": _json_safe(bundle.concepts),
        "queries": _json_safe(bundle.queries),
        "judgments": _json_safe(bundle.judgments),
        "triplets": _json_safe(bundle.triplets),
        "split_by_sample_id": {
            str(k): str(v) for k, v in sorted(bundle.split_by_sample_id.items())
        },
        "recalibration_halted": triplet_plan.recalibration_halted,
        "halted_concepts": list(triplet_plan.halted_concepts),
        "mnrl_packed_batch_counts": {
            str(bs): len(batches)
            for bs, batches in sorted(triplet_plan.packed_batches.items())
        },
        "mnrl_packed_triplet_counts": mnrl_packed_triplet_counts,
        "mnrl_leftover_triplet_count": mnrl_leftover_triplet_count,
    }

    bundle_sha256, bundle_bytes = _atomic_write_text(
        ws / bundle_relpath,
        json.dumps(bundle_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )

    sidecar_contents = _build_sidecars(
        db,
        profile,
        bundle_id=bundle_id,
        exported_samples=samples,
        split_assignment=split_assignment,
        consensus_report=consensus_report,
        triplet_plan=triplet_plan,
        stats_dict=stats_dict,
        created_at=created_at,
    )
    sidecar_relpaths: dict[str, str] = {}
    sidecar_manifest_entries: dict[str, dict[str, Any]] = {}
    for sc_name in SILVER_SIDECAR_NAMES:
        sc_rel = bundle_dir_rel / sc_name
        sc_sha, sc_size = _atomic_write_text(ws / sc_rel, sidecar_contents[sc_name])
        sidecar_relpaths[sc_name] = sc_rel.as_posix()
        sidecar_manifest_entries[sc_name] = {
            "relpath": sc_rel.as_posix(),
            "sha256": sc_sha,
            "bytes": sc_size,
        }

    manifest_doc = {
        "schema_version": "silver_dataset_manifest.v1",
        "bundle_id": bundle_id,
        "dataset_tier": "SILVER_EXPLORATORY",
        "human_gold_accepted": False,
        "synthetic_only": synthetic_only,
        "split_mode": split_mode,
        "split_version": split_assignment.split_version,
        "profile_id": profile.profile_id,
        "profile_version": profile.profile_version,
        "profile_sha256": profile.profile_sha256,
        "validation_valid": valid,
        "dataset_digest": dataset_digest,
        "split_digest": split_digest,
        "split_counts": split_counts,
        "triplet_count": len(bundle.triplets),
        "mnrl_batch_sizes": sorted(triplet_plan.packed_batches.keys()),
        "errors": list(errors),
        "bundle_relpath": bundle_relpath.as_posix(),
        "bundle_sha256": bundle_sha256,
        "bundle_bytes": bundle_bytes,
        "sidecars": sidecar_manifest_entries,
        "stats_summary": {
            "total_assets": wb_stats.total_assets,
            "unique_dup_clusters": wb_stats.unique_dup_clusters,
            "valid_coverage_rate": wb_stats.valid_coverage_rate,
            "epistemic_abstention_rate": wb_stats.epistemic_abstention_rate,
            "rule_conflict_rate": wb_stats.rule_conflict_rate,
            "pabak": wb_stats.cross_family_metrics.get("pabak"),
            "krippendorff_alpha_nominal": wb_stats.cross_family_metrics.get("krippendorff_alpha_nominal"),
            "power_assessment": dict(wb_stats.power_assessment),
            "recalibration_halted": triplet_plan.recalibration_halted,
            "halted_concepts": list(triplet_plan.halted_concepts),
            "unanimous_audit_error_rate": triplet_plan.unanimous_audit_error_rate,
        },
        "created_at": created_at,
    }
    _atomic_write_text(
        ws / manifest_relpath,
        json.dumps(manifest_doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
    )

    with db:
        db.execute(
            """
            INSERT INTO dataset_manifests (
                bundle_id, bundle_relpath, dataset_digest, split_digest,
                human_gold_accepted, synthetic_only, validation_valid, created_at
            ) VALUES (?, ?, ?, ?, 0, ?, ?, ?)
            ON CONFLICT(bundle_id) DO UPDATE SET
                bundle_relpath = excluded.bundle_relpath,
                dataset_digest = excluded.dataset_digest,
                split_digest = excluded.split_digest,
                human_gold_accepted = 0,
                synthetic_only = excluded.synthetic_only,
                validation_valid = excluded.validation_valid,
                created_at = excluded.created_at
            """,
            (
                bundle_id,
                bundle_relpath.as_posix(),
                dataset_digest,
                split_digest,
                int(synthetic_only),
                int(valid),
                created_at,
            ),
        )

    return ExportPreview(
        bundle_id=bundle_id,
        bundle_path=bundle_relpath.as_posix(),
        validation_valid=valid,
        human_gold_accepted=False,
        dataset_digest=dataset_digest,
        split_digest=split_digest,
        split_counts=split_counts,
        errors=errors,
        bundle_dir=bundle_dir_rel.as_posix(),
        manifest_path=manifest_relpath.as_posix(),
        sidecars=MappingProxyType(sidecar_relpaths),
        triplet_count=len(bundle.triplets),
        mnrl_batch_sizes=tuple(sorted(triplet_plan.packed_batches.keys())),
        recalibration_halted=triplet_plan.recalibration_halted,
        halted_concepts=triplet_plan.halted_concepts,
    )


__all__ = [
    "ExportPreview",
    "SILVER_SIDECAR_NAMES",
    "export_silver_bundle",
    "load_workspace_profile",
    "serialize_domain_profile",
]
