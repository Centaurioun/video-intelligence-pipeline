"""Synthetic unit and MCP protocol tests for staged search session history commits."""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import mcp_server, mcp_tools
from vip_fvs._mcp_image_reference import build_search_by_image_tool
from vip_fvs.lexical_sidecar import PointIdentity, stable_point_key
from vip_fvs.query_modality import QueryModality


def _call_server_tool(server: Any, name: str, arguments: dict[str, Any] | None = None) -> Any:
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


def _video_hit(window_fingerprint: str = "wf-staged-1", note: str = "") -> dict[str, object]:
    hit: dict[str, object] = {
        "generation_id": "g" * 64,
        "revision_id": "r" * 64,
        "video_space_id": "space-video-v1",
        "profile_fingerprint": "p" * 64,
        "window_fingerprint": window_fingerprint,
        "source_sha256": "a" * 64,
        "source_revision_id": "rev-1",
        "occurrence_id": "occ-1",
        "occurrence_bindings": [{"occurrence_id": "occ-1", "source_revision_id": "rev-1"}],
        "rank": 1,
        "score": 0.91,
    }
    if note:
        hit["note"] = note
    return hit


def _hybrid_candidate(point_key: str = "pk-staged-1", note: str = "") -> dict[str, object]:
    candidate: dict[str, object] = {
        "point_key": point_key,
        "source_revision_id": "rev-1",
        "occurrence_id": "occ-1",
        "selected_stream_index": 0,
        "source_sample_pts": 1000,
        "timebase_num": 1,
        "timebase_den": 1000,
        "rank": 1,
        "rrf_score": 0.88,
        "dense_score": 0.84,
    }
    if note:
        candidate["note"] = note
    return candidate


def _image_candidate(provenance_ref: str = "prov://frame-1") -> SimpleNamespace:
    return SimpleNamespace(
        rank=1,
        row_id=7,
        similarity_score=0.93,
        candidate_source_sha256="b" * 64,
        source_revision_id="rev-img-1",
        occurrence_id="occ-img-1",
        occurrence_identity_state="VERIFIED",
        stream_index=0,
        stream_attribution_state="VERIFIED",
        source_sample_pts=2000,
        source_timebase_num=1,
        source_timebase_den=1000,
        provenance_ref=provenance_ref,
    )


_IMG_RUNTIME_ID = "9" * 64


def _expected_image_point_key() -> str:
    return stable_point_key(
        PointIdentity(
            generation_id="img-gen-1",
            source_revision_id="rev-img-1",
            representation="POINT",
            semantic_space_id="img-space-1",
            runtime_identity=_IMG_RUNTIME_ID,
            occurrence_id="occ-img-1",
            source_sample_pts=2000,
            source_timebase_num=1,
            source_timebase_den=1000,
            selected_stream_index=0,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
        )
    )


def _build_video_handler(
    monkeypatch: pytest.MonkeyPatch,
    responder: Any,
    session_history: dict[str, dict[str, object]],
) -> Any:
    monkeypatch.setattr(mcp_tools, "build_video_search_tool", lambda **_kw: responder)
    handlers: dict[str, Any] = {}
    mcp_tools._register_video_search(
        handlers,
        {
            "index_root": "/tmp/idx",
            "generation_id": "g" * 64,
            "revision_id": "r" * 64,
            "admission_receipt_sha256": "c" * 64,
            "runtime": object(),
        },
        session_history,
    )
    return handlers["search_video"]


def _build_hybrid_handler(
    monkeypatch: pytest.MonkeyPatch,
    responder: Any,
    session_history: dict[str, dict[str, object]],
) -> Any:
    monkeypatch.setattr(mcp_tools, "build_hybrid_point_search_tool", lambda _ctx: responder)
    hybrid_context = SimpleNamespace(
        point_metadata_snapshot=SimpleNamespace(
            scope=SimpleNamespace(
                generation_id="hyb-gen-1",
                semantic_space_id="hyb-space-1",
            )
        )
    )
    handlers: dict[str, Any] = {}
    mcp_tools._register_hybrid_search(handlers, hybrid_context, session_history)
    return handlers["search_hybrid"]


def _build_image_handler(
    responses_by_ref: dict[str, Any],
    session_history: dict[str, dict[str, object]],
) -> Any:
    entries = {
        ref_id: SimpleNamespace(
            reference_id=ref_id,
            modality=QueryModality.IMAGE_REFERENCE,
            provenance_ref=f"prov://{ref_id}",
            source_revision_id=f"ref-rev-{ref_id}",
        )
        for ref_id in responses_by_ref
    }

    class _FakeImageEngine:
        def query_image_reference(self, _index_root, _gen_spec, request, **_kw):
            ref_id = request.reference.reference_id
            outcome = responses_by_ref[ref_id]
            if isinstance(outcome, Exception):
                raise outcome
            return SimpleNamespace(
                reference_id=ref_id,
                reference_media_sha256="d" * 64,
                reference_source_revision_id=f"ref-rev-{ref_id}",
                reference_provenance_ref=f"prov://{ref_id}",
                target_representation="POINT",
                target_generation_id="img-gen-1",
                semantic_space_id="img-space-1",
                generation_attestation_sha256="e" * 64,
                metadata_snapshot_sha256="f" * 64,
                candidates=outcome,
            )

    context = SimpleNamespace(
        enabled=True,
        registry=SimpleNamespace(entries=entries),
        startup_context=SimpleNamespace(
            allow_image_reference=True,
            expected_profile_fingerprint=_IMG_RUNTIME_ID,
        ),
        engine=_FakeImageEngine(),
        index_root="/tmp/idx",
        generation_spec=object(),
        runtime=object(),
        expected_attestation_sha256="e" * 64,
        metadata_snapshot=object(),
        expected_metadata_snapshot_sha256="f" * 64,
        expected_metadata_scope=SimpleNamespace(runtime_identity=_IMG_RUNTIME_ID),
        expected_manifest_digest="1" * 64,
    )
    return build_search_by_image_tool(context, session_history=session_history)


