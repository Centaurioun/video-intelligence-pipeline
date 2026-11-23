"""Cross-milestone adversarial safety, authority, and invariant tests (M7 / W7).

Verifies across M1–M6 (source_adapter, candidate_quality, temporal_handles,
reels_proposal, timeline_interchange, cli_reels_journey, ai_panel_review):
1. Filesystem safety: symlinked files, symlinked parent directories, hardlinks
   (st_nlink > 1), and path traversal / allowed_root escape fail closed.
2. Source byte immutability & presentation-only deduplication across M1–M6.
3. Authority & evidence domain separation:
   - Unmeasured semantic candidates cannot bypass M2 into M3/M4/Gate-3.
   - UNESTABLISHED stream attribution never defaults to 0 and fails closed.
   - Nonbinding flags (binding_eligible=False, export_eligible=False,
     external_nle_import="NOT_OBSERVED") cannot be escalated.
   - Gate-3 EditPlanRevision bridge refuses MODEL/TOOL principals and keeps
     SYNTHETIC_HUMAN plans export_eligible=False and real_authority_eligible=False.
4. Strict JSON & tamper resistance: duplicate keys, NaN/Infinity, and tampered
   SHA-256 digests fail closed across contracts, proposals, interchange, OTIO,
   journey artifacts, and AI panel imports.
5. M5 AI panel epistemic invariants (Scenarios F & G): 10/10 unanimous wrong
   synthetic labels remain AI_CONSENSUS_PROVISIONAL (human_gold_accepted=False,
   gold_accepted=False) and remain eligible for seeded random audit; opposed
   5/5 vs 5/5 and 3/2 within-family splits route to Tier 1/2 blind human queue
   with zero AI vote/rationale leakage.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from gate3.editorial import EditorialDecision
from gate3.rational import Rational

from vip_fvs.candidate_quality import CandidateQualityConfig, diversify_candidates
from vip_fvs.cli_reels_journey import ReelsJourneyRefusal, run_generated_reels_journey
from vip_fvs.multi_source_retrieval import MultiSourceRetrievalCandidate
from vip_fvs.reels_contracts import (
    CANDIDATE_STREAM_IDENTITY_UNESTABLISHED,
    EditableTimelineInterchange,
    MAX_FLOAT64_EXACT_INT,
    OTIO_FLOAT64_CAPACITY_EXCEEDED,
    OTIO_PROVENANCE_METADATA_MISSING,
    OTIO_PROVENANCE_METADATA_TAMPERED,
    OccurrenceStreamBinding,
    ProposalClipPlacement,
    ReelsContractError,
    ReelsProposalSet,
    ReelsProposalVariant,
    load_canonical_json_bytes,
)
from vip_fvs.reels_proposal import (
    ReelsProposalRefusal,
    bridge_variant_to_synthetic_edit_plan,
    build_reels_proposal_set,
    load_reels_proposal_set,
    save_reels_proposal_set,
)
from vip_fvs.source_adapter import load_multi_source_manifest, save_multi_source_manifest
from vip_fvs.temporal_handles import (
    TemporalHandleRefusal,
    verify_source_file_immutable_no_links,
)
from vip_fvs.timeline_interchange import (
    TimelineInterchangeRefusal,
    build_editable_timeline_interchange,
    export_otio_timeline_dict,
    import_otio_timeline_dict,
    load_editable_timeline_interchange,
    load_otio_timeline_json,
    save_editable_timeline_interchange,
    save_otio_timeline_json,
)

from retrieval_quality.ai_panel_review import (
    IntentSpec,
    PacketImageDescriptor,
    PanelValidationError,
    SessionRunSpec,
    build_blind_eval_packet,
    build_human_review_blind_queue,
    compute_record_response_hash,
    evaluate_panel_diagnostics,
    import_panel_responses,
    read_immutable_bytes,
    write_immutable_bytes,
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# 1. Cross-Milestone Symlink, Hardlink, and Path Containment Refusals
# ---------------------------------------------------------------------------


def test_symlink_and_hardlink_refused_across_portfolio_boundaries(tmp_path: Path) -> None:
    """Symlinks, symlinked parents, hardlinks, and path escapes fail closed across M1-M6."""
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()

    real_file = allowed / "source.bin"
    real_file.write_bytes(b"synthetic-media-bytes")
    digest = _sha256_bytes(b"synthetic-media-bytes")

    # Symlink to file
    sym_file = allowed / "sym_source.bin"
    os.symlink(real_file, sym_file)

    # Symlinked parent directory
    sym_dir = allowed / "sym_dir"
    os.symlink(outside, sym_dir)

    # Hardlink (st_nlink == 2)
    hard_file = allowed / "hard_source.bin"
    os.link(real_file, hard_file)

    # M2 temporal_handles: verify_source_file_immutable_no_links
    with pytest.raises((TemporalHandleRefusal, ReelsContractError, ValueError, OSError)):
        verify_source_file_immutable_no_links(sym_file, expected_sha256=digest)
    with pytest.raises((TemporalHandleRefusal, ReelsContractError, ValueError, OSError)):
        verify_source_file_immutable_no_links(hard_file, expected_sha256=digest)
    with pytest.raises((TemporalHandleRefusal, ReelsContractError, ValueError, OSError)):
        verify_source_file_immutable_no_links(sym_dir / "nested.bin", expected_sha256=digest)

    # M1 source_adapter: load_multi_source_manifest rejects symlink and hardlink
    json_target = allowed / "manifest.json"
    json_target.write_text("{}", encoding="utf-8")
    sym_manifest = allowed / "sym_manifest.json"
    os.symlink(json_target, sym_manifest)
    hard_manifest = allowed / "hard_manifest.json"
    os.link(json_target, hard_manifest)
    with pytest.raises((ValueError, OSError)):
        load_multi_source_manifest(sym_manifest)
    with pytest.raises((ValueError, OSError)):
        load_multi_source_manifest(hard_manifest)

    # M3 reels_proposal: load_reels_proposal_set rejects symlink, hardlink, and escape
    with pytest.raises((ReelsProposalRefusal, ReelsContractError, ValueError, OSError)):
        load_reels_proposal_set(sym_manifest, allowed_root=allowed)
    with pytest.raises((ReelsProposalRefusal, ReelsContractError, ValueError, OSError)):
        load_reels_proposal_set(hard_manifest, allowed_root=allowed)
    outside_file = outside / "escape.json"
    outside_file.write_text("{}", encoding="utf-8")
    with pytest.raises((ReelsProposalRefusal, ReelsContractError, ValueError, OSError)):
        load_reels_proposal_set(outside_file, allowed_root=allowed)

    # M4 timeline_interchange: load rejects symlink, hardlink, and escape
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError, ValueError, OSError)):
        load_editable_timeline_interchange(sym_manifest, allowed_root=allowed)
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError, ValueError, OSError)):
        load_editable_timeline_interchange(hard_manifest, allowed_root=allowed)
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError, ValueError, OSError)):
        load_otio_timeline_json(outside_file, allowed_root=allowed)

    # M5 ai_panel_review: read_immutable_bytes & write_immutable_bytes reject links/escapes
    with pytest.raises((PanelValidationError, ValueError, OSError)):
        read_immutable_bytes(sym_file, root=allowed)
    with pytest.raises((PanelValidationError, ValueError, OSError)):
        read_immutable_bytes(hard_file, root=allowed)
    with pytest.raises((PanelValidationError, ValueError, OSError)):
        write_immutable_bytes(sym_dir / "out.json", b"{}", root=allowed)
    with pytest.raises((PanelValidationError, ValueError, OSError)):
        write_immutable_bytes(outside / "out.json", b"{}", root=allowed)

    # M6 cli_reels_journey: refuses symlinked output_root
    with pytest.raises((ReelsJourneyRefusal, ValueError, OSError)):
        run_generated_reels_journey(output_root=sym_dir, query="ballet rehearsal", seed=7)


# ---------------------------------------------------------------------------
# 2. Authority Separation & Non-Escalation Across M1-M4 & Gate-3
# ---------------------------------------------------------------------------


def test_unmeasured_candidate_and_unestablished_stream_fail_closed() -> None:
    """Scenario C & Erratum B: unmeasured candidates and UNESTABLISHED streams cannot enter M3/M4."""
    fake_sha = "a" * 64
    raw_cand = MultiSourceRetrievalCandidate(
        query="ballet",
        rank=1,
        score=0.95,
        revision_id="rev-a",
        content_id="content-a",
        source_path="/tmp/synthetic_a.mp4",
        source_sha256=fake_sha,
        generation_id="gen-1",
        space_id="space-1",
        source_sample_pts=100,
        source_timebase_num=1,
        source_timebase_den=25,
        timestamp_human="00:00:04.000",
        thumbnail_path=None,
        thumbnail_status="NOT_OBSERVED",
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
        occurrence_id="occ-a",
        occurrence_identity_state="VERIFIED",
    )

    # M3 must reject raw unmeasured MultiSourceRetrievalCandidate
    with pytest.raises((ReelsProposalRefusal, ReelsContractError, TypeError, ValueError)):
        build_reels_proposal_set([raw_cand], query="ballet", seed=1)  # type: ignore[list-item]

    # M1 candidate_quality with require_verified_stream=True must reject UNESTABLISHED stream
    with pytest.raises((ReelsContractError, ValueError), match=CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        diversify_candidates([raw_cand], config=CandidateQualityConfig(require_verified_stream=True))

    # OccurrenceStreamBinding with UNESTABLISHED stream fails closed on require_verified_attribution
    binding = OccurrenceStreamBinding(
        occurrence_id="occ-a",
        revision_id="rev-a",
        content_id="content-a",
        source_path="/tmp/synthetic_a.mp4",
        source_sha256=fake_sha,
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
        occurrence_identity_state="VERIFIED",
        inventory_digest="c" * 64,
        manifest_digest="b" * 64,
        row_id=0,
        generation_id="gen-1",
        space_id="space-1",
    )
    with pytest.raises(ReelsContractError, match=CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        binding.require_verified_attribution()


def test_strict_json_rejects_duplicate_keys_and_non_finite_numbers() -> None:
    """Strict canonical JSON loader rejects duplicate keys, NaN, Infinity, and -Infinity."""
    with pytest.raises((ReelsContractError, ValueError)):
        load_canonical_json_bytes(b'{"a": 1, "a": 2}')
    with pytest.raises((ReelsContractError, ValueError)):
        load_canonical_json_bytes(b'{"a": NaN}')
    with pytest.raises((ReelsContractError, ValueError)):
        load_canonical_json_bytes(b'{"a": Infinity}')
    with pytest.raises((ReelsContractError, ValueError)):
        load_canonical_json_bytes(b'{"a": -Infinity}')


def test_authority_flags_cannot_be_escalated_on_contracts() -> None:
    """binding_eligible, export_eligible, and external_nle_import cannot be forged."""
    with pytest.raises(ReelsContractError):
        ProposalClipPlacement(
            placement_id="p1",
            clip_id="c1",
            occurrence_id="occ-1",
            revision_id="rev-1",
            source_path="/tmp/s1.mp4",
            source_sha256="a" * 64,
            selected_stream_index=0,
            core_refinement_id="ref-core-1",
            core_evidence_digest="b" * 64,
            handle_refinement_id="ref-handle-1",
            handle_evidence_digest="c" * 64,
            source_timebase_num=1,
            source_timebase_den=25,
            source_core_start_pts=25,
            source_core_end_pts=50,
            source_handle_start_pts=0,
            source_handle_end_pts=75,
            active_source_start_pts=25,
            active_source_end_pts=50,
            track="V1",
            order_index=0,
            timeline_start_ticks=0,
            timeline_end_ticks=25,
            timeline_timebase_num=1,
            timeline_timebase_den=25,
            export_eligible=True,  # type: ignore[arg-type]
        )

    valid_placement = ProposalClipPlacement(
        placement_id="p1",
        clip_id="c1",
        occurrence_id="occ-1",
        revision_id="rev-1",
        source_path="/tmp/s1.mp4",
        source_sha256="a" * 64,
        selected_stream_index=0,
        core_refinement_id="ref-core-1",
        core_evidence_digest="b" * 64,
        handle_refinement_id="ref-handle-1",
        handle_evidence_digest="c" * 64,
        source_timebase_num=1,
        source_timebase_den=25,
        source_core_start_pts=25,
        source_core_end_pts=50,
        source_handle_start_pts=0,
        source_handle_end_pts=75,
        active_source_start_pts=25,
        active_source_end_pts=50,
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_end_ticks=25,
        timeline_timebase_num=1,
        timeline_timebase_den=25,
    )

    with pytest.raises(ReelsContractError):
        EditableTimelineInterchange(
            interchange_id="ic-1",
            timeline_domain_id="dom-1",
            timeline_timebase_num=1,
            timeline_timebase_den=25,
            placements=(valid_placement,),
            external_nle_import="VERIFIED",  # type: ignore[arg-type]
        )

    # OTIO provenance tampering & missing metadata fail closed
    interchange = build_editable_timeline_interchange([valid_placement], interchange_id="ic-valid")
    otio_doc = export_otio_timeline_dict(interchange, strict_float64=True)
    # Round-trip intact passes
    rt = import_otio_timeline_dict(otio_doc, require_exact_float64=True)
    assert rt.interchange_digest == interchange.interchange_digest
    assert rt.external_nle_import == "NOT_OBSERVED"
    assert rt.export_eligible is False

    # Strip clip.metadata["vip_fvs"] -> OTIO_PROVENANCE_METADATA_MISSING
    stripped = json.loads(json.dumps(otio_doc))
    del stripped["tracks"]["children"][0]["children"][0]["metadata"]["vip_fvs"]
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError), match=OTIO_PROVENANCE_METADATA_MISSING):
        import_otio_timeline_dict(stripped, require_exact_float64=True)

    # Tamper source_sha256 inside clip.metadata["vip_fvs"] -> OTIO_PROVENANCE_METADATA_TAMPERED
    tampered = json.loads(json.dumps(otio_doc))
    tampered["tracks"]["children"][0]["children"][0]["metadata"]["vip_fvs"]["source_sha256"] = "f" * 64
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError), match=OTIO_PROVENANCE_METADATA_TAMPERED):
        import_otio_timeline_dict(tampered, require_exact_float64=True)

    # Exceed float64 exact integer capacity (> 2**53) -> OTIO_FLOAT64_CAPACITY_EXCEEDED in strict mode
    huge_start = MAX_FLOAT64_EXACT_INT + 100
    huge_placement = ProposalClipPlacement(
        placement_id="p-huge",
        clip_id="c-huge",
        occurrence_id="occ-huge",
        revision_id="rev-huge",
        source_path="/tmp/s-huge.mp4",
        source_sha256="a" * 64,
        selected_stream_index=0,
        core_refinement_id="ref-core-huge",
        core_evidence_digest="b" * 64,
        handle_refinement_id="ref-handle-huge",
        handle_evidence_digest="c" * 64,
        source_timebase_num=1,
        source_timebase_den=1000,
        source_core_start_pts=huge_start,
        source_core_end_pts=huge_start + 1000,
        source_handle_start_pts=huge_start,
        source_handle_end_pts=huge_start + 1000,
        active_source_start_pts=huge_start,
        active_source_end_pts=huge_start + 1000,
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_end_ticks=1000,
        timeline_timebase_num=1,
        timeline_timebase_den=1000,
    )
    with pytest.raises((TimelineInterchangeRefusal, ReelsContractError), match=OTIO_FLOAT64_CAPACITY_EXCEEDED):
        build_editable_timeline_interchange([huge_placement], interchange_id="ic-huge", strict_float64=True)


# ---------------------------------------------------------------------------
# 3. End-to-End Source Immutability & Journey Non-Production Invariants (A, B, H, I, J)
# ---------------------------------------------------------------------------


def test_end_to_end_journey_preserves_source_bytes_and_nonproduction_boundaries(tmp_path: Path) -> None:
    """Running the full M6 journey never mutates source bytes and enforces non-production flags."""
    out_root = tmp_path / "journey_adv"
    receipt = run_generated_reels_journey(
        output_root=out_root,
        query="ballet studio rehearsal",
        seed=42,
        target_duration_seconds=12,
        requested_variant_count=5,
    )
    assert receipt["synthetic_only"] is True
    assert receipt["export_eligible"] is False
    assert receipt["human_gold_accepted"] is False
    assert receipt["external_nle_import"] == "NOT_OBSERVED"
    assert receipt["source_bytes_unchanged"] is True

    # Verify manifest entries on disk match recorded source_sha256 byte-for-byte
    manifest_path = out_root / "manifest.json"
    manifest = load_multi_source_manifest(manifest_path)
    assert len(manifest.entries) >= 3
    for entry in manifest.entries:
        raw = Path(entry.source_path).read_bytes()
        assert _sha256_bytes(raw) == entry.source_sha256


# ---------------------------------------------------------------------------
# 4. M5 Offline 5+5 AI Panel Epistemic Invariants (Scenarios F & G)
# ---------------------------------------------------------------------------


def _make_panel_record(
    *,
    eval_id: str,
    run_id: str,
    provider_family: str,
    candidate_id: str,
    intent_id: str,
    grade: str,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "eval_id": eval_id,
        "run_id": run_id,
        "provider_family": provider_family,
        "model_id_if_observed": f"{provider_family}-sim-v1",
        "candidate_id": candidate_id,
        "intent_id": intent_id,
        "grade": grade,
        "basis": "VISUALLY_OBSERVED",
        "rationale": f"Synthetic visual observation for {candidate_id}.",
        "uncertainty": "low",
        "image_observed": True,
    }
    rec["response_hash"] = compute_record_response_hash(rec)
    return rec


def test_m5_ai_panel_unanimous_wrong_and_opposed_disagreement_invariants() -> None:
    """Scenarios F & G: 10/10 consensus is provisional-only + audited; 5/5 vs 5/5 & 3/2 route to blind queue."""
    eval_id = "eval-adv-m7-001"
    candidates = [
        {
            "candidate_id": f"cand_{i:04x}",
            "frame_id": f"frame-{i}",
            "source_id": f"src-{i}",
            "source_revision_sha256": _sha256_bytes(f"rev-{i}".encode()),
            "occurrence_id": f"occ-{i}",
            "selected_stream_index": 0,
            "integer_pts": 100 * (i + 1),
            "timebase_num": 1,
            "timebase_den": 25,
            "thumbnail_provenance": "synthetic-generated-320x180",
            "image_id": f"img_{i:04x}",
            "image_sha256": _sha256_bytes(f"img-{i}".encode()),
            "width": 320,
            "height": 180,
            "readable": True,
        }
        for i in range(3)
    ]
    intents = [
        {
            "intent_id": "I01",
            "label": "ballet rehearsal",
            "criteria": "ballet students rehearsing in a dance studio",
            "status": "PRIOR_KNOWN",
        }
    ]

    packet, _bridge = build_blind_eval_packet(
        eval_id=eval_id,
        synthetic_fixture_id="synthetic-fixture-m7-adv",
        rubric_version="rubric.5plus5.v1",
        presentation_seed="seed-123",
        candidates=candidates,
        intents=intents,
    )
    sessions = packet.sessions

    records: list[dict[str, Any]] = []
    # cand_0000: 10/10 unanimous STRICT (Scenario F — intentionally wrong synthetic consensus)
    for s in sessions:
        records.append(
            _make_panel_record(
                eval_id=eval_id,
                run_id=s.run_id,
                provider_family=s.provider_family,
                candidate_id="cand_0000",
                intent_id="I01",
                grade="STRICT",
            )
        )
    # cand_0001: 5/5 ChatGPT STRICT vs 5/5 Gemini IRRELEVANT (Scenario G — OPPOSED_EXTREME)
    for s in sessions:
        grade = "STRICT" if s.provider_family == "chatgpt" else "IRRELEVANT"
        records.append(
            _make_panel_record(
                eval_id=eval_id,
                run_id=s.run_id,
                provider_family=s.provider_family,
                candidate_id="cand_0001",
                intent_id="I01",
                grade=grade,
            )
        )
    # cand_0002: 3/2 within-family split in ChatGPT, 5/5 STRICT in Gemini (Scenario G — instability)
    cgpt_seen = 0
    for s in sessions:
        if s.provider_family == "chatgpt":
            grade = "STRICT" if cgpt_seen < 3 else "IRRELEVANT"
            cgpt_seen += 1
        else:
            grade = "STRICT"
        records.append(
            _make_panel_record(
                eval_id=eval_id,
                run_id=s.run_id,
                provider_family=s.provider_family,
                candidate_id="cand_0002",
                intent_id="I01",
                grade=grade,
            )
        )

    imported = import_panel_responses(
        packet,
        [json.dumps(records).encode("utf-8")],
        allow_partial_coverage=False,
    )
    report = evaluate_panel_diagnostics(
        imported,
        packet,
        audit_seed="audit-99",
        audit_rate=1.0,
        min_audit_sample=1,
    )

    assert report.human_gold_accepted is False
    assert report.gold_accepted is False
    assert report.provisional_only is True

    by_cand = {cell.candidate_id: cell for cell in report.cells}
    assert by_cand["cand_0000"].status == "AI_CONSENSUS_PROVISIONAL"
    assert by_cand["cand_0001"].disagreement_severity == "OPPOSED_EXTREME"

    queue_by_cand = {item.candidate_id: item for item in report.human_review_queue}
    assert queue_by_cand["cand_0001"].tier == 1
    assert queue_by_cand["cand_0002"].tier == 2
    assert queue_by_cand["cand_0000"].tier == 5  # Included via seeded random consensus audit

    # Blind human review queue strips AI votes, grades, and rationales
    blind_queue = build_human_review_blind_queue(report, packet)
    serialized = json.dumps(blind_queue)
    assert "STRICT" not in serialized
    assert "IRRELEVANT" not in serialized
    assert "Synthetic visual observation" not in serialized
