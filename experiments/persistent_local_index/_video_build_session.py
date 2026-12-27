"""Buffered segment writer and streaming SHA-256 helpers for video persistence."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import sqlite3
from typing import BinaryIO

import numpy as np

from gate0.canonical_json import canonical_json_bytes

DEFAULT_SEGMENT_MAX_WINDOWS = 128
DEFAULT_SEGMENT_MAX_VECTOR_BYTES = 16 * 1024 * 1024
DEFAULT_WAL_CHECKPOINT_THRESHOLD_BYTES = 16 * 1024 * 1024
STREAMING_SHA256_CHUNK_BYTES = 1024 * 1024

_METADATA_KEYS = (
    "source_sha256",
    "stream_index",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
    "construction_id",
    "sampling_policy_id",
    "sampling_policy_version",
)


def sha256_file_streaming(path: Path, *, chunk_bytes: int = STREAMING_SHA256_CHUNK_BYTES) -> str:
    """Compute SHA-256 hex digest of a file using fixed-size streaming reads."""
    if type(chunk_bytes) is not int or chunk_bytes <= 0:
        raise ValueError("SHA256_CHUNK_BYTES_INVALID")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_bytes):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class VideoWindowInput:
    window: object
    receipt: object
    occurrences: Sequence[Mapping[str, object]]
    vector: np.ndarray


@dataclass(frozen=True, slots=True)
class PreparedVideoWindow:
    fingerprint: str
    expected_ordinal: int
    frames: tuple[dict[str, object], ...]
    actual_bindings: tuple[dict[str, object], ...]
    metadata_bytes: bytes
    metadata_sha: str
    vector_bytes: bytes
    vector_sha: str
    receipt_bytes: bytes
    receipt_sha: str
    evidence_scope: str
    retained_frame_count: int


@dataclass(frozen=True, slots=True)
class _StagedVideoWindow:
    row_id: int
    outcome_ordinal: int
    prepared: PreparedVideoWindow


def _ensure_float32_array(vector: np.ndarray) -> np.ndarray:
    arr = np.asarray(vector)
    if arr.dtype.kind != "f" or arr.dtype.itemsize != 4:
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    return np.array(arr, dtype="<f4", order="C", copy=True)


def _check_unit_norm(private: np.ndarray, tolerance: float) -> None:
    norm = float(np.linalg.norm(private.astype(np.float64)))
    if norm == 0 or abs(norm - 1.0) > tolerance:
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")


def _validated_vector_bytes(vector: np.ndarray, space: Mapping[str, object]) -> bytes:
    private = _ensure_float32_array(vector)
    if private.shape != (space["dimension"],) or not np.isfinite(private).all():
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")
    _check_unit_norm(private, space["normalization_tolerance"])
    return private.tobytes(order="C")


def _validated_metadata(
    window: object, expected: Mapping[str, object], frames: list[dict[str, object]], fingerprint: str
) -> bytes:
    metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        "window_fingerprint": fingerprint,
        "frames": frames,
        **{key: getattr(window, key) for key in _METADATA_KEYS},
    }
    if any(metadata[key] != expected[key] for key in _METADATA_KEYS):
        raise ValueError("VIDEO_WINDOW_METADATA_MISMATCH")
    return canonical_json_bytes(metadata)


def _validated_occurrence_bindings(
    occurrences: Sequence[Mapping[str, object]], expected_bindings: Sequence[Mapping[str, object]]
) -> tuple[dict[str, object], ...]:
    from persistent_local_index import video_persistence as vp

    actual = tuple(
        vp._exact_object(value, vp._BINDING_FIELDS, "VIDEO_OCCURRENCE_BINDING") for value in occurrences
    )
    wanted = tuple(dict(binding) for binding in expected_bindings)
    if sorted(actual, key=lambda x: x["occurrence_id"]) != sorted(
        wanted, key=lambda x: x["occurrence_id"]
    ):
        raise ValueError("VIDEO_WINDOW_OCCURRENCE_BINDINGS_MISMATCH")
    return actual


def prepare_video_window(store: object, item: VideoWindowInput) -> PreparedVideoWindow:
    """Validate and serialize a single video window against VideoStore's O(1) index."""
    from persistent_local_index import video_persistence as vp

    window_record, receipt_bytes, receipt_sha = vp._snapshot_receipt(item.window, item.receipt)
    fingerprint = window_record["fingerprint"]
    expected = store.expected_by_fingerprint.get(fingerprint)
    if expected is None:
        raise ValueError("VIDEO_WINDOW_NOT_EXPECTED")
    metadata_bytes = _validated_metadata(item.window, expected, window_record["frames"], fingerprint)
    actual_bindings = _validated_occurrence_bindings(item.occurrences, expected["occurrence_bindings"])
    vector_bytes = _validated_vector_bytes(item.vector, store.identity.space)
    return PreparedVideoWindow(
        fingerprint=fingerprint,
        expected_ordinal=expected["expected_ordinal"],
        frames=tuple(window_record["frames"]),
        actual_bindings=actual_bindings,
        metadata_bytes=metadata_bytes,
        metadata_sha=vp._domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", metadata_bytes),
        vector_bytes=vector_bytes,
        vector_sha=vp._domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", vector_bytes),
        receipt_bytes=receipt_bytes,
        receipt_sha=receipt_sha,
        evidence_scope=item.receipt.evidence_scope,
        retained_frame_count=item.receipt.retained_frame_count,
    )


