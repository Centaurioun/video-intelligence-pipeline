"""Verified on-demand preview FFmpeg command construction and showinfo PTS probing."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path


def window_timing_bounds(window: dict) -> tuple[int, int, int, int] | None:
    start_pts = int(window["start_pts"])
    end_pts_exclusive = int(window["end_pts_exclusive"])
    tb_num = int(window["timebase_num"])
    tb_den = int(window["timebase_den"])
    if tb_num <= 0 or tb_den <= 0:
        return None
    if end_pts_exclusive <= start_pts:
        return None
    return start_pts, end_pts_exclusive, tb_num, tb_den


def format_floored_seek_seconds(start_pts: int, tb_num: int, tb_den: int) -> str:
    micros = max(0, (start_pts * tb_num * 1_000_000) // tb_den)
    return f"{micros // 1_000_000}.{micros % 1_000_000:06d}"


def build_on_demand_ffmpeg_cmd(
    ffmpeg: str,
    copy_path: Path,
    window: dict,
) -> list[str] | None:
    bounds = window_timing_bounds(window)
    if bounds is None:
        return None
    start_pts, _end_pts_exclusive, tb_num, tb_den = bounds
    seek_sec_str = format_floored_seek_seconds(start_pts, tb_num, tb_den)
    stream_idx = int(window["stream_index"])
    return [
        ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-copyts",
        "-protocol_whitelist", "file",
        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
        "-i", str(copy_path),
        "-ss", seek_sec_str,
        "-map", f"0:{stream_idx}",
        "-vf", f"select='gte(pts,{start_pts})',showinfo",
        "-fps_mode", "passthrough",
        "-frames:v", "1",
        "-threads", "1",
        "-f", "image2pipe",
        "-vcodec", "png",
        "pipe:1",
    ]


def _showinfo_lines(stderr_bytes: bytes) -> str:
    decoded = stderr_bytes.decode(errors="replace").splitlines()
    return "\n".join(line for line in decoded if line.startswith("[Parsed_showinfo_"))


def _timebase_matches(lines: str, tb_num: int, tb_den: int) -> bool:
    from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE

    bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
    if not bases:
        return False
    expected_tb = Fraction(tb_num, tb_den)
    try:
        return all(Fraction(base) == expected_tb for base in bases)
    except (ValueError, ZeroDivisionError):
        return False


def _single_frame_pts(lines: str) -> int | None:
    from persistent_local_index.media import SHOWINFO_FRAME_TIMING

    matches = list(SHOWINFO_FRAME_TIMING.finditer(lines))
    if len(matches) != 1:
        return None
    raw_pts = matches[0].group("pts")
    if raw_pts is None:
        return None
    try:
        return int(raw_pts)
    except ValueError:
        return None


def parse_verified_showinfo_pts(stderr_bytes: bytes, window: dict) -> int | None:
    bounds = window_timing_bounds(window)
    if bounds is None:
        return None
    start_pts, end_pts_exclusive, tb_num, tb_den = bounds
    lines = _showinfo_lines(stderr_bytes)
    if not _timebase_matches(lines, tb_num, tb_den):
        return None
    decoded_pts = _single_frame_pts(lines)
    if decoded_pts is None:
        return None
    if not (start_pts <= decoded_pts < end_pts_exclusive):
        return None
    return decoded_pts


def extract_verified_frame(
    proc,
    window: dict,
) -> tuple[bytes, int] | None:
    if proc.returncode != 0 or not proc.stdout:
        return None
    decoded_pts = parse_verified_showinfo_pts(proc.stderr or b"", window)
    if decoded_pts is None:
        return None
    return proc.stdout, decoded_pts


def _has_valid_dimensions(record, max_pixels: int) -> bool:
    if record.width <= 0 or record.height <= 0:
        return False
    return record.width * record.height <= max_pixels


def _matches_window_timing(record, window: dict) -> bool:
    same_tb = (
        int(record.timebase_num) == int(window["timebase_num"])
        and int(record.timebase_den) == int(window["timebase_den"])
    )
    if not same_tb:
        return False
    return int(window["start_pts"]) <= int(record.pts) < int(window["end_pts_exclusive"])


def is_verified_preview_record(record, window: dict, max_pixels: int) -> bool:
    if not record.sample_id or not _has_valid_dimensions(record, max_pixels):
        return False
    return _matches_window_timing(record, window)
