from __future__ import annotations

from vip_fvs.mcp_tools import _record_session_retrieval_hits, _store_session_retrieval_history
from vip_fvs.visual_rag_contracts import (
    RationalTimebase,
    ResolvedCandidate,
    VideoWindowCandidateIdentity,
)
from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

_GEN_ID = "1" * 64
_REV_ID = "11111111-1111-4111-8111-111111111111"
_SPACE_ID = "2" * 64
_PROFILE_FP = "3" * 64
_WINDOW_FP = "4" * 64
_SRC_SHA = "5" * 64


def _resolved_video(occurrence_id: str, source_revision_id: str) -> ResolvedCandidate:
    cand = VideoWindowCandidateIdentity(
        generation_id=_GEN_ID,
        revision_id=_REV_ID,
        video_space_id=_SPACE_ID,
        profile_fingerprint=_PROFILE_FP,
        window_fingerprint=_WINDOW_FP,
        source_sha256=_SRC_SHA,
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=100,
        timebase=RationalTimebase(num=1, den=30),
        occurrence_id=occurrence_id,
    )
    return ResolvedCandidate(
        identity=cand,
        authoritative_source_revision_id=source_revision_id,
        authoritative_occurrence_id=occurrence_id,
        trusted_coordinate_domain="SYNTHETIC_PTS",
    )


def _base_hit(**overrides: object) -> dict[str, object]:
    hit: dict[str, object] = {
        "generation_id": _GEN_ID,
        "revision_id": _REV_ID,
        "video_space_id": _SPACE_ID,
        "profile_fingerprint": _PROFILE_FP,
        "window_fingerprint": _WINDOW_FP,
        "score": 0.91,
        "rank": 1,
    }
    hit.update(overrides)
    return hit


def test_record_session_history_compound_key_avoids_sibling_ambiguity():
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    response = {
        "status": "OK",
        "hits": [
            _base_hit(occurrence_id="occ-1", source_revision_id="srev-1", rank=1),
            _base_hit(occurrence_id="occ-2", source_revision_id="srev-2", rank=2),
        ],
    }

    _record_session_retrieval_hits(session_history, query="sunset", response=response)

    assert (_WINDOW_FP, "occ-1") in session_history
    assert (_WINDOW_FP, "occ-2") in session_history
    assert _WINDOW_FP not in session_history

    block1, ok1 = _retrieval_evidence_block(_resolved_video("occ-1", "srev-1"), session_history)
    block2, ok2 = _retrieval_evidence_block(_resolved_video("occ-2", "srev-2"), session_history)

    assert ok1 is True
    assert block1["retrieval_history_status"] == "AVAILABLE"
    assert block1["original_query"] == "sunset"
    assert block1["rank"] == 1

    assert ok2 is True
    assert block2["retrieval_history_status"] == "AVAILABLE"
    assert block2["original_query"] == "sunset"
    assert block2["rank"] == 2


def test_record_session_history_multi_occurrence_window_hit_resolves_all_bindings():
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    response = {
        "status": "OK",
        "hits": [
            _base_hit(
                occurrence_id=None,
                source_revision_id=None,
                binding_eligible=False,
                occurrence_bindings=[
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-1", "relative_path": "a.mp4", "source_sha256": _SRC_SHA},
                    {"occurrence_id": "occ-2", "source_revision_id": "srev-2", "relative_path": "b.mp4", "source_sha256": _SRC_SHA},
                ],
            ),
        ],
    }

    _record_session_retrieval_hits(session_history, query="ocean", response=response)

    assert set(session_history.keys()) == {(_WINDOW_FP, "occ-1"), (_WINDOW_FP, "occ-2")}
    assert session_history[(_WINDOW_FP, "occ-1")]["occurrence_id"] == "occ-1"
    assert session_history[(_WINDOW_FP, "occ-1")]["source_revision_id"] == "srev-1"
    assert session_history[(_WINDOW_FP, "occ-2")]["occurrence_id"] == "occ-2"
    assert session_history[(_WINDOW_FP, "occ-2")]["source_revision_id"] == "srev-2"

    block1, ok1 = _retrieval_evidence_block(_resolved_video("occ-1", "srev-1"), session_history)
    block2, ok2 = _retrieval_evidence_block(_resolved_video("occ-2", "srev-2"), session_history)
    block3, ok3 = _retrieval_evidence_block(_resolved_video("occ-3", "srev-3"), session_history)

    assert ok1 is True and block1["retrieval_history_status"] == "AVAILABLE"
    assert ok2 is True and block2["retrieval_history_status"] == "AVAILABLE"
    assert ok3 is False and block3["retrieval_history_status"] == "NOT_OBSERVED"


