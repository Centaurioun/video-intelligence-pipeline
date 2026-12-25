"""Source hashing, stream probe, one-pass measured-PTS sampler, thumbnails.

Authority: approved design sections 5.3, 8, 10 and plan Task 3.

Carried forward verbatim in spirit from the preserved spike
(``experiments/single-video-semantic-spike/spike_runner.py``, head
``0c14fce1fa979d466292fbd5cfd1e876bfacee92``):

* ONE sequential FFmpeg decode pass for all samples;
* frame selection driven by the filter's source-native presentation time ``t``
  via ``select='isnan(prev_selected_t)+gte(t-prev_selected_t,INTERVAL)'``;
* the *actually decoded* frame's PTS is read back from the same filter chain via
  ``showinfo``, so emitted pixels and emitted PTS come from the SAME frame;
* integer PTS is recovered with the **probed source timebase** and verified by
  round trip.  Frame position is never ``seconds * nominal_fps``.

Full per-frame ``ffprobe -show_frames`` enumeration is deliberately NOT used in
the operational path; the preserved spike proved it was unnecessary and
dominated runtime.
"""
from __future__ import annotations

import hashlib
import json
import math
import queue
import re
import subprocess
import threading
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from typing import Callable, Iterator

from PIL import Image

#: `showinfo` emits source-native presentation times; capture them in order.
SHOWINFO_PTS_TIME = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")
SHOWINFO_CONFIG_TIMEBASE = re.compile(r"config in time_base:\s*([^\s,]+)")
SHOWINFO_FRAME_TIMING = re.compile(r"(?:(?<!\w)pts:\s*(?P<pts>[^\s]+)\s+)?(?<!\w)pts_time:\s*(?P<pts_time>[^\s]+)")

#: Full-frame enumeration is a *test-only* ground truth, never an operational path.
FORBIDDEN_ENUMERATION_FLAG = "-show_frames"

DEFAULT_THUMBNAIL_MAX_SIDE = 160
DEFAULT_THUMBNAIL_QUALITY = 70


@dataclass(frozen=True)
class StreamInfo:
    stream_index: int
    codec: str
    width: int
    height: int
    timebase_num: int
    timebase_den: int
    duration_seconds: float | None


@dataclass(frozen=True)
class SampledFrame:
    pts: int
    pts_time: float
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    image_path: Path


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


def partition_time_windows(
    duration_seconds: float | None,
    chunk_duration_seconds: float | None,
) -> tuple[TimeWindow, ...]:
    """Partition a source duration into deterministic non-overlapping time windows.

    Never infers frame indices from nominal FPS; windows are expressed strictly in
    source presentation seconds and evaluated by FFmpeg's ``select`` filter on ``t``.
    The final window is open-ended (``end_seconds=None``) so tail frames slightly
    beyond container-reported duration are never dropped.
    """
    if chunk_duration_seconds is None:
        return (TimeWindow(chunk_index=0, start_seconds=0.0, end_seconds=None, is_final=True),)
    if (
        isinstance(chunk_duration_seconds, bool)
        or not isinstance(chunk_duration_seconds, (int, float))
        or not math.isfinite(chunk_duration_seconds)
        or chunk_duration_seconds <= 0
    ):
        raise ValueError(f"INVALID_CHUNK_DURATION:{chunk_duration_seconds!r}")
    if (
        duration_seconds is None
        or not math.isfinite(duration_seconds)
        or duration_seconds <= chunk_duration_seconds
    ):
        return (TimeWindow(chunk_index=0, start_seconds=0.0, end_seconds=None, is_final=True),)

    chunk_dur = float(chunk_duration_seconds)
    windows: list[TimeWindow] = []
    chunk_index = 0
    while True:
        start = chunk_index * chunk_dur
        next_end = (chunk_index + 1) * chunk_dur
        if next_end >= duration_seconds:
            windows.append(
                TimeWindow(
                    chunk_index=chunk_index,
                    start_seconds=start,
                    end_seconds=None,
                    is_final=True,
                )
            )
            break
        windows.append(
            TimeWindow(
                chunk_index=chunk_index,
                start_seconds=start,
                end_seconds=next_end,
                is_final=False,
            )
        )
        chunk_index += 1
    return tuple(windows)


