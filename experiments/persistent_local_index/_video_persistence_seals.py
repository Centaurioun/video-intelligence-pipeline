"""Logical-record projection, finalization intent, and seal receipt verification."""

from __future__ import annotations

import hashlib
import sqlite3
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from ._video_persistence_constants import (
    _VIDEO_MANIFEST_DOMAIN,
    _VIDEO_LOGICAL_RECORDS_DOMAIN,
    _SEAL_RECEIPT_FIELDS,
    canonical_json_bytes,
    parse_canonical_json,
    _domain_sha,
    _require_digest,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    VideoIdentity,
)
from ._video_persistence_db import (
    VideoStore,
    _sync_parent,
    _write_new_file,
    _video_committed_counts,
    _require_video_geometry,
    _is_clean_wal_checkpoint,
    _open_video_database_snapshot,
    _identity_from_persisted,
)
from ._video_persistence_validation import (
    _expected_finalization_intent_record,
    _read_finalization_intent,
    _validate_complete_revision,
)
from ._video_persistence_writes import open_video_revision

def begin_video_finalization(store: VideoStore) -> dict[str, object]:
    conn = store.require_writer()
    record = _expected_finalization_intent_record(store.identity)
    try:
        _read_finalization_intent(store)
    except ValueError as exc:
        if str(exc) == "VIDEO_FINALIZATION_ALREADY_STARTED":
            rows, committed_bytes = _video_committed_counts(conn)
            _validate_complete_revision(store, rows, committed_bytes)
            return record
        raise
    rows, committed_bytes = _video_committed_counts(conn)
    _validate_complete_revision(store, rows, committed_bytes)
    _write_new_file(store.paths.finalization_intent, canonical_json_bytes(record))
    _sync_parent(store.paths.finalization_intent)
    return record


def _logical_record(row: sqlite3.Row) -> dict[str, object]:
    item = dict(row)
    for key, value in tuple(item.items()):
        if isinstance(value, bytes) and key in ("metadata_json", "canonical_json"):
            item[key] = parse_canonical_json(value)
    return item


_LOGICAL_PROJECTION_QUERIES: tuple[tuple[str, str], ...] = (
    ("declared_inventory", "SELECT * FROM video_source_inventory ORDER BY inventory_ordinal"),
    ("expected_coverage", "SELECT * FROM video_expected_windows ORDER BY expected_ordinal"),
    ("execution_outcomes", "SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal"),
    ("windows", "SELECT * FROM video_windows ORDER BY vector_row_id"),
    ("window_frames", "SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal"),
    ("occurrence_bindings", "SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"),
    ("processor_receipts", "SELECT * FROM video_processor_receipts ORDER BY vector_row_id"),
)


def _logical_records_sha256(conn: sqlite3.Connection) -> str:
    records: dict[str, list[dict[str, object]]] = {
        name: [_logical_record(row) for row in conn.execute(query)]
        for name, query in _LOGICAL_PROJECTION_QUERIES
    }
    expected_coverage = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = [
            dict(binding)
            for binding in conn.execute(
                "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                "FROM video_expected_occurrences WHERE expected_ordinal=? ORDER BY occurrence_id",
                (row["expected_ordinal"],),
            )
        ]
        expected_coverage.append(item)
    records["expected_coverage"] = expected_coverage
    return _domain_sha(_VIDEO_LOGICAL_RECORDS_DOMAIN, canonical_json_bytes(records))


@dataclass(frozen=True)
class _SealValidationContext:
    paths: VideoRevisionPaths
    identity: VideoIdentity
    seal: Mapping[str, object]
    require_receipt_file: bool
    manifest_payload: bytes | None
    seal_payload: bytes | None
    database_payload: bytes | None
    vector_payload: bytes | None
    database_fd: int | None


def _is_valid_seal_header(seal: Mapping[str, object], expected_mode: object) -> bool:
    if seal.get("schema_id") != "vip07.video-seal-receipt.v1":
        return False
    if seal.get("qualification_mode") != expected_mode:
        return False
    return seal.get("coverage_state") == "COMPLETE"


def _expected_seal_identity_fields(identity: VideoIdentity) -> dict[str, object]:
    return {
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "vector_dimension": identity.space["dimension"],
        "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
    }


def _require_seal_digests(seal: Mapping[str, object]) -> None:
    for key in ("logical_records_sha256", "sqlite_file_sha256", "vector_file_sha256"):
        _require_digest(seal.get(key), f"SEAL_{key.upper()}")


def _validate_seal_header_and_identity(
    identity: VideoIdentity,
    seal: Mapping[str, object],
) -> None:
    if set(seal) != _SEAL_RECEIPT_FIELDS:
        raise ValueError("VIDEO_SEAL_RECEIPT_FIELDS_INVALID")
    if not _is_valid_seal_header(seal, identity.generation["qualification_mode"]):
        raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")
    fixed = {
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        **_expected_seal_identity_fields(identity),
    }
    if any(type(seal.get(k)) is not type(v) or seal[k] != v for k, v in fixed.items()):
        raise ValueError("VIDEO_SEAL_IDENTITY_INVALID")
    _require_seal_digests(seal)


