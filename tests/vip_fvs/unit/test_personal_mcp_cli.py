import pytest


def test_cli_maps_english_and_explicit_open():
    from vip_fvs.personal_mcp_cli import parse
    assert parse(["search", "x", "--english-query", "barre"])[1]["query"] == "barre"
    assert parse(["shortlist", "x", "y", "--english-query", "barre"])[1]["library_ids"] == ["x", "y"]
    assert parse(["context", "x", "g", "o", "w"])[1] == dict(
        library_id="x", context_generation="g", source_ref="o", window_fingerprint="w", max_frames=3)
    with pytest.raises(SystemExit):
        parse(["open", "x", "g", "o", "w"])
    assert parse(["open", "x", "g", "o", "w", "--show"])[0] == "library_open_moment"


def test_cli_paging_uses_same_session():
    import asyncio
    from types import SimpleNamespace
    from vip_fvs.personal_mcp_cli import fetch_page

    class Fake:
        async def call_tool(self, name, args):
            import json
            page = 2 if args.get("cursor") == "next" else 1
            data = json.dumps(dict(status="OK", page=page, next_cursor="next" if page == 1 else None))
            return SimpleNamespace(content=[SimpleNamespace(text=data)])

    assert asyncio.run(fetch_page(Fake(), "library_list", {}, 2))["page"] == 2
    assert asyncio.run(fetch_page(Fake(), "library_list", {}, 3))["error_code"] == "PAGE_NOT_FOUND"
    assert asyncio.run(fetch_page(Fake(), "collection_list", {}, 2))["page"] == 2
    assert asyncio.run(fetch_page(Fake(), "library_folders", {}, 2))["page"] == 2


class _CursorCollectionSession:
    def __init__(self, items, session_id="session-a", switch_to=None):
        self._items = items
        self._session_id = session_id
        self._switch_to = switch_to
        self.calls = []

    async def call_tool(self, name, args):
        import json
        from types import SimpleNamespace
        from vip_fvs.personal_mcp_cursor import (
            DEFAULT_LIST_LIMIT,
            CursorContext,
            cursor_error_code,
            paginate_items,
            parse_page_request,
        )

        self.calls.append((name, dict(args)))
        active = self._switch_to if (self._switch_to and len(self.calls) > 1) else self._session_id
        ctx = CursorContext(operation="collection_list", client_id=active, scope=("lib_a",))
        try:
            req = parse_page_request(args.get("limit", DEFAULT_LIST_LIMIT), args.get("cursor"))
            page = paginate_items(self._items, ctx, "a" * 64, req)
            payload = {
                "status": "OK",
                "collections": page["items"],
                "next_cursor": page["next_cursor"],
                "has_more": page["has_more"],
                "total": page["total"],
            }
        except ValueError as exc:
            payload = {"status": "ERROR", "error_code": cursor_error_code(exc) or "COLLECTION_UNAVAILABLE"}
        return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(payload))])


def test_cli_collections_offset_and_page_mutual_exclusion():
    import asyncio
    from vip_fvs.personal_mcp_cli import fetch_request, parse

    assert parse(["collections"]) == ("collection_list", {"offset": 0})
    assert parse(["collections", "--offset", "50"]) == ("collection_list", {"offset": 50})
    assert parse(["collections", "--page", "2"]) == ("collection_list", {"page": 2})
    with pytest.raises(SystemExit):
        parse(["collections", "--offset", "50", "--page", "2"])
    with pytest.raises(SystemExit):
        parse(["collections", "--offset", "0", "--page", "1"])

    session = _CursorCollectionSession([])
    err = asyncio.run(fetch_request(session, "collection_list", {"offset": 0, "page": 1}))
    assert err == {"status": "ERROR", "error_code": "BRIDGE_ARGUMENTS_INVALID"}
    assert session.calls == []


def test_cli_collections_deterministic_continuation_offset_and_page():
    import asyncio
    from vip_fvs.personal_mcp_cli import fetch_request, parse

    items = [{"collection_id": f"col-{i:03d}", "title": f"Item {i:03d}", "count": 1} for i in range(70)]
    name_off, args_off = parse(["collections", "--offset", "50"])
    name_pg, args_pg = parse(["collections", "--page", "2"])

    res_off = asyncio.run(fetch_request(_CursorCollectionSession(items), name_off, args_off))
    res_pg = asyncio.run(fetch_request(_CursorCollectionSession(items), name_pg, args_pg))
    assert res_off == res_pg
    assert [c["collection_id"] for c in res_off["collections"]] == [f"col-{i:03d}" for i in range(50, 70)]
    assert res_off["has_more"] is False
    assert res_off["total"] == 70
    assert "next_cursor" not in res_off

    name_mid, args_mid = parse(["collections", "--offset", "12"])
    res_mid = asyncio.run(fetch_request(_CursorCollectionSession(items), name_mid, args_mid))
    assert [c["collection_id"] for c in res_mid["collections"]] == [f"col-{i:03d}" for i in range(12, 62)]
    assert res_mid["has_more"] is True
    assert res_mid["total"] == 70

    name_end, args_end = parse(["collections", "--offset", "70"])
    res_end = asyncio.run(fetch_request(_CursorCollectionSession(items), name_end, args_end))
    assert res_end == {"status": "OK", "collections": [], "has_more": False, "total": 70}

    name_neg, args_neg = parse(["collections", "--offset", "-1"])
    res_neg = asyncio.run(fetch_request(_CursorCollectionSession(items), name_neg, args_neg))
    assert res_neg == {"status": "ERROR", "error_code": "PAGE_OUT_OF_RANGE"}


def test_cli_collections_cross_session_cursor_refusal():
    import asyncio
    from vip_fvs.personal_mcp_cli import fetch_request, parse

    items = [{"collection_id": f"col-{i:03d}", "title": f"Item {i:03d}", "count": 1} for i in range(70)]

    name_off, args_off = parse(["collections", "--offset", "50"])
    err_off = asyncio.run(fetch_request(_CursorCollectionSession(items, "session-a", "session-b"), name_off, args_off))
    assert err_off == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}

    name_pg, args_pg = parse(["collections", "--page", "2"])
    err_pg = asyncio.run(fetch_request(_CursorCollectionSession(items, "session-a", "session-b"), name_pg, args_pg))
    assert err_pg == {"status": "ERROR", "error_code": "LIBRARY_CURSOR_MISMATCH"}


def test_saved_selection_only_stores_replay_arguments(tmp_path):
    import json
    from vip_fvs.personal_mcp_cli import save_selection, load_selection
    args = dict(library_ids=["a"], english_query="barre", reviewed_refs=["a"*32])
    save_selection(tmp_path, "trial", args)
    assert load_selection(tmp_path, "trial") == args
    save_selection(tmp_path, "trial", args)
    with pytest.raises(FileExistsError):
        save_selection(tmp_path, "trial", dict(args, english_query="other"))
    with pytest.raises(ValueError):
        load_selection(tmp_path, "../trial")
    assert not any("images" in json.loads(p.read_text()) for p in tmp_path.rglob("*.json"))


def test_cli_search_expands_terms_only_on_request():
    from vip_fvs.personal_mcp_cli import parse

    command = ["search", "x", "--english-query", "  plie  "]
    direct = dict(library_id="x", query="  plie  ", mode="VIDEO", top_k=5, page=1)
    assert parse(command) == ("library_search", direct)
    assert parse(command + ["--expand-terms"]) == ("library_search", dict(direct, expand_terms=True))
    with pytest.raises(SystemExit):
        parse(["shortlist", "x", "--english-query", "plie", "--expand-terms"])
