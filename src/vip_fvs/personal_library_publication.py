"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
from typing import Any

from persistent_local_index.storage import WriterLock
from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import (
    _identity_from_persisted, _validate_seal_payload, video_revision_paths,
)
from .personal_library_generation import (
    inventory_issue_occurrence_id, inventory_snapshot_sha256,
    validate_library_generation_manifest, verify_generation_artifacts,
)
from .personal_library_indexing import _references
from .personal_library_inventory import InventoryEntry, InventoryIssue, InventorySnapshot, scan_inventory
from .personal_library_registry import LibraryId


_GENERATION_CACHE_LOCK = threading.RLock()
_GENERATION_CACHE: dict[tuple[str, str, str], dict[str, Any]] = {}
_GENERATION_CACHE_MAX_ENTRIES = 16
_GENERATION_CACHE_MAX_MATRIX_BYTES = 256 * 1024 * 1024
_VECTOR_CHUNK_ROWS = 1024
_ARTIFACT_KINDS = ("manifest", "database", "vectors", "finalization_intent", "seal_receipt")


def _entry_matrix_bytes(entry: dict[str, Any]) -> int:
    matrix = entry.get("matrix")
    return int(matrix.nbytes) if matrix is not None else 0


def _cache_touch(cache_key: tuple[str, str, str]) -> None:
    entry = _GENERATION_CACHE.pop(cache_key, None)
    if entry is not None:
        _GENERATION_CACHE[cache_key] = entry


def _cache_prune_superseded(index_str: str, library_id: str, digest: str) -> None:
    stale = [
        key for key in _GENERATION_CACHE
        if key[0] == index_str and key[1] == library_id and key[2] != digest
    ]
    for key in stale:
        _GENERATION_CACHE.pop(key, None)


def _evict_excess_entries(max_entries: int, protected_key: tuple[str, str, str] | None) -> None:
    while len(_GENERATION_CACHE) > max_entries:
        victim = next((k for k in _GENERATION_CACHE if k != protected_key), None)
        if victim is None:
            break
        _GENERATION_CACHE.pop(victim, None)


def _matrix_eviction_candidates(protected_key: tuple[str, str, str] | None) -> list[tuple[str, str, str]]:
    return [
        key for key, entry in _GENERATION_CACHE.items()
        if key != protected_key and _entry_matrix_bytes(entry) > 0
    ]


def _drop_protected_matrix(protected_key: tuple[str, str, str] | None) -> None:
    entry = _GENERATION_CACHE.get(protected_key) if protected_key is not None else None
    if entry is not None:
        entry["matrix"] = None
        entry["row_norms"] = None


def _evict_excess_matrix_bytes(max_bytes: int, protected_key: tuple[str, str, str] | None) -> None:
    total_bytes = sum(map(_entry_matrix_bytes, _GENERATION_CACHE.values()))
    if total_bytes <= max_bytes:
        return
    for key in _matrix_eviction_candidates(protected_key):
        if total_bytes <= max_bytes:
            return
        total_bytes -= _entry_matrix_bytes(_GENERATION_CACHE.pop(key))
    if total_bytes > max_bytes:
        _drop_protected_matrix(protected_key)


def _cache_evict_to_limits(protected_key: tuple[str, str, str] | None = None) -> None:
    max_entries = max(0, int(_GENERATION_CACHE_MAX_ENTRIES))
    if max_entries == 0:
        _GENERATION_CACHE.clear()
        return
    _evict_excess_entries(max_entries, protected_key)
    _evict_excess_matrix_bytes(max(0, int(_GENERATION_CACHE_MAX_MATRIX_BYTES)), protected_key)


