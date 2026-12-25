"""Pure request, limits, and ffprobe stream metadata validation helpers."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil

from ._preview_showinfo_parser import MAX_SAFE_PTS

_HEX_CHARS = frozenset("0123456789abcdef")


def _is_valid_sha256(sha: object) -> bool:
    if type(sha) is not str or len(sha) != 64:
        return False
    return set(sha).issubset(_HEX_CHARS)


def _validate_pts_bounds(start_pts: int, end_pts_exclusive: int) -> str | None:
    if abs(start_pts) > MAX_SAFE_PTS or abs(end_pts_exclusive) > MAX_SAFE_PTS:
        return "PTS_RANGE_UNSUPPORTED"
    return "EMPTY_OR_INVALID_WINDOW" if end_pts_exclusive <= start_pts else None


def _validate_timing_bounds(req) -> str | None:
    if req.stream_index < 0:
        return "INVALID_STREAM_INDEX"
    if req.timebase_num <= 0 or req.timebase_den <= 0:
        return "INVALID_TIMEBASE"
    return _validate_pts_bounds(req.start_pts, req.end_pts_exclusive)


def validate_request(req) -> str | None:
    if not isinstance(req.source_path, Path):
        return "INVALID_SOURCE_PATH"
    if not _is_valid_sha256(req.expected_sha256):
        return "INVALID_EXPECTED_SHA256"
    ints = (
        req.stream_index, req.start_pts, req.end_pts_exclusive,
        req.timebase_num, req.timebase_den,
    )
    if not all(type(v) is int for v in ints):
        return "INVALID_TIMING_TYPE"
    return _validate_timing_bounds(req)


def _is_positive_finite(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value) and value > 0


def validate_limits(limits) -> str | None:
    if not _is_positive_finite(limits.timeout_seconds):
        return "INVALID_LIMITS"
    vals = (
        limits.max_stdout_bytes, limits.max_stderr_bytes,
        limits.max_decoded_pixels, limits.max_output_width, limits.max_output_height,
    )
    return None if all(type(v) is int and v > 0 for v in vals) else "INVALID_LIMITS"


def _resolve_one_binary(explicit: str | None, env_key: str, default_name: str) -> str | None:
    if explicit:
        return explicit
    return os.environ.get(env_key) or shutil.which(default_name)


def resolve_binaries(ffmpeg: str | None, ffprobe: str | None) -> tuple[str, str] | None:
    ff = _resolve_one_binary(ffmpeg, "VIP_FFMPEG", "ffmpeg")
    fp = _resolve_one_binary(ffprobe, "VIP_FFPROBE", "ffprobe")
    return (ff, fp) if (ff and fp) else None


def _probe_timebase_ok(raw_tb: object, tb_num: int, tb_den: int) -> bool:
    if not isinstance(raw_tb, str) or "/" not in raw_tb:
        return False
    n_txt, d_txt = raw_tb.split("/", 1)
    try:
        n_val, d_val = int(n_txt), int(d_txt)
    except ValueError:
        return False
    if n_val <= 0 or d_val <= 0:
        return False
    return n_val * tb_den == tb_num * d_val


def _probe_dims_within_limits(width: int, height: int, limits) -> str | None:
    if width > limits.max_output_width or height > limits.max_output_height:
        return "OUTPUT_DIMENSIONS_EXCEEDED"
    return "DECODED_PIXELS_EXCEEDED" if width * height > limits.max_decoded_pixels else None


def _probe_dims_ok(width: object, height: object, limits) -> str | None:
    if type(width) is not int or type(height) is not int:
        return "PROBE_DIMENSIONS_MISSING"
    if width <= 0 or height <= 0:
        return "PROBE_DIMENSIONS_INVALID"
    return _probe_dims_within_limits(width, height, limits)


def _parse_single_stream(raw_json: bytes) -> dict | str:
    try:
        streams = json.loads(raw_json.decode("utf-8")).get("streams") or []
    except (UnicodeDecodeError, ValueError, AttributeError):
        return "PROBE_METADATA_INVALID"
    if len(streams) != 1 or not isinstance(streams[0], dict):
        return "STREAM_NOT_FOUND"
    return streams[0]


def validate_probed_stream(raw_json: bytes, req, limits) -> str | None:
    stream = _parse_single_stream(raw_json)
    if isinstance(stream, str):
        return stream
    if stream.get("index") != req.stream_index or stream.get("codec_type") != "video":
        return "STREAM_TYPE_OR_INDEX_MISMATCH"
    if not _probe_timebase_ok(stream.get("time_base"), req.timebase_num, req.timebase_den):
        return "TIMEBASE_MISMATCH"
    return _probe_dims_ok(stream.get("width"), stream.get("height"), limits)
