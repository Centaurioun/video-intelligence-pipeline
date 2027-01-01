"""Transactional publisher backups. Only the private vault owns stored objects."""
import argparse
import contextlib
import hashlib
import json
import os
import sqlite3
import stat
import tempfile
import time
from pathlib import Path

from . import portable_snapshot as ps
from ._private_sqlite_store import (
    PrivateSqliteErrors,
    PrivateSqliteSpec,
    open_private_sqlite_store,
)

SCHEMA_VERSION = 1


class VaultError(ValueError):
    """Backup vault failed path, permission, schema, or row validation."""


def _create_vault_schema(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE vault_meta (schema_version INTEGER NOT NULL)")
    db.execute("INSERT INTO vault_meta VALUES (?)", (SCHEMA_VERSION,))
    db.execute(
        "CREATE TABLE owner ("
        "id INTEGER PRIMARY KEY CHECK (id = 1), "
        "library TEXT NOT NULL, "
        "pin BLOB NOT NULL"
        ")"
    )
    db.execute(
        "CREATE TABLE versions ("
        "seq INTEGER PRIMARY KEY, "
        "raw BLOB NOT NULL, "
        "signature BLOB NOT NULL"
        ")"
    )
    db.execute(
        "CREATE TABLE pieces ("
        "digest TEXT NOT NULL, "
        "part INTEGER NOT NULL, "
        "data BLOB NOT NULL, "
        "PRIMARY KEY(digest, part)"
        ")"
    )
    db.execute(
        "CREATE TABLE refs ("
        "seq INTEGER NOT NULL REFERENCES versions(seq), "
        "digest TEXT NOT NULL, "
        "PRIMARY KEY(seq, digest)"
        ")"
    )


def _validate_owner_row(row: tuple) -> None:
    row_id, library, pin = row
    valid_library = isinstance(library, str) and bool(library.strip())
    valid_pin = isinstance(pin, bytes) and len(pin) == 32
    if row_id != 1 or not valid_library or not valid_pin:
        raise VaultError("VAULT_DATA_INVALID")


def _validate_vault_rows(db: sqlite3.Connection) -> None:
    rows = db.execute("SELECT id, library, pin FROM owner").fetchall()
    if len(rows) != 1:
        raise VaultError("VAULT_DATA_INVALID")
    _validate_owner_row(rows[0])


_VAULT_ERRORS = PrivateSqliteErrors(
    error_type=VaultError,
    path_unsafe="VAULT_PATH_UNSAFE",
    owner_mismatch="VAULT_OWNER_MISMATCH",
    permissions_too_open="VAULT_PERMISSIONS_TOO_OPEN",
    integrity_failed="VAULT_INTEGRITY_FAILED",
    foreign_key_failed="VAULT_FOREIGN_KEY_INTEGRITY_FAILED",
    schema_corrupt="VAULT_SCHEMA_CORRUPT",
    schema_version_unsupported="VAULT_SCHEMA_VERSION_UNSUPPORTED",
    data_invalid="VAULT_DATA_INVALID",
)

_VAULT_SPEC = PrivateSqliteSpec(
    meta_table="vault_meta",
    required_tables=frozenset({"vault_meta", "owner", "versions", "pieces", "refs"}),
    schema_version=SCHEMA_VERSION,
    create_schema=_create_vault_schema,
    validate_rows=_validate_vault_rows,
    errors=_VAULT_ERRORS,
)


def _init_spec(library: str, pin: bytes) -> PrivateSqliteSpec:
    def _create_with_owner(db: sqlite3.Connection) -> None:
        _create_vault_schema(db)
        db.execute("INSERT INTO owner(id, library, pin) VALUES (1, ?, ?)", (library, pin))

    return PrivateSqliteSpec(
        meta_table=_VAULT_SPEC.meta_table,
        required_tables=_VAULT_SPEC.required_tables,
        schema_version=_VAULT_SPEC.schema_version,
        create_schema=_create_with_owner,
        validate_rows=_VAULT_SPEC.validate_rows,
        errors=_VAULT_SPEC.errors,
    )


def create(base, library, public):
    pin = public.public_bytes_raw()
    with ps.publish(base) as root:
        root.mkdir(mode=0o700)
        with contextlib.closing(
            open_private_sqlite_store(root / "vault", _init_spec(library, pin))
        ):
            pass


def _ensure_existing_vault(base: Path) -> Path:
    base_stat = os.lstat(base)
    if stat.S_ISLNK(base_stat.st_mode) or not stat.S_ISDIR(base_stat.st_mode):
        raise VaultError("VAULT_PATH_UNSAFE")
    vault_path = base / "vault"
    os.lstat(vault_path)
    return vault_path


def _verified_owner_library(db: sqlite3.Connection, expected_pin: bytes) -> str:
    rows = db.execute("SELECT library, pin FROM owner").fetchall()
    if len(rows) != 1 or rows[0][1] != expected_pin:
        raise ValueError("WRONG_PUBLISHER")
    return rows[0][0]


def _end_transaction(db: sqlite3.Connection, command: str) -> None:
    if db.in_transaction:
        db.execute(command)


@contextlib.contextmanager
def _open_connection(base, public, *, write=True):
    vault_path = _ensure_existing_vault(base)
    db = open_private_sqlite_store(vault_path, _VAULT_SPEC)
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        library = _verified_owner_library(db, public.public_bytes_raw())
        yield db, library
        _end_transaction(db, "COMMIT")
    except Exception:
        _end_transaction(db, "ROLLBACK")
        raise
    finally:
        db.close()


@contextlib.contextmanager
def connection(base, public, *, write=True):
    with _open_connection(base, public, write=write) as (db, _):
        yield db


def _versions(db):
    return [row[0] for row in db.execute("SELECT seq FROM versions ORDER BY seq DESC")]


def status(base, public):
    with connection(base, public, write=False) as db:
        count, size = db.execute("SELECT count(DISTINCT digest), sum(length(data)) FROM pieces").fetchone()
        return dict(versions=_versions(db), objects=count, payload_bytes=size or 0)


def _object(db, digest, out=None):
    checksum = hashlib.sha256()
    rows = db.execute("SELECT data FROM pieces WHERE digest=? ORDER BY part", (digest,))
    for (chunk,) in rows:
        checksum.update(chunk)
        if out is not None:
            out.write(chunk)
    if checksum.hexdigest() != digest:
        raise ValueError("DAMAGED_BACKUP_OBJECT")


def _document(db, public, seq, library=None):
    row = db.execute("SELECT raw, signature FROM versions WHERE seq=?", (seq,)).fetchone()
    if row is None:
        raise ValueError("UNKNOWN_BACKUP")
    raw, signature = row
    public.verify(signature, ps.DOMAIN + raw)
    doc = json.loads(raw)
    expected_library = db.execute("SELECT library FROM owner").fetchone()[0] if library is None else library
    if doc["sequence"] != seq or doc["library"] != expected_library:
        raise ValueError("BACKUP_BINDING")
    return doc, raw, signature


def _verify(db, public, versions, library=None):
    seen = set()
    for seq in versions:
        doc, _, _ = _document(db, public, seq, library)
        expected = set(doc["files"].values())
        if expected != {r[0] for r in db.execute("SELECT digest FROM refs WHERE seq=?", (seq,))}:
            raise ValueError("DAMAGED_BACKUP_REFERENCES")
        for digest in expected - seen:
            _object(db, digest)
        seen.update(expected)


def _insert(db, root, seq, doc):
    db.execute("INSERT INTO versions VALUES(?,?,?)",
               (seq, ps.read(root, "snapshot.json"), ps.read(root, "signature", 64)))
    for name, digest in doc["files"].items():
        db.execute("INSERT OR IGNORE INTO refs VALUES(?,?)", (seq, digest))
        if db.execute("SELECT 1 FROM pieces WHERE digest=? LIMIT 1", (digest,)).fetchone():
            continue
        with ps.member(root, name) as stream:
            for part, chunk in enumerate(iter(lambda: stream.read(1 << 20), b"")):
                db.execute("INSERT INTO pieces VALUES(?,?,?)", (digest, part, chunk))


def save(base, state, key):
    public = key.public_key()
    with _open_connection(base, public) as (db, library), tempfile.TemporaryDirectory(dir=base) as tmp:
        versions = _versions(db)
        seq = versions[0] + 1 if versions else 1
        root = Path(tmp) / "export"
        ps.export_snapshot(state, library, root, key, sequence=seq)
        doc = ps.verify(root, public)
        ps.validate_reader(root, library)
        if versions and _document(db, public, versions[0], library)[0]["files"] == doc["files"]:
            _verify(db, public, versions, library)
            return versions[0]
        _insert(db, root, seq, doc)
        _verify(db, public, [seq, *versions], library)
        for old in versions[2:]:
            db.execute("DELETE FROM refs WHERE seq=?", (old,))
            db.execute("DELETE FROM versions WHERE seq=?", (old,))
        db.execute("DELETE FROM pieces WHERE digest NOT IN (SELECT digest FROM refs)")
        return seq


def extract(base, public, seq, destination):
    with _open_connection(base, public, write=False) as (db, library), ps.publish(destination) as root:
        doc, raw, signature = _document(db, public, seq, library)
        root.mkdir(mode=0o700)
        for name, digest in doc["files"].items():
            path = root.joinpath(*ps.parts(name))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                _object(db, digest, stream)
        (root / "signature").write_bytes(signature)
        (root / "snapshot.json").write_bytes(raw)
        ps.verify(root, public)
        return ps.validate_reader(root, doc["library"])


def _stamp(state, library):
    token = ps.read(state, f"index/{library}/current", 128)
    try:
        entries = json.loads(ps.read(state, f"preview-cache/{library}/manifest.json"))
    except FileNotFoundError:
        entries = {}
    for entry in entries.values():
        entry.pop("last_access_ns", None)
    return token, hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).digest()


