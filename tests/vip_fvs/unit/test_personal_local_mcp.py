from datetime import datetime, timedelta

import pytest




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
    assert "search_personal_local_library" in names
    assert "search_personal_local_library" not in {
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


def test_personal_local_library_tool_consumes_shared_lease_and_projects_full_identity(tmp_path):
    import hashlib

    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.mcp_tools import build_personal_local_library_search_tool
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )

    state_root = tmp_path / "state"
    state_root.mkdir()
    direct_identity = tmp_path / "direct-modality.json"
    direct_identity.write_bytes(b"synthetic direct modality identity")
    authorization_value = _authorization(_root=state_root, _direct_path=direct_identity)
    authorization_raw = canonical_bytes(authorization_value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        authorization_raw,
        expected_sha256=hashlib.sha256(authorization_raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=authorization,
        directory=tmp_path / "sessions" / "library",
        initialize=True,
    )

    class SyntheticExecutor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome(
                "COMPLETED", constructor_entries=1,
                query_encoding_attempts=1, query_encoding_successes=1,
            )
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id,
                snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=authorization_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=0.875, generation_id="generation-a",
                    revision_id="revision-a", row_id=3, expected_ordinal=0,
                    window_fingerprint="window-fingerprint", occurrence_id="occurrence-a",
                    source_revision_id="source-revision-a", source_sha256="a" * 64,
                    stream_index=0, start_pts=90000, end_pts_exclusive=180000,
                    timebase_num=1, timebase_den=90000,
                    processor_receipt={"processor_id": "synthetic-processor", "version": 1},
                    policy={"sampling_policy_id": "fixture-policy", "version": 2},
                ),),
            )

    try:
        result = build_personal_local_library_search_tool(session, SyntheticExecutor())(
            query="find the moment", top_k=1,
        )
        assert result["status"] == "OK"
        assert result["snapshot_sha256"] == authorization_value["snapshot_sha256"]
        assert result["hits"][0] == {
            "rank": 1, "score": 0.875, "generation_id": "generation-a",
            "revision_id": "revision-a", "row_id": 3,
            "expected_ordinal": 0, "window_fingerprint": "window-fingerprint",
            "occurrence_id": "occurrence-a", "source_revision_id": "source-revision-a",
            "source_sha256": "a" * 64, "stream_index": 0,
            "start_pts": 90000, "end_pts_exclusive": 180000,
            "timebase_num": 1, "timebase_den": 90000,
            "processor_receipt": {"processor_id": "synthetic-processor", "version": 1},
            "policy": {"sampling_policy_id": "fixture-policy", "version": 2},
            "evidence_class": "MATCHED", "binding_eligible": False,
            "source_availability": "UNKNOWN",
            "source_availability_evidence": "NOT_OBSERVED",
        }
        import json
        assert json.loads(json.dumps(result))["hits"][0] == result["hits"][0]
        assert [entry["event"] for entry in session.read_ledger_for_test()] == [
            "RESERVED", "CONSTRUCTOR_CLAIMED", "CONSTRUCTOR_COMPLETED", "OUTCOME",
        ]
        assert str(tmp_path) not in repr(result)
    finally:
        session.close()


def test_personal_local_library_tool_requires_exact_aggregate_session():
    from vip_fvs.mcp_tools import build_personal_local_library_search_tool

    with pytest.raises(TypeError, match="LIBRARY_SEARCH_SESSION_REQUIRED"):
        build_personal_local_library_search_tool(object(), object())


def test_personal_local_library_tool_mcp_schema_has_query_and_bounded_top_k_only():
    from vip_fvs.mcp_server import _TOOLS, _valid_arguments

    tool = next(tool for tool in _TOOLS if tool.name == "search_personal_local_library")
    assert set(tool.inputSchema["properties"]) == {"query", "top_k"}
    assert tool.inputSchema["required"] == ["query"]
    assert tool.inputSchema["additionalProperties"] is False
    assert tool.inputSchema["properties"]["top_k"]["minimum"] == 1
    assert tool.inputSchema["properties"]["top_k"]["maximum"] <= 100
    assert _valid_arguments("search_personal_local_library", {"query": "door", "top_k": 2})
    assert not _valid_arguments("search_personal_local_library", {"query": "door", "session": "x"})


