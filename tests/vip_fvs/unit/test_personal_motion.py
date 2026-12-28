import os
import random
import subprocess
from pathlib import Path

import pytest
from PIL import Image, ImageChops

from vip_fvs import personal_motion
from vip_fvs.personal_motion import (
    _decode,
    _mean_rgb_delta,
    active_box_for_size,
    alignment,
    motion_samples,
    peak_samples,
)
from vip_fvs.personal_motion_analysis import crop_active_box


def _textured_rgb(seed, low_size, full_size):
    rng = random.Random(seed)
    count = low_size[0] * low_size[1]
    return Image.frombytes("L", low_size, rng.randbytes(count)).resize(full_size).convert("RGB")


def _padded_frame(content, *, attach_info=False):
    canvas = Image.new("RGB", (320, 320), (0, 0, 0))
    left = (320 - content.width) // 2
    top = (320 - content.height) // 2
    canvas.paste(content, (left, top))
    box = (left, top, left + content.width, top + content.height)
    if attach_info:
        canvas.info["active_box"] = box
    return canvas, box


@pytest.mark.parametrize("fixture,base,start,end,expected", [
    ("EDIT_LIST", 12288, 0, 36864, [0, .5, 1, 1.5]),
    ("NONZERO_STREAM", 16384, 81920, 147456, [5, 5.5, 6, 6.5]),
    ("VFR", 16384, 0, 32768, [0, .625, 1, 1.5]),
])
def test_dense_native_pts(fixture, base, start, end, expected):
    path = os.environ.get(f"VIP_RC03_{fixture}_FIXTURE_PATH")
    if not path:
        pytest.skip("generated timing fixture not configured")
    window = {"timebase_num": 1, "timebase_den": base, "start_pts": start,
              "end_pts_exclusive": end, "stream_index": 0}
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
              for i, level in enumerate([0,0,0,0,0,60,60,60,60,60,60,60,60,60,60,60])]
    chosen, pair = peak_samples(frames)
    assert [row[1] for row in chosen] == [3,4,5,6]
    assert pair == [20,25]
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


@pytest.mark.parametrize("dims,expected", [
    ((1920, 1080), (0, 70, 320, 250)),
    ((640, 360), (0, 70, 320, 250)),
    ((1080, 1920), (70, 0, 250, 320)),
    ((360, 640), (70, 0, 250, 320)),
    ((1080, 1080), (0, 0, 320, 320)),
    ((1000, 333), (0, 106, 320, 213)),
])
def test_active_box_for_size_matches_ffmpeg_offsets(dims, expected):
    assert active_box_for_size(dims[0], dims[1]) == expected


@pytest.mark.parametrize("dims", [(0, 1080), (1920, 0), (-16, 9), (16, -9)])
def test_active_box_for_size_rejects_non_positive_dims(dims):
    with pytest.raises(ValueError, match="INVALID_FRAME_DIMENSIONS"):
        active_box_for_size(dims[0], dims[1])


def _stub_decode(monkeypatch, stderr_lines, frame_count):
    stderr = "\n".join(stderr_lines).encode()
    stdout = b"\x10" * (320 * 320 * 3 * frame_count)
    monkeypatch.setenv("VIP_FFMPEG", "/usr/bin/ffmpeg")
    monkeypatch.setattr(
        subprocess, "run",
        lambda *a, **kw: subprocess.CompletedProcess(a[0], 0, stdout=stdout, stderr=stderr),
    )
    return {"timebase_num": 1, "timebase_den": 1000, "start_pts": 0,
            "end_pts_exclusive": 2000, "stream_index": 0}


@pytest.mark.parametrize("size_token,expected_box", [
    ("s:1920x1080", (0, 70, 320, 250)),
    ("s:1080x1920", (70, 0, 250, 320)),
    ("s:720x720", (0, 0, 320, 320)),
])
def test_decode_attaches_active_box_and_keeps_square_rgb(monkeypatch, size_token, expected_box):
    window = _stub_decode(monkeypatch, [
        "[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000, frame_rate: 2/1",
        f"[Parsed_showinfo_2 @ 0x1] n:   0 pts:      0 pts_time:0 {size_token} i:P",
        f"[Parsed_showinfo_2 @ 0x1] n:   1 pts:    500 pts_time:0.5 {size_token} i:P",
    ], 2)
    frames = _decode(Path("dummy.mp4"), window, 0, slots=2)
    assert [(pts, slot) for pts, slot, _ in frames] == [(0, 0), (500, 1)]
    assert [img.size for _, _, img in frames] == [(320, 320), (320, 320)]
    assert [img.info["active_box"] for _, _, img in frames] == [expected_box, expected_box]


