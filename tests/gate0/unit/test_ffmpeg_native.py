import json
import os
import stat
from pathlib import Path

import pytest
from types import SimpleNamespace

from gate0.adapters.ffmpeg_native import (
    FFmpegNativeError,
    FFmpegToolIdentity,
    build_ffprobe_argv,
    frames_from_ffprobe_json,
    observe_ffmpeg_tools,
    parse_time_base,
)
from gate0.inventory import RevisionRef


def _exe(path: Path, version: str = "ffmpeg version test") -> Path:
    path.write_text(f"#!/bin/sh\nprintf '%s\\n' '{version}'\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def test_tool_identity_is_absolute_digest_and_version_bound(tmp_path):
    ffmpeg = _exe(tmp_path / "ffmpeg")
    ffprobe = _exe(tmp_path / "ffprobe", "ffprobe version test")
    identity = observe_ffmpeg_tools(ffmpeg, ffprobe)
    assert identity.ffmpeg_path == str(ffmpeg.resolve())
    assert identity.ffprobe_path == str(ffprobe.resolve())
    assert identity.ffmpeg_version_line == "ffmpeg version test"
    assert len(identity.ffmpeg_digest) == 64
    assert identity.ffprobe_version_line == "ffprobe version test"
    assert identity.ffmpeg_architecture == "NOT_OBSERVED"
    assert identity.ffprobe_architecture == "NOT_OBSERVED"


def test_tool_architecture_is_measured_per_executable_not_host(monkeypatch, tmp_path):
    ffmpeg = _exe(tmp_path / "ffmpeg")
    ffprobe = _exe(tmp_path / "ffprobe")

    def run(argv, **kwargs):
        if Path(argv[0]).name == "file":
            arch = "arm64" if argv[-1] == str(ffmpeg) else "x86_64"
            return SimpleNamespace(returncode=0, stdout=f"{argv[-1]}: Mach-O 64-bit executable {arch}\n", stderr="")
        version = "ffmpeg version test" if argv[0] == str(ffmpeg) else "ffprobe version test"
        return SimpleNamespace(returncode=0, stdout=version + "\n", stderr="")

    monkeypatch.setattr("gate0.adapters.ffmpeg_native.subprocess.run", run)
    identity = observe_ffmpeg_tools(ffmpeg, ffprobe)
    assert identity.ffmpeg_architecture == "arm64"
    assert identity.ffprobe_architecture == "x86_64"


@pytest.mark.parametrize("which", ["ffmpeg", "ffprobe"])
def test_tool_identity_fails_closed_for_missing_or_non_executable(tmp_path, which):
    ffmpeg = _exe(tmp_path / "ffmpeg")
    ffprobe = _exe(tmp_path / "ffprobe")
    target = ffmpeg if which == "ffmpeg" else ffprobe
    target.unlink()
    with pytest.raises(FFmpegNativeError, match="TOOL_MISSING"):
        observe_ffmpeg_tools(ffmpeg, ffprobe)

    target = _exe(tmp_path / which)
    target.chmod(stat.S_IRUSR | stat.S_IWUSR)
    with pytest.raises(FFmpegNativeError, match="TOOL_NOT_EXECUTABLE"):
        observe_ffmpeg_tools(ffmpeg, ffprobe)


def test_parse_time_base_requires_positive_rational():
    assert parse_time_base("1001/30000") == (1001, 30000)
    with pytest.raises(FFmpegNativeError, match="INVALID_TIME_BASE"):
        parse_time_base("0/25")
    with pytest.raises(FFmpegNativeError, match="INVALID_TIME_BASE"):
        parse_time_base("25")


def test_frames_preserve_absolute_stream_and_source_pts():
    payload = {
        "streams": [{"index": 3, "codec_type": "video", "time_base": "1001/30000"}],
        "frames": [
            {"stream_index": 3, "best_effort_timestamp": 100, "pkt_dts": 90, "pict_type": "I"},
            {"stream_index": 3, "best_effort_timestamp": 15100, "pkt_dts": 15000, "pict_type": "P"},
        ],
    }
    frames = frames_from_ffprobe_json(payload, 3)
    assert [f.raw_pts_ticks for f in frames] == [100, 15100]
    assert [(f.time_base_num, f.time_base_den) for f in frames] == [(1001, 30000)] * 2
    assert [f.frame_index for f in frames] == [0, 1]
    assert [f.selected_frame_id for f in frames] == ["stream3_pts100", "stream3_pts15100"]


def test_frames_reject_missing_or_ambiguous_presentation_evidence():
    stream = {"index": 0, "codec_type": "video", "time_base": "1/25"}
    with pytest.raises(FFmpegNativeError, match="MISSING_PTS_EVIDENCE"):
        frames_from_ffprobe_json({"streams": [stream], "frames": [{"stream_index": 0}]}, 0)
    with pytest.raises(FFmpegNativeError, match="AMBIGUOUS_PTS_EVIDENCE"):
        frames_from_ffprobe_json({"streams": [stream], "frames": [{"stream_index": 0, "best_effort_timestamp": 1, "pts": 2}]}, 0)


def test_probe_argv_uses_absolute_numeric_stream_index_not_v_selector():
    source = RevisionRef("r", "c", "/tmp/synthetic.mp4", 7, "config")
    argv = build_ffprobe_argv(Path("/opt/homebrew/bin/ffprobe"), source)
    assert argv[argv.index("-select_streams") + 1] == "7"
    assert "v:7" not in argv
    assert argv[-1] == source.locator
