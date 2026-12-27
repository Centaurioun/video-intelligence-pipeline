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
                "status": "OK", "generation": "a" * 64, "hits": [],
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


def _sample_video_window_candidate() -> dict[str, object]:
    return {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": "g" * 64,
        "revision_id": "r" * 64,
        "video_space_id": "video-space-v1",
        "profile_fingerprint": "p" * 64,
        "window_fingerprint": "w" * 64,
        "source_sha256": "s" * 64,
        "occurrence_id": "occ-1",
        "selected_stream_index": 0,
        "coordinate_domain": "SYNTHETIC_PTS",
        "start_pts": 0,
        "end_pts_exclusive": 30,
        "timebase_num": 1,
        "timebase_den": 30,
    }


def _sample_point_candidate() -> dict[str, object]:
    return {
        "candidate_type": "POINT",
        "generation_id": "g" * 64,
        "semantic_space_id": "point-space-v1",
        "point_key": "pt-1",
        "source_revision_id": "rev-1",
        "source_sha256": "s" * 64,
        "occurrence_id": "occ-1",
        "selected_stream_index": 0,
        "coordinate_domain": "SYNTHETIC_PTS",
        "source_sample_pts": 15,
        "timebase_num": 1,
        "timebase_den": 30,
    }


def test_inspect_visual_evidence_strict_schema_and_non_nullable_fields() -> None:
    tool = next(t for t in mcp_server._TOOLS if t.name == "inspect_visual_evidence")
    schema = tool.inputSchema
    assert schema["properties"]["request_source_context_preview"] == {"type": "string"}
    cand_schema = schema["properties"]["candidates"]["items"]
    assert cand_schema["type"] == "object"
    assert cand_schema["additionalProperties"] is False
    assert set(cand_schema["required"]) == {
        "candidate_type",
        "generation_id",
        "source_sha256",
        "occurrence_id",
        "selected_stream_index",
        "coordinate_domain",
        "timebase_num",
        "timebase_den",
    }

    video_cand = _sample_video_window_candidate()
    point_cand = _sample_point_candidate()
    for args in (
        {"candidates": [video_cand]},
        {"candidates": [point_cand], "request_source_context_preview": "source-preview"},
        {"candidates": [video_cand, point_cand], "include_images": False},
    ):
        jsonschema.validate(instance=args, schema=schema)
        assert mcp_server._valid_arguments("inspect_visual_evidence", args) is True

    for bad_args in (
        {"candidates": [video_cand], "request_source_context_preview": None},
        {"candidates": [video_cand], "request_source_context_preview": 123},
        {"candidates": [video_cand], "request_source_context_preview": True},
        {"candidates": None},
        {"candidates": [{"id": "c1"}]},
        {"candidates": [dict(video_cand, candidate_type="UNKNOWN")]},
        {"candidates": [dict(video_cand, selected_stream_index=True)]},
        {"candidates": [dict(video_cand, extra_field="nope")]},
        {"candidates": [video_cand], "include_images": None},
    ):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_args, schema=schema)
        assert mcp_server._valid_arguments("inspect_visual_evidence", bad_args) is False


def test_all_mcp_tool_schemas_have_zero_union_types_and_zero_untyped_object_items() -> None:
    def _walk(node: object, path: str) -> None:
        if isinstance(node, dict):
            node_type = node.get("type")
            assert not isinstance(node_type, list), f"Union type array at {path}: {node_type}"
            if node_type == "object":
                props = node.get("properties")
                assert isinstance(props, dict), f"Untyped object missing properties at {path}"
                assert node.get("additionalProperties") is False, f"additionalProperties must be False at {path}"
            if node_type == "array":
                items = node.get("items")
                assert isinstance(items, dict), f"Array missing items schema at {path}"
                if items.get("type") == "object":
                    assert isinstance(items.get("properties"), dict) and len(items["properties"]) > 0, (
                        f"Untyped object items at {path}.items"
                    )
                    assert isinstance(items.get("required"), list) and len(items["required"]) > 0, (
                        f"Object items missing required fields at {path}.items"
                    )
            for key, value in node.items():
                _walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{path}[{idx}]")

    assert len(mcp_server._TOOLS) == 17
    for tool in mcp_server._TOOLS:
        _walk(tool.inputSchema, tool.name)


