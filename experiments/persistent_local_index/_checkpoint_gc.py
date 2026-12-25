"""Staging directory layout, disk-usage measurement, and TTL/orphan cleanup."""
from __future__ import annotations

import json
import os
import shutil
import time
from dataclasses import dataclass
from pathlib import Path

from persistent_local_index.storage import GenerationPaths

DEFAULT_CHECKPOINT_TTL_SECONDS = 24.0 * 3600.0


@dataclass(frozen=True)
class _CleanupCriteria:
    now: float
    ttl_seconds: float
    excluded: frozenset[Path]


def checkpoints_root(generation: GenerationPaths) -> Path:
    return generation.staging / "checkpoints"


def source_checkpoint_dir(
    generation: GenerationPaths, source_sha256: str, space_id: str
) -> Path:
    return checkpoints_root(generation) / f"{source_sha256}_{space_id[:16]}"


def chunk_checkpoint_dir(
    generation: GenerationPaths,
    source_sha256: str,
    space_id: str,
    chunk_index: int,
) -> Path:
    base = source_checkpoint_dir(generation, source_sha256, space_id)
    return base / f"chunk_{chunk_index:06d}"


def _safe_file_size(candidate: Path) -> int:
    try:
        if candidate.is_symlink():
            return 0
        return candidate.stat().st_size
    except OSError:
        return 0


def directory_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for root, _dirs, files in os.walk(path):
        root_path = Path(root)
        for name in files:
            total += _safe_file_size(root_path / name)
    return total


def _rmdir_if_empty(directory: Path) -> bool:
    try:
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
            return True
    except OSError:
        pass
    return False


def purge_source_checkpoints(
    generation: GenerationPaths, source_sha256: str, space_id: str
) -> None:
    """Remove all staged chunk checkpoints for one source after commit or purge."""
    target = source_checkpoint_dir(generation, source_sha256, space_id)
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    _rmdir_if_empty(checkpoints_root(generation))


def _read_created_epoch(manifest_path: Path) -> float | None:
    if not manifest_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        return float(manifest.get("created_at_epoch", 0.0))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def _should_remove_entry(entry: Path, criteria: _CleanupCriteria) -> bool:
    if not entry.is_dir():
        return False
    if ".tmp-" in entry.name:
        return True
    created = _read_created_epoch(entry / "chunk_manifest.json")
    if created is None:
        return False
    return criteria.now - created >= criteria.ttl_seconds


def _cleanup_source_dir(source_dir: Path, criteria: _CleanupCriteria) -> int:
    removed = 0
    for entry in sorted(source_dir.iterdir()):
        if entry.resolve() in criteria.excluded:
            continue
        if _should_remove_entry(entry, criteria):
            shutil.rmtree(entry, ignore_errors=True)
            removed += 1
    if _rmdir_if_empty(source_dir):
        removed += 1
    return removed


def _iter_eligible_source_dirs(root: Path, excluded: frozenset[Path]) -> list[Path]:
    return [
        d for d in sorted(root.iterdir())
        if d.is_dir() and d.resolve() not in excluded
    ]


def _build_cleanup_criteria(
    ttl_seconds: float,
    now_epoch: float | None,
    exclude_paths: set[Path] | None,
) -> _CleanupCriteria:
    now = float(time.time() if now_epoch is None else now_epoch)
    excluded = frozenset(p.resolve() for p in (exclude_paths or set()))
    return _CleanupCriteria(now=now, ttl_seconds=ttl_seconds, excluded=excluded)


def cleanup_staging_checkpoints(
    generation: GenerationPaths,
    *,
    ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS,
    now_epoch: float | None = None,
    exclude_paths: set[Path] | None = None,
) -> int:
    """Purge orphaned temp dirs and expired checkpoints."""
    root = checkpoints_root(generation)
    if not root.is_dir():
        return 0
    criteria = _build_cleanup_criteria(ttl_seconds, now_epoch, exclude_paths)
    removed = sum(
        _cleanup_source_dir(d, criteria)
        for d in _iter_eligible_source_dirs(root, criteria.excluded)
    )
    _rmdir_if_empty(root)
    return removed
