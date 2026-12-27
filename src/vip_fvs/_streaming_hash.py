"""Bounded-memory 1 MiB chunked streaming SHA-256 file hashing."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

STREAM_SHA256_CHUNK_SIZE = 1024 * 1024  # 1 MiB


def stream_file_sha256(
    path: str | os.PathLike[str],
    *,
    chunk_size: int = STREAM_SHA256_CHUNK_SIZE,
) -> tuple[int, str]:
    """Stream-hash a local file in fixed-size chunks and return ``(byte_count, sha256_hex)``."""
    digest = hashlib.sha256()
    byte_count = 0
    with Path(path).open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            byte_count += len(chunk)
            digest.update(chunk)
    return byte_count, digest.hexdigest()


__all__ = ["STREAM_SHA256_CHUNK_SIZE", "stream_file_sha256"]
