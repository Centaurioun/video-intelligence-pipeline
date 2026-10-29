"""Descriptor-relative filesystem primitives for bounded admission.

This module has no VIP-module dependencies; bounded_admission imports it one way.
"""
from __future__ import annotations

from dataclasses import dataclass
import errno
import os
import stat


class AdmissionError(ValueError):
    """A fail-closed refusal to admit a file."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class _DirectoryPolicy:
    not_directory: str
    changed: str
    unavailable: str
    metadata_failed: str


@dataclass(frozen=True)
class _OpenedFile:
    descriptor: int
    initial: os.stat_result


_ROOT_DIRECTORY_POLICY = _DirectoryPolicy(
    not_directory="ROOT_COMPONENT_NOT_DIRECTORY",
    changed="ROOT_COMPONENT_CHANGED",
    unavailable="ROOT_PATH_UNAVAILABLE",
    metadata_failed="ROOT_PATH_UNAVAILABLE",
)


_PARENT_DIRECTORY_POLICY = _DirectoryPolicy(
    not_directory="PATH_COMPONENT_NOT_DIRECTORY",
    changed="PATH_COMPONENT_CHANGED",
    unavailable="FILE_UNAVAILABLE",
    metadata_failed="FILE_METADATA_FAILED",
)


def _allocate_staging_buffer(size: int) -> bytearray:
    return bytearray(size)


def _open_root_component(parent_fd: int, component: str) -> int:
    return _open_directory_component(parent_fd, component, _ROOT_DIRECTORY_POLICY)


def _validate_directory_entry(info: os.stat_result, policy: _DirectoryPolicy) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISDIR(info.st_mode):
        raise AdmissionError(policy.not_directory)


def _open_directory_component(
    parent_fd: int, component: str, policy: _DirectoryPolicy,
) -> int:
    before = _stat_at(parent_fd, component)
    _validate_directory_entry(before, policy)
    child_fd = _open_directory_descriptor(parent_fd, component, policy.unavailable)
    try:
        after = _fstat_descriptor(child_fd, policy.metadata_failed)
        _validate_directory_identity(before, after, policy.changed)
        return child_fd
    except BaseException:
        _close_descriptor(child_fd)
        raise


def _open_directory_descriptor(
    parent_fd: int, component: str, unavailable_reason: str,
) -> int:
    try:
        return os.open(
            component,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AdmissionError("SYMLINK_REFUSED") from exc
        raise AdmissionError(unavailable_reason) from exc


def _validate_directory_identity(
    before: os.stat_result, after: os.stat_result, changed_reason: str,
) -> None:
    if not stat.S_ISDIR(after.st_mode):
        raise AdmissionError(changed_reason)
    if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
        raise AdmissionError(changed_reason)


def _open_parent_chain(root_fd: int, components: list[str]) -> list[int]:
    owned: list[int] = []
    parent_fd = root_fd
    try:
        for component in components:
            child_fd = _open_parent_directory(parent_fd, component)
            owned.append(child_fd)
            parent_fd = child_fd
        return owned
    except BaseException:
        _close_descriptors(list(reversed(owned)))
        raise


def _open_parent_directory(parent_fd: int, component: str) -> int:
    return _open_directory_component(parent_fd, component, _PARENT_DIRECTORY_POLICY)


def _open_regular_file(
    parent_fd: int, leaf: str, max_bytes: int,
) -> _OpenedFile:
    before = _stat_at(parent_fd, leaf)
    if stat.S_ISLNK(before.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISREG(before.st_mode):
        raise AdmissionError("NOT_REGULAR")
    fd = _open_file_descriptor(parent_fd, leaf)
    try:
        initial = _fstat_descriptor(fd)
        _validate_open_file(before, initial, max_bytes)
        return _OpenedFile(fd, initial)
    except BaseException:
        _close_descriptor(fd)
        raise


def _open_file_descriptor(parent_fd: int, leaf: str) -> int:
    try:
        return os.open(
            leaf,
            os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AdmissionError("SYMLINK_REFUSED") from exc
        raise AdmissionError("FILE_UNAVAILABLE") from exc


def _validate_open_file(
    before: os.stat_result, initial: os.stat_result, max_bytes: int,
) -> None:
    _validate_open_file_type(before, initial)
    _validate_open_file_snapshot(before, initial)
    _validate_file_size(initial.st_size, max_bytes)


def _validate_open_file_type(
    before: os.stat_result, initial: os.stat_result,
) -> None:
    if not stat.S_ISREG(initial.st_mode):
        raise AdmissionError("NOT_REGULAR")
    if (before.st_dev, before.st_ino) != (initial.st_dev, initial.st_ino):
        raise AdmissionError("PATH_IDENTITY_CHANGED")


def _validate_open_file_snapshot(
    before: os.stat_result, initial: os.stat_result,
) -> None:
    if _fingerprint(before) != _fingerprint(initial):
        raise AdmissionError("FILE_CHANGED")


def _validate_file_size(size: int, max_bytes: int) -> None:
    if size < 0:
        raise AdmissionError("FILE_SIZE_INVALID")
    if size > max_bytes:
        raise AdmissionError("FILE_TOO_LARGE")


def _read_bounded_bytes(fd: int, size: int, chunk_limit: int) -> bytearray:
    try:
        staging = _allocate_staging_buffer(size)
    except MemoryError as exc:
        raise AdmissionError("BUFFER_ALLOCATION_FAILED") from exc
    total = 0
    while total < size:
        request_size = min(chunk_limit, size - total)
        chunk = _read_chunk(fd, request_size)
        staging[total:total + len(chunk)] = chunk
        total += len(chunk)
    return staging


def _read_chunk(fd: int, request_size: int) -> bytes:
    try:
        chunk = os.read(fd, request_size)
    except OSError as exc:
        raise AdmissionError("FILE_READ_FAILED") from exc
    if not chunk:
        raise AdmissionError("READ_INCOMPLETE")
    if len(chunk) > request_size:
        raise AdmissionError("READ_OVERSIZED")
    return chunk


def _verify_read_path(
    root_fd: int,
    relative: list[str],
    parent_fds: list[int],
    opened_file: _OpenedFile,
) -> None:
    final_descriptor_info = _fstat_descriptor(opened_file.descriptor)
    parent_fd = parent_fds[-1] if parent_fds else root_fd
    _verify_parent_path(root_fd, relative[:-1], parent_fds)
    final_path_info = _stat_at(parent_fd, relative[-1])
    _verify_final_path(opened_file.initial, final_descriptor_info, final_path_info)


def _verify_parent_path(
    root_fd: int, parent_names: list[str], parent_fds: list[int],
) -> None:
    ancestor_fd = root_fd
    for component, child_fd in zip(parent_names, parent_fds):
        child_info = _fstat_descriptor(child_fd)
        path_info = _stat_at(ancestor_fd, component)
        if stat.S_ISLNK(path_info.st_mode) or not stat.S_ISDIR(path_info.st_mode):
            raise AdmissionError("PATH_IDENTITY_CHANGED")
        if (path_info.st_dev, path_info.st_ino) != (child_info.st_dev, child_info.st_ino):
            raise AdmissionError("PATH_IDENTITY_CHANGED")
        ancestor_fd = child_fd


def _verify_final_path(
    initial: os.stat_result,
    descriptor_info: os.stat_result,
    path_info: os.stat_result,
) -> None:
    _verify_final_path_identity(initial, path_info)
    _verify_file_fingerprint(initial, descriptor_info)
    _verify_file_fingerprint(initial, path_info)


def _verify_final_path_identity(
    initial: os.stat_result, path_info: os.stat_result,
) -> None:
    if stat.S_ISLNK(path_info.st_mode) or not stat.S_ISREG(path_info.st_mode):
        raise AdmissionError("PATH_IDENTITY_CHANGED")
    if (path_info.st_dev, path_info.st_ino) != (initial.st_dev, initial.st_ino):
        raise AdmissionError("PATH_IDENTITY_CHANGED")


def _verify_file_fingerprint(
    initial: os.stat_result, current: os.stat_result,
) -> None:
    if _fingerprint(current) != _fingerprint(initial):
        raise AdmissionError("FILE_CHANGED")


def _require_capabilities() -> None:
    if not _has_descriptor_capabilities():
        raise AdmissionError("NOFOLLOW_UNAVAILABLE")


def _has_descriptor_capabilities() -> bool:
    flags = ("O_NOFOLLOW", "O_DIRECTORY", "O_NONBLOCK")
    if os.name != "posix" or any(not getattr(os, flag, 0) for flag in flags):
        return False
    return (
        os.open in getattr(os, "supports_dir_fd", ())
        and os.stat in getattr(os, "supports_dir_fd", ())
        and os.stat in getattr(os, "supports_follow_symlinks", ())
    )


def _require_directory(fd: int) -> None:
    if not stat.S_ISDIR(_fstat_descriptor(fd, "ROOT_PATH_UNAVAILABLE").st_mode):
        raise AdmissionError("ROOT_NOT_DIRECTORY")


def _fstat_descriptor(fd: int, reason: str = "FILE_METADATA_FAILED") -> os.stat_result:
    try:
        return os.fstat(fd)
    except OSError as exc:
        raise AdmissionError(reason) from exc


def _close_descriptor(fd: int) -> None:
    try:
        os.close(fd)
    except OSError as exc:
        raise AdmissionError("DESCRIPTOR_CLOSE_FAILED") from exc


def _close_descriptors(descriptors: list[int]) -> None:
    first_error: OSError | None = None
    for descriptor in descriptors:
        try:
            os.close(descriptor)
        except OSError as exc:
            first_error = first_error or exc
    if first_error is not None:
        raise AdmissionError("DESCRIPTOR_CLOSE_FAILED") from first_error


def _stat_at(parent_fd: int, name: str) -> os.stat_result:
    try:
        return os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError as exc:
        raise AdmissionError("FILE_UNAVAILABLE") from exc
    except OSError as exc:
        raise AdmissionError("FILE_METADATA_FAILED") from exc


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
        info.st_mtime_ns, info.st_ctime_ns,
    )


def open_root_directory(components: list[str]) -> int:
    """Open / and traverse validated root components with held descriptors."""
    descriptor: int | None = None
    try:
        try:
            descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError as exc:
            raise AdmissionError("ROOT_PATH_UNAVAILABLE") from exc
        _require_directory(descriptor)
        for component in components:
            child_fd = _open_root_component(descriptor, component)
            previous_fd = descriptor
            descriptor = None
            try:
                _close_descriptor(previous_fd)
            except AdmissionError as close_error:
                try:
                    _close_descriptor(child_fd)
                except AdmissionError as cleanup_error:
                    close_error.add_note(f"child descriptor cleanup also failed: {cleanup_error}")
                raise
            descriptor = child_fd
        opened_fd = descriptor
        descriptor = None
        return opened_fd
    finally:
        if descriptor is not None:
            _close_descriptor(descriptor)
