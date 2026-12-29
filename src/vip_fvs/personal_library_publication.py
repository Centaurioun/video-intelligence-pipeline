"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
from typing import Any

from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import (
    _identity_from_persisted,
    _validate_seal_payload,
    video_revision_paths,
)
from ._personal_library_history import record_publication_history
from ._personal_library_manifest_lookup import resolve_manifest_token
from ._personal_library_manifest_validation import (
    stream_manifest_canonical_digest,
    validate_built_manifest,
)
from ._personal_library_search import (
    MissingSearchPublication as MissingSearchPublication,
    _validate_search_profile as _validate_search_profile,
    execute_search,
    validate_library_query as validate_library_query,
    validate_search_arguments,
)
from ._personal_library_streaming import (
    DEFAULT_MAX_HISTORY_RECORDS,
    DEFAULT_MAX_MANIFEST_BYTES,
    DEFAULT_MAX_RECORD_BYTES,
    PublicationBounds,
    load_verified_matrix,
    parse_publication_bounds,
    read_regular_file,
    stream_file_digest,
    validate_positive_bound,
)
from ._personal_publication_records import (
    _DIGEST_RE as _DIGEST_RE,
    _PUBLICATION_RECORD_V2_SCHEMA,
    load_inventory_from_record,
    load_manifest_from_record,
    parse_canonical_record_json as _parse_canonical_record_json,
    serialize_publication_record,
    validate_digest as _digest,
    validate_v2_record,
    verify_snapshot_compatibility,
)
from .personal_library_generation import (
    inventory_issue_occurrence_id,
    inventory_snapshot_sha256,
    validate_library_generation_manifest,
    verify_generation_artifacts,
)
from .personal_library_indexing import _references
from .personal_library_inventory import (
    InventorySnapshot,
    SOURCE_REVISION_DERIVATION_ID,
    derive_source_revision_id,
    scan_inventory,
)
from .personal_library_registry import LibraryId


_GENERATION_CACHE_LOCK = threading.RLock()
_GENERATION_CACHE: dict[tuple[str, str, str], dict[str, Any]] = {}
_LOAD_CONTEXT = threading.local()


def _fstat_tuple(path: Path) -> tuple[int, int, int, int, int]:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
        raise ValueError("PUBLICATION_METADATA")
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def _read(path: Path, limit: int = DEFAULT_MAX_RECORD_BYTES) -> bytes:
    return read_regular_file(path, limit)


def _default_limits() -> tuple[int, int]:
    return DEFAULT_MAX_RECORD_BYTES, DEFAULT_MAX_MANIFEST_BYTES


def _resolved_bounds_from_kwargs(
    bounds: PublicationBounds | None,
    limit_kwargs: dict[str, Any],
    *,
    caller: str,
    allow_none_record: bool = True,
) -> tuple[PublicationBounds | None, tuple[int, int, int]]:
    resolved = parse_publication_bounds(
        bounds, limit_kwargs, caller=caller, allow_none_record=allow_none_record
    )
    if bounds is None and not limit_kwargs:
        return None, resolved
    return PublicationBounds(*resolved), resolved


def _directory(index: Path, library_id: str) -> Path:
    LibraryId(library_id)
    if index.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory = index.resolve(strict=True) / library_id
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    return directory


def _sync(directory: Path) -> None:
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _store(path: Path, raw: bytes, *, immutable: bool = False) -> None:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
            if immutable and os.path.lexists(path):
                if _read(path, max(DEFAULT_MAX_RECORD_BYTES, len(raw))) != raw:
                    raise ValueError("GENERATION_COLLISION")
            else:
                if path.is_symlink():
                    raise ValueError("PUBLICATION_LINK")
                os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    _sync(path.parent)


def _switch(directory: Path, digest: str) -> None:
    _store(directory / "current", digest.encode("ascii"))


def _current(directory: Path) -> str:
    raw = _read(directory / "current", 4096)
    if len(raw) != 64:
        raise ValueError("GENERATION_DIGEST_INVALID")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("GENERATION_DIGEST_INVALID") from exc
    return _digest(text)


def current_record_token(index: Path, library_id: str) -> str | None:
    """Return the validated 64-hex current record_sha256 token, or None if absent."""
    LibraryId(library_id)
    if index.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if not os.path.lexists(index):
        return None
    directory = _directory(index, library_id)
    if not os.path.lexists(directory):
        return None
    current_path = directory / "current"
    if current_path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    if not os.path.lexists(current_path):
        return None
    return _current(directory)


