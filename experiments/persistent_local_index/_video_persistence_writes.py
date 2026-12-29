"""Revision opening, atomic window append, and crash-recovery orchestration."""

from __future__ import annotations

import sqlite3
import os
import numpy as np
from collections.abc import Mapping, Sequence, Iterator
from dataclasses import dataclass
from typing import Any
from pathlib import Path
from contextlib import contextmanager

from ._video_persistence_constants import (
    _VIDEO_PROCESSOR_RECEIPT_DOMAIN,
    _VIDEO_WINDOW_VECTOR_DOMAIN,
    _VIDEO_WINDOW_METADATA_DOMAIN,
    _WINDOW_METADATA_COORD_FIELDS,
    _BINDING_FIELDS,
    _is_nonempty_str,
    _is_sha256_str,
    canonical_json_bytes,
    _domain_sha,
    _require_digest,
    _require_i64,
    _exact_object,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    VideoIdentity,
)
from ._video_persistence_db import (
    VideoStore,
    _sync_parent,
    _connect_video_db,
    _ensure_revision_tables,
    _prepare_revision_files,
    _validate_open_revision_preconditions,
    _write_committed_mirror,
    _video_committed_counts,
    _require_video_geometry,
    _is_clean_wal_checkpoint,
)
from ._video_persistence_validation import (
    _validate_committed_prefix,
    _read_finalization_intent,
)

@contextmanager
def open_video_revision(
    paths: VideoRevisionPaths,
    identity: VideoIdentity,
    *,
    create: bool,
    _allow_finalization: bool = False,
) -> Iterator[VideoStore]:
    from persistent_local_index.storage import WriterLock

    _validate_open_revision_preconditions(paths, identity, create, _allow_finalization)
    paths.root.parent.mkdir(parents=True, exist_ok=True)
    with WriterLock(paths.lock) as lock:
        if paths.finalization_intent.exists() and not _allow_finalization:
            raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")
        _prepare_revision_files(paths, identity)
        conn = _connect_video_db(paths)
        try:
            _ensure_revision_tables(conn, create, identity)
            store = VideoStore(paths, identity, conn, lock)
            try:
                yield store
            finally:
                store.close()
        except BaseException:
            conn.close()
            raise


def _receipt_tensor_digests(receipt: Any) -> tuple[str | None, str | None]:
    processor_digest = receipt.processor_tensor_sha256
    model_digest = receipt.model_consumed_tensor_sha256
    if receipt.evidence_scope == "preflight":
        if processor_digest is not None or model_digest is not None:
            raise ValueError("PREFLIGHT_RECEIPT_DIGESTS_MUST_BE_NULL")
        return None, None
    return (
        _require_digest(processor_digest, "PROCESSOR_TENSOR_SHA256"),
        _require_digest(model_digest, "MODEL_CONSUMED_TENSOR_SHA256"),
    )


def _snapshot_frames(window: Any) -> tuple[list[str], list[str], list[dict[str, object]]]:
    frame_ids: list[str] = []
    frame_digests: list[str] = []
    frames: list[dict[str, object]] = []
    previous_pts: int | None = None
    for ordinal, frame in enumerate(window.frames):
        if not _is_nonempty_str(frame.frame_id):
            raise ValueError("VIDEO_FRAME_ID_INVALID")
        pts = _require_i64(frame.pts, "FRAME_PTS")
        if previous_pts is not None and pts <= previous_pts:
            raise ValueError("VIDEO_FRAME_PTS_NOT_STRICTLY_INCREASING")
        if not (window.start_pts <= pts < window.end_pts_exclusive):
            raise ValueError("VIDEO_FRAME_PTS_OUTSIDE_WINDOW")
        digest = _require_digest(frame.decoded_input_sha256, "FRAME_DECODED_INPUT_SHA256")
        frame_ids.append(frame.frame_id)
        frame_digests.append(digest)
        frames.append({
            "ordinal": ordinal,
            "frame_id": frame.frame_id,
            "pts": pts,
            "decoded_input_sha256": digest,
        })
        previous_pts = pts
    return frame_ids, frame_digests, frames


def _is_exact_string_tuple(candidate: object, expected: tuple[str, ...]) -> bool:
    if type(candidate) is not tuple or any(type(v) is not str for v in candidate):
        return False
    return candidate == expected


def _is_exact_digest_tuple(candidate: object, expected: tuple[str, ...]) -> bool:
    if type(candidate) is not tuple or any(not _is_sha256_str(v) for v in candidate):
        return False
    return candidate == expected


