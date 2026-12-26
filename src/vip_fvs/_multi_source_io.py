"""Hardened directory-fd I/O and reentrant flock lockfiles for multi-source state."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import secrets
import stat
import threading
from typing import Iterator

from .source_adapter import _macos_system_root_parts

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_DIR_OPEN_FLAGS = os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC
_LOCK_OPEN_FLAGS = os.O_CREAT | os.O_RDWR | _O_NOFOLLOW | _O_CLOEXEC
_TEMP_OPEN_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC

_THREAD_LOCKS = threading.local()


def _held_lock_counts() -> dict[tuple[int, int], int]:
    counts = getattr(_THREAD_LOCKS, "counts", None)
    if counts is None:
        counts = {}
        _THREAD_LOCKS.counts = counts
    return counts


def _validate_path_segments(path: Path, error_type: type[Exception], code: str) -> None:
    if "\x00" in os.fspath(path):
        raise error_type(code)
    if ".." in path.parts:
        raise error_type(code)


def _validate_leaf_path(path: Path, error_type: type[Exception], code: str) -> str:
    _validate_path_segments(path, error_type, code)
    if path.name in {"", ".", ".."}:
        raise error_type(code)
    return path.name


def _try_lstat_part(
    parent_fd: int, part: str, error_type: type[Exception], code: str
) -> os.stat_result | None:
    try:
        return os.lstat(part, dir_fd=parent_fd)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise error_type(f"{code}: {exc}") from exc


def _mkdir_part(parent_fd: int, part: str, error_type: type[Exception], code: str) -> None:
    try:
        os.mkdir(part, 0o755, dir_fd=parent_fd)
    except FileExistsError:
        pass
    except OSError as exc:
        raise error_type(f"{code}: {exc}") from exc


def _lstat_or_mkdir_part(
    parent_fd: int, part: str, error_type: type[Exception], code: str
) -> os.stat_result:
    info = _try_lstat_part(parent_fd, part, error_type, code)
    if info is not None:
        return info
    _mkdir_part(parent_fd, part, error_type, code)
    created = _try_lstat_part(parent_fd, part, error_type, code)
    if created is None:
        raise error_type(code)
    return created


def _open_or_create_dir_part(
    parent_fd: int, part: str, error_type: type[Exception], code: str
) -> int:
    info = _lstat_or_mkdir_part(parent_fd, part, error_type, code)
    if not stat.S_ISDIR(info.st_mode):
        raise error_type(code)
    try:
        return os.open(part, _DIR_OPEN_FLAGS, dir_fd=parent_fd)
    except OSError as exc:
        raise error_type(f"{code}: {exc}") from exc


def _resolve_abs_dir(dir_path: Path) -> Path:
    base = dir_path if dir_path.is_absolute() else (Path.cwd() / dir_path)
    return Path(os.path.normpath(base))


def _open_root_dir(error_type: type[Exception], code: str) -> int:
    try:
        return os.open(os.sep, _DIR_OPEN_FLAGS)
    except OSError as exc:
        raise error_type(f"{code}: {exc}") from exc


def _ensure_dir_nofollow(dir_path: Path, error_type: type[Exception], code: str) -> int:
    _validate_path_segments(dir_path, error_type, code)
    parts = _macos_system_root_parts(_resolve_abs_dir(dir_path))
    fd = _open_root_dir(error_type, code)
    try:
        for part in parts[1:]:
            child = _open_or_create_dir_part(fd, part, error_type, code)
            os.close(fd)
            fd = child
    except BaseException:
        os.close(fd)
        raise
    return fd


def _assert_regular_stat(info: os.stat_result, error_type: type[Exception], code: str) -> None:
    if not stat.S_ISREG(info.st_mode):
        raise error_type(code)
    if info.st_nlink != 1:
        raise error_type(code)


def _assert_optional_regular_at(
    parent_fd: int, name: str, error_type: type[Exception], code: str
) -> None:
    info = _try_lstat_part(parent_fd, name, error_type, code)
    if info is not None:
        _assert_regular_stat(info, error_type, code)


def _open_lockfile_at(
    parent_fd: int, name: str, error_type: type[Exception], code: str
) -> tuple[int, tuple[int, int]]:
    _assert_optional_regular_at(parent_fd, name, error_type, code)
    try:
        fd = os.open(name, _LOCK_OPEN_FLAGS, 0o600, dir_fd=parent_fd)
    except OSError as exc:
        raise error_type(f"{code}: {exc}") from exc
    try:
        info = os.fstat(fd)
        _assert_regular_stat(info, error_type, code)
        os.fchmod(fd, 0o600)
    except BaseException:
        os.close(fd)
        raise
    return fd, (info.st_dev, info.st_ino)


def _unlock_and_close(fd: int, *, suppress_errors: bool = False) -> None:
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        if not suppress_errors:
            raise
    finally:
        os.close(fd)


def _acquire_exclusive_flock(fd: int, error_type: type[Exception], code: str) -> None:
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        _assert_regular_stat(os.fstat(fd), error_type, code)
    except OSError as exc:
        _unlock_and_close(fd, suppress_errors=True)
        raise error_type(f"{code}: {exc}") from exc
    except BaseException:
        _unlock_and_close(fd, suppress_errors=True)
        raise


@contextmanager
def exclusive_file_lock(
    lock_path: Path, *, error_type: type[Exception], code: str
) -> Iterator[None]:
    """Acquire a validated, same-thread-reentrant exclusive flock on ``lock_path``."""
    lock_name = _validate_leaf_path(lock_path, error_type, code)
    parent_fd = _ensure_dir_nofollow(lock_path.parent, error_type, code)
    try:
        fd, lock_key = _open_lockfile_at(parent_fd, lock_name, error_type, code)
    finally:
        os.close(parent_fd)
    counts = _held_lock_counts()
    if counts.get(lock_key, 0) > 0:
        os.close(fd)
        counts[lock_key] += 1
        try:
            yield
        finally:
            counts[lock_key] -= 1
        return
    _acquire_exclusive_flock(fd, error_type, code)
    counts[lock_key] = 1
    try:
        yield
    finally:
        counts.pop(lock_key, None)
        _unlock_and_close(fd)


def _create_temp_file_at(
    parent_fd: int, leaf_name: str, error_type: type[Exception], code: str
) -> tuple[int, str]:
    for _ in range(10):
        candidate = f".{leaf_name}.{secrets.token_hex(12)}.tmp"
        try:
            fd = os.open(candidate, _TEMP_OPEN_FLAGS, 0o600, dir_fd=parent_fd)
            return fd, candidate
        except FileExistsError:
            continue
        except OSError as exc:
            raise error_type(f"{code}: {exc}") from exc
    raise error_type(f"{code}: temporary file retries exhausted")


def _write_temp_bytes(fd: int, payload: bytes) -> None:
    with os.fdopen(fd, "wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _unlink_quietly_at(parent_fd: int, name: str) -> None:
    try:
        os.unlink(name, dir_fd=parent_fd)
    except FileNotFoundError:
        pass


def atomic_write_regular_file(
    target: Path, payload: bytes, *, error_type: type[Exception], code: str
) -> None:
    """Atomically write ``payload`` to ``target`` using dir_fd, O_NOFOLLOW, and fsync."""
    leaf_name = _validate_leaf_path(target, error_type, code)
    parent_fd = _ensure_dir_nofollow(target.parent, error_type, code)
    tmp_name = ""
    try:
        _assert_optional_regular_at(parent_fd, leaf_name, error_type, code)
        fd, tmp_name = _create_temp_file_at(parent_fd, leaf_name, error_type, code)
        try:
            _write_temp_bytes(fd, payload)
            os.replace(tmp_name, leaf_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
            tmp_name = ""
            os.fsync(parent_fd)
        except OSError as exc:
            raise error_type(f"{code}: {exc}") from exc
    finally:
        if tmp_name:
            _unlink_quietly_at(parent_fd, tmp_name)
        os.close(parent_fd)
