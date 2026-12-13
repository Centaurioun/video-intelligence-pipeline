from __future__ import annotations

import anyio
import hashlib
import json

import pytest

pytest.importorskip("mcp")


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