def test_record_session_history_single_binding_without_top_level_occ_uses_compound_key():
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    response = {
        "status": "OK",
        "hits": [
            _base_hit(
                occurrence_id=None,
                source_revision_id=None,
                occurrence_bindings=(
                    {"occurrence_id": "occ-solo", "source_revision_id": "srev-solo"},
                ),
            ),
        ],
    }

    _record_session_retrieval_hits(session_history, query="forest", response=response)

    assert list(session_history.keys()) == [(_WINDOW_FP, "occ-solo")]
    block, ok = _retrieval_evidence_block(_resolved_video("occ-solo", "srev-solo"), session_history)
    assert ok is True
    assert block["retrieval_history_status"] == "AVAILABLE"


def test_true_conflict_on_compound_key_transitions_permanently_to_ambiguous():
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    first = {"status": "OK", "hits": [_base_hit(occurrence_id="occ-1", source_revision_id="srev-1", rank=1)]}
    conflict = {"status": "OK", "hits": [_base_hit(occurrence_id="occ-1", source_revision_id="srev-1", rank=2)]}
    sibling = {"status": "OK", "hits": [_base_hit(occurrence_id="occ-2", source_revision_id="srev-2", rank=1)]}

    _record_session_retrieval_hits(session_history, query="q1", response=first)
    _record_session_retrieval_hits(session_history, query="q2", response=conflict)
    # Replaying first must NOT clear permanent AMBIGUOUS.
    _record_session_retrieval_hits(session_history, query="q1", response=first)
    # Unrelated sibling occurrence stays clean.
    _record_session_retrieval_hits(session_history, query="q1", response=sibling)

    assert session_history[(_WINDOW_FP, "occ-1")] == {"retrieval_history_status": "AMBIGUOUS"}

    block1, ok1 = _retrieval_evidence_block(_resolved_video("occ-1", "srev-1"), session_history)
    block2, ok2 = _retrieval_evidence_block(_resolved_video("occ-2", "srev-2"), session_history)
    assert ok1 is False and block1["retrieval_history_status"] == "AMBIGUOUS"
    assert ok2 is True and block2["retrieval_history_status"] == "AVAILABLE"


def test_retrieval_evidence_block_fails_closed_if_either_compound_or_window_is_ambiguous():
    # Case 1: valid compound record, but window-level record is AMBIGUOUS.
    hist_window_ambiguous: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        hist_window_ambiguous,
        query="q1",
        response={"status": "OK", "hits": [_base_hit(occurrence_id="occ-1", source_revision_id="srev-1")]},
    )
    _store_session_retrieval_history(hist_window_ambiguous, _WINDOW_FP, {"x": 1})
    _store_session_retrieval_history(hist_window_ambiguous, _WINDOW_FP, {"x": 2})

    block, ok = _retrieval_evidence_block(_resolved_video("occ-1", "srev-1"), hist_window_ambiguous)
    assert ok is False
    assert block["retrieval_history_status"] == "AMBIGUOUS"

    # Case 2: valid window-level multi-occurrence record, but compound record is AMBIGUOUS.
    hist_compound_ambiguous: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        hist_compound_ambiguous,
        query="q1",
        response={
            "status": "OK",
            "hits": [
                _base_hit(
                    occurrence_id=None,
                    source_revision_id=None,
                    occurrence_bindings=[
                        {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                        {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                    ],
                )
            ],
        },
    )
    _store_session_retrieval_history(hist_compound_ambiguous, (_WINDOW_FP, "occ-1"), {"x": 1})
    _store_session_retrieval_history(hist_compound_ambiguous, (_WINDOW_FP, "occ-1"), {"x": 2})

    block1, ok1 = _retrieval_evidence_block(_resolved_video("occ-1", "srev-1"), hist_compound_ambiguous)
    block2, ok2 = _retrieval_evidence_block(_resolved_video("occ-2", "srev-2"), hist_compound_ambiguous)
    assert ok1 is False and block1["retrieval_history_status"] == "AMBIGUOUS"
    assert ok2 is True and block2["retrieval_history_status"] == "AVAILABLE"
