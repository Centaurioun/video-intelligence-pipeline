"""Versioned, content-bound trusted point metadata snapshot and canonical verification."""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from .lexical_sidecar import (
    LexicalScope,
    LexicalSidecar,
    LexicalSourceRecord,
    PointIdentity,
    stable_point_key,
)

POINT_METADATA_SNAPSHOT_SCHEMA = "vip07.point-metadata-snapshot.v1"
POINT_METADATA_SNAPSHOT_DIGEST_DOMAIN = b"VIP07:POINT-METADATA-SNAPSHOT:v1\x00"
SYNTHETIC_QUALIFICATION_V1 = "SYNTHETIC_QUALIFIED_V1"
REAL_EG2_QUALIFICATION_V1 = "REAL_EG2_QUALIFIED_V1"
ALLOWED_SNAPSHOT_QUALIFICATIONS = frozenset({
    SYNTHETIC_QUALIFICATION_V1,
    REAL_EG2_QUALIFICATION_V1,
})
_VALID_LIFECYCLES = frozenset({"ACTIVE", "INACTIVE", "DELETED", "STALE"})


def _valid_sha256(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _runtime_identity(runtime: object) -> str:
    profile = getattr(runtime, "profile", None)
    if profile is not None and isinstance(getattr(profile, "runtime_identity", None), str):
        if getattr(profile, "qualification_mode", None) == "REAL_EG2":
            return f"{profile.runtime_identity}:{profile.profile_fingerprint}"
        return profile.runtime_identity
    identity = getattr(runtime, "runtime_identity", None)
    if isinstance(identity, str) and identity:
        return identity
    raise ValueError("RUNTIME_IDENTITY_REQUIRED")


def validate_derived_storage_separation(
    sidecar_path: Path,
    storage_root: Path | None,
    *,
    index_root: Path,
) -> Path:
    """Ensure derived lexical storage is disjoint from canonical semantic storage."""
    raw_sidecar = Path(sidecar_path)
    raw_root = Path(storage_root) if storage_root is not None else raw_sidecar.parent
    raw_index = Path(index_root)
    for item in (raw_sidecar, raw_root, raw_index):
        if "\x00" in os.fspath(item):
            raise ValueError("DERIVED_STORAGE_PATH_NUL_REFUSED")
        if ".." in item.parts:
            raise ValueError("DERIVED_STORAGE_PATH_TRAVERSAL_REFUSED")
        if item.is_symlink():
            raise ValueError("DERIVED_STORAGE_SYMLINK_REFUSED")

    canon_root = raw_index.resolve(strict=False)
    derived_root = raw_root.resolve(strict=False)
    derived_file = raw_sidecar.resolve(strict=False)
    if (
        derived_root == canon_root
        or derived_root.is_relative_to(canon_root)
        or canon_root.is_relative_to(derived_root)
        or derived_file == canon_root
        or derived_file.is_relative_to(canon_root)
    ):
        raise ValueError("DERIVED_STORAGE_CANNOT_ALIAS_CANONICAL_INDEX")
    return derived_root


@dataclass(frozen=True)
class PointMetadataSnapshotRecord:
    """Single source-native point metadata entry bound to verified attribution."""

    source_revision_id: str
    occurrence_id: str
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    selected_stream_index: int
    occurrence_identity_state: str
    stream_attribution_state: str
    text: str
    provenance_ref: str
    source_digest: str
    lifecycle: str = "ACTIVE"

    def __post_init__(self) -> None:
        text_fields = (
            self.source_revision_id,
            self.occurrence_id,
            self.provenance_ref,
        )
        if (not all(type(value) is str and value and len(value) <= 256 for value in text_fields)
                or type(self.text) is not str or not self.text.strip()
                or type(self.source_sample_pts) is not int
                or type(self.source_timebase_num) is not int or self.source_timebase_num <= 0
                or type(self.source_timebase_den) is not int or self.source_timebase_den <= 0
                or type(self.selected_stream_index) is not int or self.selected_stream_index < 0
                or self.occurrence_identity_state != "VERIFIED"
                or self.stream_attribution_state != "VERIFIED"
                or not _valid_sha256(self.source_digest)
                or self.lifecycle not in _VALID_LIFECYCLES):
            raise ValueError("INVALID_POINT_METADATA_RECORD")

    def to_point_identity(self, scope: LexicalScope) -> PointIdentity:
        if not isinstance(scope, LexicalScope):
            raise TypeError("LEXICAL_SCOPE_REQUIRED")
        if self.source_revision_id != scope.revision_id:
            raise ValueError("POINT_METADATA_SINGLE_REVISION_REQUIRED")
        return PointIdentity(
            generation_id=scope.generation_id,
            source_revision_id=self.source_revision_id,
            representation=scope.representation,
            semantic_space_id=scope.semantic_space_id,
            runtime_identity=scope.runtime_identity,
            occurrence_id=self.occurrence_id,
            source_sample_pts=self.source_sample_pts,
            source_timebase_num=self.source_timebase_num,
            source_timebase_den=self.source_timebase_den,
            selected_stream_index=self.selected_stream_index,
            occurrence_identity_state=self.occurrence_identity_state,
            stream_attribution_state=self.stream_attribution_state,
        )

    def to_lexical_source_record(self, scope: LexicalScope) -> LexicalSourceRecord:
        identity = self.to_point_identity(scope)
        return LexicalSourceRecord(
            point_key=stable_point_key(identity),
            identity=identity,
            text=self.text,
            provenance_ref=self.provenance_ref,
            source_digest=self.source_digest,
            lifecycle=self.lifecycle,
        )


def _record_sort_key(record: PointMetadataSnapshotRecord) -> tuple[object, ...]:
    return (
        record.source_revision_id,
        record.occurrence_id,
        record.source_sample_pts,
        record.source_timebase_num,
        record.source_timebase_den,
        record.selected_stream_index,
    )


def _record_payload(record: PointMetadataSnapshotRecord) -> dict[str, object]:
    return {
        "source_revision_id": record.source_revision_id,
        "occurrence_id": record.occurrence_id,
        "source_sample_pts": record.source_sample_pts,
        "source_timebase_num": record.source_timebase_num,
        "source_timebase_den": record.source_timebase_den,
        "selected_stream_index": record.selected_stream_index,
        "occurrence_identity_state": record.occurrence_identity_state,
        "stream_attribution_state": record.stream_attribution_state,
        "text": record.text,
        "provenance_ref": record.provenance_ref,
        "source_digest": record.source_digest,
        "lifecycle": record.lifecycle,
    }


def compute_point_metadata_snapshot_digest(
    scope: LexicalScope,
    records: Sequence[PointMetadataSnapshotRecord],
    *,
    manifest_digest: str,
    expected_attestation_sha256: str | None = None,
    synthetic_qualification: str = SYNTHETIC_QUALIFICATION_V1,
    schema_id: str = POINT_METADATA_SNAPSHOT_SCHEMA,
) -> str:
    """Compute the deterministic content-bound snapshot digest."""
    if not isinstance(scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    if schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
    if synthetic_qualification not in ALLOWED_SNAPSHOT_QUALIFICATIONS:
        raise ValueError("POINT_METADATA_SNAPSHOT_QUALIFICATION_UNSUPPORTED")
    if not _valid_sha256(manifest_digest):
        raise ValueError("INVALID_MANIFEST_DIGEST")
    if expected_attestation_sha256 is not None and not _valid_sha256(expected_attestation_sha256):
        raise ValueError("INVALID_ATTESTATION_DIGEST")
    ordered = sorted(records, key=_record_sort_key)
    payload = {
        "schema_id": schema_id,
        "synthetic_qualification": synthetic_qualification,
        "manifest_digest": manifest_digest,
        "expected_attestation_sha256": expected_attestation_sha256,
        "scope": {
            "generation_id": scope.generation_id,
            "revision_id": scope.revision_id,
            "representation": scope.representation,
            "semantic_space_id": scope.semantic_space_id,
            "runtime_identity": scope.runtime_identity,
        },
        "records": [_record_payload(record) for record in ordered],
    }
    encoded = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(POINT_METADATA_SNAPSHOT_DIGEST_DOMAIN + encoded).hexdigest()


@dataclass(frozen=True)
class PointMetadataSnapshot:
    """Immutable trusted point metadata snapshot bound by content digest."""

    schema_id: str
    scope: LexicalScope
    manifest_digest: str
    expected_attestation_sha256: str | None
    records: tuple[PointMetadataSnapshotRecord, ...]
    snapshot_digest: str
    synthetic_qualification: str = SYNTHETIC_QUALIFICATION_V1

    def __post_init__(self) -> None:
        if self.schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
            raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
        if self.synthetic_qualification not in ALLOWED_SNAPSHOT_QUALIFICATIONS:
            raise ValueError("POINT_METADATA_SNAPSHOT_QUALIFICATION_UNSUPPORTED")
        if not isinstance(self.scope, LexicalScope):
            raise TypeError("LEXICAL_SCOPE_REQUIRED")
        if not _valid_sha256(self.manifest_digest):
            raise ValueError("INVALID_MANIFEST_DIGEST")
        if self.expected_attestation_sha256 is not None and not _valid_sha256(self.expected_attestation_sha256):
            raise ValueError("INVALID_ATTESTATION_DIGEST")
        if any(not isinstance(item, PointMetadataSnapshotRecord) for item in self.records):
            raise ValueError("INVALID_POINT_METADATA_RECORD")
        if any(item.source_revision_id != self.scope.revision_id for item in self.records):
            raise ValueError("POINT_METADATA_SINGLE_REVISION_REQUIRED")
        keys = [_record_sort_key(item) for item in self.records]
        if len(set(keys)) != len(keys):
            raise ValueError("DUPLICATE_POINT_METADATA_RECORD")
        expected = compute_point_metadata_snapshot_digest(
            self.scope,
            self.records,
            manifest_digest=self.manifest_digest,
            expected_attestation_sha256=self.expected_attestation_sha256,
            synthetic_qualification=self.synthetic_qualification,
            schema_id=self.schema_id,
        )
        if self.snapshot_digest != expected:
            raise ValueError("POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH")


def build_point_metadata_snapshot(
    scope: LexicalScope,
    records: Iterable[PointMetadataSnapshotRecord],
    *,
    manifest_digest: str,
    expected_attestation_sha256: str | None = None,
    synthetic_qualification: str = SYNTHETIC_QUALIFICATION_V1,
) -> PointMetadataSnapshot:
    """Build a canonical, content-bound point metadata snapshot."""
    if not isinstance(scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    items = tuple(sorted(records, key=_record_sort_key))
    if any(not isinstance(item, PointMetadataSnapshotRecord) for item in items):
        raise ValueError("INVALID_POINT_METADATA_RECORD")
    if any(item.source_revision_id != scope.revision_id for item in items):
        raise ValueError("POINT_METADATA_SINGLE_REVISION_REQUIRED")
    digest = compute_point_metadata_snapshot_digest(
        scope,
        items,
        manifest_digest=manifest_digest,
        expected_attestation_sha256=expected_attestation_sha256,
        synthetic_qualification=synthetic_qualification,
    )
    return PointMetadataSnapshot(
        schema_id=POINT_METADATA_SNAPSHOT_SCHEMA,
        scope=scope,
        manifest_digest=manifest_digest,
        expected_attestation_sha256=expected_attestation_sha256,
        records=items,
        snapshot_digest=digest,
        synthetic_qualification=synthetic_qualification,
    )


def verify_point_metadata_snapshot(
    snapshot: PointMetadataSnapshot,
    *,
    expected_snapshot_sha256: str,
    expected_scope: LexicalScope,
    expected_manifest_digest: str,
    expected_attestation_sha256: str | None = None,
    expected_synthetic_qualification: str = SYNTHETIC_QUALIFICATION_V1,
) -> PointMetadataSnapshot:
    """Fail closed unless snapshot schema, scope, manifest, attestation, and digest match."""
    if not isinstance(snapshot, PointMetadataSnapshot):
        raise ValueError("POINT_METADATA_SNAPSHOT_REQUIRED")
    if not isinstance(expected_scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    if not _valid_sha256(expected_snapshot_sha256):
        raise ValueError("INVALID_EXPECTED_METADATA_SNAPSHOT")
    if not _valid_sha256(expected_manifest_digest):
        raise ValueError("INVALID_MANIFEST_DIGEST")
    if snapshot.schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
    if snapshot.synthetic_qualification != expected_synthetic_qualification:
        raise ValueError("POINT_METADATA_SNAPSHOT_QUALIFICATION_UNSUPPORTED")
    if snapshot.scope != expected_scope:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCOPE_MISMATCH")
    if snapshot.manifest_digest != expected_manifest_digest:
        raise ValueError("POINT_METADATA_SNAPSHOT_MANIFEST_MISMATCH")
    if snapshot.expected_attestation_sha256 != expected_attestation_sha256:
        raise ValueError("POINT_METADATA_SNAPSHOT_ATTESTATION_MISMATCH")
    computed = compute_point_metadata_snapshot_digest(
        snapshot.scope,
        snapshot.records,
        manifest_digest=snapshot.manifest_digest,
        expected_attestation_sha256=snapshot.expected_attestation_sha256,
        synthetic_qualification=snapshot.synthetic_qualification,
        schema_id=snapshot.schema_id,
    )
    if computed != snapshot.snapshot_digest or computed != expected_snapshot_sha256:
        raise ValueError("POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH")
    return snapshot


def verify_canonical_point_evidence(
    index_root: Path,
    generation_id: str,
    manifest: object,
    *,
    expected_revision_id: str,
    identities: Sequence[PointIdentity],
    spec: object,
    engine: object | None = None,
    expected_attestation_sha256: str | None = None,
    source_digests: Sequence[str] | None = None,
    inventory_payloads: Sequence[object] = (),
    source_manifest_paths: Sequence[str | Path] = (),
    allowed_inventory_root: str | Path | None = None,
) -> None:
    """Verify each PointIdentity through the guarded canonical search resolver."""
    from ._manifest_binding import CallScopedOccurrenceCache
    from .multi_source_index import _check_manifest_binding
    from .semantic_index import PersistentLocalSemanticIndexEngine

    entries = tuple(getattr(manifest, "entries", ()))
    if len(entries) != 1 or entries[0].revision_id != expected_revision_id:
        raise ValueError("HYBRID_SINGLE_SOURCE_REVISION_REQUIRED")
    entry = entries[0]
    _check_manifest_binding(
        index_root,
        manifest,
        generation_id=generation_id,
        space_id=getattr(spec, "space_id", None),
    )
    occ_id, occ_state = CallScopedOccurrenceCache(
        inventory_payloads=inventory_payloads,
        source_manifest_paths=source_manifest_paths,
        allowed_inventory_root=allowed_inventory_root,
    ).resolve_entry(entry)
    if occ_state != "VERIFIED" or not occ_id:
        raise ValueError("HYBRID_OCCURRENCE_IDENTITY_UNVERIFIED")

    if source_digests is not None:
        if any(digest != entry.source_sha256 for digest in source_digests):
            raise ValueError("LEXICAL_SOURCE_DIGEST_MISMATCH")

    resolver = engine if hasattr(engine, "resolve_canonical_points") else PersistentLocalSemanticIndexEngine()
    located = resolver.resolve_canonical_points(
        Path(index_root),
        spec,
        source_sha256=entry.source_sha256,
        stream_index=entry.selected_stream_index,
        expected_attestation_sha256=expected_attestation_sha256,
    )
    expected_location = str(entry.source_path)
    for identity in identities:
        if (identity.generation_id != generation_id
                or identity.source_revision_id != expected_revision_id
                or identity.occurrence_id != occ_id
                or identity.selected_stream_index != entry.selected_stream_index):
            raise ValueError("LEXICAL_CANONICAL_MATERIALIZATION_MISMATCH")
        matches = [
            meta
            for meta in located
            if (
                meta.active
                and meta.source_sha256 == entry.source_sha256
                and meta.stream_index == identity.selected_stream_index
                and meta.pts == identity.source_sample_pts
                and meta.timebase_num == identity.source_timebase_num
                and meta.timebase_den == identity.source_timebase_den
                and expected_location in meta.registered_locations
            )
        ]
        if not matches:
            raise ValueError("LEXICAL_CANONICAL_SAMPLE_INACTIVE_OR_MISSING")
        if len(matches) != 1:
            raise ValueError("LEXICAL_CANONICAL_ATTRIBUTION_AMBIGUOUS")


def materialize_point_lexical_sidecar(
    context: object,
    snapshot: PointMetadataSnapshot,
    *,
    expected_snapshot_sha256: str,
    sidecar_path: Path,
    storage_root: Path | None = None,
) -> LexicalSidecar:
    """Verify snapshot + canonical point evidence and build the derived FTS5 sidecar."""
    validate_derived_storage_separation(
        Path(sidecar_path),
        storage_root,
        index_root=Path(context.index_root),
    )
    spec = (
        getattr(context, "active_generation_spec", None)
        or context.engine.build_generation_spec(context.semantic_space)
    )
    entries = tuple(getattr(context.manifest, "entries", ()))
    if len(entries) != 1:
        raise ValueError("HYBRID_SINGLE_SOURCE_REVISION_REQUIRED")
    expected_scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=entries[0].revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=_runtime_identity(context.runtime),
    )
    expected_qual = (
        REAL_EG2_QUALIFICATION_V1
        if getattr(getattr(context.runtime, "profile", None), "qualification_mode", None) == "REAL_EG2"
        else SYNTHETIC_QUALIFICATION_V1
    )
    verified = verify_point_metadata_snapshot(
        snapshot,
        expected_snapshot_sha256=expected_snapshot_sha256,
        expected_scope=expected_scope,
        expected_manifest_digest=context.manifest.manifest_digest,
        expected_attestation_sha256=getattr(context, "expected_attestation_sha256", None),
        expected_synthetic_qualification=expected_qual,
    )
    active_records = [record for record in verified.records if record.lifecycle == "ACTIVE"]
    if active_records:
        verify_canonical_point_evidence(
            context.index_root,
            spec.generation_id,
            context.manifest,
            expected_revision_id=entries[0].revision_id,
            identities=[record.to_point_identity(expected_scope) for record in active_records],
            spec=spec,
            engine=context.engine,
            expected_attestation_sha256=getattr(context, "expected_attestation_sha256", None),
            source_digests=[record.source_digest for record in active_records],
            inventory_payloads=context.inventory_payloads,
            source_manifest_paths=context.source_manifest_paths,
            allowed_inventory_root=context.allowed_inventory_root,
        )
    lexical_records = [
        record.to_lexical_source_record(expected_scope)
        for record in verified.records
    ]
    sidecar = LexicalSidecar(
        sidecar_path,
        expected_scope,
        expected_snapshot_sha256,
        storage_root=storage_root,
    )
    sidecar.rebuild(lexical_records, metadata_snapshot_id=expected_snapshot_sha256)
    return sidecar


__all__ = [
    "POINT_METADATA_SNAPSHOT_DIGEST_DOMAIN",
    "POINT_METADATA_SNAPSHOT_SCHEMA",
    "PointMetadataSnapshot",
    "PointMetadataSnapshotRecord",
    "build_point_metadata_snapshot",
    "compute_point_metadata_snapshot_digest",
    "materialize_point_lexical_sidecar",
    "validate_derived_storage_separation",
    "verify_canonical_point_evidence",
    "verify_point_metadata_snapshot",
]
