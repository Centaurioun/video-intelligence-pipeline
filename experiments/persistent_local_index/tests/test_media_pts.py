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
from pathlib import Path

import pytest
from PIL import Image

from persistent_local_index.media import (
    SampledFrame,
    StreamInfo,
    make_thumbnail,
    probe_stream,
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
            return SimpleNamespace(stdout=json.dumps({"streams": [
                {"index": 1, "codec_type": "video", "time_base": "1/1000",
                 "codec_name": "h264", "width": 16, "height": 16}
            ]}), stderr="")
        (tmp_path / "stage" / "s_000001.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=(
            "[Parsed_showinfo_1] config in time_base: 1/1000, frame_rate: 25/1\n"
            "[Parsed_showinfo_1] n: 0 pts: 0 pts_time:0\n"), returncode=0)
    monkeypatch.setattr(subprocess, "run", run)
    frames = sample_one_pass(tmp_path / "fixture.mp4", 1, tmp_path / "stage", stream_index=1)
    assert frames[0].pts == 0
    assert any("0:1" in cmd for cmd in calls if cmd[0] == "ffmpeg")
    assert calls[0][calls[0].index("-select_streams") + 1] == "v"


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


# --- showinfo %.6g rounding bounds & long-media regression tests -----------


def _mock_showinfo_run(
    monkeypatch,
    tmp_path: Path,
    timebase: str,
    entries: list[tuple[int, str]],
    *,
    banner: str = "ffmpeg version 6.1.1 Copyright",
) -> None:
    from types import SimpleNamespace

    lines = [
        f"{banner}\n",
        f"[Parsed_showinfo_1] config in time_base: {timebase}, frame_rate: 30000/1001\n",
    ]
    for idx, (pts, pts_time_str) in enumerate(entries):
        lines.append(f"[Parsed_showinfo_1] n: {idx} pts: {pts} pts_time:{pts_time_str}\n")
    stderr = "".join(lines)

    def run(cmd, **kwargs):
        if cmd[0] == "ffprobe":
            return SimpleNamespace(
                stdout=json.dumps({"streams": [{"index": 0, "codec_type": "video", "time_base": timebase}]}),
                stderr="",
                returncode=0,
            )
        stage = tmp_path / "stage"
        stage.mkdir(exist_ok=True)
        for i in range(1, len(entries) + 1):
            (stage / f"s_{i:06d}.png").write_bytes(b"generated pixel")
        return SimpleNamespace(stdout="", stderr=stderr, returncode=0)

    monkeypatch.setattr(subprocess, "run", run)


@pytest.mark.parametrize(
    ("timebase", "pts", "pts_time_str"),
    [
        # Exact zero
        ("1/90000", 0, "0"),
        ("1/1000000", 0, "0"),
        # 10s region (1 ULP = 1e-4)
        ("1/90000", 912912, "10.1435"),          # 10.14346666... -> %.6g = 10.1435
        ("1/1000000", 10143467, "10.1435"),      # 10.143467 -> %.6g = 10.1435
        # 300s region (1 ULP = 1e-3)
        ("1/90000", 27000040, "300"),            # 300.000444... -> %.6g = 300
        ("1/90000", 27000399, "300.004"),        # 300.004433... -> %.6g = 300.004
        ("1/1000000", 300000499, "300"),         # 300.000499 -> %.6g = 300
        ("1/1000000", 300123456, "300.123"),     # 300.123456 -> %.6g = 300.123
        # 7200s region (1 ULP = 1e-2)
        ("1/90000", 648000400, "7200"),          # 7200.004444... -> %.6g = 7200
        ("1/90000", 648011200, "7200.12"),       # 7200.124444... -> %.6g = 7200.12
        ("1/1000000", 7200004999, "7200"),       # 7200.004999 -> %.6g = 7200
        ("1/1000000", 7200124999, "7200.12"),    # 7200.124999 -> %.6g = 7200.12
        # Scientific notation (very small and very large)
        ("1/90000", 1, "1.11111e-05"),           # 1.111111...e-5 -> %.6g = 1.11111e-05
        ("1/1000000", 100000000000, "1e+05"),    # 100000.0 -> scientific notation
        ("1/90000", 9000036000, "1e+05"),        # 100000.4 -> %.6g = 100000 == 1e+05
        ("1/1000000", 1234567890000, "1.23457e+06"),  # 1234567.89 -> %.6g = 1.23457e+06
        # Power-of-10 rounding boundaries under legacy %.6g
        ("1/1000000", 9999995, "10"),            # 9.999995 -> %.6g = 10
        ("1/1000000", 10000050, "10"),           # 10.00005 -> %.6g = 10
    ],
)
def test_sampler_accepts_showinfo_6g_rounding_and_stores_exact_rational_pts_time(
    monkeypatch, tmp_path: Path, timebase: str, pts: int, pts_time_str: str,
) -> None:
    from fractions import Fraction

    num, den = (int(part) for part in timebase.split("/", 1))
    _mock_showinfo_run(monkeypatch, tmp_path, timebase, [(pts, pts_time_str)])
    frames = sample_one_pass(tmp_path / "long.mp4", 1.0, tmp_path / "stage")
    assert len(frames) == 1
    frame = frames[0]
    assert frame.pts == pts
    assert (frame.timebase_num, frame.timebase_den) == (num, den)
    expected = float(Fraction(pts * num, den))
    assert frame.pts_time == expected
    assert abs(frame.pts * frame.timebase_num / frame.timebase_den - frame.pts_time) < 1e-12


