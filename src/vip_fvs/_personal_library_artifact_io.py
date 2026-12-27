"""Low-level O_NOFOLLOW artifact I/O and streaming SHA-256 helpers for publication."""
from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from pathlib import Path


def _open_artifact_leaf_fd(root_fd: int, relative_path: str) -> int:
    parts = relative_path.split("/")
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    leaf_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    parent_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child_fd = os.open(component, dir_flags, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        return os.open(parts[-1], leaf_flags, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def _stream_fd_sha256(fd: int, max_artifact_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, min(1024 * 1024, max_artifact_bytes + 1 - total))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        if total > max_artifact_bytes:
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")
        digest.update(block)


def _stat_signature(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _hash_artifact_streaming(
    root_fd: int,
    relative_path: str,
    *,
    max_artifact_bytes: int = 1_000_000_000,
) -> tuple[str, int, tuple[int, int, int, int, int]]:
    fd = _open_artifact_leaf_fd(root_fd, relative_path)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("PUBLICATION_METADATA")
        if before.st_size > max_artifact_bytes:
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")
        sha256_hex, total = _stream_fd_sha256(fd, max_artifact_bytes)
        after = os.fstat(fd)
        before_sig = _stat_signature(before)
        after_sig = _stat_signature(after)
        if before_sig != after_sig or total != before.st_size:
            raise ValueError("LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ")
        return sha256_hex, total, after_sig
    finally:
        os.close(fd)


def _fstat_tuple(path: Path) -> tuple[int, int, int, int, int]:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return _stat_signature(meta)


def _read(path: Path, limit: int = 8_000_000) -> bytes:
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > limit:
            raise ValueError("PUBLICATION_METADATA")
        raw = f.read(limit + 1)
        if len(raw) != meta.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return raw


def _sync(directory: Path) -> None:
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_temp_file(directory: Path, raw: bytes) -> Path:
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
        return temp


def _commit_staged_file(temp: Path, path: Path, raw: bytes, immutable: bool) -> None:
    if immutable and path.exists():
        if _read(path) != raw:
            raise ValueError("GENERATION_COLLISION")
        return
    os.replace(temp, path)


def _store(path: Path, raw: bytes, *, immutable: bool = False) -> None:
    temp = _write_temp_file(path.parent, raw)
    try:
        _commit_staged_file(temp, path, raw, immutable)
    finally:
        temp.unlink(missing_ok=True)
    _sync(path.parent)
