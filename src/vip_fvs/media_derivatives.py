"""Bounded, content-addressed media derivatives for admitted prepared stills."""
from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import stat
import time

from PIL import Image, ImageOps
from gate0.canonical_json import canonical_bytes

from ._media_catalog_wal import (
    CATALOG_SCHEMA_ID as _CATALOG_SCHEMA_ID,
    CATALOG_SNAPSHOT_NAME as _CATALOG_SNAPSHOT_NAME,
    CATALOG_WAL_NAME as _CATALOG_WAL_NAME,
    CatalogState as _CatalogState,
    append_catalog_journal as _wal_append_journal,
    build_wal_batch as _build_wal_batch,
    load_catalog_state as _load_wal_catalog_state,
    stat_identity as _stat_identity,
)


class DerivativeDenied(ValueError):
    pass


_PROFILE_LONG_EDGE_LIMITS = {"CARD": 320, "SELECTED": 960}
_MAX_BYTES = 40_960
_MAX_PIXELS = 1_000_000
_MAX_PARENT_BYTES = 20 * 1024 * 1024
_MAX_DECODE_TASKS = 2
_CATALOG_ENTRY_FIELDS = frozenset({
    "source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
    "mime", "width", "height", "byte_length", "artifact_sha256", "relative_path",
    "evidence_domain", "expires_at",
})


def _profile_allows_dimensions(profile: object, width: object, height: object) -> bool:
    """Single profile geometry contract shared by rendering, projection and reads."""
    limit = _PROFILE_LONG_EDGE_LIMITS.get(profile) if type(profile) is str else None
    dims_ok = type(width) is int and type(height) is int and width > 0 and height > 0
    return limit is not None and dims_ok and max(width, height) <= limit


@dataclass(frozen=True)
class DerivativeResult:
    raw: bytes
    metadata: dict[str, object]


@dataclass(frozen=True)
class DerivativePublishItem:
    frame_id: str
    profile: str
    raw: bytes
    parent: str


@dataclass(frozen=True)
class ReadDerivativeContext:
    catalog_entry: dict[str, object] | None = None
    frame_index: dict[tuple[str, str], tuple[dict[str, object], dict[str, object]]] | None = None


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


def _catalog_state(authority: object) -> _CatalogState:
    from .media_presentation import _validate_authority
    _validate_authority(authority, purpose="MANIFEST")
    try:
        return _load_wal_catalog_state(authority, _read_cache_file)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_CATALOG_INVALID") from exc


def _catalog(authority: object) -> tuple[Path, dict[str, object]]:
    state = _catalog_state(authority)
    return state.path, state.body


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


def _append_catalog_journal(authority: object, payload: bytes, *, replace_wal: bool = False) -> None:
    try:
        _wal_append_journal(authority, payload, replace_wal=replace_wal)
    except ValueError as exc:
        raise DerivativeDenied("MEDIA_CATALOG_INVALID") from exc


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
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size < 0 or before.st_size > max_bytes:
            raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_INVALID")
        data = bytearray()
        while len(data) <= max_bytes:
            block = os.read(file_fd, min(65_536, max_bytes + 1 - len(data)))
            if not block:
                break
            data.extend(block)
        after = os.fstat(file_fd)
        if len(data) != before.st_size or _stat_identity(before) != _stat_identity(after):
            raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_UNSTABLE")
        return bytes(data)
    except OSError as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_FILE_UNAVAILABLE") from exc
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if root_fd >= 0:
            os.close(root_fd)


def _index_workload_frames_by_id(authority: object) -> dict[str, tuple[dict[str, object], dict[str, object]]]:
    index: dict[str, tuple[dict[str, object], dict[str, object]]] = {}
    for row in authority.workload.manifest["windows"]:
        for frame in row["frames"]:
            index.setdefault(frame["frame_id"], (row, frame))
    return index


def _index_workload_frames_by_window(
    authority: object,
) -> dict[tuple[str, str], tuple[dict[str, object], dict[str, object]]]:
    index: dict[tuple[str, str], tuple[dict[str, object], dict[str, object]]] = {}
    for row in authority.workload.manifest["windows"]:
        window_fp = row["window_fingerprint"]
        for frame in row["frames"]:
            index.setdefault((window_fp, frame["frame_id"]), (row, frame))
    return index


