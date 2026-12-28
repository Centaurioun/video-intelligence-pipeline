"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
from typing import Any
import uuid

from gate0.canonical_json import canonical_bytes
from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import (
    _identity_from_persisted,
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
from .personal_library_generation import (
    inventory_issue_occurrence_id,
    inventory_snapshot_sha256,
    validate_library_generation_manifest,
    verify_generation_artifacts,
)
from .personal_library_indexing import _references
from .personal_library_inventory import (
    InventoryEntry,
    InventoryIssue,
    InventorySnapshot,
    SOURCE_REVISION_DERIVATION_ID,
    derive_source_revision_id,
    scan_inventory,
)
from .personal_library_registry import ContentId, LibraryId, OccurrenceId, SourceRevisionId


_GENERATION_CACHE_LOCK = threading.RLock()
_GENERATION_CACHE: dict[tuple[str, str, str], dict[str, Any]] = {}
_LOAD_CONTEXT = threading.local()

_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")
_PUBLICATION_RECORD_V2_SCHEMA = "vip.personal-local.library-publication-record.v2"
_PUBLICATION_RECORD_V2_FIELDS = frozenset({
    "schema_id",
    "source_revision_derivation_id",
    "manifest_sha256",
    "inventory",
    "generation",
    "revision",
    "job_id",
    "manifest",
})
_PUBLICATION_RECORD_V1_FIELDS = frozenset({
    "inventory",
    "generation",
    "revision",
    "manifest",
    "job_id",
})
_INVENTORY_SNAPSHOT_FIELDS = frozenset({"library_id", "entries", "issues"})
_INVENTORY_ENTRY_FIELDS = frozenset({
    "relative_path",
    "occurrence_id",
    "content_id",
    "source_revision_id",
    "size_bytes",
    "modified_ns",
    "sha256",
    "relocation_candidate_for",
})
_INVENTORY_ISSUE_FIELDS = frozenset({"path", "code"})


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


def _digest(value: object) -> str:
    if type(value) is not str or _DIGEST_RE.fullmatch(value) is None:
        raise ValueError("GENERATION_DIGEST_INVALID")
    return value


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


def _parse_canonical_record_json(raw: bytes) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("GENERATION_RECORD_INVALID")
            result[key] = value
        return result

    def reject_constant(_value: str) -> Any:
        raise ValueError("GENERATION_RECORD_INVALID")

    try:
        record = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    if type(record) is not dict:
        raise ValueError("GENERATION_RECORD_INVALID")
    try:
        encoded = canonical_bytes(record)
    except ValueError as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    if encoded != raw:
        raise ValueError("GENERATION_RECORD_INVALID")
    return record


def _validate_inventory_payload(library_id: str, data: object) -> InventorySnapshot:
    if (type(data) is not dict
            or frozenset(data) != _INVENTORY_SNAPSHOT_FIELDS
            or data["library_id"] != library_id
            or type(data["entries"]) is not list
            or type(data["issues"]) is not list):
        raise ValueError("GENERATION_RECORD_INVALID")
    entries: list[InventoryEntry] = []
    for raw_entry in data["entries"]:
        if type(raw_entry) is not dict or frozenset(raw_entry) != _INVENTORY_ENTRY_FIELDS:
            raise ValueError("GENERATION_RECORD_INVALID")
        rel_path = raw_entry["relative_path"]
        occ_id = raw_entry["occurrence_id"]
        cnt_id = raw_entry["content_id"]
        rev_id = raw_entry["source_revision_id"]
        size_bytes = raw_entry["size_bytes"]
        modified_ns = raw_entry["modified_ns"]
        sha256 = raw_entry["sha256"]
        reloc = raw_entry["relocation_candidate_for"]
        if (type(rel_path) is not str or not rel_path
                or type(occ_id) is not str
                or type(cnt_id) is not str
                or type(rev_id) is not str
                or type(size_bytes) is not int or size_bytes < 0
                or type(modified_ns) is not int
                or type(sha256) is not str or _DIGEST_RE.fullmatch(sha256) is None):
            raise ValueError("GENERATION_RECORD_INVALID")
        if reloc is not None:
            if type(reloc) is not str:
                raise ValueError("GENERATION_RECORD_INVALID")
            OccurrenceId(reloc)
        entries.append(InventoryEntry(
            relative_path=rel_path,
            occurrence_id=occ_id,
            content_id=cnt_id,
            source_revision_id=rev_id,
            size_bytes=size_bytes,
            modified_ns=modified_ns,
            sha256=sha256,
            relocation_candidate_for=reloc,
        ))
    issues: list[InventoryIssue] = []
    for raw_issue in data["issues"]:
        if type(raw_issue) is not dict or frozenset(raw_issue) != _INVENTORY_ISSUE_FIELDS:
            raise ValueError("GENERATION_RECORD_INVALID")
        path = raw_issue["path"]
        code = raw_issue["code"]
        if type(path) is not str or not path or type(code) is not str or not code:
            raise ValueError("GENERATION_RECORD_INVALID")
        issues.append(InventoryIssue(path=path, code=code))
    return InventorySnapshot(library_id, tuple(entries), tuple(issues))


def _verify_snapshot_compatibility(
    library_id: str,
    snapshot: InventorySnapshot,
    derivation_id: object,
) -> None:
    if derivation_id != SOURCE_REVISION_DERIVATION_ID:
        raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    LibraryId(library_id)
    if type(snapshot) is not InventorySnapshot or snapshot.library_id != library_id:
        raise ValueError("GENERATION_RECORD_INVALID")
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, library_id)
    for entry in snapshot.entries:
        OccurrenceId(entry.occurrence_id)
        ContentId(entry.content_id)
        SourceRevisionId(entry.source_revision_id)
        expected_content_id = f"cnt_{uuid.uuid5(namespace, 'sha256:' + entry.sha256).hex}"
        if entry.content_id != expected_content_id:
            raise ValueError("SOURCE_REVISION_DERIVATION_MISMATCH")
        expected_revision_id = derive_source_revision_id(
            library_id,
            entry.occurrence_id,
            entry.sha256,
            entry.size_bytes,
            entry.modified_ns,
        )
        if entry.source_revision_id != expected_revision_id:
            raise ValueError("SOURCE_REVISION_DERIVATION_MISMATCH")


