"""Shared 1 MiB chunked streaming SHA-256 helper for local files."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

STREAMING_DIGEST_CHUNK_BYTES = 1024 * 1024


def _validate_chunk_size(chunk_size: int) -> int:
    if isinstance(chunk_size, bool):
        raise ValueError("chunk_size must be a positive integer")
    if not isinstance(chunk_size, int):
        raise ValueError("chunk_size must be a positive integer")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")
    return chunk_size


def stream_file_sha256(
    path: str | os.PathLike[str],
    *,
    chunk_size: int = STREAMING_DIGEST_CHUNK_BYTES,
) -> tuple[int, str]:
    """Return ``(byte_count, sha256_hex)`` by streaming ``path`` in bounded chunks."""
    size = _validate_chunk_size(chunk_size)
    digest = hashlib.sha256()
    byte_count = 0
    with Path(path).open("rb") as stream:
        while chunk := stream.read(size):
            byte_count += len(chunk)
            digest.update(chunk)
    return byte_count, digest.hexdigest()


__all__ = ["STREAMING_DIGEST_CHUNK_BYTES", "stream_file_sha256"]
