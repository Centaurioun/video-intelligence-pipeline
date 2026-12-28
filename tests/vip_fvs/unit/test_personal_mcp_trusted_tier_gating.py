"""Synthetic unit and protocol tests for trusted-tier gating on personal MCP tools."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server, personal_delivery, personal_management
from vip_fvs._personal_mcp_session import PersonalMcpSessionPolicy

_PR597_MANAGEMENT_TOOLS = (
    "library_folders",
    "library_register",
    "library_index",
    "library_cancel",
    "library_retry",
)
_PR597_COLLECTION_TOOLS = (
    "collection_list",
    "collection_detail",
    "collection_save",
)
_PR597_TOOLS = _PR597_MANAGEMENT_TOOLS + _PR597_COLLECTION_TOOLS
_ALL_PERSONAL_TOOLS = (
    "library_list",
    "library_status",
    "library_search",
    "library_inspect_frame",
    "library_open_moment",
    "library_shortlist",
    *_PR597_TOOLS,
)
_GOVERNED_MANAGEMENT_AND_COLLECTION_CODES = (
    "LIBRARY_OFFLINE",
    "LIBRARY_BUSY",
    "LIBRARY_RETRY_DENIED",
    "LIBRARY_OPERATION_REFUSED",
    "STALE_JOB",
    "STALE_REVIEW",
    "COLLECTION_ACCESS_DENIED",
    "COLLECTION_NOT_FOUND",
    "COLLECTION_NAME_IN_USE",
    "COLLECTION_UNAVAILABLE",
)


def _call_tool(server: Any, name: str, arguments: dict[str, Any] | None = None) -> Any:
    async def _run() -> Any:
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


def _sample_args(tool_name: str, lib_id: str) -> dict[str, Any]:
    return {
        "library_folders": {},
        "library_register": {"folder": "studio"},
        "library_index": {"library_id": lib_id},
        "library_cancel": {"library_id": lib_id, "job_id": "job-1"},
        "library_retry": {"library_id": lib_id, "job_id": "job-1"},
        "collection_list": {},
        "collection_detail": {"collection_id": "col-1"},
        "collection_save": {
            "title": "Practice",
            "english_query": "ballet dancers",
            "library_ids": [lib_id],
            "reviewed_refs": ["a" * 32],
        },
        "library_shortlist": {
            "library_ids": [lib_id],
            "english_query": "ballet dancers",
        },
    }[tool_name]


def _write_management_config(tmp_path: Path) -> Path:
    media = tmp_path / "media"
    media.mkdir()
    stat = media.stat()
    config = tmp_path / "management.json"
    config.write_text(json.dumps({
        "folders": {
            "studio": {
                "path": str(media),
                "device": stat.st_dev,
                "inode": stat.st_ino,
                "register": True,
                "index": True,
            },
        },
        "collection_read": True,
        "collection_write": True,
    }))
    config.chmod(0o600)
    return config


def test_all_14_personal_tools_registered_in_personal_library_tools() -> None:
    assert frozenset(_ALL_PERSONAL_TOOLS) == mcp_server._PERSONAL_LIBRARY_TOOLS


@pytest.mark.parametrize(
    "policy",
    [
        PersonalMcpSessionPolicy("sess-default-restricted"),
        PersonalMcpSessionPolicy("sess-restricted-all", client_tier="RESTRICTED", allow_all_registered=True),
        PersonalMcpSessionPolicy("sess-cloud-all", client_tier="CLOUD", allow_all_registered=True),
        PersonalMcpSessionPolicy(
            "sess-trusted-scoped",
            client_tier="TRUSTED_LOCAL",
            allowed_library_ids=frozenset({"lib-a"}),
        ),
        None,
    ],
)
def test_attach_management_skips_non_trusted_or_scoped_policies(
    tmp_path: Path, policy: object,
) -> None:
    config = _write_management_config(tmp_path)
    service = SimpleNamespace(state=tmp_path / "state", allowed=None)
    handlers: dict[str, Any] = {"library_search": lambda **_kw: {"status": "OK"}}

    personal_management.attach_management(handlers, service, policy, config)
    assert set(handlers) == {"library_search"}


def test_attach_management_attaches_handlers_only_for_trusted_local_full_workspace(
    tmp_path: Path,
) -> None:
    config = _write_management_config(tmp_path)
    service = SimpleNamespace(state=tmp_path / "state", allowed=None)
    handlers: dict[str, Any] = {"library_search": lambda **_kw: {"status": "OK"}}
    policy = PersonalMcpSessionPolicy(
        "sess-trusted-local",
        client_tier="TRUSTED_LOCAL",
        allow_all_registered=True,
    )

    personal_management.attach_management(handlers, service, policy, config)
    assert set(handlers) == {"library_search", *_PR597_TOOLS}


@pytest.mark.parametrize(
    "tool_name,expected_code",
    [
        *((name, "LIBRARY_SCOPE_DENIED") for name in _PR597_MANAGEMENT_TOOLS),
        *((name, "COLLECTION_ACCESS_DENIED") for name in _PR597_COLLECTION_TOOLS),
    ],
)
def test_restricted_session_denied_for_all_pr597_tools_via_mcp_protocol(
    tool_name: str, expected_code: str,
) -> None:
    called: list[str] = []
    policy = PersonalMcpSessionPolicy(
        "sess-restricted",
        client_tier="RESTRICTED",
        allow_all_registered=True,
    )
    server = mcp_server._make_server(
        {tool_name: lambda **_kw: called.append(tool_name) or {"status": "OK"}},
        session_policy=policy,
    )

    result = _call_tool(server, tool_name, _sample_args(tool_name, "lib-a"))
    assert result.is_error is True
    assert json.loads(result.content[0].text) == {"status": "ERROR", "error_code": expected_code}
    assert called == []


@pytest.mark.parametrize("tool_name", _PR597_TOOLS)
def test_trusted_local_scoped_session_cannot_invoke_pr597_tools(tool_name: str) -> None:
    policy = PersonalMcpSessionPolicy(
        "sess-trusted-scoped",
        client_tier="TRUSTED_LOCAL",
        allowed_library_ids=frozenset({"lib-a"}),
    )
    expected = "LIBRARY_SCOPE_DENIED" if tool_name in _PR597_MANAGEMENT_TOOLS else "COLLECTION_ACCESS_DENIED"
    denied = mcp_server._enforce_server_session_policy(
        policy, tool_name, _sample_args(tool_name, "lib-a"),
    )
    assert denied == {"status": "ERROR", "error_code": expected}


@pytest.mark.parametrize("tool_name", _PR597_TOOLS)
def test_trusted_local_full_workspace_session_permits_pr597_tools(tool_name: str) -> None:
    called: list[str] = []
    policy = PersonalMcpSessionPolicy(
        "sess-trusted-local",
        client_tier="TRUSTED_LOCAL",
        allow_all_registered=True,
    )
    server = mcp_server._make_server(
        {tool_name: lambda **_kw: called.append(tool_name) or {"status": "OK"}},
        session_policy=policy,
    )

    result = _call_tool(server, tool_name, _sample_args(tool_name, "lib-a"))
    assert result.is_error is False
    assert json.loads(result.content[0].text) == {"status": "OK"}
    assert called == [tool_name]


@pytest.mark.parametrize("tool_name", ("library_shortlist", "collection_save"))
def test_multi_library_target_enforcement_rejects_any_unauthorized_library_id(
    tool_name: str,
) -> None:
    called: list[str] = []
    policy = PersonalMcpSessionPolicy(
        "sess-scoped",
        client_tier="RESTRICTED",
        allowed_library_ids=frozenset({"lib-allowed"}),
    )
    server = mcp_server._make_server(
        {tool_name: lambda **_kw: called.append(tool_name) or {"status": "OK"}},
        session_policy=policy,
    )
    args = _sample_args(tool_name, "lib-allowed")
    args["library_ids"] = ["lib-allowed", "lib-denied"]

    result = _call_tool(server, tool_name, args)
    assert result.is_error is True
    assert json.loads(result.content[0].text) == {
        "status": "ERROR",
        "error_code": "LIBRARY_UNAUTHORIZED",
    }
    assert called == []


@pytest.mark.parametrize("tool_name", ("library_index", "library_cancel", "library_retry"))
def test_management_single_library_target_enforcement_rejects_unauthorized_id(
    tool_name: str,
) -> None:
    called: list[str] = []
    policy = PersonalMcpSessionPolicy(
        "sess-scoped",
        client_tier="TRUSTED_LOCAL",
        allowed_library_ids=frozenset({"lib-allowed"}),
    )
    server = mcp_server._make_server(
        {tool_name: lambda **_kw: called.append(tool_name) or {"status": "OK"}},
        session_policy=policy,
    )

    result = _call_tool(server, tool_name, _sample_args(tool_name, "lib-denied"))
    assert result.is_error is True
    assert json.loads(result.content[0].text) == {
        "status": "ERROR",
        "error_code": "LIBRARY_UNAUTHORIZED",
    }
    assert called == []


def test_launcher_session_policy_grants_trusted_local_only_for_full_workspace(tmp_path: Path) -> None:
    trusted = personal_delivery._launcher_session_policy(tmp_path, {"allow_mcp_frame_disclosure": True})
    assert trusted.client_tier == "TRUSTED_LOCAL"
    assert trusted.allow_all_registered is True
    assert trusted.allow_frame_bytes is True

    restricted = personal_delivery._launcher_session_policy(None, {"allow_mcp_frame_disclosure": False})
    assert restricted.client_tier == "RESTRICTED"
    assert restricted.allow_all_registered is False
    assert restricted.allow_frame_bytes is False


@pytest.mark.parametrize("tool_name", _PR597_TOOLS)
def test_unexpected_error_payload_omits_legacy_candidates_for_pr597_tools(tool_name: str) -> None:
    payload = mcp_server._unexpected_error_payload(tool_name)
    assert payload == {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    assert "candidates" not in payload


@pytest.mark.parametrize("tool_name", _PR597_TOOLS)
@pytest.mark.parametrize("code", _GOVERNED_MANAGEMENT_AND_COLLECTION_CODES)
def test_project_public_refusal_code_projects_governed_codes_for_pr597_tools(
    tool_name: str, code: str,
) -> None:
    projected = mcp_server._project_public_refusal_code(ValueError(code), tool_name=tool_name)
    assert projected == code
    assert mcp_server._project_public_refusal_code(
        ValueError("UNAPPROVED_INTERNAL_CODE"), tool_name=tool_name,
    ) is None
