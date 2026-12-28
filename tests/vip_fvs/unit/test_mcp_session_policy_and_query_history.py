"""Synthetic unit tests for per-session MCP policy isolation and query-scoped retrieval history."""
from __future__ import annotations

import anyio
from dataclasses import FrozenInstanceError
import json

from test_mcp_refusal_codes_and_schemas import _sample_point_candidate
from pathlib import Path
from typing import Any

from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import mcp_server, personal_delivery
from vip_fvs import personal_library_management as management_module
from vip_fvs.mcp_tools import _record_session_retrieval_hits, _store_session_retrieval_history
from vip_fvs.personal_delivery import DeliveryService, PersonalMcpSessionPolicy
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_registry import LibraryId, PersonalLibraryRegistry
from vip_fvs.video_reference_session import VideoReferenceSessionHistory, VideoReferenceSessionLedger


def _call_tool(server: Any, name: str, arguments: dict[str, Any] | None = None) -> Any:
    async def _run() -> Any:
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                result = await client.call_tool(name, arguments)
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def _setup_two_libraries(tmp_path: Path) -> tuple[Path, str, str]:
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    lib_a_dir = tmp_path / "lib_a"
    lib_b_dir = tmp_path / "lib_b"
    lib_a_dir.mkdir()
    lib_b_dir.mkdir()
    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, client=None, allowed=None, desktop=True)
        lib_a = service.desktop("library_create", {"path": str(lib_a_dir)})["library_id"]
        lib_b = service.desktop("library_create", {"path": str(lib_b_dir)})["library_id"]
        return state, lib_a, lib_b
    finally:
        jobs.close()
        registry.close()


def _sample_video_hit(**overrides: object) -> dict[str, object]:
    source_revision_id = str(overrides.get("source_revision_id", "rev-1"))
    occurrence_id = str(overrides.get("occurrence_id", "occ-1"))
    hit: dict[str, object] = {
        "generation_id": "g" * 64,
        "revision_id": "r" * 64,
        "video_space_id": "space-video-v1",
        "profile_fingerprint": "p" * 64,
        "window_fingerprint": "wf-kitchen-1",
        "source_sha256": "a" * 64,
        "source_revision_id": source_revision_id,
        "occurrence_id": occurrence_id,
        "occurrence_bindings": [
            {"occurrence_id": occurrence_id, "source_revision_id": source_revision_id},
        ],
        "rank": 1,
        "score": 0.85,
    }
    hit.update(overrides)
    return hit


def _video_identity(hit: dict[str, object]) -> dict[str, object]:
    return {
        "generation_id": hit["generation_id"],
        "index_revision_id": hit["revision_id"],
        "video_space_id": hit["video_space_id"],
        "profile_fingerprint": hit["profile_fingerprint"],
        "window_fingerprint": hit["window_fingerprint"],
        "source_revision_id": hit["source_revision_id"],
        "source_sha256": hit["source_sha256"],
        "occurrence_id": hit["occurrence_id"],
    }


def _make_session_server(state: Path, policy: PersonalMcpSessionPolicy) -> Any:
    def invoke(op: str):
        return lambda **args: personal_delivery._invoke_personal_mcp_operation(
            state, object(), None, op, args, session_policy=policy,
        )

    handlers = {op: invoke(op) for op in ("library_list", "library_status", "library_search")}
    return mcp_server._make_server(handlers, session_policy=policy)


def _fake_search_hit(*args, **_kwargs):
    library_id = args[1]
    return {
        "generation": "a" * 64,
        "hits": [{
            "rank": 1,
            "occurrence_id": f"occ-{library_id}",
            "relative_path": f"private/{library_id}/clip.mp4",
            "frame_bytes": b"secret",
            "data_base64": "AAAA",
            "score": 0.9,
        }],
    }


def test_session_policy_immutability_and_fail_closed_defaults() -> None:
    policy = PersonalMcpSessionPolicy(session_id="sess-cloud-1", client_tier="CLOUD")
    assert policy.allowed_library_ids == frozenset()
    assert policy.allow_relative_path is False
    assert policy.allow_frame_bytes is False
    assert policy.allow_all_registered is False
    assert policy.allows_library(LibraryId.new().value) is False
    with pytest.raises(FrozenInstanceError):
        policy.allow_relative_path = True  # type: ignore[misc]


