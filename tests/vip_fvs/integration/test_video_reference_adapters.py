"""MCP adapter contracts for the P4 VIDEO_REFERENCE route."""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest

pytest.importorskip("mcp")


def _video_result():
    return {
        "status": "OK",
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4234-8234-123456789012",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "query_provenance": {
            "query_modality": "VIDEO_REFERENCE",
            "reference_id": "registered-ref",
            "query_media_sha256": "a" * 64,
            "processor_receipt": {"evidence_scope": "preflight"},
        },
        "hits": [{
            "generation_id": "1" * 64,
            "revision_id": "12345678-1234-4234-8234-123456789012",
            "index_revision_id": "12345678-1234-4234-8234-123456789012",
            "video_space_id": "2" * 64,
            "profile_fingerprint": "3" * 64,
            "window_fingerprint": "4" * 64,
            "source_revision_id": "source-revision-1",
            "occurrence_id": "occurrence-1",
            "rank": 1,
            "score": 0.9,
            "start_pts": 10,
            "end_pts_exclusive": 20,
            "timebase_num": 1,
            "timebase_den": 30,
            "processor_receipt": {"evidence_scope": "forward_bound"},
        }],
    }


def _context_fixture_helpers():
    fixture_path = Path(__file__).parents[1] / "unit" / "test_video_reference_context.py"
    helpers = runpy.run_path(str(fixture_path))
    return helpers["_fixture_config"], helpers["_write"]


def _bridge_line(operation, arguments, request_id):
    import json
    return json.dumps({
        "protocol_version": 1, "request_id": request_id,
        "operation": operation, "arguments": arguments,
    }).encode()


def test_mcp_video_tool_has_exact_public_arguments_and_delegates(monkeypatch):
    from vip_fvs import video_serving
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    calls = []
    expected = _video_result()
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *args: calls.append(args) or expected)
    context = object()
    history = VideoReferenceSessionHistory()
    projection = {}
    handler = build_search_by_video_reference_tool(
        context, session_history=history, session_key=history.session_key,
        resolver_history=projection,
    )

    assert handler(reference_id="registered-ref", top_k=7) == expected
    handler.commit_session_history()
    assert calls == [(context, "registered-ref", 7)]
    assert projection["4" * 64]["retrieval_history_status"] == "MATCHED"
    assert projection["4" * 64]["query_modality"] == "VIDEO_REFERENCE"


