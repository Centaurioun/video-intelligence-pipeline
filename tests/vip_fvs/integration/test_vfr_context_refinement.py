"""Integration tests for W2 / M2 using real synthetic FFmpeg / FFprobe MP4s."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

import gate0
import gate0.media.source_guard
import gate3
import gate3.container
import gate3.refinement
import vip_fvs
import vip_fvs.reels_contracts as rc
import vip_fvs.temporal_handles as th


WORKTREE_ROOT = Path(__file__).resolve().parents[3]
FFMPEG = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFPROBE = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"

_INV_DIGEST = "3" * 64
_MAN_DIGEST = "4" * 64


def _require_ffmpeg_tools() -> None:
    if not Path(FFMPEG).is_file() or not Path(FFPROBE).is_file():
        pytest.skip("ffmpeg/ffprobe not installed")


def _run_ffmpeg(args: list[str]) -> None:
    proc = subprocess.run([FFMPEG, "-v", "error", "-y", *args], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"ffmpeg failed: {proc.stderr}"


def _run_ffprobe_json(mp4_path: Path, out_json: Path) -> tuple[Path, str]:
    proc = subprocess.run(
        [
            FFPROBE,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"ffprobe failed: {proc.stderr}"
    raw = proc.stdout.encode("utf-8")
    out_json.write_bytes(raw)
    return out_json, hashlib.sha256(raw).hexdigest()


def _make_binding(
    mp4_path: Path,
    *,
    selected_stream_index: int | None = 0,
    stream_attribution_state: str = "VERIFIED",
    occurrence_id: str | None = "occ_ffmpeg_int_01",
) -> tuple[rc.OccurrenceStreamBinding, str]:
    digest = hashlib.sha256(mp4_path.read_bytes()).hexdigest()
    binding = rc.OccurrenceStreamBinding(
        occurrence_id=occurrence_id,
        revision_id="rev_ffmpeg_int_01",
        content_id="content_ffmpeg_int_01",
        source_path=str(mp4_path),
        source_sha256=digest,
        selected_stream_index=selected_stream_index,
        stream_attribution_state=stream_attribution_state,  # type: ignore[arg-type]
        occurrence_identity_state="VERIFIED" if occurrence_id is not None else "NOT_RECORDED_IN_V1_MANIFEST",
        inventory_digest=_INV_DIGEST,
        manifest_digest=_MAN_DIGEST,
        row_id=0,
        generation_id="gen_ffmpeg_01",
        space_id="space_ffmpeg_01",
    )
    return binding, digest


def test_erratum_c_import_origin_and_frozen_trees_integration() -> None:
    for mod in (vip_fvs, th, rc, gate0.media.source_guard, gate3, gate3.refinement):
        resolved = Path(mod.__file__).resolve()  # type: ignore[arg-type]
        assert resolved.is_relative_to(WORKTREE_ROOT), f"Import escaped w2-m2: {resolved}"
    for gp in gate0.__path__:
        assert Path(gp).resolve().is_relative_to(WORKTREE_ROOT)


def test_real_ffmpeg_vfr_non_nominal_pts_refinement(tmp_path: Path) -> None:
    _require_ffmpeg_tools()
    vfr_mp4 = tmp_path / "vfr.mp4"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=64x48:r=10:d=1",
            "-vf",
            "setpts='if(eq(N,0),0,PTS+N*N*0.02/TB)'",
            "-fps_mode",
            "vfr",
            "-video_track_timescale",
            "1000",
            "-c:v",
            "libx264",
            "-bf",
            "0",
            "-use_editlist",
            "0",
            "-pix_fmt",
            "yuv420p",
            str(vfr_mp4),
        ]
    )

    facts = gate3.container.parse_iso_bmff_timing(vfr_mp4)
    assert facts["media_timescale"] == 1000
    assert facts["duration_consistency"] == "MATCH"
    assert facts["presentation_origin_ticks"] == 0
    pts = facts["pts_ticks"]
    assert len(pts) == 10
    # Non-uniform VFR deltas: frame index 5 is at 1000 ticks (not 5 * 100 = 500)
    assert pts[5] == 1000
    assert pts[4] == 700 and pts[6] == 1300
    assert pts[2] == 200 and pts[8] == 2000

    binding, digest_before = _make_binding(vfr_mp4, selected_stream_index=0)
    clip = th.refine_clip_with_handles(
        binding,
        candidate_pts=pts[5],
        core_pre_frames=1,
        core_post_frames=1,
        head_handle_frames=2,
        tail_handle_frames=2,
        expected_timebase=(1, 1000),
        source_root=tmp_path,
    )
    assert clip.core_start_pts == 700
    assert clip.core_end_pts == 1300
    assert clip.handle_start_pts == 200
    assert clip.handle_end_pts == 2000
    assert clip.end_is_stream_tail is False
    assert clip.end_boundary_evidence == "OBSERVED_NEXT_FRAME_PTS"
    assert clip.interval_end_state == "OBSERVED"
    assert clip.last_frame_extent_state == "OBSERVED"

    core_dict = clip.core_refinement_dict()
    handle_dict = clip.handle_refinement_dict()
    assert gate3.refinement.is_binding_eligible(core_dict) is True
    assert gate3.refinement.is_binding_eligible(handle_dict) is True
    t7_entries = [e for e in core_dict["validation_results"] if e.get("check") == "T7_vfr_classification"]
    assert len(t7_entries) == 1 and t7_entries[0]["vfr"] == "true"

    digest_after = hashlib.sha256(vfr_mp4.read_bytes()).hexdigest()
    assert digest_after == digest_before


def test_real_ffmpeg_cfr_refinement_and_tail_clip_vs_derived(tmp_path: Path) -> None:
    _require_ffmpeg_tools()
    cfr_mp4 = tmp_path / "cfr.mp4"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=64x48:d=1:r=4",
            "-c:v",
            "libx264",
            "-bf",
            "0",
            "-use_editlist",
            "0",
            "-pix_fmt",
            "yuv420p",
            str(cfr_mp4),
        ]
    )

    facts = gate3.container.parse_iso_bmff_timing(cfr_mp4)
    assert facts["duration_consistency"] == "MATCH"
    assert facts["presentation_origin_ticks"] == 0
    pts = facts["pts_ticks"]
    dur = facts["duration_ts"]
    assert len(pts) == 4 and dur > pts[-1]

    binding, digest_before = _make_binding(cfr_mp4, selected_stream_index=0)

    # (a) Interior clip with clipped tail handle
    clipped = th.refine_clip_with_handles(
        binding,
        core_start_pts=pts[1],
        core_end_pts=pts[2],
        head_handle_frames=1,
        tail_handle_frames=5,
        allow_derived_stream_tail=False,
        out_of_bounds_policy="CLIP_TO_BOUNDARY",
    )
    assert clipped.handle_end_pts == pts[-1]
    assert clipped.end_is_stream_tail is False
    assert clipped.tail_handle_clipped_reason == rc.TAIL_HANDLE_CLIPPED_UNCERTAIN_TERMINAL
    assert gate3.refinement.is_binding_eligible(clipped.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clipped.handle_refinement_dict()) is True

    # (b) Derived stream tail allowed
    derived = th.refine_clip_with_handles(
        binding,
        core_start_pts=pts[2],
        core_end_pts=dur,
        handle_start_pts=pts[1],
        handle_end_pts=dur,
        allow_derived_stream_tail=True,
    )
    assert derived.end_is_stream_tail is True
    assert derived.end_boundary_evidence == "DERIVED_STREAM_TAIL"
    assert derived.interval_end_state == "DERIVED_NOT_OBSERVED"
    assert derived.last_frame_extent_state == "UNCERTAIN"
    assert derived.tail_derivation == "duration_ts - last_pts"
    assert rc.thaw_value(derived.uncertainty) == derived.handle_refinement_dict()["uncertainty"]
    assert gate3.refinement.is_binding_eligible(derived.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(derived.handle_refinement_dict()) is True

    # (c) Tail core with allow_derived_stream_tail=False refuses
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding,
            core_start_pts=pts[2],
            core_end_pts=dur,
            allow_derived_stream_tail=False,
        )

    assert hashlib.sha256(cfr_mp4.read_bytes()).hexdigest() == digest_before


def test_real_ffmpeg_bframe_mismatch_tail_refused_interior_allowed(tmp_path: Path) -> None:
    _require_ffmpeg_tools()
    bf2_mp4 = tmp_path / "bf2.mp4"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=green:s=64x48:d=1:r=4",
            "-c:v",
            "libx264",
            "-bf",
            "2",
            "-use_editlist",
            "0",
            "-pix_fmt",
            "yuv420p",
            str(bf2_mp4),
        ]
    )

    facts = gate3.container.parse_iso_bmff_timing(bf2_mp4)
    assert facts["presentation_origin_ticks"] == 0
    assert facts["has_b_frames"] == 1
    assert facts["pts_equals_dts"] is False
    assert facts["duration_consistency"] == "MISMATCH"
    pts = facts["pts_ticks"]
    assert len(pts) == 4

    binding, digest_before = _make_binding(bf2_mp4, selected_stream_index=0)

    # Interior interval succeeds and preserves T8 DTS evidence
    interior = th.refine_clip_with_handles(
        binding,
        core_start_pts=pts[1],
        core_end_pts=pts[2],
        handle_start_pts=pts[0],
        handle_end_pts=pts[3],
    )
    core_dict = interior.core_refinement_dict()
    assert gate3.refinement.is_binding_eligible(core_dict) is True
    assert gate3.refinement.is_binding_eligible(interior.handle_refinement_dict()) is True
    c2 = [e for e in core_dict["validation_results"] if e.get("check") == "C2_named_byte_binding"][0]
    assert tuple(c2["dts_ticks"]) == facts["dts_ticks"]

    # Stream tail refuses because duration_consistency != "MATCH"
    with pytest.raises(th.TemporalHandleRefusal, match=rc.TERMINAL_FRAME_EXTENT_UNCERTAIN):
        th.refine_clip_with_handles(
            binding,
            candidate_pts=pts[-1],
            core_post_frames=1,
            allow_derived_stream_tail=True,
        )

    assert hashlib.sha256(bf2_mp4.read_bytes()).hexdigest() == digest_before


def test_real_ffmpeg_multitrack_non_zero_stream_index(tmp_path: Path) -> None:
    _require_ffmpeg_tools()
    multi_mp4 = tmp_path / "audio_then_video.mp4"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=mono:d=1",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=64x48:r=10:d=1",
            "-map",
            "0:a:0",
            "-map",
            "1:v:0",
            "-vf",
            "setpts='if(eq(N,0),0,PTS+N*N*0.02/TB)'",
            "-fps_mode",
            "vfr",
            "-video_track_timescale",
            "1000",
            "-c:a",
            "aac",
            "-c:v",
            "libx264",
            "-bf",
            "0",
            "-use_editlist",
            "0",
            "-pix_fmt",
            "yuv420p",
            str(multi_mp4),
        ]
    )
    probe_path, probe_digest = _run_ffprobe_json(multi_mp4, tmp_path / "probe.json")
    probe_data = json.loads(probe_path.read_text(encoding="utf-8"))
    assert probe_data["streams"][0]["codec_type"] == "audio"
    assert probe_data["streams"][1]["codec_type"] == "video"

    facts = gate3.container.parse_iso_bmff_timing(multi_mp4, selected_stream_index=1)
    pts = facts["pts_ticks"]
    assert facts["stream_index"] == 1
    assert facts["stream_count"] == 2

    # Valid selected_stream_index=1 with probe succeeds
    binding_v, digest_before = _make_binding(multi_mp4, selected_stream_index=1)
    clip = th.refine_clip_with_handles(
        binding_v,
        core_start_pts=pts[2],
        core_end_pts=pts[5],
        handle_start_pts=pts[1],
        handle_end_pts=pts[7],
        probe_artifact_path=probe_path,
        probe_digest=probe_digest,
        source_root=tmp_path,
    )
    assert clip.occurrence_binding.selected_stream_index == 1
    assert gate3.refinement.is_binding_eligible(clip.core_refinement_dict()) is True
    assert gate3.refinement.is_binding_eligible(clip.handle_refinement_dict()) is True

    # Missing probe refuses STREAM_IDENTITY_MISMATCH
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            binding_v,
            core_start_pts=pts[2],
            core_end_pts=pts[5],
        )

    # Selecting audio stream 0 refuses STREAM_IDENTITY_MISMATCH
    binding_a, _ = _make_binding(multi_mp4, selected_stream_index=0)
    with pytest.raises(th.TemporalHandleRefusal, match=rc.STREAM_IDENTITY_MISMATCH):
        th.refine_clip_with_handles(
            binding_a,
            core_start_pts=pts[2],
            core_end_pts=pts[5],
            probe_artifact_path=probe_path,
            probe_digest=probe_digest,
        )

    # UNESTABLISHED refuses CANDIDATE_STREAM_IDENTITY_UNESTABLISHED
    binding_u, _ = _make_binding(
        multi_mp4,
        selected_stream_index=None,
        stream_attribution_state="UNESTABLISHED",
    )
    with pytest.raises(th.TemporalHandleRefusal, match=rc.CANDIDATE_STREAM_IDENTITY_UNESTABLISHED):
        th.refine_clip_with_handles(
            binding_u,
            core_start_pts=pts[2],
            core_end_pts=pts[5],
            probe_artifact_path=probe_path,
            probe_digest=probe_digest,
        )

    assert hashlib.sha256(multi_mp4.read_bytes()).hexdigest() == digest_before


def test_real_ffmpeg_symlink_hardlink_and_immutability(tmp_path: Path) -> None:
    _require_ffmpeg_tools()
    media_dir = tmp_path / "media"
    media_dir.mkdir()
    vfr_mp4 = media_dir / "vfr_guard.mp4"
    _run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=64x48:r=10:d=1",
            "-vf",
            "setpts='if(eq(N,0),0,PTS+N*N*0.02/TB)'",
            "-fps_mode",
            "vfr",
            "-video_track_timescale",
            "1000",
            "-c:v",
            "libx264",
            "-bf",
            "0",
            "-use_editlist",
            "0",
            "-pix_fmt",
            "yuv420p",
            str(vfr_mp4),
        ]
    )
    facts = gate3.container.parse_iso_bmff_timing(vfr_mp4)
    pts = facts["pts_ticks"]
    digest = hashlib.sha256(vfr_mp4.read_bytes()).hexdigest()

    # Symlink container
    sym_mp4 = tmp_path / "sym_vfr.mp4"
    sym_mp4.symlink_to(vfr_mp4)
    binding_sym, _ = _make_binding(sym_mp4, selected_stream_index=0)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(binding_sym, core_start_pts=pts[2], core_end_pts=pts[4])

    # Symlink parent directory
    sym_dir = tmp_path / "sym_media_dir"
    sym_dir.symlink_to(media_dir)
    binding_sym_dir, _ = _make_binding(sym_dir / "vfr_guard.mp4", selected_stream_index=0)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_SYMLINK"):
        th.refine_clip_with_handles(binding_sym_dir, core_start_pts=pts[2], core_end_pts=pts[4])

    # Hardlink container
    hl_mp4 = media_dir / "hl_vfr.mp4"
    os.link(vfr_mp4, hl_mp4)
    binding_hl, _ = _make_binding(hl_mp4, selected_stream_index=0)
    with pytest.raises(th.TemporalHandleRefusal, match="SOURCE_HARDLINK"):
        th.refine_clip_with_handles(binding_hl, core_start_pts=pts[2], core_end_pts=pts[4])

    assert hashlib.sha256(vfr_mp4.read_bytes()).hexdigest() == digest
