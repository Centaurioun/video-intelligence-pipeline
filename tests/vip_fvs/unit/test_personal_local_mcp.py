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


def _synthetic_png_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_fake_frame_generation(
    gen_sha: str,
    source_sha: str,
    occ_id: str,
    rev_id: str,
    wf_early: str,
    wf_late: str,
):
    from types import SimpleNamespace

    binding = [{"occurrence_id": occ_id, "source_revision_id": rev_id}]
    fake_manifest = SimpleNamespace(sha256=gen_sha)
    fake_identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        expected_coverage=[
            {
                "window_fingerprint": wf_early,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 30,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": binding,
            },
            {
                "window_fingerprint": wf_late,
                "stream_index": 0,
                "start_pts": 150,
                "end_pts_exclusive": 180,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": binding,
            },
        ],
    )
    fake_entry = SimpleNamespace(
        occurrence_id=occ_id,
        source_revision_id=rev_id,
        sha256=source_sha,
        relative_path="secret_family_clip.mp4",
    )
    return fake_manifest, fake_identity, SimpleNamespace(entries=(fake_entry,))


def _populate_synthetic_preview_cache(state, lib_id: str, gen_sha: str, rev_id: str, source_sha: str, wf_early: str, wf_late: str) -> None:
    from vip_fvs.personal_preview_adapter import PersonalPreviewService

    cache = PersonalPreviewService(state).cache_for(lib_id)
    for wf, pts, color in ((wf_early, 0, (10, 80, 200)), (wf_late, 150, (200, 80, 10))):
        for profile in ("CARD", "SELECTED"):
            cache.put_derivative(
                generation_id=gen_sha,
                source_revision_id=rev_id,
                source_sha256=source_sha,
                stream_index=0,
                window_fingerprint=wf,
                sample_id=f"s-{wf[-4:]}-{pts}",
                pts=pts,
                timebase_num=1,
                timebase_den=30,
                profile=profile,
                raw_frame_bytes=_synthetic_png_bytes(color),
            )


def _setup_synthetic_frame_library(tmp_path, monkeypatch) -> dict[str, object]:
    from vip_fvs import personal_delivery
    import vip_fvs.personal_library_publication as pub_mod
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "private_media_vault"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = personal_delivery.DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
    finally:
        jobs.close()
        registry.close()

    gen_sha, source_sha = "e" * 64, "b" * 64
    occ_id, rev_id = "occ-opaque-001", "rev-opaque-001"
    wf_early, wf_late = "w" * 63 + "1", "w" * 63 + "2"
    fake_bundle = _make_fake_frame_generation(gen_sha, source_sha, occ_id, rev_id, wf_early, wf_late)
    monkeypatch.setattr(pub_mod, "completed_generation_with_inventory", lambda *_a, **_kw: fake_bundle)
    _populate_synthetic_preview_cache(state, lib_id, gen_sha, rev_id, source_sha, wf_early, wf_late)
    return {
        "state": state,
        "media": media,
        "lib_id": lib_id,
        "gen_sha": gen_sha,
        "source_sha": source_sha,
        "occ_id": occ_id,
        "wf_early": wf_early,
        "wf_late": wf_late,
    }


def _call_frame_tool(server, args: dict[str, object]):
    from test_mcp_refusal_codes_and_schemas import _call_server_tool

    return _call_server_tool(server, "library_inspect_frame", args)


def _assert_frame_refusal_no_leak(res, expected_code: str, tmp_path) -> None:
    import json

    assert res.is_error is True
    assert len(res.content) == 1
    raw = res.content[0].text
    assert json.loads(raw) == {"status": "ERROR", "error_code": expected_code}
    assert "private_media_vault" not in raw
    assert "secret_family_clip" not in raw
    assert str(tmp_path) not in raw


def test_personal_mcp_frame_evidence_fails_closed_when_unauthorized_or_revoked(tmp_path, monkeypatch) -> None:
    from vip_fvs import mcp_server, personal_delivery
    from vip_fvs.personal_library_registry import LibraryId

    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state, media, lib_id = env["state"], env["media"], env["lib_id"]
    unknown_id = LibraryId.new().value

    default_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args,
        ),
    })
    for target_id in (lib_id, unknown_id):
        res = _call_frame_tool(
            default_server,
            {"library_id": target_id, "source_ref": env["occ_id"], "timestamp_ms": 0},
        )
        _assert_frame_refusal_no_leak(res, "VISUAL_DISCLOSURE_UNAUTHORIZED", tmp_path)

    revoked_root = tmp_path / "different_allowed_root"
    revoked_root.mkdir()
    revoked_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, revoked_root, "library_inspect_frame", args, allow_frame_disclosure=True,
        ),
    })
    for target_id in (lib_id, unknown_id):
        res = _call_frame_tool(
            revoked_server,
            {"library_id": target_id, "source_ref": env["occ_id"]},
        )
        _assert_frame_refusal_no_leak(res, "LIBRARY_UNAUTHORIZED", tmp_path)


