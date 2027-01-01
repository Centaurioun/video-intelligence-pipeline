import pytest
from vip_fvs import mcp_server
from vip_fvs.collections import CollectionStore


def test_collection_arguments():
    args = dict(library_ids=["a"], english_query="barre", reviewed_refs=["a"*32], title="Practice")
    assert mcp_server._valid_arguments("collection_save", args)
    assert not mcp_server._valid_arguments("collection_save", dict(args, path="/tmp"))
    assert not mcp_server._valid_arguments("collection_save", dict(args, reviewed_refs=[]))


def test_atomic_collection_failure(tmp_path):
    store = CollectionStore(tmp_path/"test.db")
    try:
        with pytest.raises(ValueError):
            with store.atomic_batch():
                store.create("First")
                store.create("  ")
        assert not store.list_collections()
    finally:
        store.close()


def test_registered_folder_is_pinned_and_denies_replacement(tmp_path):
    from vip_fvs.personal_folder_access import pinned_folder
    root = tmp_path / "media"
    root.mkdir()
    rule = {"path": str(root), "device": root.stat().st_dev, "inode": root.stat().st_ino}
    assert pinned_folder(rule, tmp_path/"state", None) == root
    root.rename(tmp_path/"former")
    root.mkdir()
    with pytest.raises(ValueError):
        pinned_folder(rule, tmp_path/"state", None)


def test_index_tools_reject_client_paths_and_missing_job():
    assert mcp_server._valid_arguments("library_register", dict(folder="studio"))
    assert not mcp_server._valid_arguments("library_register", dict(folder="../studio"))
    assert not mcp_server._valid_arguments("library_index", dict(library_id="x", path="/tmp"))
    assert not mcp_server._valid_arguments("library_cancel", dict(library_id="x"))


def test_management_cli_routes():
    from vip_fvs.personal_mcp_cli import parse
    assert parse(["folders"]) == ("library_folders", {})
    assert parse(["folders", "--page", "2"]) == ("library_folders", {"page": 2})
    assert parse(["register", "studio"]) == ("library_register", {"folder": "studio"})
    assert parse(["collections"]) == ("collection_list", {"offset": 0})
    assert parse(["collections", "--offset", "50"]) == ("collection_list", {"offset": 50})
    assert parse(["collections", "--page", "3"]) == ("collection_list", {"page": 3})
    assert parse(["collection", "id"]) == ("collection_detail", {"collection_id": "id"})
    assert parse(["cancel", "lib", "job"]) == ("library_cancel", {"library_id":"lib","job_id":"job"})
    with pytest.raises(SystemExit):
        parse(["collections", "--offset", "50", "--page", "2"])
    with pytest.raises(SystemExit):
        parse(["collections", "--offset", "0", "--page", "1"])


def _seed_collection(store, title, library_id, idx):
    import hashlib

    from vip_fvs.collections import WindowReferenceCandidate
    from vip_fvs.media_presentation_contracts import HitKey

    query = f"query {idx}"
    col = store.create(title)
    key = HitKey(
        query_id=f"personal:{library_id}",
        query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
        snapshot_sha256="b" * 64,
        compatibility_sha256="c" * 64,
        generation_id="a" * 64,
        revision_id="d" * 64,
        row_id=idx,
        expected_ordinal=idx,
        source_sha256=f"{idx:064x}",
        occurrence_id=f"occ-{idx}",
        source_revision_id=f"rev-{idx}",
        stream_index=0,
        window_fingerprint=f"{idx:064x}",
        start_pts=0,
        end_pts_exclusive=30,
        timebase_num=1,
        timebase_den=30,
    )
    cand = WindowReferenceCandidate(
        hit_key=key,
        original_query=query,
        original_rank=1,
        score=0.9,
        evidence_class="MATCHED",
    )
    store.add_window_reference(col.collection_id, cand)
    return col


def _verify_window_candidate(candidate):
    from vip_fvs.collections import VerifiedWindowReference

    return VerifiedWindowReference(
        hit_key=candidate.hit_key,
        original_query=candidate.original_query,
        original_rank=candidate.original_rank,
        score=candidate.score,
        evidence_class=candidate.evidence_class,
    )


