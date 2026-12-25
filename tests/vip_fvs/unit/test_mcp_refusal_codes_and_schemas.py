"""Contract tests for MCP refusal code preservation and tool schema alignment."""
from __future__ import annotations

import anyio
import json
from types import SimpleNamespace

import jsonschema
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import mcp_server
from vip_fvs import personal_library_management as management_module
from vip_fvs.mcp_tools import build_search_by_image_tool
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.query_modality import QueryModality
from vip_fvs.reference_admission import _ALLOWED_PUBLIC_ERROR_CODES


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


def test_allowlist_covers_all_public_reference_error_codes() -> None:
    expected_public_ref_codes = _ALLOWED_PUBLIC_ERROR_CODES | {"REFERENCE_ADMISSION_FAILED"}
    assert expected_public_ref_codes.issubset(mcp_server._ALLOWED_HANDLER_ERROR_CODES)


@pytest.mark.parametrize("code", sorted(mcp_server._ALLOWED_HANDLER_ERROR_CODES))
def test_invoke_handler_preserves_every_allowlisted_value_error_code(code: str) -> None:
    def handler(**_kwargs):
        raise ValueError(code)

    content, is_error = mcp_server._invoke_handler(handler, {})
    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == {"status": "ERROR", "error_code": code}
    assert "candidates" not in payload