def _manifest_bytes_match_identity(
    manifest_file: Path,
    persisted_manifest: bytes,
    identity: VideoIdentity,
) -> bool:
    if not manifest_file.is_file() or persisted_manifest != canonical_json_bytes(identity.manifest):
        return False
    return _domain_sha(_VIDEO_MANIFEST_DOMAIN, persisted_manifest) == identity.immutable_manifest_sha256


def _verify_seal_manifest_intent_and_receipt(ctx: _SealValidationContext) -> None:
    paths, identity = ctx.paths, ctx.identity
    persisted_manifest = paths.manifest.read_bytes() if ctx.manifest_payload is None else ctx.manifest_payload
    if not _manifest_bytes_match_identity(paths.manifest, persisted_manifest, identity):
        raise ValueError("VIDEO_MANIFEST_DIGEST_MISMATCH")
    intent = _expected_finalization_intent_record(identity)
    if not paths.finalization_intent.is_file() or parse_canonical_json(paths.finalization_intent.read_bytes()) != intent:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID")
    if ctx.require_receipt_file:
        _verify_persisted_seal_receipt(ctx)


def _verify_persisted_seal_receipt(ctx: _SealValidationContext) -> None:
    target = ctx.paths.seal_receipt
    if not target.is_file():
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
    persisted = target.read_bytes() if ctx.seal_payload is None else ctx.seal_payload
    if persisted != canonical_json_bytes(dict(ctx.seal)):
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")


def _require_no_sqlite_sidecars(database_path: Path, error_code: str) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(database_path) + suffix).exists():
            raise ValueError(error_code)


def _validate_seal_files_and_digests(ctx: _SealValidationContext) -> bytes:
    _verify_seal_manifest_intent_and_receipt(ctx)
    paths, seal = ctx.paths, ctx.seal
    persisted_database = paths.database.read_bytes() if ctx.database_payload is None else ctx.database_payload
    persisted_vectors = paths.vectors.read_bytes() if ctx.vector_payload is None else ctx.vector_payload
    db_match = hashlib.sha256(persisted_database).hexdigest() == seal["sqlite_file_sha256"]
    vec_match = hashlib.sha256(persisted_vectors).hexdigest() == seal["vector_file_sha256"]
    if not db_match or not vec_match:
        raise ValueError("VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH")
    _require_no_sqlite_sidecars(paths.database, "VIDEO_SQLITE_SIDECAR_REMAINS")
    if ctx.database_payload is not None and ctx.database_fd is None:
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    return persisted_vectors


def _sealed_counts_match_state(
    ctx: _SealValidationContext,
    persisted_vectors: bytes,
    rows: int,
    committed_bytes: int,
) -> bool:
    seal = ctx.seal
    if type(seal.get("committed_window_count")) is not int or type(seal.get("committed_vector_bytes")) is not int:
        return False
    if (seal["committed_window_count"], seal["committed_vector_bytes"]) != (rows, committed_bytes):
        return False
    observed_vec_len = len(persisted_vectors) if ctx.vector_payload is not None else ctx.paths.vectors.stat().st_size
    if observed_vec_len != committed_bytes:
        return False
    return committed_bytes == rows * int(ctx.identity.space["dimension"]) * 4  # type: ignore[arg-type]


def _validate_sealed_db_and_logical_records(
    ctx: _SealValidationContext,
    persisted_vectors: bytes,
) -> None:
    db = (
        _open_video_database_snapshot(ctx.database_fd)
        if ctx.database_fd is not None
        else sqlite3.connect(f"file:{ctx.paths.database}?mode=ro&immutable=1", uri=True)
    )
    db.row_factory = sqlite3.Row
    try:
        rows, committed_bytes = _video_committed_counts(db)
        row_width = int(ctx.identity.space["dimension"]) * 4  # type: ignore[arg-type]
        _require_video_geometry(rows, committed_bytes, row_width)
        store = VideoStore(ctx.paths, ctx.identity, db, object())
        _validate_complete_revision(store, rows, committed_bytes, vector_payload=ctx.vector_payload)
        if not _sealed_counts_match_state(ctx, persisted_vectors, rows, committed_bytes):
            raise ValueError("VIDEO_SEALED_STATE_MISMATCH")
        if _logical_records_sha256(db) != ctx.seal["logical_records_sha256"]:
            raise ValueError("VIDEO_LOGICAL_RECORDS_DIGEST_MISMATCH")
    finally:
        db.close()


