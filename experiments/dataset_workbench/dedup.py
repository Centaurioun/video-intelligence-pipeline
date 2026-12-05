"""4-tier exact and perceptual duplicate clustering preserving original lineage."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sqlite3
from types import MappingProxyType
from typing import Mapping

import numpy as np

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional pure-numpy fallback when PIL is absent
    Image = None  # type: ignore[assignment]

from gate0.identity import opaque_id
from gate0.split import relation_components

from dataset_workbench.media_io import DEFAULT_MAX_PIXELS, load_rgb_image


@dataclass(frozen=True)
class ImageFingerprints:
    """Canonical pixel digest and 64-bit perceptual hashes for an EXIF-transposed RGB image."""

    canonical_pixel_sha256: str
    dhash_hex: str
    phash_hex: str
    ahash_hex: str


@dataclass(frozen=True)
class DedupSummary:
    """Summary of a 4-tier duplicate clustering pass."""

    total_assets: int
    unique_clusters: int
    duplicate_clusters: int
    redundant_assets: int
    exact_byte_edges: int
    canonical_pixel_edges: int
    perceptual_edges: int
    cluster_id_by_asset_id: Mapping[str, str]


def _build_dct_matrix(size: int) -> np.ndarray:
    k = np.arange(size, dtype=np.float64)[:, None]
    i = np.arange(size, dtype=np.float64)[None, :]
    mat = np.cos(np.pi * k * (2.0 * i + 1.0) / (2.0 * size))
    mat[0, :] *= np.sqrt(1.0 / size)
    mat[1:, :] *= np.sqrt(2.0 / size)
    return mat


_DCT_32 = _build_dct_matrix(32)


def _to_contiguous_rgb(rgb: np.ndarray) -> np.ndarray:
    arr = np.asarray(rgb)
    if arr.ndim != 3 or arr.shape[2] != 3 or arr.shape[0] <= 0 or arr.shape[1] <= 0:
        raise ValueError(f"rgb must have non-empty shape (H, W, 3), got {arr.shape}")
    if arr.dtype != np.uint8:
        if not np.issubdtype(arr.dtype, np.integer) or int(arr.min()) < 0 or int(arr.max()) > 255:
            raise ValueError(f"rgb must be uint8 in [0, 255], got dtype={arr.dtype}")
        arr = arr.astype(np.uint8)
    return np.ascontiguousarray(arr)


def _resize_grayscale(rgb_arr: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    h, w = rgb_arr.shape[:2]
    if Image is not None:
        pil_gray = Image.frombytes("RGB", (w, h), rgb_arr.tobytes()).convert("L")
        resampling = getattr(Image, "Resampling", Image).LANCZOS
        resized = pil_gray.resize((target_w, target_h), resample=resampling)
        return np.asarray(resized, dtype=np.float64)

    # Pure-numpy bilinear fallback if Pillow is absent
    gray = (
        rgb_arr[:, :, 0] * 0.299
        + rgb_arr[:, :, 1] * 0.587
        + rgb_arr[:, :, 2] * 0.114
    )
    ys = np.linspace(0.0, max(0, h - 1), target_h)
    xs = np.linspace(0.0, max(0, w - 1), target_w)
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, h - 1)
    x1 = np.minimum(x0 + 1, w - 1)
    wy = (ys - y0)[:, None]
    wx = (xs - x0)[None, :]
    top = (1.0 - wx) * gray[y0[:, None], x0[None, :]] + wx * gray[y0[:, None], x1[None, :]]
    bot = (1.0 - wx) * gray[y1[:, None], x0[None, :]] + wx * gray[y1[:, None], x1[None, :]]
    return (1.0 - wy) * top + wy * bot


def _pack_64_bits_hex(bits: np.ndarray) -> str:
    flat = np.asarray(bits, dtype=np.uint8).reshape(-1)
    if flat.size != 64:
        raise ValueError(f"Expected 64 bits, got {flat.size}")
    value = 0
    for bit in flat.tolist():
        value = (value << 1) | int(bool(bit))
    return f"{value:016x}"


def compute_image_fingerprints(rgb: np.ndarray) -> ImageFingerprints:
    """Compute canonical RGB pixel SHA-256 plus 64-bit dHash, pHash (32x32 DCT), and aHash."""
    arr = _to_contiguous_rgb(rgb)
    canonical_pixel_sha256 = hashlib.sha256(arr.tobytes()).hexdigest()

    gray_8x8 = _resize_grayscale(arr, 8, 8)
    ahash_hex = _pack_64_bits_hex(gray_8x8 > float(gray_8x8.mean()))

    gray_9x8 = _resize_grayscale(arr, 9, 8)
    dhash_hex = _pack_64_bits_hex(gray_9x8[:, 1:] > gray_9x8[:, :-1])

    gray_32x32 = _resize_grayscale(arr, 32, 32)
    dct_2d = _DCT_32 @ gray_32x32 @ _DCT_32.T
    dct_low = dct_2d[:8, :8]
    ac_coeffs = dct_low.reshape(-1)[1:]
    med = float(np.median(ac_coeffs))
    phash_hex = _pack_64_bits_hex(dct_low > med)

    return ImageFingerprints(
        canonical_pixel_sha256=canonical_pixel_sha256,
        dhash_hex=dhash_hex,
        phash_hex=phash_hex,
        ahash_hex=ahash_hex,
    )


def hamming_distance_hex(hex_a: str, hex_b: str) -> int:
    """Compute bit-level Hamming distance between two equal-length hex hash strings."""
    if not isinstance(hex_a, str) or not isinstance(hex_b, str) or not hex_a:
        raise ValueError("Hash strings must be non-empty strings")
    if len(hex_a) != len(hex_b):
        raise ValueError(f"Hash length mismatch: {len(hex_a)} != {len(hex_b)}")
    return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()


def cluster_duplicates(
    db: sqlite3.Connection,
    *,
    phash_threshold: int = 8,
    dhash_threshold: int = 10,
    relaxed_phash_threshold: int | None = None,
    workspace_dir: Path | None = None,
    max_pixels: int = DEFAULT_MAX_PIXELS,
) -> DedupSummary:
    """Cluster exact and perceptual duplicates into assets.dup_cluster_id.

    Updates assets.dup_cluster_id (and missing fingerprint columns if workspace_dir is
    provided) ONLY. Never overwrites source_id, group_id, performer_group_id, or
    session_id, and never deletes files.
    """
    if phash_threshold < 0 or dhash_threshold < 0:
        raise ValueError("phash_threshold and dhash_threshold must be non-negative")
    eff_relaxed_phash = (
        (phash_threshold + 4 if phash_threshold > 0 else 0)
        if relaxed_phash_threshold is None
        else relaxed_phash_threshold
    )
    if eff_relaxed_phash < phash_threshold:
        raise ValueError("relaxed_phash_threshold must be >= phash_threshold")

    rows = db.execute(
        """
        SELECT asset_id, original_sha256, canonical_pixel_sha256,
               dhash_hex, phash_hex, ahash_hex, original_relpath_vault
        FROM assets
        ORDER BY asset_id ASC
        """
    ).fetchall()

    if not rows:
        return DedupSummary(
            total_assets=0,
            unique_clusters=0,
            duplicate_clusters=0,
            redundant_assets=0,
            exact_byte_edges=0,
            canonical_pixel_edges=0,
            perceptual_edges=0,
            cluster_id_by_asset_id=MappingProxyType({}),
        )

    records: list[dict[str, str | None]] = []
    backfilled: list[tuple[str, ImageFingerprints]] = []
    ws = Path(workspace_dir) if workspace_dir is not None else None

    for asset_id, orig_sha, pix_sha, dhash_hex, phash_hex, ahash_hex, rel_vault in rows:
        aid = str(asset_id)
        if (
            ws is not None
            and (
                not pix_sha
                or not dhash_hex
                or not phash_hex
                or not ahash_hex
            )
            and rel_vault
        ):
            rgb = load_rgb_image(ws / str(rel_vault), max_pixels=max_pixels)
            fp = compute_image_fingerprints(rgb)
            pix_sha = fp.canonical_pixel_sha256
            dhash_hex = fp.dhash_hex
            phash_hex = fp.phash_hex
            ahash_hex = fp.ahash_hex
            backfilled.append((aid, fp))

        records.append(
            {
                "asset_id": aid,
                "original_sha256": str(orig_sha),
                "canonical_pixel_sha256": str(pix_sha) if pix_sha else None,
                "dhash_hex": str(dhash_hex) if dhash_hex else None,
                "phash_hex": str(phash_hex) if phash_hex else None,
                "ahash_hex": str(ahash_hex) if ahash_hex else None,
            }
        )

    asset_ids = [rec["asset_id"] for rec in records if rec["asset_id"] is not None]
    edges: list[tuple[str, str]] = []

    # Tier 1: Exact byte SHA-256
    by_orig_sha: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        by_orig_sha[str(rec["original_sha256"])].append(str(rec["asset_id"]))
    exact_byte_edges = 0
    for members in by_orig_sha.values():
        if len(members) > 1:
            head = members[0]
            for other in members[1:]:
                edges.append((head, other))
                exact_byte_edges += 1

    # Tier 2: EXIF-transposed canonical RGB pixel SHA-256
    by_pix_sha: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        pix = rec["canonical_pixel_sha256"]
        if pix:
            by_pix_sha[pix].append(str(rec["asset_id"]))
    canonical_pixel_edges = 0
    for members in by_pix_sha.values():
        if len(members) > 1:
            head = members[0]
            for other in members[1:]:
                edges.append((head, other))
                canonical_pixel_edges += 1

    # Tier 3: Perceptual 64-bit pHash + dHash
    parsed_hashes: list[tuple[str, int, int | None]] = []
    for rec in records:
        ph = rec["phash_hex"]
        dh = rec["dhash_hex"]
        if ph is not None:
            parsed_hashes.append(
                (
                    str(rec["asset_id"]),
                    int(ph, 16),
                    int(dh, 16) if dh is not None else None,
                )
            )

    perceptual_edges = 0
    for idx, (aid_a, ph_a, dh_a) in enumerate(parsed_hashes):
        for aid_b, ph_b, dh_b in parsed_hashes[idx + 1 :]:
            p_dist = (ph_a ^ ph_b).bit_count()
            if p_dist <= phash_threshold:
                edges.append((aid_a, aid_b))
                perceptual_edges += 1
            elif (
                p_dist <= eff_relaxed_phash
                and dh_a is not None
                and dh_b is not None
                and (dh_a ^ dh_b).bit_count() <= dhash_threshold
            ):
                edges.append((aid_a, aid_b))
                perceptual_edges += 1

    components = relation_components(asset_ids, edges)
    cluster_id_by_asset: dict[str, str] = {}
    duplicate_clusters = 0
    for component in components:
        sorted_members = tuple(sorted(component))
        if len(sorted_members) > 1:
            duplicate_clusters += 1
        dup_cluster_id = opaque_id("dup", {"members": list(sorted_members)})
        for aid in sorted_members:
            cluster_id_by_asset[aid] = dup_cluster_id

    savepoint_name = "wb_dedup_cluster"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint_name}")
    try:
        for aid, fp in backfilled:
            db.execute(
                """
                UPDATE assets
                SET canonical_pixel_sha256 = ?,
                    dhash_hex = ?,
                    phash_hex = ?,
                    ahash_hex = ?
                WHERE asset_id = ?
                """,
                (
                    fp.canonical_pixel_sha256,
                    fp.dhash_hex,
                    fp.phash_hex,
                    fp.ahash_hex,
                    aid,
                ),
            )
        db.executemany(
            "UPDATE assets SET dup_cluster_id = ? WHERE asset_id = ?",
            [(dup_cid, aid) for aid, dup_cid in sorted(cluster_id_by_asset.items())],
        )
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        raise

    return DedupSummary(
        total_assets=len(asset_ids),
        unique_clusters=len(components),
        duplicate_clusters=duplicate_clusters,
        redundant_assets=len(asset_ids) - len(components),
        exact_byte_edges=exact_byte_edges,
        canonical_pixel_edges=canonical_pixel_edges,
        perceptual_edges=perceptual_edges,
        cluster_id_by_asset_id=MappingProxyType(cluster_id_by_asset),
    )


__all__ = [
    "DedupSummary",
    "ImageFingerprints",
    "cluster_duplicates",
    "compute_image_fingerprints",
    "hamming_distance_hex",
]
