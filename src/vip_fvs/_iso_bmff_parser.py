"""Incremental top-level ISO-BMFF box parser buffering only ``moov`` boxes."""
from __future__ import annotations

import struct


class _IsoBmffStreamParser:
    """Incremental top-level ISO-BMFF box parser that buffers only ``moov`` boxes."""

    def __init__(self, max_moov_bytes: int) -> None:
        if max_moov_bytes <= 0:
            raise ValueError("max_moov_bytes must be positive")
        self._max_moov_bytes = max_moov_bytes
        self._state = "HEADER"
        self._header_buf = bytearray()
        self._ext_buf = bytearray()
        self._box_kind = b""
        self._box_remaining: int | None = 0
        self._active_moov: bytearray | None = None
        self._moov_buffered_bytes = 0
        self._moov_boxes: list[memoryview] = []

    def feed(self, chunk: bytes) -> None:
        handlers = {
            "HEADER": self._consume_header,
            "EXT_SIZE": self._consume_ext_size,
            "BODY": self._consume_body,
        }
        off = 0
        length = len(chunk)
        while off < length:
            off = handlers[self._state](chunk, off, length)

    def _consume_header(self, chunk: bytes, off: int, length: int) -> int:
        take = min(8 - len(self._header_buf), length - off)
        self._header_buf.extend(chunk[off:off + take])
        off += take
        if len(self._header_buf) == 8:
            self._parse_complete_header()
        return off

    def _parse_complete_header(self) -> None:
        size, kind = struct.unpack(">I4s", self._header_buf)
        self._box_kind = kind
        if size == 1:
            self._ext_buf.clear()
            self._state = "EXT_SIZE"
            return
        header_bytes = bytes(self._header_buf)
        self._header_buf.clear()
        if size == 0:
            self._begin_box(None, header_bytes)
            return
        if size < 8:
            raise ValueError("invalid box")
        self._begin_box(size - 8, header_bytes)

    def _consume_ext_size(self, chunk: bytes, off: int, length: int) -> int:
        take = min(8 - len(self._ext_buf), length - off)
        self._ext_buf.extend(chunk[off:off + take])
        off += take
        if len(self._ext_buf) < 8:
            return off
        large_size = struct.unpack(">Q", self._ext_buf)[0]
        if large_size < 16:
            raise ValueError("invalid large-size box")
        header_bytes = bytes(self._header_buf) + bytes(self._ext_buf)
        self._header_buf.clear()
        self._ext_buf.clear()
        self._begin_box(large_size - 16, header_bytes)
        return off

    def _begin_moov_box(self, remaining: int | None, header_bytes: bytes) -> None:
        needed = len(header_bytes) + (remaining or 0)
        if self._moov_buffered_bytes + needed > self._max_moov_bytes:
            raise ValueError("MOOV_METADATA_LIMIT_EXCEEDED")
        self._active_moov = bytearray(header_bytes)
        self._moov_buffered_bytes += len(header_bytes)

    def _begin_box(self, remaining: int | None, header_bytes: bytes) -> None:
        self._box_remaining = remaining
        self._active_moov = None
        if self._box_kind == b"moov":
            self._begin_moov_box(remaining, header_bytes)
        if remaining == 0:
            self._finish_active_moov()
            self._state = "HEADER"
            return
        self._state = "BODY"

    def _append_moov_slice(self, data: bytes) -> None:
        if self._active_moov is None:
            return
        if self._moov_buffered_bytes + len(data) > self._max_moov_bytes:
            raise ValueError("MOOV_METADATA_LIMIT_EXCEEDED")
        self._active_moov.extend(data)
        self._moov_buffered_bytes += len(data)

    def _consume_body(self, chunk: bytes, off: int, length: int) -> int:
        if self._box_remaining is None:
            self._append_moov_slice(chunk[off:])
            return length
        take = min(self._box_remaining, length - off)
        self._append_moov_slice(chunk[off:off + take])
        self._box_remaining -= take
        if self._box_remaining == 0:
            self._finish_active_moov()
            self._state = "HEADER"
        return off + take

    def _finish_active_moov(self) -> None:
        if self._active_moov is not None:
            self._moov_boxes.append(memoryview(self._active_moov).toreadonly())
            self._active_moov = None

    def _finalize_header(self, strict_top_level_bounds: bool) -> None:
        if strict_top_level_bounds and self._header_buf:
            raise ValueError("invalid box")

    def _finalize_body(self) -> None:
        if self._box_remaining is None:
            self._finish_active_moov()
            return
        if self._box_remaining > 0:
            raise ValueError("invalid box")

    def finalize(self, *, strict_top_level_bounds: bool) -> tuple[memoryview, ...]:
        if self._state == "EXT_SIZE":
            raise ValueError("invalid large-size box")
        if self._state == "HEADER":
            self._finalize_header(strict_top_level_bounds)
        if self._state == "BODY":
            self._finalize_body()
        return tuple(self._moov_boxes)
