"""Contract and adversarial tests for MCP refusal projection and tool schemas."""
from __future__ import annotations

import anyio
import json
from types import SimpleNamespace

import jsonschema
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import _personal_delivery_mcp, mcp_server
from vip_fvs import personal_delivery
from vip_fvs import personal_library_management as management_module
from vip_fvs._personal_mcp_errors import PERSONAL_MCP_ERROR_CODES, PersonalMcpDomainError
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


_PERSONAL_UNEXPECTED_ENVELOPES: dict[str, dict[str, object]] = {
    "library_search": {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []},
    "library_list": {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "libraries": []},
    "library_status": {"status": "ERROR", "error_code": "DISCOVERY_FAILED"},
    "library_filmstrip": {"status": "ERROR", "error_code": "DISCOVERY_FAILED"},
}


def _assert_unexpected_error(
    content,
    is_error: bool,
    *,
    tool_name: str | None = None,
    forbidden_tokens: tuple[str, ...] = (),
) -> None:
    assert is_error is True
    raw = content[0].text
    expected = _PERSONAL_UNEXPECTED_ENVELOPES.get(tool_name, _UNEXPECTED_ENVELOPE)
    assert json.loads(raw) == expected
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
        tool_name=tool_name,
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
    assert schema["required"] == ["query"]
    assert mcp_server._valid_arguments("library_search", {"query": "sunset"})
    jsonschema.validate(instance={"query": "sunset"}, schema=schema)

    for bad_args in (
        {},
        {"library_id": lib_id},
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


def _assert_strict_object_schema(node: dict[str, object], path: str) -> None:
    assert isinstance(node.get("properties"), dict), f"Untyped object missing properties at {path}"
    assert node.get("additionalProperties") is False, f"additionalProperties must be False at {path}"


def _assert_strict_array_schema(node: dict[str, object], path: str) -> None:
    items = node.get("items")
    assert isinstance(items, dict), f"Array missing items schema at {path}"
    if items.get("type") != "object":
        return
    props = items.get("properties")
    req = items.get("required")
    assert isinstance(props, dict) and len(props) > 0, f"Untyped object items at {path}.items"
    assert isinstance(req, list) and len(req) > 0, f"Object items missing required fields at {path}.items"


def _assert_strict_schema_node(node: object, path: str) -> None:
    if isinstance(node, list):
        for idx, item in enumerate(node):
            _assert_strict_schema_node(item, f"{path}[{idx}]")
        return
    if not isinstance(node, dict):
        return
    node_type = node.get("type")
    assert not isinstance(node_type, list), f"Union type array at {path}: {node_type}"
    if node_type == "object":
        _assert_strict_object_schema(node, path)
    if node_type == "array":
        _assert_strict_array_schema(node, path)
    for key, value in node.items():
        _assert_strict_schema_node(value, f"{path}.{key}")


def test_all_mcp_tool_schemas_have_zero_union_types_and_zero_untyped_object_items() -> None:
    assert len(mcp_server._TOOLS) == 29
    for tool in mcp_server._TOOLS:
        _assert_strict_schema_node(tool.inputSchema, tool.name)


def test_all_registered_tools_preserve_readonly_annotations_and_schema_parity() -> None:
    assert len(mcp_server._TOOLS) == 29
    minimal_valid_args = {
        "library_folders": {},
        "library_register": dict(folder="studio"),
        "library_index": dict(library_id="lib_a"),
        "library_retry": dict(library_id="lib_a", job_id="j"),
        "library_cancel": dict(library_id="lib_a", job_id="j"),
        "collection_list": {},
        "collection_detail": dict(collection_id="test"),
        "collection_save": dict(title="Practice", english_query="barre", library_ids=["a"], reviewed_refs=["a"*32]),
        "library_shortlist": dict(library_ids=["lib_a"], english_query="dance"),
        "library_open_moment": dict(library_id="lib_"+"a"*32, generation="b"*64,
                                    occurrence_id="occ-1", window_fingerprint="c"*64),
        "library_list": {},
        "library_status": {"library_id": "lib_" + "a" * 32},
        "library_search": {"library_id": "lib_" + "a" * 32, "query": "sunset"},
        "library_inspect_frame": {"library_id": "lib_" + "a" * 32, "source_ref": "occ-1"},
        **{op: dict(library_id="lib_" + "a" * 32, source_ref="occ-1", generation="g", stream_index=0)
           for op in ("library_filmstrip", "library_contact_sheet")},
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
        assert annotations["readOnlyHint"] is (tool.name not in {"library_open_moment", "collection_save", "library_register", "library_index", "library_retry", "library_cancel"})
        assert annotations["destructiveHint"] is (tool.name == "library_cancel")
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
        redacted_hit = {k: v for k, v in hit.items() if k != "relative_path"}
        full = dict(library_id=key, generation="a"*64, generation_id="g", revision_id="r",
                    coverage="PARTIAL", excluded=1, query_sha256="b"*64, hits=[hit])
        monkeypatch.setattr(management_module, "search", lambda *a, **kw: full)

        def call(**extra):
            result = _call_server_tool(server, "library_search", dict(args, **extra))
            return json.loads(result.content[0].text)

        compact = call(compact=True)
        expected_page = {"status": "OK", "total": 1, "has_more": False, "next_cursor": None}
        assert compact == dict(full, **expected_page, hits=[evidence])
        assert call() == call(compact=False) == dict(full, **expected_page, hits=[redacted_hit])
        assert hit["relative_path"] == "private.mov"
        assert call(compact=1)["error_code"] == "MCP_ARGUMENTS_INVALID"
    finally:
        registry.close()
        jobs.close()


def _personal_mcp_search_fixture(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    service = LibraryManagement(registry, jobs, tmp_path / "index", (folder,), client=object())
    key = service.desktop("library_create", {"path": str(folder)})["library_id"]
    hit = dict(
        rank=1, occurrence_id="occ-1", source_revision_id="rev-1", stream_index=0,
        start_pts=10, end_pts_exclusive=40, timebase_num=1, timebase_den=30,
        evidence_class="MATCHED", binding_eligible=True, window_fingerprint="wf-1",
        score=0.92, generation_id="gen-1", revision_id="vid-rev-1", video_space_id="space-1",
        expected_ordinal=0, vector_row_id=4, source_sha256="c" * 64,
        relative_path="family/private/clip.mov", path="/abs/clip.mov",
        root_path="/abs", file_path="/abs/family/private/clip.mov",
        unknown_field="should-not-leak",
        nested_metadata={"source": {"path": "/abs/secret.mov"}, "owner": "private"},
    )
    raw = dict(library_id=key, generation="a" * 64, coverage="COMPLETE", excluded=0, hits=[hit])
    return registry, jobs, service, key, hit, raw


def test_personal_mcp_search_redacts_paths_by_default_and_excludes_unknown_metadata(tmp_path):
    from vip_fvs.personal_mcp_search import mcp_search

    registry, jobs, service, key, hit, raw = _personal_mcp_search_fixture(tmp_path)
    try:
        scope = frozenset({key})
        base_args = {"library_id": key, "query": "sunset"}
        forbidden = {
            "relative_path", "path", "root_path", "file_path",
            "unknown_field", "nested_metadata",
        }
        default_res = mcp_search(service, scope, lambda *a, **kw: raw, base_args)
        explicit_full = mcp_search(service, scope, lambda *a, **kw: raw, dict(base_args, compact=False))
        compact_res = mcp_search(service, scope, lambda *a, **kw: raw, dict(base_args, compact=True))

        assert default_res == explicit_full
        assert default_res["status"] == "OK"
        full_hit = default_res["hits"][0]
        assert forbidden.isdisjoint(full_hit)
        assert full_hit["occurrence_id"] == "occ-1"
        assert full_hit["source_sha256"] == "c" * 64
        assert full_hit["generation_id"] == "gen-1"
        assert full_hit["video_space_id"] == "space-1"
        assert full_hit["expected_ordinal"] == 0
        assert full_hit["vector_row_id"] == 4
        assert full_hit["score"] == 0.92
        assert forbidden.isdisjoint(compact_res["hits"][0])
        assert compact_res["hits"][0]["occurrence_id"] == "occ-1"
        assert hit["relative_path"] == "family/private/clip.mov"
        assert hit["nested_metadata"]["source"]["path"] == "/abs/secret.mov"
    finally:
        registry.close()
        jobs.close()


def test_personal_mcp_search_explicit_disclosure_policy_fails_closed(tmp_path):
    from vip_fvs.personal_mcp_search import mcp_search, project_search_result

    registry, jobs, service, key, _hit, raw = _personal_mcp_search_fixture(tmp_path)
    try:
        scope = frozenset({key})
        base_args = {"library_id": key, "query": "sunset"}
        fake_search = lambda *a, **kw: raw
        always_excluded = {"path", "root_path", "file_path", "unknown_field", "nested_metadata"}

        for bad_policy in (False, None, 0, 1, "true", "yes", [True], {}):
            res = project_search_result(raw, allow_relative_path_disclosure=bad_policy)
            assert "relative_path" not in res["hits"][0]
            assert always_excluded.isdisjoint(res["hits"][0])

        disclosed = project_search_result(raw, allow_relative_path_disclosure=True)["hits"][0]
        assert disclosed["relative_path"] == "family/private/clip.mov"
        assert always_excluded.isdisjoint(disclosed)

        compact_disclosed = project_search_result(
            raw, compact=True, allow_relative_path_disclosure=True,
        )["hits"][0]
        assert "relative_path" not in compact_disclosed
        assert always_excluded.isdisjoint(compact_disclosed)

        with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
            mcp_search(
                service, scope, fake_search,
                dict(base_args, allow_relative_path_disclosure=True),
            )
    finally:
        registry.close()
        jobs.close()


def test_public_mcp_library_search_five_sources_video_vs_moment_and_native_pts(
    tmp_path, monkeypatch,
):
    import numpy as np
    from vip_fvs import personal_library_publication as pub

    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    try:
        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,),
            client=SimpleNamespace(client_id="mcp-five", embed_texts=lambda texts, timeout: [[1.0, 0.0]]),
        )
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        manifest = SimpleNamespace(sha256="d" * 64, coverage_state="COMPLETE", excluded_occurrences=[])
        sources = [
            ("occ-a", "rev-a", "1" * 64, "private/a/clip.mov"),
            ("occ-b", "rev-b", "2" * 64, "private/b/clip.mov"),
            ("occ-c", "rev-c", "3" * 64, "private/c/shared.mov"),
            ("occ-d", "rev-d", "4" * 64, "private/d/shared.mov"),
            ("occ-e", "rev-e", "5" * 64, "private/e/echo.mov"),
        ]
        window_specs = [
            ("occ-a", "rev-a", "wf-00", 0, 0, 90000, 1, 90000, [1.0, 0.0]),
            ("occ-a", "rev-a", "wf-01", 0, 45000, 135000, 1, 90000, [0.998, float(np.sqrt(1.0 - 0.998**2))]),
            ("occ-a", "rev-a", "wf-02", 0, 90000, 180000, 1, 90000, [0.995, float(np.sqrt(1.0 - 0.995**2))]),
            ("occ-a", "rev-a", "wf-03", 0, 900000, 990000, 1, 90000, [0.990, float(np.sqrt(1.0 - 0.990**2))]),
            ("occ-a", "rev-a", "wf-04", 1, 50000, 80000, 1, 1000, [0.985, float(np.sqrt(1.0 - 0.985**2))]),
            ("occ-b", "rev-b", "wf-05", 0, 0, 3003, 1001, 30000, [0.940, float(np.sqrt(1.0 - 0.940**2))]),
            ("occ-d", "rev-d", "wf-07", 1, 1000, 2000, 1, 1000, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
            ("occ-c", "rev-c", "wf-06", 0, 120, 240, 1, 60, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
            ("occ-e", "rev-e", "wf-08", 0, 15, 45, 1, 30, [0.920, float(np.sqrt(1.0 - 0.920**2))]),
        ]
        identity = SimpleNamespace(
            generation={"qualification_mode": "SYNTHETIC"},
            video_generation_id="g" * 64,
            video_revision_id="11111111-1111-4111-8111-111111111111",
            video_space_id="s" * 64,
            video_policy_id="p" * 64,
            runtime_identity={},
            declared_inventory=[
                dict(occurrence_id=occ, source_revision_id=rev, source_sha256=sha, relative_path=rel)
                for occ, rev, sha, rel in sources
            ],
            expected_coverage=[
                dict(
                    window_fingerprint=wf, expected_ordinal=idx, stream_index=s_idx,
                    start_pts=s_pts, end_pts_exclusive=e_pts, timebase_num=tb_n, timebase_den=tb_d,
                    occurrence_bindings=[dict(occurrence_id=occ, source_revision_id=rev)],
                )
                for idx, (occ, rev, wf, s_idx, s_pts, e_pts, tb_n, tb_d, _vec) in enumerate(window_specs)
            ],
        )
        matrix = np.array([vec for *_, vec in window_specs], dtype=np.float32)
        monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "t"))
        monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)

        server = mcp_server._make_server(service.mcp_handlers([key]))

        def call(args):
            res = _call_server_tool(server, "library_search", args)
            assert not res.is_error
            return json.loads(res.content[0].text)

        video = call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 5})
        assert video["status"] == "OK" and video["total"] == 5 and video["has_more"] is False
        assert [h["source_sha256"] for h in video["hits"]] == [sha for _, _, sha, _ in sources]
        assert all("relative_path" not in h for h in video["hits"])
        assert str(folder) not in json.dumps(video)
        assert [(h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
                for h in video["hits"]] == [
            (0, 0, 90000, 1, 90000),
            (0, 0, 3003, 1001, 30000),
            (0, 120, 240, 1, 60),
            (1, 1000, 2000, 1, 1000),
            (0, 15, 45, 1, 30),
        ]

        moment = call({"library_id": key, "query": "sunset", "mode": "MOMENT", "top_k": 5})
        assert moment["status"] == "OK" and moment["total"] == 9 and moment["has_more"] is True
        assert [h["occurrence_id"] for h in moment["hits"]] == ["occ-a"] * 5
        assert [(h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
                for h in moment["hits"]] == [(s[3], s[4], s[5], s[6], s[7]) for s in window_specs[:5]]

        # Fewer sources than top_k + cursor continuation across pages in VIDEO mode
        assert call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 10})["hits"] == video["hits"]
        p1 = call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 2})
        p2 = call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 2, "cursor": p1["next_cursor"]})
        p3 = call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 2, "cursor": p2["next_cursor"]})
        assert [h["occurrence_id"] for h in (p1["hits"] + p2["hits"] + p3["hits"])] == [
            "occ-a", "occ-b", "occ-c", "occ-d", "occ-e",
        ]
        assert p3["has_more"] is False and p3["next_cursor"] is None

        # Empty matrix / coverage returns empty hits cleanly
        identity.expected_coverage = []
        monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: np.empty((0, 2), dtype=np.float32))
        empty = call({"library_id": key, "query": "sunset", "mode": "VIDEO", "top_k": 5})
        assert empty["status"] == "OK" and empty["hits"] == [] and empty["total"] == 0
    finally:
        registry.close()
        jobs.close()


