"""Immutable local media vault intake and non-fabricated rights governance."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import sqlite3
from typing import Any

from eg2_research.contracts import RightsRecord
from gate0.identity import opaque_id

from dataset_workbench.dedup import cluster_duplicates, compute_image_fingerprints
from dataset_workbench.media_io import (
    DEFAULT_MAX_PIXELS,
    SUPPORTED_IMAGE_EXTENSIONS,
    extract_safe_local_metadata,
    load_rgb_image,
    make_thumbnail_rgb,
    save_stripped_image,
)


@dataclass(frozen=True)
class IntakeReport:
    """Summary of an idempotent folder intake pass."""

    ingested_count: int
    skipped_existing: int
    rejected_symlinks: int
    asset_ids: tuple[str, ...]


def sha256_file(path: Path, *, chunk_size: int = 1024 * 1024) -> str:
    """Compute lowercase SHA-256 hex digest of a file via 1 MiB streaming chunks."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _copy_immutable_atomic(src_path: Path, dest_path: Path) -> None:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(dest_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with src_path.open("rb") as src_fh:
            while True:
                chunk = src_fh.read(1024 * 1024)
                if not chunk:
                    break
                view = memoryview(chunk)
                written = 0
                while written < len(view):
                    written += os.write(fd, view[written:])
        os.fsync(fd)
    except Exception:
        os.close(fd)
        dest_path.unlink(missing_ok=True)
        raise
    os.close(fd)
    os.chmod(dest_path, 0o444)


def _scan_source_candidates(source_dir: Path) -> tuple[list[Path], int]:
    root = source_dir.resolve()
    candidates: list[Path] = []
    rejected_symlinks = 0

    for current_root, dirnames, filenames in os.walk(source_dir, followlinks=False):
        current_path = Path(current_root)
        # Keep traversal deterministic and block symlinked directories outside root.
        safe_dirnames: list[str] = []
        for dname in sorted(dirnames):
            dpath = current_path / dname
            if dpath.is_symlink():
                if not dpath.resolve().is_relative_to(root):
                    rejected_symlinks += 1
                continue
            safe_dirnames.append(dname)
        dirnames[:] = safe_dirnames

        for fname in sorted(filenames):
            fpath = current_path / fname
            if fpath.is_symlink():
                resolved = fpath.resolve()
                if not resolved.is_relative_to(root):
                    rejected_symlinks += 1
                    continue
                if not resolved.exists() or not resolved.is_file():
                    rejected_symlinks += 1
                    continue
            if fpath.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
                continue
            candidates.append(fpath)

    return candidates, rejected_symlinks


