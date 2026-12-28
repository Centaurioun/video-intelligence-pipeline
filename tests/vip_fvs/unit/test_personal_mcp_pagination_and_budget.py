"""Unit tests for Personal MCP offset pagination and serialized byte-budget cap."""
from __future__ import annotations

import json
from types import SimpleNamespace

import anyio
import jsonschema
import numpy as np
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server
from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry
from vip_fvs.personal_mcp_pagination import fit_personal_mcp_payload


def _call_tool(server, name: str, arguments: dict[str, object] | None = None):
    async def _run():
        c_send, s_recv = anyio.create_memory_object_stream[SessionMessage](0)
        s_send, c_recv = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, s_recv, s_send, server.create_initialization_options(),
            )
            async with ClientSession(c_recv, c_send) as client:
                await client.initialize()
                result = await client.call_tool(name, arguments)
            await c_send.aclose()
            await c_recv.aclose()
            group.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def _make_service(tmp_path, count: int):
    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folders = []
    for idx in range(count):
        folder = tmp_path / f"lib_{idx}"
        folder.mkdir()
        folders.append(folder)
    service = LibraryManagement(registry, jobs, tmp_path / "index", tuple(folders))
    lib_ids = [
        service.desktop("library_create", {"path": str(folder)})["library_id"]
        for folder in folders
    ]
    return service, registry, jobs, lib_ids


def _stub_ranked_search(service, monkeypatch, occurrences: tuple[str, ...]) -> None:
    service.client = SimpleNamespace(embed_texts=lambda texts, timeout: [[1.0, 0.0]])
    manifest = SimpleNamespace(sha256="a" * 64, coverage_state="COMPLETE", excluded_occurrences=[])
    windows = [
        {
            "window_fingerprint": f"fp-{idx}",
            "stream_index": 0,
            "start_pts": idx * 90,
            "end_pts_exclusive": (idx + 1) * 90,
            "timebase_num": 1,
            "timebase_den": 90,
            "occurrence_bindings": [
                {"occurrence_id": occ, "source_revision_id": "rev-1"},
            ],
        }
        for idx, occ in enumerate(occurrences)
    ]
    unique_occs = sorted(set(occurrences))
    identity = SimpleNamespace(
        generation={"qualification_mode": "GENERATED"},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id="space-1",
        video_policy_id="policy-1",
        runtime_identity={},
        declared_inventory=[
            {"occurrence_id": occ, "source_sha256": "b" * 64, "relative_path": f"{occ}.mp4"}
            for occ in unique_occs
        ],
        expected_coverage=windows,
    )
    vectors = np.array([[10.0 - idx, float(idx)] for idx in range(len(occurrences))])
    monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *a: (manifest, identity, "tok"))
    monkeypatch.setattr(pub, "_matrix", lambda *a, **kw: vectors)


def test_library_list_pagination_and_scope_isolation(tmp_path) -> None:
    service, registry, jobs, lib_ids = _make_service(tmp_path, count=5)
    try:
        authorized = lib_ids[:4]
        server = mcp_server._make_server(service.mcp_handlers(frozenset(authorized)))

        page1 = json.loads(_call_tool(server, "library_list", {"limit": 2, "offset": 0}).content[0].text)
        page2 = json.loads(_call_tool(server, "library_list", {"limit": 2, "offset": 2}).content[0].text)
        page3 = json.loads(_call_tool(server, "library_list", {"limit": 2, "offset": 4}).content[0].text)
        default_page = json.loads(_call_tool(server, "library_list", {}).content[0].text)

        assert page1["offset"] == 0
        assert page1["total"] == 4
        assert page1["has_more"] is True
        assert len(page1["libraries"]) == 2

        assert page2["offset"] == 2
        assert page2["total"] == 4
        assert page2["has_more"] is False
        assert len(page2["libraries"]) == 2

        assert page3 == {"status": "OK", "libraries": [], "offset": 4, "total": 4, "has_more": False}

        seen = [item["library_id"] for item in page1["libraries"] + page2["libraries"]]
        assert set(seen) == set(authorized)
        assert lib_ids[4] not in seen
        assert default_page["total"] == 4
        assert default_page["offset"] == 0
        assert default_page["has_more"] is False
    finally:
        registry.close()
        jobs.close()


@pytest.mark.parametrize(
    "bad_args",
    [
        {"limit": 0},
        {"limit": -1},
        {"limit": 101},
        {"limit": True},
        {"limit": "2"},
        {"offset": -1},
        {"offset": False},
        {"offset": 1.5},
        {"offset": "0"},
    ],
)
def test_library_list_rejects_invalid_pagination_args(bad_args: dict[str, object]) -> None:
    schema = next(t for t in mcp_server._TOOLS if t.name == "library_list").inputSchema
    assert mcp_server._valid_arguments("library_list", bad_args) is False
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad_args, schema=schema)
    with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
        LibraryManagement.validate_arguments("library_list", bad_args, values=True)


