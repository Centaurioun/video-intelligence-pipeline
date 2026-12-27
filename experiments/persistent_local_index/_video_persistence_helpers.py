"""Private I/O and lookup helpers for ordered-video persistence."""
from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

_DEFAULT_MIRROR_SYNC_INTERVAL = 64
_SHA256_CHUNK_BYTES = 1024 * 1024


def _validated_mirror_sync_interval(interval: object) -> int:
    if type(interval) is not int or interval < 1:
        raise ValueError("VIDEO_MIRROR_SYNC_INTERVAL_INVALID")
    return interval


def _sha256_file(path: Path, *, chunk_size: int = _SHA256_CHUNK_BYTES) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _build_expected_lookups(
    expected_coverage: Sequence[Mapping[str, object]],
) -> tuple[dict[str, Mapping[str, object]], dict[str, int]]:
    expected_by_fingerprint: dict[str, Mapping[str, object]] = {}
    last_ordinal: dict[str, int] = {}
    for entry in expected_coverage:
        expected_by_fingerprint[entry["window_fingerprint"]] = entry
        ordinal = int(entry["expected_ordinal"])
        for binding in entry["occurrence_bindings"]:
            occ_id = binding["occurrence_id"]
            last_ordinal[occ_id] = max(last_ordinal.get(occ_id, -1), ordinal)
    return expected_by_fingerprint, last_ordinal


def _flush_pending_mirror(store: Any, write_mirror: Callable[..., None]) -> None:
    pending = store._pending_mirror_state
    if pending is None:
        return
    rows, committed_bytes = pending
    write_mirror(store.paths, store.identity, rows, committed_bytes)
    store._pending_mirror_state = None


def _record_or_flush_mirror(
    store: Any,
    committed_count: int,
    total_bytes: int,
    write_mirror: Callable[..., None],
) -> None:
    interval = _validated_mirror_sync_interval(store.mirror_sync_interval)
    at_boundary = committed_count % interval == 0
    at_end = committed_count == len(store.identity.expected_coverage)
    if at_boundary or at_end:
        write_mirror(store.paths, store.identity, committed_count, total_bytes)
        store._pending_mirror_state = None
        return
    store._pending_mirror_state = (committed_count, total_bytes)


def _needs_mirror_repair(stale_mirror: bool, rows: int, mirror_path: Path) -> bool:
    if stale_mirror:
        return True
    return rows > 0 and not mirror_path.exists()
