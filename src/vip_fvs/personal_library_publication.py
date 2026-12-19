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


def _load(index, library_id, digest=None):
    """Readers pin one pointer value and revalidate without touching source media."""
    directory = _directory(index, library_id)
    digest = _current(directory) if digest is None else _digest(digest)
    raw = _read(directory / digest)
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
    return manifest, identity, record["job_id"]


def reopen(index, library_id, digest=None):
    """Structural verification only. Never derive job state from the pointer."""
    return _load(index, library_id, digest)[0]


def completed_generation(index, library_id, jobs):
    manifest, identity, job_id = _load(index, library_id)
    try:
        job = jobs.get(job_id)
    except KeyError as exc:
        raise ValueError("PUBLICATION_JOB_MISMATCH") from exc
    if (job.state != "COMPLETE" or job.library_id != library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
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
    raw = _read(index.resolve() / artifact.relative_path, 1_000_000_000)
    if hashlib.sha256(raw).hexdigest() != artifact.sha256:
        raise ValueError("VECTOR_CHANGED")
    return np.frombuffer(raw, dtype="<f4").reshape(len(identity.expected_coverage), -1)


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


def search(index, library_id, jobs, client, query, *, top_k):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    import numpy as np

    if (type(query) is not str or not query.strip() or len(query.encode()) > 4096
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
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
    if (text.shape != (1, matrix.shape[1]) or not np.isfinite(text).all()
            or not np.isclose(np.linalg.norm(text), 1, atol=1e-4)):
        raise ValueError("QUERY_VECTOR_INVALID")
    lengths = np.linalg.norm(matrix.astype(np.float64), axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError("LIBRARY_VECTOR_INVALID")
    scores = np.clip((matrix @ text[0]) / (lengths * np.linalg.norm(text)), -1.0, 1.0)
    hits = []
    for row in np.argsort(-scores, kind="stable"):
        window = identity.expected_coverage[row]
        timing = {k: window[k] for k in ("stream_index", "start_pts", "end_pts_exclusive",
                                          "timebase_num", "timebase_den", "window_fingerprint")}
        for binding in window["occurrence_bindings"]:
            hits.append(dict(timing, score=float(scores[row]), occurrence_id=binding["occurrence_id"],
                             source_revision_id=binding["source_revision_id"]))
        if len(hits) >= top_k:
            break
    return dict(generation=manifest.sha256, coverage=manifest.coverage_state,
                excluded=len(manifest.excluded_occurrences), hits=hits[:top_k])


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