def _open_seeded_collection_store(tmp_path):
    from types import SimpleNamespace

    from vip_fvs.personal_mcp_cursor import CursorContext

    store = CollectionStore(
        tmp_path / "collections.sqlite3",
        window_reference_verifier=SimpleNamespace(verify=_verify_window_candidate),
    )
    cols = [
        _seed_collection(store, "Alpha", "lib_a", 1),
        _seed_collection(store, "Beta", "lib_b", 2),
        _seed_collection(store, "Gamma", "lib_a", 3),
    ]
    _seed_collection(store, "Hidden", "lib_secret", 4)
    allowed = {"lib_a", "lib_b"}
    ctx = CursorContext(
        operation="collection_list",
        client_id="client-a",
        scope=tuple(sorted(allowed)),
    )
    return store, cols, allowed, ctx


def test_collection_list_cursor_pagination(tmp_path):
    from vip_fvs.personal_management import collection_page
    from vip_fvs.personal_mcp_cursor import PageRequest

    store, cols, allowed, ctx = _open_seeded_collection_store(tmp_path)
    try:
        full = collection_page(store, allowed, PageRequest(), ctx)
        assert full["status"] == "OK"
        assert full["total"] == 3
        assert full["has_more"] is False
        assert full["next_cursor"] is None
        assert len(full["collections"]) == 3

        page1 = collection_page(store, allowed, PageRequest(limit=2), ctx)
        assert page1["status"] == "OK"
        assert page1["total"] == 3
        assert page1["has_more"] is True
        assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]
        assert len(page1["collections"]) == 2
        assert all(c.collection_id not in page1["next_cursor"] for c in cols)

        page2 = collection_page(store, allowed, PageRequest(limit=2, cursor=page1["next_cursor"]), ctx)
        assert page2["status"] == "OK"
        assert page2["total"] == 3
        assert page2["has_more"] is False
        assert page2["next_cursor"] is None
        assert len(page2["collections"]) == 1
        assert [c["title"] for c in page1["collections"] + page2["collections"]] == [
            c["title"] for c in full["collections"]
        ]
    finally:
        store.close()


def test_collection_list_cursor_invalidation(tmp_path):
    from vip_fvs.personal_management import collection_call, collection_page
    from vip_fvs.personal_mcp_cursor import CursorContext, PageRequest, encode_cursor

    store, _cols, allowed, ctx = _open_seeded_collection_store(tmp_path)
    try:
        cursor = collection_page(store, allowed, PageRequest(limit=2), ctx)["next_cursor"]

        bad = collection_call(collection_page, store=store, allowed=allowed,
                              request=PageRequest(cursor="not-base64!!!"), context=ctx)
        assert bad == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_INVALID"}

        other_client = CursorContext(operation="collection_list", client_id="client-b", scope=tuple(sorted(allowed)))
        client_err = collection_call(collection_page, store=store, allowed=allowed,
                                     request=PageRequest(cursor=cursor), context=other_client)
        assert client_err == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

        shrunk_ctx = CursorContext(operation="collection_list", client_id="client-a", scope=("lib_a",))
        scope_err = collection_call(collection_page, store=store, allowed={"lib_a"},
                                    request=PageRequest(cursor=cursor), context=shrunk_ctx)
        assert scope_err == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

        folder_ctx = CursorContext(operation="library_folders", client_id="client-a", scope=tuple(sorted(allowed)))
        wrong_op = encode_cursor(folder_ctx, "a" * 64, 1)
        op_err = collection_call(collection_page, store=store, allowed=allowed,
                                 request=PageRequest(cursor=wrong_op), context=ctx)
        assert op_err == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

        _seed_collection(store, "Delta", "lib_a", 5)
        stale = collection_call(collection_page, store=store, allowed=allowed,
                                request=PageRequest(cursor=cursor), context=ctx)
        assert stale == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_STALE"}
    finally:
        store.close()


