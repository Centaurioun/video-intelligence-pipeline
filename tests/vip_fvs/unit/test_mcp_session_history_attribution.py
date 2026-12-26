"""Focused regressions for compound MCP session-history attribution (R110)."""
from __future__ import annotations

from vip_fvs.mcp_tools import _record_session_retrieval_hits, _store_session_retrieval_history
from vip_fvs.visual_rag_contracts import (
    RationalTimebase,
    ResolvedCandidate,
    VideoWindowCandidateIdentity,
)
from vip_fvs.visual_rag_evidence import _retrieval_evidence_block


def _resolved_video_candidate(
    window_fingerprint: str,
    occurrence_id: str,
    source_revision_id: str,
) -> ResolvedCandidate:
    ident = VideoWindowCandidateIdentity(
        generation_id="1" * 64,
        revision_id="12345678-1234-4123-8123-123456789abc",
        video_space_id="2" * 64,
        profile_fingerprint="3" * 64,
        window_fingerprint=window_fingerprint,
        source_sha256="4" * 64,
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=90,
        timebase=RationalTimebase(1, 30),
        occurrence_id=occurrence_id,
    )
    return ResolvedCandidate(
        identity=ident,
        authoritative_source_revision_id=source_revision_id,
        authoritative_occurrence_id=occurrence_id,
        trusted_coordinate_domain="SYNTHETIC_PTS",
    )


def _video_hit(window_fingerprint: str, **overrides: object) -> dict[str, object]:
    hit: dict[str, object] = {
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4123-8123-123456789abc",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "window_fingerprint": window_fingerprint,
        "score": 0.92,
        "rank": 1,
    }
    hit.update(overrides)
    return hit


def _history_record(hit: dict[str, object], query: str) -> dict[str, object]:
    return {
        "generation_id": hit["generation_id"],
        "index_revision_id": hit["revision_id"],
        "video_space_id": hit["video_space_id"],
        "profile_fingerprint": hit["profile_fingerprint"],
        "window_fingerprint": hit["window_fingerprint"],
        "source_revision_id": hit["source_revision_id"],
        "occurrence_id": hit["occurrence_id"],
        "occurrence_bindings": (),
        "original_query": query,
        "rank": hit["rank"],
    }


def test_sibling_occurrences_sharing_window_store_and_resolve_independently() -> None:
    wf = "a" * 64
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        session_history,
        query="sunset beach",
        response={"status": "OK", "hits": [
            _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1", rank=1, score=0.95),
            _video_hit("   ", occurrence_id="occ-invalid", source_revision_id="srev-x"),
        ]},
    )
    _record_session_retrieval_hits(
        session_history,
        query="coastal cliff",
        response={"status": "OK", "hits": [
            _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2", rank=3, score=0.81),
        ]},
    )

    assert set(session_history) == {(wf, "occ-1"), (wf, "occ-2")}
    ev1, ok1 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    ev2, ok2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), session_history)
    ev3, ok3 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-3", "srev-3"), session_history)
    assert (ok1, ev1["retrieval_history_status"], ev1["original_query"], ev1["rank"]) == (True, "AVAILABLE", "sunset beach", 1)
    assert (ok2, ev2["retrieval_history_status"], ev2["original_query"], ev2["rank"]) == (True, "AVAILABLE", "coastal cliff", 3)
    assert (ok3, ev3["retrieval_history_status"]) == (False, "NOT_OBSERVED")


def test_same_window_same_occurrence_conflict_is_fail_closed_within_session() -> None:
    wf = "b" * 64
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    occ1_hit = _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1")
    occ2_hit = _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2")
    _record_session_retrieval_hits(session_history, query="first query", response={"status": "OK", "hits": [occ1_hit, occ2_hit]})
    _record_session_retrieval_hits(session_history, query="conflicting query", response={"status": "OK", "hits": [occ1_hit]})
    _record_session_retrieval_hits(session_history, query="first query", response={"status": "OK", "hits": [occ1_hit]})

    assert session_history[(wf, "occ-1")] == {"retrieval_history_status": "AMBIGUOUS"}
    ev1, ok1 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    ev2, ok2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), session_history)
    assert (ok1, ev1["retrieval_history_status"], ev1["evidence_class"]) == (False, "AMBIGUOUS", None)
    assert (ok2, ev2["retrieval_history_status"]) == (True, "AVAILABLE")

    # Resetting the ephemeral session history clears prior session ambiguity.
    session_history.clear()
    _record_session_retrieval_hits(session_history, query="fresh session", response={"status": "OK", "hits": [occ1_hit]})
    ev1_fresh, ok1_fresh = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    assert (ok1_fresh, ev1_fresh["retrieval_history_status"], ev1_fresh["original_query"]) == (True, "AVAILABLE", "fresh session")