class _DomainErrorSubclass(PersonalMcpDomainError):
    pass


class _KeyErrorSubclass(KeyError):
    pass


class _CodeSubclass(str):
    pass


@pytest.mark.parametrize(
    "exc",
    [
        ValueError("UNSAFE_STORE"),
        ValueError("WRONG_LIBRARY"),
        ValueError("LIBRARY_GENERATION_INVALID"),
        ValueError("LIBRARY_SCOPE_DENIED: detail"),
        ValueError(" LIBRARY_SCOPE_DENIED "),
        ValueError("LIBRARY_SCOPE_DENIED", "detail"),
        ValueError(_CodeSubclass("LIBRARY_SCOPE_DENIED")),
        ValueError("LIBRARY_NOT_FOUND"),
        _ValueErrorSubclass("LIBRARY_SCOPE_DENIED"),
        _DomainErrorSubclass("LIBRARY_SCOPE_DENIED"),
        RuntimeError("LIBRARY_SCOPE_DENIED"),
        KeyError("LIBRARY_SCOPE_DENIED"),
        KeyError("LIBRARY_NOT_FOUND: detail"),
        KeyError("LIBRARY_NOT_FOUND", "detail"),
        KeyError(_CodeSubclass("LIBRARY_NOT_FOUND")),
        _KeyErrorSubclass("LIBRARY_NOT_FOUND"),
    ],
)
def test_personal_refusals_reject_private_or_inexact_exceptions_at_both_boundaries(exc):
    operation = "library_search"
    content, is_error = _invoke_raising(exc, tool_name=operation)
    _assert_unexpected_error(content, is_error, tool_name=operation)
    assert personal_delivery.personal_mcp_error_response(operation, exc) == {
        "status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": [],
    }


