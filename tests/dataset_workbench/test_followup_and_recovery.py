from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path

from PIL import Image
import pytest

from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.contact_sheet import (
    ContactSheetRecord,
    build_contact_sheet,
    build_session_permuted_sheets,
)
from dataset_workbench.followup import (
    FullResFollowupPacket,
    export_blind_fullres_followup,
)
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.review_ingest import (
    ReviewImportResult,
    import_review_response,
)
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _setup_workspace(
    tmp_path: Path,
    *,
    count: int = 6,
    with_exif: bool = False,
    clear_ai: bool = True,
) -> tuple[Path, object, object, list[str]]:
    src = tmp_path / "source_ballet_club"
    src.mkdir()
    for i in range(count):
        img = Image.new("RGB", (480 + i * 10, 360 + i * 5), (30 * i + 10, 80, 140))
        out_path = src / f"secret_arabesque_frame_{i:02d}.jpg"
        if with_exif:
            exif = img.getexif()
            exif[270] = f"secret_caption_arabesque_{i}"
            exif[315] = "secret_photographer_name"
            img.save(out_path, format="JPEG", exif=exif)
        else:
            img.save(out_path, format="JPEG")

    ws = tmp_path / "ws_followup"
    db = open_workspace_db(ws)
    profile = load_domain_profile("ballet_v2")
    ingest_folder(db, ws, src)
    asset_ids = [
        str(r[0])
        for r in db.execute("SELECT asset_id FROM assets ORDER BY original_filename ASC").fetchall()
    ]
    if clear_ai:
        for aid in asset_ids:
            update_asset_rights(
                db,
                aid,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=True,
                training_eligible=False,
                minors_excluded=True,
                license_or_grant_ref="owner_eval_01",
            )
    return ws, db, profile, asset_ids


def _make_tile(slot_id: str, *, concept_id: str = "arabesque", vote: str = "present_strict") -> dict[str, object]:
    return {
        "slot_id": slot_id,
        "image_observed": True,
        "camera_angle": "profile_90",
        "visibility_flags": ["clear_full_body"],
        "anatomical_observations": {
            "weight_bearing_state": "single_leg_supported",
            "working_leg_knee_state": "visibly_straight",
        },
        "concepts": {concept_id: vote},
        "abstention_reason": "NONE",
        "brief_visual_evidence": "synthetic pose visual note",
    }


def test_build_session_permuted_sheets_deterministic_distinct_orders(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, count=6)
    with closing(db):
        sheets = build_session_permuted_sheets(
            db,
            ws,
            profile,
            batch_asset_ids=asset_ids,
            grid_size=6,
            session_ids=("sess_chatgpt_01", "sess_chatgpt_02"),
            cell_size=320,
        )
        assert len(sheets) == 2
        assert all(isinstance(s, ContactSheetRecord) for s in sheets)

        s1, s2 = sheets
        assert s1.session_variant_id == "sess_chatgpt_01"
        assert s2.session_variant_id == "sess_chatgpt_02"
        assert [t.slot_id for t in s1.tiles] == [f"T{i:02d}" for i in range(1, 7)]
        assert [t.slot_id for t in s2.tiles] == [f"T{i:02d}" for i in range(1, 7)]

        order1 = [t.asset_id for t in s1.tiles]
        order2 = [t.asset_id for t in s2.tiles]
        assert set(order1) == set(asset_ids)
        assert set(order2) == set(asset_ids)
        assert order1 != order2

        # Deterministic repeat with the same batch + session_ids yields identical orders and sheet IDs
        sheets_repeat = build_session_permuted_sheets(
            db,
            ws,
            profile,
            batch_asset_ids=asset_ids,
            grid_size=6,
            session_ids=("sess_chatgpt_01", "sess_chatgpt_02"),
            cell_size=320,
        )
        assert [t.asset_id for t in sheets_repeat[0].tiles] == order1
        assert [t.asset_id for t in sheets_repeat[1].tiles] == order2
        assert sheets_repeat[0].sheet_id == s1.sheet_id
        assert sheets_repeat[1].sheet_id == s2.sheet_id

        with pytest.raises(ValueError, match="EMPTY_SESSION_IDS"):
            build_session_permuted_sheets(
                db, ws, profile, batch_asset_ids=asset_ids, grid_size=6, session_ids=()
            )
        with pytest.raises(ValueError, match="DUPLICATE_SESSION_ID"):
            build_session_permuted_sheets(
                db, ws, profile, batch_asset_ids=asset_ids, grid_size=6, session_ids=("dup", "dup")
            )