def test_all_registered_tools_preserve_readonly_annotations_and_schema_parity() -> None:
    assert len(mcp_server._TOOLS) == 17
    minimal_valid_args = {
        "library_list": {},
        "library_status": {"library_id": "lib_" + "a" * 32},
        "library_search": {"library_id": "lib_" + "a" * 32, "query": "sunset"},
        "library_inspect_frame": {"library_id": "lib_" + "a" * 32, "source_ref": "occ-1"},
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
            "candidates": [_sample_video_window_candidate()],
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
        assert compact == dict(full, status="OK", hits=[evidence])
        assert call() == call(compact=False) == dict(full, status="OK")
        assert call(compact=1)["error_code"] == "MCP_ARGUMENTS_INVALID"
    finally:
        registry.close()
        jobs.close()


def _synthetic_png_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _setup_synthetic_frame_library(tmp_path, monkeypatch):
    import vip_fvs.personal_library_publication as pub_mod
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "private_media_vault"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    service = personal_delivery.DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
    lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
    jobs.close()
    registry.close()

    gen_sha = "e" * 64
    source_sha = "b" * 64
    occ_id = "occ-opaque-001"
    rev_id = "rev-opaque-001"
    wf_early = "w" * 63 + "1"
    wf_late = "w" * 63 + "2"

    fake_manifest = SimpleNamespace(sha256=gen_sha)
    fake_identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        expected_coverage=[
            {
                "window_fingerprint": wf_early,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 30,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": [{"occurrence_id": occ_id, "source_revision_id": rev_id}],
            },
            {
                "window_fingerprint": wf_late,
                "stream_index": 0,
                "start_pts": 150,
                "end_pts_exclusive": 180,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": [{"occurrence_id": occ_id, "source_revision_id": rev_id}],
            },
        ],
    )
    fake_entry = SimpleNamespace(
        occurrence_id=occ_id,
        source_revision_id=rev_id,
        sha256=source_sha,
        relative_path="secret_family_clip.mp4",
    )
    fake_snapshot = SimpleNamespace(entries=(fake_entry,))

    monkeypatch.setattr(
        pub_mod,
        "completed_generation_with_inventory",
        lambda *_a, **_kw: (fake_manifest, fake_identity, fake_snapshot),
    )

    preview_service = PersonalPreviewService(state)
    cache = preview_service.cache_for(lib_id)
    for wf, pts, color in ((wf_early, 0, (10, 80, 200)), (wf_late, 150, (200, 80, 10))):
        for profile in ("CARD", "SELECTED"):
            cache.put_derivative(
                generation_id=gen_sha,
                source_revision_id=rev_id,
                source_sha256=source_sha,
                stream_index=0,
                window_fingerprint=wf,
                sample_id=f"s-{wf[-4:]}-{pts}",
                pts=pts,
                timebase_num=1,
                timebase_den=30,
                profile=profile,
                raw_frame_bytes=_synthetic_png_bytes(color),
            )

    return {
        "state": state,
        "media": media,
        "lib_id": lib_id,
        "gen_sha": gen_sha,
        "source_sha": source_sha,
        "occ_id": occ_id,
        "wf_early": wf_early,
        "wf_late": wf_late,
    }


def test_personal_mcp_frame_evidence_fails_closed_when_unauthorized_or_revoked(tmp_path, monkeypatch) -> None:
    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state = env["state"]
    media = env["media"]
    lib_id = env["lib_id"]
    unknown_id = LibraryId.new().value

    # Default (allow_frame_disclosure=False) must fail closed before revealing library state.
    default_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args,
        ),
    })
    for target_id in (lib_id, unknown_id):
        res = _call_server_tool(
            default_server,
            "library_inspect_frame",
            {"library_id": target_id, "source_ref": env["occ_id"], "timestamp_ms": 0},
        )
        _assert_refusal_result(res.content, res.is_error, "VISUAL_DISCLOSURE_UNAUTHORIZED")
        raw = res.content[0].text
        assert "private_media_vault" not in raw
        assert "secret_family_clip" not in raw
        assert str(tmp_path) not in raw

    # Authorized disclosure still refuses unknown or scope-revoked libraries without leaking existence/name/path.
    revoked_root = tmp_path / "different_allowed_root"
    revoked_root.mkdir()
    revoked_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, revoked_root, "library_inspect_frame", args, allow_frame_disclosure=True,
        ),
    })
    for target_id in (lib_id, unknown_id):
        res = _call_server_tool(
            revoked_server,
            "library_inspect_frame",
            {"library_id": target_id, "source_ref": env["occ_id"]},
        )
        _assert_refusal_result(res.content, res.is_error, "LIBRARY_UNAUTHORIZED")
        raw = res.content[0].text
        assert "private_media_vault" not in raw
        assert "secret_family_clip" not in raw
        assert str(tmp_path) not in raw


