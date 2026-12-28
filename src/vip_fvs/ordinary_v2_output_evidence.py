"""Read-only structural inspection of one sealed, unadmitted ordinary V2 revision.

Inspection proves byte and persistence consistency only. It cannot sign output
attestation, publish admission, load a model, or assert semantic quality.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
from contextlib import nullcontext
from types import MappingProxyType
from typing import Mapping

from gate0.canonical_json import canonical_bytes


_OBSERVATION_SEAL = object()
_EXPECTED_FILES = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json", "staging",
})


def _parse_canonical(raw: bytes) -> object:
    value = json.loads(raw.decode("utf-8", "strict"))
    if canonical_bytes(value) != raw:
        raise ValueError("noncanonical JSON")
    return value


def _require_persistent_search_retention(
    retention_policy: object, terminal_finished_at: object, *, now_utc: datetime | None = None,
) -> None:
    """Require retained vectors through the verified successful terminal time."""
    if not isinstance(retention_policy, Mapping) or retention_policy.get("retain_vectors") is not True:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_VECTOR_RETENTION_DISALLOWED")
    if type(terminal_finished_at) is not str:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID")
    try:
        finished = datetime.fromisoformat(terminal_finished_at.replace("Z", "+00:00"))
        if finished.tzinfo is None or finished.utcoffset() is None:
            raise ValueError("timezone required")
        expires = finished.astimezone(timezone.utc) + timedelta(days=retention_policy["expires_after_days"])
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID") from exc
    now = now_utc or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_CLOCK_INVALID")
    if now.astimezone(timezone.utc) >= expires:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_EXPIRED")


class OrdinaryV2OutputInspectionDenied(ValueError):
    """The sealed output could not be reconciled to independent expectations."""


def _reconcile_build_execution_accounting(record: Mapping[str, object], expected_scope: object) -> None:
    """Reconcile successful BUILD counts and sampled resource observations to signed ceilings."""
    ceilings = {name: getattr(expected_scope, name) for name in (
        "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
        "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
    )}
    observations = record.get("resource_observations")
    if (record.get("terminal_disposition") != "SUCCEEDED"
            or record.get("encoded_input_count") != len(expected_scope.window_fingerprints)
            or record.get("constructor_count") != 1
            or record.get("resource_ceilings") != ceilings
            or not isinstance(observations, dict)
            or set(observations) != {"rss_bytes", "mps_driver_bytes", "temp_bytes"}):
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    if record.get("classification") == "OPERATIONAL":
        for name, ceiling_name in (("rss_bytes", "max_rss_bytes"),
                                   ("mps_driver_bytes", "max_mps_driver_bytes"),
                                   ("temp_bytes", "max_temp_bytes")):
            value = observations[name]
            if type(value) is not int or value < 0 or value > ceilings[ceiling_name]:
                raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")


@dataclass(frozen=True)
class ObservedOrdinaryV2BuildOutput:
    generation_id: str
    revision_id: str
    expected_attempt_id: str
    expected_signed_reservation_id: str
    expected_workload_sha256: str
    artifact_inventory: Mapping[str, str]
    output_inventory_sha256: str
    seal_sha256: str
    immutable_manifest_sha256: str
    logical_records_sha256: str
    coverage_state: str
    test_only: bool
    semantic_quality: str = "NOT_OBSERVED"
    provenance_disposition: str = "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _OBSERVATION_SEAL:
            raise TypeError("ordinary V2 output observations are inspector-issued")


_PERSONAL_LOCAL_OBSERVATION_SEAL = object()


@dataclass(frozen=True)
class ObservedPersonalLocalOutput:
    attempt_id: str
    workload_manifest_sha256: str
    source_identity: str
    source_revision_id: str
    source_sha256: str
    generation_id: str
    revision_id: str
    artifact_inventory: Mapping[str, str]
    artifact_inventory_sha256: str
    seal_sha256: str
    temporal_binding_sha256: str
    persisted_window_count: int
    _payload_sha256: str = field(default="", repr=False, compare=False)
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        payload = {
            "attempt_id": self.attempt_id,
            "workload_manifest_sha256": self.workload_manifest_sha256,
            "source_identity": self.source_identity,
            "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256,
            "generation_id": self.generation_id,
            "revision_id": self.revision_id,
            "artifact_inventory": dict(self.artifact_inventory),
            "artifact_inventory_sha256": self.artifact_inventory_sha256,
            "seal_sha256": self.seal_sha256,
            "temporal_binding_sha256": self.temporal_binding_sha256,
            "persisted_window_count": self.persisted_window_count,
        }
        from persistent_local_index.video_persistence import canonical_json_bytes
        expected = hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
        if (self._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL
                or self._payload_sha256 != expected):
            raise TypeError("Personal Local output observations are inspector-issued")
        object.__setattr__(self, "artifact_inventory", MappingProxyType(dict(self.artifact_inventory)))


def personal_local_prepared_input_commitments(identity: object, prepared_windows: object) -> tuple[str, str, str]:
    """Recompute preview input, ordered-coverage and source-native temporal digests."""
    from persistent_local_index.video_persistence import VideoIdentity, canonical_json_bytes
    from .eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

    if (type(identity) is not VideoIdentity or type(prepared_windows) not in (tuple, list)
            or not prepared_windows or any(type(window) is not OrderedVideoWindow for window in prepared_windows)):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    expected = identity.expected_coverage
    fingerprints = tuple(ordered_video_window_fingerprint(window) for window in prepared_windows)
    if fingerprints != tuple(item["window_fingerprint"] for item in expected):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ORDERED_COVERAGE_MISMATCH")
    prepared = [{
        "window_fingerprint": fingerprint,
        "frames": [{"frame_id": frame.frame_id, "pts": frame.pts,
                    "decoded_input_sha256": frame.decoded_input_sha256}
                   for frame in window.frames],
    } for fingerprint, window in zip(fingerprints, prepared_windows, strict=True)]
    temporal = [binding["temporal_binding_sha256"] for item in expected
                for binding in item["occurrence_bindings"]]
    return (
        hashlib.sha256(canonical_json_bytes(prepared)).hexdigest(),
        identity.expected_coverage_sha256,
        hashlib.sha256(canonical_json_bytes(temporal)).hexdigest(),
    )


def require_personal_local_preview_identity(
    preview: object, identity: object, prepared_windows: object,
) -> None:
    """Require independently consented source, frame, coverage and temporal pins to match persisted identity."""
    from persistent_local_index.video_persistence import VideoIdentity
    from .personal_local_video import PersonalLocalWorkloadPreview

    if type(preview) is not PersonalLocalWorkloadPreview or type(identity) is not VideoIdentity:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREVIEW_IDENTITY_INPUT_INVALID")
    if len(identity.declared_inventory) != 1:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_INVALID")
    inventory_entry = identity.declared_inventory[0]
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(
        identity, prepared_windows,
    )
    if (preview.source_identity != inventory_entry["occurrence_id"]
            or preview.source_revision_id != inventory_entry["source_revision_id"]
            or preview.source_sha256 != inventory_entry["source_sha256"]
            or prepared_sha != preview.prepared_input_sha256
            or coverage_sha != preview.ordered_coverage_sha256
            or temporal_sha != preview.temporal_binding_sha256):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")


def inspect_sealed_personal_local_output(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str, output_lock_held: bool = False,
) -> ObservedPersonalLocalOutput:
    """Reopen an unadmitted Personal Local revision and verify its closed artifact set."""
    from persistent_local_index.video_persistence import (
        VideoIdentity, VideoRevisionPaths, _validate_seal_payload,
    )
    from persistent_local_index.storage import WriterLock

    if type(paths) is not VideoRevisionPaths or type(independently_pinned_identity) is not VideoIdentity:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    identity = independently_pinned_identity
    if identity.generation.get("qualification_mode") != "PERSONAL_LOCAL":
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PROFILE_REQUIRED")
    if ((paths.root.parent.name, paths.root.name) !=
            (identity.video_generation_id, identity.video_revision_id)):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_IDENTITY_MISMATCH")
    from .personal_local_video import (
        PersonalLocalAttemptRecord, PersonalLocalConsentRecord, PersonalLocalStartupConfig,
        PersonalLocalWorkloadPreview, _attempt_directory, _open_personal_local_directory,
        _object_without_duplicate_keys, _read_regular_file_at, get_personal_local_attempt_state,
        require_personal_local_startup_matches_preview,
    )
    if (type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview
            or type(consent) is not PersonalLocalConsentRecord):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    try:
        startup.validate_independently(expected_sha256=expected_startup_sha256)
        preview.validate_independently(expected_sha256=expected_preview_sha256)
        consent.validate_independently(expected_sha256=expected_consent_sha256)
        require_personal_local_startup_matches_preview(
            startup, preview, expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
        )
        consent.require_preview(preview)
        if get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        ) != "RESERVED":
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_NOT_BUILDABLE")
        attempt_root = _attempt_directory(startup, attempt_id)
        attempt_fd = _open_personal_local_directory(attempt_root, create=False)
        try:
            reservation_raw = _read_regular_file_at(attempt_fd, "reservation.json")
            reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
                reservation_raw, expected_sha256=expected_attempt_sha256,
            )
            claim_raw = _read_regular_file_at(attempt_fd, "constructor-claim.json")
            claim = json.loads(claim_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
            expected_claim = {"schema_id": "vip.personal-local.constructor-claim.v1",
                              "attempt_id": attempt_id, "reservation_sha256": expected_attempt_sha256}
            if (reservation.attempt_id != attempt_id or reservation.preview_sha256 != preview.sha256
                    or reservation.consent_sha256 != consent.sha256
                    or reservation.output_namespace != f"{startup.attempt_namespace}/{attempt_id}"
                    or claim != expected_claim or canonical_bytes(claim) != claim_raw):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RESERVATION_BINDING_MISMATCH")
        finally:
            os.close(attempt_fd)
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, TypeError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RESERVATION_UNVERIFIED") from exc
    if type(attempt_id) is not str or not attempt_id:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_INVALID")
    if preview.workload_manifest_sha256 != startup.workload_manifest_sha256:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SOURCE_OR_WORKLOAD_MISMATCH")
    require_personal_local_preview_identity(preview, identity, prepared_windows)
    try:
        attempt_root = attempt_root.resolve(strict=True)
        output_root = paths.root.resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_ROOT_UNAVAILABLE") from exc
    if (stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode)
            or output_root == attempt_root or not output_root.is_relative_to(attempt_root)):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    safe_output_fd = _open_personal_local_directory(paths.root, create=False)
    os.close(safe_output_fd)
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        try:
            if {entry.name for entry in paths.root.iterdir()} != _EXPECTED_FILES:
                raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
            if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_MUST_REMAIN_UNADMITTED")
            payloads = {}
            for name in ("manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
                         "finalization-intent.json", "seal-receipt.json"):
                payloads[name], _ = _read_stable(paths.root / name)
            manifest = _parse_canonical(payloads["manifest.json"])
            seal = _parse_canonical(payloads["seal-receipt.json"])
            if manifest != identity.manifest or seal.get("qualification_mode") != "PERSONAL_LOCAL":
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PROFILE_MISMATCH")
            intent = _parse_canonical(payloads["finalization-intent.json"])
            expected_intent = {
                "schema_id": "vip07.video-finalization-intent.v1",
                "video_generation_id": identity.video_generation_id,
                "video_revision_id": identity.video_revision_id,
                "immutable_manifest_sha256": identity.immutable_manifest_sha256,
            }
            mirror = _parse_canonical(payloads["committed-mirror.json"])
            if (intent != expected_intent or mirror != {
                    "video_generation_id": identity.video_generation_id,
                    "video_revision_id": identity.video_revision_id,
                    "committed_window_count": seal.get("committed_window_count"),
                    "committed_vector_bytes": seal.get("committed_vector_bytes"),
            }):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_FINALIZATION_MISMATCH")
            staging_info = paths.staging.lstat()
            if (not stat.S_ISDIR(staging_info.st_mode) or paths.staging.is_symlink()
                    or any(paths.staging.iterdir())):
                raise OrdinaryV2OutputInspectionDenied("STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")
            database_fd, _ = _open_regular_nofollow(paths.database)
            try:
                _validate_seal_payload(
                    paths, identity, seal, manifest_payload=payloads["manifest.json"],
                    seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
                    vector_payload=payloads["vectors.f32"], database_fd=database_fd,
                )
            finally:
                os.close(database_fd)
            inventory = {name: hashlib.sha256(payload).hexdigest() for name, payload in (
                ("manifest", payloads["manifest.json"]), ("database", payloads["index.sqlite"]),
                ("vectors", payloads["vectors.f32"]), ("committed_mirror", payloads["committed-mirror.json"]),
                ("finalization_intent", payloads["finalization-intent.json"]),
                ("seal", payloads["seal-receipt.json"]),
            )}
            from persistent_local_index.video_persistence import canonical_json_bytes
            inventory_sha = hashlib.sha256(canonical_json_bytes(inventory)).hexdigest()
            temporal_sha = preview.temporal_binding_sha256
            count = seal.get("committed_window_count")
            if type(count) is not int or count != len(identity.expected_coverage):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
            observed_values = {
                "attempt_id": attempt_id,
                "workload_manifest_sha256": preview.workload_manifest_sha256,
                "source_identity": identity.declared_inventory[0]["occurrence_id"],
                "source_revision_id": identity.declared_inventory[0]["source_revision_id"],
                "source_sha256": identity.declared_inventory[0]["source_sha256"],
                "generation_id": identity.video_generation_id,
                "revision_id": identity.video_revision_id,
                "artifact_inventory": inventory,
                "artifact_inventory_sha256": inventory_sha,
                "seal_sha256": hashlib.sha256(
                    b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + payloads["seal-receipt.json"]
                ).hexdigest(),
                "temporal_binding_sha256": temporal_sha,
                "persisted_window_count": count,
            }
            payload_sha = hashlib.sha256(canonical_json_bytes(observed_values)).hexdigest()
            return ObservedPersonalLocalOutput(
                **observed_values, _payload_sha256=payload_sha,
                _seal=_PERSONAL_LOCAL_OBSERVATION_SEAL,
            )
        except OrdinaryV2OutputInspectionDenied:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_INVALID") from exc


def read_personal_local_video_snapshot(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str,
) -> tuple[object, ObservedPersonalLocalOutput]:
    """Reopen a reserved Personal Local output as a profile-neutral ranking snapshot."""
    from persistent_local_index.video_persistence import (
        AdmittedVideoWindowRecord, VideoRevisionPaths, VideoWindowOccurrence,
        _freeze_json_value, _open_video_database_snapshot,
    )
    from persistent_local_index.storage import WriterLock
    from .video_retrieval import ProfileNeutralVideoSnapshot
    import sqlite3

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
        database_fd, _ = _open_regular_nofollow(paths.database)
        try:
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
                    ordinal = next(i for i, expected in enumerate(independently_pinned_identity.expected_coverage)
                                   if expected["window_fingerprint"] == row["window_fingerprint"])
                    records.append(AdmittedVideoWindowRecord(
                        vector_row_id=row["vector_row_id"], expected_ordinal=ordinal,
                        metadata=_freeze_json_value(metadata), occurrence_bindings=bindings,
                        processor_receipt=_freeze_json_value(
                            json.loads(bytes(row["canonical_json"]).decode("utf-8"))
                        ),
                    ))
            finally:
                database.close()
        finally:
            os.close(database_fd)
        vectors_payload, _ = _read_stable(paths.vectors)
        dimension = independently_pinned_identity.space["dimension"]
        vectors = tuple(
            vectors_payload[offset:offset + dimension * 4]
            for offset in range(0, len(vectors_payload), dimension * 4)
        )
        if len(records) != len(vectors) or len(records) != observed.persisted_window_count:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
        fresh_inventory = {}
        for name, path in (("manifest", paths.manifest), ("database", paths.database),
                           ("vectors", paths.vectors), ("committed_mirror", paths.committed_mirror),
                           ("finalization_intent", paths.finalization_intent), ("seal", paths.seal_receipt)):
            raw, _ = _read_stable(path)
            fresh_inventory[name] = hashlib.sha256(raw).hexdigest()
        if fresh_inventory != dict(observed.artifact_inventory):
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
        identity = independently_pinned_identity
        snapshot = ProfileNeutralVideoSnapshot(
            generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
            video_space_id=identity.video_space_id, runtime_identity=identity.runtime_identity,
            space=_freeze_json_value(dict(identity.space)), policy=_freeze_json_value(dict(identity.policy)),
            records=tuple(records), vectors=vectors,
        )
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
    from persistent_local_index.video_persistence import (
        AdmittedVideoWindowRecord, VideoRevisionPaths, VideoWindowOccurrence,
        _freeze_json_value, _identity_from_persisted, _open_video_database_snapshot,
        _validate_seal_payload, canonical_json_bytes, video_revision_paths,
    )
    from persistent_local_index.storage import WriterLock
    from .personal_local_video import (
        PersonalLocalAttemptRecord, PersonalLocalCompletionReceipt, PersonalLocalStartupConfig,
        _attempt_directory, _open_personal_local_directory, _read_regular_file_at,
        get_personal_local_attempt_state,
    )
    from .video_retrieval import ProfileNeutralVideoSnapshot
    from .personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    if type(paths) is not VideoRevisionPaths:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    if aggregate_read_bounds is not None and type(aggregate_read_bounds) is not PersonalLocalLibraryReadBounds:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_READ_BOUNDS_INVALID")
    try:
        startup = PersonalLocalStartupConfig.from_canonical_bytes(
            startup_raw, expected_sha256=expected_startup_sha256,
        )
        attempt_root = _attempt_directory(startup, attempt_id)
        if (video_revision_paths(attempt_root, generation_id, revision_id) != paths
                or not attempt_id or hashlib.sha256(completion_raw).hexdigest() != expected_completion_sha256):
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID")
        for directory in (Path(startup.output_root), attempt_root.parent, attempt_root,
                          attempt_root / "video_generations", paths.root.parent, paths.root):
            info = directory.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_PATH_UNSAFE")
        if get_personal_local_attempt_state(
            startup=startup, attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_reservation_sha256,
        ) != "SUCCEEDED":
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_BUILD_ATTEMPT_NOT_SUCCEEDED")
        completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
            completion_raw, expected_sha256=expected_completion_sha256,
        )
        attempt_fd = _open_personal_local_directory(attempt_root, create=False)
        try:
            reservation_raw = _read_regular_file_at(attempt_fd, "reservation.json")
            reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
                reservation_raw, expected_sha256=expected_reservation_sha256,
            )
            terminal_raw = _read_regular_file_at(attempt_fd, "terminal.json")
            terminal = _parse_canonical(terminal_raw)
            if (type(terminal) is not dict or terminal.get("disposition") != "SUCCEEDED"
                    or terminal.get("attempt_id") != attempt_id
                    or terminal.get("reservation_sha256") != expected_reservation_sha256
                    or terminal.get("completion_sha256") != expected_completion_sha256):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
            _require_persistent_search_retention(startup.retention_policy, terminal.get("finished_at"))
            persisted_completion = _read_regular_file_at(attempt_fd, "completion.json")
            if (type(terminal) is not dict or terminal.get("disposition") != "SUCCEEDED"
                    or terminal.get("attempt_id") != attempt_id
                    or terminal.get("reservation_sha256") != expected_reservation_sha256
                    or terminal.get("completion_sha256") != expected_completion_sha256
                    or hashlib.sha256(persisted_completion).hexdigest() != expected_completion_sha256
                    or persisted_completion != completion_raw
                    or reservation.attempt_id != attempt_id or completion.attempt_id != attempt_id
                    or completion.consent_sha256 != reservation.consent_sha256
                    or completion.workload_manifest_sha256 != startup.workload_manifest_sha256
                    or completion.technical_commitments != startup.technical_commitments):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
        finally:
            os.close(attempt_fd)
        with WriterLock.existing_shared(paths.lock):
            if {entry.name for entry in paths.root.iterdir()} != _EXPECTED_FILES:
                raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
            if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_MUST_REMAIN_UNADMITTED")
            payloads: dict[str, bytes] = {}
            read_meter = [0]
            database_fd, _ = _open_regular_nofollow(paths.database)
            try:
                if aggregate_read_bounds is not None:
                    artifact_sizes = {
                        name: _bounded_artifact_size(paths.root / name,
                                                     aggregate_read_bounds.max_member_artifact_bytes)
                        for name in _EXPECTED_FILES if name != "staging" and name != "admission-receipt.json"
                    }
                    artifact_sizes["index.sqlite"] = _bounded_descriptor_size(
                        database_fd, aggregate_read_bounds.max_member_artifact_bytes,
                    )
                    total_bytes = sum(artifact_sizes.values())
                    if total_bytes > aggregate_read_bounds.max_total_artifact_bytes:
                        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
                    if artifact_sizes.get("vectors.f32", 0) > aggregate_read_bounds.max_vector_bytes:
                        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")
                for name in ("manifest.json", "vectors.f32", "committed-mirror.json",
                             "finalization-intent.json", "seal-receipt.json"):
                    payloads[name], _ = (_read_stable(paths.root / name) if aggregate_read_bounds is None
                                         else _read_stable_bounded(
                                             paths.root / name,
                                             aggregate_read_bounds.max_member_artifact_bytes,
                                             meter=read_meter,
                                             max_total=aggregate_read_bounds.max_total_artifact_bytes,
                                         ))
                database_before = os.fstat(database_fd)
                os.lseek(database_fd, 0, os.SEEK_SET)
                database_bytes = bytearray()
                database_limit = (None if aggregate_read_bounds is None
                                  else aggregate_read_bounds.max_member_artifact_bytes)
                while (database_limit is None or len(database_bytes) < database_before.st_size):
                    request_size = 1024 * 1024 if database_limit is None else min(
                        1024 * 1024, database_before.st_size - len(database_bytes),
                    )
                    if aggregate_read_bounds is not None:
                        remaining_total = aggregate_read_bounds.max_total_artifact_bytes - read_meter[0]
                        if remaining_total <= 0 and len(database_bytes) < database_before.st_size:
                            raise OrdinaryV2OutputInspectionDenied(
                                "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED",
                            )
                        if remaining_total > 0:
                            request_size = min(request_size, remaining_total)
                    if request_size <= 0:
                        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
                    chunk = os.read(database_fd, request_size)
                    if not chunk:
                        break
                    database_bytes.extend(chunk)
                    if aggregate_read_bounds is not None:
                        read_meter[0] += len(chunk)
                    if database_limit is not None and len(database_bytes) > database_limit:
                        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
                database_after = os.fstat(database_fd)
                database_identity_before = (database_before.st_dev, database_before.st_ino,
                                            database_before.st_size, database_before.st_mtime_ns)
                database_identity_after = (database_after.st_dev, database_after.st_ino,
                                           database_after.st_size, database_after.st_mtime_ns)
                if aggregate_read_bounds is not None:
                    database_identity_before += (database_before.st_ctime_ns,)
                    database_identity_after += (database_after.st_ctime_ns,)
                if database_identity_before != database_identity_after:
                    raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
                payloads["index.sqlite"] = bytes(database_bytes)
                if aggregate_read_bounds is not None:
                    preflight_database = _open_video_database_snapshot(database_fd)
                    try:
                        expected_rows = preflight_database.execute(
                            "SELECT count(*) FROM video_expected_windows",
                        ).fetchone()[0]
                        committed_rows = preflight_database.execute(
                            "SELECT count(*) FROM video_windows",
                        ).fetchone()[0]
                    finally:
                        preflight_database.close()
                    if (type(expected_rows) is not int or type(committed_rows) is not int
                            or expected_rows > aggregate_read_bounds.max_window_rows
                            or expected_rows > aggregate_read_bounds.max_result_candidates
                            or committed_rows > aggregate_read_bounds.max_window_rows):
                        raise OrdinaryV2OutputInspectionDenied(
                            "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED",
                        )
                identity = _identity_from_persisted(
                    paths, generation_id, revision_id, manifest_payload=payloads["manifest.json"],
                    database_payload=payloads["index.sqlite"], database_fd=database_fd,
                )
                if identity.generation.get("qualification_mode") != "PERSONAL_LOCAL":
                    raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PROFILE_REQUIRED")
                if aggregate_read_bounds is not None and (
                    len(identity.expected_coverage) > aggregate_read_bounds.max_window_rows
                    or len(identity.expected_coverage) > aggregate_read_bounds.max_result_candidates
                ):
                    raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
                seal = _parse_canonical(payloads["seal-receipt.json"])
                if type(seal) is not dict:
                    raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SEAL_INVALID")
                staging_info = paths.staging.lstat()
                if (stat.S_ISLNK(staging_info.st_mode) or not stat.S_ISDIR(staging_info.st_mode)
                        or any(paths.staging.iterdir())):
                    raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_STAGING_DIRECTORY_INVALID")
                _validate_seal_payload(
                    paths, identity, seal, manifest_payload=payloads["manifest.json"],
                    seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
                    vector_payload=payloads["vectors.f32"], database_fd=database_fd,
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
                        ordinal = next(i for i, expected in enumerate(identity.expected_coverage)
                                       if expected["window_fingerprint"] == row["window_fingerprint"])
                        records.append(AdmittedVideoWindowRecord(
                            vector_row_id=row["vector_row_id"], expected_ordinal=ordinal,
                            metadata=_freeze_json_value(metadata), occurrence_bindings=bindings,
                            processor_receipt=_freeze_json_value(
                                json.loads(bytes(row["canonical_json"]).decode("utf-8"))
                            ),
                        ))
                        if (aggregate_read_bounds is not None
                                and len(records) > aggregate_read_bounds.max_window_rows):
                            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
                finally:
                    database.close()
            finally:
                os.close(database_fd)

            inventory = {name: hashlib.sha256(raw).hexdigest() for name, raw in (
                ("manifest", payloads["manifest.json"]), ("database", payloads["index.sqlite"]),
                ("vectors", payloads["vectors.f32"]), ("committed_mirror", payloads["committed-mirror.json"]),
                ("finalization_intent", payloads["finalization-intent.json"]),
                ("seal", payloads["seal-receipt.json"]),
            )}
            inventory_sha = hashlib.sha256(canonical_json_bytes(inventory)).hexdigest()
            temporal_sha = hashlib.sha256(canonical_json_bytes([
                binding["temporal_binding_sha256"] for item in identity.expected_coverage
                for binding in item["occurrence_bindings"]
            ])).hexdigest()
            source = identity.declared_inventory[0]
            if (inventory_sha != expected_artifact_inventory_sha256
                    or completion.artifact_inventory_sha256 != inventory_sha
                    or completion.source_identity != source["occurrence_id"]
                    or completion.source_revision_id != source["source_revision_id"]
                    or completion.source_sha256 != source["source_sha256"]
                    or completion.temporal_binding_sha256 != temporal_sha
                    or completion.execution_accounting["persisted_window_count"] != len(identity.expected_coverage)):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
            vectors_payload = payloads["vectors.f32"]
            dimension = identity.space["dimension"]
            expected_vector_bytes = len(identity.expected_coverage) * dimension * 4
            if (aggregate_read_bounds is not None
                    and (len(vectors_payload) > aggregate_read_bounds.max_vector_bytes
                         or len(vectors_payload) != expected_vector_bytes)):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")
            vectors = tuple(vectors_payload[offset:offset + dimension * 4]
                            for offset in range(0, len(vectors_payload), dimension * 4))
            if len(records) != len(vectors) or len(records) != len(identity.expected_coverage):
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
            snapshot = ProfileNeutralVideoSnapshot(
                generation_id=generation_id, revision_id=revision_id, video_space_id=identity.video_space_id,
                runtime_identity=identity.runtime_identity, space=_freeze_json_value(dict(identity.space)),
                policy=_freeze_json_value(dict(identity.policy)), records=tuple(records), vectors=vectors,
            )
            values = {
                "attempt_id": completion.attempt_id,
                "workload_manifest_sha256": completion.workload_manifest_sha256,
                "source_identity": completion.source_identity,
                "source_revision_id": completion.source_revision_id,
                "source_sha256": completion.source_sha256,
                "generation_id": generation_id, "revision_id": revision_id,
                "artifact_inventory": inventory, "artifact_inventory_sha256": inventory_sha,
                "seal_sha256": hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + payloads["seal-receipt.json"]).hexdigest(),
                "temporal_binding_sha256": temporal_sha,
                "persisted_window_count": len(records),
            }
            observed = ObservedPersonalLocalOutput(
                **values, _payload_sha256=hashlib.sha256(canonical_json_bytes(values)).hexdigest(),
                _seal=_PERSONAL_LOCAL_OBSERVATION_SEAL,
            )
            return snapshot, observed
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTENT_SEARCH_OUTPUT_INVALID") from exc


def _open_regular_nofollow(path: Path) -> tuple[int, os.stat_result]:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_UNAVAILABLE_OR_UNSAFE") from exc
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_NOT_REGULAR")
    return fd, info


def _read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)):
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
        return b"".join(chunks), after
    finally:
        os.close(fd)


def _bounded_descriptor_size(fd: int, maximum: int) -> int:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_size < 0 or info.st_size > maximum:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    return info.st_size


def _bounded_artifact_size(path: Path, maximum: int) -> int:
    fd, info = _open_regular_nofollow(path)
    try:
        if info.st_size < 0 or info.st_size > maximum:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        return info.st_size
    finally:
        os.close(fd)


def _read_stable_bounded(
    path: Path, maximum: int, *, meter: list[int], max_total: int,
) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        if before.st_size < 0 or before.st_size > maximum:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        chunks: list[bytes] = []
        read_size = 0
        while read_size < before.st_size:
            remaining_total = max_total - meter[0]
            if remaining_total <= 0 and read_size < before.st_size:
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
            request_size = min(1024 * 1024, before.st_size - read_size, remaining_total)
            if request_size <= 0:
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
            chunk = os.read(fd, request_size)
            if not chunk:
                break
            read_size += len(chunk)
            meter[0] += len(chunk)
            if read_size > maximum:
                raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
            chunks.append(chunk)
        after = os.fstat(fd)
        if ((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
        return b"".join(chunks), after
    finally:
        os.close(fd)


def inspect_sealed_ordinary_v2_build_output(
    paths: object,
    *,
    expected_scope: object,
    independently_pinned_workload: object,
    source_rights_proof: object,
    now_utc: object,
    expected_build_evidence_sha256: str | None = None,
    build_release: object | None = None,
    reservation: object | None = None,
    binding_sha256: str | None = None,
    provisional_build_evidence: object | None = None,
    output_lock_held: bool = False,
) -> ObservedOrdinaryV2BuildOutput:
    """Recompute stable artifact identity and validate an unadmitted seal.

    `independently_pinned_workload` is the caller's independently constructed
    `VideoIdentity`; it is never reconstructed from the output manifest.
    """
    from persistent_local_index.video_persistence import (
        VideoIdentity, VideoRevisionPaths, _validate_seal_payload,
    )
    from persistent_local_index.storage import WriterLock
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, _reservation_identity,
    )
    from .source_authority.contracts import OrdinaryV2BuildScope, OrdinaryV2SourceRightsScope

    if (type(paths) is not VideoRevisionPaths or type(expected_scope) is not OrdinaryV2BuildScope
            or type(independently_pinned_workload) is not VideoIdentity
            or type(source_rights_proof) is not VerifiedSourceRights
            or source_rights_proof._seal is not _PROOF_SEAL
            or not isinstance(now_utc, datetime) or now_utc.tzinfo is None or now_utc.utcoffset() is None):
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    rights_scope = source_rights_proof.payload.scope
    if (type(rights_scope) is not OrdinaryV2SourceRightsScope
            or source_rights_proof.envelope_sha256 != expected_scope.source_rights_grant_sha256
            or (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
            != (expected_scope.source_id, expected_scope.source_revision, expected_scope.source_sha256)
            or "READ_FOR_INDEX" not in rights_scope.permitted_operations):
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    identity = independently_pinned_workload
    if ((identity.video_generation_id, identity.video_revision_id)
            != (expected_scope.generation_id, expected_scope.revision_id)
            or tuple(item.get("window_fingerprint") for item in identity.expected_coverage)
            != expected_scope.window_fingerprints):
        raise OrdinaryV2OutputInspectionDenied("WORKLOAD_EXPECTATION_MISMATCH")
    try:
        output_root = Path(expected_scope.output_root).resolve(strict=True)
        index_root = paths.root.parents[2].resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ROOT_UNAVAILABLE") from exc
    if (output_root != index_root or stat.S_ISLNK(root_info.st_mode)
            or not stat.S_ISDIR(root_info.st_mode)):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ALREADY_ADMITTED")

    if expected_build_evidence_sha256 is not None:
        if (type(expected_build_evidence_sha256) is not str or len(expected_build_evidence_sha256) != 64
                or any(c not in "0123456789abcdef" for c in expected_build_evidence_sha256)
                or type(build_release) is not VerifiedOrdinaryV2BuildRelease
                or build_release._seal is not _RELEASE_SEAL
                or type(reservation) is not OrdinaryV2BuildReservation
                or reservation._seal is not _RESERVATION_SEAL
                or type(binding_sha256) is not str or len(binding_sha256) != 64
                or any(c not in "0123456789abcdef" for c in binding_sha256)):
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        if (build_release.payload.scope != expected_scope
                or reservation.release_sha256 != build_release.release_sha256
                or reservation.attempt_id != expected_scope.attempt_id
                or reservation.reservation_id != _reservation_identity(build_release)):
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_AUTHORITY_EXPECTATION_MISMATCH")
    if provisional_build_evidence is not None and (
        expected_build_evidence_sha256 is None
        or type(provisional_build_evidence) is not OrdinaryV2BuildCompletionEvidence
        or provisional_build_evidence.sha256 != expected_build_evidence_sha256
    ):
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")

    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        try:
            children = {entry.name for entry in paths.root.iterdir()}
        except OSError as exc:
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_UNAVAILABLE") from exc
        expected_files = (_EXPECTED_FILES if expected_build_evidence_sha256 is None or provisional_build_evidence is not None else
                          _EXPECTED_FILES | {"ordinary-build-evidence.json"})
        if children != expected_files:
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
        if any(path.exists() for suffix in ("-wal", "-shm", "-journal")
               for path in (Path(str(paths.database) + suffix),)):
            raise OrdinaryV2OutputInspectionDenied("SQLITE_SIDECAR_REMAINS")
        staging_info = paths.staging.lstat()
        if not stat.S_ISDIR(staging_info.st_mode) or paths.staging.is_symlink() or any(paths.staging.iterdir()):
            raise OrdinaryV2OutputInspectionDenied("STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")

        payloads: dict[str, bytes] = {}
        database_fd, database_before = _open_regular_nofollow(paths.database)
        try:
            for name in ("manifest.json", "vectors.f32", "committed-mirror.json",
                         "finalization-intent.json", "seal-receipt.json"):
                payloads[name], _ = _read_stable(paths.root / name)
            os.lseek(database_fd, 0, os.SEEK_SET)
            database_bytes = bytearray()
            while chunk := os.read(database_fd, 1024 * 1024):
                database_bytes.extend(chunk)
            database_after = os.fstat(database_fd)
            if ((database_before.st_dev, database_before.st_ino, database_before.st_size, database_before.st_mtime_ns)
                    != (database_after.st_dev, database_after.st_ino, database_after.st_size, database_after.st_mtime_ns)):
                raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
            payloads["index.sqlite"] = bytes(database_bytes)
            mirror = _parse_canonical(payloads["committed-mirror.json"])
            if mirror != {
                "video_generation_id": identity.video_generation_id,
                "video_revision_id": identity.video_revision_id,
                "committed_window_count": len(identity.expected_coverage),
                "committed_vector_bytes": len(identity.expected_coverage) * identity.space["dimension"] * 4,
            }:
                raise OrdinaryV2OutputInspectionDenied("COMMITTED_MIRROR_MISMATCH")
            seal_record = _parse_canonical(payloads["seal-receipt.json"])
            _validate_seal_payload(
                paths, identity, seal_record, manifest_payload=payloads["manifest.json"],
                seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
                vector_payload=payloads["vectors.f32"], database_fd=database_fd,
            )
            if expected_build_evidence_sha256 is not None:
                if provisional_build_evidence is not None:
                    evidence = provisional_build_evidence
                else:
                    evidence_raw, _ = _read_stable(paths.root / "ordinary-build-evidence.json")
                    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(_parse_canonical(evidence_raw))
                evidence_record = dict(evidence.to_mapping())
                _reconcile_build_execution_accounting(evidence_record, expected_scope)
                reservation_path = Path(reservation.record_path)
                reservation_raw, _ = _read_stable(reservation_path)
                claim_path = reservation_path.with_name(reservation.reservation_id + ".constructor-claim.json")
                claim_raw, _ = _read_stable(claim_path)
                reservation_record = _parse_canonical(reservation_raw)
                claim_record = _parse_canonical(claim_raw)
                expected_reservation_record = {
                    "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
                    "reservation_id": reservation.reservation_id,
                    "signed_reservation_id": expected_scope.reservation_id,
                    "release_sha256": build_release.release_sha256,
                    "trust_config_sha256": build_release.trust_config_sha256,
                    "status_sha256": build_release.status_sha256,
                    "attempt_id": expected_scope.attempt_id, "issuer_ref": build_release.payload.issuer_ref,
                    "grant_id": build_release.payload.grant_id, "reserved_at": reservation.reserved_at,
                    "test_only": build_release.test_only,
                }
                expected_claim_record = {
                    "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1",
                    "purpose": "ORDINARY_V2_BUILD", "reservation_id": reservation.reservation_id,
                    "release_sha256": build_release.release_sha256, "attempt_id": expected_scope.attempt_id,
                    "binding_sha256": binding_sha256, "claimed_at": claim_record.get("claimed_at"),
                    "test_only": build_release.test_only,
                }
                if (evidence.sha256 != expected_build_evidence_sha256
                        or evidence_record["classification"] != ("TEST_ONLY_NONQUALIFYING" if build_release.test_only else "OPERATIONAL")
                        or evidence_record["terminal_disposition"] != "SUCCEEDED"
                        or evidence_record["release_sha256"] != build_release.release_sha256
                        or evidence_record["source_rights_sha256"] != source_rights_proof.envelope_sha256
                        or evidence_record["source_rights_trust_config_sha256"] != source_rights_proof.trust_config_sha256
                        or evidence_record["source_rights_trust_status_sha256"] != source_rights_proof.status_sha256
                        or (evidence_record["source_id"], evidence_record["source_revision"])
                        != (expected_scope.source_id, expected_scope.source_revision)
                        or evidence_record["build_trust_config_sha256"] != build_release.trust_config_sha256
                        or evidence_record["build_trust_status_sha256"] != build_release.status_sha256
                        or evidence_record["attempt_id"] != expected_scope.attempt_id
                        or evidence_record["derived_reservation_id"] != reservation.reservation_id
                        or evidence_record["signed_reservation_id"] != expected_scope.reservation_id
                        or evidence_record["reservation_record_sha256"] != hashlib.sha256(reservation_raw).hexdigest()
                        or evidence_record["reservation_record_sha256"] != reservation.record_sha256
                        or evidence_record["constructor_claim_sha256"] != hashlib.sha256(claim_raw).hexdigest()
                        or evidence_record["precall_binding_sha256"] != binding_sha256
                        or evidence_record["workload_sha256"] != expected_scope.workload_sha256
                        or tuple(evidence_record["window_fingerprints"]) != expected_scope.window_fingerprints
                        or tuple(evidence_record["prepared_frame_ids"]) != expected_scope.prepared_frame_ids
                        or evidence_record["pts_timebase_evidence_sha256"] != expected_scope.pts_timebase_evidence_sha256
                        or (evidence_record["application_commit"], evidence_record["application_tree"])
                        != (expected_scope.application_commit, expected_scope.application_tree)
                        or evidence_record["implementation_digests"] != dict(expected_scope.implementation_digests)
                        or (evidence_record["model_revision"], evidence_record["model_inventory_sha256"],
                            evidence_record["weights_sha256"], evidence_record["processor_digest"],
                            evidence_record["runtime_lock_sha256"], evidence_record["package_set_sha256"],
                            evidence_record["effective_modality_config_sha256"],
                            evidence_record["point_profile_fingerprint"], evidence_record["video_profile_fingerprint"])
                        != (expected_scope.model_revision, expected_scope.model_inventory_sha256,
                            expected_scope.weights_sha256, expected_scope.processor_digest,
                            expected_scope.runtime_lock_sha256, expected_scope.package_set_sha256,
                            expected_scope.effective_modality_config_sha256,
                            expected_scope.point_profile_fingerprint, expected_scope.video_profile_fingerprint)
                        or evidence_record["resource_ceilings"] != {name: getattr(expected_scope, name)
                            for name in ("max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
                                         "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes")}
                        or (evidence_record["generation_id"], evidence_record["revision_id"])
                        != (identity.video_generation_id, identity.video_revision_id)
                        or evidence_record["output_root"] != expected_scope.output_root
                        or evidence_record["output_inventory_sha256"] != hashlib.sha256(
                            canonical_bytes({
                                "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
                                "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
                                "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
                                "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
                            })
                        ).hexdigest()
                        or evidence_record["seal_raw_sha256"] != hashlib.sha256(payloads["seal-receipt.json"]).hexdigest()
                        or reservation_record != expected_reservation_record
                        or claim_record != expected_claim_record):
                    raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")
        except OrdinaryV2OutputInspectionDenied:
            raise
        except Exception as exc:
            raise OrdinaryV2OutputInspectionDenied("SEALED_OUTPUT_VALIDATION_FAILED") from exc
        finally:
            os.close(database_fd)

    artifact_inventory = {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }
    seal_domain_sha = hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + payloads["seal-receipt.json"]).hexdigest()
    return ObservedOrdinaryV2BuildOutput(
        identity.video_generation_id, identity.video_revision_id,
        expected_scope.attempt_id, expected_scope.reservation_id, expected_scope.workload_sha256,
        artifact_inventory, hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest(),
        seal_domain_sha, identity.immutable_manifest_sha256,
        str(_parse_canonical(payloads["seal-receipt.json"])["logical_records_sha256"]),
        "COMPLETE", source_rights_proof.test_only,
        provenance_disposition=("RECONCILED" if expected_build_evidence_sha256 is not None
                                else "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"),
        _seal=_OBSERVATION_SEAL,
    )


__all__ = [
    "OrdinaryV2OutputInspectionDenied", "ObservedOrdinaryV2BuildOutput",
    "inspect_sealed_ordinary_v2_build_output",
]
