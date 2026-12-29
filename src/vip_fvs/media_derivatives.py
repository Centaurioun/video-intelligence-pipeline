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


class DerivativeDenied(ValueError):
    pass


_PROFILE_LONG_EDGE_LIMITS = {"CARD": 320, "SELECTED": 960}
_MAX_BYTES = 40_960
_MAX_PIXELS = 1_000_000
_MAX_PARENT_BYTES = 20 * 1024 * 1024
_MAX_DECODE_TASKS = 2
_CATALOG_SCHEMA_ID = "vip-ui04-derivative-catalog.v1"
_CATALOG_SNAPSHOT_NAME = "catalog.json"
_CATALOG_WAL_NAME = "catalog.wal.ndjson"
_CATALOG_SNAPSHOT_MAX_BYTES = 16 * 1024 * 1024
_CATALOG_WAL_MAX_LINE_BYTES = 64 * 1024
_CATALOG_ENTRY_FIELDS = frozenset({
    "source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
    "mime", "width", "height", "byte_length", "artifact_sha256", "relative_path",
    "evidence_domain", "expires_at",
})
_CATALOG_WAL_FIELDS = frozenset({"derivative_id", "entry", "prev_seal_sha256", "seal_sha256"})
_GENESIS_CATALOG_BODY = {"schema_id": _CATALOG_SCHEMA_ID, "entries": {}}
_GENESIS_CATALOG_SEAL = hashlib.sha256(canonical_bytes(_GENESIS_CATALOG_BODY)).hexdigest()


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


@dataclass(frozen=True)
class _CatalogState:
    path: Path
    body: dict[str, object]
    head_seal: str
    has_store: bool
    wal_superseded: bool = False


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


def _stat_identity(info: os.stat_result) -> tuple[int, ...]:
    return (
        info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
        info.st_size, info.st_mtime_ns, info.st_ctime_ns,
    )


def _read_snapshot_catalog(authority: object) -> tuple[dict[str, object], str]:
    raw = _read_cache_file(authority, _CATALOG_SNAPSHOT_NAME, max_bytes=_CATALOG_SNAPSHOT_MAX_BYTES)
    value = json.loads(raw)
    valid_shape = (
        type(value) is dict
        and set(value) == {"schema_id", "entries", "seal_sha256"}
        and value["schema_id"] == _CATALOG_SCHEMA_ID
    )
    if not valid_shape or type(value["entries"]) is not dict or type(value["seal_sha256"]) is not str:
        raise ValueError("invalid snapshot schema")
    body = {"schema_id": value["schema_id"], "entries": dict(value["entries"])}
    expected = hashlib.sha256(canonical_bytes(body)).hexdigest()
    if value["seal_sha256"] != expected or canonical_bytes(value) != raw:
        raise ValueError("invalid snapshot seal")
    return body, expected


def _drain_wal_buffer(buf: bytearray, lines: list[bytes]) -> None:
    while True:
        nl = buf.find(b"\n")
        if nl < 0:
            break
        if nl == 0 or nl > _CATALOG_WAL_MAX_LINE_BYTES:
            raise ValueError("invalid wal line length")
        lines.append(bytes(buf[:nl]))
        del buf[:nl + 1]
    if len(buf) > _CATALOG_WAL_MAX_LINE_BYTES:
        raise ValueError("unterminated wal line")


