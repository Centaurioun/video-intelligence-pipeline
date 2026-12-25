"""ISO-BMFF (MP4/MOV) edit-list (elst) scanner."""
from __future__ import annotations

from pathlib import Path
import struct

_CONTAINER_BOXES = {b"moov", b"trak", b"edts"}


def _read_elst_entry(payload: bytes, offset: int, version: int) -> tuple[int, int, int] | None:
    fmt = ">IihH" if version == 0 else ">QqhH"
    size = 12 if version == 0 else 20
    if offset + size > len(payload):
        return None
    _seg_dur, media_time, rate_int, rate_frac = struct.unpack_from(fmt, payload, offset)
    return media_time, rate_int, rate_frac


def _entry_is_unit_rate(entry: tuple[int, int, int] | None) -> bool:
    if entry is None:
        return False
    return entry[1] == 1 and entry[2] == 0


def _is_allowed_elst(entries: list[tuple[int, int, int]]) -> bool:
    if len(entries) == 1:
        return entries[0][0] >= 0
    # Standard MP4 nonzero-origin offset: leading empty dwell (-1) + single media segment (>= 0).
    return entries[0][0] == -1 and entries[1][0] >= 0


def _validate_elst_entries(payload: bytes, version: int, count: int) -> str | None:
    stride = 12 if version == 0 else 20
    entries: list[tuple[int, int, int]] = []
    for idx in range(count):
        entry = _read_elst_entry(payload, 8 + idx * stride, version)
        if not _entry_is_unit_rate(entry):
            return "UNSUPPORTED_EDIT_LIST"
        assert entry is not None
        entries.append(entry)
    return None if _is_allowed_elst(entries) else "UNSUPPORTED_EDIT_LIST"


def _parse_elst_box(payload: bytes) -> str | None:
    if len(payload) < 8 or payload[0] not in (0, 1):
        return "UNSUPPORTED_EDIT_LIST"
    version, count = payload[0], struct.unpack_from(">I", payload, 4)[0]
    if count == 0:
        return None
    if count > 2:
        return "UNSUPPORTED_EDIT_LIST"
    return _validate_elst_entries(payload, version, count)


def _resolve_box_size(handle, size: int, pos: int, end: int) -> tuple[int, int] | None:
    if size == 1:
        ext = handle.read(8)
        return (struct.unpack(">Q", ext)[0], 16) if len(ext) == 8 else None
    return (end - pos, 8) if size == 0 else (size, 8)


def _read_box_header(handle, pos: int, end: int) -> tuple[bytes, int, int] | None:
    handle.seek(pos)
    header = handle.read(8)
    if len(header) < 8:
        return None
    raw_size, kind = struct.unpack(">I4s", header)
    resolved = _resolve_box_size(handle, raw_size, pos, end)
    if resolved is None:
        return None
    size, hdr_len = resolved
    box_end = pos + size
    return (kind, pos + hdr_len, box_end) if (size >= hdr_len and box_end <= end) else None


def _inspect_box(handle, box: tuple[bytes, int, int]) -> str | None:
    kind, body_start, box_end = box
    if kind == b"elst":
        handle.seek(body_start)
        return _parse_elst_box(handle.read(min(1024, box_end - body_start)))
    if kind in _CONTAINER_BOXES:
        return _scan_box_range(handle, body_start, box_end)
    return None


def _scan_box_range(handle, start: int, end: int) -> str | None:
    pos = start
    while pos + 8 <= end:
        box = _read_box_header(handle, pos, end)
        if box is None:
            return None
        err = _inspect_box(handle, box)
        if err is not None:
            return err
        pos = box[2]
    return None


def scan_mp4_edit_lists(path: Path) -> str | None:
    """Refuse unsupported MP4/MOV edit lists (multi-segment, lone dwell, non-unit rate)."""
    file_size = path.stat().st_size
    if file_size < 12:
        return None
    with path.open("rb") as handle:
        head = handle.read(12)
        if head[4:8] != b"ftyp":
            return None
        return _scan_box_range(handle, 0, file_size)
