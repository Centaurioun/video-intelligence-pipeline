"""Focused regressions for compound MCP session-history attribution (R110, R134)."""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import pytest

from vip_fvs.mcp_tools import (
    _record_session_retrieval_hits,
    _store_session_retrieval_history,
    build_product_handlers,
)
from vip_fvs.visual_rag_contracts import (
    DisclosureScope,
    LoadedServerVisualRagContext,
    RationalTimebase,
    ResolvedCandidate,
    ServerDisclosureContext,
    TrustedIndexContext,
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
        "source_revision_id": hit.get("source_revision_id"),
        "occurrence_id": hit.get("occurrence_id"),
        "occurrence_bindings": hit.get("occurrence_bindings", ()),
        "original_query": query,
        "rank": hit["rank"],
    }


def _stub_discovery_context(monkeypatch: pytest.MonkeyPatch) -> None:
    import vip_fvs.trusted_discovery_context as tdc

    stub = SimpleNamespace(point_metadata_snapshot=None)
    monkeypatch.setattr(tdc, "build_trusted_discovery_context", lambda **_kw: stub)


def _make_binding(
    window: object,
    fingerprint: str,
    spec: tuple[int, str, str],
) -> tuple[dict[str, object], dict[str, object]]:
    from persistent_local_index.video_persistence import temporal_binding_sha256

    ordinal, occurrence_id, source_revision_id = spec
    auth_ref = f"synthetic-authorization-{occurrence_id}"
    tb_sha = temporal_binding_sha256(
        window_fingerprint=fingerprint,
        occurrence_id=occurrence_id,
        source_revision_id=source_revision_id,
        source_sha256=window.source_sha256,
        authorization_ref=auth_ref,
        stream_index=window.stream_index,
        start_pts=window.start_pts,
        end_pts_exclusive=window.end_pts_exclusive,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    binding = {
        "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id,
        "authorization_ref": auth_ref,
        "temporal_binding_sha256": tb_sha,
    }
    inv_entry = {
        "inventory_ordinal": ordinal,
        "source_sha256": window.source_sha256,
        "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id,
        "authorization_ref": auth_ref,
    }
    return binding, inv_entry


def _build_two_occurrence_spec() -> tuple[object, object, object, str, object]:
    from persistent_local_index.video_persistence import VideoBuildSpec
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.local_semantic import (
        SyntheticEG2Profile,
        fake_text_embedder,
        resolve_synthetic_eg2_runtime,
    )

    profile = SyntheticEG2Profile(
        profile_id="vip07-query-video-synthetic-v1",
        model_identity="vip07-query-video-model-synthetic-v1",
        processor_identity="vip07-query-video-processor-synthetic-v1",
        encoder_contract_id="vip07-query-video-encoder-contract-v1",
        preprocessing_id="vip07-query-video-preprocessing-v1",
        dimension=768,
        normalization_tolerance=1e-6,
        runtime_identity="vip07-query-video-runtime-v1",
    )
    template = VideoBuildSpec.synthetic_fixture()
    cov = dict(template.expected_coverage[0])
    frame = OrderedVideoFrame("frame-0", cov["start_pts"], "b" * 64, None)
    window = OrderedVideoWindow(
        cov["source_sha256"], cov["stream_index"],
        cov["start_pts"], cov["end_pts_exclusive"],
        cov["timebase_num"], cov["timebase_den"],
        cov["construction_id"], cov["sampling_policy_id"],
        cov["sampling_policy_version"], (frame,),
    )
    wf = ordered_video_window_fingerprint(window)
    b1, inv1 = _make_binding(window, wf, (0, "occ-alpha", "synthetic-source-revision-alpha"))
    b2, inv2 = _make_binding(window, wf, (1, "occ-beta", "synthetic-source-revision-beta"))
    cov["window_fingerprint"] = wf
    cov["occurrence_bindings"] = (b1, b2)
    template = replace(template, declared_inventory=(inv1, inv2), expected_coverage=(cov,))
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=fake_text_embedder, video_encoder=lambda _w: None,
    )
    return profile, runtime, window, wf, runtime.bind_video_build_spec(template)


def _persist_two_occurrence_admitted_revision(index_root: Path) -> dict[str, object]:
    from persistent_local_index.video_persistence import (
        AdmissionDecision,
        AdmissionTrustExpectation,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_video_admission,
        resume_video_finalization,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import ProcessorReceipt
    from vip_fvs.local_semantic import fake_text_embedder

    profile, runtime, window, wf, spec = _build_two_occurrence_spec()
    identity = build_video_identity(spec)
    expected = spec.expected_coverage[0]
    receipt = ProcessorReceipt(wf, ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store, window, receipt, expected["occurrence_bindings"],
            fake_text_embedder(("a dancer turns",))[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    canonical = lambda v: json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "query-video-synthetic-trust",
    }
    receipt_sha = hashlib.sha256(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)).hexdigest()
    trust = AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, receipt_sha)
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "query-video-synthetic-trust"), trust)
    return {
        "index_root": index_root,
        "profile": profile,
        "identity": identity,
        "trust": trust,
        "runtime": runtime,
        "window": window,
        "window_fingerprint": wf,
    }


