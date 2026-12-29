"""Snapshot reconstruction and read-only persistent search for Personal Local revisions."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, Mapping

from ._ordinary_v2_evidence_personal_local import (
    _read_fresh_personal_local_inventory,
    _require_persistent_search_retention,
    inspect_sealed_personal_local_output,
)
from ._ordinary_v2_evidence_stable_read import (
    _bounded_artifact_size,
    _bounded_descriptor_size,
    _read_fd_stable,
    _read_fd_stable_bounded,
    _read_stable,
    _read_stable_bounded,
    _resolve_open_regular_nofollow,
)
from ._ordinary_v2_evidence_types import (
    ObservedPersonalLocalOutput,
    OrdinaryV2OutputInspectionDenied,
    _CORE_ARTIFACT_FILES,
    _EXPECTED_FILES,
    _PersistentReadRequest,
    _SEAL_RECEIPT_DOMAIN_PREFIX,
    _build_observed_personal_local_output,
    _compute_personal_local_inventory,
    _parse_canonical,
    _require_safe_empty_staging,
)


def _read_video_window_records(
    database_fd: int, identity: Any, *, max_window_rows: int | None = None,
) -> list[Any]:
    from persistent_local_index.video_persistence import (
        AdmittedVideoWindowRecord, VideoWindowOccurrence,
        _freeze_json_value, _open_video_database_snapshot,
    )
    database = _open_video_database_snapshot(database_fd)
    try:
        records = []
        for row in database.execute(
            "SELECT w.vector_row_id,w.window_fingerprint,w.metadata_json,r.canonical_json "
            "FROM video_windows w JOIN video_processor_receipts r USING(vector_row_id) "
            "ORDER BY w.vector_row_id"
        ):
            metadata = json.loads(bytes(row["metadata_json"]).decode("utf-8"))
            bindings = tuple(VideoWindowOccurrence(*binding) for binding in database.execute(
                "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
                "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id",
                (row["vector_row_id"],),
            ))
            ordinal = next(
                i for i, expected in enumerate(identity.expected_coverage)
                if expected["window_fingerprint"] == row["window_fingerprint"]
            )
            records.append(AdmittedVideoWindowRecord(
                vector_row_id=row["vector_row_id"], expected_ordinal=ordinal,
                metadata=_freeze_json_value(metadata), occurrence_bindings=bindings,
                processor_receipt=_freeze_json_value(
                    json.loads(bytes(row["canonical_json"]).decode("utf-8"))
                ),
            ))
            if max_window_rows is not None and len(records) > max_window_rows:
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
        return records
    finally:
        database.close()


def _slice_vectors(vectors_payload: bytes, dimension: int) -> tuple[bytes, ...]:
    stride = dimension * 4
    return tuple(vectors_payload[offset:offset + stride] for offset in range(0, len(vectors_payload), stride))


def _build_profile_neutral_snapshot(
    identity: Any, records: list[Any], vectors: tuple[bytes, ...],
) -> object:
    from persistent_local_index.video_persistence import _freeze_json_value
    from .video_retrieval import ProfileNeutralVideoSnapshot
    return ProfileNeutralVideoSnapshot(
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id, runtime_identity=identity.runtime_identity,
        space=_freeze_json_value(dict(identity.space)), policy=_freeze_json_value(dict(identity.policy)),
        records=tuple(records), vectors=vectors,
    )


def read_personal_local_video_snapshot(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str,
) -> tuple[object, ObservedPersonalLocalOutput]:
    """Reopen a reserved Personal Local output as a profile-neutral ranking snapshot."""
    from persistent_local_index.video_persistence import VideoRevisionPaths
    from persistent_local_index.storage import WriterLock

    if type(paths) is not VideoRevisionPaths:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    with WriterLock.existing_shared(paths.lock):
        observed = inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=independently_pinned_identity,
            prepared_windows=prepared_windows, startup=startup, preview=preview, consent=consent,
            attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
            expected_attempt_sha256=expected_attempt_sha256, output_lock_held=True,
        )
        database_fd, _ = _resolve_open_regular_nofollow()(paths.database)
        try:
            records = _read_video_window_records(database_fd, independently_pinned_identity)
        finally:
            os.close(database_fd)
        vectors_payload, _ = _read_stable(paths.vectors)
        vectors = _slice_vectors(vectors_payload, independently_pinned_identity.space["dimension"])
        if len(records) != len(vectors) or len(records) != observed.persisted_window_count:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
        if _read_fresh_personal_local_inventory(paths) != dict(observed.artifact_inventory):
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
        snapshot = _build_profile_neutral_snapshot(independently_pinned_identity, records, vectors)
        return snapshot, observed


def _verify_persistent_attempt_directories(startup: Any, attempt_root: Path, paths: Any) -> None:
    directories = (
        Path(startup.output_root), attempt_root.parent, attempt_root,
        attempt_root / "video_generations", paths.root.parent, paths.root,
    )
    for directory in directories:
        info = directory.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_PATH_UNSAFE")


def _verify_persistent_terminal_record(terminal: object, req: _PersistentReadRequest) -> None:
    if type(terminal) is not dict:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
    actual = (
        terminal.get("disposition"), terminal.get("attempt_id"),
        terminal.get("reservation_sha256"), terminal.get("completion_sha256"),
    )
    expected = ("SUCCEEDED", req.attempt_id, req.expected_reservation_sha256, req.expected_completion_sha256)
    if actual != expected:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")


def _verify_persistent_attempt_files(
    startup: Any, attempt_root: Path, completion: Any, req: _PersistentReadRequest,
) -> None:
    from .personal_local_video import (
        PersonalLocalAttemptRecord, _open_personal_local_directory, _read_regular_file_at,
    )
    attempt_fd = _open_personal_local_directory(attempt_root, create=False)
    try:
        reservation_raw = _read_regular_file_at(attempt_fd, "reservation.json")
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            reservation_raw, expected_sha256=req.expected_reservation_sha256,
        )
        terminal = _parse_canonical(_read_regular_file_at(attempt_fd, "terminal.json"))
        _verify_persistent_terminal_record(terminal, req)
        _require_persistent_search_retention(startup.retention_policy, terminal.get("finished_at"))
        persisted_completion = _read_regular_file_at(attempt_fd, "completion.json")
        if persisted_completion != req.completion_raw:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
        if hashlib.sha256(persisted_completion).hexdigest() != req.expected_completion_sha256:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
        actual_binding = (
            reservation.attempt_id, completion.attempt_id, completion.consent_sha256,
            completion.workload_manifest_sha256, completion.technical_commitments,
        )
        expected_binding = (
            req.attempt_id, req.attempt_id, reservation.consent_sha256,
            startup.workload_manifest_sha256, startup.technical_commitments,
        )
        if actual_binding != expected_binding:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
    finally:
        os.close(attempt_fd)


def _check_aggregate_artifact_size_bounds(paths: Any, database_fd: int, bounds: Any) -> None:
    artifact_sizes = {
        name: _bounded_artifact_size(paths.root / name, bounds.max_member_artifact_bytes)
        for name in _EXPECTED_FILES if name not in ("staging", "admission-receipt.json")
    }
    artifact_sizes["index.sqlite"] = _bounded_descriptor_size(database_fd, bounds.max_member_artifact_bytes)
    if sum(artifact_sizes.values()) > bounds.max_total_artifact_bytes:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    if artifact_sizes.get("vectors.f32", 0) > bounds.max_vector_bytes:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")


def _read_persistent_payloads(
    paths: Any, database_fd: int, database_before: os.stat_result, bounds: Any,
) -> dict[str, bytes]:
    payloads: dict[str, bytes] = {}
    read_meter = [0]
    if bounds is not None:
        _check_aggregate_artifact_size_bounds(paths, database_fd, bounds)
    for name in _CORE_ARTIFACT_FILES:
        if bounds is None:
            payloads[name], _ = _read_stable(paths.root / name)
        else:
            payloads[name], _ = _read_stable_bounded(
                paths.root / name, bounds.max_member_artifact_bytes,
                meter=read_meter, max_total=bounds.max_total_artifact_bytes,
            )
    if bounds is None:
        payloads["index.sqlite"], _ = _read_fd_stable(database_fd, paths.database, database_before)
    else:
        budget = (bounds.max_member_artifact_bytes, bounds.max_total_artifact_bytes, read_meter)
        payloads["index.sqlite"], _ = _read_fd_stable_bounded(database_fd, paths.database, database_before, budget)
    return payloads


def _check_aggregate_row_bounds(database_fd: int, bounds: Any) -> None:
    from persistent_local_index.video_persistence import _open_video_database_snapshot
    preflight_database = _open_video_database_snapshot(database_fd)
    try:
        expected_rows = preflight_database.execute("SELECT count(*) FROM video_expected_windows").fetchone()[0]
        committed_rows = preflight_database.execute("SELECT count(*) FROM video_windows").fetchone()[0]
    finally:
        preflight_database.close()
    if type(expected_rows) is not int or type(committed_rows) is not int:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    if expected_rows > bounds.max_window_rows or expected_rows > bounds.max_result_candidates:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    if committed_rows > bounds.max_window_rows:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")


def _verify_persistent_identity_and_bounds(identity: Any, bounds: Any) -> None:
    if identity.generation.get("qualification_mode") != "PERSONAL_LOCAL":
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PROFILE_REQUIRED")
    if bounds is None:
        return
    coverage_count = len(identity.expected_coverage)
    if coverage_count > bounds.max_window_rows or coverage_count > bounds.max_result_candidates:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")


def _load_locked_persistent_records(
    req: _PersistentReadRequest,
) -> tuple[Any, dict[str, bytes], list[Any]]:
    from persistent_local_index.video_persistence import _identity_from_persisted, _validate_seal_payload
    paths, bounds = req.paths, req.aggregate_read_bounds
    if {entry.name for entry in paths.root.iterdir()} != _EXPECTED_FILES:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_MUST_REMAIN_UNADMITTED")
    database_fd, database_before = _resolve_open_regular_nofollow()(paths.database)
    try:
        payloads = _read_persistent_payloads(paths, database_fd, database_before, bounds)
        if bounds is not None:
            _check_aggregate_row_bounds(database_fd, bounds)
        identity = _identity_from_persisted(
            paths, req.generation_id, req.revision_id, manifest_payload=payloads["manifest.json"],
            database_payload=payloads["index.sqlite"], database_fd=database_fd,
        )
        _verify_persistent_identity_and_bounds(identity, bounds)
        seal = _parse_canonical(payloads["seal-receipt.json"])
        if type(seal) is not dict:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SEAL_INVALID")
        _require_safe_empty_staging(paths.staging, "PERSONAL_LOCAL_STAGING_DIRECTORY_INVALID")
        _validate_seal_payload(
            paths, identity, seal, manifest_payload=payloads["manifest.json"],
            seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
            vector_payload=payloads["vectors.f32"], database_fd=database_fd,
        )
        max_rows = None if bounds is None else bounds.max_window_rows
        records = _read_video_window_records(database_fd, identity, max_window_rows=max_rows)
        return identity, payloads, records
    finally:
        os.close(database_fd)


def _assemble_persistent_snapshot(
    req: _PersistentReadRequest, identity: Any, completion: Any,
    payloads: Mapping[str, bytes],
) -> tuple[dict[str, str], str, str, tuple[bytes, ...]]:
    from persistent_local_index.video_persistence import canonical_json_bytes
    inventory, inventory_sha = _compute_personal_local_inventory(payloads)
    temporal_sha = hashlib.sha256(canonical_json_bytes([
        binding["temporal_binding_sha256"] for item in identity.expected_coverage
        for binding in item["occurrence_bindings"]
    ])).hexdigest()
    source = identity.declared_inventory[0]
    actual_evidence = (
        inventory_sha, completion.artifact_inventory_sha256,
        completion.source_identity, completion.source_revision_id,
        completion.source_sha256, completion.temporal_binding_sha256,
        completion.execution_accounting["persisted_window_count"],
    )
    expected_evidence = (
        req.expected_artifact_inventory_sha256, inventory_sha,
        source["occurrence_id"], source["source_revision_id"],
        source["source_sha256"], temporal_sha, len(identity.expected_coverage),
    )
    if actual_evidence != expected_evidence:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    vectors_payload = payloads["vectors.f32"]
    dimension = identity.space["dimension"]
    expected_vector_bytes = len(identity.expected_coverage) * dimension * 4
    bounds = req.aggregate_read_bounds
    if bounds is not None:
        if len(vectors_payload) > bounds.max_vector_bytes or len(vectors_payload) != expected_vector_bytes:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")
    return inventory, inventory_sha, temporal_sha, _slice_vectors(vectors_payload, dimension)


def _verify_persistent_attempt_and_completion(req: _PersistentReadRequest) -> Any:
    from persistent_local_index.video_persistence import video_revision_paths
    from .personal_local_video import (
        PersonalLocalCompletionReceipt, PersonalLocalStartupConfig,
        _attempt_directory, get_personal_local_attempt_state,
    )

    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        req.startup_raw, expected_sha256=req.expected_startup_sha256,
    )
    attempt_root = _attempt_directory(startup, req.attempt_id)
    if not req.attempt_id or video_revision_paths(attempt_root, req.generation_id, req.revision_id) != req.paths:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID")
    if hashlib.sha256(req.completion_raw).hexdigest() != req.expected_completion_sha256:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID")
    _verify_persistent_attempt_directories(startup, attempt_root, req.paths)
    state = get_personal_local_attempt_state(
        startup=startup, attempt_id=req.attempt_id,
        expected_startup_sha256=req.expected_startup_sha256,
        expected_attempt_sha256=req.expected_reservation_sha256,
    )
    if state != "SUCCEEDED":
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_BUILD_ATTEMPT_NOT_SUCCEEDED")
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        req.completion_raw, expected_sha256=req.expected_completion_sha256,
    )
    _verify_persistent_attempt_files(startup, attempt_root, completion, req)
    return completion


def _read_locked_persistent_snapshot(
    req: _PersistentReadRequest, completion: Any,
) -> tuple[object, ObservedPersonalLocalOutput]:
    from persistent_local_index.storage import WriterLock

    with WriterLock.existing_shared(req.paths.lock):
        identity, payloads, records = _load_locked_persistent_records(req)
        inventory, inventory_sha, temporal_sha, vectors = _assemble_persistent_snapshot(
            req, identity, completion, payloads,
        )
        if len(records) != len(vectors) or len(records) != len(identity.expected_coverage):
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
        snapshot = _build_profile_neutral_snapshot(identity, records, vectors)
        observed = _build_observed_personal_local_output({
            "attempt_id": completion.attempt_id,
            "workload_manifest_sha256": completion.workload_manifest_sha256,
            "source_identity": completion.source_identity,
            "source_revision_id": completion.source_revision_id,
            "source_sha256": completion.source_sha256,
            "generation_id": req.generation_id, "revision_id": req.revision_id,
            "artifact_inventory": inventory, "artifact_inventory_sha256": inventory_sha,
            "seal_sha256": hashlib.sha256(_SEAL_RECEIPT_DOMAIN_PREFIX + payloads["seal-receipt.json"]).hexdigest(),
            "temporal_binding_sha256": temporal_sha,
            "persisted_window_count": len(records),
        })
        return snapshot, observed


def read_persistent_personal_local_video_snapshot(
    paths: object, *, generation_id: str, revision_id: str,
    completion_raw: bytes, expected_completion_sha256: str,
    expected_artifact_inventory_sha256: str, startup_raw: bytes, expected_startup_sha256: str,
    attempt_id: str, expected_reservation_sha256: str,
    aggregate_read_bounds: object | None = None,
) -> tuple[object, ObservedPersonalLocalOutput]:
    """Reopen a sealed Personal Local generation using historical completion evidence only.

    Prepared workload/frame artifacts and BUILD authorization are intentionally
    absent from this read-only query path.
    """
    from persistent_local_index.video_persistence import VideoRevisionPaths
    from .personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    if type(paths) is not VideoRevisionPaths:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    if aggregate_read_bounds is not None and type(aggregate_read_bounds) is not PersonalLocalLibraryReadBounds:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_READ_BOUNDS_INVALID")
    req = _PersistentReadRequest(
        paths=paths, generation_id=generation_id, revision_id=revision_id,
        completion_raw=completion_raw, expected_completion_sha256=expected_completion_sha256,
        expected_artifact_inventory_sha256=expected_artifact_inventory_sha256,
        startup_raw=startup_raw, expected_startup_sha256=expected_startup_sha256,
        attempt_id=attempt_id, expected_reservation_sha256=expected_reservation_sha256,
        aggregate_read_bounds=aggregate_read_bounds,
    )
    try:
        completion = _verify_persistent_attempt_and_completion(req)
        return _read_locked_persistent_snapshot(req, completion)
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTENT_SEARCH_OUTPUT_INVALID") from exc
