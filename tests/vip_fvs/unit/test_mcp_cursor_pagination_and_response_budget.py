"""Unit tests for MCP cursor pagination contracts and central response byte budgets."""
from __future__ import annotations

import json

from test_mcp_refusal_codes_and_schemas import _sample_point_candidate

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry

_UNEXPECTED_ENVELOPE = {
    "status": "ERROR",
    "error_code": "DISCOVERY_FAILED",
    "candidates": [],
}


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


def _assert_refusal_result(content, is_error: bool, expected_code: str) -> None:
    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == {"status": "ERROR", "error_code": expected_code}
    assert "candidates" not in payload


@pytest.fixture
def three_library_service(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folders = []
    for idx in range(3):
        folder = tmp_path / f"lib_{idx}"
        folder.mkdir()
        folders.append(folder)
    service = LibraryManagement(registry, jobs, tmp_path / "index", tuple(folders), client=object())
    lib_ids = [
        service.desktop("library_create", {"path": str(folder)})["library_id"]
        for folder in folders
    ]
    try:
        yield service, registry, folders, lib_ids
    finally:
        registry.close()
        jobs.close()


def test_pagination_schema_scoped_strictly_to_library_list_and_search() -> None:
    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    assert "cursor" in tools["library_list"]["properties"]
    assert "limit" in tools["library_list"]["properties"]
    assert "cursor" in tools["library_search"]["properties"]
    assert "cursor" not in tools["library_status"]["properties"]
    assert "limit" not in tools["library_status"]["properties"]

    lib_id = "lib_" + "a" * 32
    assert mcp_server._valid_arguments("library_list", {"limit": 10, "cursor": "abc"}) is True
    assert mcp_server._valid_arguments("library_list", {"limit": 0}) is False
    assert mcp_server._valid_arguments("library_list", {"limit": True}) is False
    assert mcp_server._valid_arguments("library_list", {"cursor": ""}) is False
    assert mcp_server._valid_arguments("library_list", {"cursor": "x" * 513}) is False
    assert mcp_server._valid_arguments("library_search", {"library_id": lib_id, "query": "q", "cursor": "abc"}) is True
    assert mcp_server._valid_arguments("library_search", {"library_id": lib_id, "query": "q", "cursor": ""}) is False
    assert mcp_server._valid_arguments("library_status", {"library_id": lib_id, "cursor": "abc"}) is False
    assert mcp_server._valid_arguments("library_status", {"library_id": lib_id, "limit": 10}) is False


def test_central_response_byte_budget_boundaries_and_invalid_caps() -> None:
    small_payload = {"status": "OK", "items": ["a", "b"]}
    ok_content, ok_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=4096,
    )
    assert ok_err is False
    exact_size = mcp_server._serialized_envelope_bytes(ok_content)

    boundary_content, boundary_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=exact_size,
    )
    assert boundary_err is False
    assert json.loads(boundary_content[0].text) == small_payload

    over_content, over_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=exact_size - 1,
    )
    _assert_refusal_result(over_content, over_err, "MCP_RESPONSE_BUDGET_EXCEEDED")

    err_over, err_flag = mcp_server._serialize_handler_payload(
        {"status": "ERROR", "error_code": "SOME_ERROR", "detail": "x" * 500},
        max_serialized_response_bytes=128,
    )
    _assert_refusal_result(err_over, err_flag, "MCP_RESPONSE_BUDGET_EXCEEDED")

    for bad_cap in (0, -1, True, False, None, "1024"):
        bad_content, bad_flag = mcp_server._serialize_handler_payload(
            small_payload, max_serialized_response_bytes=bad_cap,
        )
        assert bad_flag is True
        assert json.loads(bad_content[0].text) == _UNEXPECTED_ENVELOPE
        with pytest.raises(ValueError, match="INVALID_MAX_SERIALIZED_RESPONSE_BYTES"):
            mcp_server._make_server({}, max_serialized_response_bytes=bad_cap)


