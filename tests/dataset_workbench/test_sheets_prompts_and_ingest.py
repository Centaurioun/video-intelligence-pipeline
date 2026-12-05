from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from dataset_workbench.blind_prompt import (
    BlindPromptPacket,
    PromptLeakageError,
    render_blind_prompt,
    scan_no_leakage,
)
from dataset_workbench.contact_sheet import ContactSheetRecord, build_contact_sheet
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.review_ingest import (
    ReviewImportResult,
    ReviewValidationError,
    import_review_response,
)
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _make_bordered_rgb(width: int, height: int, fill: tuple[int, int, int], border: tuple[int, int, int]) -> Image.Image:
    arr = np.full((height, width, 3), fill, dtype=np.uint8)
    arr[0:4, :, :] = border
    arr[-4:, :, :] = border
    arr[:, 0:4, :] = border
    arr[:, -4:, :] = border
    return Image.fromarray(arr, mode="RGB")


def _ingest_and_clear(
    ws: Path,
    src: Path,
    *,
    third_party_ai: bool = True,
) -> tuple[object, object, list[str]]:
    db = open_workspace_db(ws)
    profile = load_domain_profile("ballet_v2")
    ingest_folder(db, ws, src)
    asset_ids = [r[0] for r in db.execute("SELECT asset_id FROM assets ORDER BY asset_id").fetchall()]
    if third_party_ai:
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
    return db, profile, asset_ids


def _make_valid_tile(slot_id: str, *, concept_id: str = "arabesque", vote: str = "present_strict") -> dict[str, object]:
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
        "brief_visual_evidence": "synthetic clear pose",
    }


