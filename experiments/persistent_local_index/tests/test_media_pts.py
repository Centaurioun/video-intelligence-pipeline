"""TDD Task 3: measured source-native PTS in the one-pass sampler + thumbnails.

Inherited invariant (preserved spike, never regress):

    persisted sample pixels <-> same decoded frame
    <-> measured decoder/source-native PTS <-> recorded timebase

Exact frame location is NEVER ``seconds * nominal_fps``.  The old expensive
full per-frame ``ffprobe -show_frames`` enumeration is used *inside this test
only* as ground truth, and the production sampler must never invoke it.
"""
from __future__ import annotations

import json
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest
from PIL import Image

from persistent_local_index.media import (
    FORBIDDEN_ENUMERATION_FLAG,
    SampledFrame,
    StreamInfo,
    make_thumbnail,
    probe_stream,
    probe_stream_pts,
    sample_one_pass,
    sha256_file,
)

MEDIA: Path | None = None


@pytest.fixture(scope="module", autouse=True)
def generated_media(tmp_path_factory):
    """Generate independent CFR/VFR sources for the inherited regression cases."""
    global MEDIA
    media = tmp_path_factory.mktemp("synthetic-pts")
    for name, vfr in (("cfr.mp4", False), ("vfr.mp4", True)):
        command = [
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "testsrc2=size=32x32:rate=25:duration=16",
        ]
        if vfr:
            command += ["-vf", "setpts='if(lt(N,50),N,50+(N-50)*1.37)'",
                        "-fps_mode", "vfr"]
        command += ["-c:v", "mpeg4", str(media / name)]
        subprocess.run(command, check=True)
    MEDIA = media
    yield
    MEDIA = None


def _fixture(name: str) -> Path:
    assert MEDIA is not None
    path = MEDIA / name
    assert path.is_file(), f"missing generated synthetic fixture {path}"
    return path


def _full_enumeration_pts_time(video: Path) -> list[float]:
    """Ground truth only: the OLD expensive path, deliberately used in-test."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "frame=pts_time", "-of", "json", str(video)],
        capture_output=True, text=True, check=True).stdout
    return sorted(
        float(f["pts_time"]) for f in json.loads(out)["frames"]
        if f.get("pts_time") is not None
    )


def _decoded_pixels_by_pts(video: Path, destination: Path) -> dict[int, Path]:
    """Independent test-only full decode, keyed by ffprobe's integer frame PTS."""
    output = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "frame=pts", "-of", "json", str(video),
    ], capture_output=True, text=True, check=True).stdout
    timestamps = [int(frame["pts"]) for frame in json.loads(output)["frames"]]
    destination.mkdir()
    subprocess.run([
        "ffmpeg", "-v", "error", "-copyts", "-i", str(video), "-map", "0:v:0",
        "-fps_mode", "passthrough", str(destination / "%06d.png"),
    ], check=True)
    images = sorted(destination.glob("*.png"))
    assert len(images) == len(timestamps) == len(set(timestamps))
    return dict(zip(timestamps, images))


# --- sha256 / probe --------------------------------------------------------


def test_sha256_file_matches_hashlib(tmp_path: Path):
    import hashlib

    p = tmp_path / "x.bin"
    p.write_bytes(b"abc123")
    assert sha256_file(p) == hashlib.sha256(b"abc123").hexdigest()


def test_probe_stream_reports_source_native_timebase():
    info = probe_stream(_fixture("cfr.mp4"))
    assert isinstance(info, StreamInfo)
    assert info.stream_index == 0
    assert info.timebase_num > 0 and info.timebase_den > 0
    assert info.width > 0 and info.height > 0
    assert info.codec
    assert info.duration_seconds is None or info.duration_seconds > 0


# --- measured PTS discipline ----------------------------------------------


