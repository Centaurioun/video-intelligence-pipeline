from __future__ import annotations

from dataclasses import replace

import pytest

from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    _validate_window,
    ordered_video_window_fingerprint,
)


I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def _window(start: int, end: int, pts: tuple[int, ...]) -> OrderedVideoWindow:
    return OrderedVideoWindow(
        source_sha256="a" * 64,
        stream_index=0,
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=1,
        timebase_den=90_000,
        construction_id="signed-pts-window-v1",
        sampling_policy_id="signed-pts-sample-v1",
        sampling_policy_version=1,
        frames=tuple(
            OrderedVideoFrame(f"frame-{index}", value, "b" * 64, None)
            for index, value in enumerate(pts)
        ),
    )


def test_validate_crossing_zero_vfr_and_entirely_negative_windows():
    crossing = _window(-3003, 6006, (-3003, 0, 1500, 4500))
    negative = _window(-6006, -1500, (-6006, -3003))

    for window in (crossing, negative):
        fingerprint = _validate_window(window)
        assert fingerprint == ordered_video_window_fingerprint(window)
        assert all(window.start_pts <= frame.pts < window.end_pts_exclusive
                   for frame in window.frames)


@pytest.mark.parametrize(
    "window",
    (
        _window(I64_MIN, I64_MIN + 1, (I64_MIN,)),
        _window(I64_MAX - 1, I64_MAX, (I64_MAX - 1,)),
    ),
)
def test_validate_accepts_signed_i64_boundary_ticks(window):
    assert _validate_window(window) == ordered_video_window_fingerprint(window)


@pytest.mark.parametrize(
    "window",
    (
        _window(I64_MIN - 1, I64_MIN, (I64_MIN - 1,)),
        _window(I64_MAX - 1, I64_MAX + 1, (I64_MAX - 1,)),
        _window(I64_MIN, I64_MIN + 2, (I64_MIN - 1,)),
        _window(I64_MAX - 2, I64_MAX, (I64_MAX,)),
        _window(-10, -10, (-10,)),
        _window(-10, -11, (-10,)),
        _window(-10, 10, (0, -1)),
        _window(-10, 10, (10,)),
    ),
)
def test_validate_rejects_invalid_signed_ranges_and_intervals(window):
    with pytest.raises(ValueError):
        _validate_window(window)


@pytest.mark.parametrize(
    "field,value",
    (
        ("start_pts", True),
        ("start_pts", -1.0),
        ("end_pts_exclusive", False),
        ("end_pts_exclusive", 2.0),
        ("stream_index", True),
        ("stream_index", -1),
        ("timebase_num", True),
        ("timebase_num", 0),
        ("timebase_den", 1.5),
        ("timebase_den", I64_MAX + 1),
    ),
)
def test_validate_rejects_confused_types_and_invalid_stream_or_timebase(field, value):
    with pytest.raises(ValueError):
        _validate_window(replace(_window(-5, 10, (-5, 0)), **{field: value}))


@pytest.mark.parametrize("value", (True, -1.0, I64_MIN - 1, I64_MAX + 1))
def test_validate_rejects_confused_or_out_of_range_frame_pts(value):
    window = _window(-5, 10, (-5, 0))
    frames = (replace(window.frames[0], pts=value), window.frames[1])
    with pytest.raises(ValueError):
        _validate_window(replace(window, frames=frames))