def _coerce_publish_item(item: DerivativePublishItem | tuple[str, str, bytes, str]) -> DerivativePublishItem:
    if type(item) is DerivativePublishItem:
        return item
    frame_id, profile, raw, parent = item
    return DerivativePublishItem(frame_id, profile, raw, parent)


def _prepare_publish_record(
    authority: object,
    item: DerivativePublishItem,
    frame_index: dict[str, tuple[dict[str, object], dict[str, object]]],
    source_dict: dict[str, object],
) -> tuple[str, bytes, dict[str, object]]:
    if item.profile not in authority.profiles:
        raise DerivativeDenied("MEDIA_PROFILE_NOT_AUTHORIZED")
    with _decode_slot(authority):
        rendered = render_derivative(
            item.raw, item.profile, item.parent,
            max_parent_bytes=authority.max_parent_bytes,
            max_encoded_bytes=authority.max_encoded_bytes,
            max_decoded_pixels=authority.max_decoded_pixels,
        )
    located = frame_index.get(item.frame_id)
    if located is None:
        raise DerivativeDenied("MEDIA_SAMPLE_UNKNOWN")
    row, _frame = located
    metadata = rendered.metadata
    identity = {
        "source": source_dict, "window": row["window_fingerprint"],
        "sample_id": item.frame_id, "parent_commitment_sha256": item.parent,
        "profile": item.profile,
        "render": {k: metadata[k] for k in ("mime", "width", "height", "artifact_sha256")},
    }
    derivative_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    entry = {
        **identity, **metadata,
        "relative_path": f"{derivative_id}.jpg",
        "evidence_domain": authority.evidence_domain,
        "expires_at": authority.expires_at,
    }
    return derivative_id, rendered.raw, entry


def publish_derivatives(
    authority: object,
    items: Sequence[DerivativePublishItem | tuple[str, str, bytes, str]],
) -> list[str]:
    from .media_presentation import _validate_authority
    authority = _validate_authority(authority, purpose="PUBLISH_DERIVATIVE")
    if not items:
        return []
    frame_index = _index_workload_frames_by_id(authority)
    source_dict = authority.source_key.to_dict()
    prepared = [_prepare_publish_record(authority, _coerce_publish_item(item), frame_index, source_dict)
                for item in items]
    try:
        with _catalog_writer_lock(authority):
            for derivative_id, raw_jpeg, _entry in prepared:
                _atomic_write(authority, f"{derivative_id}.jpg", raw_jpeg)
            state = _catalog_state(authority)
            batch_bytes = _build_wal_batch(prepared, state.head_seal)
            _append_catalog_journal(authority, batch_bytes, replace_wal=state.wal_superseded)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PUBLICATION_FAILED") from exc
    return [derivative_id for derivative_id, _raw, _entry in prepared]


def publish_derivative(authority: object, frame_id: str, profile: str, raw: bytes, parent: str) -> str:
    return publish_derivatives(authority, (DerivativePublishItem(frame_id, profile, raw, parent),))[0]


def _entry_expiry_valid(authority: object, entry: dict[str, object]) -> bool:
    expiry = entry.get("expires_at")
    if expiry != authority.expires_at:
        return False
    return type(expiry) in (int, float) and expiry > time.time()


def _entry_identity_digest(entry: dict[str, object]) -> str:
    identity = {
        "source": entry.get("source"),
        "window": entry.get("window"),
        "sample_id": entry.get("sample_id"),
        "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
        "profile": entry.get("profile"),
        "render": {k: entry.get(k) for k in ("mime", "width", "height", "artifact_sha256")},
    }
    return hashlib.sha256(canonical_bytes(identity)).hexdigest()


def _require_denied(condition: bool, code: str) -> None:
    if not condition:
        raise DerivativeDenied(code)


def _entry_is_available(authority: object, entry: object) -> bool:
    if type(entry) is not dict or set(entry) != _CATALOG_ENTRY_FIELDS:
        return False
    if entry.get("evidence_domain") != authority.evidence_domain:
        return False
    return _entry_expiry_valid(authority, entry)


def _validate_entry_metadata(
    authority: object,
    derivative_id: str,
    entry: object,
) -> dict[str, object]:
    _require_denied(_entry_is_available(authority, entry), "MEDIA_DERIVATIVE_UNAVAILABLE")
    _require_denied(
        entry.get("source") == authority.source_key.to_dict(),
        "MEDIA_DERIVATIVE_PARENT_MISMATCH",
    )
    _require_denied(
        _entry_identity_digest(entry) == derivative_id,
        "MEDIA_DERIVATIVE_IDENTITY_MISMATCH",
    )
    return entry


