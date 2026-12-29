"""Low-complexity publication record parsing, validation, and serialization helpers."""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Iterator
import uuid

from gate0.canonical_json import canonical_bytes
from ._personal_library_streaming import (
    DEFAULT_MAX_MANIFEST_BYTES,
    DEFAULT_MAX_RECORD_BYTES,
    SidecarRef,
    read_verified_jsonl_sidecar,
    write_canonical_jsonl_sidecar,
)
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


def validate_v2_record(record: dict[str, Any]) -> dict[str, Any]:
    _require(
        set(record) != _PUBLICATION_RECORD_V1_FIELDS and "schema_id" in record,
        "GENERATION_RECORD_INCOMPATIBLE_V1",
    )
    validate_v2_envelope(record)
    validate_digest(record["generation"], "GENERATION_RECORD_INVALID")
    _require_nonempty_str(record["revision"], "GENERATION_RECORD_INVALID")
    _require_nonempty_str(record["job_id"], "GENERATION_RECORD_INVALID")
    _require(type(record["manifest"]) is dict, "GENERATION_RECORD_INVALID")
    return record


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
    record_manifest_sha = validate_v2_envelope(record)
    return "V2_MATCH" if record_manifest_sha == manifest_sha256 else "NONE"


def serialize_v2_record(
    inventory: InventorySnapshot,
    manifest: Any,
    identity: Any,
    job_id: str,
) -> tuple[bytes, str]:
    manifest_payload = (
        json.loads(manifest.canonical_bytes)
        if manifest.canonical_bytes
        else manifest_to_dict(manifest)
    )
    raw = canonical_bytes(dict(
        schema_id=_PUBLICATION_RECORD_V2_SCHEMA,
        source_revision_derivation_id=SOURCE_REVISION_DERIVATION_ID,
        manifest_sha256=manifest.sha256,
        inventory=asdict(inventory),
        generation=identity.video_generation_id,
        revision=identity.video_revision_id,
        job_id=job_id,
        manifest=manifest_payload,
    ))
    return raw, hashlib.sha256(raw).hexdigest()


_SIDECAR_REF_FIELDS = frozenset({"relative_path", "sha256", "byte_count", "line_count"})
_INVENTORY_SIDECAR_FIELDS = frozenset({"library_id", "entries_sidecar", "issues"})
_MANIFEST_SIDECAR_FIELDS = frozenset({
    "schema_id", "generation_id", "library_id", "inventory_id",
    "inventory_revision_id", "inventory_sha256", "inventory_state",
    "coverage_state", "occurrences_sidecar", "artifacts",
})
_INCLUDED_LINE_FIELDS = frozenset({"kind", "occurrence_id"})
_EXCLUDED_LINE_FIELDS = frozenset({"kind", "occurrence_id", "reason_code"})


def parse_sidecar_ref(data: object, expected_subdir: str) -> SidecarRef:
    raw = _require_closed_dict(data, _SIDECAR_REF_FIELDS, "GENERATION_RECORD_INVALID")
    sha256 = validate_digest(raw["sha256"], "GENERATION_RECORD_INVALID")
    expected_rel = f"{expected_subdir}/{sha256}.jsonl"
    _require(raw["relative_path"] == expected_rel, "GENERATION_RECORD_INVALID")
    byte_count = raw["byte_count"]
    line_count = raw["line_count"]
    _require(type(byte_count) is int and byte_count >= 0, "GENERATION_RECORD_INVALID")
    _require(type(line_count) is int and line_count >= 0, "GENERATION_RECORD_INVALID")
    return SidecarRef(expected_rel, sha256, byte_count, line_count)


def load_inventory_from_record(
    directory: Path,
    library_id: str,
    data: object,
) -> tuple[InventorySnapshot, dict[str, tuple[int, int, int, int, int]]]:
    if type(data) is dict and "entries_sidecar" in data:
        payload = _require_closed_dict(data, _INVENTORY_SIDECAR_FIELDS, "GENERATION_RECORD_INVALID")
        _require(payload["library_id"] == library_id, "GENERATION_RECORD_INVALID")
        _require(type(payload["issues"]) is list, "GENERATION_RECORD_INVALID")
        ref = parse_sidecar_ref(payload["entries_sidecar"], "inventory")
        raw_entries, fstat_info = read_verified_jsonl_sidecar(directory, "inventory", ref)
        entries = tuple(_parse_inventory_entry(item) for item in raw_entries)
        issues = tuple(_parse_inventory_issue(item) for item in payload["issues"])
        return InventorySnapshot(library_id, entries, issues), {ref.relative_path: fstat_info}
    return validate_inventory_payload(library_id, data), {}


def _append_occurrence_line(
    line: dict[str, Any],
    included: list[str],
    excluded: list[dict[str, str]],
) -> None:
    kind = line.get("kind")
    if kind == "included":
        _require(frozenset(line) == _INCLUDED_LINE_FIELDS, "GENERATION_RECORD_INVALID")
        included.append(_require_nonempty_str(line["occurrence_id"], "GENERATION_RECORD_INVALID"))
        return
    if kind == "excluded":
        _require(frozenset(line) == _EXCLUDED_LINE_FIELDS, "GENERATION_RECORD_INVALID")
        occ_id = _require_nonempty_str(line["occurrence_id"], "GENERATION_RECORD_INVALID")
        reason = _require_nonempty_str(line["reason_code"], "GENERATION_RECORD_INVALID")
        excluded.append({"occurrence_id": occ_id, "reason_code": reason})
        return
    raise ValueError("GENERATION_RECORD_INVALID")


