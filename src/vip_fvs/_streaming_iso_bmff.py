"""Bounded 1 MiB streaming ISO-BMFF reader and timing adapter for VIP snapshots.

Keeps frozen ``src/gate3/container.py`` unmodified while allowing ``vip_fvs`` to
stream large ISO-BMFF files without full-file RAM materialization.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import struct
from typing import Any

_STREAM_CHUNK_BYTES = 1 << 20
_BUFFERED_TOP_LEVEL_BOXES = frozenset({
    b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts", b"mdhd", b"stts", b"elst",
})
_DEFAULT_MAX_METADATA_BYTES = 64 << 20


class StreamedMoovBuffer(bytes):
    """Read-only bytes subclass holding ISO-BMFF metadata boxes plus full-file SHA-256."""

    source_bytes_sha256: str

    def __new__(cls, data: bytes, source_bytes_sha256: str) -> "StreamedMoovBuffer":
        obj = super().__new__(cls, data)
        obj.source_bytes_sha256 = source_bytes_sha256
        return obj


@dataclass(frozen=True)
class StreamReadConfig:
    """Bounds and error factories for streaming ISO-BMFF reads."""

    limit: int | None = None
    max_metadata_bytes: int = _DEFAULT_MAX_METADATA_BYTES
    box_bounds_error: Callable[[], Exception] = lambda: ValueError("invalid box")
    quota_error: Callable[[], Exception] = lambda: ValueError("source quota exceeded")
    incomplete_error: Callable[[], Exception] = lambda: ValueError("incomplete read")


@dataclass
class _BoxStreamState:
    fd: int
    digest: Any
    meta_buf: bytearray
    cfg: StreamReadConfig

    def read_chunk(self, count: int) -> bytes:
        chunk = os.read(self.fd, min(count, _STREAM_CHUNK_BYTES))
        if not chunk:
            raise self.cfg.incomplete_error()
        self.digest.update(chunk)
        return chunk

    def read_exact(self, count: int) -> bytes:
        buf = bytearray()
        remaining = count
        while remaining > 0:
            chunk = self.read_chunk(remaining)
            buf.extend(chunk)
            remaining -= len(chunk)
        return bytes(buf)

    def stream_payload(self, payload_len: int, sink: bytearray | None) -> None:
        remaining = payload_len
        while remaining > 0:
            chunk = self.read_chunk(remaining)
            if sink is not None:
                sink.extend(chunk)
            remaining -= len(chunk)

    def _read_extended_size(self, rem_file: int) -> tuple[int, bytes]:
        if rem_file < 16:
            raise self.cfg.box_bounds_error()
        ext = self.read_exact(8)
        return struct.unpack(">Q", ext)[0], ext

    def resolve_box_size(self, raw_size: int, rem_file: int) -> tuple[int, bytes]:
        if raw_size == 0:
            return rem_file, b""
        if raw_size == 1:
            return self._read_extended_size(rem_file)
        return raw_size, b""

    def _check_box_bounds(self, size: int, header_len: int, rem_file: int) -> None:
        if size < header_len or size > rem_file:
            raise self.cfg.box_bounds_error()

    def read_box_header(self, rem_file: int) -> tuple[int, bytes, bytes]:
        if rem_file < 8:
            self.read_exact(rem_file)
            raise self.cfg.box_bounds_error()
        header = self.read_exact(8)
        raw_size, kind = struct.unpack(">I4s", header)
        size, ext = self.resolve_box_size(raw_size, rem_file)
        full_header = header + ext
        self._check_box_bounds(size, len(full_header), rem_file)
        return size, kind, full_header

    def _select_sink(self, kind: bytes, size: int, header: bytes) -> bytearray | None:
        if kind not in _BUFFERED_TOP_LEVEL_BOXES:
            return None
        if len(self.meta_buf) + size > self.cfg.max_metadata_bytes:
            raise self.cfg.quota_error()
        self.meta_buf.extend(header)
        return self.meta_buf

    def stream_one_box(self, rem_file: int) -> int:
        size, kind, header = self.read_box_header(rem_file)
        sink = self._select_sink(kind, size, header)
        self.stream_payload(size - len(header), sink)
        return size


def _checked_file_size(fd: int, cfg: StreamReadConfig) -> int:
    file_size = os.fstat(fd).st_size
    if cfg.limit is not None and file_size > cfg.limit:
        raise cfg.quota_error()
    return file_size


def _ensure_eof(fd: int, cfg: StreamReadConfig) -> None:
    if os.read(fd, 1):
        raise cfg.incomplete_error()


def read_iso_bmff_moov_from_fd(
    fd: int,
    config: StreamReadConfig | None = None,
) -> StreamedMoovBuffer:
    """Stream an ISO-BMFF file descriptor in 1 MiB chunks, buffering only metadata boxes."""
    cfg = config or StreamReadConfig()
    file_size = _checked_file_size(fd, cfg)
    os.lseek(fd, 0, os.SEEK_SET)
    state = _BoxStreamState(fd=fd, digest=hashlib.sha256(), meta_buf=bytearray(), cfg=cfg)
    pos = 0
    while pos < file_size:
        pos += state.stream_one_box(file_size - pos)
    _ensure_eof(fd, cfg)
    return StreamedMoovBuffer(bytes(state.meta_buf), state.digest.hexdigest())


def measure_iso_bmff_timing_bytes(
    raw: bytes,
    *,
    selected_stream_index: int | None = None,
) -> dict[str, Any]:
    """Parse ISO-BMFF timing bytes via gate3 while preserving full-file streaming digest."""
    from gate3.container import parse_iso_bmff_timing_bytes

    meta_digest = hashlib.sha256(raw).hexdigest()
    measured = parse_iso_bmff_timing_bytes(raw, selected_stream_index=selected_stream_index)
    full_digest = getattr(raw, "source_bytes_sha256", None)
    if isinstance(full_digest, str) and measured.get("source_bytes_sha256") == meta_digest:
        return dict(measured, source_bytes_sha256=full_digest)
    return measured


def parse_iso_bmff_timing_streaming(
    path: Path | str,
    *,
    selected_stream_index: int | None = None,
) -> dict[str, Any]:
    """Measure ISO-BMFF timing from ``path`` using bounded 1 MiB streaming I/O."""
    fd = os.open(Path(path), os.O_RDONLY)
    try:
        raw = read_iso_bmff_moov_from_fd(fd)
    finally:
        os.close(fd)
    return measure_iso_bmff_timing_bytes(raw, selected_stream_index=selected_stream_index)