def test_partial_recovery_5_valid_plus_1_passe_preserves_raw_and_marks_unjudged(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, count=6)
    with closing(db):
        sheet = build_contact_sheet(
            db,
            ws,
            profile,
            asset_ids=asset_ids,
            grid_size=6,
            presentation_seed="partial_seed",
            cell_size=320,
        )
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id, target_hint="openai_chatgpt")

        tiles = [
            _make_tile("T01", concept_id="arabesque", vote="present_strict"),
            _make_tile("T02", concept_id="arabesque", vote="absent"),
            _make_tile("T03", concept_id="tendu", vote="present_broad_only"),
            _make_tile("T04", concept_id="plie", vote="absent"),
            _make_tile("T05", concept_id="retire", vote="uncertain"),
            _make_tile("T06", concept_id="passe", vote="present_strict"),  # invalid FT2 concept
        ]
        payload = {
            "schema_version": "ft1_silver_panel_response.v1",
            "sheet_id": sheet.sheet_id,
            "profile_sha256": profile.profile_sha256,
            "prompt_sha256": pkt.prompt_sha256,
            "provider_family": "openai_chatgpt",
            "observed_model_id": "gpt-test-partial",
            "tiles": tiles,
        }
        fenced_reply = "\ufeffHere is the parsed review:\n```json\n" + json.dumps(payload, indent=2) + "\n```\nThanks!"

        res = import_review_response(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            provider_family="openai_chatgpt",
            raw_text=fenced_reply,
            allow_partial_recovery=True,
        )
        assert isinstance(res, ReviewImportResult)
        assert res.import_status == "PARTIAL_RECOVERED"
        assert res.committed_tiles == ("T01", "T02", "T03", "T04", "T05")
        assert res.rejected_tiles == ("T06",)
        assert len(res.errors) == 1
        assert "DYNAMIC_CONCEPT_FORBIDDEN" in res.errors[0]

        raw_abs = ws / res.raw_response_relpath
        assert raw_abs.exists()
        assert raw_abs.read_bytes() == fenced_reply.encode("utf-8")
        assert hashlib.sha256(raw_abs.read_bytes()).hexdigest() == res.raw_response_sha256

        obs_rows = db.execute(
            """
            SELECT slot_id, status, abstention_reason, image_observed
            FROM ai_tile_observations
            WHERE session_id = ?
            ORDER BY slot_id ASC
            """,
            (res.session_id,),
        ).fetchall()
        assert obs_rows == [
            ("T01", "COMMITTED", "NONE", 1),
            ("T02", "COMMITTED", "NONE", 1),
            ("T03", "COMMITTED", "NONE", 1),
            ("T04", "COMMITTED", "NONE", 1),
            ("T05", "COMMITTED", "NONE", 1),
            ("T06", "UNJUDGED", "UNJUDGED", 0),
        ]

        # Edge case: duplicate slot_id under allow_partial_recovery=True keeps committed and rejected disjoint
        dup_tiles = list(tiles[:5]) + [_make_tile("T01", concept_id="arabesque", vote="absent")]
        dup_payload = dict(payload, tiles=dup_tiles)
        dup_res = import_review_response(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            provider_family="openai_chatgpt",
            raw_text=json.dumps(dup_payload),
            allow_partial_recovery=True,
        )
        assert dup_res.import_status == "PARTIAL_RECOVERED"
        assert set(dup_res.committed_tiles).isdisjoint(set(dup_res.rejected_tiles))
        assert "T01" not in dup_res.committed_tiles
        assert "T01" in dup_res.rejected_tiles
        assert "T06" in dup_res.rejected_tiles