def test_library_search_moment_and_video_offset_pagination(tmp_path, monkeypatch) -> None:
    service, registry, jobs, lib_ids = _make_service(tmp_path, count=1)
    try:
        key = lib_ids[0]
        _stub_ranked_search(service, monkeypatch, ("A", "A", "B", "C"))
        server = mcp_server._make_server(service.mcp_handlers(frozenset({key})))

        m_p1 = json.loads(_call_tool(
            server, "library_search", {"library_id": key, "query": "dance", "top_k": 2, "offset": 0},
        ).content[0].text)
        m_p2 = json.loads(_call_tool(
            server, "library_search", {"library_id": key, "query": "dance", "top_k": 2, "offset": 2},
        ).content[0].text)

        assert [(h["occurrence_id"], h["rank"]) for h in m_p1["hits"]] == [("A", 1), ("A", 2)]
        assert (m_p1["offset"], m_p1["total"], m_p1["has_more"]) == (0, 4, True)
        assert [(h["occurrence_id"], h["rank"]) for h in m_p2["hits"]] == [("B", 3), ("C", 4)]
        assert (m_p2["offset"], m_p2["total"], m_p2["has_more"]) == (2, 4, False)

        v_p1 = json.loads(_call_tool(
            server, "library_search",
            {"library_id": key, "query": "dance", "top_k": 2, "offset": 0, "mode": "VIDEO"},
        ).content[0].text)
        v_p2 = json.loads(_call_tool(
            server, "library_search",
            {"library_id": key, "query": "dance", "top_k": 2, "offset": 2, "mode": "VIDEO", "compact": True},
        ).content[0].text)
        v_past = json.loads(_call_tool(
            server, "library_search",
            {"library_id": key, "query": "dance", "top_k": 2, "offset": 5, "mode": "VIDEO"},
        ).content[0].text)

        assert [(h["occurrence_id"], h["rank"]) for h in v_p1["hits"]] == [("A", 1), ("B", 2)]
        assert (v_p1["offset"], v_p1["total"], v_p1["has_more"]) == (0, 3, True)
        assert [(h["occurrence_id"], h["rank"]) for h in v_p2["hits"]] == [("C", 3)]
        assert (v_p2["offset"], v_p2["total"], v_p2["has_more"]) == (2, 3, False)
        assert "relative_path" not in v_p2["hits"][0]
        assert (v_past["hits"], v_past["offset"], v_past["total"], v_past["has_more"]) == ([], 5, 3, False)
    finally:
        registry.close()
        jobs.close()


@pytest.mark.parametrize("bad_offset", [-1, True, False, 1.5, "0", None])
def test_library_search_rejects_invalid_offset(bad_offset: object) -> None:
    lib_id = "lib_" + "a" * 32
    bad_args = {"library_id": lib_id, "query": "dance", "offset": bad_offset}
    schema = next(t for t in mcp_server._TOOLS if t.name == "library_search").inputSchema
    assert mcp_server._valid_arguments("library_search", bad_args) is False
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(instance=bad_args, schema=schema)
    with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
        LibraryManagement.validate_arguments("library_search", bad_args, values=True)


def test_serialize_handler_payload_trims_oversized_personal_search_hits(monkeypatch) -> None:
    hits = [{"rank": idx, "occurrence_id": f"occ-{idx}", "note": "x" * 120} for idx in range(1, 9)]
    original = {"status": "OK", "hits": hits, "offset": 0, "total": 8, "has_more": False}
    snapshot = json.dumps(original)

    content, is_error = mcp_server._serialize_handler_payload(
        original, tool_name="library_search", max_response_bytes=500,
    )

    assert is_error is False
    raw = content[0].text
    assert len(raw.encode("utf-8")) <= 500
    parsed = json.loads(raw)
    assert parsed["truncated"] is True
    assert parsed["has_more"] is True
    assert 0 < len(parsed["hits"]) < len(hits)
    assert [h["rank"] for h in parsed["hits"]] == list(range(1, len(parsed["hits"]) + 1))
    assert json.dumps(original) == snapshot

    monkeypatch.setattr(mcp_server, "_PERSONAL_MCP_MAX_RESPONSE_BYTES", 450)
    server = mcp_server._make_server({"library_search": lambda **_kw: original})
    res = _call_tool(server, "library_search", {"library_id": "lib_" + "a" * 32, "query": "x"})
    assert res.is_error is False
    assert len(res.content[0].text.encode("utf-8")) <= 450
    assert json.loads(res.content[0].text)["truncated"] is True


def test_serialize_handler_payload_trims_oversized_library_list_and_unicode() -> None:
    libraries = [{"library_id": f"lib_{idx}", "name": "α" * 40} for idx in range(10)]
    payload = {"status": "OK", "libraries": libraries, "offset": 0, "total": 10, "has_more": False}

    content, is_error = mcp_server._serialize_handler_payload(
        payload, tool_name="library_list", max_response_bytes=400,
    )

    assert is_error is False
    raw = content[0].text
    assert len(raw.encode("utf-8")) <= 400
    parsed = json.loads(raw)
    assert parsed["truncated"] is True
    assert parsed["has_more"] is True
    assert 0 < len(parsed["libraries"]) < 10


def test_serialize_handler_payload_fails_closed_when_envelope_exceeds_budget() -> None:
    payload = {"status": "OK", "library_id": "lib_" + "a" * 32, "availability": "AVAILABLE"}
    content, is_error = mcp_server._serialize_handler_payload(
        payload, tool_name="library_status", max_response_bytes=20,
    )
    assert is_error is True
    assert json.loads(content[0].text) == {
        "status": "ERROR",
        "error_code": "RESPONSE_BUDGET_EXCEEDED",
    }
    assert fit_personal_mcp_payload(payload, max_bytes=0) == (None, True)


def test_serialize_handler_payload_leaves_under_budget_and_non_personal_untouched() -> None:
    personal = {"status": "OK", "hits": [{"rank": 1}], "offset": 0, "total": 1, "has_more": False}
    p_content, p_err = mcp_server._serialize_handler_payload(
        personal, tool_name="library_search", max_response_bytes=4096,
    )
    assert p_err is False
    assert "truncated" not in json.loads(p_content[0].text)

    legacy = {"status": "OK", "hits": [{"blob": "y" * 1000}]}
    l_content, l_err = mcp_server._serialize_handler_payload(
        legacy, tool_name="search_personal_local_library", max_response_bytes=200,
    )
    assert l_err is False
    assert json.loads(l_content[0].text) == legacy
