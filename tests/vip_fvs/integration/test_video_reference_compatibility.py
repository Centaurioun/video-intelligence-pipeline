"""Mocked P3-boundary compatibility checks for the three VIDEO_REFERENCE adapters.

These tests verify dispatch and envelope preservation only.  The mocked P3
result is synthetic contract data; real retrieval and composed CLI loading are
NOT_OBSERVED here and remain for the later dependency-complete lane follow-up.
"""
from __future__ import annotations

import asyncio
import json

import pytest

pytest.importorskip("mcp")


def _p3_result() -> dict[str, object]:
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
            "source_revision_id": "query-source-revision",
            "source_sha256": "b" * 64,
            "query_stream_index": 1,
            "query_start_pts": 901,
            "query_end_pts_exclusive": 1802,
            "query_timebase_num": 1,
            "query_timebase_den": 90000,
            "processor_receipt": {"evidence_scope": "preflight", "processor_tensor_sha256": "c" * 64},
        },
        "representation_kind": "VIDEO_WINDOW",
        "hits": [{
            "representation_kind": "VIDEO_WINDOW",
            "generation_id": "1" * 64,
            "revision_id": "12345678-1234-4234-8234-123456789012",
            "video_space_id": "2" * 64,
            "profile_fingerprint": "3" * 64,
            "window_fingerprint": "4" * 64,
            "source_sha256": "d" * 64,
            "occurrence_bindings": [{"source_revision_id": "source-revision-1", "occurrence_id": "occurrence-1"}],
            "stream_index": 0,
            "start_pts": 3003,
            "end_pts_exclusive": 6006,
            "timebase_num": 1,
            "timebase_den": 30000,
            "rank": 1,
            "score": 0.9,
            "processor_receipt": {"evidence_scope": "forward_bound", "processor_tensor_sha256": "e" * 64},
        }, {
            "representation_kind": "VIDEO_WINDOW",
            "generation_id": "1" * 64,
            "revision_id": "12345678-1234-4234-8234-123456789012",
            "video_space_id": "2" * 64,
            "profile_fingerprint": "3" * 64,
            "window_fingerprint": "6" * 64,
            "source_sha256": "f" * 64,
            "occurrence_bindings": [{"source_revision_id": "source-revision-2", "occurrence_id": "occurrence-2"}],
            "stream_index": 2,
            "start_pts": 6006,
            "end_pts_exclusive": 9009,
            "timebase_num": 1,
            "timebase_den": 30000,
            "rank": 2,
            "score": 0.8,
            "processor_receipt": {"evidence_scope": "forward_bound", "processor_tensor_sha256": "7" * 64},
        }],
    }


def _semantic_projection(payload: dict[str, object]) -> dict[str, object]:
    return {
        "status": payload["status"],
        "generation_id": payload["generation_id"],
        "revision_id": payload["revision_id"],
        "video_space_id": payload["video_space_id"],
        "profile_fingerprint": payload["profile_fingerprint"],
        "query_provenance": payload["query_provenance"],
        "hits": [{
            "candidate_type": hit["representation_kind"],
            "generation_id": hit["generation_id"],
            "revision_id": hit["revision_id"],
            "video_space_id": hit["video_space_id"],
            "profile_fingerprint": hit["profile_fingerprint"],
            "window_fingerprint": hit["window_fingerprint"],
            "source_sha256": hit["source_sha256"],
            "occurrence_bindings": hit["occurrence_bindings"],
            "stream_index": hit["stream_index"],
            "start_pts": hit["start_pts"],
            "end_pts_exclusive": hit["end_pts_exclusive"],
            "timebase_num": hit["timebase_num"],
            "timebase_den": hit["timebase_den"],
            "rank": hit["rank"],
            "processor_receipt": hit["processor_receipt"],
        } for hit in payload["hits"]],
        "query_source_revision_id": payload["query_provenance"]["source_revision_id"],
        "query_source_sha256": payload["query_provenance"]["source_sha256"],
        "query_stream_index": payload["query_provenance"]["query_stream_index"],
        "query_pts": (
            payload["query_provenance"]["query_start_pts"],
            payload["query_provenance"]["query_end_pts_exclusive"],
            payload["query_provenance"]["query_timebase_num"],
            payload["query_provenance"]["query_timebase_den"],
        ),
    }