def load_manifest_from_record(
    directory: Path,
    data: object,
) -> tuple[dict[str, Any], dict[str, tuple[int, int, int, int, int]], bool]:
    if type(data) is dict and "occurrences_sidecar" in data:
        header = _require_closed_dict(data, _MANIFEST_SIDECAR_FIELDS, "GENERATION_RECORD_INVALID")
        ref = parse_sidecar_ref(header["occurrences_sidecar"], "manifest")
        raw_lines, fstat_info = read_verified_jsonl_sidecar(directory, "manifest", ref)
        included: list[str] = []
        excluded: list[dict[str, str]] = []
        for line in raw_lines:
            _append_occurrence_line(line, included, excluded)
        manifest_dict = {k: v for k, v in header.items() if k != "occurrences_sidecar"}
        manifest_dict["included_occurrence_ids"] = included
        manifest_dict["excluded_occurrences"] = excluded
        return manifest_dict, {ref.relative_path: fstat_info}, True
    _require(type(data) is dict, "GENERATION_RECORD_INVALID")
    return data, {}, False


def manifest_to_dict(manifest: Any) -> dict[str, Any]:
    return {
        "schema_id": "vip.personal-local.library-generation-manifest.v1",
        "generation_id": manifest.generation_id,
        "library_id": manifest.library_id,
        "inventory_id": manifest.inventory_id,
        "inventory_revision_id": manifest.inventory_revision_id,
        "inventory_sha256": manifest.inventory_sha256,
        "inventory_state": "VERIFIED",
        "coverage_state": manifest.coverage_state,
        "included_occurrence_ids": list(manifest.included_occurrence_ids),
        "excluded_occurrences": [
            {"occurrence_id": occ_id, "reason_code": reason}
            for occ_id, reason in manifest.excluded_occurrences
        ],
        "artifacts": [
            {
                "artifact_id": art.artifact_id,
                "kind": art.kind,
                "relative_path": art.relative_path,
                "sha256": art.sha256,
                "byte_count": art.byte_count,
            }
            for art in manifest.artifacts
        ],
    }


def _iter_inventory_entry_dicts(inventory: InventorySnapshot) -> Iterator[dict[str, Any]]:
    for entry in inventory.entries:
        yield {
            "relative_path": entry.relative_path,
            "occurrence_id": entry.occurrence_id,
            "content_id": entry.content_id,
            "source_revision_id": entry.source_revision_id,
            "size_bytes": entry.size_bytes,
            "modified_ns": entry.modified_ns,
            "sha256": entry.sha256,
            "relocation_candidate_for": entry.relocation_candidate_for,
        }


def _iter_manifest_occurrence_lines(manifest: Any) -> Iterator[dict[str, Any]]:
    for occ_id in manifest.included_occurrence_ids:
        yield {"kind": "included", "occurrence_id": occ_id}
    for occ_id, reason in manifest.excluded_occurrences:
        yield {"kind": "excluded", "occurrence_id": occ_id, "reason_code": reason}


def _build_manifest_sidecar_header(manifest: Any, ref: SidecarRef) -> dict[str, Any]:
    header = manifest_to_dict(manifest)
    header.pop("included_occurrence_ids")
    header.pop("excluded_occurrences")
    header["occurrences_sidecar"] = ref.to_dict()
    return header


def serialize_v2_sidecar_record(
    directory: Path,
    inventory: InventorySnapshot,
    manifest: Any,
    identity_and_job: tuple[Any, str],
) -> tuple[bytes, str]:
    """Spill bulk inventory entries and manifest occurrence lists to JSONL sidecars."""
    identity, job_id = identity_and_job
    inv_ref = write_canonical_jsonl_sidecar(
        directory, "inventory", _iter_inventory_entry_dicts(inventory)
    )
    man_ref = write_canonical_jsonl_sidecar(
        directory, "manifest", _iter_manifest_occurrence_lines(manifest)
    )
    inventory_header = {
        "library_id": inventory.library_id,
        "entries_sidecar": inv_ref.to_dict(),
        "issues": [{"path": issue.path, "code": issue.code} for issue in inventory.issues],
    }
    raw = canonical_bytes(dict(
        schema_id=_PUBLICATION_RECORD_V2_SCHEMA,
        source_revision_derivation_id=SOURCE_REVISION_DERIVATION_ID,
        manifest_sha256=manifest.sha256,
        inventory=inventory_header,
        generation=identity.video_generation_id,
        revision=identity.video_revision_id,
        job_id=job_id,
        manifest=_build_manifest_sidecar_header(manifest, man_ref),
    ))
    return raw, hashlib.sha256(raw).hexdigest()


def serialize_publication_record(
    directory: Path,
    payload: tuple[InventorySnapshot, Any, Any, str],
    limits: tuple[int, int],
    *,
    allow_sidecars: bool,
) -> tuple[bytes, str]:
    """Serialize a v2 publication record inline when small, or spill to sidecars."""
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