def _validate_seal_payload(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    seal: Mapping[str, object],
    *,
    require_receipt_file: bool = True,
    manifest_payload: bytes | None = None,
    seal_payload: bytes | None = None,
    database_payload: bytes | None = None,
    vector_payload: bytes | None = None,
    database_fd: int | None = None,
) -> None:
    ctx = _SealValidationContext(
        paths=paths,
        identity=identity,
        seal=seal,
        require_receipt_file=require_receipt_file,
        manifest_payload=manifest_payload,
        seal_payload=seal_payload,
        database_payload=database_payload,
        vector_payload=vector_payload,
        database_fd=database_fd,
    )
    _validate_seal_header_and_identity(identity, seal)
    persisted_vectors = _validate_seal_files_and_digests(ctx)
    _validate_sealed_db_and_logical_records(ctx, persisted_vectors)


def _require_finalization_marker_present(store: VideoStore) -> None:
    try:
        marker = _read_finalization_intent(store)
    except ValueError as exc:
        if str(exc) != "VIDEO_FINALIZATION_ALREADY_STARTED":
            raise
        return
    if marker is None:
        raise ValueError("VIDEO_FINALIZATION_INTENT_MISSING")


def _checkpoint_and_fsync_finalizing_store(
    store: VideoStore,
    paths: VideoRevisionPaths,
) -> tuple[int, int]:
    conn = store.require_writer()
    rows, committed_bytes = _video_committed_counts(conn)
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    _require_video_geometry(rows, committed_bytes, row_width)
    _validate_complete_revision(store, rows, committed_bytes)
    if store.paths.vectors.stat().st_size != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_MISMATCH_AT_SEAL")
    checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if not _is_clean_wal_checkpoint(checkpoint):
        raise ValueError("VIDEO_SQLITE_CHECKPOINT_FAILED")
    store.close()
    sidecars = [Path(str(paths.database) + suffix) for suffix in ("-wal", "-shm", "-journal")]
    if any(sidecar.exists() and sidecar.stat().st_size for sidecar in sidecars):
        raise ValueError("VIDEO_SQLITE_SIDECAR_REMAINS")
    for target in (paths.database, paths.vectors):
        fd = os.open(target, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    _sync_parent(paths.database)
    return rows, committed_bytes


def _build_seal_receipt_record(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    rows: int,
    committed_bytes: int,
) -> dict[str, object]:
    ro = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
    ro.row_factory = sqlite3.Row
    try:
        logical_sha = _logical_records_sha256(ro)
    finally:
        ro.close()
    return {
        "schema_id": "vip07.video-seal-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "space_id": identity.video_space_id,
        "policy_id": identity.video_policy_id,
        "d01_fingerprint": identity.space["d01_fingerprint"],
        "declared_inventory_sha256": identity.declared_inventory_sha256,
        "expected_coverage_sha256": identity.expected_coverage_sha256,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": logical_sha,
        "sqlite_file_sha256": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vector_file_sha256": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "vector_dimension": identity.space["dimension"],
        "vector_dtype": identity.space["dtype"],
        "normalization_tolerance": identity.space["normalization_tolerance"],
        "committed_window_count": rows,
        "committed_vector_bytes": committed_bytes,
        "coverage_state": "COMPLETE",
        "qualification_mode": identity.generation["qualification_mode"],
    }


def resume_video_finalization(paths: VideoRevisionPaths, identity: VideoIdentity) -> dict[str, object]:
    if paths.seal_receipt.is_file():
        from persistent_local_index.storage import WriterLock

        with WriterLock(paths.lock):
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
        return receipt
    with open_video_revision(paths, identity, create=False, _allow_finalization=True) as store:
        _require_finalization_marker_present(store)
        if paths.seal_receipt.exists():
            receipt = parse_canonical_json(paths.seal_receipt.read_bytes())
            _validate_seal_payload(paths, identity, receipt)
            return receipt
        rows, committed_bytes = _checkpoint_and_fsync_finalizing_store(store, paths)
        receipt = _build_seal_receipt_record(paths, identity, rows, committed_bytes)
        payload = canonical_json_bytes(receipt)
        _validate_seal_payload(paths, identity, receipt, require_receipt_file=False)
        _write_new_file(paths.seal_receipt, payload)
        _sync_parent(paths.seal_receipt)
        return receipt


def _hash_four_sealed_artifacts(paths: VideoRevisionPaths) -> dict[str, str]:
    return {
        "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(paths.seal_receipt.read_bytes()).hexdigest(),
    }


def _load_and_verify_stored_seal(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    generation_id: str,
    revision_id: str,
) -> VideoIdentity:
    seal_bytes = paths.seal_receipt.read_bytes()
    stored_seal = parse_canonical_json(seal_bytes)
    if canonical_json_bytes(dict(seal)) != seal_bytes:
        raise ValueError("VIDEO_SEAL_RECEIPT_MISMATCH")
    identity = _identity_from_persisted(paths, generation_id, revision_id)
    _validate_seal_payload(paths, identity, stored_seal)
    return identity
