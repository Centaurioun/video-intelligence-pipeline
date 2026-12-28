"""Bounded, content-addressed media derivatives for admitted prepared stills."""
from __future__ import annotations

import hashlib
import io
import json
import os
from contextlib import contextmanager
import fcntl
from pathlib import Path
import secrets
from dataclasses import dataclass
import stat

from PIL import Image, ImageOps
from gate0.canonical_json import canonical_bytes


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
    path = Path(authority.cache_root) / "catalog.json"
    if not os.path.lexists(path):
        return path, {"schema_id": "vip-ui04-derivative-catalog.v1", "entries": {}}
    try:
        raw = _read_cache_file(authority, "catalog.json", max_bytes=16 * 1024 * 1024)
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
    derivative, metadata = rendered.raw, rendered.metadata
    frame = next((f for row in authority.workload.manifest["windows"] for f in row["frames"]
                  if f["frame_id"] == frame_id), None)
    row = next((row for row in authority.workload.manifest["windows"]
                if frame in row["frames"]), None) if frame else None
    if frame is None or row is None:
        raise DerivativeDenied("MEDIA_SAMPLE_UNKNOWN")
    identity = {"source": authority.source_key.to_dict(), "window": row["window_fingerprint"],
                "sample_id": frame_id, "parent_commitment_sha256": parent,
                "profile": profile, "render": {k: metadata[k] for k in ("mime", "width", "height", "artifact_sha256")}}
    derivative_id = hashlib.sha256(canonical_bytes(identity)).hexdigest()
    try:
        with _catalog_writer_lock(authority):
            _atomic_write(authority, f"{derivative_id}.jpg", derivative)
            _, body = _catalog(authority)
            entries = dict(body["entries"])
            entries[derivative_id] = {**identity, **metadata, "relative_path": f"{derivative_id}.jpg",
                "evidence_domain": authority.evidence_domain, "expires_at": authority.expires_at}
            new_body = {"schema_id": body["schema_id"], "entries": entries}
            envelope = {**new_body, "seal_sha256": hashlib.sha256(canonical_bytes(new_body)).hexdigest()}
            _atomic_write(authority, "catalog.json", canonical_bytes(envelope))
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_PUBLICATION_FAILED") from exc
    return derivative_id


def read_derivative(authority: object, derivative_id: str, scope: object) -> bytes:
    from .media_presentation import _scope_matches_any, _validate_authority
    authority = _validate_authority(authority, purpose="READ_DERIVATIVE")
    if not _scope_matches_any(scope, authority):
        raise DerivativeDenied("MEDIA_SCOPE_MISMATCH")
    path, body = _catalog(authority)
    entry = body["entries"].get(derivative_id)
    entry_fields = {"source", "window", "sample_id", "parent_commitment_sha256", "profile", "render",
                    "mime", "width", "height", "byte_length", "artifact_sha256", "relative_path",
                    "evidence_domain", "expires_at"}
    if (type(entry) is not dict or set(entry) != entry_fields
            or entry.get("evidence_domain") != authority.evidence_domain
            or entry.get("expires_at") != authority.expires_at
            or entry.get("expires_at", 0) <= __import__("time").time()):
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE")
    if entry.get("source") != authority.source_key.to_dict():
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    expected_id = hashlib.sha256(canonical_bytes({"source": entry.get("source"), "window": entry.get("window"),
        "sample_id": entry.get("sample_id"), "parent_commitment_sha256": entry.get("parent_commitment_sha256"),
        "profile": entry.get("profile"), "render": {k: entry.get(k) for k in ("mime", "width", "height", "artifact_sha256")}})).hexdigest()
    if expected_id != derivative_id:
        raise DerivativeDenied("MEDIA_DERIVATIVE_IDENTITY_MISMATCH")
    frame = next((frame for row in authority.workload.manifest["windows"]
                  if row["window_fingerprint"] == entry.get("window")
                  for frame in row["frames"] if frame["frame_id"] == entry.get("sample_id")), None)
    row = next((row for row in authority.workload.manifest["windows"]
                if row["window_fingerprint"] == entry.get("window")), None)
    expected_parent = hashlib.sha256(canonical_bytes({"source": authority.source_key.to_dict(),
        "window": row["window_fingerprint"], "frame": frame, "workload": authority.workload.sha256,
        "pts_timebase": authority.workload.pts_timebase_evidence_sha256})).hexdigest() if frame and row else None
    if (expected_parent is None or entry.get("parent_commitment_sha256") != expected_parent
            or entry.get("profile") not in authority.profiles
            or (scope.kind == "WINDOW" and (scope.hit is None or scope.hit.window_fingerprint != entry.get("window")))):
        raise DerivativeDenied("MEDIA_DERIVATIVE_PARENT_MISMATCH")
    target_name = entry.get("relative_path")
    if (type(target_name) is not str or Path(target_name).name != target_name
            or target_name != f"{derivative_id}.jpg"):
        raise DerivativeDenied("MEDIA_DERIVATIVE_PATH_INVALID")
    try:
        raw = _read_cache_file(authority, target_name, max_bytes=authority.max_encoded_bytes)
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_UNAVAILABLE") from exc
    if (len(raw) != entry.get("byte_length") or len(raw) > authority.max_encoded_bytes
            or hashlib.sha256(raw).hexdigest() != entry.get("artifact_sha256")):
        raise DerivativeDenied("MEDIA_DERIVATIVE_DIGEST_MISMATCH")
    try:
        with _decode_slot(authority):
            with Image.open(io.BytesIO(raw)) as image:
                if (image.format != "JPEG" or entry.get("mime") != "image/jpeg"
                        or image.size != (entry.get("width"), entry.get("height"))
                        or image.width * image.height > authority.max_decoded_pixels
                        or not _profile_allows_dimensions(entry.get("profile"), image.width, image.height)):
                    raise ValueError
                image.load()
    except Exception as exc:
        raise DerivativeDenied("MEDIA_DERIVATIVE_METADATA_MISMATCH") from exc
    _validate_authority(authority, purpose="READ_DERIVATIVE")
    return raw


def catalog_bytes(authority: object) -> bytes:
    path, _ = _catalog(authority)
    if not os.path.lexists(path):
        return b""
    return _read_cache_file(authority, path.name, max_bytes=16 * 1024 * 1024)


def catalog_seal_bytes(authority: object) -> bytes:
    raw = catalog_bytes(authority)
    if not raw:
        return b""
    return json.loads(raw)["seal_sha256"].encode("ascii")
