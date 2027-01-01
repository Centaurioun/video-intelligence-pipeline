"""Synthetic unit and migration tests for SQLite v3 collection owner_scope partitioning."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

import vip_fvs.collections as collections_mod
from vip_fvs.collections import (
    CollectionStore,
    DEFAULT_OWNER_SCOPE,
    SCHEMA_VERSION,
    VerifiedWindowReference,
    WindowReferenceCandidate,
    owner_scope_for_libraries,
)
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_management import (
    _collection_detail,
    _visible_matches,
    collection_page,
    existing_collection,
    save,
)
from vip_fvs.personal_mcp_cursor import CursorContext, PageRequest


class _SyntheticVerifier:
    def verify(self, candidate: WindowReferenceCandidate) -> VerifiedWindowReference:
        return VerifiedWindowReference(
            hit_key=candidate.hit_key,
            original_query=candidate.original_query,
            original_rank=candidate.original_rank,
            score=candidate.score,
            evidence_class=candidate.evidence_class,
        )


class _SyntheticWorkspace:
    """Minimal workspace adapter backed by a real v3 CollectionStore."""

    def __init__(self, store: CollectionStore) -> None:
        self.store = store

    def add_window_reference(self, collection_id: str, hit: dict[str, object]) -> None:
        query = str(hit["query"])
        cand = _make_window_candidate(
            library_id=str(hit["library_id"]),
            occurrence_id=str(hit["occurrence_id"]),
            window_fingerprint=str(hit["window_fingerprint"]),
            query=query,
        )
        self.store.add_window_reference(collection_id, cand)


def _make_hit_key(
    library_id: str, occurrence_id: str, window_fingerprint: str, query: str,
) -> HitKey:
    return HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
        snapshot_sha256="a" * 64,
        compatibility_sha256="c" * 64,
        generation_id="b" * 64,
        revision_id="d" * 64,
        row_id=1,
        expected_ordinal=0,
        source_sha256="e" * 64,
        occurrence_id=occurrence_id,
        source_revision_id="rev-1",
        stream_index=0,
        window_fingerprint=window_fingerprint,
        start_pts=0,
        end_pts_exclusive=30,
        timebase_num=1,
        timebase_den=30,
    )


def _make_window_candidate(
    library_id: str, occurrence_id: str, window_fingerprint: str, query: str,
) -> WindowReferenceCandidate:
    return WindowReferenceCandidate(
        hit_key=_make_hit_key(library_id, occurrence_id, window_fingerprint, query),
        original_query=query,
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )


def _make_save_hit(library_id: str, occurrence_id: str, fingerprint_char: str) -> dict[str, object]:
    return {
        "library_id": library_id,
        "generation": "a" * 64,
        "occurrence_id": occurrence_id,
        "window_fingerprint": fingerprint_char * 64,
        "stream_index": 0,
        "start_pts": 0,
        "end_pts_exclusive": 30,
        "timebase_num": 1,
        "timebase_den": 30,
    }


def _seed_v2_database(path: Path) -> dict[str, str]:
    ids = {
        "desktop_1": "00000000-0000-0000-0000-000000000001",
        "desktop_2": "00000000-0000-0000-0000-000000000002",
        "lib_a": "00000000-0000-0000-0000-000000000003",
        "lib_b": "00000000-0000-0000-0000-000000000004",
        "multi": "00000000-0000-0000-0000-000000000005",
    }
    db = sqlite3.connect(path)
    db.executescript(
        f"{collections_mod._V1_COLLECTIONS_SQL};"
        f"{collections_mod._SELECTIONS_SQL};"
        f"{collections_mod._WINDOW_REFERENCES_SQL};"
        "PRAGMA user_version=2;"
    )
    rows = [
        (ids["desktop_1"], "Shared", "2026-01-01T00:00:01Z", "2026-01-01T00:00:01Z"),
        (ids["desktop_2"], "Shared", "2026-01-01T00:00:02Z", "2026-01-01T00:00:02Z"),
        (ids["lib_a"], "Shared", "2026-01-01T00:00:03Z", "2026-01-01T00:00:03Z"),
        (ids["lib_b"], "Shared", "2026-01-01T00:00:04Z", "2026-01-01T00:00:04Z"),
        (ids["multi"], "Combined", "2026-01-01T00:00:05Z", "2026-01-01T00:00:05Z"),
    ]
    db.executemany("INSERT INTO collections VALUES (?,?,?,?)", rows)
    db.execute(
        "INSERT INTO selections VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            "00000000-0000-0000-0000-000000000101",
            ids["desktop_1"],
            "occ-pt",
            "rev-pt",
            "a" * 64,
            0,
            15,
            1,
            30,
            "gen-pt",
            "space-pt",
        ),
    )
    _insert_v2_window_ref(db, "00000000-0000-0000-0000-000000000201", ids["lib_a"], "lib_a")
    _insert_v2_window_ref(db, "00000000-0000-0000-0000-000000000202", ids["lib_b"], "lib_b")
    _insert_v2_window_ref(db, "00000000-0000-0000-0000-000000000203", ids["multi"], "lib_b")
    _insert_v2_window_ref(db, "00000000-0000-0000-0000-000000000204", ids["multi"], "lib_a")
    db.commit()
    db.close()
    return ids


def _insert_v2_window_ref(
    db: sqlite3.Connection, selection_id: str, collection_id: str, library_id: str,
) -> None:
    query = f"query-{library_id}"
    hit = _make_hit_key(library_id, f"occ-{library_id}", "1" * 64, query)
    hit_json = json.dumps(hit.to_dict(), sort_keys=True, separators=(",", ":"))
    db.execute(
        "INSERT INTO window_references VALUES (?,?,?,?,?,?,?,?)",
        (selection_id, collection_id, hit_json, query, 1, 0.9, "MATCHED", "2026-01-01T00:00:10Z"),
    )


def _open_store(tmp_path: Path, name: str = "collections.sqlite3") -> CollectionStore:
    return CollectionStore(tmp_path / name, window_reference_verifier=_SyntheticVerifier())


def _scope(ws: _SyntheticWorkspace, allowed: set[str]):
    def _live_ids(requested: set[str] | None = None) -> set[str]:
        return set(allowed) if requested is None else set(allowed) & set(requested)

    return ws, _live_ids


def test_v2_to_v3_migration_backfills_owner_scope_and_preserves_rows(tmp_path: Path) -> None:
    path = tmp_path / "v2.sqlite3"
    ids = _seed_v2_database(path)

    store = CollectionStore(path)
    try:
        assert store._db.execute("PRAGMA user_version").fetchone() == (SCHEMA_VERSION,)
        assert store._db.execute("PRAGMA foreign_keys").fetchone() == (1,)
        collections_mod._validate_store_schema(store._db, SCHEMA_VERSION)

        scopes = dict(
            store._db.execute("SELECT collection_id, owner_scope FROM collections").fetchall()
        )
        assert scopes == {
            ids["desktop_1"]: DEFAULT_OWNER_SCOPE,
            ids["desktop_2"]: DEFAULT_OWNER_SCOPE,
            ids["lib_a"]: "personal:lib_a",
            ids["lib_b"]: "personal:lib_b",
            ids["multi"]: "personal:lib_a,lib_b",
        }
        assert store.get(ids["desktop_1"]).title == "Shared"
        assert store.get(ids["desktop_2"]).title != "Shared"
        assert store.get(ids["lib_a"]).title == "Shared"
        assert store.get(ids["lib_b"]).title == "Shared"
        assert len(store.list_selections(ids["desktop_1"])) == 1
        assert len(store.list_window_references(ids["lib_a"])) == 1
        assert len(store.list_window_references(ids["multi"])) == 2
        assert store.find_by_scope_title("personal:lib_a", "Shared").collection_id == ids["lib_a"]
        assert store.find_by_scope_title("personal:lib_b", "Shared").collection_id == ids["lib_b"]
    finally:
        store.close()


def test_v2_to_v3_migration_rolls_back_atomically_on_fault(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "v2-fault.sqlite3"
    _seed_v2_database(path)
    original_backfill = collections_mod._backfill_v3_collections

    def _fail_backfill(db: sqlite3.Connection) -> None:
        original_backfill(db)
        raise RuntimeError("injected v3 migration fault")

    monkeypatch.setattr(collections_mod, "_backfill_v3_collections", _fail_backfill)
    with pytest.raises(RuntimeError, match="injected v3 migration fault"):
        CollectionStore(path)

    check = sqlite3.connect(path)
    try:
        assert check.execute("PRAGMA user_version").fetchone() == (2,)
        assert check.execute(
            "SELECT name FROM sqlite_master WHERE name='collections_v3'"
        ).fetchone() is None
        assert check.execute("SELECT COUNT(*) FROM collections").fetchone() == (5,)
    finally:
        check.close()

    monkeypatch.setattr(collections_mod, "_backfill_v3_collections", original_backfill)
    store = CollectionStore(path)
    try:
        assert store._db.execute("PRAGMA user_version").fetchone() == (SCHEMA_VERSION,)
        assert len(store.list_collections(limit=20)) == 5
    finally:
        store.close()


def test_storage_unique_owner_scope_title_and_desktop_default_scope(tmp_path: Path) -> None:
    store = _open_store(tmp_path)
    try:
        desktop = store.create("Shared")
        assert "owner_scope" not in desktop.__dict__
        with pytest.raises(ValueError, match="COLLECTION_NAME_IN_USE"):
            store.create("Shared")

        col_a = store.create("Shared", owner_scope="personal:lib_a")
        col_b = store.create("Shared", owner_scope="personal:lib_b")
        assert len({desktop.collection_id, col_a.collection_id, col_b.collection_id}) == 3

        with pytest.raises(ValueError, match="COLLECTION_NAME_IN_USE"):
            store.create("Shared", owner_scope="personal:lib_a")

        with pytest.raises(sqlite3.IntegrityError):
            store._db.execute(
                "INSERT INTO collections (collection_id, title, created_at, updated_at, owner_scope) "
                "VALUES (?, ?, ?, ?, ?)",
                ("00000000-0000-0000-0000-000000000999", "Shared", "t", "t", "personal:lib_a"),
            )

        second_a = store.create("Other", owner_scope="personal:lib_a")
        with pytest.raises(ValueError, match="COLLECTION_NAME_IN_USE"):
            store.rename(second_a.collection_id, "Shared")
        assert store.rename(second_a.collection_id, "Renamed").title == "Renamed"
    finally:
        store.close()


def test_cross_scope_save_isolation_and_no_owner_scope_leak(tmp_path: Path) -> None:
    store = _open_store(tmp_path)
    ws = _SyntheticWorkspace(store)
    try:
        res_a = save(_scope(ws, {"lib_a"}), "Favorite Cuts", "barre", [_make_save_hit("lib_a", "occ-a", "1")])
        res_b = save(_scope(ws, {"lib_b"}), "Favorite Cuts", "barre", [_make_save_hit("lib_b", "occ-b", "2")])

        assert res_a["status"] == "OK" and res_a["created"] is True
        assert res_b["status"] == "OK" and res_b["created"] is True
        assert res_a["collection_id"] != res_b["collection_id"]
        assert "owner_scope" not in res_a and "owner_scope" not in res_b

        ctx_a = CursorContext(operation="collection_list", client_id="a", scope=("lib_a",))
        ctx_b = CursorContext(operation="collection_list", client_id="b", scope=("lib_b",))
        page_a = collection_page(store, {"lib_a"}, PageRequest(), ctx_a)
        page_b = collection_page(store, {"lib_b"}, PageRequest(), ctx_b)
        assert [c["collection_id"] for c in page_a["collections"]] == [res_a["collection_id"]]
        assert [c["collection_id"] for c in page_b["collections"]] == [res_b["collection_id"]]
    finally:
        store.close()


def test_revoked_library_non_disclosure_on_save_and_read(tmp_path: Path) -> None:
    store = _open_store(tmp_path)
    ws = _SyntheticWorkspace(store)
    try:
        revoked = save(
            _scope(ws, {"lib_revoked"}), "Secret Cuts", "solo", [_make_save_hit("lib_revoked", "occ-r", "1")],
        )
        assert revoked["status"] == "OK" and revoked["created"] is True

        active_allowed = {"lib_active"}
        ctx = CursorContext(operation="collection_list", client_id="c", scope=("lib_active",))
        assert collection_page(store, active_allowed, PageRequest(), ctx)["collections"] == []
        assert _collection_detail(store, revoked["collection_id"], active_allowed) == {
            "status": "ERROR",
            "error_code": "COLLECTION_NOT_FOUND",
        }

        created = save(
            _scope(ws, active_allowed), "Secret Cuts", "solo", [_make_save_hit("lib_active", "occ-a", "2")],
        )
        assert created["status"] == "OK" and created["created"] is True
        assert created["collection_id"] != revoked["collection_id"]

        revoked_col = store.get(revoked["collection_id"])
        visible_for_active = _visible_matches(store, [revoked_col], active_allowed)
        assert visible_for_active == []
        assert existing_collection(
            visible_for_active, [_make_save_hit("lib_revoked", "occ-r", "1")],
        ) == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}
    finally:
        store.close()


def test_same_scope_idempotency_conflict_and_broader_scope_retry(tmp_path: Path) -> None:
    store = _open_store(tmp_path)
    ws = _SyntheticWorkspace(store)
    hit_a1 = _make_save_hit("lib_a", "occ-a1", "1")
    hit_a2 = _make_save_hit("lib_a", "occ-a2", "2")
    hit_b1 = _make_save_hit("lib_b", "occ-b1", "3")
    try:
        first = save(_scope(ws, {"lib_a"}), "Practice", "leap", [hit_a1])
        assert first["status"] == "OK" and first["created"] is True

        replay = save(_scope(ws, {"lib_a"}), "Practice", "leap", [hit_a1])
        assert replay == {
            "status": "OK",
            "collection_id": first["collection_id"],
            "count": 1,
            "created": False,
        }

        conflict = save(_scope(ws, {"lib_a"}), "Practice", "leap", [hit_a2])
        assert conflict == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}

        broader_replay = save(_scope(ws, {"lib_a", "lib_b"}), "Practice", "leap", [hit_a1])
        assert broader_replay == replay

        visible_conflict = save(_scope(ws, {"lib_a", "lib_b"}), "Practice", "leap", [hit_a1, hit_b1])
        assert visible_conflict == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}

        combined = save(_scope(ws, {"lib_a", "lib_b"}), "Practice Combined", "leap", [hit_a1, hit_b1])
        assert combined["status"] == "OK" and combined["created"] is True
        assert combined["collection_id"] != first["collection_id"]
        assert owner_scope_for_libraries(["lib_b", "lib_a"]) == "personal:lib_a,lib_b"
        assert store.find_by_scope_title(
            "personal:lib_a,lib_b", "Practice Combined"
        ).collection_id == combined["collection_id"]
    finally:
        store.close()


def test_unsupported_future_schema_version_refused_without_mutation(tmp_path: Path) -> None:
    path = tmp_path / "future-v4.sqlite3"
    db = sqlite3.connect(path)
    db.execute("PRAGMA user_version=4")
    db.execute("CREATE TABLE future_collections (id TEXT)")
    db.commit()
    db.close()
    before = path.read_bytes()

    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_UNSUPPORTED"):
        CollectionStore(path)
    assert path.read_bytes() == before
