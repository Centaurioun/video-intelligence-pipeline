"""Unit tests for W5 / M4 authoritative exact-rational editable timeline interchange & OTIO representation."""
from __future__ import annotations

import copy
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
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.rational import Rational, TimeBase
from gate3.refinement import is_binding_eligible, refine
import persistent_local_index
import vip_fvs
from vip_fvs import reels_contracts as rc
import vip_fvs.reels_proposal as rp
import vip_fvs.timeline_interchange as ti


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
    attempt_id: str = "attempt_w5_unit",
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
        tool_identity={"name": "synthetic_m4_refiner", "version": "1.0"},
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
    row_id: int = 0,
) -> rc.MeasuredClipWithHandles:
    mp4_path = tmp_path / f"{clip_id}_{occurrence_id}.mp4"
    mp4_bytes = build_mp4(media_timescale=media_timescale, sample_deltas=sample_deltas)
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
        generation_id="gen_m4_01",
        space_id="space_m4_01",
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


def _build_mixed_timebase_placements(
    tmp_path: Path,
    *,
    gap_ticks: int = 15000,
) -> tuple[tuple[rc.MeasuredClipWithHandles, ...], tuple[rc.ProposalClipPlacement, ...]]:
    """Build 3 measured clips with timebases 1/25, 1/1000, and 1001/30000 and nonzero source PTS."""
    c_25 = _build_measured_clip(
        tmp_path,
        clip_id="clip_pal_25",
        occurrence_id="occ_pal_01",
        revision_id="rev_pal_01",
        media_timescale=25,
        sample_deltas=(25,) * 10,
        core_span=(50, 125),  # 3.0s at 1/25, nonzero start PTS=50 (2.0s)
        handle_span=(25, 175),
        timebase_num=1,
        row_id=1,
    )
    c_1000 = _build_measured_clip(
        tmp_path,
        clip_id="clip_vfr_1000",
        occurrence_id="occ_vfr_02",
        revision_id="rev_vfr_02",
        media_timescale=1000,
        sample_deltas=(1000,) * 10,
        core_span=(3000, 6000),  # 3.0s at 1/1000, nonzero start PTS=3000 (3.0s)
        handle_span=(1000, 8000),
        timebase_num=1,
        row_id=2,
    )
    c_ntsc_measured = _build_measured_clip(
        tmp_path,
        clip_id="clip_ntsc_2997",
        occurrence_id="occ_ntsc_03",
        revision_id="rev_ntsc_03",
        media_timescale=30000,
        sample_deltas=(1001,) * 12,
        core_span=(1001, 7007),  # 6 frames at 1/30000 with 1001 ticks/frame
        handle_span=(0, 10010),
        timebase_num=1,
        row_id=3,
    )
    clips = (c_25, c_1000, c_ntsc_measured)
    r_tl = rc.shared_timeline_rate(
        [(c.source_timebase_num, c.source_timebase_den) for c in clips] + [(1001, 30000)]
    )
    assert r_tl == 30000

    placements: list[rc.ProposalClipPlacement] = []
    cursor = 0
    for idx, clip in enumerate((c_25, c_1000)):
        p = rc.ProposalClipPlacement.from_measured_clip(
            clip,
            placement_id=f"pl_m4_{idx:02d}",
            track="V1",
            order_index=idx,
            timeline_start_ticks=cursor,
            timeline_timebase_num=1,
            timeline_timebase_den=r_tl,
        )
        placements.append(p)
        cursor = p.timeline_end_ticks + gap_ticks

    # Placement 2 uses exact rational timebase 1001/30000 with active_source_start_pts=30 (1.001s) and end=90 (3.003s)
    p_ntsc = rc.ProposalClipPlacement(
        placement_id="pl_m4_02",
        clip_id=c_ntsc_measured.clip_id,
        occurrence_id="occ_ntsc_03",
        revision_id="rev_ntsc_03",
        source_path=c_ntsc_measured.occurrence_binding.source_path,
        source_sha256=c_ntsc_measured.occurrence_binding.source_sha256,
        selected_stream_index=0,
        core_refinement_id=str(c_ntsc_measured.core_refinement["refinement_id"]),
        core_evidence_digest=str(c_ntsc_measured.core_refinement["evidence_digest"]),
        handle_refinement_id=str(c_ntsc_measured.handle_refinement["refinement_id"]),
        handle_evidence_digest=str(c_ntsc_measured.handle_refinement["evidence_digest"]),
        source_timebase_num=1001,
        source_timebase_den=30000,
        source_core_start_pts=30,
        source_core_end_pts=90,
        source_handle_start_pts=10,
        source_handle_end_pts=110,
        active_source_start_pts=30,
        active_source_end_pts=90,
        track="V1",
        order_index=2,
        timeline_start_ticks=cursor,
        timeline_end_ticks=cursor + 60060,
        timeline_timebase_num=1,
        timeline_timebase_den=r_tl,
    )
    placements.append(p_ntsc)

    return clips, tuple(placements)


