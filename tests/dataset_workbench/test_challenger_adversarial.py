from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import threading

import numpy as np
from PIL import Image
import pytest

from dataset_workbench.blind_prompt import PromptLeakageError, render_blind_prompt
from dataset_workbench.consensus import (
    ConsensusConfig,
    compute_panel_consensus,
    consensus_config_for_preset,
)
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.curation import generate_mnrl_candidates
from dataset_workbench.dedup import cluster_duplicates
from dataset_workbench.export_eg2 import export_silver_bundle
from dataset_workbench.followup import export_blind_fullres_followup
from dataset_workbench.gallery import rebuild_fts_index, search_gallery
from dataset_workbench.media_io import MediaDecodeError
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.queue import build_followup_and_audit_queue, record_human_adjudication
from dataset_workbench.review_ingest import (
    FOLLOWUP_RESPONSE_SCHEMA_VERSION,
    ReviewValidationError,
    import_followup_review_response,
    import_review_response,
)
from dataset_workbench.rules_engine import evaluate_anatomical_rules
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.server import create_workbench_server
from dataset_workbench.splitting import compute_source_aware_split
from dataset_workbench.vault import ingest_folder, update_asset_rights
from eg2_research.contracts import (
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    SplitLeakageError,
)
from eg2_research.eval_harness import (
    PredeclaredThresholds,
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)
from gate0.identity import opaque_id


def _draw_distinct_png(path: Path, seed_idx: int, size: tuple[int, int] = (320, 280)) -> None:
    rng = np.random.default_rng(1000 + seed_idx)
    w, h = size
    # Generate random coarse 8x8 blocks so 32x32 DCT pHashes are widely separated
    grid = rng.integers(0, 256, size=(8, 8, 3), dtype=np.uint8)
    arr = np.repeat(np.repeat(grid, (h + 7) // 8, axis=0), (w + 7) // 8, axis=1)[:h, :w].copy()
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr, mode="RGB").save(path, format="PNG")


def _init_db_and_profile(ws: Path):
    profile = load_domain_profile("ballet_v2")
    db = open_workspace_db(ws)
    from dataset_workbench.profiles import register_domain_profile

    register_domain_profile(db, profile)
    return db, profile


def _http_raw(
    port: int,
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        raw = resp.read()
        resp_headers = {k.lower(): v for k, v in resp.getheaders()}
        return resp.status, resp_headers, raw
    finally:
        conn.close()


def _extract_token(html_text: str) -> str:
    m = re.search(r'<meta\s+name="workbench-token"\s+content="([^"]+)"', html_text)
    assert m is not None
    return m.group(1)


# =============================================================================
# Surface 1: Vault, Media & EXIF/Unicode/Corrupt Intake
# =============================================================================


@pytest.mark.parametrize(
    ("bad_name", "payload"),
    [
        ("zero.jpg", b""),
        ("zero.png", b""),
        ("truncated.jpg", b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01"),
        ("non_image.jpg", b"<html><script>alert(1)</script></html>"),
        ("non_image.png", b"NOT_A_PNG_FILE_CONTENTS_12345"),
    ],
)
def test_surface1_corrupt_zero_byte_and_non_image_intake_fails_closed(
    tmp_path: Path, bad_name: str, payload: bytes
) -> None:
    src = tmp_path / "src_bad"
    src.mkdir()
    _draw_distinct_png(src / "00_good.png", 1)
    (src / bad_name).write_bytes(payload)

    ws = tmp_path / "ws_bad"
    with closing(open_workspace_db(ws)) as db:
        with pytest.raises(MediaDecodeError):
            ingest_folder(db, ws, src)
        assert db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM asset_rights").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM assets_fts").fetchone()[0] == 0
    vault_files = list((ws / "vault" / "originals").glob("*")) if (ws / "vault" / "originals").exists() else []
    thumb_files = list((ws / "cache" / "thumbs").glob("*")) if (ws / "cache" / "thumbs").exists() else []
    assert vault_files == []
    assert thumb_files == []


def test_surface1_symlink_escape_and_symlink_loops_handled_safely(tmp_path: Path) -> None:
    outside = tmp_path / "outside_secret.png"
    _draw_distinct_png(outside, 99)

    src = tmp_path / "src_symlinks"
    src.mkdir()
    _draw_distinct_png(src / "valid_pose.png", 2)

    # Symlink escape outside source root
    (src / "escape.png").symlink_to(outside)

    # Mutual file symlink loop inside source root
    (src / "loop_a.jpg").symlink_to(src / "loop_b.jpg")
    (src / "loop_b.jpg").symlink_to(src / "loop_a.jpg")

    # Self-referential directory symlink loop inside source root
    sub = src / "sub"
    sub.mkdir()
    (sub / "dir_loop").symlink_to(src)

    ws = tmp_path / "ws_sym"
    with closing(open_workspace_db(ws)) as db:
        report = ingest_folder(db, ws, src)
        assert report.ingested_count == 1
        # escape.png + loop_a.jpg + loop_b.jpg should all be rejected without hanging or crashing
        assert report.rejected_symlinks >= 3
        assert db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 1


def test_surface1_turkish_unicode_and_xss_filenames_search_and_blinding(tmp_path: Path) -> None:
    src = tmp_path / "src_unicode_xss"
    src.mkdir()
    xss_fname = "Balet_İleri_şık_öğrenci_<img src=x onerror=alert(1)>.png"
    xss_domain = "sahne_ışığı_<script>alert(1)</script>"
    _draw_distinct_png(src / xss_fname, 3)

    ws = tmp_path / "ws_unicode"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        report = ingest_folder(db, ws, src, default_source_domain=xss_domain)
        assert report.ingested_count == 1
        aid = report.asset_ids[0]
        rebuild_fts_index(db, profile)

        # Turkish i/I/ş/ğ/ö/ü folding should match lowercase folded queries
        for q in ("ileri", "şik", "ogrenci", "isigi"):
            page = search_gallery(db, profile, query=q)
            assert page.total_count == 1
            assert page.items[0].asset_id == aid
            assert page.items[0].original_filename == xss_fname
            assert page.items[0].source_domain == xss_domain

        # Rights gate still defaults to non-eligible
        update_asset_rights(
            db,
            aid,
            catalogue_eligible=True,
            eval_eligible=True,
            third_party_ai_processing_eligible=True,
            training_eligible=False,
            minors_excluded=True,
            license_or_grant_ref="owner_xss_unicode_test",
        )
        sheet = build_contact_sheet(db, ws, profile, asset_ids=[aid], grid_size=4)
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        assert xss_fname not in pkt.prompt_text
        assert "<img" not in pkt.prompt_text
        assert "<script>" not in pkt.prompt_text
        assert "sahne_ışığı" not in pkt.prompt_text


def test_surface1_exif_orientation_6_matches_unrotated_canonical_pixel_and_dup_cluster_and_strips_thumb(
    tmp_path: Path,
) -> None:
    # Create an asymmetric 80x40 RGB image so 90-degree rotation changes dimensions & pixels
    rng = np.random.default_rng(42)
    canonical_portrait = np.zeros((80, 40, 3), dtype=np.uint8)
    canonical_portrait[:30, :20] = [220, 40, 40]
    canonical_portrait[30:60, 20:] = [40, 200, 90]
    canonical_portrait[60:, :] = [40, 70, 230]
    canonical_portrait = np.clip(
        canonical_portrait.astype(np.int32) + rng.integers(0, 8, size=(80, 40, 3)),
        0,
        255,
    ).astype(np.uint8)

    # Rotate by 90 deg CCW (np.rot90 k=1) so EXIF Orientation=6 (90 CW = rot90 k=3) restores canonical_portrait
    pre_exif_raw = np.rot90(canonical_portrait, k=1)
    assert pre_exif_raw.shape == (40, 80, 3)

    src = tmp_path / "src_exif"
    src.mkdir()
    unrotated_path = src / "01_canonical_portrait.png"
    Image.fromarray(canonical_portrait, mode="RGB").save(unrotated_path, format="PNG")

    exif_path = src / "02_exif_orient6.png"
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation = 6 (Rotate 90 CW)
    exif[0x010E] = "LEAK_CAMERA_OWNER_TAG"
    Image.fromarray(pre_exif_raw, mode="RGB").save(exif_path, format="PNG", exif=exif.tobytes())

    ws = tmp_path / "ws_exif"
    with closing(open_workspace_db(ws)) as db:
        rep = ingest_folder(db, ws, src)
        assert rep.ingested_count == 2
        rows = db.execute(
            """
            SELECT asset_id, original_filename, canonical_pixel_sha256, dup_cluster_id,
                   width, height, thumb_relpath
            FROM assets
            ORDER BY original_filename ASC
            """
        ).fetchall()
        assert len(rows) == 2
        (_, f1, pix1, dup1, w1, h1, thumb1), (_, f2, pix2, dup2, w2, h2, thumb2) = rows
        assert (w1, h1) == (40, 80)
        assert (w2, h2) == (40, 80)
        assert pix1 == pix2
        assert dup1 is not None and dup1 == dup2

        for t_rel in (thumb1, thumb2):
            with Image.open(ws / t_rel) as t_img:
                assert t_img.size == (40, 80)
                assert t_img.info == {}
                assert len(t_img.getexif()) == 0

        # Idempotent re-import preserves exact asset count and rights
        rep2 = ingest_folder(db, ws, src)
        assert rep2.ingested_count == 0
        assert rep2.skipped_existing == 2
        assert db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 2


def test_surface1_rights_non_fabrication_gates(tmp_path: Path) -> None:
    src = tmp_path / "src_rights"
    src.mkdir()
    _draw_distinct_png(src / "sample.png", 10)
    ws = tmp_path / "ws_rights"
    with closing(open_workspace_db(ws)) as db:
        rep = ingest_folder(db, ws, src)
        aid = rep.asset_ids[0]
        # Cannot fabricate eval without minors_excluded
        with pytest.raises(ValueError, match="MINORS_EXCLUDED_REQUIRED"):
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=False, training_eligible=False,
                minors_excluded=False, license_or_grant_ref="ref1",
            )
        # Cannot fabricate third-party AI without pii_redacted
        with pytest.raises(ValueError, match="PII_REDACTED_REQUIRED"):
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=False,
                third_party_ai_processing_eligible=True, training_eligible=False,
                minors_excluded=True, license_or_grant_ref="ref1", pii_redacted=False,
            )
        # Cannot fabricate training without derived_artifact_cleared and retention_deletion_ref
        with pytest.raises(ValueError, match="DERIVED_ARTIFACT_CLEARED_REQUIRED"):
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=False, training_eligible=True,
                minors_excluded=True, license_or_grant_ref="ref1",
                derived_artifact_cleared=False, retention_deletion_ref="ret1",
            )
        with pytest.raises(ValueError, match="RETENTION_DELETION_REF_REQUIRED"):
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=False, training_eligible=True,
                minors_excluded=True, license_or_grant_ref="ref1",
                derived_artifact_cleared=True, retention_deletion_ref="   ",
            )


