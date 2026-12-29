"""WAL-mode SQLite publication history index for O(1) manifest lookup."""
from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import time

from ._personal_library_streaming import open_regular_fd, regular_fstat
from ._personal_publication_records import _require, validate_digest


HISTORY_DB_FILENAME = "history.sqlite3"
_HISTORY_COMPANION_SUFFIXES = ("", "-wal", "-shm")
_SCHEMA_SQL = (
    "CREATE TABLE IF NOT EXISTS publication_history ("
    "record_sha256 TEXT PRIMARY KEY, "
    "manifest_sha256 TEXT NOT NULL, "
    "schema_id TEXT NOT NULL, "
    "created_ns INTEGER NOT NULL"
    ");"
)
_INDEX_SQL = (
    "CREATE INDEX IF NOT EXISTS idx_publication_history_manifest "
    "ON publication_history (manifest_sha256);"
)
_INSERT_SQL = (
    "INSERT OR IGNORE INTO publication_history "
    "(record_sha256, manifest_sha256, schema_id, created_ns) "
    "VALUES (?, ?, ?, ?);"
)
_LOOKUP_SQL = (
    "SELECT record_sha256 FROM publication_history "
    "WHERE manifest_sha256 = ? ORDER BY record_sha256 ASC;"
)


def _assert_safe_directory(directory: Path) -> Path:
    _require(not directory.is_symlink(), "PUBLICATION_LINK")
    resolved = directory.resolve(strict=True)
    _require(resolved == directory.absolute(), "PUBLICATION_LINK")
    return resolved


def _assert_safe_regular_if_present(path: Path) -> None:
    _require(not path.is_symlink(), "PUBLICATION_LINK")
    if not os.path.lexists(path):
        return
    fd = open_regular_fd(path)
    try:
        regular_fstat(fd)
    finally:
        os.close(fd)


def _validate_history_paths(directory: Path) -> Path:
    resolved_dir = _assert_safe_directory(directory)
    base_path = resolved_dir / HISTORY_DB_FILENAME
    for suffix in _HISTORY_COMPANION_SUFFIXES:
        _assert_safe_regular_if_present(resolved_dir / (HISTORY_DB_FILENAME + suffix))
    return base_path


def _connect_history(history_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(history_path), timeout=30.0, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn


def _rollback_quietly(conn: sqlite3.Connection) -> None:
    if conn.in_transaction:
        conn.execute("ROLLBACK;")


def record_published_history(
    directory: Path,
    record_sha256: str,
    manifest_sha256: str,
    schema_id: str,
) -> None:
    history_path = _validate_history_paths(directory)
    conn = _connect_history(history_path)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=FULL;")
        conn.execute("BEGIN IMMEDIATE;")
        conn.execute(_SCHEMA_SQL)
        conn.execute(_INDEX_SQL)
        conn.execute(
            _INSERT_SQL,
            (record_sha256, manifest_sha256, schema_id, time.time_ns()),
        )
        conn.execute("COMMIT;")
    except sqlite3.Error as exc:
        _rollback_quietly(conn)
        raise ValueError("GENERATION_HISTORY_INDEX_INVALID") from exc
    finally:
        conn.close()


def _query_manifest_tokens(
    history_path: Path,
    manifest_sha256: str,
) -> list[str]:
    conn = _connect_history(history_path)
    try:
        conn.execute("PRAGMA query_only=ON;")
        rows = conn.execute(_LOOKUP_SQL, (manifest_sha256,)).fetchall()
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_HISTORY_INDEX_INVALID") from exc
    finally:
        conn.close()
    return [validate_digest(row[0], "GENERATION_DIGEST_INVALID") for row in rows]


def lookup_history_records(
    directory: Path,
    manifest_sha256: str,
) -> list[str] | None:
    history_path = directory / HISTORY_DB_FILENAME
    _require(not history_path.is_symlink(), "PUBLICATION_LINK")
    if not os.path.lexists(history_path):
        return None
    validated_path = _validate_history_paths(directory)
    return _query_manifest_tokens(validated_path, manifest_sha256)