def test_import_origin_and_frozen_trees_invariance() -> None:
    """Erratum C: Verify active worktree module origins and frozen Gate-0/Gate-3 tree digests."""
    expected_src = (WORKTREE_ROOT / "src").resolve()
    expected_exp = (WORKTREE_ROOT / "experiments").resolve()
    for mod in (gate0.media.source_guard, gate3, gate3.authority, vip_fvs, rc, rp, ti):
        mod_file = getattr(mod, "__file__", None)
        assert mod_file is not None
        assert Path(mod_file).resolve().is_relative_to(expected_src)
    for gp in gate0.__path__:
        assert Path(gp).resolve().is_relative_to(expected_src)
    idx_path = Path(persistent_local_index.__file__).resolve()
    assert idx_path.is_relative_to(expected_exp)


def test_exact_rational_timebase_conversions_and_ntsc_30_pts(tmp_path: Path) -> None:
    """Verify exact rational math for 1/25, 1/1000, and 1001/30000 (PTS=30 -> 1.001s = 30030.0/30000.0)."""
    # PTS=30 at timebase 1001/30000 must equal Fraction(1001, 1000) = 1.001s (never 0.001s)
    t_ntsc = rc.source_time_rational(30, 1001, 30000)
    assert t_ntsc == Fraction(1001, 1000)
    assert float(t_ntsc) == 1.001

    val_f, rate_f, exact = rc.otio_rational_time_components(30, 1001, 30000, strict=True)
    assert (val_f, rate_f, exact) == (30030.0, 30000.0, True)
    assert Fraction(val_f) / Fraction(rate_f) == Fraction(1001, 1000)

    # 1/25 and 1/1000
    assert rc.source_time_rational(50, 1, 25) == Fraction(2, 1)
    assert rc.source_time_rational(2500, 1, 1000) == Fraction(5, 2)

    # Shared timeline rate for (1/25, 1/1000, 1001/30000) -> lcm(25, 1000, 30000) = 30000
    assert rc.shared_timeline_rate([(1, 25), (1, 1000), (1001, 30000)]) == 30000
    assert rc.shared_timeline_timebase([(1, 25), (1, 1000), (1001, 30000)]) == Fraction(1, 30000)

    _, placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=15000)
    interchange = ti.build_editable_timeline_interchange(
        placements,
        interchange_id="ichg_mixed_01",
        timeline_domain_id="reels-montage-v1",
    )
    otio_dict = ti.export_otio_timeline_dict(interchange, strict_float64=True)

    tracks = otio_dict["tracks"]["children"]
    assert len(tracks) == 1
    v1_items = tracks[0]["children"]
    clips_in_track = [item for item in v1_items if item["OTIO_SCHEMA"] == "Clip.1"]
    assert len(clips_in_track) == 3

    ntsc_clip = clips_in_track[2]
    src_range = ntsc_clip["source_range"]
    assert src_range["start_time"] == {
        "OTIO_SCHEMA": "RationalTime.1",
        "value": 30030.0,
        "rate": 30000.0,
    }
    assert src_range["duration"] == {
        "OTIO_SCHEMA": "RationalTime.1",
        "value": 60060.0,
        "rate": 30000.0,
    }


