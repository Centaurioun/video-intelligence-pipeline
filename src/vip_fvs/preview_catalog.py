"""Local metadata and bounded synthetic rendering for cached visual previews."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from typing import Any, Literal

from .preview_cache import (
    PreviewCacheEntry,
    PreviewCacheIdentity,
    PreviewDisposition,
    admit_preview,
    resolve_preview_artifact,
)
from .source_adapter import _read_regular_file_bytes

PreviewKind = Literal["CONTACT_SHEET", "FILMSTRIP"]
MAX_CACHED_PREVIEW_BYTES = 40 * 1024
_CATALOG_NAME = "catalog.json"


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
    configuration = preview_configuration(kind, stream_index)
    source = Path(source_path)
    root = Path(cache_root)
    if not source.is_absolute() or not root.is_absolute() or not source.is_file():
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("PREVIEW_CACHE_ROOT_SYMLINK_REFUSED")
    with tempfile.TemporaryDirectory(prefix="vip-preview-") as work:
        output = Path(work) / "preview.jpg"
        tile = "3x2" if kind == "CONTACT_SHEET" else "6x1"
        filters = (
            "fps=1/1,scale=320:-1:force_original_aspect_ratio=decrease:"
            f"force_divisible_by=2,tile={tile}"
        )
        try:
            subprocess.run(
                [ffmpeg, "-v", "error", "-nostdin", "-i", str(source),
                 "-map", f"0:{stream_index}", "-vf", filters, "-frames:v", "1",
                 "-y", str(output)],
                check=True, capture_output=True, timeout=30,
            )
            artifact = output.read_bytes()
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE") from exc
    if not artifact or len(artifact) > MAX_CACHED_PREVIEW_BYTES:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    identity = PreviewCacheIdentity.for_configuration(source_revision_id, configuration)
    preview_ref = secrets.token_hex(16)
    artifact_path = root / preview_ref
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(artifact_path, flags, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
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
    entries.append(row)
    body = {"entries": entries}
    encoded = json.dumps({
        **body,
        "catalog_sha256": hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()).hexdigest(),
    }, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    temp_name = f".catalog-{secrets.token_hex(8)}"
    root_fd = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        temp_fd = os.open(temp_name, flags, 0o600, dir_fd=root_fd)
        with os.fdopen(temp_fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, _CATALOG_NAME, src_dir_fd=root_fd, dst_dir_fd=root_fd)
    finally:
        os.close(root_fd)
    return row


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