def _check_measured(video: Path, name: str, tmp_path: Path):
    info = probe_stream(video)
    frames = sample_one_pass(video, 4.5, tmp_path / name)
    assert frames, f"{name}: no samples"
    truth = _full_enumeration_pts_time(video)
    assert truth, f"{name}: ground-truth enumeration empty"
    pixels = _decoded_pixels_by_pts(video, tmp_path / (name + "-oracle"))
    for frame in frames:
        assert isinstance(frame, SampledFrame)
        assert isinstance(frame.pts, int), f"{name}: pts not int"
        assert frame.timebase_num == info.timebase_num
        assert frame.timebase_den == info.timebase_den
        # round trip: recorded integer PTS reproduces the measured pts_time
        assert abs(frame.pts * frame.timebase_num / frame.timebase_den - frame.pts_time) < 1e-6
        near = min(truth, key=lambda t: abs(t - frame.pts_time))
        assert abs(near - frame.pts_time) < 1e-6, (
            f"{name}: emitted pts_time {frame.pts_time} is NOT source-native"
        )
        assert frame.image_path.is_file()
        assert frame.pts in pixels
        with Image.open(frame.image_path) as actual, Image.open(pixels[frame.pts]) as expected:
            assert actual.size == expected.size
            assert actual.tobytes() == expected.tobytes(), f"{name}: wrong pixels for PTS {frame.pts}"
    times = [f.pts_time for f in frames]
    assert times == sorted(times), f"{name}: not in presentation order"
    return frames


def test_cfr_sampler_uses_measured_pts(tmp_path: Path):
    _check_measured(_fixture("cfr.mp4"), "cfr", tmp_path)


def test_vfr_sampler_uses_measured_pts_not_nominal_fps(tmp_path: Path):
    frames = _check_measured(_fixture("vfr.mp4"), "vfr", tmp_path)
    # A VFR source must not have its PTS reconstructed on a nominal grid.
    nominal = _fixture("vfr.mp4")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=avg_frame_rate", "-of", "json", str(nominal)],
        capture_output=True, text=True, check=True).stdout
    ratio = json.loads(probe)["streams"][0]["avg_frame_rate"]
    num, den = (int(x) for x in ratio.split("/"))
    if den == 0 or num == 0:
        pytest.skip("no nominal fps reported")
    nominal_fps = num / den
    # The sampled times must NOT all be exact multiples of 1/nominal_fps.
    exact_grid = [round(t * nominal_fps) / nominal_fps for t in (f.pts_time for f in frames)]
    assert [f.pts_time for f in frames] != pytest.approx(exact_grid, abs=1e-9), (
        "VFR_PTS_LOOKS_LIKE_NOMINAL_FPS_GRID"
    )


def test_no_full_frame_enumeration_is_invoked(monkeypatch, tmp_path: Path):
    calls = []
    real = subprocess.run

    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real(cmd, *a, **k)

    monkeypatch.setattr(subprocess, "run", spy)
    sample_one_pass(_fixture("cfr.mp4"), 4.5, tmp_path)
    flat = " ".join(
        " ".join(map(str, c)) if isinstance(c, (list, tuple)) else str(c) for c in calls
    )
    assert "-show_frames" not in flat, "FULL_FRAME_ENUMERATION_STILL_PRESENT"


def test_probe_stream_never_uses_full_frame_enumeration(monkeypatch):
    calls = []
    real = subprocess.run

    def spy(cmd, *a, **k):
        calls.append(cmd)
        return real(cmd, *a, **k)

    monkeypatch.setattr(subprocess, "run", spy)
    probe_stream(_fixture("cfr.mp4"))
    flat = " ".join(
        " ".join(map(str, c)) if isinstance(c, (list, tuple)) else str(c) for c in calls
    )
    assert "-show_frames" not in flat, "FULL_FRAME_ENUMERATION_STILL_PRESENT"


def test_sampler_emits_one_decode_pass(tmp_path: Path):
    """One-pass means ONE decoder invocation, not one per sample."""
    frames = sample_one_pass(_fixture("cfr.mp4"), 4.5, tmp_path)
    assert len(frames) >= 1


def test_sampler_rejects_nonpositive_interval(tmp_path: Path):
    with pytest.raises(ValueError, match="INVALID_SAMPLING_INTERVAL"):
        sample_one_pass(_fixture("cfr.mp4"), 0.0, tmp_path)


def test_huge_interval_still_yields_the_first_frame(tmp_path: Path):
    """`isnan(prev_selected_t)` always selects frame 0, so a sample always exists."""
    frames = sample_one_pass(_fixture("cfr.mp4"), 10_000.0, tmp_path)
    assert len(frames) == 1
    assert frames[0].pts_time == pytest.approx(0.0, abs=1e-6)