def sha256_file(path: Path) -> str:
    """SHA-256 of a file's exact bytes.  Source identity is bytes, not path."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"FILE_NOT_FOUND:{path.name}")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def readable_timestamp(pts: int, timebase_num: int, timebase_den: int) -> str:
    """Human-readable candidate timestamp from exact rational PTS time."""
    total = pts * timebase_num / timebase_den
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{int(hours):02d}:{int(minutes):02d}:{seconds:06.3f}"


def probe_stream(video: Path, *, stream_index: int | None = None) -> StreamInfo:
    """Cheap stream-metadata probe.  Never enumerates frames."""
    video = Path(video)
    if stream_index is not None and (isinstance(stream_index, bool) or not isinstance(stream_index, int) or stream_index < 0):
        raise ValueError(f"INVALID_STREAM_INDEX:{stream_index!r}")
    completed = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v" if stream_index is not None else "v:0", "-show_entries",
         "stream=index,codec_type,time_base,width,height,codec_name,duration",
         "-of", "json", str(video)],
        capture_output=True, text=True, check=True,
    )
    payload = json.loads(completed.stdout)
    streams = payload.get("streams") or []
    if not streams:
        raise ValueError("NO_VIDEO_STREAM")
    if not isinstance(payload, dict) or not isinstance(streams, list) or not streams:
        raise ValueError("NO_VIDEO_STREAM")
    stream = None
    for candidate in streams:
        if not isinstance(candidate, dict) or type(candidate.get("index")) is not int or candidate["index"] < 0:
            raise ValueError("INVALID_STREAM_INDEX")
        if candidate.get("codec_type") not in (None, "video"):
            continue
        if stream_index is None or candidate["index"] == stream_index:
            stream = candidate
            break
    if stream is None:
        raise ValueError(f"STREAM_INDEX_NOT_FOUND:{stream_index}" if stream_index is not None else "NO_VIDEO_STREAM")
    raw_timebase = str(stream.get("time_base") or "")
    if "/" not in raw_timebase:
        raise ValueError(f"UNSUPPORTED_TIMEBASE:{raw_timebase!r}")
    num_text, den_text = raw_timebase.split("/", 1)
    num, den = int(num_text), int(den_text)
    if num <= 0 or den <= 0:
        raise ValueError(f"UNSUPPORTED_TIMEBASE:{raw_timebase!r}")
    duration = stream.get("duration")
    try:
        duration_seconds = float(duration) if duration is not None else None
    except (TypeError, ValueError):
        duration_seconds = None
    return StreamInfo(
        stream_index=stream["index"],
        codec=str(stream.get("codec_name") or "UNKNOWN"),
        width=int(stream.get("width") or 0),
        height=int(stream.get("height") or 0),
        timebase_num=num,
        timebase_den=den,
        duration_seconds=duration_seconds,
    )


def _matches_showinfo_time(
    text_time: Fraction, pts: int, num: int, den: int, *, legacy_format: bool = False
) -> bool:
    """Check FFmpeg av_ts_make_time_string2 text without changing native PTS.

    FFmpeg formats the double product of av_q2d(time_base) and PTS with
    six fractional digits, increasing precision below one second. Compare
    numeric values so equivalent decimal and scientific notation are accepted.
    This check cannot distinguish native PTS values with identical text.
    """
    if pts < 0 or text_time < 0:
        return False
    value = (num / den) * pts
    if not math.isfinite(value):
        return False
    if legacy_format:
        return text_time == Fraction(Decimal(format(value, ".6g")))
    exponent = math.floor(math.log10(value)) if value else 0
    precision = -exponent + 5 if exponent < 0 else 6
    expected = Fraction(Decimal(format(value, f".{precision}f")))
    return text_time == expected


def _validate_filter_timebase(raw_timebase: str, info: StreamInfo) -> None:
    try:
        n, d = (int(value) for value in raw_timebase.split("/", 1))
    except (ValueError, TypeError) as exc:
        raise ValueError(f"FILTER_TIMEBASE_INVALID:{raw_timebase!r}") from exc
    if n <= 0 or d <= 0:
        raise ValueError(f"FILTER_TIMEBASE_INVALID:{raw_timebase!r}")
    if n * info.timebase_den != info.timebase_num * d:
        raise ValueError(
            f"FILTER_TIMEBASE_MISMATCH:{n}/{d}!={info.timebase_num}/{info.timebase_den}"
        )


def _validate_filter_timebases(stderr: str, info: StreamInfo) -> None:
    filter_timebases = SHOWINFO_CONFIG_TIMEBASE.findall(stderr)
    if not filter_timebases:
        raise ValueError("FILTER_TIMEBASE_MISSING")
    for raw_timebase in filter_timebases:
        _validate_filter_timebase(raw_timebase, info)


def _uses_legacy_showinfo_format(stderr: str) -> bool:
    # FFmpeg 6 and earlier use %g. Version 7+ uses fixed fractional
    # precision. Reject unknown banners and future major versions until
    # their formatting has been qualified. Captured test logs can omit the
    # banner and are checked against the current format.
    version = re.search(r"(?m)^ffmpeg version (?:n)?(\d+)(?:[.\s-]|$)", stderr)
    if ("ffmpeg version " in stderr and not version) or (version and int(version.group(1)) > 9):
        raise ValueError("UNSUPPORTED_FFMPEG_VERSION")
    return bool(version and int(version.group(1)) <= 6)


def _sample_timing(match: re.Match[str], info: StreamInfo, legacy_format: bool) -> tuple[int, Fraction]:
    raw_pts_time = match.group("pts_time")
    try:
        pts_time = float(raw_pts_time)
        exact_time = Fraction(Decimal(raw_pts_time))
    except (ValueError, InvalidOperation, ZeroDivisionError) as exc:
        raise ValueError(f"INVALID_PTS_TIME:{raw_pts_time!r}") from exc
    if not math.isfinite(pts_time) or pts_time < 0:
        raise ValueError(f"INVALID_PTS_TIME:{raw_pts_time!r}")
    raw_pts = match.group("pts")
    if raw_pts is None:
        raise ValueError("SAMPLE_PTS_NOT_OBSERVED")
    if not re.fullmatch(r"[0-9]+", raw_pts):
        raise ValueError(f"INVALID_PTS:{raw_pts!r}")
    pts = int(raw_pts)
    reconstructed = Fraction(pts * info.timebase_num, info.timebase_den)
    if not _matches_showinfo_time(
        exact_time, pts, info.timebase_num, info.timebase_den, legacy_format=legacy_format
    ):
        raise ValueError(
            f"SAMPLE_PTS_ROUNDTRIP_FAILED:{pts_time}:{pts}:"
            f"{info.timebase_num}/{info.timebase_den}"
        )
    return pts, reconstructed


def _parse_and_validate_timing(
    match: re.Match[str],
    info: StreamInfo,
    last_pts: int | None,
    *,
    legacy_format: bool = False,
) -> tuple[int, float, str]:
    pts, reconstructed = _sample_timing(match, info, legacy_format)
    if last_pts is not None:
        if pts == last_pts:
            raise ValueError(f"DUPLICATE_PTS:{pts}")
        if pts < last_pts:
            raise ValueError(f"NON_MONOTONIC_PTS:{pts}<{last_pts}")
    return pts, float(reconstructed), readable_timestamp(pts, info.timebase_num, info.timebase_den)


def _build_select_expression(
    every_seconds: float,
    info: StreamInfo,
    window: TimeWindow | None = None,
    prev_selected_pts: int | None = None,
) -> str:
    # Select on a relative clock while retaining source-native PTS in showinfo.
    # Subtract integer-domain origins before scaling to avoid cancellation
    # when a stream begins far from zero.
    if (
        window is None
        or (window.start_seconds == 0.0 and window.end_seconds is None and prev_selected_pts is None)
    ):
        return (
            "select='isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
            "(prev_selected_pts-start_pts)*TB\\,%s)',showinfo" % every_seconds
        )
    clauses: list[str] = []
    if window.start_seconds > 0.0:
        clauses.append(f"gte(t\\,{window.start_seconds:.9f})")
    if window.end_seconds is not None:
        clauses.append(f"lt(t\\,{window.end_seconds:.9f})")
    if prev_selected_pts is None:
        interval_clause = (
            f"(isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
            f"(prev_selected_pts-start_pts)*TB\\,{every_seconds}))"
        )
    else:
        interval_clause = (
            f"if(isnan(prev_selected_pts)\\,"
            f"gte((pts-start_pts)*TB-({prev_selected_pts}-start_pts)*TB\\,{every_seconds})\\,"
            f"gte((pts-start_pts)*TB-(prev_selected_pts-start_pts)*TB\\,{every_seconds}))"
        )
    clauses.append(interval_clause)
    return "select='" + "*".join(clauses) + "',showinfo"


def sample_one_pass(
    video: Path,
    every_seconds: float,
    staging_dir: Path,
    *,
    stream_index: int | None = None,
    stream_info: StreamInfo | None = None,
) -> list[SampledFrame]:
    """ONE sequential decode: select ~one real frame per interval and measure its PTS.

    Selection uses the filter's source-native presentation time ``t``; the
    selected frame's PTS is read back from the same filter chain, so pixels and
    PTS are bound to the same decoded frame.  Callers that already ran
    :func:`probe_stream` may pass ``stream_info`` to avoid a duplicate probe.
    """
    video = Path(video)
    staging_dir = Path(staging_dir)
    if (isinstance(every_seconds, bool) or not isinstance(every_seconds, (int, float))
            or not math.isfinite(every_seconds) or every_seconds <= 0):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")
    if stream_info is not None:
        if stream_index is not None and stream_info.stream_index != stream_index:
            raise ValueError(
                f"STREAM_INFO_INDEX_MISMATCH:{stream_info.stream_index}!={stream_index}"
            )
        info = stream_info
    else:
        info = probe_stream(video, stream_index=stream_index) if stream_index is not None else probe_stream(video)
    staging_dir.mkdir(parents=True, exist_ok=True)
    for stale in staging_dir.glob("s_*.png"):
        stale.unlink()

    expression = _build_select_expression(every_seconds, info)
    completed = subprocess.run(
        ["ffmpeg", "-v", "info", "-copyts", "-i", str(video), "-map", f"0:{info.stream_index}", "-vf", expression,
         "-fps_mode", "passthrough", "-y", str(staging_dir / "s_%06d.png")],
        capture_output=True, text=True, check=True,
    )
    images = sorted(staging_dir.glob("s_*.png"))
    if not images:
        raise ValueError("NO_SAMPLES")

    _validate_filter_timebases(completed.stderr, info)
    matches = list(SHOWINFO_FRAME_TIMING.finditer(completed.stderr))
    if len(matches) != len(images):
        raise ValueError(f"SAMPLE_PTS_MISMATCH:{len(images)}!={len(matches)}")

    legacy_format = _uses_legacy_showinfo_format(completed.stderr)
    frames: list[SampledFrame] = []
    last_pts: int | None = None
    for image_path, match in zip(images, matches):
        pts, pts_time, ts_human = _parse_and_validate_timing(
            match, info, last_pts, legacy_format=legacy_format
        )
        last_pts = pts
        frames.append(
            SampledFrame(
                pts=pts,
                pts_time=pts_time,
                timebase_num=info.timebase_num,
                timebase_den=info.timebase_den,
                timestamp_human=ts_human,
                image_path=image_path,
            )
        )
    return frames


def _read_exact(stream, num_bytes: int) -> bytes:
    chunks: list[bytes] = []
    remaining = num_bytes
    while remaining > 0:
        piece = stream.read(remaining)
        if not piece:
            break
        chunks.append(piece)
        remaining -= len(piece)
    return b"".join(chunks)


def stream_sampled_frames(
    video: Path,
    every_seconds: float,
    *,
    stream_info: StreamInfo,
    window: TimeWindow | None = None,
    prev_selected_pts: int | None = None,
    max_queue_size: int = 16,
    admission_wait: Callable[[], None] | None = None,
) -> Iterator[RawSampledFrame]:
    """Stream selected raw RGB frames from FFmpeg via a bounded producer-consumer queue.

    Eliminates full-resolution PNG staging while preserving one-pass ``showinfo``
    measured integer PTS and strict monotonicity within and across chunk seams.
    """
    video = Path(video)
    if (
        isinstance(every_seconds, bool)
        or not isinstance(every_seconds, (int, float))
        or not math.isfinite(every_seconds)
        or every_seconds <= 0
    ):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")
    if (
        isinstance(max_queue_size, bool)
        or not isinstance(max_queue_size, int)
        or max_queue_size < 1
    ):
        raise ValueError(f"INVALID_QUEUE_SIZE:{max_queue_size!r}")
    if stream_info.width <= 0 or stream_info.height <= 0:
        raise ValueError(
            f"INVALID_FRAME_DIMENSIONS:{stream_info.width}x{stream_info.height}"
        )

    expression = _build_select_expression(
        every_seconds,
        stream_info,
        window=window,
        prev_selected_pts=prev_selected_pts,
    )
    cmd = ["ffmpeg", "-v", "info"]
    if window is not None and window.start_seconds > 0.0:
        seek_start = max(0.0, window.start_seconds - 1.0)
        cmd += ["-ss", f"{seek_start:.6f}"]
    cmd += [
        "-copyts",
        "-i", str(video),
        "-map", f"0:{stream_info.stream_index}",
        "-vf", expression,
        "-fps_mode", "passthrough",
    ]
    if window is not None and window.end_seconds is not None:
        cmd += ["-to", f"{window.end_seconds + 0.5:.6f}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]

    frame_bytes = stream_info.width * stream_info.height * 3
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None and proc.stderr is not None

    pts_queue: queue.Queue[tuple[int, float, str] | Exception | None] = queue.Queue()
    frame_queue: queue.Queue[RawSampledFrame | Exception | None] = queue.Queue(
        maxsize=max_queue_size
    )
    stop_event = threading.Event()
    timebase_seen = False
    stderr_lines: list[str] = []

    def _read_stderr() -> None:
        nonlocal timebase_seen
        last_pts = prev_selected_pts
        legacy_format = False
        try:
            for raw_line in iter(proc.stderr.readline, b""):
                line = raw_line.decode("utf-8", errors="replace")
                stderr_lines.append(line)
                if "ffmpeg version " in line:
                    legacy_format = _uses_legacy_showinfo_format(line)
                for raw_tb in SHOWINFO_CONFIG_TIMEBASE.findall(line):
                    _validate_filter_timebase(raw_tb, stream_info)
                    timebase_seen = True
                for match in SHOWINFO_FRAME_TIMING.finditer(line):
                    timing = _parse_and_validate_timing(
                        match, stream_info, last_pts, legacy_format=legacy_format
                    )
                    last_pts = timing[0]
                    pts_queue.put(timing)
        except Exception as exc:  # noqa: BLE001
            pts_queue.put(exc)
        finally:
            pts_queue.put(None)

    def _put_frame(item: RawSampledFrame | Exception | None) -> None:
        while not stop_event.is_set():
            try:
                frame_queue.put(item, timeout=0.05)
                return
            except queue.Full:
                continue

    def _read_stdout() -> None:
        frames_read = 0
        try:
            while not stop_event.is_set():
                if admission_wait is not None:
                    admission_wait()
                buf = _read_exact(proc.stdout, frame_bytes)
                if not buf:
                    break
                if len(buf) != frame_bytes:
                    raise ValueError(
                        f"RAW_FRAME_TRUNCATED:{len(buf)}!={frame_bytes}"
                    )
                timing = pts_queue.get()
                if isinstance(timing, Exception):
                    raise timing
                if timing is None:
                    raise ValueError(
                        f"SAMPLE_PTS_MISMATCH:extra_raw_frame_at_{frames_read}"
                    )
                pts, pts_time, ts_human = timing
                image = Image.frombytes(
                    "RGB", (stream_info.width, stream_info.height), buf
                )
                frames_read += 1
                _put_frame(
                    RawSampledFrame(
                        pts=pts,
                        pts_time=pts_time,
                        timebase_num=stream_info.timebase_num,
                        timebase_den=stream_info.timebase_den,
                        timestamp_human=ts_human,
                        image=image,
                    )
                )
            # Drain remaining pts_queue entries to verify exact 1-to-1 parity.
            leftover = pts_queue.get()
            if isinstance(leftover, Exception):
                raise leftover
            if leftover is not None:
                raise ValueError(
                    f"SAMPLE_PTS_MISMATCH:extra_showinfo_after_{frames_read}"
                )
            returncode = proc.wait()
            if returncode != 0 and not stop_event.is_set():
                tail = "".join(stderr_lines[-10:])
                raise subprocess.CalledProcessError(returncode, cmd, stderr=tail)
            if frames_read > 0 and not timebase_seen:
                raise ValueError("FILTER_TIMEBASE_MISSING")
            _put_frame(None)
        except Exception as exc:  # noqa: BLE001
            _put_frame(exc)

    stderr_thread = threading.Thread(target=_read_stderr, daemon=True)
    stdout_thread = threading.Thread(target=_read_stdout, daemon=True)
    stderr_thread.start()
    stdout_thread.start()

    try:
        while True:
            item = frame_queue.get()
            if item is None:
                break
            if isinstance(item, Exception):
                raise item
            yield item
    finally:
        stop_event.set()
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2.0)
        try:
            proc.stdout.close()
        except OSError:
            pass
        try:
            proc.stderr.close()
        except OSError:
            pass
        stderr_thread.join(timeout=2.0)
        stdout_thread.join(timeout=2.0)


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


def make_thumbnail(
    src_png: Path,
    dst_jpg: Path,
    *,
    max_side: int = DEFAULT_THUMBNAIL_MAX_SIDE,
    quality: int = DEFAULT_THUMBNAIL_QUALITY,
) -> None:
    """Retain one small JPEG inspection thumbnail.  Never upscales; never mutates source."""
    src_png = Path(src_png)
    dst_jpg = Path(dst_jpg)
    if not src_png.is_file():
        raise ValueError(f"THUMBNAIL_SOURCE_MISSING:{src_png.name}")
    with Image.open(src_png) as image:
        make_thumbnail_from_image(image, dst_jpg, max_side=max_side, quality=quality)
