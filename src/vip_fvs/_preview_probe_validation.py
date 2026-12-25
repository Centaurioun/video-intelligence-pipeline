"""Pure request, limits, and ffprobe stream/format metadata validation helpers."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil

from ._preview_showinfo_parser import MAX_SAFE_PTS

_HEX_CHARS = frozenset("0123456789abcdef")
_ISOBMFF_FORMAT_TOKENS = frozenset({"mov", "mp4", "m4a", "3gp", "3g2", "mj2"})


def _is_valid_sha256(sha: object) -> bool:
    if type(sha) is not str or len(sha) != 64:
        return False
    return set(sha).issubset(_HEX_CHARS)


def _validate_timing_bounds(req) -> str | None:
    if req.stream_index < 0:
        return "INVALID_STREAM_INDEX"
    if req.timebase_num <= 0 or req.timebase_den <= 0:
        return "INVALID_TIMEBASE"
    if max(abs(req.start_pts), abs(req.end_pts_exclusive)) > MAX_SAFE_PTS:
        return "PTS_RANGE_UNSUPPORTED"
    return "EMPTY_OR_INVALID_WINDOW" if req.end_pts_exclusive <= req.start_pts else None


def validate_request(req) -> str | None:
    if not isinstance(req.source_path, Path):
        return "INVALID_SOURCE_PATH"
    if not _is_valid_sha256(req.expected_sha256):
        return "INVALID_EXPECTED_SHA256"
    ints = (req.stream_index, req.start_pts, req.end_pts_exclusive, req.timebase_num, req.timebase_den)
    return _validate_timing_bounds(req) if all(type(v) is int for v in ints) else "INVALID_TIMING_TYPE"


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
        limits.max_source_bytes, limits.max_temp_bytes, limits.staging_chunk_bytes,
        limits.max_scan_depth, limits.max_scan_boxes, limits.max_scan_bytes,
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
    try:
        n_val, d_val = (int(part) for part in raw_tb.split("/", 1))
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


def _decode_probe_json(raw_json: bytes) -> dict | None:
    try:
        payload = json.loads(raw_json.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def is_isobmff_demuxer(format_name: str) -> bool:
    """Return True iff ffprobe's identified demuxer format_name is ISO-BMFF/MOV."""
    tokens = {tok.strip().lower() for tok in format_name.split(",") if tok.strip()}
    return bool(tokens & _ISOBMFF_FORMAT_TOKENS)


def extract_probed_demuxer(raw_json: bytes) -> tuple[dict, bool] | str:
    """Parse ffprobe JSON and return ``(payload, is_isobmff)`` or refusal code."""
    payload = _decode_probe_json(raw_json)
    if payload is None:
        return "PROBE_METADATA_INVALID"
    fmt = payload.get("format")
    name = fmt.get("format_name") if isinstance(fmt, dict) else None
    if not isinstance(name, str) or not name.strip():
        return "PROBE_METADATA_INVALID"
    return payload, is_isobmff_demuxer(name)


def validate_probed_payload(payload: dict, req, limits) -> str | None:
    """Validate stream index, codec_type, rational timebase, and dimensions."""
    streams = payload.get("streams") or []
    if len(streams) != 1 or not isinstance(streams[0], dict):
        return "STREAM_NOT_FOUND"
    stream = streams[0]
    if stream.get("index") != req.stream_index or stream.get("codec_type") != "video":
        return "STREAM_TYPE_OR_INDEX_MISMATCH"
    if not _probe_timebase_ok(stream.get("time_base"), req.timebase_num, req.timebase_den):
        return "TIMEBASE_MISMATCH"
    return _probe_dims_ok(stream.get("width"), stream.get("height"), limits)


def validate_probed_stream(raw_json: bytes, req, limits) -> tuple[str | None, bool]:
    """Validate ffprobe stream/format JSON and return ``(error_code, is_isobmff)``."""
    parsed = extract_probed_demuxer(raw_json)
    if isinstance(parsed, str):
        return parsed, False
    payload, is_iso = parsed
    return validate_probed_payload(payload, req, limits), is_iso
