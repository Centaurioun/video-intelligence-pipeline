"""Private hot-path helpers for personal library publication cache, hashing, and top-K search."""
from __future__ import annotations

import hashlib
import heapq
import os
import stat
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any

GENERATION_CACHE_LOCK = threading.RLock()
GENERATION_CACHE: OrderedDict[tuple[str, str, str], dict[str, Any]] = OrderedDict()
GENERATION_CACHE_MAX_ENTRIES = 8
GENERATION_CACHE_MAX_MATRIX_BYTES = 256 * 1024 * 1024


def evict_superseded_locked(index_root: str, library_id: str, keep_digest: str) -> None:
    stale = [
        key for key in GENERATION_CACHE
        if key[0] == index_root and key[1] == library_id and key[2] != keep_digest
    ]
    for key in stale:
        GENERATION_CACHE.pop(key, None)


def cached_matrix_bytes_locked() -> int:
    total = 0
    for entry in GENERATION_CACHE.values():
        matrix = entry.get("matrix")
        if matrix is not None:
            total += matrix.nbytes
    return total


def _evict_oldest_matrix_entry_locked() -> bool:
    evict_key = next(
        (key for key, entry in GENERATION_CACHE.items() if entry.get("matrix") is not None),
        None,
    )
    if evict_key is None:
        return False
    if len(GENERATION_CACHE) == 1:
        GENERATION_CACHE[evict_key]["matrix"] = None
        return False
    GENERATION_CACHE.pop(evict_key, None)
    return True


def enforce_cache_limits_locked(
    *,
    max_entries: int = GENERATION_CACHE_MAX_ENTRIES,
    max_matrix_bytes: int = GENERATION_CACHE_MAX_MATRIX_BYTES,
) -> None:
    while len(GENERATION_CACHE) > max_entries:
        GENERATION_CACHE.popitem(last=False)
    while cached_matrix_bytes_locked() > max_matrix_bytes and GENERATION_CACHE:
        if not _evict_oldest_matrix_entry_locked():
            break


def lookup_cached_matrix(
    cache_key: tuple[str, str, str],
    vec_path: Path,
    fstat_fn,
) -> Any | None:
    with GENERATION_CACHE_LOCK:
        cached = GENERATION_CACHE.get(cache_key)
        if cached is None or cached.get("matrix") is None:
            return None
        try:
            expected_stat = cached["artifact_stats"]["vectors"]
            if fstat_fn(vec_path) != expected_stat:
                return None
        except (OSError, ValueError, KeyError):
            return None
        GENERATION_CACHE.move_to_end(cache_key)
        return cached["matrix"]


def store_cached_matrix(
    cache_key: tuple[str, str, str],
    matrix: Any,
    *,
    max_entries: int = GENERATION_CACHE_MAX_ENTRIES,
    max_matrix_bytes: int = GENERATION_CACHE_MAX_MATRIX_BYTES,
) -> None:
    if matrix.nbytes > max_matrix_bytes:
        return
    with GENERATION_CACHE_LOCK:
        cached = GENERATION_CACHE.get(cache_key)
        if cached is None:
            return
        cached["matrix"] = matrix
        GENERATION_CACHE.move_to_end(cache_key)
        enforce_cache_limits_locked(max_entries=max_entries, max_matrix_bytes=max_matrix_bytes)


def _validate_relative_parts(relative_path: str) -> list[str]:
    parts = relative_path.split("/")
    if not parts:
        raise ValueError("PUBLICATION_LINK")
    if any(part in {"", ".", ".."} for part in parts):
        raise ValueError("PUBLICATION_LINK")
    return parts


def _open_dir_nofollow(path: Path | str, *, dir_fd: int | None = None) -> int:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    if dir_fd is None:
        return os.open(path, flags)
    return os.open(path, flags, dir_fd=dir_fd)


