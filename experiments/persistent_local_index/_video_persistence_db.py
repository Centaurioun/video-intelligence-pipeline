"""SQLite schema, connection pragmas, store lifecycle, and persisted-identity snapshot readers."""

from __future__ import annotations

import sqlite3
import os
import tempfile
import time
from dataclasses import dataclass
from typing import Any
from pathlib import Path

from ._video_persistence_constants import (
    _INVENTORY_FIELDS,
    _EXPECTED_FIELDS,
    _BINDING_FIELDS,
    _GENERATION_FIELDS,
    _EXPECTED_REVISION_TABLES,
    canonical_json_bytes,
    parse_canonical_json,
    _require_i64,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    video_revision_paths,
    VideoBuildSpec,
    VideoIdentity,
)
from ._video_persistence_identity import build_video_identity

_SCHEMA_SQL = (
    "CREATE TABLE video_generation_state (singleton INTEGER PRIMARY KEY CHECK(singleton=1), video_generation_id TEXT NOT NULL UNIQUE, video_revision_id TEXT NOT NULL UNIQUE, video_space_id TEXT NOT NULL, video_policy_id TEXT NOT NULL, d01_fingerprint TEXT NOT NULL CHECK(length(d01_fingerprint)=64), declared_inventory_sha256 TEXT NOT NULL CHECK(length(declared_inventory_sha256)=64), expected_coverage_sha256 TEXT NOT NULL CHECK(length(expected_coverage_sha256)=64), immutable_manifest_sha256 TEXT NOT NULL CHECK(length(immutable_manifest_sha256)=64), vector_dimension INTEGER NOT NULL CHECK(vector_dimension BETWEEN 1 AND 9223372036854775807), vector_dtype TEXT NOT NULL CHECK(vector_dtype='<f4'), normalization_tolerance REAL NOT NULL CHECK(normalization_tolerance=0.000001), lifecycle_state TEXT NOT NULL CHECK(lifecycle_state='BUILDING'), committed_window_count INTEGER NOT NULL CHECK(committed_window_count BETWEEN 0 AND 9223372036854775807), committed_vector_bytes INTEGER NOT NULL CHECK(committed_vector_bytes BETWEEN 0 AND 9223372036854775807), qualification_mode TEXT NOT NULL CHECK(qualification_mode IN('SYNTHETIC','REAL_EG2','PERSONAL_LOCAL')))",
    "CREATE TABLE video_source_inventory (inventory_ordinal INTEGER PRIMARY KEY CHECK(inventory_ordinal BETWEEN 0 AND 9223372036854775807), occurrence_id TEXT NOT NULL UNIQUE, source_revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64), authorization_ref TEXT NOT NULL)",
    "CREATE TABLE video_expected_windows (expected_ordinal INTEGER PRIMARY KEY CHECK(expected_ordinal BETWEEN 0 AND 9223372036854775807), window_fingerprint TEXT NOT NULL UNIQUE CHECK(length(window_fingerprint)=64), source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64), stream_index INTEGER NOT NULL CHECK(stream_index BETWEEN 0 AND 9223372036854775807), start_pts INTEGER NOT NULL CHECK(start_pts BETWEEN 0 AND 9223372036854775807), end_pts_exclusive INTEGER NOT NULL CHECK(end_pts_exclusive BETWEEN 1 AND 9223372036854775807 AND end_pts_exclusive>start_pts), timebase_num INTEGER NOT NULL CHECK(timebase_num BETWEEN 1 AND 9223372036854775807), timebase_den INTEGER NOT NULL CHECK(timebase_den BETWEEN 1 AND 9223372036854775807), construction_id TEXT NOT NULL, sampling_policy_id TEXT NOT NULL, sampling_policy_version INTEGER NOT NULL CHECK(sampling_policy_version BETWEEN 1 AND 9223372036854775807))",
    "CREATE TABLE video_expected_occurrences (expected_ordinal INTEGER NOT NULL REFERENCES video_expected_windows(expected_ordinal), occurrence_id TEXT NOT NULL REFERENCES video_source_inventory(occurrence_id), source_revision_id TEXT NOT NULL, authorization_ref TEXT NOT NULL, temporal_binding_sha256 TEXT NOT NULL CHECK(length(temporal_binding_sha256)=64), PRIMARY KEY(expected_ordinal,occurrence_id))",
    "CREATE TABLE video_execution_outcomes (outcome_ordinal INTEGER PRIMARY KEY CHECK(outcome_ordinal BETWEEN 0 AND 9223372036854775807), subject_kind TEXT NOT NULL CHECK(subject_kind IN('OCCURRENCE','WINDOW')), subject_id TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN('PENDING','COMMITTED','UNAVAILABLE','NOT_OBSERVED','WITHHELD_BY_AUTHORIZATION','FAILED')), vector_row_id INTEGER, reason_code TEXT)",
    "CREATE TABLE video_windows (vector_row_id INTEGER PRIMARY KEY CHECK(vector_row_id BETWEEN 0 AND 9223372036854775807), window_fingerprint TEXT NOT NULL UNIQUE REFERENCES video_expected_windows(window_fingerprint), metadata_json BLOB NOT NULL, metadata_sha256 TEXT NOT NULL CHECK(length(metadata_sha256)=64), vector_sha256 TEXT NOT NULL CHECK(length(vector_sha256)=64), processor_receipt_sha256 TEXT NOT NULL CHECK(length(processor_receipt_sha256)=64))",
    "CREATE TABLE video_window_frames (vector_row_id INTEGER NOT NULL REFERENCES video_windows(vector_row_id), ordinal INTEGER NOT NULL CHECK(ordinal BETWEEN 0 AND 9223372036854775807), frame_id TEXT NOT NULL, pts INTEGER NOT NULL CHECK(pts BETWEEN 0 AND 9223372036854775807), decoded_input_sha256 TEXT NOT NULL CHECK(length(decoded_input_sha256)=64), PRIMARY KEY(vector_row_id,ordinal), UNIQUE(vector_row_id,frame_id))",
    "CREATE TABLE video_window_occurrences (vector_row_id INTEGER NOT NULL REFERENCES video_windows(vector_row_id), occurrence_id TEXT NOT NULL REFERENCES video_source_inventory(occurrence_id), source_revision_id TEXT NOT NULL, authorization_ref TEXT NOT NULL, temporal_binding_sha256 TEXT NOT NULL CHECK(length(temporal_binding_sha256)=64), PRIMARY KEY(vector_row_id,occurrence_id))",
    "CREATE TABLE video_processor_receipts (vector_row_id INTEGER PRIMARY KEY REFERENCES video_windows(vector_row_id), schema_id TEXT NOT NULL CHECK(schema_id='vip07.video-processor-receipt.v1'), receipt_sha256 TEXT NOT NULL UNIQUE CHECK(length(receipt_sha256)=64), canonical_json BLOB NOT NULL, evidence_scope TEXT NOT NULL CHECK(evidence_scope IN('preflight','forward_bound')), retained_frame_count INTEGER NOT NULL CHECK(retained_frame_count BETWEEN 1 AND 9223372036854775807))",
    "CREATE INDEX video_execution_subject_idx ON video_execution_outcomes(subject_kind,subject_id)",
    "CREATE INDEX video_occurrence_source_idx ON video_window_occurrences(occurrence_id,source_revision_id)",
)


