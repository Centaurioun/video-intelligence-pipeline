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
import re
import subprocess
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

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


def _is_matching_stream_entry(candidate: object, stream_index: int) -> bool:
    if not isinstance(candidate, dict):
        return False
    candidate_index = candidate.get("index")
    return type(candidate_index) is int and candidate_index == stream_index


def _find_stream_entry(streams: object, stream_index: int) -> dict:
    if not isinstance(streams, list) or not streams:
        raise ValueError("STREAM_TIMEBASE_MISSING")
    for candidate in streams:
        if _is_matching_stream_entry(candidate, stream_index):
            return candidate
    raise ValueError(f"STREAM_INDEX_NOT_FOUND:{stream_index}")


def _parse_positive_timebase(raw_timebase: str) -> tuple[int, int]:
    try:
        num_text, den_text = raw_timebase.split("/", 1)
        num, den = int(num_text), int(den_text)
    except ValueError as exc:
        raise ValueError(f"STREAM_TIMEBASE_INVALID:{raw_timebase!r}") from exc
    if min(num, den) <= 0:
        raise ValueError(f"STREAM_TIMEBASE_INVALID:{raw_timebase!r}")
    return num, den


def _validate_probed_stream_timebase(matched_stream: dict, info: StreamInfo) -> None:
    raw_timebase = str(matched_stream.get("time_base") or "")
    num, den = _parse_positive_timebase(raw_timebase)
    if num * info.timebase_den != info.timebase_num * den:
        raise ValueError(
            f"STREAM_TIMEBASE_MISMATCH:{num}/{den}!={info.timebase_num}/{info.timebase_den}"
        )


def _parse_packet_pts(raw_pts: object) -> int | None:
    if raw_pts is None or isinstance(raw_pts, bool):
        return None
    if isinstance(raw_pts, int):
        return raw_pts if raw_pts >= 0 else None
    if isinstance(raw_pts, str) and re.fullmatch(r"[0-9]+", raw_pts):
        return int(raw_pts)
    return None


def _extract_packet_pts(packets: object) -> frozenset[int]:
    if not isinstance(packets, list):
        raise ValueError("STREAM_PTS_PACKETS_MISSING")
    stream_pts: set[int] = set()
    for packet in packets:
        if not isinstance(packet, dict):
            continue
        parsed = _parse_packet_pts(packet.get("pts"))
        if parsed is not None:
            stream_pts.add(parsed)
    return frozenset(stream_pts)


def probe_stream_pts(video: Path, info: StreamInfo) -> frozenset[int]:
    """Probe integer packet PTS values for ``info.stream_index`` via ffprobe.

    Verifies that the probed stream ``time_base`` matches ``info`` before
    returning the set of observed non-negative integer packet PTS values.
    Never invokes ``FORBIDDEN_ENUMERATION_FLAG`` (``-show_frames``).
    """
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            str(info.stream_index),
            "-show_entries",
            "stream=index,time_base:packet=pts",
            "-of",
            "json",
            str(Path(video)),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(completed.stdout)
    if not isinstance(payload, dict):
        raise ValueError("STREAM_PTS_PROBE_INVALID")
    matched_stream = _find_stream_entry(payload.get("streams"), info.stream_index)
    _validate_probed_stream_timebase(matched_stream, info)
    return _extract_packet_pts(payload.get("packets"))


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


def _validate_filter_timebases(stderr: str, info: StreamInfo) -> None:
    filter_timebases = SHOWINFO_CONFIG_TIMEBASE.findall(stderr)
    if not filter_timebases:
        raise ValueError("FILTER_TIMEBASE_MISSING")
    for raw_timebase in filter_timebases:
        try:
            n, d = (int(value) for value in raw_timebase.split("/", 1))
        except (ValueError, TypeError):
            raise ValueError(f"FILTER_TIMEBASE_INVALID:{raw_timebase!r}")
        if n <= 0 or d <= 0:
            raise ValueError(f"FILTER_TIMEBASE_INVALID:{raw_timebase!r}")
        if n * info.timebase_den != info.timebase_num * d:
            raise ValueError(f"FILTER_TIMEBASE_MISMATCH:{n}/{d}!={info.timebase_num}/{info.timebase_den}")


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


def _validate_sampling_interval(every_seconds: float) -> None:
    if (isinstance(every_seconds, bool) or not isinstance(every_seconds, (int, float))
            or not math.isfinite(every_seconds) or every_seconds <= 0):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")


def _validate_pts_ordering(pts: int, prev_pts: int | None) -> None:
    if prev_pts is None:
        return
    if pts == prev_pts:
        raise ValueError(f"DUPLICATE_PTS:{pts}")
    if pts < prev_pts:
        raise ValueError(f"NON_MONOTONIC_PTS:{pts}<{prev_pts}")


def _build_sampled_frames(
    pairs: list[tuple[Path, re.Match[str]]],
    info: StreamInfo,
    stream_pts: frozenset[int],
    legacy_format: bool,
) -> list[SampledFrame]:
    frames: list[SampledFrame] = []
    prev_pts: int | None = None
    for image_path, match in pairs:
        pts, reconstructed = _sample_timing(match, info, legacy_format)
        if pts not in stream_pts:
            raise ValueError(
                f"SAMPLE_PTS_ROUNDTRIP_FAILED:{pts}:"
                f"{info.timebase_num}/{info.timebase_den}"
            )
        _validate_pts_ordering(pts, prev_pts)
        prev_pts = pts
        frames.append(
            SampledFrame(
                pts=pts,
                pts_time=float(reconstructed),
                timebase_num=info.timebase_num,
                timebase_den=info.timebase_den,
                timestamp_human=readable_timestamp(pts, info.timebase_num, info.timebase_den),
                image_path=image_path,
            )
        )
    return frames


def sample_one_pass(
    video: Path, every_seconds: float, staging_dir: Path, *, stream_index: int | None = None
) -> list[SampledFrame]:
    """ONE sequential decode: select ~one real frame per interval and measure its PTS.

    Selection uses the filter's source-native presentation time ``t``; the
    selected frame's PTS is read back from the same filter chain, so pixels and
    PTS are bound to the same decoded frame.
    """
    video = Path(video)
    staging_dir = Path(staging_dir)
    _validate_sampling_interval(every_seconds)
    info = probe_stream(video, stream_index=stream_index) if stream_index is not None else probe_stream(video)
    staging_dir.mkdir(parents=True, exist_ok=True)
    for stale in staging_dir.glob("s_*.png"):
        stale.unlink()

    # Select on a relative clock while retaining source-native PTS in showinfo.
    # Subtract integer-domain origins before scaling to avoid cancellation
    # when a stream begins far from zero.
    expression = (
        "select='isnan(prev_selected_pts)+gte((pts-start_pts)*TB-"
        "(prev_selected_pts-start_pts)*TB\\,%s)',showinfo" % every_seconds
    )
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
    stream_pts = probe_stream_pts(video, info)
    return _build_sampled_frames(list(zip(images, matches)), info, stream_pts, legacy_format)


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
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src_png) as image:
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
