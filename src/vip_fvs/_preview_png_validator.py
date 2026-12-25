"""Structural single-PNG integrity and dimension validator.

Scope of guarantee:
  Performs **structural PNG container validation only** (PNG signature, unique
  leading ``IHDR`` with valid dimensions/header fields, consecutive non-empty
  ``IDAT`` image-data chunk(s), valid ``PLTE`` ordering, CRC-32 on every chunk,
  and a single length-0 ``IEND`` terminating at exact EOF). It does **not**
  decompress ``IDAT`` zlib streams or decode pixel buffers.
"""
from __future__ import annotations

from dataclasses import dataclass
import struct
import zlib

_PNG_SIG = b"\x89PNG\r\n\x1a\n"
_VALID_COLOR_TYPES = frozenset({0, 2, 3, 4, 6})
_VALID_BIT_DEPTHS = frozenset({1, 2, 4, 8, 16})


@dataclass
class _ChunkState:
    color_type: int
    index: int = 0
    seen_plte: bool = False
    seen_idat: bool = False
    idat_bytes: int = 0
    idat_closed: bool = False


def _has_valid_ihdr_prefix(data: bytes) -> bool:
    if len(data) < 33 or data[:8] != _PNG_SIG:
        return False
    return data[12:16] == b"IHDR" and struct.unpack_from(">I", data, 8)[0] == 13


def _check_ihdr_fields(data: bytes) -> int | str:
    bit_depth, color_type, comp, filt, interlace = struct.unpack_from(">BBBBB", data, 24)
    if color_type not in _VALID_COLOR_TYPES or bit_depth not in _VALID_BIT_DEPTHS:
        return "INVALID_PNG_HEADER"
    if (comp, filt) != (0, 0) or interlace not in (0, 1):
        return "INVALID_PNG_HEADER"
    return color_type


def _check_png_header(data: bytes) -> tuple[int, int, int] | str:
    if not data:
        return "EMPTY_PNG_OUTPUT"
    if not _has_valid_ihdr_prefix(data):
        return "INVALID_PNG_HEADER"
    color_type = _check_ihdr_fields(data)
    if isinstance(color_type, str):
        return color_type
    width, height = struct.unpack_from(">II", data, 16)
    return width, height, color_type


def _check_png_bounds(width: int, height: int, bounds: tuple[int, int, int]) -> str | None:
    max_w, max_h, max_px = bounds
    if width <= 0 or height <= 0:
        return "INVALID_PNG_DIMENSIONS"
    if width > max_w or height > max_h:
        return "OUTPUT_DIMENSIONS_EXCEEDED"
    return None if width * height <= max_px else "OUTPUT_DIMENSIONS_EXCEEDED"


def _crc_valid(data: bytes, pos: int, end: int) -> bool:
    expected_crc = struct.unpack_from(">I", data, end)[0]
    return (zlib.crc32(data[pos + 4 : end]) & 0xFFFFFFFF) == expected_crc


def _check_single_chunk(data: bytes, pos: int) -> tuple[bytes, int, int] | str:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    if end + 4 > len(data):
        return "INCOMPLETE_OR_MULTI_PNG"
    return (kind, length, end + 4) if _crc_valid(data, pos, end) else "INVALID_PNG_CRC"


def _update_idat_state(length: int, state: _ChunkState) -> str | None:
    if state.idat_closed:
        return "INVALID_PNG_CHUNK_ORDER"
    if state.color_type == 3 and not state.seen_plte:
        return "INVALID_PNG_CHUNK_ORDER"
    state.seen_idat = True
    state.idat_bytes += length
    return None


def _update_plte_state(state: _ChunkState) -> str | None:
    if state.seen_plte or state.seen_idat:
        return "INVALID_PNG_CHUNK_ORDER"
    state.seen_plte = True
    return None


def _advance_chunk_state(kind: bytes, length: int, state: _ChunkState) -> str | None:
    if kind == b"IHDR":
        return None if state.index == 0 else "INVALID_PNG_CHUNK_ORDER"
    if kind == b"IDAT":
        return _update_idat_state(length, state)
    if state.seen_idat:
        state.idat_closed = True
    return _update_plte_state(state) if kind == b"PLTE" else None


def _check_iend_final(length: int, pos: int, total: int, state: _ChunkState) -> str | None:
    if length != 0 or pos != total:
        return "INCOMPLETE_OR_MULTI_PNG"
    return None if (state.seen_idat and state.idat_bytes > 0) else "MISSING_PNG_IDAT"


def _verify_png_chunks(data: bytes, color_type: int) -> str | None:
    pos, total = 8, len(data)
    state = _ChunkState(color_type=color_type)
    while pos + 12 <= total:
        chunk = _check_single_chunk(data, pos)
        if isinstance(chunk, str):
            return chunk
        kind, length, pos = chunk
        if kind == b"IEND":
            return _check_iend_final(length, pos, total, state)
        order_err = _advance_chunk_state(kind, length, state)
        if order_err is not None:
            return order_err
        state.index += 1
    return "INCOMPLETE_OR_MULTI_PNG"


def parse_single_png(
    data: bytes,
    max_width: int,
    max_height: int,
    max_pixels: int,
) -> tuple[int, int] | str:
    """Structurally validate a single complete, CRC-valid PNG with non-empty IDAT."""
    hdr = _check_png_header(data)
    if isinstance(hdr, str):
        return hdr
    width, height, color_type = hdr
    err = _check_png_bounds(width, height, (max_width, max_height, max_pixels)) or _verify_png_chunks(data, color_type)
    return err if err is not None else (width, height)