def test_personal_mcp_frame_evidence_returns_bounded_jpeg_outside_index_and_no_paths(
    tmp_path, monkeypatch,
) -> None:
    import base64
    from vip_fvs.personal_preview_adapter import PREVIEW_MAX_BYTES

    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state = env["state"]
    media = env["media"]
    lib_id = env["lib_id"]

    server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args, allow_frame_disclosure=True,
        ),
    })
    res = _call_server_tool(
        server,
        "library_inspect_frame",
        {
            "library_id": lib_id,
            "source_ref": env["occ_id"],
            "timestamp_ms": 5100,
            "max_frames": 2,
            "profile": "CARD",
        },
    )
    assert res.is_error is False
    assert len(res.content) == 3  # 1 text bundle + 2 JPEG ImageContent items
    assert res.content[0].type == "text"
    bundle_raw = res.content[0].text
    assert str(tmp_path) not in bundle_raw
    assert "private_media_vault" not in bundle_raw
    assert "secret_family_clip" not in bundle_raw
    assert "relative_path" not in bundle_raw
    assert "root_path" not in bundle_raw

    bundle = json.loads(bundle_raw)
    assert bundle["status"] == "OK"
    assert bundle["library_id"] == lib_id
    assert bundle["frame_count"] == 2
    # timestamp_ms=5100ms is inside wf_late (pts 150..180 @ 1/30 = 5000..6000ms), so it comes first.
    assert bundle["frames"][0]["window_fingerprint"] == env["wf_late"]
    assert bundle["frames"][1]["window_fingerprint"] == env["wf_early"]
    assert bundle["frames"][0]["evidence_class"] == "VISUALLY_OBSERVED"
    assert bundle["frames"][0]["timing_basis"] == "SOURCE_NATIVE_PTS"

    for idx, image_item in enumerate(res.content[1:]):
        assert image_item.type == "image"
        assert image_item.mime_type == "image/jpeg"
        raw_jpeg = base64.b64decode(image_item.data)
        assert raw_jpeg.startswith(b"\xff\xd8")
        assert 0 < len(raw_jpeg) <= PREVIEW_MAX_BYTES
        assert bundle["frames"][idx]["byte_length"] == len(raw_jpeg)

    # Derivatives live strictly outside index/.
    assert list((state / "index").rglob("*.jpg")) == []
    assert len(list((state / "preview-cache" / lib_id).glob("*.jpg"))) >= 2

    # Lookup by source_sha256 also works with max_frames=1.
    sha_res = _call_server_tool(
        server,
        "library_inspect_frame",
        {"library_id": lib_id, "source_sha256": env["source_sha"], "max_frames": 1},
    )
    assert sha_res.is_error is False
    assert len(sha_res.content) == 2


def test_personal_mcp_frame_evidence_enforces_response_byte_budget_and_arg_bounds(
    tmp_path, monkeypatch,
) -> None:
    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state = env["state"]
    media = env["media"]
    lib_id = env["lib_id"]

    tight_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args,
            allow_frame_disclosure=True,
            max_frame_response_bytes=256,
        ),
    })
    res = _call_server_tool(
        tight_server,
        "library_inspect_frame",
        {"library_id": lib_id, "source_ref": env["occ_id"]},
    )
    _assert_refusal_result(res.content, res.is_error, "RESPONSE_BUDGET_EXCEEDED")

    # Also verify mcp_server._invoke_handler routes personal bundle budget overflow to RESPONSE_BUDGET_EXCEEDED.
    overflow_payload = {
        "status": "OK",
        "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 10}},
        "images": [{"data_base64": "AAAA", "mime_type": "image/jpeg"}],
    }
    err_content, err_flag = mcp_server._invoke_handler(
        lambda **_kw: overflow_payload, {}, tool_name="library_inspect_frame",
    )
    _assert_refusal_result(err_content, err_flag, "RESPONSE_BUDGET_EXCEEDED")

    # Invalid arguments are rejected at transport validation.
    for bad_args in (
        {"library_id": lib_id},  # missing source_ref and source_sha256
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": 0},
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": 5},
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": True},
        {"library_id": lib_id, "source_ref": "occ-1", "timestamp_ms": -1},
        {"library_id": lib_id, "source_ref": "occ-1", "profile": "ORIGINAL"},
    ):
        assert mcp_server._valid_arguments("library_inspect_frame", bad_args) is False
