"""Unit tests for PersonalMcpAdapter, typed domain refusals, and error envelopes."""
from __future__ import annotations

import json
from pathlib import Path

import anyio
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import mcp_server
from vip_fvs import personal_delivery
from vip_fvs import personal_library_management as management_module
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_mcp_adapter import (
    PERSONAL_MCP_ERROR_CODES,
    PERSONAL_MCP_OPERATIONS,
    PersonalMcpAdapter,
    PersonalMcpErrorCode,
    PersonalMcpRefusalError,
    assert_personal_mcp_error_envelope,
    authorized_library_ids,
    build_personal_mcp_error_envelope,
    is_library_authorized,
    is_valid_personal_mcp_error_envelope,
)
from vip_fvs.personal_model_client import (
    PersonalModelExecutionError,
    PersonalModelReleaseMismatch,
)

_NON_PERSONAL_UNEXPECTED = {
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


def _invoke_raising(exc: Exception, *, tool_name: str | None):
    def _handler(**_kwargs):
        raise exc

    return mcp_server._invoke_handler(_handler, {}, tool_name=tool_name)


def _assert_error_payload(
    content,
    is_error: bool,
    expected: dict[str, object],
    *,
    forbidden_tokens: tuple[str, ...] = (),
) -> None:
    assert is_error is True
    raw = content[0].text
    assert json.loads(raw) == expected
    for token in forbidden_tokens:
        assert token not in raw


def _create_registered_delivery_library(state: Path, folder: Path) -> str:
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=folder, desktop=True,
        )
        return service.desktop("library_create", {"path": str(folder)})["library_id"]
    finally:
        jobs.close()
        registry.close()


def _setup_adapter_fixture(tmp_path: Path, *, client: object = None):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "lib_folder"
    folder.mkdir()
    lib_id = _create_registered_delivery_library(state, folder)
    adapter = PersonalMcpAdapter(state, client=client, allowed=folder)
    server = mcp_server._make_server(adapter.handlers())
    return state, lib_id, adapter, server


def test_personal_mcp_refusal_error_enum_and_envelope_schemas() -> None:
    expected_codes = {
        "LIBRARY_SCOPE_DENIED",
        "LIBRARY_NOT_FOUND",
        "LIBRARY_UNPUBLISHED",
        "LIBRARY_MODEL_UNAVAILABLE",
        "LIBRARY_QUERY_INVALID",
        "LIBRARY_QUERY_TOO_LONG",
        "LIBRARY_CLIENT_PROFILE_MISMATCH",
        "LIBRARY_INDEX_PROFILE_MISMATCH",
        "BRIDGE_ARGUMENTS_INVALID",
    }
    assert PERSONAL_MCP_ERROR_CODES == expected_codes
    assert personal_delivery._PERSONAL_MCP_ERROR_CODES == expected_codes
    with pytest.raises(TypeError, match="PERSONAL_MCP_ERROR_CODE_REQUIRED"):
        PersonalMcpRefusalError("LIBRARY_SCOPE_DENIED")  # type: ignore[arg-type]

    for code in PersonalMcpErrorCode:
        search_env = build_personal_mcp_error_envelope("library_search", code)
        list_env = build_personal_mcp_error_envelope("library_list", code)
        status_env = build_personal_mcp_error_envelope("library_status", code)
        assert search_env == {"status": "ERROR", "error_code": code.value, "hits": []}
        assert list_env == {"status": "ERROR", "error_code": code.value}
        assert status_env == {"status": "ERROR", "error_code": code.value}
        assert assert_personal_mcp_error_envelope("library_search", search_env) == search_env
        assert assert_personal_mcp_error_envelope("library_list", list_env) == list_env
        assert assert_personal_mcp_error_envelope("library_status", status_env) == status_env

    assert build_personal_mcp_error_envelope("library_search", "UNMAPPED_INTERNAL") == {
        "status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": [],
    }
    assert build_personal_mcp_error_envelope("library_status", "UNMAPPED_INTERNAL") == {
        "status": "ERROR", "error_code": "DISCOVERY_FAILED",
    }
    assert is_valid_personal_mcp_error_envelope(
        "library_search", {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "candidates": []},
    ) is False
    assert is_valid_personal_mcp_error_envelope(
        "library_status", {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []},
    ) is False