def _read_wal_lines(authority: object) -> list[bytes]:
    from .media_presentation import _open_admitted_root
    root_fd = file_fd = -1
    try:
        root_fd = _open_admitted_root(authority, "cache")
        file_fd = os.open(_CATALOG_WAL_NAME, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=root_fd)
        before = os.fstat(file_fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size < 0:
            raise ValueError("invalid wal file")
        lines, buf, total = [], bytearray(), 0
        while True:
            chunk = os.read(file_fd, 65_536)
            if not chunk:
                break
            total += len(chunk)
            buf.extend(chunk)
            _drain_wal_buffer(buf, lines)
        after = os.fstat(file_fd)
        if buf or total != before.st_size or _stat_identity(before) != _stat_identity(after):
            raise ValueError("truncated or unstable wal")
        return lines
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if root_fd >= 0:
            os.close(root_fd)


def _parse_wal_record(line: bytes) -> tuple[str, dict[str, object], str, str]:
    record = json.loads(line)
    if type(record) is not dict or set(record) != _CATALOG_WAL_FIELDS:
        raise ValueError("invalid wal record shape")
    derivative_id = record["derivative_id"]
    entry = record["entry"]
    prev_seal = record["prev_seal_sha256"]
    seal = record["seal_sha256"]
    if type(derivative_id) is not str or type(entry) is not dict:
        raise ValueError("invalid wal record values")
    if type(prev_seal) is not str or type(seal) is not str:
        raise ValueError("invalid wal seal types")
    body = {"derivative_id": derivative_id, "entry": entry, "prev_seal_sha256": prev_seal}
    expected = hashlib.sha256(canonical_bytes(body)).hexdigest()
    if seal != expected or canonical_bytes(record) != line:
        raise ValueError("invalid wal seal")
    return derivative_id, entry, prev_seal, seal


def _replay_wal_lines(lines: list[bytes], expected_prev: str) -> tuple[dict[str, object], str]:
    entries: dict[str, object] = {}
    head = expected_prev
    for line in lines:
        derivative_id, entry, prev_seal, seal = _parse_wal_record(line)
        if prev_seal != head:
            raise ValueError("broken wal hash chain")
        entries[derivative_id] = entry
        head = seal
    return entries, head


def _catalog_state(authority: object) -> _CatalogState:
    from .media_presentation import _validate_authority
    _validate_authority(authority, purpose="MANIFEST")
    cache_dir = Path(authority.cache_root)
    snapshot_path = cache_dir / _CATALOG_SNAPSHOT_NAME
    wal_path = cache_dir / _CATALOG_WAL_NAME
    has_snapshot = os.path.lexists(snapshot_path)
    has_wal = os.path.lexists(wal_path)
    if not has_snapshot and not has_wal:
        return _CatalogState(snapshot_path, {"schema_id": _CATALOG_SCHEMA_ID, "entries": {}},
                             _GENESIS_CATALOG_SEAL, False)
    try:
        entries: dict[str, object] = {}
        head_seal = _GENESIS_CATALOG_SEAL
        if has_snapshot:
            snap_body, head_seal = _read_snapshot_catalog(authority)
            entries = dict(snap_body["entries"])
        if not has_wal:
            return _CatalogState(snapshot_path, {"schema_id": _CATALOG_SCHEMA_ID, "entries": entries},
                                 head_seal, True)
        lines = _read_wal_lines(authority)
        if not lines:
            return _CatalogState(snapshot_path, {"schema_id": _CATALOG_SCHEMA_ID, "entries": entries},
                                 head_seal, True)
        _, _, first_prev, _ = _parse_wal_record(lines[0])
        if has_snapshot and first_prev == _GENESIS_CATALOG_SEAL and head_seal != _GENESIS_CATALOG_SEAL:
            _replay_wal_lines(lines, _GENESIS_CATALOG_SEAL)
            return _CatalogState(snapshot_path, {"schema_id": _CATALOG_SCHEMA_ID, "entries": entries},
                                 head_seal, True, wal_superseded=True)
        wal_entries, wal_head = _replay_wal_lines(lines, head_seal)
        entries.update(wal_entries)
        return _CatalogState(snapshot_path, {"schema_id": _CATALOG_SCHEMA_ID, "entries": entries},
                             wal_head, True)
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


def _write_all(fd: int, payload: bytes) -> None:
    view = memoryview(payload)
    written = 0
    while written < len(view):
        step = os.write(fd, view[written:])
        if step <= 0:
            raise OSError("short write to catalog journal")
        written += step


def _rollback_wal_append(wal_fd: int, original_size: int, root_fd: int, created: bool) -> None:
    if wal_fd >= 0:
        try:
            os.ftruncate(wal_fd, original_size)
            os.fsync(wal_fd)
        except OSError:
            pass
    if created:
        try:
            os.unlink(_CATALOG_WAL_NAME, dir_fd=root_fd)
        except OSError:
            pass


def _open_wal_for_append(root_fd: int, *, replace_wal: bool) -> tuple[int, bool]:
    if replace_wal:
        try:
            os.unlink(_CATALOG_WAL_NAME, dir_fd=root_fd)
        except FileNotFoundError:
            pass
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(_CATALOG_WAL_NAME, flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=root_fd), True
    except FileExistsError:
        return os.open(_CATALOG_WAL_NAME, flags, dir_fd=root_fd), False


def _append_catalog_journal(authority: object, payload: bytes, *, replace_wal: bool = False) -> None:
    from .media_presentation import _open_admitted_root
    root_fd = _open_admitted_root(authority, "cache")
    wal_fd, original_size, created = -1, 0, False
    try:
        wal_fd, created = _open_wal_for_append(root_fd, replace_wal=replace_wal)
        info = os.fstat(wal_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise DerivativeDenied("MEDIA_CATALOG_INVALID")
        original_size = info.st_size
        os.lseek(wal_fd, 0, os.SEEK_END)
        _write_all(wal_fd, payload)
        os.fsync(wal_fd)
    except Exception:
        _rollback_wal_append(wal_fd, original_size, root_fd, created)
        raise
    finally:
        if wal_fd >= 0:
            os.close(wal_fd)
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


def _build_wal_batch(records: list[tuple[str, bytes, dict[str, object]]], head_seal: str) -> bytes:
    lines: list[bytes] = []
    prev_seal = head_seal
    for derivative_id, _raw, entry in records:
        body = {"derivative_id": derivative_id, "entry": entry, "prev_seal_sha256": prev_seal}
        seal = hashlib.sha256(canonical_bytes(body)).hexdigest()
        lines.append(canonical_bytes({**body, "seal_sha256": seal}) + b"\n")
        prev_seal = seal
    return b"".join(lines)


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


def _validate_entry_metadata(
    authority: object,
    derivative_id: str,
    entry: object,
) -> dict[str, object]:
    if type(entry) is not dict or set(entry) != _CATALOG_ENTRY_FIELDS:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")
    domain_ok = entry.get("evidence_domain") == authority.evidence_domain
    expiry = entry.get("expires_at")
    expiry_ok = expiry == authority.expires_at and type(expiry) in (int, float) and expiry > time.time()
    if not (domain_ok and expiry_ok):
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")
    if entry.get("source") != authority.source_key.to_dict():
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    expected_id = hashlib.sha256(canonical_bytes({
        "source": entry.get("source"), "window": entry.get("window"),
        "sample_id": entry.get("sample_id"), "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
        "profile": entry.get("profile"),
        "render": {k: entry.get(k) for k in ("mime", "width", "height", "artifact_sha256")},
    })).hexdigest()
    if expected_id != derivative_id:
        raise DerivativeDenied("MEDIA_DERIVATIVE_IDENTITY_MISMATCH")
    return entry


def _validate_entry_parent_and_scope(
    authority: object,
    entry: dict[str, object],
    scope: object,
    frame_index: dict[tuple[str, str], tuple[dict[str, object], dict[str, object]]],
) -> None:
    located = frame_index.get((entry.get("window"), entry.get("sample_id")))
    expected_parent = None
    if located is not None:
        row, frame = located
        expected_parent = hashlib.sha256(canonical_bytes({
            "source": authority.source_key.to_dict(),
            "window": row["window_fingerprint"], "frame": frame,
            "workload": authority.workload.sha256,
            "pts_timebase": authority.workload.pts_timebase_evidence_sha256,
        })).hexdigest()
    parent_ok = expected_parent is not None and entry.get("parent_commitment_sha256") == expected_parent
    profile_ok = entry.get("profile") in authority.profiles
    window_ok = scope.kind != "WINDOW" or (
        scope.hit is not None and scope.hit.window_fingerprint == entry.get("window")
    )
    if not (parent_ok and profile_ok and window_ok):
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")


def _validate_jpeg_header(raw: bytes, entry: dict[str, object], authority: object) -> None:
    framing_ok = raw.startswith(b"\xff\xd8") and raw.endswith(b"\xff\xd9")
    if entry.get("mime") != "image/jpeg" or not framing_ok:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            size_ok = image.format == "JPEG" and image.size == (entry.get("width"), entry.get("height"))
            bounds_ok = (
                image.width * image.height <= authority.max_decoded_pixels
                and _profile_allows_dimensions(entry.get("profile"), image.width, image.height)
            )
            if not (size_ok and bounds_ok):
                raise ValueError("jpeg header mismatch")
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH") from exc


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
