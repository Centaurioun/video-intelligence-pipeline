"""Committed prefix, mirror, frame, receipt, and complete-revision integrity validators."""

from __future__ import annotations

import sqlite3
import numpy as np
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ._video_persistence_constants import (
    _VIDEO_PROCESSOR_RECEIPT_DOMAIN,
    _VIDEO_WINDOW_VECTOR_DOMAIN,
    _VIDEO_WINDOW_METADATA_DOMAIN,
    _INVENTORY_FIELDS,
    _EXPECTED_FIELDS,
    _PROCESSOR_RECEIPT_FIELDS,
    _is_sha256_str,
    _is_string_list,
    canonical_json_bytes,
    parse_canonical_json,
    _domain_sha,
    _require_digest,
)
from ._video_persistence_types import VideoIdentity
from ._video_persistence_db import VideoStore

_MIRROR_FIELDS = frozenset({
    "video_generation_id", "video_revision_id", "committed_window_count", "committed_vector_bytes",
})


def _is_valid_mirror_document(mirror: Mapping[str, object], identity: VideoIdentity) -> bool:
    if set(mirror) != _MIRROR_FIELDS:
        return False
    if (mirror.get("video_generation_id"), mirror.get("video_revision_id")) != (
        identity.video_generation_id, identity.video_revision_id,
    ):
        return False
    return (
        type(mirror.get("committed_window_count")) is int
        and type(mirror.get("committed_vector_bytes")) is int
    )


def _read_mirror_counts(store: VideoStore, identity: VideoIdentity) -> tuple[int, int]:
    mirror = parse_canonical_json(store.paths.committed_mirror.read_bytes())
    if not _is_valid_mirror_document(mirror, identity):
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    return int(mirror["committed_window_count"]), int(mirror["committed_vector_bytes"])  # type: ignore[arg-type]


def _check_orphan_evidence(conn: sqlite3.Connection) -> None:
    for table in ("video_window_frames", "video_window_occurrences", "video_processor_receipts"):
        orphan = conn.execute(
            f"SELECT 1 FROM {table} evidence LEFT JOIN video_windows w USING(vector_row_id) "
            "WHERE w.vector_row_id IS NULL LIMIT 1"
        ).fetchone()
        if orphan:
            raise ValueError("VIDEO_COMMITTED_ORPHAN_EVIDENCE")


def _load_committed_windows(conn: sqlite3.Connection, rows: int) -> list[sqlite3.Row]:
    dense_ids = tuple(range(rows))
    window_ids = tuple(row[0] for row in conn.execute("SELECT vector_row_id FROM video_windows ORDER BY vector_row_id"))
    if window_ids != dense_ids:
        raise ValueError("VIDEO_COMMITTED_ROW_IDS_INVALID")
    _check_orphan_evidence(conn)
    receipt_ids = tuple(
        row[0] for row in conn.execute("SELECT vector_row_id FROM video_processor_receipts ORDER BY vector_row_id")
    )
    if receipt_ids != dense_ids:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_ROW_SET_INVALID")
    windows = conn.execute("SELECT * FROM video_windows ORDER BY vector_row_id").fetchall()
    if len(windows) != rows:
        raise ValueError("VIDEO_COMMITTED_WINDOW_COUNT_MISMATCH")
    return windows


def _check_committed_bindings(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    actual_bindings = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT ew.expected_ordinal,eo.occurrence_id,eo.source_revision_id,"
            "eo.authorization_ref,eo.temporal_binding_sha256 "
            "FROM video_expected_occurrences eo JOIN video_expected_windows ew USING(expected_ordinal) "
            "ORDER BY ew.expected_ordinal,eo.occurrence_id"
        )
    )
    expected_bindings = tuple(
        (
            item["expected_ordinal"],
            binding["occurrence_id"],
            binding["source_revision_id"],
            binding["authorization_ref"],
            binding["temporal_binding_sha256"],
        )
        for item in identity.expected_coverage
        for binding in sorted(item["occurrence_bindings"], key=lambda value: value["occurrence_id"])  # type: ignore[attr-defined]
    )
    if actual_bindings != expected_bindings:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_BINDINGS_MISMATCH")


def _check_committed_expected_windows(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    coverage_fields = _EXPECTED_FIELDS[:-1]
    actual_expected = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT expected_ordinal,window_fingerprint,source_sha256,stream_index,"
            "start_pts,end_pts_exclusive,timebase_num,timebase_den,construction_id,"
            "sampling_policy_id,sampling_policy_version "
            "FROM video_expected_windows ORDER BY expected_ordinal"
        )
    )
    expected_windows = tuple(
        tuple(item[field_name] for field_name in coverage_fields)
        for item in identity.expected_coverage
    )
    if actual_expected != expected_windows:
        raise ValueError("VIDEO_COMMITTED_EXPECTED_WINDOWS_MISMATCH")