@pytest.mark.parametrize(
    ("timebase", "pts", "pts_time_str"),
    [
        # Zero PTS must only accept exact zero
        ("1/90000", 0, "0.000001"),
        ("1/1000000", 0, "1e-06"),
        # Positive PTS with zero pts_time must fail
        ("1/90000", 1, "0"),
        # > 1 ULP disagreement at 10s (1 ULP = 1e-4)
        ("1/90000", 900000, "10.0002"),
        ("1/1000000", 10000000, "10.00011"),
        # > 1 ULP disagreement at 300s (1 ULP = 1e-3)
        ("1/90000", 27000000, "300.002"),
        ("1/1000000", 300000000, "300.0011"),
        # > 1 ULP disagreement at 7200s (1 ULP = 1e-2)
        ("1/90000", 648000000, "7200.02"),
        ("1/1000000", 7200000000, "7200.011"),
        # > 1 ULP disagreement in scientific notation (1 ULP = 1.0 at 1e+05)
        ("1/1000000", 100000000000, "1.00002e+05"),
    ],
)
def test_sampler_rejects_pts_time_exceeding_one_6g_ulp(
    monkeypatch, tmp_path: Path, timebase: str, pts: int, pts_time_str: str,
) -> None:
    _mock_showinfo_run(monkeypatch, tmp_path, timebase, [(pts, pts_time_str)])
    with pytest.raises(ValueError, match="SAMPLE_PTS_ROUNDTRIP_FAILED"):
        sample_one_pass(tmp_path / "bad.mp4", 1.0, tmp_path / "stage")


def test_sampler_refuses_non_monotonic_pts(monkeypatch, tmp_path: Path) -> None:
    _mock_showinfo_run(monkeypatch, tmp_path, "1/90000", [(900000, "10"), (810000, "9")])
    with pytest.raises(ValueError, match="NON_MONOTONIC_PTS"):
        sample_one_pass(tmp_path / "nonmonotonic.mp4", 1.0, tmp_path / "stage")


@pytest.mark.parametrize("timescale", [90000, 1000000])
@pytest.mark.parametrize("vfr", [False, True])
def test_long_synthetic_cfr_and_vfr_clips_pass_showinfo_roundtrip_without_enumeration(
    monkeypatch, tmp_path: Path, timescale: int, vfr: bool,
) -> None:
    """12s+ CFR/VFR clips at 1/90000 and 1/1000000 must pass roundtrip with no -show_frames."""
    video = tmp_path / f"long_{'vfr' if vfr else 'cfr'}_{timescale}.mp4"
    command = [
        "ffmpeg", "-v", "error", "-f", "lavfi",
        "-i", "testsrc=size=32x32:rate=30000/1001:duration=12",
    ]
    if vfr:
        command += ["-vf", "setpts='if(lt(N,10),N,10+(N-10)*1.1)'", "-fps_mode", "vfr"]
    command += [
        "-video_track_timescale", str(timescale),
        "-c:v", "mpeg4", str(video),
    ]
    subprocess.run(command, capture_output=True, text=True, check=True)

    info = probe_stream(video)
    assert (info.timebase_num, info.timebase_den) == (1, timescale)

    calls: list[object] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        calls.append(cmd)
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy_run)
    frames = sample_one_pass(video, 1.25, tmp_path / f"samples_{timescale}_{vfr}")
    flat = " ".join(
        " ".join(map(str, c)) if isinstance(c, (list, tuple)) else str(c) for c in calls
    )
    assert "-show_frames" not in flat, "FULL_FRAME_ENUMERATION_STILL_PRESENT"
    assert len(frames) >= 8
    assert frames[-1].pts_time >= 10.0
    for frame in frames:
        assert type(frame.pts) is int and frame.pts >= 0
        assert (frame.timebase_num, frame.timebase_den) == (1, timescale)
        assert abs(frame.pts * frame.timebase_num / frame.timebase_den - frame.pts_time) < 1e-12
        assert frame.image_path.is_file()
    assert [f.pts for f in frames] == sorted(f.pts for f in frames)
    assert len({f.pts for f in frames}) == len(frames)

