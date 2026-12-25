"""Fail-closed verification of sealed schema v3 segment files against manifests."""
from __future__ import annotations

import hashlib
from pathlib import Path

from persistent_local_index.segment_io import _STREAM_CHUNK_BYTES, _assert_sealed_segment_stat
from persistent_local_index.segment_types import (
    SegmentEntry,
    SegmentManifest,
    compute_segments_merkle_root,
)


def _hash_segment_file(path: Path) -> tuple[str, int]:
    hasher = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(_STREAM_CHUNK_BYTES), b""):
            size += len(block)
            hasher.update(block)
    return hasher.hexdigest(), size


def _resolve_hash_fn():
    from persistent_local_index import segments

    return getattr(segments, "_hash_segment_file", _hash_segment_file)


def _verify_segment_bytes(
    seg_path: Path,
    entry: SegmentEntry,
    cache: dict[str, tuple[str, int]],
) -> None:
    cached = cache.get(entry.segment_sha256)
    if cached is None:
        cached = _resolve_hash_fn()(seg_path)
        cache[entry.segment_sha256] = cached
    actual_sha, actual_size = cached
    if actual_size != entry.byte_length:
        raise ValueError(
            f"PROVENANCE_SEGMENT_SIZE_MISMATCH:{seg_path.name}:{actual_size}!={entry.byte_length}"
        )
    if actual_sha != entry.segment_sha256:
        raise ValueError(f"PROVENANCE_SEGMENT_DIGEST_MISMATCH:{seg_path.name}")


def _check_segments_dir(segments_dir: Path, has_segments: bool) -> None:
    if has_segments and not segments_dir.is_dir():
        raise ValueError("PROVENANCE_SEGMENTS_DIR_MISSING")
    if segments_dir.is_symlink():
        raise ValueError("PROVENANCE_SEGMENTS_DIR_SYMLINK_REFUSED")


def verify_segment_files(
    segments_dir: Path,
    manifest: SegmentManifest,
    *,
    verify_bytes: bool,
) -> str:
    """Verify all listed segment files against ``manifest`` and return the Merkle root."""
    segments_dir = Path(segments_dir)
    _check_segments_dir(segments_dir, bool(manifest.segments))
    cache: dict[str, tuple[str, int]] = {}
    for entry in manifest.segments:
        seg_path = segments_dir / f"{entry.segment_sha256}.f32"
        _assert_sealed_segment_stat(seg_path, entry.byte_length)
        if verify_bytes:
            _verify_segment_bytes(seg_path, entry, cache)
    recomputed = compute_segments_merkle_root(manifest.segments)
    if recomputed != manifest.merkle_root:
        raise ValueError("PROVENANCE_MERKLE_ROOT_MISMATCH")
    return recomputed