def _open_leaf_nofollow(root: Path, parts: list[str]) -> int:
    parent_fd = _open_dir_nofollow(root)
    try:
        for component in parts[:-1]:
            child_fd = _open_dir_nofollow(component, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        leaf_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        return os.open(parts[-1], leaf_flags, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def _validate_regular_file_stat(meta: os.stat_result, max_bytes: int) -> None:
    if not stat.S_ISREG(meta.st_mode):
        raise ValueError("PUBLICATION_METADATA")
    if meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    if meta.st_size > max_bytes:
        raise ValueError("PUBLICATION_METADATA")


def _stat_signature(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _stream_fd_sha256(fd: int, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, min(1024 * 1024, max_bytes + 1 - total))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        if total > max_bytes:
            raise ValueError("PUBLICATION_METADATA")
        digest.update(block)


def hash_artifact_nofollow(
    root: Path,
    relative_path: str,
    max_bytes: int = 1_000_000_000,
) -> tuple[str, int]:
    """Single-pass streaming O_NOFOLLOW SHA-256 with before/after fstat checks."""
    parts = _validate_relative_parts(relative_path)
    fd = _open_leaf_nofollow(root, parts)
    try:
        before = os.fstat(fd)
        _validate_regular_file_stat(before, max_bytes)
        digest_hex, total = _stream_fd_sha256(fd, max_bytes)
        after = os.fstat(fd)
        if _stat_signature(before) != _stat_signature(after):
            raise ValueError("PUBLICATION_CHANGED")
        if total != before.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return digest_hex, total
    finally:
        os.close(fd)


class _WorstFirstHit:
    """Invert ordering so heapq retains the top-K smallest keys in O(K) memory."""

    __slots__ = ("key", "row", "window")

    def __init__(self, key: tuple[float, str, str, str], row: int, window: dict[str, Any]) -> None:
        self.key = key
        self.row = row
        self.window = window

    def __lt__(self, other: _WorstFirstHit) -> bool:
        return self.key > other.key


class _TopKHeap:
    """Bounded heap retaining the top-K smallest hit keys in O(K) memory."""

    __slots__ = ("heap", "top_k")

    def __init__(self, top_k: int) -> None:
        self.heap: list[_WorstFirstHit] = []
        self.top_k = top_k

    def can_skip(self, neg_score: float) -> bool:
        return len(self.heap) == self.top_k and neg_score > self.heap[0].key[0]

    def push(self, candidate: _WorstFirstHit) -> None:
        if len(self.heap) < self.top_k:
            heapq.heappush(self.heap, candidate)
            return
        if candidate.key < self.heap[0].key:
            heapq.heapreplace(self.heap, candidate)

    def collect_window(self, row: int, score_float: float, window: dict[str, Any]) -> None:
        neg_score = -score_float
        wf = window["window_fingerprint"]
        for occ_binding in window["occurrence_bindings"]:
            key = (neg_score, wf, occ_binding["occurrence_id"], occ_binding["source_revision_id"])
            self.push(_WorstFirstHit(key, row, window))

    def ranked(self) -> list[_WorstFirstHit]:
        self.heap.sort(key=lambda item: item.key)
        return self.heap


def select_top_k_hits(scores, expected_coverage, top_k: int) -> list[_WorstFirstHit]:
    bounded = _TopKHeap(top_k)
    for row, score_val in enumerate(scores):
        score_float = float(score_val)
        if bounded.can_skip(-score_float):
            continue
        bounded.collect_window(row, score_float, expected_coverage[row])
    return bounded.ranked()


def _build_inventory_lookups(identity, snapshot):
    inventory_by_key = {
        (m["occurrence_id"], m["source_revision_id"]): m
        for m in identity.declared_inventory
    }
    snapshot_by_key = {
        (entry.occurrence_id, entry.source_revision_id): entry
        for entry in snapshot.entries
    }
    return inventory_by_key, snapshot_by_key


def _resolve_hit_inventory_fields(lookups, key):
    inventory_by_key, snapshot_by_key = lookups
    inv = inventory_by_key.get(key, {})
    entry = snapshot_by_key.get(key)
    relative_path = (entry.relative_path or "") if entry is not None else ""
    entry_sha256 = (entry.sha256 or "") if entry is not None else ""
    source_sha256 = inv.get("source_sha256") or entry_sha256
    return relative_path, source_sha256


def _build_search_hit(rank: int, item: _WorstFirstHit, identity, lookups) -> dict[str, Any]:
    window = item.window
    neg_score, _wf, occ_id, src_rev_id = item.key
    relative_path, source_sha256 = _resolve_hit_inventory_fields(lookups, (occ_id, src_rev_id))
    return {
        "score": -neg_score,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id,
        "window_fingerprint": window["window_fingerprint"],
        "expected_ordinal": window.get("expected_ordinal", item.row),
        "vector_row_id": item.row,
        "stream_index": window["stream_index"],
        "start_pts": window["start_pts"],
        "end_pts_exclusive": window["end_pts_exclusive"],
        "timebase_num": window["timebase_num"],
        "timebase_den": window["timebase_den"],
        "occurrence_id": occ_id,
        "source_revision_id": src_rev_id,
        "relative_path": relative_path,
        "source_sha256": source_sha256,
        "evidence_class": "MATCHED",
        "binding_eligible": False,
        "rank": rank,
    }


def materialize_search_hits(
    ranked_items: list[_WorstFirstHit],
    identity,
    snapshot,
) -> list[dict[str, Any]]:
    lookups = _build_inventory_lookups(identity, snapshot)
    return [
        _build_search_hit(rank, item, identity, lookups)
        for rank, item in enumerate(ranked_items, start=1)
    ]
