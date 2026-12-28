"""Streaming SHA-256 verification, memmap loading, and configurable bounds helpers."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
from typing import Any


_STREAM_CHUNK_BYTES = 1024 * 1024
_FLOAT32_BYTES = 4


def fstat_tuple_from_stat(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def open_regular_fd(path: Path) -> int:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    return os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)


def regular_fstat(fd: int) -> tuple[int, int, int, int, int]:
    meta = os.fstat(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return fstat_tuple_from_stat(meta)


def read_regular_file(path: Path, limit: int | None = None) -> bytes:
    fd = open_regular_fd(path)
    with os.fdopen(fd, "rb") as handle:
        size = regular_fstat(fd)[2]
        if limit is not None and size > limit:
            raise ValueError("PUBLICATION_METADATA")
        raw = handle.read() if limit is None else handle.read(limit + 1)
        if len(raw) != size:
            raise ValueError("PUBLICATION_CHANGED")
        return raw


def _next_chunk_size(total: int, max_bytes: int | None) -> int:
    if max_bytes is None:
        return _STREAM_CHUNK_BYTES
    return min(_STREAM_CHUNK_BYTES, max_bytes + 1 - total)


def _check_stream_limit(total: int, max_bytes: int | None) -> None:
    if max_bytes is not None and total > max_bytes:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT")


def stream_fd_digest(fd: int, max_bytes: int | None = None) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, _next_chunk_size(total, max_bytes))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        _check_stream_limit(total, max_bytes)
        digest.update(block)


def _assert_unchanged_fstat(
    fd: int,
    before: tuple[int, int, int, int, int],
    total: int,
    error_code: str,
) -> None:
    after = fstat_tuple_from_stat(os.fstat(fd))
    if after != before or total != before[2]:
        raise ValueError(error_code)


def stream_file_digest(path: Path) -> tuple[str, int]:
    fd = open_regular_fd(path)
    try:
        before = regular_fstat(fd)
        digest, total = stream_fd_digest(fd)
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
        return digest, total
    finally:
        os.close(fd)


def _matrix_cols(total: int, rows: int) -> int:
    row_bytes = rows * _FLOAT32_BYTES
    if rows <= 0 or total % row_bytes != 0:
        raise ValueError("VECTOR_SHAPE_INVALID")
    return total // row_bytes


def _map_verified_matrix(handle: Any, total: int, rows: int, np_mod: Any) -> Any:
    cols = _matrix_cols(total, rows)
    if total == 0:
        matrix = np_mod.empty((rows, 0), dtype="<f4")
        matrix.setflags(write=False)
        return matrix
    handle.seek(0)
    return np_mod.memmap(handle, dtype="<f4", mode="r", shape=(rows, cols))


def load_verified_matrix(path: Path, expected_sha256: str, rows: int) -> Any:
    import numpy as np

    fd = open_regular_fd(path)
    with os.fdopen(fd, "rb") as handle:
        before = regular_fstat(fd)
        digest, total = stream_fd_digest(fd)
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
        if digest != expected_sha256:
            raise ValueError("VECTOR_CHANGED")
        return _map_verified_matrix(handle, total, rows, np)


def _is_valid_manifest_bound(raw: bytes, max_bytes: int | None) -> bool:
    if max_bytes is None:
        return True
    return type(max_bytes) is int and len(raw) <= max_bytes


def validate_manifest_size(raw: object, max_bytes: int | None) -> None:
    if type(raw) is not bytes or not raw:
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
    if not _is_valid_manifest_bound(raw, max_bytes):
        raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")


def validate_artifact_bound(max_artifact_bytes: int | None) -> None:
    if max_artifact_bytes is None:
        return
    if type(max_artifact_bytes) is not int or max_artifact_bytes <= 0:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_BOUND_INVALID")


def _assert_artifact_meta(before: os.stat_result, expected_size: int) -> None:
    is_regular = stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    if not is_regular or before.st_size != expected_size:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_METADATA_MISMATCH")


def verify_artifact_fd(
    fd: int,
    expected_size: int,
    expected_sha256: str,
    max_bytes: int | None,
) -> None:
    before = os.fstat(fd)
    _assert_artifact_meta(before, expected_size)
    digest, total = stream_fd_digest(fd, max_bytes)
    _assert_unchanged_fstat(
        fd,
        fstat_tuple_from_stat(before),
        total,
        "LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ",
    )
    if total != expected_size or digest != expected_sha256:
        raise ValueError("LIBRARY_GENERATION_ARTIFACT_DIGEST_MISMATCH")


def _peek_current_token(directory: Path, digest_re: re.Pattern[str]) -> str | None:
    current_path = directory / "current"
    if not os.path.lexists(current_path) or current_path.is_symlink():
        return None
    try:
        raw = read_regular_file(current_path, 4096)
        text = raw.decode("ascii")
    except (OSError, ValueError, UnicodeDecodeError):
        return None
    return text if digest_re.fullmatch(text) is not None else None


def _prioritize_current(
    candidates: list[str],
    current_token: str | None,
) -> list[str]:
    if current_token is None or current_token not in candidates:
        return candidates
    return [current_token, *(item for item in candidates if item != current_token)]


def _validate_record_bound(max_records: int | None) -> None:
    if max_records is None:
        return
    if type(max_records) is not int or max_records <= 0:
        raise ValueError("GENERATION_DIRECTORY_BOUND_INVALID")


def _scan_record_names(directory: Path, digest_re: re.Pattern[str]) -> list[str]:
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.scandir(dir_fd) as entries:
            return sorted(
                entry.name
                for entry in entries
                if entry.name not in {"current", ".publisher.lock"}
                and digest_re.fullmatch(entry.name) is not None
            )
    finally:
        os.close(dir_fd)


def ordered_manifest_candidates(
    directory: Path,
    max_records: int | None,
    digest_re: re.Pattern[str],
) -> list[str]:
    _validate_record_bound(max_records)
    candidates = _scan_record_names(directory, digest_re)
    if max_records is not None and len(candidates) > max_records:
        raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
    return _prioritize_current(candidates, _peek_current_token(directory, digest_re))
