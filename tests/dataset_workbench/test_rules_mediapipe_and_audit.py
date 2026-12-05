from __future__ import annotations

from contextlib import closing
from fractions import Fraction
import json
import math
from pathlib import Path
import sqlite3
import sys
import types

import numpy as np
from PIL import Image
import pytest

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.consensus import ConsensusConfig, compute_panel_consensus
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.mediapipe_adapter import (
    GeometryAdvisoryResult,
    run_optional_geometry_advisory,
)
from dataset_workbench.profiles import DomainProfile, load_domain_profile, validate_profile_payload
from dataset_workbench.queue import (
    TIER_LABELS,
    FollowupQueueReport,
    HumanAdjudicationRecord,
    build_followup_and_audit_queue,
    record_human_adjudication,
)
from dataset_workbench.review_ingest import import_review_response
from dataset_workbench.rules_engine import RuleEvaluation, evaluate_anatomical_rules
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights
from eg2_research.mediapipe_boundary import CropTransform, PoseObservation


def _setup_workspace(
    tmp_path: Path, count: int
) -> tuple[Path, sqlite3.Connection, DomainProfile, list[str]]:
    src = tmp_path / "src"
    src.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        Image.new("RGB", (256, 256), ((i * 23) % 255, (i * 53) % 255, 130)).save(
            src / f"img_{i:03d}.png"
        )
    ws = tmp_path / "ws"
    db = open_workspace_db(ws)
    profile = load_domain_profile("ballet_v2")
    ingest_folder(db, ws, src)
    asset_ids = [
        str(r[0])
        for r in db.execute("SELECT asset_id FROM assets ORDER BY asset_id ASC").fetchall()
    ]
    for aid in asset_ids:
        update_asset_rights(
            db,
            aid,
            catalogue_eligible=True,
            eval_eligible=True,
            third_party_ai_processing_eligible=True,
            training_eligible=False,
            minors_excluded=True,
            license_or_grant_ref="owner_test_rules_queue",
        )
    return ws, db, profile, asset_ids


def _submit_sheet_votes(
    db: sqlite3.Connection,
    ws: Path,
    profile: DomainProfile,
    *,
    sheet_id: str,
    prompt_sha256: str,
    slot_ids: tuple[str, ...],
    provider_family: str,
    observed_model_id: str,
    concepts_by_slot: dict[str, dict[str, str]],
    anatomical_by_slot: dict[str, dict[str, str]] | None = None,
    visibility_by_slot: dict[str, list[str]] | None = None,
) -> None:
    tiles = []
    for slot_id in slot_ids:
        if slot_id not in concepts_by_slot:
            continue
        tiles.append(
            {
                "slot_id": slot_id,
                "image_observed": True,
                "camera_angle": "profile_90",
                "visibility_flags": (
                    visibility_by_slot[slot_id]
                    if visibility_by_slot and slot_id in visibility_by_slot
                    else ["clear_full_body"]
                ),
                "anatomical_observations": (
                    anatomical_by_slot[slot_id]
                    if anatomical_by_slot and slot_id in anatomical_by_slot
                    else {}
                ),
                "concepts": concepts_by_slot[slot_id],
                "abstention_reason": "NONE",
                "brief_visual_evidence": "synthetic fixture",
            }
        )
    payload = {
        "schema_version": "ft1_silver_panel_response.v1",
        "sheet_id": sheet_id,
        "profile_sha256": profile.profile_sha256,
        "prompt_sha256": prompt_sha256,
        "provider_family": provider_family,
        "observed_model_id": observed_model_id,
        "tiles": tiles,
    }
    import_review_response(
        db,
        ws,
        profile,
        sheet_id=sheet_id,
        provider_family=provider_family,
        raw_text=json.dumps(payload),
        observed_model_id=observed_model_id,
    )


