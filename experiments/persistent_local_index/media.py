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
    thumbnail_path: Path | None = None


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


def _ffmpeg_jpeg_qscale(quality: int) -> int:
    """Map Pillow-style JPEG quality (1..100) to FFmpeg MJPEG -q:v (31..2)."""
    return max(2, min(31, round(31 - (quality / 100.0) * 29)))


def sample_one_pass(
    video: Path,
    every_seconds: float,
    staging_dir: Path,
    *,
    stream_index: int | None = None,
    stream_info: StreamInfo | None = None,
    thumbnail_dir: Path | None = None,
    thumbnail_max_side: int = DEFAULT_THUMBNAIL_MAX_SIDE,
    thumbnail_quality: int = DEFAULT_THUMBNAIL_QUALITY,
) -> list[SampledFrame]:
    """ONE sequential decode: select ~one real frame per interval and measure its PTS.

    Selection uses the filter's source-native presentation time ``t``; the
    selected frame's PTS is read back from the same filter chain, so pixels and
    PTS are bound to the same decoded frame.  When ``thumbnail_dir`` is
    provided, ``showinfo`` precedes ``split`` so emitted PNGs, scaled JPEG
    thumbnails (never upscaled), and integer PTS values bind to the exact same
    decoded frame.
    """
    video = Path(video)
    staging_dir = Path(staging_dir)
    if (isinstance(every_seconds, bool) or not isinstance(every_seconds, (int, float))
            or not math.isfinite(every_seconds) or every_seconds <= 0):
        raise ValueError(f"INVALID_SAMPLING_INTERVAL:{every_seconds!r}")
    if stream_info is not None:
        if (not isinstance(stream_info, StreamInfo)
                or isinstance(stream_info.stream_index, bool)
                or not isinstance(stream_info.stream_index, int)
                or stream_info.stream_index < 0
                or stream_info.timebase_num <= 0
                or stream_info.timebase_den <= 0):
            raise ValueError("INVALID_STREAM_INFO")
        if stream_index is not None and stream_info.stream_index != stream_index:
            raise ValueError(
                f"STREAM_INFO_INDEX_MISMATCH:{stream_info.stream_index}!={stream_index}"
            )
        info = stream_info
    else:
        info = (
            probe_stream(video, stream_index=stream_index)
            if stream_index is not None else probe_stream(video)
        )

    staging_dir.mkdir(parents=True, exist_ok=True)
    for stale in staging_dir.glob("s_*.png"):
        stale.unlink()

    if thumbnail_dir is not None:
        if (isinstance(thumbnail_max_side, bool)
                or not isinstance(thumbnail_max_side, int)
                or thumbnail_max_side < 1):
            raise ValueError(f"INVALID_THUMBNAIL_MAX_SIDE:{thumbnail_max_side!r}")
        if (isinstance(thumbnail_quality, bool)
                or not isinstance(thumbnail_quality, int)
                or not (1 <= thumbnail_quality <= 100)):
            raise ValueError(f"INVALID_THUMBNAIL_QUALITY:{thumbnail_quality!r}")
        thumbnail_dir = Path(thumbnail_dir)
        thumbnail_dir.mkdir(parents=True, exist_ok=True)
        for stale in thumbnail_dir.glob("t_*.jpg"):
            stale.unlink()

        qscale = _ffmpeg_jpeg_qscale(thumbnail_quality)
        filter_complex = (
            f"[0:{info.stream_index}]"
            f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{every_seconds})',"
            f"showinfo,split=2[full][thumb_in];"
            f"[thumb_in]scale=w='min(iw,{thumbnail_max_side})':h='min(ih,{thumbnail_max_side})':"
            f"force_original_aspect_ratio=decrease:flags=lanczos[thumb]"
        )
        cmd = [
            "ffmpeg", "-v", "info", "-i", str(video),
            "-filter_complex", filter_complex,
            "-map", "[full]", "-fps_mode", "passthrough", "-y", str(staging_dir / "s_%06d.png"),
            "-map", "[thumb]", "-fps_mode", "passthrough", "-q:v", str(qscale), "-y",
            str(thumbnail_dir / "t_%06d.jpg"),
        ]
    else:
        expression = (
            "select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,%s)',showinfo"
            % every_seconds
        )
        cmd = [
            "ffmpeg", "-v", "info", "-i", str(video), "-map", f"0:{info.stream_index}",
            "-vf", expression, "-fps_mode", "passthrough", "-y", str(staging_dir / "s_%06d.png"),
        ]

    completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
    images = sorted(staging_dir.glob("s_*.png"))
    if not images:
        raise ValueError("NO_SAMPLES")

    thumbnails: list[Path | None]
    if thumbnail_dir is not None:
        emitted_thumbnails = sorted(thumbnail_dir.glob("t_*.jpg"))
        if len(emitted_thumbnails) != len(images):
            raise ValueError(
                f"SAMPLE_THUMBNAIL_MISMATCH:{len(images)}!={len(emitted_thumbnails)}"
            )
        thumbnails = list(emitted_thumbnails)
    else:
        thumbnails = [None] * len(images)

    filter_timebases = SHOWINFO_CONFIG_TIMEBASE.findall(completed.stderr)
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
    matches = list(SHOWINFO_FRAME_TIMING.finditer(completed.stderr))
    if len(matches) != len(images):
        raise ValueError(f"SAMPLE_PTS_MISMATCH:{len(images)}!={len(matches)}")

    frames: list[SampledFrame] = []
    for image_path, thumb_path, match in zip(images, thumbnails, matches):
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
        tolerance = min(max(1e-6, abs(pts_time) * 1e-5),
                        0.49 * info.timebase_num / info.timebase_den)
        if pts < 0 or abs(float(reconstructed - exact_time)) > tolerance:
            raise ValueError(
                f"SAMPLE_PTS_ROUNDTRIP_FAILED:{pts_time}:{pts}:"
                f"{info.timebase_num}/{info.timebase_den}"
            )
        if frames and pts == frames[-1].pts:
            raise ValueError(f"DUPLICATE_PTS:{pts}")
        if frames and pts < frames[-1].pts:
            raise ValueError(f"NON_MONOTONIC_PTS:{pts}<{frames[-1].pts}")
        frames.append(
            SampledFrame(
                pts=pts,
                pts_time=pts_time,
                timebase_num=info.timebase_num,
                timebase_den=info.timebase_den,
                timestamp_human=readable_timestamp(pts, info.timebase_num, info.timebase_den),
                image_path=image_path,
                thumbnail_path=thumb_path,
            )
        )
    return frames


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