def _assert_bounded_jpeg_content(image_item, expected_byte_length: int) -> None:
    import base64
    from vip_fvs.personal_preview_adapter import PREVIEW_MAX_BYTES

    assert image_item.type == "image"
    assert image_item.mime_type == "image/jpeg"
    raw_jpeg = base64.b64decode(image_item.data)
    assert raw_jpeg.startswith(b"\xff\xd8")
    assert 0 < len(raw_jpeg) <= PREVIEW_MAX_BYTES
    assert expected_byte_length == len(raw_jpeg)


def test_personal_mcp_frame_evidence_returns_bounded_jpeg_outside_index_and_no_paths(
    tmp_path, monkeypatch,
) -> None:
    import json
    from vip_fvs import mcp_server, personal_delivery

    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state, media, lib_id = env["state"], env["media"], env["lib_id"]
    server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args, allow_frame_disclosure=True,
        ),
    })
    res = _call_frame_tool(
        server,
        {"library_id": lib_id, "source_ref": env["occ_id"], "timestamp_ms": 5100, "max_frames": 2, "profile": "CARD"},
    )
    assert res.is_error is False
    assert len(res.content) == 3
    bundle_raw = res.content[0].text
    for forbidden in (str(tmp_path), "private_media_vault", "secret_family_clip", "relative_path", "root_path"):
        assert forbidden not in bundle_raw

    bundle = json.loads(bundle_raw)
    assert bundle["status"] == "OK"
    assert bundle["library_id"] == lib_id
    assert bundle["frame_count"] == 2
    assert bundle["frames"][0]["window_fingerprint"] == env["wf_late"]
    assert bundle["frames"][1]["window_fingerprint"] == env["wf_early"]
    assert bundle["frames"][0]["evidence_class"] == "VISUALLY_OBSERVED"
    assert bundle["frames"][0]["timing_basis"] == "SOURCE_NATIVE_PTS"

    for idx, image_item in enumerate(res.content[1:]):
        _assert_bounded_jpeg_content(image_item, bundle["frames"][idx]["byte_length"])

    assert list((state / "index").rglob("*.jpg")) == []
    assert len(list((state / "preview-cache" / lib_id).glob("*.jpg"))) >= 2

    sha_res = _call_frame_tool(server, {"library_id": lib_id, "source_sha256": env["source_sha"], "max_frames": 1})
    assert sha_res.is_error is False
    assert len(sha_res.content) == 2


def test_personal_mcp_frame_evidence_enforces_response_byte_budget_and_arg_bounds(
    tmp_path, monkeypatch,
) -> None:
    import json
    from vip_fvs import mcp_server, personal_delivery

    env = _setup_synthetic_frame_library(tmp_path, monkeypatch)
    state, media, lib_id = env["state"], env["media"], env["lib_id"]
    tight_server = mcp_server._make_server({
        "library_inspect_frame": lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, None, media, "library_inspect_frame", args,
            allow_frame_disclosure=True,
            max_frame_response_bytes=256,
        ),
    })
    res = _call_frame_tool(tight_server, {"library_id": lib_id, "source_ref": env["occ_id"]})
    _assert_frame_refusal_no_leak(res, "RESPONSE_BUDGET_EXCEEDED", tmp_path)

    overflow_payload = {
        "status": "OK",
        "bundle": {"status": "OK", "budget": {"max_serialized_response_bytes": 10}},
        "images": [{"data_base64": "AAAA", "mime_type": "image/jpeg"}],
    }
    err_content, err_flag = mcp_server._invoke_handler(
        lambda **_kw: overflow_payload, {}, tool_name="library_inspect_frame",
    )
    assert err_flag is True
    assert json.loads(err_content[0].text) == {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}

    for bad_args in (
        {"library_id": lib_id},
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": 0},
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": 5},
        {"library_id": lib_id, "source_ref": "occ-1", "max_frames": True},
        {"library_id": lib_id, "source_ref": "occ-1", "timestamp_ms": -1},
        {"library_id": lib_id, "source_ref": "occ-1", "profile": "ORIGINAL"},
    ):
        assert mcp_server._valid_arguments("library_inspect_frame", bad_args) is False
