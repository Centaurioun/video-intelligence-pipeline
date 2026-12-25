"""Bounded ISO-BMFF (MP4/MOV) edit-list (elst) scanner.

Container applicability is established by the caller from demuxer identification
on the staged source (not filename extension or an initial ``ftyp`` box). Any
malformed, truncated, ambiguous, or budget-exceeding box structure is refused
fail-closed rather than treated as successful qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct
import time
from typing import Callable

_CONTAINER_BOXES = frozenset({b"moov", b"trak", b"edts"})


@dataclass(frozen=True)
class ScanBudget:
    max_depth: int = 8
    max_boxes: int = 4096
    max_inspected_bytes: int = 1 << 20
    deadline: float | None = None
    cancelled: Callable[[], bool] | None = None


@dataclass
class _ScanState:
    budget: ScanBudget
    boxes_seen: int = 0
    bytes_read: int = 0
    seen_moov: bool = False


def _check_control(state: _ScanState) -> str | None:
    if state.budget.cancelled and state.budget.cancelled():
        return "CANCELLED"
    if state.budget.deadline is not None and time.monotonic() >= state.budget.deadline:
        return "TIMEOUT_EXCEEDED"
    return None


def _count_box(state: _ScanState) -> str | None:
    ctrl = _check_control(state)
    if ctrl is not None:
        return ctrl
    state.boxes_seen += 1
    return "CONTAINER_SCAN_LIMIT_EXCEEDED" if state.boxes_seen > state.budget.max_boxes else None


def _read_bounded(handle, count: int, state: _ScanState) -> bytes | str:
    if state.bytes_read + count > state.budget.max_inspected_bytes:
        return "CONTAINER_SCAN_LIMIT_EXCEEDED"
    data = handle.read(count)
    state.bytes_read += len(data)
    return data


def _is_allowed_elst(entries: list[tuple[int, int, int]]) -> bool:
    if len(entries) == 1:
        return entries[0][0] >= 0
    # Standard MP4 nonzero-origin offset: leading empty dwell (-1) + single media segment (>= 0).
    return entries[0][0] == -1 and entries[1][0] >= 0


def _validate_elst_entries(body: bytes, version: int, count: int) -> str | None:
    fmt, stride = (">IihH", 12) if version == 0 else (">QqhH", 20)
    entries = [struct.unpack_from(fmt, body, idx * stride)[1:] for idx in range(count)]
    if any(rate_int != 1 or rate_frac != 0 for _, rate_int, rate_frac in entries):
        return "UNSUPPORTED_EDIT_LIST"
    return None if _is_allowed_elst(entries) else "UNSUPPORTED_EDIT_LIST"


def _check_elst_version_len(hdr: bytes, box_len: int) -> tuple[int, int, int] | str:
    version, count = hdr[0], struct.unpack_from(">I", hdr, 4)[0]
    if version not in (0, 1):
        return "UNSUPPORTED_EDIT_LIST"
    stride = 12 if version == 0 else 20
    return (version, count, stride) if box_len == 8 + count * stride else "MALFORMED_EDIT_LIST"


def _read_elst_header(handle, box_len: int, state: _ScanState) -> tuple[int, int, int] | str:
    if box_len < 8:
        return "MALFORMED_EDIT_LIST"
    hdr = _read_bounded(handle, 8, state)
    if isinstance(hdr, str):
        return hdr
    if len(hdr) != 8:
        return "MALFORMED_EDIT_LIST"
    return _check_elst_version_len(hdr, box_len)


def _inspect_elst_box(handle, body_start: int, box_end: int, state: _ScanState) -> str | None:
    handle.seek(body_start)
    hdr = _read_elst_header(handle, box_end - body_start, state)
    if isinstance(hdr, str):
        return hdr
    version, count, stride = hdr
    if count == 0:
        return None
    if count > 2:
        return "UNSUPPORTED_EDIT_LIST"
    body = _read_bounded(handle, count * stride, state)
    if isinstance(body, str):
        return body
    return _validate_elst_entries(body, version, count) if len(body) == count * stride else "MALFORMED_EDIT_LIST"


def _resolve_box_size(handle, raw_size: int, span: tuple[int, int], state: _ScanState) -> tuple[int, int] | str:
    pos, end = span
    if raw_size == 0:
        return end - pos, 8
    if raw_size != 1:
        return raw_size, 8
    ext = _read_bounded(handle, 8, state)
    if isinstance(ext, str):
        return ext
    return (struct.unpack(">Q", ext)[0], 16) if len(ext) == 8 else "MALFORMED_CONTAINER_BOX"


def _read_box_header(handle, pos: int, end: int, state: _ScanState) -> tuple[bytes, int, int] | str:
    handle.seek(pos)
    header = _read_bounded(handle, 8, state)
    if isinstance(header, str):
        return header
    if len(header) != 8:
        return "MALFORMED_CONTAINER_BOX"
    raw_size, kind = struct.unpack(">I4s", header)
    resolved = _resolve_box_size(handle, raw_size, (pos, end), state)
    if isinstance(resolved, str):
        return resolved
    size, hdr_len = resolved
    box_end = pos + size
    return (kind, pos + hdr_len, box_end) if (size >= hdr_len and box_end <= end) else "MALFORMED_CONTAINER_BOX"


def _inspect_box(handle, box: tuple[bytes, int, int], depth: int, state: _ScanState) -> str | None:
    kind, body_start, box_end = box
    if depth == 0 and kind == b"moov":
        state.seen_moov = True
    if kind == b"cmov":
        return "UNSUPPORTED_CONTAINER_STRUCTURE"
    if kind == b"elst":
        return _inspect_elst_box(handle, body_start, box_end, state)
    return _scan_box_range(handle, (body_start, box_end), depth + 1, state) if kind in _CONTAINER_BOXES else None


def _scan_one_box(handle, span: tuple[int, int], depth: int, state: _ScanState) -> int | str:
    abort = _count_box(state)
    if abort is not None:
        return abort
    box = _read_box_header(handle, span[0], span[1], state)
    if isinstance(box, str):
        return box
    err = _inspect_box(handle, box, depth, state)
    return err if err is not None else box[2]


def _scan_box_range(handle, span: tuple[int, int], depth: int, state: _ScanState) -> str | None:
    if depth > state.budget.max_depth:
        return "CONTAINER_SCAN_LIMIT_EXCEEDED"
    pos, end = span
    while pos < end:
        nxt = _scan_one_box(handle, (pos, end), depth, state)
        if isinstance(nxt, str):
            return nxt
        pos = nxt
    return None


def scan_mp4_edit_lists(path: Path, budget: ScanBudget | None = None) -> str | None:
    """Strictly scan an ISO-BMFF container for malformed boxes or unsupported edit lists."""
    state = _ScanState(budget=budget or ScanBudget())
    file_size = path.stat().st_size
    if file_size < 8:
        return "MALFORMED_CONTAINER_BOX"
    with path.open("rb") as handle:
        err = _scan_box_range(handle, (0, file_size), 0, state)
    if err is not None:
        return err
    return None if state.seen_moov else "MALFORMED_CONTAINER_BOX"
