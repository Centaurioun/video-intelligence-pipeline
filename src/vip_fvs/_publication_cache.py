"""Bounded LRU cache helpers for personal library publication."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ._publication_io import fstat_tuple

CacheKey = tuple[str, str, str]
CacheMap = dict[CacheKey, dict[str, Any]]


def cache_entry_valid(
    directory: Path, record_path: Path, cached: dict[str, Any], current_stat: Any,
) -> bool:
    cur_ok = current_stat is None or cached["current_stat"] in (None, current_stat)
    if not cur_ok or fstat_tuple(record_path) != cached["record_stat"]:
        return False
    return all(
        fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
        for a in cached["manifest"].artifacts
    )


def entry_matrix_bytes(entry: dict[str, Any]) -> int:
    matrix = entry.get("matrix")
    return int(matrix.nbytes) if matrix is not None else 0


def cache_touch(cache: CacheMap, cache_key: CacheKey) -> None:
    entry = cache.pop(cache_key, None)
    if entry is not None:
        cache[cache_key] = entry


def cache_prune_superseded(
    cache: CacheMap, index_str: str, library_id: str, digest: str,
) -> None:
    target = (index_str, library_id)
    stale = [key for key in cache if key[:2] == target and key[2] != digest]
    for key in stale:
        cache.pop(key, None)


def evict_excess_entries(
    cache: CacheMap, max_entries: int, protected_key: CacheKey | None,
) -> None:
    while len(cache) > max_entries:
        victim = next((key for key in cache if key != protected_key), None)
        if victim is None:
            break
        cache.pop(victim, None)


def matrix_eviction_candidates(
    cache: CacheMap, protected_key: CacheKey | None,
) -> list[CacheKey]:
    return [
        key for key, entry in cache.items()
        if key != protected_key and entry_matrix_bytes(entry) > 0
    ]


def drop_protected_matrix(
    cache: CacheMap, protected_key: CacheKey | None,
) -> None:
    entry = cache.get(protected_key) if protected_key is not None else None
    if entry is not None:
        entry["matrix"] = None
        entry["row_norms"] = None


def evict_excess_matrix_bytes(
    cache: CacheMap, max_bytes: int, protected_key: CacheKey | None,
) -> None:
    total_bytes = sum(map(entry_matrix_bytes, cache.values()))
    if total_bytes <= max_bytes:
        return
    for key in matrix_eviction_candidates(cache, protected_key):
        if total_bytes <= max_bytes:
            return
        total_bytes -= entry_matrix_bytes(cache.pop(key))
    if total_bytes > max_bytes:
        drop_protected_matrix(cache, protected_key)


def evict_to_limits(
    cache: CacheMap,
    max_entries: int,
    max_bytes: int,
    protected_key: CacheKey | None = None,
) -> None:
    bounded_entries = max(0, int(max_entries))
    if bounded_entries == 0:
        cache.clear()
        return
    evict_excess_entries(cache, bounded_entries, protected_key)
    evict_excess_matrix_bytes(cache, max(0, int(max_bytes)), protected_key)
