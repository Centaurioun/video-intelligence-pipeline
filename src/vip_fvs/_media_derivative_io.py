"""Streaming I/O, header validation, and entry verification for media derivatives."""
from __future__ import annotations

import hashlib
import io
import os
from pathlib import Path
import sqlite3
import stat
import time
from typing import NoReturn

from PIL import Image
from gate0.canonical_json import canonical_bytes

from ._media_catalog_sqlite import upsert_catalog_entry

_ENTRY_FIELDS = frozenset({
    "source",
    "window",
    "sample_id",
    "parent_commitment_sha256",
    "profile",
    "render",
    "mime",
    "width",
    "height",
    "byte_length",
    "artifact_sha256",
    "relative_path",
    "evidence_domain",
    "expires_at",
})
_STREAM_CHUNK_BYTES = 65_536


def _denied(code: str) -> Exception:
    from .media_derivatives import DerivativeDenied

    return DerivativeDenied(code)


def _deny(code: str) -> NoReturn:
    raise _denied(code)


def _require(condition: bool, code: str) -> None:
    if not condition:
        _deny(code)


def _close_fd(fd: int) -> None:
    if fd >= 0:
        os.close(fd)


def _stat_identity(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _validate_regular_file(info: os.stat_result, max_bytes: int) -> None:
    _require(stat.S_ISREG(info.st_mode), "MEDIA_DERIVATIVE_FILE_INVALID")
    _require(info.st_nlink == 1, "MEDIA_DERIVATIVE_FILE_INVALID")
    _require(0 <= info.st_size <= max_bytes, "MEDIA_DERIVATIVE_FILE_INVALID")


def _read_chunks_and_hash(file_fd: int, max_bytes: int) -> tuple[bytearray, str]:
    hasher = hashlib.sha256()
    chunks = bytearray()
    while len(chunks) <= max_bytes:
        remaining = max_bytes + 1 - len(chunks)
        block = os.read(file_fd, min(_STREAM_CHUNK_BYTES, remaining))
        if not block:
            break
        hasher.update(block)
        chunks.extend(block)
    return chunks, hasher.hexdigest()


def _stream_read_and_hash(file_fd: int, max_bytes: int) -> tuple[bytes, str]:
    before = os.fstat(file_fd)
    _validate_regular_file(before, max_bytes)
    chunks, digest = _read_chunks_and_hash(file_fd, max_bytes)
    after = os.fstat(file_fd)
    _require(len(chunks) == before.st_size, "MEDIA_DERIVATIVE_FILE_UNSTABLE")
    _require(_stat_identity(before) == _stat_identity(after), "MEDIA_DERIVATIVE_FILE_UNSTABLE")
    return bytes(chunks), digest


def _read_cache_file_with_digest(authority: object, name: str, *, max_bytes: int) -> tuple[bytes, str]:
    from .media_presentation import _open_admitted_root

    _require(Path(name).name == name, "MEDIA_DERIVATIVE_PATH_INVALID")
    root_fd = file_fd = -1
    try:
        root_fd = _open_admitted_root(authority, "cache")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        file_fd = os.open(name, flags, dir_fd=root_fd)
        return _stream_read_and_hash(file_fd, max_bytes)
    except OSError as exc:
        raise _denied("MEDIA_DERIVATIVE_FILE_UNAVAILABLE") from exc
    finally:
        _close_fd(file_fd)
        _close_fd(root_fd)


def _read_cache_file(authority: object, name: str, *, max_bytes: int) -> bytes:
    raw, _ = _read_cache_file_with_digest(authority, name, max_bytes=max_bytes)
    return raw


def _check_jpeg_markers(raw: bytes) -> None:
    _require(len(raw) >= 4, "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    _require(raw[:2] == b"\xff\xd8", "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    _require(raw[-2:] == b"\xff\xd9", "MEDIA_DERIVATIVE_METADATA_MISMATCH")


def _check_jpeg_image_meta(image: Image.Image, entry: dict[str, object], authority: object) -> None:
    from .media_derivatives import _profile_allows_dimensions

    width, height = image.size
    _require(image.format == "JPEG", "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    _require(entry.get("mime") == "image/jpeg", "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    expected_size = (entry.get("width"), entry.get("height"))
    _require((width, height) == expected_size, "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    _require(width * height <= authority.max_decoded_pixels, "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    _require(
        _profile_allows_dimensions(entry.get("profile"), width, height),
        "MEDIA_DERIVATIVE_METADATA_MISMATCH",
    )


def _verify_jpeg_header(raw: bytes, entry: dict[str, object], authority: object) -> None:
    from .media_derivatives import DerivativeDenied

    _check_jpeg_markers(raw)
    try:
        with Image.open(io.BytesIO(raw)) as image:
            _check_jpeg_image_meta(image, entry, authority)
    except DerivativeDenied:
        raise
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH") from exc


def _entry_identity(entry: dict[str, object]) -> dict[str, object]:
    render = {
        "mime": entry.get("mime"),
        "width": entry.get("width"),
        "height": entry.get("height"),
        "artifact_sha256": entry.get("artifact_sha256"),
    }
    return {
        "source": entry.get("source"),
        "window": entry.get("window"),
        "sample_id": entry.get("sample_id"),
        "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
        "profile": entry.get("profile"),
        "render": render,
    }


def _validate_entry_envelope(
    authority: object,
    derivative_id: str,
    entry: object,
) -> dict[str, object]:
    _require(type(entry) is dict, "MEDIA_DERIVATIVE_UNAVAILABLE")
    _require(set(entry) == _ENTRY_FIELDS, "MEDIA_DERIVATIVE_UNAVAILABLE")
    _require(entry.get("evidence_domain") == authority.evidence_domain, "MEDIA_DERIVATIVE_UNAVAILABLE")
    expires_at = entry.get("expires_at")
    _require(expires_at == authority.expires_at, "MEDIA_DERIVATIVE_UNAVAILABLE")
    _require(expires_at > time.time(), "MEDIA_DERIVATIVE_UNAVAILABLE")
    _require(entry.get("source") == authority.source_key.to_dict(), "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    computed_id = hashlib.sha256(canonical_bytes(_entry_identity(entry))).hexdigest()
    _require(computed_id == derivative_id, "MEDIA_DERIVATIVE_IDENTITY_MISMATCH")
    return entry


def _validate_window_scope(scope: object, entry: dict[str, object]) -> None:
    if scope.kind != "WINDOW":
        return
    _require(scope.hit is not None, "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    _require(scope.hit.window_fingerprint == entry.get("window"), "MEDIA_DERIVATIVE_PARENT_MISMATCH")


def _validate_entry_binding(authority: object, entry: dict[str, object], scope: object) -> None:
    from .media_presentation import _frame_index_for_authority

    indexed = _frame_index_for_authority(authority).get(entry.get("sample_id"))
    _require(indexed is not None, "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    row, _frame, expected_parent = indexed
    _require(row["window_fingerprint"] == entry.get("window"), "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    _require(entry.get("parent_commitment_sha256") == expected_parent, "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    _require(entry.get("profile") in authority.profiles, "MEDIA_DERIVATIVE_PARENT_MISMATCH")
    _validate_window_scope(scope, entry)


def _build_published_entry(
    authority: object,
    frame_id: str,
    profile: str,
    metadata: dict[str, object],
) -> tuple[str, dict[str, object]]:
    from .media_presentation import _frame_index_for_authority

    indexed = _frame_index_for_authority(authority).get(frame_id)
    _require(indexed is not None, "MEDIA_SAMPLE_UNKNOWN")
    row = indexed[0]
    render = {
        "mime": metadata["mime"],
        "width": metadata["width"],
        "height": metadata["height"],
        "artifact_sha256": metadata["artifact_sha256"],
    }
    identity = {
        "source": authority.source_key.to_dict(),
        "window": row["window_fingerprint"],
        "sample_id": frame_id,
        "parent_commitment_sha256": metadata["parent_commitment_sha256"],
        "profile": profile,
        "render": render,
    }
    derivative_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry = {
        **identity,
        **metadata,
        "relative_path": f"{derivative_id}.jpg",
        "evidence_domain": authority.evidence_domain,
        "expires_at": authority.expires_at,
    }
    return derivative_id, entry


def _translate_publish_error(exc: Exception) -> NoReturn:
    from .media_derivatives import DerivativeDenied

    if isinstance(exc, sqlite3.IntegrityError):
        raise DerivativeDenied("MEDIA_CATALOG_RENDITION_AMBIGUOUS") from exc
    if isinstance(exc, DerivativeDenied):
        raise exc
    raise DerivativeDenied("MEDIA_DERIVATIVE_PUBLICATION_FAILED") from exc


def _persist_published_entry(
    authority: object,
    derivative_id: str,
    derivative: bytes,
    entry: dict[str, object],
) -> None:
    from .media_derivatives import _atomic_write, _catalog_writer_lock

    try:
        with _catalog_writer_lock(authority):
            _atomic_write(authority, f"{derivative_id}.jpg", derivative)
            upsert_catalog_entry(authority, derivative_id, entry)
    except Exception as exc:
        _translate_publish_error(exc)


def _read_verified_derivative_bytes(
    authority: object,
    derivative_id: str,
    entry: dict[str, object],
) -> bytes:
    target_name = entry.get("relative_path")
    _require(type(target_name) is str, "MEDIA_DERIVATIVE_PATH_INVALID")
    _require(target_name == f"{derivative_id}.jpg", "MEDIA_DERIVATIVE_PATH_INVALID")
    try:
        raw, digest = _read_cache_file_with_digest(
            authority,
            target_name,
            max_bytes=authority.max_encoded_bytes,
        )
    except Exception as exc:
        raise _denied("MEDIA_DERIVATIVE_UNAVAILABLE") from exc
    _require(len(raw) == entry.get("byte_length"), "MEDIA_DERIVATIVE_DIGEST_MISMATCH")
    _require(digest == entry.get("artifact_sha256"), "MEDIA_DERIVATIVE_DIGEST_MISMATCH")
    _verify_jpeg_header(raw, entry, authority)
    return raw
