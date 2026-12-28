"""Generated CP05 publication. A single sealed revision can cover many sources."""
from __future__ import annotations

from dataclasses import replace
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
from .personal_library_catalog import (
    build_inventory_dict,
    build_record_input,
    catalog_path,
    catalog_record_tokens,
    catalog_stat,
    find_by_manifest_sha256,
    load_catalog_record,
    parse_manifest_dict,
    store_catalog_record,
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
from .personal_library_vectors import (
    MATRIX_CACHE_LIMIT_BYTES,
    SearchScoreContext,
    VectorReadSpec,
    extract_verified_rows,
    load_verified_matrix,
    score_matrix_chunked,
    score_verified_vectors,
    stream_file_sha256,
)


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


def _read(path: Path, limit: int = 8_000_000) -> bytes:
    if path.is_symlink():
        raise ValueError("PUBLICATION_LINK")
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
                if _read(path) != raw:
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


def _generation(index: Path, snapshot: InventorySnapshot, generation: str, revision: str, job_id: str):
    paths = video_revision_paths(index, generation, revision)
    artifacts = []
    for kind in ("manifest", "database", "vectors", "finalization_intent", "seal_receipt"):
        path = getattr(paths, kind)
        sha256_hex, byte_count = stream_file_sha256(path)
        artifacts.append({
            "artifact_id": kind,
            "kind": kind,
            "relative_path": str(path.relative_to(index)),
            "sha256": sha256_hex,
            "byte_count": byte_count,
        })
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
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), inventory=snapshot
    )
    verify_generation_artifacts(index, manifest)
    return manifest, identity


def _load_record_payload(
    directory: Path, token: str
) -> tuple[dict[str, Any], tuple[int, int, int, int, int] | None]:
    record_path = directory / token
    if os.path.lexists(record_path):
        record_stat = _fstat_tuple(record_path)
        raw = _read(record_path)
        if hashlib.sha256(raw).hexdigest() != token:
            raise ValueError("GENERATION_DIGEST_MISMATCH")
        record = _parse_canonical_record_json(raw)
        cat_loaded = load_catalog_record(directory, token)
        if cat_loaded is not None and cat_loaded[1] != raw:
            raise ValueError("GENERATION_DIGEST_MISMATCH")
        return record, record_stat
    cat_loaded = load_catalog_record(directory, token)
    if cat_loaded is not None:
        return cat_loaded[0], None
    raise FileNotFoundError(str(record_path))


def _is_cache_entry_valid(
    cached: dict[str, Any],
    directory: Path,
    token: str,
    current_stat: tuple[int, int, int, int, int] | None,
) -> bool:
    record_path = directory / token
    cur_ok = (
        current_stat is None
        or cached["current_stat"] is None
        or current_stat == cached["current_stat"]
    )
    rec_stat = cached["record_stat"]
    rec_ok = (
        _fstat_tuple(record_path) == rec_stat
        if rec_stat is not None
        else not os.path.lexists(record_path)
    )
    cat_ok = catalog_stat(directory) == cached.get("catalog_stat")
    arts_ok = all(
        _fstat_tuple(directory.parent / a.relative_path) == cached["artifact_stats"][a.kind]
        for a in cached["manifest"].artifacts
    )
    meta_ok = (
        cached.get("schema_id") == _PUBLICATION_RECORD_V2_SCHEMA
        and cached.get("record_token") == token
        and cached.get("manifest_sha256") == cached["manifest"].sha256
    )
    return bool(cur_ok and rec_ok and cat_ok and arts_ok and meta_ok)


def _load_with_snapshot_and_token(index: Path, library_id: str, digest: str | None = None):
    """Readers pin one pointer value and revalidate without touching source media."""
    directory = _directory(index, library_id)
    current_stat = None
    if digest is None:
        current_path = directory / "current"
        current_stat = _fstat_tuple(current_path)
        token = _current(directory)
    else:
        token = _digest(digest)
    cache_key = (str(index.resolve()), library_id, token)
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            try:
                cache_valid = _is_cache_entry_valid(cached, directory, token, current_stat)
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

    record, record_stat = _load_record_payload(directory, token)
    cat_stat = catalog_stat(directory)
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
            "catalog_stat": cat_stat,
            "artifact_stats": artifact_stats,
            "matrix": None,
        }
    _LOAD_CONTEXT.last = (manifest.sha256, token)
    return manifest, identity, record["job_id"], snapshot, token


def _load_with_snapshot(index: Path, library_id: str, digest: str | None = None):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, snapshot, _token = _load_with_snapshot_and_token(
        index, library_id, digest
    )
    return manifest, identity, job_id, snapshot


def _load(index: Path, library_id: str, digest: str | None = None):
    """Readers pin one pointer value and revalidate without touching source media."""
    manifest, identity, job_id, _snapshot = _load_with_snapshot(index, library_id, digest)
    return manifest, identity, job_id


def reopen(index: Path, library_id: str, digest: str | None = None):
    """Structural verification only. Never derive job state from the pointer."""
    return _load(index, library_id, digest)[0]


