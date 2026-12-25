"""Real-FFmpeg visual oracle qualification tests for preview_frame_extractor."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from vip_fvs.preview_frame_extractor import (
    ExtractionLimits,
    ExtractionOptions,
    ExtractionRequest,
    extract_attributed_frame,
)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _preview_ffmpeg_oracles import (
    DISTINCT_COLORS,
    assert_rgb_close,
    build_independent_oracle,
    expected_first_frame,
    inject_empty_dwell_elst,
    make_distinct_color_segments,
    make_negative_origin_mkv,
    make_vfr_lossless_mkv,
    patch_mp4_moov_elst,
    patch_mp4_moov_raw_edts,
    png_mean_rgb,
    sha256_file,
)


def _require_tools() -> tuple[str, str]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("ffmpeg/ffprobe not available")
    return ffmpeg, ffprobe


def _assert_matches_oracle(
    oracle,
    bounds: tuple[int, int],
    stage_dir: Path,
    options: ExtractionOptions,
) -> None:
    start_pts, end_pts_exclusive = bounds
    req = ExtractionRequest(
        source_path=oracle.path,
        expected_sha256=oracle.sha256,
        stream_index=oracle.stream_index,
        start_pts=start_pts,
        end_pts_exclusive=end_pts_exclusive,
        timebase_num=oracle.timebase_num,
        timebase_den=oracle.timebase_den,
    )
    res = extract_attributed_frame(req, stage_dir=stage_dir, options=options)
    expected = expected_first_frame(oracle, start_pts, end_pts_exclusive)
    if expected is None:
        assert not res.ok and res.refusal_code == "NO_FRAME_IN_WINDOW"
        return
    assert res.ok, f"expected ok, got refusal={res.refusal_code} detail={res.detail}"
    assert res.pts == expected.pts
    assert res.timebase_num == oracle.timebase_num
    assert res.timebase_den == oracle.timebase_den
    assert res.stream_index == oracle.stream_index
    assert res.width == oracle.width and res.height == oracle.height
    assert res.png_bytes is not None
    assert_rgb_close(png_mean_rgb(res.png_bytes), expected.mean_rgb)


def test_cfr_distinct_color_frames_match_independent_oracle(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    pngs = make_distinct_color_segments(tmp_path, DISTINCT_COLORS[:5])
    clip = tmp_path / "cfr.mkv"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-framerate", "5", "-i", str(tmp_path / "frame_%02d.png"),
            "-c:v", "ffv1", "-pix_fmt", "rgb24", str(clip),
        ],
        check=True,
        timeout=30,
    )
    assert len(pngs) == 5
    oracle = build_independent_oracle(ffmpeg, ffprobe, clip, stream_index=0)
    assert len(oracle.frames) == 5
    stage = tmp_path / "stage"
    for idx in (0, 2, 4):
        f_pts = oracle.frames[idx].pts
        _assert_matches_oracle(oracle, (f_pts, f_pts + 150), stage, opts)
    _assert_matches_oracle(oracle, (oracle.frames[0].pts + 1, oracle.frames[1].pts), stage, opts)


def test_vfr_lossless_and_nonzero_start_vfr_match_independent_oracle(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    vfr_mkv = make_vfr_lossless_mkv(
        ffmpeg, tmp_path / "vfr_work",
        tmp_path / "vfr_lossless.mkv",
        (1500, 1700, 2300, 2600, 3200),
    )
    oracle = build_independent_oracle(ffmpeg, ffprobe, vfr_mkv, stream_index=0)
    assert [f.pts for f in oracle.frames[:5]] == [1500, 1700, 2300, 2600, 3200]
    stage = tmp_path / "stage"
    for bounds in ((1500, 1700), (1501, 2300), (2000, 2600), (2600, 3500), (1501, 1700)):
        _assert_matches_oracle(oracle, bounds, stage, opts)

    # Repro of the exact macOS failing nonzero-start VFR MP4 (1/10240)
    nonzero_mp4 = tmp_path / "nonzero_vfr.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "testsrc2=s=64x64:d=3:r=5",
            "-vf", "setpts='if(eq(N,0),0,if(eq(N,1),0.3/TB,if(eq(N,2),1.1/TB,PTS)))'",
            "-fps_mode", "vfr", "-output_ts_offset", "1.5",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p", str(nonzero_mp4),
        ],
        check=True,
        timeout=30,
    )
    mp4_oracle = build_independent_oracle(ffmpeg, ffprobe, nonzero_mp4, stream_index=0)
    assert mp4_oracle.frames[0].pts > 0
    _assert_matches_oracle(
        mp4_oracle, (mp4_oracle.frames[0].pts, mp4_oracle.frames[0].pts + 32768), stage, opts,
    )
    _assert_matches_oracle(mp4_oracle, (0, mp4_oracle.frames[0].pts), stage, opts)


def test_bframe_h264_fractional_timebase_matches_independent_oracle(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    bfr_mp4 = tmp_path / "bframes_30000.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "testsrc2=s=64x48:d=2:r=30000/1001",
            "-c:v", "libx264", "-bf", "3", "-g", "15",
            "-video_track_timescale", "30000",
            "-pix_fmt", "yuv420p", str(bfr_mp4),
        ],
        check=True,
        timeout=30,
    )
    oracle = build_independent_oracle(ffmpeg, ffprobe, bfr_mp4, stream_index=0)
    assert oracle.timebase_num == 1 and oracle.timebase_den == 30000
    stage = tmp_path / "stage"
    for idx in (0, 3, 10, 25):
        f_pts = oracle.frames[idx].pts
        _assert_matches_oracle(oracle, (f_pts, f_pts + 5000), stage, opts)


def test_negative_origin_mkv_matches_independent_oracle(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    neg_mkv = make_negative_origin_mkv(ffmpeg, tmp_path / "neg_frames", tmp_path / "negative_origin.mkv")
    oracle = build_independent_oracle(ffmpeg, ffprobe, neg_mkv, stream_index=0)
    assert [f.pts for f in oracle.frames] == [-500, -300, -100, 100, 300]
    stage = tmp_path / "stage"
    for bounds in ((-500, -200), (-400, 0), (-100, 200), (0, 300), (-900, -500)):
        _assert_matches_oracle(oracle, bounds, stage, opts)


def test_multistream_with_audio_offset_selects_exact_stream_and_refuses_audio(
    tmp_path: Path,
) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    multi = tmp_path / "multistream.mkv"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
            "-itsoffset", "0.2", "-f", "lavfi", "-i", "color=c=red:s=64x48:d=1:r=5",
            "-itsoffset", "0.5", "-f", "lavfi", "-i", "color=c=blue:s=64x48:d=1:r=5",
            "-map", "0:a", "-map", "1:v", "-map", "2:v",
            "-c:a", "pcm_s16le", "-c:v", "ffv1", "-pix_fmt", "rgb24",
            str(multi),
        ],
        check=True,
        timeout=30,
    )
    oracle_v1 = build_independent_oracle(ffmpeg, ffprobe, multi, stream_index=1)
    oracle_v2 = build_independent_oracle(ffmpeg, ffprobe, multi, stream_index=2)
    stage = tmp_path / "stage"
    _assert_matches_oracle(
        oracle_v1, (oracle_v1.frames[0].pts, oracle_v1.frames[0].pts + 500), stage, opts,
    )
    _assert_matches_oracle(
        oracle_v2, (oracle_v2.frames[0].pts, oracle_v2.frames[0].pts + 500), stage, opts,
    )
    audio_req = ExtractionRequest(
        source_path=multi,
        expected_sha256=oracle_v1.sha256,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=1000,
        timebase_num=1,
        timebase_den=1000,
    )
    audio_res = extract_attributed_frame(audio_req, stage_dir=stage, options=opts)
    assert not audio_res.ok and audio_res.refusal_code == "STREAM_TYPE_OR_INDEX_MISMATCH"


def test_refusals_for_edit_list_mismatched_metadata_dimensions_and_immutability(
    tmp_path: Path,
) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    clip = tmp_path / "base.mp4"
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=green:s=128x96:d=1:r=5",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p", str(clip),
        ],
        check=True,
        timeout=30,
    )
    before_sha = sha256_file(clip)
    before_mtime = clip.stat().st_mtime_ns
    oracle = build_independent_oracle(ffmpeg, ffprobe, clip, stream_index=0)
    stage = tmp_path / "stage"

    # Mismatched timebase
    bad_tb = extract_attributed_frame(
        ExtractionRequest(clip, before_sha, 0, 0, 100000, 1, 999999),
        stage_dir=stage, options=opts,
    )
    assert not bad_tb.ok and bad_tb.refusal_code == "TIMEBASE_MISMATCH"

    # Missing stream index
    bad_stream = extract_attributed_frame(
        ExtractionRequest(clip, before_sha, 9, 0, 100000, oracle.timebase_num, oracle.timebase_den),
        stage_dir=stage, options=opts,
    )
    assert not bad_stream.ok and bad_stream.refusal_code == "STREAM_NOT_FOUND"

    # Decoded pixel limit enforced before/during decode
    too_big = extract_attributed_frame(
        ExtractionRequest(clip, before_sha, 0, 0, 100000, oracle.timebase_num, oracle.timebase_den),
        stage_dir=stage,
        options=ExtractionOptions(limits=ExtractionLimits(max_decoded_pixels=4096), ffmpeg=ffmpeg, ffprobe=ffprobe),
    )
    assert not too_big.ok and too_big.refusal_code == "DECODED_PIXELS_EXCEEDED"

    # Unsupported empty-dwell edit list refused fail-closed
    elst_clip = inject_empty_dwell_elst(clip, tmp_path / "elst_dwell.mp4")
    elst_res = extract_attributed_frame(
        ExtractionRequest(elst_clip, sha256_file(elst_clip), 0, 0, 100000, oracle.timebase_num, oracle.timebase_den),
        stage_dir=stage, options=opts,
    )
    assert not elst_res.ok and elst_res.refusal_code == "UNSUPPORTED_EDIT_LIST"

    # Source bytes and mtime remain strictly unmodified
    assert sha256_file(clip) == before_sha
    assert clip.stat().st_mtime_ns == before_mtime


def _make_base_mp4(ffmpeg: str, path: Path) -> Path:
    subprocess.run(
        [
            ffmpeg, "-v", "error", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=64x48:d=1:r=5",
            "-c:v", "mpeg4", "-pix_fmt", "yuv420p", str(path),
        ],
        check=True,
        timeout=30,
    )
    return path


def test_non_ftyp_rate2_elst_variant_refused_in_extraction(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    clip = _make_base_mp4(ffmpeg, tmp_path / "rate_base.mp4")
    oracle = build_independent_oracle(ffmpeg, ffprobe, clip, stream_index=0)
    stage = tmp_path / "stage"

    rate2 = patch_mp4_moov_elst(clip, tmp_path / "rate2_ftyp.mp4", [(1000, 0, 2, 0)])
    r_ftyp = extract_attributed_frame(
        ExtractionRequest(rate2, sha256_file(rate2), 0, 0, 100000, oracle.timebase_num, oracle.timebase_den),
        stage_dir=stage, options=opts,
    )
    assert not r_ftyp.ok and r_ftyp.refusal_code == "UNSUPPORTED_EDIT_LIST"

    raw_free = bytearray(rate2.read_bytes())
    assert raw_free[4:8] == b"ftyp"
    raw_free[4:8] = b"free"
    free_clip = tmp_path / "rate2_free.bin"
    free_clip.write_bytes(bytes(raw_free))
    r_free = extract_attributed_frame(
        ExtractionRequest(free_clip, sha256_file(free_clip), 0, 0, 100000, oracle.timebase_num, oracle.timebase_den),
        stage_dir=stage, options=opts,
    )
    assert not r_free.ok and r_free.refusal_code == "UNSUPPORTED_EDIT_LIST"


def test_malformed_truncated_and_nested_box_variants_refused_in_extraction(tmp_path: Path) -> None:
    ffmpeg, ffprobe = _require_tools()
    opts = ExtractionOptions(ffmpeg=ffmpeg, ffprobe=ffprobe)
    clip = _make_base_mp4(ffmpeg, tmp_path / "box_base.mp4")
    oracle = build_independent_oracle(ffmpeg, ffprobe, clip, stream_index=0)
    stage = tmp_path / "stage"

    trailing = tmp_path / "trailing_frag.mp4"
    trailing.write_bytes(clip.read_bytes() + b"\x00\x01\x02")
    trunc_top = tmp_path / "truncated_top.mp4"
    trunc_top.write_bytes(clip.read_bytes() + b"\x00\x00\x00\x40free\x00\x00")
    nested_frag = patch_mp4_moov_raw_edts(clip, tmp_path / "nested_frag.mp4", b"\x01\x02\x03")
    nested_trunc = patch_mp4_moov_raw_edts(clip, tmp_path / "nested_trunc.mp4", b"\x00\x00\x00\x20elst\x00\x00")

    for bad_clip in (trailing, trunc_top, nested_frag, nested_trunc):
        res = extract_attributed_frame(
            ExtractionRequest(bad_clip, sha256_file(bad_clip), 0, 0, 100000, oracle.timebase_num, oracle.timebase_den),
            stage_dir=stage, options=opts,
        )
        assert not res.ok and res.refusal_code == "MALFORMED_CONTAINER_BOX"