def test_central_max_serialized_response_bytes_enforced_across_all_mcp_tools() -> None:
    big = "z" * 400
    handlers = {
        "library_list": lambda **_kw: {"status": "OK", "libraries": [{"library_id": "lib_1", "name": big}]},
        "library_status": lambda **_kw: {"status": "OK", "library_id": "lib_1", "note": big},
        "library_search": lambda **_kw: {"status": "OK", "hits": [{"note": big}]},
        "search": lambda **_kw: {"status": "OK", "candidates": [{"note": big}]},
        "candidate_detail": lambda **_kw: {"status": "OK", "detail": big},
        "inspect_visual_evidence": lambda **_kw: {
            "status": "OK",
            "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 4096}, "note": big},
            "images": [{"data_base64": "AAAA", "mime_type": "image/png"}],
        },
    }
    server = mcp_server._make_server(handlers, max_serialized_response_bytes=200)
    lib_id = "lib_" + "a" * 32
    cases = (
        ("library_list", {}, "MCP_RESPONSE_BUDGET_EXCEEDED"),
        ("library_status", {"library_id": lib_id}, "MCP_RESPONSE_BUDGET_EXCEEDED"),
        ("library_search", {"library_id": lib_id, "query": "q"}, "MCP_RESPONSE_BUDGET_EXCEEDED"),
        ("search", {"query": "q"}, "MCP_RESPONSE_BUDGET_EXCEEDED"),
        ("candidate_detail", {"candidate_ref": "c1"}, "MCP_RESPONSE_BUDGET_EXCEEDED"),
        ("inspect_visual_evidence", {"candidates": [_sample_point_candidate()]}, "VISUAL_RAG_BUDGET_EXCEEDED"),
    )
    for tool_name, tool_args, expected_code in cases:
        res = _call_server_tool(server, tool_name, tool_args)
        assert res.is_error is True
        body = json.loads(res.content[0].text)
        assert body["status"] == "ERROR"
        assert body["error_code"] == expected_code


def test_library_list_cursor_pagination_and_status_non_pagination(three_library_service) -> None:
    service, _registry, _folders, lib_ids = three_library_service
    server = mcp_server._make_server(service.mcp_handlers(frozenset(lib_ids), client_id="client-a"))

    page1 = json.loads(_call_server_tool(server, "library_list", {"limit": 2}).content[0].text)
    assert page1["status"] == "OK"
    assert page1["total"] == 3
    assert page1["has_more"] is True
    assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]
    assert len(page1["libraries"]) == 2
    assert all(lid not in page1["next_cursor"] for lid in lib_ids)

    page2 = json.loads(
        _call_server_tool(server, "library_list", {"limit": 2, "cursor": page1["next_cursor"]}).content[0].text,
    )
    assert page2["status"] == "OK"
    assert page2["total"] == 3
    assert page2["has_more"] is False
    assert page2["next_cursor"] is None
    assert len(page2["libraries"]) == 1
    assert [item["library_id"] for item in page1["libraries"] + page2["libraries"]] == sorted(lib_ids)

    status_payload = json.loads(
        _call_server_tool(server, "library_status", {"library_id": lib_ids[0]}).content[0].text,
    )
    assert "next_cursor" not in status_payload
    assert "has_more" not in status_payload


def test_library_list_cursor_rejects_malformed_mismatched_and_stale(three_library_service) -> None:
    service, registry, folders, lib_ids = three_library_service
    server = mcp_server._make_server(service.mcp_handlers(frozenset(lib_ids), client_id="client-a"))
    page1 = json.loads(_call_server_tool(server, "library_list", {"limit": 2}).content[0].text)
    cursor = page1["next_cursor"]

    malformed = _call_server_tool(server, "library_list", {"cursor": "not-valid-base64!!!"})
    _assert_refusal_result(malformed.content, malformed.is_error, "LIBRARY_CURSOR_INVALID")

    other_client_server = mcp_server._make_server(
        service.mcp_handlers(frozenset(lib_ids), client_id="client-b"),
    )
    client_mismatch = _call_server_tool(other_client_server, "library_list", {"cursor": cursor})
    _assert_refusal_result(client_mismatch.content, client_mismatch.is_error, "LIBRARY_CURSOR_MISMATCH")

    shrunk_scope_server = mcp_server._make_server(
        service.mcp_handlers(frozenset(lib_ids[:2]), client_id="client-a"),
    )
    scope_mismatch = _call_server_tool(shrunk_scope_server, "library_list", {"cursor": cursor})
    _assert_refusal_result(scope_mismatch.content, scope_mismatch.is_error, "LIBRARY_CURSOR_MISMATCH")

    registry.update_metadata(lib_ids[0], name="renamed-lib", root_path=str(folders[0]))
    stale = _call_server_tool(server, "library_list", {"cursor": cursor})
    _assert_refusal_result(stale.content, stale.is_error, "LIBRARY_CURSOR_STALE")
