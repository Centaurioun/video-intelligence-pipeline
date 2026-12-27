"""Read-only SQLite/mmap opening and chunked vector/logical-records validation helpers."""
from __future__ import annotations

import hashlib
import mmap
import os
from pathlib import Path
import sqlite3
from typing import Any, Sequence

import numpy as np

from ._video_artifact_capture import _safe_close_resource

VECTOR_NORM_CHUNK_ROWS = 4096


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


def validate_committed_vectors_source(
    vectors_path: Path,
    source_pair: tuple[bytes | None, int | None],
    expected_sha256s: Sequence[str],
    dim_and_tol: tuple[int, float],
) -> None:
    """Validate committed vectors from payload bytes, pinned fd, or file path."""
    vector_payload, vectors_fd = source_pair
    dimension, tolerance = dim_and_tol
    if vector_payload is not None:
        validate_vectors_chunked(vector_payload, expected_sha256s, dimension, tolerance)
        return
    if vectors_fd is not None:
        _validate_vectors_from_fd(vectors_fd, expected_sha256s, dimension, tolerance)
        return
    with vectors_path.open("rb") as vector_handle:
        validate_vectors_chunked(vector_handle, expected_sha256s, dimension, tolerance)


def _validate_vectors_from_fd(
    vectors_fd: int, expected_sha256s: Sequence[str], dimension: int, tolerance: float,
) -> None:
    mapping, matrix = map_vectors_readonly(vectors_fd, len(expected_sha256s), dimension)
    try:
        validate_vectors_chunked(matrix, expected_sha256s, dimension, tolerance)
    finally:
        del matrix
        _safe_close_resource(mapping)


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


def _read_raw_vector_bytes(source: Any, byte_offset: int, byte_length: int) -> bytes:
    if isinstance(source, (bytes, bytearray, memoryview)):
        raw = source[byte_offset:byte_offset + byte_length]
    else:
        source.seek(byte_offset)
        raw = source.read(byte_length)
    if len(raw) != byte_length:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    return raw


def _read_vector_chunk(
    source: Any, start: int, end: int, dimension: int,
) -> np.ndarray:
    count = end - start
    if isinstance(source, np.ndarray):
        chunk = source[start:end]
        if chunk.shape != (count, dimension):
            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
        return chunk
    row_bytes = dimension * 4
    raw = _read_raw_vector_bytes(source, start * row_bytes, count * row_bytes)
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
    if not np.isfinite(norms).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    if np.any(np.abs(norms - 1.0) > tolerance):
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
    records = {name: _collect_projection_rows(conn, query) for name, query in projections.items()}
    records["expected_coverage"] = _collect_expected_coverage(conn)
    payload = canonical_json_bytes(records)
    return hashlib.sha256(b"VIP07:VIDEO-LOGICAL-RECORDS:v1\x00" + payload).hexdigest()


def _decode_json_blob_columns(item: dict[str, object]) -> dict[str, object]:
    from .video_persistence import parse_canonical_json

    for key in ("metadata_json", "canonical_json"):
        val = item.get(key)
        if isinstance(val, bytes):
            item[key] = parse_canonical_json(val)
    return item


def _collect_projection_rows(conn: sqlite3.Connection, query: str) -> list[dict[str, object]]:
    return [_decode_json_blob_columns(dict(row)) for row in conn.execute(query)]


def _collect_expected_coverage(conn: sqlite3.Connection) -> list[dict[str, object]]:
    bindings_by_ordinal = _fetch_expected_occurrences_grouped(conn)
    expected_coverage: list[dict[str, object]] = []
    for row in conn.execute("SELECT * FROM video_expected_windows ORDER BY expected_ordinal"):
        item = dict(row)
        item["occurrence_bindings"] = bindings_by_ordinal.get(row["expected_ordinal"], [])
        expected_coverage.append(item)
    return expected_coverage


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


_RECEIPT_FIELDS = frozenset({
    "schema_id", "window_fingerprint", "frame_ids", "decoded_input_sha256s",
    "retained_frame_count", "output_frame_ids", "evidence_scope",
    "processor_tensor_sha256", "model_consumed_tensor_sha256",
})


def _is_str_list(value: object) -> bool:
    if type(value) is not list:
        return False
    return all(type(item) is str for item in value)


def _require_all_type(values: Sequence[object], expected_type: type) -> None:
    for val in values:
        if type(val) is not expected_type:
            raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")