def test_mcp_aggregate_startup_reopens_only_pinned_authorization(monkeypatch, tmp_path):
    import hashlib
    from types import SimpleNamespace

    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs import mcp_server
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSessionAuthorization

    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2, model_revision="synthetic-revision",
        model_inventory_sha256="a" * 64, weights_sha256="b" * 64,
        processor_identity="SyntheticProcessor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64,
        effective_modality_config_sha256="e" * 64, runtime_lock_sha256="f" * 64,
        runtime_identity="synthetic-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="synthetic-encoder",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query",
        prompt_task="search result", prompt_text="task: search result | query: ",
        route_contract_id="route-v2", preprocessing_policy_id="preprocess-v2",
        capability_kind="POINT",
    )
    identity_path = tmp_path / "direct-modality.json"
    identity_raw = canonical_bytes(identity.canonical_record())
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    authorization_value = _authorization(_root=state_root, _direct_path=identity_path)
    authorization_raw = canonical_bytes(authorization_value)
    authorization_sha256 = hashlib.sha256(authorization_raw).hexdigest()
    authorization_path = tmp_path / "library-authorization.json"
    authorization_path.write_bytes(authorization_raw)
    captured = {}
    session = SimpleNamespace(close=lambda: None)

    monkeypatch.setattr(
        PersonalLocalLibrarySearchSessionAuthorization, "from_canonical_bytes",
        lambda raw, *, expected_sha256: (captured.update(auth=(raw, expected_sha256)) or SimpleNamespace(
            to_dict=lambda: authorization_value,
        )),
    )
    monkeypatch.setattr(
        "vip_fvs.personal_local_library_session.open_existing_authorized_library_session",
        lambda *, stable_authorization_record, expected_authorization_sha256:
            captured.update(open=(stable_authorization_record, expected_authorization_sha256)) or session,
    )
    monkeypatch.setattr(
        "vip_fvs.personal_local_library_search.PersonalLocalLibrarySearchExecutor",
        lambda **kwargs: captured.update(executor=kwargs) or object(),
    )
    args = SimpleNamespace(
        personal_local_library_search_authorization_record=str(authorization_path),
        expected_personal_local_library_search_authorization_sha256=authorization_sha256,
        personal_local_library_model_root=str(tmp_path / "models"),
        personal_local_library_model_revision="synthetic-revision",
        personal_local_library_weights_sha256="b" * 64,
        personal_local_library_processor_digest="c" * 64,
    )

    opened, executor = mcp_server._open_personal_local_library_search_from_transport_args(args)
    assert opened is session and executor is not None
    assert captured["open"] == (authorization_raw, authorization_sha256)
    assert captured["executor"]["state_root"] == state_root
    assert captured["executor"]["loader_request"]["direct_modality_identity"] == identity


def _resolved_video_candidate(
    window_fingerprint: str,
    occurrence_id: str,
    source_revision_id: str,
):
    from vip_fvs.visual_rag_contracts import (
        RationalTimebase,
        ResolvedCandidate,
        VideoWindowCandidateIdentity,
    )

    ident = VideoWindowCandidateIdentity(
        generation_id="1" * 64,
        revision_id="12345678-1234-4123-8123-123456789abc",
        video_space_id="2" * 64,
        profile_fingerprint="3" * 64,
        window_fingerprint=window_fingerprint,
        source_sha256="4" * 64,
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=90,
        timebase=RationalTimebase(1, 30),
        occurrence_id=occurrence_id,
    )
    return ResolvedCandidate(
        identity=ident,
        authoritative_source_revision_id=source_revision_id,
        authoritative_occurrence_id=occurrence_id,
        trusted_coordinate_domain="SYNTHETIC_PTS",
    )