def test_session_policy_rejects_invalid_configurations() -> None:
    lib_id = LibraryId.new().value
    with pytest.raises(ValueError, match="PERSONAL_MCP_SESSION_POLICY_INVALID"):
        PersonalMcpSessionPolicy(session_id="   ")
    with pytest.raises(ValueError, match="PERSONAL_MCP_SESSION_POLICY_INVALID"):
        PersonalMcpSessionPolicy(
            session_id="sess-ambiguous",
            allowed_library_ids=frozenset({lib_id}),
            allow_all_registered=True,
        )
    with pytest.raises(ValueError, match="PERSONAL_MCP_SESSION_POLICY_INVALID"):
        PersonalMcpSessionPolicy(session_id="sess-bad-flag", allow_frame_bytes="yes")  # type: ignore[arg-type]


def test_missing_session_policy_fails_closed_even_when_libraries_exist(tmp_path: Path) -> None:
    state, lib_a, _ = _setup_two_libraries(tmp_path)
    status_res = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_status", {"library_id": lib_a},
    )
    assert status_res == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    list_res = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {},
    )
    assert list_res == {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}


def test_two_sessions_enforce_distinct_library_policies_and_disclosure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, lib_a, lib_b = _setup_two_libraries(tmp_path)
    monkeypatch.setattr(management_module, "search", _fake_search_hit)
    local_srv = _make_session_server(
        state,
        PersonalMcpSessionPolicy(
            session_id="sess-local-codex",
            client_tier="LOCAL_CODEX",
            allowed_library_ids=frozenset({lib_a}),
            allow_relative_path=True,
            allow_frame_bytes=False,
        ),
    )
    cloud_srv = _make_session_server(
        state,
        PersonalMcpSessionPolicy(
            session_id="sess-cloud-claude",
            client_tier="CLOUD",
            allowed_library_ids=frozenset({lib_b}),
            allow_relative_path=False,
            allow_frame_bytes=False,
        ),
    )

    local_list = json.loads(_call_tool(local_srv, "library_list", {}).content[0].text)
    cloud_list = json.loads(_call_tool(cloud_srv, "library_list", {}).content[0].text)
    assert [item["library_id"] for item in local_list["libraries"]] == [lib_a]
    assert [item["library_id"] for item in cloud_list["libraries"]] == [lib_b]

    cross_status = _call_tool(local_srv, "library_status", {"library_id": lib_b})
    assert cross_status.is_error is True
    assert json.loads(cross_status.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED",
    }
    cross_search = _call_tool(cloud_srv, "library_search", {"library_id": lib_a, "query": "kitchen"})
    assert cross_search.is_error is True
    assert json.loads(cross_search.content[0].text) == {
        "status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED", "hits": [],
    }

    local_hit = json.loads(
        _call_tool(local_srv, "library_search", {"library_id": lib_a, "query": "kitchen"}).content[0].text
    )["hits"][0]
    cloud_hit = json.loads(
        _call_tool(cloud_srv, "library_search", {"library_id": lib_b, "query": "kitchen"}).content[0].text
    )["hits"][0]
    assert local_hit["relative_path"] == f"private/{lib_a}/clip.mp4"
    assert "frame_bytes" not in local_hit and "data_base64" not in local_hit
    assert "relative_path" not in cloud_hit
    assert "frame_bytes" not in cloud_hit and "data_base64" not in cloud_hit


def test_make_server_validates_session_policy_before_touching_handler() -> None:
    called: list[str] = []
    lib_allowed = LibraryId.new().value
    lib_denied = LibraryId.new().value
    policy = PersonalMcpSessionPolicy(
        session_id="sess-strict",
        allowed_library_ids=frozenset({lib_allowed}),
        allow_frame_bytes=False,
    )
    server = mcp_server._make_server(
        {
            "library_status": lambda **args: called.append("status") or {"status": "OK"},
            "inspect_visual_evidence": lambda **args: called.append("inspect") or {"status": "OK"},
        },
        session_policy=policy,
    )
    denied = _call_tool(server, "library_status", {"library_id": lib_denied})
    assert denied.is_error is True
    assert json.loads(denied.content[0].text)["error_code"] == "LIBRARY_UNAUTHORIZED"
    img_denied = _call_tool(
        server, "inspect_visual_evidence", {"candidates": [_sample_point_candidate()], "include_images": True},
    )
    assert img_denied.is_error is True
    assert json.loads(img_denied.content[0].text)["error_code"] == "LIBRARY_UNAUTHORIZED"
    assert called == []


def test_overlapping_queries_preserve_provenance_in_session_retrieval_history() -> None:
    history: dict[str, dict[str, object]] = {}
    hit_turn1 = _sample_video_hit(rank=3, score=0.71)
    hit_turn2 = _sample_video_hit(rank=1, score=0.92)

    _record_session_retrieval_hits(
        history, query="kitchen", response={"status": "OK", "query_id": "q-1", "hits": [hit_turn1]},
    )
    _record_session_retrieval_hits(
        history,
        query="kitchen pouring coffee",
        response={"status": "OK", "query_id": "q-2", "hits": [hit_turn2]},
    )

    row = history["wf-kitchen-1"]
    assert row.get("retrieval_history_status") != "AMBIGUOUS"
    assert row["original_query"] == "kitchen pouring coffee"
    assert row["rank"] == 1
    assert row["dense_score"] == 0.92
    assert row["query_id"] == "q-2"
    assert len(row["query_history"]) == 2
    assert [entry["query_id"] for entry in row["query_history"]] == ["q-1", "q-2"]


