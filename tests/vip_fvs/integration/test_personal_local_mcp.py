from __future__ import annotations

import anyio
import hashlib
import json
from pathlib import Path
import sys

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
_UNIT_FIXTURE_DIR = _REPO_ROOT / "tests" / "vip_fvs" / "unit"
for _path in (_REPO_ROOT, _UNIT_FIXTURE_DIR):
    _text = str(_path)
    if _text not in sys.path:
        sys.path.append(_text)



def _read_json_result(result):
    return json.loads(result.content[0].text)


def test_two_personal_local_searches_cross_mcp_boundary_and_shutdown_closes_session(
    monkeypatch, tmp_path,
):
    from test_personal_local_search_session import _initialize_session_fixture
    from mcp.client.session import ClientSession
    from mcp.server import Server
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    auth, _startup, _completion, _state_root, _identity_path, _runtime, calls, paths, _children, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=2, constructor_budget=2,
    )
    completion = json.loads(_completion)
    raw_results = []
    original_search = session.search

    def capture_search(query, *, top_k):
        result = original_search(query, top_k=top_k)
        raw_results.append(result)
        return result

    monkeypatch.setattr(session, "search", capture_search)
    before_generation = {
        path.relative_to(paths.root): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths.root.rglob("*") if path.is_file()
    }
    def immutable_attempt_files():
        return {
            path.relative_to(_state_root): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in _state_root.rglob("*")
            if path.is_file() and path.relative_to(_state_root).parts[0] != "personal-local-search-attempts"
        }

    before_attempt = immutable_attempt_files()
    server = _make_server(
        {"search_personal_local": build_personal_local_search_tool(session)},
        personal_local_search_session=session,
    )
    assert isinstance(server, Server)

    async def exercise():
        from mcp.shared.message import SessionMessage

        client_to_server_send, client_to_server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_to_client_send, server_to_client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as task_group:
            task_group.start_soon(
                server.run,
                client_to_server_receive,
                server_to_client_send,
                server.create_initialization_options(),
            )
            async with ClientSession(server_to_client_receive, client_to_server_send) as client:
                await client.initialize()
                listed = await client.list_tools()
                assert [item.name for item in listed.tools] == ["search_personal_local"]
                first = _read_json_result(await client.call_tool(
                    "search_personal_local", {"query": "find the blue door", "top_k": 1},
                ))
                second = _read_json_result(await client.call_tool(
                    "search_personal_local", {"query": "show the red arch", "top_k": 2},
                ))
                assert first["status"] == "OK" and first["hits"]
                assert second["status"] == "OK" and second["hits"]
                assert first["evidence"]["query_sha256"] != second["evidence"]["query_sha256"]
                for result, raw_result in zip((first, second), raw_results, strict=True):
                    raw_evidence = raw_result[1]
                    assert raw_evidence.execution.constructor_entries == 0
                    assert raw_evidence.execution.query_encoding_attempts == 1
                    assert raw_evidence.execution.query_encoding_successes == 1
                    assert "execution" not in result["evidence"]
                assert first["target"]["generation_id"] == auth.generation_id
                assert second["target"]["revision_id"] == auth.revision_id
                assert "query_attempt_id" not in json.dumps([first, second])
                for result, raw_result in zip((first, second), raw_results, strict=True):
                    raw_search_result = raw_result[0]
                    assert len(result["hits"]) == len(raw_search_result.hits)
                    assert raw_search_result.hits
                    assert result["hits"]
                    for hit, raw_hit in zip(result["hits"], raw_search_result.hits, strict=True):
                        assert raw_hit.occurrence_bindings
                        assert hit["source_sha256"] == auth.source_sha256
                        assert type(hit["start_pts"]) is int and type(hit["end_pts_exclusive"]) is int
                        assert type(hit["timebase_num"]) is int and type(hit["timebase_den"]) is int
                        assert hit["occurrence_bindings"] == [
                            {
                                "occurrence_id": raw_binding.occurrence_id,
                                "source_revision_id": raw_binding.source_revision_id,
                                "temporal_binding_sha256": raw_binding.temporal_binding_sha256,
                            }
                            for raw_binding in raw_hit.occurrence_bindings
                        ]
                        assert hit["occurrence_bindings"]
                        assert all(
                            binding["occurrence_id"] == completion["source_identity"]
                            and binding["source_revision_id"] == completion["source_revision_id"]
                            for binding in hit["occurrence_bindings"]
                        )
                        assert "authorization_ref" not in json.dumps(hit)
                        assert "frames" not in hit and "execution" not in hit
                assert calls == {"query": 2, "video": 0}
                public_payload = json.dumps([first, second])
                assert str(tmp_path) not in public_payload
                for forbidden in ("authorization_ref", "authorization_sha256", "frames", "execution", "diagnostics"):
                    assert forbidden not in public_payload
                await client_to_server_send.aclose()
                await server_to_client_receive.aclose()
            task_group.cancel_scope.cancel()

    try:
        anyio.run(exercise)
        assert session._closed is True
        after_generation = {
            path.relative_to(paths.root): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths.root.rglob("*") if path.is_file()
        }
        assert before_generation == after_generation
        assert before_attempt == immutable_attempt_files()
    finally:
        session.close()