def _mark_completed_occurrences(
    conn: sqlite3.Connection,
    last_ordinals: Mapping[str, int],
    row_id: int,
    bindings: Sequence[Mapping[str, object]],
) -> None:
    for binding in bindings:
        if row_id == last_ordinals[binding["occurrence_id"]]:
            conn.execute(
                "UPDATE video_execution_outcomes SET status='COMMITTED' "
                "WHERE subject_kind='OCCURRENCE' AND subject_id=?",
                (binding["occurrence_id"],),
            )


def _insert_staged_window(
    conn: sqlite3.Connection, store: object, staged: _StagedVideoWindow
) -> None:
    from persistent_local_index import video_persistence as vp

    item = staged.prepared
    row_id = staged.row_id
    conn.execute(
        "INSERT INTO video_windows VALUES (?,?,?,?,?,?)",
        (row_id, item.fingerprint, item.metadata_bytes, item.metadata_sha, item.vector_sha, item.receipt_sha),
    )
    for frame in item.frames:
        conn.execute(
            "INSERT INTO video_window_frames VALUES (?,?,?,?,?)",
            (row_id, frame["ordinal"], frame["frame_id"], frame["pts"], frame["decoded_input_sha256"]),
        )
    for binding in item.actual_bindings:
        conn.execute(
            "INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)",
            (row_id,) + tuple(binding[key] for key in vp._BINDING_FIELDS),
        )
    conn.execute(
        "INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)",
        (
            row_id,
            "vip07.video-processor-receipt.v1",
            item.receipt_sha,
            item.receipt_bytes,
            item.evidence_scope,
            item.retained_frame_count,
        ),
    )
    conn.execute(
        "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? WHERE outcome_ordinal=?",
        (row_id, staged.outcome_ordinal),
    )
    _mark_completed_occurrences(conn, store.last_expected_ordinal_by_occurrence, row_id, item.actual_bindings)


def _verify_unresolved_commit(
    store: object, expected_rows: int, expected_bytes: int, last_staged: _StagedVideoWindow
) -> None:
    from persistent_local_index import video_persistence as vp

    check = sqlite3.connect(f"file:{store.paths.database}?mode=ro", uri=True)
    try:
        state = check.execute(
            "SELECT committed_window_count,committed_vector_bytes FROM video_generation_state WHERE singleton=1"
        ).fetchone()
        committed = check.execute(
            "SELECT vector_sha256 FROM video_windows WHERE vector_row_id=? AND window_fingerprint=?",
            (last_staged.row_id, last_staged.prepared.fingerprint),
        ).fetchone()
        if state != (expected_rows, expected_bytes) or committed != (last_staged.prepared.vector_sha,):
            raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")
    finally:
        check.close()
    store.connection = vp._connect_video_db(store.paths)