@pytest.mark.parametrize("operation,field", [("library_list", "libraries"), ("library_search", "hits")])
@pytest.mark.parametrize(
    "exc,code",
    [
        (KeyError("LIBRARY_NOT_FOUND"), "LIBRARY_NOT_FOUND"),
        (ValueError("LIBRARY_INDEX_VERIFICATION_FAILED"), "LIBRARY_INDEX_VERIFICATION_FAILED"),
    ],
)
def test_direct_refusal_and_delivery_collection_envelopes(operation, field, exc, code):
    content, is_error = _invoke_raising(exc, tool_name=operation)
    _assert_refusal_result(content, is_error, code)

    def delivered():
        return personal_delivery.personal_mcp_error_response(operation, exc)

    content, is_error = mcp_server._invoke_handler(delivered, {}, tool_name=operation)
    assert is_error
    assert json.loads(content[0].text) == {"status": "ERROR", "error_code": code, field: []}


def test_multi_library_search_compatibility_mismatch_preserved_over_mcp(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    compatibility = {}
    try:
        desktop = personal_delivery.DeliveryService(
            state, registry, jobs, client=None, allowed=None, desktop=True,
        )
        for letter in ("a", "b"):
            folder = tmp_path / letter
            folder.mkdir()
            library = desktop.desktop("library_create", {"path": str(folder)})
            compatibility[library["library_id"]] = letter * 64
    finally:
        jobs.close()
        registry.close()

    def fake_search(_index, key, *_args, **_kwargs):
        return {
            "library_id": key, "generation": "c" * 64,
            "compatibility_sha256": compatibility[key],
            "coverage": "COMPLETE", "total": 0, "hits": [],
        }

    monkeypatch.setattr(management_module, "search", fake_search)
    policy = personal_delivery.PersonalMcpSessionPolicy(
        session_id="compat-mismatch", allowed_library_ids=frozenset(compatibility),
    )
    client = SimpleNamespace(client_id="mcp-compat")

    def invoke(**args):
        return personal_delivery._invoke_personal_mcp_operation(
            state, client, None, "library_search", args, session_policy=policy,
        )

    server = mcp_server._make_server({"library_search": invoke}, session_policy=policy)
    result = _call_server_tool(server, "library_search", {"query": "sunset"})
    assert result.is_error
    assert json.loads(result.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED", "hits": [],
    }


def test_personal_mcp_error_registry_is_single_source_without_fallback() -> None:
    expected_refusals = {
        "LIBRARY_INDEX_VERIFICATION_FAILED",
        "STALE_GENERATION",
        "STALE_LIBRARY_GENERATION",
        "SOURCE_NOT_FOUND",
        "AMBIGUOUS_SOURCE",
        "NO_CACHED_PREVIEWS",
        "BRIDGE_ARGUMENTS_INVALID",
        "RESPONSE_BUDGET_EXCEEDED",
    }
    assert _personal_delivery_mcp.PERSONAL_MCP_ERROR_CODES is PERSONAL_MCP_ERROR_CODES
    assert personal_delivery._PERSONAL_MCP_ERROR_CODES is PERSONAL_MCP_ERROR_CODES
    assert mcp_server.PERSONAL_MCP_ERROR_CODES is PERSONAL_MCP_ERROR_CODES
    assert not hasattr(mcp_server, "_PERSONAL_MCP_ERROR_CODES_FALLBACK")
    assert expected_refusals <= PERSONAL_MCP_ERROR_CODES
    assert PERSONAL_MCP_ERROR_CODES.isdisjoint({"UNSAFE_STORE", "WRONG_LIBRARY", "LIBRARY_GENERATION_INVALID"})


@pytest.mark.parametrize("code", sorted(PERSONAL_MCP_ERROR_CODES))
def test_personal_mcp_domain_error_propagates_registered_codes(code: str) -> None:
    exc = PersonalMcpDomainError(code)
    assert isinstance(exc, ValueError)
    assert exc.code == code
    assert str(exc) == code
    assert exc.args == (code,)
    content, is_error = _invoke_raising(exc, tool_name="library_status")
    _assert_refusal_result(content, is_error, code)
    assert personal_delivery.personal_mcp_error_response("library_status", exc) == {
        "status": "ERROR",
        "error_code": code,
    }


@pytest.mark.parametrize(
    "bad_code",
    [
        "UNREGISTERED_CODE",
        _CodeSubclass("LIBRARY_SCOPE_DENIED"),
        "INVALID_ARGUMENTS",
        "VISUAL_RAG_BUDGET_EXCEEDED",
        "",
        "LIBRARY_SCOPE_DENIED: detail",
        123,
        None,
    ],
)
def test_personal_mcp_domain_error_rejects_unregistered_codes(bad_code: object) -> None:
    with pytest.raises(ValueError, match="Unregistered personal MCP error code"):
        PersonalMcpDomainError(bad_code)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "tool_name,exc",
    [
        ("library_status", _DomainErrorSubclass("STALE_GENERATION")),
        ("library_filmstrip", _ValueErrorSubclass("STALE_GENERATION")),
        ("library_filmstrip", json.JSONDecodeError("STALE_GENERATION", "", 0)),
        ("search", PersonalMcpDomainError("LIBRARY_INDEX_VERIFICATION_FAILED")),
        (None, PersonalMcpDomainError("LIBRARY_INDEX_VERIFICATION_FAILED")),
    ],
)
def test_personal_mcp_domain_error_exact_type_and_tool_scope_guards(
    tool_name: str | None, exc: Exception,
) -> None:
    content, is_error = _invoke_raising(exc, tool_name=tool_name)
    _assert_unexpected_error(content, is_error, tool_name=tool_name)