def test_mcp_server_recognizes_typed_refusal_and_rejects_malformed_personal_envelopes() -> None:
    content, is_err = _invoke_raising(
        PersonalMcpRefusalError(PersonalMcpErrorCode.LIBRARY_UNPUBLISHED),
        tool_name="library_search",
    )
    _assert_error_payload(
        content, is_err, {"status": "ERROR", "error_code": "LIBRARY_UNPUBLISHED", "hits": []},
    )

    for bad_tool in ("search", None):
        bad_content, bad_err = _invoke_raising(
            PersonalMcpRefusalError(PersonalMcpErrorCode.LIBRARY_SCOPE_DENIED),
            tool_name=bad_tool,
        )
        _assert_error_payload(bad_content, bad_err, _NON_PERSONAL_UNEXPECTED)

    bad_search = {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "candidates": []}
    s_content, s_err = mcp_server._invoke_handler(
        lambda **_kw: bad_search, {}, tool_name="library_search",
    )
    _assert_error_payload(
        s_content, s_err, {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []},
    )

    bad_status = {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "hits": []}
    st_content, st_err = mcp_server._invoke_handler(
        lambda **_kw: bad_status, {}, tool_name="library_status",
    )
    _assert_error_payload(
        st_content, st_err, {"status": "ERROR", "error_code": "DISCOVERY_FAILED"},
    )


def _setup_offline_and_outside_libraries(tmp_path: Path):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    allowed_dir = tmp_path / "allowed_lib"
    allowed_dir.mkdir()
    outside_dir = tmp_path / "outside_lib"
    outside_dir.mkdir()

    allowed_id = _create_registered_delivery_library(state, allowed_dir)
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        outside_id = registry.create("outside_lib", str(outside_dir)).library_id
        # Move authorized folder to simulate an unplugged/offline drive.
        allowed_dir.rename(tmp_path / "allowed_lib_offline")
        desktop_service = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=allowed_dir, desktop=True,
        )
        desktop_list = desktop_service.desktop("library_list", {})
        assert authorized_library_ids(registry, allowed_dir) == [allowed_id]
        assert is_library_authorized(registry.get(allowed_id), allowed_dir) is True
        assert is_library_authorized(registry.get(outside_id), allowed_dir) is False
        assert desktop_service.restore(registry.get(allowed_id)) is False
    finally:
        jobs.close()
        registry.close()
    return state, allowed_dir, allowed_id, outside_id, desktop_list


