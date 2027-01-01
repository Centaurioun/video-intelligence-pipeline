"""Synthetic unit tests for partitioned modality resolver history and read-time composition."""
from __future__ import annotations

import json
from typing import Any

import anyio
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import bridge, mcp_server, mcp_tools, video_reference_session, video_serving
from vip_fvs._mcp_retrieval_records import _record_session_retrieval_hits, _store_session_retrieval_history
from vip_fvs._mcp_video_reference import (
    build_search_by_video_reference_tool,
    build_visual_evidence_tool,
)
from vip_fvs._retrieval_history import compose_resolver_history
from vip_fvs.video_reference_session import RETENTION_SECONDS, VideoReferenceSessionHistory
from vip_fvs.visual_rag_contracts import (
    DisclosureScope,
    LoadedServerVisualRagContext,
    PointCandidateIdentity,
    RationalTimebase,
    ResolvedCandidate,
    ServerDisclosureContext,
    TrustedIndexContext,
    VideoWindowCandidateIdentity,
    VisualRagBudget,
)
from vip_fvs.visual_rag_evidence import _retrieval_evidence_block


_WF_KITCHEN = "4" * 64


def _sample_hit(**overrides: object) -> dict[str, object]:
    source_rev = str(overrides.get("source_revision_id", "rev-1"))
    occ_id = str(overrides.get("occurrence_id", "occ-1"))
    hit: dict[str, object] = {
        "generation_id": "1" * 64,
        "revision_id": "11111111-1111-4111-8111-111111111111",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "window_fingerprint": _WF_KITCHEN,
        "source_sha256": "a" * 64,
        "source_revision_id": source_rev,
        "occurrence_id": occ_id,
        "occurrence_bindings": [
            {"occurrence_id": occ_id, "source_revision_id": source_rev},
        ],
        "rank": 1,
        "score": 0.88,
    }
    hit.update(overrides)
    return hit


def _resolved_video_candidate(hit: dict[str, object]) -> ResolvedCandidate:
    cand = VideoWindowCandidateIdentity(
        generation_id=str(hit["generation_id"]),
        revision_id=str(hit["revision_id"]),
        video_space_id=str(hit["video_space_id"]),
        profile_fingerprint=str(hit["profile_fingerprint"]),
        window_fingerprint=str(hit["window_fingerprint"]),
        source_sha256=str(hit.get("source_sha256", "a" * 64)),
        occurrence_id=str(hit["occurrence_id"]),
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=1000,
        timebase=RationalTimebase(1, 1000),
    )
    return ResolvedCandidate(
        identity=cand,
        authoritative_source_revision_id=str(hit["source_revision_id"]),
        authoritative_occurrence_id=str(hit["occurrence_id"]),
        trusted_coordinate_domain="SOURCE_NATIVE_PTS",
        authoritative_runtime_identity=str(hit["profile_fingerprint"]),
    )


def _dummy_loaded_visual_context() -> LoadedServerVisualRagContext:
    return LoadedServerVisualRagContext(
        index_context=TrustedIndexContext(),
        artifact_root=None,
        binding_manifests=(),
        disclosure=ServerDisclosureContext(scope=DisclosureScope.METADATA_ONLY),
        budget=VisualRagBudget(),
    )


def _call_mcp_tool(server: Any, name: str, arguments: dict[str, Any]) -> Any:
    async def _run() -> Any:
        c_send, s_recv = anyio.create_memory_object_stream[SessionMessage](0)
        s_send, c_recv = anyio.create_memory_object_stream[SessionMessage](0)
        async with anyio.create_task_group() as group:
            group.start_soon(server.run, s_recv, s_send, server.create_initialization_options())
            async with ClientSession(c_recv, c_send) as client:
                await client.initialize()
                result = await client.call_tool(name, arguments)
            await c_send.aclose()
            await c_recv.aclose()
            group.cancel_scope.cancel()
        return result

    return anyio.run(_run)


