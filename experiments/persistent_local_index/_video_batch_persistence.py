from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import sqlite3
from typing import Mapping, Sequence

import numpy as np

_SHA256_CHUNK_BYTES = 1024 * 1024
_WINDOW_METADATA_KEYS = (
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


@dataclass(frozen=True)
class _BatchCommitPlan:
    entries: tuple[dict[str, object], ...]
    batch_vector_bytes: bytes
    final_rows: int
    final_bytes: int


def _vp():
    from persistent_local_index import video_persistence

    return video_persistence


def stream_file_sha256(path: Path, *, chunk_size: int = _SHA256_CHUNK_BYTES) -> str:
    """Compute a file's SHA-256 hex digest using bounded streaming reads."""
    if type(chunk_size) is not int:
        raise ValueError("SHA256_CHUNK_SIZE_INVALID")
    if chunk_size <= 0:
        raise ValueError("SHA256_CHUNK_SIZE_INVALID")
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _hash_file_or_payload(path: Path, payload: bytes | None) -> str:
    if payload is None:
        return stream_file_sha256(path)
    return hashlib.sha256(payload).hexdigest()


def _record_occurrence_ordinals(
    last_ordinal_by_occ: dict[str, int],
    bindings: Sequence[Mapping[str, object]],
    ordinal: int,
) -> None:
    for binding in bindings:
        occ_id = str(binding["occurrence_id"])
        previous = last_ordinal_by_occ.get(occ_id, -1)
        last_ordinal_by_occ[occ_id] = max(previous, ordinal)


def _init_video_store_lookups(store: object) -> None:
    expected_by_fp: dict[str, Mapping[str, object]] = {}
    last_ordinal_by_occ: dict[str, int] = {}
    for entry in store.identity.expected_coverage:
        expected_by_fp[entry["window_fingerprint"]] = entry
        _record_occurrence_ordinals(
            last_ordinal_by_occ,
            entry["occurrence_bindings"],
            entry["expected_ordinal"],
        )
    store.expected_by_fingerprint = expected_by_fp
    store.last_expected_ordinal_by_occurrence = last_ordinal_by_occ


def _occ_sort_key(binding: Mapping[str, object]) -> str:
    return str(binding["occurrence_id"])


def _unpack_batch_item(item: object) -> tuple[object, object, Sequence[Mapping[str, object]], np.ndarray]:
    if not isinstance(item, tuple):
        raise ValueError("VIDEO_WINDOW_BATCH_ITEM_INVALID")
    if len(item) != 4:
        raise ValueError("VIDEO_WINDOW_BATCH_ITEM_INVALID")
    return item


def _validate_window_metadata(
    window: object,
    window_record: Mapping[str, object],
    expected: Mapping[str, object],
) -> dict[str, object]:
    metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        "frames": window_record["frames"],
        "window_fingerprint": window_record["fingerprint"],
        **{key: getattr(window, key) for key in _WINDOW_METADATA_KEYS},
    }
    if any(metadata[key] != expected[key] for key in _WINDOW_METADATA_KEYS):
        raise ValueError("VIDEO_WINDOW_METADATA_MISMATCH")
    return metadata


def _validate_occurrence_bindings(
    occurrences: Sequence[Mapping[str, object]],
    expected: Mapping[str, object],
) -> tuple[dict[str, object], ...]:
    vp = _vp()
    actual = tuple(
        vp._exact_object(value, vp._BINDING_FIELDS, "VIDEO_OCCURRENCE_BINDING")
        for value in occurrences
    )
    wanted = tuple(dict(binding) for binding in expected["occurrence_bindings"])
    if sorted(actual, key=_occ_sort_key) != sorted(wanted, key=_occ_sort_key):
        raise ValueError("VIDEO_WINDOW_OCCURRENCE_BINDINGS_MISMATCH")
    return actual


def _require_float32_array(vector: np.ndarray) -> np.ndarray:
    arr = np.asarray(vector)
    if arr.dtype.kind != "f":
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    if arr.dtype.itemsize != 4:
        raise ValueError("VIDEO_VECTOR_MUST_BE_FLOAT32")
    return np.array(arr, dtype="<f4", order="C", copy=True)


def _require_finite_shape(private: np.ndarray, dimension: int) -> None:
    if private.shape != (dimension,):
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")
    if not np.isfinite(private).all():
        raise ValueError("VIDEO_VECTOR_SHAPE_OR_FINITE_INVALID")


def _require_unit_norm(private: np.ndarray, tolerance: float) -> None:
    norm = float(np.linalg.norm(private.astype(np.float64)))
    if norm == 0:
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")
    if abs(norm - 1.0) > tolerance:
        raise ValueError("VIDEO_VECTOR_NORM_INVALID")