def test_personal_mcp_adapter_offline_visibility_and_allowed_scope_agreement(tmp_path) -> None:
    state, allowed_dir, allowed_id, outside_id, desktop_list = (
        _setup_offline_and_outside_libraries(tmp_path)
    )
    adapter = PersonalMcpAdapter(state, client=None, allowed=allowed_dir)
    server = mcp_server._make_server(adapter.handlers())
    assert set(adapter.handlers()) == PERSONAL_MCP_OPERATIONS == mcp_server._PERSONAL_LIBRARY_TOOLS

    list_res = _call_server_tool(server, "library_list", {})
    assert list_res.is_error is False
    assert json.loads(list_res.content[0].text) == desktop_list
    assert json.loads(list_res.content[0].text)["libraries"] == [
        {"library_id": allowed_id, "name": "allowed_lib"},
    ]

    status_res = _call_server_tool(server, "library_status", {"library_id": allowed_id})
    assert status_res.is_error is False
    status_payload = json.loads(status_res.content[0].text)
    assert status_payload["status"] == "OK"
    assert status_payload["library_id"] == allowed_id
    assert status_payload["availability"] == "OFFLINE"
    assert status_payload["coverage"] == "UNPUBLISHED"
    assert status_payload["can_index"] is False

    denied_status = _call_server_tool(server, "library_status", {"library_id": outside_id})
    _assert_error_payload(
        denied_status.content,
        denied_status.is_error,
        {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"},
    )
    denied_search = _call_server_tool(
        server, "library_search", {"library_id": outside_id, "query": "sunset"},
    )
    _assert_error_payload(
        denied_search.content,
        denied_search.is_error,
        {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "hits": []},
    )


def test_personal_mcp_adapter_unpublished_and_corrupt_search_translation(tmp_path) -> None:
    state, lib_id, adapter, server = _setup_adapter_fixture(tmp_path, client=object())

    # Verified missing `current` pointer -> LIBRARY_UNPUBLISHED with hits: [] and no candidates.
    with pytest.raises(PersonalMcpRefusalError) as exc_info:
        adapter.call_operation("library_search", {"library_id": lib_id, "query": "sunset"})
    assert exc_info.value.code is PersonalMcpErrorCode.LIBRARY_UNPUBLISHED

    res = _call_server_tool(server, "library_search", {"library_id": lib_id, "query": "sunset"})
    _assert_error_payload(
        res.content, res.is_error,
        {"status": "ERROR", "error_code": "LIBRARY_UNPUBLISHED", "hits": []},
    )

    # Present `current` pointer pointing to a missing generation record -> fail closed DISCOVERY_FAILED.
    current_path = state / "index" / lib_id / "current"
    current_path.parent.mkdir(parents=True, exist_ok=True)
    current_path.write_text("a" * 64, encoding="ascii")

    corrupt_res = _call_server_tool(
        server, "library_search", {"library_id": lib_id, "query": "sunset"},
    )
    _assert_error_payload(
        corrupt_res.content,
        corrupt_res.is_error,
        {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []},
        forbidden_tokens=(str(tmp_path), "current"),
    )


@pytest.mark.parametrize(
    "exc",
    [
        PersonalModelExecutionError("SHARED_OWNER_UNAVAILABLE"),
        PersonalModelExecutionError("CLIENT_CLOSED"),
        PersonalModelReleaseMismatch("RELEASE_MISMATCH"),
    ],
)
def test_personal_mcp_adapter_model_owner_failures_translate_to_model_unavailable(
    tmp_path, monkeypatch, exc: Exception,
) -> None:
    _state, lib_id, adapter, server = _setup_adapter_fixture(tmp_path, client=object())

    def failing_search(*_args, **_kwargs):
        raise exc

    monkeypatch.setattr(management_module, "search", failing_search)

    with pytest.raises(PersonalMcpRefusalError) as exc_info:
        adapter.call_operation("library_search", {"library_id": lib_id, "query": "sunset"})
    assert exc_info.value.code is PersonalMcpErrorCode.LIBRARY_MODEL_UNAVAILABLE

    res = _call_server_tool(server, "library_search", {"library_id": lib_id, "query": "sunset"})
    _assert_error_payload(
        res.content, res.is_error,
        {"status": "ERROR", "error_code": "LIBRARY_MODEL_UNAVAILABLE", "hits": []},
    )


def test_personal_mcp_adapter_unmapped_errors_fail_closed_without_leaking_paths(
    tmp_path, monkeypatch,
) -> None:
    _state, lib_id, _adapter, server = _setup_adapter_fixture(tmp_path, client=object())

    def crashing_search(*_args, **_kwargs):
        raise OSError(f"cannot read {tmp_path}/private/secret.db")

    monkeypatch.setattr(management_module, "search", crashing_search)

    res = _call_server_tool(server, "library_search", {"library_id": lib_id, "query": "sunset"})
    _assert_error_payload(
        res.content,
        res.is_error,
        {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []},
        forbidden_tokens=(str(tmp_path), "private", "secret.db"),
    )
