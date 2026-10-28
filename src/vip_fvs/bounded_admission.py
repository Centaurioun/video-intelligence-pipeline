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
        if (type(self.max_bytes) is not int or self.max_bytes <= 0
                or type(self.chunk_bytes) is not int or self.chunk_bytes <= 0):
            raise AdmissionError("LIMITS_INVALID")


@dataclass(frozen=True)
class AdmittedFileBytes:
    source_locator: str
    data: bytes
    sha256: str
    expected_sha256: str | None
    device: int
    inode: int
    _token: object | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._token is not _ADMITTED_BYTES_TOKEN:
            raise AdmissionError("ADMISSION_OBJECT_UNVALIDATED")

    @property
    def byte_count(self) -> int:
        return len(self.data)

    @property
    def file_identity(self) -> tuple[int, int]:
        return self.device, self.inode

    @property
    def digest_verified(self) -> bool:
        return self.expected_sha256 is not None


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
            os.close(self._fd)

    def __enter__(self) -> TrustedRoot:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def _allocate_staging_buffer(size: int) -> bytearray:
    return bytearray(size)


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
            os.close(descriptor)
            descriptor = child
        capability = TrustedRoot(root_path, descriptor, _token=_TRUSTED_ROOT_TOKEN)
        descriptor = None
        return capability
    except OSError as exc:
        raise AdmissionError("ROOT_PATH_UNAVAILABLE") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)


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
    if stat.S_ISLNK(before.st_mode):
        raise AdmissionError("SYMLINK_REFUSED")
    if not stat.S_ISDIR(before.st_mode):
        raise AdmissionError("ROOT_COMPONENT_NOT_DIRECTORY")
    try:
        child_fd = os.open(
            component,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise AdmissionError("SYMLINK_REFUSED") from exc
        raise AdmissionError("ROOT_PATH_UNAVAILABLE") from exc
    try:
        after = os.fstat(child_fd)
        if (not stat.S_ISDIR(after.st_mode)
                or (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino)):
            raise AdmissionError("ROOT_COMPONENT_CHANGED")
        return child_fd
    except BaseException:
        os.close(child_fd)
        raise


def admit_relative_file_bytes(
    root: TrustedRoot,
    relative_path: str | os.PathLike[str],
    *,
    limits: AdmissionLimits,
    expected_sha256: str | None = None,
) -> AdmittedFileBytes:
    """Read one bounded regular file and bind the digest to the returned bytes."""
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

    relative_parents, owned_parent_fds = _open_parent_chain(root_fd, relative[:-1])
    parent_fd = owned_parent_fds[-1] if owned_parent_fds else root_fd
    file_fd: int | None = None
    staging: bytearray | None = None
    try:
        leaf = relative[-1]
        file_fd, initial = _open_regular_file(parent_fd, leaf, limits.max_bytes)
        staging = _read_bounded_bytes(file_fd, initial.st_size, limits.chunk_bytes)
        _verify_read_path(
            root_fd, parent_fd, relative_parents, owned_parent_fds, leaf, file_fd, initial
        )
        immutable = bytes(staging)
        del staging
        staging = None
        digest = hashlib.sha256(immutable).hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise AdmissionError("DIGEST_MISMATCH")
        source_locator = "/".join(relative)
        return AdmittedFileBytes(
            source_locator=source_locator,
            data=immutable,
            sha256=digest,
            expected_sha256=expected_sha256,
            device=initial.st_dev,
            inode=initial.st_ino,
            _token=_ADMITTED_BYTES_TOKEN,
        )
    finally:
        if file_fd is not None:
            os.close(file_fd)
        for descriptor in reversed(owned_parent_fds):
            os.close(descriptor)


def _open_parent_chain(root_fd: int, components: list[str]) -> tuple[list[str], list[int]]:
    owned: list[int] = []
    names: list[str] = []
    parent_fd = root_fd
    try:
        for component in components:
            before = _stat_at(parent_fd, component)
            if stat.S_ISLNK(before.st_mode):
                raise AdmissionError("SYMLINK_REFUSED")
            if not stat.S_ISDIR(before.st_mode):
                raise AdmissionError("PATH_COMPONENT_NOT_DIRECTORY")
            try:
                child_fd = os.open(
                    component,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=parent_fd,
                )
            except OSError as exc:
                if exc.errno == errno.ELOOP:
                    raise AdmissionError("SYMLINK_REFUSED") from exc
                raise AdmissionError("FILE_UNAVAILABLE") from exc
            try:
                child_info = os.fstat(child_fd)
                if (not stat.S_ISDIR(child_info.st_mode)
                        or (before.st_dev, before.st_ino)
                        != (child_info.st_dev, child_info.st_ino)):
                    raise AdmissionError("PATH_COMPONENT_CHANGED")
            except BaseException:
                os.close(child_fd)
                raise
            owned.append(child_fd)
            names.append(component)
            parent_fd = child_fd
        return names, owned
    except BaseException:
        for descriptor in reversed(owned):
            os.close(descriptor)
        raise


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
        initial = os.fstat(fd)
        _validate_open_file(before, initial, max_bytes)
        return fd, initial
    except BaseException:
        os.close(fd)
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
    if not stat.S_ISREG(initial.st_mode):
        raise AdmissionError("NOT_REGULAR")
    if (before.st_dev, before.st_ino) != (initial.st_dev, initial.st_ino):
        raise AdmissionError("PATH_IDENTITY_CHANGED")
    if _fingerprint(before) != _fingerprint(initial):
        raise AdmissionError("FILE_CHANGED")
    if initial.st_size < 0:
        raise AdmissionError("FILE_SIZE_INVALID")
    if initial.st_size > max_bytes:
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
    parent_fd: int,
    parent_names: list[str],
    parent_fds: list[int],
    leaf: str,
    file_fd: int,
    initial: os.stat_result,
) -> None:
    final_descriptor_info = os.fstat(file_fd)
    ancestor_fd = root_fd
    for component, child_fd in zip(parent_names, parent_fds):
        child_info = os.fstat(child_fd)
        path_info = _stat_at(ancestor_fd, component)
        if (stat.S_ISLNK(path_info.st_mode)
                or not stat.S_ISDIR(path_info.st_mode)
                or (path_info.st_dev, path_info.st_ino)
                != (child_info.st_dev, child_info.st_ino)):
            raise AdmissionError("PATH_IDENTITY_CHANGED")
        ancestor_fd = child_fd
    final_path_info = _stat_at(parent_fd, leaf)
    if (stat.S_ISLNK(final_path_info.st_mode)
            or not stat.S_ISREG(final_path_info.st_mode)
            or (final_path_info.st_dev, final_path_info.st_ino)
            != (initial.st_dev, initial.st_ino)):
        raise AdmissionError("PATH_IDENTITY_CHANGED")
    if (_fingerprint(final_descriptor_info) != _fingerprint(initial)
            or _fingerprint(final_path_info) != _fingerprint(initial)):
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
    if (not text or text.startswith("/") or "\\" in text or "\x00" in text):
        raise AdmissionError("INVALID_RELATIVE_PATH")
    components = text.split("/")
    if any(component in ("", ".", "..") for component in components):
        raise AdmissionError("INVALID_RELATIVE_PATH")
    return components


def _require_capabilities() -> None:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    nonblock = getattr(os, "O_NONBLOCK", 0)
    supports_dir_fd = getattr(os, "supports_dir_fd", ())
    supports_follow_symlinks = getattr(os, "supports_follow_symlinks", ())
    if (os.name != "posix" or not nofollow or not directory or not nonblock
            or os.open not in supports_dir_fd
            or os.stat not in supports_dir_fd
            or os.stat not in supports_follow_symlinks):
        raise AdmissionError("NOFOLLOW_UNAVAILABLE")


def _require_directory(fd: int) -> None:
    if not stat.S_ISDIR(os.fstat(fd).st_mode):
        raise AdmissionError("ROOT_NOT_DIRECTORY")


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
