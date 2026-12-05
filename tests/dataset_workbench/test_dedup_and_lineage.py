from __future__ import annotations

from contextlib import closing
from pathlib import Path
import stat

import numpy as np
from PIL import Image
import pytest

from dataset_workbench.dedup import (
    DedupSummary,
    ImageFingerprints,
    cluster_duplicates,
    compute_image_fingerprints,
    hamming_distance_hex,
)
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder
from gate0.split import relation_components


def _make_textured_scene_a(width: int = 320, height: int = 240) -> np.ndarray:
    """Create a structured asymmetric synthetic scene (dancer-like silhouette + stage bars)."""
    y, x = np.mgrid[0:height, 0:width]
    r = ((x * 210) // width + 30 * np.sin(y / 18.0)).clip(0, 255)
    g = ((y * 190) // height + 25 * np.cos(x / 22.0)).clip(0, 255)
    b = (160 - (x * 110) // width + 20 * np.sin((x + y) / 25.0)).clip(0, 255)
    img = np.stack([r, g, b], axis=-1).astype(np.uint8)
    # Asymmetric diagonal foreground figure + floor horizon + dark corner blocks
    img[195:, :, :] = (45, 38, 32)
    mask_torso = ((x - 150) ** 2) / (26.0**2) + ((y - 115) ** 2) / (52.0**2) <= 1.0
    img[mask_torso] = (235, 220, 210)
    mask_leg = (np.abs((y - 120) - 0.35 * (x - 150)) < 7) & (x >= 150) & (x <= 275)
    img[mask_leg] = (240, 225, 215)
    img[20:55, 20:90] = (15, 20, 40)
    return np.ascontiguousarray(img)


def _make_textured_scene_b(width: int = 320, height: int = 240) -> np.ndarray:
    """Create a distinctly different synthetic scene with opposite spatial structure."""
    y, x = np.mgrid[0:height, 0:width]
    checker = (((x // 32) + (y // 32)) % 2) * 140 + 40
    r = (240 - (y * 180) // height).clip(0, 255)
    g = checker.clip(0, 255)
    b = ((x * 220) // width).clip(0, 255)
    img = np.stack([r, g, b], axis=-1).astype(np.uint8)
    img[25:175, 210:285] = (20, 15, 25)
    img[15:50, 20:140] = (245, 240, 190)
    return np.ascontiguousarray(img)


def _inject_jpeg_com_marker(jpeg_bytes: bytes, comment: bytes) -> bytes:
    """Insert a JPEG COM (0xFFFE) marker right after SOI (0xFFD8) without touching DCT pixels."""
    assert jpeg_bytes[:2] == b"\xff\xd8"
    payload_len = len(comment) + 2
    marker = b"\xff\xfe" + payload_len.to_bytes(2, "big") + comment
    return jpeg_bytes[:2] + marker + jpeg_bytes[2:]


def test_recompressed_or_exif_altered_jpeg_shares_canonical_pixel_sha_and_dup_cluster(
    tmp_path: Path,
) -> None:
    src = tmp_path / "src"
    src.mkdir()

    arr = _make_textured_scene_a()
    jpg_a = src / "pose_exif_a.jpg"
    jpg_b = src / "pose_exif_b.jpg"

    exif_a = Image.Exif()
    exif_a[0x010E] = "camera_run_alpha"
    Image.fromarray(arr, mode="RGB").save(jpg_a, format="JPEG", quality=95, exif=exif_a.tobytes())

    # Alter JPEG metadata bytes without re-encoding DCT coefficients -> decoded pixels remain identical.
    raw_a = jpg_a.read_bytes()
    jpg_b.write_bytes(_inject_jpeg_com_marker(raw_a, b"repacked_mirror_copy_exif_beta"))
    assert jpg_a.read_bytes() != jpg_b.read_bytes()

    ws = tmp_path / "ws"
    with closing(open_workspace_db(ws)) as db:
        report = ingest_folder(db, ws, src)
        assert report.ingested_count == 2

        rows = db.execute(
            """
            SELECT asset_id, original_sha256, canonical_pixel_sha256,
                   dhash_hex, phash_hex, ahash_hex, dup_cluster_id
            FROM assets
            ORDER BY original_filename ASC
            """
        ).fetchall()
        assert len(rows) == 2
        (_, sha_a, pix_a, d_a, p_a, a_a, cid_a), (_, sha_b, pix_b, d_b, p_b, a_b, cid_b) = rows

        assert sha_a != sha_b
        assert pix_a == pix_b and len(pix_a) == 64
        assert d_a == d_b and len(d_a) == 16
        assert p_a == p_b and len(p_a) == 16
        assert a_a == a_b and len(a_a) == 16
        assert cid_a == cid_b and cid_a.startswith("dup_")


def test_cropped_and_brightened_near_duplicates_cluster_via_perceptual_hashes(
    tmp_path: Path,
) -> None:
    base = _make_textured_scene_a()
    bright = np.clip(base.astype(np.int16) + 22, 0, 255).astype(np.uint8)
    # 3% border crop resized back or unresized near-duplicate
    h, w = base.shape[:2]
    crop = base[6 : h - 6, 8 : w - 8].copy()
    distinct = _make_textured_scene_b()

    fp_base = compute_image_fingerprints(base)
    fp_bright = compute_image_fingerprints(bright)
    fp_crop = compute_image_fingerprints(crop)
    fp_distinct = compute_image_fingerprints(distinct)

    assert isinstance(fp_base, ImageFingerprints)
    assert fp_base.canonical_pixel_sha256 != fp_bright.canonical_pixel_sha256
    assert hamming_distance_hex(fp_base.phash_hex, fp_bright.phash_hex) <= 8
    assert (
        hamming_distance_hex(fp_base.phash_hex, fp_crop.phash_hex) <= 8
        or (
            hamming_distance_hex(fp_base.phash_hex, fp_crop.phash_hex) <= 12
            and hamming_distance_hex(fp_base.dhash_hex, fp_crop.dhash_hex) <= 10
        )
    )
    assert hamming_distance_hex(fp_base.phash_hex, fp_distinct.phash_hex) > 12

    src = tmp_path / "near_dups"
    src.mkdir()
    Image.fromarray(base, mode="RGB").save(src / "01_base.png")
    Image.fromarray(base, mode="RGB").save(src / "02_recompressed.jpg", format="JPEG", quality=70)
    Image.fromarray(bright, mode="RGB").save(src / "03_bright.png")
    Image.fromarray(crop, mode="RGB").save(src / "04_crop.png")
    Image.fromarray(distinct, mode="RGB").save(src / "05_distinct.png")

    ws = tmp_path / "ws"
    with closing(open_workspace_db(ws)) as db:
        report = ingest_folder(db, ws, src)
        assert report.ingested_count == 5

        summary = cluster_duplicates(db, phash_threshold=8, dhash_threshold=10)
        assert isinstance(summary, DedupSummary)
        assert summary.total_assets == 5
        assert summary.unique_clusters == 2

        rows = dict(
            db.execute("SELECT original_filename, dup_cluster_id FROM assets").fetchall()
        )
        assert rows["01_base.png"] == rows["02_recompressed.jpg"]
        assert rows["01_base.png"] == rows["03_bright.png"]
        assert rows["01_base.png"] == rows["04_crop.png"]
        assert rows["05_distinct.png"] != rows["01_base.png"]


def test_cluster_duplicates_preserves_original_lineage_and_never_deletes_files(
    tmp_path: Path,
) -> None:
    src = tmp_path / "studio_shoot"
    (src / "studio_a").mkdir(parents=True)
    (src / "studio_b").mkdir(parents=True)

    scene_a = _make_textured_scene_a()
    scene_b = _make_textured_scene_b()

    # Two distinct scenes in the same studio folder (share original group_id)
    Image.fromarray(scene_a, mode="RGB").save(src / "studio_a" / "pose_a.png")
    Image.fromarray(scene_b, mode="RGB").save(src / "studio_a" / "pose_b.png")
    # A near-duplicate of scene_a in a DIFFERENT studio folder (different group_id)
    Image.fromarray(scene_a, mode="RGB").save(src / "studio_b" / "pose_a_recompressed.jpg", format="JPEG", quality=75)

    ws = tmp_path / "ws"
    with closing(open_workspace_db(ws)) as db:
        ingest_folder(db, ws, src)

        # Assign shared performer_group_id to the two distinct scenes in studio_a
        db.execute(
            "UPDATE assets SET performer_group_id = 'pgrp_dancer_01' WHERE original_filename IN ('pose_a.png', 'pose_b.png')"
        )
        db.commit()

        before_lineage = {
            row[0]: row[1:]
            for row in db.execute(
                """
                SELECT original_filename, source_id, group_id, performer_group_id, session_id, original_relpath_vault
                FROM assets
                """
            ).fetchall()
        }

        summary = cluster_duplicates(db)
        assert summary.total_assets == 3
        assert summary.unique_clusters == 2

        after_rows = {
            row[0]: row[1:]
            for row in db.execute(
                """
                SELECT original_filename, source_id, group_id, performer_group_id, session_id, dup_cluster_id, asset_id
                FROM assets
                """
            ).fetchall()
        }

        # Original lineage columns remain verbatim and distinct from dup_cluster_id
        for fname, before in before_lineage.items():
            src_id, grp_id, pgrp_id, sess_id, rel_vault = before
            a_src, a_grp, a_pgrp, a_sess, dup_cid, _ = after_rows[fname]
            assert (a_src, a_grp, a_pgrp, a_sess) == (src_id, grp_id, pgrp_id, sess_id)
            assert dup_cid is not None and dup_cid.startswith("dup_")
            assert dup_cid not in (a_src, a_grp, a_pgrp, a_sess)

            # Never deletes or unlocks immutable vault files
            vault_file = ws / rel_vault
            assert vault_file.exists()
            assert stat.S_IMODE(vault_file.stat().st_mode) == 0o444

        # pose_a and pose_b have DIFFERENT dup_cluster_ids, yet share performer_group_id + group_id
        assert after_rows["pose_a.png"][4] != after_rows["pose_b.png"][4]
        assert after_rows["pose_a.png"][4] == after_rows["pose_a_recompressed.jpg"][4]
        assert after_rows["pose_a.png"][1] != after_rows["pose_a_recompressed.jpg"][1]

        # Transitive relation_components over group_id + performer_group_id + dup_cluster_id
        # collapses all three (pose_a <-> pose_b via group/performer, pose_a <-> pose_a_recompressed via dup_cluster_id)
        all_assets = db.execute(
            "SELECT asset_id, group_id, performer_group_id, dup_cluster_id FROM assets"
        ).fetchall()
        asset_ids = [r[0] for r in all_assets]
        edges: list[tuple[str, str]] = []
        for idx, (aid1, g1, p1, d1) in enumerate(all_assets):
            for aid2, g2, p2, d2 in all_assets[idx + 1 :]:
                if g1 == g2 or p1 == p2 or d1 == d2:
                    edges.append((aid1, aid2))
        comps = relation_components(asset_ids, edges)
        assert len(comps) == 1 and set(comps[0]) == set(asset_ids)


def test_cluster_duplicates_backfills_missing_fingerprints_and_handles_empty_db(
    tmp_path: Path,
) -> None:
    ws = tmp_path / "ws_empty"
    with closing(open_workspace_db(ws)) as db:
        empty_summary = cluster_duplicates(db)
        assert empty_summary.total_assets == 0
        assert empty_summary.unique_clusters == 0

    src = tmp_path / "src"
    src.mkdir()
    arr = _make_textured_scene_a()
    Image.fromarray(arr, mode="RGB").save(src / "img_1.png")
    Image.fromarray(arr, mode="RGB").save(src / "img_2.jpg", format="JPEG", quality=80)

    ws2 = tmp_path / "ws_backfill"
    with closing(open_workspace_db(ws2)) as db:
        ingest_folder(db, ws2, src)
        # Simulate pre-dedup rows with cleared fingerprint columns
        db.execute(
            """
            UPDATE assets
            SET canonical_pixel_sha256 = NULL,
                dhash_hex = NULL,
                phash_hex = NULL,
                ahash_hex = NULL,
                dup_cluster_id = NULL
            """
        )
        db.commit()

        summary = cluster_duplicates(db, workspace_dir=ws2)
        assert summary.total_assets == 2
        assert summary.unique_clusters == 1
        rows = db.execute(
            "SELECT canonical_pixel_sha256, dhash_hex, phash_hex, ahash_hex, dup_cluster_id FROM assets"
        ).fetchall()
        for pix, dh, ph, ah, dcid in rows:
            assert pix is not None and len(pix) == 64
            assert dh is not None and len(dh) == 16
            assert ph is not None and len(ph) == 16
            assert ah is not None and len(ah) == 16
            assert dcid is not None and dcid.startswith("dup_")
        assert rows[0][4] == rows[1][4]