def _cache_store(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    with _GENERATION_CACHE_LOCK:
        _cache_prune_superseded(cache_key[0], cache_key[1], cache_key[2])
        _GENERATION_CACHE.pop(cache_key, None)
        _GENERATION_CACHE[cache_key] = entry
        _cache_evict_to_limits(protected_key=cache_key)


def _job_and_checkpoint_refs(jobs, job_id: str):
    getter = getattr(jobs, "get_with_checkpoint_refs", None)
    if callable(getter):
        return getter(job_id)
    return jobs.get(job_id), jobs.checkpoint_refs(job_id)


def _fstat_tuple(path: Path) -> tuple[int, int, int, int, int]:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _read(path: Path, limit=8_000_000):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        meta = os.fstat(fd)
        if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > limit:
            raise ValueError("PUBLICATION_METADATA")
        raw = f.read(limit + 1)
        if len(raw) != meta.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return raw


def _directory(index, library_id):
    LibraryId(library_id)
    if index.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory = index.resolve(strict=True) / library_id
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    return directory


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _store(path, raw, *, immutable=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
            if immutable and path.exists():
                if _read(path) != raw:
                    raise ValueError("GENERATION_COLLISION")
            else:
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    _sync(path.parent)


def _switch(directory, digest):
    _store(directory / "current", digest.encode("ascii"))


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("GENERATION_DIGEST_INVALID")
    return value


def _current(directory):
    return _digest(_read(directory / "current", 64).decode("ascii"))


def _open_artifact_fd(root_fd: int, relative_path: str) -> int:
    parts = relative_path.split("/")
    parent_fd = os.dup(root_fd)
    try:
        for component in parts[:-1]:
            child_fd = os.open(
                component,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
                dir_fd=parent_fd,
            )
            os.close(parent_fd)
            parent_fd = child_fd
        return os.open(
            parts[-1],
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
            dir_fd=parent_fd,
        )
    finally:
        os.close(parent_fd)


def _stat_tuple_from_meta(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _stream_fd_sha256(fd: int, max_artifact_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, min(1024 * 1024, max_artifact_bytes + 1 - total))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        if total > max_artifact_bytes:
            raise ValueError("PUBLICATION_METADATA")
        digest.update(block)


def _hash_artifact_once(
    root_fd: int, relative_path: str, max_artifact_bytes: int = 1_000_000_000,
) -> tuple[str, int, tuple[int, int, int, int, int]]:
    fd = _open_artifact_fd(root_fd, relative_path)
    try:
        before = os.fstat(fd)
        invalid_meta = (
            not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1
            or not 0 < before.st_size <= max_artifact_bytes
        )
        if invalid_meta:
            raise ValueError("PUBLICATION_METADATA")
        sha256_hex, total = _stream_fd_sha256(fd, max_artifact_bytes)
        before_stat = _stat_tuple_from_meta(before)
        if before_stat != _stat_tuple_from_meta(os.fstat(fd)) or total != before.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return sha256_hex, total, before_stat
    finally:
        os.close(fd)


def _collect_artifacts_once(index: Path, paths) -> tuple[list[dict[str, Any]], dict[str, tuple[int, int, int, int, int]]]:
    artifacts: list[dict[str, Any]] = []
    artifact_stats: dict[str, tuple[int, int, int, int, int]] = {}
    root_fd = os.open(
        index, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        for kind in _ARTIFACT_KINDS:
            path = getattr(paths, kind)
            rel_path = str(path.relative_to(index))
            sha256_hex, byte_count, stat_tuple = _hash_artifact_once(root_fd, rel_path)
            artifacts.append(dict(
                artifact_id=kind, kind=kind, relative_path=rel_path,
                sha256=sha256_hex, byte_count=byte_count,
            ))
            artifact_stats[kind] = stat_tuple
    finally:
        os.close(root_fd)
    return artifacts, artifact_stats


def _covered_occurrence_ids(identity) -> set[str]:
    return {
        binding["occurrence_id"]
        for window in identity.expected_coverage
        for binding in window["occurrence_bindings"]
    }


def _validate_sealed_members(identity, snapshot) -> list[str]:
    members = {
        m["occurrence_id"]: (m["source_revision_id"], m["source_sha256"])
        for m in identity.declared_inventory
    }
    expected = {e.occurrence_id: (e.source_revision_id, e.sha256) for e in snapshot.entries}
    if set(members) != _covered_occurrence_ids(identity) or members != expected:
        raise ValueError("SEALED_SOURCE_MISMATCH")
    return sorted(members)


def _generation_with_stats(index, snapshot, generation, revision, job_id):
    paths = video_revision_paths(index, generation, revision)
    artifacts, artifact_stats = _collect_artifacts_once(index, paths)
    identity = _identity_from_persisted(paths, generation, revision)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    _validate_seal_payload(paths, identity, json.loads(_read(paths.seal_receipt)))
    included_occurrence_ids = _validate_sealed_members(identity, snapshot)
    exclusions = [dict(occurrence_id=inventory_issue_occurrence_id(snapshot, i), reason_code=i.code)
                  for i in snapshot.issues]
    digest = inventory_snapshot_sha256(snapshot)
    raw = canonical_bytes(dict(
        schema_id="vip.personal-local.library-generation-manifest.v1",
        generation_id=f"{generation}/{revision}/{digest}/{job_id}", library_id=snapshot.library_id,
        inventory_id=snapshot.library_id, inventory_revision_id=digest, inventory_sha256=digest,
        inventory_state="VERIFIED", coverage_state="PARTIAL" if exclusions else "COMPLETE",
        included_occurrence_ids=included_occurrence_ids, excluded_occurrences=exclusions, artifacts=artifacts))
    manifest = validate_library_generation_manifest(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), inventory=snapshot)
    return manifest, identity, artifact_stats


def _generation(index, snapshot, generation, revision, job_id):
    manifest, identity, _artifact_stats = _generation_with_stats(
        index, snapshot, generation, revision, job_id,
    )
    return manifest, identity


def _read_and_parse_record(record_path: Path, library_id: str):
    record_stat = _fstat_tuple(record_path)
    raw = _read(record_path)
    record = json.loads(raw)
    data = record["inventory"]
    if (canonical_bytes(record) != raw or data["library_id"] != library_id
            or set(record) != {"inventory", "generation", "revision", "manifest", "job_id"}
            or set(data) != {"library_id", "entries", "issues"}):
        raise ValueError("GENERATION_RECORD_INVALID")
    snapshot = InventorySnapshot(
        library_id,
        tuple(InventoryEntry(**e) for e in data["entries"]),
        tuple(InventoryIssue(**i) for i in data["issues"]),
    )
    return record_stat, record, snapshot


def _cache_entry_valid(directory: Path, record_path: Path, cached: dict[str, Any], current_stat) -> bool:
    cur_ok = (
        current_stat is None
        or cached["current_stat"] is None
        or current_stat == cached["current_stat"]
    )
    if not cur_ok or _fstat_tuple(record_path) != cached["record_stat"]:
        return False
    return all(
        _fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
        for a in cached["manifest"].artifacts
    )


def _load_with_snapshot(index, library_id, digest=None):
    """Readers pin one pointer value and revalidate without touching source media."""
    directory = _directory(index, library_id)
    current_stat = None
    if digest is None:
        current_stat = _fstat_tuple(directory / "current")
        digest = _current(directory)
    else:
        digest = _digest(digest)
    cache_key = (str(index.resolve()), library_id, digest)
    record_path = directory / digest
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            try:
                if _cache_entry_valid(directory, record_path, cached, current_stat):
                    if current_stat is not None and cached["current_stat"] is None:
                        cached["current_stat"] = current_stat
                    _cache_touch(cache_key)
                    return cached["manifest"], cached["identity"], cached["job_id"], cached["snapshot"]
            except (OSError, ValueError, KeyError):
                pass
            _GENERATION_CACHE.pop(cache_key, None)
    record_stat, record, snapshot = _read_and_parse_record(record_path, library_id)
    manifest, identity, artifact_stats = _generation_with_stats(
        directory.parent, snapshot, record["generation"], record["revision"], record["job_id"],
    )
    if manifest.sha256 != digest or canonical_bytes(record["manifest"]) != manifest.canonical_bytes:
        raise ValueError("GENERATION_MISMATCH")
    _cache_store(
        cache_key,
        {
            "manifest": manifest,
            "identity": identity,
            "job_id": record["job_id"],
            "snapshot": snapshot,
            "current_stat": current_stat,
            "record_stat": record_stat,
            "artifact_stats": artifact_stats,
            "matrix": None,
            "row_norms": None,
        },
    )
    return manifest, identity, record["job_id"], snapshot


def _load(index, library_id, digest=None):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, _snapshot = _load_with_snapshot(index, library_id, digest)
    return manifest, identity, job_id


def reopen(index, library_id, digest=None):
    """Structural verification only. Never derive job state from the pointer."""
    return _load(index, library_id, digest)[0]


def completed_generation_with_inventory(index, library_id, jobs):
    manifest, identity, job_id, snapshot = _load_with_snapshot(index, library_id)
    try:
        job, refs = _job_and_checkpoint_refs(jobs, job_id)
    except KeyError as exc:
        raise ValueError("PUBLICATION_JOB_MISMATCH") from exc
    if job.state != "COMPLETE" or job.library_id != library_id or refs != _references(identity):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    return manifest, identity, snapshot


def completed_generation(index, library_id, jobs):
    manifest, identity, _snapshot = completed_generation_with_inventory(index, library_id, jobs)
    return manifest, identity


def _record_matches_publication(record: dict[str, Any], manifest, identity, job_id: str) -> bool:
    expected = (job_id, identity.video_generation_id, identity.video_revision_id)
    actual = (record["job_id"], record["generation"], record["revision"])
    return actual == expected and canonical_bytes(record["manifest"]) == manifest.canonical_bytes


def _verify_written_record(
    index: Path,
    directory: Path,
    manifest,
    identity,
    job_id: str,
    inventory,
    artifact_stats: dict[str, tuple[int, int, int, int, int]],
):
    library_id = inventory.library_id
    record_stat, record, parsed_snapshot = _read_and_parse_record(
        directory / manifest.sha256, library_id,
    )
    if parsed_snapshot != inventory or not _record_matches_publication(record, manifest, identity, job_id):
        raise ValueError("GENERATION_MISMATCH")
    unchanged = all(
        _fstat_tuple(directory.parent / a.relative_path) == artifact_stats[a.kind]
        for a in manifest.artifacts
    )
    if not unchanged:
        reopen(index, library_id, manifest.sha256)
    return record_stat, parsed_snapshot


def publish(index, root, inventory, jobs, job_id, identity, *, expected_current):
    directory = _directory(index, root.library_id)
    if directory.parent.is_relative_to(root.path.resolve()):
        raise ValueError("PUBLICATION_INSIDE_SOURCE")
    jobs.require_resolved(root.library_id)
    job, refs = _job_and_checkpoint_refs(jobs, job_id)
    if (job.library_id != root.library_id or inventory.library_id != root.library_id
            or job.state != "COMPLETE" or refs != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    generation, revision = identity.video_generation_id, identity.video_revision_id
    manifest, sealed, artifact_stats = _generation_with_stats(
        directory.parent, inventory, generation, revision, job_id,
    )
    if sealed.immutable_manifest_sha256 != identity.immutable_manifest_sha256:
        raise ValueError("PUBLICATION_IDENTITY_MISMATCH")
    directory.mkdir(mode=0o700, exist_ok=True)
    _sync(directory.parent)
    raw = canonical_bytes(dict(inventory=asdict(inventory), job_id=job_id, generation=generation, revision=revision,
                               manifest=json.loads(manifest.canonical_bytes)))
    if len(raw) > 8_000_000:
        raise ValueError("GENERATION_RECORD_TOO_LARGE")
    with WriterLock(directory / ".publisher.lock"):
        _store(directory / manifest.sha256, raw, immutable=True)
        record_stat, parsed_snapshot = _verify_written_record(
            index, directory, manifest, sealed, job_id, inventory, artifact_stats,
        )
        observed = scan_inventory(root, previous=inventory)
        # Relocation hints describe the previous comparison, not file state.
        if (observed.issues != inventory.issues or observed.entries != tuple(
                replace(e, relocation_candidate_for=None) for e in inventory.entries)):
            raise ValueError("PUBLICATION_INVENTORY_CHANGED")
        with jobs.publication_guard(root.library_id):
            try:
                current = _current(directory)
            except FileNotFoundError:
                if (directory / "current").is_symlink():
                    raise ValueError("PUBLICATION_LINK")
                current = None
            if current != expected_current:
                raise ValueError("PUBLICATION_STALE")
            verify_generation_artifacts(directory.parent, manifest)
            _switch(directory, manifest.sha256)
        _cache_store(
            (str(index.resolve()), root.library_id, manifest.sha256),
            {
                "manifest": manifest,
                "identity": sealed,
                "job_id": job_id,
                "snapshot": parsed_snapshot,
                "current_stat": _fstat_tuple(directory / "current"),
                "record_stat": record_stat,
                "artifact_stats": artifact_stats,
                "matrix": None,
                "row_norms": None,
            },
        )
        return manifest


def _validated_row_norms(matrix, *, chunk_rows: int = _VECTOR_CHUNK_ROWS):
    import numpy as np

    rows = matrix.shape[0]
    norms = np.empty(rows, dtype=np.float64)
    for start in range(0, rows, chunk_rows):
        end = min(start + chunk_rows, rows)
        chunk = np.asarray(matrix[start:end], dtype=np.float64)
        if not np.isfinite(chunk).all():
            raise ValueError("LIBRARY_VECTOR_INVALID")
        chunk_norms = np.linalg.norm(chunk, axis=1)
        if not np.isfinite(chunk_norms).all() or np.any(chunk_norms == 0):
            raise ValueError("LIBRARY_VECTOR_INVALID")
        norms[start:end] = chunk_norms
    norms.setflags(write=False)
    return norms


def _valid_cached_matrix(cached: dict[str, Any], vec_path: Path):
    try:
        if _fstat_tuple(vec_path) != cached["artifact_stats"]["vectors"]:
            return None
        if cached.get("row_norms") is None:
            cached["row_norms"] = _validated_row_norms(cached["matrix"])
        return cached["matrix"]
    except (OSError, ValueError, KeyError):
        return None


def _cached_matrix_hit(cache_key: tuple[str, str, str], vec_path: Path):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None or cached.get("matrix") is None:
            return None
        matrix = _valid_cached_matrix(cached, vec_path)
        if matrix is not None:
            _cache_touch(cache_key)
            return matrix
        _GENERATION_CACHE.pop(cache_key, None)
        return None


def _cache_store_matrix(cache_key: tuple[str, str, str], matrix, row_norms) -> None:
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cached["matrix"] = matrix
            cached["row_norms"] = row_norms
            _cache_touch(cache_key)
            _cache_evict_to_limits(protected_key=cache_key)


def _matrix(index, manifest, identity):
    import numpy as np

    artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    vec_path = index.resolve() / artifact.relative_path
    cache_key = (str(index.resolve()), manifest.library_id, manifest.sha256)
    cached_matrix = _cached_matrix_hit(cache_key, vec_path)
    if cached_matrix is not None:
        return cached_matrix
    raw = _read(vec_path, 1_000_000_000)
    if hashlib.sha256(raw).hexdigest() != artifact.sha256:
        raise ValueError("VECTOR_CHANGED")
    matrix = np.frombuffer(raw, dtype="<f4").reshape(len(identity.expected_coverage), -1).copy()
    matrix.setflags(write=False)
    row_norms = _validated_row_norms(matrix)
    _cache_store_matrix(cache_key, matrix, row_norms)
    return matrix


def reusable_windows(index, library_id, jobs, target, prior):
    """Reuse only exact source revisions and windows in the pinned sealed profile."""
    manifest, previous = completed_generation(index, library_id, jobs)
    if manifest.sha256 != prior:
        raise ValueError("PUBLICATION_STALE")
    if (previous.video_space_id, previous.video_policy_id, previous.runtime_identity) != (
            target.video_space_id, target.video_policy_id, target.runtime_identity):
        return {}
    vectors = _matrix(index, manifest, previous)
    prior_rows = {w["window_fingerprint"]: (w, row) for row, w in enumerate(previous.expected_coverage)}
    result = {}
    for item in target.expected_coverage:
        key = item["window_fingerprint"]
        if key not in prior_rows:
            continue
        old, row = prior_rows[key]
        if target.generation["qualification_mode"] == "PERSONAL_LOCAL":
            from .personal_production import validate_identity
            validate_identity(previous)
            validate_identity(target)
            old = dict(old, occurrence_bindings=item["occurrence_bindings"])
        if dict(old, expected_ordinal=item["expected_ordinal"]) == dict(item):
            result[key] = vectors[row]
    return result


def validate_library_query(query, top_k):
    if (type(query) is not str or not query.strip()
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if len(query.encode("utf-8")) > 1024:
        raise ValueError("LIBRARY_QUERY_TOO_LONG")


def _cached_row_norms(index: Path, library_id: str, digest: str, matrix):
    cache_key = (str(index.resolve()), library_id, digest)
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None and cached.get("matrix") is matrix and cached.get("row_norms") is not None:
            return cached["row_norms"]
    return _validated_row_norms(matrix)


def _cosine_scores(matrix, row_norms, query_vec, query_norm, *, chunk_rows: int = _VECTOR_CHUNK_ROWS):
    import numpy as np

    rows = matrix.shape[0]
    scores = np.empty(rows, dtype=np.float64)
    for start in range(0, rows, chunk_rows):
        end = min(start + chunk_rows, rows)
        chunk = np.asarray(matrix[start:end], dtype=np.float64)
        dots = chunk @ query_vec
        scores[start:end] = np.clip(dots / (row_norms[start:end] * query_norm), -1.0, 1.0)
    return scores


def _candidate_rows(scores, top_k: int):
    import numpy as np

    if len(scores) <= top_k:
        return range(len(scores))
    kth_idx = int(np.argpartition(scores, -top_k)[-top_k])
    threshold = float(scores[kth_idx])
    return np.flatnonzero(scores >= threshold)


def _materialize_hits(identity, scores, rows) -> list[dict[str, Any]]:
    inventory_by_occ = {m["occurrence_id"]: m for m in identity.declared_inventory}
    raw_hits = []
    for row_idx in rows:
        row = int(row_idx)
        window = identity.expected_coverage[row]
        score_val = float(scores[row])
        bindings = window["occurrence_bindings"]
        binding_eligible = (len(bindings) == 1)
        for binding in bindings:
            occ_id = binding["occurrence_id"]
            src_rev_id = binding["source_revision_id"]
            inv = inventory_by_occ.get(occ_id, {})
            raw_hits.append({
                "score": score_val,
                "generation_id": identity.video_generation_id,
                "revision_id": identity.video_revision_id,
                "video_space_id": identity.video_space_id,
                "window_fingerprint": window["window_fingerprint"],
                "expected_ordinal": window.get("expected_ordinal", row),
                "vector_row_id": row,
                "stream_index": window["stream_index"],
                "start_pts": window["start_pts"],
                "end_pts_exclusive": window["end_pts_exclusive"],
                "timebase_num": window["timebase_num"],
                "timebase_den": window["timebase_den"],
                "occurrence_id": occ_id,
                "source_revision_id": src_rev_id,
                "relative_path": inv.get("relative_path", ""),
                "source_sha256": inv.get("source_sha256", ""),
                "evidence_class": "MATCHED",
                "binding_eligible": binding_eligible,
            })
    return raw_hits


def search(index, library_id, jobs, client, query, *, top_k):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    import numpy as np

    validate_library_query(query, top_k)
    manifest, identity = completed_generation(index, library_id, jobs)
    if identity.generation["qualification_mode"] == "PERSONAL_LOCAL":
        from .personal_production import production_release
        from .personal_model_client import PersonalModelExecutionClient
        if type(client) is not PersonalModelExecutionClient or client._release != production_release():
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    matrix = _matrix(index, manifest, identity)
    text = np.asarray(client.embed_texts([query], timeout=10), dtype=np.float64)
    query_norm = np.linalg.norm(text)
    if (text.shape != (1, matrix.shape[1]) or not np.isfinite(text).all()
            or not np.isclose(query_norm, 1.0, atol=1e-6)):
        raise ValueError("QUERY_VECTOR_INVALID")
    lengths = _cached_row_norms(index, library_id, manifest.sha256, matrix)
    scores = _cosine_scores(matrix, lengths, text[0], query_norm)
    candidates = _candidate_rows(scores, top_k)
    raw_hits = _materialize_hits(identity, scores, candidates)
    if len(raw_hits) < top_k and len(candidates) < len(scores):
        raw_hits = _materialize_hits(identity, scores, range(len(scores)))
    raw_hits.sort(key=lambda h: (
        -h["score"],
        h["window_fingerprint"],
        h["occurrence_id"],
        h["source_revision_id"],
    ))
    hits = raw_hits[:top_k]
    for rank, h in enumerate(hits, start=1):
        h["rank"] = rank
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    query_id = f"q-{query_sha256[:16]}"
    compatibility_sha256 = hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()
    return dict(
        generation=manifest.sha256,
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        library_id=library_id,
        query_id=query_id,
        query_sha256=query_sha256,
        snapshot_sha256=manifest.sha256,
        compatibility_sha256=compatibility_sha256,
        coverage=manifest.coverage_state,
        excluded=len(manifest.excluded_occurrences),
        hits=hits,
    )


def reuse_current(index, root, inventory, jobs, pending):
    """Reconcile both sides of the existing publication before skipping decoding."""
    from .personal_production import validate_identity
    directory = _directory(index, root.library_id)
    if not os.path.lexists(directory / "current"):
        return False
    with WriterLock(directory / ".publisher.lock"):
        manifest, identity = completed_generation(index, root.library_id, jobs)
        validate_identity(identity)
        if (pending.library_id != root.library_id or inventory.library_id != root.library_id
                or json.loads(manifest.canonical_bytes)["inventory_sha256"] != inventory_snapshot_sha256(inventory)):
            return False
        if scan_inventory(root) != inventory or _current(directory) != manifest.sha256:
            raise ValueError("SOURCE_REVISION_CHANGED")
        jobs.complete_reuse(pending, _references(identity))
        return True