def test_eligibility_gate_grid_sizes_letterbox_badges_stripping_and_low_res(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    # Wide panoramic image (1200x300), tall portrait (300x900), standard (400x300), and <256px small (120x90)
    _make_bordered_rgb(1200, 300, (20, 140, 220), (255, 0, 0)).save(src / "01_wide_panoramic.png")
    _make_bordered_rgb(300, 900, (30, 180, 90), (0, 255, 0)).save(src / "02_tall_portrait.png")
    _make_bordered_rgb(400, 300, (200, 120, 40), (0, 0, 255)).save(src / "03_standard.png")
    _make_bordered_rgb(120, 90, (210, 60, 180), (255, 255, 0)).save(src / "04_tiny_lowres.png")
    for idx in range(5, 13):
        Image.new("RGB", (320, 280), (15 * idx, 70, 110)).save(src / f"{idx:02d}_extra.png")

    ws = tmp_path / "ws"
    with closing(open_workspace_db(ws)) as db:
        profile = load_domain_profile("ballet_v2")
        ingest_folder(db, ws, src)
        all_ids = [r[0] for r in db.execute("SELECT asset_id FROM assets ORDER BY original_filename").fetchall()]

        # Hard gate: third_party_ai_processing_eligible=False must block contact sheet creation
        with pytest.raises(ValueError, match="THIRD_PARTY_AI_ELIGIBILITY_REQUIRED"):
            build_contact_sheet(db, ws, profile, asset_ids=all_ids[:4], grid_size=4)

        for aid in all_ids:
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

        # Invalid grid size rejected
        with pytest.raises(ValueError, match="INVALID_GRID_SIZE"):
            build_contact_sheet(db, ws, profile, asset_ids=all_ids[:4], grid_size=5)  # type: ignore[arg-type]

        # Valid 4, 6, 9, 12 grids
        expected_dims = {4: (2, 2), 6: (3, 2), 9: (3, 3), 12: (4, 3)}
        for gsize, (cols, rows) in expected_dims.items():
            sheet = build_contact_sheet(
                db,
                ws,
                profile,
                asset_ids=all_ids[:gsize],
                grid_size=gsize,  # type: ignore[arg-type]
                presentation_seed=f"seed_{gsize}",
                cell_size=480,
            )
            assert isinstance(sheet, ContactSheetRecord)
            assert sheet.grid_size == gsize
            assert len(sheet.tiles) == gsize
            assert [t.slot_id for t in sheet.tiles] == [f"T{i:02d}" for i in range(1, gsize + 1)]
            sheet_path = ws / sheet.image_relpath
            assert sheet_path.exists()
            assert hashlib.sha256(sheet_path.read_bytes()).hexdigest() == sheet.sheet_sha256
            with Image.open(sheet_path) as sheet_img:
                assert sheet_img.size == (cols * 480, rows * 480)
                assert sheet_img.info == {}
                assert len(sheet_img.getexif()) == 0

        # Inspect deterministic 4-tile sheet for matte, zero cropping, badge & <256px no-upscaling flag
        sheet4 = build_contact_sheet(
            db,
            ws,
            profile,
            asset_ids=all_ids[:4],
            grid_size=4,
            presentation_seed=None,
            cell_size=480,
        )
        lowres_id = all_ids[3]
        tile_by_asset = {t.asset_id: t for t in sheet4.tiles}
        assert tile_by_asset[lowres_id].low_source_resolution is True
        assert "LOW_SOURCE_RESOLUTION" in tile_by_asset[lowres_id].flags
        assert tile_by_asset[all_ids[0]].low_source_resolution is False

        # DB row reflects low_source_resolution=1 only for tiny image
        db_tiles = db.execute(
            "SELECT asset_id, low_source_resolution FROM contact_sheet_tiles WHERE sheet_id = ?",
            (sheet4.sheet_id,),
        ).fetchall()
        assert dict(db_tiles)[lowres_id] == 1
        assert dict(db_tiles)[all_ids[0]] == 0

        # Verify neutral #808080 matte, non-cropped wide image borders, and un-upscaled tiny image in cell T04 (bottom-right)
        arr = np.asarray(Image.open(ws / sheet4.image_relpath), dtype=np.uint8)
        # Bottom-right cell is (x: 480..960, y: 480..960) containing 120x90 tiny image centered on #808080 matte
        br_cell = arr[480:960, 480:960]
        # Outer matte pixels (away from badge at top-left and away from centered 120x90 image) must be (128, 128, 128)
        assert tuple(br_cell[460, 460].tolist()) == (128, 128, 128)
        # Count non-matte pixels inside the lower image area of br_cell (y >= 40) -> exact 120x90 = 10,800 pixels (not upscaled!)
        image_region = br_cell[40:, :]
        non_matte_mask = np.any(image_region != 128, axis=2)
        assert int(non_matte_mask.sum()) == 120 * 90

        # Top-left cell (T01) has wide 1200x300 panoramic image scaled to width 480 (or <=480), height ~120, zero red border cropped
        tl_cell = arr[0:480, 0:480]
        # Top-left corner badge area must not be uniform #808080 (badge T01 was drawn via PIL.ImageDraw)
        assert np.any(tl_cell[4:32, 4:60] != 128)
        # Red border from panoramic image must remain visible on both left and right edges (zero horizontal crop)
        red_mask = (tl_cell[:, :, 0] > 200) & (tl_cell[:, :, 1] < 50) & (tl_cell[:, :, 2] < 50)
        assert red_mask[:, :10].any() and red_mask[:, -10:].any()


def test_blind_prompt_zero_leakage_still_concepts_only_and_pinned_digests(tmp_path: Path) -> None:
    src = tmp_path / "secret_studio_folder"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (400, 300), (30 * i, 80, 120)).save(src / f"leaked_arabesque_name_{i}.png")
    ws = tmp_path / "ws_prompt"
    db, profile, asset_ids = _ingest_and_clear(ws, src, third_party_ai=True)
    with closing(db):
        sheet = build_contact_sheet(db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="s_blind")
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id, target_hint="openai_chatgpt")
        assert isinstance(pkt, BlindPromptPacket)
        assert pkt.sheet_id == sheet.sheet_id
        assert pkt.profile_sha256 == profile.profile_sha256
        assert pkt.sheet_sha256 == sheet.sheet_sha256
        assert len(pkt.prompt_sha256) == 64

        # Zero leakage of filenames, source folder, asset_id, source_id, group_id, performer_group_id, session_id
        row = db.execute(
            "SELECT asset_id, source_id, group_id, performer_group_id, session_id FROM assets LIMIT 1"
        ).fetchone()
        for forbidden in (
            "leaked_arabesque_name",
            "secret_studio_folder",
            "manual_local",
            *row,
        ):
            assert forbidden not in pkt.prompt_text

        # Only still_frame_sufficient=True concepts allowed; FT2_DYNAMIC_VIDEO concepts excluded
        assert set(pkt.allowed_concept_ids) == set(profile.still_frame_concepts())
        assert "passe" not in pkt.allowed_concept_ids
        assert "pirouette" not in pkt.allowed_concept_ids
        assert "arabesque" in pkt.allowed_concept_ids
        assert "studio_de_danse" in pkt.allowed_concept_ids

        # Pinned identifiers and all slots present in prompt_text
        for token in (
            sheet.sheet_id,
            profile.profile_sha256,
            sheet.sheet_sha256,
            pkt.prompt_sha256,
            "T01",
            "T02",
            "T03",
            "T04",
        ):
            assert token in pkt.prompt_text

        # Saved prompt markdown file exists and DB prompt_sha256 updated
        assert (ws / pkt.prompt_relpath).exists()
        db_prompt_sha = db.execute(
            "SELECT prompt_sha256 FROM contact_sheets WHERE sheet_id = ?",
            (sheet.sheet_id,),
        ).fetchone()[0]
        assert db_prompt_sha == pkt.prompt_sha256


