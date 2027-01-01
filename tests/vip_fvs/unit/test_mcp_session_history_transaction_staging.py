"""Synthetic unit and MCP protocol tests for transactional session history staging."""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage

from vip_fvs import hybrid_product_serving, mcp_server, mcp_tools, video_serving
from vip_fvs._mcp_image_reference import build_search_by_image_tool
from vip_fvs._mcp_retrieval_records import (
    _record_session_retrieval_hits,
    _store_session_retrieval_history,
)
from vip_fvs._mcp_video_reference import build_search_by_video_reference_tool
from vip_fvs._retrieval_history import (
    SessionHistoryTransactionStore,
    compose_resolver_history,
)
from vip_fvs.query_modality import QueryModality
from vip_fvs.video_reference_session import VideoReferenceSessionHistory


def _call_tool_sequence(
    server: Any,
    calls: list[tuple[str, dict[str, Any] | None]],
) -> list[Any]:
    async def _run() -> list[Any]:
        client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
        server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
        results: list[Any] = []
        async with anyio.create_task_group() as group:
            group.start_soon(
                server.run, server_receive, server_send, server.create_initialization_options(),
            )
            async with ClientSession(client_receive, client_send) as client:
                await client.initialize()
                for name, arguments in calls:
                    results.append(await client.call_tool(name, arguments))
            await client_send.aclose()
            await client_receive.aclose()
            group.cancel_scope.cancel()
        return results

    return anyio.run(_run)


def _sample_video_hit(**overrides: object) -> dict[str, object]:
    source_revision_id = str(overrides.get("source_revision_id", "rev-1"))
    occurrence_id = str(overrides.get("occurrence_id", "occ-1"))
    hit: dict[str, object] = {
        "generation_id": "g" * 64,
        "revision_id": "r" * 64,
        "video_space_id": "space-video-v1",
        "profile_fingerprint": "p" * 64,
        "window_fingerprint": "wf-staging-1",
        "source_sha256": "a" * 64,
        "source_revision_id": source_revision_id,
        "occurrence_id": occurrence_id,
        "occurrence_bindings": [
            {"occurrence_id": occurrence_id, "source_revision_id": source_revision_id},
        ],
        "rank": 1,
        "score": 0.91,
    }
    hit.update(overrides)
    return hit


def _sample_hybrid_candidate(**overrides: object) -> dict[str, object]:
    cand: dict[str, object] = {
        "point_key": "pt-staging-1",
        "generation_id": "g" * 64,
        "semantic_space_id": "space-point-v1",
        "source_revision_id": "rev-1",
        "occurrence_id": "occ-1",
        "selected_stream_index": 0,
        "source_sample_pts": 100,
        "timebase_num": 1,
        "timebase_den": 30,
        "rank": 1,
        "rrf_score": 0.88,
        "dense_score": 0.81,
    }
    cand.update(overrides)
    return cand


def _make_image_reference_context(note: str = "") -> SimpleNamespace:
    entry = SimpleNamespace(
        modality=QueryModality.IMAGE_REFERENCE,
        reference_id="img-ref-1",
        provenance_ref="prov-img-1",
        source_revision_id="rev-img-1",
    )
    candidate = SimpleNamespace(
        rank=1,
        row_id=7,
        similarity_score=0.93,
        candidate_source_sha256="b" * 64,
        source_revision_id="rev-1",
        occurrence_id="occ-1",
        occurrence_identity_state="VERIFIED",
        stream_index=0,
        stream_attribution_state="VERIFIED",
        source_sample_pts=120,
        source_timebase_num=1,
        source_timebase_den=30,
        provenance_ref=f"prov-hit-1-{note}" if note else "prov-hit-1",
    )
    result = SimpleNamespace(
        reference_id="img-ref-1",
        reference_media_sha256="c" * 64,
        reference_source_revision_id="rev-img-1",
        reference_provenance_ref="prov-img-1",
        target_representation="POINT",
        target_generation_id="g" * 64,
        semantic_space_id="space-point-v1",
        generation_attestation_sha256="d" * 64,
        metadata_snapshot_sha256="e" * 64,
        candidates=(candidate,),
    )
    return SimpleNamespace(
        enabled=True,
        registry=SimpleNamespace(entries={"img-ref-1": entry}),
        startup_context=SimpleNamespace(
            allow_image_reference=True,
            expected_profile_fingerprint="f" * 64,
        ),
        engine=SimpleNamespace(query_image_reference=lambda *a, **kw: result),
        index_root="/tmp/synthetic-index",
        generation_spec=object(),
        runtime=object(),
        expected_attestation_sha256="d" * 64,
        metadata_snapshot=object(),
        expected_metadata_snapshot_sha256="e" * 64,
        expected_metadata_scope=SimpleNamespace(runtime_identity="rt-1"),
        expected_manifest_digest="f" * 64,
    )


