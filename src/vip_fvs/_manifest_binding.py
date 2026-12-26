"""Manifest lookup binding and call-scoped v1 occurrence verification cache."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
from types import MappingProxyType
from typing import Any, Literal

from gate0.inventory import InventoryPayload
from ._v1_manifest_verify import (
    _VerifiedSourceManifestState,
    _build_verified_state,
    _index_source_records,
    _parse_discovery_jsonl,
    _verify_and_extract_occurrence,
)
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


def _require_immutable_mapping(value: Any, name: str) -> Mapping[Any, Any]:
    if type(value) is not MappingProxyType:
        raise TypeError(f"{name} must be an immutable MappingProxyType")
    return value


def resolve_manifest_lookup(
    manifest: MultiSourceManifest | IndexedMultiSourceManifest,
) -> ManifestLookupView:
    """Validate manifest input and return an O(1) lookup view."""
    if type(manifest) is IndexedMultiSourceManifest:
        return _resolve_indexed_manifest(manifest)
    if type(manifest) is MultiSourceManifest:
        by_loc_sha, by_sha = _build_manifest_lookup_maps(manifest.entries)
        return ManifestLookupView(
            manifest=manifest,
            entries_by_locator_and_sha256=by_loc_sha,
            entries_by_sha256=by_sha,
        )
    raise TypeError("manifest must be MultiSourceManifest or IndexedMultiSourceManifest")


def _resolve_indexed_manifest(indexed: IndexedMultiSourceManifest) -> ManifestLookupView:
    underlying = indexed.manifest
    if type(underlying) is not MultiSourceManifest:
        raise TypeError("manifest must be MultiSourceManifest or IndexedMultiSourceManifest")
    if indexed.manifest_digest != underlying.manifest_digest:
        raise ValueError("MULTI_SOURCE_MANIFEST_DIGEST_MISMATCH")
    return ManifestLookupView(
        manifest=underlying,
        entries_by_locator_and_sha256=_require_immutable_mapping(
            indexed.entries_by_locator_and_sha256, "entries_by_locator_and_sha256"
        ),
        entries_by_sha256=_require_immutable_mapping(
            indexed.entries_by_sha256, "entries_by_sha256"
        ),
    )


def _is_source_manifest_security_error(exc: ValueError) -> bool:
    msg = str(exc)
    if not msg.startswith(("SOURCE_MANIFEST_", "MANIFEST_")):
        return False
    return any(token in msg for token in _SECURITY_ERROR_TOKENS)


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


@dataclass
class _LoadedSourceManifest:
    sm_path: Path
    doc: dict[str, Any] | None = None
    records_by_key: dict[tuple[str, str], tuple[dict[str, Any], ...]] = field(default_factory=dict)
    security_error: ValueError | None = None
    verified_state: _VerifiedSourceManifestState | None = None
    verification_error: ValueError | None = None


def _read_source_manifest_json(sm_path: Path, allowed_root: str | Path | None) -> Any:
    raw = _read_regular_file_bytes(
        sm_path, allowed_root=allowed_root, code_prefix="SOURCE_MANIFEST"
    )
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_non_finite_constant,
    )


def _parse_loaded_records(
    doc: Any,
) -> tuple[dict[str, Any] | None, dict[tuple[str, str], tuple[dict[str, Any], ...]]]:
    if isinstance(doc, dict) and isinstance(doc.get("records"), list):
        return doc, _index_source_records(doc["records"])
    return None, {}


def _load_source_manifest_once(
    source_manifest_path: str | Path, allowed_root: str | Path | None
) -> _LoadedSourceManifest:
    sm_path = Path(os.fspath(source_manifest_path))
    try:
        doc = _read_source_manifest_json(sm_path, allowed_root)
    except ValueError as exc:
        err = exc if _is_source_manifest_security_error(exc) else None
        return _LoadedSourceManifest(sm_path=sm_path, security_error=err)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return _LoadedSourceManifest(sm_path=sm_path)
    parsed_doc, by_key = _parse_loaded_records(doc)
    return _LoadedSourceManifest(sm_path=sm_path, doc=parsed_doc, records_by_key=by_key)


def _verify_source_manifest_once(
    loaded: _LoadedSourceManifest, allowed_root: str | Path | None
) -> _VerifiedSourceManifestState:
    if loaded.verified_state is not None:
        return loaded.verified_state
    if loaded.verification_error is not None:
        raise loaded.verification_error
    try:
        auth_exists, discovery_records = _read_discovery_authorizations_once(
            loaded.sm_path, allowed_root
        )
        state = _build_verified_state(loaded.doc, auth_exists, discovery_records)
    except ValueError as exc:
        loaded.verification_error = exc
        raise
    loaded.verified_state = state
    return state


_EntryCacheKey = tuple[str, str, str, str, str, str, str, str | None, str | None]


def _entry_cache_key(entry: SourceManifestEntry) -> _EntryCacheKey:
    return (
        entry.revision_id,
        str(entry.source_path),
        entry.content_id,
        entry.source_sha256,
        entry.inventory_digest,
        entry.policy_decision_ref,
        entry.custody_state,
        entry.inventory_artifact_id,
        entry.inventory_payload_digest,
    )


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
            _EntryCacheKey, tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]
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

        entry_key = _entry_cache_key(entry)
        cached = self._entry_cache.get(entry_key)
        if cached is not None:
            return cached

        result = self._recover_v1_entry(entry)
        self._entry_cache[entry_key] = result
        return result

    def _recover_from_payloads(self, entry: SourceManifestEntry) -> list[str]:
        return [
            recover_occurrence_id_from_inventory_payload(entry, payload)
            for payload in self._inventory_payloads
            if type(payload) is InventoryPayload and _entry_matches_inventory_payload(entry, payload)
        ]

    def _recover_from_manifests(self, entry: SourceManifestEntry) -> list[str]:
        recovered: list[str] = []
        for sm_path in self._source_manifest_paths:
            occ_id = self._recover_from_source_manifest(entry, sm_path)
            if occ_id is not None:
                recovered.append(occ_id)
        return recovered

    def _recover_v1_entry(
        self, entry: SourceManifestEntry
    ) -> tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]:
        recovered = self._recover_from_payloads(entry) + self._recover_from_manifests(entry)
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
        return _verify_and_extract_occurrence(entry, matches, state)


__all__ = [
    "CallScopedOccurrenceCache",
    "ManifestLookupView",
    "resolve_manifest_lookup",
]
