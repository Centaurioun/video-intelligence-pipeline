"""Streaming ISO-BMFF container inspection and SHA-256 helpers for ``vip_fvs``.

Streams media files in 1 MiB chunks to compute full-file SHA-256 digests and
validate top-level ISO-BMFF box bounds while buffering only ``moov`` metadata
boxes under an explicit memory cap.  Delegates ``moov`` timing parsing to the
frozen ``gate3.container.parse_iso_bmff_timing_bytes`` parser without modifying
``src/gate3``.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import struct
from typing import Any


STREAM_CHUNK_BYTES = 1 << 20
DEFAULT_MAX_MOOV_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class IsoBmffStreamOptions:
    """Bounds and validation options for streaming ISO-BMFF inspection."""

    expected_size: int | None = None
    limit: int | None = None
    max_moov_bytes: int = DEFAULT_MAX_MOOV_BYTES
    strict_top_level_bounds: bool = False


@dataclass(frozen=True)
class StreamedIsoBmffInspection:
    """Bounded result of streaming an ISO-BMFF file in 1 MiB chunks.

    Holds the full-file SHA-256 digest and byte count alongside read-only views
    of top-level ``moov`` boxes only, keeping RAM O(1) independent of large
    ``mdat``/``free`` payloads.
    """

    source_bytes_sha256: str
    byte_count: int
    moov_boxes: tuple[memoryview, ...]
    max_moov_bytes: int = DEFAULT_MAX_MOOV_BYTES


def sha256_file_streaming(path: Path | str, *, chunk_bytes: int = STREAM_CHUNK_BYTES) -> str:
    """Compute SHA-256 of ``path`` using bounded streaming reads."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_bytes), b""):
            digest.update(chunk)
    return digest.hexdigest()


class _IsoBmffStreamParser:
    """Incremental top-level ISO-BMFF box parser that buffers only ``moov`` boxes."""

    def __init__(self, max_moov_bytes: int) -> None:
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
        off = 0
        length = len(chunk)
        while off < length:
            if self._state == "HEADER":
                off = self._consume_header(chunk, off, length)
            elif self._state == "EXT_SIZE":
                off = self._consume_ext_size(chunk, off, length)
            else:
                off = self._consume_body(chunk, off, length)

    def _consume_header(self, chunk: bytes, off: int, length: int) -> int:
        need = 8 - len(self._header_buf)
        take = min(need, length - off)
        self._header_buf.extend(chunk[off:off + take])
        off += take
        if len(self._header_buf) < 8:
            return off
        size, kind = struct.unpack(">I4s", self._header_buf)
        self._box_kind = kind
        if size == 1:
            self._ext_buf.clear()
            self._state = "EXT_SIZE"
            return off
        if size == 0:
            self._begin_box(None, bytes(self._header_buf))
            self._header_buf.clear()
            return off
        if size < 8:
            raise ValueError("invalid box")
        self._begin_box(size - 8, bytes(self._header_buf))
        self._header_buf.clear()
        return off

    def _consume_ext_size(self, chunk: bytes, off: int, length: int) -> int:
        need = 8 - len(self._ext_buf)
        take = min(need, length - off)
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

    def _begin_box(self, remaining: int | None, header_bytes: bytes) -> None:
        self._box_remaining = remaining
        self._active_moov = None
        if self._box_kind == b"moov":
            needed = len(header_bytes) + (remaining or 0)
            if self._moov_buffered_bytes + needed > self._max_moov_bytes:
                raise ValueError("MOOV_METADATA_LIMIT_EXCEEDED")
            self._active_moov = bytearray(header_bytes)
            self._moov_buffered_bytes += len(header_bytes)
        if remaining == 0:
            self._finish_active_moov()
            self._state = "HEADER"
        else:
            self._state = "BODY"

    def _consume_body(self, chunk: bytes, off: int, length: int) -> int:
        if self._box_remaining is None:
            rem = length - off
            if self._active_moov is not None:
                if self._moov_buffered_bytes + rem > self._max_moov_bytes:
                    raise ValueError("MOOV_METADATA_LIMIT_EXCEEDED")
                self._active_moov.extend(chunk[off:])
                self._moov_buffered_bytes += rem
            return length
        take = min(self._box_remaining, length - off)
        if self._active_moov is not None:
            self._active_moov.extend(chunk[off:off + take])
            self._moov_buffered_bytes += take
        self._box_remaining -= take
        if self._box_remaining == 0:
            self._finish_active_moov()
            self._state = "HEADER"
        return off + take

    def _finish_active_moov(self) -> None:
        if self._active_moov is not None:
            self._moov_boxes.append(memoryview(self._active_moov).toreadonly())
            self._active_moov = None

    def finalize(self, *, strict_top_level_bounds: bool) -> tuple[memoryview, ...]:
        if self._state == "EXT_SIZE":
            raise ValueError("invalid large-size box")
        if self._state == "HEADER" and self._header_buf and strict_top_level_bounds:
            raise ValueError("invalid box")
        if self._state == "BODY":
            if self._box_remaining is None:
                self._finish_active_moov()
            elif self._box_remaining > 0:
                raise ValueError("invalid box")
        return tuple(self._moov_boxes)


def stream_iso_bmff_inspection_fd(
    fd: int,
    options: IsoBmffStreamOptions | None = None,
) -> StreamedIsoBmffInspection:
    """Single-pass 1 MiB streaming SHA-256 + top-level ISO-BMFF inspection over ``fd``."""
    opts = options or IsoBmffStreamOptions()
    if opts.max_moov_bytes <= 0:
        raise ValueError("max_moov_bytes must be positive")
    os.lseek(fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    parser = _IsoBmffStreamParser(opts.max_moov_bytes)
    total = 0
    while True:
        chunk = os.read(fd, STREAM_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if opts.limit is not None and total > opts.limit:
            raise ValueError("SOURCE_QUOTA_EXCEEDED")
        digest.update(chunk)
        parser.feed(chunk)
    if opts.expected_size is not None and total != opts.expected_size:
        raise ValueError("SNAPSHOT_READ_INCOMPLETE")
    moov_boxes = parser.finalize(strict_top_level_bounds=opts.strict_top_level_bounds)
    return StreamedIsoBmffInspection(
        source_bytes_sha256=digest.hexdigest(),
        byte_count=total,
        moov_boxes=moov_boxes,
        max_moov_bytes=opts.max_moov_bytes,
    )


def parse_iso_bmff_timing_stream(
    path_or_fd: Path | str | int,
    *,
    selected_stream_index: int | None = None,
    options: IsoBmffStreamOptions | None = None,
) -> dict[str, Any]:
    """Stream-hash and measure ISO-BMFF timing in 1 MiB chunks via frozen ``gate3.container``."""
    from gate3.container import parse_iso_bmff_timing_bytes

    if isinstance(path_or_fd, int) and not isinstance(path_or_fd, bool):
        inspection = stream_iso_bmff_inspection_fd(path_or_fd, options)
    else:
        fd = os.open(Path(path_or_fd), os.O_RDONLY)
        try:
            inspection = stream_iso_bmff_inspection_fd(fd, options)
        finally:
            os.close(fd)
    if not inspection.moov_boxes:
        raise ValueError("moov missing")
    measured = parse_iso_bmff_timing_bytes(
        inspection.moov_boxes[0], selected_stream_index=selected_stream_index,
    )
    measured["source_bytes_sha256"] = inspection.source_bytes_sha256
    return measured
