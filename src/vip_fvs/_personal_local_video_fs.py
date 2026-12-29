"""Safe descriptor-based filesystem helpers for Personal Local attempts."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import os
import stat
from pathlib import Path

from ._personal_local_video_records import (
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    _ATTEMPT_ID,
    _MAX_CANONICAL_RECORD_BYTES,
    _is_attempt_id_str,
)

def _directory_open_flags() -> int:
    return os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)


def _step_directory_component(dir_fd: int, component: str, flags: int, create: bool) -> int:
    try:
        return os.open(component, flags, dir_fd=dir_fd)
    except FileNotFoundError:
        if not create:
            raise
        try:
            os.mkdir(component, mode=0o700, dir_fd=dir_fd)
            os.fsync(dir_fd)
        except FileExistsError:
            pass
        return os.open(component, flags, dir_fd=dir_fd)


def _walk_directory_components(
    start_fd: int,
    components: tuple[str, ...],
    flags: int,
    create: bool,
) -> int:
    fd = start_fd
    try:
        for part in components:
            next_fd = _step_directory_component(fd, part, flags, create)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def _open_directory_darwin_fallback(
    parts: tuple[str, ...],
    flags: int,
    create: bool,
) -> int:
    from ._sandbox_fs import open_directory_sandbox_fallback_darwin

    try:
        start_fd, remaining = open_directory_sandbox_fallback_darwin(
            parts, flags=flags, allow_missing_suffix=create,
        )
        return _walk_directory_components(start_fd, tuple(remaining), flags, create)
    except FileNotFoundError:
        raise
    except OSError as fb_exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID") from fb_exc


def _traverse_directory_with_platform_fallback(path: Path, flags: int, create: bool) -> int:
    import errno
    import sys

    try:
        root_fd = os.open(os.sep, flags)
        return _walk_directory_components(root_fd, tuple(path.parts[1:]), flags, create)
    except FileNotFoundError:
        raise
    except OSError as exc:
        if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
            return _open_directory_darwin_fallback(path.parts, flags, create)
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID") from exc


def _open_personal_local_directory(path: Path, *, create: bool) -> int:
    if not path.is_absolute() or ".." in path.parts:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
    flags = _directory_open_flags()
    fd = -1
    try:
        fd = _traverse_directory_with_platform_fallback(path, flags, create)
        if not stat.S_ISDIR(os.fstat(fd).st_mode):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DIRECTORY_INVALID")
        opened, fd = fd, -1
        return opened
    finally:
        if fd >= 0:
            os.close(fd)


def _attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str) -> Path:
    if not _is_attempt_id_str(attempt_id):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ID_INVALID")
    namespace = startup.attempt_namespace
    if _ATTEMPT_ID.fullmatch(namespace) is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_INVALID")
    return Path(startup.output_root) / namespace / attempt_id


@contextmanager
def _locked_attempt_directory(startup: PersonalLocalStartupConfig, attempt_id: str):
    """Serialize constructor-claim and terminal journal transitions across processes."""
    directory_fd = _open_personal_local_directory(_attempt_directory(startup, attempt_id), create=False)
    lock_fd = -1
    try:
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        lock_fd = os.open(".state.lock", flags, 0o600, dir_fd=directory_fd)
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_LOCK_INVALID")
        os.fsync(directory_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        yield directory_fd
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_LOCK_FAILED") from exc
    finally:
        if lock_fd >= 0:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)
        os.close(directory_fd)


def _write_once(path: Path, raw: bytes, *, duplicate_code: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError as exc:
        raise PersonalLocalContractError(duplicate_code) from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_WRITE_FAILED") from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DURABILITY_FAILED") from exc


def _write_once_at(directory_fd: int, name: str, raw: bytes, *, duplicate_code: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(name, flags, 0o600, dir_fd=directory_fd)
    except FileExistsError as exc:
        raise PersonalLocalContractError(duplicate_code) from exc
    try:
        with os.fdopen(fd, "wb", closefd=True) as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.fsync(directory_fd)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_DURABILITY_FAILED") from exc


def _stat_file_identity_tuple(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _require_bounded_regular_single_link(info: os.stat_result, max_bytes: int) -> None:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID")
    if info.st_size > max_bytes:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID")


def _read_bounded_fd_bytes(fd: int, max_bytes: int) -> bytes:
    chunks = bytearray()
    while len(chunks) <= max_bytes:
        part = os.read(fd, min(65536, max_bytes + 1 - len(chunks)))
        if not part:
            break
        chunks.extend(part)
    return bytes(chunks)


def _read_regular_file_at(directory_fd: int, name: str, *, max_bytes: int = _MAX_CANONICAL_RECORD_BYTES) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(name, flags, dir_fd=directory_fd)
    except FileNotFoundError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNAVAILABLE") from exc
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_INVALID") from exc
    try:
        initial = os.fstat(fd)
        _require_bounded_regular_single_link(initial, max_bytes)
        payload = _read_bounded_fd_bytes(fd, max_bytes)
        final = os.fstat(fd)
        if len(payload) > max_bytes or _stat_file_identity_tuple(initial) != _stat_file_identity_tuple(final):
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_FILE_UNSTABLE")
        return payload
    finally:
        os.close(fd)