def _check_committed_inventory(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    actual_inventory = tuple(
        tuple(row)
        for row in conn.execute(
            "SELECT inventory_ordinal,occurrence_id,source_revision_id,source_sha256,authorization_ref "
            "FROM video_source_inventory ORDER BY inventory_ordinal"
        )
    )
    expected_inventory = tuple(
        tuple(item[field_name] for field_name in _INVENTORY_FIELDS)
        for item in identity.declared_inventory
    )
    if actual_inventory != expected_inventory:
        raise ValueError("VIDEO_COMMITTED_INVENTORY_MISMATCH")
    _check_committed_expected_windows(conn, identity)


_GENERATION_STATE_IDENTITY_COLS = (
    "video_generation_id", "video_revision_id", "video_space_id", "video_policy_id",
    "d01_fingerprint", "declared_inventory_sha256", "expected_coverage_sha256",
    "immutable_manifest_sha256", "vector_dimension", "vector_dtype",
    "normalization_tolerance", "qualification_mode",
)


def _check_committed_state(conn: sqlite3.Connection, identity: VideoIdentity) -> None:
    state = conn.execute("SELECT * FROM video_generation_state WHERE singleton=1").fetchone()
    expected = (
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
        identity.generation["qualification_mode"],
    )
    if state is None or tuple(state[key] for key in _GENERATION_STATE_IDENTITY_COLS) != expected:
        raise ValueError("VIDEO_COMMITTED_STATE_IDENTITY_INVALID")


def _collect_occurrence_window_ordinals(
    identity: VideoIdentity,
) -> dict[object, list[int]]:
    required_by_occ: dict[object, list[int]] = {
        item["occurrence_id"]: [] for item in identity.declared_inventory
    }
    for index, coverage in enumerate(identity.expected_coverage):
        for binding in coverage["occurrence_bindings"]:  # type: ignore[attr-defined]
            required_by_occ[binding["occurrence_id"]].append(index)
    return required_by_occ


def _build_expected_execution_outcomes(
    identity: VideoIdentity,
    rows: int,
) -> dict[tuple[str, object], tuple[str, int | None]]:
    required_by_occ = _collect_occurrence_window_ordinals(identity)
    expected_outcomes: dict[tuple[str, object], tuple[str, int | None]] = {
        ("OCCURRENCE", item["occurrence_id"]): (
            "COMMITTED" if all(idx < rows for idx in required_by_occ[item["occurrence_id"]]) else "PENDING",
            None,
        )
        for item in identity.declared_inventory
    }
    for index, coverage in enumerate(identity.expected_coverage):
        committed = index < rows
        expected_outcomes[("WINDOW", coverage["window_fingerprint"])] = (
            "COMMITTED" if committed else "PENDING",
            index if committed else None,
        )
    return expected_outcomes


def _single_outcome_matches(
    outcome: sqlite3.Row,
    expected_outcomes: Mapping[tuple[str, object], tuple[str, int | None]],
) -> bool:
    if outcome["reason_code"] is not None:
        return False
    key = (outcome["subject_kind"], outcome["subject_id"])
    return (outcome["status"], outcome["vector_row_id"]) == expected_outcomes[key]


def _outcomes_match_expected(
    outcomes: tuple[sqlite3.Row, ...],
    expected_outcomes: Mapping[tuple[str, object], tuple[str, int | None]],
) -> bool:
    if tuple(outcome["outcome_ordinal"] for outcome in outcomes) != tuple(range(len(expected_outcomes))):
        return False
    outcome_keys = tuple((outcome["subject_kind"], outcome["subject_id"]) for outcome in outcomes)
    if len(outcome_keys) != len(set(outcome_keys)) or set(outcome_keys) != set(expected_outcomes):
        return False
    return all(_single_outcome_matches(outcome, expected_outcomes) for outcome in outcomes)


def _check_execution_outcomes(
    identity: VideoIdentity,
    rows: int,
    conn: sqlite3.Connection,
) -> None:
    expected_outcomes = _build_expected_execution_outcomes(identity, rows)
    outcomes = tuple(
        conn.execute(
            "SELECT outcome_ordinal,subject_kind,subject_id,status,vector_row_id,reason_code "
            "FROM video_execution_outcomes ORDER BY outcome_ordinal"
        )
    )
    if not _outcomes_match_expected(outcomes, expected_outcomes):
        raise ValueError("VIDEO_COMMITTED_OUTCOMES_INVALID")


def _validate_row_bindings(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    expected: Mapping[str, Any],
) -> None:
    expected_row_bindings = tuple(
        sorted(
            (
                binding["occurrence_id"],
                binding["source_revision_id"],
                binding["authorization_ref"],
                binding["temporal_binding_sha256"],
            )
            for binding in expected["occurrence_bindings"]
        )
    )
    actual_row_bindings = tuple(
        tuple(item)
        for item in conn.execute(
            "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
            "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id",
            (row["vector_row_id"],),
        )
    )
    if actual_row_bindings != expected_row_bindings:
        raise ValueError("VIDEO_COMMITTED_ROW_BINDINGS_INVALID")


def _is_valid_persisted_frame_row(frame: sqlite3.Row, start_pts: int, end_pts_exclusive: int) -> bool:
    pts = frame["pts"]
    if type(pts) is not int or not (start_pts <= pts < end_pts_exclusive):
        return False
    return _is_sha256_str(frame["decoded_input_sha256"])


def _validate_persisted_frames(
    frames: Sequence[sqlite3.Row],
    expected: Mapping[str, Any],
    parsed_metadata: Mapping[str, Any],
    row: sqlite3.Row,
) -> None:
    start_pts, end_pts = int(expected["start_pts"]), int(expected["end_pts_exclusive"])
    if not all(_is_valid_persisted_frame_row(frame, start_pts, end_pts) for frame in frames):
        raise ValueError("VIDEO_COMMITTED_FRAME_FIELDS_INVALID")
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ordered_video_window_fingerprint,
    )

    persisted_window = OrderedVideoWindow(
        source_sha256=parsed_metadata["source_sha256"],
        stream_index=parsed_metadata["stream_index"],
        start_pts=parsed_metadata["start_pts"],
        end_pts_exclusive=parsed_metadata["end_pts_exclusive"],
        timebase_num=parsed_metadata["timebase_num"],
        timebase_den=parsed_metadata["timebase_den"],
        construction_id=parsed_metadata["construction_id"],
        sampling_policy_id=parsed_metadata["sampling_policy_id"],
        sampling_policy_version=parsed_metadata["sampling_policy_version"],
        frames=tuple(
            OrderedVideoFrame(frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], None)
            for frame in frames
        ),
    )
    if ordered_video_window_fingerprint(persisted_window) != row["window_fingerprint"]:
        raise ValueError("VIDEO_COMMITTED_D01_FINGERPRINT_MISMATCH")


