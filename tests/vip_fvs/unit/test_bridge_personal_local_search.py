import json
from types import SimpleNamespace

from vip_fvs.bridge import BridgeServer, main


def _request(arguments, *, request_id="personal-1"):
    return json.dumps({
        "protocol_version": 1,
        "request_id": request_id,
        "operation": "search_personal_local",
        "arguments": arguments,
    }).encode()


def test_personal_local_bridge_uses_injected_session_and_preserves_ranked_source_pts():
    hit = SimpleNamespace(
        rank=2, score=0.875, generation_id="generation-1", revision_id="revision-1",
        video_space_id="video-space-1", profile_fingerprint="profile-1", vector_row_id=4,
        expected_ordinal=4, window_fingerprint="window-4", source_sha256="a" * 64,
        stream_index=3, start_pts=9001, end_pts_exclusive=18001, timebase_num=1001,
        timebase_den=30000, occurrence_bindings=(SimpleNamespace(
            occurrence_id="occurrence-1", source_revision_id="revision-1",
        ),), evidence_class="MATCHED", binding_eligible=False,
    )

    class AcceptedSession:
        def __init__(self):
            self.calls = []
            self.closed = False

        def search(self, query, *, top_k):
            self.calls.append((query, top_k))
            return SimpleNamespace(query=query, hits=(hit,)), SimpleNamespace(
                query_attempt_id="attempt-1", generation_id="generation-1",
                revision_id="revision-1", hit_count=1,
            )

        def close(self):
            self.closed = True

    session = AcceptedSession()
    server = BridgeServer(object(), personal_local_session=session)
    response = json.loads(server.handle_line(_request({"query": "find the turn", "top_k": 4})))

    assert response["status"] == "OK"
    assert response["result"]["status"] == "OK"
    assert response["result"]["query"] == "find the turn"
    assert response["result"]["hits"] == [{
        "rank": 2, "score": 0.875, "generation_id": "generation-1", "revision_id": "revision-1",
        "video_space_id": "video-space-1", "vector_row_id": 4, "expected_ordinal": 4,
        "window_fingerprint": "window-4", "source_sha256": "a" * 64, "stream_index": 3,
        "start_pts": 9001, "end_pts_exclusive": 18001, "timebase_num": 1001,
        "timebase_den": 30000, "occurrence_ids": ["occurrence-1"],
        "evidence_class": "MATCHED", "binding_eligible": False,
        "playback_state": "NOT_REQUESTED",
    }]
    assert response["result"]["evidence"]["query_attempt_id"] == "attempt-1"
    assert session.calls == [("find the turn", 4)]
    server.close()
    assert session.closed


def test_personal_local_bridge_is_unavailable_without_injected_session():
    response = json.loads(BridgeServer(object()).handle_line(_request({"query": "query"})))
    assert response["status"] == "UNAVAILABLE"
    assert response["result"]["error_code"] == "PERSONAL_LOCAL_SESSION_UNAVAILABLE"
    assert response["result"]["hits"] == []


def test_personal_local_bridge_rejects_authority_fields_without_querying_session():
    class AcceptedSession:
        def search(self, *_args, **_kwargs):
            raise AssertionError("invalid caller arguments must be rejected before session use")

    response = json.loads(BridgeServer(object(), personal_local_session=AcceptedSession()).handle_line(
        _request({"query": "query", "session_id": "caller-selected", "authorization": "caller-grant"})
    ))
    assert response["status"] == "ERROR"
    assert response["error_code"] == "BRIDGE_ARGUMENTS_INVALID"


def test_bridge_parser_registers_all_shared_personal_local_startup_arguments(capsys):
    try:
        main(["--help"])
    except SystemExit as exc:
        assert exc.code == 0
    else:
        raise AssertionError("--help should exit after printing the parser")
    output = capsys.readouterr().out
    assert "--personal-local-search-session-authorization" in output
    assert "--expected-personal-local-search-session-authorization-sha256" in output
    assert "--personal-local-search-startup" in output
    assert "--personal-local-search-completion" in output