def test_budget_rejected_search_calls_leave_session_history_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_history: dict[str, dict[str, object]] = {}
    oversized = "x" * 600
    handlers = {
        "search_video": _build_video_handler(
            monkeypatch,
            lambda query, top_k=10: {"status": "OK", "hits": [_video_hit("wf-oversized-1", note=oversized)]},
            session_history,
        ),
        "search_hybrid": _build_hybrid_handler(
            monkeypatch,
            lambda query, top_k=10, per_query_top_k=10: {
                "status": "OK",
                "candidates": [_hybrid_candidate("pk-oversized-1", note=oversized)],
            },
            session_history,
        ),
        "search_by_image": _build_image_handler(
            {"ref-oversized": [_image_candidate(provenance_ref="prov://" + oversized)]},
            session_history,
        ),
    }
    server = mcp_server._make_server(
        handlers,
        session_history=session_history,
        max_serialized_response_bytes=200,
    )

    for tool_name, args in (
        ("search_video", {"query": "oversized video"}),
        ("search_hybrid", {"query": "oversized hybrid"}),
        ("search_by_image", {"reference_id": "ref-oversized"}),
    ):
        proto_res = _call_server_tool(server, tool_name, args)
        assert proto_res.is_error is True
        assert json.loads(proto_res.content[0].text) == {
            "status": "ERROR",
            "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
        }
        exec_res = mcp_server._execute_tool_call(
            handlers[tool_name], args, tool_name, max_serialized_response_bytes=200,
        )
        assert exec_res.is_error is True
        assert json.loads(exec_res.content[0].text) == {
            "status": "ERROR",
            "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
        }

    assert session_history == {}


def test_delivered_search_calls_commit_provenance_to_session_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_history: dict[str, dict[str, object]] = {}
    handlers = {
        "search_video": _build_video_handler(
            monkeypatch,
            lambda query, top_k=10: {"status": "OK", "query_id": "q-vid-1", "hits": [_video_hit("wf-ok-1")]},
            session_history,
        ),
        "search_hybrid": _build_hybrid_handler(
            monkeypatch,
            lambda query, top_k=10, per_query_top_k=10: {
                "status": "OK",
                "query_id": "q-hyb-1",
                "candidates": [_hybrid_candidate("pk-ok-1")],
            },
            session_history,
        ),
        "search_by_image": _build_image_handler(
            {"ref-ok": [_image_candidate()]},
            session_history,
        ),
    }
    server = mcp_server._make_server(
        handlers,
        session_history=session_history,
        max_serialized_response_bytes=16384,
    )

    async def _run_session() -> None:
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                for tool_name, args in (
                    ("search_video", {"query": "delivered video"}),
                    ("search_hybrid", {"query": "delivered hybrid"}),
                    ("search_by_image", {"reference_id": "ref-ok"}),
                ):
                    res = await client.call_tool(tool_name, args)
                    assert res.is_error is False

                img_key = _expected_image_point_key()
                assert set(session_history) == {"wf-ok-1", "pk-ok-1", img_key}
                assert session_history["wf-ok-1"]["original_query"] == "delivered video"
                assert len(session_history["wf-ok-1"]["query_history"]) == 1
                assert session_history["pk-ok-1"]["original_query"] == "delivered hybrid"
                assert session_history["pk-ok-1"]["generation_id"] == "hyb-gen-1"
                assert session_history["pk-ok-1"]["semantic_space_id"] == "hyb-space-1"
                assert len(session_history["pk-ok-1"]["query_history"]) == 1
                assert session_history[img_key]["reference_id"] == "ref-ok"
                assert session_history[img_key]["query_modality"] == "IMAGE_REFERENCE"
                assert len(session_history[img_key]["query_history"]) == 1
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()

    anyio.run(_run_session)
    assert session_history == {}


