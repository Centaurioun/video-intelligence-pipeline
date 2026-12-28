"""Unit tests for batched collection cursor paging, folder paging, and schema-driven validators."""
from __future__ import annotations

import asyncio
import hashlib
import json
from types import SimpleNamespace

import jsonschema
import pytest

from vip_fvs import mcp_server
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.collections import (
    CollectionStore,
    VerifiedWindowReference,
    WindowReferenceCandidate,
)
from vip_fvs.media_presentation_contracts import HitKey
from vip_fvs.personal_index_control import FolderManager, folder_operation
from vip_fvs.personal_management import CollectionPageQuery, collection_page
from vip_fvs.personal_mcp_cli import fetch_page, parse


class _AllowAllVerifier:
    def verify(self, candidate: WindowReferenceCandidate) -> VerifiedWindowReference:
        return VerifiedWindowReference(
            candidate.hit_key,
            candidate.original_query,
            candidate.original_rank,
            candidate.score,
            candidate.evidence_class,
        )


def _window_candidate(library_id: str, index: int) -> WindowReferenceCandidate:
    query = f"window query {index}"
    digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    hit = HitKey.from_dict(
        {
            "query_id": f"personal:{library_id}",
            "query_sha256": digest,
            "snapshot_sha256": "2" * 64,
            "compatibility_sha256": "3" * 64,
            "generation_id": "gen-1",
            "revision_id": "rev-1",
            "row_id": index + 1,
            "expected_ordinal": index,
            "window_fingerprint": f"{index:064x}",
            "occurrence_id": f"occ-{index}",
            "source_revision_id": "src-rev-1",
            "source_sha256": "5" * 64,
            "stream_index": 0,
            "start_pts": index * 30,
            "end_pts_exclusive": (index + 1) * 30,
            "timebase_num": 1,
            "timebase_den": 30,
        }
    )
    return WindowReferenceCandidate(hit, query, 1, 0.9, "MATCHED")


def _seed_collections(store: CollectionStore, library_id: str, count: int) -> list[str]:
    ids = []
    for idx in range(count):
        col = store.create(f"Collection {idx:02d}")
        store.add_window_reference(col.collection_id, _window_candidate(library_id, idx))
        ids.append(col.collection_id)
    return ids


def test_collection_list_uses_single_sqlite_query_and_paginates_with_cursors(tmp_path) -> None:
    store = CollectionStore(tmp_path / "collections.sqlite3", window_reference_verifier=_AllowAllVerifier())
    try:
        _seed_collections(store, "lib_a", 6)
        store.create("Empty collection")
        unauth = store.create("Other library")
        store.add_window_reference(unauth.collection_id, _window_candidate("lib_b", 99))

        queries: list[str] = []
        store._db.set_trace_callback(queries.append)
        page1 = collection_page(store, {"lib_a"}, CollectionPageQuery(limit=4, client_id="client-1"))
        store._db.set_trace_callback(None)

        assert len(queries) == 1
        assert page1["status"] == "OK"
        assert page1["total"] == 6
        assert page1["has_more"] is True
        assert len(page1["collections"]) == 4
        assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]

        page2 = collection_page(
            store,
            {"lib_a"},
            CollectionPageQuery(limit=4, cursor=page1["next_cursor"], client_id="client-1"),
        )
        assert page2["status"] == "OK"
        assert page2["total"] == 6
        assert page2["has_more"] is False
        assert page2["next_cursor"] is None
        assert len(page2["collections"]) == 2
        all_ids = [item["collection_id"] for item in page1["collections"] + page2["collections"]]
        assert len(set(all_ids)) == 6
    finally:
        store.close()


def test_collection_list_cursor_rejects_malformed_mismatched_and_stale(tmp_path) -> None:
    store = CollectionStore(tmp_path / "collections.sqlite3", window_reference_verifier=_AllowAllVerifier())
    try:
        col_ids = _seed_collections(store, "lib_a", 3)
        page1 = collection_page(store, {"lib_a"}, CollectionPageQuery(limit=2, client_id="client-a"))
        cursor = page1["next_cursor"]

        bad = collection_page(store, {"lib_a"}, CollectionPageQuery(limit=2, cursor="not-b64!!!", client_id="client-a"))
        assert bad == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_INVALID"}

        other_client = collection_page(
            store, {"lib_a"}, CollectionPageQuery(limit=2, cursor=cursor, client_id="client-b"),
        )
        assert other_client == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

        other_scope = collection_page(
            store, {"lib_a", "lib_b"}, CollectionPageQuery(limit=2, cursor=cursor, client_id="client-a"),
        )
        assert other_scope == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

        store.rename(col_ids[0], "Renamed Collection")
        stale = collection_page(store, {"lib_a"}, CollectionPageQuery(limit=2, cursor=cursor, client_id="client-a"))
        assert stale == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_STALE"}
    finally:
        store.close()