def _video_hit(window_fingerprint: str, **overrides: object) -> dict[str, object]:
    hit: dict[str, object] = {
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4123-8123-123456789abc",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "window_fingerprint": window_fingerprint,
        "score": 0.92,
        "rank": 1,
    }
    hit.update(overrides)
    return hit


def test_sibling_occurrences_sharing_window_store_and_resolve_independently():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    wf = "a" * 64
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        session_history,
        query="sunset beach",
        response={"status": "OK", "hits": [
            _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1", rank=1, score=0.95),
            _video_hit("   ", occurrence_id="occ-invalid", source_revision_id="srev-x"),
        ]},
    )
    _record_session_retrieval_hits(
        session_history,
        query="coastal cliff",
        response={"status": "OK", "hits": [
            _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2", rank=3, score=0.81),
        ]},
    )

    assert set(session_history) == {(wf, "occ-1"), (wf, "occ-2")}
    ev1, ok1 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    ev2, ok2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), session_history)
    ev3, ok3 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-3", "srev-3"), session_history)
    assert (ok1, ev1["retrieval_history_status"], ev1["original_query"], ev1["rank"]) == (True, "AVAILABLE", "sunset beach", 1)
    assert (ok2, ev2["retrieval_history_status"], ev2["original_query"], ev2["rank"]) == (True, "AVAILABLE", "coastal cliff", 3)
    assert (ok3, ev3["retrieval_history_status"]) == (False, "NOT_OBSERVED")


def test_same_window_same_occurrence_conflict_is_fail_closed_within_session():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    wf = "b" * 64
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    occ1_hit = _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1")
    occ2_hit = _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2")
    _record_session_retrieval_hits(session_history, query="first query", response={"status": "OK", "hits": [occ1_hit, occ2_hit]})
    _record_session_retrieval_hits(session_history, query="conflicting query", response={"status": "OK", "hits": [occ1_hit]})
    _record_session_retrieval_hits(session_history, query="first query", response={"status": "OK", "hits": [occ1_hit]})

    assert session_history[(wf, "occ-1")] == {"retrieval_history_status": "AMBIGUOUS"}
    ev1, ok1 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    ev2, ok2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), session_history)
    assert (ok1, ev1["retrieval_history_status"], ev1["evidence_class"]) == (False, "AMBIGUOUS", None)
    assert (ok2, ev2["retrieval_history_status"]) == (True, "AVAILABLE")

    # Resetting/replacing the ephemeral session history clears prior session ambiguity.
    session_history.clear()
    _record_session_retrieval_hits(session_history, query="fresh session", response={"status": "OK", "hits": [occ1_hit]})
    ev1_fresh, ok1_fresh = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    assert (ok1_fresh, ev1_fresh["retrieval_history_status"], ev1_fresh["original_query"]) == (True, "AVAILABLE", "fresh session")


def test_legacy_window_key_fallback_resolves_when_no_compound_record_exists():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    wf = "c" * 64
    legacy_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        legacy_history,
        query="window level query",
        response={"status": "OK", "hits": [_video_hit(
            wf,
            occurrence_bindings=(
                {"occurrence_id": "occ-w1", "source_revision_id": "srev-w1"},
                {"occurrence_id": "occ-w2", "source_revision_id": "srev-w2"},
            ),
        )]},
    )
    assert set(legacy_history) == {wf}
    ev_w2, ok_w2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-w2", "srev-w2"), legacy_history)
    assert (ok_w2, ev_w2["retrieval_history_status"], ev_w2["original_query"]) == (True, "AVAILABLE", "window level query")