def test_cli_mcp_bridge_dispatch_and_normalized_semantics_match(monkeypatch, capsys):
    from vip_fvs import cli, video_serving
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    p3_result = _p3_result()
    trusted_context = object()
    calls: list[tuple[object, str, int]] = []

    def mocked_p3(context: object, reference_id: str, top_k: int):
        calls.append((context, reference_id, top_k))
        return p3_result

    monkeypatch.setattr(video_serving, "search_by_video_reference", mocked_p3)
    monkeypatch.setattr(cli, "_load_cli_video_reference_context", lambda: trusted_context)
    with pytest.raises(SystemExit) as cli_help:
        cli.main(["--help"])
    assert cli_help.value.code == 0
    assert "search-by-video" in capsys.readouterr().out
    cli_status = cli.main([
        "search-by-video", "--reference-id", "registered-ref", "--top-k", "4",
    ])
    cli_payload = json.loads(capsys.readouterr().out)
    assert cli_status == 0

    history = VideoReferenceSessionHistory()
    mcp_handler = build_search_by_video_reference_tool(
        trusted_context,
        session_history=history,
        session_key=history.session_key,
        resolver_history={},
    )
    server = _make_server({"search_by_video": mcp_handler}, session_transport="single_peer_stdio")
    mcp_call = server._request_handlers["tools/call"].handler
    import mcp.types as types

    mcp_list = asyncio.run(server._request_handlers["tools/list"].handler(
        None, types.PaginatedRequestParams(),
    ))
    assert "search_by_video" in {tool.name for tool in mcp_list.tools}

    mcp_response = asyncio.run(mcp_call(
        None,
        types.CallToolRequestParams(
            name="search_by_video", arguments={"reference_id": "registered-ref", "top_k": 4},
        ),
    ))
    mcp_payload = json.loads(mcp_response.content[0].text)

    monkeypatch.setattr("vip_fvs.mcp_tools.is_video_reference_context_enabled", lambda value: value is trusted_context)
    bridge = BridgeServer(object(), video_reference_context=trusted_context)
    assert "search_by_video" in bridge.operations
    bridge_response = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1,
        "request_id": "compatibility-request",
        "operation": "search_by_video",
        "arguments": {"reference_id": "registered-ref", "top_k": 4},
    }).encode()))
    bridge_payload = bridge_response["result"]

    assert calls == [(trusted_context, "registered-ref", 4)] * 3
    assert bridge_response["protocol_version"] == 1
    assert bridge_response["request_id"] == "compatibility-request"
    assert bridge_response["status"] == "OK"
    expected = _semantic_projection(p3_result)
    assert _semantic_projection(cli_payload) == expected
    assert _semantic_projection(mcp_payload) == expected
    assert _semantic_projection(bridge_payload) == expected
    assert cli_payload["retrieval_provenance"] == "NOT_OBSERVED"
    assert expected["query_source_sha256"] != expected["hits"][0]["source_sha256"]
    assert expected["hits"][0]["rank"] == 1
    assert expected["hits"][1]["rank"] == 2
    history_identity = {
        "generation_id": p3_result["hits"][0]["generation_id"],
        "index_revision_id": p3_result["hits"][0]["revision_id"],
        "video_space_id": p3_result["hits"][0]["video_space_id"],
        "profile_fingerprint": p3_result["hits"][0]["profile_fingerprint"],
        "window_fingerprint": p3_result["hits"][0]["window_fingerprint"],
        **p3_result["hits"][0]["occurrence_bindings"][0],
    }
    assert history.resolve(history.session_key, history_identity).status == "MATCHED"
    assert bridge._video_reference_session_history.resolve(
        bridge._video_reference_session_history.session_key, history_identity
    ).status == "MATCHED"


def test_mcp_discovery_and_dispatch_use_exact_route_arguments(monkeypatch):
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server

    observed: list[dict[str, object]] = []
    server = _make_server(
        {"search_by_video": lambda **kwargs: observed.append(kwargs) or _p3_result()},
        session_transport="single_peer_stdio",
    )
    listed = asyncio.run(server._request_handlers["tools/list"].handler(
        None, types.PaginatedRequestParams(),
    ))
    assert "search_by_video" in {tool.name for tool in listed.tools}
    result = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(
            name="search_by_video", arguments={"reference_id": "registered-ref", "top_k": 2},
        ),
    ))
    assert result.is_error is False
    assert observed == [{"reference_id": "registered-ref", "top_k": 2}]

