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
from vip_fvs.personal_model_client import (
    PersonalModelExecutionError,
    PersonalModelReleaseMismatch,
)
from vip_fvs.query_modality import QueryModality
from vip_fvs.reference_admission import _ALLOWED_PUBLIC_ERROR_CODES

_UNEXPECTED_ENVELOPE = {
    "status": "ERROR",
    "error_code": "DISCOVERY_FAILED",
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


def _assert_refusal_result(
    content, is_error: bool, expected_code: str, *, tool_name: str | None = None,
) -> None:
    assert is_error is True
    payload = json.loads(content[0].text)
    expected: dict[str, object] = {"status": "ERROR", "error_code": expected_code}
    if tool_name == "library_search":
        expected["hits"] = []
    assert payload == expected
    assert "candidates" not in payload


def _assert_unexpected_error(
    content,
    is_error: bool,
    *,
    tool_name: str | None = None,
    forbidden_tokens: tuple[str, ...] = (),
) -> None:
    assert is_error is True
    raw = content[0].text
    if tool_name == "library_search":
        expected: dict[str, object] = {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []}
    elif tool_name in mcp_server._PERSONAL_LIBRARY_TOOLS:
        expected = {"status": "ERROR", "error_code": "DISCOVERY_FAILED"}
    else:
        expected = _UNEXPECTED_ENVELOPE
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

    def fake_search(index, library_id, job_store, client, query, *, top_k):
        if not query.strip():
            raise ValueError("LIBRARY_QUERY_INVALID")
        captured.append({"library_id": library_id, "query": query, "top_k": top_k})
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

        for tool_name, args, expected_code in (
            ("library_status", {"library_id": other_id}, "LIBRARY_SCOPE_DENIED"),
            ("library_status", {"library_id": missing_id}, "LIBRARY_NOT_FOUND"),
            ("library_search", {"library_id": lib_id, "query": "   "}, "LIBRARY_QUERY_INVALID"),
        ):
            res = _call_server_tool(server, tool_name, args)
            _assert_refusal_result(res.content, res.is_error, expected_code, tool_name=tool_name)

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


def _make_personal_delivery_server(state, *, client=None, allowed=None):
    def invoke(op: str):
        return lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, client, allowed, op, args,
        )

    return mcp_server._make_server(
        {op: invoke(op) for op in ("library_list", "library_status", "library_search")},
    )


def _register_delivery_library(state, folder, *, allowed=None) -> str:
    db = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        svc = personal_delivery.DeliveryService(state, db, jobs, None, allowed=allowed, desktop=True)
        return svc.desktop("library_create", {"path": str(folder)})["library_id"]
    finally:
        jobs.close()
        db.close()


