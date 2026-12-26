"""Query-scoped manifest lookup maps and verified v1 occurrence cache."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import InventoryPayload
from . import source_adapter
from .reels_contracts import OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST
from .source_adapter import SourceManifestEntry

_SECURITY_ERROR_TOKENS = (
    "SYMLINK",
    "HARDLINK",
    "ESCAPE",
    "NOT_REGULAR_FILE",
    "NOT_DIRECTORY",
    "NUL_REFUSED",
    "FILENAME_INVALID",
    "IDENTITY_CHANGED",
    "MUTATED_DURING_READ",
)


def build_manifest_locator_map(
    entries: Sequence[SourceManifestEntry],
) -> Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]]:
    """Build an immutable exact-(source_path, source_sha256) lookup map."""
    grouped: dict[tuple[str, str], list[SourceManifestEntry]] = {}
    for entry in entries:
        key = (str(entry.source_path), entry.source_sha256)
        grouped.setdefault(key, []).append(entry)
    return MappingProxyType({key: tuple(items) for key, items in grouped.items()})


def build_manifest_sha256_map(
    entries: Sequence[SourceManifestEntry],
) -> Mapping[str, tuple[SourceManifestEntry, ...]]:
    """Build an immutable source_sha256 -> entries lookup map."""
    grouped: dict[str, list[SourceManifestEntry]] = {}
    for entry in entries:
        grouped.setdefault(entry.source_sha256, []).append(entry)
    return MappingProxyType({key: tuple(items) for key, items in grouped.items()})


def _is_security_file_error(exc: ValueError) -> bool:
    msg = str(exc)
    if not msg.startswith(("SOURCE_MANIFEST_", "MANIFEST_")):
        return False
    return any(token in msg for token in _SECURITY_ERROR_TOKENS)


def _row_entry_key(row: Any) -> tuple[str, str] | None:
    if not isinstance(row, dict):
        return None
    payload = row.get("payload")
    if not isinstance(payload, dict):
        return None
    rev_id = payload.get("revision_id")
    locator = payload.get("locator")
    if isinstance(rev_id, str) and isinstance(locator, str):
        return (rev_id, locator)
    return None


def _extract_entry_keys(records: list[Any]) -> frozenset[tuple[str, str]]:
    keys = (_row_entry_key(row) for row in records)
    return frozenset(key for key in keys if key is not None)


def _verify_row_digest(row: dict[str, Any]) -> None:
    try:
        matches = row.get("record_digest") == record_digest(row)
    except (TypeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if not matches:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


def _verify_source_records(records: list[Any]) -> None:
    for row in records:
        if not isinstance(row, dict):
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        if row.get("record_type") != "occurrence_revision":
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        if row.get("record_schema_version") != "gate0.v1":
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        _verify_row_digest(row)


def _parse_strict_json(text: str) -> Any:
    return json.loads(
        text,
        object_pairs_hook=source_adapter._reject_duplicate_keys,
        parse_constant=source_adapter._reject_non_finite_constant,
    )


def _parse_discovery_line(line: str) -> dict[str, Any]:
    try:
        row = _parse_strict_json(line)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if not isinstance(row, dict):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return row


def _parse_discovery_records(auth_raw: bytes) -> tuple[dict[str, Any], ...]:
    try:
        text = auth_raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    records: list[dict[str, Any]] = []
    for line in text.splitlines():
        if line.strip():
            row = _parse_discovery_line(line)
            _verify_row_digest(row)
            records.append(row)
    return tuple(records)


def _read_discovery_authorizations(
    sm_path: Path, allowed_root: str | Path | None
) -> tuple[bool, tuple[dict[str, Any], ...]]:
    auth_path = sm_path.parent / "discovery_authorizations.jsonl"
    try:
        auth_raw = source_adapter._read_regular_file_bytes(
            auth_path,
            allowed_root=allowed_root,
            code_prefix="DISCOVERY_AUTH",
        )
    except FileNotFoundError:
        return False, ()
    except (OSError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    return True, _parse_discovery_records(auth_raw)


def _auth_id_for_row(row: dict[str, Any]) -> Any:
    payload = row.get("payload")
    if isinstance(payload, dict):
        return payload.get("discovery_authorization_id")
    return None


def _auth_map(discovery_records: tuple[dict[str, Any], ...]) -> dict[Any, dict[str, Any]]:
    result: dict[Any, dict[str, Any]] = {}
    for row in discovery_records:
        if isinstance(row.get("payload"), dict):
            result[_auth_id_for_row(row)] = row
    return result


def _ordered_auth_records(
    source_records: tuple[dict[str, Any], ...],
    discovery_records: tuple[dict[str, Any], ...],
) -> list[dict[str, Any]] | None:
    auth_by_id = _auth_map(discovery_records)
    ordered: list[dict[str, Any]] = []
    for row in source_records:
        if not isinstance(row.get("payload"), dict):
            continue
        matched = auth_by_id.get(_auth_id_for_row(row))
        if matched is None:
            return None
        ordered.append(matched)
    return ordered if ordered else None


def _compute_inventory_digests(
    source_records: tuple[dict[str, Any], ...],
    discovery_records: tuple[dict[str, Any], ...],
    policy_decision_id: str,
) -> frozenset[str]:
    direct_body = {
        "source_records": list(source_records),
        "discovery_records": list(discovery_records),
        "policy_decision_id": policy_decision_id,
    }
    digests = {digest_bytes(canonical_bytes(direct_body))}
    ordered_auth = _ordered_auth_records(source_records, discovery_records)
    if ordered_auth is not None:
        alt_body = {
            "source_records": list(source_records),
            "discovery_records": ordered_auth,
            "policy_decision_id": policy_decision_id,
        }
        digests.add(digest_bytes(canonical_bytes(alt_body)))
    return frozenset(digests)


def _verify_payload_binding(
    entry: SourceManifestEntry, verified: _VerifiedSourceManifest
) -> bool:
    if entry.inventory_payload_digest is None:
        return False
    if verified.payload_digest != entry.inventory_payload_digest:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if entry.inventory_artifact_id is not None and verified.artifact_id != entry.inventory_artifact_id:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return True


def _verify_inventory_binding(
    entry: SourceManifestEntry, verified: _VerifiedSourceManifest
) -> bool:
    if not verified.auth_exists:
        return False
    if not verified.matches_inventory_digest(entry.policy_decision_ref, entry.inventory_digest):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return True


@dataclass(frozen=True)
class _ParsedSourceManifest:
    sm_path: Path
    doc: dict[str, Any]
    entry_keys: frozenset[tuple[str, str]]


@dataclass
class _VerifiedSourceManifest:
    records: tuple[dict[str, Any], ...]
    revision_ids: frozenset[str]
    payload_digest: str
    artifact_id: str
    auth_exists: bool
    discovery_records: tuple[dict[str, Any], ...]
    _digests_by_policy: dict[str, frozenset[str]] = field(default_factory=dict)

    def matches_inventory_digest(
        self, policy_decision_id: str, expected_digest: str
    ) -> bool:
        digests = self._digests_by_policy.get(policy_decision_id)
        if digests is None:
            digests = _compute_inventory_digests(
                self.records, self.discovery_records, policy_decision_id
            )
            self._digests_by_policy[policy_decision_id] = digests
        return expected_digest in digests


class QueryScopedSourceManifestCache:
    """Per-query cache for verified Gate-0 source manifests and entry occurrences.

    Instances are strictly scoped to a single ``retrieve_multi_source`` call and
    must never be shared across separate queries.
    """

    def __init__(self, *, allowed_root: str | Path | None = None) -> None:
        self._allowed_root = allowed_root
        self._parsed: dict[str, _ParsedSourceManifest | None] = {}
        self._verified: dict[str, _VerifiedSourceManifest] = {}
        self._entry_occurrences: dict[
            tuple[str, str, str, str],
            tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]],
        ] = {}

    def _load_parsed(self, source_manifest_path: str | Path) -> _ParsedSourceManifest | None:
        sm_key = os.fspath(source_manifest_path)
        if sm_key not in self._parsed:
            self._parsed[sm_key] = self._read_and_parse(source_manifest_path, sm_key)
        return self._parsed[sm_key]

    def _read_and_parse(
        self, source_manifest_path: str | Path, sm_key: str
    ) -> _ParsedSourceManifest | None:
        doc = self._read_manifest_json(source_manifest_path)
        if not isinstance(doc, dict) or not isinstance(doc.get("records"), list):
            return None
        return _ParsedSourceManifest(
            sm_path=Path(sm_key),
            doc=doc,
            entry_keys=_extract_entry_keys(doc["records"]),
        )

    def _read_manifest_json(self, source_manifest_path: str | Path) -> Any:
        try:
            raw = source_adapter._read_regular_file_bytes(
                source_manifest_path,
                allowed_root=self._allowed_root,
                code_prefix="SOURCE_MANIFEST",
            )
            return _parse_strict_json(raw.decode("utf-8"))
        except ValueError as exc:
            if _is_security_file_error(exc):
                raise
            return None
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return None

    def _get_verified(
        self, sm_key: str, parsed: _ParsedSourceManifest
    ) -> _VerifiedSourceManifest:
        cached = self._verified.get(sm_key)
        if cached is not None:
            return cached
        verified = self._build_verified(parsed)
        self._verified[sm_key] = verified
        return verified

    def _build_verified(self, parsed: _ParsedSourceManifest) -> _VerifiedSourceManifest:
        doc = parsed.doc
        if set(doc) != {"records", "revision_ids"} or not isinstance(doc["revision_ids"], list):
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        _verify_source_records(doc["records"])
        payload_digest = digest_bytes(canonical_bytes(doc))
        artifact_id = opaque_id(
            "artifact", {"type": "source_manifest.json", "digest": payload_digest}
        )
        auth_exists, discovery_records = _read_discovery_authorizations(
            parsed.sm_path, self._allowed_root
        )
        revision_ids = frozenset(item for item in doc["revision_ids"] if isinstance(item, str))
        return _VerifiedSourceManifest(
            records=tuple(doc["records"]),
            revision_ids=revision_ids,
            payload_digest=payload_digest,
            artifact_id=artifact_id,
            auth_exists=auth_exists,
            discovery_records=discovery_records,
        )

    def _recover_from_source_manifest(
        self, entry: SourceManifestEntry, source_manifest_path: str | Path
    ) -> str | None:
        parsed = self._load_parsed(source_manifest_path)
        if parsed is None or (entry.revision_id, str(entry.source_path)) not in parsed.entry_keys:
            return None
        verified = self._get_verified(os.fspath(source_manifest_path), parsed)
        if entry.revision_id not in verified.revision_ids:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        has_binding = _verify_payload_binding(entry, verified) | _verify_inventory_binding(entry, verified)
        if not has_binding:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return source_adapter._extract_verified_occurrence_id(
            entry, verified.records, verified.discovery_records
        )

    def resolve_entry_occurrence(
        self,
        entry: SourceManifestEntry,
        *,
        inventory_payloads: Sequence[InventoryPayload],
        source_manifest_paths: Sequence[str | Path],
    ) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
        entry_key = (
            entry.revision_id,
            str(entry.source_path),
            entry.source_sha256,
            entry.inventory_digest,
        )
        cached = self._entry_occurrences.get(entry_key)
        if cached is not None:
            return cached
        result = self._resolve_uncached(
            entry,
            inventory_payloads=inventory_payloads,
            source_manifest_paths=source_manifest_paths,
        )
        self._entry_occurrences[entry_key] = result
        return result

    def _resolve_uncached(
        self,
        entry: SourceManifestEntry,
        *,
        inventory_payloads: Sequence[InventoryPayload],
        source_manifest_paths: Sequence[str | Path],
    ) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
        if entry.occurrence_id is not None:
            occ_id = source_adapter._validate_occurrence_id(
                entry.occurrence_id,
                revision_id=entry.revision_id,
                source_sha256=entry.source_sha256,
            )
            return occ_id, "VERIFIED"
        recovered = self._collect_from_payloads(entry, inventory_payloads)
        recovered.extend(self._collect_from_manifests(entry, source_manifest_paths))
        if not recovered:
            return None, "NOT_RECORDED_IN_V1_MANIFEST"
        unique = set(recovered)
        if len(unique) != 1:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return next(iter(unique)), "VERIFIED"

    def _collect_from_payloads(
        self, entry: SourceManifestEntry, inventory_payloads: Sequence[InventoryPayload]
    ) -> list[str]:
        recovered: list[str] = []
        for payload in inventory_payloads:
            if type(payload) is InventoryPayload and source_adapter._entry_matches_inventory_payload(
                entry, payload
            ):
                recovered.append(
                    source_adapter.recover_occurrence_id_from_inventory_payload(entry, payload)
                )
        return recovered

    def _collect_from_manifests(
        self, entry: SourceManifestEntry, source_manifest_paths: Sequence[str | Path]
    ) -> list[str]:
        recovered: list[str] = []
        for sm_path in source_manifest_paths:
            occ_id = self._recover_from_source_manifest(entry, sm_path)
            if occ_id is not None:
                recovered.append(occ_id)
        return recovered