def _expected_parent_digest(
    authority: object,
    located: tuple[dict[str, object], dict[str, object]] | None,
) -> str | None:
    if located is None:
        return None
    row, frame = located
    payload = {
        "source": authority.source_key.to_dict(),
        "window": row["window_fingerprint"],
        "frame": frame,
        "workload": authority.workload.sha256,
        "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
    }
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def _scope_window_allows_entry(scope: object, entry: dict[str, object]) -> bool:
    if scope.kind != "WINDOW":
        return True
    return scope.hit is not None and scope.hit.window_fingerprint == entry.get("window")


def _validate_entry_parent_and_scope(
    authority: object,
    entry: dict[str, object],
    scope: object,
    frame_index: dict[tuple[str, str], tuple[dict[str, object], dict[str, object]]],
) -> None:
    located = frame_index.get((entry.get("window"), entry.get("sample_id")))
    expected_parent = _expected_parent_digest(authority, located)
    checks = (
        expected_parent is not None,
        entry.get("parent_commitment_sha256") == expected_parent,
        entry.get("profile") in authority.profiles,
        _scope_window_allows_entry(scope, entry),
    )
    _require_denied(all(checks), "MEDIA_DERIVATIVE_PARENT_MISMATCH")


def _jpeg_header_matches(image: Image.Image, entry: dict[str, object], authority: object) -> bool:
    checks = (
        image.format == "JPEG",
        image.size == (entry.get("width"), entry.get("height")),
        image.width * image.height <= authority.max_decoded_pixels,
        _profile_allows_dimensions(entry.get("profile"), image.width, image.height),
    )
    return all(checks)


def _jpeg_framing_valid(raw: bytes, entry: dict[str, object]) -> bool:
    if entry.get("mime") != "image/jpeg":
        return False
    return raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9")


def _validate_jpeg_header(raw: bytes, entry: dict[str, object], authority: object) -> None:
    _require_denied(_jpeg_framing_valid(raw, entry), "MEDIA_DERIVATIVE_METADATA_MISMATCH")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            matched = _jpeg_header_matches(image, entry, authority)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH") from exc
    _require_denied(matched, "MEDIA_DERIVATIVE_METADATA_MISMATCH")


def read_derivative(
    authority: object,
    derivative_id: str,
    scope: object,
    context: ReadDerivativeContext | None = None,
) -> bytes:
    from .media_presentation import _scope_matches_any, _validate_authority
    authority = _validate_authority(authority, purpose="READ_DERIVATIVE")
    if not _scope_matches_any(scope, authority):
        raise DerivativeDenied("MEDIA_SCOPE_MISMATCH")
    raw_entry = context.catalog_entry if context is not None else None
    if raw_entry is None:
        _, body = _catalog(authority)
        raw_entry = body["entries"].get(derivative_id)
    entry = _validate_entry_metadata(authority, derivative_id, raw_entry)
    frame_index = (context.frame_index if context is not None and context.frame_index is not None
                   else _index_workload_frames_by_window(authority))
    _validate_entry_parent_and_scope(authority, entry, scope, frame_index)
    target_name = entry.get("relative_path")
    if type(target_name) is not str or Path(target_name).name != target_name or target_name != f"{derivative_id}.jpg":
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    try:
        raw = _read_cache_file(authority, target_name, max_bytes=authority.max_encoded_bytes)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE") from exc
    size_ok = len(raw) == entry.get("byte_length") and len(raw) <= authority.max_encoded_bytes
    if not size_ok or hashlib.sha256(raw).hexdigest() != entry.get("artifact_sha256"):
        raise DerivativeDenied("MEDIA_DERIVATIVE_DIGEST_MISMATCH")
    _validate_jpeg_header(raw, entry, authority)
    _validate_authority(authority, purpose="READ_DERIVATIVE")
    return raw


def catalog_bytes(authority: object) -> bytes:
    state = _catalog_state(authority)
    if not state.has_store:
        return b""
    envelope = {**state.body, "seal_sha256": hashlib.sha256(canonical_bytes(state.body)).hexdigest()}
    return canonical_bytes(envelope)


def catalog_seal_bytes(authority: object) -> bytes:
    raw = catalog_bytes(authority)
    if not raw:
        return b""
    return json.loads(raw)["seal_sha256"].encode("ascii")