def _make_fake_mediapipe_module(
    landmarks: list[list[tuple[float, float, float]]] | None,
) -> types.ModuleType:
    """Build a lightweight in-memory fake mediapipe Tasks module without any model download."""
    mp_mod = types.ModuleType("mediapipe")
    mp_mod.ImageFormat = types.SimpleNamespace(SRGB="SRGB")

    class _FakeImage:
        def __init__(self, *, image_format: object, data: np.ndarray) -> None:
            self.image_format = image_format
            self.data = data

    mp_mod.Image = _FakeImage

    class _Landmark:
        def __init__(self, x: float, y: float, visibility: float) -> None:
            self.x = x
            self.y = y
            self.visibility = visibility

    class _FakeLandmarker:
        def __init__(self, raw_poses: list[list[tuple[float, float, float]]] | None) -> None:
            self._raw_poses = raw_poses or []

        def __enter__(self) -> _FakeLandmarker:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def detect(self, image: object) -> object:
            pose_landmarks = [
                [_Landmark(x, y, v) for (x, y, v) in pose]
                for pose in self._raw_poses
            ]
            return types.SimpleNamespace(pose_landmarks=pose_landmarks)

    class _PoseLandmarker:
        @staticmethod
        def create_from_options(options: object) -> _FakeLandmarker:
            return _FakeLandmarker(landmarks)

    class _PoseLandmarkerOptions:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    class _BaseOptions:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs

    vision_ns = types.SimpleNamespace(
        PoseLandmarker=_PoseLandmarker,
        PoseLandmarkerOptions=_PoseLandmarkerOptions,
        RunningMode=types.SimpleNamespace(IMAGE="IMAGE"),
    )
    python_ns = types.SimpleNamespace(BaseOptions=_BaseOptions, vision=vision_ns)
    mp_mod.tasks = types.SimpleNamespace(python=python_ns)
    return mp_mod


def _standard_33_pose(
    *,
    foot_vis: float = 0.95,
    ankle_y: float = 0.85,
    left_knee: tuple[float, float] = (0.45, 0.65),
    left_ankle: tuple[float, float] | None = None,
) -> list[tuple[float, float, float]]:
    # 33 landmarks initialized near center with good visibility
    pts: list[tuple[float, float, float]] = [(0.50, 0.45, 0.95) for _ in range(33)]
    # Shoulders
    pts[11] = (0.45, 0.25, 0.95)
    pts[12] = (0.55, 0.25, 0.95)
    # Hips
    pts[23] = (0.45, 0.45, 0.95)
    pts[24] = (0.55, 0.45, 0.95)
    # Knees (25=left, 26=right)
    pts[25] = (left_knee[0], left_knee[1], foot_vis)
    pts[26] = (0.55, 0.65, foot_vis)
    # Ankles (27=left, 28=right)
    pts[27] = (left_ankle[0], left_ankle[1], foot_vis) if left_ankle else (0.45, ankle_y, foot_vis)
    pts[28] = (0.55, ankle_y, foot_vis)
    # Heels & toes (29..32)
    pts[29] = (0.44, min(0.99, ankle_y + 0.03), foot_vis)
    pts[30] = (0.56, min(0.99, ankle_y + 0.03), foot_vis)
    pts[31] = (0.43, min(0.99, ankle_y + 0.04), foot_vis)
    pts[32] = (0.57, min(0.99, ankle_y + 0.04), foot_vis)
    return pts


