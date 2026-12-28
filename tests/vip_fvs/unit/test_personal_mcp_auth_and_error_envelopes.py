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
