"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from collections.abc import Mapping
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
    _VIDEO_SPACE_DOMAIN, _domain_sha, _identity_from_persisted,
    _validate_seal_payload, canonical_json_bytes, video_revision_paths,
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
_UNIT_NORM_TOLERANCE = 1e-6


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


def _generation(index, snapshot, generation, revision, job_id):
    paths = video_revision_paths(index, generation, revision)
    artifacts = []
    for kind in ("manifest", "database", "vectors", "finalization_intent", "seal_receipt"):
        path = getattr(paths, kind)
        raw = _read(path, 1_000_000_000)
        artifacts.append(dict(artifact_id=kind, kind=kind, relative_path=str(path.relative_to(index)),
                              sha256=hashlib.sha256(raw).hexdigest(), byte_count=len(raw)))
        del raw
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
    verify_generation_artifacts(index, manifest)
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
    manifest, identity = _generation(directory.parent, snapshot, record["generation"],
                                     record["revision"], record["job_id"])
    if manifest.sha256 != digest or canonical_bytes(record["manifest"]) != manifest.canonical_bytes:
        raise ValueError("GENERATION_MISMATCH")
    artifact_stats = {
        a.kind: _fstat_tuple(directory.parent / a.relative_path)
        for a in manifest.artifacts
    }
    with _GENERATION_CACHE_LOCK:
        _GENERATION_CACHE[cache_key] = {
            "manifest": manifest,
            "identity": identity,
            "job_id": record["job_id"],
            "snapshot": snapshot,
            "current_stat": current_stat,
            "record_stat": record_stat,
            "artifact_stats": artifact_stats,
            "matrix": None,
        }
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
        job = jobs.get(job_id)
    except KeyError as exc:
        raise ValueError("PUBLICATION_JOB_MISMATCH") from exc
    if (job.state != "COMPLETE" or job.library_id != library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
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
    job = jobs.get(job_id)
    if (job.library_id != root.library_id or inventory.library_id != root.library_id
            or job.state != "COMPLETE" or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    generation, revision = identity.video_generation_id, identity.video_revision_id
    manifest, sealed = _generation(directory.parent, inventory, generation, revision, job_id)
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


def _matrix(index, manifest, identity):
    import numpy as np

    artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    vec_path = index.resolve() / artifact.relative_path
    cache_key = (str(index.resolve()), manifest.library_id, manifest.sha256)
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None and cached["matrix"] is not None:
            try:
                if _fstat_tuple(vec_path) == cached["artifact_stats"]["vectors"]:
                    return cached["matrix"]
            except (OSError, ValueError, KeyError):
                pass
    raw = _read(vec_path, 1_000_000_000)
    if hashlib.sha256(raw).hexdigest() != artifact.sha256:
        raise ValueError("VECTOR_CHANGED")
    matrix = np.frombuffer(raw, dtype="<f4").reshape(len(identity.expected_coverage), -1).copy()
    matrix.setflags(write=False)
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cached["matrix"] = matrix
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


def compatibility_digest(identity) -> str:
    """Compute canonical compatibility SHA-256 over space, policy, and runtime identity."""
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


def _non_empty_str(value) -> bool:
    return type(value) is str and bool(value)


def _has_unit_norm_tolerance(space, *, allow_none: bool = False) -> bool:
    if space is None:
        return allow_none
    if not isinstance(space, Mapping):
        return False
    tol = space.get("normalization_tolerance")
    return type(tol) in (int, float) and tol == _UNIT_NORM_TOLERANCE


def _validate_personal_local_compatibility(identity, client) -> None:
    from .personal_production import production_profile, production_release
    from .personal_model_client import PersonalModelExecutionClient

    if type(client) is not PersonalModelExecutionClient or client._release != production_release():
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    expected_space, _expected_policy, expected_runtime = production_profile()
    expected_space_id = _domain_sha(_VIDEO_SPACE_DOMAIN, canonical_json_bytes(expected_space))
    index_checks = (
        identity.runtime_identity,
        identity.video_space_id,
        _has_unit_norm_tolerance(getattr(identity, "space", None)),
    )
    if index_checks != (expected_runtime, expected_space_id, True):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")


def _validate_synthetic_compatibility(identity, client) -> None:
    production_images = bool(getattr(getattr(client, "_release", None), "production_images", False))
    runtime_id = getattr(identity, "runtime_identity", None)
    space_id = getattr(identity, "video_space_id", None)
    index_checks = (
        production_images,
        _non_empty_str(runtime_id),
        _non_empty_str(space_id),
        _has_unit_norm_tolerance(getattr(identity, "space", None), allow_none=True),
    )
    if index_checks != (False, True, True, True):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    client_ids = (getattr(client, "runtime_identity", None), getattr(client, "video_space_id", None))
    if client_ids != (runtime_id, space_id):
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")


def _validate_search_compatibility(identity, client) -> None:
    generation = getattr(identity, "generation", None)
    mode = generation.get("qualification_mode") if isinstance(generation, Mapping) else None
    if mode == "PERSONAL_LOCAL":
        _validate_personal_local_compatibility(identity, client)
    elif mode == "SYNTHETIC":
        _validate_synthetic_compatibility(identity, client)
    else:
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")


def _validated_matrix64(matrix, expected_rows: int):
    import numpy as np

    if matrix.ndim != 2:
        raise ValueError("LIBRARY_VECTOR_INVALID")
    rows, cols = matrix.shape
    if (rows, rows > 0, cols > 0, bool(np.isfinite(matrix).all())) != (expected_rows, True, True, True):
        raise ValueError("LIBRARY_VECTOR_INVALID")
    matrix64 = matrix.astype(np.float64)
    lengths = np.linalg.norm(matrix64, axis=1)
    if not bool(np.all(np.abs(lengths - 1.0) <= _UNIT_NORM_TOLERANCE)):
        raise ValueError("LIBRARY_VECTOR_INVALID")
    return matrix64


def _validated_query64(raw_query, dimension: int):
    import numpy as np

    text = np.asarray(raw_query, dtype=np.float64)
    if (text.shape, bool(np.isfinite(text).all())) != ((1, dimension), True):
        raise ValueError("QUERY_VECTOR_INVALID")
    query_norm = float(np.linalg.norm(text[0]))
    if not (abs(query_norm - 1.0) <= _UNIT_NORM_TOLERANCE):
        raise ValueError("QUERY_VECTOR_INVALID")
    return text[0]


def _score_search_vectors(matrix64, query64):
    import numpy as np

    raw_scores = matrix64 @ query64
    if not np.isfinite(raw_scores).all():
        raise ValueError("LIBRARY_VECTOR_INVALID")
    return np.clip(raw_scores, -1.0, 1.0)


def search(index, library_id, jobs, client, query, *, top_k):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    validate_library_query(query, top_k)
    manifest, identity = completed_generation(index, library_id, jobs)
    _validate_search_compatibility(identity, client)
    matrix = _matrix(index, manifest, identity)
    matrix64 = _validated_matrix64(matrix, len(identity.expected_coverage))
    query64 = _validated_query64(client.embed_texts([query], timeout=10), matrix64.shape[1])
    scores = _score_search_vectors(matrix64, query64)
    inventory_by_occ = {m["occurrence_id"]: m for m in identity.declared_inventory}
    raw_hits = []
    for row in range(len(scores)):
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
