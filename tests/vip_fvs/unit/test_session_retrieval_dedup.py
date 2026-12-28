"""Unit tests for idempotent session retrieval history and video reference deduplication."""
from __future__ import annotations

from vip_fvs.mcp_tools import (
    _record_session_retrieval_hits,
    _store_session_retrieval_history,
)
from vip_fvs.video_reference_session import VideoReferenceSessionHistory


def _point_record(
    *,
    query: str = "arabesque",
    rank: int = 1,
    dense_score: float = 0.85,
    source_revision_id: str = "rev-1",
) -> dict[str, object]:
    return {
        "generation_id": "gen-1",
        "semantic_space_id": "space-1",
        "point_key": "pt-1",
        "source_revision_id": source_revision_id,
        "occurrence_id": "occ-1",
        "selected_stream_index": 0,
        "source_sample_pts": 1200,
        "timebase_num": 1,
        "timebase_den": 30000,
        "original_query": query,
        "rank": rank,
        "rrf_score": 0.9,
        "dense_score": dense_score,
        "channel_ranks": (("DENSE", rank),),
        "exact_term_matches": (),
        "exact_term_provenance": (),
    }


def _video_hit(
    *,
    rank: int = 1,
    score: float = 0.88,
    source_revision_id: str = "rev-1",
    occurrence_id: str = "occ-1",
) -> dict[str, object]:
    return {
        "generation_id": "vgen-1",
        "revision_id": "vrev-1",
        "video_space_id": "vspace-1",
        "profile_fingerprint": "prof-1",
        "window_fingerprint": "wfp-1",
        "source_revision_id": source_revision_id,
        "occurrence_id": occurrence_id,
        "occurrence_bindings": [
            {"occurrence_id": occurrence_id, "source_revision_id": source_revision_id},
        ],
        "rank": rank,
        "score": score,
    }


def _video_search_result(
    *,
    query: str = "pirouette",
    rank: int = 1,
    score: float = 0.88,
    source_revision_id: str = "rev-1",
) -> dict[str, object]:
    return {
        "status": "OK",
        "original_query": query,
        "hits": [
            _video_hit(rank=rank, score=score, source_revision_id=source_revision_id),
        ],
    }


def test_store_session_history_deduplicates_identical_point_identity() -> None:
    history: dict[str, dict[str, object]] = {}
    _store_session_retrieval_history(
        history, "pt-1", _point_record(query="first query", rank=3, dense_score=0.71),
    )
    _store_session_retrieval_history(
        history, "pt-1", _point_record(query="second query", rank=1, dense_score=0.94),
    )
    stored = history["pt-1"]
    assert stored.get("retrieval_history_status") != "AMBIGUOUS"
    assert stored["original_query"] == "second query"
    assert stored["rank"] == 1
    assert stored["dense_score"] == 0.94


def test_store_session_history_marks_conflicting_identity_permanently_ambiguous() -> None:
    history: dict[str, dict[str, object]] = {}
    _store_session_retrieval_history(
        history, "pt-1", _point_record(source_revision_id="rev-1"),
    )
    _store_session_retrieval_history(
        history, "pt-1", _point_record(source_revision_id="rev-2"),
    )
    assert history["pt-1"] == {"retrieval_history_status": "AMBIGUOUS"}

    _store_session_retrieval_history(
        history, "pt-1", _point_record(source_revision_id="rev-1"),
    )
    assert history["pt-1"] == {"retrieval_history_status": "AMBIGUOUS"}


def test_record_session_retrieval_hits_retains_latest_video_query_metadata() -> None:
    history: dict[str, dict[str, object]] = {}
    _record_session_retrieval_hits(
        history,
        query="first video query",
        response=_video_search_result(query="first video query", rank=2, score=0.75),
    )
    _record_session_retrieval_hits(
        history,
        query="refined video query",
        response=_video_search_result(query="refined video query", rank=1, score=0.92),
    )
    stored = history["wfp-1"]
    assert stored.get("retrieval_history_status") != "AMBIGUOUS"
    assert stored["original_query"] == "refined video query"
    assert stored["rank"] == 1
    assert stored["dense_score"] == 0.92


def test_video_reference_session_deduplicates_repeat_hits_with_latest_metadata() -> None:
    session = VideoReferenceSessionHistory()
    key = session.session_key

    session.record_search(
        key,
        "TEXT_VIDEO",
        _video_search_result(query="first query", rank=4, score=0.61),
    )
    session.record_search(
        key,
        "VIDEO_REFERENCE",
        _video_search_result(query="second query", rank=1, score=0.95),
    )

    identity = {
        "generation_id": "vgen-1",
        "index_revision_id": "vrev-1",
        "video_space_id": "vspace-1",
        "profile_fingerprint": "prof-1",
        "window_fingerprint": "wfp-1",
        "source_revision_id": "rev-1",
    }
    lookup = session.resolve(key, identity)
    assert lookup.status == "MATCHED"
    assert lookup.record is not None
    assert lookup.record["original_query"] == "second query"
    assert lookup.record["rank"] == 1
    assert lookup.record["score"] == 0.95
    assert lookup.record["query_modality"] == "VIDEO_REFERENCE"

    projection = session.resolver_projection(key)
    assert projection["wfp-1"]["retrieval_history_status"] == "MATCHED"
    assert projection["wfp-1"]["original_query"] == "second query"
    assert projection["wfp-1"]["rank"] == 1


def test_video_reference_session_marks_conflicting_identity_ambiguous() -> None:
    session = VideoReferenceSessionHistory()
    key = session.session_key

    session.record_search(
        key,
        "VIDEO_REFERENCE",
        _video_search_result(source_revision_id="rev-1"),
    )
    session.record_search(
        key,
        "VIDEO_REFERENCE",
        _video_search_result(source_revision_id="rev-2"),
    )

    identity = {
        "generation_id": "vgen-1",
        "index_revision_id": "vrev-1",
        "video_space_id": "vspace-1",
        "profile_fingerprint": "prof-1",
        "window_fingerprint": "wfp-1",
        "source_revision_id": "rev-1",
    }
    assert session.resolve(key, identity).status == "AMBIGUOUS"
    assert session.resolver_projection(key)["wfp-1"] == {
        "retrieval_history_status": "AMBIGUOUS",
    }

    session.record_search(
        key,
        "VIDEO_REFERENCE",
        _video_search_result(source_revision_id="rev-1"),
    )
    assert session.resolve(key, identity).status == "AMBIGUOUS"
