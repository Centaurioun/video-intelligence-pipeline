"""Bounded, descriptor-based admission of files beneath a trusted root."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import re

from . import _bounded_admission_fs as _fs
from ._bounded_admission_fs import AdmissionError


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
            _fs._close_descriptor(self._fd)

    def __enter__(self) -> TrustedRoot:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def _is_positive_integer(value: object) -> bool:
    return type(value) is int and value > 0


def _new_admitted_file_bytes(
    *,
    source_locator: str,
    data: bytes,
    expected_sha256: str | None,
    file_identity: tuple[int, int],
) -> AdmittedFileBytes:
    # The init=False token is omitted by dataclasses.replace. This blocks
    # accidental reconstruction, not hostile code using object.__setattr__.
    sha256 = hashlib.sha256(data).hexdigest()
    if expected_sha256 is not None and sha256 != expected_sha256:
        raise AdmissionError("DIGEST_MISMATCH")
    device, inode = file_identity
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
    _fs._require_capabilities()
    root_path, components = _root_components(root)
    descriptor = _fs.open_root_directory(components)
    try:
        return TrustedRoot(root_path, descriptor, _token=_TRUSTED_ROOT_TOKEN)
    except BaseException:
        _fs._close_descriptor(descriptor)
        raise


def _root_components(root: str | os.PathLike[str]) -> tuple[Path, list[str]]:
    text = _path_text(root)
    if _invalid_root_text(text):
        raise AdmissionError("ROOT_PATH_INVALID")
    components = [] if text == "/" else text.split("/")[1:]
    if any(component in ("", ".", "..") for component in components):
        raise AdmissionError("ROOT_PATH_INVALID")
    return Path(text), components


def _invalid_root_text(text: str) -> bool:
    return not text.startswith("/") or _has_unsupported_path_character(text)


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
    owned_parent_fds = _fs._open_parent_chain(root_fd, relative[:-1])
    parent_fd = owned_parent_fds[-1] if owned_parent_fds else root_fd
    file_fd: int | None = None
    staging: bytearray | None = None
    try:
        leaf = relative[-1]
        opened_file = _fs._open_regular_file(parent_fd, leaf, limits.max_bytes)
        file_fd = opened_file.descriptor
        initial = opened_file.initial
        staging = _fs._read_bounded_bytes(file_fd, initial.st_size, limits.chunk_bytes)
        _fs._verify_read_path(root_fd, relative, owned_parent_fds, opened_file)
        immutable = bytes(staging)
        del staging
        staging = None
        return _new_admitted_file_bytes(
            source_locator="/".join(relative),
            data=immutable,
            expected_sha256=expected_sha256,
            file_identity=(initial.st_dev, initial.st_ino),
        )
    finally:
        descriptors = ([file_fd] if file_fd is not None else []) + list(
            reversed(owned_parent_fds)
        )
        _fs._close_descriptors(descriptors)


def _validate_admission_request(
    root: TrustedRoot,
    relative_path: str | os.PathLike[str],
    limits: AdmissionLimits,
    expected_sha256: str | None,
) -> tuple[int, list[str]]:
    _validate_admission_authority(root, limits)
    root_fd = root._require_open()
    _fs._require_capabilities()
    relative = _relative_components(relative_path)
    if not relative:
        raise AdmissionError("INVALID_RELATIVE_PATH")
    _validate_expected_digest(expected_sha256)
    return root_fd, relative


def _validate_admission_authority(
    root: TrustedRoot, limits: AdmissionLimits,
) -> None:
    if not isinstance(root, TrustedRoot):
        raise AdmissionError("ROOT_CAPABILITY_UNVALIDATED")
    if not isinstance(limits, AdmissionLimits):
        raise AdmissionError("LIMITS_INVALID")


def _validate_expected_digest(expected_sha256: str | None) -> None:
    if expected_sha256 is None:
        return
    if not isinstance(expected_sha256, str):
        raise AdmissionError("EXPECTED_DIGEST_INVALID")
    if re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None:
        raise AdmissionError("EXPECTED_DIGEST_INVALID")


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
    if not text or text.startswith("/"):
        return True
    if _has_unsupported_path_character(text):
        return True
    return any(component in ("", ".", "..") for component in text.split("/"))


def _has_unsupported_path_character(text: str) -> bool:
    return "\\" in text or "\x00" in text
