from __future__ import annotations

from contextlib import closing
import json
from pathlib import Path
import stat
import subprocess
import zlib
import struct

import pytest
from PIL import Image

from dataset_workbench.media_io import MediaDecodeError, load_rgb_image, save_stripped_image
from dataset_workbench.profiles import DomainProfile, load_domain_profile
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights


def _write_minimal_png_header_only_bomb(path: Path, width: int, height: int) -> None:
    """Write a valid PNG IHDR with huge dimensions without allocating gigabytes."""
    def _chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    # Valid zlib stream for 1 scanline won't be reached because header pixel cap triggers first.
    idat = zlib.compress(b"\x00" + b"\x00\x00\x00")
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    path.write_bytes(png_bytes)


def test_intake_vaults_immutable_originals_strips_thumbs_and_enforces_rights(tmp_path: Path) -> None:
    src = tmp_path / "candidates"
    src.mkdir()
    img_path = src / "ballet_arabesque_01.jpg"
    img = Image.new("RGB", (640, 480), (120, 40, 80))
    exif = Image.Exif()
    exif[0x010E] = "secret_camera_comment"
    img.save(img_path, format="JPEG", exif=exif.tobytes())

    outside = tmp_path / "secret.jpg"
    Image.new("RGB", (64, 64), (10, 10, 10)).save(outside, format="JPEG")
    (src / "escape_link.jpg").symlink_to(outside)

    ws = tmp_path / "ws"
    with closing(open_workspace_db(ws)) as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1

        report = ingest_folder(db, ws, src)
        assert report.ingested_count == 1
        assert report.skipped_existing == 0
        assert report.rejected_symlinks == 1
        assert len(report.asset_ids) == 1

        row = db.execute(
            "SELECT asset_id, original_relpath_vault, thumb_relpath, width, height FROM assets"
        ).fetchone()
        asset_id, relpath, thumb_relpath, w, h = row
        assert asset_id == report.asset_ids[0]
        assert asset_id.startswith("ast_") and (w, h) == (640, 480)
        vault_file = ws / relpath
        assert stat.S_IMODE(vault_file.stat().st_mode) == 0o444
        # Source file remains untouched and writable
        assert stat.S_IMODE(img_path.stat().st_mode) != 0o444

        # Thumbnail exists, max dim <= 384, metadata stripped
        thumb_file = ws / thumb_relpath
        assert thumb_file.exists()
        with Image.open(thumb_file) as thumb_img:
            assert max(thumb_img.size) <= 384
            assert thumb_img.info == {}
            assert len(thumb_img.getexif()) == 0

        # Default intake rights remain non-fabricated
        rights_row = db.execute(
            """
            SELECT catalogue_eligible, eval_eligible, third_party_ai_processing_eligible,
                   training_eligible, minors_excluded, pii_redacted, derived_artifact_cleared,
                   retention_deletion_ref
            FROM asset_rights WHERE asset_id = ?
            """,
            (asset_id,),
        ).fetchone()
        assert rights_row == (1, 0, 0, 0, 0, 1, 0, None)

        # Idempotent repeat intake skips existing without duplicating rows
        repeat_report = ingest_folder(db, ws, src)
        assert repeat_report.ingested_count == 0
        assert repeat_report.skipped_existing == 1
        assert repeat_report.rejected_symlinks == 1
        assert db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 1

        # Rights separation: cannot bypass minors_excluded, pii_redacted, derived_artifact_cleared, or retention_deletion_ref
        with pytest.raises(ValueError, match="MINORS_EXCLUDED_REQUIRED"):
            update_asset_rights(
                db,
                asset_id,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=False,
                training_eligible=False,
                minors_excluded=False,
                license_or_grant_ref="owner_manual_test",
            )

        with pytest.raises(ValueError, match="PII_REDACTED_REQUIRED"):
            update_asset_rights(
                db,
                asset_id,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=True,
                training_eligible=False,
                minors_excluded=True,
                license_or_grant_ref="owner_manual_test",
                pii_redacted=False,
            )

        with pytest.raises(ValueError, match="DERIVED_ARTIFACT_CLEARED_REQUIRED"):
            update_asset_rights(
                db,
                asset_id,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=True,
                training_eligible=True,
                minors_excluded=True,
                license_or_grant_ref="owner_manual_test",
                derived_artifact_cleared=False,
                retention_deletion_ref="ret_01",
            )

        with pytest.raises(ValueError, match="RETENTION_DELETION_REF_REQUIRED"):
            update_asset_rights(
                db,
                asset_id,
                catalogue_eligible=True,
                eval_eligible=True,
                third_party_ai_processing_eligible=True,
                training_eligible=True,
                minors_excluded=True,
                license_or_grant_ref="owner_manual_test",
                derived_artifact_cleared=True,
                retention_deletion_ref=None,
            )

        with pytest.raises(ValueError, match="LICENSE_OR_GRANT_REF_REQUIRED"):
            update_asset_rights(
                db,
                asset_id,
                catalogue_eligible=True,
                eval_eligible=False,
                third_party_ai_processing_eligible=False,
                training_eligible=False,
                minors_excluded=False,
                license_or_grant_ref="   ",
            )

        # Valid training-cleared update returns mapped RightsRecord
        record = update_asset_rights(
            db,
            asset_id,
            catalogue_eligible=True,
            eval_eligible=True,
            third_party_ai_processing_eligible=True,
            training_eligible=True,
            minors_excluded=True,
            license_or_grant_ref="owner_manual_grant_01",
            derived_artifact_cleared=True,
            retention_deletion_ref="ret_policy_2026_01",
            pii_redacted=True,
        )
        assert record.rights_cleared is True
        assert record.training_cleared is True
        assert record.cloud_transfer_cleared is True
        assert record.minors_excluded is True
        assert record.pii_redacted is True
        assert record.derived_artifact_cleared is True
        assert record.retention_deletion_ref == "ret_policy_2026_01"
        assert record.is_training_allowed() is True


