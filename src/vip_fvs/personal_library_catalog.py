"""Per-library SQLite WAL publication catalog with canonical digest verification."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gate0.canonical_json import canonical_bytes

CATALOG_FILENAME = "publication_catalog.sqlite"
_CATALOG_SIDECARS = ("", "-wal", "-shm")
_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS generations (
    record_sha256 TEXT PRIMARY KEY,
    schema_id TEXT NOT NULL,
    source_revision_derivation_id TEXT NOT NULL,
    library_id TEXT NOT NULL,
    manifest_sha256 TEXT NOT NULL,
    generation TEXT NOT NULL,
    revision TEXT NOT NULL,
    job_id TEXT NOT NULL,
    manifest_schema_id TEXT NOT NULL,
    manifest_generation_id TEXT NOT NULL,
    inventory_id TEXT NOT NULL,
    inventory_revision_id TEXT NOT NULL,
    inventory_sha256 TEXT NOT NULL,
    inventory_state TEXT NOT NULL,
    coverage_state TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_generations_manifest_sha256
    ON generations(manifest_sha256);
CREATE TABLE IF NOT EXISTS inventory_entries (
    record_sha256 TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    relative_path TEXT NOT NULL,
    occurrence_id TEXT NOT NULL,
    content_id TEXT NOT NULL,
    source_revision_id TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    modified_ns INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    relocation_candidate_for TEXT,
    included_ordinal INTEGER,
    PRIMARY KEY (record_sha256, ordinal),
    FOREIGN KEY (record_sha256) REFERENCES generations(record_sha256)
);
CREATE TABLE IF NOT EXISTS inventory_issues (
    record_sha256 TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    path TEXT NOT NULL,
    code TEXT NOT NULL,
    PRIMARY KEY (record_sha256, ordinal),
    FOREIGN KEY (record_sha256) REFERENCES generations(record_sha256)
);
CREATE TABLE IF NOT EXISTS manifest_exclusions (
    record_sha256 TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    occurrence_id TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    PRIMARY KEY (record_sha256, ordinal),
    FOREIGN KEY (record_sha256) REFERENCES generations(record_sha256)
);
CREATE TABLE IF NOT EXISTS manifest_artifacts (
    record_sha256 TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    artifact_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    byte_count INTEGER NOT NULL,
    PRIMARY KEY (record_sha256, ordinal),
    FOREIGN KEY (record_sha256) REFERENCES generations(record_sha256)
);
"""


@dataclass(frozen=True, slots=True)
class CatalogRecordInput:
    """Validated publication record payload ready for SQLite persistence."""

    record_sha256: str
    record: dict[str, Any]
    canonical_raw: bytes


def catalog_path(directory: Path) -> Path:
    """Return the per-library SQLite catalog path."""
    return directory / CATALOG_FILENAME


def _stat_no_follow(path: Path) -> tuple[int, int, int, int, int] | None:
    if not os.path.lexists(path):
        return None
    if path.is_symlink() or path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def verify_catalog_paths(directory: Path) -> None:
    """Reject symlinks or hardlinks on the catalog file and its WAL sidecars."""
    base = str(catalog_path(directory))
    for suffix in _CATALOG_SIDECARS:
        _stat_no_follow(Path(base + suffix))


def catalog_stat(directory: Path) -> tuple[tuple[int, int, int, int, int] | None, ...]:
    """Return fstat tuples for the catalog and WAL sidecars for cache invalidation."""
    base = str(catalog_path(directory))
    return tuple(_stat_no_follow(Path(base + suffix)) for suffix in _CATALOG_SIDECARS)


def _open_connection(db_path: Path, *, readonly: bool) -> sqlite3.Connection:
    uri = f"file:{db_path}?mode=ro" if readonly else f"file:{db_path}"
    conn = sqlite3.connect(uri, uri=True, isolation_level=None, timeout=30.0)
    conn.execute("PRAGMA foreign_keys=ON")
    if not readonly:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
    return conn


def _generation_row(payload: CatalogRecordInput) -> tuple[Any, ...]:
    rec = payload.record
    man = rec["manifest"]
    return (
        payload.record_sha256,
        rec["schema_id"],
        rec["source_revision_derivation_id"],
        rec["inventory"]["library_id"],
        rec["manifest_sha256"],
        rec["generation"],
        rec["revision"],
        rec["job_id"],
        man["schema_id"],
        man["generation_id"],
        man["inventory_id"],
        man["inventory_revision_id"],
        man["inventory_sha256"],
        man["inventory_state"],
        man["coverage_state"],
    )


def _entry_rows(record_sha256: str, rec: dict[str, Any]) -> list[tuple[Any, ...]]:
    included_index = {
        occ_id: idx for idx, occ_id in enumerate(rec["manifest"]["included_occurrence_ids"])
    }
    return [
        (
            record_sha256,
            ordinal,
            entry["relative_path"],
            entry["occurrence_id"],
            entry["content_id"],
            entry["source_revision_id"],
            entry["size_bytes"],
            entry["modified_ns"],
            entry["sha256"],
            entry["relocation_candidate_for"],
            included_index.get(entry["occurrence_id"]),
        )
        for ordinal, entry in enumerate(rec["inventory"]["entries"])
    ]