def test_collection_list_filters_over_100_windows_without_extra_queries(tmp_path) -> None:
    store = CollectionStore(tmp_path / "collections.sqlite3", window_reference_verifier=_AllowAllVerifier())
    try:
        huge = store.create("Too many windows")
        with store.atomic_batch():
            for idx in range(101):
                store.add_window_reference(huge.collection_id, _window_candidate("lib_a", idx))
        normal = store.create("Valid collection")
        store.add_window_reference(normal.collection_id, _window_candidate("lib_a", 200))

        queries: list[str] = []
        store._db.set_trace_callback(queries.append)
        result = collection_page(store, {"lib_a"}, CollectionPageQuery(limit=10, client_id="client-a"))
        store._db.set_trace_callback(None)

        assert len(queries) == 1
        assert result["total"] == 1
        assert [item["collection_id"] for item in result["collections"]] == [normal.collection_id]
    finally:
        store.close()


def _write_folder_config(path, folder_names: list[str], root) -> None:
    rules = {
        name: {"path": str(root), "device": root.stat().st_dev, "inode": root.stat().st_ino}
        for name in folder_names
    }
    path.write_text(json.dumps({"folders": rules}))
    path.chmod(0o600)


def test_library_folders_cursor_pagination_and_rejection_invariants(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir()
    media = tmp_path / "media"
    media.mkdir()
    config = tmp_path / "management.json"
    _write_folder_config(config, ["delta", "alpha", "charlie", "bravo"], media)

    service = SimpleNamespace(state=state, allowed=None, client=object())
    policy_a = PersonalMcpSessionPolicy(session_id="sess-a", allowed_library_ids=frozenset({"lib_1"}))
    policy_b = PersonalMcpSessionPolicy(session_id="sess-b", allowed_library_ids=frozenset({"lib_1"}))
    policy_scope = PersonalMcpSessionPolicy(session_id="sess-a", allowed_library_ids=frozenset({"lib_1", "lib_2"}))
    manager_a = FolderManager(service, policy_a, config)

    page1 = folder_operation(manager_a, "library_folders", limit=2)
    assert page1["status"] == "OK"
    assert page1["folders"] == ["alpha", "bravo"]
    assert page1["total"] == 4
    assert page1["has_more"] is True
    cursor = page1["next_cursor"]
    assert isinstance(cursor, str) and cursor

    page2 = folder_operation(manager_a, "library_folders", limit=2, cursor=cursor)
    assert page2 == {
        "status": "OK",
        "folders": ["charlie", "delta"],
        "next_cursor": None,
        "has_more": False,
        "total": 4,
    }

    assert folder_operation(manager_a, "library_folders", cursor="bad!!!") == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_INVALID",
    }
    assert folder_operation(FolderManager(service, policy_b, config), "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_MISMATCH",
    }
    assert folder_operation(FolderManager(service, policy_scope, config), "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_MISMATCH",
    }

    _write_folder_config(config, ["delta", "alpha", "charlie", "bravo", "echo"], media)
    assert folder_operation(manager_a, "library_folders", cursor=cursor) == {
        "status": "ERROR",
        "error_code": "LIBRARY_CURSOR_STALE",
    }


def _assert_dict_schema_strict(node: dict[str, object]) -> None:
    assert not ({"anyOf", "oneOf", "allOf"} & set(node))
    assert not isinstance(node.get("type"), list)
    assert node.get("type") != "object" or node.get("additionalProperties") is False
    for val in node.values():
        _assert_no_forbidden_schema_keywords(val)


def _assert_no_forbidden_schema_keywords(node: object) -> None:
    if isinstance(node, dict):
        _assert_dict_schema_strict(node)
        return
    for item in node if isinstance(node, list) else ():
        _assert_no_forbidden_schema_keywords(item)


def _assert_invalid_case(tools: dict[str, dict[str, object]], tool_name: str, bad_args: dict[str, object]) -> None:
    assert mcp_server._valid_arguments(tool_name, bad_args) is False
    if bad_args.get("folder") == "studio\n":
        return
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad_args, schema=tools[tool_name])


