"""Unit tests for W2 / M2 source-native PTS and context-handle refinement."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import signal
from types import SimpleNamespace
from typing import Any

import pytest

import gate0
import gate0.media.source_guard
import gate3
import gate3.authority
import gate3.container
import gate3.fixturegen
import gate3.refinement
import vip_fvs
import vip_fvs.reels_contracts as rc
import vip_fvs.temporal_handles as th


WORKTREE_ROOT = Path(__file__).resolve().parents[3]
EXPECTED_GATE0_TREE_SHA256 = "ea46f41a05ce168607d88fb5516b4e8f3cd30c71af88ef4252e24b4f58ac599d"
EXPECTED_GATE3_TREE_SHA256 = "a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d"

_INV_DIGEST = "1" * 64
_MAN_DIGEST = "2" * 64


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


def _write_mp4(path: Path, blob: bytes) -> tuple[Path, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)
    return path, hashlib.sha256(blob).hexdigest()


def _make_binding(
    source_path: Path,
    source_sha256: str,
    *,
    selected_stream_index: int | None = 0,
    stream_attribution_state: str = "VERIFIED",
    occurrence_id: str | None = "occ_m2_unit_01",
    occurrence_identity_state: str = "VERIFIED",
    revision_id: str = "rev_m2_unit_01",
    row_id: int = 0,
) -> rc.OccurrenceStreamBinding:
    return rc.OccurrenceStreamBinding(
        occurrence_id=occurrence_id,
        revision_id=revision_id,
        content_id="content_m2_unit_01",
        source_path=str(source_path),
        source_sha256=source_sha256,
        selected_stream_index=selected_stream_index,
        stream_attribution_state=stream_attribution_state,  # type: ignore[arg-type]
        occurrence_identity_state=occurrence_identity_state,  # type: ignore[arg-type]
        inventory_digest=_INV_DIGEST,
        manifest_digest=_MAN_DIGEST,
        row_id=row_id,
        generation_id="gen_m2_01",
        space_id="space_m2_01",
    )


def _write_probe_json(path: Path, streams: list[dict[str, Any]]) -> tuple[Path, str]:
    payload = json.dumps({"streams": streams, "format": {"nb_streams": len(streams)}}).encode("utf-8")
    path.write_bytes(payload)
    return path, hashlib.sha256(payload).hexdigest()


# ---------------------------------------------------------------------------
# 1. Erratum C runtime import origin & Gate-0 / Gate-3 immutability
# ---------------------------------------------------------------------------


def test_erratum_c_runtime_import_origin() -> None:
    modules: list[tuple[str, Any]] = [
        ("vip_fvs", vip_fvs),
        ("vip_fvs.temporal_handles", th),
        ("vip_fvs.reels_contracts", rc),
        ("gate0.media.source_guard", gate0.media.source_guard),
        ("gate3", gate3),
        ("gate3.refinement", gate3.refinement),
    ]
    for name, mod in modules:
        mod_file = getattr(mod, "__file__", None)
        assert mod_file is not None, f"{name} missing __file__"
        resolved = Path(mod_file).resolve()
        assert resolved.is_relative_to(WORKTREE_ROOT), (
            f"Erratum C violation: {name} resolved to {resolved}, outside {WORKTREE_ROOT}"
        )

    # gate0 is a namespace package; verify every __path__ entry stays inside WORKTREE_ROOT
    gate0_paths = [Path(p).resolve() for p in gate0.__path__]
    assert gate0_paths
    for gp in gate0_paths:
        assert gp.is_relative_to(WORKTREE_ROOT), f"gate0 namespace path escaped worktree: {gp}"


def test_frozen_gate0_and_gate3_untouched() -> None:
    assert _tree_digest("src/gate0", 59) == EXPECTED_GATE0_TREE_SHA256
    assert _tree_digest("src/gate3", 33) == EXPECTED_GATE3_TREE_SHA256


# ---------------------------------------------------------------------------
# 2. Occurrence & stream attribution provenance resolution
# ---------------------------------------------------------------------------


def test_resolve_occurrence_stream_binding_verified_and_unestablished(tmp_path: Path) -> None:
    mp4, digest = _write_mp4(
        tmp_path / "source.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100)),
    )

    verified = _make_binding(mp4, digest, selected_stream_index=0)
    resolved = th.resolve_occurrence_stream_binding(verified)
    assert resolved == verified

    # UNESTABLISHED OccurrenceStreamBinding must fail closed
    unestablished = _make_binding(
        mp4,
        digest,
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
    )
    with pytest.raises(th.TemporalHandleRefusal, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED) as exc_info:
        th.resolve_occurrence_stream_binding(unestablished)
    assert exc_info.value.code == rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED

    # Duck-typed M1 candidate mapping without selected_stream_index must NEVER default to 0
    cand_missing_stream = {
        "occurrence_id": "occ_cand_1",
        "revision_id": "rev_cand_1",
        "content_id": "content_cand_1",
        "source_path": str(mp4),
        "source_sha256": digest,
        "selected_stream_index": None,
        "stream_attribution_state": "UNESTABLISHED",
        "occurrence_identity_state": "VERIFIED",
        "row_id": 3,
        "generation_id": "gen_1",
        "space_id": "space_1",
    }
    with pytest.raises(th.TemporalHandleRefusal, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        th.resolve_occurrence_stream_binding(
            cand_missing_stream,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
        )

    # Candidate omitting selected_stream_index entirely also fails closed
    cand_omitted = dict(cand_missing_stream)
    cand_omitted.pop("selected_stream_index")
    cand_omitted.pop("stream_attribution_state")
    with pytest.raises(th.TemporalHandleRefusal, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        th.resolve_occurrence_stream_binding(
            cand_omitted,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
        )

    # Verified duck-typed candidate hydrates cleanly
    cand_ok = dict(cand_missing_stream)
    cand_ok["selected_stream_index"] = 0
    cand_ok["stream_attribution_state"] = "VERIFIED"
    hydrated = th.resolve_occurrence_stream_binding(
        cand_ok,
        manifest_digest=_MAN_DIGEST,
        inventory_digest=_INV_DIGEST,
    )
    assert hydrated.require_verified_stream() == 0
    assert hydrated.require_verified_occurrence() == "occ_cand_1"

    # v1 manifest binding (occurrence_id=None) permitted when require_verified_occurrence=False,
    # refused when require_verified_occurrence=True
    v1_binding = _make_binding(
        mp4,
        digest,
        occurrence_id=None,
        occurrence_identity_state="NOT_RECORDED_IN_V1_MANIFEST",
    )
    assert th.resolve_occurrence_stream_binding(v1_binding, require_verified_occurrence=False) == v1_binding
    with pytest.raises(th.TemporalHandleRefusal, match=rc.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) as occ_exc:
        th.resolve_occurrence_stream_binding(v1_binding, require_verified_occurrence=True)
    assert occ_exc.value.code == rc.OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST


# ---------------------------------------------------------------------------
# 3. 5-way PTS & terminal-frame semantics
# ---------------------------------------------------------------------------


def test_interior_observed_next_frame_pts_explicit_and_frame_relative(tmp_path: Path) -> None:
    # pts = (0, 100, 200, 300, 400, 500), dur = 600
    mp4, digest = _write_mp4(
        tmp_path / "interior.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
        ),
    )
    binding = _make_binding(mp4, digest)

    # Mode A: Explicit PTS boundaries
    clip_explicit = th.refine_clip_with_handles(
        binding,
        core_start_pts=200,
        core_end_pts=300,
        handle_start_pts=100,
        handle_end_pts=500,
        expected_timebase=(1, 1000),
    )
    assert isinstance(clip_explicit, rc.MeasuredClipWithHandles)
    assert clip_explicit.evidence_class == "MEASURED"
    assert clip_explicit.binding_eligible is True
    assert clip_explicit.end_is_stream_tail is False
    assert clip_explicit.end_boundary_evidence == "OBSERVED_NEXT_FRAME_PTS"
    assert clip_explicit.interval_end_state == "OBSERVED"
    assert clip_explicit.last_frame_extent_state == "OBSERVED"
    assert clip_explicit.tail_derivation is None
    assert clip_explicit.tail_handle_clipped_reason is None
    assert clip_explicit.uncertainty == ()
    assert clip_explicit.core_start_pts == 200
    assert clip_explicit.core_end_pts == 300
    assert clip_explicit.handle_start_pts == 100
    assert clip_explicit.handle_end_pts == 500
    assert clip_explicit.source_timebase_num == 1
    assert clip_explicit.source_timebase_den == 1000

    core_dict = clip_explicit.core_refinement_dict()
    handle_dict = clip_explicit.handle_refinement_dict()
    assert core_dict["refinement_id"] != handle_dict["refinement_id"]
    assert isinstance(gate3.authority.assert_evidence_digest(gate3.authority.RECORD_KIND_REFINEMENT, core_dict), str)
    assert isinstance(gate3.authority.assert_evidence_digest(gate3.authority.RECORD_KIND_REFINEMENT, handle_dict), str)
    assert gate3.refinement.is_binding_eligible(core_dict) is True
    assert gate3.refinement.is_binding_eligible(handle_dict) is True
    assert rc.MeasuredClipWithHandles.from_record(clip_explicit.to_record()) == clip_explicit

    # Mode B: Candidate PTS + frame-relative handles (including 0-frame handle collision check)
    clip_rel = th.refine_clip_with_handles(
        binding,
        candidate_pts=200,
        core_pre_frames=0,
        core_post_frames=1,
        head_handle_frames=1,
        tail_handle_frames=2,
    )
    assert clip_rel.core_start_pts == 200
    assert clip_rel.core_end_pts == 300
    assert clip_rel.handle_start_pts == 100
    assert clip_rel.handle_end_pts == 500

    clip_zero_handle = th.refine_clip_with_handles(
        binding,
        candidate_pts=200,
        core_pre_frames=0,
        core_post_frames=1,
        head_handle_frames=0,
        tail_handle_frames=0,
    )
    assert clip_zero_handle.core_refinement_dict()["refinement_id"] != clip_zero_handle.handle_refinement_dict()["refinement_id"]
    assert gate3.refinement.is_binding_eligible(clip_zero_handle.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_zero_handle.handle_refinement_dict()) is True

    # Head handle out-of-bounds: REFUSE vs CLIP_TO_BOUNDARY
    with pytest.raises(th.TemporalHandleRefusal, match=th.HANDLE_OUT_OF_BOUNDS):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=100,
            core_end_pts=200,
            head_handle_frames=3,
            out_of_bounds_policy="REFUSE",
        )
    clipped_head = th.refine_clip_with_handles(
        binding,
        core_start_pts=100,
        core_end_pts=200,
        head_handle_frames=3,
        out_of_bounds_policy="CLIP_TO_BOUNDARY",
    )
    assert clipped_head.handle_start_pts == 0
    assert clipped_head.handle_end_pts == 200
    assert clipped_head.tail_handle_clipped_reason is None


def test_core_refusal_at_terminal_frame_uncertainty(tmp_path: Path) -> None:
    # MATCH container: pts = (0, 100, 200, 300, 400, 500), dur = 600
    mp4_match, digest_match = _write_mp4(
        tmp_path / "match.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
        ),
    )
    binding_match = _make_binding(mp4_match, digest_match)

    # Core ending at stream tail fails closed when allow_derived_stream_tail=False
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN) as exc1:
        th.refine_clip_with_handles(
            binding_match,
            core_start_pts=400,
            core_end_pts=600,
            allow_derived_stream_tail=False,
        )
    assert exc1.value.code == rc.TERMINAL_FRAME_EXTENT_UNCERTAIN

    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding_match,
            candidate_pts=500,
            core_post_frames=1,
            allow_derived_stream_tail=False,
        )

    # MISMATCH container (declared_duration=550 != 600) fails closed even if allow_derived_stream_tail=True
    mp4_mismatch, digest_mismatch = _write_mp4(
        tmp_path / "mismatch.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
            declared_duration=550,
        ),
    )
    binding_mismatch = _make_binding(mp4_mismatch, digest_mismatch)
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding_mismatch,
            core_start_pts=400,
            core_end_pts=550,
            allow_derived_stream_tail=True,
        )

    # dur <= t_{N-1} (declared_duration=500 <= 500) fails closed even if allow_derived_stream_tail=True
    mp4_short_dur, digest_short_dur = _write_mp4(
        tmp_path / "short_dur.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
            declared_duration=500,
        ),
    )
    binding_short = _make_binding(mp4_short_dur, digest_short_dur)
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding_short,
            candidate_pts=500,
            core_post_frames=1,
            allow_derived_stream_tail=True,
        )


def test_tail_handle_refuse_vs_clip_to_last_observed_pts(tmp_path: Path) -> None:
    # pts = (0, 100, 200, 300, 400, 500), dur = 600
    mp4, digest = _write_mp4(
        tmp_path / "tail_clip.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
        ),
    )
    binding = _make_binding(mp4, digest)

    # (a) REFUSE policy rejects tail handle extending past t_{N-1} when allow_derived_stream_tail=False
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=200,
            core_end_pts=300,
            head_handle_frames=1,
            tail_handle_frames=4,
            allow_derived_stream_tail=False,
            out_of_bounds_policy="REFUSE",
        )

    # (b) CLIP_TO_BOUNDARY clips tail handle to t_{N-1} = 500
    clipped = th.refine_clip_with_handles(
        binding,
        core_start_pts=200,
        core_end_pts=300,
        head_handle_frames=1,
        tail_handle_frames=4,
        allow_derived_stream_tail=False,
        out_of_bounds_policy="CLIP_TO_BOUNDARY",
    )
    assert clipped.handle_start_pts == 100
    assert clipped.handle_end_pts == 500
    assert clipped.end_is_stream_tail is False
    assert clipped.end_boundary_evidence == "OBSERVED_NEXT_FRAME_PTS"
    assert clipped.interval_end_state == "OBSERVED"
    assert clipped.last_frame_extent_state == "OBSERVED"
    assert clipped.tail_derivation is None
    assert clipped.tail_handle_clipped_reason == rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
    assert clipped.uncertainty == ()
    assert gate3.refinement.is_binding_eligible(clipped.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clipped.handle_refinement_dict()) is True

    # (c) Core ending at t_{N-1}=500 (`[400, 500)`) with clipped tail handle also succeeds
    clipped_exact = th.refine_clip_with_handles(
        binding,
        core_start_pts=400,
        core_end_pts=500,
        tail_handle_frames=2,
        allow_derived_stream_tail=False,
        out_of_bounds_policy="CLIP_TO_BOUNDARY",
    )
    assert clipped_exact.core_end_pts == 500
    assert clipped_exact.handle_end_pts == 500
    assert clipped_exact.tail_handle_clipped_reason == rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
    assert gate3.refinement.is_binding_eligible(clipped_exact.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clipped_exact.handle_refinement_dict()) is True

    # (d) MISMATCH container with allow_derived_stream_tail=True & CLIP_TO_BOUNDARY still clips handle to t_{N-1}
    mp4_mis, digest_mis = _write_mp4(
        tmp_path / "tail_clip_mismatch.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
            declared_duration=550,
        ),
    )
    clipped_mis = th.refine_clip_with_handles(
        _make_binding(mp4_mis, digest_mis),
        core_start_pts=200,
        core_end_pts=300,
        tail_handle_frames=4,
        allow_derived_stream_tail=True,
        out_of_bounds_policy="CLIP_TO_BOUNDARY",
    )
    assert clipped_mis.handle_end_pts == 500
    assert clipped_mis.end_is_stream_tail is False
    assert clipped_mis.tail_handle_clipped_reason == rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL


def test_derived_stream_tail_allowed_verbatim_uncertainty(tmp_path: Path) -> None:
    # pts = (0, 100, 200, 300, 400, 500), dur = 600 (MATCH)
    mp4, digest = _write_mp4(
        tmp_path / "derived_tail.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 100, 100, 100, 100, 100),
        ),
    )
    binding = _make_binding(mp4, digest)

    # (a) Core itself is stream tail
    clip_core_tail = th.refine_clip_with_handles(
        binding,
        core_start_pts=400,
        core_end_pts=600,
        handle_start_pts=300,
        handle_end_pts=600,
        allow_derived_stream_tail=True,
    )
    assert clip_core_tail.end_is_stream_tail is True
    assert clip_core_tail.end_boundary_evidence == "DERIVED_STREAM_TAIL"
    assert clip_core_tail.interval_end_state == "DERIVED_NOT_OBSERVED"
    assert clip_core_tail.last_frame_extent_state == "UNCERTAIN"
    assert clip_core_tail.tail_derivation == "duration_ts - last_pts"
    assert clip_core_tail.tail_handle_clipped_reason is None
    assert len(clip_core_tail.uncertainty) == 2
    assert rc.thaw_value(clip_core_tail.uncertainty) == clip_core_tail.handle_refinement_dict()["uncertainty"]
    assert gate3.refinement.is_binding_eligible(clip_core_tail.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_core_tail.handle_refinement_dict()) is True

    # (b) Interior core with derived stream-tail handle
    clip_handle_tail = th.refine_clip_with_handles(
        binding,
        core_start_pts=200,
        core_end_pts=300,
        head_handle_frames=1,
        tail_handle_frames=3,
        allow_derived_stream_tail=True,
    )
    assert clip_handle_tail.core_refinement_dict()["end_is_stream_tail"] is False
    assert clip_handle_tail.handle_refinement_dict()["end_is_stream_tail"] is True
    assert clip_handle_tail.handle_end_pts == 600
    assert clip_handle_tail.end_is_stream_tail is True
    assert clip_handle_tail.end_boundary_evidence == "DERIVED_STREAM_TAIL"
    assert clip_handle_tail.interval_end_state == "DERIVED_NOT_OBSERVED"
    assert clip_handle_tail.last_frame_extent_state == "UNCERTAIN"
    assert clip_handle_tail.tail_derivation == "duration_ts - last_pts"
    assert rc.thaw_value(clip_handle_tail.uncertainty) == clip_handle_tail.handle_refinement_dict()["uncertainty"]
    assert gate3.refinement.is_binding_eligible(clip_handle_tail.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_handle_tail.handle_refinement_dict()) is True


# ---------------------------------------------------------------------------
# 4. Stream identity, edit-list, timebase, duplicate-PTS & discontinuity guards
# ---------------------------------------------------------------------------


def test_edit_list_nonzero_origin_and_unsupported_elst_refused(tmp_path: Path) -> None:
    mp4_origin, digest_origin = _write_mp4(
        tmp_path / "origin_nonzero.mp4",
        gate3.fixturegen.build_recipe("origin_nonzero"),
    )
    with pytest.raises(th.TemporalHandleRefusal, match="EDIT_LIST_ORIGIN_NOT_APPLIED") as exc:
        th.refine_clip_with_handles(
            _make_binding(mp4_origin, digest_origin),
            core_start_pts=13,
            core_end_pts=25,
        )
    assert exc.value.code == "EDIT_LIST_ORIGIN_NOT_APPLIED"

    mp4_elst_empty, digest_empty = _write_mp4(
        tmp_path / "elst_empty.mp4",
        gate3.fixturegen.build_recipe("elst_empty"),
    )
    with pytest.raises(th.TemporalHandleRefusal, match="EDIT_LIST_ORIGIN_NOT_APPLIED"):
        th.refine_clip_with_handles(
            _make_binding(mp4_elst_empty, digest_empty),
            core_start_pts=13,
            core_end_pts=25,
        )


def test_stream_identity_mismatch_and_multitrack_probe_guards(tmp_path: Path) -> None:
    # audio_then_video: track 0 = soun, track 1 = vide (pts=(0, 50, 100), dur=150)
    mp4_multi, digest_multi = _write_mp4(
        tmp_path / "audio_then_video.mp4",
        gate3.fixturegen.build_recipe("audio_then_video"),
    )
    probe_path, probe_digest = _write_probe_json(
        tmp_path / "probe_ok.json",
        [
            {"index": 0, "codec_type": "audio", "id": "0x1"},
            {"index": 1, "codec_type": "video", "id": "0x2"},
        ],
    )

    # (a) Selecting audio stream 0 refuses STREAM_IDENTITY_MISMATCH
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            _make_binding(mp4_multi, digest_multi, selected_stream_index=0),
            core_start_pts=0,
            core_end_pts=50,
            probe_artifact_path=probe_path,
            probe_digest=probe_digest,
        )

    # (b) Multi-track without probe refuses STREAM_IDENTITY_MISMATCH
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            _make_binding(mp4_multi, digest_multi, selected_stream_index=1),
            core_start_pts=0,
            core_end_pts=50,
        )

    # (c) Multi-track with valid probe & selected_stream_index=1 succeeds
    clip_multi = th.refine_clip_with_handles(
        _make_binding(mp4_multi, digest_multi, selected_stream_index=1),
        core_start_pts=0,
        core_end_pts=50,
        handle_start_pts=0,
        handle_end_pts=100,
        probe_artifact_path=probe_path,
        probe_digest=probe_digest,
    )
    assert clip_multi.occurrence_binding.selected_stream_index == 1
    assert gate3.refinement.is_binding_eligible(clip_multi.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_multi.handle_refinement_dict()) is True

    # (c2) Multi-track with in-memory probe_streams + probe_digest also succeeds
    probe_streams = json.loads(probe_path.read_text(encoding="utf-8"))["streams"]
    clip_inmem = th.refine_clip_with_handles(
        _make_binding(mp4_multi, digest_multi, selected_stream_index=1),
        core_start_pts=0,
        core_end_pts=50,
        probe_streams=probe_streams,
        probe_digest=probe_digest,
    )
    assert clip_inmem.occurrence_binding.selected_stream_index == 1
    assert gate3.refinement.is_binding_eligible(clip_inmem.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_inmem.handle_refinement_dict()) is True

    # (d) reversed_track_ids vs probe 0x1/0x2 refuses STREAM_IDENTITY_MISMATCH
    mp4_rev, digest_rev = _write_mp4(
        tmp_path / "reversed_tracks.mp4",
        gate3.fixturegen.build_recipe("reversed_track_ids"),
    )
    probe_rev, probe_rev_digest = _write_probe_json(
        tmp_path / "probe_rev.json",
        [
            {"index": 0, "codec_type": "video", "id": "0x1"},
            {"index": 1, "codec_type": "audio", "id": "0x2"},
        ],
    )
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            _make_binding(mp4_rev, digest_rev, selected_stream_index=0),
            core_start_pts=0,
            core_end_pts=40,
            allow_derived_stream_tail=True,
            probe_artifact_path=probe_rev,
            probe_digest=probe_rev_digest,
        )

    # (e) Wrong source_sha256 in binding refuses STREAM_IDENTITY_MISMATCH
    wrong_digest = "0" * 64
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            _make_binding(mp4_multi, wrong_digest, selected_stream_index=1),
            core_start_pts=0,
            core_end_pts=50,
            probe_artifact_path=probe_path,
            probe_digest=probe_digest,
        )


def test_timebase_mismatch_refused(tmp_path: Path) -> None:
    mp4, digest = _write_mp4(
        tmp_path / "tb1000.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100)),
    )
    binding = _make_binding(mp4, digest)

    with pytest.raises(th.TemporalHandleRefusal, match=rc.TIMEBASE_MISMATCH) as exc1:
        th.refine_clip_with_handles(
            binding,
            core_start_pts=0,
            core_end_pts=100,
            expected_timebase=(1, 25),
        )
    assert exc1.value.code == rc.TIMEBASE_MISMATCH

    with pytest.raises(th.TemporalHandleRefusal, match=rc.TIMEBASE_MISMATCH):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=0,
            core_end_pts=100,
            expected_timebase=(1001, 30000),
        )

    # Candidate mapping carrying wrong source_timebase_den also triggers TIMEBASE_MISMATCH
    cand_bad_tb = {
        "occurrence_id": "occ_tb",
        "revision_id": "rev_tb",
        "content_id": "content_tb",
        "source_path": str(mp4),
        "source_sha256": digest,
        "selected_stream_index": 0,
        "stream_attribution_state": "VERIFIED",
        "occurrence_identity_state": "VERIFIED",
        "row_id": 0,
        "generation_id": "gen_1",
        "space_id": "space_1",
        "source_timebase_num": 1,
        "source_timebase_den": 25,
    }
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TIMEBASE_MISMATCH):
        th.refine_clip_with_handles(
            cand_bad_tb,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
            core_start_pts=0,
            core_end_pts=100,
        )

    # Rationally equivalent expected_timebase (2, 2000) == (1, 1000) succeeds
    ok = th.refine_clip_with_handles(
        binding,
        core_start_pts=0,
        core_end_pts=100,
        expected_timebase=(2, 2000),
    )
    assert ok.source_timebase_num == 1 and ok.source_timebase_den == 1000


def test_duplicate_pts_refused_in_all_three_positions(tmp_path: Path) -> None:
    # pts = (0, 100, 150, 150, 200, 300), dur = 400
    mp4, digest = _write_mp4(
        tmp_path / "dup_pts.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(100, 50, 0, 50, 100, 100),
        ),
    )
    binding = _make_binding(mp4, digest)

    # (a) Candidate at duplicate PTS 150
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DUPLICATE_PTS_BOUNDARY_AMBIGUOUS) as exc_a:
        th.refine_clip_with_handles(binding, candidate_pts=150)
    assert exc_a.value.code == rc.DUPLICATE_PTS_BOUNDARY_AMBIGUOUS

    # (b) Core boundary at duplicate PTS 150
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DUPLICATE_PTS_BOUNDARY_AMBIGUOUS):
        th.refine_clip_with_handles(binding, core_start_pts=100, core_end_pts=150)
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DUPLICATE_PTS_BOUNDARY_AMBIGUOUS):
        th.refine_clip_with_handles(binding, core_start_pts=150, core_end_pts=200)

    # (c) Unique core [200, 300) with handle [100, 300) spanning duplicate 150 inside
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DUPLICATE_PTS_BOUNDARY_AMBIGUOUS):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=200,
            core_end_pts=300,
            handle_start_pts=100,
            handle_end_pts=300,
        )

    # (d) Unique core [200, 300) with handle [200, 300) avoiding 150 succeeds
    ok = th.refine_clip_with_handles(
        binding,
        core_start_pts=200,
        core_end_pts=300,
        handle_start_pts=200,
        handle_end_pts=300,
    )
    assert ok.core_start_pts == 200 and ok.core_end_pts == 300


def test_discontinuity_spanned_refused(tmp_path: Path) -> None:
    # pts = (0, 40, 80, 120, 520, 560, 600), median delta = 40, gap (120, 520) = 400 > 3*40
    mp4, digest = _write_mp4(
        tmp_path / "gap.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=1000,
            sample_deltas=(40, 40, 40, 400, 40, 40, 40),
        ),
    )
    binding = _make_binding(mp4, digest)

    # (a) Multi-frame core spanning gap
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DISCONTINUITY_SPANNED) as exc_a:
        th.refine_clip_with_handles(binding, core_start_pts=80, core_end_pts=560)
    assert exc_a.value.code == rc.DISCONTINUITY_SPANNED

    # (b) 2-frame core spanning ONLY the gap [120, 520) — catches detect_discontinuity 2-frame blind spot!
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DISCONTINUITY_SPANNED):
        th.refine_clip_with_handles(binding, core_start_pts=120, core_end_pts=520)

    # (c) Non-discontinuous core [520, 560) whose lead-in handle [80, 600) spans (120, 520)
    with pytest.raises(th.TemporalHandleRefusal, match=rc.DISCONTINUITY_SPANNED):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=520,
            core_end_pts=560,
            handle_start_pts=80,
            handle_end_pts=600,
        )

    # (d) Clean interval [520, 560) with handle [520, 600) succeeds
    ok = th.refine_clip_with_handles(
        binding,
        core_start_pts=520,
        core_end_pts=560,
        handle_start_pts=520,
        handle_end_pts=600,
    )
    assert ok.core_start_pts == 520 and ok.handle_end_pts == 600


def test_integer_tick_precision_non_nominal_fps(tmp_path: Path) -> None:
    # 30000/1001 NTSC timescale: pts = (0, 1001, 2002, 3003, 4004), dur = 5005
    mp4, digest = _write_mp4(
        tmp_path / "ntsc.mp4",
        gate3.fixturegen.build_mp4(
            media_timescale=30000,
            sample_deltas=(1001, 1001, 1001, 1001, 1001),
        ),
    )
    binding = _make_binding(mp4, digest)

    # Reject float & bool PTS / frame counts (no seconds * nominal_fps!)
    for bad in (1001.0, 1.5, True, False):
        with pytest.raises((th.TemporalHandleRefusal, TypeError)):
            th.refine_clip_with_handles(binding, core_start_pts=bad, core_end_pts=2002)  # type: ignore[arg-type]
        with pytest.raises((th.TemporalHandleRefusal, TypeError)):
            th.refine_clip_with_handles(binding, candidate_pts=bad)  # type: ignore[arg-type]
        with pytest.raises((th.TemporalHandleRefusal, TypeError)):
            th.refine_clip_with_handles(
                binding,
                core_start_pts=1001,
                core_end_pts=2002,
                head_handle_frames=bad,  # type: ignore[arg-type]
            )

    ok = th.refine_clip_with_handles(
        binding,
        core_start_pts=1001,
        core_end_pts=2002,
        handle_start_pts=0,
        handle_end_pts=3003,
        expected_timebase=(1, 30000),
    )
    assert ok.source_timebase_num == 1
    assert ok.source_timebase_den == 30000
    assert ok.core_start_pts == 1001
    assert ok.core_end_pts == 2002


# ---------------------------------------------------------------------------
# 5. Link guards (leaf symlink, parent symlink, hardlink), containment, immutability
# ---------------------------------------------------------------------------


def test_link_guards_containment_and_source_byte_immutability(tmp_path: Path) -> None:
    real_dir = tmp_path / "real_media"
    mp4, digest = _write_mp4(
        real_dir / "source.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100, 100)),
    )

    # (a) Leaf symlink refused
    leaf_sym = tmp_path / "leaf_symlink.mp4"
    leaf_sym.symlink_to(mp4)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(
            _make_binding(leaf_sym, digest),
            core_start_pts=100,
            core_end_pts=200,
        )

    # (b) Parent directory symlink refused (with and without source_root)
    sym_parent = tmp_path / "sym_dir"
    sym_parent.symlink_to(real_dir)
    via_sym_parent = sym_parent / "source.mp4"
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(
            _make_binding(via_sym_parent, digest),
            core_start_pts=100,
            core_end_pts=200,
        )
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(
            _make_binding(via_sym_parent, digest),
            core_start_pts=100,
            core_end_pts=200,
            source_root=tmp_path,
        )

    # (c) Hardlink (st_nlink == 2) refused
    hardlink_dir = tmp_path / "hardlink_test"
    hardlink_mp4, hardlink_digest = _write_mp4(
        hardlink_dir / "orig.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100, 100)),
    )
    hardlink_alias = hardlink_dir / "alias.mp4"
    os.link(hardlink_mp4, hardlink_alias)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_HARDLINK"):
        th.refine_clip_with_handles(
            _make_binding(hardlink_alias, hardlink_digest),
            core_start_pts=100,
            core_end_pts=200,
        )
    # Original also has st_nlink == 2 and must be refused
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_HARDLINK"):
        th.refine_clip_with_handles(
            _make_binding(hardlink_mp4, hardlink_digest),
            core_start_pts=100,
            core_end_pts=200,
        )

    # (d) Path outside source_root refused
    outside_dir = tmp_path / "outside"
    scoped_root = tmp_path / "scoped_root"
    scoped_root.mkdir()
    outside_mp4, outside_digest = _write_mp4(
        outside_dir / "out.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100)),
    )
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_PATH_CONTAINMENT_VIOLATION"):
        th.refine_clip_with_handles(
            _make_binding(outside_mp4, outside_digest),
            core_start_pts=0,
            core_end_pts=100,
            source_root=scoped_root,
        )

    # (e) Probe artifact symlink & hardlink refused
    mp4_multi, digest_multi = _write_mp4(
        real_dir / "multi.mp4",
        gate3.fixturegen.build_recipe("audio_then_video"),
    )
    probe_real, probe_digest = _write_probe_json(
        real_dir / "probe.json",
        [
            {"index": 0, "codec_type": "audio", "id": "0x1"},
            {"index": 1, "codec_type": "video", "id": "0x2"},
        ],
    )
    probe_sym = real_dir / "probe_sym.json"
    probe_sym.symlink_to(probe_real)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(
            _make_binding(mp4_multi, digest_multi, selected_stream_index=1),
            core_start_pts=0,
            core_end_pts=50,
            probe_artifact_path=probe_sym,
            probe_digest=probe_digest,
        )
    probe_hl = real_dir / "probe_hl.json"
    os.link(probe_real, probe_hl)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_HARDLINK"):
        th.refine_clip_with_handles(
            _make_binding(mp4_multi, digest_multi, selected_stream_index=1),
            core_start_pts=0,
            core_end_pts=50,
            probe_artifact_path=probe_hl,
            probe_digest=probe_digest,
        )

    # (f) Source byte immutability across clean refinement & non-regular directory refusal
    with pytest.raises(th.TemporalHandleRefusal, match=th.SOURCE_NOT_REGULAR):
        th.verify_source_file_immutable_no_links(real_dir, expected_sha256=digest)

    before_bytes = mp4.read_bytes()
    clip = th.refine_clip_with_handles(
        _make_binding(mp4, digest),
        core_start_pts=100,
        core_end_pts=200,
        source_root=tmp_path,
    )
    after_bytes = mp4.read_bytes()
    assert after_bytes == before_bytes
    assert hashlib.sha256(after_bytes).hexdigest() == digest
    assert clip.binding_eligible is True

    # Mutating source bytes fails verify_source_file_immutable_no_links with STREAM_IDENTITY_MISMATCH
    mutated_mp4 = real_dir / "mutable.mp4"
    mutated_mp4.write_bytes(before_bytes)
    th.verify_source_file_immutable_no_links(mutated_mp4, expected_sha256=digest, source_root=tmp_path)
    mutated_mp4.write_bytes(before_bytes + b"tamper")
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.verify_source_file_immutable_no_links(mutated_mp4, expected_sha256=digest, source_root=tmp_path)


# ---------------------------------------------------------------------------
# 6. Iteration-2 regression tests (FIFO non-blocking, relative source_root,
#    bool/float stream/row_id, conflicting core args, source_revision_id)
# ---------------------------------------------------------------------------


def test_fifo_refused_without_blocking(tmp_path: Path) -> None:
    if not hasattr(os, "mkfifo"):
        pytest.skip("os.mkfifo not available on platform")

    fifo_path = tmp_path / "named_pipe.fifo"
    os.mkfifo(fifo_path)

    class _FifoBlockedTimeout(Exception):
        pass

    def _run_with_alarm(fn: Any) -> None:
        if not hasattr(signal, "SIGALRM"):
            fn()
            return

        def _on_alarm(_signum: int, _frame: Any) -> None:
            raise _FifoBlockedTimeout("FIFO open blocked indefinitely")

        prev_handler = signal.signal(signal.SIGALRM, _on_alarm)
        signal.alarm(1)
        try:
            fn()
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, prev_handler)

    def _check_verify() -> None:
        with pytest.raises(th.TemporalHandleRefusal) as exc_info:
            th.verify_source_file_immutable_no_links(fifo_path, expected_sha256="0" * 64)
        assert exc_info.value.code == th.SOURCE_NOT_REGULAR

    def _check_refine() -> None:
        with pytest.raises(th.TemporalHandleRefusal) as exc_info:
            th.refine_clip_with_handles(
                _make_binding(fifo_path, "0" * 64),
                core_start_pts=0,
                core_end_pts=100,
            )
        assert exc_info.value.code == th.SOURCE_NOT_REGULAR

    _run_with_alarm(_check_verify)
    _run_with_alarm(_check_refine)


def test_relative_source_path_with_source_root_refinement_and_without_root_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media_root = tmp_path / "media_root"
    sub = media_root / "nested"
    other_cwd = tmp_path / "other_cwd"
    other_cwd.mkdir(parents=True)

    single_mp4, single_sha = _write_mp4(
        sub / "clip.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100)),
    )
    assert single_mp4.is_file()

    # Decoy file at CWD / nested / clip.mp4 with different bytes to prove CWD is never used
    _write_mp4(
        other_cwd / "nested" / "clip.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(200, 200)),
    )

    multi_mp4, multi_sha = _write_mp4(
        sub / "multi.mp4",
        gate3.fixturegen.build_recipe("audio_then_video"),
    )
    assert multi_mp4.is_file()
    probe_streams = [
        {"index": 0, "codec_type": "audio", "id": "0x1"},
        {"index": 1, "codec_type": "video", "id": "0x2"},
    ]
    probe_path, probe_digest = _write_probe_json(tmp_path / "probe.json", probe_streams)

    monkeypatch.chdir(other_cwd)

    # (a) Single-track / file-probe path with relative binding.source_path and CWD != media_root
    rel_single_binding = _make_binding(Path("nested/clip.mp4"), single_sha)
    clip_single = th.refine_clip_with_handles(
        rel_single_binding,
        core_start_pts=0,
        core_end_pts=100,
        source_root=media_root,
    )
    assert clip_single.occurrence_binding.source_path == "nested/clip.mp4"
    assert clip_single.core_refinement_dict()["source_content_digest"] == single_sha
    assert gate3.refinement.is_binding_eligible(clip_single.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_single.handle_refinement_dict()) is True
    assert rc.MeasuredClipWithHandles.from_record(clip_single.to_record()) == clip_single

    # (a2) Custom duck-typed object with relative source_path & CWD != media_root
    obj_cand = SimpleNamespace(
        occurrence_id="occ_obj_rel",
        revision_id="rev_obj_rel",
        content_id="content_obj_rel",
        source_path="nested/clip.mp4",
        source_sha256=single_sha,
        selected_stream_index=0,
        stream_attribution_state="VERIFIED",
        occurrence_identity_state="VERIFIED",
        row_id=4,
        generation_id="gen_rel",
        space_id="space_rel",
        source_revision_id="rev_obj_rel",
    )
    clip_obj = th.refine_clip_with_handles(
        obj_cand,
        manifest_digest=_MAN_DIGEST,
        inventory_digest=_INV_DIGEST,
        core_start_pts=0,
        core_end_pts=100,
        source_root=media_root,
    )
    assert obj_cand.source_path == "nested/clip.mp4"
    assert clip_obj.occurrence_binding.source_path == "nested/clip.mp4"
    assert gate3.refinement.is_binding_eligible(clip_obj.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_obj.handle_refinement_dict()) is True

    # (b) Multi-track file-probe path with relative binding.source_path and CWD != media_root
    rel_multi_binding = _make_binding(Path("nested/multi.mp4"), multi_sha, selected_stream_index=1)
    clip_multi = th.refine_clip_with_handles(
        rel_multi_binding,
        core_start_pts=0,
        core_end_pts=50,
        probe_artifact_path=probe_path,
        probe_digest=probe_digest,
        source_root=media_root,
    )
    assert clip_multi.occurrence_binding.source_path == "nested/multi.mp4"
    assert gate3.refinement.is_binding_eligible(clip_multi.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_multi.handle_refinement_dict()) is True

    # (c) Multi-track in-memory-probe path with duck-typed candidate having relative source_path
    rel_cand = {
        "occurrence_id": "occ_rel_inmem",
        "revision_id": "rev_rel_inmem",
        "content_id": "content_rel_inmem",
        "source_path": "nested/multi.mp4",
        "source_sha256": multi_sha,
        "selected_stream_index": 1,
        "stream_attribution_state": "VERIFIED",
        "occurrence_identity_state": "VERIFIED",
        "row_id": 2,
        "generation_id": "gen_rel",
        "space_id": "space_rel",
    }
    clip_inmem = th.refine_clip_with_handles(
        rel_cand,
        manifest_digest=_MAN_DIGEST,
        inventory_digest=_INV_DIGEST,
        core_start_pts=0,
        core_end_pts=50,
        probe_streams=probe_streams,
        probe_digest=probe_digest,
        source_root=media_root,
    )
    assert clip_inmem.occurrence_binding.source_path == "nested/multi.mp4"
    assert gate3.refinement.is_binding_eligible(clip_inmem.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip_inmem.handle_refinement_dict()) is True

    # (d) Relative source_path with source_root=None still fails closed
    with pytest.raises(th.TemporalHandleRefusal) as exc_info:
        th.refine_clip_with_handles(
            rel_single_binding,
            core_start_pts=0,
            core_end_pts=100,
            source_root=None,
        )
    assert exc_info.value.code == th.SOURCE_PATH_CONTAINMENT_VIOLATION


def test_resolve_occurrence_stream_binding_bool_float_stream_and_row_id_refused(tmp_path: Path) -> None:
    mp4, digest = _write_mp4(
        tmp_path / "types.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100)),
    )
    base_cand: dict[str, Any] = {
        "occurrence_id": "occ_types",
        "revision_id": "rev_types",
        "content_id": "content_types",
        "source_path": str(mp4),
        "source_sha256": digest,
        "selected_stream_index": 0,
        "stream_attribution_state": "VERIFIED",
        "occurrence_identity_state": "VERIFIED",
        "row_id": 0,
        "generation_id": "gen_1",
        "space_id": "space_1",
    }

    for bad_stream in (True, False, 0.0, 1.5, -1, "0"):
        for state in ("VERIFIED", None):
            cand = dict(base_cand)
            cand["selected_stream_index"] = bad_stream
            cand["stream_attribution_state"] = state
            with pytest.raises(th.TemporalHandleRefusal):
                th.resolve_occurrence_stream_binding(
                    cand,
                    manifest_digest=_MAN_DIGEST,
                    inventory_digest=_INV_DIGEST,
                )

    for bad_row in (True, False, 0.0, -1, "0"):
        cand = dict(base_cand)
        cand["row_id"] = bad_row
        with pytest.raises(th.TemporalHandleRefusal):
            th.resolve_occurrence_stream_binding(
                cand,
                manifest_digest=_MAN_DIGEST,
                inventory_digest=_INV_DIGEST,
            )
        with pytest.raises(th.TemporalHandleRefusal):
            th.resolve_occurrence_stream_binding(
                base_cand,
                manifest_digest=_MAN_DIGEST,
                inventory_digest=_INV_DIGEST,
                row_id=bad_row,  # type: ignore[arg-type]
            )

    # Also verify refine_clip_with_handles fails closed with TemporalHandleRefusal
    bad_cand = dict(base_cand)
    bad_cand["selected_stream_index"] = False
    with pytest.raises(th.TemporalHandleRefusal):
        th.refine_clip_with_handles(
            bad_cand,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
            core_start_pts=0,
            core_end_pts=100,
        )


def test_explicit_core_pts_with_non_default_core_frame_counts_refused(tmp_path: Path) -> None:
    mp4, digest = _write_mp4(
        tmp_path / "core_spec.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100, 100)),
    )
    binding = _make_binding(mp4, digest)

    with pytest.raises(th.TemporalHandleRefusal) as exc_pre:
        th.refine_clip_with_handles(
            binding,
            core_start_pts=100,
            core_end_pts=200,
            core_pre_frames=1,
        )
    assert exc_pre.value.code == th.INVALID_CORE_SPECIFICATION

    with pytest.raises(th.TemporalHandleRefusal) as exc_post:
        th.refine_clip_with_handles(
            binding,
            core_start_pts=100,
            core_end_pts=200,
            core_post_frames=2,
        )
    assert exc_post.value.code == th.INVALID_CORE_SPECIFICATION


def test_duck_typed_candidate_source_revision_id_mismatch_refused(tmp_path: Path) -> None:
    mp4, digest = _write_mp4(
        tmp_path / "rev_mismatch.mp4",
        gate3.fixturegen.build_mp4(media_timescale=1000, sample_deltas=(100, 100)),
    )
    cand_mismatch = {
        "occurrence_id": "occ_rev",
        "revision_id": "rev_primary",
        "source_revision_id": "rev_conflicting",
        "content_id": "content_rev",
        "source_path": str(mp4),
        "source_sha256": digest,
        "selected_stream_index": 0,
        "stream_attribution_state": "VERIFIED",
        "occurrence_identity_state": "VERIFIED",
        "row_id": 0,
        "generation_id": "gen_1",
        "space_id": "space_1",
    }

    with pytest.raises(th.TemporalHandleRefusal) as exc_resolve:
        th.resolve_occurrence_stream_binding(
            cand_mismatch,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
        )
    assert exc_resolve.value.code == rc.STREAM_IDENTITY_MISMATCH

    with pytest.raises(th.TemporalHandleRefusal) as exc_refine:
        th.refine_clip_with_handles(
            cand_mismatch,
            manifest_digest=_MAN_DIGEST,
            inventory_digest=_INV_DIGEST,
            core_start_pts=0,
            core_end_pts=100,
        )
    assert exc_refine.value.code == rc.STREAM_IDENTITY_MISMATCH

    cand_match = dict(cand_mismatch)
    cand_match["source_revision_id"] = "rev_primary"
    clip = th.refine_clip_with_handles(
        cand_match,
        manifest_digest=_MAN_DIGEST,
        inventory_digest=_INV_DIGEST,
        core_start_pts=0,
        core_end_pts=100,
    )
    assert clip.occurrence_binding.revision_id == "rev_primary"
