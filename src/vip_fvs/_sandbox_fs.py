"""Pure-stdlib Darwin App Sandbox directory-open fallback helpers.

This module intentionally has zero VIP or Gate-0 dependencies so any
descriptor-relative filesystem boundary can share App Sandbox ancestor-EPERM
handling without introducing circular or domain imports.
"""
from __future__ import annotations

from collections.abc import Callable
import errno
import fcntl
import os
from pathlib import Path
import stat


class SandboxDirectorySymlinkError(OSError):
    """Raised when symlink refusal triggers inside Darwin App Sandbox fallback."""

    def __init__(self, filename: str, *, is_leaf: bool) -> None:
        super().__init__(errno.ELOOP, os.strerror(errno.ELOOP), filename)
        self.is_leaf = is_leaf


class SandboxDirectoryChangedError(OSError):
    """Raised when opened directory dev/ino differs from prior lstat."""

    def __init__(self, filename: str) -> None:
        super().__init__(errno.EINVAL, "directory identity changed during open", filename)


def macos_system_root_parts(abs_path: Path) -> tuple[str, ...]:
    """Normalize only verified root-owned macOS /var, /tmp, /etc aliases."""
    parts = abs_path.parts
    if len(parts) >= 2 and parts[0] == os.sep and parts[1] in {"var", "tmp", "etc"}:
        alias = Path(os.sep, parts[1])
        try:
            info = alias.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                and info.st_uid == 0
                and os.readlink(alias) == f"private/{parts[1]}"
                and Path(os.sep, "private", parts[1]).is_dir()
            ):
                return (os.sep, "private", parts[1], *parts[2:])
        except OSError:
            pass
    return parts


def open_directory_sandbox_fallback_darwin(
    parts: tuple[str, ...],
    *,
    flags: int | None = None,
    allow_missing_suffix: bool = False,
    check_ancestor: Callable[[os.stat_result], None] | None = None,
    verify_opened_fd: Callable[[int], None] | None = None,
) -> tuple[int, tuple[str, ...]]:
    """Open a granted directory directly on Darwin when App Sandbox denies ancestor O_RDONLY.

    Still verifies every reachable prefix via lstat (refusing symlinks and non-dirs),
    opens the deepest existing directory with O_RDONLY | O_DIRECTORY | O_NOFOLLOW,
    re-checks fstat dev/ino equality against lstat, and verifies kernel F_GETPATH.
    """
    if not parts or parts[0] != os.sep or len(parts) < 2:
        raise PermissionError(errno.EPERM, os.strerror(errno.EPERM), os.sep)

    rel_parts = parts[1:]
    existing_count = len(rel_parts)
    for idx in range(len(rel_parts)):
        prefix = Path(os.sep, *rel_parts[: idx + 1])
        try:
            info = prefix.lstat()
        except FileNotFoundError as exc:
            if allow_missing_suffix:
                existing_count = idx
                break
            raise exc
        except OSError as exc:
            if idx < len(rel_parts) - 1 and exc.errno in {errno.EPERM, errno.EACCES}:
                continue
            raise
        if stat.S_ISLNK(info.st_mode):
            raise SandboxDirectorySymlinkError(
                os.fspath(prefix), is_leaf=(idx == len(rel_parts) - 1)
            )
        if not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), os.fspath(prefix))
        if check_ancestor is not None:
            check_ancestor(info)

    target_parts = (os.sep, *rel_parts[:existing_count])
    remaining_parts = rel_parts[existing_count:]
    if len(target_parts) < 2:
        raise PermissionError(errno.EPERM, os.strerror(errno.EPERM), os.sep)

    target_dir = Path(*target_parts)
    target_lstat = target_dir.lstat()
    if stat.S_ISLNK(target_lstat.st_mode):
        raise SandboxDirectorySymlinkError(
            os.fspath(target_dir), is_leaf=(not remaining_parts)
        )
    if not stat.S_ISDIR(target_lstat.st_mode):
        raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), os.fspath(target_dir))

    open_flags = (
        flags
        if flags is not None
        else (
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_CLOEXEC", 0)
        )
    )
    fd = os.open(os.fspath(target_dir), open_flags)
    try:
        fd_stat = os.fstat(fd)
        if not stat.S_ISDIR(fd_stat.st_mode):
            raise NotADirectoryError(
                errno.ENOTDIR, os.strerror(errno.ENOTDIR), os.fspath(target_dir)
            )
        if (fd_stat.st_dev, fd_stat.st_ino) != (target_lstat.st_dev, target_lstat.st_ino):
            raise SandboxDirectoryChangedError(os.fspath(target_dir))
        f_getpath = getattr(fcntl, "F_GETPATH", None)
        if f_getpath is not None:
            raw_path = fcntl.fcntl(fd, f_getpath, b"\x00" * 1024)
            kernel_path = os.fsdecode(raw_path.split(b"\x00", 1)[0])
            expected_path = os.path.normpath(os.fspath(target_dir))
            if os.path.normpath(kernel_path) != expected_path:
                raise SandboxDirectorySymlinkError(os.fspath(target_dir), is_leaf=False)
        if verify_opened_fd is not None:
            verify_opened_fd(fd)
    except BaseException:
        os.close(fd)
        raise
    return fd, remaining_parts
