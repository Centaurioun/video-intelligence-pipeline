"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from collections import OrderedDict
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
_GENERATION_CACHE_MAX_ENTRIES = 4
_GENERATION_CACHE: OrderedDict[tuple[str, str, str], dict[str, Any]] = OrderedDict()
_STREAM_CHUNK_BYTES = 1024 * 1024


def _close_memmap(matrix: Any) -> None:
    mmap_obj = getattr(matrix, "_mmap", None)
    if mmap_obj is not None:
        try:
            mmap_obj.close()
        except (OSError, ValueError):
            pass


def _release_cache_entry(entry: dict[str, Any] | None) -> None:
    if not entry:
        return
    entry["evicted"] = True
    if entry.get("in_use", 0) <= 0:
        matrix = entry.get("matrix")
        entry["matrix"] = None
        _close_memmap(matrix)


def _cache_put(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    with _GENERATION_CACHE_LOCK:
        previous = _GENERATION_CACHE.pop(cache_key, None)
        if previous is not None and previous is not entry:
            _release_cache_entry(previous)
        entry.setdefault("in_use", 0)
        entry.setdefault("evicted", False)
        _GENERATION_CACHE[cache_key] = entry
        _GENERATION_CACHE.move_to_end(cache_key)
        max_entries = max(1, int(_GENERATION_CACHE_MAX_ENTRIES))
        while len(_GENERATION_CACHE) > max_entries:
            _, evicted = _GENERATION_CACHE.popitem(last=False)
            _release_cache_entry(evicted)


def _stat_tuple(meta: os.stat_result) -> tuple[int, int, int, int, int]:
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _stream_fd_sha256(fd: int, limit: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        block = os.read(fd, min(_STREAM_CHUNK_BYTES, limit + 1 - total))
        if not block:
            return digest.hexdigest(), total
        total += len(block)
        if total > limit:
            raise ValueError("PUBLICATION_METADATA")
        digest.update(block)


def _hash_file_streaming(path: Path, limit: int = 1_000_000_000) -> tuple[str, int, tuple[int, int, int, int, int]]:
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("PUBLICATION_METADATA")
        if before.st_size > limit:
            raise ValueError("PUBLICATION_METADATA")
        sha256_hex, total = _stream_fd_sha256(fd, limit)
        before_stat = _stat_tuple(before)
        if before_stat != _stat_tuple(os.fstat(fd)) or total != before.st_size:
            raise ValueError("PUBLICATION_CHANGED")
        return sha256_hex, total, before_stat
    finally:
        os.close(fd)


def _job_and_checkpoint_refs(jobs: Any, job_id: str) -> tuple[Any, dict[str, str]]:
    if hasattr(jobs, "get_with_checkpoint_refs"):
        return jobs.get_with_checkpoint_refs(job_id)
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


def _collect_generation_artifacts(index, paths):
    artifacts = []
    artifact_stats: dict[str, tuple[int, int, int, int, int]] = {}
    for kind in ("manifest", "database", "vectors", "finalization_intent", "seal_receipt"):
        path = getattr(paths, kind)
        sha256_hex, byte_count, fstat_tup = _hash_file_streaming(path, 1_000_000_000)
        artifacts.append(dict(artifact_id=kind, kind=kind, relative_path=str(path.relative_to(index)),
                              sha256=sha256_hex, byte_count=byte_count))
        artifact_stats[kind] = fstat_tup
    return artifacts, artifact_stats


def _generation_with_stats(index, snapshot, generation, revision, job_id):
    paths = video_revision_paths(index, generation, revision)
    artifacts, artifact_stats = _collect_generation_artifacts(index, paths)
    identity = _identity_from_persisted(paths, generation, revision)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    _validate_seal_payload(paths, identity, json.loads(_read(paths.seal_receipt)))
    members = {m["occurrence_id"]: (m["source_revision_id"], m["source_sha256"])
               for m in identity.declared_inventory}
    covered = {b["occurrence_id"] for w in identity.expected_coverage for b in w["occurrence_bindings"]}
    if (set(members) != covered or members != {
            e.occurrence_id: (e.source_revision_id, e.sha256) for e in snapshot.entries}):
        raise ValueError("SEALED_SOURCE_MISMATCH")
    exclusions = [dict(occurrence_id=inventory_issue_occurrence_id(snapshot, i), reason_code=i.code)
                  for i in snapshot.issues]
    digest = inventory_snapshot_sha256(snapshot)
    raw = canonical_bytes(dict(
        schema_id="vip.personal-local.library-generation-manifest.v1",
        generation_id=f"{generation}/{revision}/{digest}/{job_id}", library_id=snapshot.library_id,
        inventory_id=snapshot.library_id, inventory_revision_id=digest, inventory_sha256=digest,
        inventory_state="VERIFIED", coverage_state="PARTIAL" if exclusions else "COMPLETE",
        included_occurrence_ids=sorted(members), excluded_occurrences=exclusions, artifacts=artifacts))
    manifest = validate_library_generation_manifest(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), inventory=snapshot)
    return manifest, identity, artifact_stats


def _generation(index, snapshot, generation, revision, job_id):
    manifest, identity, _artifact_stats = _generation_with_stats(index, snapshot, generation, revision, job_id)
    return manifest, identity


def _load_with_snapshot(index, library_id, digest=None):
    """Readers pin one pointer value and revalidate without touching source media."""
    directory = _directory(index, library_id)
    current_stat = None
    if digest is None:
        current_path = directory / "current"
        current_stat = _fstat_tuple(current_path)
        digest = _current(directory)
    else:
        digest = _digest(digest)
    cache_key = (str(index.resolve()), library_id, digest)
    record_path = directory / digest
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            try:
                cur_ok = (current_stat is None or cached["current_stat"] is None
                          or current_stat == cached["current_stat"])
                rec_ok = _fstat_tuple(record_path) == cached["record_stat"]
                arts_ok = all(
                    _fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
                    for a in cached["manifest"].artifacts
                )
                if cur_ok and rec_ok and arts_ok:
                    _GENERATION_CACHE.move_to_end(cache_key)
                    return cached["manifest"], cached["identity"], cached["job_id"], cached["snapshot"]
            except (OSError, ValueError, KeyError):
                pass
    record_stat = _fstat_tuple(record_path)
    raw = _read(record_path)
    record = json.loads(raw)
    data = record["inventory"]
    if (canonical_bytes(record) != raw or data["library_id"] != library_id
            or set(record) != {"inventory", "generation", "revision", "manifest", "job_id"}
            or set(data) != {"library_id", "entries", "issues"}):
        raise ValueError("GENERATION_RECORD_INVALID")
    snapshot = InventorySnapshot(library_id, tuple(InventoryEntry(**e) for e in data["entries"]),
                                 tuple(InventoryIssue(**i) for i in data["issues"]))
    manifest, identity, artifact_stats = _generation_with_stats(
        directory.parent, snapshot, record["generation"], record["revision"], record["job_id"]
    )
    if manifest.sha256 != digest or canonical_bytes(record["manifest"]) != manifest.canonical_bytes:
        raise ValueError("GENERATION_MISMATCH")
    _cache_put(cache_key, {
        "manifest": manifest,
        "identity": identity,
        "job_id": record["job_id"],
        "snapshot": snapshot,
        "current_stat": current_stat,
        "record_stat": record_stat,
        "artifact_stats": artifact_stats,
        "matrix": None,
        "in_use": 0,
        "evicted": False,
    })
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
    if (job.state != "COMPLETE" or job.library_id != library_id
            or refs != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    return manifest, identity, snapshot


def completed_generation(index, library_id, jobs):
    manifest, identity, _snapshot = completed_generation_with_inventory(index, library_id, jobs)
    return manifest, identity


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
        directory.parent, inventory, generation, revision, job_id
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
        record_path = directory / manifest.sha256
        _store(record_path, raw, immutable=True)
        record_stat = _fstat_tuple(record_path)
        if _read(record_path) != raw:
            raise ValueError("GENERATION_MISMATCH")
        cache_key = (str(index.resolve()), root.library_id, manifest.sha256)
        _cache_put(cache_key, {
            "manifest": manifest,
            "identity": sealed,
            "job_id": job_id,
            "snapshot": inventory,
            "current_stat": None,
            "record_stat": record_stat,
            "artifact_stats": artifact_stats,
            "matrix": None,
            "in_use": 0,
            "evicted": False,
        })
        reopen(index, root.library_id, manifest.sha256)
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
        return manifest


def _cached_matrix_if_fresh(cache_key, vec_path):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None or cached.get("matrix") is None:
            return None
        try:
            if _fstat_tuple(vec_path) == cached["artifact_stats"]["vectors"]:
                _GENERATION_CACHE.move_to_end(cache_key)
                return cached["matrix"]
        except (OSError, ValueError, KeyError):
            return None
    return None


def _open_verified_memmap(vec_path, byte_count, row_count, pre_stat):
    import numpy as np

    if row_count == 0:
        if byte_count != 0:
            raise ValueError("VECTOR_CHANGED")
        matrix = np.empty((0, 0), dtype="<f4")
        matrix.setflags(write=False)
        return matrix
    if byte_count <= 0 or byte_count % (4 * row_count) != 0:
        raise ValueError("VECTOR_CHANGED")
    dim = byte_count // (4 * row_count)
    matrix = np.memmap(vec_path, dtype="<f4", mode="r", shape=(row_count, dim))
    if _fstat_tuple(vec_path) != pre_stat:
        _close_memmap(matrix)
        raise ValueError("VECTOR_CHANGED")
    return matrix


def _store_cached_matrix(cache_key, matrix, pre_stat):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None:
            return
        old_matrix = cached.get("matrix")
        if old_matrix is not None and old_matrix is not matrix:
            _close_memmap(old_matrix)
        cached["matrix"] = matrix
        if isinstance(cached.get("artifact_stats"), dict):
            cached["artifact_stats"]["vectors"] = pre_stat
        _GENERATION_CACHE.move_to_end(cache_key)


def _matrix(index, manifest, identity):
    artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    vec_path = index.resolve() / artifact.relative_path
    cache_key = (str(index.resolve()), manifest.library_id, manifest.sha256)
    cached_matrix = _cached_matrix_if_fresh(cache_key, vec_path)
    if cached_matrix is not None:
        return cached_matrix
    try:
        sha256_hex, byte_count, pre_stat = _hash_file_streaming(vec_path, 1_000_000_000)
    except ValueError as exc:
        if str(exc) == "PUBLICATION_CHANGED":
            raise ValueError("VECTOR_CHANGED") from exc
        raise
    if sha256_hex != artifact.sha256:
        raise ValueError("VECTOR_CHANGED")
    matrix = _open_verified_memmap(vec_path, byte_count, len(identity.expected_coverage), pre_stat)
    _store_cached_matrix(cache_key, matrix, pre_stat)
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
            row_vec = vectors[row]
            result[key] = row_vec.copy() if hasattr(row_vec, "copy") else row_vec
    return result


def validate_library_query(query, top_k):
    if (type(query) is not str or not query.strip()
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if len(query.encode("utf-8")) > 1024:
        raise ValueError("LIBRARY_QUERY_TOO_LONG")


def compatibility_digest(identity) -> str:
    """Compute canonical compatibility SHA-256 over space, policy, and runtime identity."""
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


_SCORE_ERROR_MAP = {
    "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID": "QUERY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID": "LIBRARY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_SCORE_NONFINITE": "LIBRARY_VECTOR_INVALID",
    "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE": "LIBRARY_CLIENT_PROFILE_MISMATCH",
}


def _binding_from_space(runtime_identity, video_space_id, space):
    from .video_retrieval import video_space_binding_from_space

    try:
        return video_space_binding_from_space(
            runtime_identity, space, video_space_id=video_space_id,
        )
    except ValueError as exc:
        if str(exc) == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE":
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH") from exc
        raise


def _production_space_binding():
    from .personal_production import production_profile
    from .video_retrieval import video_space_binding_from_space

    space, _policy, runtime_identity = production_profile()
    return video_space_binding_from_space(runtime_identity, space)


def _synthetic_client_binding(client):
    from .video_retrieval import VideoSpaceBinding

    explicit = getattr(client, "video_space_binding", None)
    if isinstance(explicit, VideoSpaceBinding):
        return explicit
    video_space_id = getattr(client, "video_space_id", None)
    if video_space_id is None:
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    return _binding_from_space(
        getattr(client, "runtime_identity", None),
        video_space_id,
        getattr(client, "space", None),
    )


def _require_production_client(client):
    from .personal_production import production_release
    from .personal_model_client import PersonalModelExecutionClient

    if type(client) is not PersonalModelExecutionClient:
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    if client._release != production_release():
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    return _production_space_binding()


def _resolve_search_binding(identity, client):
    generation = getattr(identity, "generation", None)
    mode = getattr(generation, "get", lambda _k: None)("qualification_mode")
    if mode == "PERSONAL_LOCAL":
        return _require_production_client(client)
    if getattr(getattr(client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    if mode != "SYNTHETIC":
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    return _synthetic_client_binding(client)


def _validate_search_compatibility(identity, binding):
    from .video_retrieval import validate_video_space_compatibility

    try:
        validate_video_space_compatibility(
            getattr(identity, "runtime_identity", None),
            getattr(identity, "video_space_id", None),
            getattr(identity, "space", None),
            binding,
        )
    except ValueError as exc:
        if str(exc) == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE":
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH") from exc
        raise


def _pin_cached_matrix(cache_key, matrix):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None and cached.get("matrix") is matrix:
            cached["in_use"] = cached.get("in_use", 0) + 1
            return cached
    return None


def _unpin_cached_matrix(pinned_entry):
    if pinned_entry is None:
        return
    with _GENERATION_CACHE_LOCK:
        pinned_entry["in_use"] = max(0, pinned_entry.get("in_use", 1) - 1)
        if pinned_entry.get("evicted") and pinned_entry["in_use"] == 0:
            evicted_matrix = pinned_entry.get("matrix")
            pinned_entry["matrix"] = None
            _close_memmap(evicted_matrix)


def _parse_query_vector(query_batch, dimension):
    import numpy as np

    try:
        text = np.asarray(query_batch, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("QUERY_VECTOR_INVALID") from exc
    if text.shape != (1, dimension):
        raise ValueError("QUERY_VECTOR_INVALID")
    return text[0]


def _score_search_vectors(query_batch, matrix, binding):
    import numpy as np
    from .video_retrieval import score_video_window_vectors

    query_vec = _parse_query_vector(query_batch, binding.dimension)
    try:
        scored = score_video_window_vectors(query_vec, matrix, binding)
    except ValueError as exc:
        translated = _SCORE_ERROR_MAP.get(str(exc))
        if translated is not None:
            raise ValueError(translated) from exc
        raise
    scores = np.fromiter((score for score, _ordinal in scored), dtype=np.float64, count=len(scored))
    return np.clip(scores, -1.0, 1.0)


def _select_candidate_rows(scores, expected_coverage, top_k):
    import numpy as np

    n_rows = len(scores)
    if n_rows <= top_k:
        return range(n_rows)
    kth_idx = np.argpartition(-scores, top_k - 1)[top_k - 1]
    threshold = scores[kth_idx]
    candidate_rows = np.flatnonzero(scores >= threshold).tolist()
    candidate_bindings = sum(len(expected_coverage[r]["occurrence_bindings"]) for r in candidate_rows)
    if candidate_bindings < top_k:
        return range(n_rows)
    return candidate_rows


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


def _resolve_hit_inventory_fields(inventory_by_key, snapshot_by_key, occ_id, src_rev_id):
    key = (occ_id, src_rev_id)
    inv = inventory_by_key.get(key, {})
    entry = snapshot_by_key.get(key)
    relative_path = (entry.relative_path or "") if entry is not None else ""
    entry_sha256 = (entry.sha256 or "") if entry is not None else ""
    source_sha256 = inv.get("source_sha256") or entry_sha256
    return relative_path, source_sha256


def _build_search_hit(identity, window, row, score_val, binding, inventory_by_key, snapshot_by_key):
    occ_id = binding["occurrence_id"]
    src_rev_id = binding["source_revision_id"]
    relative_path, source_sha256 = _resolve_hit_inventory_fields(
        inventory_by_key, snapshot_by_key, occ_id, src_rev_id
    )
    return {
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
        "relative_path": relative_path,
        "source_sha256": source_sha256,
        "evidence_class": "MATCHED",
        "binding_eligible": False,
    }


def _materialize_search_hits(identity, snapshot, scores, candidate_rows, top_k):
    inventory_by_key, snapshot_by_key = _build_inventory_lookups(identity, snapshot)
    raw_hits = []
    for row in candidate_rows:
        window = identity.expected_coverage[row]
        score_val = float(scores[row])
        for binding in window["occurrence_bindings"]:
            raw_hits.append(_build_search_hit(
                identity, window, row, score_val, binding, inventory_by_key, snapshot_by_key
            ))
    raw_hits.sort(key=lambda h: (
        -h["score"],
        h["window_fingerprint"],
        h["occurrence_id"],
        h["source_revision_id"],
    ))
    hits = raw_hits[:top_k]
    for rank, h in enumerate(hits, start=1):
        h["rank"] = rank
    return hits


def search(index, library_id, jobs, client, query, *, top_k):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    validate_library_query(query, top_k)
    manifest, identity, snapshot = completed_generation_with_inventory(index, library_id, jobs)
    binding = _resolve_search_binding(identity, client)
    _validate_search_compatibility(identity, binding)
    matrix = _matrix(index, manifest, identity)
    cache_key = (str(index.resolve()), library_id, manifest.sha256)
    pinned_entry = _pin_cached_matrix(cache_key, matrix)
    try:
        scores = _score_search_vectors(client.embed_texts([query], timeout=10), matrix, binding)
    finally:
        _unpin_cached_matrix(pinned_entry)
    candidate_rows = _select_candidate_rows(scores, identity.expected_coverage, top_k)
    hits = _materialize_search_hits(identity, snapshot, scores, candidate_rows, top_k)
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    query_id = f"q-{query_sha256[:16]}"
    compatibility_sha256 = compatibility_digest(identity)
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
