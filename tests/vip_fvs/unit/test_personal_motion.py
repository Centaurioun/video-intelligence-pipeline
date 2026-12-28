import base64
import io
import os
import random
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, ImageChops, ImageStat

from vip_fvs import personal_frame_evidence, personal_motion
from vip_fvs.personal_motion import _decode, alignment, motion_samples, peak_samples
from vip_fvs.personal_preview_adapter import PREVIEW_MAX_BYTES


def _textured_scene(width, height, seed):
    rng = random.Random(seed)
    coarse_w, coarse_h = max(1, width // 4), max(1, height // 4)
    raw = rng.randbytes(coarse_w * coarse_h * 3)
    return Image.frombytes("RGB", (coarse_w, coarse_h), raw).resize(
        (width, height), Image.Resampling.NEAREST,
    )


def _non_wrapping_frames(size, shift, seed, count=2):
    width, height = size
    dx, dy = shift
    steps = count - 1
    scene = _textured_scene(width + abs(dx) * steps, height + abs(dy) * steps, seed)
    return [scene.crop((dx * i, dy * i, width + dx * i, height + dy * i)) for i in range(count)]


def _pad_square_320(image):
    canvas = Image.new("RGB", (320, 320), (0, 0, 0))
    canvas.paste(image, ((320 - image.width) // 2, (320 - image.height) // 2))
    return canvas


def _decode_window():
    return {
        "timebase_num": 1,
        "timebase_den": 1000,
        "start_pts": 0,
        "end_pts_exclusive": 4000,
        "stream_index": 0,
    }


def _showinfo_stderr(timebase, lines):
    header = f"[Parsed_showinfo_3 @ 0x1] config in time_base: {timebase}, frame_rate: 30/1"
    body = [f"[Parsed_showinfo_3 @ 0x1] {line}" for line in lines]
    return "\n".join([header, *body]).encode("utf-8")


@pytest.mark.parametrize("fixture,base,interval,expected", [
    ("EDIT_LIST", 12288, (0, 36864), [0, .5, 1, 1.5]),
    ("NONZERO_STREAM", 16384, (81920, 147456), [5, 5.5, 6, 6.5]),
    ("VFR", 16384, (0, 32768), [0, .625, 1, 1.5]),
])
def test_dense_native_pts(fixture, base, interval, expected):
    start, end = interval
    path = os.environ.get(f"VIP_RC03_{fixture}_FIXTURE_PATH")
    if not path:
        pytest.skip("generated timing fixture not configured")
    window = {
        "timebase_num": 1,
        "timebase_den": base,
        "start_pts": start,
        "end_pts_exclusive": end,
        "stream_index": 0,
    }
    frames = _decode(Path(path), window, 0)
    assert [p/base for p, _, _ in frames] == expected
    assert [slot for _, slot, _ in frames] == [0, 1, 2, 3]
    assert not _decode(Path(path), window, 10000)


def test_global_shift_estimate_separates_translation_from_local_change():
    rng = random.Random(87)
    source = Image.frombytes("L", (64, 64), rng.randbytes(4096)).resize((320, 320))
    moved = ImageChops.offset(source, 10, -5)
    data = alignment(source, moved)
    assert data["shift_64px"] == [2, -1]
    assert data["residual_luma"] < 1
    moved.paste(255, (110, 110, 210, 210))
    assert alignment(source, moved)["residual_luma"] > 5
    assert alignment(source, source)["shift_64px"] == [0, 0]


def test_peak_review_brackets_change_and_skips_gaps():
    frames = [(i*5, i, Image.new("RGB", (16, 16), (level,)*3))
              for i, level in enumerate([0, 0, 0, 0, 0, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60])]
    chosen, pair = peak_samples(frames)
    assert [row[1] for row in chosen] == [3, 4, 5, 6]
    assert pair == [20, 25]
    assert peak_samples([frames[0], frames[5]]) == ([], None)
    assert peak_samples(frames[:4]) == ([], None)


def test_local_motion_survives_pan_and_beats_uniform_flash():
    source = Image.frombytes("L", (64, 64), random.Random(52).randbytes(4096))
    pan = ImageChops.offset(source, 3, 1)
    assert alignment(source, pan)["motion_hint"] == "GLOBAL_SHIFT"
    moved = pan.copy()
    moved.paste(255, (20, 20, 34, 34))
    assert alignment(source, moved)["motion_hint"] == "LOCAL_WITH_SHIFT"
    flash = moved.point(lambda x: min(255, x + 35))
    assert alignment(moved, flash)["motion_hint"] == "AMBIGUOUS"
    assert peak_samples([(0, 0, source), (1, 1, moved), (2, 2, flash)])[1] == [0, 1]


@pytest.mark.parametrize("size,shift,seed", [
    ((320, 180), (0, 10), 11),
    ((180, 320), (10, 0), 22),
])
def test_non_wrapping_camera_motion_classifies_as_global_shift(size, shift, seed):
    first, second = _non_wrapping_frames(size, shift, seed)
    unpadded = alignment(first, second)
    padded = alignment(_pad_square_320(first), _pad_square_320(second))
    assert unpadded["motion_hint"] == "GLOBAL_SHIFT"
    assert padded["motion_hint"] == "LOCAL_WITH_SHIFT"


@pytest.mark.parametrize("size,shift,seed", [
    ((320, 180), (0, 10), 11),
    ((180, 320), (10, 0), 22),
])
def test_local_subject_motion_outscores_camera_pan_or_tilt(size, shift, seed):
    width, height = size
    first, shifted, next_shifted = _non_wrapping_frames(size, shift, seed, count=3)
    subject = next_shifted.copy()
    cx, cy = width // 2, height // 2
    subject.paste((255, 255, 255), (cx - 24, cy - 24, cx + 24, cy + 24))
    assert alignment(first, shifted)["motion_hint"] == "GLOBAL_SHIFT"
    assert alignment(shifted, subject)["motion_hint"] == "LOCAL_WITH_SHIFT"
    samples = [(0, 0, first), (500, 1, shifted), (1000, 2, subject), (1500, 3, subject.copy())]
    chosen, pair = peak_samples(samples)
    assert pair == [500, 1000]
    assert [slot for _, slot, _ in chosen] == [0, 1, 2, 3]


@pytest.mark.parametrize("size,shift,seed", [
    ((320, 180), (0, 10), 11),
    ((180, 320), (10, 0), 22),
])
def test_motion_samples_preserves_unpadded_preview_and_undiluted_rgb_delta(
    monkeypatch, size, shift, seed,
):
    first, second = _non_wrapping_frames(size, shift, seed)
    expected_delta = round(sum(ImageStat.Stat(ImageChops.difference(second, first)).mean) / 3, 3)
    padded_delta = round(
        sum(ImageStat.Stat(ImageChops.difference(_pad_square_320(second), _pad_square_320(first))).mean) / 3,
        3,
    )
    monkeypatch.setattr(
        personal_motion, "_verified_samples",
        lambda *_args: [(0, 0, first), (500, 1, second)],
    )
    monkeypatch.setattr(
        personal_frame_evidence, "_format_frame_metadata",
        lambda _ctx, _anchor, sample, byte_length: {**sample, "byte_length": byte_length},
    )
    ctx = SimpleNamespace(profile="CARD")
    anchor = SimpleNamespace(window=_decode_window())
    frames, images = motion_samples(None, ctx, anchor, {"motion_peak": False})
    assert [(f["width"], f["height"]) for f in frames] == [size, size]
    assert frames[1]["motion_hint"] == "GLOBAL_SHIFT"
    assert frames[1]["mean_rgb_delta"] == expected_delta
    assert frames[1]["mean_rgb_delta"] > padded_delta
    raw_jpeg = base64.b64decode(images[0]["data_base64"])
    assert len(raw_jpeg) <= PREVIEW_MAX_BYTES
    with Image.open(io.BytesIO(raw_jpeg)) as decoded:
        assert decoded.size == size


@pytest.mark.parametrize("width,height", [
    (320, 180),
    (180, 320),
    (320, 320),
])
def test_decode_parses_unpadded_dimensions_and_omits_pad_filter(monkeypatch, width, height):
    captured = {}
    first = Image.new("RGB", (width, height), (12, 34, 56))
    second = Image.new("RGB", (width, height), (98, 76, 54))
    stderr = _showinfo_stderr("1/1000", [
        f"n:   0 pts:      0 pts_time:0       fmt:rgb24 s:{width}x{height}",
        f"n:   1 pts:    500 pts_time:0.5     fmt:rgb24 s:{width}x{height}",
    ])

    def fake_run(cmd, **_kwargs):
        captured["cmd"] = cmd
        return SimpleNamespace(stdout=first.tobytes() + second.tobytes(), stderr=stderr)

    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/ffmpeg")
    monkeypatch.setattr(personal_motion.subprocess, "run", fake_run)
    samples = _decode(Path("clip.mp4"), _decode_window(), 0)
    vf = captured["cmd"][captured["cmd"].index("-vf") + 1]
    assert "scale=320:320:force_original_aspect_ratio=decrease,showinfo" in vf
    assert "pad=" not in vf
    assert [(pts, slot, img.size) for pts, slot, img in samples] == [
        (0, 0, (width, height)),
        (500, 1, (width, height)),
    ]
    assert samples[0][2].getpixel((0, 0)) == (12, 34, 56)
    assert samples[1][2].getpixel((0, 0)) == (98, 76, 54)


@pytest.mark.parametrize("timebase,lines,byte_delta", [
    ("1/1000", ["n: 0 pts: 0 pts_time:0 fmt:rgb24"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:0x180"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:320x0"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:-10x180"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:321x180"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:180x321"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:320x180"], -3),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:320x180"], 3),
    ("1/90000", ["n: 0 pts: 0 pts_time:0 s:320x180"], 0),
    ("1/1000", ["n: 0 pts_time:0 s:320x180"], 0),
    ("1/1000", ["n: 0 pts: 4000 pts_time:4 s:320x180"], 0),
    ("1/1000", ["n: 0 pts: 0 pts_time:0 s:320x180", "n: 1 pts: 100 pts_time:0.1 s:320x180"], 0),
    ("1/1000", [f"n: {i} pts: {i * 500} pts_time:{i * 0.5} s:320x180" for i in range(5)], 0),
])
def test_decode_fails_closed_on_invalid_showinfo_or_rawvideo(monkeypatch, timebase, lines, byte_delta):
    raw_len = max(0, len(lines) * 320 * 180 * 3 + byte_delta)
    stderr = _showinfo_stderr(timebase, lines)
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/ffmpeg")
    monkeypatch.setattr(
        personal_motion.subprocess, "run",
        lambda *_args, **_kwargs: SimpleNamespace(stdout=b"\x00" * raw_len, stderr=stderr),
    )
    assert _decode(Path("clip.mp4"), _decode_window(), 0, slots=4) == []


def test_moving_foreground_alone_does_not_imply_camera_motion():
    first = Image.new("L", (64, 64), 20)
    first.paste(Image.frombytes("L", (20, 20), random.Random(11).randbytes(400)), (18, 18))
    result = alignment(first, ImageChops.offset(first, 3, 1))
    assert result["shift_64px"] == [0, 0]
    assert result["motion_hint"] == "LOCAL_CHANGE"
