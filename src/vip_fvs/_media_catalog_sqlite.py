"""WAL-mode SQLite derivative catalog with cryptographic seals and pooled RO reads."""
from __future__ import annotations

from collections import OrderedDict, deque
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import threading
from urllib.parse import quote

from gate0.canonical_json import canonical_bytes

_CATALOG_DB_NAME = "catalog.sqlite3"
_CATALOG_SQLITE_FILES = (_CATALOG_DB_NAME, f"{_CATALOG_DB_NAME}-wal", f"{_CATALOG_DB_NAME}-shm")
_CATALOG_SCHEMA_ID = "vip-ui04-derivative-catalog.v1"
_ZERO_XOR_HEX = "00" * 32
_BUSY_TIMEOUT_MS = 5_000
_MAX_POOL_KEYS = 32
_MAX_POOL_CONNS_PER_KEY = 8
_DERIVATIVE_COLUMNS = (
    "derivative_id",
    "window",
    "sample_id",
    "parent_commitment_sha256",
    "profile",
    "entry_json",
    "row_seal_sha256",
)
_META_COLUMNS = ("key", "value")
_RENDITION_UNIQUE_COLUMNS = ("window", "sample_id", "parent_commitment_sha256", "profile")
_META_KEYS = {"schema_id", "entry_count", "row_seals_xor_sha256", "catalog_head_seal_sha256"}

_CREATE_DERIVATIVES_SQL = """
CREATE TABLE IF NOT EXISTS derivatives (
    derivative_id TEXT PRIMARY KEY,
    window TEXT NOT NULL,
    sample_id TEXT NOT NULL,
    parent_commitment_sha256 TEXT NOT NULL,
    profile TEXT NOT NULL,
    entry_json BLOB NOT NULL,
    row_seal_sha256 TEXT NOT NULL,
    UNIQUE(window, sample_id, parent_commitment_sha256, profile)
)
"""

_CREATE_META_SQL = """
CREATE TABLE IF NOT EXISTS catalog_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
)
"""


def _catalog_invalid(exc: Exception | None = None) -> Exception:
    from .media_derivatives import DerivativeDenied

    error = DerivativeDenied("MEDIA_CATALOG_INVALID")
    if exc is not None:
        error.__cause__ = exc
    return error


