"""Transactional publisher backups. Only the private vault owns stored objects."""
import argparse
import contextlib
import hashlib
import json
import sqlite3
import tempfile
import time
from pathlib import Path

from . import portable_snapshot as ps


def create(base, library, public):
    with ps.publish(base) as root:
        root.mkdir(mode=0o700)
        with contextlib.closing(sqlite3.connect(root / "vault")) as db, db:
            db.executescript("""
                PRAGMA auto_vacuum=FULL;
                CREATE TABLE owner(library TEXT, pin BLOB);
                CREATE TABLE versions(seq INTEGER PRIMARY KEY, raw BLOB, signature BLOB);
                CREATE TABLE pieces(digest TEXT, part INTEGER, data BLOB, PRIMARY KEY(digest, part));
                CREATE TABLE refs(seq INTEGER, digest TEXT, PRIMARY KEY(seq, digest));
            """)
            db.execute("INSERT INTO owner VALUES(?,?)", (library, public.public_bytes_raw()))


@contextlib.contextmanager
def connection(base, public, *, write=True):
    with ps.member(base, "vault"):
        uri = (base.absolute() / "vault").as_uri() + "?mode=rw"
        with contextlib.closing(sqlite3.connect(uri, uri=True)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            if db.execute("SELECT pin FROM owner").fetchone() != (public.public_bytes_raw(),):
                raise ValueError("WRONG_PUBLISHER")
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


def _document(db, public, seq):
    row = db.execute("SELECT raw, signature FROM versions WHERE seq=?", (seq,)).fetchone()
    if row is None:
        raise ValueError("UNKNOWN_BACKUP")
    raw, signature = row
    public.verify(signature, ps.DOMAIN + raw)
    doc = json.loads(raw)
    if doc["sequence"] != seq or doc["library"] != db.execute("SELECT library FROM owner").fetchone()[0]:
        raise ValueError("BACKUP_BINDING")
    return doc, raw, signature


def _verify(db, public, versions):
    seen = set()
    for seq in versions:
        doc, _, _ = _document(db, public, seq)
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
    with connection(base, public) as db, tempfile.TemporaryDirectory(dir=base) as tmp:
        versions = _versions(db)
        seq = versions[0] + 1 if versions else 1
        library = db.execute("SELECT library FROM owner").fetchone()[0]
        root = Path(tmp) / "export"
        ps.export_snapshot(state, library, root, key, sequence=seq)
        doc = ps.verify(root, public)
        ps.validate_reader(root, library)
        if versions and _document(db, public, versions[0])[0]["files"] == doc["files"]:
            _verify(db, public, versions)
            return versions[0]
        _insert(db, root, seq, doc)
        _verify(db, public, [seq, *versions])
        for old in versions[2:]:
            db.execute("DELETE FROM refs WHERE seq=?", (old,))
            db.execute("DELETE FROM versions WHERE seq=?", (old,))
        db.execute("DELETE FROM pieces WHERE digest NOT IN (SELECT digest FROM refs)")
        return seq


def extract(base, public, seq, destination):
    with connection(base, public, write=False) as db, ps.publish(destination) as root:
        doc, raw, signature = _document(db, public, seq)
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
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        path = Path(tmp) / "watch"
        path.write_text(record)
        path.replace(base / "watch.json")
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", type=Path, required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    _vault_commands(commands)
    args = parser.parse_args()
    base = args.vault
    if args.action in ("save", "watch"):
        key = ps.Ed25519PrivateKey.from_private_bytes(ps.read(args.key.parent, args.key.name, 32))
        if args.action == "watch":
            if args.interval < 1:
                parser.error("interval must be positive")
            with connection(base, key.public_key(), write=False) as db:
                library = db.execute("SELECT library FROM owner").fetchone()[0]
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