def test_personal_local_mcp_refusals_are_safe_and_spend_no_extra_authority(
    monkeypatch, tmp_path,
):
    from test_personal_local_search_session import _initialize_session_fixture
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_personal_local_search_tool

    auth, _startup, _completion, _state_root, _identity_path, _runtime, calls, _paths, _children, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    try:
        handler = build_personal_local_search_tool(session)
        invalid = handler(query=" ", top_k=1)
        too_many = handler(query="valid text", top_k=auth.max_top_k + 1)
        assert invalid["status"] == "ERROR"
        assert too_many["status"] == "ERROR"
        assert str(tmp_path) not in json.dumps([invalid, too_many])
        assert handler(query="first authorized query", top_k=1)["status"] in {"OK", "NO_MATCH"}
        exhausted = handler(query="must refuse", top_k=1)
        assert exhausted["status"] == "ERROR"
        assert exhausted["error_code"] in {
            "SESSION_QUERY_BUDGET_EXHAUSTED", "SESSION_CONSTRUCTOR_BUDGET_EXHAUSTED",
        }
        assert str(tmp_path) not in json.dumps(exhausted)
        assert calls == {"query": 1, "video": 0}
        from vip_fvs.mcp_server import _enabled_tool_specs
        assert "search_personal_local" not in {
            item.name for item in _enabled_tool_specs({})
        }
    finally:
        session.close()


def test_aggregate_library_search_crosses_mcp_boundary_and_closes_shared_session(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from mcp.client.session import ClientSession
    from mcp.server import Server
    from vip_fvs.mcp_server import _make_server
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
    identity_path = tmp_path / "direct-modality.json"
    identity_path.write_bytes(b"synthetic direct modality identity")
    authorization_value = _authorization(_root=state_root, _direct_path=identity_path)
    authorization_raw = canonical_bytes(authorization_value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=hashlib.sha256(authorization_raw).hexdigest(),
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
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=authorization_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=0.75, generation_id="generation-a",
                    revision_id="revision-a", row_id=1, expected_ordinal=0,
                    window_fingerprint="window-a", occurrence_id="occurrence-a",
                    source_revision_id="source-revision-a", source_sha256="a" * 64,
                    stream_index=0, start_pts=45, end_pts_exclusive=90,
                    timebase_num=1, timebase_den=30,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "fixture-policy"},
                ),),
            )

    server = _make_server(
        {"search_personal_local_library": build_personal_local_library_search_tool(
            session, SyntheticExecutor(),
        )},
        personal_local_library_search_session=session,
    )
    assert isinstance(server, Server)

    async def exercise():
        from mcp.shared.message import SessionMessage

        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send,
                server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                listed = await client.list_tools()
                assert [item.name for item in listed.tools] == ["search_personal_local_library"]
                result = _read_json_result(await client.call_tool(
                    "search_personal_local_library", {"query": "find it", "top_k": 1},
                ))
                assert result["status"] == "OK"
                assert result["query_id"]
                assert result["snapshot_sha256"] == authorization_value["snapshot_sha256"]
                assert result["hits"][0]["occurrence_id"] == "occurrence-a"
                assert result["hits"][0]["source_revision_id"] == "source-revision-a"
                assert (result["hits"][0]["start_pts"], result["hits"][0]["end_pts_exclusive"]) == (45, 90)
                assert result["hits"][0]["evidence_class"] == "MATCHED"
                assert result["hits"][0]["binding_eligible"] is False
                assert result["hits"][0]["expected_ordinal"] == 0
                assert result["hits"][0]["window_fingerprint"] == "window-a"
                assert result["hits"][0]["processor_receipt"] == {"processor_id": "synthetic-processor"}
                assert result["hits"][0]["policy"] == {"sampling_policy_id": "fixture-policy"}
                json.dumps(result, allow_nan=False)
                assert str(tmp_path) not in json.dumps(result)
                await client_send.aclose()
                await client_receive.aclose()
            group.cancel_scope.cancel()

    try:
        anyio.run(exercise)
        assert session._closed is True
    finally:
        session.close()