def _encode_validated_vector(vector: np.ndarray, space: Mapping[str, object]) -> tuple[bytes, str]:
    private = _require_float32_array(vector)
    _require_finite_shape(private, int(space["dimension"]))
    _require_unit_norm(private, float(space["normalization_tolerance"]))
    vector_bytes = private.tobytes(order="C")
    vector_sha = _vp()._domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", vector_bytes)
    return vector_bytes, vector_sha


def _prepare_single_entry(
    store: object,
    item: object,
    seen_fingerprints: set[str],
) -> dict[str, object]:
    vp = _vp()
    window, receipt, occurrences, vector = _unpack_batch_item(item)
    window_record, receipt_bytes, receipt_sha = vp._snapshot_receipt(window, receipt)
    fingerprint = window_record["fingerprint"]
    if fingerprint in seen_fingerprints:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    seen_fingerprints.add(fingerprint)
    expected = store.expected_by_fingerprint.get(fingerprint)
    if expected is None:
        raise ValueError("VIDEO_WINDOW_NOT_EXPECTED")
    metadata = _validate_window_metadata(window, window_record, expected)
    actual_bindings = _validate_occurrence_bindings(occurrences, expected)
    vector_bytes, vector_sha = _encode_validated_vector(vector, store.identity.space)
    metadata_bytes = vp.canonical_json_bytes(metadata)
    metadata_sha = vp._domain_sha(b"VIP07:VIDEO-WINDOW-METADATA:v1\x00", metadata_bytes)
    return {
        "fingerprint": fingerprint,
        "expected": expected,
        "frames": window_record["frames"],
        "actual_bindings": actual_bindings,
        "vector_bytes": vector_bytes,
        "vector_sha": vector_sha,
        "metadata_bytes": metadata_bytes,
        "metadata_sha": metadata_sha,
        "receipt_bytes": receipt_bytes,
        "receipt_sha": receipt_sha,
        "evidence_scope": receipt.evidence_scope,
        "retained_frame_count": receipt.retained_frame_count,
    }


def _assign_entry_outcome(
    conn: sqlite3.Connection,
    entry: dict[str, object],
    row_id: int,
) -> None:
    outcome = conn.execute(
        "SELECT outcome_ordinal FROM video_execution_outcomes "
        "WHERE subject_kind='WINDOW' AND subject_id=? AND status='PENDING'",
        (entry["fingerprint"],),
    ).fetchone()
    if outcome is None:
        raise ValueError("VIDEO_WINDOW_OUTCOME_NOT_PENDING")
    if entry["expected"]["expected_ordinal"] != row_id:
        raise ValueError("VIDEO_WINDOW_OUT_OF_ORDER")
    entry["row_id"] = row_id
    entry["outcome_ordinal"] = outcome[0]


def _plan_batch_commit(
    store: object,
    conn: sqlite3.Connection,
    prepared: Sequence[dict[str, object]],
) -> _BatchCommitPlan:
    vp = _vp()
    row_width = store.identity.space["dimension"] * 4
    committed_rows, committed_bytes = vp._video_committed_counts(conn)
    vp._require_video_geometry(committed_rows, committed_bytes, row_width)
    if store.paths.vectors.stat().st_size != committed_bytes:
        raise ValueError("VIDEO_VECTOR_LENGTH_REQUIRES_RECOVERY")
    batch_vector_bytes = b"".join(entry["vector_bytes"] for entry in prepared)
    final_rows = committed_rows + len(prepared)
    final_bytes = committed_bytes + len(batch_vector_bytes)
    vp._require_i64(final_rows, "COMMITTED_WINDOW_COUNT", minimum=0)
    vp._require_i64(final_bytes, "COMMITTED_VECTOR_BYTES", minimum=0)
    for offset, entry in enumerate(prepared):
        _assign_entry_outcome(conn, entry, committed_rows + offset)
    return _BatchCommitPlan(
        entries=tuple(prepared),
        batch_vector_bytes=batch_vector_bytes,
        final_rows=final_rows,
        final_bytes=final_bytes,
    )


def _fire_fault_hook(store: object, stage: str) -> None:
    fault_hook = getattr(store, "fault_hook", None)
    if fault_hook is not None:
        fault_hook(stage)


def _append_vectors_and_fsync(store: object, batch_vector_bytes: bytes) -> None:
    with store.paths.vectors.open("ab") as handle:
        handle.write(batch_vector_bytes)
        handle.flush()
        os.fsync(handle.fileno())
    _fire_fault_hook(store, "vector_fsynced")


def _insert_entry_frames(conn: sqlite3.Connection, row_id: int, frames: Sequence[Mapping[str, object]]) -> None:
    for frame in frames:
        conn.execute(
            "INSERT INTO video_window_frames VALUES (?,?,?,?,?)",
            (row_id, frame["ordinal"], frame["frame_id"], frame["pts"], frame["decoded_input_sha256"]),
        )