def test_personal_mcp_offline_registered_library_listed_and_reports_offline_status(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    authorized_dir = tmp_path / "authorized_drive"
    other_dir = tmp_path / "other_drive"
    authorized_dir.mkdir()
    other_dir.mkdir()

    authorized_id = _register_delivery_library(state, authorized_dir, allowed=authorized_dir)
    other_id = _register_delivery_library(state, other_dir, allowed=other_dir)
    # Simulate an unmounted/offline external drive for the authorized library.
    authorized_dir.rmdir()

    server = _make_personal_delivery_server(state, client=object(), allowed=authorized_dir)
    list_res = _call_server_tool(server, "library_list", {})
    assert list_res.is_error is False
    listed_ids = [item["library_id"] for item in json.loads(list_res.content[0].text)["libraries"]]
    assert listed_ids == [authorized_id]

    status_res = _call_server_tool(server, "library_status", {"library_id": authorized_id})
    assert status_res.is_error is False
    status_payload = json.loads(status_res.content[0].text)
    assert status_payload["status"] == "OK"
    assert status_payload["availability"] == "OFFLINE"
    assert status_payload["can_index"] is False
    assert status_payload["coverage"] == "UNPUBLISHED"

    denied_status = _call_server_tool(server, "library_status", {"library_id": other_id})
    _assert_refusal_result(
        denied_status.content, denied_status.is_error, "LIBRARY_SCOPE_DENIED", tool_name="library_status",
    )
    denied_search = _call_server_tool(
        server, "library_search", {"library_id": other_id, "query": "sunset"},
    )
    _assert_refusal_result(
        denied_search.content, denied_search.is_error, "LIBRARY_SCOPE_DENIED", tool_name="library_search",
    )


def test_personal_mcp_unpublished_library_search_returns_governed_refusal(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "media_root"
    folder.mkdir()
    lib_id = _register_delivery_library(state, folder, allowed=folder)

    server = _make_personal_delivery_server(state, client=object(), allowed=folder)
    unpublished_res = _call_server_tool(
        server, "library_search", {"library_id": lib_id, "query": "sunset"},
    )
    _assert_refusal_result(
        unpublished_res.content, unpublished_res.is_error, "LIBRARY_UNPUBLISHED", tool_name="library_search",
    )

    # When current pointer exists but points to a missing generation record, fail closed as DISCOVERY_FAILED.
    pointer_dir = state / "index" / lib_id
    pointer_dir.mkdir(parents=True, exist_ok=True)
    (pointer_dir / "current").write_text("0" * 64, encoding="ascii")
    corrupt_res = _call_server_tool(
        server, "library_search", {"library_id": lib_id, "query": "sunset"},
    )
    _assert_unexpected_error(corrupt_res.content, corrupt_res.is_error, tool_name="library_search")


@pytest.mark.parametrize(
    "model_exc",
    [
        PersonalModelExecutionError("SHARED_OWNER_UNAVAILABLE"),
        PersonalModelExecutionError("SHARED_OWNER_REFUSED"),
        PersonalModelExecutionError("CLIENT_CLOSED"),
        PersonalModelReleaseMismatch("RELEASE_MISMATCH"),
    ],
)
def test_personal_mcp_model_execution_error_maps_to_library_model_unavailable(
    tmp_path, monkeypatch, model_exc: Exception,
) -> None:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    folder = tmp_path / "media_root"
    folder.mkdir()
    lib_id = _register_delivery_library(state, folder, allowed=folder)

    def _failing_search(*_args, **_kwargs):
        raise model_exc

    monkeypatch.setattr(management_module, "search", _failing_search)
    server = _make_personal_delivery_server(state, client=object(), allowed=folder)
    res = _call_server_tool(server, "library_search", {"library_id": lib_id, "query": "sunset"})
    _assert_refusal_result(
        res.content, res.is_error, "LIBRARY_MODEL_UNAVAILABLE", tool_name="library_search",
    )


@pytest.mark.parametrize(
    "tool_name,args,exc",
    [
        ("library_search", {"library_id": "lib_" + "a" * 32, "query": "sunset"}, RuntimeError("/tmp/secret boom")),
        ("library_search", {"library_id": "lib_" + "a" * 32, "query": "sunset"}, OSError("/tmp/secret io")),
        ("library_status", {"library_id": "lib_" + "a" * 32}, RuntimeError("/tmp/secret boom")),
        ("library_list", {}, RuntimeError("/tmp/secret boom")),
    ],
)
def test_personal_mcp_unexpected_errors_match_tool_schema_without_candidates(
    tool_name: str, args: dict[str, object], exc: Exception,
) -> None:
    def _boom(**_kwargs):
        raise exc

    server = mcp_server._make_server({tool_name: _boom})
    res = _call_server_tool(server, tool_name, args)
    _assert_unexpected_error(
        res.content, res.is_error, tool_name=tool_name, forbidden_tokens=("/tmp", "secret", "boom"),
    )


def test_search_by_image_transport_refusals_and_internal_code_projection() -> None:
    expected_disabled = {
        "status": "ERROR",
        "error_code": "IMAGE_REFERENCE_DISABLED",
        "candidates": [],
        "index_availability": "NOT_OBSERVED",
    }
    disabled_tool = build_search_by_image_tool(SimpleNamespace(enabled=False))
    assert disabled_tool(reference_id="ref-1") == expected_disabled

    disabled_res = _call_server_tool(
        mcp_server._make_server({"search_by_image": disabled_tool}),
        "search_by_image",
        {"reference_id": "ref-1"},
    )
    assert disabled_res.is_error is True
    assert json.loads(disabled_res.content[0].text) == expected_disabled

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
        assert res.is_error is True
        assert json.loads(res.content[0].text) == {
            "status": "ERROR",
            "error_code": expected_code,
            "candidates": [],
            "index_availability": "NOT_OBSERVED",
        }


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