def test_export_blind_fullres_followup_strips_exif_and_leaks_nothing(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, count=4, with_exif=True, clear_ai=False)
    target_aid = asset_ids[0]
    with closing(db):
        # Gate: third_party_ai_processing_eligible=False must block by default
        with pytest.raises(ValueError, match="THIRD_PARTY_AI_ELIGIBILITY_REQUIRED"):
            export_blind_fullres_followup(db, ws, profile, target_aid)

        for aid in asset_ids:
            update_asset_rights(
                db,
                aid,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=True,
                training_eligible=False,
                minors_excluded=True,
                license_or_grant_ref="owner_eval_01",
            )

        # Record prior AI sheet observation with distinctive rationale so we can prove zero leakage
        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="prior_s"
        )
        prompt_pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        prior_rationale = "PRIOR_AI_RATIONALE_UNIQUE_MARKER_9911"
        prior_payload = {
            "schema_version": "ft1_silver_panel_response.v1",
            "sheet_id": sheet.sheet_id,
            "profile_sha256": profile.profile_sha256,
            "prompt_sha256": prompt_pkt.prompt_sha256,
            "provider_family": "openai_chatgpt",
            "observed_model_id": "gpt-prior-vote",
            "tiles": [
                {
                    **_make_tile(t.slot_id, concept_id="arabesque", vote="present_strict"),
                    "brief_visual_evidence": prior_rationale,
                }
                for t in sheet.tiles
            ],
        }
        import_review_response(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            provider_family="openai_chatgpt",
            raw_text=json.dumps(prior_payload),
        )

        pkt = export_blind_fullres_followup(db, ws, profile, target_aid, target_hint="google_gemini")
        assert isinstance(pkt, FullResFollowupPacket)
        assert pkt.followup_id.startswith("fup_")
        assert pkt.asset_id == target_aid
        assert Path(pkt.image_relpath).name.startswith("followup_")
        assert Path(pkt.image_relpath).name.endswith(".png")
        assert len(Path(pkt.image_relpath).stem) == len("followup_") + 12

        out_img_abs = ws / pkt.image_relpath
        assert out_img_abs.exists()
        assert hashlib.sha256(out_img_abs.read_bytes()).hexdigest() == pkt.image_sha256

        # Full resolution preserved and EXIF completely stripped
        orig_w, orig_h = db.execute(
            "SELECT width, height FROM assets WHERE asset_id = ?",
            (target_aid,),
        ).fetchone()
        with Image.open(out_img_abs) as exported_img:
            assert exported_img.size == (orig_w, orig_h)
            assert exported_img.info == {}
            assert len(exported_img.getexif()) == 0

        assert len(pkt.prompt_sha256) == 64
        assert pkt.image_sha256 in pkt.prompt_text
        assert pkt.prompt_sha256 in pkt.prompt_text
        assert profile.profile_sha256 in pkt.prompt_text
        for dyn_cid in (c.concept_id for c in profile.concepts if c.concept_id not in profile.still_frame_concepts()):
            assert f"- `{dyn_cid}`" not in pkt.prompt_text

        # Zero leakage of filenames, source folders, IDs, prior AI votes, or prior rationales
        row = db.execute(
            "SELECT asset_id, source_id, group_id, performer_group_id, session_id, original_filename FROM assets WHERE asset_id = ?",
            (target_aid,),
        ).fetchone()
        prior_sess_id = db.execute(
            "SELECT session_id FROM ai_review_sessions LIMIT 1"
        ).fetchone()[0]
        for forbidden in (
            "secret_arabesque_frame",
            "source_ballet_club",
            "secret_caption_arabesque",
            "secret_photographer_name",
            prior_rationale,
            "gpt-prior-vote",
            sheet.sheet_id,
            prior_sess_id,
            *row,
        ):
            assert forbidden not in pkt.prompt_text
        assert '"arabesque": "present_strict"' not in pkt.prompt_text


def test_burned_in_text_overlay_flags_text_overlay_leakage_risk(tmp_path: Path) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, count=4)
    flagged_id = asset_ids[1]
    with closing(db):
        with db:
            db.execute(
                "UPDATE assets SET has_burned_in_text_overlay = 1 WHERE asset_id = ?",
                (flagged_id,),
            )

        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="overlay_s", cell_size=320
        )
        tile_by_asset = {t.asset_id: t for t in sheet.tiles}
        assert "TEXT_OVERLAY_LEAKAGE_RISK" in tile_by_asset[flagged_id].flags
        assert "TEXT_OVERLAY_LEAKAGE_RISK" not in tile_by_asset[asset_ids[0]].flags
        assert "TEXT_OVERLAY_LEAKAGE_RISK" in sheet.warnings

        pkt_flagged = export_blind_fullres_followup(db, ws, profile, flagged_id)
        pkt_clean = export_blind_fullres_followup(db, ws, profile, asset_ids[0])
        assert "TEXT_OVERLAY_LEAKAGE_RISK" in pkt_flagged.warnings
        assert "TEXT_OVERLAY_LEAKAGE_RISK" not in pkt_clean.warnings
