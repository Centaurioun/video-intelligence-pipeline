"""MCP adapter contracts for the P4 VIDEO_REFERENCE route."""
from __future__ import annotations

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
    enabled = _make_server({"search_by_video": lambda **_: {"status": "OK"}})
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
