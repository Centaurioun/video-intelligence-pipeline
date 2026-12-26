"""Intra-video time-window chunking and bounded raw-RGB frame streaming."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

from PIL import Image

from persistent_local_index._ffmpeg_pipe import (
    StreamPipeRunner,
    _PipeConfig,
    build_stream_cmd,
)
from persistent_local_index.media import (
    DEFAULT_THUMBNAIL_MAX_SIDE,
    DEFAULT_THUMBNAIL_QUALITY,
    StreamInfo,
)


@dataclass(frozen=True)
class RawSampledFrame:
    """In-memory RGB frame paired with its measured source-native PTS."""

    pts: int
    pts_time: float
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    image: Image.Image


@dataclass(frozen=True)
class TimeWindow:
    """Deterministic, non-overlapping time window for intra-video chunking."""

    chunk_index: int
    start_seconds: float
    end_seconds: float | None
    is_final: bool


@dataclass(frozen=True)
class StreamOptions:
    """Optional controls for bounded raw-RGB streaming."""

    window: TimeWindow | None = None
    prev_selected_pts: int | None = None
    max_queue_size: int = 16
    admission_wait: Callable[[], None] | None = None


def _is_positive_finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value) and value > 0


def _is_positive_int(value: object) -> bool:
    return type(value) is int and value >= 1


def _build_windows(duration_seconds: float, chunk_dur: float) -> tuple[TimeWindow, ...]:
    windows: list[TimeWindow] = []
    chunk_index = 0
    while True:
        start = chunk_index * chunk_dur
        next_end = (chunk_index + 1) * chunk_dur
        if next_end >= duration_seconds:
            windows.append(TimeWindow(chunk_index, start, None, True))
            return tuple(windows)
        windows.append(TimeWindow(chunk_index, start, next_end, False))
        chunk_index += 1


def _has_chunkable_duration(
    duration_seconds: float | None, chunk_dur: float
) -> bool:
    if duration_seconds is None or not math.isfinite(duration_seconds):
        return False
    return duration_seconds > chunk_dur


def partition_time_windows(
    duration_seconds: float | None,
    chunk_duration_seconds: float | None,
) -> tuple[TimeWindow, ...]:
    """Partition a source duration into deterministic non-overlapping time windows."""
    single = (TimeWindow(chunk_index=0, start_seconds=0.0, end_seconds=None, is_final=True),)
    if chunk_duration_seconds is None:
        return single
    if not _is_positive_finite_number(chunk_duration_seconds):
        raise ValueError(f"INVALID_CHUNK_DURATION:{chunk_duration_seconds!r}")
    chunk_dur = float(chunk_duration_seconds)
    if not _has_chunkable_duration(duration_seconds, chunk_dur):
        return single
    return _build_windows(duration_seconds, chunk_dur)


def _interval_clause(every_seconds: float, prev_selected_pts: int | None) -> str:
    if prev_selected_pts is None:
        return (
            f"(isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
            f"(prev_selected_pts-start_pts)*TB\\,{every_seconds}))"
        )
    return (
        f"if(isnan(prev_selected_pts)\\,"
        f"gte((pts-start_pts)*TB-({prev_selected_pts}-start_pts)*TB\\,{every_seconds})\\,"
        f"gte((pts-start_pts)*TB-(prev_selected_pts-start_pts)*TB\\,{every_seconds}))"
    )


def _is_full_stream_window(
    window: TimeWindow | None, prev_selected_pts: int | None
) -> bool:
    if window is None:
        return True
    if prev_selected_pts is not None:
        return False
    return window.start_seconds == 0.0 and window.end_seconds is None


def _window_bound_clauses(window: TimeWindow | None) -> list[str]:
    if window is None:
        return []
    clauses: list[str] = []
    if window.start_seconds > 0.0:
        clauses.append(f"gte(t\\,{window.start_seconds:.9f})")
    if window.end_seconds is not None:
        clauses.append(f"lt(t\\,{window.end_seconds:.9f})")
    return clauses


def build_select_expression(
    every_seconds: float,
    window: TimeWindow | None = None,
    prev_selected_pts: int | None = None,
) -> str:
    if _is_full_stream_window(window, prev_selected_pts):
        return (
            "select='isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
            "(prev_selected_pts-start_pts)*TB\\,%s)',showinfo" % every_seconds
        )
    clauses = _window_bound_clauses(window)
    clauses.append(_interval_clause(every_seconds, prev_selected_pts))
    return "select='" + "*".join(clauses) + "',showinfo"


def _check_frame_dimensions(stream_info: StreamInfo) -> None:
    if stream_info.width <= 0 or stream_info.height <= 0:
        raise ValueError(
            f"INVALID_FRAME_DIMENSIONS:{stream_info.width}x{stream_info.height}"
        )


def _validate_stream_args(
    every_seconds: float, stream_info: StreamInfo, max_queue_size: int
) -> None:
    if not _is_positive_finite_number(every_seconds):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")
    if not _is_positive_int(max_queue_size):
        raise ValueError(f"INVALID_QUEUE_SIZE:{max_queue_size!r}")
    _check_frame_dimensions(stream_info)


def _drain_frame_queue(runner: StreamPipeRunner) -> Iterator[RawSampledFrame]:
    while True:
        item = runner.frame_queue.get()
        if item is None:
            return
        if isinstance(item, Exception):
            raise item
        yield item


def stream_sampled_frames(
    video: Path,
    every_seconds: float,
    *,
    stream_info: StreamInfo,
    options: StreamOptions | None = None,
) -> Iterator[RawSampledFrame]:
    """Stream selected raw RGB frames from FFmpeg via a bounded producer-consumer queue."""
    opts = options or StreamOptions()
    _validate_stream_args(every_seconds, stream_info, opts.max_queue_size)
    expression = build_select_expression(
        every_seconds, window=opts.window, prev_selected_pts=opts.prev_selected_pts
    )
    cmd = build_stream_cmd(Path(video), stream_info, expression, window=opts.window)
    runner = StreamPipeRunner(
        _PipeConfig(
            cmd=cmd,
            stream_info=stream_info,
            prev_selected_pts=opts.prev_selected_pts,
            max_queue_size=opts.max_queue_size,
            admission_wait=opts.admission_wait,
            frame_factory=RawSampledFrame,
        )
    )
    runner.start()
    try:
        yield from _drain_frame_queue(runner)
    finally:
        runner.close()


def make_thumbnail_from_image(
    image: Image.Image,
    dst_jpg: Path,
    *,
    max_side: int = DEFAULT_THUMBNAIL_MAX_SIDE,
    quality: int = DEFAULT_THUMBNAIL_QUALITY,
) -> None:
    """Write one small JPEG inspection thumbnail directly from an in-memory image."""
    dst_jpg = Path(dst_jpg)
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    rgb = image.convert("RGB")
    longest = max(rgb.size)
    if longest > max_side:
        scale = max_side / longest
        target = (
            max(1, int(round(rgb.size[0] * scale))),
            max(1, int(round(rgb.size[1] * scale))),
        )
        rgb = rgb.resize(target, Image.Resampling.LANCZOS)
    rgb.save(dst_jpg, format="JPEG", quality=quality)