def _candidate_lookup_payload(fixture: dict[str, object], occurrence_id: str) -> dict[str, object]:
    identity = fixture["identity"]
    profile = fixture["profile"]
    window = fixture["window"]
    return {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id,
        "profile_fingerprint": profile.profile_fingerprint,
        "window_fingerprint": fixture["window_fingerprint"],
        "source_sha256": window.source_sha256,
        "selected_stream_index": window.stream_index,
        "start_pts": window.start_pts,
        "end_pts_exclusive": window.end_pts_exclusive,
        "timebase_num": window.timebase_num,
        "timebase_den": window.timebase_den,
        "occurrence_id": occurrence_id,
        "coordinate_domain": "SYNTHETIC_PTS",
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

    session_history.clear()
    _record_session_retrieval_hits(session_history, query="fresh session", response={"status": "OK", "hits": [occ1_hit]})
    ev1_fresh, ok1_fresh = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    assert (ok1_fresh, ev1_fresh["retrieval_history_status"], ev1_fresh["original_query"]) == (True, "AVAILABLE", "fresh session")


def test_legacy_window_key_fallback_resolves_when_no_compound_record_exists() -> None:
    wf = "c" * 64
    legacy_hit = _video_hit(
        wf,
        occurrence_bindings=(
            {"occurrence_id": "occ-w1", "source_revision_id": "srev-w1"},
            {"occurrence_id": "occ-w2", "source_revision_id": "srev-w2"},
        ),
    )
    legacy_history: dict[str | tuple[str, str], dict[str, object]] = {
        wf: _history_record(legacy_hit, "window level query"),
    }
    ev_w2, ok_w2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-w2", "srev-w2"), legacy_history)
    assert (ok_w2, ev_w2["retrieval_history_status"], ev_w2["original_query"]) == (True, "AVAILABLE", "window level query")

    unbound_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(unbound_history, query="unbound legacy", response={"status": "OK", "hits": [_video_hit(wf)]})
    assert set(unbound_history) == {wf}
    ev_unbound, ok_unbound = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-w2", "srev-w2"), unbound_history)
    assert (ok_unbound, ev_unbound["retrieval_history_status"]) == (False, "NOT_OBSERVED")


def test_legacy_fallback_never_attributes_other_occurrence_or_bypasses_ambiguity() -> None:
    wf = "d" * 64
    occ1_rec = _history_record(_video_hit(wf, occurrence_id="occ-1", source_revision_id="srev-1"), "occ1 legacy")
    legacy_only: dict[str | tuple[str, str], dict[str, object]] = {wf: occ1_rec}

    ev_other, ok_other = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), legacy_only)
    assert (ok_other, ev_other["retrieval_history_status"]) == (False, "NOT_OBSERVED")

    amb_compound = {**legacy_only, (wf, "occ-1"): {"retrieval_history_status": "AMBIGUOUS"}}
    ev_ac, ok_ac = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), amb_compound)
    assert (ok_ac, ev_ac["retrieval_history_status"]) == (False, "AMBIGUOUS")

    mismatched_compound = {**legacy_only, (wf, "occ-1"): {**occ1_rec, "source_revision_id": "srev-stale"}}
    ev_mm, ok_mm = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), mismatched_compound)
    assert (ok_mm, ev_mm["retrieval_history_status"]) == (False, "NOT_OBSERVED")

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

    prior_window_only: dict[str | tuple[str, str], dict[str, object]] = {}
    for hit in (hit1, hit2):
        _store_session_retrieval_history(prior_window_only, wf, _history_record(hit, "shared window query"))
    prior_ev1, prior_ok1 = _retrieval_evidence_block(cand1, prior_window_only)
    prior_ev2, prior_ok2 = _retrieval_evidence_block(cand2, prior_window_only)
    assert (prior_ok1, prior_ev1["retrieval_history_status"]) == (False, "AMBIGUOUS")
    assert (prior_ok2, prior_ev2["retrieval_history_status"]) == (False, "AMBIGUOUS")

    revised_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(revised_history, query="shared window query", response={"status": "OK", "hits": [hit1, hit2]})
    rev_ev1, rev_ok1 = _retrieval_evidence_block(cand1, revised_history)
    rev_ev2, rev_ok2 = _retrieval_evidence_block(cand2, revised_history)
    assert (rev_ok1, rev_ev1["retrieval_history_status"], rev_ev1["rank"]) == (True, "AVAILABLE", 1)
    assert (rev_ok2, rev_ev2["retrieval_history_status"], rev_ev2["rank"]) == (True, "AVAILABLE", 2)


