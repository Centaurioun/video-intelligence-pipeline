"""Local bounded staging helper for pinned source files.

Copies a pinned regular-file descriptor into a private temporary directory while
computing SHA-256 and enforcing pre-staging and mid-copy source-byte, temporary-
storage, shared wall-clock deadline, and cooperative cancellation limits.

Unavoidable blocking filesystem calls:
  Individual synchronous POSIX syscalls (``os.fstat``, ``os.lseek``, ``os.read``
  of up to ``budget.chunk_bytes``, ``os.write``, ``os.close``, and directory
  cleanup) cannot be interrupted mid-syscall by cooperative polling. Deadline
  and cancellation checks execute before staging starts, before and after every
  chunk read, and before returning success; any abort cleans up partial copies.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
import tempfile
import time
from typing import Callable


@dataclass(frozen=True)
class StagingBudget:
    max_source_bytes: int
    max_temp_bytes: int
    chunk_bytes: int
    deadline: float
    cancelled: Callable[[], bool]


@dataclass(frozen=True)
class StagingResult:
    ok: bool
    refusal_code: str | None = None
    copy_dir: tempfile.TemporaryDirectory[str] | None = None
    copy_path: Path | None = None
    detail: str | None = None


def _check_abort(budget: StagingBudget) -> str | None:
    if budget.cancelled():
        return "CANCELLED"
    return "TIMEOUT_EXCEEDED" if time.monotonic() >= budget.deadline else None


def _check_size_limits(byte_count: int, budget: StagingBudget) -> str | None:
    if byte_count > budget.max_source_bytes:
        return "SOURCE_SIZE_LIMIT_EXCEEDED"
    if byte_count > budget.max_temp_bytes:
        return "TEMP_STORAGE_LIMIT_EXCEEDED"
    return None


def _preflight_fd(fd: int, budget: StagingBudget) -> str | None:
    abort = _check_abort(budget)
    if abort is not None:
        return abort
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        return "SOURCE_PIN_FAILED"
    return _check_size_limits(info.st_size, budget)


def _write_all(out_fd: int, chunk: bytes, budget: StagingBudget) -> str | None:
    view = memoryview(chunk)
    while view:
        abort = _check_abort(budget)
        if abort is not None:
            return abort
        written = os.write(out_fd, view)
        if written <= 0:
            return "SOURCE_STAGE_FAILED"
        view = view[written:]
    return None


def _copy_fd_bounded(fd: int, out_fd: int, digest, budget: StagingBudget) -> str | None:
    total = 0
    os.lseek(fd, 0, os.SEEK_SET)
    while True:
        abort = _check_abort(budget)
        if abort is not None:
            return abort
        chunk = os.read(fd, budget.chunk_bytes)
        if not chunk:
            return _check_abort(budget)
        total += len(chunk)
        limit_err = _check_size_limits(total, budget)
        if limit_err is not None:
            return limit_err
        write_err = _write_all(out_fd, chunk, budget)
        if write_err is not None:
            return write_err
        digest.update(chunk)


def _stage_into_dir(
    fd: int,
    copy_dir: tempfile.TemporaryDirectory[str],
    expected_sha256: str,
    budget: StagingBudget,
) -> StagingResult:
    os.chmod(copy_dir.name, 0o700)
    copy_path = Path(copy_dir.name) / "source"
    digest = hashlib.sha256()
    out_fd = os.open(copy_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        err = _copy_fd_bounded(fd, out_fd, digest, budget)
    finally:
        os.close(out_fd)
    if err is not None:
        return StagingResult(ok=False, refusal_code=err)
    if digest.hexdigest() != expected_sha256:
        return StagingResult(ok=False, refusal_code="SOURCE_REVISION_CHANGED")
    return StagingResult(ok=True, copy_dir=copy_dir, copy_path=copy_path)


def stage_verified_copy_bounded(
    fd: int,
    stage_dir: Path,
    expected_sha256: str,
    budget: StagingBudget,
) -> StagingResult:
    """Stage a SHA-256-verified copy with pre- and mid-copy resource controls."""
    pre_err = _preflight_fd(fd, budget)
    if pre_err is not None:
        return StagingResult(ok=False, refusal_code=pre_err)
    copy_dir = tempfile.TemporaryDirectory(dir=stage_dir)
    try:
        result = _stage_into_dir(fd, copy_dir, expected_sha256, budget)
    except OSError as exc:
        copy_dir.cleanup()
        return StagingResult(ok=False, refusal_code="SOURCE_STAGE_FAILED", detail=str(exc))
    if not result.ok:
        copy_dir.cleanup()
    return result