def _validate_receipt_frame_alignment(
    receipt: Any,
    frame_ids: list[str],
    frame_digests: list[str],
) -> None:
    expected_ids = tuple(frame_ids)
    if not _is_exact_string_tuple(receipt.frame_ids, expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_IDS_MISMATCH")
    if not _is_exact_digest_tuple(receipt.decoded_input_sha256s, tuple(frame_digests)):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_DIGESTS_MISMATCH")
    _validate_receipt_count_and_scope(receipt, expected_ids)


def _validate_receipt_count_and_scope(receipt: Any, expected_ids: tuple[str, ...]) -> None:
    if type(receipt.retained_frame_count) is not int or receipt.retained_frame_count != len(expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_FRAME_COUNT_MISMATCH")
    if receipt.output_frame_ids is not None and not _is_exact_string_tuple(receipt.output_frame_ids, expected_ids):
        raise ValueError("PROCESSOR_RECEIPT_OUTPUT_IDS_INVALID")
    if type(receipt.evidence_scope) is not str or receipt.evidence_scope not in ("preflight", "forward_bound"):
        raise ValueError("PROCESSOR_RECEIPT_SCOPE_INVALID")


def _snapshot_receipt(window: object, receipt: object) -> tuple[dict[str, object], bytes, str]:
    from vip_fvs.eg2_runtime import OrderedVideoWindow, ProcessorReceipt, _validate_window

    if type(window) is not OrderedVideoWindow or type(receipt) is not ProcessorReceipt:
        raise ValueError("VIDEO_WINDOW_AND_TYPED_RECEIPT_REQUIRED")
    fingerprint = _validate_window(window)
    if type(receipt.window_fingerprint) is not str or receipt.window_fingerprint != fingerprint:
        raise ValueError("PROCESSOR_RECEIPT_WINDOW_MISMATCH")
    if type(window.frames) is not tuple or not window.frames:
        raise ValueError("VIDEO_WINDOW_FRAMES_INVALID")
    frame_ids, frame_digests, frames = _snapshot_frames(window)
    _validate_receipt_frame_alignment(receipt, frame_ids, frame_digests)
    processor_digest, model_digest = _receipt_tensor_digests(receipt)
    obj = {
        "schema_id": "vip07.video-processor-receipt.v1",
        "window_fingerprint": fingerprint,
        "frame_ids": frame_ids,
        "decoded_input_sha256s": frame_digests,
        "retained_frame_count": len(frames),
        "output_frame_ids": list(receipt.output_frame_ids) if receipt.output_frame_ids is not None else None,
        "evidence_scope": receipt.evidence_scope,
        "processor_tensor_sha256": processor_digest,
        "model_consumed_tensor_sha256": model_digest,
    }
    raw = canonical_json_bytes(obj)
    return (
        {"frames": frames, "fingerprint": fingerprint},
        raw,
        _domain_sha(_VIDEO_PROCESSOR_RECEIPT_DOMAIN, raw),
    )


@dataclass(frozen=True)
class _PreparedWindowAppend:
    row_id: int
    outcome_ordinal: int
    fingerprint: str
    frames: list[dict[str, object]]
    actual_bindings: tuple[dict[str, object], ...]
    metadata_bytes: bytes
    metadata_sha: str
    vector_bytes: bytes
    vector_sha: str
    receipt_bytes: bytes
    receipt_sha: str
    evidence_scope: str
    retained_frame_count: int
    new_committed_bytes: int


def _serialize_and_validate_window_vector(
    vector: np.ndarray,
    space: Mapping[str, object],
) -> tuple[bytes, str]:
    arr = np.asarray(vector)
    if arr.dtype.kind != "f" or arr.dtype.itemsize != 4:
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    private = np.array(arr, dtype="<f4", order="C", copy=True)
    if private.shape != (space["dimension"],) or not np.isfinite(private).all():
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")
    norm = float(np.linalg.norm(private.astype(np.float64)))
    if norm == 0 or abs(norm - 1.0) > float(space["normalization_tolerance"]):  # type: ignore[arg-type]
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")
    vector_bytes = private.tobytes(order="C")
    return vector_bytes, _domain_sha(_VIDEO_WINDOW_VECTOR_DOMAIN, vector_bytes)


def _validate_window_metadata_and_bindings(
    window: Any,
    window_record: Mapping[str, Any],
    expected: Mapping[str, Any],
    occurrences: Sequence[Mapping[str, object]],
) -> tuple[bytes, str, tuple[dict[str, object], ...]]:
    fingerprint = str(window_record["fingerprint"])
    metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        "window_fingerprint": fingerprint,
        "frames": window_record["frames"],
        **{key: getattr(window, key) for key in _WINDOW_METADATA_COORD_FIELDS},
    }
    if any(metadata[key] != expected[key] for key in _WINDOW_METADATA_COORD_FIELDS):
        raise ValueError("VIDEO_WINDOW_METADATA_MISMATCH")
    actual_bindings = tuple(
        _exact_object(value, _BINDING_FIELDS, "VIDEO_OCCURRENCE_BINDING") for value in occurrences
    )
    wanted_bindings = tuple(dict(binding) for binding in expected["occurrence_bindings"])
    if sorted(actual_bindings, key=lambda item: str(item["occurrence_id"])) != sorted(
        wanted_bindings, key=lambda item: str(item["occurrence_id"])
    ):
        raise ValueError("VIDEO_WINDOW_OCCURRENCE_BINDINGS_MISMATCH")
    metadata_bytes = canonical_json_bytes(metadata)
    return metadata_bytes, _domain_sha(_VIDEO_WINDOW_METADATA_DOMAIN, metadata_bytes), actual_bindings


def _verify_pending_window_append_slot(
    store: VideoStore,
    conn: sqlite3.Connection,
    expected: Mapping[str, Any],
    vector_len: int,
) -> tuple[int, int, int]:
    committed_rows, committed_bytes = _video_committed_counts(conn)
    _require_video_geometry(committed_rows, committed_bytes, vector_len)
    if store.paths.vectors.stat().st_size != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
    new_committed_bytes = committed_bytes + vector_len
    _require_i64(committed_rows + 1, "COMMITTED_WINDOW_COUNT", minimum=0)
    _require_i64(new_committed_bytes, "COMMITTED_VECTOR_BYTES", minimum=0)
    outcome = conn.execute(
        "SELECT outcome_ordinal FROM video_execution_outcomes "
        "WHERE subject_kind='WINDOW' AND subject_id=? AND status='PENDING'",
        (expected["window_fingerprint"],),
    ).fetchone()
    if outcome is None:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    if expected["expected_ordinal"] != committed_rows:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    return committed_rows, int(outcome[0]), new_committed_bytes


def _prepare_window_append(
    store: VideoStore,
    conn: sqlite3.Connection,
    window_and_receipt: tuple[Any, Any],
    occurrences_and_vector: tuple[Sequence[Mapping[str, object]], np.ndarray],
) -> _PreparedWindowAppend:
    window, receipt = window_and_receipt
    occurrences, vector = occurrences_and_vector
    window_record, receipt_bytes, receipt_sha = _snapshot_receipt(window, receipt)
    fingerprint = str(window_record["fingerprint"])
    expected = next(
        (entry for entry in store.identity.expected_coverage if entry["window_fingerprint"] == fingerprint),
        None,
    )
    if expected is None:
        raise ValueError("VIDEO_WINDOW_NOT_EXPECTED")
    metadata_bytes, metadata_sha, actual_bindings = _validate_window_metadata_and_bindings(
        window, window_record, expected, occurrences,
    )
    vector_bytes, vector_sha = _serialize_and_validate_window_vector(vector, store.identity.space)
    row_id, outcome_ordinal, new_bytes = _verify_pending_window_append_slot(
        store, conn, expected, len(vector_bytes),
    )
    return _PreparedWindowAppend(
        row_id=row_id,
        outcome_ordinal=outcome_ordinal,
        fingerprint=fingerprint,
        frames=window_record["frames"],
        actual_bindings=actual_bindings,
        metadata_bytes=metadata_bytes,
        metadata_sha=metadata_sha,
        vector_bytes=vector_bytes,
        vector_sha=vector_sha,
        receipt_bytes=receipt_bytes,
        receipt_sha=receipt_sha,
        evidence_scope=receipt.evidence_scope,
        retained_frame_count=receipt.retained_frame_count,
        new_committed_bytes=new_bytes,
    )


def _mark_completed_window_occurrences(
    conn: sqlite3.Connection,
    actual_bindings: Sequence[Mapping[str, object]],
) -> None:
    for binding in actual_bindings:
        pending = conn.execute(
            "SELECT 1 FROM video_expected_windows ew "
            "JOIN video_expected_occurrences eo USING(expected_ordinal) "
            "LEFT JOIN video_windows vw USING(window_fingerprint) "
            "WHERE eo.occurrence_id=? AND vw.vector_row_id IS NULL LIMIT 1",
            (binding["occurrence_id"],),
        ).fetchone()
        if pending is None:
            conn.execute(
                "UPDATE video_execution_outcomes SET status='COMMITTED' "
                "WHERE subject_kind='OCCURRENCE' AND subject_id=?",
                (binding["occurrence_id"],),
            )


def _insert_window_rows_in_transaction(
    conn: sqlite3.Connection,
    prepared: _PreparedWindowAppend,
) -> None:
    conn.execute("BEGIN IMMEDIATE")
    conn.execute(
        "INSERT INTO video_windows VALUES (?,?,?,?,?,?)",
        (
            prepared.row_id,
            prepared.fingerprint,
            prepared.metadata_bytes,
            prepared.metadata_sha,
            prepared.vector_sha,
            prepared.receipt_sha,
        ),
    )
    for frame in prepared.frames:
        conn.execute(
            "INSERT INTO video_window_frames VALUES (?,?,?,?,?)",
            (prepared.row_id, frame["ordinal"], frame["frame_id"], frame["pts"], frame["decoded_input_sha256"]),
        )
    for binding in prepared.actual_bindings:
        conn.execute(
            "INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)",
            (prepared.row_id,) + tuple(binding[key] for key in _BINDING_FIELDS),
        )
    conn.execute(
        "INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)",
        (
            prepared.row_id,
            "vip07.video-processor-receipt.v1",
            prepared.receipt_sha,
            prepared.receipt_bytes,
            prepared.evidence_scope,
            prepared.retained_frame_count,
        ),
    )
    conn.execute(
        "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? WHERE outcome_ordinal=?",
        (prepared.row_id, prepared.outcome_ordinal),
    )
    _mark_completed_window_occurrences(conn, prepared.actual_bindings)
    conn.execute(
        "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
        (prepared.row_id + 1, prepared.new_committed_bytes),
    )
    conn.execute("COMMIT")


def _reconcile_ambiguous_window_commit(
    store: VideoStore,
    conn: sqlite3.Connection,
    prepared: _PreparedWindowAppend,
) -> None:
    if conn.in_transaction:
        conn.execute("ROLLBACK")
    conn.close()
    check = sqlite3.connect(f"file:{store.paths.database}?mode=ro", uri=True)
    try:
        state = check.execute(
            "SELECT committed_window_count,committed_vector_bytes "
            "FROM video_generation_state WHERE singleton=1"
        ).fetchone()
        committed = check.execute(
            "SELECT vector_sha256 FROM video_windows WHERE vector_row_id=? AND window_fingerprint=?",
            (prepared.row_id, prepared.fingerprint),
        ).fetchone()
        if state != (prepared.row_id + 1, prepared.new_committed_bytes) or committed != (prepared.vector_sha,):
            raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")
    finally:
        check.close()
    store.connection = _connect_video_db(store.paths)


def append_video_window(
    store: VideoStore,
    window: object,
    receipt: object,
    occurrences: Sequence[Mapping[str, object]],
    vector: np.ndarray,
) -> int:
    conn = store.require_writer()
    _read_finalization_intent(store)
    prepared = _prepare_window_append(store, conn, (window, receipt), (occurrences, vector))
    with store.paths.vectors.open("ab") as handle:
        handle.write(prepared.vector_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    fault_hook = getattr(store, "fault_hook", None)
    if fault_hook is not None:
        fault_hook("vector_fsynced")
    try:
        _insert_window_rows_in_transaction(conn, prepared)
    except BaseException:
        _reconcile_ambiguous_window_commit(store, conn, prepared)
    if fault_hook is not None:
        fault_hook("sqlite_committed")
    _write_committed_mirror(
        store.paths, store.identity, prepared.row_id + 1, prepared.new_committed_bytes,
    )
    return prepared.row_id


def _truncate_vector_tail(
    store: VideoStore,
    physical: int,
    committed_bytes: int,
    row_width: int,
) -> None:
    tail = physical - committed_bytes
    if tail % row_width:
        raise ValueError("VIDEO_VECTOR_TAIL_NOT_ROW_ALIGNED")
    with store.paths.vectors.open("r+b") as handle:
        handle.truncate(committed_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    _sync_parent(store.paths.vectors)


def _checkpoint_recovery(conn: sqlite3.Connection, store: VideoStore) -> None:
    checkpoint = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if not _is_clean_wal_checkpoint(checkpoint):
        raise ValueError("VIDEO_SQLITE_RECOVERY_CHECKPOINT_FAILED")
    for suffix in ("-wal", "-journal"):
        sidecar = Path(str(store.paths.database) + suffix)
        if sidecar.exists() and sidecar.stat().st_size:
            raise ValueError("VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT")


def recover_video_revision(store: VideoStore) -> tuple[int, int]:
    conn = store.require_writer()
    _read_finalization_intent(store)
    _checkpoint_recovery(conn, store)
    rows, committed_bytes = _video_committed_counts(conn)
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    _require_video_geometry(rows, committed_bytes, row_width)
    physical = store.paths.vectors.stat().st_size
    if physical < committed_bytes:
        raise ValueError("VIDEO_VECTOR_SHORTER_THAN_COMMITTED")
    stale_mirror = _validate_committed_prefix(store, rows, committed_bytes, allow_stale_mirror=True)
    if physical > committed_bytes:
        _truncate_vector_tail(store, physical, committed_bytes, row_width)
    if stale_mirror:
        _write_committed_mirror(store.paths, store.identity, rows, committed_bytes)
    return rows, committed_bytes
