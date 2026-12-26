"""Shared lock coordinator and link-safe atomic I/O for multi-source state.

This module centralizes:
1. ``MultiSourceStateLock``: a re-entrant-per-thread, cross-process ``fcntl.flock``
   context manager that validates lockfiles with ``O_CREAT | O_RDWR | O_NOFOLLOW``,
   ``S_ISREG``, and ``st_nlink == 1`` and always acquires locks in canonical order
   (``index_root`` lock before ``journal_path`` lock) to prevent deadlocks.
2. ``read_regular_file_bytes``: bounded, ``O_NOFOLLOW``, ``S_ISREG``,
   ``st_nlink == 1`` reads delegating to ``source_adapter._read_regular_file_bytes``.
3. ``atomic_write_regular_file``: ``O_DIRECTORY | O_NOFOLLOW`` parent ``dir_fd``,
   ``O_CREAT | O_EXCL | O_NOFOLLOW`` ``0o600`` temp file, file ``os.fsync``,
   ``os.replace`` via ``dir_fd``, and fail-closed parent directory ``os.fsync``.
"""
from __future__ import annotations

from dataclasses import dataclass
import errno
import fcntl
import os
from pathlib import Path
import secrets
import stat
import threading
from typing import Any

from .source_adapter import (
    _macos_system_root_parts,
    _open_parent_dir_nofollow,
    _read_regular_file_bytes,
)

INDEX_STATE_LOCK_NAME = ".vip_fvs_multi_source_state.lock"
DEFAULT_MAX_STATE_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_BINDING_BYTES = 64 * 1024

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)

_REGISTRY_GUARD = threading.Lock()
_THREAD_LOCKS: dict[Path, threading.RLock] = {}
_THREAD_STATE = threading.local()


@dataclass
class _HeldLock:
    fd: int
    kind: str
    count: int


def _held_locks() -> dict[Path, _HeldLock]:
    held = getattr(_THREAD_STATE, "held_locks", None)
    if held is None:
        held = {}
        _THREAD_STATE.held_locks = held
    return held


def _validate_path_syntax(path: str | Path, *, code_prefix: str) -> Path:
    raw = os.fspath(path)
    if not raw or "\x00" in raw:
        raise ValueError(f"{code_prefix}_PATH_INVALID")
    target = Path(raw)
    if ".." in target.parts or target.name in {"", ".", ".."}:
        raise ValueError(f"{code_prefix}_PATH_INVALID")
    return target


def ensure_dir_nofollow(path: str | Path, *, code_prefix: str = "STATE") -> Path:
    """Validate existing path components without following symlinks and create missing dirs."""
    raw = os.fspath(path)
    if not raw or "\x00" in raw:
        raise ValueError(f"{code_prefix}_PATH_INVALID")
    target = Path(raw)
    if ".." in target.parts:
        raise ValueError(f"{code_prefix}_PATH_INVALID")
    abs_dir = Path(os.path.normpath((Path.cwd() / target) if not target.is_absolute() else target))
    parts = _macos_system_root_parts(abs_dir)
    fd = os.open(os.sep, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC)
    try:
        for part in parts[1:]:
            try:
                info = os.lstat(part, dir_fd=fd)
            except FileNotFoundError:
                try:
                    os.mkdir(part, 0o755, dir_fd=fd)
                except FileExistsError:
                    pass
                info = os.lstat(part, dir_fd=fd)
            except OSError as exc:
                raise ValueError(f"{code_prefix}_DIR_UNAVAILABLE") from exc
            if stat.S_ISLNK(info.st_mode):
                raise ValueError(f"{code_prefix}_SYMLINK_REFUSED")
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"{code_prefix}_NOT_DIRECTORY")
            try:
                child = os.open(
                    part,
                    os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
                    dir_fd=fd,
                )
            except OSError as exc:
                if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                    raise ValueError(f"{code_prefix}_SYMLINK_REFUSED") from exc
                raise ValueError(f"{code_prefix}_DIR_UNAVAILABLE") from exc
            os.close(fd)
            fd = child
    finally:
        os.close(fd)
    return abs_dir.resolve(strict=True)


def read_regular_file_bytes(
    path: str | Path,
    *,
    allowed_root: str | Path | None = None,
    max_bytes: int = DEFAULT_MAX_STATE_BYTES,
    missing_error: str | None = None,
    code_prefix: str = "STATE",
) -> bytes:
    """Safely read a regular, non-symlink, single-link file with a strict byte cap."""
    return _read_regular_file_bytes(
        path,
        allowed_root=allowed_root,
        max_bytes=max_bytes,
        missing_error=missing_error,
        code_prefix=code_prefix,
    )


