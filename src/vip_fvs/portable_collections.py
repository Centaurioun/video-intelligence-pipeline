"""Explicit collection migration. Never infer a source from a name or grant access."""
import argparse
from contextlib import closing
from dataclasses import replace
import json
import os
from pathlib import Path
import sqlite3
from uuid import UUID, uuid5

from . import portable_catalog as catalog, portable_snapshot as ps
from .collections import (
    CollectionStore,
    _title,
    _validate_window_reference_fields,
    owner_scope_for_libraries,
)
from .media_presentation_contracts import HitKey
from .personal_library_publication import identity_compatibility_sha256
from .personal_library_registry import LibraryId, PersonalLibraryRegistry

DOMAIN = b"vip.personal.collections.v1\0"
FIELDS = ("source_sha256", "window_fingerprint", "stream_index", "start_pts",
          "end_pts_exclusive", "timebase_num", "timebase_den")


def rebind(hit, library, generation, identity):
    LibraryId(library)
    matches = [(i, window, binding) for i, window in enumerate(identity.expected_coverage)
               if all(window[f] == getattr(hit, f) for f in FIELDS)
               for binding in window["occurrence_bindings"]
               if binding["occurrence_id"] == hit.occurrence_id]
    if len(matches) != 1:
        raise ValueError("WINDOW_NOT_UNIQUE")
    row, window, binding = matches[0]
    return replace(hit, query_id="personal:" + library, snapshot_sha256=generation,
                   generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
                   compatibility_sha256=identity_compatibility_sha256(identity), row_id=row,
                   expected_ordinal=window["expected_ordinal"],
                   source_revision_id=binding["source_revision_id"])


def _library(hit):
    if not hit.query_id.startswith("personal:"):
        raise ValueError("UNSUPPORTED_REFERENCE")
    key = hit.query_id.split(":", 1)[1]
    LibraryId(key)
    return key


def _encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _rows(db):
    if db.execute("SELECT 1 FROM selections LIMIT 1").fetchone():
        raise ValueError("POINT_SELECTIONS_NOT_PORTABLE")
    for row in db.execute("SELECT * FROM window_references ORDER BY rowid"):
        sid, cid, raw, query, rank, score, evidence, created = row
        hit = HitKey.from_dict(json.loads(raw))
        _validate_window_reference_fields(hit, query, rank, score, evidence)
        yield sid, cid, hit, query, rank, score, evidence, created


def _prepare_changes(db, state, jobs, registry):
    from .personal_library_inventory import InventoryRoot, verify_source_revision
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_production import validate_identity
    changes, generations = [], {}
    for sid, _, hit, *_ in _rows(db):
        lib = _library(hit)
        if lib not in generations:
            generations[lib] = completed_generation_with_inventory(state / "index", lib, jobs)
        manifest, identity, inventory = generations[lib]
        validate_identity(identity)
        new = rebind(hit, lib, manifest.sha256, identity)
        entry, = [e for e in inventory.entries if e.occurrence_id == new.occurrence_id
                  and e.source_revision_id == new.source_revision_id and e.sha256 == new.source_sha256]
        verify_source_revision(InventoryRoot.create(registry.get(lib).root_path, lib), entry)
        if new != hit:
            changes.append((_encode(new.to_dict()).decode(), sid))
    return changes, generations


def _backup_before_repair(path, backup, db):
    with backup.open("xb"):
        pass
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as src, \
            closing(sqlite3.connect(backup)) as dst:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone() != ("ok",) or list(_rows(dst)) != list(_rows(db)):
            raise ValueError("BACKUP_INVALID")


def repair(state, backup, *, apply=False):
    from .personal_library_jobs import JobStore
    from .personal_library_publication import completed_generation_with_inventory
    path = state / "collections.sqlite3"
    if not path.is_file():
        raise ValueError("NO_COLLECTIONS")
    with closing(CollectionStore(path)) as store, closing(JobStore(state / "jobs")) as jobs, \
            closing(PersonalLibraryRegistry(state / "registry")) as registry:
        db = store._db
        with store.atomic_batch():
            changes, generations = _prepare_changes(db, state, jobs, registry)
            if apply and changes:
                _backup_before_repair(path, backup, db)
                for lib, (manifest, _, _) in generations.items():
                    if completed_generation_with_inventory(state / "index", lib, jobs)[0].sha256 != manifest.sha256:
                        raise ValueError("STALE_GENERATION")
                db.executemany("UPDATE window_references SET hit_key_json=? WHERE selection_id=?", changes)
            return dict(changed=len(changes), applied=apply, libraries=len(generations))


