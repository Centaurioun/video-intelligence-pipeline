"""Fail-closed source digest validation and O_NOFOLLOW snapshot capture helpers."""
from __future__ import annotations

import errno
import hashlib
import os
from pathlib import Path
import re
import stat
from typing import Sequence

_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")
_STREAM_CHUNK_BYTES = 1024 * 1024
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)


def fstat_fingerprint(info: os.stat_result) -> tuple[int, int, int, int, int]:
    """Return a 5-tuple stat fingerprint from an already-captured stat_result."""
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def validate_expected_source_sha256(expected_source_sha256: object) -> str | None:
    """Validate optional canonical 64-char lowercase hex source digest."""
    if expected_source_sha256 is None:
        return None
    if (
        not isinstance(expected_source_sha256, str)
        or _SHA256_RE.fullmatch(expected_source_sha256) is None
    ):
        raise ValueError("EXPECTED_SOURCE_SHA256_INVALID")
    return expected_source_sha256


def validate_pinned_single_input(
    input_path: Path, expected_source_sha256: str | None
) -> None:
    """Reject directory inputs when a single expected source digest is pinned."""
    if expected_source_sha256 is None:
        return
    if Path(input_path).is_dir():
        raise ValueError("EXPECTED_SOURCE_SHA256_REQUIRES_SINGLE_FILE")


def validate_discovered_inputs(
    discovered: Sequence[Path], expected_source_sha256: str | None
) -> None:
    """Require exactly one discovered input when a source digest is pinned."""
    if expected_source_sha256 is not None and len(discovered) != 1:
        raise ValueError("EXPECTED_SOURCE_SHA256_REQUIRES_SINGLE_FILE")


def verify_expected_source_sha256(
    observed_sha256: str, expected_source_sha256: str | None
) -> None:
    """Fail closed when a pinned expected source digest does not match."""
    if expected_source_sha256 is not None and observed_sha256 != expected_source_sha256:
        raise ValueError("SOURCE_DIGEST_MISMATCH")


def matches_expected_source_sha256(
    observed_sha256: str, expected_source_sha256: str | None
) -> bool:
    """Return True when no digest is pinned or the observed digest matches."""
    return expected_source_sha256 is None or observed_sha256 == expected_source_sha256


def is_regular_single_link(info: os.stat_result) -> bool:
    """Return True iff stat_result describes a regular file with st_nlink == 1."""
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1


def check_regular_single_link_stat(info: os.stat_result) -> None:
    """Fail closed on symlinks, non-regular files, or hardlinked files."""
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("SOURCE_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("SOURCE_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise ValueError("SOURCE_HARDLINK_REFUSED")


def _check_regular_single_link(fd: int) -> os.stat_result:
    info = os.fstat(fd)
    check_regular_single_link_stat(info)
    return info


def open_regular_nofollow(locator: Path) -> tuple[int, os.stat_result]:
    """Open a regular single-link file with O_NOFOLLOW and O_CLOEXEC."""
    flags = os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC
    try:
        fd = os.open(Path(locator), flags)
    except OSError as exc:
        if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
            raise ValueError("SOURCE_SYMLINK_REFUSED") from exc
        raise
    try:
        return fd, _check_regular_single_link(fd)
    except Exception:
        os.close(fd)
        raise


def _verify_post_read_stat(
    fd: int, before_fp: tuple[int, int, int, int, int]
) -> None:
    after = os.fstat(fd)
    if after.st_nlink != 1 or fstat_fingerprint(after) != before_fp:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")


def copy_verified_snapshot(
    locator: Path, snapshot: Path
) -> tuple[str, tuple[int, int, int, int, int]]:
    """Copy a single-link regular file via O_NOFOLLOW fd while hashing bytes."""
    snapshot = Path(snapshot)
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    fd, before = open_regular_nofollow(locator)
    before_fp = fstat_fingerprint(before)
    hasher = hashlib.sha256()
    try:
        with snapshot.open("wb") as destination:
            while True:
                chunk = os.read(fd, _STREAM_CHUNK_BYTES)
                if not chunk:
                    break
                hasher.update(chunk)
                destination.write(chunk)
            destination.flush()
            os.fsync(destination.fileno())
        _verify_post_read_stat(fd, before_fp)
    finally:
        os.close(fd)
    return hasher.hexdigest(), before_fp


def hash_regular_file_nofollow(
    locator: Path,
) -> tuple[str, tuple[int, int, int, int, int]]:
    """Stream-hash a single-link regular file via O_NOFOLLOW fd with stat guard."""
    fd, before = open_regular_nofollow(locator)
    before_fp = fstat_fingerprint(before)
    hasher = hashlib.sha256()
    try:
        while True:
            chunk = os.read(fd, _STREAM_CHUNK_BYTES)
            if not chunk:
                break
            hasher.update(chunk)
        _verify_post_read_stat(fd, before_fp)
    finally:
        os.close(fd)
    return hasher.hexdigest(), before_fp