# =============================================================================
# Surface 2: Blind Prompts, Leakage Guard & Strict JSON / Follow-Up Ingestion
# =============================================================================


def test_surface2_blind_prompt_leakage_guard_and_common_word_filenames(tmp_path: Path) -> None:
    src = tmp_path / "src_common"
    src.mkdir()
    for idx, fname in enumerate(("pose.jpg", "ballet.png", "stage.jpg")):
        rng = np.random.default_rng(200 + idx)
        arr = rng.integers(20, 220, size=(300, 300, 3), dtype=np.uint8)
        fmt = "JPEG" if fname.endswith(".jpg") else "PNG"
        Image.fromarray(arr, mode="RGB").save(src / fname, format=fmt)

    ws = tmp_path / "ws_blind"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        assert rep.ingested_count == 3
        for aid in rep.asset_ids:
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=True, training_eligible=False,
                minors_excluded=True, license_or_grant_ref="owner_blind_test",
            )

        sheet = build_contact_sheet(db, ws, profile, asset_ids=list(rep.asset_ids), grid_size=4)

        # Common-word filenames ("pose.jpg", "ballet.png", "stage.jpg") must NOT trigger false-positive failure
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id, target_hint="openai_chatgpt")
        for secret_fname in ("pose.jpg", "ballet.png", "stage.jpg"):
            assert secret_fname not in pkt.prompt_text

        # Hostile target_hint attempting to leak asset source_id / group_id / original_filename must fail closed
        asset_row = db.execute(
            "SELECT source_id, group_id, original_filename FROM assets WHERE asset_id = ?",
            (rep.asset_ids[0],),
        ).fetchone()
        for leaked_token in asset_row:
            with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
                render_blind_prompt(
                    db, ws, profile, sheet.sheet_id, target_hint=f"hint_{leaked_token}"
                )

        # Common-word filenames also work with full-res followup export
        fup = export_blind_fullres_followup(db, ws, profile, rep.asset_ids[0], target_hint="google_gemini")
        assert "pose.jpg" not in fup.prompt_text
        for leaked_token in asset_row:
            with pytest.raises(PromptLeakageError, match="LEAKAGE_DETECTED"):
                export_blind_fullres_followup(
                    db, ws, profile, rep.asset_ids[0], target_hint=f"hint_{leaked_token}"
                )


