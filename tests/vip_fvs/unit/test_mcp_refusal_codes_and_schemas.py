"""Contract and adversarial tests for MCP refusal projection and tool schemas."""
from __future__ import annotations

import anyio
import json
from types import SimpleNamespace

import jsonschema
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import mcp_server
from vip_fvs import personal_delivery
from vip_fvs import personal_library_management as management_module
from vip_fvs.mcp_tools import build_search_by_image_tool
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.query_modality import QueryModality
from vip_fvs.reference_admission import _ALLOWED_PUBLIC_ERROR_CODES

_UNEXPECTED_ENVELOPE = {
    "status": "ERROR",
    "error_code": "DISCOVERY_FAILED",
    "candidates": [],
}


class _ValueErrorSubclass(ValueError):
    """Non-exact ValueError subclass used to prove exact-type matching."""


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


def _assert_unexpected_error(
    content, is_error: bool, *, forbidden_tokens: tuple[str, ...] = (),
) -> None:
    assert is_error is True
    raw = content[0].text
    assert json.loads(raw) == _UNEXPECTED_ENVELOPE
    for token in forbidden_tokens:
        assert token not in raw


def _invoke_raising(exc: Exception, *, tool_name: str | None):
    def _handler(**_kwargs):
        raise exc

    return mcp_server._invoke_handler(_handler, {}, tool_name=tool_name)


@pytest.mark.parametrize(
    "code",
    sorted(personal_delivery._PERSONAL_MCP_ERROR_CODES - {"LIBRARY_NOT_FOUND"}),
)
def test_personal_library_value_refusals_use_governed_codes(code: str) -> None:
    content, is_error = _invoke_raising(ValueError(code), tool_name="library_status")
    _assert_refusal_result(content, is_error, code)


def test_personal_library_key_error_not_found_is_preserved() -> None:
    content, is_error = _invoke_raising(KeyError("LIBRARY_NOT_FOUND"), tool_name="library_status")
    _assert_refusal_result(content, is_error, "LIBRARY_NOT_FOUND")


@pytest.mark.parametrize(
    "exc,expected_code",
    [
        *(
            (ValueError(code), code)
            for code in sorted(_ALLOWED_PUBLIC_ERROR_CODES | {"REFERENCE_ADMISSION_FAILED", "INVALID_TOP_K"})
        ),
        (PermissionError("IMAGE_REFERENCE_DISABLED"), "IMAGE_REFERENCE_DISABLED"),
        (PermissionError("REFERENCE_UNKNOWN_OR_EXPIRED"), "REFERENCE_UNKNOWN_OR_EXPIRED"),
        (PermissionError("REFERENCE_MODALITY_MISMATCH"), "REFERENCE_MODALITY_MISMATCH"),
    ],
)
def test_search_by_image_public_refusals_use_governed_codes(
    exc: Exception, expected_code: str,
) -> None:
    content, is_error = _invoke_raising(exc, tool_name="search_by_image")
    _assert_refusal_result(content, is_error, expected_code)