def test_scenario_3a_poisoning_preserved_across_search_by_video() -> None:
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()

    hit_a = _sample_hit(source_sha256="a" * 64)
    hit_b = _sample_hit(source_sha256="b" * 64)
    _record_session_retrieval_hits(text_history, query="kitchen", response={"status": "OK", "hits": [hit_a]})
    _record_session_retrieval_hits(text_history, query="kitchen", response={"status": "OK", "hits": [hit_b]})
    assert text_history[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}

    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [hit_a]},
    )

    ambiguous_keys: set[str] = set()
    composed = compose_resolver_history(
        text_history,
        video_history.resolver_projection(video_history.session_key),
        ambiguous_keys,
    )
    assert composed[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}
    assert _WF_KITCHEN in ambiguous_keys
    assert text_history[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}

    evidence, can_claim = _retrieval_evidence_block(_resolved_video_candidate(hit_a), composed)
    assert evidence["retrieval_history_status"] == "AMBIGUOUS"
    assert can_claim is False


def test_scenario_3a_expiry_sticky_cross_modality_conflict() -> None:
    now = [100.0]
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory(clock=lambda: now[0])
    ambiguous_keys: set[str] = set()

    hit_text = _sample_hit(source_sha256="a" * 64)
    hit_video = _sample_hit(source_sha256="b" * 64)
    _record_session_retrieval_hits(text_history, query="kitchen", response={"status": "OK", "hits": [hit_text]})
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [hit_video]},
    )

    first_view = compose_resolver_history(
        text_history,
        video_history.resolver_projection(video_history.session_key),
        ambiguous_keys,
    )
    assert first_view[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}
    assert _WF_KITCHEN in ambiguous_keys

    now[0] += RETENTION_SECONDS + 1.0
    assert video_history.resolver_projection(video_history.session_key) == {}

    after_expiry = compose_resolver_history(
        text_history,
        video_history.resolver_projection(video_history.session_key),
        ambiguous_keys,
    )
    assert after_expiry[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}
    evidence, can_claim = _retrieval_evidence_block(_resolved_video_candidate(hit_text), after_expiry)
    assert evidence["retrieval_history_status"] == "AMBIGUOUS"
    assert can_claim is False


def _history_adapter(monkeypatch, adapter, now):
    text_hit = _sample_hit()
    reference_hit = _sample_hit(source_sha256="b" * 64)
    monkeypatch.setattr(mcp_tools, "is_video_reference_context_enabled", lambda _: True)
    monkeypatch.setattr(
        video_serving, "search_by_video_reference",
        lambda *_: {"status": "OK", "hits": [reference_hit]},
    )
    monkeypatch.setattr(
        video_serving, "search_admitted_video", lambda **_: {"status": "OK", "hits": [text_hit]},
    )
    config = {
        "index_root": ".", "generation_id": "g", "revision_id": "r",
        "admission_receipt_sha256": "a" * 64, "runtime": object(),
    }
    operations = {"search_video": {"query": "kitchen"}, "search_by_video": {"reference_id": "ref-1"}}
    if adapter == "mcp":
        ledger = VideoReferenceSessionHistory(clock=lambda: now[0])
        monkeypatch.setattr("vip_fvs.trusted_discovery_context.build_trusted_discovery_context", object)
        history = {}
        handlers = mcp_tools.build_product_handlers(
            session_history=history, video_config=config, video_reference_context=object(),
            video_reference_session_history=ledger, visual_rag_config=_dummy_loaded_visual_context(),
        )

        def invoke(name, oversized=False, rejected=False):
            result = mcp_server._execute_tool_call(
                handlers[name], operations[name], name, 128 if oversized else 65536,
            )
            assert result.is_error is (oversized or rejected)
            if oversized:
                assert "MCP_RESPONSE_BUDGET_EXCEEDED" in result.content[0].text

        return invoke, history, ledger, handlers["inspect_visual_evidence"]

    monkeypatch.setattr(
        "vip_fvs.visual_rag_evidence.load_server_visual_rag_context", lambda _: _dummy_loaded_visual_context(),
    )
    class SyntheticLedger(VideoReferenceSessionHistory):
        def __init__(self):
            super().__init__(clock=lambda: now[0])

    monkeypatch.setattr(video_reference_session, "VideoReferenceSessionHistory", SyntheticLedger)
    server = bridge.BridgeServer(
        object(), video_config=config, video_reference_context=object(), visual_rag_config="synthetic",
    )

    def invoke(name, oversized=False, rejected=False):
        with monkeypatch.context() as patch:
            if oversized:
                patch.setattr(bridge, "MAX_LINE_BYTES", 256)
            result = json.loads(server.handle_line(json.dumps({
                "protocol_version": 1, "request_id": "test", "operation": name, "arguments": operations[name],
            }).encode()))
            if oversized:
                assert result["error_code"] == "BRIDGE_RESPONSE_TOO_LARGE"
            elif rejected:
                assert result["error_code"] == "BRIDGE_INTERNAL_ERROR"
            else:
                assert result["status"] == "OK"

    return invoke, server._session_history, server._video_reference_session_history, server._inspect_visual_evidence