def _generation(index: Path, snapshot: InventorySnapshot, generation: str, revision: str, job_id: str,
                *, max_manifest_bytes: int = DEFAULT_MAX_MANIFEST_BYTES):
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


class PublicationDigestMismatch(ValueError):
    """A different record format or damaged bytes cannot be admitted."""


def _load_with_snapshot_and_token(index: Path, library_id: str, digest: str | None = None,
                                  *, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    """Readers pin one pointer value and revalidate without touching source media."""
    record_limit = validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")
    directory = _directory(index, library_id)
    current_stat = None
    if digest is None:
        current_path = directory / "current"
        current_stat = _fstat_tuple(current_path)
        token = _current(directory)
    else:
        token = _digest(digest)
    cache_key = (str(index.resolve()), library_id, token)
    record_path = directory / token
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cache_valid = False
            try:
                cur_ok = (current_stat is None or cached["current_stat"] is None
                          or current_stat == cached["current_stat"])
                rec_stat = _fstat_tuple(record_path)
                rec_ok = rec_stat == cached["record_stat"] and rec_stat[2] <= record_limit
                arts_ok = all(
                    _fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
                    for a in cached["manifest"].artifacts
                )
                meta_ok = (
                    cached.get("schema_id") == _PUBLICATION_RECORD_V2_SCHEMA
                    and cached.get("record_token") == token
                    and cached.get("manifest_sha256") == cached["manifest"].sha256
                )
                cache_valid = bool(cur_ok and rec_ok and arts_ok and meta_ok)
            except (OSError, ValueError, KeyError):
                cache_valid = False
            if cache_valid:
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
            _GENERATION_CACHE.pop(cache_key, None)

    record_stat = _fstat_tuple(record_path)
    raw = _read(record_path, record_limit)
    if hashlib.sha256(raw).hexdigest() != token:
        raise PublicationDigestMismatch("GENERATION_DIGEST_MISMATCH")
    record = _parse_canonical_record_json(raw)
    if set(record) == _PUBLICATION_RECORD_V1_FIELDS or "schema_id" not in record:
        raise ValueError("GENERATION_RECORD_INCOMPATIBLE_V1")
    if (frozenset(record) != _PUBLICATION_RECORD_V2_FIELDS
            or record["schema_id"] != _PUBLICATION_RECORD_V2_SCHEMA):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    if record["source_revision_derivation_id"] != SOURCE_REVISION_DERIVATION_ID:
        raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    if (type(record["manifest_sha256"]) is not str
            or _DIGEST_RE.fullmatch(record["manifest_sha256"]) is None
            or type(record["generation"]) is not str
            or _DIGEST_RE.fullmatch(record["generation"]) is None
            or type(record["revision"]) is not str or not record["revision"]
            or type(record["job_id"]) is not str or not record["job_id"]
            or type(record["manifest"]) is not dict):
        raise ValueError("GENERATION_RECORD_INVALID")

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
    )
    if (record["manifest_sha256"] != manifest.sha256
            or canonical_bytes(record["manifest"]) != manifest.canonical_bytes):
        raise ValueError("GENERATION_MISMATCH")
    artifact_stats = {
        a.kind: _fstat_tuple(directory.parent / a.relative_path)
        for a in manifest.artifacts
    }
    with _GENERATION_CACHE_LOCK:
        _GENERATION_CACHE[cache_key] = {
            "record_token": token,
            "schema_id": _PUBLICATION_RECORD_V2_SCHEMA,
            "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
            "manifest_sha256": manifest.sha256,
            "manifest": manifest,
            "identity": identity,
            "job_id": record["job_id"],
            "snapshot": snapshot,
            "current_stat": current_stat,
            "record_stat": record_stat,
            "artifact_stats": artifact_stats,
            "matrix": None,
        }
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, record["job_id"], snapshot, token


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
        candidate_path = directory / token
        raw = _read(candidate_path, record_limit)
        if hashlib.sha256(raw).hexdigest() != token:
            raise ValueError("GENERATION_DIGEST_MISMATCH")
        record = _parse_canonical_record_json(raw)
        if set(record) == _PUBLICATION_RECORD_V1_FIELDS:
            manifest_obj = record.get("manifest")
            manifest_match = (
                token == manifest_sha256
                or (
                    type(manifest_obj) is dict
                    and hashlib.sha256(canonical_bytes(manifest_obj)).hexdigest() == manifest_sha256
                )
            )
            if manifest_match:
                v1_matched = True
            continue
        if "schema_id" not in record:
            if token == manifest_sha256:
                v1_matched = True
                continue
            raise ValueError("GENERATION_RECORD_INVALID")
        if (frozenset(record) != _PUBLICATION_RECORD_V2_FIELDS
                or record["schema_id"] != _PUBLICATION_RECORD_V2_SCHEMA):
            raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
        if record["source_revision_derivation_id"] != SOURCE_REVISION_DERIVATION_ID:
            raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
        record_manifest_sha = record["manifest_sha256"]
        if type(record_manifest_sha) is not str or _DIGEST_RE.fullmatch(record_manifest_sha) is None:
            raise ValueError("GENERATION_RECORD_INVALID")
        if record_manifest_sha == manifest_sha256:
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


