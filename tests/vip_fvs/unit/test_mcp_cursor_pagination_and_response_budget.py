"""Unit tests for MCP cursor pagination contracts and central response byte budgets."""
from __future__ import annotations

import json

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
from test_mcp_refusal_codes_and_schemas import _sample_point_candidate

from vip_fvs import mcp_server, personal_delivery
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_mcp_cursor import (
    CursorContext,
    encode_cursor,
    library_list_generation,
)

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


def test_collection_list_and_library_folders_pagination_schema_and_single_item_exclusion() -> None:
    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    for paged_tool in ("library_list", "collection_list", "library_folders"):
        props = tools[paged_tool]["properties"]
        assert set(props) == {"limit", "cursor"}
        assert props["limit"] == {"type": "integer", "minimum": 1, "maximum": 100}
        assert props["cursor"] == {"type": "string", "minLength": 1, "maxLength": 512}
        assert mcp_server._valid_arguments(paged_tool, {}) is True
        assert mcp_server._valid_arguments(paged_tool, {"limit": 50, "cursor": "abc"}) is True
        assert mcp_server._valid_arguments(paged_tool, {"limit": 0}) is False
        assert mcp_server._valid_arguments(paged_tool, {"limit": 101}) is False
        assert mcp_server._valid_arguments(paged_tool, {"offset": 0}) is False

    assert "offset" not in mcp_server._ARGUMENT_VALIDATORS

    for single_item_tool in (
        "library_status",
        "collection_detail",
        "library_register",
        "library_index",
        "library_cancel",
        "library_retry",
    ):
        props = tools[single_item_tool]["properties"]
        assert "cursor" not in props
        assert "limit" not in props


def _raise_cursor_error(code: str):
    def _handler(**_kw):
        raise ValueError(code)

    return _handler


def test_collection_list_and_library_folders_transport_errors_and_budget() -> None:
    big = "f" * 400
    handlers = {
        "collection_list": lambda **_kw: {"status": "OK", "collections": [{"title": big}], "total": 1, "has_more": False, "next_cursor": None},
        "library_folders": lambda **_kw: {"status": "OK", "folders": [big], "total": 1, "has_more": False, "next_cursor": None},
    }
    server = mcp_server._make_server(handlers, max_serialized_response_bytes=160)

    offset_res = _call_server_tool(server, "collection_list", {"offset": 0})
    _assert_refusal_result(offset_res.content, offset_res.is_error, "MCP_ARGUMENTS_INVALID")

    for tool_name in ("collection_list", "library_folders"):
        budget_res = _call_server_tool(server, tool_name, {})
        _assert_refusal_result(budget_res.content, budget_res.is_error, "MCP_RESPONSE_BUDGET_EXCEEDED")

    error_cases = (
        ("collection_list", "LIBRARY_CURSOR_INVALID"),
        ("collection_list", "LIBRARY_CURSOR_MISMATCH"),
        ("collection_list", "LIBRARY_CURSOR_STALE"),
        ("library_folders", "LIBRARY_CURSOR_INVALID"),
        ("library_folders", "LIBRARY_CURSOR_MISMATCH"),
        ("library_folders", "LIBRARY_CURSOR_STALE"),
    )
    for tool_name, code in error_cases:
        content, is_err = mcp_server._invoke_handler(_raise_cursor_error(code), {}, tool_name=tool_name)
        _assert_refusal_result(content, is_err, code)