def test_personal_local_library_tool_preserves_structured_validation_codes(tmp_path):
    from unittest.mock import patch

    from vip_fvs.mcp_tools import build_personal_local_library_search_tool
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit,
        PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied,
        PersonalLocalLibrarySearchSession,
    )

    dummy_session = PersonalLocalLibrarySearchSession.__new__(PersonalLocalLibrarySearchSession)
    dummy_executor = type("E", (), {"execute": lambda self, lease: None})()
    handler = build_personal_local_library_search_tool(dummy_session, dummy_executor)

    bad_query = handler(query=123, top_k=1)  # type: ignore[arg-type]
    assert bad_query == {"status": "ERROR", "error_code": "LIBRARY_QUERY_INVALID", "hits": []}

    blank_query = handler(query="   ", top_k=1)
    assert blank_query == {"status": "ERROR", "error_code": "LIBRARY_QUERY_INVALID", "hits": []}

    bad_top_k = handler(query="find it", top_k=0)
    assert bad_top_k == {"status": "ERROR", "error_code": "LIBRARY_TOP_K_INVALID", "hits": []}

    bool_top_k = handler(query="find it", top_k=True)  # type: ignore[arg-type]
    assert bool_top_k == {"status": "ERROR", "error_code": "LIBRARY_TOP_K_INVALID", "hits": []}

    bad_evidence_result = PersonalLocalLibrarySearchResult(
        query_id="q-1", snapshot_sha256="a" * 64,
        query_sha256="b" * 64, compatibility_sha256="c" * 64,
        hits=(PersonalLocalLibrarySearchHit(
            rank=1, score=0.5, generation_id="gen", revision_id="rev",
            row_id=0, expected_ordinal=0, window_fingerprint="wf",
            occurrence_id="occ", source_revision_id="srev", source_sha256="d" * 64,
            stream_index=0, start_pts=0, end_pts_exclusive=30,
            timebase_num=1, timebase_den=30,
            processor_receipt={}, policy={},
            evidence_class="NOT_OBSERVED", binding_eligible=False,
        ),),
    )
    with patch("vip_fvs.mcp_tools.execute_personal_local_library_search", return_value=bad_evidence_result):
        assert handler(query="find it", top_k=1) == {
            "status": "ERROR", "error_code": "INVALID_EVIDENCE_CLASS", "hits": [],
        }

    bad_coords_result = PersonalLocalLibrarySearchResult(
        query_id="q-2", snapshot_sha256="a" * 64,
        query_sha256="b" * 64, compatibility_sha256="c" * 64,
        hits=(PersonalLocalLibrarySearchHit(
            rank=1, score=0.5, generation_id="gen", revision_id="rev",
            row_id=0, expected_ordinal=0, window_fingerprint="wf",
            occurrence_id="occ", source_revision_id="srev", source_sha256="d" * 64,
            stream_index=-1, start_pts=0, end_pts_exclusive=30,
            timebase_num=1, timebase_den=30,
            processor_receipt={}, policy={},
            evidence_class="MATCHED", binding_eligible=False,
        ),),
    )
    with patch("vip_fvs.mcp_tools.execute_personal_local_library_search", return_value=bad_coords_result):
        assert handler(query="find it", top_k=1) == {
            "status": "ERROR", "error_code": "INVALID_TEMPORAL_COORDINATES", "hits": [],
        }

    with patch(
        "vip_fvs.mcp_tools.execute_personal_local_library_search",
        side_effect=ValueError("LIBRARY_SEARCH_RESULT_BINDING_INVALID"),
    ):
        assert handler(query="find it", top_k=1) == {
            "status": "ERROR", "error_code": "LIBRARY_SEARCH_RESULT_BINDING_INVALID", "hits": [],
        }

    with patch(
        "vip_fvs.mcp_tools.execute_personal_local_library_search",
        side_effect=ValueError("UNEXPECTED_INTERNAL: /private/secret/path"),
    ):
        sanitized = handler(query="find it", top_k=1)
        assert sanitized == {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "hits": []}
        assert "/private" not in json.dumps(sanitized)

    with patch(
        "vip_fvs.mcp_tools.execute_personal_local_library_search",
        side_effect=PersonalLocalLibrarySearchDenied("LIBRARY_AUTHORIZATION_EXPIRED"),
    ):
        assert handler(query="find it", top_k=1) == {
            "status": "ERROR", "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED", "hits": [],
        }
