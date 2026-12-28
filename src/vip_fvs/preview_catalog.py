"""Local metadata and bounded synthetic rendering for cached visual previews."""
from __future__ import annotations

import errno
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import stat
import subprocess
import tempfile
from typing import Any, Literal

from .preview_cache import (
    PreviewCacheEntry,
    PreviewCacheIdentity,
    PreviewDisposition,
    _open_preview_cache_root_nofollow,
    admit_preview,
    resolve_preview_artifact,
)
from .source_adapter import _read_regular_file_bytes

PreviewKind = Literal["CONTACT_SHEET", "FILMSTRIP"]
MAX_CACHED_PREVIEW_BYTES = 40 * 1024
MAX_PREVIEW_BYTES = MAX_CACHED_PREVIEW_BYTES
_CATALOG_NAME = "catalog.json"
_JPEG_RENDER_LADDER: tuple[tuple[int, int], ...] = (
    (320, 6),
    (320, 12),
    (320, 20),
    (320, 31),
    (240, 16),
    (240, 28),
    (160, 24),
    (160, 31),
)


def preview_configuration(kind: PreviewKind, stream_index: int) -> dict[str, Any]:
    if kind not in {"CONTACT_SHEET", "FILMSTRIP"} or type(stream_index) is not int or stream_index < 0:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    return {
        "kind": kind,
        "stream_index": stream_index,
        "sampling_policy_id": "uniform-requested-offset-v1",
        "sampling_policy_version": 1,
        "sample_count": 6,
        "width": 320,
        "format": "jpeg",
    }


def _validate_source_nofollow(source: Path) -> None:
    raw_source = os.fspath(source)
    if "\x00" in raw_source or not source.is_absolute() or ".." in source.parts or not source.name:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    try:
        parent_fd = _open_preview_cache_root_nofollow(source.parent)
    except ValueError as exc:
        raise ValueError("PREVIEW_SOURCE_SYMLINK_REFUSED") from exc
    except OSError as exc:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE") from exc
    src_fd = -1
    try:
        src_fd = os.open(
            source.name,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0),
            dir_fd=parent_fd,
        )
        info = os.fstat(src_fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    except ValueError:
        raise
    except OSError as exc:
        if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
            raise ValueError("PREVIEW_SOURCE_SYMLINK_REFUSED") from exc
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE") from exc
    finally:
        if src_fd >= 0:
            os.close(src_fd)
        os.close(parent_fd)


def _open_or_create_cache_root_nofollow(root: Path) -> int:
    raw_root = os.fspath(root)
    if "\x00" in raw_root or not root.is_absolute() or ".." in root.parts:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    missing_parts: list[str] = []
    probe = root
    while not probe.exists() and not probe.is_symlink():
        if probe == probe.parent:
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
        missing_parts.append(probe.name)
        probe = probe.parent
    if probe.is_symlink():
        raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED")
    fd = _open_preview_cache_root_nofollow(probe)
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        for component in reversed(missing_parts):
            try:
                os.mkdir(component, mode=0o700, dir_fd=fd)
            except FileExistsError:
                pass
            try:
                next_fd = os.open(component, dir_flags, dir_fd=fd)
            except OSError as exc:
                if exc.errno in (errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)):
                    raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED") from exc
                raise ValueError("CACHED_PREVIEW_UNAVAILABLE") from exc
            os.close(fd)
            fd = next_fd
        os.fchmod(fd, 0o700)
        return fd
    except Exception:
        os.close(fd)
        raise


def _render_ffmpeg_preview_bytes(
    source: Path,
    *,
    stream_index: int,
    kind: PreviewKind,
    ffmpeg: str,
) -> bytes:
    tile = "3x2" if kind == "CONTACT_SHEET" else "6x1"
    with tempfile.TemporaryDirectory(prefix="vip-preview-") as work:
        output = Path(work) / "preview.jpg"
        for width, qscale in _JPEG_RENDER_LADDER:
            filters = (
                f"fps=1/1,scale={width}:-1:force_original_aspect_ratio=decrease:"
                f"force_divisible_by=2,tile={tile}"
            )
            try:
                subprocess.run(
                    [
                        ffmpeg, "-v", "error", "-nostdin", "-i", str(source),
                        "-map", f"0:{stream_index}", "-vf", filters, "-frames:v", "1",
                        "-q:v", str(qscale), "-y", str(output),
                    ],
                    check=True, capture_output=True, timeout=30,
                )
                artifact = output.read_bytes()
            except (OSError, subprocess.SubprocessError) as exc:
                raise ValueError("CACHED_PREVIEW_UNAVAILABLE") from exc
            if artifact and len(artifact) <= MAX_CACHED_PREVIEW_BYTES:
                return artifact
    raise ValueError("CACHED_PREVIEW_UNAVAILABLE")


