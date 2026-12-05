"""Configurable domain anatomical rules engine (advisory only; never flips labels silently)."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any

from gate0.identity import opaque_id

from dataset_workbench.mediapipe_adapter import GeometryAdvisoryResult
from dataset_workbench.profiles import DomainProfile

VALID_RULE_OUTCOMES: frozenset[str] = frozenset(
    {"RULE_CONFLICT", "INDETERMINATE", "PASS", "FAIL"}
)
_OUTCOME_PRIORITY: dict[str, int] = {
    "FAIL": 4,
    "RULE_CONFLICT": 3,
    "INDETERMINATE": 2,
    "PASS": 1,
}
_POSITIVE_VOTES: frozenset[str] = frozenset({"present_strict", "present_broad_only"})
_UNCERTAIN_VOTES: frozenset[str] = frozenset({"uncertain", "not_visible_occluded"})


@dataclass(frozen=True)
class RuleEvaluation:
    """Advisory anatomical rule evaluation for one (asset_id, concept_id) pair."""

    asset_id: str
    concept_id: str
    rule_outcome: str
    triggered_checks: tuple[str, ...]
    advisory_flags: tuple[str, ...]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _eval_condition(cond: Mapping[str, Any], cues: Mapping[str, Any]) -> bool:
    field_name = str(cond["field"])
    if field_name not in cues:
        return False
    val = cues[field_name]

    if "equals" in cond:
        if val != cond["equals"]:
            return False
    if "not_equals" in cond:
        if val is None or val == cond["not_equals"]:
            return False
    if "in" in cond:
        allowed = cond["in"]
        if val not in allowed:
            return False
    if "contains" in cond:
        needle = cond["contains"]
        if isinstance(val, str):
            if str(needle) not in val:
                return False
        elif isinstance(val, (Sequence, set, frozenset)):
            if needle not in val:
                return False
        else:
            return False
    return True


def _eval_rule_predicate(rule: Mapping[str, Any], cues: Mapping[str, Any]) -> bool:
    matched = True
    has_clause = False
    if "when" in rule:
        has_clause = True
        matched = matched and _eval_condition(rule["when"], cues)
    if "when_all" in rule:
        has_clause = True
        matched = matched and all(_eval_condition(c, cues) for c in rule["when_all"])
    if "when_any" in rule:
        has_clause = True
        matched = matched and any(_eval_condition(c, cues) for c in rule["when_any"])
    return has_clause and matched


def _load_latest_mediapipe_row(
    db: sqlite3.Connection, asset_id: str
) -> tuple[str, tuple[str, ...], float | None, dict[str, float]] | None:
    row = db.execute(
        """
        SELECT detection_status, advisory_flags_json, lower_body_visibility, knee_angles_json
        FROM mediapipe_advisory
        WHERE asset_id = ?
        ORDER BY created_at DESC, rowid DESC
        LIMIT 1
        """,
        (asset_id,),
    ).fetchone()
    if row is None:
        return None
    status, flags_json, lower_vis, knees_json = row
    try:
        flags = tuple(str(x) for x in json.loads(str(flags_json or "[]")))
    except Exception:
        flags = ()
    try:
        knees_raw = json.loads(str(knees_json or "{}"))
        knees = {
            str(k): float(v)
            for k, v in knees_raw.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        }
    except Exception:
        knees = {}
    return (
        str(status),
        flags,
        float(lower_vis) if lower_vis is not None else None,
        knees,
    )


def _concept_needs_lower_body_visibility(
    profile: DomainProfile, concept_id: str
) -> bool:
    if concept_id in {
        "arabesque",
        "attitude_derriere",
        "retire",
        "plie",
        "tendu",
        "pointe_demi_pointe",
    }:
        return True
    for rule in profile.rule_definitions:
        if rule.get("concept_id") != concept_id:
            continue
        raw = json.dumps(dict(rule))
        for tok in (
            "feet_occluded",
            "lower_legs_cropped",
            "rear_knee_occluded",
            "floor_contact_state",
            "heel_elevation_state",
            "working_leg_knee_state",
        ):
            if tok in raw:
                return True
    return False


def evaluate_anatomical_rules(
    db: sqlite3.Connection,
    profile: DomainProfile,
    asset_id: str,
    *,
    mediapipe_advisory: GeometryAdvisoryResult | None = None,
) -> list[RuleEvaluation]:
    """Evaluate configurable domain JSON rules over AI cues + optional MediaPipe geometry.

    Advisory only: persists evaluations into `rule_evaluations` and never modifies
    `ai_tile_observations` or silently flips concept votes.
    """
    if not isinstance(asset_id, str) or not asset_id.strip():
        raise ValueError("asset_id must be a non-empty string")
    exists = db.execute(
        "SELECT 1 FROM assets WHERE asset_id = ?", (asset_id,)
    ).fetchone()
    if exists is None:
        raise ValueError(f"UNKNOWN_ASSET_ID:{asset_id}")

    obs_rows = db.execute(
        """
        SELECT o.image_observed, o.camera_angle, o.visibility_flags_json,
               o.anatomical_observations_json, o.concepts_json
        FROM ai_tile_observations o
        WHERE o.asset_id = ? AND o.status = 'COMMITTED'
        ORDER BY o.rowid ASC
        """,
        (asset_id,),
    ).fetchall()

    still_concepts = profile.still_frame_concepts()
    still_set = set(still_concepts)

    obs_cue_records: list[dict[str, Any]] = []
    votes_by_concept: dict[str, list[str]] = defaultdict(list)
    cue_values_seen: dict[str, set[str]] = defaultdict(set)

    for img_obs, cam_angle, vis_json, anat_json, concepts_json in obs_rows:
        try:
            vis_flags = [str(x) for x in json.loads(str(vis_json or "[]"))]
        except Exception:
            vis_flags = []
        try:
            anat_map = dict(json.loads(str(anat_json or "{}")))
        except Exception:
            anat_map = {}
        try:
            concepts_map = dict(json.loads(str(concepts_json or "{}")))
        except Exception:
            concepts_map = {}

        cues: dict[str, Any] = dict(anat_map)
        cues["visibility_flags"] = vis_flags
        if cam_angle is not None:
            cues["camera_angle"] = str(cam_angle)
        cues["image_observed"] = bool(img_obs)

        for k, v in anat_map.items():
            if isinstance(v, str) and v not in ("not_visible_occluded", "not_applicable", ""):
                cue_values_seen[str(k)].add(v)

        clean_votes: dict[str, str] = {}
        for cid, vote in concepts_map.items():
            cid_str = str(cid)
            if cid_str in still_set:
                v_str = str(vote)
                clean_votes[cid_str] = v_str
                votes_by_concept[cid_str].append(v_str)

        obs_cue_records.append({"cues": cues, "votes": clean_votes})

    # Resolve MediaPipe advisory (explicit argument takes precedence over stored DB row)
    if mediapipe_advisory is not None:
        mp_status = mediapipe_advisory.pose_observation.detection_status
        mp_flags = tuple(mediapipe_advisory.advisory_flags)
        mp_lower_vis = mediapipe_advisory.lower_body_visibility
        mp_knees = dict(mediapipe_advisory.knee_angles_deg)
    else:
        loaded_mp = _load_latest_mediapipe_row(db, asset_id)
        if loaded_mp is not None:
            mp_status, mp_flags, mp_lower_vis, mp_knees = loaded_mp
        else:
            mp_status, mp_flags, mp_lower_vis, mp_knees = "NOT_OBSERVED", (), None, {}

    # Aggregate modal/combined cues across observations as well
    combined_vis: set[str] = set()
    scalar_counts: dict[str, Counter[Any]] = defaultdict(Counter)
    for rec in obs_cue_records:
        cues = rec["cues"]
        combined_vis.update(str(x) for x in cues.get("visibility_flags", ()))
        for k, v in cues.items():
            if k == "visibility_flags":
                continue
            if isinstance(v, (str, bool, int, float)):
                scalar_counts[k][v] += 1
    aggregated_cues: dict[str, Any] = {"visibility_flags": sorted(combined_vis)}
    for k, cnt in scalar_counts.items():
        top = cnt.most_common()
        if len(top) == 1 or (len(top) > 1 and top[0][1] > top[1][1]):
            aggregated_cues[k] = top[0][0]

    rules_by_concept: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for rule in profile.rule_definitions:
        rules_by_concept[str(rule["concept_id"])].append(rule)

    target_concepts = [cid for cid in still_concepts if cid in votes_by_concept]
    evaluations: list[RuleEvaluation] = []

    for cid in target_concepts:
        votes = votes_by_concept[cid]
        has_positive = any(v in _POSITIVE_VOTES for v in votes)
        has_uncertain = any(v in _UNCERTAIN_VOTES for v in votes)
        all_absent = bool(votes) and all(v == "absent" for v in votes)

        best_outcome = "PASS"
        triggered_checks: list[str] = []
        advisory_flags: list[str] = []

        def _escalate(outcome: str, check_id: str, flag: str | None = None) -> None:
            nonlocal best_outcome
            norm = outcome if outcome in VALID_RULE_OUTCOMES else "RULE_CONFLICT"
            if _OUTCOME_PRIORITY[norm] > _OUTCOME_PRIORITY[best_outcome]:
                best_outcome = norm
            if check_id not in triggered_checks:
                triggered_checks.append(check_id)
            if flag and flag not in advisory_flags:
                advisory_flags.append(flag)

        for rule in rules_by_concept.get(cid, ()):
            rule_id = str(rule["rule_id"])
            rule_outcome = str(rule.get("outcome", "RULE_CONFLICT"))
            if rule_outcome in ("RULE_CONFLICT", "FAIL") and not has_positive:
                continue
            if rule_outcome == "INDETERMINATE" and all_absent:
                continue

            # Check each observation that supports evaluating this rule, plus aggregated cues
            candidate_cues: list[Mapping[str, Any]] = []
            for rec in obs_cue_records:
                v = rec["votes"].get(cid)
                if rule_outcome in ("RULE_CONFLICT", "FAIL"):
                    if v in _POSITIVE_VOTES or (has_positive and not v):
                        candidate_cues.append(rec["cues"])
                else:
                    if v != "absent":
                        candidate_cues.append(rec["cues"])
            if not candidate_cues and not all_absent:
                candidate_cues.append(aggregated_cues)
            elif candidate_cues:
                candidate_cues.append(aggregated_cues)

            if any(_eval_rule_predicate(rule, c) for c in candidate_cues):
                _escalate(
                    rule_outcome,
                    rule_id,
                    f"{rule_outcome}:{rule_id}",
                )

        # Surface cue disagreement between sessions when concept is positively claimed
        if has_positive:
            for cue_k, vals in sorted(cue_values_seen.items()):
                if len(vals) > 1:
                    flag = f"ANATOMICAL_CUE_DISAGREEMENT:{cue_k}"
                    if flag not in advisory_flags:
                        advisory_flags.append(flag)

        # Optional MediaPipe geometry advisory integration (advisory only)
        if mp_status != "NOT_OBSERVED" and not all_absent:
            for f in mp_flags:
                if f not in advisory_flags:
                    advisory_flags.append(f)
            needs_lower = _concept_needs_lower_body_visibility(profile, cid)
            if needs_lower and (
                mp_status == "OCCLUDED"
                or "ADVISORY_LOW_FOOT_VISIBILITY" in mp_flags
                or "ADVISORY_BORDER_CROP_RISK" in mp_flags
            ):
                _escalate("INDETERMINATE", "mediapipe_lower_body_visibility")

            if (
                has_positive
                and mp_status == "DETECTED"
                and (mp_lower_vis is None or mp_lower_vis >= 0.50)
                and "left_knee_deg" in mp_knees
                and "right_knee_deg" in mp_knees
            ):
                lk = mp_knees["left_knee_deg"]
                rk = mp_knees["right_knee_deg"]
                if cid in ("arabesque", "tendu") and lk < 140.0 and rk < 140.0:
                    _escalate(
                        "RULE_CONFLICT",
                        "mediapipe_knee_flexion_conflict",
                        "ADVISORY_GEOMETRY_CONFLICT:BOTH_KNEES_BENT",
                    )
                elif cid in ("plie", "attitude_derriere", "retire") and lk > 168.0 and rk > 168.0:
                    _escalate(
                        "RULE_CONFLICT",
                        "mediapipe_knee_extension_conflict",
                        "ADVISORY_GEOMETRY_CONFLICT:BOTH_KNEES_STRAIGHT",
                    )

        if has_uncertain and best_outcome == "PASS":
            if "UNCERTAIN_CONCEPT_VOTE" not in advisory_flags:
                advisory_flags.append("UNCERTAIN_CONCEPT_VOTE")

        evaluations.append(
            RuleEvaluation(
                asset_id=asset_id,
                concept_id=cid,
                rule_outcome=best_outcome,
                triggered_checks=tuple(triggered_checks),
                advisory_flags=tuple(advisory_flags),
            )
        )

    created_at = _utc_now_iso()
    savepoint = "wb_rule_eval"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint}")
    try:
        db.execute("DELETE FROM rule_evaluations WHERE asset_id = ?", (asset_id,))
        for ev in evaluations:
            eval_id = opaque_id(
                "rul",
                {"asset_id": ev.asset_id, "concept_id": ev.concept_id},
            )
            db.execute(
                """
                INSERT INTO rule_evaluations (
                    evaluation_id, asset_id, concept_id, rule_outcome,
                    triggered_checks_json, advisory_flags_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    eval_id,
                    ev.asset_id,
                    ev.concept_id,
                    ev.rule_outcome,
                    json.dumps(list(ev.triggered_checks), sort_keys=True),
                    json.dumps(list(ev.advisory_flags), sort_keys=True),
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

    return evaluations


__all__ = [
    "RuleEvaluation",
    "VALID_RULE_OUTCOMES",
    "evaluate_anatomical_rules",
]
