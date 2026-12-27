"""Internal cache, streaming artifact hashing, and bounded top-K helpers for publication."""
from __future__ import annotations

from collections import OrderedDict
import errno
import hashlib
import heapq
import os
from pathlib import Path
import stat
from typing import Any


_HASH_CHUNK_BYTES = 1024 * 1024


def _entry_matrix_bytes(entry: dict[str, Any]) -> int:
    matrix = entry.get("matrix")
    return int(matrix.nbytes) if matrix is not None else 0


def total_cached_matrix_bytes(cache: OrderedDict[tuple[str, str, str], dict[str, Any]]) -> int:
    return sum(_entry_matrix_bytes(entry) for entry in cache.values())


def _is_superseded_key(key: tuple[str, str, str], target: tuple[str, str], keep_digest: str) -> bool:
    return key[:2] == target and key[2] != keep_digest


def evict_superseded_generations(
    cache: OrderedDict[tuple[str, str, str], dict[str, Any]],
    index_root: str,
    library_id: str,
    keep_digest: str,
) -> None:
    """Immediately drop cached digests superseded for the same (index_root, library_id)."""
    target = (index_root, library_id)
    for key in list(cache):
        if _is_superseded_key(key, target, keep_digest):
            cache.pop(key, None)


def store_generation_entry(
    cache: OrderedDict[tuple[str, str, str], dict[str, Any]],
    cache_key: tuple[str, str, str],
    entry: dict[str, Any],
    max_entries: int,
) -> None:
    """Store one generation entry, evicting superseded digests and enforcing LRU entry cap."""
    index_root, library_id, digest = cache_key
    evict_superseded_generations(cache, index_root, library_id, digest)
    if max_entries <= 0:
        cache.clear()
        return
    cache[cache_key] = entry
    cache.move_to_end(cache_key)
    while len(cache) > max_entries:
        cache.popitem(last=False)


def _evict_matrices_to_budget(
    cache: OrderedDict[tuple[str, str, str], dict[str, Any]],
    max_matrix_bytes: int,
) -> None:
    while total_cached_matrix_bytes(cache) > max_matrix_bytes and len(cache) > 1:
        cache.popitem(last=False)


def attach_cached_matrix(
    cache: OrderedDict[tuple[str, str, str], dict[str, Any]],
    cache_key: tuple[str, str, str],
    matrix: Any,
    max_matrix_bytes: int,
) -> None:
    """Attach a read-only matrix to a cached generation within the byte budget."""
    cached = cache.get(cache_key)
    if cached is None:
        return
    if max_matrix_bytes <= 0 or int(matrix.nbytes) > max_matrix_bytes:
        cached["matrix"] = None
        return
    cached["matrix"] = matrix
    cache.move_to_end(cache_key)
    _evict_matrices_to_budget(cache, max_matrix_bytes)


def _open_nofollow(path: str | Path, flags: int, dir_fd: int | None = None) -> int:
    try:
        if dir_fd is None:
            return os.open(path, flags)
        return os.open(path, flags, dir_fd=dir_fd)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("PUBLICATION_LINK") from exc
        raise


