from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path

import pytest
from PIL import Image

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.consensus import (
    CellConsensus,
    ConsensusConfig,
    ConsensusReport,
    compute_panel_consensus,
    consensus_config_for_preset,
    report_to_dict,
)
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.review_ingest import import_review_response
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _setup_workspace_with_images(
    tmp_path: Path, count: int
) -> tuple[Path, object, DomainProfile, list[str]]:
    src = tmp_path / "src"
    src.mkdir()
    for i in range(count):
        Image.new("RGB", (64, 64), ((i * 19) % 255, (i * 47) % 255, 110)).save(
            src / f"sample_{i:03d}.png"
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
            license_or_grant_ref="owner_test_consensus",
        )
    return ws, db, profile, asset_ids


def _submit_sheet_session(
    db: object,
    ws: Path,
    profile: DomainProfile,
    *,
    sheet_id: str,
    prompt_sha256: str,
    slot_ids: tuple[str, ...],
    provider_family: str,
    observed_model_id: str,
    concepts_by_slot: dict[str, dict[str, str]],
    extra_tile_fields_by_slot: dict[str, dict[str, object]] | None = None,
    allow_partial_recovery: bool = False,
) -> None:
    tiles = []
    for slot_id in slot_ids:
        if slot_id not in concepts_by_slot:
            continue
        tile: dict[str, object] = {
            "slot_id": slot_id,
            "image_observed": True,
            "camera_angle": "profile_90",
            "visibility_flags": ["clear_full_body"],
            "anatomical_observations": {},
            "concepts": concepts_by_slot[slot_id],
            "abstention_reason": "NONE",
            "brief_visual_evidence": "synthetic consensus fixture",
        }
        if extra_tile_fields_by_slot and slot_id in extra_tile_fields_by_slot:
            tile.update(extra_tile_fields_by_slot[slot_id])
        tiles.append(tile)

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
        db,  # type: ignore[arg-type]
        ws,
        profile,
        sheet_id=sheet_id,
        provider_family=provider_family,
        raw_text=json.dumps(payload),
        observed_model_id=observed_model_id,
        allow_partial_recovery=allow_partial_recovery,
    )


def test_consensus_config_defaults_presets_and_unvalidated_snapshot(tmp_path: Path) -> None:
    default_cfg = ConsensusConfig()
    assert default_cfg.panel_profile_id == "adaptive_1x1_starter"
    assert default_cfg.min_families == 2
    assert default_cfg.min_sessions_per_family == 1
    assert default_cfg.modal_share_threshold == 0.80
    assert default_cfg.escalation_entropy_threshold == 0.50
    assert default_cfg.audit_rate == 0.20
    assert default_cfg.min_audit_items == 10
    assert default_cfg.stop_trigger_overall_error == 0.10
    assert default_cfg.stop_trigger_concept_error == 0.15
    assert default_cfg.thresholds_validated_on_human_gold is False

    cfg_3x2 = consensus_config_for_preset("silver_3x2")
    assert cfg_3x2.panel_profile_id == "silver_3x2"
    assert cfg_3x2.min_sessions_per_family == 3
    assert cfg_3x2.thresholds_validated_on_human_gold is False

    cfg_5x2 = consensus_config_for_preset("silver_5x2")
    assert cfg_5x2.panel_profile_id == "silver_5x2"
    assert cfg_5x2.min_sessions_per_family == 5
    assert cfg_5x2.thresholds_validated_on_human_gold is False

    ws, db, profile, _ = _setup_workspace_with_images(tmp_path, 2)
    with closing(db):  # type: ignore[arg-type]
        report = compute_panel_consensus(db, profile, config=default_cfg)  # type: ignore[arg-type]
        assert isinstance(report, ConsensusReport)
        assert report.panel_profile_id == "adaptive_1x1_starter"
        assert report.human_gold_accepted is False
        assert report.provisional_only is True
        assert report.config_snapshot["thresholds_validated_on_human_gold"] is False
        assert report.config_snapshot["unvalidated_config_default"] is True
        assert report.config_snapshot["min_sessions_per_family"] == 1