def _validate_receipt_scalar_types(receipt: Any, receipt_json: dict[str, Any]) -> None:
    if set(receipt_json) != _RECEIPT_FIELDS:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    _require_all_type(
        (
            receipt["schema_id"], receipt["evidence_scope"],
            receipt_json.get("schema_id"), receipt_json.get("window_fingerprint"),
            receipt_json.get("evidence_scope"),
        ),
        str,
    )
    _require_all_type(
        (receipt["retained_frame_count"], receipt_json.get("retained_frame_count")),
        int,
    )


def _validate_receipt_list_types(receipt_json: dict[str, Any]) -> None:
    if not _is_str_list(receipt_json.get("frame_ids")):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    if not _is_str_list(receipt_json.get("decoded_input_sha256s")):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    output_ids = receipt_json.get("output_frame_ids")
    if output_ids is not None and not _is_str_list(output_ids):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")


def _validate_receipt_values(
    receipt: Any, receipt_json: dict[str, Any], frames: Sequence[Any], window_fingerprint: str,
) -> None:
    frame_ids = [frame["frame_id"] for frame in frames]
    expected_pairs = (
        (receipt["schema_id"], "vip07.video-processor-receipt.v1"),
        (receipt["retained_frame_count"], len(frames)),
        (receipt_json.get("window_fingerprint"), window_fingerprint),
        (receipt_json.get("frame_ids"), frame_ids),
        (receipt_json.get("decoded_input_sha256s"), [f["decoded_input_sha256"] for f in frames]),
        (receipt_json.get("retained_frame_count"), len(frames)),
        (receipt["evidence_scope"], receipt_json.get("evidence_scope")),
    )
    for actual, expected in expected_pairs:
        if actual != expected:
            raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    if receipt_json.get("output_frame_ids") not in (None, frame_ids):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_OUTPUT_IDS_INVALID")


def _validate_receipt_scope_digests(receipt_json: dict[str, Any]) -> None:
    from .video_persistence import _require_digest

    scope = receipt_json.get("evidence_scope")
    proc_sha = receipt_json.get("processor_tensor_sha256")
    model_sha = receipt_json.get("model_consumed_tensor_sha256")
    if scope == "preflight":
        if (proc_sha, model_sha) != (None, None):
            raise ValueError("VIDEO_COMMITTED_PREFLIGHT_DIGESTS_INVALID")
        return
    if scope == "forward_bound":
        _require_digest(proc_sha, "PROCESSOR_TENSOR_SHA256")
        _require_digest(model_sha, "MODEL_CONSUMED_TENSOR_SHA256")
        return
    raise ValueError("VIDEO_COMMITTED_RECEIPT_SCOPE_INVALID")


def validate_committed_processor_receipt(
    receipt: Any, receipt_json: dict[str, Any], frames: Sequence[Any], window_fingerprint: str,
) -> None:
    """Validate schema, frame correspondence, and scope digests of a committed processor receipt."""
    _validate_receipt_scalar_types(receipt, receipt_json)
    _validate_receipt_list_types(receipt_json)
    _validate_receipt_values(receipt, receipt_json, frames, window_fingerprint)
    _validate_receipt_scope_digests(receipt_json)


def _validate_frame_pts(frame: Any, start_pts: int, end_pts: int) -> None:
    pts = frame["pts"]
    if type(pts) is not int:
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")
    if not start_pts <= pts < end_pts:
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")


def _validate_frame_digest(frame: Any) -> None:
    from .video_persistence import _SHA256_RE

    digest = frame["decoded_input_sha256"]
    if type(digest) is not str:
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")
    if _SHA256_RE.fullmatch(digest) is None:
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")


def _validate_frame_ordering(frames: Sequence[Any]) -> None:
    if not frames:
        raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")
    if tuple(frame["ordinal"] for frame in frames) != tuple(range(len(frames))):
        raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")


def _validate_frame_pts_monotonic(frames: Sequence[Any]) -> None:
    for idx in range(len(frames) - 1):
        if frames[idx]["pts"] >= frames[idx + 1]["pts"]:
            raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")


def validate_committed_frames(frames: Sequence[Any], expected: dict[str, Any]) -> None:
    """Validate committed frame ordering, strictly increasing PTS, and per-frame fields."""
    _validate_frame_ordering(frames)
    _validate_frame_pts_monotonic(frames)
    start_pts, end_pts = expected["start_pts"], expected["end_pts_exclusive"]
    for frame in frames:
        _validate_frame_pts(frame, start_pts, end_pts)
        _validate_frame_digest(frame)