def atomic_write_regular_file(
    path: str | Path,
    payload: bytes,
    *,
    temp_prefix: str = ".vip-fvs-state-",
    code_prefix: str = "STATE",
) -> None:
    """Atomically write ``payload`` via ``dir_fd`` with fail-closed parent ``fsync``."""
    target = _validate_path_syntax(path, code_prefix=code_prefix)
    ensure_dir_nofollow(target.parent, code_prefix=code_prefix)
    parent_fd, leaf_name, _ = _open_parent_dir_nofollow(target, code_prefix=code_prefix)
    tmp_name = ""
    try:
        try:
            dst_info = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError:
            dst_info = None
        if dst_info is not None:
            if stat.S_ISLNK(dst_info.st_mode):
                raise ValueError(f"{code_prefix}_SYMLINK_REFUSED")
            if not stat.S_ISREG(dst_info.st_mode):
                raise ValueError(f"{code_prefix}_NOT_REGULAR_FILE")
            if dst_info.st_nlink != 1:
                raise ValueError(f"{code_prefix}_HARDLINK_REFUSED")

        for _ in range(10):
            candidate_tmp = f"{temp_prefix}{secrets.token_hex(12)}.tmp"
            try:
                descriptor = os.open(
                    candidate_tmp,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC,
                    0o600,
                    dir_fd=parent_fd,
                )
                tmp_name = candidate_tmp
                break
            except FileExistsError:
                continue
        else:
            raise FileExistsError(f"{code_prefix}_TEMP_EXHAUSTED")

        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(tmp_name, leaf_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        tmp_name = ""
        os.fsync(parent_fd)
    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        os.close(parent_fd)


def _index_lock_path(index_root: str | Path) -> Path:
    root = _validate_path_syntax(index_root, code_prefix="MULTI_SOURCE_LOCK")
    return root / INDEX_STATE_LOCK_NAME


def _journal_lock_path(journal_path: str | Path) -> Path:
    journal = _validate_path_syntax(journal_path, code_prefix="MULTI_SOURCE_LOCK")
    return journal.parent / f".{journal.name}.lock"


def _open_and_flock(lock_path: Path) -> int:
    ensure_dir_nofollow(lock_path.parent, code_prefix="MULTI_SOURCE_LOCK")
    parent_fd, leaf_name, _ = _open_parent_dir_nofollow(lock_path, code_prefix="MULTI_SOURCE_LOCK")
    fd: int | None = None
    try:
        try:
            linfo = os.lstat(leaf_name, dir_fd=parent_fd)
        except FileNotFoundError:
            linfo = None
        if linfo is not None:
            if stat.S_ISLNK(linfo.st_mode):
                raise ValueError("MULTI_SOURCE_LOCK_SYMLINK_REFUSED")
            if not stat.S_ISREG(linfo.st_mode):
                raise ValueError("MULTI_SOURCE_LOCK_NOT_REGULAR_FILE")
            if linfo.st_nlink != 1:
                raise ValueError("MULTI_SOURCE_LOCK_HARDLINK_REFUSED")

        try:
            fd = os.open(
                leaf_name,
                os.O_CREAT | os.O_RDWR | _O_NOFOLLOW | _O_CLOEXEC,
                0o600,
                dir_fd=parent_fd,
            )
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError("MULTI_SOURCE_LOCK_SYMLINK_REFUSED") from exc
            raise

        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("MULTI_SOURCE_LOCK_NOT_REGULAR_FILE")
        if info.st_nlink != 1:
            raise ValueError("MULTI_SOURCE_LOCK_HARDLINK_REFUSED")
        if linfo is not None and (info.st_dev, info.st_ino) != (linfo.st_dev, linfo.st_ino):
            raise ValueError("MULTI_SOURCE_LOCK_IDENTITY_CHANGED")

        fcntl.flock(fd, fcntl.LOCK_EX)

        after_linfo = os.lstat(leaf_name, dir_fd=parent_fd)
        after_finfo = os.fstat(fd)
        if stat.S_ISLNK(after_linfo.st_mode):
            raise ValueError("MULTI_SOURCE_LOCK_SYMLINK_REFUSED")
        if not stat.S_ISREG(after_finfo.st_mode) or after_finfo.st_nlink != 1:
            raise ValueError("MULTI_SOURCE_LOCK_HARDLINK_REFUSED")
        if (after_linfo.st_dev, after_linfo.st_ino) != (after_finfo.st_dev, after_finfo.st_ino):
            raise ValueError("MULTI_SOURCE_LOCK_IDENTITY_CHANGED")

        acquired_fd = fd
        fd = None
        return acquired_fd
    except BaseException:
        if fd is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
            os.close(fd)
        raise
    finally:
        os.close(parent_fd)


class MultiSourceStateLock:
    """Deterministic multi-source writer lock coordinator.

    Always acquires ``index_root`` lock before ``journal_path`` lock to enforce
    a single canonical lock order across indexing, reconciliation, and recovery.
    Re-entrant within the same thread while serializing across threads and
    processes.
    """

    def __init__(
        self,
        *,
        index_root: str | Path | None = None,
        journal_path: str | Path | None = None,
    ) -> None:
        if index_root is None and journal_path is None:
            raise ValueError("MULTI_SOURCE_LOCK_TARGET_REQUIRED")
        self._targets: list[tuple[str, Path]] = []
        if index_root is not None:
            self._targets.append(("index_root", _index_lock_path(index_root)))
        if journal_path is not None:
            self._targets.append(("journal", _journal_lock_path(journal_path)))
        self._acquired: list[tuple[Path, threading.RLock]] = []

    @property
    def lock_paths(self) -> tuple[Path, ...]:
        """Return lockfile paths in canonical acquisition order."""
        return tuple(path for _, path in self._targets)

    def __enter__(self) -> "MultiSourceStateLock":
        held = _held_locks()
        seen: set[Path] = set()
        try:
            for kind, raw_lock_path in self._targets:
                resolved_parent = ensure_dir_nofollow(
                    raw_lock_path.parent, code_prefix="MULTI_SOURCE_LOCK"
                )
                canonical = resolved_parent / raw_lock_path.name
                if canonical in seen:
                    continue
                seen.add(canonical)

                with _REGISTRY_GUARD:
                    tlock = _THREAD_LOCKS.get(canonical)
                    if tlock is None:
                        tlock = threading.RLock()
                        _THREAD_LOCKS[canonical] = tlock

                tlock.acquire()
                try:
                    entry = held.get(canonical)
                    if entry is not None:
                        entry.count += 1
                    else:
                        if kind == "index_root" and any(
                            item.kind == "journal" for item in held.values()
                        ):
                            raise RuntimeError("MULTI_SOURCE_LOCK_ORDER_VIOLATION")
                        fd = _open_and_flock(canonical)
                        held[canonical] = _HeldLock(fd=fd, kind=kind, count=1)
                except BaseException:
                    tlock.release()
                    raise
                self._acquired.append((canonical, tlock))
        except BaseException:
            self._release_all()
            raise
        return self

    def _release_all(self) -> None:
        held = _held_locks()
        while self._acquired:
            canonical, tlock = self._acquired.pop()
            try:
                entry = held.get(canonical)
                if entry is not None:
                    entry.count -= 1
                    if entry.count <= 0:
                        held.pop(canonical, None)
                        try:
                            fcntl.flock(entry.fd, fcntl.LOCK_UN)
                        finally:
                            os.close(entry.fd)
            finally:
                tlock.release()

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._release_all()

    def read_bytes(
        self,
        path: str | Path,
        *,
        allowed_root: str | Path | None = None,
        max_bytes: int = DEFAULT_MAX_STATE_BYTES,
        missing_error: str | None = None,
        code_prefix: str = "STATE",
    ) -> bytes:
        return read_regular_file_bytes(
            path,
            allowed_root=allowed_root,
            max_bytes=max_bytes,
            missing_error=missing_error,
            code_prefix=code_prefix,
        )

    def atomic_write(
        self,
        path: str | Path,
        payload: bytes,
        *,
        temp_prefix: str = ".vip-fvs-state-",
        code_prefix: str = "STATE",
    ) -> None:
        atomic_write_regular_file(
            path,
            payload,
            temp_prefix=temp_prefix,
            code_prefix=code_prefix,
        )


__all__ = [
    "DEFAULT_MAX_BINDING_BYTES",
    "DEFAULT_MAX_STATE_BYTES",
    "INDEX_STATE_LOCK_NAME",
    "MultiSourceStateLock",
    "atomic_write_regular_file",
    "ensure_dir_nofollow",
    "read_regular_file_bytes",
]