def _verify_snapshot_compatibility(
    library_id: str,
    snapshot: InventorySnapshot,
    derivation_id: object,
) -> None:
    verify_snapshot_compatibility(
        library_id,
        snapshot,
        derivation_id,
        derive_revision_id=derive_source_revision_id,
    )


def _generation(index: Path, snapshot: InventorySnapshot, generation: str, revision: str, job_id: str,
                *, max_manifest_bytes: int | None = DEFAULT_MAX_MANIFEST_BYTES,
                allow_sidecar_manifest: bool = False):
    paths = video_revision_paths(index, generation, revision)
    artifacts = []
    for kind in ("manifest", "database", "vectors", "finalization_intent", "seal_receipt"):
        path = getattr(paths, kind)
        sha256_hex, byte_count = stream_file_digest(path)
        artifacts.append(dict(
            artifact_id=kind,
            kind=kind,
            relative_path=str(path.relative_to(index)),
            sha256=sha256_hex,
            byte_count=byte_count,
        ))
    identity = _identity_from_persisted(paths, generation, revision)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    _validate_seal_payload(paths, identity, json.loads(_read(paths.seal_receipt)))
    members = {
        m["occurrence_id"]: (m["source_revision_id"], m["source_sha256"])
        for m in identity.declared_inventory
    }
    covered = {b["occurrence_id"] for w in identity.expected_coverage for b in w["occurrence_bindings"]}
    if (set(members) != covered or members != {
            e.occurrence_id: (e.source_revision_id, e.sha256) for e in snapshot.entries}):
        raise ValueError("SEALED_SOURCE_MISMATCH")
    exclusions = [
        dict(occurrence_id=inventory_issue_occurrence_id(snapshot, i), reason_code=i.code)
        for i in snapshot.issues
    ]
    digest = inventory_snapshot_sha256(snapshot)
    manifest_dict = dict(
        schema_id="vip.personal-local.library-generation-manifest.v1",
        generation_id=f"{generation}/{revision}/{digest}/{job_id}",
        library_id=snapshot.library_id,
        inventory_id=snapshot.library_id,
        inventory_revision_id=digest,
        inventory_sha256=digest,
        inventory_state="VERIFIED",
        coverage_state="PARTIAL" if exclusions else "COMPLETE",
        included_occurrence_ids=sorted(members),
        excluded_occurrences=exclusions,
        artifacts=artifacts,
    )
    manifest = validate_built_manifest(
        manifest_dict,
        snapshot,
        (max_manifest_bytes, allow_sidecar_manifest),
        validate_library_generation_manifest,
    )
    verify_generation_artifacts(index, manifest)
    return manifest, identity


class PublicationDigestMismatch(ValueError):
    """A different record format or damaged bytes cannot be admitted."""


def _resolve_load_target(
    directory: Path,
    digest: str | None,
) -> tuple[str, tuple[int, int, int, int, int] | None]:
    if digest is None:
        current_stat = _fstat_tuple(directory / "current")
        return _current(directory), current_stat
    return _digest(digest), None


def _cache_metadata_matches(
    cached: dict[str, Any],
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
) -> bool:
    cur_ok = (
        current_stat is None
        or cached["current_stat"] is None
        or current_stat == cached["current_stat"]
    )
    return bool(
        cur_ok
        and cached.get("schema_id") == _PUBLICATION_RECORD_V2_SCHEMA
        and cached.get("record_token") == token
        and cached.get("manifest_sha256") == cached["manifest"].sha256
    )


def _sidecar_stats_match(cached: dict[str, Any], directory: Path) -> bool:
    for rel_path, expected_stat in cached.get("sidecar_stats", {}).items():
        if _fstat_tuple(directory / rel_path) != expected_stat:
            return False
    return True


def _cache_stats_match(
    cached: dict[str, Any],
    directory: Path,
    token: str,
    limits: tuple[int, int],
) -> bool:
    record_limit, manifest_limit = limits
    rec_stat = _fstat_tuple(directory / token)
    if rec_stat != cached["record_stat"] or rec_stat[2] > record_limit:
        return False
    if not cached.get("manifest_is_sidecar", False) and cached.get("manifest_byte_len", 0) > manifest_limit:
        return False
    if not _sidecar_stats_match(cached, directory):
        return False
    return all(
        _fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
        for a in cached["manifest"].artifacts
    )