@pytest.mark.parametrize(
    "tool_name,exc",
    [
        # Private/internal codes must not leak at server boundary.
        ("search_intelligence", ValueError("INVALID_MULTI_QUERY_SET")),
        ("search_by_image", ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")),
        ("search_by_video", ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH")),
        ("library_status", ValueError("PUBLICATION_METADATA")),
        ("library_status", ValueError("LIBRARY_GENERATION_INVALID")),
        # Exact string alone does not prove domain provenance: wrong tool or omitted tool_name.
        (None, ValueError("LIBRARY_SCOPE_DENIED")),
        (None, KeyError("LIBRARY_NOT_FOUND")),
        (None, PermissionError("IMAGE_REFERENCE_DISABLED")),
        ("search", ValueError("LIBRARY_SCOPE_DENIED")),
        ("search", ValueError("REFERENCE_NOT_REGISTERED")),
        ("library_status", ValueError("REFERENCE_NOT_REGISTERED")),
        ("search_by_image", ValueError("LIBRARY_SCOPE_DENIED")),
        # Wrong exception type or subclass carrying allowlisted-looking string.
        ("library_status", RuntimeError("LIBRARY_SCOPE_DENIED")),
        ("library_status", KeyError("LIBRARY_SCOPE_DENIED")),
        ("library_status", PermissionError("LIBRARY_SCOPE_DENIED")),
        ("library_status", ValueError("LIBRARY_NOT_FOUND")),
        ("library_status", _ValueErrorSubclass("LIBRARY_SCOPE_DENIED")),
        ("library_status", json.JSONDecodeError("LIBRARY_SCOPE_DENIED", "", 0)),
        ("search_by_image", ValueError("IMAGE_REFERENCE_DISABLED")),
        ("search_by_image", KeyError("REFERENCE_NOT_REGISTERED")),
        ("search_by_image", RuntimeError("REFERENCE_DIGEST_MISMATCH")),
        # Multi-arg, diagnostic suffix, secret, path, or empty exceptions.
        ("library_status", ValueError("LIBRARY_SCOPE_DENIED", "/private/secret/token")),
        ("library_status", ValueError("LIBRARY_SCOPE_DENIED: /etc/passwd")),
        ("search_by_image", ValueError("REFERENCE_DIGEST_MISMATCH: sk-live-secret")),
        ("library_search", RuntimeError("Bearer sk-secret /tmp/private/db.sqlite")),
        ("library_status", ValueError()),
        ("library_status", ValueError(12345)),
        ("library_status", KeyError()),
    ],
)
def test_unexpected_internal_and_wrong_provenance_exceptions_collapse_to_discovery_failed(
    tool_name: str | None, exc: Exception,
) -> None:
    content, is_error = _invoke_raising(exc, tool_name=tool_name)
    _assert_unexpected_error(
        content,
        is_error,
        forbidden_tokens=("/private", "/etc", "/tmp", "secret", "Bearer", "sk-"),
    )


@pytest.mark.parametrize(
    "bad_payload",
    [
        None,
        "raw-string",
        ["not", "a", "dict"],
        {"status": "OK", "unserializable": object()},
        {"status": "OK", "score": float("nan")},
        {"status": "ERROR"},
        {"status": "ERROR", "error_code": 123},
        {"status": "ERROR", "error_code": "   "},
        {"status": "OK", "bundle": "not-a-dict", "images": []},
        {"status": "OK", "bundle": {"budget": {"max_serialized_response_bytes": 1024}}, "images": "bad"},
        {"status": "OK", "bundle": {}, "images": []},
        {"status": "OK", "bundle": {"budget": {"max_serialized_response_bytes": 0}}, "images": []},
        {
            "status": "OK",
            "bundle": {"budget": {"max_serialized_response_bytes": 4096}},
            "images": [{"mime_type": "image/png"}],
        },
    ],
)
def test_malformed_handler_results_fail_closed_safely(bad_payload: object) -> None:
    content, is_error = mcp_server._invoke_handler(
        lambda **_kwargs: bad_payload, {}, tool_name="search",
    )
    _assert_unexpected_error(content, is_error)


def test_valid_and_over_budget_visual_bundle_envelopes() -> None:
    valid_payload = {
        "status": "OK",
        "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 4096}},
        "images": [{"data_base64": "AAAA", "mime_type": "image/png"}],
    }
    content, is_error = mcp_server._invoke_handler(
        lambda **_kwargs: valid_payload, {}, tool_name="inspect_visual_evidence",
    )
    assert is_error is False
    assert len(content) == 2
    assert content[0].type == "text"
    assert content[1].type == "image"

    tiny_budget = {
        "status": "OK",
        "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 10}},
        "images": [{"data_base64": "AAAA", "mime_type": "image/png"}],
    }
    err_content, err_flag = mcp_server._invoke_handler(
        lambda **_kwargs: tiny_budget, {}, tool_name="inspect_visual_evidence",
    )
    assert err_flag is True
    assert json.loads(err_content[0].text) == {
        "status": "ERROR",
        "error_code": "VISUAL_RAG_BUDGET_EXCEEDED",
        "candidates": [],
    }


def test_personal_library_mcp_transport_refusals_and_top_k_defaults(
    tmp_path, monkeypatch,
) -> None:
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    captured: list[dict[str, object]] = []

    def fake_search(index, library_id, job_store, client, query, *, top_k, mode="MOMENT"):
        if not query.strip():
            raise ValueError("LIBRARY_QUERY_INVALID")
        captured.append({"mode": mode, "library_id": library_id, "query": query, "top_k": top_k})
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

        for args, expected_top_k in (
            ({"library_id": lib_id, "query": "sunset"}, 10),
            ({"library_id": lib_id, "query": "sunset", "top_k": 1}, 1),
            ({"library_id": lib_id, "query": "sunset", "top_k": 100}, 100),
        ):
            ok_result = _call_server_tool(server, "library_search", args)
            assert ok_result.is_error is False
            assert json.loads(ok_result.content[0].text) == {
                "status": "OK",
                "generation": "a" * 64,
                "hits": [],
                "total": 0,
                "has_more": False,
                "next_cursor": None,
            }
            assert captured[-1]["top_k"] == expected_top_k

            assert captured[-1]["mode"] == "MOMENT"

        video_args = {"library_id": lib_id, "query": "sunset", "mode": "VIDEO"}
        assert not _call_server_tool(server, "library_search", video_args).is_error
        assert captured[-1]["mode"] == "VIDEO"
        before = len(captured)
        invalid = _call_server_tool(server, "library_search", dict(video_args, mode="FRAME"))
        _assert_refusal_result(invalid.content, invalid.is_error, "MCP_ARGUMENTS_INVALID")
        assert len(captured) == before

        for tool_name, args, expected_code in (
            ("library_status", {"library_id": other_id}, "LIBRARY_SCOPE_DENIED"),
            ("library_status", {"library_id": missing_id}, "LIBRARY_NOT_FOUND"),
            ("library_search", {"library_id": lib_id, "query": "   "}, "LIBRARY_QUERY_INVALID"),
        ):
            res = _call_server_tool(server, tool_name, args)
            _assert_refusal_result(res.content, res.is_error, expected_code)

        # Direct non-MCP caller still receives the original exception.
        with pytest.raises(KeyError, match="LIBRARY_NOT_FOUND"):
            service.desktop("library_status", {"library_id": missing_id})
    finally:
        registry.close()
        jobs.close()


def test_personal_delivery_456_envelope_preserved_over_mcp_transport(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    unknown_id = LibraryId.new().value

    def invoke(op: str):
        return lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, None, op, args,
        )

    server = mcp_server._make_server({op: invoke(op) for op in ("library_status", "library_search")})
    search_res = _call_server_tool(
        server, "library_search", {"library_id": unknown_id, "query": "sunset"},
    )
    assert search_res.is_error is True
    assert json.loads(search_res.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED", "hits": [],
    }
    status_res = _call_server_tool(server, "library_status", {"library_id": unknown_id})
    _assert_refusal_result(status_res.content, status_res.is_error, "LIBRARY_SCOPE_DENIED")


def test_search_by_image_transport_refusals_and_internal_code_projection() -> None:
    disabled_tool = build_search_by_image_tool(SimpleNamespace(enabled=False))
    with pytest.raises(PermissionError, match="IMAGE_REFERENCE_DISABLED"):
        disabled_tool(reference_id="ref-1")

    disabled_res = _call_server_tool(
        mcp_server._make_server({"search_by_image": disabled_tool}),
        "search_by_image",
        {"reference_id": "ref-1"},
    )
    _assert_refusal_result(disabled_res.content, disabled_res.is_error, "IMAGE_REFERENCE_DISABLED")

    class _Engine:
        def __init__(self, exc: Exception) -> None:
            self._exc = exc

        def query_image_reference(self, *_a, **_kw):
            raise self._exc

    video_entry = SimpleNamespace(modality=QueryModality.VIDEO_REFERENCE)
    image_entry = SimpleNamespace(
        reference_id="ref-img",
        modality=QueryModality.IMAGE_REFERENCE,
        provenance_ref="prov-1",
        source_revision_id="rev-1",
    )
    base_ctx = dict(
        enabled=True,
        registry=SimpleNamespace(entries={"ref-video": video_entry, "ref-img": image_entry}),
        startup_context=SimpleNamespace(allow_image_reference=True, expected_profile_fingerprint="a" * 64),
        index_root="/tmp/idx",
        generation_spec=object(),
        runtime=object(),
        expected_attestation_sha256="b" * 64,
        metadata_snapshot=object(),
        expected_metadata_snapshot_sha256="c" * 64,
        expected_metadata_scope=object(),
        expected_manifest_digest="d" * 64,
    )
    for engine_exc, ref_id, expected_code in (
        (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-missing", "REFERENCE_UNKNOWN_OR_EXPIRED"),
        (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-video", "REFERENCE_MODALITY_MISMATCH"),
        (ValueError("REFERENCE_DIGEST_MISMATCH"), "ref-img", "REFERENCE_DIGEST_MISMATCH"),
        # Internal runtime identity mismatch collapses to REFERENCE_ADMISSION_FAILED via public projection.
        (ValueError("REFERENCE_RUNTIME_IDENTITY_MISMATCH"), "ref-img", "REFERENCE_ADMISSION_FAILED"),
    ):
        tool = build_search_by_image_tool(SimpleNamespace(engine=_Engine(engine_exc), **base_ctx))
        res = _call_server_tool(
            mcp_server._make_server({"search_by_image": tool}),
            "search_by_image",
            {"reference_id": ref_id},
        )
        _assert_refusal_result(res.content, res.is_error, expected_code)


@pytest.mark.parametrize("bad_top_k", [None, True, False, 1.5, 10.0, "10", 0, -1, 101])
def test_library_search_rejects_invalid_top_k_values_across_transport_and_runtime(
    bad_top_k: object,
) -> None:
    lib_id = "lib_" + "a" * 32
    bad_args = {"library_id": lib_id, "query": "sunset", "top_k": bad_top_k}
    assert mcp_server._valid_arguments("library_search", bad_args) is False
    with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
        LibraryManagement.validate_arguments("library_search", bad_args, values=True)

    called = False

    def _handler(**_kwargs):
        nonlocal called
        called = True
        return {"status": "OK", "hits": []}

    res = _call_server_tool(
        mcp_server._make_server({"library_search": _handler}), "library_search", bad_args,
    )
    assert called is False
    assert res.is_error is True
    assert (
        "MCP_ARGUMENTS_INVALID" in res.content[0].text
        or "Input validation error" in res.content[0].text
    )


def test_library_search_missing_unknown_and_limit_bounds() -> None:
    lib_id = "lib_" + "a" * 32
    schema = next(t for t in mcp_server._TOOLS if t.name == "library_search").inputSchema
    assert schema["required"] == ["library_id", "query"]

    for bad_args in (
        {},
        {"library_id": lib_id},
        {"query": "sunset"},
        {"library_id": lib_id, "query": "sunset", "unknown_arg": True},
        {"library_id": lib_id, "query": None},
        {"library_id": None, "query": "sunset"},
    ):
        assert mcp_server._valid_arguments("library_search", bad_args) is False
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_args, schema=schema)

    assert mcp_server._valid_arguments(
        "library_search", {"library_id": lib_id, "query": "x" * 1025},
    ) is False
    assert mcp_server._valid_arguments(
        "library_search", {"library_id": "a" * 257, "query": "ok"},
    ) is False


def test_inspect_visual_evidence_nullable_preview_and_non_nullable_fields() -> None:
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
        {"candidates": None},
        {"candidates": [{"id": "c1"}], "include_images": None},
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
        extra = {**args, "unexpected_field": "nope"}
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=extra, schema=tool.inputSchema)
        assert mcp_server._valid_arguments(tool.name, extra) is False


def test_mcp_transport_unknown_tool_and_search_dict_error_passthrough() -> None:
    def _search_intel(**_kwargs):
        return {"status": "ERROR", "error_code": "INVALID_MULTI_QUERY_SET", "candidates": []}

    server = mcp_server._make_server({"search_intelligence": _search_intel})
    unknown_res = _call_server_tool(server, "nonexistent_tool", {})
    _assert_refusal_result(unknown_res.content, unknown_res.is_error, "MCP_TOOL_UNKNOWN")

    intel_res = _call_server_tool(server, "search_intelligence", {"query": "sunset"})
    assert intel_res.is_error is True
    assert json.loads(intel_res.content[0].text) == {
        "status": "ERROR",
        "error_code": "INVALID_MULTI_QUERY_SET",
        "candidates": [],
    }


def test_personal_mcp_search_distinguishes_unavailable_model_and_missing_index(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    try:
        service = LibraryManagement(registry, jobs, tmp_path / "index", (folder,))
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        server = mcp_server._make_server(service.mcp_handlers([key]))
        args = {"library_id": key, "query": "sunset"}

        def refusal(code):
            result = _call_server_tool(server, "library_search", args)
            assert result.is_error
            assert json.loads(result.content[0].text) == {
                "status": "ERROR", "error_code": code, "hits": [],
            }

        assert service.desktop("library_search", args) == {"status": "UNAVAILABLE"}
        refusal("LIBRARY_MODEL_UNAVAILABLE")
        service.client = object()
        refusal("LIBRARY_NOT_INDEXED")
        pointer = service.index / key / "current"
        pointer.parent.mkdir(parents=True)
        pointer.write_text("a" * 64)
        refusal("LIBRARY_GENERATION_INVALID")
        denied = _call_server_tool(server, "library_search", dict(args, library_id=LibraryId.new().value))
        _assert_refusal_result(denied.content, denied.is_error, "LIBRARY_SCOPE_DENIED")
    finally:
        registry.close()
        jobs.close()


def test_compact_library_search_omits_paths_and_preserves_evidence(tmp_path, monkeypatch):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    try:
        service = LibraryManagement(registry, jobs, tmp_path / "index", (folder,), client=object())
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        server = mcp_server._make_server(service.mcp_handlers([key]))
        args = dict(library_id=key, query="sunset")
        evidence = dict(rank=1, occurrence_id="occ", source_revision_id="rev", stream_index=0,
                        start_pts=-12, end_pts_exclusive=53, timebase_num=1, timebase_den=30,
                        evidence_class="MATCHED", binding_eligible=False, window_fingerprint="w",
                        score=0.71)
        hit = dict(evidence, relative_path="private.mov", vector_row_id=3,
                   generation_id="g", revision_id="r", source_sha256="h"*64, video_space_id="s")
        full = dict(library_id=key, generation="a"*64, generation_id="g", revision_id="r",
                    coverage="PARTIAL", excluded=1, query_sha256="b"*64, hits=[hit])
        monkeypatch.setattr(management_module, "search", lambda *a, **kw: full)

        def call(**extra):
            result = _call_server_tool(server, "library_search", dict(args, **extra))
            return json.loads(result.content[0].text)

        compact = call(compact=True)
        expected_page = {"status": "OK", "total": 1, "has_more": False, "next_cursor": None}
        assert compact == dict(full, **expected_page, hits=[evidence])
        assert call() == call(compact=False) == dict(full, **expected_page)
        assert call(compact=1)["error_code"] == "MCP_ARGUMENTS_INVALID"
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


def test_central_max_serialized_response_bytes_enforced_across_all_mcp_tools() -> None:
    small_payload = {"status": "OK", "items": ["a", "b"]}
    ok_content, ok_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=4096,
    )
    assert ok_err is False
    exact_size = mcp_server._serialized_envelope_bytes(ok_content)

    # Exact boundary passes; 1 byte below fails closed.
    boundary_content, boundary_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=exact_size,
    )
    assert boundary_err is False
    assert json.loads(boundary_content[0].text) == small_payload

    over_content, over_err = mcp_server._serialize_handler_payload(
        small_payload, max_serialized_response_bytes=exact_size - 1,
    )
    assert over_err is True
    assert json.loads(over_content[0].text) == {
        "status": "ERROR",
        "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
    }

    # Oversized ERROR payloads also fail closed to bounded MCP_RESPONSE_BUDGET_EXCEEDED.
    err_over, err_flag = mcp_server._serialize_handler_payload(
        {"status": "ERROR", "error_code": "SOME_ERROR", "detail": "x" * 500},
        max_serialized_response_bytes=128,
    )
    assert err_flag is True
    assert json.loads(err_over[0].text) == {
        "status": "ERROR",
        "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
    }

    # Invalid caps fail closed.
    for bad_cap in (0, -1, True, False, None, "1024"):
        bad_content, bad_flag = mcp_server._serialize_handler_payload(
            small_payload, max_serialized_response_bytes=bad_cap,
        )
        _assert_unexpected_error(bad_content, bad_flag)
        with pytest.raises(ValueError, match="INVALID_MAX_SERIALIZED_RESPONSE_BYTES"):
            mcp_server._make_server({}, max_serialized_response_bytes=bad_cap)

    # Central cap applies across diverse MCP tools through _make_server.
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
        ("inspect_visual_evidence", {"candidates": [{"id": "c1"}]}, "VISUAL_RAG_BUDGET_EXCEEDED"),
    )
    for tool_name, tool_args, expected_code in cases:
        res = _call_server_tool(server, tool_name, tool_args)
        assert res.is_error is True
        body = json.loads(res.content[0].text)
        assert body["status"] == "ERROR"
        assert body["error_code"] == expected_code


