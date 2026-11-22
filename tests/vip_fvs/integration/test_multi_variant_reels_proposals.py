"""Integration tests for W4 / M3 multi-variant Reels proposal engine across M1/M2/Gate-3."""
from __future__ import annotations

from fractions import Fraction
import hashlib
from pathlib import Path
from typing import Any

import pytest

import gate0
import gate0.media.source_guard
import gate3
from gate3.editorial import EditorialDecision
from gate3.fixturegen import build_mp4
from gate3.rational import Rational
from gate3.refinement import is_binding_eligible
import persistent_local_index
import vip_fvs
from vip_fvs.multi_source_retrieval import MultiSourceRetrievalCandidate
from vip_fvs import reels_contracts as rc
import vip_fvs.reels_proposal as rp
import vip_fvs.temporal_handles as th


WORKTREE_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_GATE0_TREE_SHA256 = "ea46f41a05ce168607d88fb5516b4e8f3cd30c71af88ef4252e24b4f58ac599d"
EXPECTED_GATE3_TREE_SHA256 = "a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"

_INV_DIGEST = "a" * 64
_MAN_DIGEST = "b" * 64


def _tree_digest(rel_dir: str, expected_count: int) -> str:
    root = WORKTREE_ROOT / rel_dir
    files = sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    )
    assert len(files) == expected_count
    lines = "".join(
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(WORKTREE_ROOT).as_posix()}\n"
        for p in files
    )
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def _build_multi_source_refined_corpus(
    tmp_path: Path,
) -> tuple[tuple[rc.MeasuredClipWithHandles, ...], dict[str, MultiSourceRetrievalCandidate]]:
    """Build 4 synthetic MP4 occurrences (2 identical-byte occurrences, mixed timebases) and refine 6 clips via M2."""
    media_dir = tmp_path / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    # Occurrence 1 & 2: identical bytes, distinct paths & occurrence_ids, timebase 1/25
    mp4_25_bytes = build_mp4(media_timescale=25, sample_deltas=(25,) * 20)
    sha_25 = hashlib.sha256(mp4_25_bytes).hexdigest()
    path_occ1 = media_dir / "ballet_cam_a_take1.mp4"
    path_occ2 = media_dir / "ballet_cam_a_backup_copy.mp4"
    path_occ1.write_bytes(mp4_25_bytes)
    path_occ2.write_bytes(mp4_25_bytes)

    # Occurrence 3: VFR millisecond timebase 1/1000
    mp4_vfr_bytes = build_mp4(
        media_timescale=1000,
        sample_deltas=(800, 1200, 1000, 1500, 900, 1100, 1300, 1200, 1000, 1000, 1500, 1500),
    )
    sha_vfr = hashlib.sha256(mp4_vfr_bytes).hexdigest()
    path_occ3 = media_dir / "rehearsal_vfr_1000.mp4"
    path_occ3.write_bytes(mp4_vfr_bytes)

    # Occurrence 4: High-timescale 1/30000 with 1001-tick deltas
    mp4_30k_bytes = build_mp4(media_timescale=30000, sample_deltas=(1001,) * 20)
    sha_30k = hashlib.sha256(mp4_30k_bytes).hexdigest()
    path_occ4 = media_dir / "performance_30000.mp4"
    path_occ4.write_bytes(mp4_30k_bytes)

    specs: list[dict[str, Any]] = [
        {
            "clip_id": "clip_int_occ1_open",
            "occurrence_id": "occ_ballet_01",
            "revision_id": "rev_ballet_01",
            "path": path_occ1,
            "sha": sha_25,
            "tb": (1, 25),
            "cand_pts": 50,
            "core_pre": 1,
            "core_post": 4,
            "head_h": 1,
            "tail_h": 2,
            "rank": 1,
            "score": 0.96,
            "row_id": 10,
        },
        {
            "clip_id": "clip_int_occ2_identical_bytes",
            "occurrence_id": "occ_ballet_02_identical",
            "revision_id": "rev_ballet_02_identical",
            "path": path_occ2,
            "sha": sha_25,
            "tb": (1, 25),
            "cand_pts": 125,
            "core_pre": 1,
            "core_post": 5,
            "head_h": 2,
            "tail_h": 2,
            "rank": 2,
            "score": 0.93,
            "row_id": 11,
        },
        {
            "clip_id": "clip_int_occ3_vfr_a",
            "occurrence_id": "occ_rehearsal_vfr_03",
            "revision_id": "rev_rehearsal_vfr_03",
            "path": path_occ3,
            "sha": sha_vfr,
            "tb": (1, 1000),
            "cand_pts": 2000,
            "core_pre": 1,
            "core_post": 4,
            "head_h": 1,
            "tail_h": 2,
            "rank": 3,
            "score": 0.90,
            "row_id": 22,
        },
        {
            "clip_id": "clip_int_occ4_30k",
            "occurrence_id": "occ_performance_04",
            "revision_id": "rev_performance_04",
            "path": path_occ4,
            "sha": sha_30k,
            "tb": (1, 30000),
            "cand_pts": 3003,
            "core_pre": 1,
            "core_post": 6,
            "head_h": 2,
            "tail_h": 2,
            "rank": 4,
            "score": 0.87,
            "row_id": 31,
        },
        {
            "clip_id": "clip_int_occ1_close",
            "occurrence_id": "occ_ballet_01",
            "revision_id": "rev_ballet_01",
            "path": path_occ1,
            "sha": sha_25,
            "tb": (1, 25),
            "cand_pts": 275,
            "core_pre": 1,
            "core_post": 4,
            "head_h": 2,
            "tail_h": 2,
            "rank": 5,
            "score": 0.84,
            "row_id": 14,
        },
        {
            "clip_id": "clip_int_occ3_vfr_b",
            "occurrence_id": "occ_rehearsal_vfr_03",
            "revision_id": "rev_rehearsal_vfr_03",
            "path": path_occ3,
            "sha": sha_vfr,
            "tb": (1, 1000),
            "cand_pts": 6500,
            "core_pre": 1,
            "core_post": 3,
            "head_h": 1,
            "tail_h": 1,
            "rank": 6,
            "score": 0.80,
            "row_id": 25,
        },
    ]

    clips: list[rc.MeasuredClipWithHandles] = []
    candidates_by_clip: dict[str, MultiSourceRetrievalCandidate] = {}

    for spec in specs:
        cand = MultiSourceRetrievalCandidate(
            query="ballet rehearsal performance",
            rank=spec["rank"],
            score=spec["score"],
            revision_id=spec["revision_id"],
            content_id=f"content_{spec['revision_id']}",
            source_path=str(spec["path"]),
            source_sha256=spec["sha"],
            generation_id="gen_int_m3",
            space_id="space_int_m3",
            source_sample_pts=spec["cand_pts"],
            source_timebase_num=spec["tb"][0],
            source_timebase_den=spec["tb"][1],
            timestamp_human="00:00:01.000",
            thumbnail_path=None,
            thumbnail_status="NOT_OBSERVED",
            occurrence_id=spec["occurrence_id"],
            occurrence_identity_state="VERIFIED",
            row_id=spec["row_id"],
            selected_stream_index=0,
            stream_attribution_state="VERIFIED",
            inventory_digest=_INV_DIGEST,
        )
        clip = th.refine_clip_with_handles(
            cand,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
            core_pre_frames=spec["core_pre"],
            core_post_frames=spec["core_post"],
            head_handle_frames=spec["head_h"],
            tail_handle_frames=spec["tail_h"],
            expected_timebase=spec["tb"],
            require_verified_occurrence=True,
            source_root=media_dir,
            clip_id=spec["clip_id"],
        )
        assert is_binding_eligible(clip.core_refinement_dict()) is True
        assert is_binding_eligible(clip.handle_refinement_dict()) is True
        clips.append(clip)
        candidates_by_clip[clip.clip_id] = cand

    return tuple(clips), candidates_by_clip


