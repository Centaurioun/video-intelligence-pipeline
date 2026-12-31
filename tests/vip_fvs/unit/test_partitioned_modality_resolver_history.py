"""Synthetic unit tests for partitioned modality resolver history and read-time composition."""
from __future__ import annotations

from typing import Any

import anyio
from mcp.client.session import ClientSession
from mcp.shared.message import SessionMessage
import pytest

from vip_fvs import mcp_server, video_serving
from vip_fvs._mcp_retrieval_records import _record_session_retrieval_hits
from vip_fvs._mcp_video_reference import (
    build_search_by_video_reference_tool,
    build_visual_evidence_tool,
)
from vip_fvs._retrieval_history import compose_resolver_history
from vip_fvs.video_reference_session import RETENTION_SECONDS, VideoReferenceSessionHistory
from vip_fvs.visual_rag_contracts import (
    DisclosureScope,
    LoadedServerVisualRagContext,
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


def test_scenario_3b_identical_cross_modality_hits_resolve_available() -> None:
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
    _record_session_retrieval_hits(
        text_history, query="kitchen", response={"status": "OK", "query_id": "tq-1", "hits": [text_hit]},
    )
    video_history.record_search(
        video_history.session_key,
        "VIDEO_REFERENCE",
        {"status": "OK", "query_id": "vq-1", "reference_id": "ref-1", "hits": [video_hit]},
    )

    projection = video_history.resolver_projection(video_history.session_key)
    assert "revision_id" not in projection[_WF_KITCHEN]
    assert projection[_WF_KITCHEN]["source_sha256"] == "a" * 64

    ambiguous_keys: set[str] = set()
    composed = compose_resolver_history(text_history, projection, ambiguous_keys)
    assert ambiguous_keys == set()
    assert len(composed[_WF_KITCHEN]["query_history"]) == 2

    evidence, can_claim = _retrieval_evidence_block(_resolved_video_candidate(video_hit), composed)
    assert evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["evidence_class"] == "MATCHED"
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
