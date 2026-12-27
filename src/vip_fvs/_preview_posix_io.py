"""POSIX symlink-chain and O_NOFOLLOW regular-file reading primitives."""

from __future__ import annotations

import errno
import os
import stat
import sys
from pathlib import Path

_DARWIN_SYSTEM_SYMLINK_ROOTS = frozenset(
    {(os.sep, "etc"), (os.sep, "tmp"), (os.sep, "var")}
)
_READ_NOFOLLOW_FLAGS = (
    os.O_RDONLY
    | os.O_NOFOLLOW
    | getattr(os, "O_CLOEXEC", 0)
    | getattr(os, "O_NONBLOCK", 0)
)
_SYMLINK_ERRNOS = frozenset({errno.ELOOP, getattr(errno, "EMLINK", -1)})


def _is_darwin_system_root_alias(parts: tuple[str, ...]) -> bool:
    """Allow macOS top-level /tmp, /var, /etc -> /private/... aliases only."""
    if sys.platform != "darwin":
        return False
    if parts[:2] not in _DARWIN_SYSTEM_SYMLINK_ROOTS:
        return False
    return os.path.islink(os.path.join(os.sep, parts[1]))


def _parent_start_index(parts: tuple[str, ...]) -> int:
    """Return the index of the first parent component to inspect."""
    if _is_darwin_system_root_alias(parts):
        return 2
    return 1


def _lstat_or_none(component_path: Path, *, label: str) -> os.stat_result | None:
    """Return os.lstat metadata, None if missing, or raise ValueError if unreadable."""
    try:
        return os.lstat(component_path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError(
            f"{label} parent directory is unreadable: {component_path}"
        ) from exc


def _assert_component_not_symlink(component_path: Path, *, label: str) -> None:
    """Fail closed if a single parent directory component is unreadable or a symlink."""
    info = _lstat_or_none(component_path, label=label)
    if info is None:
        return
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(
            f"{label} must not traverse symlink directory: {component_path}"
        )


def check_parent_components_no_symlink(path: Path, *, label: str) -> None:
    """Reject any symlink component along the parent directory chain."""
    parts = path.parent.parts
    if len(parts) <= 1:
        return
    start_idx = _parent_start_index(parts)
    cur = Path(*parts[:start_idx])
    for comp in parts[start_idx:]:
        cur = cur / comp
        _assert_component_not_symlink(cur, label=label)


def _raise_open_error(exc: OSError, *, path: Path, label: str) -> None:
    """Translate symlink open errnos to ValueError and re-raise other OSErrors."""
    if exc.errno in _SYMLINK_ERRNOS:
        raise ValueError(f"{label} must not be a symlink: {path}") from exc
    raise exc


def _open_nofollow_readonly(candidate: Path, *, path: Path, label: str) -> int:
    """Open a file descriptor read-only with O_NOFOLLOW, rejecting symlinks."""
    try:
        return os.open(candidate, _READ_NOFOLLOW_FLAGS)
    except OSError as exc:
        _raise_open_error(exc, path=path, label=label)
        raise


def _assert_regular_fd(fd: int, *, path: Path, label: str) -> None:
    """Close fd and raise ValueError unless fd refers to a regular file."""
    try:
        is_regular = stat.S_ISREG(os.fstat(fd).st_mode)
    except BaseException:
        os.close(fd)
        raise
    if not is_regular:
        os.close(fd)
        raise ValueError(f"{label} must be a regular file: {path}")


def _normalize_candidate_path(path: Path) -> Path:
    """Anchor relative paths to cwd without resolving symlinks."""
    if path.is_absolute():
        return path
    return Path.cwd() / path


def read_regular_file_nofollow(path: Path, *, label: str) -> bytes:
    """Open and read a regular non-symlink file using O_RDONLY | O_NOFOLLOW."""
    candidate = _normalize_candidate_path(path)
    check_parent_components_no_symlink(candidate, label=label)
    fd = _open_nofollow_readonly(candidate, path=path, label=label)
    _assert_regular_fd(fd, path=path, label=label)
    with os.fdopen(fd, "rb") as stream:
        return stream.read()
