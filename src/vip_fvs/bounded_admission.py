"""Bounded, descriptor-based admission of files beneath a trusted root."""
from __future__ import annotations

from dataclasses import dataclass, field
import errno
import hashlib
import os
from pathlib import Path
import re
import stat


class AdmissionError(ValueError):
    """A fail-closed refusal to admit a file."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


_TRUSTED_ROOT_TOKEN = object()
_ADMITTED_BYTES_TOKEN = object()


@dataclass(frozen=True)
class AdmissionLimits:
    max_bytes: int
    chunk_bytes: int

    def __post_init__(self) -> None:
        if not all(_is_positive_integer(value) for value in (self.max_bytes, self.chunk_bytes)):
            raise AdmissionError("LIMITS_INVALID")


@dataclass(frozen=True)
class AdmittedFileBytes:
    source_locator: str
    data: bytes
    sha256: str
    expected_sha256: str | None
    device: int
    inode: int
    _token: object | None = field(default=None, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._token is not _ADMITTED_BYTES_TOKEN:
            raise AdmissionError("ADMISSION_OBJECT_UNVALIDATED")
        if type(self.data) is not bytes:
            raise AdmissionError("ADMISSION_DATA_NOT_IMMUTABLE")

    @property
    def byte_count(self) -> int:
        return len(self.data)

    @property
    def file_identity(self) -> tuple[int, int]:
        return self.device, self.inode

    @property
    def digest_verified(self) -> bool:
        return (
            self._token is _ADMITTED_BYTES_TOKEN
            and type(self.data) is bytes
            and self.expected_sha256 is not None
            and self.sha256 == self.expected_sha256
        )


class TrustedRoot:
    def __init__(
        self, path: Path, fd: int, *, _token: object | None = None,
    ) -> None:
        if _token is not _TRUSTED_ROOT_TOKEN:
            raise AdmissionError("ROOT_CAPABILITY_UNVALIDATED")
        self.path = path
        self._fd = fd
        self._closed = False

    def _require_open(self) -> int:
        if self._closed:
            raise AdmissionError("TRUSTED_ROOT_CLOSED")
        return self._fd

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            _close_descriptor(self._fd)

    def __enter__(self) -> TrustedRoot:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def _allocate_staging_buffer(size: int) -> bytearray:
    return bytearray(size)


def _is_positive_integer(value: object) -> bool:
    return type(value) is int and value > 0


def _new_admitted_file_bytes(
    *,
    source_locator: str,
    data: bytes,
    sha256: str,
    expected_sha256: str | None,
    device: int,
    inode: int,
) -> AdmittedFileBytes:
    # The init=False token is omitted by dataclasses.replace. This blocks
    # accidental reconstruction, not hostile code using object.__setattr__.
    admitted = object.__new__(AdmittedFileBytes)
    for name, value in (
        ("source_locator", source_locator),
        ("data", data),
        ("sha256", sha256),
        ("expected_sha256", expected_sha256),
        ("device", device),
        ("inode", inode),
        ("_token", _ADMITTED_BYTES_TOKEN),
    ):
        object.__setattr__(admitted, name, value)
    admitted.__post_init__()
    return admitted


def open_trusted_root(root: str | os.PathLike[str]) -> TrustedRoot:
    """Open and validate a trusted directory root from the filesystem anchor."""
    _require_capabilities()
    root_path, components = _root_components(root)
    descriptor: int | None = None
    try:
        descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        _require_directory(descriptor)
        for component in components:
            child = _open_root_component(descriptor, component)
            try:
                _close_descriptor(descriptor)
            except AdmissionError:
                _close_descriptor(child)
                raise
            descriptor = child
        capability = TrustedRoot(root_path, descriptor, _token=_TRUSTED_ROOT_TOKEN)
        descriptor = None
        return capability
    except OSError as exc:
        raise AdmissionError("ROOT_PATH_UNAVAILABLE") from exc
    finally:
        if descriptor is not None:
            _close_descriptor(descriptor)


def _root_components(root: str | os.PathLike[str]) -> tuple[Path, list[str]]:
    text = _path_text(root)
    if not text.startswith("/") or "\\" in text or "\x00" in text:
        raise AdmissionError("ROOT_PATH_INVALID")
    components = [] if text == "/" else text.split("/")[1:]
    if any(component in ("", ".", "..") for component in components):
        raise AdmissionError("ROOT_PATH_INVALID")
    return Path(text), components


def _open_root_component(parent_fd: int, component: str) -> int:
    before = _stat_at(parent_fd, component)
    _validate_root_directory_entry(before)
    child_fd = _open_root_directory_descriptor(parent_fd, component)
    try:
        after = _fstat_descriptor(child_fd, "ROOT_PATH_UNAVAILABLE")
        _validate_root_directory_identity(before, after)
        return child_fd
    except BaseException:
        _close_descriptor(child_fd)
        raise


def _validate_root_directory_entry(info: os.stat_result) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISDIR(info.st_mode):
        raise AdmissionError("ROOT_COMPONENT_NOT_DIRECTORY")


def _open_root_directory_descriptor(parent_fd: int, component: str) -> int:
    try:
        return os.open(
            component,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AdmissionError("SYMLINK_REFUSED") from exc
        raise AdmissionError("ROOT_PATH_UNAVAILABLE") from exc


def _validate_root_directory_identity(
    before: os.stat_result, after: os.stat_result,
) -> None:
    if not stat.S_ISDIR(after.st_mode):
        raise AdmissionError("ROOT_COMPONENT_CHANGED")
    if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
        raise AdmissionError("ROOT_COMPONENT_CHANGED")


def admit_relative_file_bytes(
    root: TrustedRoot,
    relative_path: str | os.PathLike[str],
    *,
    limits: AdmissionLimits,
    expected_sha256: str | None = None,
) -> AdmittedFileBytes:
    """Read one bounded regular file and bind the digest to the returned bytes."""
    root_fd, relative = _validate_admission_request(
        root, relative_path, limits, expected_sha256
    )
    owned_parent_fds = _open_parent_chain(root_fd, relative[:-1])
    parent_fd = owned_parent_fds[-1] if owned_parent_fds else root_fd
    file_fd: int | None = None
    staging: bytearray | None = None
    try:
        leaf = relative[-1]
        file_fd, initial = _open_regular_file(parent_fd, leaf, limits.max_bytes)
        staging = _read_bounded_bytes(file_fd, initial.st_size, limits.chunk_bytes)
        _verify_read_path(root_fd, relative, owned_parent_fds, file_fd, initial)
        immutable = bytes(staging)
        del staging
        staging = None
        digest = hashlib.sha256(immutable).hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise AdmissionError("DIGEST_MISMATCH")
        return _new_admitted_file_bytes(
            source_locator="/".join(relative),
            data=immutable,
            sha256=digest,
            expected_sha256=expected_sha256,
            device=initial.st_dev,
            inode=initial.st_ino,
        )
    finally:
        descriptors = ([file_fd] if file_fd is not None else []) + list(
            reversed(owned_parent_fds)
        )
        _close_descriptors(descriptors)


def _validate_admission_request(
    root: TrustedRoot,
    relative_path: str | os.PathLike[str],
    limits: AdmissionLimits,
    expected_sha256: str | None,
) -> tuple[int, list[str]]:
    if not isinstance(root, TrustedRoot):
        raise AdmissionError("ROOT_CAPABILITY_UNVALIDATED")
    if not isinstance(limits, AdmissionLimits):
        raise AdmissionError("LIMITS_INVALID")
    root_fd = root._require_open()
    _require_capabilities()
    relative = _relative_components(relative_path)
    if not relative:
        raise AdmissionError("INVALID_RELATIVE_PATH")
    if expected_sha256 is not None:
        if (not isinstance(expected_sha256, str)
                or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None):
            raise AdmissionError("EXPECTED_DIGEST_INVALID")
    return root_fd, relative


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
    before = _stat_at(parent_fd, component)
    if stat.S_ISLNK(before.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISDIR(before.st_mode):
        raise AdmissionError("PATH_COMPONENT_NOT_DIRECTORY")
    child_fd = _open_directory_descriptor(parent_fd, component)
    try:
        child_info = _fstat_descriptor(child_fd)
        if not stat.S_ISDIR(child_info.st_mode):
            raise AdmissionError("PATH_COMPONENT_CHANGED")
        if (before.st_dev, before.st_ino) != (child_info.st_dev, child_info.st_ino):
            raise AdmissionError("PATH_COMPONENT_CHANGED")
        return child_fd
    except BaseException:
        _close_descriptor(child_fd)
        raise


def _open_directory_descriptor(parent_fd: int, component: str) -> int:
    try:
        return os.open(
            component,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AdmissionError("SYMLINK_REFUSED") from exc
        raise AdmissionError("FILE_UNAVAILABLE") from exc


def _open_regular_file(
    parent_fd: int, leaf: str, max_bytes: int,
) -> tuple[int, os.stat_result]:
    before = _stat_at(parent_fd, leaf)
    if stat.S_ISLNK(before.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISREG(before.st_mode):
        raise AdmissionError("NOT_REGULAR")
    fd = _open_file_descriptor(parent_fd, leaf)
    try:
        initial = _fstat_descriptor(fd)
        _validate_open_file(before, initial, max_bytes)
        return fd, initial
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
        try:
            chunk = os.read(fd, request_size)
        except OSError as exc:
            raise AdmissionError("FILE_READ_FAILED") from exc
        if not chunk:
            raise AdmissionError("READ_INCOMPLETE")
        if len(chunk) > request_size:
            raise AdmissionError("READ_OVERSIZED")
        staging[total:total + len(chunk)] = chunk
        total += len(chunk)
    return staging


def _verify_read_path(
    root_fd: int,
    relative: list[str],
    parent_fds: list[int],
    file_fd: int,
    initial: os.stat_result,
) -> None:
    final_descriptor_info = _fstat_descriptor(file_fd)
    parent_fd = parent_fds[-1] if parent_fds else root_fd
    _verify_parent_path(root_fd, relative[:-1], parent_fds)
    final_path_info = _stat_at(parent_fd, relative[-1])
    _verify_final_path(initial, final_descriptor_info, final_path_info)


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
    if stat.S_ISLNK(path_info.st_mode) or not stat.S_ISREG(path_info.st_mode):
        raise AdmissionError("PATH_IDENTITY_CHANGED")
    if (path_info.st_dev, path_info.st_ino) != (initial.st_dev, initial.st_ino):
        raise AdmissionError("PATH_IDENTITY_CHANGED")
    if _fingerprint(descriptor_info) != _fingerprint(initial):
        raise AdmissionError("FILE_CHANGED")
    if _fingerprint(path_info) != _fingerprint(initial):
        raise AdmissionError("FILE_CHANGED")


def _path_text(value: str | os.PathLike[str]) -> str:
    try:
        text = os.fspath(value)
    except TypeError as exc:
        raise AdmissionError("PATH_INVALID") from exc
    if not isinstance(text, str):
        raise AdmissionError("PATH_INVALID")
    return text


def _relative_components(value: str | os.PathLike[str]) -> list[str]:
    text = _path_text(value)
    if _invalid_relative_text(text):
        raise AdmissionError("INVALID_RELATIVE_PATH")
    return text.split("/")


def _invalid_relative_text(text: str) -> bool:
    if not text or text.startswith("/") or "\\" in text or "\x00" in text:
        return True
    return any(component in ("", ".", "..") for component in text.split("/"))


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