def _validate_cached_entry(
    cached: dict[str, Any],
    directory: Path,
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
    limits: tuple[int, int],
) -> bool:
    try:
        return (
            _cache_metadata_matches(cached, token, current_stat)
            and _cache_stats_match(cached, directory, token, limits)
        )
    except (OSError, ValueError, KeyError):
        return False


def _lookup_cached_generation(
    cache_key: tuple[str, str, str],
    directory: Path,
    current_stat: tuple[int, int, int, int, int] | None,
    limits: tuple[int, int],
):
    library_id, token = cache_key[1], cache_key[2]
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None:
            return None
        if not _validate_cached_entry(cached, directory, token, current_stat, limits):
            _GENERATION_CACHE.pop(cache_key, None)
            return None
        try:
            _verify_snapshot_compatibility(
                library_id,
                cached["snapshot"],
                cached.get("source_revision_derivation_id"),
            )
        except ValueError:
            _GENERATION_CACHE.pop(cache_key, None)
            raise
        if current_stat is not None and cached["current_stat"] is None:
            cached["current_stat"] = current_stat
        _LOAD_CONTEXT.last = (cached["manifest"].sha256, token)
        return (
            cached["manifest"],
            cached["identity"],
            cached["job_id"],
            cached["snapshot"],
            token,
        )


def _load_uncached_record(
    directory: Path,
    library_id: str,
    token: str,
    limits: tuple[int, int],
):
    record_limit, manifest_limit = limits
    record_path = directory / token
    record_stat = _fstat_tuple(record_path)
    raw = _read(record_path, record_limit)
    if hashlib.sha256(raw).hexdigest() != token:
        raise PublicationDigestMismatch("GENERATION_DIGEST_MISMATCH")
    record = validate_v2_record(_parse_canonical_record_json(raw))
    snapshot, inv_sidecars = load_inventory_from_record(directory, library_id, record["inventory"])
    _verify_snapshot_compatibility(
        library_id,
        snapshot,
        record["source_revision_derivation_id"],
    )
    manifest_dict, man_sidecars, manifest_is_sidecar = load_manifest_from_record(
        directory, record["manifest"]
    )
    manifest, identity = _generation(
        directory.parent,
        snapshot,
        record["generation"],
        record["revision"],
        record["job_id"],
        max_manifest_bytes=manifest_limit,
        allow_sidecar_manifest=manifest_is_sidecar,
    )
    rec_manifest_sha, rec_manifest_len = stream_manifest_canonical_digest(manifest_dict)
    if record["manifest_sha256"] != manifest.sha256 or rec_manifest_sha != manifest.sha256:
        raise ValueError("GENERATION_MISMATCH")
    artifact_stats = {
        a.kind: _fstat_tuple(directory.parent / a.relative_path)
        for a in manifest.artifacts
    }
    sidecar_stats = {**inv_sidecars, **man_sidecars}
    return (
        manifest,
        identity,
        record["job_id"],
        snapshot,
        record_stat,
        artifact_stats,
        sidecar_stats,
        manifest_is_sidecar,
        rec_manifest_len,
    )


