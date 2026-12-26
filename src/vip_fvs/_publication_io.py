"""Atomic file I/O and single-pass artifact hashing for publication."""
from __future__ import annotations

import hashlib
import os
import re
import stat
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .personal_library_registry import LibraryId

ARTIFACT_KINDS = ("manifest", "database", "vectors", "finalization_intent", "seal_receipt")
StatTuple = tuple[int, int, int, int, int]


def stat_tuple_from_meta(meta: os.stat_result) -> StatTuple:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _is_valid_regular_file(meta: os.stat_result, max_bytes: int) -> bool:
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        return False
    return meta.st_size <= max_bytes


def fstat_tuple(path: Path) -> StatTuple:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return stat_tuple_from_meta(meta)


def read_bounded(path: Path, limit: int = 8_000_000) -> bytes:
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        meta = os.fstat(fd)
        if not _is_valid_regular_file(meta, limit):
            raise ValueError("PUBLICATION_METADATA")
        raw = handle.read(limit + 1)
        if len(raw) != meta.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return raw


def directory_for(index: Path, library_id: str) -> Path:
    LibraryId(library_id)
    if index.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory = index.resolve(strict=True) / library_id
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    return directory


def sync_dir(directory: Path) -> None:
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def store_atomic(path: Path, raw: bytes, *, immutable: bool = False) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
            if immutable and path.exists():
                if read_bounded(path) != raw:
                    raise ValueError("GENERATION_COLLISION")
            else:
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    sync_dir(path.parent)


def switch_current(directory: Path, digest: str) -> None:
    store_atomic(directory / "current", digest.encode("ascii"))


def validate_digest(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("GENERATION_DIGEST_INVALID")
    return value


def read_current(directory: Path) -> str:
    return validate_digest(read_bounded(directory / "current", 64).decode("ascii"))


def open_artifact_fd(root_fd: int, relative_path: str) -> int:
    parts = relative_path.split("/")
    parent_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child_fd = os.open(
                component,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            os.close(parent_fd)
            parent_fd = child_fd
        return os.open(
            parts[-1],
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
            dir_fd=parent_fd,
        )
    finally:
        os.close(parent_fd)


def stream_fd_sha256(fd: int, max_artifact_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, min(1024 * 1024, max_artifact_bytes + 1 - total))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        if total > max_artifact_bytes:
            raise ValueError("PUBLICATION_METADATA")
        digest.update(block)


def hash_artifact_once(
    root_fd: int, relative_path: str, max_artifact_bytes: int = 1_000_000_000,
) -> tuple[str, int, StatTuple]:
    fd = open_artifact_fd(root_fd, relative_path)
    try:
        before = os.fstat(fd)
        if not _is_valid_regular_file(before, max_artifact_bytes) or before.st_size <= 0:
            raise ValueError("PUBLICATION_METADATA")
        sha256_hex, total = stream_fd_sha256(fd, max_artifact_bytes)
        before_stat = stat_tuple_from_meta(before)
        if before_stat != stat_tuple_from_meta(os.fstat(fd)) or total != before.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return sha256_hex, total, before_stat
    finally:
        os.close(fd)


def collect_artifacts_once(
    index: Path,
    paths: Any,
    hash_fn: Callable[[int, str], tuple[str, int, StatTuple]] = hash_artifact_once,
) -> tuple[list[dict[str, Any]], dict[str, StatTuple]]:
    artifacts: list[dict[str, Any]] = []
    artifact_stats: dict[str, StatTuple] = {}
    root_fd = os.open(
        index, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        for kind in ARTIFACT_KINDS:
            path = getattr(paths, kind)
            rel_path = str(path.relative_to(index))
            sha256_hex, byte_count, stat_tuple = hash_fn(root_fd, rel_path)
            artifacts.append({
                "artifact_id": kind,
                "kind": kind,
                "relative_path": rel_path,
                "sha256": sha256_hex,
                "byte_count": byte_count,
            })
            artifact_stats[kind] = stat_tuple
    finally:
        os.close(root_fd)
    return artifacts, artifact_stats