def _commit_staged_sqlite(
    store: object, staged_items: Sequence[_StagedVideoWindow], new_rows: int, new_bytes: int
) -> None:
    conn = store.connection
    try:
        conn.execute("BEGIN IMMEDIATE")
        for staged in staged_items:
            _insert_staged_window(conn, store, staged)
        conn.execute(
            "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
            (new_rows, new_bytes),
        )
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        conn.close()
        _verify_unresolved_commit(store, new_rows, new_bytes, staged_items[-1])


def maybe_passive_wal_checkpoint(store: object, threshold_bytes: int) -> bool:
    """Run a non-blocking PASSIVE WAL checkpoint when the -wal sidecar exceeds threshold."""
    if threshold_bytes <= 0:
        return False
    wal_path = Path(str(store.paths.database) + "-wal")
    if not wal_path.exists() or wal_path.stat().st_size < threshold_bytes:
        return False
    store.connection.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
    return True


def _invoke_fault_hook(store: object, stage: str) -> None:
    hook = getattr(store, "fault_hook", None)
    if hook is not None:
        hook(stage)


def _validate_pending_window(
    conn: sqlite3.Connection,
    staged_fingerprints: set[str],
    prepared: PreparedVideoWindow,
    next_row_id: int,
) -> int:
    if prepared.fingerprint in staged_fingerprints:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    outcome = conn.execute(
        "SELECT outcome_ordinal FROM video_execution_outcomes "
        "WHERE subject_kind='WINDOW' AND subject_id=? AND status='PENDING'",
        (prepared.fingerprint,),
    ).fetchone()
    if outcome is None:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    if prepared.expected_ordinal != next_row_id:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    return int(outcome[0])


def _require_positive_int(value: object, label: str) -> int:
    if type(value) is not int or value < 1:
        raise ValueError(f"{label}_INVALID")
    return value