@pytest.mark.parametrize("bad_token", ["", "s:0x1080", "s:1920x0"])
def test_decode_fails_closed_when_showinfo_size_missing_or_invalid(monkeypatch, bad_token):
    window = _stub_decode(monkeypatch, [
        "[Parsed_showinfo_2 @ 0x1] config in time_base: 1/1000, frame_rate: 2/1",
        f"[Parsed_showinfo_2 @ 0x1] n:   0 pts:      0 pts_time:0 {bad_token} i:P",
    ], 1)
    assert _decode(Path("dummy.mp4"), window, 0, slots=2) == []


@pytest.mark.parametrize("spec", [
    ((64, 36), (320, 180), (0, 10)),
    ((36, 64), (180, 320), (10, 0)),
])
def test_padded_pan_and_tilt_classify_as_global_shift_with_active_box(spec):
    low_size, full_size, shift = spec
    src = _textured_rgb(87, low_size, full_size)
    shifted = ImageChops.offset(src, shift[0], shift[1])
    prev_padded, box = _padded_frame(src)
    curr_padded, _ = _padded_frame(shifted)
    assert alignment(prev_padded, curr_padded)["motion_hint"] == "LOCAL_WITH_SHIFT"
    assert alignment(prev_padded, curr_padded, active_box=box)["motion_hint"] == "GLOBAL_SHIFT"


@pytest.mark.parametrize("bad_box", [
    (-1, 0, 100, 100),
    (0, 0, 321, 100),
    (50, 50, 50, 100),
    (50, 100, 100, 50),
    (0, 0, 100),
    (False, 0, 100, 100),
    "0,0,100,100",
])
def test_invalid_active_box_fails_closed(bad_box):
    frame = Image.new("RGB", (320, 320), (0, 0, 0))
    with pytest.raises(ValueError, match="INVALID_ACTIVE_BOX"):
        crop_active_box(frame, bad_box)
    with pytest.raises(ValueError, match="INVALID_ACTIVE_BOX"):
        alignment(frame, frame, active_box=bad_box)


@pytest.mark.parametrize("spec", [
    ((64, 36), (320, 180), (0, 10), (120, 60, 200, 120)),
    ((36, 64), (180, 320), (10, 0), (50, 120, 130, 200)),
])
def test_peak_samples_ranks_local_motion_above_padded_camera_shift(spec):
    low_size, full_size, shift, patch = spec
    base = _textured_rgb(87, low_size, full_size)
    shifted = ImageChops.offset(base, shift[0], shift[1])
    local = base.copy()
    local.paste((255, 255, 255), patch)
    f0, box = _padded_frame(base, attach_info=True)
    f1, _ = _padded_frame(shifted, attach_info=True)
    f2, _ = _padded_frame(base, attach_info=True)
    f3, _ = _padded_frame(local, attach_info=True)
    info_samples = [(0, 0, f0), (1, 1, f1), (2, 2, f2), (3, 3, f3)]
    tuple_samples = [(p, s, img.copy(), box) for p, s, img in info_samples]
    plain_samples = [(p, s, Image.frombytes("RGB", img.size, img.tobytes()))
                     for p, s, img in info_samples]
    assert peak_samples(info_samples)[1] == [2, 3]
    assert peak_samples(tuple_samples)[1] == [2, 3]
    assert peak_samples(plain_samples, active_box=box)[1] == [2, 3]


def test_peak_samples_fails_closed_on_mismatched_active_box():
    frame = Image.new("RGB", (320, 320), (0, 0, 0))
    samples = [(0, 0, frame, (0, 70, 320, 250)), (1, 1, frame, (70, 0, 250, 320))]
    with pytest.raises(ValueError, match="MISMATCHED_ACTIVE_BOX"):
        peak_samples(samples)


def test_mean_rgb_delta_excludes_padded_black_bars(monkeypatch):
    first, box = _padded_frame(Image.new("RGB", (320, 180), (20, 20, 20)), attach_info=True)
    second, _ = _padded_frame(Image.new("RGB", (320, 180), (80, 80, 80)), attach_info=True)
    assert _mean_rgb_delta(first, second) == 33.75
    assert _mean_rgb_delta(first, second, box) == 60.0

    encoded_sizes = []
    monkeypatch.setattr(personal_motion, "_verified_samples",
                        lambda *a: [(0, 0, first), (500, 1, second)])
    monkeypatch.setattr(personal_motion, "_encode_sample",
                        lambda _c, _a, pts, img: (encoded_sizes.append(img.size) or {"pts": pts}, b"jpg"))
    frames, _ = motion_samples(None, None, None, {"motion_peak": False, "motion_offset_ms": 0})
    assert encoded_sizes == [(320, 320), (320, 320)]
    assert frames[1]["mean_rgb_delta"] == 60.0
