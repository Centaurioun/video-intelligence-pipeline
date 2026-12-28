"""Source/configuration identity and safe opening of local discovery previews.

The resolver opens an existing artifact but never reads its bytes, renders,
writes, or removes preview files.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Any, BinaryIO


_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_OPAQUE_PREVIEW_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}\Z")
_SAFE_PREVIEW_OPEN_SUPPORTED = (
    hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY")
    and hasattr(os, "O_NONBLOCK")
    and hasattr(os, "O_CLOEXEC")
    and os.open in os.supports_dir_fd
    and os.stat in os.supports_dir_fd
    and os.stat in os.supports_follow_symlinks
)


def _open_preview_cache_root_nofollow(root: Path) -> int:
    """Open every cache-root component relative to a verified directory fd."""
    import sys
    from ._sandbox_fs import (
        SandboxDirectoryChangedError,
        macos_system_root_parts,
        open_directory_sandbox_fallback_darwin,
    )

    normalized = Path(os.path.normpath(os.path.abspath(os.fspath(root))))
    parts = macos_system_root_parts(normalized)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    owned_fds: set[int] = set()
    try:
        fd = os.open(os.sep, directory_flags)
        owned_fds.add(fd)
        for component in parts[1:]:
            try:
                before = os.stat(component, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError as exc:
                raise FileNotFoundError("preview cache root is missing") from exc
            if stat.S_ISLNK(before.st_mode):
                raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED")
            if not stat.S_ISDIR(before.st_mode):
                raise FileNotFoundError("preview cache root is not a directory")
            try:
                child_fd = os.open(component, directory_flags, dir_fd=fd)
            except OSError as exc:
                if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
                    raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED") from exc
                if exc.errno in (errno.ENOENT, errno.ENOTDIR):
                    try:
                        raced = os.stat(component, dir_fd=fd, follow_symlinks=False)
                    except OSError:
                        raced = None
                    if raced is not None and stat.S_ISLNK(raced.st_mode):
                        raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED") from exc
                    raise FileNotFoundError("preview cache root changed or is missing") from exc
                raise
            owned_fds.add(child_fd)
            after = os.fstat(child_fd)
            if not stat.S_ISDIR(after.st_mode):
                raise FileNotFoundError("preview cache root is not a directory")
            if (before.st_dev, before.st_ino) != (after.st_dev, after.st_ino):
                raise ValueError("PREVIEW_CACHE_ROOT_CHANGED_DURING_OPEN")
            previous_fd = fd
            fd = child_fd
            os.close(previous_fd)
            owned_fds.remove(previous_fd)
        result = fd
        owned_fds.remove(fd)
        return result
    except OSError as exc:
        if sys.platform == "darwin" and exc.errno in (errno.EPERM, errno.EACCES):
            for owned_fd in list(owned_fds):
                try:
                    os.close(owned_fd)
                except OSError:
                    pass
                owned_fds.discard(owned_fd)
            try:
                fb_fd, _ = open_directory_sandbox_fallback_darwin(parts, flags=directory_flags)
                return fb_fd
            except SandboxDirectoryChangedError as changed_exc:
                raise ValueError("PREVIEW_CACHE_ROOT_CHANGED_DURING_OPEN") from changed_exc
            except OSError as fb_exc:
                if fb_exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
                    raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED") from fb_exc
                if isinstance(fb_exc, (FileNotFoundError, NotADirectoryError)) or fb_exc.errno in (
                    errno.ENOENT,
                    errno.ENOTDIR,
                ):
                    raise FileNotFoundError("preview cache root is missing") from fb_exc
                raise
        raise
    finally:
        for owned_fd in owned_fds:
            try:
                os.close(owned_fd)
            except OSError:
                pass


def preview_configuration_digest(configuration: Mapping[str, Any]) -> str:
    """Hash a JSON-object preview configuration using canonical v1 encoding."""
    if not isinstance(configuration, Mapping):
        raise ValueError("preview configuration must be a mapping")

    def validate_json(value: Any) -> None:
        if isinstance(value, Mapping):
            if any(not isinstance(key, str) for key in value):
                raise ValueError("preview configuration object keys must be strings")
            for item in value.values():
                validate_json(item)
        elif isinstance(value, list):
            for item in value:
                validate_json(item)
        elif value is None or type(value) in (str, int, bool):
            return
        elif type(value) is float and math.isfinite(value):
            return
        else:
            raise ValueError("preview configuration must contain finite JSON values")

    validate_json(configuration)
    try:
        canonical = json.dumps(
            {
                "domain": "vip_fvs.preview-configuration.v1",
                "configuration": configuration,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("preview configuration is not canonical JSON") from exc
    return hashlib.sha256(canonical).hexdigest()


@dataclass(frozen=True)
class PreviewCacheIdentity:
    """Identity for one source revision and one preview configuration."""

    source_revision_id: str
    configuration_digest: str

    def __post_init__(self) -> None:
        if not isinstance(self.source_revision_id, str) or not self.source_revision_id.strip():
            raise ValueError("source_revision_id is required")
        if _SHA256.fullmatch(self.source_revision_id):
            raise ValueError("source_revision_id must remain distinct from a digest")
        if not isinstance(self.configuration_digest, str) or not _SHA256.fullmatch(self.configuration_digest):
            raise ValueError("configuration_digest must be a lowercase SHA-256 digest")

    @classmethod
    def for_configuration(
        cls, source_revision_id: str, configuration: Mapping[str, Any]
    ) -> PreviewCacheIdentity:
        return cls(source_revision_id, preview_configuration_digest(configuration))


@dataclass(frozen=True)
class PreviewCacheEntry:
    """Opaque preview reference bound to its creation identity."""

    identity: PreviewCacheIdentity
    preview_ref: str

    def __post_init__(self) -> None:
        if not isinstance(self.identity, PreviewCacheIdentity):
            raise ValueError("identity must be a PreviewCacheIdentity")
        if not isinstance(self.preview_ref, str) or not _OPAQUE_PREVIEW_REF.fullmatch(self.preview_ref):
            raise ValueError("preview_ref must be a bounded opaque handle")


class PreviewDisposition(str, Enum):
    ADMITTED = "ADMITTED"
    MISSING = "MISSING"
    STALE = "STALE"


@dataclass(frozen=True)
class PreviewAdmission:
    disposition: PreviewDisposition
    preview_ref: str | None = None


def admit_preview(
    expected: PreviewCacheIdentity, entry: PreviewCacheEntry | None
) -> PreviewAdmission:
    """Admit only an exact source-revision/configuration match; never access disk."""
    if not isinstance(expected, PreviewCacheIdentity):
        raise ValueError("expected must be a PreviewCacheIdentity")
    if entry is None:
        return PreviewAdmission(PreviewDisposition.MISSING)
    if not isinstance(entry, PreviewCacheEntry):
        raise ValueError("entry must be a PreviewCacheEntry or None")
    if entry.identity != expected:
        return PreviewAdmission(PreviewDisposition.STALE)
    return PreviewAdmission(PreviewDisposition.ADMITTED, entry.preview_ref)


def resolve_preview_artifact(
    cache_root: str | Path,
    expected: PreviewCacheIdentity,
    entry: PreviewCacheEntry | None,
) -> tuple[PreviewAdmission, BinaryIO | None]:
    """Open an admitted artifact without following links or leaving the cache root."""
    # shortcut: entry/root must come from trusted cache metadata until a handle store is added.
    admission = admit_preview(expected, entry)
    if admission.disposition is not PreviewDisposition.ADMITTED:
        return admission, None

    raw_root = os.fspath(cache_root)
    if type(raw_root) is not str:
        raise ValueError("PREVIEW_CACHE_ROOT_INVALID")
    if "\x00" in raw_root:
        raise ValueError("PREVIEW_CACHE_ROOT_NUL_REFUSED")
    root = Path(raw_root)
    if not root.is_absolute():
        raise ValueError("PREVIEW_CACHE_ROOT_ABSOLUTE_REQUIRED")
    if ".." in root.parts:
        raise ValueError("PREVIEW_CACHE_ROOT_PATH_ESCAPE")
    if not _SAFE_PREVIEW_OPEN_SUPPORTED:
        raise ValueError("PREVIEW_SAFE_OPEN_UNAVAILABLE")
    try:
        root_fd = _open_preview_cache_root_nofollow(root)
    except FileNotFoundError:
        return PreviewAdmission(PreviewDisposition.MISSING), None

    descriptor: int | None = None
    try:
        try:
            descriptor = os.open(
                admission.preview_ref,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                dir_fd=root_fd,
            )
        except FileNotFoundError:
            return PreviewAdmission(PreviewDisposition.MISSING), None
        except OSError as exc:
            if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
                raise ValueError("PREVIEW_ARTIFACT_SYMLINK_REFUSED") from exc
            if exc.errno == errno.ENOTDIR:
                try:
                    raced = os.stat(admission.preview_ref, dir_fd=root_fd, follow_symlinks=False)
                except OSError:
                    raced = None
                if raced is not None and stat.S_ISLNK(raced.st_mode):
                    raise ValueError("PREVIEW_ARTIFACT_SYMLINK_REFUSED") from exc
                return PreviewAdmission(PreviewDisposition.MISSING), None
            raise
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            return PreviewAdmission(PreviewDisposition.MISSING), None
        if opened.st_nlink != 1:
            raise ValueError("PREVIEW_ARTIFACT_HARDLINK_REFUSED")
        preview_file = os.fdopen(descriptor, "rb")
        descriptor = None
        return admission, preview_file
    finally:
        try:
            if descriptor is not None:
                os.close(descriptor)
        finally:
            os.close(root_fd)