def _register_synthetic_video_handler(
    monkeypatch: pytest.MonkeyPatch,
    session_history: Any,
    response_fn: Any,
) -> dict[str, Any]:
    monkeypatch.setattr(video_serving, "search_admitted_video", response_fn)
    handlers: dict[str, Any] = {}
    mcp_tools._register_video_search(
        handlers,
        {
            "index_root": "/tmp/synthetic-video",
            "generation_id": "g" * 64,
            "revision_id": "r" * 64,
            "admission_receipt_sha256": "a" * 64,
            "runtime": object(),
        },
        session_history,
    )
    return handlers


def _register_synthetic_hybrid_handler(
    monkeypatch: pytest.MonkeyPatch,
    session_history: Any,
    response_fn: Any,
) -> dict[str, Any]:
    monkeypatch.setattr(hybrid_product_serving, "search_admitted_points_hybrid", response_fn)
    hybrid_context = SimpleNamespace(
        point_metadata_snapshot=SimpleNamespace(
            scope=SimpleNamespace(
                generation_id="g" * 64,
                semantic_space_id="space-point-v1",
            ),
        ),
        expected_point_snapshot_sha256="e" * 64,
    )
    handlers: dict[str, Any] = {}
    mcp_tools._register_hybrid_search(handlers, hybrid_context, session_history)
    return handlers


def test_transaction_store_overlay_reads_writes_deletes_and_merges() -> None:
    backing: dict[str, dict[str, object]] = {}
    store = SessionHistoryTransactionStore(backing)
    base_hit = _sample_video_hit(rank=2, score=0.70)
    _record_session_retrieval_hits(
        store, query="committed query", response={"status": "OK", "query_id": "q-0", "hits": [base_hit]},
    )
    assert "wf-staging-1" in backing
    assert store.in_transaction is False

    store.begin()
    assert store.in_transaction is True
    with pytest.raises(RuntimeError, match="SESSION_HISTORY_TRANSACTION_ALREADY_ACTIVE"):
        store.begin()

    # Two writes to the same key within one transaction merge sequentially against staged state.
    _record_session_retrieval_hits(
        store,
        query="staged first",
        response={"status": "OK", "query_id": "q-1", "hits": [_sample_video_hit(rank=1, score=0.80)]},
    )
    _record_session_retrieval_hits(
        store,
        query="staged second",
        response={"status": "OK", "query_id": "q-2", "hits": [_sample_video_hit(rank=1, score=0.95)]},
    )
    assert store["wf-staging-1"]["original_query"] == "staged second"
    assert len(store["wf-staging-1"]["query_history"]) == 3
    # Canonical backing remains untouched until commit.
    assert backing["wf-staging-1"]["original_query"] == "committed query"
    assert len(backing["wf-staging-1"]["query_history"]) == 1

    # Staged deletion hides key during transaction and restores on rollback.
    store["ephemeral-key"] = {"original_query": "temp"}
    assert set(store) == {"wf-staging-1", "ephemeral-key"}
    assert len(store) == 2
    del store["wf-staging-1"]
    assert "wf-staging-1" not in store
    assert list(store) == ["ephemeral-key"]
    assert len(store) == 1
    with pytest.raises(KeyError):
        _ = store["wf-staging-1"]

    store.rollback()
    assert store.in_transaction is False
    assert set(store) == {"wf-staging-1"}
    assert store["wf-staging-1"]["original_query"] == "committed query"
    assert len(store["wf-staging-1"]["query_history"]) == 1

    # Committed deletion removes from backing.
    store.begin()
    del store["wf-staging-1"]
    store["new-committed"] = {"original_query": "ok"}
    store.commit()
    assert store.in_transaction is False
    assert set(backing) == {"new-committed"}

    # Clear wipes both staged and committed entries.
    store.begin()
    store["staged-before-clear"] = {"original_query": "wiped"}
    store.clear()
    assert store.in_transaction is False
    assert store == {}
    assert backing == {}


