"""Bounded, content-addressed media derivatives for admitted prepared stills."""
from __future__ import annotations

import fcntl
import hashlib
import io
import json
import os
import secrets
import stat
import time
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from gate0.canonical_json import canonical_bytes


class DerivativeDenied(ValueError):
    pass


_PROFILE_LONG_EDGE_LIMITS = {"CARD": 320, "SELECTED": 960}
_MAX_BYTES = 40_960
_MAX_PIXELS = 1_000_000
_MAX_PARENT_BYTES = 20 * 1024 * 1024
_MAX_DECODE_TASKS = 2
_MAX_CATALOG_BYTES = 16 * 1024 * 1024
_MAX_PUBLISH_BATCH_SIZE = 1024
_CATALOG_ENTRY_FIELDS = frozenset({
    "source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
    "mime", "width", "height", "byte_length", "artifact_sha256", "relative_path",
    "evidence_domain", "expires_at",
})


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
    path = Path(authority.cache_root) / "catalog.json"
    if not os.path.lexists(path):
        return path, {"schema_id": "vip-ui04-derivative-catalog.v1", "entries": {}}
    try:
        raw = _read_cache_file(authority, "catalog.json", max_bytes=_MAX_CATALOG_BYTES)
        value = json.loads(raw)
        if type(value) is not dict or set(value) != {"schema_id", "entries", "seal_sha256"} or value["schema_id"] != "vip-ui04-derivative-catalog.v1" or type(value["entries"]) is not dict:
            raise ValueError
        body = {"schema_id": value["schema_id"], "entries": value["entries"]}
        expected = hashlib.sha256(canonical_bytes(body)).hexdigest().encode("ascii")
        if value["seal_sha256"].encode("ascii") != expected or canonical_bytes(value) != raw:
            raise ValueError
        return path, body
    except Exception as exc:
        raise DerivativeDenied("MEDIA_CATALOG_INVALID") from exc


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


def _read_cache_file(authority: object, name: str, *, max_bytes: int) -> bytes:
    from .media_presentation import _open_admitted_root
    if Path(name).name != name:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    root_fd = file_fd = -1
    try:
        root_fd = _open_admitted_root(authority, "cache")
        file_fd = os.open(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        before = os.fstat(file_fd)
        import stat
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size < 0 or before.st_size > max_bytes:
            raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_INVALID")
        data = bytearray()
        while len(data) <= max_bytes:
            block = os.read(file_fd, min(65_536, max_bytes + 1 - len(data)))
            if not block:
                break
            data.extend(block)
        after = os.fstat(file_fd)
        identity_before = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size,
                           before.st_mtime_ns, before.st_ctime_ns)
        identity_after = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size,
                          after.st_mtime_ns, after.st_ctime_ns)
        if len(data) != before.st_size or identity_before != identity_after:
            raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_UNSTABLE")
        return bytes(data)
    except OSError as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_UNAVAILABLE") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if root_fd >= 0:
            os.close(root_fd)


def _build_frame_by_id(authority: object) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    frame_by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]] = {}
    for row in authority.workload.manifest["windows"]:
        for frame in row["frames"]:
            frame_by_id.setdefault(frame["frame_id"], (row, frame))
    return frame_by_id


def _unpack_derivative_item(
    authority: object, item: object
) -> tuple[str, str, bytes, str]:
    if type(item) is not tuple or len(item) != 4:
        raise DerivativeDenied("MEDIA_DERIVATIVE_INPUT_INVALID")
    frame_id, profile, raw, parent = item
    if profile not in authority.profiles:
        raise DerivativeDenied("MEDIA_PROFILE_NOT_AUTHORIZED")
    return frame_id, profile, raw, parent


