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
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from PIL import Image

#: `showinfo` emits source-native presentation times; capture them in order.
SHOWINFO_PTS_TIME = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")
SHOWINFO_CONFIG_TIMEBASE = re.compile(r"config in time_base:\s*([^\s,]+)")
SHOWINFO_FRAME_TIMING = re.compile(r"(?:(?<!\w)pts:\s*(?P<pts>[^\s]+)\s+)?(?<!\w)pts_time:\s*(?P<pts_time>[^\s]+)")
SHOWINFO_FRAME_SIZE = re.compile(r"(?<!\w)s:(?P<width>[0-9]+)x(?P<height>[0-9]+)")

#: Full-frame enumeration is a *test-only* ground truth, never an operational path.
FORBIDDEN_ENUMERATION_FLAG = "-show_frames"

DEFAULT_THUMBNAIL_MAX_SIDE = 160
DEFAULT_THUMBNAIL_QUALITY = 70
DEFAULT_PROBE_TIMEOUT_SECONDS = 30.0
DEFAULT_SAMPLE_TIMEOUT_SECONDS = 300.0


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
class RawRGBFrame:
    index: int
    pts: int
    pts_time: float
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    width: int
    height: int
    rgb_bytes: bytes

    def to_pil_image(self) -> Image.Image:
        return Image.frombytes("RGB", (self.width, self.height), self.rgb_bytes)


@dataclass(frozen=True)
class _ParsedFrameTiming:
    pts: int
    pts_time: float
    timestamp_human: str
    width: int | None
    height: int | None


class _StreamEOF:
    pass


@dataclass(frozen=True)
class _StreamError:
    exc: Exception


_EOF_SENTINEL = _StreamEOF()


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


def _validate_timeout(timeout: float) -> float:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError(f"INVALID_TIMEOUT:{timeout!r}")
    value = float(timeout)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"INVALID_TIMEOUT:{timeout!r}")
    return value


def _run_probe(video: Path, stream_index: int | None, timeout: float) -> dict:
    try:
        completed = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v" if stream_index is not None else "v:0", "-show_entries",
             "stream=index,codec_type,time_base,width,height,codec_name,duration",
             "-of", "json", str(video)],
            capture_output=True, text=True, check=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("MEDIA_PROBE_TIMEOUT") from exc
    return json.loads(completed.stdout)


def probe_stream(
    video: Path, *, stream_index: int | None = None, timeout: float = DEFAULT_PROBE_TIMEOUT_SECONDS
) -> StreamInfo:
    """Cheap stream-metadata probe.  Never enumerates frames."""
    video = Path(video)
    if stream_index is not None and (isinstance(stream_index, bool) or not isinstance(stream_index, int) or stream_index < 0):
        raise ValueError(f"INVALID_STREAM_INDEX:{stream_index!r}")
    probe_timeout = _validate_timeout(timeout)
    payload = _run_probe(video, stream_index, probe_timeout)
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


def _resolve_stream_info(
    video: Path,
    *,
    stream_index: int | None = None,
    stream_info: StreamInfo | None = None,
) -> StreamInfo:
    if stream_info is not None:
        if not isinstance(stream_info, StreamInfo):
            raise ValueError(f"INVALID_STREAM_INFO:{type(stream_info).__name__}")
        if stream_index is not None and stream_info.stream_index != stream_index:
            raise ValueError(
                f"STREAM_INDEX_MISMATCH:{stream_info.stream_index}!={stream_index}"
            )
        if stream_info.timebase_num <= 0 or stream_info.timebase_den <= 0:
            raise ValueError(
                f"UNSUPPORTED_TIMEBASE:{stream_info.timebase_num}/{stream_info.timebase_den}"
            )
        return stream_info
    return (
        probe_stream(video, stream_index=stream_index)
        if stream_index is not None
        else probe_stream(video)
    )


def _validate_sampling_interval(every_seconds: float) -> None:
    if (
        isinstance(every_seconds, bool)
        or not isinstance(every_seconds, (int, float))
        or not math.isfinite(every_seconds)
        or every_seconds <= 0
    ):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")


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


def _validate_filter_timebase_value(raw_timebase: str, info: StreamInfo) -> None:
    try:
        n, d = (int(value) for value in raw_timebase.split("/", 1))
    except (ValueError, TypeError):
        raise ValueError(f"FILTER_TIMEBASE_INVALID:{raw_timebase!r}")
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
        _validate_filter_timebase_value(raw_timebase, info)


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


