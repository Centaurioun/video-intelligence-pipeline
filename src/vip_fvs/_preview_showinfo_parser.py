"""Pure showinfo timebase and single-frame PTS attribution parser."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from fractions import Fraction
import math
import re

from persistent_local_index.media import SHOWINFO_CONFIG_TIMEBASE, SHOWINFO_FRAME_TIMING

MAX_SAFE_PTS = 1 << 53
_INT_PTS_RE = re.compile(r"-?[0-9]+")
_SHOWINFO_SIZE_RE = re.compile(r"(?<!\w)s:(?P<w>[0-9]+)x(?P<h>[0-9]+)(?!\w)")


def _rational_matches(raw: str, tb_num: int, tb_den: int) -> bool:
    if "/" not in raw:
        return False
    n_txt, d_txt = raw.split("/", 1)
    try:
        n_val, d_val = int(n_txt), int(d_txt)
    except ValueError:
        return False
    if n_val <= 0 or d_val <= 0:
        return False
    return n_val * tb_den == tb_num * d_val


def _check_timebase_lines(lines: str, tb_num: int, tb_den: int) -> str | None:
    bases = SHOWINFO_CONFIG_TIMEBASE.findall(lines)
    if not bases:
        return "TIMEBASE_MISSING"
    if not all(_rational_matches(raw, tb_num, tb_den) for raw in bases):
        return "TIMEBASE_MISMATCH"
    return None


def _parse_raw_pts(raw: str | None) -> int | str:
    if raw is None or raw == "NOPTS":
        return "MISSING_FRAME_PTS"
    if not _INT_PTS_RE.fullmatch(raw):
        return "INVALID_FRAME_PTS"
    return int(raw)


def _pair_order_error(prev: int, current: int) -> str | None:
    if current == prev:
        return "DUPLICATE_FRAME_PTS"
    return "NON_MONOTONIC_FRAME_PTS" if current < prev else None


def _classify_multi_matches(matches: list[re.Match[str]]) -> str:
    prev: int | None = None
    for match in matches:
        val = _parse_raw_pts(match.group("pts"))
        if isinstance(val, str):
            return val
        err = _pair_order_error(prev, val) if prev is not None else None
        if err is not None:
            return err
        prev = val
    return "AMBIGUOUS_MULTIPLE_FRAMES"


def _check_pts_time_consistent(raw_pts_time: str, pts: int, tb_num: int, tb_den: int) -> bool:
    try:
        pts_time_val = float(raw_pts_time)
        exact_obs = Fraction(Decimal(raw_pts_time))
    except (ValueError, InvalidOperation, ZeroDivisionError):
        return False
    if not math.isfinite(pts_time_val):
        return False
    expected = Fraction(pts * tb_num, tb_den)
    tol = max(1e-4, abs(float(expected)) * 1e-4, 0.49 * tb_num / tb_den)
    return abs(float(expected - exact_obs)) <= tol


def _extract_showinfo_size(lines: list[str], token: str) -> tuple[int, int] | str:
    matched_line = next((ln for ln in lines if token in ln), "")
    matches = list(_SHOWINFO_SIZE_RE.finditer(matched_line))
    if len(matches) != 1:
        return "SHOWINFO_DIMENSIONS_MISSING"
    width, height = int(matches[0].group("w")), int(matches[0].group("h"))
    if width <= 0 or height <= 0:
        return "SHOWINFO_DIMENSIONS_INVALID"
    return width, height


def _validate_single_match(
    match: re.Match[str],
    bounds: tuple[int, int],
    timebase: tuple[int, int],
) -> int | str:
    pts = _parse_raw_pts(match.group("pts"))
    if isinstance(pts, str):
        return pts
    if abs(pts) > MAX_SAFE_PTS:
        return "PTS_RANGE_UNSUPPORTED"
    start_pts, end_pts_exclusive = bounds
    if not (start_pts <= pts < end_pts_exclusive):
        return "PTS_OUT_OF_WINDOW"
    if not _check_pts_time_consistent(match.group("pts_time"), pts, timebase[0], timebase[1]):
        return "PTS_TIME_MISMATCH"
    return pts


def _extract_showinfo_lines(stderr_bytes: bytes) -> list[str]:
    return [
        line for line in stderr_bytes.decode(errors="replace").splitlines()
        if line.startswith("[Parsed_showinfo_")
    ]


def parse_showinfo_attribution(
    stderr_bytes: bytes,
    bounds: tuple[int, int],
    timebase: tuple[int, int],
) -> tuple[int, tuple[int, int]] | str:
    """Verify exact timebase, single frame, integer PTS bounds, pts_time, and s:WxH."""
    showinfo_lines = _extract_showinfo_lines(stderr_bytes)
    joined = "\n".join(showinfo_lines)
    tb_err = _check_timebase_lines(joined, timebase[0], timebase[1])
    if tb_err is not None:
        return tb_err
    matches = list(SHOWINFO_FRAME_TIMING.finditer(joined))
    if not matches:
        return "NO_FRAME_IN_WINDOW"
    if len(matches) > 1:
        return _classify_multi_matches(matches)
    pts = _validate_single_match(matches[0], bounds, timebase)
    if isinstance(pts, str):
        return pts
    size = _extract_showinfo_size(showinfo_lines, matches[0].group(0))
    return size if isinstance(size, str) else (pts, size)
