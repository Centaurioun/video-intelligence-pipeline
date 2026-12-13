import json
from types import SimpleNamespace

from vip_fvs.bridge import BridgeServer, _identity_playback_response, main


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
            occurrence_id="occurrence-1", source_revision_id="source-revision-1",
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
        "timebase_den": 30000, "occurrences": [{
            "occurrence_id": "occurrence-1", "source_revision_id": "source-revision-1",
        }],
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
    assert "--personal-local-library-search-authorization-record" in output
    assert "--expected-personal-local-library-search-authorization-sha256" in output


def test_aggregate_library_operation_is_unavailable_without_startup_authority():
    request = json.dumps({"protocol_version": 1, "request_id": "aggregate-absent",
        "operation": "search_personal_local_library", "arguments": {"query": "query"}}).encode()
    response = json.loads(BridgeServer(object()).handle_line(request))
    assert response["status"] == "UNAVAILABLE"
    assert response["result"] == {
        "status": "UNAVAILABLE", "error_code": "PERSONAL_LOCAL_LIBRARY_SESSION_UNAVAILABLE", "hits": [],
    }


def test_aggregate_library_operation_rejects_caller_supplied_authority():
    request = json.dumps({"protocol_version": 1, "request_id": "aggregate-invalid",
        "operation": "search_personal_local_library",
        "arguments": {"query": "query", "authorization": "caller-grant"}}).encode()
    response = json.loads(BridgeServer(object()).handle_line(request))
    assert response["status"] == "ERROR"
    assert response["error_code"] == "BRIDGE_ARGUMENTS_INVALID"


def test_identity_playback_response_attests_resolver_backed_manifest_mapping(monkeypatch, tmp_path):
    from vip_fvs import discovery_service

    calls = []
    monkeypatch.setattr(
        discovery_service, "resolve_source_identity_playback",
        lambda context, occurrence_id: calls.append((context, occurrence_id)) or tmp_path / "source.mp4",
    )
    context = SimpleNamespace(manifest=SimpleNamespace(entries=(SimpleNamespace(
        occurrence_id="occurrence-verified", revision_id="source-revision-1",
        occurrence_identity_state="VERIFIED", custody_state="PRESERVED",
    ),)))
    response = _identity_playback_response(
        context, "occurrence-verified", expected_source_revision_id="source-revision-1",
    )

    assert calls[0][1] == "occurrence-verified"
    assert response == {
        "status": "OK", "availability": "AVAILABLE",
        "occurrence_id": "occurrence-verified", "occurrence_identity_state": "VERIFIED",
        "custody_state": "PRESERVED", "source_revision_id": "source-revision-1",
        "source_locator": str(tmp_path / "source.mp4"),
        "playback_identity_continuity": "NOT_ESTABLISHED",
    }


def test_identity_playback_response_withholds_locator_and_mapping_when_resolver_refuses(monkeypatch):
    from vip_fvs import discovery_service

    def refuse(_context, _occurrence_id):
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")

    monkeypatch.setattr(discovery_service, "resolve_source_identity_playback", refuse)
    response = _identity_playback_response(object(), "ambiguous-or-unverified")

    assert response["status"] == "UNAVAILABLE"
    assert response["availability"] == "UNAVAILABLE"
    assert response["source_locator"] is None
    assert "occurrence_identity_state" not in response
    assert "custody_state" not in response


def test_identity_playback_response_refuses_ambiguous_or_revision_mismatched_manifest_mapping(monkeypatch, tmp_path):
    from vip_fvs import discovery_service

    monkeypatch.setattr(discovery_service, "resolve_source_identity_playback", lambda *_: tmp_path / "source.mp4")
    verified = SimpleNamespace(
        occurrence_id="occurrence-verified", revision_id="source-revision-1",
        occurrence_identity_state="VERIFIED", custody_state="PRESERVED",
    )
    duplicate = SimpleNamespace(
        occurrence_id="occurrence-verified", revision_id="source-revision-2",
        occurrence_identity_state="VERIFIED", custody_state="PRESERVED",
    )
    ambiguous = _identity_playback_response(
        SimpleNamespace(manifest=SimpleNamespace(entries=(verified, duplicate))),
        "occurrence-verified", expected_source_revision_id="source-revision-1",
    )
    mismatched_revision = _identity_playback_response(
        SimpleNamespace(manifest=SimpleNamespace(entries=(verified,))),
        "occurrence-verified", expected_source_revision_id="different-revision",
    )

    for response in (ambiguous, mismatched_revision):
        assert response["status"] == "UNAVAILABLE"
        assert response["source_locator"] is None
        assert "source_revision_id" not in response


def test_source_identity_playback_operation_returns_resolver_verified_mapping(monkeypatch, tmp_path):
    from vip_fvs import discovery_service

    context = SimpleNamespace(manifest=SimpleNamespace(entries=(SimpleNamespace(
        occurrence_id="occurrence-verified", revision_id="source-revision-1",
        occurrence_identity_state="VERIFIED", custody_state="PRESERVED",
    ),)))
    monkeypatch.setattr(
        discovery_service, "resolve_source_identity_playback",
        lambda _context, _occurrence_id: tmp_path / "verified.mp4",
    )
    request = json.dumps({
        "protocol_version": 1, "request_id": "mapping-1", "operation": "source_identity_playback",
        "arguments": {"occurrence_id": "occurrence-verified", "source_revision_id": "source-revision-1"},
    }).encode()

    response = json.loads(BridgeServer(context).handle_line(request))

    assert response["status"] == "OK"
    assert response["result"]["availability"] == "AVAILABLE"
    assert response["result"]["occurrence_id"] == "occurrence-verified"
    assert response["result"]["occurrence_identity_state"] == "VERIFIED"
    assert response["result"]["custody_state"] == "PRESERVED"
    assert response["result"]["source_revision_id"] == "source-revision-1"
    assert response["result"]["source_locator"] == str(tmp_path / "verified.mp4")
    assert response["result"]["playback_identity_continuity"] == "NOT_ESTABLISHED"