def _parse_frame_timing(
    match: re.Match[str],
    info: StreamInfo,
    last_pts: int | None,
    *,
    legacy_format: bool = False,
    line: str | None = None,
) -> _ParsedFrameTiming:
    pts, reconstructed = _sample_timing(match, info, legacy_format)
    if last_pts is not None and pts == last_pts:
        raise ValueError(f"DUPLICATE_PTS:{pts}")
    if last_pts is not None and pts < last_pts:
        raise ValueError(f"NON_MONOTONIC_PTS:{pts}<{last_pts}")

    width: int | None = None
    height: int | None = None
    if line is not None:
        size_match = SHOWINFO_FRAME_SIZE.search(line)
        if size_match is not None:
            width = int(size_match.group("width"))
            height = int(size_match.group("height"))
    return _ParsedFrameTiming(
        pts=pts,
        pts_time=float(reconstructed),
        timestamp_human=readable_timestamp(pts, info.timebase_num, info.timebase_den),
        width=width,
        height=height,
    )


def _select_showinfo_expression(every_seconds: float) -> str:
    # Select on a relative clock while retaining source-native PTS in showinfo.
    # Subtract integer-domain origins before scaling to avoid cancellation
    # when a stream begins far from zero.
    return (
        "select='isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
        "(prev_selected_pts-start_pts)*TB\\,%s)',showinfo" % every_seconds
    )