def test_surface2_strict_json_and_followup_rejections_leave_zero_orphan_raw_files(
    tmp_path: Path,
) -> None:
    src = tmp_path / "src_json"
    src.mkdir()
    _draw_distinct_png(src / "img1.png", 11)
    _draw_distinct_png(src / "img2.png", 12)

    ws = tmp_path / "ws_json"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        for aid in rep.asset_ids:
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=True, training_eligible=False,
                minors_excluded=True, license_or_grant_ref="owner_json_test",
            )
        sheet = build_contact_sheet(db, ws, profile, asset_ids=list(rep.asset_ids), grid_size=4)
        pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
        fup = export_blind_fullres_followup(db, ws, profile, rep.asset_ids[0])

        ft2_cid = next(
            c.concept_id
            for c in profile.concepts
            if profile.concept_scopes.get(c.concept_id) == "FT2_DYNAMIC_VIDEO"
        )

        def _valid_sheet_dict() -> dict:
            return {
                "schema_version": "ft1_silver_panel_response.v1",
                "sheet_id": sheet.sheet_id,
                "profile_sha256": profile.profile_sha256,
                "prompt_sha256": pkt.prompt_sha256,
                "provider_family": "openai_chatgpt",
                "observed_model_id": "gpt-test",
                "tiles": [
                    {
                        "slot_id": t.slot_id,
                        "image_observed": True,
                        "camera_angle": "profile_90",
                        "visibility_flags": ["clear_full_body"],
                        "anatomical_observations": {"working_leg_knee_state": "visibly_straight"},
                        "concepts": {"arabesque": "present_strict"},
                        "abstention_reason": "NONE",
                        "brief_visual_evidence": "clear leg extension",
                    }
                    for t in sheet.tiles
                ],
            }

        base_str = json.dumps(_valid_sheet_dict())
        # Duplicate JSON key
        dup_key_raw = base_str.replace('"observed_model_id": "gpt-test",', '"observed_model_id": "gpt-test", "observed_model_id": "gpt-other",')
        with pytest.raises(ReviewValidationError) as ei_dup:
            import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=dup_key_raw)
        assert ei_dup.value.code == "DUPLICATE_JSON_KEY"

        # NaN and Infinity
        for bad_const in ("NaN", "Infinity"):
            bad_nf = base_str.replace('"gpt-test"', bad_const)
            with pytest.raises(ReviewValidationError) as ei_nf:
                import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=bad_nf)
            assert ei_nf.value.code == "NON_FINITE_JSON"

        # Control chars \x00 and \x07 (escaped \u0007 in JSON)
        with pytest.raises(ReviewValidationError) as ei_nul:
            import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=base_str + "\x00")
        assert ei_nul.value.code == "CONTROL_CHAR_INJECTION"

        bel_json = base_str.replace("clear leg extension", "clear\\u0007leg")
        with pytest.raises(ReviewValidationError) as ei_bel:
            import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=bel_json)
        assert ei_bel.value.code == "CONTROL_CHAR_INJECTION"

        # FT2 dynamic concept smuggling in sheet JSON
        ft2_sheet = _valid_sheet_dict()
        ft2_sheet["tiles"][0]["concepts"][ft2_cid] = "present_strict"
        with pytest.raises(ReviewValidationError) as ei_ft2_s:
            import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=json.dumps(ft2_sheet))
        assert ei_ft2_s.value.code == "DYNAMIC_CONCEPT_FORBIDDEN"

        # FT2 dynamic concept smuggling in follow-up JSON
        ft2_fup = {
            "schema_version": FOLLOWUP_RESPONSE_SCHEMA_VERSION,
            "followup_id": fup.followup_id,
            "profile_sha256": profile.profile_sha256,
            "prompt_sha256": fup.prompt_sha256,
            "image_sha256": fup.image_sha256,
            "provider_family": "google_gemini",
            "observed_model_id": "gemini-test",
            "image_observed": True,
            "camera_angle": "profile_90",
            "visibility_flags": ["clear_full_body"],
            "anatomical_observations": {"working_leg_knee_state": "visibly_straight"},
            "concepts": {ft2_cid: "present_strict"},
            "abstention_reason": "NONE",
            "brief_visual_evidence": "smuggled dynamic concept",
        }
        with pytest.raises(ReviewValidationError) as ei_ft2_f:
            import_followup_review_response(
                db, ws, profile, followup_id=fup.followup_id, provider_family="google_gemini", raw_text=json.dumps(ft2_fup)
            )
        assert ei_ft2_f.value.code == "DYNAMIC_CONCEPT_FORBIDDEN"

        # Tampered image_sha256 on follow-up ingestion
        bad_sha_fup = dict(ft2_fup)
        bad_sha_fup["concepts"] = {"arabesque": "present_strict"}
        bad_sha_fup["image_sha256"] = "0" * 64
        with pytest.raises(ReviewValidationError) as ei_sha:
            import_followup_review_response(
                db, ws, profile, followup_id=fup.followup_id, provider_family="google_gemini", raw_text=json.dumps(bad_sha_fup)
            )
        assert ei_sha.value.code == "IMAGE_SHA256_MISMATCH"

        # Verify ZERO orphan .raw.txt files and zero ai_review_sessions rows
        raw_dir = ws / "reviews" / "raw"
        raw_files = list(raw_dir.glob("*.raw.txt")) if raw_dir.exists() else []
        assert raw_files == []
        assert db.execute("SELECT COUNT(*) FROM ai_review_sessions").fetchone()[0] == 0


# =============================================================================
# Surface 3: Consensus, Rules, Random Audit Stop Trigger & 7-Axis Split / MNRL
# =============================================================================