def test_mediapipe_adapter_absent_and_no_module_level_import(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Importing dataset_workbench.mediapipe_adapter must never pull torch/transformers
    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules

    rgb = np.zeros((128, 128, 3), dtype=np.uint8)
    # 1. Unconfigured model_path=None always returns NOT_OBSERVED
    res_none = run_optional_geometry_advisory(rgb, asset_id="ast_001", model_path=None)
    assert isinstance(res_none, GeometryAdvisoryResult)
    assert res_none.asset_id == "ast_001"
    assert res_none.pose_observation.detection_status == "NOT_OBSERVED"
    assert res_none.pose_observation.pose_count == 0
    assert res_none.pose_observation.frame_pts == 0
    assert res_none.pose_observation.performer_identity_established is False
    assert res_none.pose_observation.absence_claim_permitted is False

    # 2. Missing mediapipe library even when a local model_path file exists -> NOT_OBSERVED
    dummy_model = tmp_path / "pose_landmarker.task"
    dummy_model.write_bytes(b"dummy")
    monkeypatch.setitem(sys.modules, "mediapipe", None)
    res_absent = run_optional_geometry_advisory(rgb, asset_id="ast_002", model_path=dummy_model)
    assert res_absent.pose_observation.detection_status == "NOT_OBSERVED"
    assert res_absent.pose_observation.frame_pts == 0
    assert res_absent.pose_observation.absence_claim_permitted is False

    # 3. Non-zero PTS or non-1/1 timebase must fail closed for still images
    with pytest.raises(ValueError, match="PTS|TIMEBASE|PINNED"):
        run_optional_geometry_advisory(rgb, asset_id="ast_003", frame_pts=10)
    with pytest.raises(ValueError, match="PTS|TIMEBASE|PINNED"):
        run_optional_geometry_advisory(rgb, asset_id="ast_003", timebase_den=30)


def test_mediapipe_adapter_mocked_pose_observation_and_db_persistence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws, db, _, asset_ids = _setup_workspace(tmp_path, 2)
    dummy_model = tmp_path / "pose_landmarker.task"
    dummy_model.write_bytes(b"synthetic_task_stub")
    rgb = np.zeros((240, 320, 3), dtype=np.uint8)

    with closing(db):
        # Case A: clear pose with bent left knee (hip=(0.45,0.45), knee=(0.45,0.65), ankle=(0.65,0.65) -> 90 deg)
        pose_bent = _standard_33_pose(
            foot_vis=0.92,
            ankle_y=0.80,
            left_knee=(0.45, 0.65),
            left_ankle=(0.65, 0.65),
        )
        monkeypatch.setitem(sys.modules, "mediapipe", _make_fake_mediapipe_module([pose_bent]))
        res = run_optional_geometry_advisory(
            rgb, asset_id=asset_ids[0], model_path=dummy_model, db=db
        )
        obs = res.pose_observation
        assert isinstance(obs, PoseObservation)
        assert obs.detection_status == "DETECTED"
        assert obs.frame_pts == 0
        assert obs.pose_count == 1
        assert obs.performer_identity_established is False
        assert obs.absence_claim_permitted is False
        assert len(obs.roi_boxes) == 1
        roi = obs.roi_boxes[0]
        assert isinstance(roi, CropTransform)
        assert roi.source_frame_pts == 0
        assert roi.timebase_num == 1
        assert roi.timebase_den == 1
        assert roi.pts_rational() == Fraction(0, 1)
        assert res.lower_body_visibility == pytest.approx(0.92, abs=1e-6)
        assert res.knee_angles_deg["left_knee_deg"] == pytest.approx(90.0, abs=5.0)
        assert res.knee_angles_deg["right_knee_deg"] == pytest.approx(180.0, abs=5.0)

        # Persisted in mediapipe_advisory table
        row = db.execute(
            "SELECT detection_status, lower_body_visibility, knee_angles_json FROM mediapipe_advisory WHERE asset_id = ?",
            (asset_ids[0],),
        ).fetchone()
        assert row is not None
        assert row[0] == "DETECTED"
        assert row[1] == pytest.approx(0.92, abs=1e-6)

        # Case B: occluded / low foot visibility + border crop risk
        pose_low_vis = _standard_33_pose(foot_vis=0.25, ankle_y=0.98)
        monkeypatch.setitem(sys.modules, "mediapipe", _make_fake_mediapipe_module([pose_low_vis]))
        res_low = run_optional_geometry_advisory(
            rgb, asset_id=asset_ids[1], model_path=dummy_model, db=db
        )
        assert res_low.pose_observation.detection_status == "OCCLUDED"
        assert res_low.pose_observation.absence_claim_permitted is False
        assert "ADVISORY_LOW_FOOT_VISIBILITY" in res_low.advisory_flags
        assert "ADVISORY_BORDER_CROP_RISK" in res_low.advisory_flags

        # Case C: empty pose_landmarks -> NO_DETECTION with absence_claim_permitted=False
        monkeypatch.setitem(sys.modules, "mediapipe", _make_fake_mediapipe_module([]))
        res_empty = run_optional_geometry_advisory(
            rgb, asset_id=asset_ids[1], model_path=dummy_model
        )
        assert res_empty.pose_observation.detection_status == "NO_DETECTION"
        assert res_empty.pose_observation.pose_count == 0
        assert res_empty.pose_observation.absence_claim_permitted is False

    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules


def test_anatomical_rules_conflict_indeterminate_pass_and_custom_profile(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, 4)
    with closing(db):
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="rules_s1", cell_size=128
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Asset 0: arabesque=present_strict + working_leg_knee_state="visibly_bent" -> RULE_CONFLICT
        # Asset 1: tendu=present_strict + visibility_flags=["feet_occluded"] -> INDETERMINATE
        # Asset 2: attitude_derriere=present_strict, arabesque=absent, working_leg_knee_state="visibly_bent" -> PASS
        # Asset 3: arabesque=present_strict + working_leg_knee_state="visibly_straight" -> PASS
        concepts_by_slot = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"tendu": "present_strict"},
            slot_by_asset[asset_ids[2]]: {
                "attitude_derriere": "present_strict",
                "arabesque": "absent",
            },
            slot_by_asset[asset_ids[3]]: {"arabesque": "present_strict"},
        }
        anatomical_by_slot = {
            slot_by_asset[asset_ids[0]]: {"working_leg_knee_state": "visibly_bent"},
            slot_by_asset[asset_ids[1]]: {"working_leg_knee_state": "visibly_straight"},
            slot_by_asset[asset_ids[2]]: {"working_leg_knee_state": "visibly_bent"},
            slot_by_asset[asset_ids[3]]: {"working_leg_knee_state": "visibly_straight"},
        }
        visibility_by_slot = {
            slot_by_asset[asset_ids[1]]: ["feet_occluded"],
        }

        for fam, mod in (("openai_chatgpt", "gpt-r"), ("google_gemini", "gemini-r")):
            _submit_sheet_votes(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family=fam,
                observed_model_id=mod,
                concepts_by_slot=concepts_by_slot,
                anatomical_by_slot=anatomical_by_slot,
                visibility_by_slot=visibility_by_slot,
            )

        evals_0 = {e.concept_id: e for e in evaluate_anatomical_rules(db, profile, asset_ids[0])}
        assert isinstance(evals_0["arabesque"], RuleEvaluation)
        assert evals_0["arabesque"].rule_outcome == "RULE_CONFLICT"
        assert "arabesque_straight_rear_knee_conflict" in evals_0["arabesque"].triggered_checks

        evals_1 = {e.concept_id: e for e in evaluate_anatomical_rules(db, profile, asset_ids[1])}
        assert evals_1["tendu"].rule_outcome == "INDETERMINATE"
        assert "tendu_feet_occluded" in evals_1["tendu"].triggered_checks

        evals_2 = {e.concept_id: e for e in evaluate_anatomical_rules(db, profile, asset_ids[2])}
        assert evals_2["attitude_derriere"].rule_outcome == "PASS"
        assert evals_2["arabesque"].rule_outcome == "PASS"

        evals_3 = {e.concept_id: e for e in evaluate_anatomical_rules(db, profile, asset_ids[3])}
        assert evals_3["arabesque"].rule_outcome == "PASS"

        # Persisted in rule_evaluations and never silently flips AI votes
        db_outcomes = db.execute(
            "SELECT concept_id, rule_outcome FROM rule_evaluations WHERE asset_id = ?",
            (asset_ids[0],),
        ).fetchall()
        assert ("arabesque", "RULE_CONFLICT") in db_outcomes

        # Consensus picks up RULE_CONFLICT / INDETERMINATE -> ESCALATED_PENDING_REVIEW (never flipped to absent)
        consensus = compute_panel_consensus(db, profile, config=ConsensusConfig())
        cell_map = {(c.asset_id, c.concept_id): c for c in consensus.cells}
        assert cell_map[(asset_ids[0], "arabesque")].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "RULE_CONFLICT" in cell_map[(asset_ids[0], "arabesque")].conflict_flags
        assert cell_map[(asset_ids[1], "tendu")].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "INDETERMINATE" in cell_map[(asset_ids[1], "tendu")].conflict_flags
        assert cell_map[(asset_ids[3], "arabesque")].consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert cell_map[(asset_ids[3], "arabesque")].consensus_relevance == "STRICT"

        # Queue escalates Asset 0 -> P2 and Asset 1 -> P3
        q_report = build_followup_and_audit_queue(
            db, profile, audit_seed="seed_rules", config=ConsensusConfig()
        )
        q_by_pair = {(item.asset_id, item.concept_id): item for item in q_report.items}
        assert q_by_pair[(asset_ids[0], "arabesque")].tier == 2
        assert q_by_pair[(asset_ids[0], "arabesque")].tier_label == TIER_LABELS[2]
        assert q_by_pair[(asset_ids[1], "tendu")].tier == 3
        assert q_by_pair[(asset_ids[1], "tendu")].tier_label == TIER_LABELS[3]

    # Custom domain profile JSON with FAIL outcome works with zero code changes
    custom_profile = validate_profile_payload(
        {
            "profile_id": "flamenco_test_v1",
            "profile_version": "1",
            "concepts": [
                {
                    "concept_id": "brazos_arriba",
                    "canonical_fr": "brazos_arriba",
                    "family": "static_pose",
                    "en_description": "Arms raised overhead",
                    "required_visible_evidence": "Arms above shoulders",
                }
            ],
            "anatomical_cue_schema": {"arm_height": ["overhead", "waist_level"]},
            "rule_definitions": [
                {
                    "rule_id": "brazos_arriba_waist_fail",
                    "concept_id": "brazos_arriba",
                    "outcome": "FAIL",
                    "when": {"field": "arm_height", "equals": "waist_level"},
                }
            ],
        }
    )
    assert custom_profile.profile_id == "flamenco_test_v1"

    ws_c, db_c, _, custom_assets = _setup_workspace(tmp_path / "custom", 2)
    with closing(db_c):
        sheet_c = build_contact_sheet(
            db_c, ws_c, custom_profile, asset_ids=custom_assets, grid_size=4, presentation_seed="cust_s1", cell_size=128
        )
        prompt_c = render_blind_prompt(db_c, ws_c, custom_profile, sheet_c.sheet_id)
        slot_c = {t.asset_id: t.slot_id for t in sheet_c.tiles}
        _submit_sheet_votes(
            db_c,
            ws_c,
            custom_profile,
            sheet_id=sheet_c.sheet_id,
            prompt_sha256=prompt_c.prompt_sha256,
            slot_ids=prompt_c.slot_ids,
            provider_family="openai_chatgpt",
            observed_model_id="gpt-c",
            concepts_by_slot={
                slot_c[custom_assets[0]]: {"brazos_arriba": "present_strict"},
                slot_c[custom_assets[1]]: {"brazos_arriba": "present_strict"},
            },
            anatomical_by_slot={
                slot_c[custom_assets[0]]: {"arm_height": "waist_level"},
                slot_c[custom_assets[1]]: {"arm_height": "overhead"},
            },
        )
        ev_fail = evaluate_anatomical_rules(db_c, custom_profile, custom_assets[0])
        ev_pass = evaluate_anatomical_rules(db_c, custom_profile, custom_assets[1])
        assert ev_fail[0].rule_outcome == "FAIL"
        assert ev_pass[0].rule_outcome == "PASS"