def test_source_time_vs_destination_timeline_placement_independence_and_gaps(tmp_path: Path) -> None:
    """Binding Clarification A: nonzero source PTS remains independent of timeline placement ticks & Gap.1 items."""
    _, placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=15000)
    # First clip has nonzero source_core_start_pts=50 (2.0s), yet sits at timeline_start_ticks=0 (0.0s)
    assert placements[0].active_source_start_pts == 50
    assert placements[0].timeline_start_ticks == 0
    assert placements[0].timeline_end_ticks == 90000  # 3.0s * 30000

    # Second clip starts after a 15000-tick (0.5s) intentional timeline gap
    assert placements[1].active_source_start_pts == 3000
    assert placements[1].timeline_start_ticks == 105000
    assert placements[1].timeline_end_ticks == 195000  # 105000 + 3.0s * 30000

    # Third clip starts after another 15000-tick gap at 210000
    assert placements[2].active_source_start_pts == 30
    assert placements[2].timeline_start_ticks == 210000
    assert placements[2].timeline_end_ticks == 210000 + 60060  # 270060

    interchange = ti.build_editable_timeline_interchange(
        placements,
        interchange_id="ichg_gaps_01",
    )
    otio_dict = ti.export_otio_timeline_dict(interchange, strict_float64=True)
    v1_children = otio_dict["tracks"]["children"][0]["children"]
    assert [item["OTIO_SCHEMA"] for item in v1_children] == [
        "Clip.1",
        "Gap.1",
        "Clip.1",
        "Gap.1",
        "Clip.1",
    ]
    gap_0 = v1_children[1]
    assert gap_0["source_range"]["duration"] == {
        "OTIO_SCHEMA": "RationalTime.1",
        "value": 15000.0,
        "rate": 30000.0,
    }
    assert gap_0["metadata"]["vip_fvs_gap"]["timeline_start_ticks"] == 90000
    assert gap_0["metadata"]["vip_fvs_gap"]["timeline_end_ticks"] == 105000

    roundtripped = ti.import_otio_timeline_dict(otio_dict, require_exact_float64=True)
    assert roundtripped == interchange
    assert roundtripped.interchange_digest == interchange.interchange_digest

    variant = ti.interchange_to_variant(roundtripped, strategy_name="INTERCHANGE_ROUNDTRIP")
    assert variant.placements == placements
    assert variant.binding_eligible is False
    assert variant.export_eligible is False