def _seed_raw_observation(
    db: sqlite3.Connection,
    ws: Path,
    profile,
    *,
    sheet_id: str,
    slot_to_asset: dict[str, str],
    provider_family: str,
    model_id: str,
    concepts_by_asset: dict[str, dict[str, str]],
    anat_by_asset: dict[str, dict[str, str]] | None = None,
    salt: str,
) -> str:
    raw_dir = ws / "reviews" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    sess_id = opaque_id("rev", {"sheet_id": sheet_id, "fam": provider_family, "salt": salt})
    raw_rel = f"reviews/raw/{sess_id}.raw.txt"
    (ws / raw_rel).write_text("{}", encoding="utf-8")
    with db:
        db.execute(
            """
            INSERT INTO ai_review_sessions (
                session_id, sheet_id, followup_id, provider_family, observed_model_id,
                profile_sha256, prompt_sha256, sheet_sha256,
                raw_response_relpath, raw_response_sha256, execution_mode,
                import_status, is_ai_silver, created_at
            ) VALUES (?, ?, NULL, ?, ?, ?, 'p', 's', ?, 'r', 'SYNTHETIC_TEST', 'COMMITTED', 1, '2026-12-05T00:00:00Z')
            """,
            (sess_id, sheet_id, provider_family, model_id, profile.profile_sha256, raw_rel),
        )
        for slot_id, aid in slot_to_asset.items():
            obs_id = opaque_id("obs", {"sess": sess_id, "slot": slot_id})
            anat = (anat_by_asset or {}).get(aid, {"working_leg_knee_state": "visibly_straight"})
            c_map = concepts_by_asset.get(aid, {"arabesque": "present_strict"})
            db.execute(
                """
                INSERT INTO ai_tile_observations (
                    observation_id, session_id, sheet_id, slot_id, asset_id,
                    image_observed, camera_angle, visibility_flags_json,
                    anatomical_observations_json, concepts_json,
                    abstention_reason, brief_visual_evidence, status, raw_tile_json, created_at
                ) VALUES (?, ?, ?, ?, ?, 1, 'profile_90', '["clear_full_body"]', ?, ?, 'NONE', 'ok', 'COMMITTED', '{}', '2026-12-05T00:00:00Z')
                """,
                (obs_id, sess_id, sheet_id, slot_id, aid, json.dumps(anat), json.dumps(c_map)),
            )
    return sess_id


def test_surface3_pseudoreplication_ties_and_fail_rule_escalation(tmp_path: Path) -> None:
    src = tmp_path / "src_cons"
    src.mkdir()
    _draw_distinct_png(src / "a1.png", 21)

    ws = tmp_path / "ws_cons"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        aid = rep.asset_ids[0]
        update_asset_rights(
            db, aid,
            catalogue_eligible=True, eval_eligible=True,
            third_party_ai_processing_eligible=True, training_eligible=False,
            minors_excluded=True, license_or_grant_ref="owner_cons_test",
        )
        sheet = build_contact_sheet(db, ws, profile, asset_ids=[aid], grid_size=4)
        slot_map = {sheet.tiles[0].slot_id: aid}

        # 1) Pseudo-replication safeguard: 10 unanimous sessions from ONE family must NOT reach AI_CONSENSUS_PROVISIONAL
        for i in range(10):
            _seed_raw_observation(
                db, ws, profile,
                sheet_id=sheet.sheet_id, slot_to_asset=slot_map,
                provider_family="openai_chatgpt", model_id="gpt-test",
                concepts_by_asset={aid: {"arabesque": "present_strict"}},
                salt=f"same_fam_{i}",
            )
        cons_1f = compute_panel_consensus(db, profile, config=ConsensusConfig(min_families=2, min_sessions_per_family=1))
        assert len(cons_1f.cells) == 1
        assert cons_1f.cells[0].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "INSUFFICIENT_FAMILIES_OR_SESSIONS" in cons_1f.cells[0].conflict_flags
        assert cons_1f.within_family_metrics["openai_chatgpt"]["effective_independent_raters_note"] == "DEPENDENT_WITHIN_FAMILY_SESSIONS_NOT_INDEPENDENT_RATERS"
        assert cons_1f.cross_family_metrics["paired_cell_count"] == 0

        # 2) Add second family with 50/50 tie breaking (must NEVER emit STRICT)
        # First clear and re-seed 2 families where one or both tie 50/50
        with db:
            db.execute("DELETE FROM ai_tile_observations")
            db.execute("DELETE FROM ai_review_sessions")
        for idx, vote in enumerate(("present_strict", "present_strict", "absent", "absent")):
            _seed_raw_observation(
                db, ws, profile,
                sheet_id=sheet.sheet_id, slot_to_asset=slot_map,
                provider_family="openai_chatgpt", model_id="gpt-test",
                concepts_by_asset={aid: {"arabesque": vote}},
                salt=f"tie_gpt_{idx}",
            )
            _seed_raw_observation(
                db, ws, profile,
                sheet_id=sheet.sheet_id, slot_to_asset=slot_map,
                provider_family="google_gemini", model_id="gem-test",
                concepts_by_asset={aid: {"arabesque": vote}},
                salt=f"tie_gem_{idx}",
            )
        cons_tie = compute_panel_consensus(db, profile, config=ConsensusConfig(min_families=2, min_sessions_per_family=1))
        cell_tie = cons_tie.cells[0]
        assert cell_tie.consensus_relevance != "STRICT"
        assert cell_tie.consensus_relevance == "UNKNOWN"
        assert cell_tie.consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "WITHIN_FAMILY_TIE" in cell_tie.conflict_flags

        # 3) Unanimous 2-family agreement + "FAIL" rule evaluation must block AI_CONSENSUS_PROVISIONAL
        with db:
            db.execute("DELETE FROM ai_tile_observations")
            db.execute("DELETE FROM ai_review_sessions")
        for fam in ("openai_chatgpt", "google_gemini"):
            _seed_raw_observation(
                db, ws, profile,
                sheet_id=sheet.sheet_id, slot_to_asset=slot_map,
                provider_family=fam, model_id=f"{fam}-m",
                concepts_by_asset={aid: {"arabesque": "present_strict"}},
                salt=f"unanimous_{fam}",
            )
        with db:
            db.execute(
                """
                INSERT INTO rule_evaluations (
                    evaluation_id, asset_id, concept_id, rule_outcome,
                    triggered_checks_json, advisory_flags_json, created_at
                ) VALUES ('rul_test_fail', ?, 'arabesque', 'FAIL', '["manual_fail"]', '["FAIL:manual"]', '2026-12-05T00:00:00Z')
                """,
                (aid,),
            )
        cons_fail = compute_panel_consensus(db, profile, config=ConsensusConfig(min_families=2, min_sessions_per_family=1))
        assert cons_fail.cells[0].consensus_status == "ESCALATED_PENDING_REVIEW"
        assert "FAIL" in cons_fail.cells[0].conflict_flags