def test_rejects_over_100mp_and_malformed_images_without_partial_db_commits(tmp_path: Path) -> None:
    bomb_path = tmp_path / "bomb_100mp.png"
    _write_minimal_png_header_only_bomb(bomb_path, 10_001, 10_000)  # 100,010,000 > 100,000,000
    with pytest.raises(MediaDecodeError, match="PIXEL_CAP_EXCEEDED"):
        load_rgb_image(bomb_path)

    # Folder containing one valid image and one malformed image fails closed with zero partial DB rows
    src = tmp_path / "mixed_bad"
    src.mkdir()
    Image.new("RGB", (128, 128), (20, 30, 40)).save(src / "01_valid.png")
    (src / "02_corrupt.jpg").write_bytes(b"\xff\xd8\xff\xe0NOT_A_VALID_JPEG_STREAM")

    ws = tmp_path / "ws_fail"
    with closing(open_workspace_db(ws)) as db:
        with pytest.raises(MediaDecodeError):
            ingest_folder(db, ws, src)

        assert db.execute("SELECT COUNT(*) FROM assets").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM asset_rights").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM assets_fts").fetchone()[0] == 0
    vault_originals = list((ws / "vault" / "originals").glob("*")) if (ws / "vault" / "originals").exists() else []
    assert vault_originals == []


def test_heic_routes_through_sips_seam_and_strips_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    heic_file = tmp_path / "pose_sample.heic"
    heic_file.write_bytes(b"FAKE_HEIC_HEADER")

    captured_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs):
        captured_cmds.append(list(cmd))
        assert kwargs.get("shell") is False
        assert cmd[0] == "/usr/bin/sips"
        assert cmd[1:4] == ["-s", "format", "png"]
        assert "--out" in cmd
        out_path = Path(cmd[cmd.index("--out") + 1])
        Image.new("RGB", (200, 150), (15, 25, 35)).save(out_path, format="PNG")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("dataset_workbench.media_io.subprocess.run", fake_run)

    rgb = load_rgb_image(heic_file)
    assert rgb.shape == (150, 200, 3)
    assert len(captured_cmds) == 1
    assert captured_cmds[0][4] == str(heic_file.resolve())

    # Save stripped PNG and verify zero metadata
    stripped = tmp_path / "stripped.png"
    save_stripped_image(rgb, stripped, fmt="PNG")
    with Image.open(stripped) as check:
        assert check.size == (200, 150)
        assert check.info == {}


def test_ballet_v2_and_custom_domain_profiles(tmp_path: Path) -> None:
    profile = load_domain_profile("ballet_v2")
    assert isinstance(profile, DomainProfile)
    assert profile.profile_id == "ballet_v2"
    assert len(profile.concepts) == 32
    assert len(profile.profile_sha256) == 64
    assert profile.still_frame_concepts("FT1_STATIC_IMAGE") == (
        "arabesque",
        "attitude_derriere",
        "retire",
        "plie",
        "tendu",
        "pointe_demi_pointe",
    )
    assert len(profile.still_frame_concepts("FT1_CONTROL")) == 10
    assert len(profile.still_frame_concepts()) == 16
    assert profile.still_frame_concepts("FT2_DYNAMIC_VIDEO") == ()
    assert all(isinstance(c.tr_aliases, tuple) and isinstance(c.hard_negatives, tuple) for c in profile.concepts)
    assert "working_leg_knee_state" in profile.anatomical_cue_schema
    assert len(profile.rule_definitions) >= 6

    # Custom non-ballet profile loads from JSON path with zero code changes
    custom_path = tmp_path / "flamenco_v1.json"
    custom_payload = {
        "profile_id": "flamenco_test_v1",
        "profile_version": "1.0.0",
        "concepts": [
            {
                "concept_id": "braceo_pose",
                "canonical_fr": "braceo",
                "family": "static_pose",
                "en_description": "curved raised arm carriage in flamenco stance",
                "tr_aliases": ["flamenko kol"],
                "required_visible_evidence": "Curved arms above shoulder line visible",
                "hard_negatives": ["non_flamenco"],
                "experiment_scope": "FT1_STATIC_IMAGE",
                "still_frame_sufficient": True,
            },
            {
                "concept_id": "zapateado",
                "canonical_fr": "zapateado",
                "family": "dynamic_motion",
                "en_description": "rapid rhythmic footwork sequence",
                "tr_aliases": ["ayak vuruşu"],
                "required_visible_evidence": "Ordered video sequence of foot strikes",
                "hard_negatives": ["braceo_pose"],
                "experiment_scope": "FT2_DYNAMIC_VIDEO",
                "still_frame_sufficient": False,
            },
        ],
        "anatomical_cue_schema": {"arm_carriage": ["curved_overhead", "not_visible_occluded"]},
        "rule_definitions": [],
    }
    custom_path.write_text(json.dumps(custom_payload), encoding="utf-8")
    custom_profile = load_domain_profile(custom_path)
    assert custom_profile.profile_id == "flamenco_test_v1"
    assert len(custom_profile.concepts) == 2
    assert custom_profile.still_frame_concepts("FT1_STATIC_IMAGE") == ("braceo_pose",)
    assert custom_profile.still_frame_concepts("FT2_DYNAMIC_VIDEO") == ()