def test_collection_call_preserves_domain_save_errors_alongside_cursor_errors():
    from vip_fvs.personal_management import collection_call

    def _raise(code):
        def _fn(**_kwargs):
            raise ValueError(code)
        return _fn

    for code in ("LIBRARY_OFFLINE", "STALE_GENERATION", "WINDOW_TIMING_MISMATCH",
                 "LIBRARY_CURSOR_INVALID", "LIBRARY_CURSOR_MISMATCH", "LIBRARY_CURSOR_STALE"):
        assert collection_call(_raise(code)) == {"status": "ERROR", "error_code": code}
    assert collection_call(_raise("UNEXPECTED")) == {"status": "ERROR", "error_code": "COLLECTION_UNAVAILABLE"}


def _setup_folder_manager(tmp_path):
    import json
    from types import SimpleNamespace

    from vip_fvs import personal_index_control as pm
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir()
    config = tmp_path / "config.json"
    rules = {}
    registry = PersonalLibraryRegistry(state / "registry")
    try:
        ids = {}
        for name in ("zebra", "alpha", "middle", "omega"):
            folder = tmp_path / name
            folder.mkdir()
            ids[name] = registry.create(name, str(folder)).library_id
            if name != "omega":
                rules[name] = {
                    "path": str(folder),
                    "device": folder.stat().st_dev,
                    "inode": folder.stat().st_ino,
                    "register": True,
                }
    finally:
        registry.close()
    config.write_text(json.dumps({"folders": rules}))
    config.chmod(0o600)
    service = SimpleNamespace(state=state, allowed=None, client=object())
    allowed = frozenset(ids.values())
    policy_a = PersonalMcpSessionPolicy(
        session_id="client-a",
        allowed_library_ids=allowed,
        allow_library_management=True,
    )
    return config, rules, service, pm.FolderManager(service, policy_a, config), allowed


def test_library_folders_cursor_pagination(tmp_path):
    from vip_fvs import personal_index_control as pm

    _config, _rules, _service, mgr_a, _allowed = _setup_folder_manager(tmp_path)

    full = pm.folder_operation(mgr_a, "library_folders")
    assert full == {
        "status": "OK",
        "folders": ["alpha", "middle", "zebra"],
        "next_cursor": None,
        "has_more": False,
        "total": 3,
    }

    page1 = pm.folder_operation(mgr_a, "library_folders", limit=2)
    assert page1["status"] == "OK"
    assert page1["folders"] == ["alpha", "middle"]
    assert page1["has_more"] is True
    assert page1["total"] == 3
    assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]

    page2 = pm.folder_operation(mgr_a, "library_folders", limit=2, cursor=page1["next_cursor"])
    assert page2 == {
        "status": "OK",
        "folders": ["zebra"],
        "next_cursor": None,
        "has_more": False,
        "total": 3,
    }


def test_library_folders_cursor_invalidation(tmp_path):
    import json

    from vip_fvs import personal_index_control as pm
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy

    config, rules, service, mgr_a, allowed = _setup_folder_manager(tmp_path)
    cursor = pm.folder_operation(mgr_a, "library_folders", limit=2)["next_cursor"]

    assert pm.folder_operation(mgr_a, "library_folders", cursor="bad!!!") == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_INVALID",
    }

    policy_b = PersonalMcpSessionPolicy(
        session_id="client-b",
        allowed_library_ids=allowed,
        allow_library_management=True,
    )
    assert pm.folder_operation(pm.FolderManager(service, policy_b, config), "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_MISMATCH",
    }

    policy_shrunk = PersonalMcpSessionPolicy(
        session_id="client-a",
        allowed_library_ids=frozenset({sorted(allowed)[0]}),
        allow_library_management=True,
    )
    assert pm.folder_operation(pm.FolderManager(service, policy_shrunk, config), "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_MISMATCH",
    }

    extra = tmp_path / "omega"
    rules["omega"] = {
        "path": str(extra),
        "device": extra.stat().st_dev,
        "inode": extra.stat().st_ino,
        "register": True,
    }
    config.write_text(json.dumps({"folders": rules}))
    assert pm.folder_operation(mgr_a, "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_STALE",
    }


