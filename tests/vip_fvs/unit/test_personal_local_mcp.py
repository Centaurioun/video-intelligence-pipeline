from datetime import datetime, timedelta

import pytest


pytest.importorskip("mcp")


def _video_search_result_with_source_revision(source_revision_id):
    from persistent_local_index.video_persistence import VideoWindowOccurrence
    from vip_fvs.video_retrieval import VideoWindowSearchHit, VideoWindowSearchResult

    binding = VideoWindowOccurrence(
        occurrence_id="occurrence-one", source_revision_id=source_revision_id,
        authorization_ref="private-local-auth-ref", temporal_binding_sha256="d" * 64,
    )
    hit = VideoWindowSearchHit(
        rank=1, score=0.9, generation_id="generation-one", revision_id="revision-one",
        video_space_id="video-space-one", profile_fingerprint="f" * 64,
        vector_row_id=1, expected_ordinal=0, window_fingerprint="a" * 64,
        source_sha256="b" * 64, stream_index=0, start_pts=0, end_pts_exclusive=30,
        timebase_num=1, timebase_den=30, occurrence_bindings=(binding,), frames=(),
        policy={}, processor_receipt={}, evidence_class="MATCHED", binding_eligible=False,
    )
    return VideoWindowSearchResult(
        query="synthetic query", generation_id="generation-one", revision_id="revision-one",
        video_space_id="video-space-one", profile_fingerprint="f" * 64, hits=(hit,),
    )


def test_personal_local_mcp_capability_is_absent_without_open_session():
    from vip_fvs.mcp_server import _TOOLS, _enabled_tool_specs, _valid_arguments

    handlers = {}
    names = {tool.name for tool in _TOOLS}
    assert "search_personal_local" in names
    assert "search_personal_local" not in {
        tool.name for tool in _enabled_tool_specs(handlers)
    }
    assert _valid_arguments("search_personal_local", {"query": "door", "top_k": 2})
    assert not _valid_arguments("search_personal_local", {"query": "door", "top_k": 2, "session_id": "x"})


def test_personal_local_handler_projects_safe_source_attributed_hits(monkeypatch, tmp_path):
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    auth, *_fixture, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=2, constructor_budget=2,
    )
    try:
        handler = build_personal_local_search_tool(session)
        result = handler(query="find the blue door", top_k=1)
        assert result["status"] in {"OK", "NO_MATCH"}
        assert result["operation"] == "personal-local-search"
        assert result["target"]["generation_id"] == auth.generation_id
        assert result["evidence"]["query_sha256"]
        assert all("source_path" not in hit and "frames" not in hit for hit in result["hits"])
        assert str(tmp_path) not in repr(result)
    finally:
        session.close()


def test_personal_local_handler_sanitizes_session_errors(monkeypatch, tmp_path):
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    _auth, *_fixture, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    session.close()
    handler = build_personal_local_search_tool(session)
    result = handler(query="after close", top_k=1)
    assert result == {
        "status": "ERROR", "error_code": "SESSION_CLOSED", "hits": [],
    }
    assert str(tmp_path) not in repr(result)


def test_personal_local_handler_fails_closed_on_profile_identity_change(monkeypatch, tmp_path):
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    _auth, _startup, _completion, _state_root, identity_path, *_rest, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    try:
        identity_path.write_bytes(b'{"different":"profile"}')
        result = build_personal_local_search_tool(session)(query="must refuse", top_k=1)
        assert result["status"] == "ERROR"
        assert result["error_code"] == "SESSION_MODEL_IDENTITY_DIGEST_MISMATCH"
        assert str(tmp_path) not in repr(result)
    finally:
        session.close()


