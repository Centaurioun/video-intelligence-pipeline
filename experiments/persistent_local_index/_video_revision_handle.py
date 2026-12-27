"""Streaming fd-pinned SHA-256 verification and mmap handle for admitted video revisions."""
from __future__ import annotations

from dataclasses import dataclass, field
import errno
import hashlib
import mmap
import os
from pathlib import Path
import sqlite3
import stat
import threading
from types import MappingProxyType
from typing import Any, Mapping, Sequence
import weakref

import numpy as np

STREAM_CHUNK_BYTES = 1024 * 1024
MAX_ADMITTED_VIDEO_CONTROL_BYTES = 16 * 1024 * 1024
VECTOR_NORM_CHUNK_ROWS = 4096
SQLITE_IN_CHUNK_SIZE = 500

_ADMITTED_VIDEO_HANDLE_SEAL = object()
_CONTROL_KEYS = frozenset({"manifest", "seal", "admission"})
_ALL_ARTIFACT_KEYS = ("manifest", "database", "vectors", "seal", "admission")

FileSignature = tuple[int, int, int, int, int]


def file_signature(path: Path) -> FileSignature:
    """Return regular-file identity signature without following symlinks."""
    try:
        info = path.lstat()
    except OSError as exc:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED") from exc
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _fstat_signature(fd: int) -> tuple[FileSignature, int]:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    sig = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return sig, info.st_size


def _open_regular_readonly(path: Path) -> int:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, os.O_RDONLY | nofollow)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR") from exc
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED") from exc


def _stream_hash_only(fd: int) -> tuple[str, int, None]:
    hasher = hashlib.sha256()
    total = 0
    while chunk := os.read(fd, STREAM_CHUNK_BYTES):
        hasher.update(chunk)
        total += len(chunk)
    return hasher.hexdigest(), total, None


def _stream_hash_buffered(fd: int, buffer_limit: int) -> tuple[str, int, bytes]:
    hasher = hashlib.sha256()
    total = 0
    chunks: list[bytes] = []
    while chunk := os.read(fd, STREAM_CHUNK_BYTES):
        hasher.update(chunk)
        total += len(chunk)
        if total > buffer_limit:
            raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_TOO_LARGE")
        chunks.append(chunk)
    return hasher.hexdigest(), total, b"".join(chunks)


def _stream_hash_fd(fd: int, *, buffer_limit: int | None) -> tuple[str, int, bytes | None]:
    if buffer_limit is None:
        return _stream_hash_only(fd)
    return _stream_hash_buffered(fd, buffer_limit)


def _assert_fd_unchanged(path: Path, fd: int, before_sig: FileSignature) -> None:
    after_sig, _ = _fstat_signature(fd)
    if after_sig != before_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    if file_signature(path) != before_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _verify_captured_fd(
    path: Path, fd: int, expected_sig: FileSignature, *, buffer_limit: int | None,
) -> tuple[str, int, bytes | None]:
    before_sig, before_size = _fstat_signature(fd)
    if before_sig != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    if buffer_limit is not None and before_size > buffer_limit:
        raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_TOO_LARGE")
    digest, total, raw = _stream_hash_fd(fd, buffer_limit=buffer_limit)
    if total != before_size:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    _assert_fd_unchanged(path, fd, before_sig)
    return digest, total, raw


@dataclass
class CapturedAdmittedArtifacts:
    """Streaming-verified control payloads, SHA-256 digests, and pinned fds."""

    control_payloads: dict[str, bytes]
    sha256s: dict[str, str]
    sizes: dict[str, int]
    signatures: dict[str, FileSignature]
    database_fd: int | None
    vectors_fd: int | None

    def close(self) -> None:
        """Deterministically close any retained file descriptors."""
        db_fd, vec_fd = self.database_fd, self.vectors_fd
        self.database_fd = None
        self.vectors_fd = None
        _close_fds(db_fd, vec_fd)


def _safe_close_fd(fd: int | None) -> OSError | None:
    if fd is None:
        return None
    try:
        os.close(fd)
    except OSError as exc:
        return exc
    return None


def _close_fds(*fds: int | None) -> None:
    first_error: OSError | None = None
    for fd in fds:
        err = _safe_close_fd(fd)
        if err is not None and first_error is None:
            first_error = err
    if first_error is not None:
        raise first_error


def _named_artifact_paths(paths: Any) -> dict[str, Path]:
    return {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }


def _is_missing_path(path: Path) -> bool:
    return not path.exists() and not path.is_symlink()