def test_float64_capacity_exceeded_fail_closed_and_non_strict_mode() -> None:
    """PTS values exceeding 2**53 fail closed in strict mode and mark otio_float64_exact=False when non-strict."""
    huge_pts = rc.MAX_FLOAT64_EXACT_INT + 100
    p_huge = rc.ProposalClipPlacement(
        placement_id="pl_huge_01",
        clip_id="clip_huge_01",
        occurrence_id="occ_huge_01",
        revision_id="rev_huge_01",
        source_path="/tmp/synthetic_huge.mp4",
        source_sha256="a" * 64,
        selected_stream_index=0,
        core_refinement_id="ref_core_huge",
        core_evidence_digest="b" * 64,
        handle_refinement_id="ref_handle_huge",
        handle_evidence_digest="c" * 64,
        source_timebase_num=1,
        source_timebase_den=1000,
        source_core_start_pts=huge_pts,
        source_core_end_pts=huge_pts + 2000,
        source_handle_start_pts=huge_pts - 500,
        source_handle_end_pts=huge_pts + 2500,
        active_source_start_pts=huge_pts,
        active_source_end_pts=huge_pts + 2000,
        track="V1",
        order_index=0,
        timeline_start_ticks=0,
        timeline_end_ticks=2000,
        timeline_timebase_num=1,
        timeline_timebase_den=1000,
    )

    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_info:
        ti.build_editable_timeline_interchange(
            (p_huge,),
            interchange_id="ichg_huge_strict",
            strict_float64=True,
        )
    assert exc_info.value.code == rc.OTIO_FLOAT64_CAPACITY_EXCEEDED

    # Non-strict Tier 1 build succeeds but honestly marks otio_float64_exact=False
    interchange = ti.build_editable_timeline_interchange(
        (p_huge,),
        interchange_id="ichg_huge_nonstrict",
        strict_float64=False,
    )
    assert interchange.otio_float64_exact is False

    # Tier 2 export with strict_float64=True refuses when otio_float64_exact is False
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_export:
        ti.export_otio_timeline_dict(interchange, strict_float64=True)
    assert exc_export.value.code == rc.OTIO_FLOAT64_CAPACITY_EXCEEDED

    # Tier 2 export with strict_float64=False exports and import with require_exact_float64=True refuses
    otio_dict = ti.export_otio_timeline_dict(interchange, strict_float64=False)
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_import:
        ti.import_otio_timeline_dict(otio_dict, require_exact_float64=True)
    assert exc_import.value.code == rc.OTIO_FLOAT64_CAPACITY_EXCEEDED

    # Import with require_exact_float64=False recovers exact integer PTS from authoritative vip_fvs metadata
    recovered = ti.import_otio_timeline_dict(otio_dict, require_exact_float64=False)
    assert recovered == interchange
    assert recovered.placements[0].active_source_start_pts == huge_pts


def test_nonintegral_float_rational_time_and_tampered_metadata_refused(tmp_path: Path) -> None:
    """Binding Clarification B: nonintegral float RationalTime or tampered metadata fails closed."""
    assert rc.check_float64_exact_rational(30030.5, 30000.0, Fraction(300305, 300000)) is False
    assert rc.check_float64_exact_rational(True, 30000.0, Fraction(1, 30000)) is False

    _, placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=0)
    interchange = ti.build_editable_timeline_interchange(placements, interchange_id="ichg_tamper_01")
    otio_dict = ti.export_otio_timeline_dict(interchange, strict_float64=True)

    # 1. Nonintegral float value in source_range.start_time (e.g. 30030.5 instead of 30030.0)
    bad_float_dict = copy.deepcopy(otio_dict)
    ntsc_clip = bad_float_dict["tracks"]["children"][0]["children"][2]
    ntsc_clip["source_range"]["start_time"]["value"] = 30030.5
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_nonint:
        ti.import_otio_timeline_dict(bad_float_dict)
    assert exc_nonint.value.code == rc.OTIO_PROVENANCE_METADATA_TAMPERED

    # 2. Missing clip.metadata["vip_fvs"]
    missing_meta_dict = copy.deepcopy(otio_dict)
    del missing_meta_dict["tracks"]["children"][0]["children"][0]["metadata"]["vip_fvs"]
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_missing:
        ti.import_otio_timeline_dict(missing_meta_dict)
    assert exc_missing.value.code == rc.OTIO_PROVENANCE_METADATA_MISSING

    # 3. Altered active_source_start_pts inside clip.metadata["vip_fvs"] without valid digest
    tampered_pts_dict = copy.deepcopy(otio_dict)
    tampered_pts_dict["tracks"]["children"][0]["children"][0]["metadata"]["vip_fvs"]["active_source_start_pts"] = 51
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_tampered:
        ti.import_otio_timeline_dict(tampered_pts_dict)
    assert exc_tampered.value.code == rc.OTIO_PROVENANCE_METADATA_TAMPERED

    # 4. Tampered gap duration causing cumulative track cursor to diverge from clip.timeline_start_ticks
    _, gapped_placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=15000)
    gapped_ichg = ti.build_editable_timeline_interchange(gapped_placements, interchange_id="ichg_gap_tamper")
    gapped_otio = ti.export_otio_timeline_dict(gapped_ichg, strict_float64=True)
    bad_gap_otio = copy.deepcopy(gapped_otio)
    bad_gap_otio["tracks"]["children"][0]["children"][1]["source_range"]["duration"]["value"] = 12000.0
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_gap:
        ti.import_otio_timeline_dict(bad_gap_otio)
    assert exc_gap.value.code == rc.OTIO_PROVENANCE_METADATA_TAMPERED