def _stat_identity(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _open_relative_artifact_fd(root_fd: int, relative_path: str) -> int:
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    parts = relative_path.split("/")
    parent_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child_fd = _open_nofollow(component, dir_flags, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = child_fd
        return _open_nofollow(parts[-1], file_flags, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)


def _require_regular_artifact_stat(meta: os.stat_result, max_bytes: int) -> None:
    if not stat.S_ISREG(meta.st_mode):
        raise ValueError("PUBLICATION_METADATA")
    if meta.st_nlink != 1 or meta.st_size > max_bytes:
        raise ValueError("PUBLICATION_METADATA")


def _read_fd_sha256(fd: int, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while block := os.read(fd, min(_HASH_CHUNK_BYTES, max_bytes + 1 - total)):
        total += len(block)
        if total > max_bytes:
            raise ValueError("PUBLICATION_METADATA")
        digest.update(block)
    return digest.hexdigest(), total


def _stream_hash_fd(fd: int, max_bytes: int) -> tuple[str, int]:
    before = os.fstat(fd)
    _require_regular_artifact_stat(before, max_bytes)
    sha256, total = _read_fd_sha256(fd, max_bytes)
    after = os.fstat(fd)
    if _stat_identity(before) != _stat_identity(after) or total != before.st_size:
        raise ValueError("PUBLICATION_CHANGED")
    return sha256, total


def hash_generation_artifacts_nofollow(
    index: Path,
    artifact_paths: tuple[tuple[str, Path], ...],
    *,
    max_bytes: int = 1_000_000_000,
) -> list[dict[str, Any]]:
    """Hash sealed generation artifacts in one verified O_NOFOLLOW streaming pass."""
    dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    root_fd = _open_nofollow(index, dir_flags)
    try:
        artifacts: list[dict[str, Any]] = []
        for kind, path in artifact_paths:
            relative_path = str(path.relative_to(index))
            fd = _open_relative_artifact_fd(root_fd, relative_path)
            try:
                sha256, byte_count = _stream_hash_fd(fd, max_bytes)
            finally:
                os.close(fd)
            artifacts.append(dict(
                artifact_id=kind,
                kind=kind,
                relative_path=relative_path,
                sha256=sha256,
                byte_count=byte_count,
            ))
        return artifacts
    finally:
        os.close(root_fd)


def _candidate_row_indices(scores_arr: Any, top_k: int) -> list[int]:
    import numpy as np

    count = len(scores_arr)
    if count <= top_k:
        return list(range(count))
    threshold = float(np.partition(scores_arr, count - top_k)[count - top_k])
    return np.flatnonzero(scores_arr >= threshold).tolist()


def _iter_ranked_candidates(rows: Any, scores_arr: Any, expected_coverage: Any):
    for row in rows:
        window = expected_coverage[row]
        neg_score = -float(scores_arr[row])
        wf = window["window_fingerprint"]
        for binding_idx, binding in enumerate(window["occurrence_bindings"]):
            yield (
                neg_score,
                wf,
                binding["occurrence_id"],
                binding["source_revision_id"],
                row,
                binding_idx,
            )


def _build_inventory_lookups(
    identity: Any, snapshot: Any,
) -> tuple[dict[tuple[str, str], Any], dict[tuple[str, str], Any]]:
    inventory_by_key = {
        (m["occurrence_id"], m["source_revision_id"]): m
        for m in identity.declared_inventory
    }
    snapshot_by_key = {
        (entry.occurrence_id, entry.source_revision_id): entry
        for entry in snapshot.entries
    }
    return inventory_by_key, snapshot_by_key


def _resolve_hit_inventory_fields(
    lookups: tuple[dict[tuple[str, str], Any], dict[tuple[str, str], Any]],
    occ_id: str,
    src_rev_id: str,
) -> tuple[str, str]:
    inventory_by_key, snapshot_by_key = lookups
    key = (occ_id, src_rev_id)
    inv = inventory_by_key.get(key, {})
    entry = snapshot_by_key.get(key)
    relative_path = (entry.relative_path or "") if entry is not None else ""
    entry_sha256 = (entry.sha256 or "") if entry is not None else ""
    source_sha256 = inv.get("source_sha256") or entry_sha256
    return relative_path, source_sha256


def _materialize_hit(
    identity: Any,
    lookups: tuple[dict[tuple[str, str], Any], dict[tuple[str, str], Any]],
    winner: tuple,
    rank: int,
) -> dict[str, Any]:
    neg_score, wf, occ_id, src_rev_id, row, _binding_idx = winner
    window = identity.expected_coverage[row]
    relative_path, source_sha256 = _resolve_hit_inventory_fields(lookups, occ_id, src_rev_id)
    return {
        "rank": rank,
        "score": -neg_score,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "video_space_id": identity.video_space_id,
        "window_fingerprint": wf,
        "expected_ordinal": window.get("expected_ordinal", row),
        "vector_row_id": row,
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
    }


def select_top_k_hits(scores: Any, identity: Any, snapshot: Any, top_k: int) -> list[dict[str, Any]]:
    """Bounded top-K selection preserving exact tie-breaking including K-th boundary ties."""
    import numpy as np

    scores_arr = np.asarray(scores, dtype=np.float64)
    candidate_rows = _candidate_row_indices(scores_arr, top_k)
    winners = heapq.nsmallest(
        top_k,
        _iter_ranked_candidates(candidate_rows, scores_arr, identity.expected_coverage),
    )
    if len(winners) < top_k and len(candidate_rows) < len(scores_arr):
        winners = heapq.nsmallest(
            top_k,
            _iter_ranked_candidates(range(len(scores_arr)), scores_arr, identity.expected_coverage),
        )
    lookups = _build_inventory_lookups(identity, snapshot)
    return [
        _materialize_hit(identity, lookups, winner, rank)
        for rank, winner in enumerate(winners, start=1)
    ]
