"""Unit tests for W4 / M3 multi-variant nonbinding Reels rough-cut proposal engine."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

import gate0
import gate0.media.source_guard
import gate3
import gate3.authority
import gate3.container
from gate3.editorial import EditorialDecision, ModelToolPrincipalError
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import Rational, TimeBase
from gate3.refinement import is_binding_eligible, refine
import persistent_local_index
import vip_fvs
from vip_fvs.editorial_plan import editorial_decision
from vip_fvs.multi_source_retrieval import MultiSourceRetrievalCandidate
from vip_fvs import reels_contracts as rc
import vip_fvs.reels_proposal as rp


WORKTREE_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_GATE0_TREE_SHA256 = "0151e98a179e35ab5908f3c6d63cbded6157d45aa2b6b7b42bde77f4eae4a611"
EXPECTED_GATE3_TREE_SHA256 = "a25978c99d88ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"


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
    attempt_id: str = "attempt_w4_unit",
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
        tool_identity={"name": "synthetic_m3_refiner", "version": "1.0"},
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
        generation_id="gen_m3_01",
        space_id="space_m3_01",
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


def _build_diverse_pool(tmp_path: Path) -> tuple[rc.MeasuredClipWithHandles, ...]:
    """Create 6 verified measured clips across 4 distinct occurrences (2 with identical bytes) and mixed timebases."""
    shared_mp4 = build_mp4(media_timescale=25, sample_deltas=(25,) * 16)
    c1 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ1_a",
        occurrence_id="occ_dance_01",
        revision_id="rev_dance_01",
        media_timescale=25,
        sample_deltas=(25,) * 16,
        core_span=(25, 175),  # 6s core at 1/25, nonzero start PTS 25
        handle_span=(0, 225),
        mp4_bytes_override=shared_mp4,
        row_id=1,
    )
    c2 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ2_dup_bytes",
        occurrence_id="occ_dance_02_copy",
        revision_id="rev_dance_02_copy",
        media_timescale=25,
        sample_deltas=(25,) * 16,
        core_span=(50, 250),  # 8s core at 1/25, identical source_sha256 as occ_dance_01
        handle_span=(25, 300),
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
        core_span=(2000, 11000),  # 9s core at 1/1000, nonzero start PTS 2000
        handle_span=(1000, 14000),
        row_id=3,
    )
    c4 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ4_ntsc",
        occurrence_id="occ_stage_04",
        revision_id="rev_stage_04",
        media_timescale=30000,
        sample_deltas=(1001,) * 12,
        core_span=(1001, 8008),  # 7 * 1001 * (1001/30000) or 1/30000
        handle_span=(0, 10010),
        row_id=4,
    )
    c5 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ1_b",
        occurrence_id="occ_dance_01",
        revision_id="rev_dance_01",
        media_timescale=25,
        sample_deltas=(25,) * 16,
        core_span=(200, 325),  # 5s core at 1/25
        handle_span=(175, 375),
        mp4_bytes_override=shared_mp4,
        row_id=5,
    )
    c6 = _build_measured_clip(
        tmp_path,
        clip_id="clip_occ3_b",
        occurrence_id="occ_rehearsal_03",
        revision_id="rev_rehearsal_03",
        media_timescale=1000,
        sample_deltas=(1000,) * 20,
        core_span=(12000, 18000),  # 6s core at 1/1000
        handle_span=(11000, 19000),
        row_id=6,
    )
    return (c1, c2, c3, c4, c5, c6)


def test_erratum_c_runtime_import_origin() -> None:
    for mod in (vip_fvs, rp, rc, gate0.media.source_guard, gate3, persistent_local_index):
        mod_file = getattr(mod, "__file__", None)
        assert mod_file is not None
        assert Path(mod_file).resolve().is_relative_to(WORKTREE_ROOT)
    for gp in gate0.__path__:
        assert Path(gp).resolve().is_relative_to(WORKTREE_ROOT)


def test_generate_5_materially_distinct_variants_and_source_vs_timeline_independence(
    tmp_path: Path,
) -> None:
    clips = _build_diverse_pool(tmp_path)
    scores = {
        "clip_occ1_a": 0.94,
        "clip_occ2_dup_bytes": 0.91,
        "clip_occ3_vfr_ms": 0.89,
        "clip_occ4_ntsc": 0.85,
        "clip_occ1_b": 0.81,
        "clip_occ3_b": 0.77,
    }
    pset = rp.build_reels_proposal_set(
        clips,
        query="ballet rehearsal spin",
        seed=42,
        requested_variant_count=5,
        target_duration_seconds=30,
        clip_scores=scores,
    )
    assert isinstance(pset, rc.ReelsProposalSet)
    assert pset.status == "PROPOSAL"
    assert pset.refusal_reason is None
    assert pset.evidence_class == "EDITORIAL_INFERENCE"
    assert pset.binding_eligible is False
    assert pset.export_eligible is False
    assert len(pset.variants) == 5

    signatures = [v.structural_signature() for v in pset.variants]
    assert len(set(signatures)) == 5

    # Verify material diversity across all 5 variants (not mere gap/label differences)
    material_keys = set()
    for idx, var in enumerate(pset.variants):
        assert var.variant_index == idx
        assert var.proposal_status == "PROPOSAL"
        assert var.evidence_class == "EDITORIAL_INFERENCE"
        assert var.binding_eligible is False
        assert var.export_eligible is False
        assert var.human_approval_required is True
        assert var.distinct_occurrence_count >= 2
        assert "strategy_name" in var.diversity_metadata
        assert "clip_id_sequence" in var.diversity_metadata
        assert "occurrence_sequence" in var.diversity_metadata
        assert "structural_signature_digest" in var.diversity_metadata

        # Binding Clarification A: first placement starts at timeline_start_ticks == 0
        # even when active_source_start_pts > 0!
        first_p = var.placements[0]
        assert first_p.timeline_start_ticks == 0
        assert first_p.active_source_start_pts > 0
        for p in var.placements:
            assert p.source_handle_start_pts <= p.active_source_start_pts < p.active_source_end_pts <= p.source_handle_end_pts
            assert p.source_handle_start_pts <= p.source_core_start_pts < p.source_core_end_pts <= p.source_handle_end_pts
            assert p.source_duration_rational() == p.timeline_duration_rational()
            assert p.binding_eligible is False
            assert p.export_eligible is False

        mat_key = tuple(
            (p.clip_id, p.occurrence_id, p.active_source_start_pts, p.active_source_end_pts)
            for p in var.placements
        )
        material_keys.add(mat_key)

    assert len(material_keys) == 5


def test_ten_variant_capacity_all_materially_distinct(tmp_path: Path) -> None:
    clips = _build_diverse_pool(tmp_path)
    pset = rp.build_reels_proposal_set(
        clips,
        query="ten variant capacity test",
        seed=20261122,
        requested_variant_count=10,
        target_duration_seconds=30,
    )
    assert pset.status == "PROPOSAL"
    assert len(pset.variants) == 10
    sigs = [v.structural_signature() for v in pset.variants]
    assert len(set(sigs)) == 10
    mat_cuts = {
        tuple((p.clip_id, p.occurrence_id, p.active_source_start_pts, p.active_source_end_pts) for p in v.placements)
        for v in pset.variants
    }
    assert len(mat_cuts) == 10
    for v in pset.variants:
        assert v.distinct_occurrence_count >= 2


def test_soft_target_durations_30_45_60_and_rational_plus_intentional_gaps(tmp_path: Path) -> None:
    clips = _build_diverse_pool(tmp_path)
    for target in (30, 45, 60, Rational(45, 2)):
        pset = rp.build_reels_proposal_set(
            clips,
            query="duration targets",
            seed=7,
            requested_variant_count=5,
            target_duration_seconds=target,
            gap_ticks=150,
            allow_handle_extension=True,
        )
        assert pset.status == "PROPOSAL"
        assert len(pset.variants) == 5
        for var in pset.variants:
            assert var.target_duration_seconds == target
            assert var.placements[0].timeline_start_ticks == 0
            for prev, nxt in zip(var.placements, var.placements[1:]):
                assert nxt.timeline_start_ticks - prev.timeline_end_ticks == 150
            # Never force-truncate below or outside verified handles
            for p in var.placements:
                assert p.source_handle_start_pts <= p.active_source_start_pts < p.active_source_end_pts <= p.source_handle_end_pts


def test_deterministic_replay_and_input_permutation_invariance(tmp_path: Path) -> None:
    clips = _build_diverse_pool(tmp_path)
    pset_a = rp.build_reels_proposal_set(
        clips,
        query="deterministic replay",
        seed=99,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    pset_b = rp.build_reels_proposal_set(
        tuple(reversed(clips)),
        query="deterministic replay",
        seed=99,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    assert pset_a.proposal_set_digest == pset_b.proposal_set_digest
    assert rc.canonical_json_bytes_for(pset_a.to_record()) == rc.canonical_json_bytes_for(pset_b.to_record())

    pset_diff_seed = rp.build_reels_proposal_set(
        clips,
        query="deterministic replay",
        seed=100,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    assert pset_diff_seed.proposal_set_digest != pset_a.proposal_set_digest


def test_honest_insufficient_diversity_outcomes(tmp_path: Path) -> None:
    clips = _build_diverse_pool(tmp_path)

    # 1. Empty pool -> INSUFFICIENT_DIVERSITY
    empty_set = rp.build_reels_proposal_set(
        (),
        query="empty pool",
        seed=1,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    assert empty_set.status == "INSUFFICIENT_DIVERSITY"
    assert empty_set.refusal_reason == rc.INSUFFICIENT_DIVERSITY
    assert empty_set.variants == ()

    # 2. Only 1 distinct occurrence when min_distinct_occurrences=2 -> INSUFFICIENT_DIVERSITY
    single_occ_clips = (clips[0], clips[4])
    assert len({c.occurrence_binding.occurrence_id for c in single_occ_clips}) == 1
    single_occ_set = rp.build_reels_proposal_set(
        single_occ_clips,
        query="one occurrence only",
        seed=1,
        requested_variant_count=5,
        target_duration_seconds=30,
        min_distinct_occurrences=2,
    )
    assert single_occ_set.status == "INSUFFICIENT_DIVERSITY"
    assert single_occ_set.refusal_reason == rc.INSUFFICIENT_DIVERSITY
    assert single_occ_set.variants == ()

    # 3. Only 2 clips across 2 occurrences but requesting 10 variants without enough material combinations
    two_clips = (
        _build_measured_clip(
            tmp_path,
            clip_id="tight_1",
            occurrence_id="occ_t1",
            revision_id="rev_t1",
            media_timescale=25,
            sample_deltas=(25, 25),
            core_span=(0, 25),
            handle_span=(0, 25),
        ),
        _build_measured_clip(
            tmp_path,
            clip_id="tight_2",
            occurrence_id="occ_t2",
            revision_id="rev_t2",
            media_timescale=25,
            sample_deltas=(25, 25),
            core_span=(0, 25),
            handle_span=(0, 25),
        ),
    )
    too_many_set = rp.build_reels_proposal_set(
        two_clips,
        query="two tight clips",
        seed=1,
        requested_variant_count=5,
        target_duration_seconds=30,
        min_distinct_occurrences=2,
    )
    assert too_many_set.status == "INSUFFICIENT_DIVERSITY"
    assert too_many_set.refusal_reason == rc.INSUFFICIENT_DIVERSITY
    assert len(too_many_set.variants) < 5

    # When fail_on_insufficient_diversity=True, raise ReelsProposalRefusal / ReelsContractError
    with pytest.raises(rc.ReelsContractError, match=rc.INSUFFICIENT_DIVERSITY):
        rp.build_reels_proposal_set(
            two_clips,
            query="two tight clips strict",
            seed=1,
            requested_variant_count=5,
            target_duration_seconds=30,
            min_distinct_occurrences=2,
            fail_on_insufficient_diversity=True,
        )


def test_fail_closed_refusals_on_unmeasured_unestablished_or_unproven_inputs(
    tmp_path: Path,
) -> None:
    clips = _build_diverse_pool(tmp_path)

    # Scenario C: Raw unmeasured MultiSourceRetrievalCandidate must be refused
    raw_cand = MultiSourceRetrievalCandidate(
        query="ballet",
        rank=1,
        score=0.9,
        revision_id="rev_1",
        content_id="cnt_1",
        source_path="/synthetic/a.mp4",
        source_sha256="a" * 64,
        generation_id="gen_1",
        space_id="space_1",
        source_sample_pts=100,
        source_timebase_num=1,
        source_timebase_den=1000,
        timestamp_human="00:00:00.100",
        thumbnail_path=None,
        thumbnail_status="NOT_OBSERVED",
        occurrence_id="occ_1",
        occurrence_identity_state="VERIFIED",
        row_id=0,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        inventory_digest="b" * 64,
    )
    with pytest.raises((TypeError, rc.ReelsContractError)):
        rp.build_reels_proposal_set(
            (raw_cand,),  # type: ignore[arg-type]
            query="scenario c unmeasured",
            seed=1,
        )

    # v1 manifest occurrence_id=None (OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) must be refused
    v1_binding = rc.OccurrenceStreamBinding(
        occurrence_id=None,
        revision_id=clips[0].occurrence_binding.revision_id,
        content_id=clips[0].occurrence_binding.content_id,
        source_path=clips[0].occurrence_binding.source_path,
        source_sha256=clips[0].occurrence_binding.source_sha256,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="NOT_RECORDED_IN_V1_MANIFEST",
        inventory_digest=clips[0].occurrence_binding.inventory_digest,
        manifest_digest=clips[0].occurrence_binding.manifest_digest,
        row_id=0,
        generation_id="gen_m3_01",
        space_id="space_m3_01",
    )
    v1_clip = rc.MeasuredClipWithHandles(
        clip_id="clip_v1_unproven",
        occurrence_binding=v1_binding,
        core_refinement=clips[0].core_refinement_dict(),
        handle_refinement=clips[0].handle_refinement_dict(),
        end_is_stream_tail=False,
        end_boundary_evidence="OBSERVED_NEXT_FRAME_PTS",
        interval_end_state="OBSERVED",
        last_frame_extent_state="OBSERVED",
    )
    with pytest.raises(rc.ReelsContractError, match=rc.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST):
        rp.build_reels_proposal_set(
            (v1_clip, *clips[1:]),
            query="v1 unproven occurrence",
            seed=1,
        )

    # Duplicate clip_id with conflicting digest must be refused
    dup_id_clip = _build_measured_clip(
        tmp_path,
        clip_id=clips[0].clip_id,
        occurrence_id="occ_conflict",
        revision_id="rev_conflict",
        media_timescale=25,
        sample_deltas=(25, 25, 25, 25),
        core_span=(0, 50),
        handle_span=(0, 75),
    )
    with pytest.raises(rc.ReelsContractError):
        rp.build_reels_proposal_set(
            (clips[0], dup_id_clip, *clips[1:]),
            query="conflicting clip id",
            seed=1,
        )


def test_save_and_load_reels_proposal_set_link_safety_and_tamper_detection(
    tmp_path: Path,
) -> None:
    clips = _build_diverse_pool(tmp_path)
    pset = rp.build_reels_proposal_set(
        clips,
        query="persistence test",
        seed=17,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    out_dir = tmp_path / "proposals"
    out_path = out_dir / "proposal_set.json"

    saved_path = rp.save_reels_proposal_set(pset, out_path, allowed_root=tmp_path)
    assert saved_path.is_file()
    loaded = rp.load_reels_proposal_set(saved_path, allowed_root=tmp_path)
    assert loaded == pset
    assert loaded.proposal_set_digest == pset.proposal_set_digest

    # Expected digest verification on load
    assert rp.load_reels_proposal_set(
        saved_path,
        allowed_root=tmp_path,
        expected_digest=pset.proposal_set_digest,
    ) == pset
    with pytest.raises(rc.ReelsContractError):
        rp.load_reels_proposal_set(
            saved_path,
            allowed_root=tmp_path,
            expected_digest="0" * 64,
        )

    # Symlink leaf attack refused on save and load
    symlink_leaf = out_dir / "symlink_proposal.json"
    symlink_leaf.symlink_to(out_path)
    with pytest.raises(rc.ReelsContractError):
        rp.load_reels_proposal_set(symlink_leaf, allowed_root=tmp_path)
    with pytest.raises(rc.ReelsContractError):
        rp.save_reels_proposal_set(pset, symlink_leaf, allowed_root=tmp_path)

    # Symlink parent directory refused
    real_sub = tmp_path / "real_sub"
    real_sub.mkdir()
    symlink_dir = tmp_path / "sym_dir"
    symlink_dir.symlink_to(real_sub)
    with pytest.raises(rc.ReelsContractError):
        rp.save_reels_proposal_set(pset, symlink_dir / "out.json", allowed_root=tmp_path)

    # Hardlink refused on load
    hardlink_path = out_dir / "hardlinked_proposal.json"
    os.link(out_path, hardlink_path)
    try:
        with pytest.raises(rc.ReelsContractError):
            rp.load_reels_proposal_set(hardlink_path, allowed_root=tmp_path)
    finally:
        hardlink_path.unlink(missing_ok=True)

    # Tampered JSON payload refused
    tampered_path = out_dir / "tampered.json"
    rec = pset.to_record()
    rec["query"] = "tampered query text"
    tampered_path.write_bytes(rc.canonical_json_bytes_for(rec))
    with pytest.raises(rc.ReelsContractError):
        rp.load_reels_proposal_set(tampered_path, allowed_root=tmp_path)


def test_gate3_synthetic_edit_plan_bridge_and_refusals(tmp_path: Path) -> None:
    clips = _build_diverse_pool(tmp_path)
    pset = rp.build_reels_proposal_set(
        clips,
        query="bridge test",
        seed=55,
        requested_variant_count=5,
        target_duration_seconds=30,
    )
    variant = pset.variants[0]

    decisions = rp.build_synthetic_human_decisions_for_variant(
        variant,
        plan_revision=1,
        principal_ref="fixture:synthetic_editor_w4",
        rationale="Synthetic human acceptance for Reels proposal variant 0",
    )
    plan = rp.bridge_variant_to_synthetic_edit_plan(
        variant,
        measured_clips=clips,
        decisions=decisions,
        plan_id="plan_reels_m3_01",
        plan_revision=1,
    )
    assert plan.plan_scope == "SYNTHETIC_FIXTURE"
    assert plan.export_eligible is False
    assert plan.real_authority_eligible is False
    assert plan.export_plan_structurally_valid is True

    # Missing decision fails closed
    partial_decisions = dict(decisions)
    first_rid = variant.placements[0].core_refinement_id
    partial_decisions.pop(first_rid)
    with pytest.raises(rc.ReelsContractError):
        rp.bridge_variant_to_synthetic_edit_plan(
            variant,
            measured_clips=clips,
            decisions=partial_decisions,
            plan_id="plan_reels_bad_missing",
            plan_revision=1,
        )

    # MODEL principal fails closed at EditorialDecision creation
    with pytest.raises(ModelToolPrincipalError):
        editorial_decision(
            decision_id="dec_model",
            principal_kind="model",
            principal_ref="model:auto",
            refinement_id=first_rid,
            plan_revision=1,
            rationale="model cannot authorize",
        )

    # Non-SYNTHETIC_HUMAN decision fails closed in synthetic bridge
    human_dec = EditorialDecision(
        decision_id="dec_real_human",
        principal_kind="human",
        principal_ref="editor:alice",
        decided_on_refinement=first_rid,
        decided_on_revision=1,
        decision_class="ACCEPT",
        rationale="real human without synthetic fixture scope",
    )
    bad_decisions = {**decisions, first_rid: human_dec}
    with pytest.raises(rc.ReelsContractError):
        rp.bridge_variant_to_synthetic_edit_plan(
            variant,
            measured_clips=clips,
            decisions=bad_decisions,
            plan_id="plan_reels_bad_principal",
            plan_revision=1,
        )