def test_product_handlers_search_video_tracked_records_nested_occurrence_bindings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import vip_fvs.video_serving as video_serving

    wf = "f" * 64
    producer_response = {
        "operation": "query-video",
        "status": "OK",
        "query": "dancer spin",
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4123-8123-123456789abc",
        "representation_kind": "VIDEO_WINDOW",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "hits": [{
            **_video_hit(wf, rank=2, score=0.88),
            "evidence_class": "MATCHED",
            "binding_eligible": False,
            "occurrence_bindings": [
                {"occurrence_id": "occ-1", "source_revision_id": "srev-1", "temporal_binding_sha256": "1" * 64},
                {"occurrence_id": "occ-2", "source_revision_id": "srev-2", "temporal_binding_sha256": "2" * 64},
            ],
        }],
    }
    _stub_discovery_context(monkeypatch)
    monkeypatch.setattr(video_serving, "search_admitted_video", lambda **_kw: producer_response)

    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    handlers = build_product_handlers(
        video_config={
            "index_root": tmp_path,
            "generation_id": "1" * 64,
            "revision_id": "12345678-1234-4123-8123-123456789abc",
            "admission_receipt_sha256": "5" * 64,
            "runtime": object(),
        },
        session_history=session_history,
    )
    response = handlers["search_video"](query="dancer spin", top_k=5)

    assert "occurrence_id" not in response["hits"][0]
    assert set(session_history) == {(wf, "occ-1"), (wf, "occ-2")}
    assert session_history[(wf, "occ-1")]["source_revision_id"] == "srev-1"
    assert session_history[(wf, "occ-2")]["source_revision_id"] == "srev-2"

    ev1, ok1 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), session_history)
    ev2, ok2 = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-2", "srev-2"), session_history)
    ev_wrong, ok_wrong = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-2"), session_history)
    assert (ok1, ev1["retrieval_history_status"], ev1["original_query"], ev1["rank"], ev1["binding_eligible"]) == (
        True, "AVAILABLE", "dancer spin", 2, False,
    )
    assert (ok2, ev2["retrieval_history_status"], ev2["original_query"], ev2["rank"], ev2["binding_eligible"]) == (
        True, "AVAILABLE", "dancer spin", 2, False,
    )
    assert (ok_wrong, ev_wrong["retrieval_history_status"]) == (False, "NOT_OBSERVED")


@pytest.mark.parametrize(
    "bad_overrides",
    (
        {"occurrence_bindings": "not-a-sequence"},
        {"occurrence_bindings": {"occurrence_id": "occ-1", "source_revision_id": "srev-1"}},
        {"occurrence_bindings": ["not-a-mapping"]},
        {"occurrence_bindings": [{"occurrence_id": "   ", "source_revision_id": "srev-1"}]},
        {"occurrence_bindings": [{"occurrence_id": "occ-1", "source_revision_id": ""}]},
        {"occurrence_bindings": [{"occurrence_id": 123, "source_revision_id": "srev-1"}]},
        {"occurrence_bindings": [
            {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
            {"occurrence_id": "", "source_revision_id": "srev-2"},
        ]},
        {"occurrence_id": "   ", "source_revision_id": "srev-1"},
        {"occurrence_id": "occ-1"},
        {"occurrence_id": "occ-1", "source_revision_id": "  "},
    ),
)
def test_malformed_bindings_never_downgrade_to_legacy_window_key(
    bad_overrides: dict[str, object],
) -> None:
    wf = "9" * 64
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        session_history,
        query="malformed query",
        response={"status": "OK", "hits": [_video_hit(wf, **bad_overrides)]},
    )
    assert session_history == {}