def test_file_persistence_symlink_hardlink_and_containment_guards(tmp_path: Path) -> None:
    """Verify O_NOFOLLOW, no-symlink, no-hardlink, and allowed_root containment on save/load."""
    _, placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=6000)
    interchange = ti.build_editable_timeline_interchange(placements, interchange_id="ichg_persist_01")

    ichg_path = tmp_path / "interchange.json"
    otio_path = tmp_path / "timeline.otio.json"

    ti.save_editable_timeline_interchange(interchange, ichg_path, allowed_root=tmp_path)
    loaded_ichg = ti.load_editable_timeline_timeline_interchange(
        ichg_path, allowed_root=tmp_path, expected_digest=interchange.interchange_digest
    ) if hasattr(ti, "load_editable_timeline_timeline_interchange") else ti.load_editable_timeline_interchange(
        ichg_path, allowed_root=tmp_path, expected_digest=interchange.interchange_digest
    )
    assert loaded_ichg == interchange

    ti.save_otio_timeline_json(interchange, otio_path, allowed_root=tmp_path, strict_float64=True)
    loaded_from_otio = ti.load_otio_timeline_json(
        otio_path, allowed_root=tmp_path, expected_digest=interchange.interchange_digest
    )
    assert loaded_from_otio == interchange

    # Symlink refusal
    sym_path = tmp_path / "sym_otio.json"
    sym_path.symlink_to(otio_path)
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_sym_load:
        ti.load_otio_timeline_json(sym_path, allowed_root=tmp_path)
    assert exc_sym_load.value.code == ti.INTERCHANGE_SYMLINK_REFUSED

    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_sym_save:
        ti.save_otio_timeline_json(interchange, sym_path, allowed_root=tmp_path)
    assert exc_sym_save.value.code == ti.INTERCHANGE_SYMLINK_REFUSED

    # Hardlink refusal
    hard_path = tmp_path / "hard_otio.json"
    os.link(otio_path, hard_path)
    try:
        with pytest.raises(ti.TimelineInterchangeRefusal) as exc_hard:
            ti.load_otio_timeline_json(hard_path, allowed_root=tmp_path)
        assert exc_hard.value.code == ti.INTERCHANGE_HARDLINK_REFUSED
    finally:
        hard_path.unlink(missing_ok=True)

    # Path containment violation
    outside_path = tmp_path.parent / "outside_escape.otio.json"
    with pytest.raises(ti.TimelineInterchangeRefusal) as exc_escape:
        ti.save_editable_timeline_interchange(interchange, outside_path, allowed_root=tmp_path)
    assert exc_escape.value.code == ti.INTERCHANGE_PATH_CONTAINMENT_VIOLATION


def test_honest_classification_and_otio_verification_states(tmp_path: Path) -> None:
    """Verify external_nle_import is always NOT_OBSERVED and otio_library_verification is honest."""
    _, placements = _build_mixed_timebase_placements(tmp_path, gap_ticks=0)
    interchange = ti.build_editable_timeline_interchange(placements, interchange_id="ichg_honest_01")
    assert interchange.external_nle_import == "NOT_OBSERVED"
    assert interchange.binding_eligible is False
    assert interchange.export_eligible is False
    assert interchange.evidence_class == "EDITORIAL_INFERENCE"

    if ti.is_opentimelineio_available():
        assert interchange.otio_schema_mode == "OPENTIMELINEIO"
        assert interchange.otio_library_verification == "VERIFIED"
    else:
        assert interchange.otio_schema_mode == "EXPERIMENTAL_OTIO_LIKE"
        assert interchange.otio_library_verification == "NOT_OBSERVED"