def _schema_sql_for_version(version: int) -> tuple[str, ...]:
    if version == 1:
        return _SCHEMA_SQL
    if version != 2:
        raise ValueError("VIDEO_SCHEMA_VERSION_UNSUPPORTED")
    signed = []
    for statement in _SCHEMA_SQL:
        updated = (
            statement.replace(
                "start_pts BETWEEN 0 AND 9223372036854775807",
                "start_pts BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
            .replace(
                "end_pts_exclusive BETWEEN 1 AND 9223372036854775807",
                "end_pts_exclusive BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
            .replace(
                "pts BETWEEN 0 AND 9223372036854775807",
                "pts BETWEEN -9223372036854775808 AND 9223372036854775807",
            )
        )
        signed.append(updated)
    return tuple(signed)


@dataclass
class VideoStore:
    paths: VideoRevisionPaths
    identity: VideoIdentity
    connection: sqlite3.Connection
    writer_lock: object
    active: bool = True

    def __enter__(self) -> "VideoStore":
        if not self.active:
            raise ValueError("VIDEO_STORE_CLOSED")
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        if self.active:
            self.active = False
            self.connection.close()

    def require_writer(self) -> sqlite3.Connection:
        if not self.active:
            raise ValueError("VIDEO_STORE_CLOSED")
        if getattr(self.writer_lock, "_fd", None) is None:
            raise ValueError("VIDEO_WRITER_OWNERSHIP_REQUIRED")
        return self.connection


def _sync_parent(path: Path) -> None:
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_new_file(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
    finally:
        os.close(fd)
    _sync_parent(path)


def _verify_sqlite_connection_pragmas(
    conn: sqlite3.Connection,
    journal_mode: object,
    sealed: bool,
) -> None:
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise ValueError("VIDEO_SQLITE_FOREIGN_KEYS_NOT_ENABLED")
    current_journal = str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
    if str(journal_mode).lower() != "wal" or current_journal != "wal":
        raise ValueError("VIDEO_SQLITE_WAL_NOT_ENABLED")
    if not sealed and conn.execute("PRAGMA synchronous").fetchone()[0] != 2:
        raise ValueError("VIDEO_SQLITE_SYNCHRONOUS_NOT_FULL")


def _connect_video_db(paths: VideoRevisionPaths) -> sqlite3.Connection:
    sealed = paths.seal_receipt.exists()
    target = f"file:{paths.database}?mode=ro&immutable=1" if sealed else str(paths.database)
    conn = sqlite3.connect(target, uri=sealed, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        if sealed:
            journal_mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        else:
            journal_mode = conn.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            conn.execute("PRAGMA synchronous=FULL")
        _verify_sqlite_connection_pragmas(conn, journal_mode, sealed)
        return conn
    except BaseException:
        conn.close()
        raise


def _seed_expected_windows_and_outcomes(
    conn: sqlite3.Connection,
    spec: VideoBuildSpec,
    start_ordinal: int,
) -> None:
    outcome_ordinal = start_ordinal
    window_cols = _EXPECTED_FIELDS[:-1]
    for window in spec.expected_coverage:
        conn.execute(
            "INSERT INTO video_expected_windows VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            tuple(window[key] for key in window_cols),
        )
        for binding in window["occurrence_bindings"]:  # type: ignore[attr-defined]
            conn.execute(
                "INSERT INTO video_expected_occurrences VALUES (?,?,?,?,?)",
                (window["expected_ordinal"],) + tuple(binding[key] for key in _BINDING_FIELDS),
            )
        conn.execute(
            "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
            (outcome_ordinal, "WINDOW", window["window_fingerprint"]),
        )
        outcome_ordinal += 1


def _initialize_video_db(
    conn: sqlite3.Connection,
    identity: VideoIdentity,
    spec: VideoBuildSpec,
) -> None:
    with conn:
        schema_version = int(identity.generation["video_storage_schema_version"])  # type: ignore[arg-type]
        for statement in _schema_sql_for_version(schema_version):
            conn.execute(statement)
        conn.execute(
            "INSERT INTO video_generation_state VALUES (1,?,?,?,?,?,?,?,?,?,?,?,'BUILDING',0,0,?)",
            (
                identity.video_generation_id,
                identity.video_revision_id,
                identity.video_space_id,
                identity.video_policy_id,
                identity.space["d01_fingerprint"],
                identity.declared_inventory_sha256,
                identity.expected_coverage_sha256,
                identity.immutable_manifest_sha256,
                identity.space["dimension"],
                identity.space["dtype"],
                identity.space["normalization_tolerance"],
                spec.qualification_mode,
            ),
        )
        for ordinal, entry in enumerate(spec.declared_inventory):
            conn.execute(
                "INSERT INTO video_source_inventory VALUES (?,?,?,?,?)",
                tuple(entry[key] for key in _INVENTORY_FIELDS),
            )
            conn.execute(
                "INSERT INTO video_execution_outcomes VALUES (?,?,?,'PENDING',NULL,NULL)",
                (ordinal, "OCCURRENCE", entry["occurrence_id"]),
            )
        _seed_expected_windows_and_outcomes(conn, spec, len(spec.declared_inventory))


def _spec_from_identity(identity: VideoIdentity) -> VideoBuildSpec:
    return VideoBuildSpec(
        space=identity.space,
        policy=identity.policy,
        runtime_identity=identity.runtime_identity,
        declared_inventory=identity.declared_inventory,
        expected_coverage=identity.expected_coverage,
        revision_id=identity.video_revision_id,
        qualification_mode=str(identity.generation["qualification_mode"]),
        video_storage_schema_version=int(identity.generation["video_storage_schema_version"]),  # type: ignore[arg-type]
    )


def _validate_existing_schema(
    tables: set[str],
    conn: sqlite3.Connection,
    identity: VideoIdentity,
) -> None:
    if tables != _EXPECTED_REVISION_TABLES:
        raise ValueError("VIDEO_SCHEMA_MISMATCH")
    row = conn.execute(
        "SELECT video_generation_id, video_revision_id, immutable_manifest_sha256 "
        "FROM video_generation_state WHERE singleton=1"
    ).fetchone()
    expected = (
        identity.video_generation_id,
        identity.video_revision_id,
        identity.immutable_manifest_sha256,
    )
    if row is None or tuple(row) != expected:
        raise ValueError("VIDEO_DATABASE_IDENTITY_MISMATCH")


def _ensure_revision_tables(
    conn: sqlite3.Connection,
    create: bool,
    identity: VideoIdentity,
) -> None:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )
    tables = {row[0] for row in rows}
    if not tables:
        if not create:
            raise ValueError("VIDEO_SCHEMA_MISSING")
        _initialize_video_db(conn, identity, _spec_from_identity(identity))
    else:
        _validate_existing_schema(tables, conn, identity)


def _check_existing_revision(paths: VideoRevisionPaths, identity: VideoIdentity) -> None:
    required_files = (paths.manifest, paths.database, paths.vectors)
    if not all(file_path.is_file() for file_path in required_files):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if paths.manifest.read_bytes() != canonical_json_bytes(identity.manifest):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")


def _prepare_revision_files(paths: VideoRevisionPaths, identity: VideoIdentity) -> None:
    if not paths.root.exists():
        paths.root.mkdir(parents=True)
        paths.staging.mkdir()
        _write_new_file(paths.vectors, b"")
        _write_new_file(paths.manifest, canonical_json_bytes(identity.manifest))
    else:
        _check_existing_revision(paths, identity)


def _validate_open_revision_preconditions(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    create: bool,
    allow_finalization: bool,
) -> None:
    expected_root = video_revision_paths(
        paths.root.parents[2], identity.video_generation_id, identity.video_revision_id,
    ).root
    if paths.root != expected_root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    if paths.finalization_intent.exists() and not allow_finalization:
        raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
    if not paths.root.exists() and not create:
        raise ValueError("VIDEO_REVISION_MISSING")


def _write_committed_mirror(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    rows: int,
    committed_bytes: int,
) -> None:
    payload = canonical_json_bytes({
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": rows,
        "committed_vector_bytes": committed_bytes,
    })
    fd, temporary = tempfile.mkstemp(prefix=".committed-mirror.", dir=paths.root)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, paths.committed_mirror)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    _sync_parent(paths.committed_mirror)


def _video_committed_counts(conn: sqlite3.Connection) -> tuple[int, int]:
    row = conn.execute(
        "SELECT committed_window_count, committed_vector_bytes "
        "FROM video_generation_state WHERE singleton=1"
    ).fetchone()
    if row is None:
        raise ValueError("VIDEO_GENERATION_STATE_MISSING")
    return (
        _require_i64(row[0], "COMMITTED_WINDOW_COUNT", minimum=0),
        _require_i64(row[1], "COMMITTED_VECTOR_BYTES", minimum=0),
    )


def _require_video_geometry(rows: int, size: int, width: int) -> None:
    from persistent_local_index.storage import require_committed_geometry

    require_committed_geometry(rows, size, width)


def _is_clean_wal_checkpoint(checkpoint: Any) -> bool:
    if checkpoint is None or checkpoint[0] != 0:
        return False
    return checkpoint[1] == checkpoint[2]


def _connect_snapshot_fd(fd: int) -> sqlite3.Connection:
    """Retry transient descriptor opens without resolving the source path again."""
    uri = f"file:/dev/fd/{fd}?mode=ro&immutable=1"
    for delay in (0.01, 0.03):
        try:
            return sqlite3.connect(uri, uri=True)
        except sqlite3.OperationalError as exc:
            if getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_CANTOPEN:
                raise
            time.sleep(delay)
    return sqlite3.connect(uri, uri=True)


def _open_video_database_snapshot(fd: int) -> sqlite3.Connection:
    os.lseek(fd, 0, os.SEEK_SET)
    connection = _connect_snapshot_fd(fd)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _read_manifest_inventory_from_database(
    database: Path | sqlite3.Connection,
) -> tuple[dict[str, object], ...]:
    db = (
        database
        if isinstance(database, sqlite3.Connection)
        else sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True)
    )
    try:
        return tuple(
            dict(zip(_INVENTORY_FIELDS, row))
            for row in db.execute(
                "SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref "
                "FROM video_source_inventory ORDER BY inventory_ordinal"
            )
        )
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


def _read_manifest_coverage_from_database(
    database: Path | sqlite3.Connection,
) -> tuple[dict[str, object], ...]:
    db = (
        database
        if isinstance(database, sqlite3.Connection)
        else sqlite3.connect(f"file:{database}?mode=ro&immutable=1", uri=True)
    )
    try:
        db.row_factory = sqlite3.Row
        result = []
        for row in db.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
            item = dict(row)
            item["occurrence_bindings"] = tuple(
                dict(zip(_BINDING_FIELDS, binding))
                for binding in db.execute(
                    "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                    "FROM video_expected_occurrences WHERE expected_ordinal=? ORDER BY occurrence_id",
                    (row["expected_ordinal"],),
                )
            )
            result.append(item)
        return tuple(result)
    finally:
        if not isinstance(database, sqlite3.Connection):
            db.close()


def _read_inventory_and_coverage_from_snapshot(
    paths: VideoRevisionPaths,
    database_fd: int | None,
) -> tuple[tuple[dict[str, object], ...], tuple[dict[str, object], ...]]:
    connection = _open_video_database_snapshot(database_fd) if database_fd is not None else None
    source: Path | sqlite3.Connection = paths.database if connection is None else connection
    try:
        raw_inventory = _read_manifest_inventory_from_database(source)
        inventory = tuple(
            {key: row[key] for key in _INVENTORY_FIELDS}
            for row in sorted(raw_inventory, key=lambda row: int(row["inventory_ordinal"]))  # type: ignore[arg-type]
        )
        return inventory, _read_manifest_coverage_from_database(source)
    finally:
        if connection is not None:
            connection.close()


def _identity_from_persisted(
    paths: VideoRevisionPaths,
    generation_id: str,
    revision_id: str,
    *,
    manifest_payload: bytes | None = None,
    database_payload: bytes | None = None,
    database_fd: int | None = None,
) -> VideoIdentity:
    manifest = parse_canonical_json(
        paths.manifest.read_bytes() if manifest_payload is None else manifest_payload
    )
    if (manifest.get("video_generation_id"), manifest.get("video_revision_id")) != (generation_id, revision_id):
        raise ValueError("VIDEO_MANIFEST_IDENTITY_MISMATCH")
    generation = manifest.get("generation")
    if type(generation) is not dict or set(generation) != set(_GENERATION_FIELDS):
        raise ValueError("VIDEO_GENERATION_FIELDS_INVALID")
    if database_payload is not None and database_fd is None:
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    inventory, coverage = _read_inventory_and_coverage_from_snapshot(paths, database_fd)
    identity = build_video_identity(VideoBuildSpec(
        space=manifest["space"],  # type: ignore[arg-type]
        policy=manifest["policy"],  # type: ignore[arg-type]
        runtime_identity=generation["runtime_identity"],
        declared_inventory=inventory,
        expected_coverage=coverage,
        revision_id=revision_id,
        qualification_mode=generation["qualification_mode"],
        video_storage_schema_version=generation["video_storage_schema_version"],
        processor_receipt_schema_id=generation["processor_receipt_schema_id"],
        seal_receipt_schema_id=generation["seal_receipt_schema_id"],
        admission_receipt_schema_id=generation["admission_receipt_schema_id"],
    ))
    if identity.manifest != manifest:
        raise ValueError("VIDEO_MANIFEST_IDENTITY_INVALID")
    return identity
