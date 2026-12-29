"""WAL-mode SQLite publication history index for O(1) manifest-digest lookups."""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

from ._personal_library_streaming import (
    _is_record_candidate,
    open_regular_fd,
    regular_fstat,
    validate_positive_bound,
)

HISTORY_DB_FILENAME = "history.sqlite3"
_HISTORY_AUX_SUFFIXES = ("", "-wal", "-shm")
_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")


def _verify_regular_history_file(path: Path) -> None:
    if not os.path.lexists(path):
        return
    fd = open_regular_fd(path)
    try:
        regular_fstat(fd)
    finally:
        os.close(fd)


def _validate_history_files(directory: Path) -> Path:
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if directory.resolve(strict=True) != directory.absolute():
        raise ValueError("PUBLICATION_LINK")
    db_path = directory / HISTORY_DB_FILENAME
    for suffix in _HISTORY_AUX_SUFFIXES:
        _verify_regular_history_file(directory / f"{HISTORY_DB_FILENAME}{suffix}")
    return db_path


def _connect_history_db(db_path: Path, *, read_only: bool = False) -> sqlite3.Connection:
    if read_only:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def _init_history_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS publication_history ("
        "manifest_sha256 TEXT NOT NULL, "
        "record_sha256 TEXT NOT NULL PRIMARY KEY"
        ") WITHOUT ROWID"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_publication_history_manifest "
        "ON publication_history (manifest_sha256)"
    )


def _chmod_private_if_exists(path: Path) -> None:
    if os.path.lexists(path) and not path.is_symlink():
        os.chmod(path, 0o600)


def record_publication_history(
    directory: Path,
    manifest_sha256: str,
    record_sha256: str,
) -> None:
    """Record a manifest -> record_sha256 mapping in WAL-mode history.sqlite3."""
    db_path = _validate_history_files(directory)
    conn = _connect_history_db(db_path)
    try:
        _init_history_schema(conn)
        conn.execute(
            "INSERT OR IGNORE INTO publication_history (manifest_sha256, record_sha256) "
            "VALUES (?, ?)",
            (manifest_sha256, record_sha256),
        )
        conn.commit()
    finally:
        conn.close()
    _chmod_private_if_exists(db_path)


def _validate_history_token(token: object) -> str:
    if type(token) is not str or _DIGEST_RE.fullmatch(token) is None:
        raise ValueError("GENERATION_RECORD_INVALID")
    return token


def lookup_history_tokens(
    directory: Path,
    manifest_sha256: str,
) -> tuple[list[str], set[str]] | None:
    """Return (matching_record_tokens, all_indexed_tokens) or None if DB is absent."""
    db_path = _validate_history_files(directory)
    if not os.path.lexists(db_path):
        return None
    try:
        conn = _connect_history_db(db_path, read_only=True)
        try:
            matched_rows = conn.execute(
                "SELECT record_sha256 FROM publication_history "
                "WHERE manifest_sha256 = ? ORDER BY record_sha256",
                (manifest_sha256,),
            ).fetchall()
            all_rows = conn.execute(
                "SELECT record_sha256 FROM publication_history"
            ).fetchall()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    matched = [_validate_history_token(row[0]) for row in matched_rows]
    indexed = {_validate_history_token(row[0]) for row in all_rows}
    return matched, indexed


def unindexed_manifest_candidates(
    directory: Path,
    indexed_tokens: set[str],
    max_records: int,
    digest_re: re.Pattern[str],
) -> list[str]:
    """Scan only record files not yet present in history.sqlite3, bounded by max_records."""
    bound = validate_positive_bound(max_records, "GENERATION_DIRECTORY_BOUND_INVALID")
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        unindexed: list[str] = []
        with os.scandir(dir_fd) as entries:
            for entry in entries:
                if _is_record_candidate(entry.name, digest_re) and entry.name not in indexed_tokens:
                    if len(unindexed) >= bound:
                        raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
                    unindexed.append(entry.name)
        unindexed.sort()
        return unindexed
    finally:
        os.close(dir_fd)