class VideoBuildSession:
    """Context-managed buffered segment writer over an open VideoStore."""

    def __init__(
        self,
        store: object,
        *,
        max_windows: int = DEFAULT_SEGMENT_MAX_WINDOWS,
        max_vector_bytes: int = DEFAULT_SEGMENT_MAX_VECTOR_BYTES,
    ) -> None:
        self._store = store
        self._max_windows = _require_positive_int(max_windows, "VIDEO_BUILD_SESSION_MAX_WINDOWS")
        self._max_vector_bytes = _require_positive_int(
            max_vector_bytes, "VIDEO_BUILD_SESSION_MAX_VECTOR_BYTES"
        )
        self.wal_checkpoint_threshold_bytes = DEFAULT_WAL_CHECKPOINT_THRESHOLD_BYTES
        self._row_width = int(store.identity.space["dimension"]) * 4
        self._vector_handle: BinaryIO | None = None
        self._staged: list[_StagedVideoWindow] = []
        self._staged_fingerprints: set[str] = set()
        self._staged_bytes = 0
        self._entered = False

    @property
    def buffered_count(self) -> int:
        return len(self._staged)

    @property
    def buffered_bytes(self) -> int:
        return self._staged_bytes

    @property
    def has_unflushed_buffer(self) -> bool:
        return bool(self._staged)

    @property
    def should_flush(self) -> bool:
        return (
            len(self._staged) >= self._max_windows
            or self._staged_bytes >= self._max_vector_bytes
        )

    def _clear_buffer(self) -> None:
        self._staged.clear()
        self._staged_fingerprints.clear()
        self._staged_bytes = 0

    def _detach_from_store(self) -> None:
        if self._store._active_build_session is self:
            self._store._active_build_session = None
        self._entered = False

    def __enter__(self) -> "VideoBuildSession":
        from persistent_local_index import video_persistence as vp

        conn = self._store.require_writer()
        vp._read_finalization_intent(self._store)
        if self._store._active_build_session is not None:
            raise ValueError("VIDEO_BUILD_SESSION_ALREADY_ACTIVE")
        committed_rows, committed_bytes = vp._video_committed_counts(conn)
        vp._require_video_geometry(committed_rows, committed_bytes, self._row_width)
        if self._store.paths.vectors.stat().st_size != committed_bytes:
            raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
        self._vector_handle = self._store.paths.vectors.open("ab")
        self._store._active_build_session = self
        self._entered = True
        return self

    def __exit__(self, exc_type: object, *_: object) -> None:
        if exc_type is not None:
            self.discard()
            return
        leftover = bool(self._staged)
        self._close_handle()
        self._detach_from_store()
        if leftover:
            self._store._has_unflushed_exit_buffer = True

    def _close_handle(self) -> None:
        if self._vector_handle is not None:
            try:
                self._vector_handle.close()
            finally:
                self._vector_handle = None

    def discard(self) -> None:
        """Discard uncommitted buffered windows and close the open vector handle."""
        self._clear_buffer()
        self._close_handle()
        self._detach_from_store()

    def _require_open(self) -> sqlite3.Connection:
        from persistent_local_index import video_persistence as vp

        if not self._entered or self._vector_handle is None:
            raise ValueError("VIDEO_BUILD_SESSION_NOT_OPEN")
        conn = self._store.require_writer()
        vp._read_finalization_intent(self._store)
        return conn

    def _prepare_flush_state(self, conn: sqlite3.Connection) -> tuple[int, int]:
        from persistent_local_index import video_persistence as vp

        committed_rows, committed_bytes = vp._video_committed_counts(conn)
        vp._require_video_geometry(committed_rows, committed_bytes, self._row_width)
        if self._store.paths.vectors.stat().st_size != committed_bytes:
            raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
        if self._staged[0].row_id != committed_rows:
            raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
        return committed_rows, committed_bytes

    def _write_and_fsync_vectors(self) -> int:
        payload = b"".join(item.prepared.vector_bytes for item in self._staged)
        self._vector_handle.write(payload)
        self._vector_handle.flush()
        os.fsync(self._vector_handle.fileno())
        _invoke_fault_hook(self._store, "vector_fsynced")
        return len(payload)

    def stage(
        self,
        window: object,
        receipt: object,
        occurrences: Sequence[Mapping[str, object]],
        vector: np.ndarray,
    ) -> list[str]:
        """Validate and buffer one window; auto-flush when segment thresholds are reached."""
        from persistent_local_index import video_persistence as vp

        conn = self._require_open()
        prepared = prepare_video_window(
            self._store, VideoWindowInput(window, receipt, occurrences, vector)
        )
        committed_rows, committed_bytes = vp._video_committed_counts(conn)
        next_row_id = committed_rows + len(self._staged)
        vp._require_i64(next_row_id + 1, "COMMITTED_WINDOW_COUNT", minimum=0)
        vp._require_i64(
            committed_bytes + self._staged_bytes + len(prepared.vector_bytes),
            "COMMITTED_VECTOR_BYTES",
            minimum=0,
        )
        outcome_ordinal = _validate_pending_window(conn, self._staged_fingerprints, prepared, next_row_id)
        self._staged.append(_StagedVideoWindow(next_row_id, outcome_ordinal, prepared))
        self._staged_fingerprints.add(prepared.fingerprint)
        self._staged_bytes += len(prepared.vector_bytes)
        return self.flush() if self.should_flush else []

    def flush(self) -> list[str]:
        """Durably commit all buffered windows in one segment barrier and return their fingerprints."""
        from persistent_local_index import video_persistence as vp

        conn = self._require_open()
        if not self._staged:
            return []
        committed_rows, committed_bytes = self._prepare_flush_state(conn)
        written_bytes = self._write_and_fsync_vectors()
        new_rows = committed_rows + len(self._staged)
        new_bytes = committed_bytes + written_bytes
        _commit_staged_sqlite(self._store, self._staged, new_rows, new_bytes)
        _invoke_fault_hook(self._store, "sqlite_committed")
        maybe_passive_wal_checkpoint(self._store, self.wal_checkpoint_threshold_bytes)
        vp._write_committed_mirror(self._store.paths, self._store.identity, new_rows, new_bytes)
        committed_fingerprints = [item.prepared.fingerprint for item in self._staged]
        self._clear_buffer()
        return committed_fingerprints
