"""Shared 1 MiB chunked streaming SHA-256 helper for vip_fvs."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

STREAM_HASH_CHUNK_BYTES = 1024 * 1024


def sha256_file(
    path: str | os.PathLike[str],
    *,
    chunk_size: int = STREAM_HASH_CHUNK_BYTES,
) -> tuple[int, str]:
    """Stream a file in fixed-size chunks and return ``(byte_count, sha256_hex)``."""
    digest = hashlib.sha256()
    total = 0
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(chunk_size), b""):
            total += len(chunk)
            digest.update(chunk)
    return total, digest.hexdigest()
