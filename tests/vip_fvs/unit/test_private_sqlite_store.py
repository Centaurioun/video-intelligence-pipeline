"""Unit tests for the shared private SQLite store helper."""
from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import stat
import threading

import pytest

from vip_fvs._private_sqlite_store import (
    PrivateSqliteErrors,
    PrivateSqliteSpec,
    canonical_schema_fingerprint,
    open_private_sqlite_store,
    schema_fingerprint,
)


class _StoreError(RuntimeError):
    """Test-only store error."""


def _create_test_schema(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE store_meta (schema_version INTEGER NOT NULL)")
    db.execute("INSERT INTO store_meta VALUES (1)")
    db.execute("CREATE TABLE parents (parent_id TEXT PRIMARY KEY)")
    db.execute(
        "CREATE TABLE items ("
        "item_id TEXT PRIMARY KEY, "
        "parent_id TEXT NOT NULL REFERENCES parents(parent_id)"
        ")"
    )


def _validate_test_rows(db: sqlite3.Connection) -> None:
    for (item_id,) in db.execute("SELECT item_id FROM items"):
        if not isinstance(item_id, str) or not item_id.startswith("item_"):
            raise _StoreError("TEST_DATA_INVALID")


_TEST_SPEC = PrivateSqliteSpec(
    meta_table="store_meta",
    required_tables=frozenset({"store_meta", "parents", "items"}),
    schema_version=1,
    create_schema=_create_test_schema,
    validate_rows=_validate_test_rows,
    errors=PrivateSqliteErrors(
        error_type=_StoreError,
        path_unsafe="TEST_PATH_UNSAFE",
        owner_mismatch="TEST_OWNER_MISMATCH",
        permissions_too_open="TEST_PERMISSIONS_TOO_OPEN",
        integrity_failed="TEST_INTEGRITY_FAILED",
        foreign_key_failed="TEST_FK_FAILED",
        schema_corrupt="TEST_SCHEMA_CORRUPT",
        schema_version_unsupported="TEST_VERSION_UNSUPPORTED",
        data_invalid="TEST_DATA_INVALID",
    ),
)


def _make_symlink(tmp_path: Path) -> Path:
    target = tmp_path / "target.sqlite"
    target.write_bytes(b"")
    os.chmod(target, 0o600)
    link = tmp_path / "link.sqlite"
    link.symlink_to(target)
    return link


def _make_broken_symlink(tmp_path: Path) -> Path:
    link = tmp_path / "broken.sqlite"
    link.symlink_to(tmp_path / "missing.sqlite")
    return link


def _make_directory(tmp_path: Path) -> Path:
    directory = tmp_path / "dir.sqlite"
    directory.mkdir()
    return directory


def _make_regular_file(tmp_path: Path, name: str, mode: int) -> Path:
    path = tmp_path / name
    path.write_bytes(b"")
    os.chmod(path, mode)
    return path


_UNSAFE_PATH_BUILDERS = {
    "symlink": _make_symlink,
    "broken_symlink": _make_broken_symlink,
    "directory": _make_directory,
    "open_perms": lambda root: _make_regular_file(root, "open_perms.sqlite", 0o644),
    "wrong_uid": lambda root: _make_regular_file(root, "wrong_uid.sqlite", 0o600),
}


def _open_after_barrier(
    db_path: Path, barrier: threading.Barrier, errors: list[Exception]
) -> None:
    barrier.wait()
    try:
        conn = open_private_sqlite_store(db_path, _TEST_SPEC)
        conn.close()
    except Exception as exc:
        errors.append(exc)


def test_open_creates_0o600_file_under_0o022_umask_and_sets_pragmas(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "private.sqlite"
    prior_umask = os.umask(0o022)
    try:
        db = open_private_sqlite_store(db_path, _TEST_SPEC)
    finally:
        os.umask(prior_umask)
    try:
        assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
        assert db.isolation_level is None
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert schema_fingerprint(db) == canonical_schema_fingerprint(
            _create_test_schema
        )
    finally:
        db.close()


def test_memory_database_skips_filesystem_checks() -> None:
    db = open_private_sqlite_store(":memory:", _TEST_SPEC)
    try:
        db.execute("INSERT INTO parents(parent_id) VALUES ('p1')")
        db.execute("INSERT INTO items(item_id,parent_id) VALUES ('item_1','p1')")
        assert db.execute("SELECT count(*) FROM items").fetchone()[0] == 1
    finally:
        db.close()


def _forbid_connect(*_args, **_kwargs):
    raise AssertionError("sqlite3.connect must not run on unsafe paths")


@pytest.mark.parametrize(
    "kind,expected_code",
    [
        ("symlink", "TEST_PATH_UNSAFE"),
        ("broken_symlink", "TEST_PATH_UNSAFE"),
        ("directory", "TEST_PATH_UNSAFE"),
        ("open_perms", "TEST_PERMISSIONS_TOO_OPEN"),
        ("wrong_uid", "TEST_OWNER_MISMATCH"),
    ],
)
def test_unsafe_paths_fail_closed_before_sqlite_connect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str, expected_code: str
) -> None:
    path = _UNSAFE_PATH_BUILDERS[kind](tmp_path)
    if kind == "wrong_uid":
        monkeypatch.setattr(os, "getuid", lambda: os.lstat(path).st_uid + 1)
    monkeypatch.setattr(sqlite3, "connect", _forbid_connect)
    with pytest.raises(_StoreError, match=expected_code):
        open_private_sqlite_store(path, _TEST_SPEC)


def test_concurrent_first_run_initialization_serializes_cleanly(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "concurrent.sqlite"
    barrier = threading.Barrier(4)
    errors: list[Exception] = []
    threads = [
        threading.Thread(
            target=_open_after_barrier, args=(db_path, barrier, errors)
        )
        for _ in range(4)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors
    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600


def _mutate_store_db(db_path: Path, sql: str) -> bytes:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.executescript(sql)
        conn.commit()
    finally:
        conn.close()
    return db_path.read_bytes()


@pytest.mark.parametrize(
    "mutation,expected_code",
    [
        (
            "INSERT INTO items(item_id,parent_id) VALUES ('item_orphan','missing')",
            "TEST_FK_FAILED",
        ),
        (
            "UPDATE store_meta SET schema_version=2",
            "TEST_VERSION_UNSUPPORTED",
        ),
        (
            "CREATE TABLE rogue (x TEXT)",
            "TEST_SCHEMA_CORRUPT",
        ),
        (
            "INSERT INTO parents(parent_id) VALUES ('p1');"
            "INSERT INTO items(item_id,parent_id) VALUES ('bad_id','p1')",
            "TEST_DATA_INVALID",
        ),
    ],
)
def test_validation_failures_preserve_file_bytes(
    tmp_path: Path, mutation: str, expected_code: str
) -> None:
    db_path = tmp_path / "validated.sqlite"
    open_private_sqlite_store(db_path, _TEST_SPEC).close()
    before = _mutate_store_db(db_path, mutation)
    with pytest.raises(_StoreError, match=expected_code):
        open_private_sqlite_store(db_path, _TEST_SPEC)
    assert db_path.read_bytes() == before


def test_corrupt_bytes_fail_with_integrity_error_and_preserve_bytes(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "corrupt.sqlite"
    db_path.write_bytes(b"corrupt payload")
    os.chmod(db_path, 0o600)
    with pytest.raises(_StoreError, match="TEST_INTEGRITY_FAILED"):
        open_private_sqlite_store(db_path, _TEST_SPEC)
    assert db_path.read_bytes() == b"corrupt payload"
