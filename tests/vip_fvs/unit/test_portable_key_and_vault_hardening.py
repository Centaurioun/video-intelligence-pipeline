"""Unit tests for private key reader hardening and backup vault security controls."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path

import pytest

from vip_fvs import portable_backup as backup
from vip_fvs import portable_collections as collections
from vip_fvs import portable_reader as reader
from vip_fvs import portable_settings as settings
from vip_fvs import portable_snapshot as ps


@pytest.fixture(autouse=True)
def _restore_umask():
    saved = os.umask(0o022)
    os.umask(saved)
    try:
        yield
    finally:
        os.umask(saved)


def _create_legacy_vault(base: Path, library: str, public: ps.Ed25519PublicKey) -> Path:
    base.mkdir(mode=0o700)
    vault_path = base / "vault"
    fd = os.open(vault_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_CLOEXEC, 0o600)
    os.close(fd)
    with contextlib.closing(sqlite3.connect(vault_path)) as db, db:
        db.executescript(
            """
            PRAGMA auto_vacuum=FULL;
            CREATE TABLE owner(library TEXT, pin BLOB);
            CREATE TABLE versions(seq INTEGER PRIMARY KEY, raw BLOB, signature BLOB);
            CREATE TABLE pieces(digest TEXT, part INTEGER, data BLOB, PRIMARY KEY(digest, part));
            CREATE TABLE refs(seq INTEGER, digest TEXT, PRIMARY KEY(seq, digest));
            """
        )
        db.execute("INSERT INTO owner VALUES(?, ?)", (library, public.public_bytes_raw()))
    return vault_path


def test_read_private_key_accepts_valid_private_key(tmp_path: Path) -> None:
    key_path = tmp_path / "publisher.key"
    key = ps.new_key(key_path)
    raw = ps.read_private_key(tmp_path, "publisher.key")
    assert raw == key.private_bytes_raw()
    assert len(raw) == 32


@pytest.mark.parametrize("mode", [0o640, 0o604, 0o644, 0o620, 0o602, 0o610, 0o601])
def test_read_private_key_rejects_group_or_world_permissions_without_chmod(
    tmp_path: Path, mode: int
) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)
    key_path.chmod(mode)
    with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
        ps.read_private_key(tmp_path, "publisher.key")
    assert stat.S_IMODE(key_path.stat().st_mode) == mode


def test_read_private_key_rejects_foreign_uid(tmp_path: Path, monkeypatch) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)
    real_uid = os.getuid()
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(ValueError, match="PRIVATE_KEY_OWNER_MISMATCH"):
        ps.read_private_key(tmp_path, "publisher.key")


def test_read_private_key_rejects_symlink_hardlink_and_non_regular(tmp_path: Path) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)

    sym = tmp_path / "sym.key"
    sym.symlink_to(key_path)
    with pytest.raises(OSError):
        ps.read_private_key(tmp_path, "sym.key")

    hard = tmp_path / "hard.key"
    hard.hardlink_to(key_path)
    with pytest.raises(ValueError, match="UNSAFE_MEMBER"):
        ps.read_private_key(tmp_path, "hard.key")
    hard.unlink()

    subdir = tmp_path / "dir.key"
    subdir.mkdir(mode=0o700)
    with pytest.raises(ValueError, match="UNSAFE_MEMBER"):
        ps.read_private_key(tmp_path, "dir.key")

    fifo = tmp_path / "fifo.key"
    os.mkfifo(fifo, 0o600)
    with pytest.raises(ValueError, match="UNSAFE_MEMBER"):
        ps.read_private_key(tmp_path, "fifo.key")


@pytest.mark.parametrize("payload", [b"", b"a" * 31, b"a" * 33])
def test_read_private_key_enforces_exact_32_byte_length(
    tmp_path: Path, payload: bytes
) -> None:
    key_path = tmp_path / "bad.key"
    fd = os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(payload)
    with pytest.raises(ValueError, match="INVALID_PRIVATE_KEY"):
        ps.read_private_key(tmp_path, "bad.key")


def test_all_five_call_sites_reject_permissive_private_key(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    key_path = tmp_path / "publisher.key"
    ps.new_key(key_path)
    key_path.chmod(0o644)

    # 1. portable_backup.main (save & watch)
    for action in ("save", "watch"):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "portable_backup",
                "--vault",
                str(tmp_path / "vault"),
                action,
                "--key",
                str(key_path),
                "--state",
                str(tmp_path / "state"),
            ],
        )
        with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
            backup.main()

    # 2. portable_reader._managed (checkpoint)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "portable_reader",
            "checkpoint",
            "--reader",
            str(tmp_path / "reader"),
            "--state",
            str(tmp_path / "state"),
            "--key",
            str(key_path),
        ],
    )
    with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
        reader.main()

    # 3. portable_reader.main (export)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "portable_reader",
            "export",
            "--key",
            str(key_path),
            "--snapshot",
            str(tmp_path / "snap"),
            "--library",
            "home",
            "--state",
            str(tmp_path / "state"),
        ],
    )
    with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
        reader.main()

    # 4. portable_settings.request & main (publisher.key)
    ws = tmp_path / "ws"
    (ws / "personal").mkdir(parents=True, mode=0o700)
    (ws / "backups").mkdir(parents=True, mode=0o700)
    ws_key = ws / "backups/publisher.key"
    ps.new_key(ws_key)
    ws_key.chmod(0o640)
    with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
        settings.request(ws, {"action": "status"})

    monkeypatch.setattr(sys, "stdin", io.StringIO('{"action": "status"}'))
    with pytest.raises(SystemExit) as exc_info:
        settings.main(ws)
    assert exc_info.value.code == 1
    err = json.loads(capsys.readouterr().err)
    assert err == {"error_code": "PERMISSION_DENIED"}
    assert err["error_code"] in settings.ALLOWED_ERROR_CODES

    # 5. portable_collections.main (export)
    monkeypatch.setattr(
        sys,
        "argv",
        ["portable_collections", str(ws), "export", str(tmp_path / "out.bin")],
    )
    with pytest.raises(ValueError, match="PRIVATE_KEY_PERMISSIONS_TOO_OPEN"):
        collections.main()


def test_portable_settings_rejects_dangling_symlink_publisher_key(tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    (ws / "personal").mkdir(parents=True, mode=0o700)
    (ws / "backups").mkdir(parents=True, mode=0o700)
    (ws / "backups/publisher.key").symlink_to(tmp_path / "nonexistent.key")
    with pytest.raises(OSError):
        settings.request(ws, {"action": "status"})


def test_create_enforces_0600_under_permissive_umask_and_singleton_owner(
    tmp_path: Path,
) -> None:
    os.umask(0o022)
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", key.public_key())

    vault_path = base / "vault"
    assert stat.S_IMODE(vault_path.stat().st_mode) == 0o600

    with contextlib.closing(sqlite3.connect(vault_path)) as db, pytest.raises(
        sqlite3.IntegrityError
    ):
        db.execute(
            "INSERT INTO owner(id, library, pin) VALUES(2, ?, ?)",
            ("other", key.public_key().public_bytes_raw()),
        )


def test_connection_rejects_permissive_foreign_symlink_and_hardlink_vaults(
    tmp_path: Path, monkeypatch
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", public)
    vault_path = base / "vault"

    # Permissive mode (must fail closed without auto-chmod)
    vault_path.chmod(0o640)
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass
    assert stat.S_IMODE(vault_path.stat().st_mode) == 0o640
    vault_path.chmod(0o600)

    # Foreign UID
    real_uid = os.getuid()
    monkeypatch.setattr(os, "getuid", lambda: real_uid + 1)
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass
    monkeypatch.setattr(os, "getuid", lambda: real_uid)

    # Hardlink
    alias = tmp_path / "vault-hardlink"
    alias.hardlink_to(vault_path)
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass
    alias.unlink()

    # Symlink
    real_file = tmp_path / "moved-vault"
    vault_path.replace(real_file)
    vault_path.symlink_to(real_file)
    with pytest.raises(OSError), backup.connection(base, public, write=False):
        pass


def test_connection_rejects_toctou_inode_swap(tmp_path: Path, monkeypatch) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", public)

    other_base = tmp_path / "other"
    backup.create(other_base, "lib_demo", public)
    replacement = other_base / "vault"

    real_connect = sqlite3.connect

    def swapping_connect(*args, **kwargs):
        replacement.replace(base / "vault")
        return real_connect(*args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", swapping_connect)
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass


@pytest.mark.parametrize("suffix", ["-wal", "-shm", "-journal"])
@pytest.mark.parametrize("kind", ["symlink", "permissive"])
def test_connection_rejects_unsafe_sqlite_sidecars(
    tmp_path: Path, suffix: str, kind: str
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", public)

    sidecar = Path(f"{base / 'vault'}{suffix}")
    if kind == "symlink":
        target = tmp_path / f"target{suffix}"
        target.write_bytes(b"")
        target.chmod(0o600)
        sidecar.symlink_to(target)
    else:
        sidecar.write_bytes(b"")
        sidecar.chmod(0o644)

    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass


@pytest.mark.parametrize("write", [False, True])
def test_connection_rejects_corrupt_sqlite_vault(tmp_path: Path, write: bool) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", public)

    vault_path = base / "vault"
    vault_path.write_bytes(b"not a valid sqlite database" * 200)
    vault_path.chmod(0o600)

    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=write
    ):
        pass


def test_connection_rejects_quick_check_failure(tmp_path: Path, monkeypatch) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "vault"
    backup.create(base, "lib_demo", public)

    real_connect = sqlite3.connect

    class _BadQuickCheckProxy:
        def __init__(self, conn: sqlite3.Connection) -> None:
            self._conn = conn

        def execute(self, sql: str, *args, **kwargs):
            if sql == "PRAGMA quick_check":
                return self._conn.execute("SELECT 'corrupt page 2'")
            return self._conn.execute(sql, *args, **kwargs)

        def __enter__(self):
            self._conn.__enter__()
            return self

        def __exit__(self, *args):
            return self._conn.__exit__(*args)

        def close(self) -> None:
            self._conn.close()

    monkeypatch.setattr(
        sqlite3, "connect", lambda *a, **kw: _BadQuickCheckProxy(real_connect(*a, **kw))
    )
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass


def test_legacy_two_column_vault_compatibility_and_singleton_owner_enforcement(
    tmp_path: Path, monkeypatch
) -> None:
    key = ps.new_key(tmp_path / "publisher.key")
    public = key.public_key()
    base = tmp_path / "legacy-vault"
    vault_path = _create_legacy_vault(base, "lib_legacy", public)

    def fake_export(state, library, root, signer, *, sequence):
        root.mkdir()
        (root / "index").write_text(f"{library}:{state}")
        ps.seal(root, signer, library, ["index"], sequence=sequence)

    monkeypatch.setattr(ps, "export_snapshot", fake_export)
    monkeypatch.setattr(ps, "validate_reader", lambda root, library: {"library": library})

    assert backup.save(base, "v1", key) == 1
    assert backup.status(base, public)["versions"] == [1]
    assert backup.extract(base, public, 1, tmp_path / "extracted") == {"library": "lib_legacy"}

    # Insert a second row into legacy 2-column owner table -> must be rejected
    with contextlib.closing(sqlite3.connect(vault_path)) as db, db:
        db.execute("INSERT INTO owner VALUES(?, ?)", ("lib_evil", public.public_bytes_raw()))
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass

    # Delete all rows from owner table -> must be rejected
    with contextlib.closing(sqlite3.connect(vault_path)) as db, db:
        db.execute("DELETE FROM owner")
    with pytest.raises(ValueError, match="INVALID_VAULT"), backup.connection(
        base, public, write=False
    ):
        pass

    # Direct _document call also enforces singleton owner
    with contextlib.closing(sqlite3.connect(vault_path)) as db, pytest.raises(
        ValueError, match="INVALID_VAULT"
    ):
        backup._document(db, public, 1)


def test_report_writes_watch_json_with_0600_under_permissive_umask(tmp_path: Path) -> None:
    os.umask(0o022)
    existing = tmp_path / "watch.json"
    existing.write_text("{}")
    existing.chmod(0o644)

    backup._report(tmp_path, saved=3)
    watch_path = tmp_path / "watch.json"
    assert stat.S_IMODE(watch_path.stat().st_mode) == 0o600
    assert json.loads(watch_path.read_text())["saved"] == 3


def test_portable_backup_main_sets_restrictive_umask(tmp_path: Path, monkeypatch) -> None:
    os.umask(0o022)
    key = ps.new_key(tmp_path / "publisher.key")
    base = tmp_path / "vault"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "portable_backup",
            "--vault",
            str(base),
            "init",
            "--public",
            key.public_key().public_bytes_raw().hex(),
            "--library",
            "lib_umask",
        ],
    )
    backup.main()
    current_umask = os.umask(0o022)
    os.umask(current_umask)
    assert current_umask == 0o077
    assert stat.S_IMODE((base / "vault").stat().st_mode) == 0o600
