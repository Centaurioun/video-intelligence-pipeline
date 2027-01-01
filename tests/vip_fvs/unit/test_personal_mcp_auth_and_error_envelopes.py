"""Unit tests for Personal MCP authorization binding, offline availability, and error envelopes."""
from __future__ import annotations

import json
from pathlib import Path

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server, personal_delivery
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


def _call_server_tool(server, name: str, arguments: dict[str, object] | None = None):
    async def _run():
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                result = await client.call_tool(name, arguments)
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def _create_authorized_delivery_library(state: Path, folder: Path, *, allowed=None) -> str:
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=allowed, desktop=True,
        )
        return desktop.desktop("library_create", {"path": str(folder)})["library_id"]
    finally:
        jobs.close()
        registry.close()


def _personal_mcp_server(state: Path, *, client=None, allowed=None):
    def invoke(op: str):
        return lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, client, allowed, op, args,
            session_policy=personal_delivery.PersonalMcpSessionPolicy("fixture", allow_all_registered=True),
        )

    return mcp_server._make_server(
        {op: invoke(op) for op in ("library_list", "library_status", "library_search")},
    )


def _setup_auth_scope_fixture(tmp_path: Path) -> dict[str, object]:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    dirs = {
        key: tmp_path / name
        for key, name in (
            ("allowed", "allowed_lib"),
            ("revoked", "secret_revoked_name"),
            ("foreign", "secret_foreign_name"),
            ("unbound", "secret_unbound_name"),
            ("symlink", "secret_symlink_binding"),
        )
    }
    for folder in dirs.values():
        folder.mkdir()

    ids = {
        key: _create_authorized_delivery_library(state, dirs[key])
        for key in ("allowed", "revoked", "foreign", "symlink")
    }
    registry = PersonalLibraryRegistry(state / "registry")
    try:
        ids["unbound"] = registry.create("secret_unbound_name", str(dirs["unbound"])).library_id
    finally:
        registry.close()

    (state / ids["revoked"]).unlink()
    (state / ids["symlink"]).unlink()
    (state / ids["symlink"]).symlink_to(state / ids["allowed"])
    return {"state": state, "dirs": dirs, "ids": ids}