_INVALID_REVIEW_REFS = (
    "short",
    "g" * 32,
    "A" * 32,
    "a" * 31 + "-",
    "a" * 31 + " ",
    "a" * 31 + "\n",
)
_INVALID_ALIGNED_SCHEMA_CASES = (
    ("library_register", {"folder": ""}),
    ("library_register", {"folder": "../escape"}),
    ("library_register", {"folder": "a" * 65}),
    ("collection_save", {"title": "", "english_query": "q", "library_ids": ["lib1"], "reviewed_refs": ["a" * 32]}),
    ("collection_save", {"title": "t" * 101, "english_query": "q", "library_ids": ["lib1"], "reviewed_refs": ["a" * 32]}),
    ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["lib1", "lib1"], "reviewed_refs": ["a" * 32]}),
    ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["x" * 257], "reviewed_refs": ["a" * 32]}),
    ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["lib1"], "reviewed_refs": ["a" * 32, "a" * 32]}),
    *(
        ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["lib1"], "reviewed_refs": [bad_ref]})
        for bad_ref in _INVALID_REVIEW_REFS
    ),
    ("library_shortlist", {"library_ids": ["lib1", "lib1"], "english_query": "q"}),
    ("library_shortlist", {"library_ids": ["x" * 257], "english_query": "q"}),
    ("library_shortlist", {"library_ids": ["lib1"], "english_query": "q", "reviewed_refs": ["b" * 32, "b" * 32]}),
    *(
        ("library_shortlist", {"library_ids": ["lib1"], "english_query": "q", "reviewed_refs": [bad_ref]})
        for bad_ref in _INVALID_REVIEW_REFS
    ),
    *(
        ("library_shortlist", {"library_ids": ["lib1"], "english_query": "q", "similar_to": bad_ref})
        for bad_ref in _INVALID_REVIEW_REFS
    ),
)


def _assert_schema_dict_strict(node: dict[str, object]) -> None:
    assert not ({"anyOf", "oneOf", "allOf"} & set(node))
    assert not isinstance(node.get("type"), list)
    if node.get("type") == "object":
        assert node.get("additionalProperties") is False
        assert isinstance(node.get("properties"), dict)


def _forbid_storage_open(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(*_args, **_kwargs):
        raise AssertionError("empty-scope library_list must not open storage on disk")

    monkeypatch.setattr("vip_fvs.personal_library_registry.PersonalLibraryRegistry", _fail)
    monkeypatch.setattr(personal_delivery, "JobStore", _fail)


def test_empty_scope_library_list_returns_paginated_envelope_without_disk_io(
    tmp_path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_storage_open(monkeypatch)
    policy = PersonalMcpSessionPolicy(session_id="sess-empty")
    state = tmp_path / "unused_state"
    expected = {
        "status": "OK",
        "libraries": [],
        "next_cursor": None,
        "has_more": False,
        "total": 0,
    }
    for args in ({}, {"limit": 10}):
        result = personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_list", args, session_policy=policy,
        )
        assert result == expected
    assert not state.exists()


@pytest.mark.parametrize(
    ("args", "expected_code"),
    [
        ({"limit": 0}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"limit": 101}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"limit": True}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"limit": "10"}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"limit": None}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"offset": 0}, "BRIDGE_ARGUMENTS_INVALID"),
        ({"cursor": "not-valid-base64!!!"}, "LIBRARY_CURSOR_INVALID"),
        ({"cursor": ""}, "LIBRARY_CURSOR_INVALID"),
    ],
)
def test_empty_scope_library_list_rejects_invalid_args_and_malformed_cursors(
    tmp_path, monkeypatch: pytest.MonkeyPatch, args: dict[str, object], expected_code: str,
) -> None:
    _forbid_storage_open(monkeypatch)
    policy = PersonalMcpSessionPolicy(session_id="sess-empty")
    state = tmp_path / "unused_state"
    result = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", args, session_policy=policy,
    )
    assert result == {"status": "ERROR", "error_code": expected_code, "libraries": []}
    assert not state.exists()


