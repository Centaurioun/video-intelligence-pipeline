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
from typing import Any

from vip_fvs._iso_bmff_parser import _IsoBmffStreamParser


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


def _stream_fd_chunks(
    fd: int, limit: int | None, digest: Any, parser: _IsoBmffStreamParser,
) -> int:
    total = 0
    for chunk in iter(lambda: os.read(fd, STREAM_CHUNK_BYTES), b""):
        total += len(chunk)
        if limit is not None and total > limit:
            raise ValueError("SOURCE_QUOTA_EXCEEDED")
        digest.update(chunk)
        parser.feed(chunk)
    return total


def stream_iso_bmff_inspection_fd(
    fd: int,
    options: IsoBmffStreamOptions | None = None,
) -> StreamedIsoBmffInspection:
    """Single-pass 1 MiB streaming SHA-256 + top-level ISO-BMFF inspection over ``fd``."""
    opts = options or IsoBmffStreamOptions()
    parser = _IsoBmffStreamParser(opts.max_moov_bytes)
    os.lseek(fd, 0, os.SEEK_SET)
    digest = hashlib.sha256()
    total = _stream_fd_chunks(fd, opts.limit, digest, parser)
    if opts.expected_size is not None and total != opts.expected_size:
        raise ValueError("SNAPSHOT_READ_INCOMPLETE")
    moov_boxes = parser.finalize(strict_top_level_bounds=opts.strict_top_level_bounds)
    return StreamedIsoBmffInspection(
        source_bytes_sha256=digest.hexdigest(),
        byte_count=total,
        moov_boxes=moov_boxes,
        max_moov_bytes=opts.max_moov_bytes,
    )


def _inspect_path_or_fd(
    path_or_fd: Path | str | int,
    options: IsoBmffStreamOptions | None,
) -> StreamedIsoBmffInspection:
    if isinstance(path_or_fd, int) and not isinstance(path_or_fd, bool):
        return stream_iso_bmff_inspection_fd(path_or_fd, options)
    fd = os.open(Path(path_or_fd), os.O_RDONLY)
    try:
        return stream_iso_bmff_inspection_fd(fd, options)
    finally:
        os.close(fd)


def parse_iso_bmff_timing_stream(
    path_or_fd: Path | str | int,
    *,
    selected_stream_index: int | None = None,
    options: IsoBmffStreamOptions | None = None,
) -> dict[str, Any]:
    """Stream-hash and measure ISO-BMFF timing in 1 MiB chunks via frozen ``gate3.container``."""
    from gate3.container import parse_iso_bmff_timing_bytes

    inspection = _inspect_path_or_fd(path_or_fd, options)
    if not inspection.moov_boxes:
        raise ValueError("moov missing")
    measured = parse_iso_bmff_timing_bytes(
        inspection.moov_boxes[0], selected_stream_index=selected_stream_index,
    )
    measured["source_bytes_sha256"] = inspection.source_bytes_sha256
    return measured
