"""Schema v3 generation layout, orphan staging cleanup, and tail reconciliation."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_manifest import (
    build_segment_manifest,
    load_segment_manifest,
    write_segment_manifest,
)
from persistent_local_index.segment_verify import verify_segment_files


def is_compatible_schema_sibling(
    same_sampling: bool,
    existing_version: object,
    target_version: int,
) -> bool:
    """Return True when two sibling generations share sampling policy across distinct schemas."""
    if not same_sampling:
        return False
    return existing_version in (1, 2, 3) and existing_version != target_version


def ensure_v3_generation_layout(paths, spec: GenerationSpec, *, manifest_exists: bool) -> None:
    """Create or validate schema v3 segment directories and segment manifest."""
    if spec.schema_version != 3:
        paths.vectors.touch(exist_ok=True)
        return
    paths.segments.mkdir(parents=True, exist_ok=True)
    if manifest_exists:
        load_segment_manifest(paths.segment_manifest, spec)
    else:
        write_segment_manifest(
            paths.segment_manifest,
            build_segment_manifest(spec, (), base_receipt_sha256=None),
        )


def _should_keep_staging_child(child: Path, keep: set[Path]) -> bool:
    try:
        return child.resolve() in keep
    except OSError:
        return False


def _remove_staging_child(child: Path) -> None:
    if child.is_dir() and not child.is_symlink():
        shutil.rmtree(child, ignore_errors=True)
    else:
        child.unlink(missing_ok=True)


def _remove_non_kept_children(staging_dir: Path, keep: set[Path]) -> int:
    removed = 0
    for child in list(staging_dir.iterdir()):
        if not _should_keep_staging_child(child, keep):
            _remove_staging_child(child)
            removed += 1
    return removed


def cleanup_orphan_staging(paths, *, keep_dirs: set[Path] | None = None) -> int:
    """Safely remove orphan files/directories left inside ``paths.staging`` after a crash."""
    if not paths.staging.is_dir():
        return 0
    keep = {p.resolve() for p in (keep_dirs or set())}
    return _remove_non_kept_children(paths.staging, keep)


def _assert_v3_manifest_counts(seg_manifest, committed_rows: int, committed_bytes: int) -> None:
    if (
        seg_manifest.committed_rows != committed_rows
        or seg_manifest.committed_vector_bytes != committed_bytes
    ):
        raise ValueError(
            f"PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH:"
            f"manifest=({seg_manifest.committed_rows},{seg_manifest.committed_vector_bytes}):"
            f"sqlite=({committed_rows},{committed_bytes})"
        )


def reconcile_v3_segment_tail(
    paths,
    manifest_spec: GenerationSpec,
    committed: tuple[int, int, int],
    write_mirror_fn: Callable[[], None],
) -> tuple[int, int]:
    """Validate schema v3 segment manifest + sealed files against SQLite and clean staging."""
    committed_rows, committed_bytes, mirror = committed
    seg_manifest = load_segment_manifest(paths.segment_manifest, manifest_spec)
    _assert_v3_manifest_counts(seg_manifest, committed_rows, committed_bytes)
    verify_segment_files(paths.segments, seg_manifest, verify_bytes=False)
    cleanup_orphan_staging(paths)
    if mirror != committed_rows:
        write_mirror_fn()
    return committed_rows, committed_bytes


def _truncate_vector_file(vectors_path: Path, committed_bytes: int) -> None:
    with vectors_path.open("r+b") as handle:
        handle.truncate(committed_bytes)
        handle.flush()
        os.fsync(handle.fileno())


def _physical_file_size(vectors_path: Path) -> int:
    return vectors_path.stat().st_size if vectors_path.exists() else 0


def _reconcile_monolithic_tail(
    vectors_path: Path,
    counts: tuple[int, int, int],
    repair_mirror: Callable[[], None],
) -> tuple[int, int]:
    committed_rows, committed_bytes, mirror = counts
    physical = _physical_file_size(vectors_path)
    if physical < committed_bytes:
        raise ValueError(f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}")
    if physical > committed_bytes:
        _truncate_vector_file(vectors_path, committed_bytes)
    if mirror != committed_rows:
        repair_mirror()
    return committed_rows, committed_bytes


def reconcile_backing_tail(
    paths,
    manifest_spec: GenerationSpec,
    counts: tuple[int, int, int],
    repair_mirror: Callable[[], None],
) -> tuple[int, int]:
    """Reconcile v3 segment manifest or v1/v2 monolithic vectors file tail."""
    if manifest_spec.schema_version == 3:
        return reconcile_v3_segment_tail(paths, manifest_spec, counts, repair_mirror)
    return _reconcile_monolithic_tail(paths.vectors, counts, repair_mirror)