def _render_preview(
    source_path: str | Path,
    cache_root: str | Path,
    *,
    source_revision_id: str,
    stream_index: int,
    kind: PreviewKind = "CONTACT_SHEET",
    ffmpeg: str = "ffmpeg",
) -> dict[str, Any]:
    configuration = preview_configuration(kind, stream_index)
    # Validate revision-binding identity up front before invoking ffmpeg.
    PreviewCacheIdentity.for_configuration(source_revision_id, configuration)
    source = Path(source_path)
    root = Path(cache_root)
    _validate_source_nofollow(source)
    root_fd = _open_or_create_cache_root_nofollow(root)
    try:
        artifact = _render_ffmpeg_preview_bytes(
            source, stream_index=stream_index, kind=kind, ffmpeg=ffmpeg,
        )
        preview_ref = secrets.token_hex(16)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        descriptor = os.open(preview_ref, flags, 0o600, dir_fd=root_fd)
        with os.fdopen(descriptor, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(artifact)
            stream.flush()
            os.fsync(stream.fileno())
        row = {
            "source_revision_id": source_revision_id,
            "configuration": configuration,
            "preview_ref": preview_ref,
            "preview_kind": kind,
            "stream_index": stream_index,
            "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
            "artifact_sha256": hashlib.sha256(artifact).hexdigest(),
        }
        catalog_path = root / _CATALOG_NAME
        try:
            existing = json.loads(
                _read_regular_file_bytes(catalog_path, allowed_root=root).decode("utf-8"),
                object_pairs_hook=_unique_object,
            )
            entries = existing.get("entries") if type(existing) is dict else None
            if type(entries) is not list:
                raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
            existing_body = {"entries": entries}
            existing_digest = hashlib.sha256(json.dumps(
                existing_body, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()).hexdigest()
            if existing.get("catalog_sha256") != existing_digest:
                raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
        except FileNotFoundError:
            entries = []
        entries = [
            item for item in entries
            if not (
                type(item) is dict
                and item.get("source_revision_id") == source_revision_id
                and item.get("preview_kind") == kind
                and item.get("stream_index") == stream_index
            )
        ]
        entries.append(row)
        body = {"entries": entries}
        encoded = json.dumps({
            **body,
            "catalog_sha256": hashlib.sha256(json.dumps(
                body, sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()).hexdigest(),
        }, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        temp_name = f".catalog-{secrets.token_hex(8)}"
        temp_fd = os.open(temp_name, flags, 0o600, dir_fd=root_fd)
        with os.fdopen(temp_fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, _CATALOG_NAME, src_dir_fd=root_fd, dst_dir_fd=root_fd)
        return row
    finally:
        os.close(root_fd)


def render_admitted_preview(
    source_path: str | Path,
    cache_root: str | Path,
    *,
    source_revision_id: str,
    stream_index: int,
    kind: PreviewKind = "CONTACT_SHEET",
    ffmpeg: str = "ffmpeg",
) -> dict[str, Any]:
    """Render and register bounded local JPEG previews for an admitted read-only source."""
    return _render_preview(
        source_path,
        cache_root,
        source_revision_id=source_revision_id,
        stream_index=stream_index,
        kind=kind,
        ffmpeg=ffmpeg,
    )


def render_synthetic_preview(
    source_path: str | Path,
    cache_root: str | Path,
    *,
    source_revision_id: str,
    stream_index: int,
    kind: PreviewKind = "CONTACT_SHEET",
    synthetic_opt_in: bool = False,
    ffmpeg: str = "ffmpeg",
) -> dict[str, Any]:
    """Render and register six requested-offset JPEG samples from a synthetic source."""
    if not synthetic_opt_in:
        raise ValueError("SYNTHETIC_PREVIEW_OPT_IN_REQUIRED")
    return _render_preview(
        source_path,
        cache_root,
        source_revision_id=source_revision_id,
        stream_index=stream_index,
        kind=kind,
        ffmpeg=ffmpeg,
    )


def resolve_cached_preview(
    cache_root: str | Path,
    *,
    source_revision_id: str,
    stream_index: int,
    kind: PreviewKind,
) -> tuple[PreviewDisposition, dict[str, Any] | None, bytes | None]:
    configuration = preview_configuration(kind, stream_index)
    expected = PreviewCacheIdentity.for_configuration(source_revision_id, configuration)
    root = Path(cache_root)
    try:
        raw = _read_regular_file_bytes(root / _CATALOG_NAME, allowed_root=root)
        if len(raw) > 4 * 1024 * 1024:
            return PreviewDisposition.STALE, None, None
        catalog = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return PreviewDisposition.MISSING, None, None
    if type(catalog) is not dict or type(catalog.get("entries")) is not list:
        return PreviewDisposition.STALE, None, None
    body = {"entries": catalog["entries"]}
    expected_digest = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()
    if catalog.get("catalog_sha256") != expected_digest:
        return PreviewDisposition.STALE, None, None
    for row in catalog["entries"]:
        if (type(row) is not dict or row.get("source_revision_id") != source_revision_id
                or row.get("preview_kind") != kind or row.get("stream_index") != stream_index):
            continue
        try:
            identity = PreviewCacheIdentity.for_configuration(
                row["source_revision_id"], row["configuration"]
            )
            entry = PreviewCacheEntry(identity, row["preview_ref"])
        except (KeyError, TypeError, ValueError):
            continue
        admission = admit_preview(expected, entry)
        if admission.disposition is not PreviewDisposition.ADMITTED:
            return admission.disposition, None, None
        result, opened = resolve_preview_artifact(root, expected, entry)
        if opened is None:
            return result.disposition, None, None
        with opened:
            artifact = opened.read(MAX_CACHED_PREVIEW_BYTES + 1)
        if len(artifact) > MAX_CACHED_PREVIEW_BYTES or hashlib.sha256(artifact).hexdigest() != row.get("artifact_sha256"):
            return PreviewDisposition.STALE, None, None
        offsets = row.get("requested_sample_offsets_seconds")
        if (type(offsets) is not list or len(offsets) != 6
                or any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in offsets)):
            return PreviewDisposition.STALE, None, None
        metadata = {
            "preview_kind": kind,
            "stream_index": stream_index,
            "layout": "3x2" if kind == "CONTACT_SHEET" else "6x1",
            "frame_count": 6,
            "requested_sample_offsets_seconds": offsets,
            "timing_basis": "REQUESTED_OFFSETS_NOT_NATIVE_PTS",
        }
        return result.disposition, metadata, artifact
    return PreviewDisposition.MISSING, None, None


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate catalog key")
        value[key] = item
    return value
