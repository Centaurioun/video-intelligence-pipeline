"""Pure verification helpers for v1 source_manifest.json and discovery authorizations."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
import json
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, opaque_id
from .reels_contracts import OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST
from .source_adapter import (
    SourceManifestEntry,
    _reject_duplicate_keys,
    _reject_non_finite_constant,
    _validate_occurrence_id,
    _verify_inventory_records_and_digest,
)


@dataclass
class _VerifiedSourceManifestState:
    records: tuple[Any, ...]
    revision_ids: frozenset[str]
    payload_digest: str
    artifact_id: str
    auth_exists: bool
    discovery_records: tuple[dict[str, Any], ...]
    auth_by_id: dict[str, tuple[dict[str, Any], ...]]
    inventory_digest_checks: dict[tuple[str, str], bool] = field(default_factory=dict)


def _group_by_key(
    rows: Sequence[Any],
    extractor: Callable[[Any], tuple[Any, dict[str, Any]] | None],
) -> dict[Any, tuple[dict[str, Any], ...]]:
    grouped: dict[Any, list[dict[str, Any]]] = {}
    for row in rows:
        pair = extractor(row)
        if pair is not None:
            grouped.setdefault(pair[0], []).append(pair[1])
    return {key: tuple(items) for key, items in grouped.items()}


def _extract_record_key(row: Any) -> tuple[tuple[str, str], dict[str, Any]] | None:
    payload = row.get("payload") if isinstance(row, dict) else None
    if not isinstance(payload, dict):
        return None
    rev_id, locator = payload.get("revision_id"), payload.get("locator")
    if all((isinstance(rev_id, str), isinstance(locator, str))):
        return (rev_id, locator), payload
    return None


def _extract_auth_key(row: Any) -> tuple[str, dict[str, Any]] | None:
    payload = row.get("payload") if isinstance(row, dict) else None
    auth_id = payload.get("discovery_authorization_id") if isinstance(payload, dict) else None
    if isinstance(auth_id, str):
        return auth_id, payload
    return None


def _index_source_records(
    records: Sequence[Any],
) -> dict[tuple[str, str], tuple[dict[str, Any], ...]]:
    return _group_by_key(records, _extract_record_key)


def _safe_record_digest(row: dict[str, Any]) -> str:
    try:
        return record_digest(row)
    except (TypeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc


def _verify_one_source_record(row: Any) -> None:
    if not isinstance(row, dict):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    valid = (
        row.get("record_type") == "occurrence_revision",
        row.get("record_schema_version") == "gate0.v1",
        row.get("record_digest") == _safe_record_digest(row),
    )
    if not all(valid):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


def _parse_discovery_row(line: str) -> dict[str, Any]:
    try:
        row = json.loads(
            line,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except (json.JSONDecodeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if not isinstance(row, dict):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return row


def _parse_discovery_jsonl(auth_raw: bytes) -> tuple[dict[str, Any], ...]:
    try:
        lines = auth_raw.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    return tuple(_parse_discovery_row(line) for line in lines if line.strip())


def _require_manifest_lists(doc: Any) -> tuple[list[Any], list[Any]]:
    if not isinstance(doc, dict):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    records = doc.get("records")
    revision_ids = doc.get("revision_ids")
    valid = (
        set(doc) == {"records", "revision_ids"},
        isinstance(records, list),
        isinstance(revision_ids, list),
    )
    if not all(valid):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return records, revision_ids


def _build_verified_state(
    doc: Any,
    auth_exists: bool,
    discovery_records: tuple[dict[str, Any], ...],
) -> _VerifiedSourceManifestState:
    records, revision_ids = _require_manifest_lists(doc)
    for row in records:
        _verify_one_source_record(row)
    payload_digest = digest_bytes(canonical_bytes(doc))
    artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": payload_digest})
    return _VerifiedSourceManifestState(
        records=tuple(records),
        revision_ids=frozenset(item for item in revision_ids if isinstance(item, str)),
        payload_digest=payload_digest,
        artifact_id=artifact_id,
        auth_exists=auth_exists,
        discovery_records=discovery_records,
        auth_by_id=_group_by_key(discovery_records, _extract_auth_key),
    )


def _check_payload_binding(entry: SourceManifestEntry, state: _VerifiedSourceManifestState) -> bool:
    if entry.inventory_payload_digest is None:
        return False
    valid = (
        state.payload_digest == entry.inventory_payload_digest,
        entry.inventory_artifact_id in (None, state.artifact_id),
    )
    if not all(valid):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return True


def _check_inventory_binding(entry: SourceManifestEntry, state: _VerifiedSourceManifestState) -> bool:
    if not state.auth_exists:
        return False
    cache_key = (entry.policy_decision_ref, entry.inventory_digest)
    verified = state.inventory_digest_checks.get(cache_key)
    if verified is None:
        verified = _verify_inventory_records_and_digest(
            state.records,
            state.discovery_records,
            entry.policy_decision_ref,
            entry.inventory_digest,
            allow_legacy_unsorted_digest=True,
        )
        state.inventory_digest_checks[cache_key] = verified
    if not verified:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return True


def _verify_record_matches_entry(entry: SourceManifestEntry, rec: dict[str, Any]) -> None:
    custody = rec.get("custody")
    custody_state = custody.get("state") if isinstance(custody, dict) else None
    actual = (rec.get("content_id"), rec.get("content_digest"), custody_state)
    expected = (entry.content_id, entry.source_sha256, entry.custody_state)
    if actual != expected:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


def _validate_record_occurrence_id(entry: SourceManifestEntry, rec: dict[str, Any]) -> str:
    try:
        return _validate_occurrence_id(
            rec.get("occurrence_id"),
            revision_id=entry.revision_id,
            source_sha256=entry.source_sha256,
        )
    except ValueError as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc


def _single_auth_record(
    rec: dict[str, Any], auth_by_id: Mapping[str, tuple[dict[str, Any], ...]]
) -> dict[str, Any]:
    auth_id = rec.get("discovery_authorization_id")
    if not isinstance(auth_id, str):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    matching = auth_by_id.get(auth_id, ())
    if len(matching) != 1:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return matching[0]


def _verify_discovery_scope(
    entry: SourceManifestEntry,
    rec: dict[str, Any],
    occ_id: str,
    auth_by_id: Mapping[str, tuple[dict[str, Any], ...]],
) -> None:
    auth = _single_auth_record(rec, auth_by_id)
    in_scope = (
        occ_id in auth.get("occurrence_scope", ()),
        str(entry.source_path) in auth.get("locator_scope", ()),
        auth.get("policy_decision_id") == entry.policy_decision_ref,
    )
    if not all(in_scope):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


def _verify_and_extract_occurrence(
    entry: SourceManifestEntry,
    matches: tuple[dict[str, Any], ...],
    state: _VerifiedSourceManifestState,
) -> str:
    if not all((entry.revision_id in state.revision_ids, len(matches) == 1)):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    bound = (_check_payload_binding(entry, state), _check_inventory_binding(entry, state))
    if not any(bound):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    rec = matches[0]
    _verify_record_matches_entry(entry, rec)
    occ_id = _validate_record_occurrence_id(entry, rec)
    if state.discovery_records:
        _verify_discovery_scope(entry, rec, occ_id, state.auth_by_id)
    return occ_id