def _read_exact(stream, size: int) -> bytes:
    """Read exactly ``size`` bytes, returning b'' on clean EOF or short bytes on truncation."""
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _run_sample_ffmpeg(
    cmd: list[str], staging_dir: Path, timeout: float
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            cmd, capture_output=True, text=True, check=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        for stale in staging_dir.glob("s_*.png"):
            stale.unlink(missing_ok=True)
        raise ValueError("MEDIA_SAMPLING_TIMEOUT") from exc


def sample_one_pass(
    video: Path,
    every_seconds: float,
    staging_dir: Path,
    *,
    stream_index: int | None = None,
    stream_info: StreamInfo | None = None,
    timeout: float = DEFAULT_SAMPLE_TIMEOUT_SECONDS,
) -> list[SampledFrame]:
    """ONE sequential decode: select ~one real frame per interval and measure its PTS.

    Selection uses the filter's source-native presentation time ``t``; the
    selected frame's PTS is read back from the same filter chain, so pixels and
    PTS are bound to the same decoded frame.
    """
    video = Path(video)
    staging_dir = Path(staging_dir)
    _validate_sampling_interval(every_seconds)
    sample_timeout = _validate_timeout(timeout)
    info = _resolve_stream_info(video, stream_index=stream_index, stream_info=stream_info)
    staging_dir.mkdir(parents=True, exist_ok=True)
    for stale in staging_dir.glob("s_*.png"):
        stale.unlink()

    expression = _select_showinfo_expression(every_seconds)
    completed = _run_sample_ffmpeg(
        ["ffmpeg", "-v", "info", "-copyts", "-i", str(video), "-map", f"0:{info.stream_index}", "-vf", expression,
         "-fps_mode", "passthrough", "-y", str(staging_dir / "s_%06d.png")],
        staging_dir,
        sample_timeout,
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
        timing = _parse_frame_timing(match, info, last_pts, legacy_format=legacy_format)
        last_pts = timing.pts
        frames.append(
            SampledFrame(
                pts=timing.pts,
                pts_time=timing.pts_time,
                timebase_num=info.timebase_num,
                timebase_den=info.timebase_den,
                timestamp_human=timing.timestamp_human,
                image_path=image_path,
            )
        )
    return frames


def stream_one_pass_rgb(
    video: Path,
    every_seconds: float,
    *,
    stream_index: int | None = None,
    stream_info: StreamInfo | None = None,
) -> Iterator[RawRGBFrame]:
    """ONE sequential decode streaming raw RGB24 bytes on stdout with lockstep showinfo PTS."""
    video = Path(video)
    _validate_sampling_interval(every_seconds)
    info = _resolve_stream_info(video, stream_index=stream_index, stream_info=stream_info)

    expression = _select_showinfo_expression(every_seconds)
    cmd = [
        "ffmpeg", "-v", "info", "-copyts", "-i", str(video),
        "-map", f"0:{info.stream_index}",
        "-vf", expression,
        "-fps_mode", "passthrough",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.stdout is None or proc.stderr is None:  # pragma: no cover - defensive
        proc.kill()
        proc.wait()
        raise RuntimeError("FFMPEG_PIPE_UNAVAILABLE")

    timing_queue: queue.Queue[_ParsedFrameTiming | _StreamEOF | _StreamError] = queue.Queue()
    stderr_lines: list[str] = []
    saw_timebase = False
    timing_count = 0

    def _read_stderr() -> None:
        nonlocal saw_timebase, timing_count
        last_pts: int | None = None
        legacy_format = False
        banner_checked = False
        try:
            for raw_line in iter(proc.stderr.readline, b""):
                line = raw_line.decode("utf-8", errors="replace")
                stderr_lines.append(line)
                if not banner_checked and "ffmpeg version " in line:
                    legacy_format = _uses_legacy_showinfo_format(line)
                    banner_checked = True
                for raw_tb in SHOWINFO_CONFIG_TIMEBASE.findall(line):
                    _validate_filter_timebase_value(raw_tb, info)
                    saw_timebase = True
                for match in SHOWINFO_FRAME_TIMING.finditer(line):
                    timing = _parse_frame_timing(
                        match, info, last_pts, legacy_format=legacy_format, line=line
                    )
                    last_pts = timing.pts
                    timing_count += 1
                    timing_queue.put(timing)
        except Exception as exc:  # noqa: BLE001
            timing_queue.put(_StreamError(exc))
            return
        timing_queue.put(_EOF_SENTINEL)

    stderr_thread = threading.Thread(target=_read_stderr, name="ffmpeg-showinfo-reader", daemon=True)
    stderr_thread.start()

    frame_count = 0
    try:
        while True:
            item = timing_queue.get()
            if isinstance(item, _StreamError):
                raise item.exc
            if isinstance(item, _StreamEOF):
                break

            width = item.width if item.width is not None else info.width
            height = item.height if item.height is not None else info.height
            if width <= 0 or height <= 0:
                raise ValueError(f"INVALID_FRAME_DIMENSIONS:{width}x{height}")
            expected_bytes = width * height * 3
            raw_bytes = _read_exact(proc.stdout, expected_bytes)
            if len(raw_bytes) == 0:
                returncode = proc.wait()
                stderr_thread.join(timeout=5.0)
                if returncode != 0:
                    raise subprocess.CalledProcessError(
                        returncode, cmd, stderr="".join(stderr_lines)
                    )
                raise ValueError(f"SAMPLE_PTS_MISMATCH:{frame_count}!={timing_count}")
            if len(raw_bytes) != expected_bytes:
                raise ValueError(
                    f"TRUNCATED_RAW_FRAME:expected={expected_bytes}:actual={len(raw_bytes)}"
                )

            yield RawRGBFrame(
                index=frame_count,
                pts=item.pts,
                pts_time=item.pts_time,
                timebase_num=info.timebase_num,
                timebase_den=info.timebase_den,
                timestamp_human=item.timestamp_human,
                width=width,
                height=height,
                rgb_bytes=raw_bytes,
            )
            frame_count += 1

        # Verify no trailing stdout bytes exist beyond showinfo frame timings.
        trailing = proc.stdout.read(1)
        stderr_thread.join(timeout=5.0)
        returncode = proc.wait()
        if returncode != 0:
            raise subprocess.CalledProcessError(
                returncode, cmd, stderr="".join(stderr_lines)
            )
        if frame_count == 0:
            raise ValueError("NO_SAMPLES")
        if not saw_timebase:
            raise ValueError("FILTER_TIMEBASE_MISSING")
        if trailing:
            raise ValueError(f"SAMPLE_PTS_MISMATCH:extra_stdout_bytes_after={frame_count}")
        if frame_count != timing_count:
            raise ValueError(f"SAMPLE_PTS_MISMATCH:{frame_count}!={timing_count}")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:  # pragma: no cover - defensive
                proc.kill()
                proc.wait(timeout=5.0)
        try:
            proc.stdout.close()
        except Exception:  # pragma: no cover - defensive
            pass
        stderr_thread.join(timeout=5.0)
        try:
            proc.stderr.close()
        except Exception:  # pragma: no cover - defensive
            pass


def make_thumbnail_from_image(
    image: Image.Image,
    dst_jpg: Path,
    *,
    max_side: int = DEFAULT_THUMBNAIL_MAX_SIDE,
    quality: int = DEFAULT_THUMBNAIL_QUALITY,
) -> None:
    """Save one small JPEG inspection thumbnail from an in-memory PIL Image."""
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