def test_library_list_cursor_pagination_and_rejection_over_mcp_transport(tmp_path) -> None:
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folders = []
    for idx in range(3):
        folder = tmp_path / f"lib_{idx}"
        folder.mkdir()
        folders.append(folder)
    try:
        service = LibraryManagement(registry, jobs, tmp_path / "index", tuple(folders), client=object())
        lib_ids = [
            service.desktop("library_create", {"path": str(folder)})["library_id"]
            for folder in folders
        ]
        server = mcp_server._make_server(service.mcp_handlers(frozenset(lib_ids), client_id="client-a"))

        page1 = json.loads(_call_server_tool(server, "library_list", {"limit": 2}).content[0].text)
        assert page1["status"] == "OK"
        assert page1["total"] == 3
        assert page1["has_more"] is True
        assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]
        assert len(page1["libraries"]) == 2
        # Cursor must be opaque (no raw library_id or folder name).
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

        # library_status has no pagination output fields.
        status_payload = json.loads(
            _call_server_tool(server, "library_status", {"library_id": lib_ids[0]}).content[0].text,
        )
        assert "next_cursor" not in status_payload
        assert "has_more" not in status_payload

        # Malformed cursor -> LIBRARY_CURSOR_INVALID.
        malformed = _call_server_tool(server, "library_list", {"cursor": "not-valid-base64!!!"})
        _assert_refusal_result(malformed.content, malformed.is_error, "LIBRARY_CURSOR_INVALID")

        # Client mismatch -> LIBRARY_CURSOR_MISMATCH.
        other_client_server = mcp_server._make_server(
            service.mcp_handlers(frozenset(lib_ids), client_id="client-b"),
        )
        client_mismatch = _call_server_tool(
            other_client_server, "library_list", {"cursor": page1["next_cursor"]},
        )
        _assert_refusal_result(client_mismatch.content, client_mismatch.is_error, "LIBRARY_CURSOR_MISMATCH")

        # Scope mismatch (library revoked) -> LIBRARY_CURSOR_MISMATCH.
        shrunk_scope_server = mcp_server._make_server(
            service.mcp_handlers(frozenset(lib_ids[:2]), client_id="client-a"),
        )
        scope_mismatch = _call_server_tool(
            shrunk_scope_server, "library_list", {"cursor": page1["next_cursor"]},
        )
        _assert_refusal_result(scope_mismatch.content, scope_mismatch.is_error, "LIBRARY_CURSOR_MISMATCH")

        # Snapshot generation change (library renamed) -> LIBRARY_CURSOR_STALE.
        registry.update_metadata(lib_ids[0], name="renamed-lib", root_path=str(folders[0]))
        stale = _call_server_tool(server, "library_list", {"cursor": page1["next_cursor"]})
        _assert_refusal_result(stale.content, stale.is_error, "LIBRARY_CURSOR_STALE")
    finally:
        registry.close()
        jobs.close()
