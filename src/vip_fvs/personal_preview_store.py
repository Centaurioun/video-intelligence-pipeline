"""SQLite WAL storage, schema validation, corrupt-DB rebuild, and legacy migration for PersonalPreviewCache."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3
import uuid

_PREVIEW_DB_SCHEMA_VERSION = 1
_PREVIEW_DB_REQUIRED_INDEXES = frozenset({
    "idx_derivatives_gen_window",
    "idx_derivatives_eviction",
})
_PREVIEW_DB_COLUMNS = frozenset({
    "derivative_id",
    "library_id",
    "generation_id",
    "profile",
    "render_sha256",
    "size_bytes",
    "rel_path",
    "last_access_ns",
    "width",
    "height",
    "pts",
    "timebase_num",
    "timebase_den",
    "window_fingerprint",
    "sample_id",
})
_PREVIEW_DB_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS derivatives (
    derivative_id TEXT PRIMARY KEY,
    library_id TEXT NOT NULL,
    generation_id TEXT NOT NULL,
    profile TEXT NOT NULL,
    render_sha256 TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    rel_path TEXT NOT NULL,
    last_access_ns INTEGER NOT NULL,
    width INTEGER NOT NULL DEFAULT 0,
    height INTEGER NOT NULL DEFAULT 0,
    pts INTEGER NOT NULL DEFAULT 0,
    timebase_num INTEGER NOT NULL DEFAULT 1,
    timebase_den INTEGER NOT NULL DEFAULT 1,
    window_fingerprint TEXT NOT NULL DEFAULT '',
    sample_id TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_derivatives_gen_window
    ON derivatives (generation_id, window_fingerprint);
CREATE INDEX IF NOT EXISTS idx_derivatives_eviction
    ON derivatives (generation_id, profile, last_access_ns);
"""
INSERT_DERIVATIVE_SQL = """
INSERT OR REPLACE INTO derivatives (
    derivative_id, library_id, generation_id, profile,
    render_sha256, size_bytes, rel_path, last_access_ns,
    width, height, pts, timebase_num, timebase_den,
    window_fingerprint, sample_id
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""
UPDATE_ACCESS_NS_SQL = "UPDATE derivatives SET last_access_ns = ? WHERE derivative_id = ?"


def chmod_db_files_0600(db_path: Path) -> None:
    """Ensure SQLite main DB and WAL/SHM sidecars are private 0o600 non-symlinks."""
    for suffix in ("", "-wal", "-shm"):
        _chmod_single_0600(Path(f"{db_path}{suffix}"))


def _chmod_single_0600(candidate: Path) -> None:
    if not os.path.lexists(candidate):
        return
    if candidate.is_symlink():
        raise ValueError("PREVIEW_CACHE_SYMLINK_REFUSED")
    try:
        os.chmod(candidate, 0o600)
    except OSError:
        pass


def connect_db(db_path: Path) -> sqlite3.Connection:
    """Open private 0o600 SQLite WAL connection at db_path."""
    if os.path.lexists(db_path):
        if db_path.is_symlink():
            raise ValueError("PREVIEW_CACHE_SYMLINK_REFUSED")
        os.chmod(db_path, 0o600)
    else:
        fd = os.open(db_path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        os.close(fd)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    chmod_db_files_0600(db_path)
    return conn


def initialize_schema(conn: sqlite3.Connection, db_path: Path) -> None:
    """Create schema, set user_version, commit, and enforce 0o600 permissions."""
    conn.executescript(_PREVIEW_DB_SCHEMA_SQL)
    conn.execute(f"PRAGMA user_version = {_PREVIEW_DB_SCHEMA_VERSION}")
    conn.commit()
    chmod_db_files_0600(db_path)


def _has_required_columns(conn: sqlite3.Connection) -> bool:
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    if "derivatives" not in tables:
        return False
    cols = {
        row[1]
        for row in conn.execute("PRAGMA table_info(derivatives)").fetchall()
    }
    return _PREVIEW_DB_COLUMNS.issubset(cols)


def _has_required_indexes(conn: sqlite3.Connection) -> bool:
    indexes = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='derivatives'"
        ).fetchall()
    }
    return _PREVIEW_DB_REQUIRED_INDEXES.issubset(indexes)


def validate_schema(conn: sqlite3.Connection) -> bool:
    """Return True iff quick_check, required table/columns, and indexes are intact."""
    try:
        if conn.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            return False
        if not _has_required_columns(conn):
            return False
        return _has_required_indexes(conn)
    except sqlite3.DatabaseError:
        return False


def _unlink_regular_quietly(path: Path) -> None:
    if not os.path.lexists(path) or path.is_symlink():
        return
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def _prune_orphan_jpegs(root: Path) -> None:
    for item in root.iterdir():
        if item.suffix == ".jpg" and item.is_file():
            _unlink_regular_quietly(item)


def rebuild_corrupt_db(root: Path, db_path: Path, existing_conn: sqlite3.Connection | None = None) -> sqlite3.Connection:
    """Fail closed on corrupt DB by removing DB/sidecars, pruning orphan JPEGs, and recreating."""
    if existing_conn is not None:
        try:
            existing_conn.close()
        except Exception:
            pass
    for suffix in ("", "-wal", "-shm"):
        _unlink_regular_quietly(Path(f"{db_path}{suffix}"))
    _prune_orphan_jpegs(root)
    conn = connect_db(db_path)
    initialize_schema(conn, db_path)
    return conn


def _is_empty_new_db(conn: sqlite3.Connection, db_path: Path) -> bool:
    user_ver = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if user_ver != 0:
        return False
    table_count = int(
        conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    )
    if table_count != 0:
        return False
    return db_path.stat().st_size == 0


def open_or_rebuild_db(root: Path, db_path: Path) -> sqlite3.Connection:
    """Open existing SQLite manifest DB or rebuild cleanly if missing, empty, or corrupt."""
    existed = os.path.lexists(db_path)
    if existed and db_path.is_symlink():
        raise ValueError("PREVIEW_CACHE_SYMLINK_REFUSED")
    try:
        conn = connect_db(db_path)
        if not existed or _is_empty_new_db(conn, db_path):
            initialize_schema(conn, db_path)
            return conn
        if not validate_schema(conn):
            return rebuild_corrupt_db(root, db_path, conn)
        return conn
    except sqlite3.DatabaseError:
        return rebuild_corrupt_db(root, db_path)


def _is_safe_rel_path(rel_path: str) -> bool:
    if "/" in rel_path or "\\" in rel_path:
        return False
    return ".." not in Path(rel_path).parts


def _load_legacy_manifest(legacy_path: Path) -> dict | None:
    if not os.path.lexists(legacy_path) or legacy_path.is_symlink():
        return None
    try:
        raw = json.loads(legacy_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return raw if isinstance(raw, dict) else None


def _parse_legacy_row(
    root: Path,
    key: str,
    entry: object,
    limits: tuple[frozenset[str], int],
) -> tuple | None:
    if not isinstance(entry, dict):
        return None
    valid_profiles, max_bytes = limits
    try:
        derivative_id = str(entry["derivative_id"])
        profile = str(entry["profile"])
        size_bytes = int(entry["size_bytes"])
        rel_path = str(entry["rel_path"])
        required = (
            derivative_id,
            str(entry["library_id"]),
            str(entry["generation_id"]),
            profile,
            str(entry["render_sha256"]),
            size_bytes,
            rel_path,
        )
    except (KeyError, TypeError, ValueError):
        return None
    if not _is_valid_legacy_fields(root, key, required, limits):
        return None
    return (
        *required,
        int(entry.get("last_access_ns", 0)),
        int(entry.get("width", 0)),
        int(entry.get("height", 0)),
        int(entry.get("pts", 0)),
        int(entry.get("timebase_num", 1)),
        int(entry.get("timebase_den", 1)),
        str(entry.get("window_fingerprint", "")),
        str(entry.get("sample_id", "")),
    )


def _is_valid_legacy_fields(
    root: Path,
    key: str,
    required: tuple,
    limits: tuple[frozenset[str], int],
) -> bool:
    valid_profiles, max_bytes = limits
    derivative_id, _lib, _gen, profile, _sha, size_bytes, rel_path = required
    if not derivative_id or derivative_id != str(key):
        return False
    if profile not in valid_profiles:
        return False
    if not (0 < size_bytes <= max_bytes):
        return False
    if not _is_safe_rel_path(rel_path):
        return False
    target = root / rel_path
    return not target.is_symlink() and target.is_file()


def _collect_legacy_rows(
    raw: dict | None,
    root: Path,
    limits: tuple[frozenset[str], int],
) -> list[tuple]:
    if raw is None:
        return []
    rows: list[tuple] = []
    for key, entry in raw.items():
        parsed = _parse_legacy_row(root, str(key), entry, limits)
        if parsed is not None:
            rows.append(parsed)
    return rows


def migrate_legacy_manifest(
    conn: sqlite3.Connection,
    root: Path,
    db_path: Path,
    limits: tuple[frozenset[str], int],
) -> None:
    """One-time migration of legacy manifest.json into SQLite WAL, then unlink manifest.json."""
    legacy_path = root / "manifest.json"
    if not os.path.lexists(legacy_path) or legacy_path.is_symlink():
        return
    rows = _collect_legacy_rows(_load_legacy_manifest(legacy_path), root, limits)
    if rows:
        with conn:
            conn.executemany(INSERT_DERIVATIVE_SQL, rows)
        chmod_db_files_0600(db_path)
    _unlink_regular_quietly(legacy_path)


@dataclass(frozen=True)
class PreviewRecord:
    derivative_id: str
    library_id: str
    generation_id: str
    profile: str
    render_sha256: str
    size_bytes: int
    rel_path: str
    last_access_ns: int
    width: int = 0
    height: int = 0
    pts: int = 0
    timebase_num: int = 1
    timebase_den: int = 1
    window_fingerprint: str = ""
    sample_id: str = ""


def atomic_write_0600(target: Path, data: bytes) -> None:
    """Atomically write bytes to target with 0o600 permissions and fsync."""
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = target.parent / f".tmp-{uuid.uuid4().hex}"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.fsync(fd)
    except Exception:
        os.close(fd)
        _unlink_regular_quietly(tmp)
        raise
    else:
        os.close(fd)
    os.replace(tmp, target)


def record_from_row(row: sqlite3.Row, *, last_access_override: int | None = None) -> PreviewRecord:
    """Build a PreviewRecord from a SQLite derivatives row."""
    return PreviewRecord(
        derivative_id=str(row["derivative_id"]),
        library_id=str(row["library_id"]),
        generation_id=str(row["generation_id"]),
        profile=str(row["profile"]),
        render_sha256=str(row["render_sha256"]),
        size_bytes=int(row["size_bytes"]),
        rel_path=str(row["rel_path"]),
        last_access_ns=int(last_access_override if last_access_override is not None else row["last_access_ns"]),
        width=int(row["width"]),
        height=int(row["height"]),
        pts=int(row["pts"]),
        timebase_num=int(row["timebase_num"]),
        timebase_den=int(row["timebase_den"]),
        window_fingerprint=str(row["window_fingerprint"]),
        sample_id=str(row["sample_id"]),
    )


def record_to_db_tuple(rec: PreviewRecord) -> tuple:
    """Convert a PreviewRecord to a SQLite parameter tuple for INSERT_DERIVATIVE_SQL."""
    return (
        rec.derivative_id,
        rec.library_id,
        rec.generation_id,
        rec.profile,
        rec.render_sha256,
        rec.size_bytes,
        rec.rel_path,
        rec.last_access_ns,
        rec.width,
        rec.height,
        rec.pts,
        rec.timebase_num,
        rec.timebase_den,
        rec.window_fingerprint,
        rec.sample_id,
    )


def prune_derivatives(
    conn: sqlite3.Connection,
    root: Path,
    max_bytes: int,
    current_generation: str,
) -> list[str]:
    """Deterministically evict derivatives above max_bytes (older gen -> SELECTED LRU -> CARD LRU)."""
    total = int(conn.execute("SELECT COALESCE(SUM(size_bytes), 0) FROM derivatives").fetchone()[0])
    if total <= max_bytes:
        return []
    rows = conn.execute(
        """
        SELECT derivative_id, rel_path, size_bytes
        FROM derivatives
        ORDER BY
            CASE
                WHEN generation_id != ? THEN 0
                WHEN profile = 'SELECTED' THEN 1
                ELSE 2
            END ASC,
            last_access_ns ASC,
            derivative_id ASC
        """,
        (current_generation,),
    ).fetchall()
    evict_ids: list[str] = []
    for row in rows:
        if total <= max_bytes:
            break
        dev_id = str(row["derivative_id"])
        _unlink_regular_quietly(root / str(row["rel_path"]))
        total -= int(row["size_bytes"])
        evict_ids.append(dev_id)
    if evict_ids:
        conn.executemany(
            "DELETE FROM derivatives WHERE derivative_id = ?",
            [(dev_id,) for dev_id in evict_ids],
        )
    return evict_ids
