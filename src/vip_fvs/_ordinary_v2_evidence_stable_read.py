"""Stable descriptor-backed file reads with single-link and stat-identity checks."""
from __future__ import annotations

import os
from pathlib import Path
import stat
import sys
from typing import Callable

from ._ordinary_v2_evidence_types import OrdinaryV2OutputInspectionDenied


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _verify_stable_path_read(
    path: Path, before: os.stat_result, after: os.stat_result, *, max_nlink: int = 1,
) -> None:
    if not (1 <= before.st_nlink <= max_nlink) or _stat_identity(before) != _stat_identity(after):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    try:
        current = os.lstat(path)
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ") from exc
    if stat.S_ISLNK(current.st_mode) or not stat.S_ISREG(current.st_mode):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    if (current.st_nlink, current.st_dev, current.st_ino) != (before.st_nlink, before.st_dev, before.st_ino):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")


def _open_regular_nofollow_nlink(path: Path, *, max_nlink: int) -> tuple[int, os.stat_result]:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_UNAVAILABLE_OR_UNSAFE") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not (1 <= info.st_nlink <= max_nlink):
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_NOT_REGULAR")
    except BaseException:
        os.close(fd)
        raise
    return fd, info


def _open_regular_nofollow(path: Path) -> tuple[int, os.stat_result]:
    return _open_regular_nofollow_nlink(path, max_nlink=1)


def _resolve_open_regular_nofollow() -> Callable[[Path], tuple[int, os.stat_result]]:
    """Honor monkeypatches applied to vip_fvs.ordinary_v2_output_evidence._open_regular_nofollow."""
    entry = sys.modules.get("vip_fvs.ordinary_v2_output_evidence")
    if entry is not None:
        return getattr(entry, "_open_regular_nofollow", _open_regular_nofollow)
    return _open_regular_nofollow


def _read_fd_stable(
    fd: int, path: Path, before: os.stat_result, *, max_nlink: int = 1,
) -> tuple[bytes, os.stat_result]:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 1024 * 1024)
        if not chunk:
            break
        chunks.append(chunk)
    after = os.fstat(fd)
    _verify_stable_path_read(path, before, after, max_nlink=max_nlink)
    return b"".join(chunks), after


def _read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    fd, before = _resolve_open_regular_nofollow()(path)
    try:
        return _read_fd_stable(fd, path, before)
    finally:
        os.close(fd)


def _read_published_evidence_stable(path: Path, *, max_nlink: int) -> tuple[bytes, os.stat_result]:
    fd, before = (
        _resolve_open_regular_nofollow()(path)
        if max_nlink == 1
        else _open_regular_nofollow_nlink(path, max_nlink=max_nlink)
    )
    try:
        return _read_fd_stable(fd, path, before, max_nlink=max_nlink)
    finally:
        os.close(fd)


def _bounded_descriptor_size(fd: int, maximum: int) -> int:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    if info.st_size < 0 or info.st_size > maximum:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    if info.st_nlink != 1:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    return info.st_size


def _bounded_artifact_size(path: Path, maximum: int) -> int:
    fd, info = _resolve_open_regular_nofollow()(path)
    try:
        if info.st_size < 0 or info.st_size > maximum:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        return info.st_size
    finally:
        os.close(fd)


def _read_fd_stable_bounded(
    fd: int, path: Path, before: os.stat_result, budget: tuple[int, int, list[int]],
) -> tuple[bytes, os.stat_result]:
    maximum, max_total, meter = budget
    if before.st_size < 0 or before.st_size > maximum:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    read_size = 0
    while read_size < before.st_size:
        request_size = min(1024 * 1024, before.st_size - read_size, max_total - meter[0])
        if request_size <= 0:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        chunk = os.read(fd, request_size)
        if not chunk:
            break
        read_size += len(chunk)
        meter[0] += len(chunk)
        if read_size > maximum:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        chunks.append(chunk)
    after = os.fstat(fd)
    _verify_stable_path_read(path, before, after)
    return b"".join(chunks), after


def _read_stable_bounded(
    path: Path, maximum: int, *, meter: list[int], max_total: int,
) -> tuple[bytes, os.stat_result]:
    fd, before = _resolve_open_regular_nofollow()(path)
    try:
        return _read_fd_stable_bounded(fd, path, before, (maximum, max_total, meter))
    finally:
        os.close(fd)