def test_surface3_audit_stop_triggers_overall_and_per_concept_halt_mnrl_and_export(tmp_path: Path) -> None:
    src = tmp_path / "src_audit_halt"
    src.mkdir()
    # 12 distinct assets across 12 subfolders (12 independent components)
    for i in range(12):
        _draw_distinct_png(src / f"grp_{i}" / f"img_{i}.png", 40 + i)

    ws = tmp_path / "ws_audit_halt"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        assert rep.ingested_count == 12
        for aid in rep.asset_ids:
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=True, training_eligible=True,
                minors_excluded=True, derived_artifact_cleared=True,
                retention_deletion_ref="ret_halt_test",
                license_or_grant_ref="owner_halt_test",
            )

        # Build sheets covering all 12 assets
        sheets = [
            build_contact_sheet(db, ws, profile, asset_ids=list(rep.asset_ids[0:6]), grid_size=6),
            build_contact_sheet(db, ws, profile, asset_ids=list(rep.asset_ids[6:12]), grid_size=6),
        ]
        # Assets 0..5: arabesque=STRICT, plie=IRRELEVANT
        # Assets 6..11: arabesque=IRRELEVANT, plie=STRICT
        c_map = {}
        for idx, aid in enumerate(rep.asset_ids):
            if idx < 6:
                c_map[aid] = {"arabesque": "present_strict", "plie": "absent"}
            else:
                c_map[aid] = {"arabesque": "absent", "plie": "present_strict"}

        for sh in sheets:
            slot_map = {t.slot_id: t.asset_id for t in sh.tiles}
            for fam in ("openai_chatgpt", "google_gemini"):
                _seed_raw_observation(
                    db, ws, profile,
                    sheet_id=sh.sheet_id, slot_to_asset=slot_map,
                    provider_family=fam, model_id=f"{fam}-m",
                    concepts_by_asset=c_map,
                    salt=f"halt_{sh.sheet_id}_{fam}",
                )

        split_assign = compute_source_aware_split(db, split_mode="three_split", seed="halt_s1")
        cfg = consensus_config_for_preset("adaptive_1x1_starter", audit_rate=1.0, min_audit_items=10)

        # Case A: Per-concept error > 0.15 while overall <= 0.10:
        # 10 RANDOM_AUDIT records: 5 arabesque (1 error = 0.20 > 0.15), 5 plie (0 errors = 0.00) -> overall = 1/10 = 0.10 <= 0.10
        arab_aids = [aid for aid in rep.asset_ids[:5]]
        plie_aids = [aid for aid in rep.asset_ids[6:11]]
        for idx, aid in enumerate(arab_aids):
            record_human_adjudication(
                db,
                asset_id=aid,
                concept_id="arabesque",
                relevance_state="IRRELEVANT" if idx == 0 else "STRICT",
                queue_origin="RANDOM_AUDIT",
            )
        for aid in plie_aids:
            record_human_adjudication(
                db,
                asset_id=aid,
                concept_id="plie",
                relevance_state="STRICT",
                queue_origin="RANDOM_AUDIT",
            )

        plan_concept = generate_mnrl_candidates(
            db, profile, split_assign, mnrl_batch_size=2, consensus_config=cfg, audit_seed="a1"
        )
        assert plan_concept.recalibration_halted is True
        assert plan_concept.halted_concepts == ("arabesque",)
        assert all(t.concept_id != "arabesque" for t in plan_concept.triplets)
        assert plan_concept.unanimous_audit_error_rate == pytest.approx(0.10)

        exp_concept = export_silver_bundle(
            db, ws, profile,
            bundle_id="halt-concept-v1", split_mode="three_split",
            split_seed="halt_s1", mnrl_batch_size=2, consensus_config=cfg, audit_seed="a1",
        )
        assert exp_concept.recalibration_halted is True
        assert exp_concept.halted_concepts == ("arabesque",)
        bdoc_c = json.loads((ws / exp_concept.bundle_path).read_text(encoding="utf-8"))
        assert all(t["concept_id"] != "arabesque" for t in bdoc_c["triplets"])

        # Case B: Overall error > 0.10 (make 2nd error on plie -> 2/10 = 0.20 > 0.10)
        record_human_adjudication(
            db,
            asset_id=plie_aids[0],
            concept_id="plie",
            relevance_state="IRRELEVANT",
            queue_origin="RANDOM_AUDIT",
        )
        plan_overall = generate_mnrl_candidates(
            db, profile, split_assign, mnrl_batch_size=2, consensus_config=cfg, audit_seed="a1"
        )
        assert plan_overall.recalibration_halted is True
        assert plan_overall.triplets == ()
        assert plan_overall.unanimous_audit_error_rate == pytest.approx(0.20)

        exp_overall = export_silver_bundle(
            db, ws, profile,
            bundle_id="halt-overall-v1", split_mode="three_split",
            split_seed="halt_s1", mnrl_batch_size=2, consensus_config=cfg, audit_seed="a1",
        )
        assert exp_overall.recalibration_halted is True
        assert exp_overall.triplet_count == 0


