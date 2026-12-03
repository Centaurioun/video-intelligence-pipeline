from __future__ import annotations

import sqlite3

import pytest

from vip_fvs.collections import CollectionStore


def evidence(**changes):
    value = {
        "occurrence_id": "occ-1", "revision_id": "rev-1", "source_sha256": "a" * 64,
        "stream_index": 0, "pts": 123, "timebase_num": 1, "timebase_den": 90000,
        "generation_id": "gen-1", "semantic_space_id": "space-1",
    }
    value.update(changes)
    return value


def test_collection_and_native_selection_survive_restart_and_membership_changes_only(tmp_path):
    db = tmp_path / "collections.sqlite3"
    source = tmp_path / "source.bin"
    index = tmp_path / "index.sqlite3"
    source.write_bytes(b"synthetic source")
    index.write_bytes(b"synthetic index")
    protected = (source.read_bytes(), index.read_bytes())
    store = CollectionStore(db)
    collection = store.create("Favorites")
    selection = store.add_selection(collection.collection_id, evidence())
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_DUPLICATE"):
        store.add_selection(collection.collection_id, evidence())
    store.rename(collection.collection_id, "Reviewed")
    store.close()

    reopened = CollectionStore(db)
    assert reopened.get(collection.collection_id).title == "Reviewed"
    assert reopened.list_selections(collection.collection_id) == (selection,)
    reopened.remove_selection(collection.collection_id, selection.selection_id)
    assert reopened.list_selections(collection.collection_id) == ()
    reopened.close()
    assert (source.read_bytes(), index.read_bytes()) == protected


def test_rejects_unverified_or_incomplete_native_identity(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    collection = store.create("Favorites")
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_IDENTITY_INVALID"):
        store.add_selection(collection.collection_id, evidence(occurrence_id=None))
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_IDENTITY_INVALID"):
        store.add_selection(collection.collection_id, evidence(pts=True))
    store.close()


def test_unsupported_schema_is_preserved_without_reinitialization(tmp_path):
    db = tmp_path / "future.sqlite3"
    connection = sqlite3.connect(db)
    connection.execute("PRAGMA user_version=99")
    connection.execute("CREATE TABLE future_data(value TEXT)")
    connection.execute("INSERT INTO future_data VALUES ('keep')")
    connection.commit()
    connection.close()
    original = db.read_bytes()

    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_UNSUPPORTED"):
        CollectionStore(db)

    assert db.read_bytes() == original


def test_bounds_titles_and_pagination(tmp_path):
    store = CollectionStore(tmp_path / "collections.sqlite3")
    with pytest.raises(ValueError, match="COLLECTION_TITLE_INVALID"):
        store.create("  ")
    with pytest.raises(ValueError, match="COLLECTION_TITLE_INVALID"):
        store.create("x" * 201)
    created = [store.create(f"List {i}") for i in range(3)]
    assert store.list_collections(limit=2, offset=1) == (created[1], created[0])
    store.close()