def _issue_rows(record_sha256: str, rec: dict[str, Any]) -> list[tuple[Any, ...]]:
    return [
        (record_sha256, ordinal, issue["path"], issue["code"])
        for ordinal, issue in enumerate(rec["inventory"]["issues"])
    ]


def _exclusion_rows(record_sha256: str, rec: dict[str, Any]) -> list[tuple[Any, ...]]:
    return [
        (record_sha256, ordinal, item["occurrence_id"], item["reason_code"])
        for ordinal, item in enumerate(rec["manifest"]["excluded_occurrences"])
    ]


def _artifact_rows(record_sha256: str, rec: dict[str, Any]) -> list[tuple[Any, ...]]:
    return [
        (
            record_sha256,
            ordinal,
            art["artifact_id"],
            art["kind"],
            art["relative_path"],
            art["sha256"],
            art["byte_count"],
        )
        for ordinal, art in enumerate(rec["manifest"]["artifacts"])
    ]


def _insert_record_rows(conn: sqlite3.Connection, payload: CatalogRecordInput) -> None:
    rec = payload.record
    token = payload.record_sha256
    conn.execute(
        """
        INSERT INTO generations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        _generation_row(payload),
    )
    conn.executemany(
        """
        INSERT INTO inventory_entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        _entry_rows(token, rec),
    )
    conn.executemany(
        "INSERT INTO inventory_issues VALUES (?, ?, ?, ?)",
        _issue_rows(token, rec),
    )
    conn.executemany(
        "INSERT INTO manifest_exclusions VALUES (?, ?, ?, ?)",
        _exclusion_rows(token, rec),
    )
    conn.executemany(
        "INSERT INTO manifest_artifacts VALUES (?, ?, ?, ?, ?, ?, ?)",
        _artifact_rows(token, rec),
    )


def _fetch_entry_dicts(
    conn: sqlite3.Connection, record_sha256: str
) -> tuple[list[dict[str, Any]], list[str]]:
    rows = conn.execute(
        """
        SELECT relative_path, occurrence_id, content_id, source_revision_id,
               size_bytes, modified_ns, sha256, relocation_candidate_for,
               included_ordinal
        FROM inventory_entries
        WHERE record_sha256 = ?
        ORDER BY ordinal
        """,
        (record_sha256,),
    ).fetchall()
    entries: list[dict[str, Any]] = []
    included_pairs: list[tuple[int, str]] = []
    for row in rows:
        entries.append({
            "relative_path": row[0],
            "occurrence_id": row[1],
            "content_id": row[2],
            "source_revision_id": row[3],
            "size_bytes": row[4],
            "modified_ns": row[5],
            "sha256": row[6],
            "relocation_candidate_for": row[7],
        })
        if row[8] is not None:
            included_pairs.append((row[8], row[1]))
    included_pairs.sort(key=lambda pair: pair[0])
    return entries, [occ_id for _, occ_id in included_pairs]


def _fetch_issue_dicts(conn: sqlite3.Connection, record_sha256: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT path, code FROM inventory_issues WHERE record_sha256 = ? ORDER BY ordinal",
        (record_sha256,),
    ).fetchall()
    return [{"path": row[0], "code": row[1]} for row in rows]


def _fetch_exclusion_dicts(conn: sqlite3.Connection, record_sha256: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT occurrence_id, reason_code
        FROM manifest_exclusions
        WHERE record_sha256 = ?
        ORDER BY ordinal
        """,
        (record_sha256,),
    ).fetchall()
    return [{"occurrence_id": row[0], "reason_code": row[1]} for row in rows]


def _fetch_artifact_dicts(conn: sqlite3.Connection, record_sha256: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT artifact_id, kind, relative_path, sha256, byte_count
        FROM manifest_artifacts
        WHERE record_sha256 = ?
        ORDER BY ordinal
        """,
        (record_sha256,),
    ).fetchall()
    return [
        {
            "artifact_id": row[0],
            "kind": row[1],
            "relative_path": row[2],
            "sha256": row[3],
            "byte_count": row[4],
        }
        for row in rows
    ]