def test_surface3_7axis_transitive_closure_gold_overlap_mnrl_exclusions_and_compare_arms(
    tmp_path: Path,
) -> None:
    src = tmp_path / "src_split"
    src.mkdir()
    # 5 distinct images in 5 separate folders
    for i in range(5):
        _draw_distinct_png(src / f"f{i}" / f"img_{i}.png", 70 + i)

    ws = tmp_path / "ws_split"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        a0, a1, a2, a3, a4 = rep.asset_ids
        for aid in rep.asset_ids:
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=True, training_eligible=True,
                minors_excluded=True, derived_artifact_cleared=True,
                retention_deletion_ref="ret_split",
                license_or_grant_ref="owner_split",
            )

        # Build transitive chain: a0 --(dup_cluster_id)--> a1 --(performer_group_id)--> a2 --(derived_from_asset_id)--> a3?
        # Wait: keep 3 components total (a0-a1-a2), (a3), (a4) so three_split succeeds and puts {a0,a1,a2} in same split!
        with db:
            db.execute("UPDATE assets SET dup_cluster_id = 'dup_chain_x' WHERE asset_id IN (?, ?)", (a0, a1))
            db.execute("UPDATE assets SET performer_group_id = 'pgrp_chain_x' WHERE asset_id IN (?, ?)", (a1, a2))
            # Also create a 4th asset chain? Wait: let's add a3 as derived from a2 via derived_from_asset_id, and add a5 so we still have 3 components!
        src2 = tmp_path / "src_split_extra"
        src2.mkdir()
        _draw_distinct_png(src2 / "f5" / "img_5.png", 79)
        rep2 = ingest_folder(db, ws, src2)
        a5 = rep2.asset_ids[0]
        update_asset_rights(
            db, a5,
            catalogue_eligible=True, eval_eligible=True,
            third_party_ai_processing_eligible=True, training_eligible=True,
            minors_excluded=True, derived_artifact_cleared=True,
            retention_deletion_ref="ret_split",
            license_or_grant_ref="owner_split",
        )
        with db:
            db.execute("UPDATE assets SET dup_cluster_id = 'dup_chain_x' WHERE asset_id IN (?, ?)", (a0, a1))
            db.execute("UPDATE assets SET performer_group_id = 'pgrp_chain_x' WHERE asset_id IN (?, ?)", (a1, a2))
            db.execute("UPDATE assets SET derived_from_asset_id = ? WHERE asset_id = ?", (a2, a3))

        split_assign = compute_source_aware_split(db, split_mode="three_split", seed="chain_seed")
        # Transitive 7-axis closure: a0, a1, a2, a3 MUST all be in the same component & same split!
        comps = {split_assign.component_by_sample_id[x] for x in (a0, a1, a2, a3)}
        splits = {split_assign.split_by_sample_id[x] for x in (a0, a1, a2, a3)}
        assert len(comps) == 1
        assert len(splits) == 1

        # FT1-SILVER ∩ FT1-GOLD overlap rejection
        gold_sample = SampleRecord(
            sample_id=a4,
            source_id="src_gold_001",
            source_revision_sha256="a" * 64,
            group_id="grp_gold",
            performer_group_id="pgrp_gold",
            session_id="sess_gold",
            derived_from_asset_id=None,
            modality="image",
            temporal=None,
            rights=RightsRecord(
                rights_cleared=True, training_cleared=False, cloud_transfer_cleared=False,
                minors_excluded=True, license_or_grant_ref="gold_ref", pii_redacted=True,
            ),
            synthetic_only=False,
        )
        gold_bundle = DatasetBundle(
            bundle_id="ft1-gold-ref",
            samples=(gold_sample,),
            concepts=(profile.concept_by_id("arabesque"),),
            queries=(QuerySpec(query_id="qry_g1", text="arabesque", language="FR", concept_id="arabesque", modality="image"),),
            judgments=(JudgmentRecord(query_id="qry_g1", sample_id=a4, reviewer_id="sme_1", relevance_state="STRICT", grade=3, evidence_class="VISUALLY_OBSERVED", evidence_status="OBSERVED", synthetic_only=False),),
            triplets=(),
            split_by_sample_id={a4: "test"},
            synthetic_only=False,
            human_gold_accepted=True,
        )
        with pytest.raises(SplitLeakageError, match="GOLD_EXCLUSION_OVERLAP"):
            compute_source_aware_split(db, split_mode="eval_only", gold_exclusion_bundle=gold_bundle)

        # BROAD_ONLY & UNKNOWN MNRL exclusions:
        # Force a0..a3 into train by setting split_by_sample_id via human adjudications on train assets
        train_ids = [aid for aid, sp in split_assign.split_by_sample_id.items() if sp == "train"]
        assert len(train_ids) >= 1
        # If the 4-member chain landed in train, test BROAD_ONLY and UNKNOWN exclusions directly on it!
        # Let's make sure we have >=4 train assets by using deterministic split or testing on whatever is in train + adding extra assets if needed.
        if len(train_ids) < 4:
            extra_dir = tmp_path / "src_train_extra"
            extra_dir.mkdir()
            for j in range(6):
                _draw_distinct_png(extra_dir / f"t{j}" / f"tr_{j}.png", 90 + j)
            rep3 = ingest_folder(db, ws, extra_dir)
            for aid in rep3.asset_ids:
                update_asset_rights(
                    db, aid,
                    catalogue_eligible=True, eval_eligible=True,
                    third_party_ai_processing_eligible=True, training_eligible=True,
                    minors_excluded=True, derived_artifact_cleared=True,
                    retention_deletion_ref="ret_split", license_or_grant_ref="owner_split",
                )
            split_assign = compute_source_aware_split(db, split_mode="three_split", seed="chain_seed2")
            train_ids = [aid for aid, sp in split_assign.split_by_sample_id.items() if sp == "train"]

        assert len(train_ids) >= 4
        t_strict, t_broad, t_irrel, t_unk = train_ids[:4]
        record_human_adjudication(db, asset_id=t_strict, concept_id="arabesque", relevance_state="STRICT")
        record_human_adjudication(db, asset_id=t_broad, concept_id="arabesque", relevance_state="BROAD_ONLY")
        record_human_adjudication(db, asset_id=t_irrel, concept_id="arabesque", relevance_state="IRRELEVANT")
        record_human_adjudication(db, asset_id=t_unk, concept_id="arabesque", relevance_state="UNKNOWN")

        plan = generate_mnrl_candidates(
            db, profile, split_assign, mnrl_batch_size=2, enforce_audit_stop_trigger=False
        )
        assert len(plan.triplets) >= 1
        for trp in plan.triplets:
            if trp.concept_id == "arabesque":
                assert trp.positive_sample_id != t_broad
                assert trp.negative_sample_id != t_broad
                assert trp.positive_sample_id != t_unk
                assert trp.negative_sample_id != t_unk

        # Export silver bundle and feed into eval_harness.compare_arms -> MUST fail-closed (accepted_efficacy_claim=False)
        exp = export_silver_bundle(
            db, ws, profile,
            bundle_id="silver-eval-harness-check",
            split_mode="eval_only",
            synthetic_only=False,
        )
        bdoc = json.loads((ws / exp.bundle_path).read_text(encoding="utf-8"))
        assert bdoc["human_gold_accepted"] is False

        # Reconstruct DatasetBundle from exported JSON and run evaluate_arm_rankings + compare_arms
        reconstructed_samples = tuple(
            SampleRecord(
                sample_id=s["sample_id"],
                source_id=s["source_id"],
                source_revision_sha256=s["source_revision_sha256"],
                group_id=s["group_id"],
                performer_group_id=s["performer_group_id"],
                session_id=s["session_id"],
                derived_from_asset_id=s["derived_from_asset_id"],
                modality=s["modality"],
                temporal=None,
                rights=RightsRecord(**s["rights"]),
                synthetic_only=s["synthetic_only"],
            )
            for s in bdoc["samples"]
        )
        reconstructed_concepts = tuple(profile.concept_by_id(c["concept_id"]) for c in bdoc["concepts"])
        reconstructed_queries = tuple(QuerySpec(**q) for q in bdoc["queries"])
        reconstructed_judgments = tuple(JudgmentRecord(**j) for j in bdoc["judgments"])
        reconstructed_bundle = DatasetBundle(
            bundle_id=bdoc["bundle_id"],
            samples=reconstructed_samples,
            concepts=reconstructed_concepts,
            queries=reconstructed_queries,
            judgments=reconstructed_judgments,
            triplets=(),
            split_by_sample_id=bdoc["split_by_sample_id"],
            synthetic_only=bdoc["synthetic_only"],
            human_gold_accepted=bdoc["human_gold_accepted"],
        )
        sample_order = [t_irrel, t_unk, t_broad, t_strict] + [
            s.sample_id
            for s in reconstructed_samples
            if s.sample_id not in {t_irrel, t_unk, t_broad, t_strict}
        ]
        rankings_base = {
            q.query_id: [
                RankedRow(
                    candidate_id=sid,
                    rank=idx + 1,
                    score=float(len(sample_order) - idx),
                    space_id="sp_shared",
                )
                for idx, sid in enumerate(sample_order)
            ]
            for q in reconstructed_queries
        }
        cand_order = [t_strict] + [sid for sid in sample_order if sid != t_strict]
        rankings_cand = {
            q.query_id: [
                RankedRow(
                    candidate_id=sid,
                    rank=idx + 1,
                    score=float(len(cand_order) - idx),
                    space_id="sp_shared",
                )
                for idx, sid in enumerate(cand_order)
            ]
            for q in reconstructed_queries
        }
        rep_base = evaluate_arm_rankings(
            reconstructed_bundle,
            arm_id="B0",
            space_id="sp_shared",
            query_space_id="sp_shared",
            rankings_by_query=rankings_base,
            split="test",
            bootstrap_samples=20,
            required_splits=frozenset({"test"}),
        )
        rep_cand = evaluate_arm_rankings(
            reconstructed_bundle,
            arm_id="B1",
            space_id="sp_shared",
            query_space_id="sp_shared",
            rankings_by_query=rankings_cand,
            split="test",
            bootstrap_samples=20,
            required_splits=frozenset({"test"}),
        )
        assert rep_base.human_gold_accepted is False
        assert rep_cand.human_gold_accepted is False

        cmp_res = compare_arms(
            rep_base,
            rep_cand,
            predeclared_thresholds=PredeclaredThresholds(
                min_strict_p_at_5_gain=0.0,
                max_broad_p_at_5_regression=1.0,
                owner_approved_ref="challenger_test_thresholds_v1",
                require_powered_groups=False,
                require_paired_ci_positive=False,
                require_complete_predicate_matrix=False,
            ),
        )
        assert cmp_res.accepted_efficacy_claim is False
        assert cmp_res.predicate_results["human_gold_accepted"] is False