@pytest.mark.parametrize("adapter", ["mcp", "bridge"])
@pytest.mark.parametrize("video_first", [False, True])
@pytest.mark.parametrize("eviction", ["ttl", "overflow"])
def test_conflict_survives_eviction_before_first_inspection(monkeypatch, adapter, video_first, eviction):
    now = [100.0]
    invoke, history, ledger, inspector = _history_adapter(monkeypatch, adapter, now)
    monkeypatch.setattr(video_reference_session, "MAX_CANDIDATE_RECORDS", 1)
    if video_first:
        invoke("search_by_video")
        assert not history
    invoke("search_video")
    if not video_first:
        invoke("search_by_video")
    assert history[_WF_KITCHEN]["source_sha256"] == "a" * 64
    assert history[_WF_KITCHEN]["query_modality"] == "TEXT_VIDEO"
    if eviction == "ttl":
        now[0] += RETENTION_SECONDS
    else:
        invoke("search_by_video")
    assert ledger.resolver_projection(ledger.session_key) == {}
    view = inspector.get_composed_resolver_history()
    assert view[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}
    assert not _retrieval_evidence_block(_resolved_video_candidate(_sample_hit()), view)[1]
    ledger.clear()
    assert inspector.get_composed_resolver_history() == history


@pytest.mark.parametrize("adapter", ["mcp", "bridge"])
def test_unserializable_text_response_leaves_no_text_or_conflict(monkeypatch, adapter):
    invoke, history, ledger, inspector = _history_adapter(monkeypatch, adapter, [100.0])
    invoke("search_by_video")
    monkeypatch.setattr(
        video_serving, "search_admitted_video",
        lambda **_: {"status": "OK", "hits": [_sample_hit(score=float("nan"))]},
    )
    invoke("search_video", rejected=True)
    assert history == {}
    assert inspector.get_composed_resolver_history() == ledger.resolver_projection(ledger.session_key)


@pytest.mark.parametrize("adapter", ["mcp", "bridge"])
def test_text_committed_after_video_expiry_remains_available(monkeypatch, adapter):
    now = [100.0]
    invoke, history, ledger, inspector = _history_adapter(monkeypatch, adapter, now)
    invoke("search_by_video")
    now[0] += RETENTION_SECONDS
    invoke("search_video")
    assert not ledger.resolver_projection(ledger.session_key)
    view = inspector.get_composed_resolver_history()
    assert view == history
    assert _retrieval_evidence_block(_resolved_video_candidate(_sample_hit()), view)[1]


@pytest.mark.parametrize("adapter", ["mcp", "bridge"])
@pytest.mark.parametrize("video_first", [False, True])
def test_rejected_second_response_never_commits_a_conflict(monkeypatch, adapter, video_first):
    invoke, history, ledger, inspector = _history_adapter(monkeypatch, adapter, [100.0])
    first, second = ("search_by_video", "search_video") if video_first else ("search_video", "search_by_video")
    invoke(first)
    invoke(second, oversized=True)
    assert bool(history) is not video_first
    assert bool(ledger.resolver_projection(ledger.session_key)) is video_first
    view = inspector.get_composed_resolver_history()
    assert view[_WF_KITCHEN]["source_sha256"] == ("b" if video_first else "a") * 64


@pytest.mark.parametrize("cross_modality", [False, True])
def test_different_temporal_digests_conflict_for_same_occurrence(cross_modality):
    def hit(digest):
        return _sample_hit(occurrence_bindings=[{
            "source_revision_id": "rev-1", "occurrence_id": "occ-1", "temporal_binding_sha256": digest,
        }])

    history = {}
    ledger = VideoReferenceSessionHistory()
    _record_session_retrieval_hits(history, query="kitchen", response={"hits": [hit("a" * 64)]})
    if cross_modality:
        ledger.record_search(ledger.session_key, "VIDEO_REFERENCE", {"hits": [hit("b" * 64)]})
    else:
        _record_session_retrieval_hits(history, query="kitchen", response={"hits": [hit("b" * 64)]})
    view = compose_resolver_history(history, ledger.resolver_projection(ledger.session_key))
    assert view[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}


