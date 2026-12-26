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


def _setup_personal_mcp_state(tmp_path):
    import json
    from vip_fvs import personal_delivery
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib_root = tmp_path / "clips"
    lib_root.mkdir()

    reg = PersonalLibraryRegistry(state / "registry")
    lib = reg.create("Clips", str(lib_root))
    reg.close()
    JobStore(state / "jobs").close()

    st = lib_root.lstat()
    (state / lib.library_id).write_text(json.dumps([str(lib_root), st.st_dev, st.st_ino]))
    verified_inodes = personal_delivery._verify_personal_mcp_stores(state)
    assert verified_inodes["registry"] is not None
    assert verified_inodes["jobs"] is not None
    return state, lib_root, lib, verified_inodes


def _install_mcp_open_spies(monkeypatch):
    from vip_fvs import personal_delivery
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    open_calls: list[tuple[str, bool, bool]] = []
    restore_calls: list[str] = []
    real_reg = PersonalLibraryRegistry
    real_jobs = JobStore
    real_restore = personal_delivery.DeliveryService.restore

    class SpyRegistry(real_reg):
        def __init__(self, database, *, verify_integrity=True, read_only=False):
            open_calls.append(("registry", verify_integrity, read_only))
            super().__init__(database, verify_integrity=verify_integrity, read_only=read_only)

    class SpyJobStore(real_jobs):
        def __init__(self, database, *, verify_integrity=True, read_only=False):
            open_calls.append(("jobs", verify_integrity, read_only))
            super().__init__(database, verify_integrity=verify_integrity, read_only=read_only)

    def spy_restore(self, item):
        restore_calls.append(item.library_id)
        return real_restore(self, item)

    monkeypatch.setattr("vip_fvs.personal_library_registry.PersonalLibraryRegistry", SpyRegistry)
    monkeypatch.setattr(personal_delivery, "JobStore", SpyJobStore)
    monkeypatch.setattr(personal_delivery.DeliveryService, "restore", spy_restore)
    return open_calls, restore_calls, real_reg, real_jobs


def test_personal_mcp_operation_uses_fast_open_and_restores_once(monkeypatch, tmp_path):
    from vip_fvs import personal_delivery

    state, _lib_root, lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    open_calls, restore_calls, _real_reg, _real_jobs = _install_mcp_open_spies(monkeypatch)

    result = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, verified_inodes=verified_inodes,
    )
    assert result == {"status": "OK", "libraries": [{"library_id": lib.library_id, "name": "Clips"}]}
    assert open_calls == [("registry", False, True), ("jobs", False, True)]
    assert restore_calls == [lib.library_id]


def test_personal_mcp_operation_falls_back_to_full_integrity_on_inode_change(
    monkeypatch, tmp_path,
):
    import json
    import os
    from vip_fvs import personal_delivery
    from vip_fvs.personal_library_jobs import JobError

    state, lib_root, lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    open_calls, restore_calls, real_reg, real_jobs = _install_mcp_open_spies(monkeypatch)

    # Hold hardlinks to original inodes so the filesystem cannot recycle them during os.replace.
    os.link(state / "jobs", state / "jobs.orig_inode_hold")
    os.link(state / "registry", state / "registry.orig_inode_hold")

    # Replace jobs file with a new inode containing corrupt bytes -> falls back to verify_integrity=True.
    corrupt_jobs = state / "jobs.replacement"
    corrupt_jobs.write_bytes(b"corrupt sqlite bytes")
    os.replace(corrupt_jobs, state / "jobs")
    with pytest.raises(JobError, match="JOB_STORE_CORRUPT"):
        personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_status", {"library_id": lib.library_id},
            verified_inodes=verified_inodes,
        )
    assert open_calls == [("registry", False, True), ("jobs", True, True)]

    # Replace registry and jobs files with new valid inodes -> falls back to verify_integrity=True and succeeds.
    replacement_jobs = state / "jobs.valid"
    real_jobs(replacement_jobs).close()
    os.replace(replacement_jobs, state / "jobs")
    replacement_reg = state / "registry.valid"
    new_reg = real_reg(replacement_reg)
    new_lib = new_reg.create("Fresh", str(lib_root))
    new_reg.close()
    os.replace(replacement_reg, state / "registry")
    st = lib_root.lstat()
    (state / new_lib.library_id).write_text(json.dumps([str(lib_root), st.st_dev, st.st_ino]))

    open_calls.clear()
    restore_calls.clear()
    refreshed = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, verified_inodes=verified_inodes,
    )
    assert refreshed == {"status": "OK", "libraries": [{"library_id": new_lib.library_id, "name": "Fresh"}]}
    assert open_calls == [("registry", True, True), ("jobs", True, True)]
    assert restore_calls == [new_lib.library_id]


def test_personal_mcp_operation_fails_closed_when_registry_missing(tmp_path):
    from vip_fvs import personal_delivery
    from vip_fvs.personal_library_registry import RegistryError

    state, _lib_root, _lib, verified_inodes = _setup_personal_mcp_state(tmp_path)
    (state / "registry").unlink()
    with pytest.raises(RegistryError, match="REGISTRY_INTEGRITY_FAILED"):
        personal_delivery._invoke_personal_mcp_operation(
            state, None, None, "library_list", {}, verified_inodes=verified_inodes,
        )
    assert not (state / "registry").exists()


def test_mcp_server_offload_handlers_runs_in_worker_thread_under_discovery_lock():
    import asyncio
    import json
    import threading
    import time
    import anyio
    from mcp.client.session import ClientSession
    from mcp.shared.message import SessionMessage
    from vip_fvs.mcp_server import _make_server

    event_loop_thread = threading.get_ident()
    seen_threads: list[int] = []
    active = 0
    max_active = 0
    guard = threading.Lock()

    def slow_list():
        nonlocal active, max_active
        seen_threads.append(threading.get_ident())
        with guard:
            active += 1
            max_active = max(max_active, active)
        time.sleep(0.03)
        with guard:
            active -= 1
        return {"status": "OK", "libraries": []}

    server = _make_server({"library_list": slow_list}, offload_handlers=True)

    async def exercise():
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                t1 = asyncio.create_task(client.call_tool("library_list", {}))
                t2 = asyncio.create_task(client.call_tool("library_list", {}))
                loop_ticks = 0
                while not (t1.done() and t2.done()):
                    loop_ticks += 1
                    await asyncio.sleep(0.005)
                r1, r2 = await asyncio.gather(t1, t2)
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return r1, r2, loop_ticks

    r1, r2, loop_ticks = asyncio.run(exercise())
    assert r1.is_error is False and r2.is_error is False
    assert json.loads(r1.content[0].text) == {"status": "OK", "libraries": []}
    assert len(seen_threads) == 2
    assert all(tid != event_loop_thread for tid in seen_threads)
    assert max_active == 1
    assert loop_ticks >= 2