# =============================================================================
# Surface 4: Loopback HTTP Server Security & Concurrency
# =============================================================================


def test_surface4_http_security_validation_and_error_contracts(tmp_path: Path) -> None:
    src = tmp_path / "src_http"
    src.mkdir()
    _draw_distinct_png(src / "img1.png", 101)
    ws = tmp_path / "ws_http"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        aid = rep.asset_ids[0]
        thumb_rel = db.execute("SELECT thumb_relpath FROM assets WHERE asset_id = ?", (aid,)).fetchone()[0]
        thumb_name = Path(thumb_rel).name

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.bound_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host_hdr = f"127.0.0.1:{port}"
        st, hdrs, raw_html = _http_raw(port, "GET", "/", headers={"Host": host_hdr})
        assert st == 200
        token = _extract_token(raw_html.decode("utf-8"))
        cookie_pair = hdrs["set-cookie"].split(";", 1)[0]

        # Spoofed Host
        st, _, _ = _http_raw(port, "GET", "/api/health", headers={"Host": "attacker.local:80", "X-Workbench-Token": token})
        assert st == 403

        # Missing & wrong X-Workbench-Token
        st, _, _ = _http_raw(port, "GET", "/api/health", headers={"Host": host_hdr})
        assert st == 403
        st, _, _ = _http_raw(port, "GET", "/api/health", headers={"Host": host_hdr, "X-Workbench-Token": "bad"})
        assert st == 403

        # Hostile Origin: https://evil.example
        st, _, _ = _http_raw(
            port, "GET", "/api/health",
            headers={"Host": host_hdr, "Origin": "https://evil.example", "X-Workbench-Token": token},
        )
        assert st == 403

        # > 10 MiB POST returning 413
        st, _, _ = _http_raw(
            port, "POST", "/api/reviews",
            headers={
                "Host": host_hdr,
                "X-Workbench-Token": token,
                "Content-Type": "application/json",
                "Content-Length": str(10 * 1024 * 1024 + 1),
            },
            body=b"{}",
        )
        assert st == 413

        # /media/* missing / wrong cookie
        st, _, _ = _http_raw(port, "GET", f"/media/thumbs/{thumb_name}", headers={"Host": host_hdr})
        assert st == 403
        st, _, _ = _http_raw(
            port, "GET", f"/media/thumbs/{thumb_name}",
            headers={"Host": host_hdr, "Cookie": "wb_session=wrong_cookie"},
        )
        assert st == 403

        # /media/* traversal (.. and URL-encoded %2e%2e)
        for bad_path in (
            "/media/thumbs/../workbench.sqlite",
            "/media/thumbs/%2e%2e/workbench.sqlite",
            "/media/thumbs/%2e%2e%2fworkbench.sqlite",
            "/media/%2e%2e/workbench.sqlite",
        ):
            st, _, _ = _http_raw(port, "GET", bad_path, headers={"Host": host_hdr, "Cookie": cookie_pair})
            assert st == 403

        # Planted symlink in cache/thumbs rejected
        secret_out = tmp_path / "secret_target.png"
        secret_out.write_bytes(b"SECRET")
        (ws / "cache" / "thumbs" / "planted.png").symlink_to(secret_out)
        st, _, _ = _http_raw(
            port, "GET", "/media/thumbs/planted.png",
            headers={"Host": host_hdr, "Cookie": cookie_pair},
        )
        assert st == 403

        def _post_json(api_path: str, payload: dict) -> tuple[int, dict]:
            raw = json.dumps(payload).encode("utf-8")
            s, _, r = _http_raw(
                port, "POST", api_path,
                headers={
                    "Host": host_hdr,
                    "X-Workbench-Token": token,
                    "Content-Type": "application/json",
                    "Content-Length": str(len(raw)),
                },
                body=raw,
            )
            return s, json.loads(r.decode("utf-8"))

        # Empty folder on /api/import -> 400
        st, err = _post_json("/api/import", {"folder": "   "})
        assert st == 400 and "FOLDER_PATH_REQUIRED" in err["error"]

        # "false" string on /api/rights -> 400
        st, err = _post_json("/api/rights", {"all": True, "eval_eligible": "false", "license_or_grant_ref": "x"})
        assert st == 400 and "INVALID_BOOL_FIELD" in err["error"]

        # TypeError payloads like {"grid_size": null}, {"modal_share_threshold": null}, {"cell_size": null} -> 400
        st, _ = _post_json("/api/sheets", {"grid_size": None})
        assert st == 400
        st, _ = _post_json("/api/sheets", {"cell_size": None})
        assert st == 400
        st, _ = _post_json("/api/consensus", {"modal_share_threshold": None})
        assert st == 400
    finally:
        server.shutdown()
        server.server_close()