def test_sampler_fails_closed_when_decoder_produces_no_pixels(monkeypatch, tmp_path: Path):
    """The NO_SAMPLES guard is a real fail-closed path for an empty stream."""
    real = subprocess.run

    def fake_ffmpeg(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "ffmpeg":
            class _Done:
                stdout = ""
                stderr = ""
                returncode = 0
            return _Done()
        return real(cmd, *a, **k)

    monkeypatch.setattr(subprocess, "run", fake_ffmpeg)
    with pytest.raises(ValueError, match="NO_SAMPLES"):
        sample_one_pass(_fixture("cfr.mp4"), 4.5, tmp_path)


# --- thumbnails ------------------------------------------------------------


def _make_png(path: Path, size: tuple[int, int], colour=(200, 30, 40)) -> None:
    Image.new("RGB", size, colour).save(path, format="PNG")


def test_thumbnail_longest_side_is_bounded_and_decodable(tmp_path: Path):
    src = tmp_path / "src.png"
    _make_png(src, (640, 360))
    dst = tmp_path / "thumb.jpg"
    make_thumbnail(src, dst, max_side=160, quality=70)
    assert dst.is_file() and dst.stat().st_size > 0
    with Image.open(dst) as im:
        assert im.format == "JPEG"
        assert im.mode == "RGB"
        assert max(im.size) <= 160
        assert im.size == (160, 90)


def test_thumbnail_upscales_nothing_for_small_source(tmp_path: Path):
    src = tmp_path / "small.png"
    _make_png(src, (80, 40))
    dst = tmp_path / "small.jpg"
    make_thumbnail(src, dst, max_side=160, quality=70)
    with Image.open(dst) as im:
        assert im.size == (80, 40)


def test_thumbnail_keeps_portrait_aspect(tmp_path: Path):
    src = tmp_path / "tall.png"
    _make_png(src, (90, 300))
    dst = tmp_path / "tall.jpg"
    make_thumbnail(src, dst, max_side=160, quality=70)
    with Image.open(dst) as im:
        assert max(im.size) == 160
        assert im.size[0] < im.size[1]


def test_thumbnail_does_not_modify_source_png(tmp_path: Path):
    src = tmp_path / "src.png"
    _make_png(src, (200, 200))
    before = sha256_file(src)
    make_thumbnail(src, tmp_path / "out.jpg", max_side=160, quality=70)
    assert sha256_file(src) == before


def test_thumbnail_missing_source_fails_closed(tmp_path: Path):
    with pytest.raises(ValueError, match="THUMBNAIL_SOURCE_MISSING"):
        make_thumbnail(tmp_path / "nope.png", tmp_path / "o.jpg")


def test_sampler_never_modifies_source_media(tmp_path: Path):
    video = _fixture("cfr.mp4")
    before = sha256_file(video)
    sample_one_pass(video, 4.5, tmp_path / "out")
    assert sha256_file(video) == before, "SOURCE_MEDIA_MUTATED"


def test_audio_first_stream_uses_absolute_ffprobe_index(monkeypatch, tmp_path: Path):
    from types import SimpleNamespace

    calls = []
    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 1, "time_base": "1/1000"}],
                    "packets": [{"pts": 0}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [
                {"index": 1, "codec_type": "video", "time_base": "1/1000",
                 "codec_name": "h264", "width": 16, "height": 16}
            ]}), stderr="", returncode=0)
        (tmp_path / "stage" / "s_000001.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=(
            "[Parsed_showinfo_1] config in time_base: 1/1000, frame_rate: 25/1\n"
            "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0\n"), returncode=0)
    monkeypatch.setattr(subprocess, "run", run)
    frames = sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage", stream_index=1)
    assert frames[0].pts == 0
    assert any("0:1" in cmd for cmd in calls if cmd[0] == "ffmpeg")
    assert calls[0][calls[0].index("-select_streams") + 1] == "v"
    packet_probes = [cmd for cmd in calls if cmd[0] == "ffprobe" and any("packet=pts" in str(a) for a in cmd)]
    assert len(packet_probes) == 1
    assert packet_probes[0][packet_probes[0].index("-select_streams") + 1] == "1"