def test_registration_revoked_without_calling_bridge(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from vip_fvs import personal_index_control as pm
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir()
    media = tmp_path / "media"
    media.mkdir()
    config = tmp_path / "config.json"
    rule = dict(path=str(media), device=media.stat().st_dev, inode=media.stat().st_ino, register=True)
    config.write_text(json.dumps({"folders":{"studio":rule}}))
    config.chmod(0o600)
    service = SimpleNamespace(state=state, allowed=None)
    calls = []
    def create(root, operation, args):
        calls.append((operation,args))
        db=PersonalLibraryRegistry(root/"registry")
        try:
            item=db.create("studio",args["path"])
            return dict(status="OK",library_id=item.library_id)
        finally:
            db.close()
    monkeypatch.setattr(pm, "desktop_call", create)
    result = pm.folder_operation(pm.FolderManager(service, None, config), "library_register", folder="studio")
    assert result["created"] and result["requires_session_refresh"]
    assert calls == [("library_create", {"path":str(media)})]
    config.write_text("{}")
    assert pm.folder_operation(pm.FolderManager(service, None, config), "library_register", folder="studio")["status"] == "ERROR"
    assert len(calls)==1


def test_index_does_not_start_while_previous_writer_is_draining(tmp_path):
    import fcntl
    from vip_fvs.personal_index_control import writer_busy
    assert not writer_busy(tmp_path)
    with (tmp_path/"preparation.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        assert writer_busy(tmp_path)
    assert not writer_busy(tmp_path)


def _make_save_hit(library_id: str, idx: int) -> dict[str, object]:
    return {
        "library_id": library_id,
        "generation": "a" * 64,
        "occurrence_id": f"occ-{idx}",
        "window_fingerprint": f"{idx:064x}",
        "stream_index": 0,
        "start_pts": 0,
        "end_pts_exclusive": 30,
        "timebase_num": 1,
        "timebase_den": 30,
        "score": 0.9,
        "rank": 1,
        "evidence_class": "MATCHED",
    }


class _SyntheticSaveWorkspace:
    """Minimal workspace adapter backed by a real CollectionStore for save() tests."""

    def __init__(self, store: CollectionStore) -> None:
        self.store = store

    def add_window_reference(self, collection_id: str, hit: dict[str, object]) -> None:
        import hashlib

        from vip_fvs.collections import WindowReferenceCandidate
        from vip_fvs.media_presentation_contracts import HitKey

        query = str(hit["query"])
        occ = str(hit["occurrence_id"])
        idx = int(occ.split("-")[-1])
        key = HitKey(
            query_id=f"personal:{hit['library_id']}",
            query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
            snapshot_sha256="b" * 64,
            compatibility_sha256="c" * 64,
            generation_id=str(hit["generation"]),
            revision_id="d" * 64,
            row_id=idx,
            expected_ordinal=idx,
            source_sha256=f"{idx:064x}",
            occurrence_id=occ,
            source_revision_id=f"rev-{idx}",
            stream_index=int(hit["stream_index"]),
            window_fingerprint=str(hit["window_fingerprint"]),
            start_pts=int(hit["start_pts"]),
            end_pts_exclusive=int(hit["end_pts_exclusive"]),
            timebase_num=int(hit["timebase_num"]),
            timebase_den=int(hit["timebase_den"]),
        )
        cand = WindowReferenceCandidate(
            hit_key=key,
            original_query=query,
            original_rank=int(hit["rank"]),
            score=float(hit["score"]),
            evidence_class=str(hit["evidence_class"]),
        )
        self.store.add_window_reference(collection_id, cand)


def _open_save_workspace(tmp_path):
    from types import SimpleNamespace

    store = CollectionStore(
        tmp_path / "collections.sqlite3",
        window_reference_verifier=SimpleNamespace(verify=_verify_window_candidate),
    )
    return store, _SyntheticSaveWorkspace(store)


def _live_scope(ws, allowed):
    allowed_ids = frozenset(allowed)
    return ws, lambda requested=None: allowed_ids if requested is None else allowed_ids.intersection(requested)


def test_collection_save_hidden_title_non_disclosure(tmp_path):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        hidden = _seed_collection(store, "Confidential Board Review", "lib_secret", 1)
        hit = _make_save_hit("lib_a", 2)

        result = save(_live_scope(ws, {"lib_a"}), "Confidential Board Review", "board review", [hit])
        assert result["status"] == "OK"
        assert result["created"] is True
        assert result["count"] == 1
        assert result["collection_id"] != hidden.collection_id
    finally:
        store.close()


def test_collection_save_revoked_library_non_disclosure(tmp_path):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        first = save(
            _live_scope(ws, {"lib_a", "lib_revoked"}),
            "Quarterly Sync",
            "sync",
            [_make_save_hit("lib_revoked", 1)],
        )
        assert first["status"] == "OK"
        assert first["created"] is True

        # Revoke lib_revoked from the session policy and save under the same title in lib_a.
        second = save(_live_scope(ws, {"lib_a"}), "Quarterly Sync", "sync", [_make_save_hit("lib_a", 2)])
        assert second["status"] == "OK"
        assert second["created"] is True
        assert second["count"] == 1
        assert second["collection_id"] != first["collection_id"]
    finally:
        store.close()


def test_collection_save_idempotency_with_hidden_same_title_collision(tmp_path):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        _seed_collection(store, "Shared Title", "lib_secret", 1)
        visible_hit = _make_save_hit("lib_a", 2)

        created = save(_live_scope(ws, {"lib_a"}), "Shared Title", "barre", [visible_hit])
        assert created["status"] == "OK"
        assert created["created"] is True

        retried = save(_live_scope(ws, {"lib_a"}), "  Shared Title  ", "barre", [visible_hit])
        assert retried == {
            "status": "OK",
            "collection_id": created["collection_id"],
            "count": 1,
            "created": False,
        }
    finally:
        store.close()


def test_collection_save_visible_title_conflict(tmp_path):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        created = save(_live_scope(ws, {"lib_a", "lib_b"}), "Practice", "barre", [_make_save_hit("lib_a", 1)])
        assert created["status"] == "OK"
        assert created["created"] is True

        conflict = save(_live_scope(ws, {"lib_a", "lib_b"}), "Practice", "barre", [_make_save_hit("lib_a", 2)])
        assert conflict == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}

        cross_library_conflict = save(
            _live_scope(ws, {"lib_a", "lib_b"}),
            "Practice",
            "barre",
            [_make_save_hit("lib_b", 3)],
        )
        assert cross_library_conflict == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}
    finally:
        store.close()


