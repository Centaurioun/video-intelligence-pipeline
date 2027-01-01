"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import tempfile
import threading
from typing import Any

from gate0.canonical_json import canonical_bytes
from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import (
    _VIDEO_MANIFEST_DOMAIN,
    _domain_sha,
    _identity_from_persisted,
    _require_seal_digests,
    _validate_seal_payload,
    video_revision_paths,
)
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
    parse_canonical_record_json as _parse_canonical_record_json,
    serialize_v2_record,
    validate_digest as _digest,
    validate_inventory_payload as _validate_inventory_payload,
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


def _precheck_seal(paths, artifacts):
    """Reject changed bytes before interpreting the database or manifest fields."""
    seal = json.loads(_read(paths.seal_receipt))
    if type(seal) is not dict:
        raise ValueError("VIDEO_SEAL_RECEIPT_FIELDS_INVALID")
    _require_seal_digests(seal)
    digests = {artifact["kind"]: artifact["sha256"] for artifact in artifacts}
    if (digests["database"] != seal["sqlite_file_sha256"]
            or digests["vectors"] != seal["vector_file_sha256"]):
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")
    manifest_payload = _read(paths.manifest)
    if _domain_sha(_VIDEO_MANIFEST_DOMAIN, manifest_payload) != seal.get("immutable_manifest_sha256"):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    return seal, manifest_payload


def _generation(index: Path, snapshot: InventorySnapshot, generation: str, revision: str, job_id: str,
                *, max_manifest_bytes: int = DEFAULT_MAX_MANIFEST_BYTES,
                expected_manifest: dict[str, Any] | None = None):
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
    if expected_manifest is not None and expected_manifest.get("artifacts") != artifacts:
        raise ValueError("GENERATION_MISMATCH")
    seal, manifest_payload = _precheck_seal(paths, artifacts)
    identity = _identity_from_persisted(paths, generation, revision, manifest_payload=manifest_payload)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    _validate_seal_payload(paths, identity, seal)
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
    raw = canonical_bytes(dict(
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
    ))
    manifest = validate_library_generation_manifest(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), inventory=snapshot, max_bytes=max_manifest_bytes
    )
    verify_generation_artifacts(index, manifest)
    return manifest, identity


class PublicationVerificationError(ValueError):
    """A local publication could not be read or verified for search."""


class PublicationDigestMismatch(PublicationVerificationError):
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
    record_limit: int,
) -> bool:
    rec_stat = _fstat_tuple(directory / token)
    if rec_stat != cached["record_stat"] or rec_stat[2] > record_limit:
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
    record_limit: int,
) -> bool:
    try:
        return (
            _cache_metadata_matches(cached, token, current_stat)
            and _cache_stats_match(cached, directory, token, record_limit)
        )
    except (OSError, ValueError, KeyError):
        return False


def _lookup_cached_generation(
    cache_key: tuple[str, str, str],
    directory: Path,
    current_stat: tuple[int, int, int, int, int] | None,
    record_limit: int,
):
    library_id, token = cache_key[1], cache_key[2]
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None:
            return None
        if not _validate_cached_entry(cached, directory, token, current_stat, record_limit):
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
    record_limit: int,
):
    record_path = directory / token
    record_stat = _fstat_tuple(record_path)
    raw = _read(record_path, record_limit)
    if hashlib.sha256(raw).hexdigest() != token:
        raise PublicationDigestMismatch("GENERATION_DIGEST_MISMATCH")
    record = validate_v2_record(_parse_canonical_record_json(raw))
    snapshot = _validate_inventory_payload(library_id, record["inventory"])
    _verify_snapshot_compatibility(
        library_id,
        snapshot,
        record["source_revision_derivation_id"],
    )
    manifest, identity = _generation(
        directory.parent,
        snapshot,
        record["generation"],
        record["revision"],
        record["job_id"],
        max_manifest_bytes=_effective_manifest_bound(record_limit),
        expected_manifest=record["manifest"],
    )
    if (record["manifest_sha256"] != manifest.sha256
            or canonical_bytes(record["manifest"]) != manifest.canonical_bytes):
        raise ValueError("GENERATION_MISMATCH")
    artifact_stats = {
        a.kind: _fstat_tuple(directory.parent / a.relative_path)
        for a in manifest.artifacts
    }
    return manifest, identity, record["job_id"], snapshot, record_stat, artifact_stats


