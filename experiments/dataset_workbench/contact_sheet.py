"""Numbered 4/6/9/12 blind contact-sheet builder with aspect-preserving matte & metadata stripping."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import random
import sqlite3
from pathlib import Path
from typing import Literal, Sequence

import numpy as np

from gate0.identity import opaque_id
from gate1.canonical_json import sha256_digest

from dataset_workbench.media_io import load_rgb_image, save_stripped_image
from dataset_workbench.profiles import DomainProfile

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # pragma: no cover - optional fallback when PIL is absent
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFont = None  # type: ignore[assignment]

GRID_DIMENSIONS: dict[int, tuple[int, int]] = {
    4: (2, 2),
    6: (3, 2),
    9: (3, 3),
    12: (4, 3),
}
MATTE_GRAY_RGB: tuple[int, int, int] = (128, 128, 128)  # #808080
LOW_SOURCE_RESOLUTION_SHORT_SIDE_PX = 256
TEXT_OVERLAY_LEAKAGE_RISK = "TEXT_OVERLAY_LEAKAGE_RISK"
_BADGE_STRIP_HEIGHT_PX = 40

# Minimal 5x7 uppercase bitmap font fallback if Pillow is unavailable
_BITMAP_5X7: dict[str, tuple[str, ...]] = {
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
}


@dataclass(frozen=True)
class ContactSheetTile:
    """Single numbered tile placement on a blind contact sheet."""

    slot_id: str
    tile_index: int
    asset_id: str
    low_source_resolution: bool
    flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ContactSheetRecord:
    """Persisted blind contact sheet metadata and ordered tile mapping."""

    sheet_id: str
    profile_id: str
    profile_sha256: str
    grid_size: int
    presentation_seed: str | None
    session_variant_id: str | None
    image_relpath: str
    sheet_sha256: str
    tiles: tuple[ContactSheetTile, ...]
    created_at: str
    warnings: tuple[str, ...] = ()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resize_down_only(rgb: np.ndarray, *, max_w: int, max_h: int) -> np.ndarray:
    src_h, src_w = int(rgb.shape[0]), int(rgb.shape[1])
    scale = min(1.0, max_w / src_w, max_h / src_h)
    if scale >= 1.0:
        return rgb
    dst_w = max(1, min(max_w, round(src_w * scale)))
    dst_h = max(1, min(max_h, round(src_h * scale)))
    if Image is not None:
        pil_img = Image.frombytes("RGB", (src_w, src_h), rgb.tobytes())
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        resized = pil_img.resize((dst_w, dst_h), resample=resampling)
        return np.ascontiguousarray(np.asarray(resized, dtype=np.uint8))
    y_idx = np.linspace(0, src_h - 1, dst_h).astype(int)
    x_idx = np.linspace(0, src_w - 1, dst_w).astype(int)
    return np.ascontiguousarray(rgb[np.ix_(y_idx, x_idx)])


def _draw_slot_badges_pil(
    canvas: np.ndarray,
    placements: Sequence[tuple[int, int, str]],
    *,
    badge_h: int,
) -> np.ndarray:
    assert Image is not None and ImageDraw is not None and ImageFont is not None
    img = Image.frombytes("RGB", (canvas.shape[1], canvas.shape[0]), canvas.tobytes())
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=20)
    except TypeError:  # pragma: no cover
        font = ImageFont.load_default()

    for x0, y0, slot_id in placements:
        box = (x0 + 4, y0 + 4, x0 + 68, y0 + badge_h - 4)
        draw.rectangle(box, fill=(16, 16, 16), outline=(245, 245, 245), width=1)
        draw.text((x0 + 14, y0 + 8), slot_id, fill=(255, 255, 255), font=font)
    return np.ascontiguousarray(np.asarray(img, dtype=np.uint8))


def _draw_slot_badges_numpy(
    canvas: np.ndarray,
    placements: Sequence[tuple[int, int, str]],
    *,
    badge_h: int,
) -> np.ndarray:  # pragma: no cover - fallback when PIL absent
    out = canvas.copy()
    scale = 3
    for x0, y0, slot_id in placements:
        bx0, by0 = x0 + 4, y0 + 4
        bx1, by1 = x0 + 68, y0 + badge_h - 4
        out[by0:by1, bx0:bx1] = (16, 16, 16)
        out[by0, bx0:bx1] = (245, 245, 245)
        out[by1 - 1, bx0:bx1] = (245, 245, 245)
        out[by0:by1, bx0] = (245, 245, 245)
        out[by0:by1, bx1 - 1] = (245, 245, 245)
        cx = bx0 + 8
        cy = by0 + 5
        for ch in slot_id:
            glyph = _BITMAP_5X7.get(ch)
            if glyph is not None:
                for r_idx, row_bits in enumerate(glyph):
                    for c_idx, bit in enumerate(row_bits):
                        if bit == "1":
                            py0 = cy + r_idx * scale
                            px0 = cx + c_idx * scale
                            out[py0 : py0 + scale, px0 : px0 + scale] = (255, 255, 255)
            cx += 6 * scale
    return out


def build_contact_sheet(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    asset_ids: Sequence[str] | None = None,
    grid_size: Literal[4, 6, 9, 12] = 6,
    presentation_seed: str | None = None,
    cell_size: int = 640,
    session_variant_id: str | None = None,
) -> ContactSheetRecord:
    """Build a blind, metadata-stripped, numbered 4/6/9/12 contact sheet."""
    if isinstance(grid_size, bool) or grid_size not in GRID_DIMENSIONS:
        raise ValueError(f"INVALID_GRID_SIZE:{grid_size!r}; expected one of (4, 6, 9, 12)")
    if isinstance(cell_size, bool) or not isinstance(cell_size, int) or cell_size < 128:
        raise ValueError(f"INVALID_CELL_SIZE:{cell_size!r}; expected int >= 128")
    if presentation_seed is not None and (not isinstance(presentation_seed, str) or not presentation_seed):
        raise ValueError("presentation_seed must be a non-empty string or None")
    if session_variant_id is not None and (not isinstance(session_variant_id, str) or not session_variant_id):
        raise ValueError("session_variant_id must be a non-empty string or None")

    ws = Path(workspace_dir)
    if asset_ids is None:
        rows = db.execute(
            """
            SELECT a.asset_id
            FROM assets a
            JOIN asset_rights r ON a.asset_id = r.asset_id
            WHERE r.third_party_ai_processing_eligible = 1 AND r.pii_redacted = 1
            ORDER BY a.asset_id
            LIMIT ?
            """,
            (int(grid_size),),
        ).fetchall()
        selected = [str(r[0]) for r in rows]
        if not selected:
            total_assets = int(db.execute("SELECT COUNT(*) FROM assets").fetchone()[0])
            if total_assets > 0:
                raise ValueError(
                    "THIRD_PARTY_AI_ELIGIBILITY_REQUIRED: no assets with third_party_ai_processing_eligible=True"
                )
            raise ValueError("NO_ASSETS_FOR_CONTACT_SHEET")
    else:
        selected = [str(aid) for aid in asset_ids]
        if not selected:
            raise ValueError("EMPTY_ASSET_IDS")
        if len(set(selected)) != len(selected):
            raise ValueError("DUPLICATE_ASSET_ID")
        if len(selected) > grid_size:
            raise ValueError(f"TOO_MANY_ASSETS_FOR_GRID:{len(selected)}>{grid_size}")

    asset_records: dict[str, tuple[str, int, int, int]] = {}
    for aid in selected:
        row = db.execute(
            """
            SELECT a.original_relpath_vault, a.width, a.height, a.has_burned_in_text_overlay,
                   r.third_party_ai_processing_eligible, r.pii_redacted
            FROM assets a
            LEFT JOIN asset_rights r ON a.asset_id = r.asset_id
            WHERE a.asset_id = ?
            """,
            (aid,),
        ).fetchone()
        if row is None:
            raise ValueError(f"UNKNOWN_ASSET_ID:{aid}")
        relpath, width, height, text_overlay, ai_ok, pii_ok = row
        if ai_ok != 1:
            raise ValueError(
                f"THIRD_PARTY_AI_ELIGIBILITY_REQUIRED: asset {aid} is not eligible for third-party AI processing"
            )
        if pii_ok != 1:
            raise ValueError(f"PII_REDACTED_REQUIRED: asset {aid} requires pii_redacted=True")
        asset_records[aid] = (str(relpath), int(width), int(height), int(text_overlay or 0))

    if presentation_seed is not None or session_variant_id is not None:
        ordered = sorted(selected)
        seed_hex = sha256_digest(
            {
                "asset_ids": ordered,
                "presentation_seed": presentation_seed,
                "session_variant_id": session_variant_id,
            }
        )
        random.Random(seed_hex).shuffle(ordered)
    else:
        ordered = list(selected)

    cols, rows_count = GRID_DIMENSIONS[grid_size]
    sheet_w = cols * cell_size
    sheet_h = rows_count * cell_size
    badge_h = _BADGE_STRIP_HEIGHT_PX
    avail_w = cell_size
    avail_h = cell_size - badge_h

    canvas = np.full((sheet_h, sheet_w, 3), MATTE_GRAY_RGB, dtype=np.uint8)
    tiles: list[ContactSheetTile] = []
    badge_placements: list[tuple[int, int, str]] = []

    for idx, aid in enumerate(ordered):
        slot_id = f"T{idx + 1:02d}"
        relpath, _, _, text_overlay = asset_records[aid]
        rgb = load_rgb_image(ws / relpath)
        src_h, src_w = int(rgb.shape[0]), int(rgb.shape[1])
        low_res = min(src_w, src_h) < LOW_SOURCE_RESOLUTION_SHORT_SIDE_PX
        flags: list[str] = []
        if low_res:
            flags.append("LOW_SOURCE_RESOLUTION")
        if text_overlay:
            flags.append(TEXT_OVERLAY_LEAKAGE_RISK)

        tile_rgb = _resize_down_only(rgb, max_w=avail_w, max_h=avail_h)
        dst_h, dst_w = int(tile_rgb.shape[0]), int(tile_rgb.shape[1])

        col_idx = idx % cols
        row_idx = idx // cols
        x0 = col_idx * cell_size
        y0 = row_idx * cell_size
        ox = x0 + (avail_w - dst_w) // 2
        oy = y0 + badge_h + (avail_h - dst_h) // 2
        canvas[oy : oy + dst_h, ox : ox + dst_w] = tile_rgb

        badge_placements.append((x0, y0, slot_id))
        tiles.append(
            ContactSheetTile(
                slot_id=slot_id,
                tile_index=idx,
                asset_id=aid,
                low_source_resolution=low_res,
                flags=tuple(flags),
            )
        )

    if Image is not None and ImageDraw is not None and ImageFont is not None:
        canvas = _draw_slot_badges_pil(canvas, badge_placements, badge_h=badge_h)
    else:  # pragma: no cover
        canvas = _draw_slot_badges_numpy(canvas, badge_placements, badge_h=badge_h)

    sheet_id = opaque_id(
        "sht",
        {
            "profile_id": profile.profile_id,
            "profile_sha256": profile.profile_sha256,
            "grid_size": int(grid_size),
            "presentation_seed": presentation_seed,
            "session_variant_id": session_variant_id,
            "cell_size": int(cell_size),
            "ordered_assets": ordered,
        },
    )
    image_relpath = Path("cache/sheets") / f"{sheet_id}.png"
    image_abs = ws / image_relpath
    save_stripped_image(canvas, image_abs, fmt="PNG")
    sheet_sha256 = hashlib.sha256(image_abs.read_bytes()).hexdigest()
    created_at = _utc_now_iso()

    with db:
        db.execute(
            """
            INSERT INTO contact_sheets (
                sheet_id, profile_id, profile_sha256, grid_size,
                presentation_seed, session_variant_id, image_relpath,
                sheet_sha256, prompt_sha256, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            ON CONFLICT(sheet_id) DO UPDATE SET
                profile_id = excluded.profile_id,
                profile_sha256 = excluded.profile_sha256,
                grid_size = excluded.grid_size,
                presentation_seed = excluded.presentation_seed,
                session_variant_id = excluded.session_variant_id,
                image_relpath = excluded.image_relpath,
                sheet_sha256 = excluded.sheet_sha256,
                created_at = excluded.created_at
            """,
            (
                sheet_id,
                profile.profile_id,
                profile.profile_sha256,
                int(grid_size),
                presentation_seed,
                session_variant_id,
                image_relpath.as_posix(),
                sheet_sha256,
                created_at,
            ),
        )
        db.execute("DELETE FROM contact_sheet_tiles WHERE sheet_id = ?", (sheet_id,))
        for tile in tiles:
            db.execute(
                """
                INSERT INTO contact_sheet_tiles (
                    sheet_id, slot_id, tile_index, asset_id, low_source_resolution
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    sheet_id,
                    tile.slot_id,
                    tile.tile_index,
                    tile.asset_id,
                    int(tile.low_source_resolution),
                ),
            )

    sheet_warnings: list[str] = []
    if any(t.low_source_resolution for t in tiles):
        sheet_warnings.append("LOW_SOURCE_RESOLUTION")
    if any(TEXT_OVERLAY_LEAKAGE_RISK in t.flags for t in tiles):
        sheet_warnings.append(TEXT_OVERLAY_LEAKAGE_RISK)

    return ContactSheetRecord(
        sheet_id=sheet_id,
        profile_id=profile.profile_id,
        profile_sha256=profile.profile_sha256,
        grid_size=int(grid_size),
        presentation_seed=presentation_seed,
        session_variant_id=session_variant_id,
        image_relpath=image_relpath.as_posix(),
        sheet_sha256=sheet_sha256,
        tiles=tuple(tiles),
        created_at=created_at,
        warnings=tuple(sheet_warnings),
    )