def test_repeat_budget_rejection_preserves_delivered_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_history: dict[str, dict[str, object]] = {}
    oversized = "z" * 2400
    handlers = {
        "search_video": _build_video_handler(
            monkeypatch,
            lambda query, top_k=10: {
                "status": "OK",
                "hits": [_video_hit("wf-shared-1", note=oversized if query == "rejected query" else "")],
            },
            session_history,
        ),
        "search_hybrid": _build_hybrid_handler(
            monkeypatch,
            lambda query, top_k=10, per_query_top_k=10: {
                "status": "OK",
                "candidates": [_hybrid_candidate("pk-shared-1", note=oversized if query == "rejected query" else "")],
            },
            session_history,
        ),
        "search_by_image": _build_image_handler(
            {
                "ref-delivered": [_image_candidate(provenance_ref="prov://ok")],
                "ref-rejected": [_image_candidate(provenance_ref="prov://" + oversized)],
            },
            session_history,
        ),
    }

    cap = 2048
    for tool_name, ok_args, bad_args in (
        ("search_video", {"query": "delivered query"}, {"query": "rejected query"}),
        ("search_hybrid", {"query": "delivered query"}, {"query": "rejected query"}),
        ("search_by_image", {"reference_id": "ref-delivered"}, {"reference_id": "ref-rejected"}),
    ):
        ok_res = mcp_server._execute_tool_call(handlers[tool_name], ok_args, tool_name, cap)
        assert ok_res.is_error is False
        bad_res = mcp_server._execute_tool_call(handlers[tool_name], bad_args, tool_name, cap)
        assert bad_res.is_error is True
        assert json.loads(bad_res.content[0].text)["error_code"] == "MCP_RESPONSE_BUDGET_EXCEEDED"

    img_key = _expected_image_point_key()
    assert session_history["wf-shared-1"]["original_query"] == "delivered query"
    assert len(session_history["wf-shared-1"]["query_history"]) == 1
    assert session_history["pk-shared-1"]["original_query"] == "delivered query"
    assert len(session_history["pk-shared-1"]["query_history"]) == 1
    assert session_history[img_key]["reference_id"] == "ref-delivered"
    assert len(session_history[img_key]["query_history"]) == 1


def test_exception_clears_stale_pending_state_before_failing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_history: dict[str, dict[str, object]] = {}

    def _video_responder(query: str, top_k: int = 10) -> dict[str, object]:
        if query == "boom":
            raise RuntimeError("VIDEO_BACKEND_ERROR")
        return {"status": "OK", "hits": [_video_hit("wf-stale-1")]}

    def _hybrid_responder(query: str, top_k: int = 10, per_query_top_k: int = 10) -> dict[str, object]:
        if query == "boom":
            raise RuntimeError("HYBRID_BACKEND_ERROR")
        return {"status": "OK", "candidates": [_hybrid_candidate("pk-stale-1")]}

    video_handler = _build_video_handler(monkeypatch, _video_responder, session_history)
    hybrid_handler = _build_hybrid_handler(monkeypatch, _hybrid_responder, session_history)
    image_handler = _build_image_handler(
        {
            "ref-stale": [_image_candidate()],
            "ref-boom": RuntimeError("REFERENCE_DIGEST_MISMATCH"),
        },
        session_history,
    )

    video_handler(query="ok")
    with pytest.raises(RuntimeError, match="VIDEO_BACKEND_ERROR"):
        video_handler(query="boom")
    video_handler.commit_session_history()

    hybrid_handler(query="ok")
    with pytest.raises(RuntimeError, match="HYBRID_BACKEND_ERROR"):
        hybrid_handler(query="boom")
    hybrid_handler.commit_session_history()

    image_handler(reference_id="ref-stale")
    with pytest.raises(ValueError):
        image_handler(reference_id="ref-boom")
    image_handler.commit_session_history()

    assert session_history == {}


def test_clear_handler_session_state_discards_staged_records_and_commit_is_idempotent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_history: dict[str, dict[str, object]] = {}
    video_handler = _build_video_handler(
        monkeypatch,
        lambda query, top_k=10: {"status": "OK", "hits": [_video_hit("wf-teardown-1")]},
        session_history,
    )
    hybrid_handler = _build_hybrid_handler(
        monkeypatch,
        lambda query, top_k=10, per_query_top_k=10: {
            "status": "OK",
            "candidates": [_hybrid_candidate("pk-teardown-1")],
        },
        session_history,
    )
    image_handler = _build_image_handler(
        {"ref-teardown": [_image_candidate()]},
        session_history,
    )

    for handler, call_kwargs in (
        (video_handler, {"query": "pending"}),
        (hybrid_handler, {"query": "pending"}),
        (image_handler, {"reference_id": "ref-teardown"}),
    ):
        handler(**call_kwargs)
        assert session_history == {}
        mcp_server._clear_handler_session_state(handler)
        handler.commit_session_history()
        assert session_history == {}

    for handler, call_kwargs in (
        (video_handler, {"query": "commit-once"}),
        (hybrid_handler, {"query": "commit-once"}),
        (image_handler, {"reference_id": "ref-teardown"}),
    ):
        handler(**call_kwargs)
        handler.commit_session_history()
        handler.commit_session_history()

    img_key = _expected_image_point_key()
    assert len(session_history["wf-teardown-1"]["query_history"]) == 1
    assert len(session_history["pk-teardown-1"]["query_history"]) == 1
    assert len(session_history[img_key]["query_history"]) == 1