def test_review_ingest_strict_validation_and_partial_recovery(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (360, 360), (40 * i, 90, 140)).save(src / f"tile_{i}.png")
    ws = tmp_path / "ws_ingest"
    db, profile, asset_ids = _ingest_and_clear(ws, src, third_party_ai=True)
    with closing(db):
        sheet = build_contact_sheet(db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_r")
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)

        def _base_payload(tiles: list[dict[str, object]], **overrides: object) -> dict[str, object]:
            doc: dict[str, object] = {
                "schema_version": "ft1_silver_panel_response.v1",
                "sheet_id": sheet.sheet_id,
                "profile_sha256": profile.profile_sha256,
                "prompt_sha256": pkt.prompt_sha256,
                "provider_family": "openai_chatgpt",
                "observed_model_id": "gpt-test-1",
                "tiles": tiles,
            }
            doc.update(overrides)
            return doc

        # 1. Duplicate JSON keys rejected
        dup_key_raw = (
            '{"schema_version":"ft1_silver_panel_response.v1","sheet_id":"'
            + sheet.sheet_id
            + '","sheet_id":"'
            + sheet.sheet_id
            + '","profile_sha256":"'
            + profile.profile_sha256
            + '","prompt_sha256":"'
            + pkt.prompt_sha256
            + '","provider_family":"openai_chatgpt","observed_model_id":"gpt-test","tiles":[]}'
        )
        with pytest.raises(ReviewValidationError, match="DUPLICATE_JSON_KEY"):
            import_review_response(
                db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=dup_key_raw
            )

        # 2. NaN / Infinity rejected
        nan_raw = json.dumps(_base_payload([_make_valid_tile("T01")])).replace('"synthetic clear pose"', "NaN")
        with pytest.raises(ReviewValidationError, match="NON_FINITE_JSON"):
            import_review_response(
                db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=nan_raw
            )
        inf_raw = json.dumps(_base_payload([_make_valid_tile("T01")])).replace('"synthetic clear pose"', "Infinity")
        with pytest.raises(ReviewValidationError, match="NON_FINITE_JSON"):
            import_review_response(
                db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=inf_raw
            )

        # 3. Mismatched sheet_id and profile_sha256 rejected
        with pytest.raises(ReviewValidationError, match="SHEET_ID_MISMATCH"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([_make_valid_tile("T01")], sheet_id="sht_wrong")),
            )
        with pytest.raises(ReviewValidationError, match="PROFILE_SHA256_MISMATCH"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([_make_valid_tile("T01")], profile_sha256="0" * 64)),
            )

        # 4. Hallucinated slot_id T05 on 4-tile sheet rejected
        with pytest.raises(ReviewValidationError, match="HALLUCINATED_SLOT_ID"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([_make_valid_tile("T05")])),
            )

        # 5. Duplicate slot_id T01 rejected
        with pytest.raises(ReviewValidationError, match="DUPLICATE_SLOT_ID"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([_make_valid_tile("T01"), _make_valid_tile("T01")])),
            )

        # 6. FT2 dynamic video concept ("passe") rejected inside concepts
        with pytest.raises(ReviewValidationError, match="DYNAMIC_CONCEPT_FORBIDDEN"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([_make_valid_tile("T01", concept_id="passe", vote="present_strict")])),
            )

        # 7. image_observed=False with "absent" rejected, and clear_full_body contradiction rejected
        bad_unobserved = _make_valid_tile("T01", concept_id="arabesque", vote="absent")
        bad_unobserved["image_observed"] = False
        bad_unobserved["visibility_flags"] = []
        with pytest.raises(ReviewValidationError, match="UNOBSERVED_IMAGE_VOTE_FORBIDDEN"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([bad_unobserved])),
            )
        bad_vis_contradiction = _make_valid_tile("T01", concept_id="arabesque", vote="not_observed")
        bad_vis_contradiction["image_observed"] = False
        with pytest.raises(ReviewValidationError, match="SCHEMA_VISIBILITY_CONTRADICTION"):
            import_review_response(
                db,
                ws,
                profile,
                sheet_id=sheet.sheet_id,
                provider_family="openai_chatgpt",
                raw_text=json.dumps(_base_payload([bad_vis_contradiction])),
            )

        # 8. Partial recovery with markdown ```json fence stripping commits valid tiles & marks invalid/omitted UNJUDGED
        partial_tiles = [
            _make_valid_tile("T01", concept_id="arabesque", vote="present_strict"),
            _make_valid_tile("T02", concept_id="arabesque", vote="absent"),
            _make_valid_tile("T03", concept_id="passe", vote="present_strict"),  # invalid FT2 concept
            # T04 omitted
        ]
        fenced_partial = "Here is the JSON result:\n```json\n" + json.dumps(_base_payload(partial_tiles)) + "\n```\n"
        partial_res = import_review_response(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            provider_family="openai_chatgpt",
            raw_text=fenced_partial,
            allow_partial_recovery=True,
        )
        assert isinstance(partial_res, ReviewImportResult)
        assert partial_res.import_status == "PARTIAL_RECOVERED"
        assert partial_res.committed_tiles == ("T01", "T02")
        assert set(partial_res.rejected_tiles) == {"T03", "T04"}
        assert len(partial_res.errors) >= 1
        raw_file = ws / partial_res.raw_response_relpath
        assert raw_file.exists()
        assert raw_file.read_bytes() == fenced_partial.encode("utf-8")
        assert hashlib.sha256(raw_file.read_bytes()).hexdigest() == partial_res.raw_response_sha256

        obs_rows = db.execute(
            "SELECT slot_id, status FROM ai_tile_observations WHERE session_id = ? ORDER BY slot_id",
            (partial_res.session_id,),
        ).fetchall()
        assert obs_rows == [
            ("T01", "COMMITTED"),
            ("T02", "COMMITTED"),
            ("T03", "UNJUDGED"),
            ("T04", "UNJUDGED"),
        ]

        # 9. Valid full fenced JSON import commits all 4 tiles cleanly
        full_tiles = [_make_valid_tile(f"T0{i}", concept_id="arabesque", vote="present_strict" if i == 1 else "absent") for i in range(1, 5)]
        fenced_full = "```json\n" + json.dumps(_base_payload(full_tiles, provider_family="google_gemini", observed_model_id="gemini-test-1")) + "\n```"
        full_res = import_review_response(
            db,
            ws,
            profile,
            sheet_id=sheet.sheet_id,
            provider_family="google_gemini",
            raw_text=fenced_full,
        )
        assert full_res.import_status == "COMMITTED"
        assert full_res.committed_tiles == ("T01", "T02", "T03", "T04")
        assert full_res.rejected_tiles == ()
        assert full_res.errors == ()
        sess_row = db.execute(
            "SELECT provider_family, observed_model_id, is_ai_silver, import_status FROM ai_review_sessions WHERE session_id = ?",
            (full_res.session_id,),
        ).fetchone()
        assert sess_row == ("google_gemini", "gemini-test-1", 1, "COMMITTED")


def test_blind_prompt_allows_common_vocabulary_filenames_and_blocks_real_leaks(tmp_path: Path) -> None:
    src = tmp_path / "ballet" / "inputs"
    src.mkdir(parents=True)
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

        sheet = build_contact_sheet(
            db, ws, profile, asset_ids=asset_ids[:4], grid_size=4, presentation_seed="vocab_seed"
        )
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id, target_hint="openai_chatgpt")
        assert isinstance(pkt, BlindPromptPacket)
        for full_name in common_names:
            assert full_name not in pkt.prompt_text
        assert "secret_dancer_01" not in pkt.prompt_text

        # Target hints matching asset stems or secret stems must still fail closed
        for leaky_hint in ("pose", "ballet", "pose.jpg", "secret_dancer_01"):
            with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
                render_blind_prompt(db, ws, profile, sheet.sheet_id, target_hint=leaky_hint)

        # Direct scan_no_leakage remains strict for direct callers
        with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
            scan_no_leakage({"text": "pose"}, forbidden_values=["pose"])
        with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
            scan_no_leakage({"text": "pose.jpg"}, forbidden_values=["pose.jpg"])

