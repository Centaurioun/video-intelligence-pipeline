"""Shared private SQLite path hardening, initialization, and schema validation."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
import stat


@dataclass(frozen=True)
class PrivateSqliteErrors:
    """Store-specific exception type and error codes."""

    error_type: type[Exception]
    path_unsafe: str
    owner_mismatch: str
    permissions_too_open: str
    integrity_failed: str
    foreign_key_failed: str
    schema_corrupt: str
    schema_version_unsupported: str
    data_invalid: str


@dataclass(frozen=True)
class PrivateSqliteSpec:
    """Configuration for opening and validating a private SQLite store."""

    meta_table: str
    required_tables: frozenset[str]
    schema_version: int
    create_schema: Callable[[sqlite3.Connection], None]
    validate_rows: Callable[[sqlite3.Connection], None]
    errors: PrivateSqliteErrors


def _require(condition: bool, error_type: type[Exception], code: str) -> None:
    if not condition:
        raise error_type(code)


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _create_private_file_if_absent(path: str) -> None:
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        return
    os.close(descriptor)


def _stat_or_create_private_file(path: str) -> os.stat_result:
    try:
        return os.lstat(path)
    except FileNotFoundError:
        _create_private_file_if_absent(path)
        return os.lstat(path)


def _verify_private_stat(
    st: os.stat_result, errors: PrivateSqliteErrors
) -> None:
    is_regular = not stat.S_ISLNK(st.st_mode) and stat.S_ISREG(st.st_mode)
    _require(is_regular, errors.error_type, errors.path_unsafe)
    _require(st.st_uid == os.getuid(), errors.error_type, errors.owner_mismatch)
    _require(
        stat.S_IMODE(st.st_mode) & 0o077 == 0,
        errors.error_type,
        errors.permissions_too_open,
    )


def ensure_private_sqlite_path(path: str, errors: PrivateSqliteErrors) -> bool:
    """Validate or privately create the file and report whether it is empty."""
    if path == ":memory:":
        return True
    st = _stat_or_create_private_file(path)
    _verify_private_stat(st, errors)
    return st.st_size == 0


def _pragma_rows(db: sqlite3.Connection, pragma: str, name: str) -> tuple:
    return tuple(db.execute(f"PRAGMA {pragma}({_quote_ident(name)})"))


def _table_pragmas(db: sqlite3.Connection, objects: tuple, pragma: str) -> tuple:
    return tuple(
        (name, _pragma_rows(db, pragma, name))
        for obj_type, name, _, _ in objects
        if obj_type == "table"
    )


def _index_pragmas(db: sqlite3.Connection, objects: tuple) -> tuple:
    return tuple(
        (name, _pragma_rows(db, "index_xinfo", name))
        for obj_type, name, _, _ in objects
        if obj_type == "index"
    )


def schema_fingerprint(db: sqlite3.Connection) -> tuple:
    """Compute a canonical DDL fingerprint from sqlite_master and SQLite PRAGMAs."""
    objects = tuple(
        db.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master "
            "WHERE name NOT GLOB 'sqlite_*' ORDER BY type,name"
        )
    )
    return (
        objects,
        _table_pragmas(db, objects, "table_xinfo"),
        _index_pragmas(db, objects),
        _table_pragmas(db, objects, "foreign_key_list"),
    )


def canonical_schema_fingerprint(
    create_schema: Callable[[sqlite3.Connection], None],
) -> tuple:
    """Build the expected canonical schema fingerprint in an in-memory database."""
    db = sqlite3.connect(":memory:")
    try:
        create_schema(db)
        return schema_fingerprint(db)
    finally:
        db.close()


def _validate_meta_table(db: sqlite3.Connection, spec: PrivateSqliteSpec) -> None:
    errors = spec.errors
    quoted = _quote_ident(spec.meta_table)
    meta = db.execute(f"PRAGMA table_info({quoted})").fetchall()
    _require(len(meta) == 1, errors.error_type, errors.schema_corrupt)
    col = meta[0]
    valid_col = col[1] == "schema_version" and col[3] == 1
    _require(valid_col, errors.error_type, errors.schema_corrupt)
    _require(
        col[2].upper() == "INTEGER",
        errors.error_type,
        errors.schema_version_unsupported,
    )
    version = db.execute(
        f"SELECT schema_version,typeof(schema_version) FROM {quoted}"
    ).fetchall()
    _require(
        version == [(spec.schema_version, "integer")],
        errors.error_type,
        errors.schema_version_unsupported,
    )


def _validate_schema(db: sqlite3.Connection, spec: PrivateSqliteSpec) -> None:
    errors = spec.errors
    names = {
        row[0]
        for row in db.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT GLOB 'sqlite_*'"
        )
    }
    _require(
        spec.required_tables.issubset(names),
        errors.error_type,
        errors.schema_corrupt,
    )
    _validate_meta_table(db, spec)
    _require(
        schema_fingerprint(db) == canonical_schema_fingerprint(spec.create_schema),
        errors.error_type,
        errors.schema_corrupt,
    )


def _check_integrity(db: sqlite3.Connection, spec: PrivateSqliteSpec) -> None:
    errors = spec.errors
    _require(
        db.execute("PRAGMA quick_check").fetchone()[0] == "ok",
        errors.error_type,
        errors.integrity_failed,
    )
    _require(
        not db.execute("PRAGMA foreign_key_check").fetchall(),
        errors.error_type,
        errors.foreign_key_failed,
    )
    meta_count = db.execute(
        f"SELECT count(*) FROM {_quote_ident(spec.meta_table)}"
    ).fetchone()[0]
    _require(meta_count == 1, errors.error_type, errors.data_invalid)


def _rollback_if_active(db: sqlite3.Connection) -> None:
    if db.in_transaction:
        db.execute("ROLLBACK")


def _initialize_store(
    db: sqlite3.Connection, spec: PrivateSqliteSpec, *, initially_empty: bool
) -> None:
    try:
        # Serialize first creation, but allow validation to read alongside a writer.
        db.execute("BEGIN IMMEDIATE" if initially_empty else "BEGIN")
        # Another first opener may have initialized the empty file before this lock.
        if initially_empty and db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone() is None:
            spec.create_schema(db)
        else:
            _validate_schema(db, spec)
        _check_integrity(db, spec)
        spec.validate_rows(db)
        db.execute("COMMIT")
    except Exception:
        _rollback_if_active(db)
        raise


def _verify_post_open_inode(
    db_path: str, before_stat: os.stat_result | None, errors: PrivateSqliteErrors
) -> None:
    if before_stat is None:
        return
    try:
        after_stat = os.lstat(db_path)
    except OSError as exc:
        raise errors.error_type(errors.path_unsafe) from exc
    _verify_private_stat(after_stat, errors)
    same_inode = (after_stat.st_dev, after_stat.st_ino) == (
        before_stat.st_dev,
        before_stat.st_ino,
    )
    _require(same_inode, errors.error_type, errors.path_unsafe)


def open_private_sqlite_store(
    database: str | Path, spec: PrivateSqliteSpec
) -> sqlite3.Connection:
    """Open, harden, initialize, and validate a private SQLite database."""
    db_path = str(database)
    initially_empty = ensure_private_sqlite_path(db_path, spec.errors)
    before_stat = None if db_path == ":memory:" else os.lstat(db_path)
    db = sqlite3.connect(db_path, timeout=5, isolation_level=None)
    try:
        _verify_post_open_inode(db_path, before_stat, spec.errors)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        _initialize_store(db, spec, initially_empty=initially_empty)
    except sqlite3.DatabaseError as exc:
        db.close()
        raise spec.errors.error_type(spec.errors.integrity_failed) from exc
    except Exception:
        db.close()
        raise
    return db