def test_starter_1plus1_agreement_provisional_and_disagreement_escalates(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 4)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_1x1", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Asset 0: both present_strict -> AI_CONSENSUS_PROVISIONAL (STRICT)
        # Asset 1: both absent -> AI_CONSENSUS_PROVISIONAL (IRRELEVANT)
        # Asset 2: ChatGPT present_strict vs Gemini absent -> ESCALATED_PENDING_REVIEW
        # Asset 3: both uncertain -> UNKNOWN
        cg_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "uncertain"},
        }
        gm_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "uncertain"},
        }
        _submit_sheet_session(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids,
            provider_family="openai_chatgpt",
            observed_model_id="gpt-starter-1",
            concepts_by_slot=cg_map,
        )
        _submit_sheet_session(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids,
            provider_family="google_gemini",
            observed_model_id="gemini-starter-1",
            concepts_by_slot=gm_map,
        )

        report = compute_panel_consensus(db, profile, config=ConsensusConfig())  # type: ignore[arg-type]
        assert report.human_gold_accepted is False
        by_asset = {c.asset_id: c for c in report.cells if c.concept_id == "arabesque"}

        c0 = by_asset[asset_ids[0]]
        assert isinstance(c0, CellConsensus)
        assert c0.consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert c0.consensus_relevance == "STRICT"
        assert c0.human_gold_accepted is False

        c1 = by_asset[asset_ids[1]]
        assert c1.consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert c1.consensus_relevance == "IRRELEVANT"
        assert c1.human_gold_accepted is False

        c2 = by_asset[asset_ids[2]]
        assert c2.consensus_status == "ESCALATED_PENDING_REVIEW"
        assert c2.consensus_relevance == "UNKNOWN"
        assert "CRITICAL_CROSS_FAMILY_CONFLICT" in c2.conflict_flags

        c3 = by_asset[asset_ids[3]]
        assert c3.consensus_status == "UNKNOWN"
        assert c3.consensus_relevance == "UNKNOWN"


def test_pseudo_replication_safeguard_5_chatgpt_vs_5_gemini(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 4)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_5x2", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Two assets ChatGPT=present_strict vs Gemini=absent; two assets ChatGPT=absent vs Gemini=present_strict
        cg_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "absent"},
        }
        gm_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "present_strict"},
        }
        for s_idx in range(5):
            _submit_sheet_session(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family="openai_chatgpt",
                observed_model_id="gpt-5-snap",
                concepts_by_slot=cg_map,
            )
            _submit_sheet_session(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family="google_gemini",
                observed_model_id="gemini-2.5-snap",
                concepts_by_slot=gm_map,
            )

        cfg = consensus_config_for_preset("silver_5x2")
        report = compute_panel_consensus(db, profile, config=cfg)  # type: ignore[arg-type]

        assert report.independent_experts_claimed is False
        assert report.dependent_repeated_sessions_notice is True
        assert report.human_gold_accepted is False

        # Within each family: perfect k_f = 1.0 across all 5 repeated sessions
        for fam in ("openai_chatgpt", "google_gemini"):
            fam_stats = report.within_family_metrics[fam]
            assert fam_stats["session_count"] == 5
            assert fam_stats["fleiss_kappa"] == pytest.approx(1.0, abs=1e-9)
            assert "NOT_INDEPENDENT" in fam_stats["effective_independent_raters_note"]

        # Every cell must escalate as CRITICAL_CROSS_FAMILY_CONFLICT, never AI_CONSENSUS_PROVISIONAL
        assert len(report.cells) == 4
        for cell in report.cells:
            assert cell.consensus_status == "ESCALATED_PENDING_REVIEW"
            assert cell.consensus_relevance == "UNKNOWN"
            assert "CRITICAL_CROSS_FAMILY_CONFLICT" in cell.conflict_flags
            assert cell.ordinal_gap == 2

        # Cross-family metrics reflect total opposition (never treated as 10 independent raters)
        cross = report.cross_family_metrics
        assert cross["paired_cell_count"] == 4
        assert cross["exact_modal_match_rate"] == pytest.approx(0.0, abs=1e-9)
        assert cross["polarized_conflict_rate"] == pytest.approx(1.0, abs=1e-9)
        assert cross["mean_pairwise_cohens_kappa"] < 0.0
        assert cross["pabak"] == pytest.approx(-1.0, abs=1e-9)

        # Also test single-cell extreme polarization (degenerate single-category within each family)
        single_report = compute_panel_consensus(
            db,  # type: ignore[arg-type]
            profile,
            config=cfg,
            asset_ids=[asset_ids[0]],
        )
        assert single_report.within_family_metrics["openai_chatgpt"]["fleiss_kappa"] == pytest.approx(1.0, abs=1e-9)
        assert single_report.within_family_metrics["google_gemini"]["fleiss_kappa"] == pytest.approx(1.0, abs=1e-9)
        assert single_report.cells[0].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "CRITICAL_CROSS_FAMILY_CONFLICT" in single_report.cells[0].conflict_flags
        assert single_report.cross_family_metrics["pabak"] == pytest.approx(-1.0, abs=1e-9)