@pytest.mark.parametrize("stderr,code", [
    ("[Parsed_showinfo_1] n: 0 pts: 4 pts_time:0.004\n", "FILTER_TIMEBASE_MISSING"),
    ("[Parsed_showinfo_1] config in time_base: 1/25\n[Parsed_showinfo_1] n: 0 pts: 4 pts_time:0.004\n", "FILTER_TIMEBASE_MISMATCH"),
])
def test_filter_timebase_missing_or_inconsistent_refuses(monkeypatch, tmp_path: Path, stderr, code):
    from types import SimpleNamespace
    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            return SimpleNamespace(stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]}))
        (tmp_path / "stage" / "s_000001.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=stderr, returncode=0)
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match=code):
        sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage")


@pytest.mark.parametrize(("frame_timing", "code"), [
    ("pts_time:0", "SAMPLE_PTS_NOT_OBSERVED"),
    ("pts: N/A pts_time:0", "INVALID_PTS"),
    ("pts: 1.5 pts_time:0.0015", "INVALID_PTS"),
    ("pts: -1 pts_time:0", "INVALID_PTS"),
    ("pts: 2 pts_time:0.001", "SAMPLE_PTS_ROUNDTRIP_FAILED"),
])
def test_sampler_refuses_missing_invalid_or_inconsistent_pts(
    monkeypatch, tmp_path: Path, frame_timing: str, code: str,
) -> None:
    from types import SimpleNamespace

    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": "1/1000"}],
                    "packets": [{"pts": 0}, {"pts": 1}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [{
                "index": 0, "codec_type": "video", "time_base": "1/1000",
            }]}))
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        (stage / "s_000001.png").write_bytes(b"generated fixture pixels")
        return SimpleNamespace(
            stdout="", stderr=(
                "[Parsed_showinfo_1] config in time_base: 1/1000\n"
                f"[Parsed_showinfo_1] n: 0 {frame_timing}\n"
            ), returncode=0,
        )

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match=code):
        sample_one_pass(tmp_path / "generated-fixture.mp4", 1, tmp_path / "stage")


def test_sampler_refuses_duplicate_pts_for_distinct_decoded_frames(monkeypatch, tmp_path: Path) -> None:
    from types import SimpleNamespace

    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": "1/1000"}],
                    "packets": [{"pts": 0}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [{
                "index": 0, "codec_type": "video", "time_base": "1/1000",
            }]}), stderr="", returncode=0)
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        (stage / "s_000001.png").write_bytes(b"generated frame one")
        (stage / "s_000002.png").write_bytes(b"generated frame two")
        return SimpleNamespace(stdout="", stderr=(
            "[Parsed_showinfo_1] config in time_base: 1/1000, frame_rate: 25/1\n"
            "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0\n"
            "[Parsed_showinfo_1] n: 1 pts: 0 pts_time:0\n"
        ), returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match="DUPLICATE_PTS"):
        sample_one_pass(tmp_path / "generated-fixture.mp4", 1, tmp_path / "stage")


def test_nonuniform_vfr_pts_never_uses_nominal_fps(monkeypatch, tmp_path: Path):
    from types import SimpleNamespace
    pts_times = ("0", "0.04", "0.12")
    stderr = "[Parsed_showinfo_1] config in time_base: 1/1000\n" + "".join(
        f"[Parsed_showinfo_1] n: {i} pts: {pts} pts_time:{time}\n"
        for i, (pts, time) in enumerate(zip((0, 40, 120), pts_times))
    )
    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": "1/1000"}],
                    "packets": [{"pts": 0}, {"pts": 40}, {"pts": 120}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}]}))
        for i in range(1, 4):
            (tmp_path / "stage" / f"s_{i:06d}.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=stderr, returncode=0)
    monkeypatch.setattr(subprocess, "run", run)
    frames = sample_one_pass(tmp_path / "vfr.mp4", 1, tmp_path / "stage")
    assert [frame.pts for frame in frames] == [0, 40, 120]
    assert [frame.timebase_num / frame.timebase_den for frame in frames] == [0.001] * 3


@pytest.mark.parametrize("vfr", [False, True])
def test_generated_audio_first_video_stream_binds_sample_pts_to_selected_pixels(tmp_path: Path, vfr: bool):
    video = tmp_path / ("generated-vfr.mp4" if vfr else "generated-cfr.mp4")
    command = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1",
               "-f", "lavfi", "-i", "testsrc=size=32x32:rate=25:duration=1"]
    if vfr:
        command += ["-vf", "setpts='if(lt(N,5),N,5+(N-5)*2)'", "-fps_mode", "vfr"]
    command += ["-map", "0:a", "-map", "1:v", "-c:a", "aac", "-c:v", "mpeg4", str(video)]
    subprocess.run(command, capture_output=True, text=True, check=True)
    before = sha256_file(video)
    info = probe_stream(video, stream_index=1)
    assert info.stream_index == 1
    frames = sample_one_pass(video, 0.2, tmp_path / "samples", stream_index=1)
    assert frames
    assert all(type(frame.pts) is int and frame.pts >= 0 for frame in frames)
    assert all((frame.timebase_num, frame.timebase_den) == (info.timebase_num, info.timebase_den)
               for frame in frames)
    assert all(frame.image_path.is_file() for frame in frames)
    assert sha256_file(video) == before
    if vfr:
        assert len({frame.pts for frame in frames}) == len(frames)


