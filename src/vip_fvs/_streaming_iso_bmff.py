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


def _read_exact_fd(fd: int, count: int, digest: Any, cfg: StreamReadConfig) -> bytes:
    buf = bytearray()
    remaining = count
    while remaining > 0:
        chunk = os.read(fd, min(remaining, _STREAM_CHUNK_BYTES))
        if not chunk:
            raise cfg.incomplete_error()
        digest.update(chunk)
        buf.extend(chunk)
        remaining -= len(chunk)
    return bytes(buf)


def _resolve_box_size(
    fd: int,
    raw_size: int,
    rem_file: int,
    digest: Any,
    cfg: StreamReadConfig,
) -> tuple[int, bytes]:
    if raw_size == 1:
        if rem_file < 16:
            raise cfg.box_bounds_error()
        ext = _read_exact_fd(fd, 8, digest, cfg)
        return struct.unpack(">Q", ext)[0], ext
    if raw_size == 0:
        return rem_file, b""
    return raw_size, b""


def _read_box_header(
    fd: int,
    rem_file: int,
    digest: Any,
    cfg: StreamReadConfig,
) -> tuple[int, bytes, bytes]:
    if rem_file < 8:
        _read_exact_fd(fd, rem_file, digest, cfg)
        raise cfg.box_bounds_error()
    header = _read_exact_fd(fd, 8, digest, cfg)
    raw_size, kind = struct.unpack(">I4s", header)
    size, ext = _resolve_box_size(fd, raw_size, rem_file, digest, cfg)
    full_header = header + ext
    if size < len(full_header) or size > rem_file:
        raise cfg.box_bounds_error()
    return size, kind, full_header


def _stream_box_payload(
    fd: int,
    payload_len: int,
    digest: Any,
    sink: bytearray | None,
    cfg: StreamReadConfig,
) -> None:
    remaining = payload_len
    while remaining > 0:
        chunk = os.read(fd, min(remaining, _STREAM_CHUNK_BYTES))
        if not chunk:
            raise cfg.incomplete_error()
        digest.update(chunk)
        if sink is not None:
            sink.extend(chunk)
        remaining -= len(chunk)


def _stream_one_box(
    fd: int,
    rem_file: int,
    state: tuple[Any, bytearray, StreamReadConfig],
) -> int:
    digest, meta_buf, cfg = state
    size, kind, header = _read_box_header(fd, rem_file, digest, cfg)
    sink: bytearray | None = None
    if kind in _BUFFERED_TOP_LEVEL_BOXES:
        if len(meta_buf) + size > cfg.max_metadata_bytes:
            raise cfg.quota_error()
        meta_buf.extend(header)
        sink = meta_buf
    _stream_box_payload(fd, size - len(header), digest, sink, cfg)
    return size


def read_iso_bmff_moov_from_fd(
    fd: int,
    config: StreamReadConfig | None = None,
) -> StreamedMoovBuffer:
    """Stream an ISO-BMFF file descriptor in 1 MiB chunks, buffering only metadata boxes."""
    cfg = config or StreamReadConfig()
    file_size = os.fstat(fd).st_size
    if cfg.limit is not None and file_size > cfg.limit:
        raise cfg.quota_error()
    os.lseek(fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    meta_buf = bytearray()
    state = (digest, meta_buf, cfg)
    pos = 0
    while pos < file_size:
        pos += _stream_one_box(fd, file_size - pos, state)
    if os.read(fd, 1):
        raise cfg.incomplete_error()
    return StreamedMoovBuffer(bytes(meta_buf), digest.hexdigest())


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
