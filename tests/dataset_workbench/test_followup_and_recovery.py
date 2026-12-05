from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path

import sqlite3

from PIL import Image
import pytest

from dataset_workbench.blind_prompt import PromptLeakageError, render_blind_prompt
from dataset_workbench.contact_sheet import (
    ContactSheetRecord,
    build_contact_sheet,
    build_session_permuted_sheets,
)
from dataset_workbench.followup import (
    FOLLOWUP_RESPONSE_SCHEMA_VERSION,
    FullResFollowupPacket,
    export_blind_fullres_followup,
)
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.review_ingest import (
    ReviewImportResult,
    ReviewValidationError,
    import_followup_review_response,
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


def test_followup_allows_common_vocabulary_filenames_and_blocks_real_leaks(tmp_path: Path) -> None:
    src = tmp_path / "src_vocab"
    src.mkdir()
    common_names = [
        "pose.jpg",
        "ballet.png",
        "stage.jpg",
        "feet.png",
        "frame.jpg",
        "none.png",
        "secret_dancer_01.jpg",
    ]
    for idx, fname in enumerate(common_names):
        img = Image.new("RGB", (360, 320), (20 * idx + 15, 90, 150))
        fmt = "JPEG" if fname.endswith(".jpg") else "PNG"
        img.save(src / fname, format=fmt)

    ws = tmp_path / "ballet"
    with closing(open_workspace_db(ws)) as db:
        profile = load_domain_profile("ballet_v2")
        ingest_folder(db, ws, src, default_source_domain="ballet")
        asset_ids = [
            str(r[0])
            for r in db.execute("SELECT asset_id FROM assets ORDER BY original_filename ASC").fetchall()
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
                license_or_grant_ref="owner_eval_01",
            )

        pkt = export_blind_fullres_followup(
            db, ws, profile, asset_ids[0], target_hint="google_gemini"
        )
        assert isinstance(pkt, FullResFollowupPacket)
        assert (ws / pkt.prompt_relpath).exists()
        for full_name in common_names:
            assert full_name not in pkt.prompt_text
        assert "secret_dancer_01" not in pkt.prompt_text

        for leaky_hint in ("pose", "ballet", "pose.jpg", "secret_dancer_01"):
            with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
                export_blind_fullres_followup(
                    db, ws, profile, asset_ids[0], target_hint=leaky_hint
                )


def test_followup_roundtrip_import_validation_migration_and_zero_orphan_raw_files(
    tmp_path: Path,
) -> None:
    ws, db, profile, asset_ids = _setup_workspace(tmp_path, count=4)
    target_aid = asset_ids[0]
    with closing(db):
        pkt = export_blind_fullres_followup(
            db, ws, profile, target_aid, target_hint="openai_chatgpt"
        )
        assert pkt.prompt_relpath.endswith(f"{pkt.followup_id}.prompt.md")
        assert (ws / pkt.prompt_relpath).exists()
        fup_row = db.execute(
            "SELECT asset_id, image_sha256, prompt_sha256, prompt_relpath FROM followup_packets WHERE followup_id = ?",
            (pkt.followup_id,),
        ).fetchone()
        assert fup_row == (target_aid, pkt.image_sha256, pkt.prompt_sha256, pkt.prompt_relpath)

        base_doc = {
            "schema_version": FOLLOWUP_RESPONSE_SCHEMA_VERSION,
            "followup_id": pkt.followup_id,
            "profile_sha256": profile.profile_sha256,
            "prompt_sha256": pkt.prompt_sha256,
            "image_sha256": pkt.image_sha256,
            "provider_family": "openai_chatgpt",
            "observed_model_id": "gpt-fullres-1",
            "image_observed": True,
            "camera_angle": "profile_90",
            "visibility_flags": ["clear_full_body"],
            "anatomical_observations": {
                "weight_bearing_state": "single_leg_supported",
                "working_leg_knee_state": "visibly_straight",
            },
            "concepts": {"arabesque": "present_strict"},
            "abstention_reason": "NONE",
            "brief_visual_evidence": "Clear fullres arabesque line",
        }

        raw_dir = ws / "reviews" / "raw"
        # Rejected follow-up imports must not leave orphan .raw.txt files
        with pytest.raises(ReviewValidationError, match="IMAGE_SHA256_MISMATCH"):
            import_followup_review_response(
                db,
                ws,
                profile,
                followup_id=pkt.followup_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps({**base_doc, "image_sha256": "0" * 64}),
            )
        with pytest.raises(ReviewValidationError, match="DYNAMIC_CONCEPT_FORBIDDEN"):
            import_followup_review_response(
                db,
                ws,
                profile,
                followup_id=pkt.followup_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps({**base_doc, "concepts": {"passe": "present_strict"}}),
            )
        with pytest.raises(ReviewValidationError, match="UNOBSERVED_IMAGE_VOTE_FORBIDDEN"):
            import_followup_review_response(
                db,
                ws,
                profile,
                followup_id=pkt.followup_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(
                    {
                        **base_doc,
                        "image_observed": False,
                        "visibility_flags": [],
                        "concepts": {"arabesque": "absent"},
                    }
                ),
            )
        with pytest.raises(ReviewValidationError, match="UNKNOWN_FOLLOWUP_ID"):
            import_followup_review_response(
                db,
                ws,
                profile,
                followup_id="fup_missing",
                provider_family="openai_chatgpt",
                raw_text=json.dumps(base_doc),
            )
        assert not raw_dir.exists() or list(raw_dir.glob("*.raw.txt")) == []

        # Also verify rejected contact-sheet import leaves zero orphan .raw.txt files
        sheet = build_contact_sheet(db, ws, profile, asset_ids=asset_ids, grid_size=4)
        sheet_pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        with pytest.raises(ReviewValidationError, match="SHEET_ID_MISMATCH"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(
                    {
                        "schema_version": "ft1_silver_panel_response.v1",
                        "sheet_id": "sht_wrong",
                        "profile_sha256": profile.profile_sha256,
                        "prompt_sha256": sheet_pkt.prompt_sha256,
                        "provider_family": "openai_chatgpt",
                        "observed_model_id": "gpt-1",
                        "tiles": [],
                    }
                ),
            )
        assert not raw_dir.exists() or list(raw_dir.glob("*.raw.txt")) == []

        # Valid fenced single-image follow-up import persists cleanly
        fenced = "```json\n" + json.dumps(base_doc, indent=2) + "\n```"
        res = import_followup_review_response(
            db,
            ws,
            profile,
            followup_id=pkt.followup_id,
            provider_family="openai_chatgpt",
            raw_text=fenced,
        )
        assert isinstance(res, ReviewImportResult)
        assert res.followup_id == pkt.followup_id
        assert res.import_status == "COMMITTED"
        assert res.committed_tiles == ("FULLRES",)
        assert res.rejected_tiles == ()
        assert (ws / res.raw_response_relpath).exists()

        sess_row = db.execute(
            "SELECT sheet_id, followup_id, sheet_sha256, import_status FROM ai_review_sessions WHERE session_id = ?",
            (res.session_id,),
        ).fetchone()
        assert sess_row == (None, pkt.followup_id, pkt.image_sha256, "COMMITTED")

        obs_row = db.execute(
            "SELECT sheet_id, slot_id, asset_id, status FROM ai_tile_observations WHERE session_id = ?",
            (res.session_id,),
        ).fetchone()
        assert obs_row == (pkt.followup_id, "FULLRES", target_aid, "COMMITTED")

    # Legacy DB migration test: old ai_review_sessions (sheet_id NOT NULL, no followup_id)
    legacy_ws = tmp_path / "ws_legacy"
    legacy_ws.mkdir(parents=True)
    legacy_db_path = legacy_ws / "workbench.sqlite"
    with closing(sqlite3.connect(str(legacy_db_path))) as legacy_conn:
        legacy_conn.execute("PRAGMA foreign_keys=ON")
        legacy_conn.executescript(
            """
            CREATE TABLE assets (
                asset_id TEXT PRIMARY KEY,
                original_sha256 TEXT NOT NULL UNIQUE,
                canonical_pixel_sha256 TEXT,
                original_relpath_vault TEXT NOT NULL,
                thumb_relpath TEXT,
                original_filename TEXT NOT NULL,
                source_domain TEXT NOT NULL DEFAULT 'manual_local',
                source_id TEXT NOT NULL,
                source_revision_sha256 TEXT NOT NULL,
                group_id TEXT NOT NULL,
                performer_group_id TEXT NOT NULL,
                session_id TEXT NOT NULL,
                derived_from_asset_id TEXT,
                dup_cluster_id TEXT,
                dhash_hex TEXT,
                phash_hex TEXT,
                ahash_hex TEXT,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                mime_type TEXT,
                has_burned_in_text_overlay INTEGER NOT NULL DEFAULT 0,
                metadata_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            CREATE TABLE contact_sheets (
                sheet_id TEXT PRIMARY KEY,
                profile_id TEXT NOT NULL,
                profile_sha256 TEXT NOT NULL,
                grid_size INTEGER NOT NULL,
                presentation_seed TEXT,
                session_variant_id TEXT,
                image_relpath TEXT NOT NULL,
                sheet_sha256 TEXT NOT NULL,
                prompt_sha256 TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE ai_review_sessions (
                session_id TEXT PRIMARY KEY,
                sheet_id TEXT NOT NULL REFERENCES contact_sheets(sheet_id) ON DELETE CASCADE,
                provider_family TEXT NOT NULL,
                observed_model_id TEXT NOT NULL DEFAULT 'NOT_OBSERVED',
                profile_sha256 TEXT NOT NULL,
                prompt_sha256 TEXT NOT NULL,
                sheet_sha256 TEXT NOT NULL,
                raw_response_relpath TEXT NOT NULL,
                raw_response_sha256 TEXT NOT NULL,
                execution_mode TEXT NOT NULL DEFAULT 'MANUAL_WEB_UI_EXPORT_IMPORT',
                import_status TEXT NOT NULL,
                is_ai_silver INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );
            CREATE TABLE ai_tile_observations (
                observation_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL REFERENCES ai_review_sessions(session_id) ON DELETE CASCADE,
                sheet_id TEXT NOT NULL,
                slot_id TEXT NOT NULL,
                asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
                image_observed INTEGER NOT NULL,
                camera_angle TEXT,
                visibility_flags_json TEXT NOT NULL DEFAULT '[]',
                anatomical_observations_json TEXT NOT NULL DEFAULT '{}',
                concepts_json TEXT NOT NULL DEFAULT '{}',
                abstention_reason TEXT NOT NULL DEFAULT 'NONE',
                brief_visual_evidence TEXT,
                status TEXT NOT NULL DEFAULT 'COMMITTED',
                raw_tile_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
            """
        )
        with legacy_conn:
            legacy_conn.execute(
                "INSERT INTO assets (asset_id, original_sha256, original_relpath_vault, original_filename, source_domain, source_id, source_revision_sha256, group_id, performer_group_id, session_id, width, height, created_at) VALUES ('ast_leg', 'sha_leg', 'vault/a.png', 'a.png', 'manual_local', 'src_1', 'sha_leg', 'grp_1', 'pgrp_1', 'sess_1', 300, 300, '2026-12-05T00:00:00Z')"
            )
            legacy_conn.execute(
                "INSERT INTO contact_sheets VALUES ('sht_leg', 'ballet_v2', 'psha', 4, NULL, NULL, 'cache/s.png', 'ssha', 'prsha', '2026-12-05T00:00:00Z')"
            )
            legacy_conn.execute(
                "INSERT INTO ai_review_sessions VALUES ('rev_leg', 'sht_leg', 'openai_chatgpt', 'gpt', 'psha', 'prsha', 'ssha', 'reviews/raw/rev_leg.raw.txt', 'rsha', 'MANUAL_WEB_UI_EXPORT_IMPORT', 'COMMITTED', 1, '2026-12-05T00:00:00Z')"
            )
            legacy_conn.execute(
                "INSERT INTO ai_tile_observations VALUES ('obs_leg', 'rev_leg', 'sht_leg', 'T01', 'ast_leg', 1, 'profile_90', '[]', '{}', '{}', 'NONE', '', 'COMMITTED', '{}', '2026-12-05T00:00:00Z')"
            )

    with closing(open_workspace_db(legacy_ws)) as migrated:
        # Existing rows preserved
        assert migrated.execute(
            "SELECT session_id, sheet_id, followup_id FROM ai_review_sessions WHERE session_id = 'rev_leg'"
        ).fetchone() == ("rev_leg", "sht_leg", None)
        assert migrated.execute(
            "SELECT observation_id FROM ai_tile_observations WHERE session_id = 'rev_leg'"
        ).fetchone() == ("obs_leg",)
        # New follow-up session with sheet_id=NULL works
        with migrated:
            migrated.execute(
                "INSERT INTO followup_packets VALUES ('fup_leg', 'ast_leg', 'ballet_v2', 'psha', 'exports/f.png', 'isha', 'exports/f.prompt.md', 'prsha', 'generic_vlm', '2026-12-05T00:00:00Z')"
            )
            migrated.execute(
                "INSERT INTO ai_review_sessions (session_id, sheet_id, followup_id, provider_family, observed_model_id, profile_sha256, prompt_sha256, sheet_sha256, raw_response_relpath, raw_response_sha256, execution_mode, import_status, is_ai_silver, created_at) VALUES ('rev_fup', NULL, 'fup_leg', 'openai_chatgpt', 'gpt', 'psha', 'prsha', 'isha', 'reviews/raw/rev_fup.raw.txt', 'rsha2', 'MANUAL_WEB_UI_FOLLOWUP_IMPORT', 'COMMITTED', 1, '2026-12-05T00:00:00Z')"
            )
        # Re-opening migrated DB is idempotent
    with closing(open_workspace_db(legacy_ws)) as reopened:
        assert reopened.execute("SELECT COUNT(*) FROM ai_review_sessions").fetchone()[0] == 2