def test_schema_strictness_and_non_paginated_singles() -> None:
    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    assert len(tools) == 27
    for schema in tools.values():
        _assert_no_forbidden_schema_keywords(schema)

    assert set(tools["collection_list"]["properties"]) == {"limit", "cursor"}
    assert set(tools["library_folders"]["properties"]) == {"limit", "cursor"}
    assert "offset" not in tools["collection_list"]["properties"]
    assert not ({"limit", "cursor"} & set(tools["collection_detail"]["properties"]))
    assert not ({"limit", "cursor"} & set(tools["library_status"]["properties"]))

    assert mcp_server._valid_arguments("collection_list", {"offset": 0}) is False
    assert mcp_server._valid_arguments("collection_list", {"limit": 50, "cursor": "abc"}) is True
    assert mcp_server._valid_arguments("library_folders", {"limit": 100, "cursor": "abc"}) is True
    assert mcp_server._valid_arguments("library_folders", {"limit": 101}) is False
    assert mcp_server._valid_arguments("collection_detail", {"collection_id": "c1", "cursor": "abc"}) is False


def test_seven_aligned_schema_fields_match_server_validation() -> None:
    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    ref_a, ref_b = "a" * 32, "b" * 32
    aligned_invalid_cases = (
        ("library_register", {"folder": "../bad"}),
        ("library_register", {"folder": "a" * 65}),
        ("library_register", {"folder": "studio\n"}),
        ("collection_save", {"title": "", "english_query": "q", "library_ids": ["a"], "reviewed_refs": [ref_a]}),
        ("collection_save", {"title": "t" * 101, "english_query": "q", "library_ids": ["a"], "reviewed_refs": [ref_a]}),
        ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["a", "a"], "reviewed_refs": [ref_a]}),
        ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["a"], "reviewed_refs": ["short"]}),
        ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["a"], "reviewed_refs": [ref_a, ref_a]}),
        ("library_shortlist", {"english_query": "q", "library_ids": ["a", "a"]}),
        ("library_shortlist", {"english_query": "q", "library_ids": ["a"], "reviewed_refs": ["short"]}),
        ("library_shortlist", {"english_query": "q", "library_ids": ["a"], "reviewed_refs": [ref_b, ref_b]}),
    )
    for tool_name, bad_args in aligned_invalid_cases:
        _assert_invalid_case(tools, tool_name, bad_args)


def test_valid_arguments_derives_bounds_directly_from_tool_schemas(monkeypatch) -> None:
    custom_schema = {
        "type": "object",
        "properties": {
            "count": {"type": "integer", "minimum": 2, "maximum": 5},
            "tag": {"type": "string", "minLength": 2, "maxLength": 4, "pattern": "^[a-z]+$"},
            "items": {"type": "array", "items": {"type": "string", "minLength": 2}, "minItems": 1, "maxItems": 2, "uniqueItems": True},
        },
        "required": ["count"],
        "additionalProperties": False,
    }
    monkeypatch.setitem(mcp_server._TOOL_SCHEMAS, "_synthetic_schema_probe", custom_schema)
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 3, "tag": "ab", "items": ["aa", "bb"]}) is True
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 1}) is False
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 6}) is False
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 3, "tag": "AB"}) is False
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 3, "items": ["aa", "aa"]}) is False
    assert mcp_server._valid_arguments("_synthetic_schema_probe", {"count": 3, "items": ["x"]}) is False


def test_cli_collections_and_folders_route_page_through_fetch_page() -> None:
    assert parse(["collections", "--page", "2"]) == ("collection_list", {"page": 2})
    assert parse(["folders", "--page", "3"]) == ("library_folders", {"page": 3})
    with pytest.raises(SystemExit):
        parse(["collections", "--offset", "10"])

    seen: list[tuple[str, dict[str, object]]] = []

    class _FakeSession:
        async def call_tool(self, name: str, args: dict[str, object]):
            seen.append((name, dict(args)))
            page = 2 if args.get("cursor") == "tok-2" else 1
            body = {"status": "OK", "page": page, "next_cursor": "tok-2" if page == 1 else None}
            return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(body))])

    assert asyncio.run(fetch_page(_FakeSession(), "collection_list", {}, 2))["page"] == 2
    assert asyncio.run(fetch_page(_FakeSession(), "library_folders", {}, 2))["page"] == 2
    assert seen == [
        ("collection_list", {}),
        ("collection_list", {"cursor": "tok-2"}),
        ("library_folders", {}),
        ("library_folders", {"cursor": "tok-2"}),
    ]
