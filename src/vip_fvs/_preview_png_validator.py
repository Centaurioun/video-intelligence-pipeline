"""Single-PNG integrity and dimension validator."""
from __future__ import annotations

import struct
import zlib

_PNG_SIG = b"\x89PNG\r\n\x1a\n"


def _has_valid_ihdr(data: bytes) -> bool:
    if len(data) < 33 or data[:8] != _PNG_SIG:
        return False
    return data[12:16] == b"IHDR" and struct.unpack_from(">I", data, 8)[0] == 13


def _check_png_header(data: bytes) -> tuple[int, int] | str:
    if not data:
        return "EMPTY_PNG_OUTPUT"
    if not _has_valid_ihdr(data):
        return "INVALID_PNG_HEADER"
    return struct.unpack_from(">II", data, 16)


def _dims_within_bounds(width: int, height: int, bounds: tuple[int, int, int]) -> bool:
    max_w, max_h, max_px = bounds
    if width > max_w or height > max_h:
        return False
    return width * height <= max_px


def _check_png_bounds(width: int, height: int, bounds: tuple[int, int, int]) -> str | None:
    if width <= 0 or height <= 0:
        return "INVALID_PNG_DIMENSIONS"
    if not _dims_within_bounds(width, height, bounds):
        return "OUTPUT_DIMENSIONS_EXCEEDED"
    return None


def _crc_valid(data: bytes, pos: int, end: int) -> bool:
    expected_crc = struct.unpack_from(">I", data, end)[0]
    return (zlib.crc32(data[pos + 4 : end]) & 0xFFFFFFFF) == expected_crc


def _check_single_chunk(data: bytes, pos: int) -> tuple[bytes, int, int] | str:
    length, kind = struct.unpack_from(">I4s", data, pos)
    end = pos + 8 + length
    if end + 4 > len(data):
        return "INCOMPLETE_OR_MULTI_PNG"
    if not _crc_valid(data, pos, end):
        return "INVALID_PNG_CRC"
    return kind, length, end + 4


def _iend_valid(length: int, pos: int, total: int) -> str | None:
    return None if (length == 0 and pos == total) else "INCOMPLETE_OR_MULTI_PNG"


def _verify_png_chunks(data: bytes) -> str | None:
    pos = 8
    total = len(data)
    while pos + 12 <= total:
        chunk = _check_single_chunk(data, pos)
        if isinstance(chunk, str):
            return chunk
        kind, length, pos = chunk
        if kind == b"IEND":
            return _iend_valid(length, pos, total)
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
