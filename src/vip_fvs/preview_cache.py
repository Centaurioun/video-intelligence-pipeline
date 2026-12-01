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
    and os.open in os.supports_dir_fd
)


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

    root = Path(cache_root)
    if not root.is_absolute():
        raise ValueError("PREVIEW_CACHE_ROOT_ABSOLUTE_REQUIRED")
    try:
        root = root.resolve(strict=True)
    except FileNotFoundError:
        return PreviewAdmission(PreviewDisposition.MISSING), None
    if not root.is_dir():
        return PreviewAdmission(PreviewDisposition.MISSING), None
    if not _SAFE_PREVIEW_OPEN_SUPPORTED:
        raise ValueError("PREVIEW_SAFE_OPEN_UNAVAILABLE")
    try:
        root_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return PreviewAdmission(PreviewDisposition.MISSING), None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED") from exc
        raise

    descriptor: int | None = None
    try:
        try:
            descriptor = os.open(
                admission.preview_ref,
                os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=root_fd,
            )
        except FileNotFoundError:
            return PreviewAdmission(PreviewDisposition.MISSING), None
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ValueError("PREVIEW_ARTIFACT_SYMLINK_REFUSED") from exc
            raise
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            return PreviewAdmission(PreviewDisposition.MISSING), None
        preview_file = os.fdopen(descriptor, "rb")
        descriptor = None
        return admission, preview_file
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(root_fd)
