from __future__ import annotations

import sqlite3

import pytest

from vip_fvs.collections import CollectionStore


def point(**changes):
    value = {
        "occurrence_id": "occ-1", "revision_id": "rev-1", "source_sha256": "a" * 64,
        "stream_index": 0, "pts": 123, "timebase_num": 1, "timebase_den": 90000,
        "generation_id": "gen-1", "semantic_space_id": "space-1",
    }
    value.update(changes)
    return value


def window(**changes):
    value = {
        "query_id": "q-1", "query_sha256": "1" * 64,
        "snapshot_sha256": "2" * 64, "compatibility_sha256": "3" * 64,
        "generation_id": "gen-1", "revision_id": "rev-1", "row_id": 4,
        "expected_ordinal": 2, "window_fingerprint": "4" * 64,
        "occurrence_id": "occ-1", "source_revision_id": "src-rev-1",
        "source_sha256": "a" * 64, "stream_index": 0,
        "start_pts": 900, "end_pts_exclusive": 1800,
        "timebase_num": 1, "timebase_den": 90000,
    }
    value.update(changes)
    return value


def make_v1(path):
    db = sqlite3.connect(path)
    db.executescript("""
        PRAGMA user_version=1;
        CREATE TABLE collections (
            collection_id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE selections (
            selection_id TEXT PRIMARY KEY,
            collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE CASCADE,
            occurrence_id TEXT NOT NULL, revision_id TEXT NOT NULL,
            source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL,
            pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL,
            generation_id TEXT, semantic_space_id TEXT,
            UNIQUE(collection_id, occurrence_id, revision_id, source_sha256, stream_index,
                   pts, timebase_num, timebase_den)
        );
        INSERT INTO collections VALUES ('00000000-0000-0000-0000-000000000001', 'Keep', 'c', 'u');
        INSERT INTO selections VALUES ('00000000-0000-0000-0000-000000000002',
            '00000000-0000-0000-0000-000000000001', 'occ-legacy', 'rev-legacy',
            'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
            0, 55, 1, 1000, 'gen-legacy', 'space-legacy');
    """)
    db.close()


def test_v1_migration_preserves_point_data_and_adds_window_store(tmp_path):
    path = tmp_path / "collections.sqlite3"
    make_v1(path)
    store = CollectionStore(path)
    assert store.get("00000000-0000-0000-0000-000000000001").title == "Keep"
    legacy = store.list_selections("00000000-0000-0000-0000-000000000001")[0]
    assert (legacy.selection_id, legacy.collection_id, legacy.occurrence_id, legacy.revision_id,
            legacy.source_sha256, legacy.stream_index, legacy.pts, legacy.timebase_num,
            legacy.timebase_den, legacy.generation_id, legacy.semantic_space_id,
            legacy.selection_kind, legacy.window_hit) == (
        "00000000-0000-0000-0000-000000000002", "00000000-0000-0000-0000-000000000001",
        "occ-legacy", "rev-legacy", "a" * 64, 0, 55, 1, 1000, "gen-legacy", "space-legacy",
        "POINT", None,
    )
    added = store.add_window_selection("00000000-0000-0000-0000-000000000001", window())
    assert added.selection_kind == "WINDOW"
    assert added.window_hit == window()
    store.close()
    db = sqlite3.connect(path)
    assert db.execute("PRAGMA user_version").fetchone() == (2,)
    db.close()


def test_v1_migration_rolls_back_on_incompatible_schema(tmp_path):
    path = tmp_path / "bad-v1.sqlite3"
    db = sqlite3.connect(path)
    db.executescript("""
        PRAGMA user_version=1;
        CREATE TABLE collections(collection_id TEXT PRIMARY KEY, title TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE selections(selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL);
    """)
    db.commit()
    before = db.execute("PRAGMA table_info(selections)").fetchall()
    db.close()
    with pytest.raises((sqlite3.DatabaseError, ValueError)):
        CollectionStore(path)
    db = sqlite3.connect(path)
    assert db.execute("PRAGMA user_version").fetchone() == (1,)
    assert db.execute("PRAGMA table_info(selections)").fetchall() == before
    db.close()


def test_corrupt_database_fails_without_replacement(tmp_path):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"this is not sqlite")
    original = path.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_DATABASE_CORRUPT"):
        CollectionStore(path)
    assert path.read_bytes() == original


def test_future_schema_fails_without_replacement(tmp_path):
    path = tmp_path / "future.sqlite3"
    db = sqlite3.connect(path)
    db.execute("PRAGMA user_version=99")
    db.execute("CREATE TABLE future_data(value TEXT)")
    db.execute("INSERT INTO future_data VALUES ('keep')")
    db.commit()
    db.close()
    original = path.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_UNSUPPORTED"):
        CollectionStore(path)
    assert path.read_bytes() == original


def test_window_identity_round_trips_exactly_and_duplicates_rejected(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Windows")
    saved = store.add_window_selection(collection.collection_id, window())
    assert saved.window_hit == window()
    assert store.list_selections(collection.collection_id) == (saved,)
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_DUPLICATE"):
        store.add_window_selection(collection.collection_id, window())
    store.close()


def test_distinct_windows_and_occurrences_with_same_pts_are_not_duplicates(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Windows")
    first = store.add_window_selection(collection.collection_id, window())
    second = store.add_window_selection(collection.collection_id, window(
        window_fingerprint="5" * 64, row_id=5, expected_ordinal=3,
    ))
    third = store.add_window_selection(collection.collection_id, window(
        window_fingerprint="6" * 64, occurrence_id="occ-2", row_id=6, expected_ordinal=4,
    ))
    assert len({first.selection_id, second.selection_id, third.selection_id}) == 3
    store.close()


def test_window_stable_pagination_and_exact_removal(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Windows")
    added = [store.add_window_selection(collection.collection_id, window(
        row_id=i, expected_ordinal=i, window_fingerprint=f"{i:064x}"
    )) for i in range(1, 4)]
    assert store.list_selections(collection.collection_id, limit=2, offset=1) == tuple(added[1:])
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_NOT_FOUND"):
        store.remove_selection(collection.collection_id, "00000000-0000-0000-0000-000000000099")
    store.remove_selection(collection.collection_id, added[1].selection_id)
    assert store.list_selections(collection.collection_id) == (added[0], added[2])
    store.close()


def test_window_rejects_incomplete_or_malformed_identity(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Windows")
    for value in (window(end_pts_exclusive=900), window(stream_index=True),
                  {key: item for key, item in window().items() if key != "query_id"},
                  window(extra="unexpected")):
        with pytest.raises(ValueError):
            store.add_window_selection(collection.collection_id, value)
    store.close()


def test_point_behavior_remains_unchanged_after_migration(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Points")
    saved = store.add_selection(collection.collection_id, point())
    assert saved.selection_kind == "POINT"
    assert saved.window_hit is None
    assert store.list_selections(collection.collection_id) == (saved,)
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_DUPLICATE"):
        store.add_selection(collection.collection_id, point())
    store.close()
