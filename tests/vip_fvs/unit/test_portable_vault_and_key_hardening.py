"""Unit tests for backup vault SQLite unification, publisher key checks, and 0o600 writes."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sqlite3
import stat
import sys

import pytest

from vip_fvs import (
    portable_backup as backup,
    portable_collections as collections_cli,
    portable_reader as reader_cli,
    portable_settings as settings,
    portable_snapshot as ps,
)
from vip_fvs._private_sqlite_store import (
    canonical_schema_fingerprint,
    open_private_sqlite_store,
    schema_fingerprint,
)
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


def _mutate_vault_db(vault_path: Path, sql: str) -> bytes:
    conn = sqlite3.connect(vault_path)
    try:
        conn.execute("PRAGMA foreign_keys=OFF")
        conn.executescript(sql)
        conn.commit()
    finally:
        conn.close()
    return vault_path.read_bytes()


def _create_legacy_vault(base: Path, library: str, pin: bytes) -> Path:
    base.mkdir(mode=0o700)
    vault_path = base / "vault"
    conn = sqlite3.connect(vault_path)
    try:
        conn.executescript(
            "CREATE TABLE owner(library TEXT, pin BLOB);"
            "CREATE TABLE versions(seq INTEGER PRIMARY KEY, raw BLOB, signature BLOB);"
            "CREATE TABLE pieces(digest TEXT, part INTEGER, data BLOB, PRIMARY KEY(digest, part));"
            "CREATE TABLE refs(seq INTEGER, digest TEXT, PRIMARY KEY(seq, digest));"
        )
        conn.execute("INSERT INTO owner VALUES(?, ?)", (library, pin))
        conn.commit()
    finally:
        conn.close()
    os.chmod(vault_path, 0o600)
    return vault_path


def test_vault_create_and_connection_use_private_sqlite_store(tmp_path: Path) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault_dir"
    prior_umask = os.umask(0o022)
    try:
        backup.create(base, "lib_demo", key.public_key())
    finally:
        os.umask(prior_umask)

    vault_path = base / "vault"
    assert stat.S_IMODE(vault_path.stat().st_mode) == 0o600

    with backup.connection(base, key.public_key()) as db:
        assert db.execute("PRAGMA trusted_schema").fetchone()[0] == 0
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert schema_fingerprint(db) == canonical_schema_fingerprint(
            backup._create_vault_schema
        )
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO owner(id, library, pin) VALUES (2, 'other', ?)",
                (key.public_key().public_bytes_raw(),),
            )


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    [
        ("CREATE TABLE rogue (x TEXT)", "VAULT_SCHEMA_CORRUPT"),
        ("UPDATE vault_meta SET schema_version=2", "VAULT_SCHEMA_VERSION_UNSUPPORTED"),
        ("DELETE FROM owner", "VAULT_DATA_INVALID"),
        ("UPDATE owner SET library='   '", "VAULT_DATA_INVALID"),
        ("UPDATE owner SET pin=x'00'", "VAULT_DATA_INVALID"),
        (
            "INSERT INTO refs(seq, digest) VALUES (99, 'abc')",
            "VAULT_FOREIGN_KEY_INTEGRITY_FAILED",
        ),
    ],
)
def test_vault_connection_rejects_tampered_schema_and_owner_data(
    tmp_path: Path, mutation: str, expected_code: str
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault_dir"
    backup.create(base, "lib_demo", key.public_key())
    before = _mutate_vault_db(base / "vault", mutation)

    with pytest.raises(backup.VaultError, match=expected_code):
        with backup.connection(base, key.public_key()):
            pass
    assert (base / "vault").read_bytes() == before


def test_vault_connection_rejects_legacy_vault_without_vault_meta(
    tmp_path: Path,
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "legacy_vault"
    _create_legacy_vault(base, "lib_demo", key.public_key().public_bytes_raw())

    with pytest.raises(backup.VaultError, match="VAULT_SCHEMA_CORRUPT"):
        with backup.connection(base, key.public_key()):
            pass


def test_vault_connection_rejects_open_permissions_without_rewriting(
    tmp_path: Path,
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault_dir"
    backup.create(base, "lib_demo", key.public_key())
    vault_path = base / "vault"
    os.chmod(vault_path, 0o644)

    with pytest.raises(backup.VaultError, match="VAULT_PERMISSIONS_TOO_OPEN"):
        with backup.connection(base, key.public_key()):
            pass
    assert stat.S_IMODE(vault_path.stat().st_mode) == 0o644


def test_vault_connection_rejects_foreign_uid_and_symlinks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault_dir"
    backup.create(base, "lib_demo", key.public_key())

    symlink_base = tmp_path / "symlink_base"
    symlink_base.symlink_to(base)
    with pytest.raises(backup.VaultError, match="VAULT_PATH_UNSAFE"):
        with backup.connection(symlink_base, key.public_key()):
            pass

    real_uid = os.lstat(base / "vault").st_uid
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(backup.VaultError, match="VAULT_OWNER_MISMATCH"):
        with backup.connection(base, key.public_key()):
            pass


def test_vault_connection_missing_vault_raises_without_creating_file(
    tmp_path: Path,
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "empty_dir"
    base.mkdir(mode=0o700)

    with pytest.raises(FileNotFoundError):
        with backup.connection(base, key.public_key()):
            pass
    assert not (base / "vault").exists()


@pytest.mark.parametrize(
    "token",
    [
        "VAULT_PATH_UNSAFE",
        "VAULT_OWNER_MISMATCH",
        "VAULT_PERMISSIONS_TOO_OPEN",
        "VAULT_INTEGRITY_FAILED",
        "VAULT_FOREIGN_KEY_INTEGRITY_FAILED",
        "VAULT_SCHEMA_CORRUPT",
        "VAULT_SCHEMA_VERSION_UNSUPPORTED",
        "VAULT_DATA_INVALID",
        "UNSAFE_KEY",
        "KEY_OWNER_MISMATCH",
        "KEY_PERMISSIONS_TOO_OPEN",
        "INVALID_KEY",
    ],
)
def test_vault_and_key_error_codes_map_to_invalid_vault(token: str) -> None:
    code = settings.classify_storage_error(backup.VaultError(token))
    assert code == "INVALID_VAULT"
    assert code in settings.ALLOWED_ERROR_CODES


def test_load_publisher_key_accepts_valid_0o600_key(tmp_path: Path) -> None:
    created = ps.new_key(tmp_path / "publisher.key")
    loaded = ps.load_publisher_key(tmp_path, "publisher.key")
    assert loaded.public_key().public_bytes_raw() == created.public_key().public_bytes_raw()


@pytest.mark.parametrize("mode", [0o644, 0o640, 0o604])
def test_load_publisher_key_rejects_permissive_modes_without_rewriting(
    tmp_path: Path, mode: int
) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)
    os.chmod(key_path, mode)

    with pytest.raises(ValueError, match="KEY_PERMISSIONS_TOO_OPEN"):
        ps.load_publisher_key(tmp_path, "publisher.key")
    assert stat.S_IMODE(key_path.stat().st_mode) == mode


def test_load_publisher_key_rejects_foreign_uid_symlink_hardlink_and_bad_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)

    link_path = tmp_path / "symlink.key"
    link_path.symlink_to(key_path)
    with pytest.raises(OSError):
        ps.load_publisher_key(tmp_path, "symlink.key")

    hard_path = tmp_path / "hardlink.key"
    os.link(key_path, hard_path)
    with pytest.raises(ValueError, match="UNSAFE_KEY"):
        ps.load_publisher_key(tmp_path, "hardlink.key")
    hard_path.unlink()

    short_path = tmp_path / "short.key"
    ps.write_private_atomic(short_path, b"x" * 31)
    with pytest.raises(ValueError, match="INVALID_KEY"):
        ps.load_publisher_key(tmp_path, "short.key")

    real_uid = os.lstat(key_path).st_uid
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(ValueError, match="KEY_OWNER_MISMATCH"):
        ps.load_publisher_key(tmp_path, "publisher.key")


def _cli_runner(module, argv_builder):
    def _run(tmp_path: Path, key_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "argv", argv_builder(tmp_path, key_path))
        module.main()

    return _run


_CALL_SITE_RUNNERS = {
    "portable_backup": _cli_runner(
        backup,
        lambda root, key: [
            "portable_backup", "--vault", str(root / "vault"),
            "save", "--key", str(key), "--state", str(root / "state"),
        ],
    ),
    "portable_reader_checkpoint": _cli_runner(
        reader_cli,
        lambda root, key: [
            "portable_reader", "checkpoint", "--reader", str(root / "reader"),
            "--state", str(root / "state"), "--key", str(key),
        ],
    ),
    "portable_reader_export": _cli_runner(
        reader_cli,
        lambda root, key: [
            "portable_reader", "export", "--key", str(key),
            "--snapshot", str(root / "snap"), "--library", "lib_demo",
            "--state", str(root / "state"),
        ],
    ),
    "portable_collections": _cli_runner(
        collections_cli,
        lambda root, _key: [
            "portable_collections", str(root), "export", str(root / "out.pkg"),
        ],
    ),
    "portable_settings": lambda root, _key, _mp: settings.request(
        root, {"action": "status"}
    ),
}


@pytest.mark.parametrize(
    "site",
    [
        "portable_backup",
        "portable_reader_checkpoint",
        "portable_reader_export",
        "portable_settings",
        "portable_collections",
    ],
)
def test_all_five_key_call_sites_reject_permissive_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site: str
) -> None:
    (tmp_path / "personal").mkdir(mode=0o700)
    PersonalLibraryRegistry(tmp_path / "personal/registry").close()
    backups = tmp_path / "backups"
    backups.mkdir(mode=0o700)
    key_path = backups / "publisher.key"
    ps.new_key(key_path)
    os.chmod(key_path, 0o644)

    prior_umask = os.umask(0o022)
    try:
        with pytest.raises(ValueError, match="KEY_PERMISSIONS_TOO_OPEN"):
            _CALL_SITE_RUNNERS[site](tmp_path, key_path, monkeypatch)
    finally:
        os.umask(prior_umask)


def test_watch_json_and_backups_public_atomic_0o600_under_0o022_umask(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = tmp_path / "personal"
    state.mkdir(mode=0o700)
    reg = PersonalLibraryRegistry(state / "registry")
    try:
        library = reg.create("Demo", str(tmp_path / "media"))
    finally:
        reg.close()

    monkeypatch.setattr(backup, "save", lambda base, st, key: 1)

    prior_umask = os.umask(0o022)
    try:
        result = settings.request(
            tmp_path, {"action": "save", "library_id": library.library_id}
        )
        assert result == {"saved": 1}
        public_path = tmp_path / "backups/public"
        assert stat.S_IMODE(public_path.stat().st_mode) == 0o600
        assert len(bytes.fromhex(public_path.read_text().strip())) == 32

        vault_dir = tmp_path / "backups" / library.library_id
        backup._report(vault_dir, saved=1)
        watch_path = vault_dir / "watch.json"
        assert stat.S_IMODE(watch_path.stat().st_mode) == 0o600
        assert json.loads(watch_path.read_text())["saved"] == 1
    finally:
        os.umask(prior_umask)


def test_portable_backup_main_sets_restrictive_umask(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    pub_hex = key.public_key().public_bytes_raw().hex()
    vault = tmp_path / "vault"
    argv = [
        "portable_backup", "--vault", str(vault),
        "init", "--public", pub_hex, "--library", "lib_demo",
    ]
    monkeypatch.setattr(sys, "argv", argv)
    prior_umask = os.umask(0o022)
    try:
        backup.main()
        applied = os.umask(prior_umask)
        assert applied == 0o077
    finally:
        os.umask(prior_umask)


def test_post_open_inode_swap_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault_dir"
    backup.create(base, "lib_demo", key.public_key())
    vault_path = base / "vault"
    replacement = tmp_path / "replacement"
    replacement.write_bytes(vault_path.read_bytes())
    os.chmod(replacement, 0o600)

    real_connect = sqlite3.connect

    def swap_on_connect(db_path, *args, **kwargs):
        conn = real_connect(db_path, *args, **kwargs)
        os.replace(replacement, vault_path)
        return conn

    monkeypatch.setattr(sqlite3, "connect", swap_on_connect)
    with pytest.raises(backup.VaultError, match="VAULT_PATH_UNSAFE"):
        open_private_sqlite_store(vault_path, backup._VAULT_SPEC)
