from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from vip_fvs.media_source_overview import choose_source_pts


def _run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def test_generated_vfr_source_digest_and_native_pts_are_preserved(tmp_path: Path) -> None:
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        pytest.skip("ffmpeg/ffprobe not available; generated source overview needs both")

    frames = []
    for index, color in enumerate(("red", "green", "blue", "yellow")):
        frame = tmp_path / f"frame-{index}.png"
        _run(ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=32x24:d=0.04",
             "-frames:v", "1", str(frame))
        frames.append(frame)
    concat = tmp_path / "frames.txt"
    durations = ("0.04", "0.12", "0.20", "0.08")
    concat.write_text("".join(f"file '{frame}'\nduration {duration}\n" for frame, duration in zip(frames, durations))
                      + f"file '{frames[-1]}'\n", encoding="utf-8")
    source = tmp_path / "generated-vfr.mkv"
    _run(ffmpeg, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-fps_mode", "vfr", "-c:v", "ffv1", str(source))

    digest_before = hashlib.sha256(source.read_bytes()).hexdigest()
    probe = json.loads(_run(ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams",
                            "-show_frames", "-show_entries", "stream=index,time_base:frame=pts",
                            "-of", "json", str(source)))
    frames_json = probe["frames"]
    pts = tuple(int(frame["pts"]) for frame in frames_json)
    stream = probe["streams"][0]
    numerator, denominator = map(int, stream["time_base"].split("/"))
    assert numerator > 0 and denominator > 0
    assert len(set(pts)) >= 3
    selected = choose_source_pts(pts, start_pts=min(pts), end_pts_exclusive=max(pts) + 1, count=6)
    assert selected and selected == tuple(sorted(set(selected)))

    probe_again = json.loads(_run(ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams",
                                  "-show_frames", "-show_entries", "stream=index,time_base:frame=pts",
                                  "-of", "json", str(source)))
    assert tuple(int(frame["pts"]) for frame in probe_again["frames"]) == pts
    assert probe_again["streams"][0]["time_base"] == stream["time_base"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest_before