def test_single_explicit_pair_without_nested_bindings_remains_available():
    hit = _sample_hit(occurrence_bindings=[])
    ledger = VideoReferenceSessionHistory()
    ledger.record_search(ledger.session_key, "VIDEO_REFERENCE", {"hits": [hit]})
    view = ledger.resolver_projection(ledger.session_key)
    assert _retrieval_evidence_block(_resolved_video_candidate(hit), view)[1]


def test_nested_occurrences_preserve_each_pair_without_selecting_a_preferred_one():
    bindings = [
        {"source_revision_id": f"rev-{i}", "occurrence_id": f"occ-{i}",
         "temporal_binding_sha256": str(i) * 64, "authorization_ref": "opaque"}
        for i in (1, 2)
    ]
    hit = _sample_hit(occurrence_bindings=bindings)
    del hit["source_revision_id"], hit["occurrence_id"]
    ledger = VideoReferenceSessionHistory()
    ledger.record_search(ledger.session_key, "VIDEO_REFERENCE", {"hits": [hit], "reference_id": "ref-1"})
    reference = build_search_by_video_reference_tool(
        object(), session_history=ledger, session_key=ledger.session_key,
    )
    projection = reference.get_resolver_projection()
    assert _WF_KITCHEN in projection
    text = {}
    _record_session_retrieval_hits(text, query="kitchen", response={"hits": [hit]})
    for row in (text[_WF_KITCHEN], projection[_WF_KITCHEN]):
        assert row.get("occurrence_id") is None and row.get("source_revision_id") is None
        assert len(row["occurrence_bindings"]) == 2
    view = compose_resolver_history(text, projection)
    identity = {**hit, "index_revision_id": hit["revision_id"]}
    for pair in bindings:
        evidence, matched = _retrieval_evidence_block(_resolved_video_candidate({**hit, **pair}), view)
        assert matched and evidence["reference_id"] == "ref-1"
        assert ledger.resolve(ledger.session_key, {**identity, **pair}).status == "MATCHED"
    wrong_pair = {**identity, "occurrence_id": "occ-1", "source_revision_id": "rev-2"}
    assert not _retrieval_evidence_block(_resolved_video_candidate(wrong_pair), view)[1]
    assert ledger.resolve(ledger.session_key, wrong_pair).status == "NOT_OBSERVED"


@pytest.mark.parametrize("video_first", [False, True])
def test_scenario_3b_identical_cross_modality_hits_resolve_available(video_first: bool) -> None:
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()

    text_hit = _sample_hit(
        rank=2,
        score=0.75,
        occurrence_bindings=[
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "rev-1",
                "authorization_ref": "opaque-ref",
            }
        ],
    )
    video_hit = _sample_hit(rank=1, score=0.93, artifact_sha256="f" * 64)

    def record_video() -> None:
        video_history.record_search(
            video_history.session_key,
            "VIDEO_REFERENCE",
            {"status": "OK", "query_id": "vq-1", "reference_id": "ref-1", "hits": [video_hit]},
        )

    if video_first:
        record_video()
    _record_session_retrieval_hits(
        text_history, query="kitchen", response={"status": "OK", "query_id": "tq-1", "hits": [text_hit]},
    )
    if not video_first:
        record_video()

    projection = video_history.resolver_projection(video_history.session_key)
    assert "revision_id" not in projection[_WF_KITCHEN]
    assert projection[_WF_KITCHEN]["source_sha256"] == "a" * 64

    ambiguous_keys: set[str] = set()
    composed = compose_resolver_history(text_history, projection, ambiguous_keys)
    assert ambiguous_keys == set()
    queries = composed[_WF_KITCHEN]["query_history"]
    assert [(q["query_id"], q["query_modality"]) for q in queries] == [
        ("tq-1", "TEXT_VIDEO"), ("vq-1", "VIDEO_REFERENCE"),
    ]
    assert compose_resolver_history(text_history, projection, ambiguous_keys) == composed

    evidence, can_claim = _retrieval_evidence_block(_resolved_video_candidate(video_hit), composed)
    assert evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["evidence_class"] == "MATCHED"
    assert evidence["query_modality"] == "VIDEO_REFERENCE"
    assert evidence["binding_eligible"] is False
    assert can_claim is True