def _report(base, **event):
    record = json.dumps(dict(event, observed_ns=time.time_ns()))
    ps.write_private_atomic(base / "watch.json", record.encode("utf-8"))
    print(record, flush=True)


def watch(base, state, key, library, ticks):
    last = None
    for _ in ticks:
        try:
            stamp = _stamp(state, library)
            if stamp != last:
                version = save(base, state, key)
                _report(base, saved=version)
                last = stamp
        except (ValueError, OSError, sqlite3.Error, ps.InvalidSignature, RuntimeError,
                AttributeError, KeyError, TypeError) as exc:
            last = None
            _report(base, retry=type(exc).__name__)


def _ticks(seconds):
    while True:
        yield
        time.sleep(seconds)


def _vault_commands(commands):
    for name in ("init", "save", "watch", "status", "extract"):
        cmd = commands.add_parser(name)
        if name in ("save", "watch"):
            cmd.add_argument("--key", type=Path, required=True)
            cmd.add_argument("--state", type=Path, required=True)
        else:
            cmd.add_argument("--public", required=True)
        if name == "init":
            cmd.add_argument("--library", required=True)
        if name == "extract":
            cmd.add_argument("--sequence", type=int, required=True)
            cmd.add_argument("--destination", type=Path, required=True)
        if name == "watch":
            cmd.add_argument("--interval", type=int, default=60)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    _vault_commands(commands)
    args = parser.parse_args()
    base = args.vault
    if args.action in ("save", "watch"):
        key = ps.load_publisher_key(args.key.parent, args.key.name)
        if args.action == "watch":
            if args.interval < 1:
                parser.error("interval must be positive")
            with _open_connection(base, key.public_key(), write=False) as (_, library):
                pass
            return watch(base, args.state, key, library, _ticks(args.interval))
        print(save(base, args.state, key))
        return
    public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
    if args.action == "init":
        create(base, args.library, public)
    elif args.action == "extract":
        print(json.dumps(extract(base, public, args.sequence, args.destination)))
    else:
        print(json.dumps(status(base, public)))


if __name__ == "__main__":
    main()