@pytest.mark.parametrize(
    "args",
    [(), ("UNSAFE_STORE",), ("STALE_GENERATION: detail",), ("STALE_GENERATION", "detail"),
     (_CodeSubclass("STALE_GENERATION"),), ([],)],
)
def test_typed_refusals_revalidate_exact_args_at_both_boundaries(args):
    exc = PersonalMcpDomainError("STALE_GENERATION")
    exc.args = args
    operation = "library_list"
    content, is_error = _invoke_raising(exc, tool_name=operation)
    _assert_unexpected_error(content, is_error, tool_name=operation)
    assert personal_delivery.personal_mcp_error_response(operation, exc) == {
        "status": "ERROR", "error_code": "DISCOVERY_FAILED", "libraries": [],
    }


def test_typed_refusal_code_cannot_be_replaced_independently_of_args():
    exc = PersonalMcpDomainError("STALE_GENERATION")
    with pytest.raises(AttributeError):
        exc.code = "UNSAFE_STORE"
    assert exc.code == "STALE_GENERATION"


def test_multi_library_mismatch_is_a_typed_refusal():
    from vip_fvs.personal_mcp_search import _all_videos_generation

    groups = {k: {"compatibility_sha256": k * 64} for k in ("a", "b")}
    with pytest.raises(PersonalMcpDomainError, match="^LIBRARY_INDEX_VERIFICATION_FAILED$"):
        _all_videos_generation(groups, {})