def test_scenario_3b_identical_hits_without_source_sha256_merge_cleanly() -> None:
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()

    hit = _sample_hit()
    hit.pop("source_sha256")
    _record_session_retrieval_hits(text_history, query="kitchen", response={"status": "OK", "hits": [hit]})
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [hit]},
    )

    ambiguous_keys: set[str] = set()
    composed = compose_resolver_history(
        text_history, video_history.resolver_projection(video_history.session_key), ambiguous_keys,
    )
    assert composed[_WF_KITCHEN].get("retrieval_history_status") != "AMBIGUOUS"
    assert ambiguous_keys == set()


@pytest.mark.parametrize("image_first", [False, True])
def test_same_point_from_hybrid_and_image_survives_video_inspection(image_first: bool) -> None:
    history: dict[str, dict[str, object]] = {}
    point = {
        "generation_id": "1" * 64, "semantic_space_id": "2" * 64, "point_key": "p-1",
        "source_revision_id": "rev-1", "occurrence_id": "occ-1", "selected_stream_index": 0,
        "source_sample_pts": 3, "source_timebase_num": 1, "source_timebase_den": 24,
    }
    # The image adapter carries an additional source digest and explicit timebase aliases.
    image = {
        **point, "query_modality": "IMAGE_REFERENCE", "reference_id": "image-1",
        "candidate_source_sha256": "a" * 64, "timebase_num": 1, "timebase_den": 24,
    }
    if image_first:
        _store_session_retrieval_history(history, "p-1", image)
    _record_session_retrieval_hits(
        history, query="kitchen", response={"status": "OK", "candidates": [point]},
    )
    if not image_first:
        _store_session_retrieval_history(history, "p-1", image)
    ledger = VideoReferenceSessionHistory()
    ledger.record_search(ledger.session_key, "VIDEO_REFERENCE", {"hits": [_sample_hit()]})
    view = compose_resolver_history(history, ledger.resolver_projection(ledger.session_key))
    candidate = ResolvedCandidate(
        PointCandidateIdentity(
            "1" * 64, "2" * 64, "p-1", "rev-1", "a" * 64, "occ-1", 0, 3,
            RationalTimebase(1, 24),
        ),
        "rev-1", "occ-1", "SYNTHETIC_PTS",
    )
    evidence, matched = _retrieval_evidence_block(candidate, view)
    assert matched and evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["binding_eligible"] is False
    assert evidence["query_modality"] == ("TEXT" if image_first else "IMAGE_REFERENCE")
    assert len(view["p-1"]["query_history"]) == 2
    assert view["p-1"]["candidate_source_sha256"] == "a" * 64
    assert _WF_KITCHEN not in history
    assert _retrieval_evidence_block(_resolved_video_candidate(_sample_hit()), view)[1]
    _store_session_retrieval_history(history, "p-1", {**image, "candidate_source_sha256": "b" * 64})
    assert history["p-1"] == {"retrieval_history_status": "AMBIGUOUS"}


def test_image_hits_cannot_fill_each_others_missing_digest() -> None:
    history = {}
    image = {"query_modality": "IMAGE_REFERENCE", "point_key": "p-1"}
    _store_session_retrieval_history(history, "p-1", {**image, "candidate_source_sha256": "a" * 64})
    _store_session_retrieval_history(history, "p-1", image)
    assert history["p-1"] == {"retrieval_history_status": "AMBIGUOUS"}


