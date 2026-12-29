"""Bounded, content-addressed media derivatives for admitted prepared stills."""
from __future__ import annotations

import fcntl
import hashlib
import io
import os
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import secrets
import stat

from PIL import Image, ImageOps
from gate0.canonical_json import canonical_bytes

from ._media_catalog_sqlite import (
    _CATALOG_SCHEMA_ID,
    catalog_head_seal,
    load_all_catalog_entries,
    lookup_catalog_entry,
)
from ._media_derivative_io import (
    _build_published_entry,
    _persist_published_entry,
    _read_cache_file,
    _read_cache_file_with_digest,
    _read_verified_derivative_bytes,
    _stream_read_and_hash,
    _validate_entry_binding,
    _validate_entry_envelope,
    _verify_jpeg_header,
)


class DerivativeDenied(ValueError):
    pass


_PROFILE_LONG_EDGE_LIMITS = {"CARD": 320, "SELECTED": 960}
_MAX_BYTES = 40_960
_MAX_PIXELS = 1_000_000
_MAX_PARENT_BYTES = 20 * 1024 * 1024
_MAX_DECODE_TASKS = 2


def _profile_allows_dimensions(profile: object, width: object, height: object) -> bool:
    """Single profile geometry contract shared by rendering, projection and reads."""
    limit = _PROFILE_LONG_EDGE_LIMITS.get(profile) if type(profile) is str else None
    return (limit is not None and type(width) is int and type(height) is int and width > 0 and height > 0
            and max(width, height) <= limit)


@dataclass(frozen=True)
class DerivativeResult:
    raw: bytes
    metadata: dict[str, object]


@contextmanager
def _decode_slot(authority: object):
    semaphore = getattr(authority, "decode_semaphore", None)
    if semaphore is None or not semaphore.acquire(blocking=False):
        raise DerivativeDenied("MEDIA_DECODE_CONCURRENCY_LIMIT")
    try:
        yield
    finally:
        semaphore.release()


def render_derivative(raw: bytes, profile: str, parent: str, *, max_parent_bytes: int = _MAX_PARENT_BYTES,
                      max_encoded_bytes: int = _MAX_BYTES,
                      max_decoded_pixels: int = _MAX_PIXELS) -> DerivativeResult:
    if (type(max_parent_bytes) is not int or type(max_encoded_bytes) is not int
            or type(max_decoded_pixels) is not int or not 1 <= max_parent_bytes <= _MAX_PARENT_BYTES
            or not 1 <= max_encoded_bytes <= _MAX_BYTES or not 1 <= max_decoded_pixels <= _MAX_PIXELS
            or type(raw) is not bytes or len(raw) > max_parent_bytes or type(profile) is not str
            or profile not in _PROFILE_LONG_EDGE_LIMITS
            or type(parent) is not str or len(parent) != 64
            or any(char not in "0123456789abcdef" for char in parent)):
        raise DerivativeDenied("MEDIA_DERIVATIVE_INPUT_INVALID")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in {"PNG", "JPEG"} or image.width * image.height > max_decoded_pixels:
                raise DerivativeDenied("MEDIA_DERIVATIVE_INPUT_INVALID")
            image.load()
            image = ImageOps.exif_transpose(image).convert("RGB")
            limit = _PROFILE_LONG_EDGE_LIMITS[profile]
            image.thumbnail((limit, limit), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
    except DerivativeDenied:
        raise
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_DECODE_FAILED") from exc
    result = output.getvalue()
    if len(result) > max_encoded_bytes or image.width * image.height > max_decoded_pixels:
        raise DerivativeDenied("MEDIA_DERIVATIVE_LIMIT_EXCEEDED")
    return DerivativeResult(result, {"mime": "image/jpeg", "width": image.width, "height": image.height,
                    "byte_length": len(result), "artifact_sha256": hashlib.sha256(result).hexdigest(),
                    "parent_commitment_sha256": parent, "profile": profile})


def _catalog(authority: object) -> tuple[Path, dict[str, object]]:
    from .media_presentation import _validate_authority

    _validate_authority(authority, purpose="MANIFEST")
    entries, _ = load_all_catalog_entries(authority)
    return Path(authority.cache_root) / "catalog.sqlite3", {
        "schema_id": _CATALOG_SCHEMA_ID,
        "entries": entries,
    }


def _atomic_write(authority: object, name: str, raw: bytes) -> None:
    from .media_presentation import _open_admitted_root
    if Path(name).name != name:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    root_fd = _open_admitted_root(authority, "cache")
    temp_name = f".media-{secrets.token_hex(16)}"
    fd = -1
    try:
        fd = os.open(temp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                     0o600, dir_fd=root_fd)
        with os.fdopen(fd, "wb") as stream:
            fd = -1
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.rename(temp_name, name, src_dir_fd=root_fd, dst_dir_fd=root_fd)
    except Exception:
        try:
            os.unlink(temp_name, dir_fd=root_fd)
        except OSError:
            pass
        raise
    finally:
        if fd >= 0:
            os.close(fd)
        os.close(root_fd)


@contextmanager
def _catalog_writer_lock(authority: object):
    """Serialize catalog read-modify-publish across instances and local processes."""
    from .media_presentation import _open_admitted_root, _validate_authority

    _validate_authority(authority, purpose="PUBLISH_DERIVATIVE")
    root_fd = _open_admitted_root(authority, "cache")
    lock_fd = -1
    try:
        lock_flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            lock_fd = os.open(".media-catalog.lock", lock_flags | os.O_CREAT | os.O_EXCL, 0o600,
                              dir_fd=root_fd)
        except FileExistsError:
            lock_fd = os.open(".media-catalog.lock", lock_flags, dir_fd=root_fd)
        lock_stat = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_stat.st_mode) or lock_stat.st_nlink != 1:
            raise DerivativeDenied("MEDIA_CATALOG_LOCK_INVALID")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        # Authority may expire or the admitted root may change while waiting.
        _validate_authority(authority, purpose="PUBLISH_DERIVATIVE")
        yield
    finally:
        if lock_fd >= 0:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)
        os.close(root_fd)