@pytest.mark.parametrize(
    "exc_factory,expected_code",
    [
        (lambda: ValueError("LIBRARY_SCOPE_DENIED"), "LIBRARY_SCOPE_DENIED"),
        (lambda: KeyError("LIBRARY_NOT_FOUND"), "LIBRARY_NOT_FOUND"),
        (lambda: ValueError("LIBRARY_QUERY_INVALID"), "LIBRARY_QUERY_INVALID"),
        (lambda: ValueError("LIBRARY_QUERY_TOO_LONG"), "LIBRARY_QUERY_TOO_LONG"),
        (lambda: ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH"), "LIBRARY_CLIENT_PROFILE_MISMATCH"),
        (lambda: ValueError("LIBRARY_INDEX_PROFILE_MISMATCH"), "LIBRARY_INDEX_PROFILE_MISMATCH"),
        (lambda: ValueError("BRIDGE_ARGUMENTS_INVALID"), "BRIDGE_ARGUMENTS_INVALID"),
        (lambda: ValueError("REFERENCE_IDENTITY_INVALID"), "REFERENCE_IDENTITY_INVALID"),
        (lambda: ValueError("INVALID_TOP_K"), "INVALID_TOP_K"),
        (lambda: PermissionError("IMAGE_REFERENCE_DISABLED"), "IMAGE_REFERENCE_DISABLED"),
        (lambda: PermissionError("REFERENCE_UNKNOWN_OR_EXPIRED"), "REFERENCE_UNKNOWN_OR_EXPIRED"),
        (lambda: PermissionError("REFERENCE_MODALITY_MISMATCH"), "REFERENCE_MODALITY_MISMATCH"),
    ],
)
def test_invoke_handler_preserves_domain_refusals_across_exception_types(
    exc_factory, expected_code: str,
) -> None:
    def handler(**_kwargs):
        raise exc_factory()

    content, is_error = mcp_server._invoke_handler(handler, {})
    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == {"status": "ERROR", "error_code": expected_code}
    assert "candidates" not in payload


@pytest.mark.parametrize(
    "exc_factory",
    [
        lambda: RuntimeError("secret /tmp/path"),
        lambda: RuntimeError("LIBRARY_SCOPE_DENIED"),
        lambda: ValueError("INTERNAL_SQLITE_ERROR: /private/db.sqlite"),
        lambda: KeyError("secret_key /tmp/secret"),
        lambda: PermissionError("Access denied: /etc/shadow"),
        lambda: ValueError(),
        lambda: ValueError(12345),
        lambda: KeyError(),
    ],
)
def test_invoke_handler_redacts_non_allowlisted_exceptions_without_candidates_key(
    exc_factory,
) -> None:
    def handler(**_kwargs):
        raise exc_factory()

    content, is_error = mcp_server._invoke_handler(handler, {})
    assert is_error is True
    raw = content[0].text
    payload = json.loads(raw)
    assert payload == {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    assert "candidates" not in payload
    assert "/tmp" not in raw
    assert "/private" not in raw
    assert "/etc" not in raw
    assert "secret" not in raw


def test_personal_library_mcp_server_preserves_refusals_and_defaults_top_k(
    tmp_path, monkeypatch,
) -> None:
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    captured: dict[str, object] = {}

    def fake_search(index, library_id, job_store, client, query, *, top_k):
        if not query.strip():
            raise ValueError("LIBRARY_QUERY_INVALID")
        captured["library_id"] = library_id
        captured["query"] = query
        captured["top_k"] = top_k
        return {"generation": "a" * 64, "hits": []}

    monkeypatch.setattr(management_module, "search", fake_search)
    try:
        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,), client=object(),
        )
        lib_id = service.desktop("library_create", {"path": str(folder)})["library_id"]
        missing_id = LibraryId.new().value
        other_id = LibraryId.new().value

        server = mcp_server._make_server(service.mcp_handlers(frozenset({lib_id, missing_id})))

        # Omitted top_k succeeds and defaults to 10.
        ok_result = _call_server_tool(
            server, "library_search", {"library_id": lib_id, "query": "sunset"},
        )
        assert ok_result.is_error is False
        assert json.loads(ok_result.content[0].text) == {
            "status": "OK", "generation": "a" * 64, "hits": [],
        }
        assert captured == {"library_id": lib_id, "query": "sunset", "top_k": 10}

        # Out-of-range top_k is rejected with MCP_ARGUMENTS_INVALID (or SDK input validation error)
        # and _valid_arguments also rejects it directly.
        for bad_top_k in (0, 101, True, "10"):
            bad_args = {"library_id": lib_id, "query": "sunset", "top_k": bad_top_k}
            assert mcp_server._valid_arguments("library_search", bad_args) is False
            invalid_result = _call_server_tool(server, "library_search", bad_args)
            assert invalid_result.is_error is True
            assert (
                "MCP_ARGUMENTS_INVALID" in invalid_result.content[0].text
                or "Input validation error" in invalid_result.content[0].text
            )

        # Unauthorized library returns LIBRARY_SCOPE_DENIED with no candidates key.
        denied_result = _call_server_tool(server, "library_status", {"library_id": other_id})
        assert denied_result.is_error is True
        assert json.loads(denied_result.content[0].text) == {
            "status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED",
        }

        # Missing library returns LIBRARY_NOT_FOUND (unquoted KeyError arg) with no candidates key.
        missing_result = _call_server_tool(server, "library_status", {"library_id": missing_id})
        assert missing_result.is_error is True
        assert json.loads(missing_result.content[0].text) == {
            "status": "ERROR", "error_code": "LIBRARY_NOT_FOUND",
        }

        # Blank query raises LIBRARY_QUERY_INVALID and is preserved over MCP.
        blank_result = _call_server_tool(
            server, "library_search", {"library_id": lib_id, "query": "   "},
        )
        assert blank_result.is_error is True
        assert json.loads(blank_result.content[0].text) == {
            "status": "ERROR", "error_code": "LIBRARY_QUERY_INVALID",
        }

        # Non-MCP desktop caller still receives original exceptions directly.
        with pytest.raises(KeyError, match="LIBRARY_NOT_FOUND"):
            service.desktop("library_status", {"library_id": missing_id})
    finally:
        registry.close()
        jobs.close()


