"""Synthetic unit and protocol tests for trusted-tier gating on personal MCP tools."""
from __future__ import annotations

import json
from dataclasses import dataclass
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


@dataclass(frozen=True)
class _ProtocolCase:
    tool_name: str
    policy: PersonalMcpSessionPolicy
    arguments: dict[str, Any]
    expected_error: str | None = None


_RESTRICTED_ALL_POLICY = PersonalMcpSessionPolicy(
    "sess-restricted", client_tier="RESTRICTED", allow_all_registered=True,
)
_TRUSTED_ALL_POLICY = PersonalMcpSessionPolicy(
    "sess-trusted-local", client_tier="TRUSTED_LOCAL", allow_all_registered=True,
)
_SCOPED_RESTRICTED_POLICY = PersonalMcpSessionPolicy(
    "sess-scoped", client_tier="RESTRICTED", allowed_library_ids=frozenset({"lib-allowed"}),
)
_SCOPED_TRUSTED_POLICY = PersonalMcpSessionPolicy(
    "sess-scoped", client_tier="TRUSTED_LOCAL", allowed_library_ids=frozenset({"lib-allowed"}),
)

_ATTACH_MANAGEMENT_CASES = [
    (PersonalMcpSessionPolicy("sess-default-restricted"), {"library_search"}),
    (_RESTRICTED_ALL_POLICY, {"library_search"}),
    (
        PersonalMcpSessionPolicy("sess-cloud-all", client_tier="CLOUD", allow_all_registered=True),
        {"library_search"},
    ),
    (_SCOPED_TRUSTED_POLICY, {"library_search"}),
    (None, {"library_search"}),
    (_TRUSTED_ALL_POLICY, {"library_search", *_PR597_TOOLS}),
]

_PROTOCOL_CASES = [
    *(
        pytest.param(
            _ProtocolCase(
                name,
                _RESTRICTED_ALL_POLICY,
                _sample_args(name, "lib-a"),
                "LIBRARY_SCOPE_DENIED",
            ),
            id=f"restricted-denies-{name}",
        )
        for name in _PR597_MANAGEMENT_TOOLS
    ),
    *(
        pytest.param(
            _ProtocolCase(
                name,
                _RESTRICTED_ALL_POLICY,
                _sample_args(name, "lib-a"),
                "COLLECTION_ACCESS_DENIED",
            ),
            id=f"restricted-denies-{name}",
        )
        for name in _PR597_COLLECTION_TOOLS
    ),
    *(
        pytest.param(
            _ProtocolCase(name, _TRUSTED_ALL_POLICY, _sample_args(name, "lib-a")),
            id=f"trusted-full-workspace-permits-{name}",
        )
        for name in _PR597_TOOLS
    ),
    *(
        pytest.param(
            _ProtocolCase(
                name,
                _SCOPED_RESTRICTED_POLICY,
                {**_sample_args(name, "lib-allowed"), "library_ids": ["lib-allowed", "lib-denied"]},
                "LIBRARY_UNAUTHORIZED",
            ),
            id=f"multi-library-rejects-unauthorized-{name}",
        )
        for name in ("library_shortlist", "collection_save")
    ),
    *(
        pytest.param(
            _ProtocolCase(
                name,
                _SCOPED_TRUSTED_POLICY,
                _sample_args(name, "lib-denied"),
                "LIBRARY_UNAUTHORIZED",
            ),
            id=f"single-library-rejects-unauthorized-{name}",
        )
        for name in ("library_index", "library_cancel", "library_retry")
    ),
]


def test_all_14_personal_tools_registered_in_personal_library_tools() -> None:
    assert frozenset(_ALL_PERSONAL_TOOLS) == mcp_server._PERSONAL_LIBRARY_TOOLS


@pytest.mark.parametrize("policy,expected_tools", _ATTACH_MANAGEMENT_CASES)
def test_attach_management_gating_by_session_policy(
    tmp_path: Path, policy: object, expected_tools: set[str],
) -> None:
    config = _write_management_config(tmp_path)
    service = SimpleNamespace(state=tmp_path / "state", allowed=None)
    handlers: dict[str, Any] = {"library_search": lambda **_kw: {"status": "OK"}}

    personal_management.attach_management(handlers, service, policy, config)
    assert set(handlers) == expected_tools


@pytest.mark.parametrize("case", _PROTOCOL_CASES)
def test_mcp_protocol_policy_gating(case: _ProtocolCase) -> None:
    called: list[str] = []
    server = mcp_server._make_server(
        {case.tool_name: lambda **_kw: called.append(case.tool_name) or {"status": "OK"}},
        session_policy=case.policy,
    )

    result = _call_tool(server, case.tool_name, case.arguments)
    payload = json.loads(result.content[0].text)
    if case.expected_error is None:
        assert result.is_error is False
        assert payload == {"status": "OK"}
        assert called == [case.tool_name]
    else:
        assert result.is_error is True
        assert payload == {"status": "ERROR", "error_code": case.expected_error}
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