def test_scenario_3c_expiry_isolates_video_partition_from_text_history() -> None:
    now = [200.0]
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory(clock=lambda: now[0])

    text_only = _sample_hit(window_fingerprint="wf-text-only")
    shared = _sample_hit(window_fingerprint="wf-shared")
    video_only = _sample_hit(window_fingerprint="wf-video-only")

    _record_session_retrieval_hits(
        text_history, query="kitchen", response={"status": "OK", "hits": [text_only, shared]},
    )
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [shared, video_only]},
    )

    before = compose_resolver_history(
        text_history, video_history.resolver_projection(video_history.session_key), set(),
    )
    assert set(before) == {"wf-text-only", "wf-shared", "wf-video-only"}
    assert "wf-video-only" not in text_history

    now[0] += RETENTION_SECONDS + 1.0
    after = compose_resolver_history(
        text_history, video_history.resolver_projection(video_history.session_key), set(),
    )
    assert set(after) == {"wf-text-only", "wf-shared"}
    assert set(text_history) == {"wf-text-only", "wf-shared"}


def test_search_by_video_never_mutates_text_session_history(monkeypatch: pytest.MonkeyPatch) -> None:
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()
    text_hit = _sample_hit(window_fingerprint="wf-text-1")
    video_hit = _sample_hit(window_fingerprint="wf-video-1")
    _record_session_retrieval_hits(text_history, query="kitchen", response={"status": "OK", "hits": [text_hit]})
    snapshot_before = dict(text_history)

    monkeypatch.setattr(
        video_serving,
        "search_by_video_reference",
        lambda _ctx, _ref, _k: {"status": "OK", "query_id": "vq-1", "hits": [video_hit]},
    )
    tool = build_search_by_video_reference_tool(
        object(),
        session_history=video_history,
        session_key=video_history.session_key,
        resolver_history=text_history,
    )
    res = tool("ref-1", 5)
    assert res["status"] == "OK"
    tool.commit_session_history()

    assert text_history == snapshot_before
    projection = tool.get_resolver_projection()
    assert "wf-video-1" in projection
    assert text_history == snapshot_before


def test_visual_evidence_tool_composition_teardown_and_transport_disable() -> None:
    now = [300.0]
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory(clock=lambda: now[0])

    _record_session_retrieval_hits(
        text_history, query="kitchen", response={"status": "OK", "hits": [_sample_hit(source_sha256="a" * 64)]},
    )
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [_sample_hit(source_sha256="b" * 64)]},
    )

    tool = build_visual_evidence_tool(
        _dummy_loaded_visual_context(),
        session_history=text_history,
        video_projection_supplier=lambda: video_history.resolver_projection(video_history.session_key),
    )
    video_history.register_clear_listener(tool.clear_session_cache)

    assert tool.get_composed_resolver_history()[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}
    now[0] += RETENTION_SECONDS + 1.0
    assert tool.get_composed_resolver_history()[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}

    text_history.clear()
    video_history.clear()
    assert tool.get_composed_resolver_history() == {}

    fresh_video = VideoReferenceSessionHistory()
    fresh_video.record_search(
        fresh_video.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-2", "hits": [_sample_hit(window_fingerprint="wf-fresh")]},
    )
    tool.set_video_history_projection(lambda: fresh_video.resolver_projection(fresh_video.session_key))
    assert "wf-fresh" in tool.get_composed_resolver_history()
    tool.set_video_history_refresh(None)
    assert tool.get_composed_resolver_history() == {}


def test_mcp_server_teardown_clears_sticky_ambiguous_keys() -> None:
    text_history: dict[str, dict[str, object]] = {}
    video_history = VideoReferenceSessionHistory()
    _record_session_retrieval_hits(
        text_history, query="kitchen", response={"status": "OK", "hits": [_sample_hit(source_sha256="a" * 64)]},
    )
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "hits": [_sample_hit(source_sha256="b" * 64)]},
    )
    visual_tool = build_visual_evidence_tool(
        _dummy_loaded_visual_context(),
        session_history=text_history,
        video_projection_supplier=lambda: video_history.resolver_projection(video_history.session_key),
    )
    assert visual_tool.get_composed_resolver_history()[_WF_KITCHEN] == {"retrieval_history_status": "AMBIGUOUS"}

    server = mcp_server._make_server(
        {
            "library_list": lambda: {"status": "OK", "libraries": []},
            "inspect_visual_evidence": visual_tool,
        },
        session_transport="single_peer_stdio",
        session_history=text_history,
        video_reference_session_history=video_history,
    )
    result = _call_mcp_tool(server, "library_list", {})
    assert result.is_error is False
    assert text_history == {}
    assert video_history.resolver_projection(video_history.session_key) == {}
    assert visual_tool.get_composed_resolver_history() == {}