def test_collection_save_multi_visible_conflict(tmp_path):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        first = save(_live_scope(ws, {"lib_a"}), "Expanded Scope", "query", [_make_save_hit("lib_a", 1)])
        second = save(_live_scope(ws, {"lib_b"}), "Expanded Scope", "query", [_make_save_hit("lib_b", 2)])
        assert first["created"] is True
        assert second["created"] is True
        assert first["collection_id"] != second["collection_id"]

        # Once a session sees both libraries, saving under the shared title fails closed.
        conflict = save(_live_scope(ws, {"lib_a", "lib_b"}), "Expanded Scope", "query", [_make_save_hit("lib_a", 1)])
        assert conflict == {"status": "ERROR", "error_code": "COLLECTION_NAME_IN_USE"}
    finally:
        store.close()


def test_collection_save_prefilters_title_before_visibility_queries(tmp_path, monkeypatch):
    from vip_fvs.personal_management import save

    store, ws = _open_save_workspace(tmp_path)
    try:
        other_a = _seed_collection(store, "Unrelated One", "lib_a", 1)
        other_b = _seed_collection(store, "Unrelated Two", "lib_secret", 2)
        matching = _seed_collection(store, "Target Title", "lib_secret", 3)

        queried_ids = []
        original_list = store.list_window_references

        def tracked_list(collection_id, *args, **kwargs):
            queried_ids.append(collection_id)
            return original_list(collection_id, *args, **kwargs)

        monkeypatch.setattr(store, "list_window_references", tracked_list)

        result = save(_live_scope(ws, {"lib_a"}), "Target Title", "query", [_make_save_hit("lib_a", 4)])
        assert result["status"] == "OK"
        assert result["created"] is True
        assert matching.collection_id in queried_ids
        assert other_a.collection_id not in queried_ids
        assert other_b.collection_id not in queried_ids
    finally:
        store.close()