def test_surface4_concurrent_threadpool_get_and_post_without_sqlite_locks(tmp_path: Path) -> None:
    src = tmp_path / "src_conc"
    src.mkdir()
    for i in range(4):
        _draw_distinct_png(src / f"conc_{i}.png", 120 + i)

    ws = tmp_path / "ws_conc"
    db, profile = _init_db_and_profile(ws)
    with closing(db):
        rep = ingest_folder(db, ws, src)
        aids = list(rep.asset_ids)
        for aid in aids:
            update_asset_rights(
                db, aid,
                catalogue_eligible=True, eval_eligible=True,
                third_party_ai_processing_eligible=True, training_eligible=False,
                minors_excluded=True, license_or_grant_ref="owner_conc",
            )
        rebuild_fts_index(db, profile)

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.bound_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host_hdr = f"127.0.0.1:{port}"
        st, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": host_hdr})
        assert st == 200
        token = _extract_token(raw_html.decode("utf-8"))

        def _worker(idx: int) -> tuple[int, dict]:
            if idx % 3 == 0:
                body = json.dumps(
                    {
                        "asset_id": aids[idx % len(aids)],
                        "concept_id": "arabesque",
                        "relevance_state": "STRICT" if (idx % 2 == 0) else "IRRELEVANT",
                        "notes": f"conc_{idx}",
                    }
                ).encode("utf-8")
                s, _, r = _http_raw(
                    port, "POST", "/api/adjudicate",
                    headers={
                        "Host": host_hdr,
                        "X-Workbench-Token": token,
                        "Content-Type": "application/json",
                        "Content-Length": str(len(body)),
                    },
                    body=body,
                )
                return s, json.loads(r.decode("utf-8"))
            if idx % 3 == 1:
                body = json.dumps({"asset_ids": [aids[idx % len(aids)]]}).encode("utf-8")
                s, _, r = _http_raw(
                    port, "POST", "/api/rules",
                    headers={
                        "Host": host_hdr,
                        "X-Workbench-Token": token,
                        "Content-Type": "application/json",
                        "Content-Length": str(len(body)),
                    },
                    body=body,
                )
                return s, json.loads(r.decode("utf-8"))
            path = ("/api/assets", "/api/stats", "/api/queue", "/api/dedup")[idx % 4]
            s, _, r = _http_raw(
                port, "GET", path,
                headers={"Host": host_hdr, "X-Workbench-Token": token},
            )
            return s, json.loads(r.decode("utf-8"))

        # Within default TCP backlog (<=5), verify zero SQLite locking errors or data corruption
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(_worker, range(24)))

        for status_code, payload in results:
            assert status_code == 200, f"Concurrent request failed: {status_code} {payload}"

        with closing(open_workspace_db(ws)) as db_check:
            adj_count = db_check.execute("SELECT COUNT(*) FROM human_adjudications").fetchone()[0]
            assert adj_count == 8
    finally:
        server.shutdown()
        server.server_close()


def test_bug_surface4_null_string_coercion_fabricates_license_ref_and_bundle_id(
    tmp_path: Path,
) -> None:
    """BUG_FOUND: server.py uses str(body.get(...)) on JSON null, fabricating 'None'."""
    src = tmp_path / "src_null_bug"
    src.mkdir()
    _draw_distinct_png(src / "img1.png", 140)
    ws = tmp_path / "ws_null_bug"
    db, _ = _init_db_and_profile(ws)
    with closing(db):
        ingest_folder(db, ws, src)

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.bound_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host_hdr = f"127.0.0.1:{port}"
        _, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": host_hdr})
        token = _extract_token(raw_html.decode("utf-8"))

        raw = json.dumps(
            {
                "all": True,
                "eval_eligible": True,
                "minors_excluded": True,
                "license_or_grant_ref": None,
            }
        ).encode("utf-8")
        st, _, resp_bytes = _http_raw(
            port, "POST", "/api/rights",
            headers={
                "Host": host_hdr,
                "X-Workbench-Token": token,
                "Content-Type": "application/json",
                "Content-Length": str(len(raw)),
            },
            body=raw,
        )
        assert st == 400, (
            f"BUG: license_or_grant_ref=null fabricated string 'None' and returned {st}: "
            f"{resp_bytes.decode('utf-8')}"
        )
    finally:
        server.shutdown()
        server.server_close()


def test_bug_surface4_server_request_queue_size_drops_8_concurrent_connections(
    tmp_path: Path,
) -> None:
    """BUG_FOUND: WorkbenchHTTPServer inherits request_queue_size=5, dropping >=8 parallel requests."""
    src = tmp_path / "src_backlog_bug"
    src.mkdir()
    _draw_distinct_png(src / "img1.png", 141)
    ws = tmp_path / "ws_backlog_bug"
    db, _ = _init_db_and_profile(ws)
    with closing(db):
        ingest_folder(db, ws, src)

    server = create_workbench_server(ws, host="127.0.0.1", port=0)
    port = server.bound_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host_hdr = f"127.0.0.1:{port}"
        _, _, raw_html = _http_raw(port, "GET", "/", headers={"Host": host_hdr})
        token = _extract_token(raw_html.decode("utf-8"))

        def _get_health(_: int) -> int:
            s, _, _ = _http_raw(
                port, "GET", "/api/health",
                headers={"Host": host_hdr, "X-Workbench-Token": token},
            )
            return s

        with ThreadPoolExecutor(max_workers=12) as pool:
            statuses = list(pool.map(_get_health, range(24)))
        assert statuses == [200] * 24
    finally:
        server.shutdown()
        server.server_close()


# =============================================================================
# Surface 5: Runtime Isolation
# =============================================================================


def test_surface5_torch_and_transformers_absent_from_sys_modules() -> None:
    assert "torch" not in sys.modules
    assert "transformers" not in sys.modules