def _validate_committed_tensor_scope(receipt_json: Mapping[str, object]) -> None:
    scope = receipt_json.get("evidence_scope")
    if scope == "preflight":
        if (
            receipt_json.get("processor_tensor_sha256") is not None
            or receipt_json.get("model_consumed_tensor_sha256") is not None
        ):
            raise ValueError("VIDEO_COMMITTED_PREFLIGHT_DIGESTS_INVALID")
    elif scope == "forward_bound":
        _require_digest(receipt_json.get("processor_tensor_sha256"), "PROCESSOR_TENSOR_SHA256")
        _require_digest(receipt_json.get("model_consumed_tensor_sha256"), "MODEL_CONSUMED_TENSOR_SHA256")
    else:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_SCOPE_INVALID")


def _has_valid_receipt_scalar_types(
    receipt_json: Mapping[str, object],
    receipt: sqlite3.Row,
) -> bool:
    if set(receipt_json) != _PROCESSOR_RECEIPT_FIELDS:
        return False
    str_values = (
        receipt["schema_id"],
        receipt["evidence_scope"],
        receipt_json.get("schema_id"),
        receipt_json.get("window_fingerprint"),
        receipt_json.get("evidence_scope"),
    )
    if any(type(val) is not str for val in str_values):
        return False
    return (
        type(receipt["retained_frame_count"]) is int
        and type(receipt_json.get("retained_frame_count")) is int
    )


def _has_valid_receipt_list_types(receipt_json: Mapping[str, object]) -> bool:
    if not _is_string_list(receipt_json.get("frame_ids")):
        return False
    if not _is_string_list(receipt_json.get("decoded_input_sha256s")):
        return False
    output_ids = receipt_json.get("output_frame_ids")
    return output_ids is None or _is_string_list(output_ids)


def _validate_receipt_shape(receipt_json: Mapping[str, object], receipt: sqlite3.Row) -> None:
    if not _has_valid_receipt_scalar_types(receipt_json, receipt) or not _has_valid_receipt_list_types(receipt_json):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")


