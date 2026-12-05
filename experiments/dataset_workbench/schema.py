"""SQLite custody workspace schema for the Dataset Workbench."""
from __future__ import annotations

from pathlib import Path
import sqlite3

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS assets (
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

CREATE INDEX IF NOT EXISTS idx_assets_dup_cluster ON assets(dup_cluster_id);
CREATE INDEX IF NOT EXISTS idx_assets_group_id ON assets(group_id);
CREATE INDEX IF NOT EXISTS idx_assets_performer_group_id ON assets(performer_group_id);

CREATE TABLE IF NOT EXISTS asset_rights (
    asset_id TEXT PRIMARY KEY REFERENCES assets(asset_id) ON DELETE CASCADE,
    catalogue_eligible INTEGER NOT NULL DEFAULT 1,
    eval_eligible INTEGER NOT NULL DEFAULT 0,
    third_party_ai_processing_eligible INTEGER NOT NULL DEFAULT 0,
    training_eligible INTEGER NOT NULL DEFAULT 0,
    minors_excluded INTEGER NOT NULL DEFAULT 0,
    pii_redacted INTEGER NOT NULL DEFAULT 1,
    derived_artifact_cleared INTEGER NOT NULL DEFAULT 0,
    license_or_grant_ref TEXT NOT NULL,
    retention_deletion_ref TEXT,
    updated_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS assets_fts USING fts5(
    asset_id UNINDEXED,
    searchable_text,
    tokenize='unicode61'
);

CREATE TABLE IF NOT EXISTS domain_profiles (
    profile_id TEXT PRIMARY KEY,
    profile_version TEXT NOT NULL,
    profile_sha256 TEXT NOT NULL,
    profile_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contact_sheets (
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

CREATE TABLE IF NOT EXISTS contact_sheet_tiles (
    sheet_id TEXT NOT NULL REFERENCES contact_sheets(sheet_id) ON DELETE CASCADE,
    slot_id TEXT NOT NULL,
    tile_index INTEGER NOT NULL,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    low_source_resolution INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (sheet_id, slot_id)
);

CREATE TABLE IF NOT EXISTS followup_packets (
    followup_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    profile_id TEXT NOT NULL,
    profile_sha256 TEXT NOT NULL,
    image_relpath TEXT NOT NULL,
    image_sha256 TEXT NOT NULL,
    prompt_relpath TEXT NOT NULL,
    prompt_sha256 TEXT NOT NULL,
    target_hint TEXT NOT NULL DEFAULT 'generic_vlm',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_review_sessions (
    session_id TEXT PRIMARY KEY,
    sheet_id TEXT REFERENCES contact_sheets(sheet_id) ON DELETE CASCADE,
    followup_id TEXT REFERENCES followup_packets(followup_id) ON DELETE CASCADE,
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

CREATE TABLE IF NOT EXISTS ai_tile_observations (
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

CREATE INDEX IF NOT EXISTS idx_obs_asset ON ai_tile_observations(asset_id);
CREATE INDEX IF NOT EXISTS idx_obs_session ON ai_tile_observations(session_id);

CREATE TABLE IF NOT EXISTS mediapipe_advisory (
    advisory_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    detection_status TEXT NOT NULL,
    advisory_flags_json TEXT NOT NULL DEFAULT '[]',
    lower_body_visibility REAL,
    knee_angles_json TEXT NOT NULL DEFAULT '{}',
    pose_observation_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rule_evaluations (
    evaluation_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL,
    rule_outcome TEXT NOT NULL,
    triggered_checks_json TEXT NOT NULL DEFAULT '[]',
    advisory_flags_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS human_adjudications (
    adjudication_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    concept_id TEXT NOT NULL,
    relevance_state TEXT NOT NULL,
    queue_origin TEXT NOT NULL DEFAULT 'MANUAL_REVIEW',
    reviewer_id TEXT NOT NULL DEFAULT 'owner_local',
    blind_mode INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dataset_splits (
    split_version TEXT NOT NULL,
    asset_id TEXT NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
    split_name TEXT NOT NULL,
    component_id TEXT NOT NULL,
    dup_cluster_id TEXT,
    split_digest TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (split_version, asset_id)
);

CREATE TABLE IF NOT EXISTS dataset_manifests (
    bundle_id TEXT PRIMARY KEY,
    bundle_relpath TEXT NOT NULL,
    dataset_digest TEXT NOT NULL,
    split_digest TEXT NOT NULL,
    human_gold_accepted INTEGER NOT NULL DEFAULT 0,
    synthetic_only INTEGER NOT NULL DEFAULT 0,
    validation_valid INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _migrate_ai_review_sessions_if_needed(conn: sqlite3.Connection) -> None:
    """Idempotently migrate legacy ai_review_sessions (NOT NULL sheet_id / missing followup_id)."""
    cols = {
        str(row[1]): int(row[3])
        for row in conn.execute("PRAGMA table_info(ai_review_sessions)").fetchall()
    }
    if not cols or ("followup_id" in cols and cols.get("sheet_id", 0) == 0):
        return

    if conn.in_transaction:
        conn.commit()
    followup_select = "followup_id" if "followup_id" in cols else "NULL"
    conn.execute("PRAGMA foreign_keys=OFF")
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE ai_review_sessions_migrated (
                    session_id TEXT PRIMARY KEY,
                    sheet_id TEXT REFERENCES contact_sheets(sheet_id) ON DELETE CASCADE,
                    followup_id TEXT REFERENCES followup_packets(followup_id) ON DELETE CASCADE,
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
                )
                """
            )
            conn.execute(
                f"""
                INSERT INTO ai_review_sessions_migrated (
                    session_id, sheet_id, followup_id, provider_family, observed_model_id,
                    profile_sha256, prompt_sha256, sheet_sha256, raw_response_relpath,
                    raw_response_sha256, execution_mode, import_status, is_ai_silver, created_at
                )
                SELECT
                    session_id, sheet_id, {followup_select}, provider_family, observed_model_id,
                    profile_sha256, prompt_sha256, sheet_sha256, raw_response_relpath,
                    raw_response_sha256, execution_mode, import_status, is_ai_silver, created_at
                FROM ai_review_sessions
                """
            )
            conn.execute("DROP TABLE ai_review_sessions")
            conn.execute("ALTER TABLE ai_review_sessions_migrated RENAME TO ai_review_sessions")
    finally:
        conn.execute("PRAGMA foreign_keys=ON")


def open_workspace_db(workspace_dir: Path) -> sqlite3.Connection:
    """Open (and initialize if needed) the custody SQLite DB in WAL mode."""
    ws = Path(workspace_dir)
    ws.mkdir(parents=True, exist_ok=True)
    db_path = ws / "workbench.sqlite"
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=5000")
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            conn.executescript(SCHEMA_SQL)
        _migrate_ai_review_sessions_if_needed(conn)
    except Exception:
        conn.close()
        raise
    return conn


__all__ = ["SCHEMA_SQL", "open_workspace_db"]
