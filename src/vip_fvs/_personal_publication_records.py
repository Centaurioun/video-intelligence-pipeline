"""Low-complexity publication record parsing, validation, and serialization helpers."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import re
from typing import Any
import uuid

from gate0.canonical_json import canonical_bytes
from .personal_library_inventory import (
    InventoryEntry,
    InventoryIssue,
    InventorySnapshot,
    SOURCE_REVISION_DERIVATION_ID,
    derive_source_revision_id,
)
from .personal_library_registry import ContentId, LibraryId, OccurrenceId, SourceRevisionId


_DIGEST_RE = re.compile(r"[0-9a-f]{64}\Z")
_PUBLICATION_RECORD_V2_SCHEMA = "vip.personal-local.library-publication-record.v2"
_PUBLICATION_RECORD_V3_SCHEMA = "vip.personal-local.library-publication-record.v3"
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
_PUBLICATION_RECORD_V3_FIELDS = frozenset({
    "schema_id",
    "source_revision_derivation_id",
    "manifest_sha256",
    "manifest_ref",
    "inventory_sha256",
    "inventory_ref",
    "generation",
    "revision",
    "job_id",
})
_SIDECAR_REF_FIELDS = frozenset({"relative_path", "sha256", "byte_count"})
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
_ENTRY_STR_FIELDS = ("occurrence_id", "content_id", "source_revision_id")


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def is_digest(value: object) -> bool:
    return type(value) is str and _DIGEST_RE.fullmatch(value) is not None


def validate_digest(value: object, code: str = "GENERATION_DIGEST_INVALID") -> str:
    _require(is_digest(value), code)
    return value


def _require_nonempty_str(value: object, code: str) -> str:
    _require(type(value) is str and bool(value), code)
    return value


def _require_closed_dict(
    value: object,
    fields: frozenset[str],
    code: str,
) -> dict[str, Any]:
    _require(type(value) is dict and frozenset(value) == fields, code)
    return value


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        _require(key not in result, "GENERATION_RECORD_INVALID")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> Any:
    raise ValueError("GENERATION_RECORD_INVALID")


def parse_canonical_record_json(raw: bytes) -> dict[str, Any]:
    try:
        record = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    _require(type(record) is dict, "GENERATION_RECORD_INVALID")
    try:
        encoded = canonical_bytes(record)
    except ValueError as exc:
        raise ValueError("GENERATION_RECORD_INVALID") from exc
    _require(encoded == raw, "GENERATION_RECORD_INVALID")
    return record


def _validate_relocation_candidate(value: object) -> str | None:
    if value is None:
        return None
    _require(type(value) is str, "GENERATION_RECORD_INVALID")
    OccurrenceId(value)
    return value


def _parse_inventory_entry(raw_entry: object) -> InventoryEntry:
    entry = _require_closed_dict(raw_entry, _INVENTORY_ENTRY_FIELDS, "GENERATION_RECORD_INVALID")
    rel_path = _require_nonempty_str(entry["relative_path"], "GENERATION_RECORD_INVALID")
    for field in _ENTRY_STR_FIELDS:
        _require(type(entry[field]) is str, "GENERATION_RECORD_INVALID")
    size_bytes = entry["size_bytes"]
    modified_ns = entry["modified_ns"]
    _require(type(size_bytes) is int and size_bytes >= 0, "GENERATION_RECORD_INVALID")
    _require(type(modified_ns) is int, "GENERATION_RECORD_INVALID")
    sha256 = validate_digest(entry["sha256"], "GENERATION_RECORD_INVALID")
    reloc = _validate_relocation_candidate(entry["relocation_candidate_for"])
    return InventoryEntry(
        relative_path=rel_path,
        occurrence_id=entry["occurrence_id"],
        content_id=entry["content_id"],
        source_revision_id=entry["source_revision_id"],
        size_bytes=size_bytes,
        modified_ns=modified_ns,
        sha256=sha256,
        relocation_candidate_for=reloc,
    )


def _parse_inventory_issue(raw_issue: object) -> InventoryIssue:
    issue = _require_closed_dict(raw_issue, _INVENTORY_ISSUE_FIELDS, "GENERATION_RECORD_INVALID")
    path = _require_nonempty_str(issue["path"], "GENERATION_RECORD_INVALID")
    code = _require_nonempty_str(issue["code"], "GENERATION_RECORD_INVALID")
    return InventoryIssue(path=path, code=code)


def validate_inventory_payload(library_id: str, data: object) -> InventorySnapshot:
    payload = _require_closed_dict(data, _INVENTORY_SNAPSHOT_FIELDS, "GENERATION_RECORD_INVALID")
    _require(payload["library_id"] == library_id, "GENERATION_RECORD_INVALID")
    _require(type(payload["entries"]) is list, "GENERATION_RECORD_INVALID")
    _require(type(payload["issues"]) is list, "GENERATION_RECORD_INVALID")
    entries = tuple(_parse_inventory_entry(item) for item in payload["entries"])
    issues = tuple(_parse_inventory_issue(item) for item in payload["issues"])
    return InventorySnapshot(library_id, entries, issues)


def _verify_entry_derivation(
    library_id: str,
    namespace: uuid.UUID,
    entry: InventoryEntry,
    *,
    derive_revision_id=derive_source_revision_id,
) -> None:
    OccurrenceId(entry.occurrence_id)
    ContentId(entry.content_id)
    SourceRevisionId(entry.source_revision_id)
    expected_content_id = f"cnt_{uuid.uuid5(namespace, 'sha256:' + entry.sha256).hex}"
    _require(entry.content_id == expected_content_id, "SOURCE_REVISION_DERIVATION_MISMATCH")
    expected_revision_id = derive_revision_id(
        library_id,
        entry.occurrence_id,
        entry.sha256,
        entry.size_bytes,
        entry.modified_ns,
    )
    _require(entry.source_revision_id == expected_revision_id, "SOURCE_REVISION_DERIVATION_MISMATCH")


def verify_snapshot_compatibility(
    library_id: str,
    snapshot: InventorySnapshot,
    derivation_id: object,
    *,
    derive_revision_id=derive_source_revision_id,
) -> None:
    _require(derivation_id == SOURCE_REVISION_DERIVATION_ID, "SOURCE_REVISION_DERIVATION_UNSUPPORTED")
    LibraryId(library_id)
    _require(
        type(snapshot) is InventorySnapshot and snapshot.library_id == library_id,
        "GENERATION_RECORD_INVALID",
    )
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, library_id)
    for entry in snapshot.entries:
        _verify_entry_derivation(
            library_id,
            namespace,
            entry,
            derive_revision_id=derive_revision_id,
        )


def validate_sidecar_ref(
    raw_ref: object,
    subdir: str,
    expected_sha256: str,
) -> dict[str, Any]:
    ref = _require_closed_dict(raw_ref, _SIDECAR_REF_FIELDS, "GENERATION_RECORD_INVALID")
    sha256 = validate_digest(ref["sha256"], "GENERATION_RECORD_INVALID")
    _require(sha256 == expected_sha256, "GENERATION_MISMATCH")
    expected_rel = f"{subdir}/{expected_sha256}.json"
    _require(ref["relative_path"] == expected_rel, "GENERATION_RECORD_INVALID")
    byte_count = ref["byte_count"]
    _require(type(byte_count) is int and byte_count > 0, "GENERATION_RECORD_INVALID")
    return ref


def validate_v2_envelope(record: dict[str, Any]) -> str:
    is_v2 = (
        frozenset(record) == _PUBLICATION_RECORD_V2_FIELDS
        and record["schema_id"] == _PUBLICATION_RECORD_V2_SCHEMA
    )
    _require(is_v2, "GENERATION_SCHEMA_UNSUPPORTED")
    _require(
        record["source_revision_derivation_id"] == SOURCE_REVISION_DERIVATION_ID,
        "SOURCE_REVISION_DERIVATION_UNSUPPORTED",
    )
    return validate_digest(record["manifest_sha256"], "GENERATION_RECORD_INVALID")


def validate_v3_envelope(record: dict[str, Any]) -> str:
    is_v3 = (
        frozenset(record) == _PUBLICATION_RECORD_V3_FIELDS
        and record["schema_id"] == _PUBLICATION_RECORD_V3_SCHEMA
    )
    _require(is_v3, "GENERATION_SCHEMA_UNSUPPORTED")
    _require(
        record["source_revision_derivation_id"] == SOURCE_REVISION_DERIVATION_ID,
        "SOURCE_REVISION_DERIVATION_UNSUPPORTED",
    )
    return validate_digest(record["manifest_sha256"], "GENERATION_RECORD_INVALID")


def _require_not_v1(record: dict[str, Any]) -> None:
    _require(
        set(record) != _PUBLICATION_RECORD_V1_FIELDS and "schema_id" in record,
        "GENERATION_RECORD_INCOMPATIBLE_V1",
    )


def _validate_common_record_fields(record: dict[str, Any]) -> None:
    validate_digest(record["generation"], "GENERATION_RECORD_INVALID")
    _require_nonempty_str(record["revision"], "GENERATION_RECORD_INVALID")
    _require_nonempty_str(record["job_id"], "GENERATION_RECORD_INVALID")


def validate_v2_record(record: dict[str, Any]) -> dict[str, Any]:
    _require_not_v1(record)
    validate_v2_envelope(record)
    _validate_common_record_fields(record)
    _require(type(record["manifest"]) is dict, "GENERATION_RECORD_INVALID")
    return record


def validate_v3_record(record: dict[str, Any]) -> dict[str, Any]:
    _require_not_v1(record)
    manifest_sha = validate_v3_envelope(record)
    inventory_sha = validate_digest(record["inventory_sha256"], "GENERATION_RECORD_INVALID")
    _validate_common_record_fields(record)
    validate_sidecar_ref(record["manifest_ref"], "manifest", manifest_sha)
    validate_sidecar_ref(record["inventory_ref"], "inventory", inventory_sha)
    return record


def validate_publication_record(record: dict[str, Any]) -> dict[str, Any]:
    _require_not_v1(record)
    schema_id = record["schema_id"]
    if schema_id == _PUBLICATION_RECORD_V3_SCHEMA:
        return validate_v3_record(record)
    if schema_id == _PUBLICATION_RECORD_V2_SCHEMA:
        return validate_v2_record(record)
    raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")


def _v1_record_matches_manifest(
    record: dict[str, Any],
    token: str,
    manifest_sha256: str,
) -> bool:
    if token == manifest_sha256:
        return True
    manifest_obj = record.get("manifest")
    if type(manifest_obj) is not dict:
        return False
    return hashlib.sha256(canonical_bytes(manifest_obj)).hexdigest() == manifest_sha256


def classify_manifest_candidate(
    record: dict[str, Any],
    token: str,
    manifest_sha256: str,
) -> str:
    if set(record) == _PUBLICATION_RECORD_V1_FIELDS:
        return "V1_MATCH" if _v1_record_matches_manifest(record, token, manifest_sha256) else "NONE"
    if "schema_id" not in record:
        _require(token == manifest_sha256, "GENERATION_RECORD_INVALID")
        return "V1_MATCH"
    if record["schema_id"] == _PUBLICATION_RECORD_V3_SCHEMA:
        record_manifest_sha = validate_v3_envelope(record)
        return "V3_MATCH" if record_manifest_sha == manifest_sha256 else "NONE"
    record_manifest_sha = validate_v2_envelope(record)
    return "V2_MATCH" if record_manifest_sha == manifest_sha256 else "NONE"


def serialize_v2_record(
    inventory: InventorySnapshot,
    manifest: Any,
    identity: Any,
    job_id: str,
) -> tuple[bytes, str]:
    raw = canonical_bytes(dict(
        schema_id=_PUBLICATION_RECORD_V2_SCHEMA,
        source_revision_derivation_id=SOURCE_REVISION_DERIVATION_ID,
        manifest_sha256=manifest.sha256,
        inventory=asdict(inventory),
        generation=identity.video_generation_id,
        revision=identity.video_revision_id,
        job_id=job_id,
        manifest=json.loads(manifest.canonical_bytes),
    ))
    return raw, hashlib.sha256(raw).hexdigest()


def serialize_v3_record(
    inventory_ref: dict[str, Any],
    manifest_ref: dict[str, Any],
    identity: Any,
    job_id: str,
) -> tuple[bytes, str]:
    raw = canonical_bytes(dict(
        schema_id=_PUBLICATION_RECORD_V3_SCHEMA,
        source_revision_derivation_id=SOURCE_REVISION_DERIVATION_ID,
        manifest_sha256=manifest_ref["sha256"],
        manifest_ref=manifest_ref,
        inventory_sha256=inventory_ref["sha256"],
        inventory_ref=inventory_ref,
        generation=identity.video_generation_id,
        revision=identity.video_revision_id,
        job_id=job_id,
    ))
    return raw, hashlib.sha256(raw).hexdigest()
