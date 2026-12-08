"""Bridge contracts for the P4 VIDEO_REFERENCE route."""
from __future__ import annotations

import json


def _result():
    return {
        "status": "OK",
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4234-8234-123456789012",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "query_provenance": {"query_modality": "VIDEO_REFERENCE", "reference_id": "video-ref"},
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
        }],
    }


def _line(operation, arguments, request_id="bridge-1"):
    return json.dumps({
        "protocol_version": 1, "request_id": request_id,
        "operation": operation, "arguments": arguments,
    }).encode()


def test_disabled_bridge_hides_route_and_preserves_unknown_operation(monkeypatch):
    from vip_fvs.bridge import BridgeServer

    monkeypatch.setattr("vip_fvs.mcp_tools.is_video_reference_context_enabled", lambda _: False)
    server = BridgeServer(object())
    assert "search_by_video" not in server.operations
    response = json.loads(server.handle_line(_line("search_by_video", {"reference_id": "r"})))
    assert response["status"] == "ERROR"
    assert response["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"


def test_enabled_bridge_delegates_exact_fields_and_commits_instance_history(monkeypatch):
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    from vip_fvs import video_serving

    monkeypatch.setattr("vip_fvs.mcp_tools.is_video_reference_context_enabled", lambda value: value == "enabled")
    calls = []
    monkeypatch.setattr(
        video_serving, "search_by_video_reference",
        lambda *args: calls.append(args) or _result(),
    )
    first = BridgeServer(object(), video_reference_context="enabled")
    second = BridgeServer(object(), video_reference_context="enabled")

    assert "search_by_video" in first.operations
    response = json.loads(first.handle_line(_line("search_by_video", {"reference_id": "video-ref", "top_k": 7})))
    assert response["status"] == "OK"
    assert response["result"] == _result()
    assert calls == [("enabled", "video-ref", 7)]
    assert isinstance(first._video_reference_session_history, VideoReferenceSessionHistory)
    key = first._video_reference_session_history.session_key
    identity = _result()["hits"][0]
    assert first._video_reference_session_history.resolve(key, identity).status == "MATCHED"
    other_key = second._video_reference_session_history.session_key
    assert second._video_reference_session_history.resolve(other_key, identity).status == "NOT_OBSERVED"


def test_enabled_bridge_rejects_extra_arguments_and_keeps_jsonl_error_envelope(monkeypatch):
    from vip_fvs.bridge import BridgeServer

    monkeypatch.setattr("vip_fvs.mcp_tools.is_video_reference_context_enabled", lambda value: value == "enabled")
    server = BridgeServer(object(), video_reference_context="enabled")
    response = json.loads(server.handle_line(_line(
        "search_by_video", {"reference_id": "r", "top_k": 2, "session_key": "forged"}, "req-9"
    )))
    assert response == {
        "protocol_version": 1,
        "request_id": "req-9",
        "status": "ERROR",
        "error_code": "BRIDGE_ARGUMENTS_INVALID",
    }