def test_empty_scope_library_list_rejects_foreign_scope_and_stale_cursors(
    tmp_path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _forbid_storage_open(monkeypatch)
    policy = PersonalMcpSessionPolicy(session_id="sess-empty")
    state = tmp_path / "unused_state"
    empty_gen = library_list_generation([])
    empty_ctx = CursorContext(operation="library_list", client_id="sess-empty", scope=())
    foreign_scope_ctx = CursorContext(operation="library_list", client_id="sess-empty", scope=("lib_a",))
    foreign_client_ctx = CursorContext(operation="library_list", client_id="sess-other", scope=())
    non_empty_gen = library_list_generation([{"library_id": "lib_a", "name": "Lib A"}])

    cases = (
        (encode_cursor(foreign_scope_ctx, empty_gen, 0), "LIBRARY_CURSOR_MISMATCH"),
        (encode_cursor(foreign_client_ctx, empty_gen, 0), "LIBRARY_CURSOR_MISMATCH"),
        (encode_cursor(empty_ctx, empty_gen, 1), "LIBRARY_CURSOR_STALE"),
        (encode_cursor(empty_ctx, non_empty_gen, 0), "LIBRARY_CURSOR_STALE"),
    )
    for cursor, expected_code in cases:
        result = personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_list", {"cursor": cursor}, session_policy=policy,
        )
        assert result == {"status": "ERROR", "error_code": expected_code, "libraries": []}
    assert not state.exists()


def _child_schema_nodes(node: object) -> tuple[object, ...]:
    if isinstance(node, list):
        return tuple(node)
    if isinstance(node, dict):
        return tuple(node.values())
    return ()


def _assert_strict_schema_tree(node: object) -> None:
    if isinstance(node, dict):
        _assert_schema_dict_strict(node)
    for child in _child_schema_nodes(node):
        _assert_strict_schema_tree(child)


def test_all_27_tool_schemas_strict_and_synchronized() -> None:
    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    assert len(tools) == 27
    for schema in tools.values():
        _assert_strict_schema_tree(schema)

    assert tools["library_register"]["properties"]["folder"] == {
        "type": "string", "minLength": 1, "maxLength": 64, "pattern": "^[A-Za-z0-9_-]{1,64}$",
    }
    assert tools["collection_save"]["properties"]["title"] == {
        "type": "string", "minLength": 1, "maxLength": 100,
    }
    expected_ref = {
        "type": "string",
        "minLength": 32,
        "maxLength": 32,
        "pattern": "^[0-9a-f]{32}$",
    }
    expected_refs = {
        "type": "array",
        "items": expected_ref,
        "minItems": 1,
        "maxItems": 100,
        "uniqueItems": True,
    }
    expected_ids = {
        "type": "array",
        "items": {"type": "string", "minLength": 1, "maxLength": 256},
        "minItems": 1,
        "maxItems": 8,
        "uniqueItems": True,
    }
    for name in ("collection_save", "library_shortlist"):
        assert tools[name]["properties"]["reviewed_refs"] == expected_refs
        assert tools[name]["properties"]["library_ids"] == expected_ids
    assert tools["library_shortlist"]["properties"]["similar_to"] == expected_ref


def test_aligned_schemas_accept_hex_review_references() -> None:
    import jsonschema

    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    valid_ref = "0123456789abcdef" * 2
    valid_cases = (
        ("collection_save", {"title": "ok", "english_query": "q", "library_ids": ["lib1"], "reviewed_refs": [valid_ref]}),
        ("library_shortlist", {"library_ids": ["lib1"], "english_query": "q", "reviewed_refs": [valid_ref]}),
        ("library_shortlist", {"library_ids": ["lib1"], "english_query": "q", "similar_to": valid_ref}),
    )
    for tool_name, valid_args in valid_cases:
        jsonschema.validate(instance=valid_args, schema=tools[tool_name])
        assert mcp_server._valid_arguments(tool_name, valid_args) is True


def test_aligned_tool_schemas_reject_same_invalid_inputs_as_validators() -> None:
    import jsonschema

    tools = {tool.name: tool.inputSchema for tool in mcp_server._TOOLS}
    for tool_name, bad_args in _INVALID_ALIGNED_SCHEMA_CASES:
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_args, schema=tools[tool_name])
        assert mcp_server._valid_arguments(tool_name, bad_args) is False


def test_index_recovery_guidance_distinguishes_unverified_results_from_no_matches():
    tools = {tool.name: tool.description for tool in mcp_server._TOOLS}
    assert "LIBRARY_INDEX_VERIFICATION_FAILED" in tools["library_search"]
    assert "library_status" in tools["library_search"]
    assert "INVALID" in tools["library_status"]
    assert "Rebuild index" in tools["library_status"]
