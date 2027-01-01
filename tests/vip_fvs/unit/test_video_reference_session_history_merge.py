"""Synthetic unit tests for composing video-reference projection with canonical session history."""
from __future__ import annotations

from types import SimpleNamespace
from typing import Callable

import pytest

from vip_fvs._mcp_retrieval_records import _record_session_retrieval_hits
from vip_fvs._mcp_video_reference import build_search_by_video_reference_tool
from vip_fvs._retrieval_history import canonical_identity_matches, compose_resolver_history
from vip_fvs.video_reference_session import RETENTION_SECONDS, VideoReferenceSessionHistory
from vip_fvs.visual_rag_contracts import RationalTimebase, VideoWindowCandidateIdentity
from vip_fvs.visual_rag_evidence import _retrieval_evidence_block


_GEN_A = "1" * 64
_GEN_B = "2" * 64
_IDX_REV = "11111111-1111-4111-8111-111111111111"
_SPACE_ID = "3" * 64
_PROFILE_FP = "4" * 64
_WF_DEFAULT = "5" * 64
_WF_SHARED = "6" * 64
_WF_VIDEO_ONLY = "7" * 64
_WF_AMBIG = "8" * 64
_WF_CLEAR = "9" * 64


class _FakeClock:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _sample_hit(**overrides: object) -> dict[str, object]:
    source_rev = str(overrides.get("source_revision_id", "src-rev-1"))
    occ_id = str(overrides.get("occurrence_id", "occ-1"))
    hit: dict[str, object] = {
        "generation_id": _GEN_A,
        "revision_id": _IDX_REV,
        "video_space_id": _SPACE_ID,
        "profile_fingerprint": _PROFILE_FP,
        "window_fingerprint": _WF_DEFAULT,
        "source_sha256": "a" * 64,
        "source_revision_id": source_rev,
        "occurrence_id": occ_id,
        "occurrence_bindings": [
            {"occurrence_id": occ_id, "source_revision_id": source_rev},
        ],
        "rank": 1,
        "score": 0.91,
    }
    hit.update(overrides)
    return hit


def _make_compose_harness(
    clock: _FakeClock | None = None,
) -> tuple[
    VideoReferenceSessionHistory,
    dict[str, dict[str, object]],
    Callable[[], dict[str, dict[str, object]]],
]:
    history = VideoReferenceSessionHistory(clock=clock or _FakeClock())
    resolver_history: dict[str, dict[str, object]] = {}
    ambiguous_keys: set[str] = set()
    history.register_clear_listener(ambiguous_keys.clear)
    tool = build_search_by_video_reference_tool(
        object(),
        session_history=history,
        session_key=history.session_key,
        resolver_history=resolver_history,
    )

    def compose() -> dict[str, dict[str, object]]:
        return compose_resolver_history(
            resolver_history,
            tool.get_resolver_projection(),
            ambiguous_keys,
        )

    return history, resolver_history, compose


def _record_video_ref(
    history: VideoReferenceSessionHistory,
    hit: dict[str, object],
    query_id: str,
    reference_id: str = "ref-1",
) -> None:
    history.record_search(
        history.session_key,
        "VIDEO_REFERENCE",
        {
            "status": "OK",
            "query_id": query_id,
            "reference_id": reference_id,
            "hits": [hit],
        },
    )


def _record_text_video(
    resolver_history: dict[str, dict[str, object]],
    hit: dict[str, object],
    query_id: str,
    query: str = "kitchen",
) -> None:
    _record_session_retrieval_hits(
        resolver_history,
        query=query,
        response={"status": "OK", "query_id": query_id, "hits": [hit]},
    )


