"""Integration tests for W5 / M4 proposal-to-interchange-to-OTIO-to-Gate3 round-trip."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import gate0
import gate0.media.source_guard
import gate3
import gate3.authority
import gate3.container
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
import persistent_local_index
import vip_fvs
from vip_fvs import reels_contracts as rc
import vip_fvs.reels_proposal as rp
import vip_fvs.timeline_interchange as ti


WORKTREE_ROOT = Path(__file__).resolve().parents[3]


def _make_request_identity(
    *,
    request_id: str,
    candidate_ref: str,
    revision_id: str,
    container_path: Path,
    source_sha256: str,
    stream_index: int,
    start_pts: int,
    end_pts: int,
    attempt_id: str,
    idempotency_key: str,
    time_base: tuple[int, int],
) -> dict[str, Any]:
    request = {
        "request_id": request_id,
        "candidate_assertion_ref": candidate_ref,
        "source_revision_id": revision_id,
        "source_locator": str(container_path),
        "expected_source_sha256": source_sha256,
        "selected_stream_index": stream_index,
        "requested_start_pts": start_pts,
        "requested_end_pts": end_pts,
        "producer_attempt_id": attempt_id,
        "idempotency_key": idempotency_key,
        "expected_timebase": list(time_base),
    }
    request_digest = hashlib.sha256(
        json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return {
        "request_id": request_id,
        "candidate_assertion_ref": candidate_ref,
        "producer_attempt_id": attempt_id,
        "idempotency_key": idempotency_key,
        "request_digest": request_digest,
        "request": request,
    }


def _make_synthetic_refinement(
    mp4_path: Path,
    *,
    revision_id: str,
    start_pts: int,
    end_pts: int,
    request_id: str,
    timebase_num: int = 1,
    attempt_id: str = "attempt_w5_int",
) -> dict[str, Any]:
    facts = gate3.container.parse_iso_bmff_timing(str(mp4_path), selected_stream_index=0)
    tb = TimeBase(timebase_num, facts["media_timescale"])
    table = PtsTable(tb, tuple(facts["pts_ticks"]))
    req_id_env = _make_request_identity(
        request_id=request_id,
        candidate_ref=f"cand_{request_id}",
        revision_id=revision_id,
        container_path=mp4_path,
        source_sha256=facts["source_bytes_sha256"],
        stream_index=facts["stream_index"],
        start_pts=start_pts,
        end_pts=end_pts,
        attempt_id=attempt_id,
        idempotency_key=f"idem_{request_id}",
        time_base=(tb.num, tb.den),
    )
    record = refine(
        table,
        (start_pts, end_pts),
        attempt_id=attempt_id,
        tool_identity={"name": "synthetic_m4_int_refiner", "version": "1.0"},
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id=revision_id,
        source_content_digest=facts["source_bytes_sha256"],
        stream_index=facts["stream_index"],
        container_path=str(mp4_path),
        selected_stream_index=facts["stream_index"],
        request_identity=req_id_env,
    )
    assert "blocked" not in record
    assert is_binding_eligible(record) is True
    return record


def _build_measured_clip(
    tmp_path: Path,
    *,
    clip_id: str,
    occurrence_id: str,
    revision_id: str,
    media_timescale: int,
    sample_deltas: tuple[int, ...],
    core_span: tuple[int, int],
    handle_span: tuple[int, int],
    timebase_num: int = 1,
    mp4_bytes_override: bytes | None = None,
    row_id: int = 0,
) -> rc.MeasuredClipWithHandles:
    mp4_path = tmp_path / f"{clip_id}_{occurrence_id}.mp4"
    mp4_bytes = (
        mp4_bytes_override
        if mp4_bytes_override is not None
        else build_mp4(media_timescale=media_timescale, sample_deltas=sample_deltas)
    )
    mp4_path.write_bytes(mp4_bytes)
    source_sha = hashlib.sha256(mp4_bytes).hexdigest()

    core_ref = _make_synthetic_refinement(
        mp4_path,
        revision_id=revision_id,
        start_pts=core_span[0],
        end_pts=core_span[1],
        request_id=f"req_core_{clip_id}",
        timebase_num=timebase_num,
    )
    handle_ref = _make_synthetic_refinement(
        mp4_path,
        revision_id=revision_id,
        start_pts=handle_span[0],
        end_pts=handle_span[1],
        request_id=f"req_handle_{clip_id}",
        timebase_num=timebase_num,
    )
    binding = rc.OccurrenceStreamBinding(
        occurrence_id=occurrence_id,
        revision_id=revision_id,
        content_id=f"content_{revision_id}",
        source_path=str(mp4_path),
        source_sha256=source_sha,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED",
        inventory_digest="1" * 64,
        manifest_digest="2" * 64,
        row_id=row_id,
        generation_id="gen_m4_int",
        space_id="space_m4_int",
    )
    return rc.MeasuredClipWithHandles(
        clip_id=clip_id,
        occurrence_binding=binding,
        core_refinement=core_ref,
        handle_refinement=handle_ref,
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
    )


def _build_multi_source_pool(tmp_path: Path) -> tuple[rc.MeasuredClipWithHandles, ...]:
    """Create 6 measured clips across 4 distinct occurrences (2 identical-byte copies) and mixed timebases."""
    shared_mp4 = build_mp4(media_timescale=25, sample_deltas=(25,) * 18)
    c1 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ1_pal",
        occurrence_id="occ_dance_01",
        revision_id="rev_dance_01",
        media_timescale=25,
        sample_deltas=(25,) * 18,
        core_span=(50, 200),  # 6.0s at 1/25, nonzero start PTS=50
        handle_span=(25, 250),
        timebase_num=1,
        mp4_bytes_override=shared_mp4,
        row_id=1,
    )
    c2 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ2_dup_bytes",
        occurrence_id="occ_dance_02_copy",
        revision_id="rev_dance_02_copy",
        media_timescale=25,
        sample_deltas=(25,) * 18,
        core_span=(75, 250),  # 7.0s at 1/25, identical source_sha256 as occ_dance_01
        handle_span=(25, 300),
        timebase_num=1,
        mp4_bytes_override=shared_mp4,
        row_id=2,
    )
    assert c1.occurrence_binding.source_sha256 == c2.occurrence_binding.source_sha256
    assert c1.occurrence_binding.occurrence_id != c2.occurrence_binding.occurrence_id

    c3 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ3_vfr_ms",
        occurrence_id="occ_rehearsal_03",
        revision_id="rev_rehearsal_03",
        media_timescale=1000,
        sample_deltas=(1000,) * 20,
        core_span=(3000, 11000),  # 8.0s at 1/1000, nonzero start PTS=3000
        handle_span=(1000, 14000),
        timebase_num=1,
        row_id=3,
    )
    c4 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ4_ntsc_1001",
        occurrence_id="occ_stage_04",
        revision_id="rev_stage_04",
        media_timescale=30000,
        sample_deltas=(1001,) * 15,
        core_span=(1001, 9009),  # 8 * 1001 ticks at 1/30000
        handle_span=(0, 12012),
        timebase_num=1,
        row_id=4,
    )
    c5 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ1_pal_b",
        occurrence_id="occ_dance_01",
        revision_id="rev_dance_01",
        media_timescale=25,
        sample_deltas=(25,) * 18,
        core_span=(225, 350),  # 5.0s at 1/25
        handle_span=(200, 400),
        timebase_num=1,
        mp4_bytes_override=shared_mp4,
        row_id=5,
    )
    c6 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ3_vfr_ms_b",
        occurrence_id="occ_rehearsal_03",
        revision_id="rev_rehearsal_03",
        media_timescale=1000,
        sample_deltas=(1000,) * 20,
        core_span=(12000, 18000),  # 6.0s at 1/1000
        handle_span=(11000, 19000),
        timebase_num=1,
        row_id=6,
    )
    return (c1, c2, c3, c4, c5, c6)


def test_five_variant_proposal_set_interchange_otio_and_gate3_roundtrip(tmp_path: Path) -> None:
    """End-to-end M3 -> M4 -> OTIO JSON -> M4 -> Gate-3 SYNTHETIC_FIXTURE round-trip across 5 variants."""
    clips = _build_multi_source_pool(tmp_path)
    proposal_set = rp.build_reels_proposal_set(
        clips,
        query="grup dans koreografi enerji",
        requested_variant_count=5,
        target_duration_seconds=30,
        seed=42,
        gap_ticks=500,  # intentional timeline gap between placements
    )
    assert proposal_set.status == "PROPOSAL"
    assert len(proposal_set.variants) == 5
    observed_rates = {v.timeline_timebase_den for v in proposal_set.variants}
    assert 30000 in observed_rates

    for variant in proposal_set.variants:
        expected_r_tl = rc.shared_timeline_rate(
            [(p.source_timebase_num, p.source_timebase_den) for p in variant.placements]
        )
        assert variant.timeline_timebase_num == 1
        assert variant.timeline_timebase_den == expected_r_tl
        assert variant.binding_eligible is False
        assert variant.export_eligible is False

        # Build initial Gate-3 SYNTHETIC_FIXTURE EditPlanRevision
        decisions_orig = rp.build_synthetic_human_decisions_for_variant(
            variant,
            plan_revision=1,
            principal_ref="fixture:m4_roundtrip_editor",
        )
        plan_orig = rp.bridge_variant_to_synthetic_edit_plan(
            variant,
            measured_clips=clips,
            decisions=decisions_orig,
            plan_id=f"plan_{variant.variant_id}",
            plan_revision=1,
        )
        assert plan_orig.plan_scope == "SYNTHETIC_FIXTURE"
        assert plan_orig.export_eligible is False
        assert plan_orig.real_authority_eligible is False
        assert plan_orig.export_plan_structurally_valid is True

        # Tier 1: Variant -> EditableTimelineInterchange -> disk -> EditableTimelineInterchange
        interchange = ti.build_editable_timeline_interchange(
            variant,
            interchange_id=f"ichg_{variant.variant_id}",
            proposal_set_digest=proposal_set.proposal_set_digest,
            synthetic_plan_digest=plan_orig.digest,
            strict_float64=True,
        )
        assert interchange.otio_float64_exact is True
        assert interchange.external_nle_import == "NOT_OBSERVED"
        assert interchange.binding_eligible is False
        assert interchange.export_eligible is False

        ichg_file = tmp_path / f"{variant.variant_id}.interchange.json"
        ti.save_editable_timeline_interchange(interchange, ichg_file, allowed_root=tmp_path)
        loaded_ichg = ti.load_editable_timeline_interchange(
            ichg_file,
            allowed_root=tmp_path,
            expected_digest=interchange.interchange_digest,
        )
        assert loaded_ichg == interchange
        assert loaded_ichg.interchange_digest == interchange.interchange_digest

        # Tier 2: EditableTimelineInterchange -> OTIO JSON on disk -> load_otio_timeline_json -> import
        otio_file = tmp_path / f"{variant.variant_id}.otio.json"
        ti.save_otio_timeline_json(interchange, otio_file, allowed_root=tmp_path, strict_float64=True)
        roundtripped_ichg = ti.load_otio_timeline_json(
            otio_file,
            allowed_root=tmp_path,
            expected_digest=interchange.interchange_digest,
            require_exact_float64=True,
        )
        assert roundtripped_ichg == interchange
        assert roundtripped_ichg.interchange_digest == interchange.interchange_digest

        # Reconstruct ReelsProposalVariant from round-tripped interchange preserving exact digest
        reconstructed_variant = ti.interchange_to_variant(
            roundtripped_ichg,
            strategy_name=variant.strategy_name,
            target_duration_seconds=variant.target_duration_seconds,
            seed=variant.seed,
            variant_index=variant.variant_index,
            diversity_metadata=variant.diversity_metadata,
            pinned_clip_digests=variant.pinned_clip_digests,
        )
        assert reconstructed_variant == variant
        assert reconstructed_variant.variant_digest == variant.variant_digest

        # Bridge reconstructed variant to Gate-3 EditPlanRevision and verify digest invariance
        plan_roundtrip = rp.bridge_variant_to_synthetic_edit_plan(
            reconstructed_variant,
            measured_clips=clips,
            decisions=decisions_orig,
            plan_id=f"plan_{variant.variant_id}",
            plan_revision=1,
        )
        assert plan_roundtrip.digest == plan_orig.digest
        assert plan_roundtrip.export_eligible is False
        assert plan_roundtrip.real_authority_eligible is False