def _is_strictly_ordered_dense_frame_set(frames: Sequence[sqlite3.Row]) -> bool:
    if not frames or tuple(frame["ordinal"] for frame in frames) != tuple(range(len(frames))):
        return False
    return all(frames[i]["pts"] < frames[i + 1]["pts"] for i in range(len(frames) - 1))


def _receipt_matches_persisted_frames(
    receipt: sqlite3.Row,
    receipt_json: Mapping[str, object],
    row: sqlite3.Row,
    frames: Sequence[sqlite3.Row],
) -> bool:
    frame_ids = [frame["frame_id"] for frame in frames]
    frame_digests = [frame["decoded_input_sha256"] for frame in frames]
    expected_pairs = (
        (receipt["schema_id"], "vip07.video-processor-receipt.v1"),
        (receipt["retained_frame_count"], len(frames)),
        (receipt_json.get("window_fingerprint"), row["window_fingerprint"]),
        (receipt_json.get("frame_ids"), frame_ids),
        (receipt_json.get("decoded_input_sha256s"), frame_digests),
        (receipt_json.get("retained_frame_count"), len(frames)),
        (receipt["evidence_scope"], receipt_json.get("evidence_scope")),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _validate_window_receipt(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    expected: Mapping[str, Any],
    parsed_metadata: Mapping[str, Any],
) -> None:
    frames = conn.execute(
        "SELECT ordinal,frame_id,pts,decoded_input_sha256 "
        "FROM video_window_frames WHERE vector_row_id=? ORDER BY ordinal",
        (row["vector_row_id"],),
    ).fetchall()
    receipt = conn.execute(
        "SELECT * FROM video_processor_receipts WHERE vector_row_id=?",
        (row["vector_row_id"],),
    ).fetchone()
    if receipt is None:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_MISSING")
    raw_receipt = bytes(receipt["canonical_json"])
    receipt_json = parse_canonical_json(raw_receipt)
    if not _is_strictly_ordered_dense_frame_set(frames):
        raise ValueError("VIDEO_COMMITTED_FRAME_EVIDENCE_INVALID")
    _validate_receipt_shape(receipt_json, receipt)
    if not _receipt_matches_persisted_frames(receipt, receipt_json, row, frames):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID")
    frame_ids = [frame["frame_id"] for frame in frames]
    if receipt_json.get("output_frame_ids") not in (None, frame_ids):
        raise ValueError("VIDEO_COMMITTED_RECEIPT_OUTPUT_IDS_INVALID")
    _validate_committed_tensor_scope(receipt_json)
    _validate_persisted_frames(frames, expected, parsed_metadata, row)
    _validate_row_bindings(conn, row, expected)
    computed_sha = _domain_sha(_VIDEO_PROCESSOR_RECEIPT_DOMAIN, raw_receipt)
    if computed_sha != receipt["receipt_sha256"] or receipt["receipt_sha256"] != row["processor_receipt_sha256"]:
        raise ValueError("VIDEO_COMMITTED_RECEIPT_CORRUPT")


def _committed_metadata(
    row: sqlite3.Row,
    identity: VideoIdentity,
    conn: sqlite3.Connection,
) -> tuple[dict[str, object], Mapping[str, object]]:
    metadata = bytes(row["metadata_json"])
    if _domain_sha(_VIDEO_WINDOW_METADATA_DOMAIN, metadata) != row["metadata_sha256"]:
        raise ValueError("VIDEO_COMMITTED_METADATA_CORRUPT")
    parsed_metadata = parse_canonical_json(metadata)
    expected = identity.expected_coverage[row["vector_row_id"]]
    frames = [
        {
            "ordinal": frame["ordinal"],
            "frame_id": frame["frame_id"],
            "pts": frame["pts"],
            "decoded_input_sha256": frame["decoded_input_sha256"],
        }
        for frame in conn.execute(
            "SELECT ordinal,frame_id,pts,decoded_input_sha256 "
            "FROM video_window_frames WHERE vector_row_id=? ORDER BY ordinal",
            (row["vector_row_id"],),
        )
    ]
    expected_metadata = {
        "schema_id": "vip07.video-window-metadata.v1",
        **{key: expected[key] for key in expected if key not in ("expected_ordinal", "occurrence_bindings")},
        "window_fingerprint": expected["window_fingerprint"],
        "frames": frames,
    }
    if canonical_json_bytes(parsed_metadata) != canonical_json_bytes(expected_metadata):
        raise ValueError("VIDEO_COMMITTED_METADATA_FIELDS_INVALID")
    return parsed_metadata, expected


@dataclass(frozen=True)
class _VectorReadSource:
    payload: bytes | None
    handle: Any


def _read_row_vector_bytes(source: _VectorReadSource, offset: int, row_width: int) -> bytes:
    if source.payload is None:
        source.handle.seek(offset)
        return source.handle.read(row_width)
    return source.payload[offset:offset + row_width]


def _validate_committed_vector_from_source(
    row: sqlite3.Row,
    store: VideoStore,
    source: _VectorReadSource,
) -> None:
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    offset = int(row["vector_row_id"]) * row_width
    vector_bytes = _read_row_vector_bytes(source, offset, row_width)
    if len(vector_bytes) != row_width or _domain_sha(_VIDEO_WINDOW_VECTOR_DOMAIN, vector_bytes) != row["vector_sha256"]:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    vector = np.frombuffer(vector_bytes, dtype="<f4")
    tol = float(store.identity.space["normalization_tolerance"])  # type: ignore[arg-type]
    if not np.isfinite(vector).all() or abs(float(np.linalg.norm(vector.astype(np.float64))) - 1.0) > tol:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")


def _is_valid_stale_mirror_geometry(
    mirror_rows: int,
    mirror_bytes: int,
    rows: int,
    row_width: int,
) -> bool:
    if not (0 <= mirror_rows < rows) or mirror_bytes < 0:
        return False
    return mirror_bytes == mirror_rows * row_width


def _check_committed_mirror_state(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    allow_stale_mirror: bool,
) -> bool:
    if not store.paths.committed_mirror.exists():
        return bool(allow_stale_mirror and rows > 0)
    mirror_rows, mirror_bytes = _read_mirror_counts(store, store.identity)
    if (mirror_rows, mirror_bytes) == (rows, committed_bytes):
        return False
    row_width = int(store.identity.space["dimension"]) * 4  # type: ignore[arg-type]
    if not _is_valid_stale_mirror_geometry(mirror_rows, mirror_bytes, rows, row_width):
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    if not allow_stale_mirror:
        raise ValueError("VIDEO_COMMITTED_MIRROR_INVALID")
    return True


def _validate_committed_prefix(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    *,
    allow_stale_mirror: bool = False,
    vector_payload: bytes | None = None,
) -> bool:
    conn = store.connection
    identity = store.identity
    if type(rows) is not int or not (0 <= rows <= len(identity.expected_coverage)):
        raise ValueError("VIDEO_COMMITTED_ROW_COUNT_INVALID")
    _check_committed_state(conn, identity)
    _check_committed_inventory(conn, identity)
    _check_committed_bindings(conn, identity)
    windows = _load_committed_windows(conn, rows)
    vector_handle = store.paths.vectors.open("rb") if vector_payload is None else None
    source = _VectorReadSource(payload=vector_payload, handle=vector_handle)
    try:
        for row in windows:
            _validate_committed_vector_from_source(row, store, source)
            parsed_metadata, expected = _committed_metadata(row, identity, conn)
            _validate_window_receipt(conn, row, expected, parsed_metadata)
    finally:
        if vector_handle is not None:
            vector_handle.close()
    _check_execution_outcomes(identity, rows, conn)
    return _check_committed_mirror_state(store, rows, committed_bytes, allow_stale_mirror)


def _expected_finalization_intent_record(identity: VideoIdentity) -> dict[str, object]:
    return {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
    }


def _read_finalization_intent(store: VideoStore) -> dict[str, object] | None:
    if not store.paths.finalization_intent.exists():
        return None
    expected = _expected_finalization_intent_record(store.identity)
    try:
        actual = parse_canonical_json(store.paths.finalization_intent.read_bytes())
    except ValueError as exc:
        raise ValueError("VIDEO_FINALIZATION_INTENT_INVALID") from exc
    if actual != expected:
        raise ValueError("VIDEO_FINALIZATION_INTENT_MISMATCH")
    raise ValueError("VIDEO_FINALIZATION_ALREADY_STARTED")


def _validate_complete_revision(
    store: VideoStore,
    rows: int,
    committed_bytes: int,
    *,
    vector_payload: bytes | None = None,
) -> None:
    if rows > len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_WINDOW_SET_MISMATCH")
    _validate_committed_prefix(store, rows, committed_bytes, vector_payload=vector_payload)
    if rows != len(store.identity.expected_coverage):
        raise ValueError("VIDEO_COVERAGE_INCOMPLETE")