def export_file(state, key, destination):
    if not (state / "collections.sqlite3").is_file():
        raise ValueError("NO_COLLECTIONS")
    with closing(CollectionStore(state / "collections.sqlite3")) as store, store.atomic_batch():
        collections = list(store._db.execute(
            "SELECT collection_id, title, created_at, updated_at FROM collections ORDER BY rowid"
        ))
        rows = []
        for sid, cid, hit, *rest in _rows(store._db):
            _library(hit)
            rows.append([sid, cid, hit.to_dict(), *rest])
    payload = _encode(dict(collections=collections, references=rows))
    if len(payload) + 64 > ps.LIMIT:
        raise ValueError("PACKAGE_TOO_LARGE")
    with ps.publish(destination) as stage:
        stage.write_bytes(key.sign(DOMAIN + payload) + payload)
    return dict(collections=len(collections), references=len(rows))


def _insert(db, table, row):
    current = db.execute(f"SELECT * FROM {table} WHERE {('selection_id' if table == 'window_references' else 'collection_id')}=?",
                         (row[0],)).fetchone()
    if current is None:
        db.execute(f"INSERT INTO {table} VALUES ({','.join('?' for _ in row)})", row)
        return 1
    if current != row:
        raise ValueError("COLLECTION_CONFLICT")
    return 0


def _collection_rows(doc, namespace):
    ids = {}
    collections = []
    for cid, title, created, updated in doc["collections"]:
        if cid in ids:
            raise ValueError("DUPLICATE_COLLECTION")
        ids[cid] = str(uuid5(namespace, str(UUID(cid))))
        collections.append((ids[cid], _title(title), created, updated))
    return ids, collections


def import_file(workspace, public, source):
    data = ps.read(source.parent, source.name)
    public.verify(data[:64], DOMAIN + data[64:])
    doc = json.loads(data[64:])
    namespace = uuid5(UUID(int=0), public.public_bytes_raw().hex())
    ids, collections = _collection_rows(doc, namespace)
    refs, readers, col_libs = [], {}, {}
    for sid, cid, record, query, rank, score, evidence, created in doc["references"]:
        hit = HitKey.from_dict(record)
        _validate_window_reference_fields(hit, query, rank, score, evidence)
        lib = _library(hit)
        alias = catalog._alias(public, lib)
        if alias not in readers:
            root = catalog.open_reader(workspace, alias)
            manifest, identity, _ = catalog.inspect(root)
            readers[alias] = root, manifest.sha256, identity
        _, generation, identity = readers[alias]
        new = rebind(hit, alias, generation, identity)
        col_libs.setdefault(ids[cid], set()).add(alias)
        refs.append((str(uuid5(namespace, str(UUID(sid)))), ids[cid], _encode(new.to_dict()).decode(),
                     query, rank, score, evidence, created))
    scoped_collections = [
        (*row, owner_scope_for_libraries(col_libs.get(row[0], ())))
        for row in collections
    ]
    state = workspace / "personal"
    if state.is_symlink():
        raise ValueError("PRIVATE_STATE_REQUIRED")
    state.mkdir(mode=0o700, exist_ok=True)
    with closing(CollectionStore(state / "collections.sqlite3")) as store, store.atomic_batch():
        added = sum(_insert(store._db, "collections", row) for row in scoped_collections)
        count = sum(_insert(store._db, "window_references", row) for row in refs)
        if any(catalog.open_reader(workspace, k) != value[0] for k, value in readers.items()):
            raise ValueError("STALE_GENERATION")
        return dict(added=added, references=count)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("action", choices=("check", "repair", "export", "import"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--public")
    args = parser.parse_args()
    workspace = args.workspace.absolute()
    state = workspace / "personal"
    if args.action == "import":
        public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
        result = import_file(workspace, public, args.file)
    elif args.action == "export":
        key = ps.Ed25519PrivateKey.from_private_bytes(ps.read(workspace / "backups", "publisher.key"))
        result = export_file(state, key, args.file)
    else:
        result = repair(state, args.file, apply=args.action == "repair")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