def _insert_entry_occurrences(
    conn: sqlite3.Connection,
    row_id: int,
    bindings: Sequence[Mapping[str, object]],
) -> None:
    binding_fields = _vp()._BINDING_FIELDS
    for binding in bindings:
        conn.execute(
            "INSERT INTO video_window_occurrences VALUES (?,?,?,?,?)",
            (row_id,) + tuple(binding[key] for key in binding_fields),
        )


def _mark_completed_occurrences(store: object, conn: sqlite3.Connection, entry: Mapping[str, object]) -> None:
    row_id = entry["row_id"]
    last_ordinals = store.last_expected_ordinal_by_occurrence
    completed_ids = [
        binding["occurrence_id"]
        for binding in entry["actual_bindings"]
        if last_ordinals.get(binding["occurrence_id"]) == row_id
    ]
    for occ_id in completed_ids:
        conn.execute(
            "UPDATE video_execution_outcomes SET status='COMMITTED' "
            "WHERE subject_kind='OCCURRENCE' AND subject_id=?",
            (occ_id,),
        )


def _insert_committed_entry(store: object, conn: sqlite3.Connection, entry: Mapping[str, object]) -> None:
    row_id = entry["row_id"]
    conn.execute(
        "INSERT INTO video_windows VALUES (?,?,?,?,?,?)",
        (row_id, entry["fingerprint"], entry["metadata_bytes"], entry["metadata_sha"], entry["vector_sha"], entry["receipt_sha"]),
    )
    _insert_entry_frames(conn, row_id, entry["frames"])
    _insert_entry_occurrences(conn, row_id, entry["actual_bindings"])
    conn.execute(
        "INSERT INTO video_processor_receipts VALUES (?,?,?,?,?,?)",
        (row_id, "vip07.video-processor-receipt.v1", entry["receipt_sha"], entry["receipt_bytes"], entry["evidence_scope"], entry["retained_frame_count"]),
    )
    conn.execute(
        "UPDATE video_execution_outcomes SET status='COMMITTED',vector_row_id=? WHERE outcome_ordinal=?",
        (row_id, entry["outcome_ordinal"]),
    )
    _mark_completed_occurrences(store, conn, entry)


def _execute_batch_transaction(store: object, conn: sqlite3.Connection, plan: _BatchCommitPlan) -> None:
    conn.execute("BEGIN IMMEDIATE")
    for entry in plan.entries:
        _insert_committed_entry(store, conn, entry)
    conn.execute(
        "UPDATE video_generation_state SET committed_window_count=?,committed_vector_bytes=? WHERE singleton=1",
        (plan.final_rows, plan.final_bytes),
    )
    conn.execute("COMMIT")


def _rollback_and_close(conn: sqlite3.Connection) -> None:
    if conn.in_transaction:
        conn.execute("ROLLBACK")
    conn.close()


def _entry_committed(check: sqlite3.Connection, entry: Mapping[str, object]) -> bool:
    row = check.execute(
        "SELECT vector_sha256 FROM video_windows WHERE vector_row_id=? AND window_fingerprint=?",
        (entry["row_id"], entry["fingerprint"]),
    ).fetchone()
    return row == (entry["vector_sha"],)


def _verify_committed_on_readonly(database: Path, plan: _BatchCommitPlan) -> None:
    check = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        state = check.execute(
            "SELECT committed_window_count,committed_vector_bytes FROM video_generation_state WHERE singleton=1"
        ).fetchone()
        entries_ok = all(_entry_committed(check, entry) for entry in plan.entries)
    finally:
        check.close()
    if state != (plan.final_rows, plan.final_bytes):
        raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")
    if not entries_ok:
        raise ValueError("VIDEO_COMMIT_OUTCOME_UNRESOLVED")


def _commit_batch_sqlite(store: object, conn: sqlite3.Connection, plan: _BatchCommitPlan) -> None:
    try:
        _execute_batch_transaction(store, conn, plan)
    except BaseException:
        _rollback_and_close(conn)
        _verify_committed_on_readonly(store.paths.database, plan)
        store.connection = _vp()._connect_video_db(store.paths)


def append_video_windows(
    store: object,
    items: Sequence[tuple[object, object, Sequence[Mapping[str, object]], np.ndarray]],
) -> tuple[int, ...]:
    vp = _vp()
    conn = store.require_writer()
    vp._read_finalization_intent(store)
    batch_items = tuple(items)
    if not batch_items:
        return ()
    seen_fingerprints: set[str] = set()
    prepared = [_prepare_single_entry(store, item, seen_fingerprints) for item in batch_items]
    plan = _plan_batch_commit(store, conn, prepared)
    _append_vectors_and_fsync(store, plan.batch_vector_bytes)
    _commit_batch_sqlite(store, conn, plan)
    _fire_fault_hook(store, "sqlite_committed")
    vp._write_committed_mirror(store.paths, store.identity, plan.final_rows, plan.final_bytes)
    return tuple(entry["row_id"] for entry in plan.entries)