def test_sparse_label_regime_emits_pabak_pi_bi_alpha_jaccard_and_f1(tmp_path: Path) -> None:
    # 100 assets: 10% prevalence, 92% agreement:
    # 6 both present_strict (TP), 4 ChatGPT-only present_strict (FP),
    # 4 Gemini-only present_strict (FN), 86 both absent (TN).
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 100)
    with closing(db):  # type: ignore[arg-type]
        for chunk_start in range(0, 100, 12):
            batch_ids = asset_ids[chunk_start : chunk_start + 12]
            sheet = build_contact_sheet(
                db, ws, profile, asset_ids=batch_ids, grid_size=12, presentation_seed=f"sparse_{chunk_start}", cell_size=128  # type: ignore[arg-type]
            )
            prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
            slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

            cg_map: dict[str, dict[str, str]] = {}
            gm_map: dict[str, dict[str, str]] = {}
            for aid in batch_ids:
                idx = asset_ids.index(aid)
                slot = slot_by_asset[aid]
                if idx < 6:
                    cg_vote, gm_vote = "present_strict", "present_strict"
                elif idx < 10:
                    cg_vote, gm_vote = "present_strict", "absent"
                elif idx < 14:
                    cg_vote, gm_vote = "absent", "present_strict"
                else:
                    cg_vote, gm_vote = "absent", "absent"
                cg_map[slot] = {"arabesque": cg_vote}
                gm_map[slot] = {"arabesque": gm_vote}

            _submit_sheet_session(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family="openai_chatgpt",
                observed_model_id="gpt-sparse",
                concepts_by_slot=cg_map,
            )
            _submit_sheet_session(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids,
                provider_family="google_gemini",
                observed_model_id="gemini-sparse",
                concepts_by_slot=gm_map,
            )

        report = compute_panel_consensus(db, profile, config=ConsensusConfig())  # type: ignore[arg-type]
        cross = report.cross_family_metrics
        assert cross["paired_cell_count"] == 100
        assert cross["exact_modal_match_rate"] == pytest.approx(0.92, abs=1e-9)
        # PABAK = 2 * 0.92 - 1 = 0.84 (contrast with kappa = 0.5556 due to prevalence paradox!)
        assert cross["pabak"] == pytest.approx(0.84, abs=1e-9)
        assert cross["pi"] == pytest.approx(-0.80, abs=1e-9)
        assert cross["pi_abs"] == pytest.approx(0.80, abs=1e-9)
        assert cross["bi"] == pytest.approx(0.0, abs=1e-9)
        assert cross["bi_abs"] == pytest.approx(0.0, abs=1e-9)
        assert cross["mean_pairwise_cohens_kappa"] == pytest.approx(0.10 / 0.18, abs=1e-6)
        assert cross["krippendorff_alpha_nominal"] == pytest.approx(251.0 / 450.0, abs=1e-9)
        assert cross["krippendorff_alpha_ordinal"] == pytest.approx(
            cross["krippendorff_alpha_nominal"], abs=1e-6
        )
        assert cross["positive_jaccard"] == pytest.approx(6.0 / 14.0, abs=1e-6)
        assert cross["positive_f1"] == pytest.approx(12.0 / 20.0, abs=1e-6)
        assert cross["pabak"] > cross["mean_pairwise_cohens_kappa"]

        by_c = cross["by_concept"]["arabesque"]
        assert by_c["pabak"] == pytest.approx(0.84, abs=1e-9)
        assert by_c["positive_jaccard"] == pytest.approx(6.0 / 14.0, abs=1e-6)
        assert by_c["positive_f1"] == pytest.approx(12.0 / 20.0, abs=1e-6)


def test_ordinal_krippendorff_alpha_distinguishes_adjacent_vs_extreme_gaps(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 4)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_ord", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Adjacent disagreement (present_strict vs present_broad_only) plus agreements across 3 categories
        cg_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_broad_only"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "present_strict"},
        }
        gm_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "present_strict"},
        }
        _submit_sheet_session(
            db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids, provider_family="openai_chatgpt",
            observed_model_id="gpt-ord", concepts_by_slot=cg_map,
        )
        _submit_sheet_session(
            db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids, provider_family="google_gemini",
            observed_model_id="gemini-ord", concepts_by_slot=gm_map,
        )
        report = compute_panel_consensus(db, profile, config=ConsensusConfig())  # type: ignore[arg-type]
        alpha_nom = report.cross_family_metrics["krippendorff_alpha_nominal"]
        alpha_ord = report.cross_family_metrics["krippendorff_alpha_ordinal"]
        assert alpha_nom is not None and alpha_ord is not None
        assert alpha_ord > alpha_nom