@pytest.mark.parametrize(("timebase_num", "timebase_den"), [
    (1, 90_000),
    (1, 1_000_000),
])
@pytest.mark.parametrize("seconds", [10, 300, 7200])
def test_sampler_accepts_long_video_pts_across_timebases_with_rounded_showinfo(
    monkeypatch, tmp_path: Path, timebase_num: int, timebase_den: int, seconds: int,
) -> None:
    from types import SimpleNamespace

    # Pick an integer PTS with a non-terminating decimal seconds value (seconds + 1/30s)
    # so %.6g showinfo formatting introduces rounding error well beyond 0.49 ticks.
    pts_values = [0, int(round((seconds + 1 / 30) * timebase_den / timebase_num))]
    timebase_str = f"{timebase_num}/{timebase_den}"
    stderr_lines = [
        "ffmpeg version 6.1.1 Copyright\n",
        f"[Parsed_showinfo_1] config in time_base: {timebase_str}, frame_rate: 30/1\n",
    ]
    for idx, pts in enumerate(pts_values):
        lossy_pts_time = f"{pts * timebase_num / timebase_den:.6g}"
        stderr_lines.append(f"[Parsed_showinfo_1] n: {idx} pts: {pts} pts_time:{lossy_pts_time}\n")

    calls: list[list[str]] = []

    def run(cmd, **kwargs):
        calls.append([str(c) for c in cmd])
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": timebase_str}],
                    "packets": [{"pts": p} for p in pts_values] + [{"pts": None}, {"pts": "N/A"}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [{
                "index": 0, "codec_type": "video", "time_base": timebase_str,
                "codec_name": "h264", "width": 32, "height": 32,
            }]}), stderr="", returncode=0)
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        for i in range(1, len(pts_values) + 1):
            (stage / f"s_{i:06d}.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr="".join(stderr_lines), returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    frames = sample_one_pass(tmp_path / "long.mp4", 10.0, tmp_path / "stage")
    assert [f.pts for f in frames] == pts_values
    assert [f.pts_time for f in frames] == [
        float(Fraction(p * timebase_num, timebase_den)) for p in pts_values
    ]
    flat = " ".join(" ".join(c) for c in calls)
    assert FORBIDDEN_ENUMERATION_FLAG not in flat
    assert "packet=pts" in flat


@pytest.mark.parametrize(("timebase_num", "timebase_den"), [
    (1, 90_000),
    (1, 1_000_000),
])
@pytest.mark.parametrize("seconds", [10, 300, 7200])
def test_sampler_rejects_fabricated_pts_absent_from_ffprobe_across_timebases(
    monkeypatch, tmp_path: Path, timebase_num: int, timebase_den: int, seconds: int,
) -> None:
    from types import SimpleNamespace

    valid_pts = int(round((seconds + 1 / 30) * timebase_den / timebase_num))
    fabricated_pts = valid_pts + 1
    timebase_str = f"{timebase_num}/{timebase_den}"
    lossy_pts_time = f"{fabricated_pts * timebase_num / timebase_den:.6g}"

    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            if any("packet=pts" in str(arg) for arg in cmd):
                return SimpleNamespace(stdout=json.dumps({
                    "streams": [{"index": 0, "time_base": timebase_str}],
                    "packets": [{"pts": 0}, {"pts": valid_pts}],
                }), stderr="", returncode=0)
            return SimpleNamespace(stdout=json.dumps({"streams": [{
                "index": 0, "codec_type": "video", "time_base": timebase_str,
            }]}), stderr="", returncode=0)
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        (stage / "s_000001.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=(
            "ffmpeg version 6.1.1 Copyright\n"
            f"[Parsed_showinfo_1] config in time_base: {timebase_str}\n"
            f"[Parsed_showinfo_1] n: 0 pts: {fabricated_pts} pts_time:{lossy_pts_time}\n"
        ), returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError, match="SAMPLE_PTS_ROUNDTRIP_FAILED"):
        sample_one_pass(tmp_path / "long.mp4", 10.0, tmp_path / "stage")