def _store_cached_generation(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    with _GENERATION_CACHE_LOCK:
        _GENERATION_CACHE[cache_key] = entry


def _load_with_snapshot_and_token(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    limits: tuple[int, int] | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    resolved_limits = _default_limits() if limits is None else limits
    directory = _directory(index, library_id)
    token, current_stat = _resolve_load_target(directory, digest)
    cache_key = (str(index.resolve()), library_id, token)
    cached_result = _lookup_cached_generation(cache_key, directory, current_stat, resolved_limits)
    if cached_result is not None:
        return cached_result
    (
        manifest,
        identity,
        job_id,
        snapshot,
        record_stat,
        artifact_stats,
        sidecar_stats,
        manifest_is_sidecar,
        manifest_byte_len,
    ) = _load_uncached_record(directory, library_id, token, resolved_limits)
    _store_cached_generation(cache_key, {
        "record_token": token,
        "schema_id": _PUBLICATION_RECORD_V2_SCHEMA,
        "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
        "manifest_sha256": manifest.sha256,
        "manifest": manifest,
        "identity": identity,
        "job_id": job_id,
        "snapshot": snapshot,
        "current_stat": current_stat,
        "record_stat": record_stat,
        "artifact_stats": artifact_stats,
        "sidecar_stats": sidecar_stats,
        "manifest_is_sidecar": manifest_is_sidecar,
        "manifest_byte_len": manifest_byte_len,
        "matrix": None,
    })
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, job_id, snapshot, token


def _load_with_snapshot(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    limits: tuple[int, int] | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, snapshot, _token = _load_with_snapshot_and_token(
        index, library_id, digest, limits=limits
    )
    return manifest, identity, job_id, snapshot


def _load(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    limits: tuple[int, int] | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, _snapshot = _load_with_snapshot(
        index, library_id, digest, limits=limits
    )
    return manifest, identity, job_id


def reopen(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    """Structural verification only. Never derive job state from the pointer."""
    record_limit, manifest_limit, _ = parse_publication_bounds(
        bounds, limit_kwargs, caller="reopen", allow_none_record=False
    )
    return _load(index, library_id, digest, limits=(record_limit, manifest_limit))[0]


def reopen_by_manifest(
    index: Path,
    library_id: str,
    manifest_sha256: str,
    *,
    max_records: int = DEFAULT_MAX_HISTORY_RECORDS,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    """Explicit supported manifest-digest lookup with SQLite history index and finite bounds."""
    record_limit, manifest_limit, _ = parse_publication_bounds(
        bounds, limit_kwargs, caller="reopen_by_manifest", allow_none_record=False
    )
    history_limit = validate_positive_bound(max_records, "GENERATION_DIRECTORY_BOUND_INVALID")
    manifest_sha256 = _digest(manifest_sha256)
    directory = _directory(index, library_id)
    token = resolve_manifest_token(
        directory, manifest_sha256, (record_limit, history_limit), read_fn=_read
    )
    loaded = _load_with_snapshot(index, library_id, token, limits=(record_limit, manifest_limit))[0]
    if loaded.sha256 != manifest_sha256:
        raise PublicationDigestMismatch("GENERATION_DIGEST_MISMATCH")
    return loaded


def completed_generation_with_inventory(
    index: Path,
    library_id: str,
    jobs,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    record_limit, manifest_limit, _ = parse_publication_bounds(
        bounds, limit_kwargs, caller="completed_generation_with_inventory"
    )
    manifest, identity, job_id, snapshot, token = _load_with_snapshot_and_token(
        index, library_id, limits=(record_limit, manifest_limit)
    )
    try:
        job = jobs.get(job_id)
    except KeyError as exc:
        raise ValueError("PUBLICATION_JOB_MISMATCH") from exc
    if (job.state != "COMPLETE" or job.library_id != library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, snapshot


def completed_generation(
    index: Path,
    library_id: str,
    jobs,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    resolved_bounds, _ = _resolved_bounds_from_kwargs(
        bounds, limit_kwargs, caller="completed_generation"
    )
    if resolved_bounds is None:
        manifest, identity, _snapshot = completed_generation_with_inventory(index, library_id, jobs)
    else:
        manifest, identity, _snapshot = completed_generation_with_inventory(
            index, library_id, jobs, bounds=resolved_bounds
        )
    return manifest, identity


def _completed_generation_for_caller(
    index: Path,
    library_id: str,
    jobs,
    *,
    bounds: PublicationBounds | None = None,
):
    previous = getattr(_LOAD_CONTEXT, "last", None)
    _LOAD_CONTEXT.last = None
    try:
        if bounds is None:
            manifest, identity = completed_generation(index, library_id, jobs)
        else:
            manifest, identity = completed_generation(index, library_id, jobs, bounds=bounds)
        loaded = getattr(_LOAD_CONTEXT, "last", None)
        record_token = (
            loaded[1]
            if loaded is not None and loaded[0] == manifest.sha256
            else None
        )
        return manifest, identity, record_token
    finally:
        _LOAD_CONTEXT.last = previous


def _call_completed_generation(
    index: Path,
    library_id: str,
    jobs,
    bounds: PublicationBounds | None,
):
    if bounds is None:
        return _completed_generation_for_caller(index, library_id, jobs)
    return _completed_generation_for_caller(index, library_id, jobs, bounds=bounds)


def _validate_publish_job(
    library_id: str,
    inventory: InventorySnapshot,
    jobs,
    job_id: str,
    identity,
) -> None:
    jobs.require_resolved(library_id)
    job = jobs.get(job_id)
    if (job.library_id != library_id or inventory.library_id != library_id
            or job.state != "COMPLETE" or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    _verify_snapshot_compatibility(library_id, inventory, SOURCE_REVISION_DERIVATION_ID)


def _verify_inventory_unchanged(root, inventory: InventorySnapshot) -> None:
    observed = scan_inventory(root, previous=inventory)
    # Relocation hints describe the previous comparison, not file state.
    expected_entries = tuple(replace(e, relocation_candidate_for=None) for e in inventory.entries)
    if observed.issues != inventory.issues or observed.entries != expected_entries:
        raise ValueError("PUBLICATION_INVENTORY_CHANGED")


def _read_current_for_publish(directory: Path) -> str | None:
    current_path = directory / "current"
    if current_path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    try:
        return _current(directory)
    except FileNotFoundError:
        if current_path.is_symlink():
            raise ValueError("PUBLICATION_LINK")
        return None


def _switch_published_pointer(
    directory: Path,
    manifest,
    record_sha256: str,
    expected_current,
) -> None:
    if _read_current_for_publish(directory) != expected_current:
        raise ValueError("PUBLICATION_STALE")
    verify_generation_artifacts(directory.parent, manifest)
    _switch(directory, record_sha256)


def publish(
    index: Path,
    root,
    inventory: InventorySnapshot,
    jobs,
    job_id: str,
    identity,
    *,
    expected_current,
    allow_sidecars: bool = False,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    record_limit, manifest_limit, _ = parse_publication_bounds(
        bounds, limit_kwargs, caller="publish", allow_none_record=False
    )
    directory = _directory(index, root.library_id)
    if directory.parent.is_relative_to(root.path.resolve()):
        raise ValueError("PUBLICATION_INSIDE_SOURCE")
    _validate_publish_job(root.library_id, inventory, jobs, job_id, identity)
    manifest, sealed = _generation(
        directory.parent,
        inventory,
        identity.video_generation_id,
        identity.video_revision_id,
        job_id,
        max_manifest_bytes=manifest_limit,
        allow_sidecar_manifest=allow_sidecars,
    )
    if sealed.immutable_manifest_sha256 != identity.immutable_manifest_sha256:
        raise ValueError("PUBLICATION_IDENTITY_MISMATCH")
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory.mkdir(mode=0o700, exist_ok=True)
    _sync(directory.parent)
    raw, record_sha256 = serialize_publication_record(
        directory,
        (inventory, manifest, identity, job_id),
        (record_limit, manifest_limit),
        allow_sidecars=allow_sidecars,
    )
    if len(raw) > record_limit:
        raise ValueError("GENERATION_RECORD_TOO_LARGE")
    with WriterLock(directory / ".publisher.lock"):
        _store(directory / record_sha256, raw, immutable=True)
        reopen(
            index,
            root.library_id,
            record_sha256,
            bounds=PublicationBounds(record_limit, manifest_limit),
        )
        _verify_inventory_unchanged(root, inventory)
        record_publication_history(directory, manifest.sha256, record_sha256)
        with jobs.publication_guard(root.library_id):
            _switch_published_pointer(directory, manifest, record_sha256, expected_current)
        return manifest


def _matrix(index: Path, manifest, identity, *, record_token: str | None = None):
    artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    vec_path = index.resolve() / artifact.relative_path
    token = record_token if record_token is not None else manifest.sha256
    cache_key = (str(index.resolve()), manifest.library_id, token)
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None and cached["matrix"] is not None:
            try:
                if _fstat_tuple(vec_path) == cached["artifact_stats"]["vectors"]:
                    return cached["matrix"]
            except (OSError, ValueError, KeyError):
                pass
    matrix = load_verified_matrix(vec_path, artifact.sha256, len(identity.expected_coverage))
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cached["matrix"] = matrix
    return matrix


def reusable_windows(
    index: Path,
    library_id: str,
    jobs,
    target,
    prior,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    """Reuse only exact source revisions and windows in the pinned sealed profile."""
    resolved_bounds, _ = _resolved_bounds_from_kwargs(
        bounds, limit_kwargs, caller="reusable_windows"
    )
    manifest, previous, record_token = _call_completed_generation(
        index, library_id, jobs, resolved_bounds
    )
    if manifest.sha256 != prior:
        raise ValueError("PUBLICATION_STALE")
    if (previous.video_space_id, previous.video_policy_id, previous.runtime_identity) != (
            target.video_space_id, target.video_policy_id, target.runtime_identity):
        return {}
    vectors = _matrix(index, manifest, previous, record_token=record_token)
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


def _search_generation(
    index,
    library_id,
    jobs,
    *,
    bounds: PublicationBounds | None = None,
):
    try:
        return _call_completed_generation(index, library_id, jobs, bounds)
    except FileNotFoundError as exc:
        raise MissingSearchPublication from exc


def search(
    index: Path,
    library_id: str,
    jobs,
    client,
    query: str,
    *,
    top_k: int,
    mode: str = "MOMENT",
    offset: int = 0,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    validate_search_arguments(query, top_k, mode, offset)
    resolved_bounds, _ = _resolved_bounds_from_kwargs(bounds, limit_kwargs, caller="search")
    manifest, identity, record_token = _search_generation(
        index, library_id, jobs, bounds=resolved_bounds
    )
    _validate_search_profile(identity, client)
    matrix = _matrix(index, manifest, identity, record_token=record_token)
    return execute_search(manifest, identity, matrix, (library_id, client, query, top_k, mode, offset))


def reuse_current(
    index: Path,
    root,
    inventory: InventorySnapshot,
    jobs,
    pending,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
) -> bool:
    """Reconcile both sides of the existing publication before skipping decoding."""
    resolved_bounds, _ = _resolved_bounds_from_kwargs(
        bounds, limit_kwargs, caller="reuse_current"
    )
    directory = _directory(index, root.library_id)
    if not os.path.lexists(directory / "current"):
        return False
    with WriterLock(directory / ".publisher.lock"):
        if not os.path.lexists(directory / "current"):
            return False
        manifest, identity, record_token = _call_completed_generation(
            index, root.library_id, jobs, resolved_bounds
        )
        if identity.generation["qualification_mode"] != "SYNTHETIC":
            from .personal_production import validate_identity
            validate_identity(identity)
        if (pending.library_id != root.library_id or inventory.library_id != root.library_id
                or manifest.inventory_sha256 != inventory_snapshot_sha256(inventory)):
            return False
        expected_token = record_token if record_token is not None else manifest.sha256
        if scan_inventory(root) != inventory or _current(directory) != expected_token:
            raise ValueError("SOURCE_REVISION_CHANGED")
        jobs.complete_reuse(pending, _references(identity))
        return True


@dataclass(frozen=True)
class IndexRefresh:
    expected_current: str | None
    prior_generation: str | None = None
    reused: bool = False


def plan_index_refresh(
    index,
    root,
    inventory,
    jobs,
    pending,
    *,
    bounds: PublicationBounds | None = None,
    **limit_kwargs: Any,
) -> IndexRefresh:
    """Only an explicit indexing job may supersede an unreadable publication.

    Pin the pointer before decoding. A legacy manifest-addressed record cannot
    supply vectors, source bindings or JSON to the new generation. Publication
    still verifies the replacement and compares the pinned pointer under lock.
    """
    resolved_bounds, _ = _resolved_bounds_from_kwargs(
        bounds, limit_kwargs, caller="plan_index_refresh"
    )
    key = root.library_id
    if pending.library_id != key or inventory.library_id != key:
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    expected = current_record_token(index, key)
    if expected is None:
        return IndexRefresh(None)
    return _refresh_existing(index, root, inventory, jobs, pending, expected, bounds=resolved_bounds)


def _refresh_existing(
    index,
    root,
    inventory,
    jobs,
    pending,
    expected: str,
    *,
    bounds: PublicationBounds | None = None,
) -> IndexRefresh:
    key = root.library_id
    try:
        if reuse_current(index, root, inventory, jobs, pending, bounds=bounds):
            return IndexRefresh(expected, reused=True)
        return IndexRefresh(expected, reopen(index, key, expected, bounds=bounds).sha256)
    except PublicationDigestMismatch:
        if current_record_token(index, key) != expected:
            raise ValueError("PUBLICATION_STALE") from None
        return IndexRefresh(expected)