def test_rules_engine_with_mediapipe_advisory_and_per_concept_stop_trigger(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, 12)
    dummy_model = tmp_path / "pose.task"
    dummy_model.write_bytes(b"stub")
    rgb = np.zeros((240, 320, 3), dtype=np.uint8)

    with closing(db):
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=12, presentation_seed="mp_rules", cell_size=128
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Assets 0..7: plie=absent; Assets 8..11: arabesque=present_strict
        c_map = {
            slot_by_asset[aid]: (
                {"plie": "absent"} if idx < 8 else {"arabesque": "present_strict"}
            )
            for idx, aid in enumerate(asset_ids)
        }
        for fam, mod in (("openai_chatgpt", "gpt-m"), ("google_gemini", "gemini-m")):
            _submit_sheet_votes(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family=fam,
                observed_model_id=mod,
                concepts_by_slot=c_map,
            )

        # Run MediaPipe advisory with both knees bent (<140 deg) on Asset 8 (arabesque=present_strict)
        bent_pose = _standard_33_pose(
            foot_vis=0.92,
            ankle_y=0.80,
            left_knee=(0.45, 0.65),
            left_ankle=(0.65, 0.65),
        )
        # Also bend right knee: hip(0.55,0.45), knee(0.55,0.65), ankle(0.75,0.65)
        bent_pose[26] = (0.55, 0.65, 0.92)
        bent_pose[28] = (0.75, 0.65, 0.92)
        monkeypatch.setitem(sys.modules, "mediapipe", _make_fake_mediapipe_module([bent_pose]))
        mp_res = run_optional_geometry_advisory(
            rgb, asset_id=asset_ids[8], model_path=dummy_model, db=db
        )
        ev_mp = evaluate_anatomical_rules(db, profile, asset_ids[8], mediapipe_advisory=mp_res)
        assert ev_mp[0].rule_outcome == "RULE_CONFLICT"
        assert "ADVISORY_GEOMETRY_CONFLICT:BOTH_KNEES_BENT" in ev_mp[0].advisory_flags

        # Clean adjudications on 8 plie items (0/8 errors) and 1 error out of 3 arabesque items
        # -> overall = 1/11 = 9.09% <= 10%, but arabesque concept = 1/3 = 33.3% > 15% -> recalibration_required=True
        for idx in range(8):
            record_human_adjudication(
                db,
                asset_id=asset_ids[idx],
                concept_id="plie",
                relevance_state="IRRELEVANT",
                queue_origin="RANDOM_AUDIT",
            )
        # Check zero errors first
        q_clean = build_followup_and_audit_queue(
            db, profile, audit_seed="s_clean", config=ConsensusConfig()
        )
        assert q_clean.unanimous_error_rate == 0.0
        assert q_clean.recalibration_required is False

        for idx, rel in ((9, "STRICT"), (10, "STRICT"), (11, "IRRELEVANT")):
            record_human_adjudication(
                db,
                asset_id=asset_ids[idx],
                concept_id="arabesque",
                relevance_state=rel,
                queue_origin="RANDOM_AUDIT",
            )
        q_concept_trigger = build_followup_and_audit_queue(
            db, profile, audit_seed="s_concept", config=ConsensusConfig()
        )
        assert q_concept_trigger.unanimous_error_rate == pytest.approx(1.0 / 11.0, abs=1e-6)
        assert q_concept_trigger.recalibration_required is True
        assert "arabesque" in q_concept_trigger.recalibration_concepts
        assert q_concept_trigger.concept_audit_metrics["arabesque"]["recalibration_required"] is True
        assert q_concept_trigger.concept_audit_metrics["plie"]["recalibration_required"] is False