def test_personal_local_handler_refuses_expired_parent_before_any_query(monkeypatch, tmp_path):
    import vip_fvs.personal_local_search_session as session_module
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    _auth, _startup, _completion, state_root, _identity_path, _runtime, calls, _paths, _children, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    real_datetime = session_module.datetime

    class ExpiredDateTime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return real_datetime.now(tz) + timedelta(days=1)

    try:
        monkeypatch.setattr(session_module, "datetime", ExpiredDateTime)
        result = build_personal_local_search_tool(session)(query="expired query", top_k=1)
        assert result == {
            "status": "ERROR", "error_code": "SESSION_AUTHORIZATION_EXPIRED", "hits": [],
        }
        assert calls == {"query": 0, "video": 0}
        session_dir = state_root / "personal-local-search-attempts" / "sessions" / session.session_id
        assert list(session_dir.glob("debit-*.json")) == []
        assert str(tmp_path) not in repr(result)
    finally:
        session.close()


def test_personal_local_mcp_preserves_sha256_source_revision_projection(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    *_fixture, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    source_revision_id = "sha256:" + "c" * 64
    raw_result = _video_search_result_with_source_revision(source_revision_id)
    monkeypatch.setattr(
        session, "search",
        lambda _query, *, top_k: (raw_result, SimpleNamespace(
            query_sha256="e" * 64, top_k=top_k, hit_count=1,
        )),
    )
    try:
        result = build_personal_local_search_tool(session)(query="synthetic", top_k=1)
        assert result["status"] == "OK"
        binding = result["hits"][0]["occurrence_bindings"][0]
        assert binding["source_revision_id"] == source_revision_id
        assert set(binding) == {
            "occurrence_id", "source_revision_id", "temporal_binding_sha256",
        }
        assert "authorization_ref" not in binding
    finally:
        session.close()


def test_personal_local_mcp_refuses_unsafe_source_revision_identifier(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    *_fixture, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    raw_result = _video_search_result_with_source_revision("https://example.test/revision")
    monkeypatch.setattr(
        session, "search",
        lambda _query, *, top_k: (raw_result, SimpleNamespace(
            query_sha256="e" * 64, top_k=top_k, hit_count=1,
        )),
    )
    try:
        result = build_personal_local_search_tool(session)(query="synthetic", top_k=1)
        assert result == {
            "status": "ERROR",
            "error_code": "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER",
            "hits": [],
        }
        assert "example.test" not in repr(result)
    finally:
        session.close()


def test_personal_local_mcp_schema_is_query_and_bounded_top_k_only():
    from vip_fvs.mcp_server import _TOOLS

    tool = next(tool for tool in _TOOLS if tool.name == "search_personal_local")
    schema = tool.inputSchema
    assert set(schema["properties"]) == {"query", "top_k"}
    assert schema["required"] == ["query"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["top_k"]["minimum"] == 1
    assert schema["properties"]["top_k"]["maximum"] <= 100


def test_mcp_main_opens_only_pinned_existing_session_and_passes_it_to_server(
    monkeypatch, tmp_path,
):
    import asyncio
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs import mcp_server

    auth, startup, completion_raw, _state_root, _identity_path, *_rest, initialized_session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    authorization_path = tmp_path / "session-authorization.json"
    startup_path = tmp_path / "startup.json"
    completion_path = tmp_path / "completion.json"
    authorization_path.write_bytes(auth._raw)
    startup_path.write_bytes(startup.to_canonical_bytes())
    completion_path.write_bytes(completion_raw)
    captured = {}
    monkeypatch.setattr(mcp_server, "_build_server", lambda args, **kwargs: captured.update(kwargs) or object())
    monkeypatch.setattr(mcp_server, "_serve", lambda _server: asyncio.sleep(0))

    try:
        result = mcp_server.main([
            "--manifest", str(tmp_path / "manifest.json"),
            "--index-root", str(tmp_path / "index"),
            "--fake-embedder",
            "--personal-local-search-session-authorization", str(authorization_path),
            "--expected-personal-local-search-session-authorization-sha256", auth.sha256,
            "--personal-local-search-startup", str(startup_path),
            "--personal-local-search-completion", str(completion_path),
        ])
        assert result == 0
        opened = captured["personal_local_search_session"]
        assert opened.session_id == auth.session_id
        assert opened is not initialized_session
        assert opened._closed is True
    finally:
        initialized_session.close()
