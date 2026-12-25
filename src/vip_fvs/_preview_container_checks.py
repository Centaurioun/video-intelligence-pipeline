"""Single-PNG integrity validator and ISO-BMFF edit-list (elst) scanner."""
from __future__ import annotations

from pathlib import Path
import struct
import zlib

_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_CONTAINER_BOXES = {b"moov", b"trak", b"edts"}


def _check_png_header(data: bytes) -> tuple[int, int] | str:
    if not data:
        return "EMPTY_PNG_OUTPUT"
    if len(data) < 33 or data[:8] != _PNG_SIG:
        return "INVALID_PNG_HEADER"
    if data[12:16] != b"IHDR" or struct.unpack_from(">I", data, 8)[0] != 13:
        return "INVALID_PNG_HEADER"
    return struct.unpack_from(">II", data, 16)


def _check_png_bounds(width: int, height: int, bounds: tuple[int, int, int]) -> str | None:
    max_w, max_h, max_px = bounds
    if width <= 0 or height <= 0:
        return "INVALID_PNG_DIMENSIONS"
    if width > max_w or height > max_h:
        return "OUTPUT_DIMENSIONS_EXCEEDED"
    if width * height > max_px:
        return "OUTPUT_DIMENSIONS_EXCEEDED"
    return None


def _check_single_chunk(data: bytes, pos: int) -> tuple[bytes, int, int] | str:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    if end + 4 > len(data):
        return "INCOMPLETE_OR_MULTI_PNG"
    expected_crc = struct.unpack_from(">I", data, end)[0]
    if (zlib.crc32(data[pos + 4 : end]) & 0xFFFFFFFF) != expected_crc:
        return "INVALID_PNG_CRC"
    return kind, length, end + 4


def _verify_png_chunks(data: bytes) -> str | None:
    pos = 8
    total = len(data)
    while pos + 12 <= total:
        chunk = _check_single_chunk(data, pos)
        if isinstance(chunk, str):
            return chunk
        kind, length, pos = chunk
        if kind == b"IEND":
            return None if (length == 0 and pos == total) else "INCOMPLETE_OR_MULTI_PNG"
    return "INCOMPLETE_OR_MULTI_PNG"


def parse_single_png(
    data: bytes,
    max_width: int,
    max_height: int,
    max_pixels: int,
) -> tuple[int, int] | str:
    """Validate that stdout contains exactly one complete, CRC-valid PNG image."""
    hdr = _check_png_header(data)
    if isinstance(hdr, str):
        return hdr
    width, height = hdr
    bound_err = _check_png_bounds(width, height, (max_width, max_height, max_pixels))
    if bound_err is not None:
        return bound_err
    chunk_err = _verify_png_chunks(data)
    return chunk_err if chunk_err is not None else (width, height)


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


def _is_allowed_elst(entries: list[tuple[int, int, int] | None]) -> bool:
    if len(entries) == 1:
        return entries[0] is not None and entries[0][0] >= 0
    # Standard MP4 nonzero-origin offset: leading empty dwell (-1) + single media segment (>= 0).
    return entries[0] is not None and entries[1] is not None and entries[0][0] == -1 and entries[1][0] >= 0


def _parse_elst_box(payload: bytes) -> str | None:
    if len(payload) < 8 or payload[0] not in (0, 1):
        return "UNSUPPORTED_EDIT_LIST"
    version, count = payload[0], struct.unpack_from(">I", payload, 4)[0]
    if count == 0:
        return None
    if count > 2:
        return "UNSUPPORTED_EDIT_LIST"
    stride = 12 if version == 0 else 20
    entries = [_read_elst_entry(payload, 8 + i * stride, version) for i in range(count)]
    if not all(_entry_is_unit_rate(e) for e in entries):
        return "UNSUPPORTED_EDIT_LIST"
    return None if _is_allowed_elst(entries) else "UNSUPPORTED_EDIT_LIST"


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


def _scan_box_range(handle, start: int, end: int) -> str | None:
    pos = start
    while pos + 8 <= end:
        box = _read_box_header(handle, pos, end)
        if box is None:
            return None
        kind, body_start, box_end = box
        if kind == b"elst":
            handle.seek(body_start)
            err = _parse_elst_box(handle.read(min(1024, box_end - body_start)))
        elif kind in _CONTAINER_BOXES:
            err = _scan_box_range(handle, body_start, box_end)
        else:
            err = None
        if err is not None:
            return err
        pos = box_end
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