def _assert_scope_denied(result, *, forbidden: tuple[str, ...] = (), expect_hits: bool = False) -> None:
    assert result.is_error is True
    raw = result.content[0].text
    expected: dict[str, object] = {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    if expect_hits:
        expected["hits"] = []
    assert json.loads(raw) == expected
    for token in ("OFFLINE", *forbidden):
        assert token not in raw


def test_personal_mcp_authorized_offline_library_reports_offline_and_clean_search_refusals(
    tmp_path: Path,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "authorized_drive"
    folder.mkdir()
    lib_id = _create_authorized_delivery_library(state, folder, allowed=folder)

    online_server = _personal_mcp_server(state, client=None, allowed=folder)
    list_online = _call_server_tool(online_server, "library_list", {})
    assert list_online.is_error is False
    assert str(folder) not in list_online.content[0].text
    assert json.loads(list_online.content[0].text) == {
        "status": "OK", "total": 1, "has_more": False, "next_cursor": None,
        "libraries": [{"library_id": lib_id, "name": "authorized_drive"}],
    }
    status_online = _call_server_tool(online_server, "library_status", {"library_id": lib_id})
    assert json.loads(status_online.content[0].text)["availability"] == "AVAILABLE"

    folder.rename(tmp_path / "unmounted_drive")

    offline_server = _personal_mcp_server(state, client=None, allowed=folder)
    list_offline = _call_server_tool(offline_server, "library_list", {})
    assert json.loads(list_offline.content[0].text) == {
        "status": "OK", "total": 1, "has_more": False, "next_cursor": None,
        "libraries": [{"library_id": lib_id, "name": "authorized_drive"}],
    }

    status_offline = _call_server_tool(offline_server, "library_status", {"library_id": lib_id})
    assert status_offline.is_error is False
    assert str(folder) not in status_offline.content[0].text
    status_payload = json.loads(status_offline.content[0].text)
    assert status_payload["availability"] == "OFFLINE"
    assert status_payload["coverage"] == "UNPUBLISHED"
    assert status_payload["can_index"] is False

    no_model = _call_server_tool(
        offline_server, "library_search", {"library_id": lib_id, "query": "sunset"},
    )
    assert no_model.is_error is True
    assert json.loads(no_model.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_MODEL_UNAVAILABLE", "hits": [],
    }

    with_model_server = _personal_mcp_server(state, client=object(), allowed=folder)
    unpublished = _call_server_tool(
        with_model_server, "library_search", {"library_id": lib_id, "query": "sunset"},
    )
    assert unpublished.is_error is True
    assert json.loads(unpublished.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_NOT_INDEXED", "hits": [],
    }


def test_personal_mcp_rejects_unbound_revoked_and_symlink_bindings_even_with_open_scope(
    tmp_path: Path,
) -> None:
    fixture = _setup_auth_scope_fixture(tmp_path)
    state = fixture["state"]
    ids = fixture["ids"]

    open_server = _personal_mcp_server(state, client=object(), allowed=None)
    open_list = _call_server_tool(open_server, "library_list", {})
    assert open_list.is_error is False
    assert json.loads(open_list.content[0].text) == {
        "status": "OK", "total": 2, "has_more": False, "next_cursor": None,
        "libraries": sorted([
            {"library_id": ids["allowed"], "name": "allowed_lib"},
            {"library_id": ids["foreign"], "name": "secret_foreign_name"},
        ], key=lambda row: row["library_id"]),
    }
    for key in ("unbound", "revoked", "symlink"):
        res = _call_server_tool(open_server, "library_status", {"library_id": ids[key]})
        _assert_scope_denied(res)


def test_personal_mcp_rejects_out_of_scope_and_unauthorized_libraries_without_leakage(
    tmp_path: Path,
) -> None:
    fixture = _setup_auth_scope_fixture(tmp_path)
    state = fixture["state"]
    dirs = fixture["dirs"]
    ids = fixture["ids"]

    server = _personal_mcp_server(state, client=object(), allowed=dirs["allowed"])
    list_res = _call_server_tool(server, "library_list", {})
    assert list_res.is_error is False
    raw_list = list_res.content[0].text
    assert json.loads(raw_list) == {
        "status": "OK", "total": 1, "has_more": False, "next_cursor": None,
        "libraries": [{"library_id": ids["allowed"], "name": "allowed_lib"}],
    }

    denied_cases = (
        ("unbound", "secret_unbound_name"),
        ("revoked", "secret_revoked_name"),
        ("foreign", "secret_foreign_name"),
        ("symlink", "secret_symlink_binding"),
    )
    for key, secret_name in denied_cases:
        secret_path = str(dirs[key])
        assert ids[key] not in raw_list
        assert secret_name not in raw_list
        assert secret_path not in raw_list

        status_res = _call_server_tool(server, "library_status", {"library_id": ids[key]})
        _assert_scope_denied(status_res, forbidden=(secret_name, secret_path))

        search_res = _call_server_tool(
            server, "library_search", {"library_id": ids[key], "query": "sunset"},
        )
        _assert_scope_denied(search_res, forbidden=(secret_name, secret_path), expect_hits=True)


@pytest.mark.parametrize(
    "tool_name,expected_payload",
    [
        ("library_list", {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "libraries": []}),
        ("library_status", {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}),
        ("library_search", {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []}),
        ("search", {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "candidates": []}),
        (None, {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "candidates": []}),
    ],
)
def test_unexpected_error_result_per_tool_schema_fallback(
    tool_name: str | None, expected_payload: dict[str, object],
) -> None:
    direct_content, direct_err = mcp_server._unexpected_error_result(tool_name)
    assert direct_err is True
    assert json.loads(direct_content[0].text) == expected_payload

    def _boom(**_kwargs):
        raise RuntimeError("boom /private/path")

    exc_content, exc_err = mcp_server._invoke_handler(_boom, {}, tool_name=tool_name)
    assert exc_err is True
    assert json.loads(exc_content[0].text) == expected_payload
    assert "/private" not in exc_content[0].text

    bad_content, bad_err = mcp_server._invoke_handler(
        lambda **_kwargs: {"status": "OK", "bad": float("nan")},
        {},
        tool_name=tool_name,
    )
    assert bad_err is True
    assert json.loads(bad_content[0].text) == expected_payload
    if tool_name in mcp_server._PERSONAL_LIBRARY_TOOLS:
        assert "candidates" not in json.loads(bad_content[0].text)


def test_all_videos_authorization_paging_and_generation(tmp_path):
    from types import SimpleNamespace
    from vip_fvs.personal_mcp_search import McpSessionScope, mcp_search
    from vip_fvs.personal_library_management import LibraryManagement
    ids = ["lib_" + c * 32 for c in "abc"]
    rows = [SimpleNamespace(library_id=k) for k in ids]
    registry = SimpleNamespace(libraries=lambda: rows, get=lambda k: rows[ids.index(k)])
    service = LibraryManagement(registry, None, tmp_path, [], client=object())
    scope = McpSessionScope(frozenset(ids[:2]), "test")
    versions = dict.fromkeys(ids, "g")
    calls = []
    def search(index, key, jobs, client, query, **kw):
        calls.append(key)
        scores = ([.9, .6] if key == ids[0] else [.8, .7])
        hits = [dict(rank=i, score=s, relative_path="secret") for i, s in enumerate(scores, 1)]
        return dict(generation=versions[key], hits=hits, total=2, compatibility_sha256="compatible",
                    coverage="COMPLETE")
    args = dict(query="dance", top_k=2)
    assert mcp_server._valid_arguments("library_search", args)
    first = mcp_search(service, scope, search, args)
    assert calls == ids[:2] and first["total"] == 4
    assert [h["library_id"] for h in first["hits"]] == ids[:2]
    assert "secret" not in str(first)
    args["cursor"] = first["next_cursor"]
    second = mcp_search(service, scope, search, args)
    assert [h["rank"] for h in second["hits"]] == [3, 4]
    assert not second["has_more"]
    versions[ids[0]] = "changed"
    with pytest.raises(ValueError):
        mcp_search(service, scope, search, args)
    with pytest.raises(ValueError):
        mcp_search(service, McpSessionScope(frozenset(ids[:1]), "test"), search, args)


def test_unscoped_search_requires_access_and_rechecks_revocation(tmp_path):
    from types import SimpleNamespace
    from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy, validate_personal_mcp_policy
    from vip_fvs.personal_mcp_search import McpSessionScope, mcp_search
    from vip_fvs.personal_library_management import LibraryManagement
    args = {"query": "dance"}
    denied = validate_personal_mcp_policy(PersonalMcpSessionPolicy("test"), "library_search", args)
    assert denied["error_code"] == "LIBRARY_UNAUTHORIZED"
    key = "lib_" + "a" * 32
    item = SimpleNamespace(library_id=key)
    registry = SimpleNamespace(libraries=lambda: [item], get=lambda _: item)
    service = LibraryManagement(registry, None, tmp_path, [], client=object())
    service.is_authorized = lambda _: False
    def search(*a, **kw):
        return dict(generation="g", hits=[], total=0, compatibility_sha256="c", coverage="COMPLETE")
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        mcp_search(service, McpSessionScope(frozenset([key]), "test"), search, args)


def _cross_library_fixture(tmp_path, count=2):
    from types import SimpleNamespace
    from vip_fvs.personal_library_management import LibraryManagement
    from vip_fvs.personal_mcp_search import McpSessionScope

    ids = [f"lib_{chr(ord('a') + i) * 32}" for i in range(count)]
    rows = [SimpleNamespace(library_id=k) for k in ids]
    registry = SimpleNamespace(libraries=lambda: rows, get=lambda k: rows[ids.index(k)])
    service = LibraryManagement(registry, None, tmp_path, [], client=object())
    return ids, service, McpSessionScope(frozenset(ids), "test")


def _healthy_search_result(key, scores, generation="gen-1"):
    hits = [dict(rank=i, score=s, relative_path="secret") for i, s in enumerate(scores, 1)]
    return dict(
        generation=generation,
        hits=hits,
        total=len(hits),
        compatibility_sha256="compatible",
        coverage="COMPLETE",
    )


def _search_with_failed_read(monkeypatch, failure, *args, **kwargs):
    """Inject the fault in generation loading, before client or ranking work."""
    from vip_fvs import personal_library_publication as publication

    def fail(*_args):
        raise failure

    with monkeypatch.context() as patch:
        patch.setattr(publication, "completed_generation", fail)
        return publication.search(*args, **kwargs)


@pytest.mark.parametrize(
    "live_error",
    [ValueError("GENERATION_DIGEST_INVALID"), OSError("disk read failed")],
)
def test_all_videos_partial_degradation_on_live_publication_error(tmp_path, monkeypatch, live_error):
    from vip_fvs.personal_mcp_search import mcp_search

    ids, service, scope = _cross_library_fixture(tmp_path, count=2)

    def search(_index, key, *_args, **_kw):
        if key == ids[1]:
            return _search_with_failed_read(monkeypatch, live_error, _index, key, *_args, **_kw)
        return _healthy_search_result(key, [0.9, 0.7])

    result = mcp_search(service, scope, search, {"query": "dance", "top_k": 5})
    assert result["status"] == "OK"
    assert result["coverage"] == "PARTIAL"
    assert result["unavailable"] == {ids[1]: "LIBRARY_INDEX_VERIFICATION_FAILED"}
    assert [h["library_id"] for h in result["hits"]] == [ids[0], ids[0]]
    assert result["total"] == 2
    assert "secret" not in str(result)


def test_all_videos_all_libraries_fail_live_publication_returns_error(tmp_path, monkeypatch):
    from vip_fvs.personal_mcp_search import mcp_search

    ids, service, scope = _cross_library_fixture(tmp_path, count=2)

    def search(_index, key, *_args, **_kw):
        fault = ValueError("GENERATION_DIGEST_INVALID") if key == ids[0] else OSError("corrupt publication file")
        return _search_with_failed_read(monkeypatch, fault, _index, key, *_args, **_kw)

    result = mcp_search(service, scope, search, {"query": "dance", "top_k": 5})
    assert result == {
        "status": "ERROR",
        "hits": [],
        "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED",
        "unavailable": {
            ids[0]: "LIBRARY_INDEX_VERIFICATION_FAILED",
            ids[1]: "LIBRARY_INDEX_VERIFICATION_FAILED",
        },
    }


@pytest.mark.parametrize(
    "fatal_code",
    [
        "LIBRARY_SCOPE_DENIED", "LIBRARY_QUERY_INVALID", "QUERY_VECTOR_INVALID",
        "LIBRARY_CLIENT_PROFILE_MISMATCH", "LIBRARY_INDEX_PROFILE_MISMATCH",
        "LIBRARY_SCOPE_DENIED: detail", "LIBRARY_UNAUTHORIZED", "UNEXPECTED_FAILURE",
    ],
)
def test_all_videos_reraises_fatal_value_errors(tmp_path, fatal_code):
    from vip_fvs.personal_mcp_search import mcp_search

    ids, service, scope = _cross_library_fixture(tmp_path, count=2)

    def search(_index, key, *_args, **_kw):
        if key == ids[1]:
            raise ValueError(fatal_code)
        return _healthy_search_result(key, [0.9])

    with pytest.raises(ValueError, match=fatal_code):
        mcp_search(service, scope, search, {"query": "dance", "top_k": 5})


def test_all_videos_missing_publication_revocation_and_cursor_invalidation(tmp_path, monkeypatch):
    from vip_fvs.personal_library_publication import MissingSearchPublication
    from vip_fvs.personal_mcp_search import McpSessionScope, mcp_search

    ids, service, scope = _cross_library_fixture(tmp_path, count=3)
    (tmp_path / ids[2]).mkdir()
    (tmp_path / ids[2] / "current").write_bytes(b"corrupt-pointer")

    def missing_search(_index, key, *_args, **_kw):
        if key in (ids[1], ids[2]):
            raise MissingSearchPublication("missing")
        return _healthy_search_result(key, [0.9])

    missing_result = mcp_search(service, scope, missing_search, {"query": "dance", "top_k": 5})
    assert missing_result["status"] == "OK"
    assert missing_result["coverage"] == "PARTIAL"
    assert missing_result["unavailable"] == {
        ids[1]: "LIBRARY_NOT_INDEXED",
        ids[2]: "LIBRARY_GENERATION_INVALID",
    }

    fail_second = False
    revoked = False
    service.is_authorized = lambda _item: not revoked

    def paged_search(_index, key, *_args, **_kw):
        if fail_second and key == ids[1]:
            return _search_with_failed_read(
                monkeypatch, ValueError("GENERATION_DIGEST_INVALID"), _index, key, *_args, **_kw,
            )
        return _healthy_search_result(key, [0.9, 0.5] if key == ids[0] else [0.8, 0.4])

    two_lib_scope = McpSessionScope(frozenset(ids[:2]), "test")
    page1 = mcp_search(service, two_lib_scope, paged_search, {"query": "dance", "top_k": 2})
    assert page1["status"] == "OK"
    assert page1["has_more"] is True

    fail_second = True
    with pytest.raises(ValueError, match="LIBRARY_CURSOR_STALE"):
        mcp_search(
            service,
            two_lib_scope,
            paged_search,
            {"query": "dance", "top_k": 2, "cursor": page1["next_cursor"]},
        )

    revoked = True
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        mcp_search(service, two_lib_scope, paged_search, {"query": "dance", "top_k": 2})


def test_overview_schema_and_argument_bounds():
    from vip_fvs._mcp_arguments import _valid_arguments

    args = dict(library_id="lib", generation="gen", source_ref="occ", stream_index=0)
    for operation in ("library_filmstrip", "library_contact_sheet"):
        assert _valid_arguments(operation, args)
        assert _valid_arguments(operation, dict(args, frame_offset=11))
        for invalid in (dict(args, frame_offset=12), dict(args, stream_index=True),
                        dict(args, frame_offset=-1), dict(args, path="/secret")):
            assert not _valid_arguments(operation, invalid)
        assert not _valid_arguments(operation, {"library_id": "lib"})


def test_overview_pages_native_pts_and_scope(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from vip_fvs import personal_overview as mod

    identity = SimpleNamespace(expected_coverage=[dict(
        stream_index=2, window_fingerprint="window",
        occurrence_bindings=[dict(occurrence_id="occ", source_revision_id="rev")])])
    manifest = SimpleNamespace(sha256="gen")
    entries = [dict(derivative_id=str(i), profile="CARD", stream_index=2,
                    window_fingerprint="window", source_revision_id="rev",
                    pts=i * 100, timebase_num=1, timebase_den=90000,
                    sample_id=str(i), render_sha256=f"{i:064x}") for i in range(15)]
    monkeypatch.setattr(mod.pub, "completed_generation", lambda *a: (manifest, identity))
    monkeypatch.setattr(mod.ps, "preview_entries",
                        lambda *a, **kw: ((e["derivative_id"], e, b"jpeg") for e in reversed(entries)))
    view = SimpleNamespace(state=tmp_path, index=tmp_path, jobs=None)
    args = dict(library_id="lib", generation="gen", source_ref="occ", stream_index=2)
    pages = [mod.overview(view, ["lib"], "library_contact_sheet", dict(args, frame_offset=o))
             for o in (0, 4, 8)]
    assert [p["bundle"]["next_offset"] for p in pages] == [4, 8, None]
    frames = [f for p in pages for f in p["bundle"]["frames"]]
    assert len(frames) == 12
    assert [f["pts"] for f in frames] == sorted(f["pts"] for f in frames)
    assert all(f["timebase_den"] == 90000 for f in frames)
    assert all(len(p["images"]) == 4 and p["bundle"]["columns"] == 4 for p in pages)
    with pytest.raises(ValueError, match="LIBRARY_SCOPE_DENIED"):
        mod.overview(view, [], "library_filmstrip", args)
    with pytest.raises(ValueError, match="STALE_GENERATION"):
        mod.overview(view, ["lib"], "library_filmstrip", dict(args, generation="old"))
    with pytest.raises(ValueError, match="SOURCE_NOT_FOUND"):
        mod.overview(view, ["lib"], "library_filmstrip", dict(args, source_ref="foreign"))


def test_overview_snapshot_uses_alias_and_native_source(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from vip_fvs import personal_overview as mod

    identity = SimpleNamespace(expected_coverage=[dict(
        stream_index=0, window_fingerprint="w",
        occurrence_bindings=[dict(occurrence_id="occ", source_revision_id="rev")])])
    entry = dict(derivative_id="d", profile="CARD", stream_index=0,
                 window_fingerprint="w", source_revision_id="rev", pts=123,
                 timebase_num=1, timebase_den=1000, sample_id="s", render_sha256="a" * 64)
    monkeypatch.setattr(mod.ps, "read", lambda *a: b'{"library":"original"}')
    monkeypatch.setattr(mod.ps, "inspect", lambda root, lib: (SimpleNamespace(sha256="g"), identity, None))

    def previews(root, lib, manifest, ident, *, exporting):
        assert root == tmp_path and lib == "original" and not exporting
        yield "d", entry, b"jpeg"

    monkeypatch.setattr(mod.ps, "preview_entries", previews)
    result = mod.overview(None, ["alias"], "library_filmstrip",
                          dict(library_id="alias", generation="g", source_ref="occ", stream_index=0),
                          snapshot=tmp_path)
    assert result["bundle"]["library_id"] == "alias"
    assert result["bundle"]["layout"] == "FILMSTRIP"
    assert result["bundle"]["frames"][0]["pts"] == 123
    assert result["bundle"]["next_offset"] is None
    assert "original" not in json.dumps(result)


def test_mcp_contact_sheet_renders_single_grid():
    import io
    from PIL import Image
    from vip_fvs.personal_overview import _compose
    buf = io.BytesIO()
    Image.new("RGB", (60, 80), "red").save(buf, "JPEG")
    sheet = Image.open(io.BytesIO(_compose([buf.getvalue()] * 9, 4)))
    assert sheet.size == (4 * 256, 3 * 160)
    assert sheet.getpixel((128, 80))[0] > 200
    assert sheet.getpixel((128 + 256, 80 + 320))[0] < 50
