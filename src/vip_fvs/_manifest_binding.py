"""Manifest lookup binding and call-scoped v1 occurrence verification cache."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from typing import Any, Literal

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import InventoryPayload
from .reels_contracts import OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST
from .source_adapter import (
    IndexedMultiSourceManifest,
    MultiSourceManifest,
    SourceManifestEntry,
    _build_manifest_lookup_maps,
    _entry_matches_inventory_payload,
    _read_regular_file_bytes,
    _reject_duplicate_keys,
    _reject_non_finite_constant,
    _validate_occurrence_id,
    _verify_inventory_records_and_digest,
    recover_occurrence_id_from_inventory_payload,
)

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


@dataclass(frozen=True)
class ManifestLookupView:
    """Per-call O(1) lookup view over a MultiSourceManifest or IndexedMultiSourceManifest."""

    manifest: MultiSourceManifest
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]]
    entries_by_sha256: Mapping[str, tuple[SourceManifestEntry, ...]]


def resolve_manifest_lookup(
    manifest: MultiSourceManifest | IndexedMultiSourceManifest,
) -> ManifestLookupView:
    """Validate manifest input and return an O(1) lookup view."""
    if isinstance(manifest, IndexedMultiSourceManifest):
        return _resolve_indexed_manifest(manifest)
    if isinstance(manifest, MultiSourceManifest):
        by_loc_sha, by_sha = _build_manifest_lookup_maps(manifest.entries)
        return ManifestLookupView(
            manifest=manifest,
            entries_by_locator_and_sha256=by_loc_sha,
            entries_by_sha256=by_sha,
        )
    raise TypeError("manifest must be MultiSourceManifest or IndexedMultiSourceManifest")


def _resolve_indexed_manifest(indexed: IndexedMultiSourceManifest) -> ManifestLookupView:
    underlying = indexed.manifest
    if not isinstance(underlying, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest or IndexedMultiSourceManifest")
    if indexed.manifest_digest != underlying.manifest_digest:
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_MISMATCH")
    if not isinstance(indexed.entries_by_locator_and_sha256, Mapping):
        raise TypeError("entries_by_locator_and_sha256 must be a Mapping")
    if not isinstance(indexed.entries_by_sha256, Mapping):
        raise TypeError("entries_by_sha256 must be a Mapping")
    return ManifestLookupView(
        manifest=underlying,
        entries_by_locator_and_sha256=indexed.entries_by_locator_and_sha256,
        entries_by_sha256=indexed.entries_by_sha256,
    )


def _is_source_manifest_security_error(exc: ValueError) -> bool:
    msg = str(exc)
    if not msg.startswith(("SOURCE_MANIFEST_", "MANIFEST_")):
        return False
    return any(token in msg for token in _SECURITY_ERROR_TOKENS)


def _extract_record_key(row: Any) -> tuple[tuple[str, str], dict[str, Any]] | None:
    if not isinstance(row, dict):
        return None
    payload = row.get("payload")
    if not isinstance(payload, dict):
        return None
    rev_id = payload.get("revision_id")
    locator = payload.get("locator")
    if isinstance(rev_id, str) and isinstance(locator, str):
        return (rev_id, locator), payload
    return None


def _index_source_records(records: Sequence[Any]) -> dict[tuple[str, str], tuple[dict[str, Any], ...]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in records:
        extracted = _extract_record_key(row)
        if extracted is not None:
            grouped.setdefault(extracted[0], []).append(extracted[1])
    return {key: tuple(items) for key, items in grouped.items()}


def _index_discovery_records(
    discovery_records: Sequence[dict[str, Any]],
) -> dict[str, tuple[dict[str, Any], ...]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in discovery_records:
        payload = row.get("payload")
        auth_id = payload.get("discovery_authorization_id") if isinstance(payload, dict) else None
        if isinstance(auth_id, str):
            grouped.setdefault(auth_id, []).append(payload)
    return {key: tuple(items) for key, items in grouped.items()}


def _verify_one_source_record(row: Any) -> None:
    if not isinstance(row, dict):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if (
        row.get("record_type") != "occurrence_revision"
        or row.get("record_schema_version") != "gate0.v1"
    ):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    try:
        expected = record_digest(row)
    except (TypeError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    if row.get("record_digest") != expected:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


def _verify_source_record_envelopes(records: Sequence[Any]) -> None:
    for row in records:
        _verify_one_source_record(row)


def _read_discovery_authorizations_once(
    sm_path: Path, allowed_root: str | Path | None
) -> tuple[bool, tuple[dict[str, Any], ...]]:
    auth_path = sm_path.parent / "discovery_authorizations.jsonl"
    try:
        auth_raw = _read_regular_file_bytes(
            auth_path, allowed_root=allowed_root, code_prefix="DISCOVERY_AUTH"
        )
    except FileNotFoundError:
        return False, ()
    except (OSError, ValueError) as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    return True, _parse_discovery_jsonl(auth_raw)


def _parse_discovery_jsonl(auth_raw: bytes) -> tuple[dict[str, Any], ...]:
    records: list[dict[str, Any]] = []
    try:
        lines = auth_raw.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST) from exc
    for line in lines:
        if not line.strip():
            continue
        records.append(_parse_discovery_row(line))
    return tuple(records)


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


@dataclass
class _LoadedSourceManifest:
    sm_path: Path
    doc: dict[str, Any] | None = None
    records_by_key: dict[tuple[str, str], tuple[dict[str, Any], ...]] = field(default_factory=dict)
    security_error: ValueError | None = None
    verified_state: _VerifiedSourceManifestState | None = None
    verification_error: ValueError | None = None


def _load_source_manifest_once(
    source_manifest_path: str | Path, allowed_root: str | Path | None
) -> _LoadedSourceManifest:
    sm_path = Path(os.fspath(source_manifest_path))
    try:
        raw = _read_regular_file_bytes(
            sm_path, allowed_root=allowed_root, code_prefix="SOURCE_MANIFEST"
        )
        doc = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_non_finite_constant,
        )
    except ValueError as exc:
        if _is_source_manifest_security_error(exc):
            return _LoadedSourceManifest(sm_path=sm_path, security_error=exc)
        return _LoadedSourceManifest(sm_path=sm_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _LoadedSourceManifest(sm_path=sm_path)
    if not isinstance(doc, dict) or not isinstance(doc.get("records"), list):
        return _LoadedSourceManifest(sm_path=sm_path)
    return _LoadedSourceManifest(
        sm_path=sm_path,
        doc=doc,
        records_by_key=_index_source_records(doc["records"]),
    )


def _verify_source_manifest_once(
    loaded: _LoadedSourceManifest, allowed_root: str | Path | None
) -> _VerifiedSourceManifestState:
    if loaded.verified_state is not None:
        return loaded.verified_state
    if loaded.verification_error is not None:
        raise loaded.verification_error
    try:
        state = _build_verified_state(loaded, allowed_root)
    except ValueError as exc:
        loaded.verification_error = exc
        raise
    loaded.verified_state = state
    return state


def _build_verified_state(
    loaded: _LoadedSourceManifest, allowed_root: str | Path | None
) -> _VerifiedSourceManifestState:
    doc = loaded.doc
    if not isinstance(doc, dict) or set(doc) != {"records", "revision_ids"}:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    records = doc["records"]
    revision_ids = doc["revision_ids"]
    if not isinstance(records, list) or not isinstance(revision_ids, list):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    _verify_source_record_envelopes(records)
    payload_digest = digest_bytes(canonical_bytes(doc))
    artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": payload_digest})
    auth_exists, discovery_records = _read_discovery_authorizations_once(loaded.sm_path, allowed_root)
    return _VerifiedSourceManifestState(
        records=tuple(records),
        revision_ids=frozenset(item for item in revision_ids if isinstance(item, str)),
        payload_digest=payload_digest,
        artifact_id=artifact_id,
        auth_exists=auth_exists,
        discovery_records=discovery_records,
        auth_by_id=_index_discovery_records(discovery_records),
    )


def _check_payload_binding(entry: SourceManifestEntry, state: _VerifiedSourceManifestState) -> bool:
    if entry.inventory_payload_digest is None:
        return False
    if state.payload_digest != entry.inventory_payload_digest:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if entry.inventory_artifact_id is not None and state.artifact_id != entry.inventory_artifact_id:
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
        )
        state.inventory_digest_checks[cache_key] = verified
    if not verified:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return True


def _extract_occurrence_from_verified(
    entry: SourceManifestEntry,
    matches: tuple[dict[str, Any], ...],
    state: _VerifiedSourceManifestState,
) -> str:
    if len(matches) != 1:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    rec = matches[0]
    _verify_record_matches_entry(entry, rec)
    occ_id = _validate_record_occurrence_id(entry, rec)
    if state.discovery_records:
        _verify_discovery_scope(entry, rec, occ_id, state.auth_by_id)
    return occ_id


def _verify_record_matches_entry(entry: SourceManifestEntry, rec: dict[str, Any]) -> None:
    if rec.get("content_id") != entry.content_id:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if rec.get("content_digest") != entry.source_sha256:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    custody = rec.get("custody")
    if not isinstance(custody, dict) or custody.get("state") != entry.custody_state:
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


def _verify_discovery_scope(
    entry: SourceManifestEntry,
    rec: dict[str, Any],
    occ_id: str,
    auth_by_id: Mapping[str, tuple[dict[str, Any], ...]],
) -> None:
    auth_id = rec.get("discovery_authorization_id")
    matching_auth = auth_by_id.get(auth_id, ()) if isinstance(auth_id, str) else ()
    if len(matching_auth) != 1:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    auth = matching_auth[0]
    if occ_id not in auth.get("occurrence_scope", ()):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if str(entry.source_path) not in auth.get("locator_scope", ()):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    if auth.get("policy_decision_id") != entry.policy_decision_ref:
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)


class CallScopedOccurrenceCache:
    """Call-scoped cache verifying each external source_manifest.json at most once per call."""

    def __init__(
        self,
        *,
        inventory_payloads: Sequence[InventoryPayload] = (),
        source_manifest_paths: Sequence[str | Path] = (),
        allowed_inventory_root: str | Path | None = None,
    ) -> None:
        self._inventory_payloads = tuple(inventory_payloads)
        self._source_manifest_paths = tuple(source_manifest_paths)
        self._allowed_root = allowed_inventory_root
        self._loaded_manifests: dict[str, _LoadedSourceManifest] = {}
        self._entry_cache: dict[
            tuple[str, str], tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]
        ] = {}

    def resolve_entry(
        self, entry: SourceManifestEntry
    ) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
        """Resolve occurrence identity for one manifest entry using call-scoped verification."""
        if entry.occurrence_id is not None:
            occ_id = _validate_occurrence_id(
                entry.occurrence_id,
                revision_id=entry.revision_id,
                source_sha256=entry.source_sha256,
            )
            return occ_id, "VERIFIED"

        entry_key = (entry.revision_id, str(entry.source_path))
        cached = self._entry_cache.get(entry_key)
        if cached is not None:
            return cached

        result = self._recover_v1_entry(entry)
        self._entry_cache[entry_key] = result
        return result

    def _recover_from_payloads(self, entry: SourceManifestEntry) -> list[str]:
        recovered: list[str] = []
        for payload in self._inventory_payloads:
            if type(payload) is InventoryPayload and _entry_matches_inventory_payload(entry, payload):
                recovered.append(recover_occurrence_id_from_inventory_payload(entry, payload))
        return recovered

    def _recover_v1_entry(
        self, entry: SourceManifestEntry
    ) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
        recovered = self._recover_from_payloads(entry)
        for sm_path in self._source_manifest_paths:
            occ_id = self._recover_from_source_manifest(entry, sm_path)
            if occ_id is not None:
                recovered.append(occ_id)
        if not recovered:
            return None, "NOT_RECORDED_IN_V1_MANIFEST"
        unique = set(recovered)
        if len(unique) != 1:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return next(iter(unique)), "VERIFIED"

    def _get_loaded_manifest(self, sm_path: str | Path) -> _LoadedSourceManifest:
        key = os.fspath(sm_path)
        loaded = self._loaded_manifests.get(key)
        if loaded is None:
            loaded = _load_source_manifest_once(sm_path, self._allowed_root)
            self._loaded_manifests[key] = loaded
        if loaded.security_error is not None:
            raise loaded.security_error
        return loaded

    def _recover_from_source_manifest(
        self, entry: SourceManifestEntry, sm_path: str | Path
    ) -> str | None:
        loaded = self._get_loaded_manifest(sm_path)
        matches = loaded.records_by_key.get((entry.revision_id, str(entry.source_path)), ())
        if not matches:
            return None
        state = _verify_source_manifest_once(loaded, self._allowed_root)
        if entry.revision_id not in state.revision_ids:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        has_payload = _check_payload_binding(entry, state)
        has_inventory = _check_inventory_binding(entry, state)
        if not has_payload and not has_inventory:
            raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
        return _extract_occurrence_from_verified(entry, matches, state)


__all__ = [
    "CallScopedOccurrenceCache",
    "ManifestLookupView",
    "resolve_manifest_lookup",
]