def test_erratum_c_import_origin_and_frozen_trees() -> None:
    for mod in (vip_fvs, rp, th, rc, gate0.media.source_guard, gate3, persistent_local_index):
        resolved = Path(mod.__file__).resolve()  # type: ignore[arg-type]
        assert resolved.is_relative_to(WORKTREE_ROOT)
    for gp in gate0.__path__:
        assert Path(gp).resolve().is_relative_to(WORKTREE_ROOT)
    assert _tree_digest("src/gate0", 59) == EXPECTED_GATE0_TREE_SHA256
    assert _tree_digest("src/gate3", 33) == EXPECTED_GATE3_TREE_SHA256


def test_end_to_end_m2_to_m3_five_and_ten_variants_and_interchange_bridge(
    tmp_path: Path,
) -> None:
    clips, candidates_by_clip = _build_multi_source_refined_corpus(tmp_path)

    # Scenario A & B: 5 materially distinct variants across >=3 occurrences including identical-byte occurrences
    pset_5 = rp.build_reels_proposal_set(
        clips,
        query="ballet rehearsal performance",
        seed=2026,
        requested_variant_count=5,
        target_duration_seconds=30,
        retrieval_candidates=tuple(candidates_by_clip.values()),
        gap_ticks=300,
    )
    assert pset_5.status == "PROPOSAL"
    assert pset_5.refusal_reason is None
    assert len(pset_5.variants) == 5

    # Verify both identical-byte occurrences remain distinct and never collapse
    all_occurrences_seen: set[str] = set()
    for var in pset_5.variants:
        assert var.distinct_occurrence_count >= 2
        assert var.placements[0].timeline_start_ticks == 0
        for p in var.placements:
            all_occurrences_seen.add(p.occurrence_id)
            assert p.active_source_start_pts > 0
            assert p.source_handle_start_pts <= p.active_source_start_pts < p.active_source_end_pts <= p.source_handle_end_pts
            assert p.source_duration_rational() == p.timeline_duration_rational()

    assert "occ_ballet_01" in all_occurrences_seen
    assert "occ_ballet_02_identical" in all_occurrences_seen

    # 10-variant capacity test
    pset_10 = rp.build_reels_proposal_set(
        clips,
        query="ballet rehearsal performance",
        seed=2026,
        requested_variant_count=10,
        target_duration_seconds=Rational(45, 1),
        retrieval_candidates=tuple(candidates_by_clip.values()),
    )
    assert pset_10.status == "PROPOSAL"
    assert len(pset_10.variants) == 10
    assert len({v.structural_signature() for v in pset_10.variants}) == 10

    # Persist and reload proposal set safely
    out_file = tmp_path / "artifacts" / "reels_proposals_5.json"
    rp.save_reels_proposal_set(pset_5, out_file, allowed_root=tmp_path)
    reloaded = rp.load_reels_proposal_set(
        out_file,
        allowed_root=tmp_path,
        expected_digest=pset_5.proposal_set_digest,
    )
    assert reloaded == pset_5

    # Bridge variant 0 to Gate-3 EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE") and EditableTimelineInterchange
    selected_var = reloaded.variants[0]
    decisions = rp.build_synthetic_human_decisions_for_variant(
        selected_var,
        plan_revision=1,
        principal_ref="fixture:integration_editor",
        rationale="Integration test synthetic acceptance",
    )
    plan = rp.bridge_variant_to_synthetic_edit_plan(
        selected_var,
        measured_clips=clips,
        decisions=decisions,
        plan_id="plan_int_m3_01",
        plan_revision=1,
    )
    assert plan.plan_scope == "SYNTHETIC_FIXTURE"
    assert plan.export_eligible is False
    assert plan.real_authority_eligible is False
    assert plan.export_plan_structurally_valid is True

    interchange = rc.EditableTimelineInterchange.from_variant(
        selected_var,
        interchange_id="ic_int_m3_01",
        proposal_set_digest=reloaded.proposal_set_digest,
        synthetic_plan_digest=plan.digest,
    )
    assert interchange.external_nle_import == "NOT_OBSERVED"
    assert interchange.binding_eligible is False
    assert interchange.export_eligible is False
    assert rc.EditableTimelineInterchange.from_record(interchange.to_record()) == interchange