def _resolved_video_candidate(hit: dict[str, object]) -> SimpleNamespace:
    identity = VideoWindowCandidateIdentity(
        generation_id=str(hit["generation_id"]),
        revision_id=str(hit["revision_id"]),
        video_space_id=str(hit["video_space_id"]),
        profile_fingerprint=str(hit["profile_fingerprint"]),
        window_fingerprint=str(hit["window_fingerprint"]),
        source_sha256=str(hit.get("source_sha256", "a" * 64)),
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=30,
        timebase=RationalTimebase(1, 30),
        occurrence_id=str(hit["occurrence_id"]),
    )
    return SimpleNamespace(
        identity=identity,
        authoritative_source_revision_id=str(hit["source_revision_id"]),
        authoritative_occurrence_id=str(hit["occurrence_id"]),
    )


def test_scenario_3a_compose_projection_preserves_ambiguous_poisoning() -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    _record_text_video(resolver_history, _sample_hit(generation_id=_GEN_A), "q-text-1")
    _record_text_video(resolver_history, _sample_hit(generation_id=_GEN_B), "q-text-2")
    assert resolver_history[_WF_DEFAULT] == {"retrieval_history_status": "AMBIGUOUS"}

    _record_video_ref(video_history, _sample_hit(generation_id=_GEN_A), "q-vid-1")
    composed = compose()
    assert composed[_WF_DEFAULT] == {"retrieval_history_status": "AMBIGUOUS"}
    assert resolver_history[_WF_DEFAULT] == {"retrieval_history_status": "AMBIGUOUS"}


def test_scenario_3a_reverse_cross_modality_conflict_poisons_history() -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    _record_text_video(resolver_history, _sample_hit(generation_id=_GEN_A), "q-text-1")
    _record_video_ref(video_history, _sample_hit(generation_id=_GEN_B), "q-vid-1")
    composed = compose()
    assert composed[_WF_DEFAULT] == {"retrieval_history_status": "AMBIGUOUS"}


def test_video_reference_ambiguous_projection_propagates_to_composed_history() -> None:
    video_history, _, compose = _make_compose_harness()
    _record_video_ref(video_history, _sample_hit(generation_id=_GEN_A), "q-vid-1")
    _record_video_ref(video_history, _sample_hit(generation_id=_GEN_B), "q-vid-2")
    composed = compose()
    assert composed[_WF_DEFAULT] == {"retrieval_history_status": "AMBIGUOUS"}


@pytest.mark.parametrize("order", ["video_then_text", "text_then_video"])
def test_scenario_3b_identical_cross_modality_hits_merge_and_verify_available(order: str) -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    text_hit = _sample_hit(rank=2, score=0.77)
    video_hit = _sample_hit(rank=1, score=0.95, artifact_sha256="f" * 64)

    if order == "video_then_text":
        _record_video_ref(video_history, video_hit, "q-vid-1")
        _record_text_video(resolver_history, text_hit, "q-text-1")
    else:
        _record_text_video(resolver_history, text_hit, "q-text-1")
        _record_video_ref(video_history, video_hit, "q-vid-1")

    composed = compose()
    entry = composed[_WF_DEFAULT]
    assert entry["retrieval_history_status"] == "MATCHED"
    assert "revision_id" not in entry
    assert len(entry["query_history"]) == 2
    modalities = {item["query_modality"] for item in entry["query_history"]}
    assert modalities == {"VIDEO_REFERENCE", "TEXT_VIDEO"}

    evidence, matched = _retrieval_evidence_block(_resolved_video_candidate(text_hit), composed)
    assert matched is True
    assert evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["evidence_class"] == "MATCHED"


def test_optional_canonical_fields_and_receipt_digest_normalize_across_modalities() -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    text_hit = _sample_hit(source_sha256=None, occurrence_bindings=None)
    video_hit = _sample_hit(artifact_sha256="e" * 64, receipt_sha256="d" * 64)
    video_hit.pop("source_sha256")
    video_hit.pop("occurrence_bindings")

    _record_text_video(resolver_history, text_hit, "q-text-1")
    _record_video_ref(video_history, video_hit, "q-vid-1")
    projection = video_history.resolver_projection(video_history.session_key)
    assert "revision_id" not in projection[_WF_DEFAULT]
    assert projection[_WF_DEFAULT]["occurrence_bindings"] == ()
    assert canonical_identity_matches(
        {**resolver_history[_WF_DEFAULT], "receipt_sha256": "0" * 64},
        {**projection[_WF_DEFAULT], "receipt_sha256": "1" * 64},
    )

    composed = compose()
    assert composed[_WF_DEFAULT]["retrieval_history_status"] == "MATCHED"
    assert len(composed[_WF_DEFAULT]["query_history"]) == 2


