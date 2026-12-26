"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import threading
from typing import Any

from persistent_local_index.storage import WriterLock
from gate0.canonical_json import canonical_bytes
from persistent_local_index.video_persistence import (
    _identity_from_persisted, _validate_seal_payload, video_revision_paths,
)
from ._publication_cache import (
    cache_entry_valid as _cache_entry_valid, cache_prune_superseded as _cache_prune_superseded,
    cache_touch as _cache_touch_map, entry_matrix_bytes as _entry_matrix_bytes,
    evict_to_limits as _evict_to_limits,
)
from ._publication_io import (
    ARTIFACT_KINDS as _ARTIFACT_KINDS, collect_artifacts_once as _collect_artifacts_with_hash,
    directory_for as _directory, fstat_tuple as _fstat_tuple,
    hash_artifact_once as _hash_artifact_once, read_bounded as _read, read_current as _current,
    store_atomic as _store, switch_current as _switch, sync_dir as _sync, validate_digest as _digest,
)
from ._publication_vectors import (
    VECTOR_CHUNK_ROWS as _VECTOR_CHUNK_ROWS, build_search_response as _build_search_response,
    cached_matrix_hit as _cached_matrix_hit_map, cached_row_norms as _cached_row_norms_map,
    candidate_rows as _candidate_rows, compatibility_digest, cosine_scores as _cosine_scores,
    materialize_hits as _materialize_hits, rank_hits as _rank_hits,
    validated_row_norms as _validated_row_norms,
)
from .personal_library_generation import (
    inventory_issue_occurrence_id, inventory_snapshot_sha256,
    validate_library_generation_manifest, verify_generation_artifacts,
)
from .personal_library_indexing import _references
from .personal_library_inventory import InventoryEntry, InventoryIssue, InventorySnapshot, scan_inventory


_GENERATION_CACHE_LOCK = threading.RLock()
_GENERATION_CACHE: dict[tuple[str, str, str], dict[str, Any]] = {}
_GENERATION_CACHE_MAX_ENTRIES = 16
_GENERATION_CACHE_MAX_MATRIX_BYTES = 256 * 1024 * 1024


def _cache_touch(cache_key: tuple[str, str, str]) -> None:
    _cache_touch_map(_GENERATION_CACHE, cache_key)


def _cache_evict_to_limits(protected_key: tuple[str, str, str] | None = None) -> None:
    _evict_to_limits(
        _GENERATION_CACHE,
        _GENERATION_CACHE_MAX_ENTRIES,
        _GENERATION_CACHE_MAX_MATRIX_BYTES,
        protected_key,
    )


def _cache_store(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    with _GENERATION_CACHE_LOCK:
        _cache_prune_superseded(_GENERATION_CACHE, cache_key[0], cache_key[1], cache_key[2])
        _GENERATION_CACHE.pop(cache_key, None)
        _GENERATION_CACHE[cache_key] = entry
        _cache_evict_to_limits(protected_key=cache_key)


def _job_and_checkpoint_refs(jobs, job_id: str):
    getter = getattr(jobs, "get_with_checkpoint_refs", None)
    if callable(getter):
        return getter(job_id)
    return jobs.get(job_id), jobs.checkpoint_refs(job_id)


def _collect_artifacts_once(index: Path, paths):
    return _collect_artifacts_with_hash(index, paths, hash_fn=_hash_artifact_once)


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
    cached_matrix = _cached_matrix_hit_map(_GENERATION_CACHE, _GENERATION_CACHE_LOCK, cache_key, vec_path)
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
    cache_key = (str(index.resolve()), library_id, manifest.sha256)
    lengths = _cached_row_norms_map(_GENERATION_CACHE, _GENERATION_CACHE_LOCK, cache_key, matrix)
    scores = _cosine_scores(matrix, lengths, text[0], query_norm)
    response = _build_search_response(manifest, identity, library_id, query)
    response["hits"] = _rank_hits(identity, scores, top_k)
    return response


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