def _reconstruct_record(
    conn: sqlite3.Connection, record_sha256: str
) -> dict[str, Any] | None:
    gen = conn.execute(
        """
        SELECT schema_id, source_revision_derivation_id, library_id, manifest_sha256,
               generation, revision, job_id, manifest_schema_id,
               manifest_generation_id, inventory_id, inventory_revision_id,
               inventory_sha256, inventory_state, coverage_state
        FROM generations
        WHERE record_sha256 = ?
        """,
        (record_sha256,),
    ).fetchone()
    if gen is None:
        return None
    entries, included = _fetch_entry_dicts(conn, record_sha256)
    return {
        "schema_id": gen[0],
        "source_revision_derivation_id": gen[1],
        "manifest_sha256": gen[3],
        "inventory": {
            "library_id": gen[2],
            "entries": entries,
            "issues": _fetch_issue_dicts(conn, record_sha256),
        },
        "generation": gen[4],
        "revision": gen[5],
        "job_id": gen[6],
        "manifest": {
            "schema_id": gen[7],
            "generation_id": gen[8],
            "library_id": gen[2],
            "inventory_id": gen[9],
            "inventory_revision_id": gen[10],
            "inventory_sha256": gen[11],
            "inventory_state": gen[12],
            "coverage_state": gen[13],
            "included_occurrence_ids": included,
            "excluded_occurrences": _fetch_exclusion_dicts(conn, record_sha256),
            "artifacts": _fetch_artifact_dicts(conn, record_sha256),
        },
    }


def _verify_reconstructed_bytes(record_sha256: str, record: dict[str, Any]) -> bytes:
    try:
        raw = canonical_bytes(record)
    except ValueError as exc:
        raise ValueError("GENERATION_DIGEST_MISMATCH") from exc
    if hashlib.sha256(raw).hexdigest() != record_sha256:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    return raw


def store_catalog_record(directory: Path, payload: CatalogRecordInput) -> None:
    """Persist a publication record into the per-library SQLite WAL catalog."""
    verify_catalog_paths(directory)
    db_path = catalog_path(directory)
    conn = _open_connection(db_path, readonly=False)
    try:
        conn.executescript(_SCHEMA_SQL)
        conn.execute("BEGIN IMMEDIATE")
        try:
            existing = _reconstruct_record(conn, payload.record_sha256)
            if existing is not None:
                if _verify_reconstructed_bytes(payload.record_sha256, existing) != payload.canonical_raw:
                    raise ValueError("GENERATION_COLLISION")
                conn.execute("COMMIT")
                return
            _insert_record_rows(conn, payload)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()
    verify_catalog_paths(directory)


def load_catalog_record(
    directory: Path, record_sha256: str
) -> tuple[dict[str, Any], bytes] | None:
    """Load and cryptographically verify a publication record from the SQLite catalog."""
    verify_catalog_paths(directory)
    db_path = catalog_path(directory)
    if not os.path.lexists(db_path):
        return None
    conn = _open_connection(db_path, readonly=True)
    try:
        record = _reconstruct_record(conn, record_sha256)
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    finally:
        conn.close()
    if record is None:
        return None
    raw = _verify_reconstructed_bytes(record_sha256, record)
    return record, raw


def find_by_manifest_sha256(directory: Path, manifest_sha256: str) -> list[str]:
    """Return all catalog record_sha256 tokens matching manifest_sha256 via index."""
    verify_catalog_paths(directory)
    db_path = catalog_path(directory)
    if not os.path.lexists(db_path):
        return []
    conn = _open_connection(db_path, readonly=True)
    try:
        rows = conn.execute(
            """
            SELECT record_sha256
            FROM generations
            WHERE manifest_sha256 = ?
            ORDER BY record_sha256
            """,
            (manifest_sha256,),
        ).fetchall()
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    finally:
        conn.close()
    return [row[0] for row in rows]


def catalog_record_tokens(directory: Path) -> set[str]:
    """Return the set of record_sha256 tokens stored in the SQLite catalog."""
    verify_catalog_paths(directory)
    db_path = catalog_path(directory)
    if not os.path.lexists(db_path):
        return set()
    conn = _open_connection(db_path, readonly=True)
    try:
        rows = conn.execute("SELECT record_sha256 FROM generations").fetchall()
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    finally:
        conn.close()
    return {row[0] for row in rows}


def build_inventory_dict(inventory: Any) -> dict[str, Any]:
    """Convert an InventorySnapshot to its canonical dict form without deepcopy overhead."""
    return {
        "library_id": inventory.library_id,
        "entries": [
            {
                "relative_path": entry.relative_path,
                "occurrence_id": entry.occurrence_id,
                "content_id": entry.content_id,
                "source_revision_id": entry.source_revision_id,
                "size_bytes": entry.size_bytes,
                "modified_ns": entry.modified_ns,
                "sha256": entry.sha256,
                "relocation_candidate_for": entry.relocation_candidate_for,
            }
            for entry in inventory.entries
        ],
        "issues": [{"path": issue.path, "code": issue.code} for issue in inventory.issues],
    }


def build_record_input(
    record: dict[str, Any],
) -> CatalogRecordInput:
    """Compute canonical bytes and record_sha256 for a V2 publication record."""
    raw = canonical_bytes(record)
    return CatalogRecordInput(
        record_sha256=hashlib.sha256(raw).hexdigest(),
        record=record,
        canonical_raw=raw,
    )


def parse_manifest_dict(canonical_manifest_bytes: bytes) -> dict[str, Any]:
    """Decode validated canonical manifest bytes into a dictionary."""
    return json.loads(canonical_manifest_bytes)