def test_budget_rejection_rolls_back_search_video_hybrid_image_and_stub_handler(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = SessionHistoryTransactionStore()
    big_note = "x" * 600
    handlers: dict[str, Any] = {}
    handlers.update(
        _register_synthetic_video_handler(
            monkeypatch,
            store,
            lambda **kw: {
                "status": "OK",
                "query_id": "q-vid-over",
                "hits": [_sample_video_hit(window_fingerprint="wf-over", note=big_note)],
            },
        )
    )
    handlers.update(
        _register_synthetic_hybrid_handler(
            monkeypatch,
            store,
            lambda **kw: {
                "status": "OK",
                "query_id": "q-hyb-over",
                "candidates": [_sample_hybrid_candidate(point_key="pt-over", note=big_note)],
            },
        )
    )
    handlers["search_by_image"] = build_search_by_image_tool(
        _make_image_reference_context(note=big_note),
        session_history=store,
    )

    def stub_search(query: str, top_k: int = 5) -> dict[str, object]:
        _store_session_retrieval_history(
            store, "stub-key-1", {"original_query": query, "rank": 1, "source_revision_id": "rev-stub"},
        )
        return {"status": "OK", "candidates": [{"note": big_note}]}

    handlers["search"] = stub_search

    server = mcp_server._make_server(
        handlers,
        session_history=store,
        max_serialized_response_bytes=180,
    )
    results = _call_tool_sequence(
        server,
        [
            ("search_video", {"query": "oversized video", "top_k": 5}),
            ("search_hybrid", {"query": "oversized hybrid", "top_k": 5}),
            ("search_by_image", {"reference_id": "img-ref-1", "top_k": 5}),
            ("search", {"query": "oversized stub", "top_k": 5}),
        ],
    )
    for res in results:
        assert res.is_error is True
        assert json.loads(res.content[0].text) == {
            "status": "ERROR",
            "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
        }
    assert store == {}
    assert store.in_transaction is False


def test_delivered_responses_commit_staged_history_for_all_three_search_handlers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backing: dict[str, dict[str, object]] = {}
    store = SessionHistoryTransactionStore(backing)
    handlers: dict[str, Any] = {}
    handlers.update(
        _register_synthetic_video_handler(
            monkeypatch,
            store,
            lambda **kw: {
                "status": "OK",
                "query_id": "q-vid-ok",
                "hits": [_sample_video_hit(window_fingerprint="wf-delivered")],
            },
        )
    )
    handlers.update(
        _register_synthetic_hybrid_handler(
            monkeypatch,
            store,
            lambda **kw: {
                "status": "OK",
                "query_id": "q-hyb-ok",
                "candidates": [_sample_hybrid_candidate(point_key="pt-delivered")],
            },
        )
    )
    handlers["search_by_image"] = build_search_by_image_tool(
        _make_image_reference_context(),
        session_history=store,
    )
    # Observe committed state inside a fourth read-only tool call before lifespan teardown clears it.
    observed_snapshot: dict[str, dict[str, object]] = {}

    def snapshot_tool() -> dict[str, object]:
        observed_snapshot.update({k: dict(v) for k, v in backing.items()})
        return {"status": "OK", "libraries": []}

    handlers["library_list"] = snapshot_tool

    server = mcp_server._make_server(
        handlers,
        session_history=store,
        max_serialized_response_bytes=65_536,
    )
    results = _call_tool_sequence(
        server,
        [
            ("search_video", {"query": "delivered video", "top_k": 5}),
            ("search_hybrid", {"query": "delivered hybrid", "top_k": 5}),
            ("search_by_image", {"reference_id": "img-ref-1", "top_k": 5}),
            ("library_list", {}),
        ],
    )
    assert all(res.is_error is False for res in results)
    assert "wf-delivered" in observed_snapshot
    assert observed_snapshot["wf-delivered"]["original_query"] == "delivered video"
    assert "pt-delivered" in observed_snapshot
    assert observed_snapshot["pt-delivered"]["original_query"] == "delivered hybrid"
    image_keys = [
        key for key, row in observed_snapshot.items()
        if row.get("query_modality") == "IMAGE_REFERENCE"
    ]
    assert len(image_keys) == 1
    assert observed_snapshot[image_keys[0]]["reference_id"] == "img-ref-1"
    # Lifespan teardown cleared the store after session exit.
    assert store == {}
    assert backing == {}


def test_delivered_search_followed_by_budget_rejected_repeat_preserves_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    backing: dict[str, dict[str, object]] = {}
    store = SessionHistoryTransactionStore(backing)
    call_count = 0

    def video_response(**kw: object) -> dict[str, object]:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return {
                "status": "OK",
                "query_id": "q-delivered",
                "hits": [_sample_video_hit(window_fingerprint="wf-repeat", rank=1, score=0.88)],
            }
        return {
            "status": "OK",
            "query_id": "q-rejected",
            "hits": [_sample_video_hit(window_fingerprint="wf-repeat", rank=2, score=0.77)],
            "padding": "z" * 1200,
        }

    handlers = _register_synthetic_video_handler(monkeypatch, store, video_response)
    observed: dict[str, dict[str, object]] = {}
    handlers["library_list"] = lambda: observed.update(
        {k: dict(v) for k, v in backing.items()}
    ) or {"status": "OK", "libraries": []}

    server = mcp_server._make_server(
        handlers,
        session_history=store,
        max_serialized_response_bytes=1200,
    )
    first, second, _snap = _call_tool_sequence(
        server,
        [
            ("search_video", {"query": "delivered query", "top_k": 5}),
            ("search_video", {"query": "rejected query", "top_k": 5}),
            ("library_list", {}),
        ],
    )
    assert first.is_error is False
    assert second.is_error is True
    assert json.loads(second.content[0].text) == {
        "status": "ERROR",
        "error_code": "MCP_RESPONSE_BUDGET_EXCEEDED",
    }
    row = observed["wf-repeat"]
    assert row["original_query"] == "delivered query"
    assert row["query_id"] == "q-delivered"
    assert len(row["query_history"]) == 1


def test_execute_tool_call_rolls_back_on_unexpected_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    backing: dict[str, dict[str, object]] = {}
    store = SessionHistoryTransactionStore(backing)
    _store_session_retrieval_history(
        store, "existing", {"original_query": "keep", "source_revision_id": "rev-1"},
    )

    def crashing_invoke(*_args: object, **_kwargs: object) -> Any:
        store["staged-key"] = {"original_query": "boom"}
        raise RuntimeError("UNEXPECTED_DISPATCH_CRASH")

    monkeypatch.setattr(mcp_server, "_invoke_handler", crashing_invoke)
    with pytest.raises(RuntimeError, match="UNEXPECTED_DISPATCH_CRASH"):
        mcp_server._execute_tool_call(
            lambda **kw: {"status": "OK"},
            {},
            "search",
            4096,
            session_history=store,
        )
    assert store.in_transaction is False
    assert set(backing) == {"existing"}
    assert "staged-key" not in store


def test_teardown_clears_staged_and_committed_and_preserves_video_reference_hooks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = SessionHistoryTransactionStore()
    store["committed-k"] = {"original_query": "before"}
    store.begin()
    store["staged-k"] = {"original_query": "uncommitted"}
    video_history = VideoReferenceSessionHistory()

    hit = _sample_video_hit(window_fingerprint="wf-vref-1")
    monkeypatch.setattr(
        video_serving,
        "search_by_video_reference",
        lambda _ctx, _ref_id, _top_k: {
            "status": "OK",
            "query_id": "q-vref-1",
            "reference": {"reference_id": "vref-1"},
            "hits": [hit],
        },
    )
    search_by_video = build_search_by_video_reference_tool(
        object(),
        session_history=video_history,
        session_key=video_history.session_key,
        resolver_history=store,
    )

    # Teardown with active staged overlay clears both staged and committed entries.
    mcp_server._clear_server_session_state(
        {"search_by_video": search_by_video},
        store,
        video_history,
    )
    assert store.in_transaction is False
    assert store == {}

    # Video reference commit and budget-rejection discard remain intact with transactional store.
    fresh_video_history = VideoReferenceSessionHistory()
    fresh_store = SessionHistoryTransactionStore()
    fresh_handler = build_search_by_video_reference_tool(
        object(),
        session_history=fresh_video_history,
        session_key=fresh_video_history.session_key,
        resolver_history=fresh_store,
    )
    rejected = mcp_server._execute_tool_call(
        fresh_handler,
        {"reference_id": "vref-1", "top_k": 5},
        "search_by_video",
        100,
        session_history=fresh_store,
    )
    assert rejected.is_error is True
    assert fresh_video_history.resolver_projection(fresh_video_history.session_key) == {}
    assert fresh_store == {}

    delivered = mcp_server._execute_tool_call(
        fresh_handler,
        {"reference_id": "vref-1", "top_k": 5},
        "search_by_video",
        65_536,
        session_history=fresh_store,
    )
    assert delivered.is_error is False
    assert "wf-vref-1" in fresh_video_history.resolver_projection(fresh_video_history.session_key)
    assert "wf-vref-1" not in fresh_store
    composed = compose_resolver_history(fresh_store, fresh_handler.get_resolver_projection())
    assert "wf-vref-1" in composed
    assert fresh_store.in_transaction is False


def test_build_server_wires_session_history_transaction_store(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    monkeypatch.setattr(mcp_server, "validate_build_server_paths", lambda *_a: SimpleNamespace(profile_path=None))
    monkeypatch.setattr(
        "vip_fvs.actual_pilot_search_transport.validate_actual_pilot_retrieval_ambiguity",
        lambda _args: False,
    )
    monkeypatch.setattr(mcp_server, "resolve_runtime_mode", lambda *_a: (None, None))
    monkeypatch.setattr(mcp_server, "build_runtime_bundle", lambda *_a: SimpleNamespace())
    monkeypatch.setattr(mcp_server, "resolve_video_reference_context", lambda *_a: None)
    monkeypatch.setattr(mcp_server, "build_core_handler_kwargs", lambda *_a: {})

    def fake_build_product_handlers(**kwargs: object) -> dict[str, Any]:
        captured["handlers_history"] = kwargs["session_history"]
        return {"library_list": lambda: {"status": "OK", "libraries": []}}

    def fake_make_server(handlers: dict[str, Any], **kwargs: object) -> object:
        captured["server_history"] = kwargs["session_history"]
        return SimpleNamespace(handlers=handlers, kwargs=kwargs)

    monkeypatch.setattr(mcp_server, "build_product_handlers", fake_build_product_handlers)
    monkeypatch.setattr(mcp_server, "_make_server", fake_make_server)

    mcp_server._build_server(SimpleNamespace())
    assert isinstance(captured["handlers_history"], SessionHistoryTransactionStore)
    assert captured["handlers_history"] is captured["server_history"]