def test_search_by_image_preserves_refusals_over_mcp_and_direct_callers_still_raise() -> None:
    disabled_tool = build_search_by_image_tool(SimpleNamespace(enabled=False))
    with pytest.raises(PermissionError, match="IMAGE_REFERENCE_DISABLED"):
        disabled_tool(reference_id="ref-1")

    disabled_server = mcp_server._make_server({"search_by_image": disabled_tool})
    disabled_res = _call_server_tool(disabled_server, "search_by_image", {"reference_id": "ref-1"})
    assert disabled_res.is_error is True
    assert json.loads(disabled_res.content[0].text) == {
        "status": "ERROR", "error_code": "IMAGE_REFERENCE_DISABLED",
    }

    video_entry = SimpleNamespace(modality=QueryModality.VIDEO_REFERENCE)
    enabled_context = SimpleNamespace(
        enabled=True,
        registry=SimpleNamespace(entries={"ref-video": video_entry}),
        startup_context=SimpleNamespace(allow_image_reference=True, expected_profile_fingerprint=""),
    )
    enabled_tool = build_search_by_image_tool(enabled_context)
    with pytest.raises(PermissionError, match="REFERENCE_UNKNOWN_OR_EXPIRED"):
        enabled_tool(reference_id="ref-missing")
    with pytest.raises(PermissionError, match="REFERENCE_MODALITY_MISMATCH"):
        enabled_tool(reference_id="ref-video")

    enabled_server = mcp_server._make_server({"search_by_image": enabled_tool})
    unknown_res = _call_server_tool(enabled_server, "search_by_image", {"reference_id": "ref-missing"})
    assert unknown_res.is_error is True
    assert json.loads(unknown_res.content[0].text) == {
        "status": "ERROR", "error_code": "REFERENCE_UNKNOWN_OR_EXPIRED",
    }

    mismatch_res = _call_server_tool(enabled_server, "search_by_image", {"reference_id": "ref-video"})
    assert mismatch_res.is_error is True
    assert json.loads(mismatch_res.content[0].text) == {
        "status": "ERROR", "error_code": "REFERENCE_MODALITY_MISMATCH",
    }


def test_inspect_visual_evidence_schema_accepts_null_preview_and_matches_runtime() -> None:
    tool = next(t for t in mcp_server._TOOLS if t.name == "inspect_visual_evidence")
    schema = tool.inputSchema
    assert schema["properties"]["request_source_context_preview"] == {"type": ["string", "null"]}

    for args in (
        {"candidates": [{"id": "c1"}], "request_source_context_preview": None},
        {"candidates": [{"id": "c1"}], "request_source_context_preview": "source-preview"},
        {"candidates": [{"id": "c1"}], "include_images": False},
    ):
        jsonschema.validate(instance=args, schema=schema)
        assert mcp_server._valid_arguments("inspect_visual_evidence", args) is True

    for bad_args in (
        {"candidates": [{"id": "c1"}], "request_source_context_preview": 123},
        {"candidates": [{"id": "c1"}], "request_source_context_preview": True},
    ):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_args, schema=schema)
        assert mcp_server._valid_arguments("inspect_visual_evidence", bad_args) is False


def test_all_registered_tools_preserve_readonly_annotations_and_schema_parity() -> None:
    assert len(mcp_server._TOOLS) == 16
    minimal_valid_args = {
        "library_list": {},
        "library_status": {"library_id": "lib_" + "a" * 32},
        "library_search": {"library_id": "lib_" + "a" * 32, "query": "sunset"},
        "search": {"query": "sunset"},
        "search_intelligence": {"query": "sunset"},
        "similarity": {"candidate_ref": "cand-1", "mode": "MOMENT"},
        "candidate_detail": {"candidate_ref": "cand-1"},
        "search_hybrid": {"query": "sunset"},
        "search_video": {"query": "sunset"},
        "search_video_v2": {"query": "sunset"},
        "search_personal_local": {"query": "sunset"},
        "search_personal_local_library": {"query": "sunset"},
        "search_actual_pilot_video": {"query": "sunset"},
        "search_by_image": {"reference_id": "ref-1"},
        "search_by_video": {"reference_id": "ref-1"},
        "inspect_visual_evidence": {
            "candidates": [{"candidate_ref": "cand-1"}],
            "request_source_context_preview": None,
        },
    }
    assert set(minimal_valid_args) == {tool.name for tool in mcp_server._TOOLS}

    for tool in mcp_server._TOOLS:
        annotations = tool.annotations.model_dump(by_alias=True)
        assert annotations["readOnlyHint"] is True
        assert annotations["destructiveHint"] is False
        assert annotations["openWorldHint"] is False
        assert tool.inputSchema["additionalProperties"] is False
        args = minimal_valid_args[tool.name]
        jsonschema.validate(instance=args, schema=tool.inputSchema)
        assert mcp_server._valid_arguments(tool.name, args) is True
        # Extra unexpected field must fail both jsonschema and _valid_arguments.
        extra = {**args, "unexpected_field": "nope"}
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=extra, schema=tool.inputSchema)
        assert mcp_server._valid_arguments(tool.name, extra) is False