def _check_artifact_presence(named_paths: Mapping[str, Path]) -> None:
    if any(_is_missing_path(named_paths[k]) for k in ("manifest", "database", "vectors")):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if any(_is_missing_path(named_paths[k]) for k in ("seal", "admission")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")


def _capture_single_artifact(
    key: str, path: Path, expected_sig: FileSignature,
) -> tuple[str, int, bytes | None, int | None]:
    fd = _open_regular_readonly(path)
    keep_fd = key in ("database", "vectors")
    buf_limit = MAX_ADMITTED_VIDEO_CONTROL_BYTES if key in _CONTROL_KEYS else None
    try:
        digest, total, raw = _verify_captured_fd(path, fd, expected_sig, buffer_limit=buf_limit)
    except BaseException:
        os.close(fd)
        raise
    if not keep_fd:
        os.close(fd)
        return digest, total, raw, None
    return digest, total, raw, fd


def _capture_all_artifacts(
    named_paths: Mapping[str, Path],
    initial: Mapping[str, FileSignature],
    retained: dict[str, int],
) -> tuple[dict[str, bytes], dict[str, str], dict[str, int]]:
    control_payloads: dict[str, bytes] = {}
    sha256s: dict[str, str] = {}
    sizes: dict[str, int] = {}
    for key, path in named_paths.items():
        digest, total, raw, kept_fd = _capture_single_artifact(key, path, initial[key])
        sha256s[key] = digest
        sizes[key] = total
        if raw is not None:
            control_payloads[key] = raw
        if kept_fd is not None:
            retained[key] = kept_fd
    return control_payloads, sha256s, sizes


def capture_admitted_video_artifacts(paths: Any) -> CapturedAdmittedArtifacts:
    """Pin and stream-hash all five sealed artifacts without buffering large files."""
    named_paths = _named_artifact_paths(paths)
    _check_artifact_presence(named_paths)
    initial = {key: file_signature(path) for key, path in named_paths.items()}
    retained: dict[str, int] = {}
    try:
        control_payloads, sha256s, sizes = _capture_all_artifacts(named_paths, initial, retained)
    except BaseException:
        _close_fds(*retained.values())
        raise
    return CapturedAdmittedArtifacts(
        control_payloads=control_payloads,
        sha256s=sha256s,
        sizes=sizes,
        signatures=initial,
        database_fd=retained["database"],
        vectors_fd=retained["vectors"],
    )


def ensure_admitted_artifacts_unchanged(
    paths: Any, signatures: Mapping[str, FileSignature],
) -> None:
    """Confirm none of the five sealed artifact paths changed during open."""
    named_paths = _named_artifact_paths(paths)
    if any(file_signature(named_paths[key]) != sig for key, sig in signatures.items()):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def open_readonly_sqlite_fd(fd: int) -> sqlite3.Connection:
    """Open an immutable read-only SQLite connection pinned to an already-hashed fd."""
    os.lseek(fd, 0, os.SEEK_SET)
    conn = sqlite3.connect(
        f"file:/dev/fd/{fd}?mode=ro&immutable=1", uri=True, check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def map_vectors_readonly(
    vectors_fd: int, window_count: int, dimension: int,
) -> tuple[mmap.mmap | None, np.ndarray]:
    """Map vectors_fd read-only as a <f4 (W, D) NumPy view (handling W == 0)."""
    expected_bytes = window_count * dimension * 4
    if expected_bytes == 0:
        empty = np.empty((0, dimension), dtype="<f4")
        empty.setflags(write=False)
        return None, empty
    mapping = mmap.mmap(vectors_fd, expected_bytes, access=mmap.ACCESS_READ)
    try:
        view = np.frombuffer(mapping, dtype="<f4", count=window_count * dimension)
        matrix = view.reshape((window_count, dimension))
        matrix.setflags(write=False)
        return mapping, matrix
    except BaseException:
        mapping.close()
        raise


def validate_vectors_chunked(
    vector_source: np.ndarray | bytes | Any,
    expected_sha256s: Sequence[str],
    dimension: int,
    tolerance: float,
) -> None:
    """Validate per-row vector SHA-256 and float64 norms in bounded chunks."""
    total_rows = len(expected_sha256s)
    if total_rows == 0:
        return
    for start in range(0, total_rows, VECTOR_NORM_CHUNK_ROWS):
        end = min(start + VECTOR_NORM_CHUNK_ROWS, total_rows)
        chunk = _read_vector_chunk(vector_source, start, end, dimension)
        _validate_chunk_hashes(chunk, expected_sha256s, start)
        _validate_chunk_norms(chunk, tolerance)


def _read_vector_chunk(
    source: Any, start: int, end: int, dimension: int,
) -> np.ndarray:
    count = end - start
    row_bytes = dimension * 4
    if isinstance(source, np.ndarray):
        chunk = source[start:end]
        if chunk.shape != (count, dimension):
            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
        return chunk
    if isinstance(source, (bytes, bytearray, memoryview)):
        raw = source[start * row_bytes:end * row_bytes]
    else:
        source.seek(start * row_bytes)
        raw = source.read(count * row_bytes)
    if len(raw) != count * row_bytes:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    return np.frombuffer(raw, dtype="<f4").reshape((count, dimension))


def _validate_chunk_hashes(
    chunk: np.ndarray, expected_sha256s: Sequence[str], start: int,
) -> None:
    prefix = b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00"
    for offset in range(chunk.shape[0]):
        row_raw = chunk[offset].tobytes()
        digest = hashlib.sha256(prefix + row_raw).hexdigest()
        if digest != expected_sha256s[start + offset]:
            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")


def _validate_chunk_norms(chunk: np.ndarray, tolerance: float) -> None:
    if not np.isfinite(chunk).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    chunk64 = chunk.astype(np.float64, copy=False)
    norms = np.linalg.norm(chunk64, axis=1)
    if not np.isfinite(norms).all() or np.any(np.abs(norms - 1.0) > tolerance):
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")


def fetch_grouped_rows(conn: sqlite3.Connection, query: str) -> dict[int, list[sqlite3.Row]]:
    """Execute one ordered query and group rows by leading integer key."""
    grouped: dict[int, list[sqlite3.Row]] = {}
    for row in conn.execute(query):
        grouped.setdefault(row[0], []).append(row)
    return grouped


def compute_logical_records_sha256(conn: sqlite3.Connection) -> str:
    """Compute logical records digest without N+1 SQLite queries."""
    from .video_persistence import canonical_json_bytes

    projections = {
        "declared_inventory": "SELECT * FROM video_source_inventory ORDER BY inventory_ordinal",
        "execution_outcomes": "SELECT * FROM video_execution_outcomes ORDER BY outcome_ordinal",
        "windows": "SELECT * FROM video_windows ORDER BY vector_row_id",
        "window_frames": "SELECT * FROM video_window_frames ORDER BY vector_row_id,ordinal",
        "occurrence_bindings": "SELECT * FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id",
        "processor_receipts": "SELECT * FROM video_processor_receipts ORDER BY vector_row_id",
    }
    records: dict[str, list[dict[str, object]]] = {}
    for name, query in projections.items():
        records[name] = _collect_projection_rows(conn, query)
    bindings_by_ordinal = _fetch_expected_occurrences_grouped(conn)
    expected_coverage = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = bindings_by_ordinal.get(row["expected_ordinal"], [])
        expected_coverage.append(item)
    records["expected_coverage"] = expected_coverage
    payload = canonical_json_bytes(records)
    return hashlib.sha256(b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00" + payload).hexdigest()


def _collect_projection_rows(conn: sqlite3.Connection, query: str) -> list[dict[str, object]]:
    from .video_persistence import parse_canonical_json

    values: list[dict[str, object]] = []
    for row in conn.execute(query):
        item = dict(row)
        for key in ("metadata_json", "canonical_json"):
            val = item.get(key)
            if isinstance(val, bytes):
                item[key] = parse_canonical_json(val)
        values.append(item)
    return values


def _fetch_expected_occurrences_grouped(
    conn: sqlite3.Connection,
) -> dict[int, list[dict[str, object]]]:
    grouped: dict[int, list[dict[str, object]]] = {}
    query = (
        "SELECT expected_ordinal,occurrence_id,source_revision_id,"
        "authorization_ref,temporal_binding_sha256 "
        "FROM video_expected_occurrences ORDER BY expected_ordinal,occurrence_id"
    )
    for row in conn.execute(query):
        ordinal = row["expected_ordinal"]
        grouped.setdefault(ordinal, []).append({
            "occurrence_id": row["occurrence_id"],
            "source_revision_id": row["source_revision_id"],
            "authorization_ref": row["authorization_ref"],
            "temporal_binding_sha256": row["temporal_binding_sha256"],
        })
    return grouped


def _is_sha256_str(value: object) -> bool:
    return type(value) is str and len(value) == 64


def authenticated_handle_digest(handle: "AdmittedVideoRevisionHandle") -> str:
    """O(1) commitment digest bound to identity, all 5 artifact SHA-256s, and logical records."""
    from .video_persistence import canonical_json_bytes

    logical_sha = handle.seal.get("logical_records_sha256")
    if not _is_sha256_str(logical_sha):
        raise ValueError("VIDEO_HANDLE_LOGICAL_RECORDS_DIGEST_MISSING")
    commitments = {key: handle.artifact_commitments.get(key) for key in _ALL_ARTIFACT_KEYS}
    if not all(_is_sha256_str(v) for v in commitments.values()):
        raise ValueError("VIDEO_HANDLE_ARTIFACT_COMMITMENTS_INVALID")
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


def _safe_close_resource(resource: Any) -> None:
    if resource is not None:
        resource.close()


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
        self._lock = threading.Lock()
        self._state: dict[str, Any] = {
            "closed": False,
            "database_fd": init.database_fd,
            "vectors_fd": init.vectors_fd,
            "connection": None,
            "mmap": None,
            "vector_matrix": None,
        }
        try:
            self._state["connection"] = open_readonly_sqlite_fd(init.database_fd)
            mapping, matrix = map_vectors_readonly(
                init.vectors_fd, init.window_count, init.dimension,
            )
            self._state["mmap"] = mapping
            self._state["vector_matrix"] = matrix
        except BaseException:
            _cleanup_handle_resources(self._state)
            raise
        self._finalizer = weakref.finalize(self, _cleanup_handle_resources, self._state)
        self.authentication_sha256 = authenticated_handle_digest(self)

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
        if type(window_fingerprint) is not str or not window_fingerprint:
            return None
        with self._lock:
            conn = self._require_open()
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
        from .video_persistence import (
            AdmittedVideoRevisionSnapshot,
            _ADMITTED_VIDEO_SNAPSHOT_SEAL,
            _authenticated_snapshot_digest,
        )
        from dataclasses import replace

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