def test_legacy_fallback_never_attributes_other_occurrence_or_bypasses_ambiguity():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    wf = "d" * 64
    base_record = _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1")
    legacy_only: dict[str | tuple[str, str], dict[str, object]] = {
        wf: {
            "generation_id": base_record["generation_id"],
            "index_revision_id": base_record["revision_id"],
            "video_space_id": base_record["video_space_id"],
            "profile_fingerprint": base_record["profile_fingerprint"],
            "window_fingerprint": wf,
            "source_revision_id": "srev-1",
            "occurrence_id": "occ-1",
            "occurrence_bindings": (),
            "original_query": "occ1 legacy",
            "rank": 1,
        }
    }
    # Legacy window record for occ-1 must never attribute to occ-2.
    ev_other, ok_other = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), legacy_only)
    assert (ok_other, ev_other["retrieval_history_status"]) == (False, "NOT_OBSERVED")

    # Legacy record cannot bypass an AMBIGUOUS exact compound record.
    amb_compound = {**legacy_only, (wf, "occ-1"): {"retrieval_history_status": "AMBIGUOUS"}}
    ev_ac, ok_ac = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), amb_compound)
    assert (ok_ac, ev_ac["retrieval_history_status"]) == (False, "AMBIGUOUS")

    # Non-matching exact compound record prevents fallback to legacy record.
    mismatched_compound = {**legacy_only, (wf, "occ-1"): {**legacy_only[wf], "source_revision_id": "srev-stale"}}
    ev_mm, ok_mm = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), mismatched_compound)
    assert (ok_mm, ev_mm["retrieval_history_status"]) == (False, "NOT_OBSERVED")

    # Valid exact compound record cannot bypass an AMBIGUOUS legacy window record.
    amb_legacy: dict[str | tuple[str, str], dict[str, object]] = {wf: {"retrieval_history_status": "AMBIGUOUS"}}
    _record_session_retrieval_hits(amb_legacy, query="valid occ2", response={"status": "OK", "hits": [
        _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2"),
    ]})
    ev_al, ok_al = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), amb_legacy)
    assert (ok_al, ev_al["retrieval_history_status"]) == (False, "AMBIGUOUS")


def test_negative_control_window_only_key_fails_sibling_attribution_while_compound_passes():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits, _store_session_retrieval_history
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    wf = "e" * 64
    hit1 = _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1", rank=1)
    hit2 = _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2", rank=2)
    cand1 = _resolved_video_candidate(wf, "occ-1", "srev-1")
    cand2 = _resolved_video_candidate(wf, "occ-2", "srev-2")

    # Negative control: prior window-only storage keys both sibling hits by `wf`, poisoning to AMBIGUOUS.
    prior_window_only: dict[str | tuple[str, str], dict[str, object]] = {}
    for hit in (hit1, hit2):
        _store_session_retrieval_history(prior_window_only, wf, {
            "generation_id": hit["generation_id"],
            "index_revision_id": hit["revision_id"],
            "video_space_id": hit["video_space_id"],
            "profile_fingerprint": hit["profile_fingerprint"],
            "window_fingerprint": wf,
            "source_revision_id": hit["source_revision_id"],
            "occurrence_id": hit["occurrence_id"],
            "occurrence_bindings": (),
            "original_query": "shared window query",
            "rank": hit["rank"],
        })
    prior_ev1, prior_ok1 = _retrieval_evidence_block(cand1, prior_window_only)
    prior_ev2, prior_ok2 = _retrieval_evidence_block(cand2, prior_window_only)
    assert (prior_ok1, prior_ev1["retrieval_history_status"]) == (False, "AMBIGUOUS")
    assert (prior_ok2, prior_ev2["retrieval_history_status"]) == (False, "AMBIGUOUS")

    # Revised compound-key storage preserves both sibling occurrences independently.
    revised_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(revised_history, query="shared window query", response={"status": "OK", "hits": [hit1, hit2]})
    rev_ev1, rev_ok1 = _retrieval_evidence_block(cand1, revised_history)
    rev_ev2, rev_ok2 = _retrieval_evidence_block(cand2, revised_history)
    assert (rev_ok1, rev_ev1["retrieval_history_status"], rev_ev1["rank"]) == (True, "AVAILABLE", 1)
    assert (rev_ok2, rev_ev2["retrieval_history_status"], rev_ev2["rank"]) == (True, "AVAILABLE", 2)


