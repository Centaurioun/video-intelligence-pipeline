"""Compact V3 publication envelope, sidecar blobs, streaming SHA-256, and mmap helpers."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
from typing import Any

from gate0.canonical_json import canonical_bytes

PUBLICATION_RECORD_V3_SCHEMA = "vip.personal-local.library-publication-record.v3"
PUBLICATION_RECORD_V3_FIELDS = frozenset({
    "schema_id",
    "source_revision_derivation_id",
    "manifest_sha256",
    "inventory_sha256",
    "generation",
    "revision",
    "job_id",
    "inventory_blob",
    "manifest_blob",
})
_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")
_BLOB_REF_RE = re.compile(r"blobs/([0-9a-f]{64})\Z")
_STREAM_CHUNK_BYTES = 1024 * 1024


def stat_fields(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    """Extract the five invariant metadata fields used for change detection."""
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _check_no_symlink_path(path: Path) -> None:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")


def open_regular_nofollow(path: Path) -> tuple[int, tuple[int, int, int, int, int]]:
    """Open a regular, single-link file with O_NOFOLLOW and return (fd, stat_tuple)."""
    _check_no_symlink_path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
            raise ValueError("PUBLICATION_METADATA")
    except Exception:
        os.close(fd)
        raise
    return fd, stat_fields(meta)


def _verify_fd_unchanged(
    fd: int,
    before_stat: tuple[int, int, int, int, int],
    total: int,
) -> None:
    after_stat = stat_fields(os.fstat(fd))
    if total != before_stat[2] or after_stat != before_stat:
        raise ValueError("PUBLICATION_CHANGED")


def stream_fd_sha256(
    fd: int,
    before_stat: tuple[int, int, int, int, int],
) -> tuple[str, int]:
    """Stream-hash an open file descriptor in 1 MiB chunks and verify fstat invariance."""
    digest = hashlib.sha256()
    total = 0
    for chunk in iter(lambda: os.read(fd, _STREAM_CHUNK_BYTES), b""):
        total += len(chunk)
        digest.update(chunk)
    _verify_fd_unchanged(fd, before_stat, total)
    return digest.hexdigest(), total


def stream_file_sha256(path: Path) -> tuple[str, int, tuple[int, int, int, int, int]]:
    """Stream-verify regular file metadata and compute SHA-256 without buffering in RAM."""
    fd, before_stat = open_regular_nofollow(path)
    try:
        hex_digest, total = stream_fd_sha256(fd, before_stat)
    finally:
        os.close(fd)
    return hex_digest, total, before_stat


def _vector_shape(total_bytes: int, row_count: int) -> tuple[int, int]:
    if row_count <= 0 or total_bytes % 4 != 0:
        raise ValueError("VECTOR_CHANGED")
    elem_count = total_bytes // 4
    if elem_count % row_count != 0:
        raise ValueError("VECTOR_CHANGED")
    return (row_count, elem_count // row_count)


def _map_verified_fd(
    fd: int,
    before_stat: tuple[int, int, int, int, int],
    shape: tuple[int, int],
):
    import numpy as np

    os.lseek(fd, 0, os.SEEK_SET)
    with os.fdopen(fd, "rb") as file_obj:
        matrix = np.memmap(file_obj, dtype="<f4", mode="r", shape=shape)
        if stat_fields(os.fstat(file_obj.fileno())) != before_stat:
            raise ValueError("PUBLICATION_CHANGED")
    matrix.setflags(write=False)
    return matrix


def load_verified_memmap(vec_path: Path, expected_sha256: str, row_count: int):
    """Stream-verify SHA-256 on an O_NOFOLLOW fd and return a read-only np.memmap view."""
    fd, before_stat = open_regular_nofollow(vec_path)
    try:
        actual_sha256, total = stream_fd_sha256(fd, before_stat)
        if actual_sha256 != expected_sha256:
            raise ValueError("VECTOR_CHANGED")
        shape = _vector_shape(total, row_count)
    except Exception:
        os.close(fd)
        raise
    return _map_verified_fd(fd, before_stat, shape)


def ensure_subdir(directory: Path, name: str, sync_fn) -> Path:
    """Ensure a non-symlink subdirectory exists under directory and fsync parent."""
    subdir = directory / name
    if subdir.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    subdir.mkdir(mode=0o700, exist_ok=True)
    sync_fn(directory)
    return subdir


def _verify_dir_nofollow(path: Path) -> None:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    dir_fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    os.close(dir_fd)


def parse_blob_ref(ref: object) -> str:
    """Validate a V3 blob reference ('blobs/<64-hex>') and return its hex digest."""
    if type(ref) is not str:
        raise ValueError("GENERATION_RECORD_INVALID")
    match = _BLOB_REF_RE.fullmatch(ref)
    if match is None:
        raise ValueError("GENERATION_RECORD_INVALID")
    return match.group(1)


def read_verified_blob(
    directory: Path,
    blob_ref: str,
    read_fn,
) -> tuple[bytes, tuple[int, int, int, int, int]]:
    """Read a content-addressed sidecar blob and verify its SHA-256 before parsing."""
    expected_sha = parse_blob_ref(blob_ref)
    blobs_dir = directory / "blobs"
    _verify_dir_nofollow(blobs_dir)
    blob_path = blobs_dir / expected_sha
    fd, blob_stat = open_regular_nofollow(blob_path)
    os.close(fd)
    raw = read_fn(blob_path, limit=None)
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    return raw, blob_stat


def _require_ascii_64(raw: bytes) -> str:
    if len(raw) != 64:
        raise ValueError("GENERATION_DIGEST_INVALID")
    try:
        return raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("GENERATION_DIGEST_INVALID") from exc


def decode_token_bytes(raw: bytes) -> str:
    """Decode a 64-byte ASCII hex token or raise GENERATION_DIGEST_INVALID."""
    text = _require_ascii_64(raw)
    if _DIGEST_RE.fullmatch(text) is None:
        raise ValueError("GENERATION_DIGEST_INVALID")
    return text


def _existing_nofollow_path(path: Path) -> bool:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    return os.path.lexists(path)


def read_manifest_index_token(directory: Path, manifest_sha256: str, read_fn) -> str | None:
    """Resolve by-manifest/<manifest_sha256> without symlink traversal, or None if absent."""
    by_manifest_dir = directory / "by-manifest"
    if not _existing_nofollow_path(by_manifest_dir):
        return None
    _verify_dir_nofollow(by_manifest_dir)
    entry_path = by_manifest_dir / manifest_sha256
    if not _existing_nofollow_path(entry_path):
        return None
    return decode_token_bytes(read_fn(entry_path, 4096))


def _is_digest(value: object) -> bool:
    return type(value) is str and _DIGEST_RE.fullmatch(value) is not None


def _is_nonempty_str(value: object) -> bool:
    return type(value) is str and bool(value)


_V3_DIGEST_FIELDS = ("manifest_sha256", "inventory_sha256", "generation")
_V3_STRING_FIELDS = ("revision", "job_id")


def _require_fields(record: dict[str, Any], fields: tuple[str, ...], predicate) -> None:
    for field in fields:
        if not predicate(record[field]):
            raise ValueError("GENERATION_RECORD_INVALID")


def _check_v3_scalars(record: dict[str, Any]) -> None:
    _require_fields(record, _V3_DIGEST_FIELDS, _is_digest)
    _require_fields(record, _V3_STRING_FIELDS, _is_nonempty_str)


def validate_v3_record_fields(record: dict[str, Any], expected_derivation_id: str) -> tuple[str, str]:
    """Validate V3 envelope fields and return (inventory_blob_ref, manifest_blob_ref)."""
    if record["source_revision_derivation_id"] != expected_derivation_id:
        raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    _check_v3_scalars(record)
    parse_blob_ref(record["inventory_blob"])
    manifest_blob_sha = parse_blob_ref(record["manifest_blob"])
    if manifest_blob_sha != record["manifest_sha256"]:
        raise ValueError("GENERATION_RECORD_INVALID")
    return record["inventory_blob"], record["manifest_blob"]


def build_v3_envelope(
    meta: dict[str, Any],
    inventory_raw: bytes,
    manifest_sha256: str,
) -> tuple[bytes, str, str]:
    """Build canonical V3 envelope bytes and return (envelope_raw, record_sha256, inv_blob_sha)."""
    inv_blob_sha = hashlib.sha256(inventory_raw).hexdigest()
    envelope = {
        "schema_id": PUBLICATION_RECORD_V3_SCHEMA,
        "source_revision_derivation_id": meta["source_revision_derivation_id"],
        "manifest_sha256": manifest_sha256,
        "inventory_sha256": meta["inventory_sha256"],
        "generation": meta["generation"],
        "revision": meta["revision"],
        "job_id": meta["job_id"],
        "inventory_blob": f"blobs/{inv_blob_sha}",
        "manifest_blob": f"blobs/{manifest_sha256}",
    }
    raw = canonical_bytes(envelope)
    return raw, hashlib.sha256(raw).hexdigest(), inv_blob_sha


def list_record_candidates(directory: Path) -> list[str]:
    """Return sorted 64-hex publication record filenames under directory using O_NOFOLLOW."""
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.scandir(dir_fd) as entries:
            return sorted(
                entry.name
                for entry in entries
                if entry.name not in {"current", ".publisher.lock"}
                and _DIGEST_RE.fullmatch(entry.name) is not None
            )
    finally:
        os.close(dir_fd)


def _match_v1_manifest(record: dict[str, Any], token: str, manifest_sha256: str) -> bool:
    if token == manifest_sha256:
        return True
    manifest_obj = record.get("manifest")
    if type(manifest_obj) is not dict:
        return False
    return hashlib.sha256(canonical_bytes(manifest_obj)).hexdigest() == manifest_sha256


def _matches_schema(record: dict[str, Any], schema_id: str, fields: frozenset[str]) -> bool:
    return record["schema_id"] == schema_id and frozenset(record) == fields


def _validate_supported_candidate_schema(
    record: dict[str, Any],
    v2_schema: str,
    v2_fields: frozenset[str],
) -> None:
    if _matches_schema(record, v2_schema, v2_fields):
        return
    if _matches_schema(record, PUBLICATION_RECORD_V3_SCHEMA, PUBLICATION_RECORD_V3_FIELDS):
        return
    raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")


def _classify_supported_candidate(
    record: dict[str, Any],
    manifest_sha256: str,
    spec: tuple[str, frozenset[str], str],
) -> tuple[bool, bool]:
    v2_schema, v2_fields, expected_derivation = spec
    _validate_supported_candidate_schema(record, v2_schema, v2_fields)
    if record["source_revision_derivation_id"] != expected_derivation:
        raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    record_manifest_sha = record["manifest_sha256"]
    if not _is_digest(record_manifest_sha):
        raise ValueError("GENERATION_RECORD_INVALID")
    return False, record_manifest_sha == manifest_sha256


def classify_legacy_record(
    record: dict[str, Any],
    token: str,
    manifest_sha256: str,
    spec: tuple[frozenset[str], str, frozenset[str], str],
) -> tuple[bool, bool]:
    """Classify a parsed legacy candidate record as (is_v1_match, is_supported_match)."""
    v1_fields, v2_schema, v2_fields, expected_derivation = spec
    if set(record) == v1_fields:
        return _match_v1_manifest(record, token, manifest_sha256), False
    if "schema_id" not in record:
        if token == manifest_sha256:
            return True, False
        raise ValueError("GENERATION_RECORD_INVALID")
    return _classify_supported_candidate(record, manifest_sha256, (v2_schema, v2_fields, expected_derivation))


def _current_stat_matches(cached: dict[str, Any], current_stat: Any) -> bool:
    if current_stat is None or cached["current_stat"] is None:
        return True
    return current_stat == cached["current_stat"]


def _artifact_stats_match(directory: Path, cached: dict[str, Any], fstat_fn) -> bool:
    artifact_stats = cached["artifact_stats"]
    for artifact in cached["manifest"].artifacts:
        if fstat_fn(directory.parent / artifact.relative_path) != artifact_stats[artifact.kind]:
            return False
    return True


def _blob_stats_match(directory: Path, cached: dict[str, Any], fstat_fn) -> bool:
    for blob_ref, blob_stat in cached.get("blob_stats", {}).items():
        if fstat_fn(directory / blob_ref) != blob_stat:
            return False
    return True


def _cache_meta_matches(
    cached: dict[str, Any],
    token: str,
    supported_schemas: frozenset[str],
) -> bool:
    if cached.get("schema_id") not in supported_schemas:
        return False
    if cached.get("record_token") != token:
        return False
    return cached.get("manifest_sha256") == cached["manifest"].sha256


def _cache_files_match(
    directory: Path,
    cached: dict[str, Any],
    token: str,
    fstat_fn,
) -> bool:
    if fstat_fn(directory / token) != cached["record_stat"]:
        return False
    if not _artifact_stats_match(directory, cached, fstat_fn):
        return False
    return _blob_stats_match(directory, cached, fstat_fn)


def cache_entry_valid(
    directory: Path,
    cached: dict[str, Any],
    checks: tuple[str, Any, frozenset[str]],
    fstat_fn,
) -> bool:
    """Validate warm cache entry stats (current, record, artifacts, sidecar blobs, metadata)."""
    token, current_stat, supported_schemas = checks
    try:
        if not _current_stat_matches(cached, current_stat):
            return False
        if not _cache_meta_matches(cached, token, supported_schemas):
            return False
        return _cache_files_match(directory, cached, token, fstat_fn)
    except (OSError, ValueError, KeyError):
        return False