def publish(index: Path, root, inventory: InventorySnapshot, jobs, job_id: str, identity,
            *, expected_current, max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES):
    record_limit = validate_positive_bound(max_record_bytes, "GENERATION_RECORD_BOUND_INVALID")
    directory = _directory(index, root.library_id)
    if directory.parent.is_relative_to(root.path.resolve()):
        raise ValueError("PUBLICATION_INSIDE_SOURCE")
    jobs.require_resolved(root.library_id)
    job = jobs.get(job_id)
    if (job.library_id != root.library_id or inventory.library_id != root.library_id
            or job.state != "COMPLETE" or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise ValueError("PUBLICATION_JOB_MISMATCH")
    _verify_snapshot_compatibility(root.library_id, inventory, SOURCE_REVISION_DERIVATION_ID)
    generation, revision = identity.video_generation_id, identity.video_revision_id
    manifest, sealed = _generation(
        directory.parent, inventory, generation, revision, job_id,
        max_manifest_bytes=_effective_manifest_bound(record_limit),
    )
    if sealed.immutable_manifest_sha256 != identity.immutable_manifest_sha256:
        raise ValueError("PUBLICATION_IDENTITY_MISMATCH")
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory.mkdir(mode=0o700, exist_ok=True)
    _sync(directory.parent)
    raw = canonical_bytes(dict(
        schema_id=_PUBLICATION_RECORD_V2_SCHEMA,
        source_revision_derivation_id=SOURCE_REVISION_DERIVATION_ID,
        manifest_sha256=manifest.sha256,
        inventory=asdict(inventory),
        generation=generation,
        revision=revision,
        job_id=job_id,
        manifest=json.loads(manifest.canonical_bytes),
    ))
    if len(raw) > record_limit:
        raise ValueError("GENERATION_RECORD_TOO_LARGE")
    record_sha256 = hashlib.sha256(raw).hexdigest()
    with WriterLock(directory / ".publisher.lock"):
        _store(directory / record_sha256, raw, immutable=True)
        reopen(index, root.library_id, record_sha256, max_record_bytes=record_limit)
        observed = scan_inventory(root, previous=inventory)
        # Relocation hints describe the previous comparison, not file state.
        if (observed.issues != inventory.issues or observed.entries != tuple(
                replace(e, relocation_candidate_for=None) for e in inventory.entries)):
            raise ValueError("PUBLICATION_INVENTORY_CHANGED")
        with jobs.publication_guard(root.library_id):
            current_path = directory / "current"
            if current_path.is_symlink():
                raise ValueError("PUBLICATION_LINK")
            try:
                current = _current(directory)
            except FileNotFoundError:
                if current_path.is_symlink():
                    raise ValueError("PUBLICATION_LINK")
                current = None
            if current != expected_current:
                raise ValueError("PUBLICATION_STALE")
            verify_generation_artifacts(directory.parent, manifest)
            _switch(directory, record_sha256)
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


def _search_generation(index, library_id, jobs):
    try:
        return _completed_generation_for_caller(index, library_id, jobs)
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
):
    """Rank profile-bound sealed windows using the shared CP04 text client."""

    validate_library_query(query, top_k)
    if type(mode) is not str or mode not in ("MOMENT", "VIDEO"):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if type(offset) is not int or offset < 0:
        raise ValueError("LIBRARY_QUERY_INVALID")
    manifest, identity, record_token = _search_generation(index, library_id, jobs)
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