def build_session_permuted_sheets(
    db: sqlite3.Connection,
    workspace_dir: Path,
    profile: DomainProfile,
    *,
    batch_asset_ids: Sequence[str],
    grid_size: Literal[4, 6, 9, 12] = 6,
    session_ids: Sequence[str],
    cell_size: int = 640,
    presentation_seed: str | None = None,
) -> list[ContactSheetRecord]:
    """Build deterministic per-session permuted sheets (seed_{batch,session}) for anti-position-bias."""
    if isinstance(batch_asset_ids, (str, bytes)):
        raise ValueError("batch_asset_ids must be a sequence of asset_id strings")
    batch_list = [str(aid) for aid in batch_asset_ids]
    if not batch_list:
        raise ValueError("EMPTY_ASSET_IDS")
    if isinstance(session_ids, (str, bytes)):
        raise ValueError("session_ids must be a sequence of session_id strings")

    clean_sessions: list[str] = []
    seen_sessions: set[str] = set()
    for raw_sid in session_ids:
        if not isinstance(raw_sid, str) or not raw_sid.strip():
            raise ValueError("INVALID_SESSION_ID: session_id must be a non-empty string")
        sid = raw_sid.strip()
        if sid in seen_sessions:
            raise ValueError(f"DUPLICATE_SESSION_ID:{sid}")
        seen_sessions.add(sid)
        clean_sessions.append(sid)

    if not clean_sessions:
        raise ValueError("EMPTY_SESSION_IDS")
    if presentation_seed is not None and (not isinstance(presentation_seed, str) or not presentation_seed):
        raise ValueError("presentation_seed must be a non-empty string or None")

    batch_seed = presentation_seed or sha256_digest(
        {
            "batch_asset_ids": sorted(batch_list),
            "grid_size": int(grid_size),
        }
    )
    return [
        build_contact_sheet(
            db,
            workspace_dir,
            profile,
            asset_ids=batch_list,
            grid_size=grid_size,
            presentation_seed=batch_seed,
            cell_size=cell_size,
            session_variant_id=sid,
        )
        for sid in clean_sessions
    ]


__all__ = [
    "ContactSheetRecord",
    "ContactSheetTile",
    "GRID_DIMENSIONS",
    "LOW_SOURCE_RESOLUTION_SHORT_SIDE_PX",
    "MATTE_GRAY_RGB",
    "TEXT_OVERLAY_LEAKAGE_RISK",
    "build_contact_sheet",
    "build_session_permuted_sheets",
]