def ingest_folder(
    db: sqlite3.Connection,
    workspace_dir: Path,
    source_dir: Path,
    *,
    default_source_domain: str = "manual_local",
    max_pixels: int = DEFAULT_MAX_PIXELS,
) -> IntakeReport:
    """Scan a folder and immutably ingest supported images into the custody vault."""
    ws = Path(workspace_dir)
    src = Path(source_dir)
    if not src.exists() or not src.is_dir():
        raise NotADirectoryError(f"SOURCE_DIR_NOT_FOUND:{src}")
    if not isinstance(default_source_domain, str) or not default_source_domain.strip():
        raise ValueError("default_source_domain must be a non-empty string")

    src_root = src.resolve()
    candidates, rejected_symlinks = _scan_source_candidates(src)

    ingested_ids: list[str] = []
    skipped_existing = 0
    created_files: list[Path] = []
    savepoint_name = "wb_ingest_batch"
    outer_tx = db.in_transaction
    db.execute(f"SAVEPOINT {savepoint_name}")

    try:
        for fpath in candidates:
            file_sha256 = sha256_file(fpath)
            existing = db.execute(
                "SELECT asset_id FROM assets WHERE original_sha256 = ?",
                (file_sha256,),
            ).fetchone()
            if existing is not None:
                skipped_existing += 1
                continue

            # Decode & validate pixel cap/integrity BEFORE creating vault files or DB rows.
            rgb = load_rgb_image(fpath, max_pixels=max_pixels)
            height, width = int(rgb.shape[0]), int(rgb.shape[1])
            fingerprints = compute_image_fingerprints(rgb)
            canonical_pixel_sha256 = fingerprints.canonical_pixel_sha256

            asset_id = opaque_id("ast", {"original_sha256": file_sha256})
            ext = fpath.suffix.lower()
            vault_relpath = Path("vault/originals") / f"{asset_id}{ext}"
            thumb_relpath = Path("cache/thumbs") / f"{asset_id}.png"
            vault_abs = ws / vault_relpath
            thumb_abs = ws / thumb_relpath

            _copy_immutable_atomic(fpath, vault_abs)
            created_files.append(vault_abs)

            thumb_rgb = make_thumbnail_rgb(rgb, max_dim=384)
            save_stripped_image(thumb_rgb, thumb_abs, fmt="PNG")
            created_files.append(thumb_abs)

            rel_source = str(fpath.resolve().relative_to(src_root))
            rel_parent = str(fpath.resolve().parent.relative_to(src_root))
            source_id = opaque_id(
                "src",
                {
                    "source_domain": default_source_domain.strip(),
                    "original_sha256": file_sha256,
                },
            )
            group_id = opaque_id(
                "grp",
                {
                    "source_domain": default_source_domain.strip(),
                    "rel_parent": rel_parent,
                },
            )
            performer_group_id = f"pgrp_{asset_id[4:16]}"
            session_id = f"sess_{asset_id[4:16]}"
            mime_type, _ = mimetypes.guess_type(fpath.name)

            local_meta: dict[str, Any] = extract_safe_local_metadata(fpath)
            local_meta["original_filename"] = fpath.name
            local_meta["original_relpath_source"] = rel_source
            local_meta["source_domain"] = default_source_domain.strip()

            now_iso = _utc_now_iso()
            db.execute(
                """
                INSERT INTO assets (
                    asset_id, original_sha256, canonical_pixel_sha256,
                    original_relpath_vault, thumb_relpath, original_filename,
                    source_domain, source_id, source_revision_sha256,
                    group_id, performer_group_id, session_id,
                    derived_from_asset_id, dhash_hex, phash_hex, ahash_hex,
                    width, height, mime_type,
                    has_burned_in_text_overlay, metadata_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    asset_id,
                    file_sha256,
                    canonical_pixel_sha256,
                    vault_relpath.as_posix(),
                    thumb_relpath.as_posix(),
                    fpath.name,
                    default_source_domain.strip(),
                    source_id,
                    file_sha256,
                    group_id,
                    performer_group_id,
                    session_id,
                    fingerprints.dhash_hex,
                    fingerprints.phash_hex,
                    fingerprints.ahash_hex,
                    width,
                    height,
                    mime_type or "application/octet-stream",
                    json.dumps(local_meta, sort_keys=True),
                    now_iso,
                ),
            )
            db.execute(
                """
                INSERT INTO asset_rights (
                    asset_id, catalogue_eligible, eval_eligible,
                    third_party_ai_processing_eligible, training_eligible,
                    minors_excluded, pii_redacted, derived_artifact_cleared,
                    license_or_grant_ref, retention_deletion_ref, updated_at
                ) VALUES (?, 1, 0, 0, 0, 0, 1, 0, ?, NULL, ?)
                """,
                (asset_id, "owner_manual_catalogue_unverified", now_iso),
            )
            searchable = " ".join(
                [asset_id, fpath.stem, fpath.name, default_source_domain.strip()]
            )
            db.execute(
                "INSERT INTO assets_fts (asset_id, searchable_text) VALUES (?, ?)",
                (asset_id, searchable),
            )
            ingested_ids.append(asset_id)

        if (
            ingested_ids
            or db.execute("SELECT 1 FROM assets WHERE dup_cluster_id IS NULL LIMIT 1").fetchone()
            is not None
        ):
            cluster_duplicates(db)

        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        if not outer_tx:
            db.commit()
    except Exception:
        db.execute(f"ROLLBACK TO SAVEPOINT {savepoint_name}")
        db.execute(f"RELEASE SAVEPOINT {savepoint_name}")
        for created in reversed(created_files):
            if created.exists():
                try:
                    os.chmod(created, 0o644)
                except OSError:
                    pass
                created.unlink(missing_ok=True)
        raise

    return IntakeReport(
        ingested_count=len(ingested_ids),
        skipped_existing=skipped_existing,
        rejected_symlinks=rejected_symlinks,
        asset_ids=tuple(ingested_ids),
    )


def update_asset_rights(
    db: sqlite3.Connection,
    asset_id: str,
    *,
    catalogue_eligible: bool,
    eval_eligible: bool,
    third_party_ai_processing_eligible: bool,
    training_eligible: bool,
    minors_excluded: bool,
    license_or_grant_ref: str,
    derived_artifact_cleared: bool = False,
    retention_deletion_ref: str | None = None,
    pii_redacted: bool = True,
) -> RightsRecord:
    """Validate orthogonal rights flags (never fabricating clearances) and persist."""
    for name, val in (
        ("catalogue_eligible", catalogue_eligible),
        ("eval_eligible", eval_eligible),
        ("third_party_ai_processing_eligible", third_party_ai_processing_eligible),
        ("training_eligible", training_eligible),
        ("minors_excluded", minors_excluded),
        ("derived_artifact_cleared", derived_artifact_cleared),
        ("pii_redacted", pii_redacted),
    ):
        if not isinstance(val, bool):
            raise ValueError(f"{name} must be a bool")

    if not isinstance(license_or_grant_ref, str) or not license_or_grant_ref.strip():
        raise ValueError("LICENSE_OR_GRANT_REF_REQUIRED: license_or_grant_ref must be non-empty")
    clean_grant_ref = license_or_grant_ref.strip()

    if (eval_eligible or training_eligible) and not minors_excluded:
        raise ValueError(
            "MINORS_EXCLUDED_REQUIRED: eval_eligible and training_eligible require minors_excluded=True"
        )
    if third_party_ai_processing_eligible and not pii_redacted:
        raise ValueError(
            "PII_REDACTED_REQUIRED: third_party_ai_processing_eligible requires pii_redacted=True"
        )
    if training_eligible and not derived_artifact_cleared:
        raise ValueError(
            "DERIVED_ARTIFACT_CLEARED_REQUIRED: training_eligible requires derived_artifact_cleared=True"
        )
    clean_retention_ref: str | None = None
    if retention_deletion_ref is not None:
        if not isinstance(retention_deletion_ref, str):
            raise ValueError("retention_deletion_ref must be a str or None")
        if retention_deletion_ref.strip():
            clean_retention_ref = retention_deletion_ref.strip()
    if training_eligible and clean_retention_ref is None:
        raise ValueError(
            "RETENTION_DELETION_REF_REQUIRED: training_eligible requires non-empty retention_deletion_ref"
        )

    exists = db.execute("SELECT 1 FROM assets WHERE asset_id = ?", (asset_id,)).fetchone()
    if exists is None:
        raise ValueError(f"UNKNOWN_ASSET_ID:{asset_id}")

    now_iso = _utc_now_iso()
    with db:
        db.execute(
            """
            INSERT INTO asset_rights (
                asset_id, catalogue_eligible, eval_eligible,
                third_party_ai_processing_eligible, training_eligible,
                minors_excluded, pii_redacted, derived_artifact_cleared,
                license_or_grant_ref, retention_deletion_ref, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(asset_id) DO UPDATE SET
                catalogue_eligible = excluded.catalogue_eligible,
                eval_eligible = excluded.eval_eligible,
                third_party_ai_processing_eligible = excluded.third_party_ai_processing_eligible,
                training_eligible = excluded.training_eligible,
                minors_excluded = excluded.minors_excluded,
                pii_redacted = excluded.pii_redacted,
                derived_artifact_cleared = excluded.derived_artifact_cleared,
                license_or_grant_ref = excluded.license_or_grant_ref,
                retention_deletion_ref = excluded.retention_deletion_ref,
                updated_at = excluded.updated_at
            """,
            (
                asset_id,
                int(catalogue_eligible),
                int(eval_eligible),
                int(third_party_ai_processing_eligible),
                int(training_eligible),
                int(minors_excluded),
                int(pii_redacted),
                int(derived_artifact_cleared),
                clean_grant_ref,
                clean_retention_ref,
                now_iso,
            ),
        )

    return RightsRecord(
        rights_cleared=bool(eval_eligible or training_eligible),
        training_cleared=bool(training_eligible),
        cloud_transfer_cleared=bool(third_party_ai_processing_eligible),
        minors_excluded=bool(minors_excluded),
        license_or_grant_ref=clean_grant_ref,
        pii_redacted=bool(pii_redacted),
        derived_artifact_cleared=bool(derived_artifact_cleared),
        retention_deletion_ref=clean_retention_ref,
    )


__all__ = [
    "IntakeReport",
    "ingest_folder",
    "sha256_file",
    "update_asset_rights",
]