def _scan_flat_candidates(directory: Path) -> list[str]:
    dir_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        with os.scandir(dir_fd) as entries:
            return sorted(
                entry.name
                for entry in entries
                if entry.name not in {"current", ".publisher.lock"}
                and _DIGEST_RE.fullmatch(entry.name) is not None
            )
    finally:
        os.close(dir_fd)


def _is_v1_manifest_match(token: str, record: dict, manifest_sha256: str) -> bool:
    if token == manifest_sha256:
        return True
    manifest_obj = record.get("manifest")
    if type(manifest_obj) is not dict:
        return False
    return hashlib.sha256(canonical_bytes(manifest_obj)).hexdigest() == manifest_sha256


def _record_manifest_digest(value: object) -> str:
    if type(value) is not str or _DIGEST_RE.fullmatch(value) is None:
        raise ValueError("GENERATION_RECORD_INVALID")
    return value


def _validate_v2_flat_record_header(record: dict) -> str:
    if (frozenset(record) != _PUBLICATION_RECORD_V2_FIELDS
            or record["schema_id"] != _PUBLICATION_RECORD_V2_SCHEMA):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    if record["source_revision_derivation_id"] != SOURCE_REVISION_DERIVATION_ID:
        raise ValueError("SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    return _record_manifest_digest(record["manifest_sha256"])


def _classify_untracked_flat_record(
    directory: Path, token: str, manifest_sha256: str
) -> tuple[bool, str | None]:
    raw = _read(directory / token)
    if hashlib.sha256(raw).hexdigest() != token:
        raise ValueError("GENERATION_DIGEST_MISMATCH")
    record = _parse_canonical_record_json(raw)
    if set(record) == _PUBLICATION_RECORD_V1_FIELDS:
        return _is_v1_manifest_match(token, record, manifest_sha256), None
    if "schema_id" not in record:
        return _classify_schemaless_flat_record(token, manifest_sha256), None
    record_manifest_sha = _validate_v2_flat_record_header(record)
    return False, (token if record_manifest_sha == manifest_sha256 else None)


def _classify_schemaless_flat_record(token: str, manifest_sha256: str) -> bool:
    if token == manifest_sha256:
        return True
    raise ValueError("GENERATION_RECORD_INVALID")


def _match_untracked_flat_files(
    directory: Path, candidates: list[str], manifest_sha256: str
) -> tuple[bool, list[str]]:
    v1_matched = False
    v2_matches: list[str] = []
    for token in candidates:
        is_v1, v2_token = _classify_untracked_flat_record(directory, token, manifest_sha256)
        v1_matched = v1_matched or is_v1
        if v2_token is not None:
            v2_matches.append(v2_token)
    return v1_matched, v2_matches


def _validate_max_records(max_records: int | None) -> None:
    if max_records is None:
        return
    if type(max_records) is not int or max_records <= 0:
        raise ValueError("GENERATION_DIRECTORY_BOUND_INVALID")


def reopen_by_manifest(
    index: Path,
    library_id: str,
    manifest_sha256: str,
    *,
    max_records: int | None = None,
):
    """Explicit supported manifest-digest lookup via SQLite index with legacy V2 fallback."""
    manifest_sha256 = _digest(manifest_sha256)
    _validate_max_records(max_records)
    directory = _directory(index, library_id)
    catalog_matches = find_by_manifest_sha256(directory, manifest_sha256)
    if len(catalog_matches) > 1:
        raise ValueError("GENERATION_AMBIGUOUS")

    candidates = _scan_flat_candidates(directory)
    if os.path.lexists(catalog_path(directory)):
        known_tokens = catalog_record_tokens(directory)
        if max_records is not None and len(known_tokens | set(candidates)) > max_records:
            raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
        untracked = [token for token in candidates if token not in known_tokens]
    else:
        limit = 256 if max_records is None else max_records
        if len(candidates) > limit:
            raise ValueError("GENERATION_DIRECTORY_TOO_LARGE")
        untracked = candidates

    v1_matched, flat_v2_matches = _match_untracked_flat_files(
        directory, untracked, manifest_sha256
    )
    if v1_matched:
        raise ValueError("GENERATION_RECORD_INCOMPATIBLE_V1")
    v2_matches = sorted(set(catalog_matches) | set(flat_v2_matches))
    if len(v2_matches) > 1:
        raise ValueError("GENERATION_AMBIGUOUS")
    if len(v2_matches) == 1:
        return _load_with_snapshot(index, library_id, v2_matches[0])[0]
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


def publish(index: Path, root, inventory: InventorySnapshot, jobs, job_id: str, identity, *, expected_current):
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
    manifest, sealed = _generation(directory.parent, inventory, generation, revision, job_id)
    if sealed.immutable_manifest_sha256 != identity.immutable_manifest_sha256:
        raise ValueError("PUBLICATION_IDENTITY_MISMATCH")
    if directory.is_symlink():
        raise ValueError("PUBLICATION_LINK")
    directory.mkdir(mode=0o700, exist_ok=True)
    _sync(directory.parent)
    payload = build_record_input({
        "schema_id": _PUBLICATION_RECORD_V2_SCHEMA,
        "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
        "manifest_sha256": manifest.sha256,
        "inventory": build_inventory_dict(inventory),
        "generation": generation,
        "revision": revision,
        "job_id": job_id,
        "manifest": parse_manifest_dict(manifest.canonical_bytes),
    })
    record_sha256 = payload.record_sha256
    with WriterLock(directory / ".publisher.lock"):
        store_catalog_record(directory, payload)
        if len(payload.canonical_raw) <= 8_000_000:
            _store(directory / record_sha256, payload.canonical_raw, immutable=True)
        reopen(index, root.library_id, record_sha256)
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


def _vector_spec(index: Path, manifest, identity) -> VectorReadSpec:
    artifact = next(a for a in manifest.artifacts if a.kind == "vectors")
    vec_path = index.resolve() / artifact.relative_path
    return VectorReadSpec(
        path=vec_path,
        expected_sha256=artifact.sha256,
        num_rows=len(identity.expected_coverage),
    )


def _get_cached_matrix(cache_key: tuple[str, str, str], vec_path: Path):
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is None or cached["matrix"] is None:
            return None
        try:
            if _fstat_tuple(vec_path) == cached["artifact_stats"]["vectors"]:
                return cached["matrix"]
        except (OSError, ValueError, KeyError):
            return None
    return None


def _store_cached_matrix(cache_key: tuple[str, str, str], matrix) -> None:
    if matrix.nbytes > MATRIX_CACHE_LIMIT_BYTES:
        return
    with _GENERATION_CACHE_LOCK:
        cached = _GENERATION_CACHE.get(cache_key)
        if cached is not None:
            cached["matrix"] = matrix


def _matrix(index: Path, manifest, identity, *, record_token: str | None = None):
    spec = _vector_spec(index, manifest, identity)
    token = record_token if record_token is not None else manifest.sha256
    cache_key = (str(index.resolve()), manifest.library_id, token)
    cached = _get_cached_matrix(cache_key, spec.path)
    if cached is not None:
        return cached
    matrix = load_verified_matrix(spec)
    _store_cached_matrix(cache_key, matrix)
    return matrix


_DEFAULT_MATRIX = _matrix


def reusable_windows(index: Path, library_id: str, jobs, target, prior):
    """Reuse only exact source revisions and windows in the pinned sealed profile."""
    manifest, previous, _record_token = _completed_generation_for_caller(index, library_id, jobs)
    if manifest.sha256 != prior:
        raise ValueError("PUBLICATION_STALE")
    if (previous.video_space_id, previous.video_policy_id, previous.runtime_identity) != (
            target.video_space_id, target.video_policy_id, target.runtime_identity):
        return {}
    prior_rows = {w["window_fingerprint"]: (w, row) for row, w in enumerate(previous.expected_coverage)}
    row_to_key: dict[int, str] = {}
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
            row_to_key[row] = key
    return extract_verified_rows(_vector_spec(index, manifest, previous), row_to_key)


def validate_library_query(query, top_k):
    if (type(query) is not str or not query.strip()
            or type(top_k) is not int or not 1 <= top_k <= 100):
        raise ValueError("LIBRARY_QUERY_INVALID")
    if len(query.encode("utf-8")) > 1024:
        raise ValueError("LIBRARY_QUERY_TOO_LONG")


def search(index: Path, library_id: str, jobs, client, query: str, *, top_k: int):
    """Rank profile-bound sealed windows using the shared CP04 text client."""
    import numpy as np

    validate_library_query(query, top_k)
    manifest, identity, record_token = _completed_generation_for_caller(index, library_id, jobs)
    if identity.generation["qualification_mode"] == "PERSONAL_LOCAL":
        from .personal_model_client import PersonalModelExecutionClient
        from .personal_production import production_release
        if type(client) is not PersonalModelExecutionClient or client._release != production_release():
            raise ValueError("LIBRARY_CLIENT_PROFILE_MISMATCH")
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise ValueError("LIBRARY_INDEX_PROFILE_MISMATCH")
    text = np.asarray(client.embed_texts([query], timeout=10), dtype=np.float64)
    context = SearchScoreContext(
        identity=identity,
        inventory_by_occ={m["occurrence_id"]: m for m in identity.declared_inventory},
        top_k=top_k,
    )
    if _matrix is not _DEFAULT_MATRIX:
        matrix = _matrix(index, manifest, identity, record_token=record_token)
        hits = score_matrix_chunked(matrix, text, context)
    else:
        spec = _vector_spec(index, manifest, identity)
        hits, small_cache = score_verified_vectors(spec, text, context)
        if small_cache is not None:
            token = record_token if record_token is not None else manifest.sha256
            cache_key = (str(index.resolve()), library_id, token)
            with _GENERATION_CACHE_LOCK:
                cached = _GENERATION_CACHE.get(cache_key)
                if cached is not None:
                    cached["matrix"] = small_cache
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
