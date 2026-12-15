from __future__ import annotations

import sqlite3

import pytest

from vip_fvs.collections import (
    CollectionStore,
    SCHEMA_VERSION,
    VerifiedWindowReference,
    make_synthetic_verified_window_reference,
)
from vip_fvs.media_presentation_contracts import HitKey


def _v1_database(path):
    db = sqlite3.connect(path)
    db.executescript(
        "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, "
        "created_at TEXT NOT NULL, updated_at TEXT NOT NULL);"
        "CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
        "REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, "
        "revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, "
        "pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, "
        "generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, "
        "revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den));"
        "PRAGMA user_version=1;"
    )
    db.execute("INSERT INTO collections VALUES ('00000000-0000-0000-0000-000000000001','POINTs','created','updated')")
    db.execute("INSERT INTO selections VALUES ('00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','occ','rev',?,0,7,1,90000,'gen','space')", ("a" * 64,))
    db.commit()
    return db


def _hit(**changes):
    data = dict(
        query_id="query-1", query_sha256="1" * 64, snapshot_sha256="2" * 64,
        compatibility_sha256="3" * 64, generation_id="gen-1", revision_id="rev-1",
        row_id=4, expected_ordinal=0, window_fingerprint="4" * 64, occurrence_id="occ-1",
        source_revision_id="source-rev-1", source_sha256="5" * 64, stream_index=0,
        start_pts=300, end_pts_exclusive=900, timebase_num=1, timebase_den=30000,
    )
    data.update(changes)
    return HitKey.from_dict(data)


def _reference(**changes):
    data = dict(hit_key=_hit(), original_query="find the leap", original_rank=2,
                score=0.875, evidence_class="MATCHED")
    data.update(changes)
    return make_synthetic_verified_window_reference(**data)


def test_v1_migration_preserves_point_rows_and_rolls_back_ddl_fault(tmp_path, monkeypatch):
    import vip_fvs.collections as collections

    path = tmp_path / "v1.sqlite3"
    db = _v1_database(path)
    db.close()
    before = sqlite3.connect(path).execute("SELECT * FROM selections").fetchall()

    original_create = collections._create_window_references_table

    def fail_after_ddl(connection):
        original_create(connection)
        raise RuntimeError("injected DDL-stage failure")

    monkeypatch.setattr(collections, "_create_window_references_table", fail_after_ddl)
    with pytest.raises(RuntimeError, match="injected"):
        CollectionStore(path)
    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone() == (1,)
    assert check.execute("SELECT * FROM selections").fetchall() == before
    assert check.execute("SELECT name FROM sqlite_master WHERE name='window_references'").fetchone() is None
    check.close()

    monkeypatch.setattr(collections, "_create_window_references_table", original_create)
    store = CollectionStore(path)
    assert store._db.execute("SELECT * FROM selections").fetchall() == before
    assert store.list_selections("00000000-0000-0000-0000-000000000001")[0].selection_id == "00000000-0000-0000-0000-000000000002"
    assert store._db.execute("PRAGMA user_version").fetchone() == (SCHEMA_VERSION,)
    store.close()


def test_fresh_v2_window_reference_roundtrip_and_exact_hit_after_restart(tmp_path):
    path = tmp_path / "fresh.sqlite3"
    store = CollectionStore(path)
    collection = store.create("Windows")
    ref = _reference()
    saved = store.add_window_reference(collection.collection_id, ref)
    assert saved.hit_key == ref.hit_key
    assert saved.original_query == "find the leap"
    assert saved.original_rank == 2 and saved.score == 0.875 and saved.evidence_class == "MATCHED"
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_DUPLICATE"):
        store.add_window_reference(collection.collection_id, ref)
    store.close()

    reopened = CollectionStore(path)
    assert reopened.list_window_references(collection.collection_id) == (saved,)
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_NOT_FOUND"):
        reopened.remove_window_reference("00000000-0000-0000-0000-000000000000", saved.selection_id)
    reopened.remove_window_reference(collection.collection_id, saved.selection_id)
    assert reopened.list_window_references(collection.collection_id) == ()
    reopened.close()


@pytest.mark.parametrize("changes", [
    {"original_query": ""}, {"original_rank": 0}, {"score": float("nan")}, {"score": 10 ** 1000},
    {"evidence_class": "NOT_AN_EVIDENCE_CLASS"}, {"hit_key": {"caller": "dict"}},
])
def test_invalid_or_unverified_reference_is_rejected_without_write(tmp_path, changes):
    store = CollectionStore(tmp_path / "invalid.sqlite3")
    collection = store.create("Windows")
    bad = dict(hit_key=_hit(), original_query="query", original_rank=1, score=0.5, evidence_class="MATCHED")
    bad.update(changes)
    with pytest.raises(ValueError):
        make_synthetic_verified_window_reference(**bad)
    assert store.list_window_references(collection.collection_id) == ()
    store.close()


def test_future_and_corrupt_database_are_not_replaced(tmp_path):
    future = tmp_path / "future.sqlite3"
    db = sqlite3.connect(future)
    db.execute("PRAGMA user_version=99")
    db.execute("CREATE TABLE future_data(value TEXT)")
    db.execute("INSERT INTO future_data VALUES ('keep')")
    db.commit(); db.close()
    original = future.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_UNSUPPORTED"):
        CollectionStore(future)
    assert future.read_bytes() == original

    foreign = tmp_path / "foreign.sqlite3"
    db = sqlite3.connect(foreign)
    db.execute("PRAGMA user_version=1")
    db.execute("CREATE TABLE unrelated(value TEXT)")
    db.commit(); db.close()
    original = foreign.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_INVALID"):
        CollectionStore(foreign)
    assert foreign.read_bytes() == original

    malformed = tmp_path / "malformed.sqlite3"
    db = sqlite3.connect(malformed)
    db.executescript(
        "PRAGMA user_version=1;"
        "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);"
        "CREATE TABLE selections (selection_id TEXT, collection_id TEXT, occurrence_id TEXT, revision_id TEXT, source_sha256 TEXT, stream_index INTEGER, pts INTEGER, timebase_num INTEGER, timebase_den INTEGER, generation_id TEXT, semantic_space_id TEXT);"
    )
    db.commit(); db.close()
    original = malformed.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_INVALID"):
        CollectionStore(malformed)
    assert malformed.read_bytes() == original


def test_reference_cannot_be_forged_by_constructing_its_type(tmp_path):
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_UNVERIFIED"):
        VerifiedWindowReference(_hit(), "query", 1, 0.5, "MATCHED")

    store = CollectionStore(tmp_path / "forged.sqlite3")
    collection = store.create("Windows")
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_UNVERIFIED"):
        store.add_window_reference(collection.collection_id, {"hit_key": _hit()})
    assert store.list_window_references(collection.collection_id) == ()
    store.close()