def _build_derivative_entry(
    authority: object,
    source_dict: dict[str, Any],
    row: dict[str, Any],
    prepared_meta: tuple[str, str, str, dict[str, Any]],
) -> tuple[str, dict[str, Any]]:
    frame_id, profile, parent, metadata = prepared_meta
    identity = {
        "source": source_dict,
        "window": row["window_fingerprint"],
        "sample_id": frame_id,
        "parent_commitment_sha256": parent,
        "profile": profile,
        "render": {k: metadata[k] for k in ("mime", "width", "height", "artifact_sha256")},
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


def _prepare_derivative_item(
    authority: object,
    frame_by_id: dict[str, tuple[dict[str, Any], dict[str, Any]]],
    source_dict: dict[str, Any],
    item: object,
) -> tuple[str, bytes, dict[str, Any]]:
    frame_id, profile, raw, parent = _unpack_derivative_item(authority, item)
    with _decode_slot(authority):
        rendered = render_derivative(
            raw,
            profile,
            parent,
            max_parent_bytes=authority.max_parent_bytes,
            max_encoded_bytes=authority.max_encoded_bytes,
            max_decoded_pixels=authority.max_decoded_pixels,
        )
    located = frame_by_id.get(frame_id) if type(frame_id) is str else None
    if located is None:
        raise DerivativeDenied("MEDIA_SAMPLE_UNKNOWN")
    row, _frame = located
    derivative_id, entry = _build_derivative_entry(
        authority, source_dict, row, (frame_id, profile, parent, rendered.metadata)
    )
    return derivative_id, rendered.raw, entry


def _validate_publish_items(items: object) -> None:
    if isinstance(items, (str, bytes, dict)):
        raise DerivativeDenied("MEDIA_DERIVATIVE_INPUT_INVALID")
    if not isinstance(items, Sequence):
        raise DerivativeDenied("MEDIA_DERIVATIVE_INPUT_INVALID")
    if len(items) > _MAX_PUBLISH_BATCH_SIZE:
        raise DerivativeDenied("MEDIA_DERIVATIVE_BATCH_LIMIT_EXCEEDED")


def _commit_catalog_batch(
    authority: object,
    prepared: list[tuple[str, bytes, dict[str, Any]]],
) -> None:
    with _catalog_writer_lock(authority):
        _, body = _catalog(authority)
        entries = dict(body["entries"])
        for derivative_id, derivative, entry in prepared:
            _atomic_write(authority, f"{derivative_id}.jpg", derivative)
            entries[derivative_id] = entry
        new_body = {"schema_id": body["schema_id"], "entries": entries}
        envelope = {
            **new_body,
            "seal_sha256": hashlib.sha256(canonical_bytes(new_body)).hexdigest(),
        }
        serialized = canonical_bytes(envelope)
        if len(serialized) > _MAX_CATALOG_BYTES:
            raise DerivativeDenied("MEDIA_CATALOG_INVALID")
        _atomic_write(authority, "catalog.json", serialized)


def _commit_or_fail_batch(
    authority: object,
    prepared: list[tuple[str, bytes, dict[str, Any]]],
) -> None:
    try:
        _commit_catalog_batch(authority, prepared)
    except DerivativeDenied as exc:
        if str(exc) == "MEDIA_CATALOG_INVALID":
            raise
        raise DerivativeDenied("MEDIA_DERIVATIVE_PUBLICATION_FAILED") from exc
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PUBLICATION_FAILED") from exc


def publish_derivatives(
    authority: object, items: Sequence[tuple[str, str, bytes, str]]
) -> list[str]:
    from .media_presentation import _validate_authority

    authority = _validate_authority(authority, purpose="PUBLISH_DERIVATIVE")
    _validate_publish_items(items)
    if not items:
        return []
    frame_by_id = _build_frame_by_id(authority)
    source_dict = authority.source_key.to_dict()
    prepared = [
        _prepare_derivative_item(authority, frame_by_id, source_dict, item)
        for item in items
    ]
    _commit_or_fail_batch(authority, prepared)
    return [derivative_id for derivative_id, _, _ in prepared]


def publish_derivative(
    authority: object, frame_id: str, profile: str, raw: bytes, parent: str
) -> str:
    return publish_derivatives(authority, [(frame_id, profile, raw, parent)])[0]


def _find_frame_in_row(row: dict[str, Any], sample_id: str) -> dict[str, Any] | None:
    for frame in row["frames"]:
        if frame["frame_id"] == sample_id:
            return frame
    return None


def _scan_window_frame(
    windows: Sequence[dict[str, Any]], window_fingerprint: str, sample_id: str
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    for row in windows:
        if row["window_fingerprint"] == window_fingerprint:
            frame = _find_frame_in_row(row, sample_id)
            return (row, frame) if frame is not None else (None, None)
    return None, None


def _locate_window_frame(
    authority: object,
    window_fingerprint: object,
    sample_id: object,
    frame_index: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if type(window_fingerprint) is not str or type(sample_id) is not str:
        return None, None
    if frame_index is not None:
        return frame_index.get((window_fingerprint, sample_id), (None, None))
    return _scan_window_frame(
        authority.workload.manifest["windows"], window_fingerprint, sample_id
    )


def _check_entry_freshness(authority: object, entry: dict[str, Any]) -> None:
    if entry.get("evidence_domain") != authority.evidence_domain:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")
    expires_at = entry.get("expires_at")
    if expires_at != authority.expires_at or expires_at <= time.time():
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")


def _check_entry_envelope(authority: object, entry: object) -> dict[str, Any]:
    if type(entry) is not dict or set(entry) != _CATALOG_ENTRY_FIELDS:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")
    _check_entry_freshness(authority, entry)
    if entry.get("source") != authority.source_key.to_dict():
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    return entry


def _check_entry_identity(entry: dict[str, Any], derivative_id: str) -> None:
    expected_id = hashlib.sha256(
        canonical_bytes({
            "source": entry.get("source"),
            "window": entry.get("window"),
            "sample_id": entry.get("sample_id"),
            "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
            "profile": entry.get("profile"),
            "render": {k: entry.get(k) for k in ("mime", "width", "height", "artifact_sha256")},
        })
    ).hexdigest()
    if expected_id != derivative_id:
        raise DerivativeDenied("MEDIA_DERIVATIVE_IDENTITY_MISMATCH")


def _scope_denies_window(scope: object, window_fp: object) -> bool:
    if scope.kind != "WINDOW":
        return False
    if scope.hit is None:
        return True
    return scope.hit.window_fingerprint != window_fp


def _expected_parent_commitment(
    authority: object, row: dict[str, Any], frame: dict[str, Any]
) -> str:
    return hashlib.sha256(
        canonical_bytes({
            "source": authority.source_key.to_dict(),
            "window": row["window_fingerprint"],
            "frame": frame,
            "workload": authority.workload.sha256,
            "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
        })
    ).hexdigest()


def _check_entry_profile_and_scope(
    authority: object, entry: dict[str, Any], scope: object
) -> None:
    if entry.get("profile") not in authority.profiles:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    if _scope_denies_window(scope, entry.get("window")):
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")


def _check_entry_parent_and_scope(
    authority: object,
    entry: dict[str, Any],
    scope: object,
    frame_index: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] | None,
) -> None:
    row, frame = _locate_window_frame(
        authority, entry.get("window"), entry.get("sample_id"), frame_index
    )
    if row is None or frame is None:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    if entry.get("parent_commitment_sha256") != _expected_parent_commitment(authority, row, frame):
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    _check_entry_profile_and_scope(authority, entry, scope)


def _validate_relative_path(entry: dict[str, Any], derivative_id: str) -> str:
    target_name = entry.get("relative_path")
    if type(target_name) is not str:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    if Path(target_name).name != target_name:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    if target_name != f"{derivative_id}.jpg":
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    return target_name


def _check_jpeg_framing(raw: bytes) -> None:
    if len(raw) < 4:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH")
    if not raw.startswith(b"\xff\xd8"):
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH")
    if not raw.endswith(b"\xff\xd9"):
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH")


def _check_jpeg_dimensions(image: Any, entry: dict[str, Any], authority: object) -> None:
    if image.width * image.height > authority.max_decoded_pixels:
        raise ValueError
    if not _profile_allows_dimensions(entry.get("profile"), image.width, image.height):
        raise ValueError


def _check_jpeg_image_metadata(image: Any, entry: dict[str, Any], authority: object) -> None:
    if (image.format, entry.get("mime")) != ("JPEG", "image/jpeg"):
        raise ValueError
    if image.size != (entry.get("width"), entry.get("height")):
        raise ValueError
    _check_jpeg_dimensions(image, entry, authority)


def _verify_jpeg_header(raw: bytes, entry: dict[str, Any], authority: object) -> None:
    _check_jpeg_framing(raw)
    try:
        with Image.open(io.BytesIO(raw)) as image:
            _check_jpeg_image_metadata(image, entry, authority)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH") from exc


def _verify_derivative_digest(raw: bytes, entry: dict[str, Any], authority: object) -> None:
    if len(raw) != entry.get("byte_length") or len(raw) > authority.max_encoded_bytes:
        raise DerivativeDenied("MEDIA_DERIVATIVE_DIGEST_MISMATCH")
    if hashlib.sha256(raw).hexdigest() != entry.get("artifact_sha256"):
        raise DerivativeDenied("MEDIA_DERIVATIVE_DIGEST_MISMATCH")


def read_derivative(
    authority: object,
    derivative_id: str,
    scope: object,
    *,
    catalog_entry: dict[str, Any] | None = None,
    frame_index: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] | None = None,
) -> bytes:
    from .media_presentation import _scope_matches_any, _validate_authority

    authority = _validate_authority(authority, purpose="READ_DERIVATIVE")
    if not _scope_matches_any(scope, authority):
        raise DerivativeDenied("MEDIA_SCOPE_MISMATCH")
    if catalog_entry is None:
        _path, body = _catalog(authority)
        entry_raw = body["entries"].get(derivative_id)
    else:
        entry_raw = catalog_entry
    entry = _check_entry_envelope(authority, entry_raw)
    _check_entry_identity(entry, derivative_id)
    _check_entry_parent_and_scope(authority, entry, scope, frame_index)
    target_name = _validate_relative_path(entry, derivative_id)
    try:
        raw = _read_cache_file(authority, target_name, max_bytes=authority.max_encoded_bytes)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE") from exc
    _verify_derivative_digest(raw, entry, authority)
    _verify_jpeg_header(raw, entry, authority)
    _validate_authority(authority, purpose="READ_DERIVATIVE")
    return raw


def catalog_bytes(authority: object) -> bytes:
    path, _ = _catalog(authority)
    if not os.path.lexists(path):
        return b""
    return _read_cache_file(authority, path.name, max_bytes=_MAX_CATALOG_BYTES)


def catalog_seal_bytes(authority: object) -> bytes:
    raw = catalog_bytes(authority)
    if not raw:
        return b""
    return json.loads(raw)["seal_sha256"].encode("ascii")