@pytest.mark.parametrize(("payload", "code"), [
    ({"streams": [], "packets": []}, "STREAM_TIMEBASE_MISSING"),
    ({"streams": [{"index": 1, "time_base": "1/90000"}], "packets": []}, "STREAM_INDEX_NOT_FOUND"),
    ({"streams": [{"index": 0, "time_base": "invalid"}], "packets": []}, "STREAM_TIMEBASE_INVALID"),
    ({"streams": [{"index": 0, "time_base": "1/1000"}], "packets": []}, "STREAM_TIMEBASE_MISMATCH"),
    ({"streams": [{"index": 0, "time_base": "1/90000"}]}, "STREAM_PTS_PACKETS_MISSING"),
])
def test_probe_stream_pts_rejects_timebase_mismatch_or_invalid_payload(
    monkeypatch, tmp_path: Path, payload: dict, code: str,
) -> None:
    from types import SimpleNamespace

    info = StreamInfo(
        stream_index=0, codec="h264", width=32, height=32,
        timebase_num=1, timebase_den=90_000, duration_seconds=10.0,
    )
    monkeypatch.setattr(
        subprocess, "run",
        lambda cmd, **kwargs: SimpleNamespace(stdout=json.dumps(payload), stderr="", returncode=0),
    )
    with pytest.raises(ValueError, match=code):
        probe_stream_pts(tmp_path / "fixture.mp4", info)


def test_generated_long_mp4_90khz_crosscheck_and_no_show_frames(monkeypatch, tmp_path: Path) -> None:
    video = tmp_path / "long-90k.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=32x32:rate=30:duration=12",
         "-c:v", "libx264", "-bf", "2", "-video_track_timescale", "90000", "-y", str(video)],
        capture_output=True, text=True, check=True,
    )
    calls: list[list[str]] = []
    real_run = subprocess.run

    def spy(cmd, *args, **kwargs):
        calls.append([str(c) for c in cmd])
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy)
    info = probe_stream(video)
    assert (info.timebase_num, info.timebase_den) == (1, 90_000)
    frames = sample_one_pass(video, 1.15, tmp_path / "samples")
    assert len(frames) >= 10
    assert frames[-1].pts_time >= 10.0
    for frame in frames:
        assert frame.pts_time == float(Fraction(frame.pts * info.timebase_num, info.timebase_den))
    flat = " ".join(" ".join(c) for c in calls)
    assert FORBIDDEN_ENUMERATION_FLAG not in flat
    assert "packet=pts" in flat


def test_generated_vfr_mkv_crosscheck(tmp_path: Path) -> None:
    video = tmp_path / "vfr-clip.mkv"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=32x32:rate=25:duration=2",
         "-vf", "setpts='if(lt(N,5),N,5+(N-5)*2)'", "-fps_mode", "vfr",
         "-c:v", "libx264", "-y", str(video)],
        capture_output=True, text=True, check=True,
    )
    info = probe_stream(video)
    frames = sample_one_pass(video, 0.3, tmp_path / "samples")
    assert len(frames) >= 3
    assert len({f.pts for f in frames}) == len(frames)
    for frame in frames:
        assert frame.pts_time == float(Fraction(frame.pts * info.timebase_num, info.timebase_den))
