"""Context-managed, fd-pinned, mmap-backed handle for admitted video revisions."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import sqlite3
import threading
from types import MappingProxyType
from typing import Any, Mapping, Sequence
import weakref

import numpy as np

from ._video_artifact_capture import (
    CapturedAdmittedArtifacts,
    FileSignature,
    MAX_ADMITTED_VIDEO_CONTROL_BYTES,
    STREAM_CHUNK_BYTES,
    _close_fds,
    _safe_close_resource,
    capture_admitted_video_artifacts,
    ensure_admitted_artifacts_unchanged,
    file_signature,
)
from ._video_vector_validation import (
    VECTOR_NORM_CHUNK_ROWS,
    compute_logical_records_sha256,
    fetch_grouped_rows,
    map_vectors_readonly,
    open_readonly_sqlite_fd,
    validate_vectors_chunked,
)

SQLITE_IN_CHUNK_SIZE = 500
_ADMITTED_VIDEO_HANDLE_SEAL = object()
_ALL_ARTIFACT_KEYS = ("manifest", "database", "vectors", "seal", "admission")


def _is_sha256_str(value: object) -> bool:
    if type(value) is not str:
        return False
    return len(value) == 64


def _validated_artifact_commitments(commitments: Mapping[str, str]) -> dict[str, object]:
    resolved = {key: commitments.get(key) for key in _ALL_ARTIFACT_KEYS}
    for value in resolved.values():
        if not _is_sha256_str(value):
            raise ValueError("VIDEO_HANDLE_ARTIFACT_COMMITMENTS_INVALID")
    return resolved


def authenticated_handle_digest(handle: "AdmittedVideoRevisionHandle") -> str:
    """O(1) commitment digest bound to identity, all 5 artifact SHA-256s, and logical records."""
    from .video_persistence import canonical_json_bytes

    logical_sha = handle.seal.get("logical_records_sha256")
    if not _is_sha256_str(logical_sha):
        raise ValueError("VIDEO_HANDLE_LOGICAL_RECORDS_DIGEST_MISSING")
    commitments = _validated_artifact_commitments(handle.artifact_commitments)
    projection = {
        "generation_id": handle.generation_id,
        "revision_id": handle.revision_id,
        "video_space_id": handle.video_space_id,
        "runtime_identity": handle.runtime_identity,
        "artifact_commitments": commitments,
        "logical_records_sha256": logical_sha,
    }
    payload = canonical_json_bytes(projection)
    return hashlib.sha256(b"VIP07:AUTHENTICATED-VIDEO-HANDLE:v1\x00" + payload).hexdigest()


def _freeze_value(value: object) -> object:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze_value(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_freeze_value(item) for item in value)
    return value


def _cleanup_handle_resources(state: dict[str, Any]) -> None:
    """Idempotent deterministic resource cleanup (shared by close() and finalizer)."""
    state["closed"] = True
    state["vector_matrix"] = None
    mapping = state.pop("mmap", None)
    conn = state.pop("connection", None)
    db_fd = state.pop("database_fd", None)
    vec_fd = state.pop("vectors_fd", None)
    try:
        _safe_close_resource(mapping)
    finally:
        try:
            _safe_close_resource(conn)
        finally:
            _close_fds(db_fd, vec_fd)


@dataclass(frozen=True)
class HandleInitPayload:
    """Bundled verified metadata for constructing an AdmittedVideoRevisionHandle."""

    generation_id: str
    revision_id: str
    video_space_id: str
    runtime_identity: str
    space: Mapping[str, object]
    policy: Mapping[str, object]
    generation: Mapping[str, object]
    seal: Mapping[str, object]
    artifact_commitments: Mapping[str, str]
    declared_inventory: tuple[Mapping[str, object], ...]
    expected_coverage: tuple[Mapping[str, object], ...]
    window_count: int
    dimension: int
    database_fd: int
    vectors_fd: int


class AdmittedVideoRevisionHandle:
    """Context-managed, fd-pinned, mmap-backed handle to a verified admitted video revision."""

    def __init__(self, init: HandleInitPayload, *, _seal: object = None) -> None:
        if _seal is not _ADMITTED_VIDEO_HANDLE_SEAL:
            raise TypeError("AdmittedVideoRevisionHandle is reader-issued")
        self._seal = _seal
        self._bind_metadata(init)
        self._lock = threading.Lock()
        self._state = self._open_pinned_resources(init)
        self._finalizer = weakref.finalize(self, _cleanup_handle_resources, self._state)
        self.authentication_sha256 = authenticated_handle_digest(self)

    def _bind_metadata(self, init: HandleInitPayload) -> None:
        self.generation_id = init.generation_id
        self.revision_id = init.revision_id
        self.video_space_id = init.video_space_id
        self.runtime_identity = init.runtime_identity
        self.space = init.space
        self.policy = init.policy
        self.generation = init.generation
        self.seal = init.seal
        self.artifact_commitments = init.artifact_commitments
        self.declared_inventory = init.declared_inventory
        self.expected_coverage = init.expected_coverage
        self.window_count = init.window_count
        self.dimension = init.dimension

    @staticmethod
    def _open_pinned_resources(init: HandleInitPayload) -> dict[str, Any]:
        state: dict[str, Any] = {
            "closed": False,
            "database_fd": init.database_fd,
            "vectors_fd": init.vectors_fd,
            "connection": None,
            "mmap": None,
            "vector_matrix": None,
        }
        try:
            state["connection"] = open_readonly_sqlite_fd(init.database_fd)
            mapping, matrix = map_vectors_readonly(
                init.vectors_fd, init.window_count, init.dimension,
            )
            state["mmap"] = mapping
            state["vector_matrix"] = matrix
        except BaseException:
            _cleanup_handle_resources(state)
            raise
        return state

    @property
    def is_closed(self) -> bool:
        return bool(self._state["closed"])

    def _require_open(self) -> sqlite3.Connection:
        if self._state["closed"]:
            raise ValueError("VIDEO_REVISION_HANDLE_CLOSED")
        return self._state["connection"]

    @property
    def vector_matrix(self) -> np.ndarray:
        if self._state["closed"]:
            raise ValueError("VIDEO_REVISION_HANDLE_CLOSED")
        return self._state["vector_matrix"]

    def __enter__(self) -> "AdmittedVideoRevisionHandle":
        self._require_open()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        with self._lock:
            if not self._state["closed"]:
                self._finalizer.detach()
                _cleanup_handle_resources(self._state)

    def fetch_records_by_row_ids(self, row_ids: Sequence[int]) -> dict[int, Any]:
        """Lazily hydrate AdmittedVideoWindowRecord objects for specific vector_row_ids."""
        if not row_ids:
            return {}
        unique_ids = sorted(set(int(rid) for rid in row_ids))
        with self._lock:
            conn = self._require_open()
            return _hydrate_records_for_row_ids(conn, unique_ids)

    def fetch_window_by_fingerprint(self, window_fingerprint: str) -> Any | None:
        """Indexed SQLite lookup for a single window record by window_fingerprint."""
        if type(window_fingerprint) is not str:
            return None
        if not window_fingerprint:
            return None
        with self._lock:
            return _fetch_single_window_by_fingerprint(self._require_open(), window_fingerprint)

    def window_fingerprints(self) -> tuple[str, ...]:
        """Return ordered window fingerprints without hydrating full metadata."""
        with self._lock:
            conn = self._require_open()
            rows = conn.execute(
                "SELECT window_fingerprint FROM video_windows ORDER BY vector_row_id"
            )
            return tuple(row[0] for row in rows)

    def source_sha256s(self) -> frozenset[str]:
        """Return distinct source_sha256 values across committed windows."""
        with self._lock:
            conn = self._require_open()
            rows = conn.execute(
                "SELECT DISTINCT ew.source_sha256 "
                "FROM video_windows w JOIN video_expected_windows ew USING(window_fingerprint)"
            )
            return frozenset(row[0] for row in rows)

    def source_occurrence_asset_ids(self) -> tuple[tuple[str, str], ...]:
        """Return (source_sha256, source_revision_id) pairs ordered by window and occurrence."""
        with self._lock:
            conn = self._require_open()
            rows = conn.execute(
                "SELECT ew.source_sha256, o.source_revision_id "
                "FROM video_windows w "
                "JOIN video_expected_windows ew USING(window_fingerprint) "
                "JOIN video_window_occurrences o USING(vector_row_id) "
                "ORDER BY w.vector_row_id, o.occurrence_id"
            )
            return tuple((row[0], row[1]) for row in rows)

    def to_snapshot(self) -> Any:
        """Materialize a legacy AdmittedVideoRevisionSnapshot from this handle."""
        from dataclasses import replace
        from .video_persistence import (
            AdmittedVideoRevisionSnapshot,
            _ADMITTED_VIDEO_SNAPSHOT_SEAL,
            _authenticated_snapshot_digest,
        )

        with self._lock:
            conn = self._require_open()
            row_ids = list(range(self.window_count))
            record_map = _hydrate_records_for_row_ids(conn, row_ids)
            records = tuple(record_map[rid] for rid in row_ids)
            matrix = self._state["vector_matrix"]
            vectors = tuple(matrix[rid].tobytes() for rid in row_ids)
        snapshot = AdmittedVideoRevisionSnapshot(
            generation_id=self.generation_id,
            revision_id=self.revision_id,
            video_space_id=self.video_space_id,
            runtime_identity=self.runtime_identity,
            space=self.space,
            policy=self.policy,
            records=records,
            vectors=vectors,
            declared_inventory=self.declared_inventory,
            expected_coverage=self.expected_coverage,
            generation=self.generation,
            seal=self.seal,
            artifact_commitments=self.artifact_commitments,
            _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
        )
        return replace(snapshot, authentication_sha256=_authenticated_snapshot_digest(snapshot))


def _fetch_single_window_by_fingerprint(
    conn: sqlite3.Connection, window_fingerprint: str,
) -> Any | None:
    row = conn.execute(
        "SELECT w.vector_row_id, ew.expected_ordinal, w.metadata_json, r.canonical_json "
        "FROM video_windows w "
        "JOIN video_expected_windows ew USING(window_fingerprint) "
        "JOIN video_processor_receipts r USING(vector_row_id) "
        "WHERE w.window_fingerprint = ?",
        (window_fingerprint,),
    ).fetchone()
    if row is None:
        return None
    bindings = _fetch_row_occurrences(conn, (row["vector_row_id"],))
    return _build_window_record(row, bindings.get(row["vector_row_id"], ()))


def _hydrate_records_for_row_ids(
    conn: sqlite3.Connection, row_ids: Sequence[int],
) -> dict[int, Any]:
    result: dict[int, Any] = {}
    for start in range(0, len(row_ids), SQLITE_IN_CHUNK_SIZE):
        chunk = row_ids[start:start + SQLITE_IN_CHUNK_SIZE]
        placeholders = ",".join("?" for _ in chunk)
        bindings = _fetch_row_occurrences(conn, chunk)
        query = (
            "SELECT w.vector_row_id, ew.expected_ordinal, w.metadata_json, r.canonical_json "
            "FROM video_windows w "
            "JOIN video_expected_windows ew USING(window_fingerprint) "
            "JOIN video_processor_receipts r USING(vector_row_id) "
            f"WHERE w.vector_row_id IN ({placeholders}) "
            "ORDER BY w.vector_row_id"
        )
        for row in conn.execute(query, tuple(chunk)):
            rid = row["vector_row_id"]
            result[rid] = _build_window_record(row, bindings.get(rid, ()))
    return result


def _fetch_row_occurrences(
    conn: sqlite3.Connection, row_ids: Sequence[int],
) -> dict[int, tuple[Any, ...]]:
    from .video_persistence import VideoWindowOccurrence

    placeholders = ",".join("?" for _ in row_ids)
    query = (
        "SELECT vector_row_id, occurrence_id, source_revision_id, "
        "authorization_ref, temporal_binding_sha256 "
        "FROM video_window_occurrences "
        f"WHERE vector_row_id IN ({placeholders}) "
        "ORDER BY vector_row_id, occurrence_id"
    )
    grouped: dict[int, list[Any]] = {}
    for row in conn.execute(query, tuple(row_ids)):
        grouped.setdefault(row[0], []).append(
            VideoWindowOccurrence(row[1], row[2], row[3], row[4])
        )
    return {rid: tuple(items) for rid, items in grouped.items()}


def _build_window_record(row: sqlite3.Row, bindings: tuple[Any, ...]) -> Any:
    from .video_persistence import AdmittedVideoWindowRecord, parse_canonical_json

    metadata = parse_canonical_json(bytes(row["metadata_json"]))
    receipt = parse_canonical_json(bytes(row["canonical_json"]))
    return AdmittedVideoWindowRecord(
        vector_row_id=row["vector_row_id"],
        expected_ordinal=row["expected_ordinal"],
        metadata=_freeze_value(metadata),
        occurrence_bindings=bindings,
        processor_receipt=_freeze_value(receipt),
    )


__all__ = [
    "AdmittedVideoRevisionHandle",
    "CapturedAdmittedArtifacts",
    "FileSignature",
    "HandleInitPayload",
    "MAX_ADMITTED_VIDEO_CONTROL_BYTES",
    "SQLITE_IN_CHUNK_SIZE",
    "STREAM_CHUNK_BYTES",
    "VECTOR_NORM_CHUNK_ROWS",
    "_ADMITTED_VIDEO_HANDLE_SEAL",
    "_safe_close_resource",
    "authenticated_handle_digest",
    "capture_admitted_video_artifacts",
    "compute_logical_records_sha256",
    "ensure_admitted_artifacts_unchanged",
    "fetch_grouped_rows",
    "file_signature",
    "map_vectors_readonly",
    "open_readonly_sqlite_fd",
    "validate_vectors_chunked",
]
