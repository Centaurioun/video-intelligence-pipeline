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
