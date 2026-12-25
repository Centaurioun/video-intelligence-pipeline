"""Independent regression cases for FFmpeg timestamp text consistency."""
import json
import subprocess
from types import SimpleNamespace

import pytest

from persistent_local_index.media import sample_one_pass


@pytest.mark.parametrize("case", [
    (900000, 90000, "10", True),
    (900000, 90000, "1e1", True),
    (900000, 90000, "10.000004", False),
    (648000400, 90000, "7200.004444", True),
    (648000400, 90000, "7200.004450", False),
    (9999995, 1000000, "9.999995", True),
    (9999995, 1000000, "10", False),
    (10000050, 1000000, "10.00005", True),
    (1, 90000, "0.0000111111", True),
    (1, 1000000, "0.000001", True),
    (0, 90000, "0", True),
    (0, 90000, "0.000001", False),
])
def test_formatted_timestamp_is_consistency_evidence(monkeypatch, tmp_path, case):
    pts, den, text, accepted = case
    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": f"1/{den}"}],
                    "packets": [{"pts": pts}],
                }))
            return SimpleNamespace(stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": f"1/{den}"}]}))
        stage = tmp_path / "stage"
        (stage / "s_000001.png").write_bytes(b"synthetic")
        return SimpleNamespace(stderr=f"[showinfo] config in time_base: 1/{den}\n[showinfo] n: 0 pts: {pts} pts_time:{text}\n")
    monkeypatch.setattr(subprocess, "run", run)
    if accepted:
        frame, = sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage")
        assert (frame.pts, frame.timebase_num, frame.timebase_den) == (pts, 1, den)
        assert frame.pts_time == pts / den
    else:
        with pytest.raises(ValueError, match="SAMPLE_PTS_ROUNDTRIP_FAILED"):
            sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage")


def test_legacy_ffmpeg_banner_selects_legacy_format(monkeypatch, tmp_path):
    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": "1/90000"}],
                    "packets": [{"pts": 648000400}],
                }))
            return SimpleNamespace(stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/90000"}]}))
        (tmp_path / "stage" / "s_000001.png").write_bytes(b"synthetic")
        return SimpleNamespace(stderr="ffmpeg version 6.1.1 Copyright\n[showinfo] config in time_base: 1/90000\n[showinfo] n: 0 pts: 648000400 pts_time:7200\n")
    monkeypatch.setattr(subprocess, "run", run)
    frame, = sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage")
    assert frame.pts == 648000400
    assert frame.pts_time == 648000400 / 90000


def test_nonzero_source_origin_is_preserved(tmp_path):
    source = tmp_path / "offset.nut"
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
        "testsrc2=size=32x32:rate=25:duration=1", "-vf", "setpts=PTS+5/TB",
        "-c:v", "mpeg4", "-f", "nut", str(source),
    ], check=True)
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=start_pts,time_base", "-of", "json", str(source),
    ], check=True, capture_output=True, text=True)
    stream = json.loads(probe.stdout)["streams"][0]
    frames = sample_one_pass(source, 0.2, tmp_path / "stage")
    assert stream["start_pts"] > 0
    assert frames[0].pts == stream["start_pts"]
    assert f"{frames[0].timebase_num}/{frames[0].timebase_den}" == stream["time_base"]
    # The former invocation normalized the origin. Selection should retain
    # the same decoded pixels and relative spacing with -copyts.
    import re
    from PIL import Image
    old_stage = tmp_path / "normalized"
    old_stage.mkdir()
    old = subprocess.run([
        "ffmpeg", "-v", "info", "-i", str(source), "-map", "0:0", "-vf",
        "select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,0.2)',showinfo",
        "-fps_mode", "passthrough", "-y", str(old_stage / "s_%06d.png"),
    ], check=True, capture_output=True, text=True)
    normalized_pts = [int(p) for p in re.findall(r"n:\s*\d+\s+pts:\s*(\d+)\s+pts_time:", old.stderr)]
    old_images = sorted(old_stage.glob("s_*.png"))
    assert len(old_images) == len(frames) == len(normalized_pts)
    assert [f.pts - stream["start_pts"] for f in frames] == normalized_pts
    for old_path, frame in zip(old_images, frames):
        with Image.open(old_path) as before, Image.open(frame.image_path) as after:
            assert before.tobytes() == after.tobytes()


@pytest.mark.parametrize(("timebase", "expression"), [
    ("1/90000", "648000400+N*13"),
    ("1/1000000", "9999995+N*5"),
    ("1001/30000", "215784+N"),
    ("1/1000000000", "1234567+N"),
])
def test_real_ffmpeg_showinfo_format(timebase, expression):
    import re
    from fractions import Fraction
    from persistent_local_index.media import _matches_showinfo_time

    result = subprocess.run([
        "ffmpeg", "-v", "info", "-f", "lavfi", "-i",
        "testsrc2=size=16x16:rate=1:duration=3", "-vf",
        f"settb={timebase},setpts={expression},showinfo",
        "-frames:v", "3", "-f", "null", "-",
    ], check=True, capture_output=True, text=True)
    matches = re.findall(r"n:\s*\d+\s+pts:\s*(-?\d+)\s+pts_time:([^\s]+)", result.stderr)
    assert len(matches) == 3
    num, den = map(int, timebase.split("/"))
    version = re.search(r"(?m)^ffmpeg version (?:n)?(\d+)(?:[.\s-]|$)", result.stderr)
    legacy = bool(version and int(version.group(1)) <= 6)
    for pts, text in matches:
        assert _matches_showinfo_time(Fraction(text), int(pts), num, den, legacy_format=legacy)
        assert not _matches_showinfo_time(Fraction(text) + 1, int(pts), num, den, legacy_format=legacy)


def test_formatted_text_does_not_establish_exact_frame_identity():
    from fractions import Fraction
    from persistent_local_index.media import _matches_showinfo_time

    # Legacy FFmpeg prints both neighboring native timestamps as 7200.
    assert _matches_showinfo_time(Fraction(7200), 648000400, 1, 90000, legacy_format=True)
    assert _matches_showinfo_time(Fraction(7200), 648000401, 1, 90000, legacy_format=True)
    assert not _matches_showinfo_time(Fraction("7200.01"), 648000400, 1, 90000, legacy_format=True)


@pytest.mark.parametrize("banner", ["ffmpeg version N-123456-gabcdef", "ffmpeg version 10.0"])
def test_unknown_ffmpeg_version_fails_closed(monkeypatch, tmp_path, banner):
    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            return SimpleNamespace(stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]}))
        (tmp_path / "stage" / "s_000001.png").write_bytes(b"synthetic")
        return SimpleNamespace(stderr=f"{banner}\n[showinfo] config in time_base: 1/1000\n[showinfo] n: 0 pts: 0 pts_time:0\n")
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match="UNSUPPORTED_FFMPEG_VERSION"):
        sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage")