def test_five_tier_queue_seeded_20pct_audit_wilson_ci_and_stop_triggers(tmp_path: Path) -> None:
    # 24 assets:
    # - 20 unanimous AI_CONSENSUS_PROVISIONAL (10 arabesque STRICT, 10 plie IRRELEVANT) -> 20% audit = 4 items
    # - 1 P1 OPPOSED_FAMILY_CONSENSUS (STRICT vs IRRELEVANT)
    # - 1 P2 WITHIN_FAMILY_INSTABILITY_OR_RULE_CONFLICT (arabesque + visibly_bent)
    # - 1 P3 UNCERTAIN_OR_OCCLUDED_CUES (uncertain)
    # - 1 P4 HARD_NEGATIVE_COLLISION (arabesque STRICT + attitude_derriere BROAD_ONLY on same asset)
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, 24)
    with closing(db):
        for chunk_start in (0, 12):
            batch = asset_ids[chunk_start : chunk_start + 12]
            sheet = build_contact_sheet(
                db, ws, profile, asset_ids=batch, grid_size=12, presentation_seed=f"q_{chunk_start}", cell_size=128
            )
            prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
            slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

            cg_map: dict[str, dict[str, str]] = {}
            gm_map: dict[str, dict[str, str]] = {}
            anat_map: dict[str, dict[str, str]] = {}
            for aid in batch:
                idx = asset_ids.index(aid)
                slot = slot_by_asset[aid]
                if idx < 10:
                    cg_map[slot] = {"arabesque": "present_strict"}
                    gm_map[slot] = {"arabesque": "present_strict"}
                    anat_map[slot] = {"working_leg_knee_state": "visibly_straight"}
                elif idx < 20:
                    cg_map[slot] = {"plie": "absent"}
                    gm_map[slot] = {"plie": "absent"}
                elif idx == 20:
                    # P1 OPPOSED_FAMILY_CONSENSUS
                    cg_map[slot] = {"arabesque": "present_strict"}
                    gm_map[slot] = {"arabesque": "absent"}
                elif idx == 21:
                    # P2 RULE_CONFLICT
                    cg_map[slot] = {"arabesque": "present_strict"}
                    gm_map[slot] = {"arabesque": "present_strict"}
                    anat_map[slot] = {"working_leg_knee_state": "visibly_bent"}
                elif idx == 22:
                    # P3 UNCERTAIN_OR_OCCLUDED_CUES
                    cg_map[slot] = {"arabesque": "uncertain"}
                    gm_map[slot] = {"arabesque": "uncertain"}
                elif idx == 23:
                    # P4 HARD_NEGATIVE_COLLISION (both arabesque and hard negative attitude_derriere claimed)
                    cg_map[slot] = {"arabesque": "present_strict", "attitude_derriere": "present_broad_only"}
                    gm_map[slot] = {"arabesque": "present_strict", "attitude_derriere": "present_broad_only"}
                    anat_map[slot] = {}

            for fam, mod, cmap in (
                ("openai_chatgpt", "gpt-q", cg_map),
                ("google_gemini", "gemini-q", gm_map),
            ):
                _submit_sheet_votes(
                    db,
                    ws,
                    profile,
                    sheet_id=sheet.sheet_id,
                    prompt_sha256=prompt.prompt_sha256,
                    slot_ids=prompt.slot_ids,
                    provider_family=fam,
                    observed_model_id=mod,
                    concepts_by_slot=cmap,
                    anatomical_by_slot=anat_map,
                )

        # Evaluate anatomical rules for all assets (asset 21 triggers RULE_CONFLICT)
        for aid in asset_ids:
            evaluate_anatomical_rules(db, profile, aid)

        cfg = ConsensusConfig(audit_rate=0.20, stop_trigger_overall_error=0.10, stop_trigger_concept_error=0.15)
        report_a = build_followup_and_audit_queue(db, profile, audit_seed="audit_seed_42", config=cfg)
        report_b = build_followup_and_audit_queue(db, profile, audit_seed="audit_seed_42", config=cfg)
        assert isinstance(report_a, FollowupQueueReport)
        assert report_a.audit_sample_ids == report_b.audit_sample_ids

        # Note: asset 23 has 2 AI_CONSENSUS_PROVISIONAL cells (arabesque & attitude_derriere),
        # plus assets 0..19 (20 cells) -> 22 eligible cells -> ceil(22 * 0.20) = 5 audited cells!
        assert len(report_a.audit_sample_keys) == math.ceil(22 * 0.20)
        assert set(report_a.audit_sample_ids).issubset(set(asset_ids[:20]) | {asset_ids[23]})
        assert report_a.unanimous_error_rate is None
        assert report_a.wilson_ci_95 is None
        assert report_a.recalibration_required is False

        # Verify all 5 tiers are present in ascending priority order
        tiers_seen = [item.tier for item in report_a.items]
        assert tiers_seen == sorted(tiers_seen)
        q_map = {(item.asset_id, item.concept_id): item for item in report_a.items}
        assert q_map[(asset_ids[20], "arabesque")].tier == 1
        assert q_map[(asset_ids[20], "arabesque")].tier_label == "OPPOSED_FAMILY_CONSENSUS"
        assert q_map[(asset_ids[21], "arabesque")].tier == 2
        assert q_map[(asset_ids[21], "arabesque")].tier_label == "WITHIN_FAMILY_INSTABILITY_OR_RULE_CONFLICT"
        assert q_map[(asset_ids[22], "arabesque")].tier == 3
        assert q_map[(asset_ids[22], "arabesque")].tier_label == "UNCERTAIN_OR_OCCLUDED_CUES"
        assert q_map[(asset_ids[23], "arabesque")].tier == 4
        assert q_map[(asset_ids[23], "arabesque")].tier_label == "HARD_NEGATIVE_COLLISION"
        for aid_audit, cid_audit in report_a.audit_sample_keys:
            if aid_audit != asset_ids[23]:
                assert q_map[(aid_audit, cid_audit)].tier == 5
                assert q_map[(aid_audit, cid_audit)].tier_label == "RANDOM_CONSENSUS_AUDIT"

        # Adjudicate audited items: 1st mismatch trips overall > 0.10 stop trigger
        sampled_keys = list(report_a.audit_sample_keys)
        for idx, (aid_audit, cid_audit) in enumerate(sampled_keys):
            expected_rel = "STRICT" if asset_ids.index(aid_audit) < 10 or aid_audit == asset_ids[23] else "IRRELEVANT"
            # Introduce 1 error on the first audited item -> 1/5 = 0.20 > 0.10
            human_rel = "IRRELEVANT" if (idx == 0 and expected_rel == "STRICT") else (
                "STRICT" if idx == 0 else expected_rel
            )
            adj = record_human_adjudication(
                db,
                asset_id=aid_audit,
                concept_id=cid_audit,
                relevance_state=human_rel,
                queue_origin="RANDOM_AUDIT",
                reviewer_id="owner_local",
                blind_mode=True,
                notes="blind fullres audit",
            )
            assert isinstance(adj, HumanAdjudicationRecord)
            assert adj.adjudication_id.startswith("adj_")

        report_after = build_followup_and_audit_queue(db, profile, audit_seed="audit_seed_42", config=cfg)
        n_aud = len(sampled_keys)
        p_hat = 1.0 / n_aud
        z = 1.959963984540054
        denom = 1.0 + (z * z) / n_aud
        center = (p_hat + (z * z) / (2.0 * n_aud)) / denom
        half = (z * math.sqrt((p_hat * (1.0 - p_hat)) / n_aud + (z * z) / (4.0 * n_aud * n_aud))) / denom
        assert report_after.unanimous_error_rate == pytest.approx(p_hat, abs=1e-9)
        assert report_after.wilson_ci_95 is not None
        assert report_after.wilson_ci_95[0] == pytest.approx(max(0.0, center - half), abs=1e-6)
        assert report_after.wilson_ci_95[1] == pytest.approx(min(1.0, center + half), abs=1e-6)
        assert report_after.recalibration_required is True
