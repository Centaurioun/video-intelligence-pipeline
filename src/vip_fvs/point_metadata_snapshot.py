"""Versioned, content-bound trusted point metadata snapshot and canonical verification."""
from __future__ import annotations

import hashlib
import json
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
_VALID_LIFECYCLES = frozenset({"ACTIVE", "INACTIVE", "DELETED", "STALE"})


def _valid_sha256(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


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
    schema_id: str = POINT_METADATA_SNAPSHOT_SCHEMA,
) -> str:
    """Compute the deterministic content-bound snapshot digest."""
    if not isinstance(scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    if schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
    ordered = sorted(records, key=_record_sort_key)
    payload = {
        "schema_id": schema_id,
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
    records: tuple[PointMetadataSnapshotRecord, ...]
    snapshot_digest: str

    def __post_init__(self) -> None:
        if self.schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
            raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
        if not isinstance(self.scope, LexicalScope):
            raise TypeError("LEXICAL_SCOPE_REQUIRED")
        if any(not isinstance(item, PointMetadataSnapshotRecord) for item in self.records):
            raise ValueError("INVALID_POINT_METADATA_RECORD")
        if any(item.source_revision_id != self.scope.revision_id for item in self.records):
            raise ValueError("POINT_METADATA_SINGLE_REVISION_REQUIRED")
        keys = [_record_sort_key(item) for item in self.records]
        if len(set(keys)) != len(keys):
            raise ValueError("DUPLICATE_POINT_METADATA_RECORD")
        expected = compute_point_metadata_snapshot_digest(
            self.scope, self.records, schema_id=self.schema_id,
        )
        if self.snapshot_digest != expected:
            raise ValueError("POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH")


def build_point_metadata_snapshot(
    scope: LexicalScope,
    records: Iterable[PointMetadataSnapshotRecord],
) -> PointMetadataSnapshot:
    """Build a canonical, content-bound point metadata snapshot."""
    if not isinstance(scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    items = tuple(sorted(records, key=_record_sort_key))
    if any(not isinstance(item, PointMetadataSnapshotRecord) for item in items):
        raise ValueError("INVALID_POINT_METADATA_RECORD")
    if any(item.source_revision_id != scope.revision_id for item in items):
        raise ValueError("POINT_METADATA_SINGLE_REVISION_REQUIRED")
    digest = compute_point_metadata_snapshot_digest(scope, items)
    return PointMetadataSnapshot(
        schema_id=POINT_METADATA_SNAPSHOT_SCHEMA,
        scope=scope,
        records=items,
        snapshot_digest=digest,
    )


def verify_point_metadata_snapshot(
    snapshot: PointMetadataSnapshot,
    *,
    expected_snapshot_sha256: str,
    expected_scope: LexicalScope,
) -> PointMetadataSnapshot:
    """Fail closed unless snapshot schema, scope, and expected digest all match."""
    if not isinstance(snapshot, PointMetadataSnapshot):
        raise ValueError("POINT_METADATA_SNAPSHOT_REQUIRED")
    if not isinstance(expected_scope, LexicalScope):
        raise TypeError("LEXICAL_SCOPE_REQUIRED")
    if not _valid_sha256(expected_snapshot_sha256):
        raise ValueError("INVALID_EXPECTED_METADATA_SNAPSHOT")
    if snapshot.schema_id != POINT_METADATA_SNAPSHOT_SCHEMA:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCHEMA_UNSUPPORTED")
    if snapshot.scope != expected_scope:
        raise ValueError("POINT_METADATA_SNAPSHOT_SCOPE_MISMATCH")
    computed = compute_point_metadata_snapshot_digest(
        snapshot.scope, snapshot.records, schema_id=snapshot.schema_id,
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
    inventory_payloads: Sequence[object] = (),
    source_manifest_paths: Sequence[str | Path] = (),
    allowed_inventory_root: str | Path | None = None,
) -> None:
    """Verify each PointIdentity against the read-only canonical index and manifest."""
    from persistent_local_index.storage import connect_db, generation_paths
    from .multi_source_retrieval import _resolve_entry_occurrence

    entries = tuple(getattr(manifest, "entries", ()))
    if len(entries) != 1 or entries[0].revision_id != expected_revision_id:
        raise ValueError("HYBRID_SINGLE_SOURCE_REVISION_REQUIRED")
    entry = entries[0]
    occ_id, occ_state = _resolve_entry_occurrence(
        entry,
        inventory_payloads=inventory_payloads,
        source_manifest_paths=source_manifest_paths,
        allowed_inventory_root=allowed_inventory_root,
    )
    if occ_state != "VERIFIED" or not occ_id:
        raise ValueError("HYBRID_OCCURRENCE_IDENTITY_UNVERIFIED")

    paths = generation_paths(Path(index_root) / "generations" / generation_id)
    if not paths.database.is_file():
        raise ValueError("CANONICAL_POINT_INDEX_UNAVAILABLE")

    conn = connect_db(paths, readonly=True)
    try:
        for identity in identities:
            if (identity.generation_id != generation_id
                    or identity.source_revision_id != expected_revision_id
                    or identity.occurrence_id != occ_id
                    or identity.selected_stream_index != entry.selected_stream_index):
                raise ValueError("LEXICAL_CANONICAL_MATERIALIZATION_MISMATCH")
            rows = conn.execute(
                "SELECT s.active FROM samples s "
                "JOIN source_objects o ON o.source_sha256 = s.source_sha256 "
                "WHERE s.source_sha256 = ? AND s.stream_index = ? "
                "AND s.pts = ? AND s.timebase_num = ? AND s.timebase_den = ?",
                (
                    entry.source_sha256,
                    identity.selected_stream_index,
                    identity.source_sample_pts,
                    identity.source_timebase_num,
                    identity.source_timebase_den,
                ),
            ).fetchall()
            if not any(row["active"] == 1 for row in rows):
                raise ValueError("LEXICAL_CANONICAL_SAMPLE_INACTIVE_OR_MISSING")
    finally:
        conn.close()


def materialize_point_lexical_sidecar(
    context: object,
    snapshot: PointMetadataSnapshot,
    *,
    expected_snapshot_sha256: str,
    sidecar_path: Path,
    storage_root: Path | None = None,
) -> LexicalSidecar:
    """Verify snapshot + canonical point evidence and build the derived FTS5 sidecar."""
    spec = (
        getattr(context, "active_generation_spec", None)
        or context.engine.build_generation_spec(context.semantic_space)
    )
    entries = tuple(getattr(context.manifest, "entries", ()))
    if len(entries) != 1:
        raise ValueError("HYBRID_SINGLE_SOURCE_REVISION_REQUIRED")
    runtime_id = (
        getattr(getattr(context.runtime, "profile", None), "runtime_identity", None)
        or getattr(context.runtime, "runtime_identity")
    )
    expected_scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=entries[0].revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime_id,
    )
    verified = verify_point_metadata_snapshot(
        snapshot,
        expected_snapshot_sha256=expected_snapshot_sha256,
        expected_scope=expected_scope,
    )
    active_identities = [
        record.to_point_identity(expected_scope)
        for record in verified.records
        if record.lifecycle == "ACTIVE"
    ]
    if active_identities:
        verify_canonical_point_evidence(
            context.index_root,
            spec.generation_id,
            context.manifest,
            expected_revision_id=entries[0].revision_id,
            identities=active_identities,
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
    "verify_canonical_point_evidence",
    "verify_point_metadata_snapshot",
]