def test_canonical_identity_conflict_marks_ambiguous_in_session_retrieval_history() -> None:
    history: dict[str, dict[str, object]] = {}
    base = _sample_video_hit(source_sha256="a" * 64, occurrence_id="occ-1")
    conflicting = _sample_video_hit(source_sha256="b" * 64, occurrence_id="occ-1")

    _record_session_retrieval_hits(history, query="kitchen", response={"status": "OK", "hits": [base]})
    _record_session_retrieval_hits(history, query="kitchen", response={"status": "OK", "hits": [conflicting]})
    assert history["wf-kitchen-1"] == {"retrieval_history_status": "AMBIGUOUS"}

    _store_session_retrieval_history(history, "wf-kitchen-1", dict(base))
    assert history["wf-kitchen-1"] == {"retrieval_history_status": "AMBIGUOUS"}


def test_video_reference_session_ledger_repeat_hit_and_conflict() -> None:
    assert VideoReferenceSessionLedger is VideoReferenceSessionHistory
    ledger = VideoReferenceSessionHistory()
    key = ledger.session_key

    hit1 = _sample_video_hit(rank=2, score=0.75)
    hit2 = _sample_video_hit(rank=1, score=0.94)
    ledger.record_search(
        key, "TEXT_VIDEO", {"query_id": "q-1", "original_query": "kitchen", "hits": [hit1]},
    )
    ledger.record_search(
        key, "TEXT_VIDEO",
        {"query_id": "q-2", "original_query": "kitchen pouring coffee", "hits": [hit2]},
    )

    identity = _video_identity(hit2)
    latest = ledger.resolve(key, identity)
    assert latest.status == "MATCHED"
    assert latest.record is not None and latest.record["query_id"] == "q-2"

    first = ledger.resolve(key, identity, query_id="q-1")
    assert first.status == "MATCHED"
    assert first.record is not None and first.record["original_query"] == "kitchen"

    projection = ledger.resolver_projection(key)
    assert projection["wf-kitchen-1"]["retrieval_history_status"] == "MATCHED"
    assert projection["wf-kitchen-1"]["query_id"] == "q-2"

    conflict = _sample_video_hit(source_sha256="c" * 64, rank=1, score=0.99)
    ledger.record_search(
        key, "TEXT_VIDEO", {"query_id": "q-3", "original_query": "tampered", "hits": [conflict]},
    )
    assert ledger.resolve(key, identity).status == "AMBIGUOUS"
    assert ledger.resolver_projection(key)["wf-kitchen-1"] == {"retrieval_history_status": "AMBIGUOUS"}


def test_session_teardown_clears_session_scoped_history() -> None:
    session_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()
    hit = _sample_video_hit()
    _record_session_retrieval_hits(session_history, query="kitchen", response={"status": "OK", "hits": [hit]})
    video_history.record_search(
        video_history.session_key, "TEXT_VIDEO", {"original_query": "kitchen", "hits": [hit]},
    )
    assert "wf-kitchen-1" in session_history
    assert video_history.resolve(video_history.session_key, _video_identity(hit)).status == "MATCHED"

    server = mcp_server._make_server(
        {"library_list": lambda: {"status": "OK", "libraries": []}},
        session_history=session_history,
        video_reference_session_history=video_history,
    )
    result = _call_tool(server, "library_list", {})
    assert result.is_error is False
    assert session_history == {}
    assert video_history.resolve(video_history.session_key, _video_identity(hit)).status == "NOT_OBSERVED"
    assert video_history.resolver_projection(video_history.session_key) == {}


def test_listing_does_not_restore_foreign_roots(tmp_path, monkeypatch):
    state, allowed, foreign = _setup_two_libraries(tmp_path)
    policy = PersonalMcpSessionPolicy("limited", allowed_library_ids=frozenset({allowed}))
    restored = []
    original = DeliveryService.restore

    def track(service, item):
        restored.append(item.library_id)
        return original(service, item)

    monkeypatch.setattr(DeliveryService, "restore", track)
    result = personal_delivery._invoke_personal_mcp_operation(
        state, None, None, "library_list", {}, session_policy=policy,
    )
    assert [row["library_id"] for row in result["libraries"]] == [allowed]
    assert foreign not in restored
