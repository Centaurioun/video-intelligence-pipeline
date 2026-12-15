from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from fractions import Fraction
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
    receipt_path = tmp_path / "ffprobe-producer-receipt.json"
    receipt_raw = _run(ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams",
                       "-show_frames", "-show_entries",
                       "stream=index,time_base:frame=pts,best_effort_timestamp,pkt_duration",
                       "-of", "json", str(source))
    receipt_path.write_text(receipt_raw, encoding="utf-8")
    probe = json.loads(receipt_path.read_text(encoding="utf-8"))
    frames_json = probe["frames"]
    pts = tuple(int(frame["pts"]) for frame in frames_json)
    stream = probe["streams"][0]
    numerator, denominator = map(int, stream["time_base"].split("/"))
    assert numerator > 0 and denominator > 0
    assert len(set(pts)) >= 3
    presentation_times = tuple(Fraction(value * numerator, denominator) for value in pts)
    intervals = tuple(right - left for left, right in zip(presentation_times, presentation_times[1:]))
    assert len(set(intervals)) > 1, f"generated producer receipt is not measurably VFR: {intervals}"
    start_pts, end_pts_exclusive = min(pts), max(pts) + 1
    selected = choose_source_pts(pts, start_pts=start_pts, end_pts_exclusive=end_pts_exclusive, count=6)
    assert selected and selected == tuple(sorted(set(selected)))
    targets = tuple(Fraction(start_pts * 5 + index * (end_pts_exclusive - start_pts), 5)
                    for index in range(6))
    expected_pts = tuple(sorted({min(pts, key=lambda value: (abs(Fraction(value) - target), value))
                                 for target in targets}))
    assert selected == expected_pts
    receipt_selected = tuple((int(frame["pts"]), stream["time_base"])
                              for frame in probe["frames"] if int(frame["pts"]) in set(selected))
    assert receipt_selected == tuple((value, stream["time_base"]) for value in expected_pts)

    probe_again = json.loads(_run(ffprobe, "-v", "error", "-select_streams", "v:0", "-show_streams",
                                  "-show_frames", "-show_entries",
                                  "stream=index,time_base:frame=pts,best_effort_timestamp,pkt_duration",
                                  "-of", "json", str(source)))
    assert tuple(int(frame["pts"]) for frame in probe_again["frames"]) == pts
    assert probe_again["streams"][0]["time_base"] == stream["time_base"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest_before