def publish_derivative(authority: object, frame_id: str, profile: str, raw: bytes, parent: str) -> str:
    from .media_presentation import _validate_authority

    authority = _validate_authority(authority, purpose="PUBLISH_DERIVATIVE")
    if profile not in authority.profiles:
        raise DerivativeDenied("MEDIA_PROFILE_NOT_AUTHORIZED")
    with _decode_slot(authority):
        rendered = render_derivative(
            raw, profile, parent, max_parent_bytes=authority.max_parent_bytes,
            max_encoded_bytes=authority.max_encoded_bytes,
            max_decoded_pixels=authority.max_decoded_pixels,
        )
    derivative_id, entry = _build_published_entry(authority, frame_id, profile, rendered.metadata)
    _persist_published_entry(authority, derivative_id, rendered.raw, entry)
    return derivative_id


def read_derivative(authority: object, derivative_id: str, scope: object) -> bytes:
    from .media_presentation import _scope_matches_any, _validate_authority

    authority = _validate_authority(authority, purpose="READ_DERIVATIVE")
    if not _scope_matches_any(scope, authority):
        raise DerivativeDenied("MEDIA_SCOPE_MISMATCH")
    entry, _ = lookup_catalog_entry(authority, derivative_id)
    verified_entry = _validate_entry_envelope(authority, derivative_id, entry)
    _validate_entry_binding(authority, verified_entry, scope)
    raw = _read_verified_derivative_bytes(authority, derivative_id, verified_entry)
    _validate_authority(authority, purpose="READ_DERIVATIVE")
    return raw


def catalog_bytes(authority: object) -> bytes:
    from .media_presentation import _validate_authority

    _validate_authority(authority, purpose="MANIFEST")
    entries, head_seal = load_all_catalog_entries(authority)
    if not head_seal:
        return b""
    body = {"schema_id": _CATALOG_SCHEMA_ID, "entries": entries}
    envelope = {**body, "seal_sha256": hashlib.sha256(canonical_bytes(body)).hexdigest()}
    return canonical_bytes(envelope)


def catalog_seal_bytes(authority: object) -> bytes:
    from .media_presentation import _validate_authority

    _validate_authority(authority, purpose="MANIFEST")
    head_seal = catalog_head_seal(authority)
    if not head_seal:
        return b""
    return head_seal.encode("ascii")