def test_tie_breaking_favors_uncertain_unknown_never_strict_and_confidence_isolated(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 4)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_tie", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Within-family 1-1 tie on Asset 0 (present_strict vs absent) & Asset 1 (present_strict vs present_broad_only)
        # in BOTH families with high uncalibrated_self_report_confidence=0.99.
        # Asset 2: 2 present_strict (both models) -> provisional STRICT
        # Asset 3: partial missingness via allow_partial_recovery (omitted in 1 session)
        sess_a = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[3]]: {"arabesque": "absent"},
        }
        sess_b = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "absent"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_broad_only"},
            slot_by_asset[asset_ids[2]]: {"arabesque": "present_strict"},
        }
        extra_conf = {
            slot_by_asset[aid]: {"uncalibrated_self_report_confidence": 0.99}
            for aid in asset_ids
        }

        for fam, mod_a, mod_b in (
            ("openai_chatgpt", "gpt-4o-a", "gpt-4o-b"),
            ("google_gemini", "gemini-2.5", "gemini-2.5"),
        ):
            _submit_sheet_session(
                db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids, provider_family=fam,
                observed_model_id=mod_a, concepts_by_slot=sess_a,
                extra_tile_fields_by_slot=extra_conf,
            )
            _submit_sheet_session(
                db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids, provider_family=fam,
                observed_model_id=mod_b, concepts_by_slot=sess_b,
                extra_tile_fields_by_slot=extra_conf,
                allow_partial_recovery=True,
            )

        cfg = ConsensusConfig(panel_profile_id="adaptive_2x2", min_families=2, min_sessions_per_family=2)
        report = compute_panel_consensus(db, profile, config=cfg)  # type: ignore[arg-type]
        by_asset = {c.asset_id: c for c in report.cells if c.concept_id == "arabesque"}

        for tied_aid in (asset_ids[0], asset_ids[1]):
            cell = by_asset[tied_aid]
            assert cell.consensus_relevance == "UNKNOWN"
            assert cell.consensus_vote == "uncertain"
            assert cell.consensus_status == "ESCALATED_PENDING_REVIEW"
            assert "WITHIN_FAMILY_TIE" in cell.conflict_flags
            for fam in ("openai_chatgpt", "google_gemini"):
                fs = cell.family_summaries[fam]
                assert fs.is_modal_tie is True
                assert fs.modal_vote == "uncertain"
                assert fs.modal_relevance == "UNKNOWN"

        # Asset 3 only had 1 valid vote per family (< min_sessions_per_family=2) due to partial missingness
        c3 = by_asset[asset_ids[3]]
        assert c3.consensus_status == "ESCALATED_PENDING_REVIEW"
        assert c3.consensus_relevance == "UNKNOWN"
        assert c3.family_summaries["openai_chatgpt"].missing_rate == pytest.approx(0.5, abs=1e-9)

        # Model drift stratification detected in openai_chatgpt
        assert report.model_drift_detected is True
        assert report.model_drift_families == ("openai_chatgpt",)
        assert "gpt-4o-a" in report.within_family_metrics["openai_chatgpt"]["model_stratified"]
        assert "gpt-4o-b" in report.within_family_metrics["openai_chatgpt"]["model_stratified"]

        # uncalibrated_self_report_confidence is NEVER averaged into an accuracy probability
        serialized = json.dumps(report_to_dict(report))
        lowered = serialized.lower()
        assert "accuracy_probability" not in lowered
        assert "overall ai accuracy" not in lowered
        assert "10 independent experts" not in lowered
        assert "HUMAN_GOLD_ACCEPTED" not in serialized
        assert "0.99" not in serialized