def _is_hex64(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return all(ch in "0123456789abcdef" for ch in value)


def _xor_hex_digests(first: str, second: str) -> str:
    left = bytes.fromhex(first)
    right = bytes.fromhex(second)
    return bytes(a ^ b for a, b in zip(left, right)).hex()


def compute_row_seal(derivative_id: str, entry: dict[str, object]) -> str:
    payload = {
        "schema_id": _CATALOG_SCHEMA_ID,
        "derivative_id": derivative_id,
        "window": entry.get("window"),
        "sample_id": entry.get("sample_id"),
        "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
        "profile": entry.get("profile"),
        "entry": entry,
    }
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def compute_head_seal(entry_count: int, row_seals_xor_sha256: str) -> str:
    payload = {
        "schema_id": _CATALOG_SCHEMA_ID,
        "entry_count": entry_count,
        "row_seals_xor_sha256": row_seals_xor_sha256,
    }
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def _require_catalog_valid(condition: bool) -> None:
    if not condition:
        raise _catalog_invalid()


def _stat_sqlite_member(root_fd: int, name: str) -> os.stat_result | None:
    try:
        info = os.stat(name, dir_fd=root_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise _catalog_invalid(exc)
    _require_catalog_valid(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info


def _verify_sqlite_files(root_fd: int) -> tuple[int, int] | None:
    infos = {name: _stat_sqlite_member(root_fd, name) for name in _CATALOG_SQLITE_FILES}
    db_info = infos[_CATALOG_DB_NAME]
    if db_info is None:
        return None
    expected_id = (db_info.st_dev, db_info.st_ino)
    _verify_nofollow_open(root_fd, _CATALOG_DB_NAME, expected_id)
    return expected_id


def _verify_nofollow_open(root_fd: int, name: str, expected_id: tuple[int, int]) -> None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(name, flags, dir_fd=root_fd)
    except OSError as exc:
        raise _catalog_invalid(exc)
    try:
        info = os.fstat(fd)
        is_regular = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        _require_catalog_valid(is_regular and (info.st_dev, info.st_ino) == expected_id)
    finally:
        os.close(fd)


def _sqlite_uri(cache_root: str, mode: str) -> str:
    db_path = Path(cache_root) / _CATALOG_DB_NAME
    return f"file:{quote(str(db_path), safe='/')}?mode={mode}"


def _verify_table_columns(conn: sqlite3.Connection, table: str, expected: tuple[str, ...]) -> None:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    actual = tuple(row[1] for row in rows)
    if actual != expected:
        raise _catalog_invalid()


def _index_columns(conn: sqlite3.Connection, index_name: str) -> tuple[str, ...]:
    return tuple(row[2] for row in conn.execute(f"PRAGMA index_info('{index_name}')").fetchall())


def _has_unique_rendition_index(conn: sqlite3.Connection) -> bool:
    indexes = conn.execute("PRAGMA index_list(derivatives)").fetchall()
    return any(
        index[2] and _index_columns(conn, index[1]) == _RENDITION_UNIQUE_COLUMNS
        for index in indexes
    )


def _verify_schema(conn: sqlite3.Connection) -> None:
    try:
        _verify_table_columns(conn, "derivatives", _DERIVATIVE_COLUMNS)
        _verify_table_columns(conn, "catalog_meta", _META_COLUMNS)
        _require_catalog_valid(_has_unique_rendition_index(conn))
    except sqlite3.Error as exc:
        raise _catalog_invalid(exc)


def _verify_meta(conn: sqlite3.Connection) -> tuple[int, str, str]:
    try:
        rows = conn.execute("SELECT key, value FROM catalog_meta").fetchall()
    except sqlite3.Error as exc:
        raise _catalog_invalid(exc)
    meta = dict(rows)
    _require_catalog_valid(set(meta) == _META_KEYS and meta["schema_id"] == _CATALOG_SCHEMA_ID)
    count = _parse_entry_count(meta["entry_count"])
    xor_hex = meta["row_seals_xor_sha256"]
    head_seal = meta["catalog_head_seal_sha256"]
    _require_catalog_valid(_is_hex64(xor_hex) and _is_hex64(head_seal))
    _require_catalog_valid(head_seal == compute_head_seal(count, xor_hex))
    return count, xor_hex, head_seal


def _parse_entry_count(raw: object) -> int:
    _require_catalog_valid(type(raw) is str and raw.isdigit())
    return int(raw)


def _parse_canonical_entry(entry_json: object) -> dict[str, object]:
    _require_catalog_valid(isinstance(entry_json, (bytes, bytearray)))
    raw_bytes = bytes(entry_json)
    try:
        entry = json.loads(raw_bytes)
    except Exception as exc:
        raise _catalog_invalid(exc)
    _require_catalog_valid(type(entry) is dict and canonical_bytes(entry) == raw_bytes)
    return entry


def _decode_and_verify_row(row: tuple[object, ...]) -> tuple[str, dict[str, object], str]:
    derivative_id, window, sample_id, parent, profile, entry_json, row_seal = row
    _require_catalog_valid(type(derivative_id) is str and _is_hex64(row_seal))
    entry = _parse_canonical_entry(entry_json)
    row_tuple = (window, sample_id, parent, profile)
    entry_tuple = (
        entry.get("window"),
        entry.get("sample_id"),
        entry.get("parent_commitment_sha256"),
        entry.get("profile"),
    )
    _require_catalog_valid(row_tuple == entry_tuple)
    _require_catalog_valid(compute_row_seal(derivative_id, entry) == row_seal)
    return derivative_id, entry, row_seal


@dataclass
class _PooledReadConnection:
    conn: sqlite3.Connection
    file_identity: tuple[int, int]


class _ReadOnlyCatalogPool:
    """Bounded thread-safe pool of read-only SQLite connections keyed by (cache_identity, authority_id)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: OrderedDict[tuple[tuple[int, int], int], deque[_PooledReadConnection]] = OrderedDict()

    def _evict_if_needed(self) -> None:
        while len(self._buckets) > _MAX_POOL_KEYS:
            _, evicted = self._buckets.popitem(last=False)
            self._close_deque(evicted)

    @staticmethod
    def _close_deque(items: deque[_PooledReadConnection]) -> None:
        while items:
            _close_quietly(items.popleft().conn)

    @staticmethod
    def _pop_matching(
        bucket: deque[_PooledReadConnection],
        file_identity: tuple[int, int],
    ) -> sqlite3.Connection | None:
        while bucket:
            item = bucket.pop()
            if item.file_identity == file_identity:
                return item.conn
            _close_quietly(item.conn)
        return None

    def acquire(self, key: tuple[tuple[int, int], int], file_identity: tuple[int, int]) -> sqlite3.Connection | None:
        with self._lock:
            bucket = self._buckets.get(key)
            if not bucket:
                return None
            self._buckets.move_to_end(key)
            return self._pop_matching(bucket, file_identity)

    def release(
        self,
        key: tuple[tuple[int, int], int],
        file_identity: tuple[int, int],
        conn: sqlite3.Connection,
    ) -> None:
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket
                self._evict_if_needed()
            self._buckets.move_to_end(key)
            if len(bucket) < _MAX_POOL_CONNS_PER_KEY:
                bucket.append(_PooledReadConnection(conn, file_identity))
                return
        _close_quietly(conn)

    def close_authority(self, authority_id: int) -> None:
        to_close: list[deque[_PooledReadConnection]] = []
        with self._lock:
            keys = [key for key in self._buckets if key[1] == authority_id]
            for key in keys:
                to_close.append(self._buckets.pop(key))
        for bucket in to_close:
            self._close_deque(bucket)

    def close_all(self) -> None:
        with self._lock:
            buckets = list(self._buckets.values())
            self._buckets.clear()
        for bucket in buckets:
            self._close_deque(bucket)

    def open_connection_count(self, authority_id: int | None = None) -> int:
        with self._lock:
            if authority_id is None:
                return sum(len(bucket) for bucket in self._buckets.values())
            return sum(len(bucket) for key, bucket in self._buckets.items() if key[1] == authority_id)


_RO_POOL = _ReadOnlyCatalogPool()


def _close_quietly(conn: sqlite3.Connection) -> None:
    try:
        conn.close()
    except Exception:
        pass


def close_catalog_pool_for_authority(authority_id: int) -> None:
    _RO_POOL.close_authority(authority_id)


def close_all_catalog_pools() -> None:
    _RO_POOL.close_all()


def _open_ro_connection(cache_root: str) -> sqlite3.Connection:
    try:
        conn = sqlite3.connect(
            _sqlite_uri(cache_root, "ro"),
            uri=True,
            timeout=_BUSY_TIMEOUT_MS / 1000.0,
            check_same_thread=False,
        )
        conn.execute("PRAGMA query_only=ON")
        conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
        return conn
    except sqlite3.Error as exc:
        raise _catalog_invalid(exc)


def _verified_catalog_identity(authority: object) -> tuple[int, int] | None:
    from .media_presentation import _open_admitted_root

    root_fd = _open_admitted_root(authority, "cache")
    try:
        return _verify_sqlite_files(root_fd)
    finally:
        os.close(root_fd)


def _acquire_or_open_ro(authority: object, file_identity: tuple[int, int]) -> sqlite3.Connection:
    pool_key = (authority.cache_identity, id(authority))
    conn = _RO_POOL.acquire(pool_key, file_identity)
    return _open_ro_connection(authority.cache_root) if conn is None else conn


@contextmanager
def _checked_out_ro_connection(authority: object):
    file_identity = _verified_catalog_identity(authority)
    if file_identity is None:
        yield None
        return
    pool_key = (authority.cache_identity, id(authority))
    conn = _acquire_or_open_ro(authority, file_identity)
    healthy = False
    try:
        yield conn
        healthy = True
    finally:
        if healthy:
            _RO_POOL.release(pool_key, file_identity, conn)
        else:
            _close_quietly(conn)


def _create_empty_db_file(root_fd: int) -> None:
    flags = os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(_CATALOG_DB_NAME, flags, 0o600, dir_fd=root_fd)
        os.close(fd)
    except FileExistsError:
        _verify_sqlite_files(root_fd)
    except OSError as exc:
        raise _catalog_invalid(exc)


def _ensure_db_file(root_fd: int) -> None:
    if _verify_sqlite_files(root_fd) is None:
        _create_empty_db_file(root_fd)


def _initialize_if_empty(conn: sqlite3.Connection) -> None:
    conn.execute(_CREATE_DERIVATIVES_SQL)
    conn.execute(_CREATE_META_SQL)
    existing = conn.execute("SELECT COUNT(*) FROM catalog_meta").fetchone()[0]
    if existing != 0:
        return
    empty_head = compute_head_seal(0, _ZERO_XOR_HEX)
    meta_rows = (
        ("schema_id", _CATALOG_SCHEMA_ID),
        ("entry_count", "0"),
        ("row_seals_xor_sha256", _ZERO_XOR_HEX),
        ("catalog_head_seal_sha256", empty_head),
    )
    conn.executemany("INSERT INTO catalog_meta(key, value) VALUES (?, ?)", meta_rows)


def _open_rw_connection(authority: object) -> sqlite3.Connection:
    from .media_presentation import _open_admitted_root

    root_fd = _open_admitted_root(authority, "cache")
    try:
        _ensure_db_file(root_fd)
    finally:
        os.close(root_fd)
    conn = sqlite3.connect(
        _sqlite_uri(authority.cache_root, "rw"),
        uri=True,
        timeout=_BUSY_TIMEOUT_MS / 1000.0,
        isolation_level=None,
    )
    try:
        conn.execute(f"PRAGMA busy_timeout={_BUSY_TIMEOUT_MS}")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("BEGIN IMMEDIATE")
        _initialize_if_empty(conn)
        _verify_schema(conn)
        _verify_meta(conn)
        conn.execute("COMMIT")
        return conn
    except Exception:
        _close_quietly(conn)
        raise


def _commit_upsert(
    conn: sqlite3.Connection,
    derivative_id: str,
    entry: dict[str, object],
) -> str:
    entry_bytes = canonical_bytes(entry)
    new_seal = compute_row_seal(derivative_id, entry)
    conn.execute("BEGIN IMMEDIATE")
    count, xor_hex, _ = _verify_meta(conn)
    existing = conn.execute(
        "SELECT row_seal_sha256 FROM derivatives WHERE derivative_id = ?",
        (derivative_id,),
    ).fetchone()
    if existing is None:
        new_count = count + 1
        new_xor = _xor_hex_digests(xor_hex, new_seal)
    else:
        new_count = count
        new_xor = _xor_hex_digests(_xor_hex_digests(xor_hex, existing[0]), new_seal)
    new_head = compute_head_seal(new_count, new_xor)
    conn.execute(
        """
        INSERT INTO derivatives (
            derivative_id, window, sample_id, parent_commitment_sha256,
            profile, entry_json, row_seal_sha256
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(derivative_id) DO UPDATE SET
            window = excluded.window,
            sample_id = excluded.sample_id,
            parent_commitment_sha256 = excluded.parent_commitment_sha256,
            profile = excluded.profile,
            entry_json = excluded.entry_json,
            row_seal_sha256 = excluded.row_seal_sha256
        """,
        (
            derivative_id,
            entry["window"],
            entry["sample_id"],
            entry["parent_commitment_sha256"],
            entry["profile"],
            sqlite3.Binary(entry_bytes),
            new_seal,
        ),
    )
    conn.executemany(
        "UPDATE catalog_meta SET value = ? WHERE key = ?",
        (
            (str(new_count), "entry_count"),
            (new_xor, "row_seals_xor_sha256"),
            (new_head, "catalog_head_seal_sha256"),
        ),
    )
    conn.execute("COMMIT")
    return new_head


def upsert_catalog_entry(authority: object, derivative_id: str, entry: dict[str, object]) -> str:
    """Atomically upsert a sealed derivative row and update the catalog head seal."""
    conn = _open_rw_connection(authority)
    try:
        return _commit_upsert(conn, derivative_id, entry)
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass
        raise
    finally:
        _close_quietly(conn)


def _fetch_single_row(conn: sqlite3.Connection, derivative_id: str) -> tuple[object, ...] | None:
    try:
        return conn.execute(
            """
            SELECT derivative_id, window, sample_id, parent_commitment_sha256,
                   profile, entry_json, row_seal_sha256
            FROM derivatives
            WHERE derivative_id = ?
            """,
            (derivative_id,),
        ).fetchone()
    except sqlite3.Error as exc:
        raise _catalog_invalid(exc)


def lookup_catalog_entry(authority: object, derivative_id: str) -> tuple[dict[str, object] | None, str]:
    """Point-lookup one derivative row in O(log E) without loading the full catalog."""
    with _checked_out_ro_connection(authority) as conn:
        if conn is None:
            return None, ""
        _verify_schema(conn)
        _, _, head_seal = _verify_meta(conn)
        row = _fetch_single_row(conn, derivative_id)
        if row is None:
            return None, head_seal
        _, entry, _ = _decode_and_verify_row(row)
        return entry, head_seal


def _stream_all_rows(conn: sqlite3.Connection) -> tuple[dict[str, dict[str, object]], str]:
    try:
        cursor = conn.execute(
            """
            SELECT derivative_id, window, sample_id, parent_commitment_sha256,
                   profile, entry_json, row_seal_sha256
            FROM derivatives
            ORDER BY derivative_id ASC
            """
        )
        return _verify_cursor_rows(cursor)
    except sqlite3.Error as exc:
        raise _catalog_invalid(exc)


def load_all_catalog_entries(authority: object) -> tuple[dict[str, dict[str, object]], str]:
    """Stream and cryptographically verify all rows against the catalog head seal."""
    with _checked_out_ro_connection(authority) as conn:
        if conn is None:
            return {}, ""
        _verify_schema(conn)
        expected_count, expected_xor, head_seal = _verify_meta(conn)
        entries, actual_xor = _stream_all_rows(conn)
        _require_catalog_valid(len(entries) == expected_count and actual_xor == expected_xor)
        return entries, head_seal


def _verify_cursor_rows(cursor: sqlite3.Cursor) -> tuple[dict[str, dict[str, object]], str]:
    entries: dict[str, dict[str, object]] = {}
    running_xor = _ZERO_XOR_HEX
    for row in cursor:
        derivative_id, entry, row_seal = _decode_and_verify_row(row)
        entries[derivative_id] = entry
        running_xor = _xor_hex_digests(running_xor, row_seal)
    return entries, running_xor


def catalog_head_seal(authority: object) -> str:
    """Return the verified catalog head seal in O(1), or empty string if absent."""
    with _checked_out_ro_connection(authority) as conn:
        if conn is None:
            return ""
        _verify_schema(conn)
        _, _, head_seal = _verify_meta(conn)
        return head_seal