def test_mcp_video_route_is_hidden_without_context_and_rejects_direct_call():
    import asyncio
    import json
    import mcp.types as types
    from vip_fvs.mcp_server import _TOOLS, _make_server, _enabled_tool_specs, _valid_arguments

    tool = next((tool for tool in _TOOLS if tool.name == "search_by_video"), None)
    assert tool is not None
    assert set(tool.inputSchema["properties"]) == {"reference_id", "top_k"}
    assert tool.inputSchema["additionalProperties"] is False
    assert tool.inputSchema["required"] == ["reference_id"]
    assert "search_by_video" not in {item.name for item in _enabled_tool_specs({"search_video": lambda: None})}
    assert "search_by_video" in {item.name for item in _enabled_tool_specs({"search_by_video": lambda: None})}
    server = _make_server({"search_video": lambda **_: {"status": "OK"}})
    listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" not in {item.name for item in listed.tools}
    unknown = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "r"})
    ))
    assert unknown.is_error is True
    assert json.loads(unknown.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    enabled = _make_server(
        {"search_by_video": lambda **_: {"status": "OK"}},
        session_transport="single_peer_stdio",
    )
    enabled_list = asyncio.run(enabled._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" in {item.name for item in enabled_list.tools}
    for forged in (
        {"reference_id": "r", "session_key": "forged"},
        {"reference_id": "r", "candidate_ref": "forged"},
        {"reference_id": "r", "window_fingerprint": "forged"},
        {"reference_id": "r", "generation_id": "forged"},
        {"reference_id": "r", "index_root": "/tmp"},
        {"reference_id": "r", "vector": [1, 2]},
        {"reference_id": "r", "runtime": "fake"},
        {"reference_id": "r", "registry_commitment": "0" * 64},
        {"reference_id": "r", "provenance": {"window_fingerprint": "x"}},
    ):
        assert not _valid_arguments("search_by_video", forged)


def test_mcp_video_history_is_server_instance_local_and_wrong_key_abstains():
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    result = _video_result()
    one = VideoReferenceSessionHistory()
    two = VideoReferenceSessionHistory()
    identity = {key: value for key, value in result["hits"][0].items()
                if key in {"generation_id", "index_revision_id", "video_space_id",
                           "profile_fingerprint", "window_fingerprint", "source_revision_id"}}
    one.record_search(one.session_key, "VIDEO_REFERENCE", result)
    assert one.resolve(one.session_key, identity).status == "MATCHED"
    assert two.resolve(two.session_key, identity).status == "NOT_OBSERVED"
    reconnected = VideoReferenceSessionHistory()
    assert reconnected.resolve(reconnected.session_key, identity).status == "NOT_OBSERVED"
    assert one.resolve(None, identity).status == "NOT_OBSERVED"


def test_mcp_video_top_k_has_established_error_projection():
    import json
    from vip_fvs.mcp_server import _invoke_handler, _valid_arguments
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    assert _valid_arguments("search_by_video", {"reference_id": "r", "top_k": 1})
    assert not _valid_arguments("search_by_video", {"reference_id": "r", "top_k": 0})
    assert not _valid_arguments("search_by_video", {"reference_id": "r", "top_k": True})
    history = VideoReferenceSessionHistory()
    handler = build_search_by_video_reference_tool(
        object(), session_history=history,
        session_key=history.session_key, resolver_history={},
    )
    content, is_error = _invoke_handler(handler, {"reference_id": "r", "top_k": 0})
    assert is_error is True
    assert json.loads(content[0].text)["error_code"] == "INVALID_TOP_K"


def test_mcp_video_search_then_inspection_refreshes_same_canonical_history(monkeypatch):
    from vip_fvs import video_serving
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    history = VideoReferenceSessionHistory()
    projection = {}
    context = object()
    result = _video_result()
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *_args: result)
    search = build_search_by_video_reference_tool(
        context, session_history=history, session_key=history.session_key,
        resolver_history=projection,
    )
    search(reference_id="registered-ref", top_k=1)
    search.commit_session_history()
    from vip_fvs.visual_rag_contracts import LoadedServerVisualRagContext, TrustedIndexContext
    from vip_fvs.mcp_tools import build_visual_evidence_tool
    from vip_fvs import visual_rag_evidence

    observed = {}
    def fake_inspect(request, **kwargs):
        observed.update(kwargs["session_retrieval_history"])
        return ({"items": [], "budget": {"max_serialized_response_bytes": 100_000}}, [])
    monkeypatch.setattr(visual_rag_evidence, "inspect_visual_evidence", fake_inspect)
    loaded = LoadedServerVisualRagContext(
        index_context=TrustedIndexContext(),
        disclosure=__import__("vip_fvs.visual_rag_contracts", fromlist=["ServerDisclosureContext"]).ServerDisclosureContext(),
        artifact_root=None,
        binding_manifests=(),
    )
    inspect = build_visual_evidence_tool(
        loaded, session_history=projection,
        refresh_session_history=search.refresh_resolver_projection,
    )
    candidate = {
        "candidate_type": "VIDEO_WINDOW", "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4234-8234-123456789012", "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64, "window_fingerprint": "4" * 64,
        "source_revision_id": "source-revision-1", "occurrence_id": "occurrence-1",
        "source_sha256": "b" * 64, "selected_stream_index": 0,
        "coordinate_domain": "SYNTHETIC_PTS", "start_pts": 10,
        "end_pts_exclusive": 20, "timebase_num": 1, "timebase_den": 30,
    }
    response = inspect(candidates=[candidate])
    assert response["status"] == "OK"
    assert observed["4" * 64]["retrieval_history_status"] == "MATCHED"
    assert observed["4" * 64]["query_modality"] == "VIDEO_REFERENCE"


def test_mcp_video_discovery_requires_complete_validated_enabled_context(tmp_path, monkeypatch):
    from vip_fvs.mcp_tools import is_video_reference_context_enabled
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.mcp_server import _make_server
    import asyncio
    import json
    import mcp.types as types
    _fixture_config, _write = _context_fixture_helpers()

    config, commitment = _fixture_config(tmp_path)
    (tmp_path / "index").mkdir()
    valid = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert is_video_reference_context_enabled(valid) is True

    disabled_config = dict(config, enabled=False)
    disabled = load_synthetic_video_reference_context(
        _write(tmp_path, disabled_config, "disabled.json"),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    incompatible = __import__("dataclasses").replace(
        valid,
        startup_context=__import__("dataclasses").replace(valid.startup_context, allow_video_reference=False),
    )
    incompatible_binding = __import__("dataclasses").replace(
        valid,
        startup_context=__import__("dataclasses").replace(
            valid.startup_context, expected_profile_fingerprint="0" * 64,
        ),
    )
    incomplete = __import__("dataclasses").replace(valid, video_build_spec=None)
    calls = []
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda *args: calls.append(args) or _video_result(),
    )

    for context in (None, disabled, incomplete, incompatible, incompatible_binding, object()):
        assert is_video_reference_context_enabled(context) is False
        handlers = {"search_video": lambda **_: {"status": "OK"}}
        if is_video_reference_context_enabled(context):
            handlers["search_by_video"] = lambda **_: {"status": "OK"}
        server = _make_server(handlers)
        listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
        assert "search_by_video" not in {tool.name for tool in listed.tools}
        response = asyncio.run(server._request_handlers["tools/call"].handler(
            None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "fixture-video-1"})
        ))
        assert response.is_error is True
        assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert calls == []

    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    history = VideoReferenceSessionHistory()
    valid_search = build_search_by_video_reference_tool(
        valid, session_history=history, session_key=history.session_key, resolver_history={},
    )
    valid_server = _make_server(
        {"search_by_video": valid_search}, session_transport="single_peer_stdio",
    )
    enabled_result = asyncio.run(valid_server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "fixture-video-1"})
    ))
    assert enabled_result.is_error is False
    assert calls == [(valid, "fixture-video-1", 10)]