def test_within_family_thresholds_and_three_family_panel(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 4)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_3f", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        # Asset 0: 5/5 in all 3 families -> AI_CONSENSUS_PROVISIONAL (STRICT)
        # Asset 1: 4/5 present_strict + 1/5 absent in chatgpt (0.80 >= 0.80, H_f=0.361 <= 0.50), 5/5 in others -> AI_CONSENSUS_PROVISIONAL
        # Asset 2: 3/5 present_strict + 2/5 absent in chatgpt (0.60 < 0.80) -> ESCALATED_PENDING_REVIEW
        # Asset 3: 5/5 absent in all 3 families -> AI_CONSENSUS_PROVISIONAL (IRRELEVANT)
        for s_idx in range(5):
            cg_map = {
                slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
                slot_by_asset[asset_ids[1]]: {"arabesque": "absent" if s_idx == 4 else "present_strict"},
                slot_by_asset[asset_ids[2]]: {"arabesque": "absent" if s_idx >= 3 else "present_strict"},
                slot_by_asset[asset_ids[3]]: {"arabesque": "absent"},
            }
            other_map = {
                slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
                slot_by_asset[asset_ids[1]]: {"arabesque": "present_strict"},
                slot_by_asset[asset_ids[2]]: {"arabesque": "present_strict"},
                slot_by_asset[asset_ids[3]]: {"arabesque": "absent"},
            }
            _submit_sheet_session(
                db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
                slot_ids=prompt.slot_ids, provider_family="openai_chatgpt",
                observed_model_id="gpt-5", concepts_by_slot=cg_map,
            )
            for fam, mod in (("google_gemini", "gemini-2.5"), ("anthropic_claude", "claude-4")):
                _submit_sheet_session(
                    db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
                    slot_ids=prompt.slot_ids, provider_family=fam,
                    observed_model_id=mod, concepts_by_slot=other_map,
                )

        cfg = consensus_config_for_preset("silver_5x2")
        report = compute_panel_consensus(db, profile, config=cfg)  # type: ignore[arg-type]
        by_asset = {c.asset_id: c for c in report.cells if c.concept_id == "arabesque"}

        assert by_asset[asset_ids[0]].consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert by_asset[asset_ids[1]].consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert by_asset[asset_ids[2]].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "LOW_WITHIN_FAMILY_MODAL_SHARE" in by_asset[asset_ids[2]].conflict_flags
        assert by_asset[asset_ids[3]].consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert by_asset[asset_ids[3]].consensus_relevance == "IRRELEVANT"

        cross = report.cross_family_metrics
        assert cross["family_count"] == 3
        assert len(cross["cohens_kappa_pairwise"]) == 3
        assert cross["exact_modal_match_rate"] == pytest.approx(1.0, abs=1e-9)
        assert cross["krippendorff_alpha_nominal"] == pytest.approx(1.0, abs=1e-9)
        assert cross["krippendorff_alpha_ordinal"] == pytest.approx(1.0, abs=1e-9)
        assert cross["pabak"] == pytest.approx(1.0, abs=1e-9)


def test_fail_rule_outcome_escalates_cell_to_pending_review(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace_with_images(tmp_path, 2)
    with closing(db):  # type: ignore[arg-type]
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_fail_rule", cell_size=128  # type: ignore[arg-type]
        )
        prompt = render_blind_prompt(db, ws, profile, sheet.sheet_id)  # type: ignore[arg-type]
        slot_by_asset = {t.asset_id: t.slot_id for t in sheet.tiles}

        agree_map = {
            slot_by_asset[asset_ids[0]]: {"arabesque": "present_strict"},
            slot_by_asset[asset_ids[1]]: {"arabesque": "present_strict"},
        }
        _submit_sheet_session(
            db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids, provider_family="openai_chatgpt",
            observed_model_id="gpt-fail-test", concepts_by_slot=agree_map,
        )
        _submit_sheet_session(
            db, ws, profile, sheet_id=sheet.sheet_id, prompt_sha256=prompt.prompt_sha256,
            slot_ids=prompt.slot_ids, provider_family="google_gemini",
            observed_model_id="gemini-fail-test", concepts_by_slot=agree_map,
        )

        with db:  # type: ignore[attr-defined]
            db.execute(  # type: ignore[attr-defined]
                """
                INSERT INTO rule_evaluations (
                    evaluation_id, asset_id, concept_id, rule_outcome,
                    triggered_checks_json, advisory_flags_json, created_at
                ) VALUES
                    ('rev_fail_1', ?, 'arabesque', 'FAIL', '["custom_fail_rule"]', '[]', '2026-12-05T00:00:00Z'),
                    ('rev_pass_2', ?, 'arabesque', 'PASS', '["custom_pass_rule"]', '[]', '2026-12-05T00:00:00Z')
                """,
                (asset_ids[0], asset_ids[1]),
            )

        report = compute_panel_consensus(db, profile, config=ConsensusConfig())  # type: ignore[arg-type]
        by_asset = {c.asset_id: c for c in report.cells if c.concept_id == "arabesque"}

        c_fail = by_asset[asset_ids[0]]
        assert c_fail.consensus_status == "ESCALATED_PENDING_REVIEW"
        assert c_fail.consensus_relevance == "UNKNOWN"
        assert c_fail.consensus_vote == "uncertain"
        assert "FAIL" in c_fail.conflict_flags

        c_pass = by_asset[asset_ids[1]]
        assert c_pass.consensus_status == "AI_CONSENSUS_PROVISIONAL"
        assert c_pass.consensus_relevance == "STRICT"