def _store_cached_generation(cache_key: tuple[str, str, str], entry: dict[str, Any]) -> None:
    with _GENERATION_CACHE_LOCK:
        _GENERATION_CACHE[cache_key] = entry


def _load_with_snapshot_and_token(index: Path, library_id: str, digest: str | None = None,
                                  *, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    """Readers pin one pointer value and revalidate without touching source media."""
    record_limit = validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")
    directory = _directory(index, library_id)
    token, current_stat = _resolve_load_target(directory, digest)
    cache_key = (str(index.resolve()), library_id, token)
    cached_result = _lookup_cached_generation(cache_key, directory, current_stat, record_limit)
    if cached_result is not None:
        return cached_result
    manifest, identity, job_id, snapshot, record_stat, artifact_stats = _load_uncached_record(
        directory, library_id, token, record_limit
    )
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
        "matrix": None,
    })
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, job_id, snapshot, token


def _load_with_snapshot(index: Path, library_id: str, digest: str | None = None,
                        *, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, snapshot, _token = _load_with_snapshot_and_token(
        index, library_id, digest, max_record_bytes=max_record_bytes
    )
    return manifest, identity, job_id, snapshot


def _load(index: Path, library_id: str, digest: str | None = None,
          *, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, _snapshot = _load_with_snapshot(
        index, library_id, digest, max_record_bytes=max_record_bytes
    )
    return manifest, identity, job_id


def reopen(index: Path, library_id: str, digest: str | None = None,
           *, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    """Structural verification only. Never derive job state from the pointer."""
    return _load(index, library_id, digest, max_record_bytes=max_record_bytes)[0]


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


def reopen_by_manifest(
    index: Path,
    library_id: str,
    manifest_sha256: str,
    *,
    max_records: int = DEFAULT_MAX_HISTORY_RECORDS,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
):
    """Explicit supported manifest-digest lookup with finite fail-closed bounds."""
    record_limit = validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")
    manifest_sha256 = _digest(manifest_sha256)
    directory = _directory(index, library_id)
    candidates = ordered_manifest_candidates(directory, max_records, _DIGEST_RE)

    v1_matched = False
    v2_matches: list[str] = []
    for token in candidates:
        outcome = _inspect_manifest_candidate(directory, token, manifest_sha256, record_limit)
        if outcome == "V1_MATCH":
            v1_matched = True
        elif outcome == "V2_MATCH":
            v2_matches.append(token)

    if v1_matched:
        raise ValueError("GENERATION_RECORD_INCOMPATIBLE_V1")
    if len(v2_matches) > 1:
        raise ValueError("GENERATION_AMBIGUOUS")
    if len(v2_matches) == 1:
        return _load_with_snapshot(
            index, library_id, v2_matches[0], max_record_bytes=record_limit
        )[0]
    raise FileNotFoundError(str(directory / manifest_sha256))


def completed_generation_with_inventory(index: Path, library_id: str, jobs):
    manifest, identity, job_id, snapshot, token = _load_with_snapshot_and_token(index, library_id)
    try:
        job = jobs.get(job_id)
    except KeyError as exc:
        raise ValueError("PUBLICATION_JOB_MISMATCH") from exc
    if (job.state != "COMPLETE" or job.library_id != library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, snapshot


def completed_generation(index: Path, library_id: str, jobs):
    manifest, identity, _snapshot = completed_generation_with_inventory(index, library_id, jobs)
    return manifest, identity


def _completed_generation_for_caller(index: Path, library_id: str, jobs):
    previous = getattr(_LOAD_CONTEXT, "last", None)
    _LOAD_CONTEXT.last = None
    try:
        manifest, identity = completed_generation(index, library_id, jobs)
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


def publish(index: Path, root, inventory: InventorySnapshot, jobs, job_id: str, identity,
            *, expected_current, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    record_limit = validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")
    directory = _directory(index, root.library_id)
    if directory.parent.is_relative_to(root.path.resolve()):
        raise ValueError("PUBLICATION_INSIDE_SOURCE")
    _validate_publish_job(root.library_id, inventory, jobs, job_id, identity)
    manifest, sealed = _generation(
        directory.parent, inventory, identity.video_generation_id, identity.video_revision_id, job_id,
        max_manifest_bytes=_effective_manifest_bound(record_limit),
    )
    if sealed.immutable_manifest_sha256 != identity.immutable_manifest_sha256:
        raise ValueError("PUBLICATION_IDENTITY_MISMATCH")
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory.mkdir(mode=0o700, exist_ok=True)
    _sync(directory.parent)
    raw, record_sha256 = serialize_v2_record(inventory, manifest, identity, job_id)
    if len(raw) > record_limit:
        raise ValueError("GENERATION_RECORD_TOO_LARGE")
    with WriterLock(directory / ".publisher.lock"):
        _store(directory / record_sha256, raw, immutable=True)
        reopen(index, root.library_id, record_sha256, max_record_bytes=record_limit)
        _verify_inventory_unchanged(root, inventory)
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


def reusable_windows(index: Path, library_id: str, jobs, target, prior):
    """Reuse only exact source revisions and windows in the pinned sealed profile."""
    manifest, previous, record_token = _completed_generation_for_caller(index, library_id, jobs)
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


_PUBLICATION_READ_ERRORS = frozenset({
    "GENERATION_DIGEST_INVALID", "GENERATION_DIGEST_MISMATCH", "GENERATION_MISMATCH",
    "GENERATION_RECORD_INVALID", "GENERATION_RECORD_INCOMPATIBLE_V1", "GENERATION_RECORD_TOO_LARGE",
    "GENERATION_SCHEMA_UNSUPPORTED", "GENERATION_AMBIGUOUS", "PUBLICATION_STALE",
    "PUBLICATION_METADATA", "PUBLICATION_CHANGED", "PUBLICATION_JOB_MISMATCH",
    "PUBLICATION_IDENTITY_MISMATCH", "PUBLICATION_LINK", "SEALED_SOURCE_MISMATCH",
    "SOURCE_REVISION_DERIVATION_UNSUPPORTED", "SOURCE_REVISION_DERIVATION_MISMATCH",
    "IDENTITY_INVALID", "IDENTITY_DOMAIN_MISMATCH", "VECTOR_CHANGED", "VECTOR_SHAPE_INVALID",
    "LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ", "LIBRARY_GENERATION_ARTIFACT_DIGEST_MISMATCH",
    "LIBRARY_GENERATION_ARTIFACT_METADATA_MISMATCH", "LIBRARY_GENERATION_ARTIFACT_SIZE_LIMIT",
    "LIBRARY_GENERATION_MANIFEST_SIZE_INVALID", "LIBRARY_GENERATION_INVENTORY_DUPLICATE_ENTRY",
    "LIBRARY_GENERATION_INVENTORY_ISSUE_PATH_INVALID",
    "SEAL_SQLITE_FILE_SHA256_INVALID", "SEAL_VECTOR_FILE_SHA256_INVALID",
    "SEAL_LOGICAL_RECORDS_SHA256_INVALID",
    "CANONICAL_JSON_PARSE_FAILED", "CANONICAL_JSON_BYTES_MISMATCH", "CANONICAL_JSON_VALUE_INVALID",
    "DUPLICATE_JSON_KEY", "NONFINITE_JSON_NUMBER", "VIDEO_REVISION_ID_INVALID",
    "VIDEO_GENERATION_FIELDS_INVALID", "VIDEO_MANIFEST_IDENTITY_INVALID",
    "VIDEO_MANIFEST_IDENTITY_MISMATCH", "VIDEO_MANIFEST_DIGEST_MISMATCH",
    "VIDEO_SEAL_RECEIPT_FIELDS_INVALID", "VIDEO_SEAL_RECEIPT_INVALID", "VIDEO_SEAL_IDENTITY_INVALID",
    "VIDEO_SEAL_RECEIPT_MISMATCH", "VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH",
    "VIDEO_SEALED_STATE_MISMATCH", "VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH",
    "VIDEO_FINALIZATION_INTENT_INVALID", "VIDEO_SQLITE_SIDECAR_REMAINS",
    "EMPTY_INDEX", "MEMBER_LIMIT", "UNSAFE_MEMBER", "SNAPSHOT_DIGEST_MISMATCH",
})


@contextmanager
def _publication_read():
    """Tag known local failures only while reading the generation or its vectors."""
    try:
        yield
    except (MissingSearchPublication, PublicationVerificationError):
        raise
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise PublicationVerificationError("PUBLICATION_READ_FAILED") from exc
    except sqlite3.DatabaseError as exc:
        if getattr(exc, "sqlite_errorcode", None) not in (sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT):
            raise
        raise PublicationVerificationError("PUBLICATION_DATABASE_INVALID") from exc
    except ValueError as exc:
        if str(exc) not in _PUBLICATION_READ_ERRORS:
            raise
        raise PublicationVerificationError(str(exc)) from exc


def _search_generation(index, library_id, jobs):
    try:
        return _completed_generation_for_caller(index, library_id, jobs)
    except FileNotFoundError as exc:
        raise MissingSearchPublication from exc


_COMPATIBILITY_FIELDS = ("video_space_id", "video_policy_id", "runtime_identity")
_PERSISTED_VECTOR_NORM_TOLERANCE = 1e-6


def _expected_compatibility_sha256(identity):
    if all(
        getattr(identity, field, None) is not None for field in _COMPATIBILITY_FIELDS
    ):
        return identity_compatibility_sha256(identity)
    return getattr(identity, "compatibility_sha256", None)


def _require_matching_profile_field(actual, expected):
    if actual is not None and expected is not None and actual != expected:
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")


def _validate_production_client(raw_client):
    from .personal_production import production_release
    from .personal_model_client import PersonalModelExecutionClient

    if (type(raw_client) is not PersonalModelExecutionClient
            or raw_client._release != production_release()):
        raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")


def _validate_synthetic_search_profile(identity, raw_client):
    if getattr(getattr(raw_client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    for field in _COMPATIBILITY_FIELDS:
        _require_matching_profile_field(
            getattr(raw_client, field, None), getattr(identity, field, None),
        )
    _require_matching_profile_field(
        getattr(raw_client, "compatibility_sha256", None),
        _expected_compatibility_sha256(identity),
    )


def _validate_search_profile(identity, client):
    from ._query_vector_lru import unwrap_query_vector_client

    raw_client = unwrap_query_vector_client(client)
    mode = identity.generation.get("qualification_mode")
    if mode == "PERSONAL_LOCAL":
        _validate_production_client(raw_client)
    elif mode == "SYNTHETIC":
        _validate_synthetic_search_profile(identity, raw_client)
    else:
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")


def _validate_persisted_matrix(matrix):
    import numpy as np

    if not np.isfinite(matrix).all():
        raise PublicationVerificationError("LIBRARY_VECTOR_INVALID")
    matrix64 = np.asarray(matrix, dtype=np.float64)
    lengths = np.linalg.norm(matrix64, axis=1)
    if (not np.isfinite(lengths).all()
            or np.any(np.abs(lengths - 1.0) > _PERSISTED_VECTOR_NORM_TOLERANCE)):
        raise PublicationVerificationError("LIBRARY_VECTOR_INVALID")
    return matrix64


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
    matrix64 = _validate_persisted_matrix(matrix)
    return np.clip(matrix64 @ text[0], -1.0, 1.0)


def _validate_search_mode(mode):
    if type(mode) is not str or mode not in ("MOMENT", "VIDEO"):
        raise ValueError("LIBRARY_QUERY_INVALID")


def _validate_search_options(mode, offset, include_relative_path):
    _validate_search_mode(mode)
    if type(offset) is not int or offset < 0:
        raise ValueError("LIBRARY_QUERY_INVALID")
    if type(include_relative_path) is not bool:
        raise ValueError("LIBRARY_QUERY_INVALID")


def _hit_with_optional_path(hit, inv, include_relative_path):
    if include_relative_path:
        hit["relative_path"] = inv.get("relative_path", "")
    return hit


def _ranked_windows(identity, scores, *, include_relative_path: bool = False):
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
            hit = {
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
                "source_sha256": inv.get("source_sha256", ""),
                "evidence_class": "MATCHED",
                "binding_eligible": binding_eligible,
            }
            raw_hits.append(_hit_with_optional_path(hit, inv, include_relative_path))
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


def _query_plan(query, top_k, expand_terms):
    validate_library_query(query, top_k)
    if type(expand_terms) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    if not expand_terms:
        return None
    from .terminology_catalog import resolve_terms

    resolved = resolve_terms(query)
    variants = [{"text": query, "role": "original"}]
    cleaned = " ".join(query.split())
    seen = {cleaned}
    # A match inside a sentence cannot safely replace the entire sentence.
    if (not resolved.ambiguous and len(resolved.matches) == 1
            and resolved.matches[0].matched_surface == cleaned):
        for text, role in resolved.variant_provenance:
            if len(variants) >= 4:
                break
            key = " ".join(text.split())
            if role == "original" or key in seen:
                continue
            validate_library_query(text, top_k)
            variants.append({"text": text, "role": role})
            seen.add(key)
    return {
        "mode": "LOCAL_TERMS" if len(variants) > 1 else "DIRECT",
        "catalog_version": resolved.catalog_version,
        "review_state": resolved.review_state,
        "variants": variants,
    }


def _rank_query(library_id, query, manifest, identity, matrix, client, plan,
                top_k, mode, offset, include_relative_path):
    scores = _similarities(matrix, client, query)
    if plan is not None:
        import numpy as np
        for variant in plan["variants"][1:]:
            scores = np.maximum(scores, _similarities(matrix, client, variant["text"]))
    result = rank_publication(library_id, query, manifest, identity, scores, top_k,
                              mode, offset, include_relative_path)
    if plan is not None:
        result["query_assistance"] = plan
    return result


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
    include_relative_path: bool = False,
    _prefix: int = 0,
    expand_terms: bool = False,
):
    """Rank profile-bound sealed windows using the shared CP04 text client."""

    plan = _query_plan(query, top_k, expand_terms)
    _validate_search_options(mode, offset, include_relative_path)
    with _publication_read():
        manifest, identity, record_token = _search_generation(index, library_id, jobs)
    _validate_search_profile(identity, client)
    with _publication_read():
        matrix = _matrix(index, manifest, identity, record_token=record_token)
    return _rank_query(library_id, query, manifest, identity, matrix, client, plan,
                       top_k + _prefix, mode, offset, include_relative_path)


def identity_compatibility_sha256(identity: Any) -> str:
    """Return the canonical compatibility SHA-256 digest for a sealed video identity."""
    return hashlib.sha256(
        canonical_bytes({
            "video_space_id": identity.video_space_id,
            "video_policy_id": identity.video_policy_id,
            "runtime_identity": identity.runtime_identity,
        })
    ).hexdigest()


def rank_publication(library_id, query, manifest, identity, scores, top_k, mode, offset, include_relative_path):
    raw_hits = _ranked_windows(
        identity, scores, include_relative_path=include_relative_path
    )
    hits, total = _select_hits(raw_hits, top_k, mode, offset=offset)
    query_sha256 = hashlib.sha256(query.encode("utf-8")).hexdigest()
    query_id = f"q-{query_sha256[:16]}"
    compatibility_sha256 = identity_compatibility_sha256(identity)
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


def reuse_current(index: Path, root, inventory: InventorySnapshot, jobs, pending) -> bool:
    """Reconcile both sides of the existing publication before skipping decoding."""
    directory = _directory(index, root.library_id)
    if not os.path.lexists(directory / "current"):
        return False
    with WriterLock(directory / ".publisher.lock"):
        if not os.path.lexists(directory / "current"):
            return False
        manifest, identity, record_token = _completed_generation_for_caller(
            index, root.library_id, jobs
        )
        if identity.generation["qualification_mode"] != "SYNTHETIC":
            from .personal_production import validate_identity
            validate_identity(identity)
        if (pending.library_id != root.library_id or inventory.library_id != root.library_id
                or json.loads(manifest.canonical_bytes)["inventory_sha256"] != inventory_snapshot_sha256(inventory)):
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


def plan_index_refresh(index, root, inventory, jobs, pending) -> IndexRefresh:
    """Only an explicit indexing job may supersede an unreadable publication.

    Pin the pointer before decoding. A legacy manifest-addressed record cannot
    supply vectors, source bindings or JSON to the new generation. Publication
    still verifies the replacement and compares the pinned pointer under lock.
    """
    key = root.library_id
    if pending.library_id != key or inventory.library_id != key:
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    expected = current_record_token(index, key)
    if expected is None:
        return IndexRefresh(None)
    return _refresh_existing(index, root, inventory, jobs, pending, expected)


def _refresh_existing(index, root, inventory, jobs, pending, expected: str) -> IndexRefresh:
    key = root.library_id
    try:
        if reuse_current(index, root, inventory, jobs, pending):
            return IndexRefresh(expected, reused=True)
        return IndexRefresh(expected, reopen(index, key, expected).sha256)
    except PublicationDigestMismatch:
        if current_record_token(index, key) != expected:
            raise ValueError("PUBLICATION_STALE") from None
        return IndexRefresh(expected)