def test_mcp_video_route_fails_closed_for_unsupported_transport_before_history_use():
    import asyncio
    import json
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server

    calls = []
    history_refreshes = []
    def search(**_):
        calls.append("search")
        return {"status": "OK"}
    search.commit_session_history = lambda: calls.append("commit")
    search.discard_session_history = lambda: None
    def inspect(**_):
        return {"status": "OK"}
    inspect.set_video_history_refresh = lambda callback: history_refreshes.append(callback)
    server = _make_server(
        {"search_by_video": search, "inspect_visual_evidence": inspect},
        session_transport="unsupported-multiplexed",
    )
    assert history_refreshes == [None]
    listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" not in {tool.name for tool in listed.tools}
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "r"})
    ))
    assert response.is_error is True
    assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert calls == []


def test_mcp_video_serialization_failure_does_not_commit_history(monkeypatch):
    import asyncio
    import mcp.types as types
    from vip_fvs import video_serving
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    history = VideoReferenceSessionHistory()
    projection = {}
    result = _video_result()
    result["not_json_serializable"] = object()
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *_: result)
    search = build_search_by_video_reference_tool(
        object(), session_history=history, session_key=history.session_key,
        resolver_history=projection,
    )
    server = _make_server({"search_by_video": search}, session_transport="single_peer_stdio")
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "registered-ref"})
    ))
    assert response.is_error is True
    hit = result["hits"][0]
    identity = {key: hit[key] for key in (
        "generation_id", "index_revision_id", "video_space_id", "profile_fingerprint",
        "window_fingerprint", "source_revision_id",
    )}
    assert history.resolve(history.session_key, identity).status == "NOT_OBSERVED"


def test_mcp_video_registry_commitment_tampering_disables_tool(monkeypatch, tmp_path):
    import asyncio
    import json
    from dataclasses import replace
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import is_video_reference_context_enabled, build_search_by_video_reference_tool
    from vip_fvs.reference_admission import ServerReferenceRegistry
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    _fixture_config, _write = _context_fixture_helpers()

    config, commitment = _fixture_config(tmp_path)
    (tmp_path / "index").mkdir()
    context = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert is_video_reference_context_enabled(context) is True

    entries = dict(context.registry.entries)
    entries["fixture-video-1"] = replace(
        entries["fixture-video-1"], provenance_ref="replacement-provenance",
    )
    replacement_registry = ServerReferenceRegistry(
        allowed_roots=context.registry.allowed_roots,
        entries=entries,
    )
    tampered = replace(context, registry=replacement_registry)
    assert is_video_reference_context_enabled(tampered) is False

    p3_calls = []
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda *args: p3_calls.append(args) or _video_result(),
    )
    history = VideoReferenceSessionHistory()
    handlers = {"search_video": lambda **_: {"status": "OK"}}
    if is_video_reference_context_enabled(tampered):
        handlers["search_by_video"] = build_search_by_video_reference_tool(
            tampered,
            session_history=history,
            session_key=history.session_key,
            resolver_history={},
        )
    server = _make_server(handlers, session_transport="single_peer_stdio")
    listed = asyncio.run(
        server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams())
    )
    assert "search_by_video" not in {tool.name for tool in listed.tools}
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(
            name="search_by_video", arguments={"reference_id": "fixture-video-1"},
        ),
    ))
    assert response.is_error is True
    assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert p3_calls == []


