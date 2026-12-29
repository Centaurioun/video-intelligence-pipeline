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

from gate0.canonical_json import canonical_bytes
from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import (
    _identity_from_persisted,
    _validate_seal_payload,
    video_revision_paths,
)
from ._personal_library_history import (
    lookup_history_tokens,
    record_publication_history,
    unindexed_manifest_candidates,
)
from ._personal_library_manifest_validation import stream_manifest_canonical_digest
from ._personal_library_streaming import (
    DEFAULT_MAX_HISTORY_RECORDS,
    DEFAULT_MAX_MANIFEST_BYTES,
    DEFAULT_MAX_RECORD_BYTES,
    load_verified_matrix,
    ordered_manifest_candidates,
    read_regular_file,
    stream_file_digest,
    validate_positive_bound,
)
from ._personal_publication_records import (
    _DIGEST_RE,
    _PUBLICATION_RECORD_V2_SCHEMA,
    classify_manifest_candidate,
    load_inventory_from_record,
    load_manifest_from_record,
    parse_canonical_record_json as _parse_canonical_record_json,
    serialize_v2_record,
    serialize_v2_sidecar_record,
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


def _effective_manifest_bound(max_record_bytes: int) -> int:
    if max_record_bytes > DEFAULT_MAX_RECORD_BYTES:
        return max_record_bytes
    return DEFAULT_MAX_MANIFEST_BYTES


def _resolve_record_limit(max_record_bytes: int | None, *, allow_none: bool) -> int:
    if max_record_bytes is None and allow_none:
        return DEFAULT_MAX_RECORD_BYTES
    return validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")


def _resolve_manifest_limit(record_limit: int, max_manifest_bytes: int | None) -> int:
    if max_manifest_bytes is None:
        return _effective_manifest_bound(record_limit)
    return validate_positive_bound(max_manifest_bytes, "GENERATION_RECORD_BOUND_INVALID")


def _validate_serving_limits(
    max_record_bytes: int | None,
    max_manifest_bytes: int | None,
    max_history_records: int,
) -> tuple[int, int, int]:
    record_limit = _resolve_record_limit(max_record_bytes, allow_none=True)
    manifest_limit = _resolve_manifest_limit(record_limit, max_manifest_bytes)
    history_limit = validate_positive_bound(max_history_records, "GENERATION_DIRECTORY_BOUND_INVALID")
    return record_limit, manifest_limit, history_limit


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
    manifest_sha, manifest_len = stream_manifest_canonical_digest(manifest_dict)
    if allow_sidecar_manifest and (max_manifest_bytes is None or manifest_len > max_manifest_bytes):
        manifest = validate_library_generation_manifest(
            manifest_dict, expected_sha256=manifest_sha, inventory=snapshot, max_bytes=None
        )
    else:
        if max_manifest_bytes is not None and manifest_len > max_manifest_bytes:
            raise ValueError("LIBRARY_GENERATION_MANIFEST_SIZE_INVALID")
        raw = canonical_bytes(manifest_dict)
        manifest = validate_library_generation_manifest(
            raw, expected_sha256=manifest_sha, inventory=snapshot, max_bytes=max_manifest_bytes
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
    sidecars_ok = all(
        _fstat_tuple(directory / rel_path) == expected_stat
        for rel_path, expected_stat in cached.get("sidecar_stats", {}).items()
    )
    if not sidecars_ok:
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
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    record_limit = _resolve_record_limit(max_record_bytes, allow_none=False)
    manifest_limit = _resolve_manifest_limit(record_limit, max_manifest_bytes)
    limits = (record_limit, manifest_limit)
    directory = _directory(index, library_id)
    token, current_stat = _resolve_load_target(directory, digest)
    cache_key = (str(index.resolve()), library_id, token)
    cached_result = _lookup_cached_generation(cache_key, directory, current_stat, limits)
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
    ) = _load_uncached_record(directory, library_id, token, limits)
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
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, snapshot, _token = _load_with_snapshot_and_token(
        index,
        library_id,
        digest,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
    )
    return manifest, identity, job_id, snapshot


def _load(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, _snapshot = _load_with_snapshot(
        index,
        library_id,
        digest,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
    )
    return manifest, identity, job_id


def reopen(
    index: Path,
    library_id: str,
    digest: str | None = None,
    *,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
):
    """Structural verification only. Never derive job state from the pointer."""
    return _load(
        index,
        library_id,
        digest,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
    )[0]


def _inspect_manifest_candidate(
    directory: Path,
    token: str,
    manifest_sha256: str,
    record_limit: int,
) -> str:
    raw = _read(directory / token, record_limit)
    if hashlib.sha256(raw).hexdigest() != token:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    record = _parse_canonical_record_json(raw)
    return classify_manifest_candidate(record, token, manifest_sha256)


def _scan_manifest_candidates(
    directory: Path,
    candidates: list[str],
    manifest_sha256: str,
    record_limit: int,
) -> tuple[bool, list[str]]:
    v1_matched = False
    v2_matches: list[str] = []
    for token in candidates:
        outcome = _inspect_manifest_candidate(directory, token, manifest_sha256, record_limit)
        if outcome == "V1_MATCH":
            v1_matched = True
        elif outcome == "V2_MATCH":
            v2_matches.append(token)
    return v1_matched, v2_matches


def reopen_by_manifest(
    index: Path,
    library_id: str,
    manifest_sha256: str,
    *,
    max_records: int = DEFAULT_MAX_HISTORY_RECORDS,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
):
    """Explicit supported manifest-digest lookup with SQLite history index and finite bounds."""
    record_limit = _resolve_record_limit(max_record_bytes, allow_none=False)
    manifest_limit = _resolve_manifest_limit(record_limit, max_manifest_bytes)
    history_limit = validate_positive_bound(max_records, "GENERATION_DIRECTORY_BOUND_INVALID")
    manifest_sha256 = _digest(manifest_sha256)
    directory = _directory(index, library_id)
    history = lookup_history_tokens(directory, manifest_sha256)

    if history is None:
        candidates = ordered_manifest_candidates(directory, history_limit, _DIGEST_RE)
        v1_matched, v2_matches = _scan_manifest_candidates(
            directory, candidates, manifest_sha256, record_limit
        )
    else:
        indexed_matches, indexed_tokens = history
        if history_limit < DEFAULT_MAX_HISTORY_RECORDS and len(indexed_tokens) > history_limit:
            raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
        unindexed = unindexed_manifest_candidates(directory, indexed_tokens, history_limit, _DIGEST_RE)
        v1_matched, unindexed_v2 = _scan_manifest_candidates(
            directory, unindexed, manifest_sha256, record_limit
        )
        v2_matches = sorted(set(indexed_matches) | set(unindexed_v2))

    if v1_matched:
        raise ValueError("GENERATION_RECORD_INCOMPATIBLE_V1")
    if len(v2_matches) > 1:
        raise ValueError("GENERATION_AMBIGUOUS")
    if len(v2_matches) == 1:
        loaded = _load_with_snapshot(
            index,
            library_id,
            v2_matches[0],
            max_record_bytes=record_limit,
            max_manifest_bytes=manifest_limit,
        )[0]
        if loaded.sha256 != manifest_sha256:
            raise PublicationDigestMismatch("GENERATION_DIGEST_MISMATCH")
        return loaded
    raise FileNotFoundError(str(directory / manifest_sha256))


def completed_generation_with_inventory(
    index: Path,
    library_id: str,
    jobs,
    *,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    record_limit, manifest_limit, _history_limit = _validate_serving_limits(
        max_record_bytes, max_manifest_bytes, max_history_records
    )
    manifest, identity, job_id, snapshot, token = _load_with_snapshot_and_token(
        index,
        library_id,
        max_record_bytes=record_limit,
        max_manifest_bytes=manifest_limit,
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
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    manifest, identity, _snapshot = completed_generation_with_inventory(
        index,
        library_id,
        jobs,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
        max_history_records=max_history_records,
    )
    return manifest, identity


def _completed_generation_for_caller(
    index: Path,
    library_id: str,
    jobs,
    *,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    previous = getattr(_LOAD_CONTEXT, "last", None)
    _LOAD_CONTEXT.last = None
    try:
        manifest, identity = completed_generation(
            index,
            library_id,
            jobs,
            max_record_bytes=max_record_bytes,
            max_manifest_bytes=max_manifest_bytes,
            max_history_records=max_history_records,
        )
        loaded = getattr(_LOAD_CONTEXT, "last", None)
        record_token = (
            loaded[1]
            if loaded is not None and loaded[0] == manifest.sha256
            else None
        )
        return manifest, identity, record_token
    finally:
        _LOAD_CONTEXT.last = previous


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


def _serialize_publication_record(
    directory: Path,
    payload: tuple[InventorySnapshot, Any, Any, str],
    limits: tuple[int, int],
    *,
    allow_sidecars: bool,
) -> tuple[bytes, str]:
    inventory, manifest, identity, job_id = payload
    record_limit, manifest_limit = limits
    if not allow_sidecars:
        return serialize_v2_record(inventory, manifest, identity, job_id)
    inline_manifest_ok = (
        bool(manifest.canonical_bytes)
        and len(manifest.canonical_bytes) <= min(manifest_limit, DEFAULT_MAX_MANIFEST_BYTES)
    )
    if inline_manifest_ok:
        raw, record_sha256 = serialize_v2_record(inventory, manifest, identity, job_id)
        if len(raw) <= min(record_limit, DEFAULT_MAX_RECORD_BYTES):
            return raw, record_sha256
    return serialize_v2_sidecar_record(directory, inventory, manifest, (identity, job_id))


def publish(
    index: Path,
    root,
    inventory: InventorySnapshot,
    jobs,
    job_id: str,
    identity,
    *,
    expected_current,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    allow_sidecars: bool = False,
):
    record_limit = _resolve_record_limit(max_record_bytes, allow_none=False)
    manifest_limit = _resolve_manifest_limit(record_limit, max_manifest_bytes)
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
    raw, record_sha256 = _serialize_publication_record(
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
            max_record_bytes=record_limit,
            max_manifest_bytes=manifest_limit,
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
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    """Reuse only exact source revisions and windows in the pinned sealed profile."""
    manifest, previous, record_token = _completed_generation_for_caller(
        index,
        library_id,
        jobs,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
        max_history_records=max_history_records,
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


def validate_library_query(query, top_k):
    if (type(query) is not str or not query.strip()
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if len(query.encode("utf-8")) > 1024:
        raise ValueError("LIBRARY_QUERY_TOO_LONG")


def _best_per_video(ranked, limit: int | None = None):
    """Keep the first ranked window for each occurrence and revision."""
    best = {}
    for hit in ranked:
        key = (hit["occurrence_id"], hit["source_revision_id"])
        best.setdefault(key, hit)
        if limit is not None and len(best) == limit:
            break
    return list(best.values())


class MissingSearchPublication(FileNotFoundError):
    """A publication file was absent while loading the generation."""


def _search_generation(
    index,
    library_id,
    jobs,
    *,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    try:
        return _completed_generation_for_caller(
            index,
            library_id,
            jobs,
            max_record_bytes=max_record_bytes,
            max_manifest_bytes=max_manifest_bytes,
            max_history_records=max_history_records,
        )
    except FileNotFoundError as exc:
        raise MissingSearchPublication from exc


def _validate_search_profile(identity, client):
    from ._query_vector_lru import unwrap_query_vector_client

    raw_client = unwrap_query_vector_client(client)
    if identity.generation["qualification_mode"] == "PERSONAL_LOCAL":
        from .personal_production import production_release
        from .personal_model_client import PersonalModelExecutionClient
        if type(raw_client) is not PersonalModelExecutionClient or raw_client._release != production_release():
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    elif getattr(getattr(raw_client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")


def _similarities(matrix, client, query):
    import numpy as np
    from ._query_vector_lru import embed_query_vector, evict_query_vector

    expected_dim = int(matrix.shape[1])
    text = np.asarray(
        embed_query_vector(client, query, timeout=10, expected_dim=expected_dim),
        dtype=np.float64,
    )
    if (text.shape != (1, expected_dim) or not np.isfinite(text).all()
            or not np.isclose(np.linalg.norm(text), 1.0, atol=1e-6)):
        evict_query_vector(client, query)
        raise ValueError("QUERY_VECTOR_INVALID")
    lengths = np.linalg.norm(matrix.astype(np.float64), axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError("LIBRARY_VECTOR_INVALID")
    return np.clip((matrix @ text[0]) / (lengths * np.linalg.norm(text)), -1.0, 1.0)


def _ranked_windows(identity, scores):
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
    return raw_hits


def _select_hits(raw_hits, top_k, mode, *, offset: int = 0):
    ordered = _best_per_video(raw_hits) if mode == "VIDEO" else raw_hits
    total = len(ordered)
    page = ordered[offset:offset + top_k]
    hits = [{**hit, "rank": rank} for rank, hit in enumerate(page, start=offset + 1)]
    return hits, total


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
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
):
    """Rank profile-bound sealed windows using the shared CP04 text client."""

    validate_library_query(query, top_k)
    if type(mode) is not str or mode not in ("MOMENT", "VIDEO"):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if type(offset) is not int or offset < 0:
        raise ValueError("LIBRARY_QUERY_INVALID")
    manifest, identity, record_token = _search_generation(
        index,
        library_id,
        jobs,
        max_record_bytes=max_record_bytes,
        max_manifest_bytes=max_manifest_bytes,
        max_history_records=max_history_records,
    )
    _validate_search_profile(identity, client)
    matrix = _matrix(index, manifest, identity, record_token=record_token)
    scores = _similarities(matrix, client, query)
    hits, total = _select_hits(_ranked_windows(identity, scores), top_k, mode, offset=offset)
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    query_id = f"q-{query_sha256[:16]}"
    compatibility_sha256 = hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()
    return {
        "generation": manifest.sha256,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "library_id": library_id,
        "query_id": query_id,
        "query_sha256": query_sha256,
        "snapshot_sha256": manifest.sha256,
        "compatibility_sha256": compatibility_sha256,
        "coverage": manifest.coverage_state,
        "excluded": len(manifest.excluded_occurrences),
        "total": total,
        "hits": hits,
    }


def reuse_current(
    index: Path,
    root,
    inventory: InventorySnapshot,
    jobs,
    pending,
    *,
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
) -> bool:
    """Reconcile both sides of the existing publication before skipping decoding."""
    _validate_serving_limits(max_record_bytes, max_manifest_bytes, max_history_records)
    directory = _directory(index, root.library_id)
    if not os.path.lexists(directory / "current"):
        return False
    with WriterLock(directory / ".publisher.lock"):
        if not os.path.lexists(directory / "current"):
            return False
        manifest, identity, record_token = _completed_generation_for_caller(
            index,
            root.library_id,
            jobs,
            max_record_bytes=max_record_bytes,
            max_manifest_bytes=max_manifest_bytes,
            max_history_records=max_history_records,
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
    max_record_bytes: int | None = DEFAULT_MAX_RECORD_BYTES,
    max_manifest_bytes: int | None = None,
    max_history_records: int = DEFAULT_MAX_HISTORY_RECORDS,
) -> IndexRefresh:
    """Only an explicit indexing job may supersede an unreadable publication.

    Pin the pointer before decoding. A legacy manifest-addressed record cannot
    supply vectors, source bindings or JSON to the new generation. Publication
    still verifies the replacement and compares the pinned pointer under lock.
    """
    record_limit, manifest_limit, history_limit = _validate_serving_limits(
        max_record_bytes, max_manifest_bytes, max_history_records
    )
    key = root.library_id
    if pending.library_id != key or inventory.library_id != key:
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    expected = current_record_token(index, key)
    if expected is None:
        return IndexRefresh(None)
    return _refresh_existing(
        index,
        root,
        inventory,
        jobs,
        pending,
        expected,
        limits=(record_limit, manifest_limit, history_limit),
    )


def _refresh_existing(
    index,
    root,
    inventory,
    jobs,
    pending,
    expected: str,
    *,
    limits: tuple[int, int, int] = (
        DEFAULT_MAX_RECORD_BYTES,
        DEFAULT_MAX_MANIFEST_BYTES,
        DEFAULT_MAX_HISTORY_RECORDS,
    ),
) -> IndexRefresh:
    record_limit, manifest_limit, history_limit = limits
    key = root.library_id
    try:
        if reuse_current(
            index,
            root,
            inventory,
            jobs,
            pending,
            max_record_bytes=record_limit,
            max_manifest_bytes=manifest_limit,
            max_history_records=history_limit,
        ):
            return IndexRefresh(expected, reused=True)
        return IndexRefresh(
            expected,
            reopen(
                index,
                key,
                expected,
                max_record_bytes=record_limit,
                max_manifest_bytes=manifest_limit,
            ).sha256,
        )
    except PublicationDigestMismatch:
        if current_record_token(index, key) != expected:
            raise ValueError("PUBLICATION_STALE") from None
        return IndexRefresh(expected)