def test_duplicate_and_conflicting_nested_bindings_deduplicate_or_fail_closed() -> None:
    wf = "8" * 64
    dup_history: dict[str | tuple[str, str], dict[str, object]] = {}
    b1 = {"occurrence_id": "occ-1", "source_revision_id": "srev-1", "temporal_binding_sha256": "1" * 64}
    _record_session_retrieval_hits(
        dup_history,
        query="dedup query",
        response={"status": "OK", "hits": [_video_hit(wf, occurrence_bindings=[b1, dict(b1)])]},
    )
    assert set(dup_history) == {(wf, "occ-1")}
    ev_dup, ok_dup = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), dup_history)
    assert (ok_dup, ev_dup["retrieval_history_status"], ev_dup["original_query"]) == (True, "AVAILABLE", "dedup query")

    conflict_history: dict[str | tuple[str, str], dict[str, object]] = {}
    b1_conflict = {"occurrence_id": "occ-1", "source_revision_id": "srev-2", "temporal_binding_sha256": "2" * 64}
    _record_session_retrieval_hits(
        conflict_history,
        query="conflict query",
        response={"status": "OK", "hits": [_video_hit(wf, occurrence_bindings=[b1, b1_conflict])]},
    )
    _record_session_retrieval_hits(
        conflict_history,
        query="recovery attempt",
        response={"status": "OK", "hits": [_video_hit(wf, occurrence_bindings=[b1])]},
    )
    assert conflict_history == {(wf, "occ-1"): {"retrieval_history_status": "AMBIGUOUS"}}
    ev_c, ok_c = _retrieval_evidence_block(_resolved_video_candidate(wf, "occ-1", "srev-1"), conflict_history)
    assert (ok_c, ev_c["retrieval_history_status"], ev_c["evidence_class"]) == (False, "AMBIGUOUS", None)

    contra_history: dict[str | tuple[str, str], dict[str, object]] = {}
    _record_session_retrieval_hits(
        contra_history,
        query="contradictory top vs nested",
        response={"status": "OK", "hits": [_video_hit(
            wf,
            occurrence_id="occ-top",
            source_revision_id="srev-top",
            occurrence_bindings=[{"occurrence_id": "occ-nested", "source_revision_id": "srev-nested"}],
        )]},
    )
    assert wf not in contra_history
    assert contra_history[(wf, "occ-top")] == {"retrieval_history_status": "AMBIGUOUS"}
    assert contra_history[(wf, "occ-nested")] == {"retrieval_history_status": "AMBIGUOUS"}


def test_generated_admitted_video_producer_handler_recorder_resolver_integration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    fixture = _persist_two_occurrence_admitted_revision(tmp_path / "video_index")
    identity = fixture["identity"]
    trust = fixture["trust"]
    wf = str(fixture["window_fingerprint"])

    _stub_discovery_context(monkeypatch)
    loaded_vis = LoadedServerVisualRagContext(
        index_context=TrustedIndexContext(
            video_index_root=fixture["index_root"],
            video_generation_id=identity.video_generation_id,
            video_revision_id=identity.video_revision_id,
            video_admission_receipt_sha256=trust.admission_receipt_sha256,
            video_expected_mode="SYNTHETIC",
            trusted_coordinate_domain="SYNTHETIC_PTS",
        ),
        disclosure=ServerDisclosureContext(scope=DisclosureScope.METADATA_ONLY),
        artifact_root=None,
        binding_manifests=(),
    )
    session_history: dict[str | tuple[str, str], dict[str, object]] = {}
    handlers = build_product_handlers(
        video_config={
            "index_root": fixture["index_root"],
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "admission_receipt_sha256": trust.admission_receipt_sha256,
            "runtime": fixture["runtime"],
        },
        visual_rag_config=loaded_vis,
        session_history=session_history,
    )

    search_out = handlers["search_video"](query="a dancer turns", top_k=5)
    assert search_out["status"] == "OK"
    assert len(search_out["hits"]) == 1
    assert "occurrence_id" not in search_out["hits"][0]
    assert search_out["hits"][0]["binding_eligible"] is False
    assert set(session_history) == {(wf, "occ-alpha"), (wf, "occ-beta")}

    inspected = handlers["inspect_visual_evidence"](candidates=[
        _candidate_lookup_payload(fixture, "occ-alpha"),
        _candidate_lookup_payload(fixture, "occ-beta"),
    ])
    assert inspected["status"] == "OK"
    items = inspected["bundle"]["items"]
    assert len(items) == 2
    for item, expected_occ, expected_rev in zip(
        items,
        ("occ-alpha", "occ-beta"),
        ("synthetic-source-revision-alpha", "synthetic-source-revision-beta"),
        strict=True,
    ):
        assert item["source_attribution"]["occurrence_id"] == expected_occ
        assert item["source_attribution"]["source_revision_id"] == expected_rev
        assert item["retrieval_evidence"]["retrieval_history_status"] == "AVAILABLE"
        assert item["retrieval_evidence"]["evidence_class"] == "MATCHED"
        assert item["retrieval_evidence"]["original_query"] == "a dancer turns"
        assert item["retrieval_evidence"]["rank"] == 1
        assert item["retrieval_evidence"]["binding_eligible"] is False
        assert item["grounding_constraints"]["can_claim_retrieval_match"] is True