def test_scenario_3c_expiry_isolates_text_video_and_preserves_ambiguous() -> None:
    clock = _FakeClock(1000.0)
    video_history, resolver_history, compose = _make_compose_harness(clock)

    shared = _sample_hit(window_fingerprint=_WF_SHARED, rank=2, score=0.72)
    video_only = _sample_hit(window_fingerprint=_WF_VIDEO_ONLY, rank=1, score=0.88)
    ambiguous_a = _sample_hit(window_fingerprint=_WF_AMBIG, generation_id=_GEN_A)
    ambiguous_b = _sample_hit(window_fingerprint=_WF_AMBIG, generation_id=_GEN_B)

    _record_text_video(resolver_history, shared, "q-text-shared", query="pouring coffee")
    _record_text_video(resolver_history, ambiguous_a, "q-text-a")
    _record_text_video(resolver_history, ambiguous_b, "q-text-b")
    _record_video_ref(
        video_history,
        {**shared, "rank": 1, "score": 0.96, "artifact_sha256": "c" * 64},
        "q-vid-shared",
        reference_id="ref-shared",
    )
    _record_video_ref(video_history, video_only, "q-vid-only", reference_id="ref-only")
    before = compose()

    assert _WF_VIDEO_ONLY in before
    assert len(before[_WF_SHARED]["query_history"]) == 2

    clock.advance(RETENTION_SECONDS + 1.0)
    after = compose()

    assert _WF_VIDEO_ONLY not in after
    assert after[_WF_AMBIG] == {"retrieval_history_status": "AMBIGUOUS"}
    shared_entry = after[_WF_SHARED]
    assert shared_entry["retrieval_history_status"] == "MATCHED"
    assert shared_entry["query_modality"] == "TEXT_VIDEO"
    assert shared_entry["original_query"] == "pouring coffee"
    assert shared_entry["query_id"] == "q-text-shared"
    assert "reference_id" not in shared_entry
    assert "artifact_sha256" not in shared_entry
    assert [q["query_modality"] for q in shared_entry["query_history"]] == ["TEXT_VIDEO"]

    evidence, matched = _retrieval_evidence_block(_resolved_video_candidate(shared), after)
    assert matched is True
    assert evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["query_modality"] == "TEXT_VIDEO"


def test_clear_prunes_only_video_reference_entries() -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    hit = _sample_hit(window_fingerprint=_WF_CLEAR)
    _record_text_video(resolver_history, hit, "q-text-1")
    _record_video_ref(video_history, hit, "q-vid-1")
    assert len(compose()[_WF_CLEAR]["query_history"]) == 2

    video_history.clear()
    after = compose()
    assert [q["query_modality"] for q in after[_WF_CLEAR]["query_history"]] == ["TEXT_VIDEO"]


def test_compose_projection_is_idempotent_across_repeated_calls() -> None:
    video_history, resolver_history, compose = _make_compose_harness()
    hit = _sample_hit(rank=1, score=0.92)
    _record_video_ref(video_history, hit, "q-vid-1")

    first_snapshot = compose()[_WF_DEFAULT]
    second_snapshot = compose()[_WF_DEFAULT]
    assert second_snapshot == first_snapshot
    assert second_snapshot["retrieval_history_status"] == "MATCHED"

    _record_text_video(resolver_history, hit, "q-text-2", query="espresso")
    merged_first = compose()[_WF_DEFAULT]
    merged_second = compose()[_WF_DEFAULT]
    assert merged_second == merged_first
    assert len(merged_second["query_history"]) == 2