def test_validated_context_registers_video_handler_through_product_builder(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from vip_fvs import video_serving
    from vip_fvs.mcp_tools import build_product_handlers
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    _fixture_config, _write = _context_fixture_helpers()

    config, commitment = _fixture_config(tmp_path)
    (tmp_path / "index").mkdir()
    context = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert context is not None
    monkeypatch.setattr(
        "vip_fvs.trusted_discovery_context.build_trusted_discovery_context",
        lambda **_: SimpleNamespace(),
    )
    history = VideoReferenceSessionHistory()
    sibling_history = VideoReferenceSessionHistory()
    resolver_projection = {}
    sibling_projection = {}
    result = _video_result()
    result["query_provenance"]["original_query"] = "synthetic query"
    service_calls = []
    monkeypatch.setattr(
        video_serving,
        "search_by_video_reference",
        lambda *args: service_calls.append(args) or result,
    )

    handlers = build_product_handlers(
        video_reference_context=context,
        video_reference_session_history=history,
        session_history=resolver_projection,
    )
    sibling_handlers = build_product_handlers(
        video_reference_context=context,
        video_reference_session_history=sibling_history,
        session_history=sibling_projection,
    )

    search = handlers["search_by_video"]
    sibling_search = sibling_handlers["search_by_video"]
    assert callable(search)
    assert callable(search.refresh_resolver_projection)
    assert callable(search.commit_session_history)
    assert search(reference_id="fixture-video-1", top_k=1) == result
    search.commit_session_history()
    assert service_calls == [(context, "fixture-video-1", 1)]

    hit = result["hits"][0]
    identity = {
        key: hit[key] for key in (
            "generation_id", "index_revision_id", "video_space_id",
            "profile_fingerprint", "window_fingerprint", "source_revision_id",
        )
    }
    resolved = history.resolve(history.session_key, identity)
    assert resolved.status == "MATCHED"
    assert resolved.record["original_query"] == "synthetic query"
    assert resolved.record["rank"] == 1
    search.refresh_resolver_projection()
    assert resolver_projection["4" * 64]["retrieval_history_status"] == "MATCHED"
    sibling_search.refresh_resolver_projection()
    assert sibling_projection == {}
    assert sibling_history.resolve(sibling_history.session_key, identity).status == "NOT_OBSERVED"


def test_bridge_video_search_history_is_available_to_inspection_without_rewriting_pts(monkeypatch):
    """P3 inspection is a test double; this verifies only P4 Bridge history handoff."""
    import json
    from vip_fvs.bridge import BridgeServer
    from vip_fvs import video_serving

    monkeypatch.setattr("vip_fvs.mcp_tools.is_video_reference_context_enabled", lambda value: value == "enabled")
    result = _video_result()
    result["hits"][0].update({
        "selected_stream_index": 2,
        "coordinate_domain": "SOURCE_PTS",
        "start_pts": 900,
        "end_pts_exclusive": 1200,
        "timebase_num": 1,
        "timebase_den": 90000,
    })
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *_: result)
    server = BridgeServer(object(), video_reference_context="enabled")
    observed = {}

    def mocked_p3_inspection(*, candidates, **_kwargs):
        # Mock is only at the P3 inspection boundary; P4 retained-history projection is real.
        server._search_by_video.refresh_resolver_projection()
        observed.update(server._session_history)
        return {"status": "OK", "candidates": candidates}

    server._inspect_visual_evidence = mocked_p3_inspection
    searched = json.loads(server.handle_line(_bridge_line(
        "search_by_video", {"reference_id": "registered-ref"}, "search-1",
    )))
    returned_hit = searched["result"]["hits"][0]
    assert {key: returned_hit[key] for key in (
        "selected_stream_index", "coordinate_domain", "start_pts",
        "end_pts_exclusive", "timebase_num", "timebase_den",
    )} == {
        "selected_stream_index": 2, "coordinate_domain": "SOURCE_PTS",
        "start_pts": 900, "end_pts_exclusive": 1200,
        "timebase_num": 1, "timebase_den": 90000,
    }

    inspected = json.loads(server.handle_line(_bridge_line(
        "inspect_visual_evidence", {"candidates": [{
            "candidate_type": "VIDEO_WINDOW", **{
                key: returned_hit[key] for key in (
                    "generation_id", "revision_id", "video_space_id", "profile_fingerprint",
                    "window_fingerprint", "source_revision_id", "occurrence_id",
                    "selected_stream_index", "coordinate_domain", "start_pts",
                    "end_pts_exclusive", "timebase_num", "timebase_den",
                )
            },
        }]}, "inspect-1",
    )))
    assert inspected["status"] == "OK"
    assert observed["4" * 64]["retrieval_history_status"] == "MATCHED"
    assert observed["4" * 64]["query_modality"] == "VIDEO_REFERENCE"