def test_legacy_window_key_fallback_resolves_when_no_compound_record_exists() -> None:
    wf = "c" * 64
    legacy_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        legacy_history,
        query="window level query",
        response={"status": "OK", "hits": [_video_hit(
            wf,
            occurrence_bindings=(
                {"occurrence_id": "occ-w1", "source_revision_id": "srev-w1"},
                {"occurrence_id": "occ-w2", "source_revision_id": "srev-w2"},
            ),
        )]},
    )
    assert set(legacy_history) == {wf}
    ev_w2, ok_w2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-w2", "srev-w2"), legacy_history)
    assert (ok_w2, ev_w2["retrieval_history_status"], ev_w2["original_query"]) == (True, "AVAILABLE", "window level query")


def test_legacy_fallback_never_attributes_other_occurrence_or_bypasses_ambiguity() -> None:
    wf = "d" * 64
    occ1_rec = _history_record(_video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1"), "occ1 legacy")
    legacy_only: dict[str | tuple[str, str], dict[str, object]] = {wf: occ1_rec}

    # Legacy window record for occ-1 must never attribute to occ-2.
    ev_other, ok_other = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), legacy_only)
    assert (ok_other, ev_other["retrieval_history_status"]) == (False, "NOT_OBSERVED")

    # Legacy record cannot bypass an AMBIGUOUS exact compound record.
    amb_compound = {**legacy_only, (wf, "occ-1"): {"retrieval_history_status": "AMBIGUOUS"}}
    ev_ac, ok_ac = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), amb_compound)
    assert (ok_ac, ev_ac["retrieval_history_status"]) == (False, "AMBIGUOUS")

    # Non-matching exact compound record prevents fallback to legacy record.
    mismatched_compound = {**legacy_only, (wf, "occ-1"): {**occ1_rec, "source_revision_id": "srev-stale"}}
    ev_mm, ok_mm = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), mismatched_compound)
    assert (ok_mm, ev_mm["retrieval_history_status"]) == (False, "NOT_OBSERVED")

    # Valid exact compound record cannot bypass an AMBIGUOUS legacy window record.
    amb_legacy: dict[str | tuple[str, str], dict[str, object]] = {wf: {"retrieval_history_status": "AMBIGUOUS"}}
    _record_session_retrieval_hits(amb_legacy, query="valid occ2", response={"status": "OK", "hits": [
        _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2"),
    ]})
    ev_al, ok_al = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), amb_legacy)
    assert (ok_al, ev_al["retrieval_history_status"]) == (False, "AMBIGUOUS")


def test_negative_control_window_only_key_fails_sibling_attribution_while_compound_passes() -> None:
    wf = "e" * 64
    hit1 = _video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1", rank=1)
    hit2 = _video_hit(wf, occurrence_id="occ-2", source_revision_id="srev-2", rank=2)
    cand1 = _resolved_video_candidate(wf, "occ-1", "srev-1")
    cand2 = _resolved_video_candidate(wf, "occ-2", "srev-2")

    # Negative control: prior window-only storage keys both sibling hits by `wf`, poisoning to AMBIGUOUS.
    prior_window_only: dict[str | tuple[str, str], dict[str, object]] = {}
    for hit in (hit1, hit2):
        _store_session_retrieval_history(prior_window_only, wf, _history_record(hit, "shared window query"))
    prior_ev1, prior_ok1 = _retrieval_evidence_block(cand1, prior_window_only)
    prior_ev2, prior_ok2 = _retrieval_evidence_block(cand2, prior_window_only)
    assert (prior_ok1, prior_ev1["retrieval_history_status"]) == (False, "AMBIGUOUS")
    assert (prior_ok2, prior_ev2["retrieval_history_status"]) == (False, "AMBIGUOUS")

    # Revised compound-key storage preserves both sibling occurrences independently.
    revised_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(revised_history, query="shared window query", response={"status": "OK", "hits": [hit1, hit2]})
    rev_ev1, rev_ok1 = _retrieval_evidence_block(cand1, revised_history)
    rev_ev2, rev_ok2 = _retrieval_evidence_block(cand2, revised_history)
    assert (rev_ok1, rev_ev1["retrieval_history_status"], rev_ev1["rank"]) == (True, "AVAILABLE", 1)
    assert (rev_ok2, rev_ev2["retrieval_history_status"], rev_ev2["rank"]) == (True, "AVAILABLE", 2)
