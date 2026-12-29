"""Read-only structural inspection of one sealed, unadmitted ordinary V2 revision.

Inspection proves byte and persistence consistency only. It cannot sign output
attestation, publish admission, load a model, or assert semantic quality.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes


_OBSERVATION_SEAL = object()
_PERSONAL_LOCAL_OBSERVATION_SEAL = object()
_EXPECTED_FILES = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json", "staging",
})
_CORE_ARTIFACT_FILES = (
    "manifest.json", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json",
)
_CEILING_FIELDS = (
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_OBSERVATION_CEILING_PAIRS = (
    ("rss_bytes", "max_rss_bytes"),
    ("mps_driver_bytes", "max_mps_driver_bytes"),
    ("temp_bytes", "max_temp_bytes"),
)
_MODEL_SCOPE_FIELDS = (
    "model_revision", "model_inventory_sha256", "weights_sha256",
    "processor_digest", "runtime_lock_sha256", "package_set_sha256",
    "effective_modality_config_sha256", "point_profile_fingerprint",
    "video_profile_fingerprint",
)
_HEX_CHARS = frozenset("0123456789abcdef")
_SEAL_RECEIPT_DOMAIN_PREFIX = b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00"


class OrdinaryV2OutputInspectionDenied(ValueError):
    """The sealed output could not be reconciled to independent expectations."""


def _parse_canonical(raw: bytes) -> object:
    value = json.loads(raw.decode("utf-8", "strict"))
    if canonical_bytes(value) != raw:
        raise ValueError("noncanonical JSON")
    return value


def _is_hex64(value: object) -> bool:
    if type(value) is not str or len(value) != 64:
        return False
    return all(ch in _HEX_CHARS for ch in value)


def _is_aware_datetime(value: object) -> bool:
    return isinstance(value, datetime) and value.tzinfo is not None and value.utcoffset() is not None


def _expected_resource_ceilings(expected_scope: object) -> dict[str, object]:
    return {name: getattr(expected_scope, name) for name in _CEILING_FIELDS}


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
        if not _is_aware_datetime(finished):
            raise ValueError("timezone required")
        expires = finished.astimezone(timezone.utc) + timedelta(days=retention_policy["expires_after_days"])
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID") from exc
    now = now_utc or datetime.now(timezone.utc)
    if not _is_aware_datetime(now):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_CLOCK_INVALID")
    if now.astimezone(timezone.utc) >= expires:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_EXPIRED")


def _verify_operational_resource_observations(
    observations: Mapping[str, object], ceilings: Mapping[str, object],
) -> None:
    for name, ceiling_name in _OBSERVATION_CEILING_PAIRS:
        value = observations[name]
        if type(value) is not int:
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
        if value < 0 or value > ceilings[ceiling_name]:
            raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")


def _reconcile_build_execution_accounting(record: Mapping[str, object], expected_scope: object) -> None:
    """Reconcile successful BUILD counts and sampled resource observations to signed ceilings."""
    ceilings = _expected_resource_ceilings(expected_scope)
    observations = record.get("resource_observations")
    expected_counts = ("SUCCEEDED", len(expected_scope.window_fingerprints), 1, ceilings)
    actual_counts = (
        record.get("terminal_disposition"),
        record.get("encoded_input_count"),
        record.get("constructor_count"),
        record.get("resource_ceilings"),
    )
    if actual_counts != expected_counts:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    if not isinstance(observations, dict) or set(observations) != {"rss_bytes", "mps_driver_bytes", "temp_bytes"}:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    if record.get("classification") == "OPERATIONAL":
        _verify_operational_resource_observations(observations, ceilings)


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
        if self._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL or self._payload_sha256 != expected:
            raise TypeError("Personal Local output observations are inspector-issued")
        object.__setattr__(self, "artifact_inventory", MappingProxyType(dict(self.artifact_inventory)))


def _serialize_prepared_windows(
    fingerprints: tuple[str, ...],
    prepared_windows: Sequence[Any],
) -> list[dict[str, Any]]:
    return [{
        "window_fingerprint": fingerprint,
        "frames": [{
            "frame_id": frame.frame_id, "pts": frame.pts,
            "decoded_input_sha256": frame.decoded_input_sha256,
        } for frame in window.frames],
    } for fingerprint, window in zip(fingerprints, prepared_windows, strict=True)]


def personal_local_prepared_input_commitments(identity: object, prepared_windows: object) -> tuple[str, str, str]:
    """Recompute preview input, ordered-coverage and source-native temporal digests."""
    from persistent_local_index.video_persistence import VideoIdentity, canonical_json_bytes
    from .eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

    if type(identity) is not VideoIdentity or type(prepared_windows) not in (tuple, list):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    if not prepared_windows or any(type(window) is not OrderedVideoWindow for window in prepared_windows):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    expected = identity.expected_coverage
    fingerprints = tuple(ordered_video_window_fingerprint(window) for window in prepared_windows)
    if fingerprints != tuple(item["window_fingerprint"] for item in expected):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ORDERED_COVERAGE_MISMATCH")
    prepared = _serialize_prepared_windows(fingerprints, prepared_windows)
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
    actual_pins = (
        preview.source_identity, preview.source_revision_id, preview.source_sha256,
        preview.prepared_input_sha256, preview.ordered_coverage_sha256, preview.temporal_binding_sha256,
    )
    expected_pins = (
        inventory_entry["occurrence_id"], inventory_entry["source_revision_id"],
        inventory_entry["source_sha256"], prepared_sha, coverage_sha, temporal_sha,
    )
    if actual_pins != expected_pins:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")


@dataclass(frozen=True)
class _PersonalLocalAuthorityBundle:
    startup: Any
    preview: Any
    consent: Any
    attempt_id: str
    expected_startup_sha256: str
    expected_preview_sha256: str
    expected_consent_sha256: str
    expected_attempt_sha256: str


def _require_safe_empty_staging(staging_path: Path, error_code: str) -> None:
    staging_info = staging_path.lstat()
    if not stat.S_ISDIR(staging_info.st_mode) or staging_path.is_symlink():
        raise OrdinaryV2OutputInspectionDenied(error_code)
    if any(staging_path.iterdir()):
        raise OrdinaryV2OutputInspectionDenied(error_code)


def _compute_personal_local_inventory(payloads: Mapping[str, bytes]) -> tuple[dict[str, str], str]:
    from persistent_local_index.video_persistence import canonical_json_bytes
    inventory = {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "committed_mirror": hashlib.sha256(payloads["committed-mirror.json"]).hexdigest(),
        "finalization_intent": hashlib.sha256(payloads["finalization-intent.json"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }
    return inventory, hashlib.sha256(canonical_json_bytes(inventory)).hexdigest()


def _build_observed_personal_local_output(values: Mapping[str, Any]) -> ObservedPersonalLocalOutput:
    from persistent_local_index.video_persistence import canonical_json_bytes
    payload_sha = hashlib.sha256(canonical_json_bytes(dict(values))).hexdigest()
    return ObservedPersonalLocalOutput(
        **values, _payload_sha256=payload_sha, _seal=_PERSONAL_LOCAL_OBSERVATION_SEAL,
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


def _verify_personal_local_reservation_files(attempt_fd: int, auth: _PersonalLocalAuthorityBundle) -> None:
    from .personal_local_video import (
        PersonalLocalAttemptRecord, _object_without_duplicate_keys, _read_regular_file_at,
    )
    reservation_raw = _read_regular_file_at(attempt_fd, "reservation.json")
    reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
        reservation_raw, expected_sha256=auth.expected_attempt_sha256,
    )
    claim_raw = _read_regular_file_at(attempt_fd, "constructor-claim.json")
    claim = json.loads(claim_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
    expected_claim = {
        "schema_id": "vip.personal-local.constructor-claim.v1",
        "attempt_id": auth.attempt_id,
        "reservation_sha256": auth.expected_attempt_sha256,
    }
    expected_binding = (
        auth.attempt_id, auth.preview.sha256, auth.consent.sha256,
        f"{auth.startup.attempt_namespace}/{auth.attempt_id}",
    )
    actual_binding = (
        reservation.attempt_id, reservation.preview_sha256,
        reservation.consent_sha256, reservation.output_namespace,
    )
    if actual_binding != expected_binding or claim != expected_claim or canonical_bytes(claim) != claim_raw:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RESERVATION_BINDING_MISMATCH")


def _validate_personal_local_authority(auth: _PersonalLocalAuthorityBundle) -> Path:
    from .personal_local_video import (
        PersonalLocalConsentRecord, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        _attempt_directory, _open_personal_local_directory, get_personal_local_attempt_state,
        require_personal_local_startup_matches_preview,
    )
    if type(auth.startup) is not PersonalLocalStartupConfig or type(auth.preview) is not PersonalLocalWorkloadPreview:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    if type(auth.consent) is not PersonalLocalConsentRecord:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    try:
        auth.startup.validate_independently(expected_sha256=auth.expected_startup_sha256)
        auth.preview.validate_independently(expected_sha256=auth.expected_preview_sha256)
        auth.consent.validate_independently(expected_sha256=auth.expected_consent_sha256)
        require_personal_local_startup_matches_preview(
            auth.startup, auth.preview, expected_startup_sha256=auth.expected_startup_sha256,
            expected_preview_sha256=auth.expected_preview_sha256,
        )
        auth.consent.require_preview(auth.preview)
        state = get_personal_local_attempt_state(
            startup=auth.startup, attempt_id=auth.attempt_id,
            expected_startup_sha256=auth.expected_startup_sha256,
            expected_attempt_sha256=auth.expected_attempt_sha256,
        )
        if state != "RESERVED":
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_NOT_BUILDABLE")
        attempt_root = _attempt_directory(auth.startup, auth.attempt_id)
        attempt_fd = _open_personal_local_directory(attempt_root, create=False)
        try:
            _verify_personal_local_reservation_files(attempt_fd, auth)
        finally:
            os.close(attempt_fd)
        return attempt_root
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, TypeError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RESERVATION_UNVERIFIED") from exc


def _verify_personal_local_attempt_namespace(attempt_root: Path, paths: Any) -> None:
    from .personal_local_video import _open_personal_local_directory
    try:
        resolved_attempt = attempt_root.resolve(strict=True)
        resolved_output = paths.root.resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_ROOT_UNAVAILABLE") from exc
    if stat.S_ISLNK(root_info.st_mode) or not stat.S_ISDIR(root_info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    if resolved_output == resolved_attempt or not resolved_output.is_relative_to(resolved_attempt):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    safe_output_fd = _open_personal_local_directory(paths.root, create=False)
    os.close(safe_output_fd)


def _verify_personal_local_finalization_files(payloads: Mapping[str, bytes], identity: Any) -> Mapping[str, Any]:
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
    expected_mirror = {
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": seal.get("committed_window_count"),
        "committed_vector_bytes": seal.get("committed_vector_bytes"),
    }
    if intent != expected_intent or mirror != expected_mirror:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_FINALIZATION_MISMATCH")
    return seal


def _inspect_locked_personal_local_artifacts(
    paths: Any, identity: Any, preview: Any, attempt_id: str,
) -> ObservedPersonalLocalOutput:
    from persistent_local_index.video_persistence import _validate_seal_payload
    if {entry.name for entry in paths.root.iterdir()} != _EXPECTED_FILES:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_MUST_REMAIN_UNADMITTED")
    payloads = {
        name: _read_stable(paths.root / name)[0]
        for name in ("manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
                     "finalization-intent.json", "seal-receipt.json")
    }
    seal = _verify_personal_local_finalization_files(payloads, identity)
    _require_safe_empty_staging(paths.staging, "STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")
    database_fd, _ = _open_regular_nofollow(paths.database)
    try:
        _validate_seal_payload(
            paths, identity, seal, manifest_payload=payloads["manifest.json"],
            seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
            vector_payload=payloads["vectors.f32"], database_fd=database_fd,
        )
    finally:
        os.close(database_fd)
    inventory, inventory_sha = _compute_personal_local_inventory(payloads)
    count = seal.get("committed_window_count")
    if type(count) is not int or count != len(identity.expected_coverage):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
    return _build_observed_personal_local_output({
        "attempt_id": attempt_id,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "source_identity": identity.declared_inventory[0]["occurrence_id"],
        "source_revision_id": identity.declared_inventory[0]["source_revision_id"],
        "source_sha256": identity.declared_inventory[0]["source_sha256"],
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "artifact_inventory": inventory,
        "artifact_inventory_sha256": inventory_sha,
        "seal_sha256": hashlib.sha256(_SEAL_RECEIPT_DOMAIN_PREFIX + payloads["seal-receipt.json"]).hexdigest(),
        "temporal_binding_sha256": preview.temporal_binding_sha256,
        "persisted_window_count": count,
    })


def _validate_personal_local_paths_and_profile(paths: object, independently_pinned_identity: object) -> Any:
    from persistent_local_index.video_persistence import VideoIdentity, VideoRevisionPaths

    if type(paths) is not VideoRevisionPaths or type(independently_pinned_identity) is not VideoIdentity:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    identity = independently_pinned_identity
    if identity.generation.get("qualification_mode") != "PERSONAL_LOCAL":
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PROFILE_REQUIRED")
    if (paths.root.parent.name, paths.root.name) != (identity.video_generation_id, identity.video_revision_id):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_IDENTITY_MISMATCH")
    return identity


def inspect_sealed_personal_local_output(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str, output_lock_held: bool = False,
) -> ObservedPersonalLocalOutput:
    """Reopen an unadmitted Personal Local revision and verify its closed artifact set."""
    from persistent_local_index.storage import WriterLock

    identity = _validate_personal_local_paths_and_profile(paths, independently_pinned_identity)
    auth = _PersonalLocalAuthorityBundle(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        expected_startup_sha256=expected_startup_sha256, expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256, expected_attempt_sha256=expected_attempt_sha256,
    )
    attempt_root = _validate_personal_local_authority(auth)
    if type(attempt_id) is not str or not attempt_id:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_WORKLOAD_EXPECTATION_INVALID")
    if preview.workload_manifest_sha256 != startup.workload_manifest_sha256:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_SOURCE_OR_WORKLOAD_MISMATCH")
    require_personal_local_preview_identity(preview, identity, prepared_windows)
    _verify_personal_local_attempt_namespace(attempt_root, paths)
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        try:
            return _inspect_locked_personal_local_artifacts(paths, identity, preview, attempt_id)
        except OrdinaryV2OutputInspectionDenied:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_INVALID") from exc


def _read_fresh_personal_local_inventory(paths: Any) -> dict[str, str]:
    inventory_paths = (
        ("manifest", paths.manifest), ("database", paths.database),
        ("vectors", paths.vectors), ("committed_mirror", paths.committed_mirror),
        ("finalization_intent", paths.finalization_intent), ("seal", paths.seal_receipt),
    )
    return {name: hashlib.sha256(_read_stable(path)[0]).hexdigest() for name, path in inventory_paths}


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
        database_fd, _ = _open_regular_nofollow(paths.database)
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


@dataclass(frozen=True)
class _PersistentReadRequest:
    paths: Any
    generation_id: str
    revision_id: str
    completion_raw: bytes
    expected_completion_sha256: str
    expected_artifact_inventory_sha256: str
    startup_raw: bytes
    expected_startup_sha256: str
    attempt_id: str
    expected_reservation_sha256: str
    aggregate_read_bounds: Any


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
    database_fd, database_before = _open_regular_nofollow(paths.database)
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
    from persistent_local_index.storage import WriterLock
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
        with WriterLock.existing_shared(paths.lock):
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
                "generation_id": generation_id, "revision_id": revision_id,
                "artifact_inventory": inventory, "artifact_inventory_sha256": inventory_sha,
                "seal_sha256": hashlib.sha256(_SEAL_RECEIPT_DOMAIN_PREFIX + payloads["seal-receipt.json"]).hexdigest(),
                "temporal_binding_sha256": temporal_sha,
                "persisted_window_count": len(records),
            })
            return snapshot, observed
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTENT_SEARCH_OUTPUT_INVALID") from exc


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _verify_stable_path_read(
    path: Path, before: os.stat_result, after: os.stat_result, *, max_nlink: int = 1,
) -> None:
    if not (1 <= before.st_nlink <= max_nlink) or _stat_identity(before) != _stat_identity(after):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    try:
        current = os.lstat(path)
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ") from exc
    if stat.S_ISLNK(current.st_mode) or not stat.S_ISREG(current.st_mode):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    if (current.st_nlink, current.st_dev, current.st_ino) != (before.st_nlink, before.st_dev, before.st_ino):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")


def _open_regular_nofollow_nlink(path: Path, *, max_nlink: int) -> tuple[int, os.stat_result]:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_UNAVAILABLE_OR_UNSAFE") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not (1 <= info.st_nlink <= max_nlink):
            raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_NOT_REGULAR")
    except BaseException:
        os.close(fd)
        raise
    return fd, info


def _open_regular_nofollow(path: Path) -> tuple[int, os.stat_result]:
    return _open_regular_nofollow_nlink(path, max_nlink=1)


def _read_fd_stable(
    fd: int, path: Path, before: os.stat_result, *, max_nlink: int = 1,
) -> tuple[bytes, os.stat_result]:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 1024 * 1024)
        if not chunk:
            break
        chunks.append(chunk)
    after = os.fstat(fd)
    _verify_stable_path_read(path, before, after, max_nlink=max_nlink)
    return b"".join(chunks), after


def _read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        return _read_fd_stable(fd, path, before)
    finally:
        os.close(fd)


def _read_published_evidence_stable(path: Path, *, max_nlink: int) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path) if max_nlink == 1 else _open_regular_nofollow_nlink(
        path, max_nlink=max_nlink,
    )
    try:
        return _read_fd_stable(fd, path, before, max_nlink=max_nlink)
    finally:
        os.close(fd)


def _bounded_descriptor_size(fd: int, maximum: int) -> int:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    if info.st_size < 0 or info.st_size > maximum:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    if info.st_nlink != 1:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_FILE_CHANGED_DURING_READ")
    return info.st_size


def _bounded_artifact_size(path: Path, maximum: int) -> int:
    fd, info = _open_regular_nofollow(path)
    try:
        if info.st_size < 0 or info.st_size > maximum:
            raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        return info.st_size
    finally:
        os.close(fd)


def _read_fd_stable_bounded(
    fd: int, path: Path, before: os.stat_result, budget: tuple[int, int, list[int]],
) -> tuple[bytes, os.stat_result]:
    maximum, max_total, meter = budget
    if before.st_size < 0 or before.st_size > maximum:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    read_size = 0
    while read_size < before.st_size:
        request_size = min(1024 * 1024, before.st_size - read_size, max_total - meter[0])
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
    _verify_stable_path_read(path, before, after)
    return b"".join(chunks), after


def _read_stable_bounded(
    path: Path, maximum: int, *, meter: list[int], max_total: int,
) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        return _read_fd_stable_bounded(fd, path, before, (maximum, max_total, meter))
    finally:
        os.close(fd)


@dataclass(frozen=True)
class _OrdinaryBuildEvidenceExpectations:
    expected_build_evidence_sha256: str | None
    build_release: Any
    reservation: Any
    binding_sha256: str | None
    provisional_build_evidence: Any
    output_lock_held: bool


def _validate_ordinary_build_core_inputs(
    paths: object, expected_scope: object, independently_pinned_workload: object,
) -> None:
    from persistent_local_index.video_persistence import VideoIdentity, VideoRevisionPaths
    from .source_authority.contracts import OrdinaryV2BuildScope
    if type(paths) is not VideoRevisionPaths or type(expected_scope) is not OrdinaryV2BuildScope:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    if type(independently_pinned_workload) is not VideoIdentity:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")


def _validate_ordinary_build_rights_and_clock(
    expected_scope: Any, source_rights_proof: object, now_utc: object,
) -> None:
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .source_authority.contracts import OrdinaryV2SourceRightsScope
    if type(source_rights_proof) is not VerifiedSourceRights or source_rights_proof._seal is not _PROOF_SEAL:
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    if not _is_aware_datetime(now_utc):
        raise OrdinaryV2OutputInspectionDenied("INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    rights_scope = source_rights_proof.payload.scope
    if type(rights_scope) is not OrdinaryV2SourceRightsScope:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    if source_rights_proof.envelope_sha256 != expected_scope.source_rights_grant_sha256:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    actual_source = (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
    expected_source = (expected_scope.source_id, expected_scope.source_revision, expected_scope.source_sha256)
    if actual_source != expected_source or "READ_FOR_INDEX" not in rights_scope.permitted_operations:
        raise OrdinaryV2OutputInspectionDenied("SOURCE_RIGHTS_EXPECTATION_MISMATCH")


def _validate_ordinary_build_workload_and_root(
    paths: Any, expected_scope: Any, identity: Any,
) -> None:
    actual_ids = (identity.video_generation_id, identity.video_revision_id)
    expected_ids = (expected_scope.generation_id, expected_scope.revision_id)
    actual_fps = tuple(item.get("window_fingerprint") for item in identity.expected_coverage)
    if actual_ids != expected_ids or actual_fps != expected_scope.window_fingerprints:
        raise OrdinaryV2OutputInspectionDenied("WORKLOAD_EXPECTATION_MISMATCH")
    try:
        output_root = Path(expected_scope.output_root).resolve(strict=True)
        index_root = paths.root.parents[2].resolve(strict=True)
        root_info = paths.root.lstat()
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ROOT_UNAVAILABLE") from exc
    if output_root != index_root or stat.S_ISLNK(root_info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    if not stat.S_ISDIR(root_info.st_mode):
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    if paths.admission_receipt.exists() or paths.admission_receipt.is_symlink():
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ALREADY_ADMITTED")


def _validate_build_release_and_reservation_expectations(
    expected_scope: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, _reservation_identity,
    )
    if not _is_hex64(ev.expected_build_evidence_sha256) or not _is_hex64(ev.binding_sha256):
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    if type(ev.build_release) is not VerifiedOrdinaryV2BuildRelease or ev.build_release._seal is not _RELEASE_SEAL:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    if type(ev.reservation) is not OrdinaryV2BuildReservation or ev.reservation._seal is not _RESERVATION_SEAL:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
    actual_auth = (
        ev.build_release.payload.scope, ev.reservation.release_sha256,
        ev.reservation.attempt_id, ev.reservation.reservation_id,
    )
    expected_auth = (
        expected_scope, ev.build_release.release_sha256,
        expected_scope.attempt_id, _reservation_identity(ev.build_release),
    )
    if actual_auth != expected_auth:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_AUTHORITY_EXPECTATION_MISMATCH")


def _validate_provisional_build_evidence(ev: _OrdinaryBuildEvidenceExpectations) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    if ev.expected_build_evidence_sha256 is None:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")
    if type(ev.provisional_build_evidence) is not OrdinaryV2BuildCompletionEvidence:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")
    if ev.provisional_build_evidence.sha256 != ev.expected_build_evidence_sha256:
        raise OrdinaryV2OutputInspectionDenied("PROVISIONAL_BUILD_EVIDENCE_INVALID")


def _validate_ordinary_build_evidence_expectations(
    expected_scope: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    if ev.expected_build_evidence_sha256 is not None:
        _validate_build_release_and_reservation_expectations(expected_scope, ev)
    if ev.provisional_build_evidence is not None:
        _validate_provisional_build_evidence(ev)


def _check_locked_ordinary_build_directory(paths: Any, ev: _OrdinaryBuildEvidenceExpectations) -> None:
    try:
        children = {entry.name for entry in paths.root.iterdir()}
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_UNAVAILABLE") from exc
    if ev.expected_build_evidence_sha256 is None or ev.provisional_build_evidence is not None:
        expected_files = _EXPECTED_FILES
    else:
        expected_files = _EXPECTED_FILES | {"ordinary-build-evidence.json"}
    if children != expected_files:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_NOT_CLOSED")
    if any(Path(str(paths.database) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise OrdinaryV2OutputInspectionDenied("SQLITE_SIDECAR_REMAINS")
    _require_safe_empty_staging(paths.staging, "STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")


def _compute_ordinary_artifact_inventory(payloads: Mapping[str, bytes]) -> dict[str, str]:
    return {
        "manifest": hashlib.sha256(payloads["manifest.json"]).hexdigest(),
        "database": hashlib.sha256(payloads["index.sqlite"]).hexdigest(),
        "vectors": hashlib.sha256(payloads["vectors.f32"]).hexdigest(),
        "seal": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }


def _reconcile_evidence_authority_fields(
    evidence_record: Mapping[str, Any], expected_scope: Any,
    source_rights_proof: Any, ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    expected_class = "TEST_ONLY_NONQUALIFYING" if ev.build_release.test_only else "OPERATIONAL"
    actual = (
        evidence_record["classification"], evidence_record["terminal_disposition"],
        evidence_record["release_sha256"], evidence_record["source_rights_sha256"],
        evidence_record["source_rights_trust_config_sha256"],
        evidence_record["source_rights_trust_status_sha256"],
        evidence_record["source_id"], evidence_record["source_revision"],
        evidence_record["build_trust_config_sha256"], evidence_record["build_trust_status_sha256"],
        evidence_record["attempt_id"], evidence_record["derived_reservation_id"],
        evidence_record["signed_reservation_id"], evidence_record["precall_binding_sha256"],
    )
    expected = (
        expected_class, "SUCCEEDED",
        ev.build_release.release_sha256, source_rights_proof.envelope_sha256,
        source_rights_proof.trust_config_sha256, source_rights_proof.status_sha256,
        expected_scope.source_id, expected_scope.source_revision,
        ev.build_release.trust_config_sha256, ev.build_release.status_sha256,
        expected_scope.attempt_id, ev.reservation.reservation_id,
        expected_scope.reservation_id, ev.binding_sha256,
    )
    if actual != expected:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _reconcile_evidence_workload_and_model(
    evidence_record: Mapping[str, Any], expected_scope: Any,
) -> None:
    actual_workload = (
        evidence_record["workload_sha256"], tuple(evidence_record["window_fingerprints"]),
        tuple(evidence_record["prepared_frame_ids"]), evidence_record["pts_timebase_evidence_sha256"],
        evidence_record["application_commit"], evidence_record["application_tree"],
        evidence_record["implementation_digests"],
    )
    expected_workload = (
        expected_scope.workload_sha256, expected_scope.window_fingerprints,
        expected_scope.prepared_frame_ids, expected_scope.pts_timebase_evidence_sha256,
        expected_scope.application_commit, expected_scope.application_tree,
        dict(expected_scope.implementation_digests),
    )
    if actual_workload != expected_workload:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")
    actual_model = tuple(evidence_record[name] for name in _MODEL_SCOPE_FIELDS)
    expected_model = tuple(getattr(expected_scope, name) for name in _MODEL_SCOPE_FIELDS)
    if actual_model != expected_model or evidence_record["resource_ceilings"] != _expected_resource_ceilings(expected_scope):
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _reconcile_evidence_reservation_and_claims(
    evidence_record: Mapping[str, Any], expected_scope: Any,
    ev: _OrdinaryBuildEvidenceExpectations,
) -> None:
    reservation_path = Path(ev.reservation.record_path)
    reservation_raw, _ = _read_stable(reservation_path)
    claim_path = reservation_path.with_name(ev.reservation.reservation_id + ".constructor-claim.json")
    claim_raw, _ = _read_stable(claim_path)
    reservation_record = _parse_canonical(reservation_raw)
    claim_record = _parse_canonical(claim_raw)
    expected_reservation_record = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": ev.reservation.reservation_id,
        "signed_reservation_id": expected_scope.reservation_id,
        "release_sha256": ev.build_release.release_sha256,
        "trust_config_sha256": ev.build_release.trust_config_sha256,
        "status_sha256": ev.build_release.status_sha256,
        "attempt_id": expected_scope.attempt_id, "issuer_ref": ev.build_release.payload.issuer_ref,
        "grant_id": ev.build_release.payload.grant_id, "reserved_at": ev.reservation.reserved_at,
        "test_only": ev.build_release.test_only,
    }
    expected_claim_record = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1",
        "purpose": "ORDINARY_V2_BUILD", "reservation_id": ev.reservation.reservation_id,
        "release_sha256": ev.build_release.release_sha256, "attempt_id": expected_scope.attempt_id,
        "binding_sha256": ev.binding_sha256, "claimed_at": claim_record.get("claimed_at"),
        "test_only": ev.build_release.test_only,
    }
    actual_hashes = (
        evidence_record["reservation_record_sha256"],
        evidence_record["reservation_record_sha256"],
        evidence_record["constructor_claim_sha256"],
    )
    expected_hashes = (
        hashlib.sha256(reservation_raw).hexdigest(),
        ev.reservation.record_sha256,
        hashlib.sha256(claim_raw).hexdigest(),
    )
    if actual_hashes != expected_hashes or reservation_record != expected_reservation_record or claim_record != expected_claim_record:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


@dataclass(frozen=True)
class _OrdinaryInspectionContext:
    paths: Any
    expected_scope: Any
    identity: Any
    source_rights_proof: Any
    ev: _OrdinaryBuildEvidenceExpectations


def _reconcile_published_or_provisional_evidence(
    ctx: _OrdinaryInspectionContext,
    payloads: Mapping[str, bytes],
) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    ev = ctx.ev
    if ev.provisional_build_evidence is not None:
        evidence = ev.provisional_build_evidence
    else:
        # Two-phase parent build publication holds the output lock while
        # staging-linking `ordinary-build-evidence.json` (st_nlink == 2)
        # before final authority checks unlink the pending staging link.
        evidence_raw, _ = _read_published_evidence_stable(
            ctx.paths.root / "ordinary-build-evidence.json",
            max_nlink=2 if ev.output_lock_held else 1,
        )
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(_parse_canonical(evidence_raw))
    evidence_record = dict(evidence.to_mapping())
    _reconcile_build_execution_accounting(evidence_record, ctx.expected_scope)
    if evidence.sha256 != ev.expected_build_evidence_sha256:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")
    _reconcile_evidence_authority_fields(evidence_record, ctx.expected_scope, ctx.source_rights_proof, ev)
    _reconcile_evidence_workload_and_model(evidence_record, ctx.expected_scope)
    _reconcile_evidence_reservation_and_claims(evidence_record, ctx.expected_scope, ev)
    inventory_sha = hashlib.sha256(canonical_bytes(_compute_ordinary_artifact_inventory(payloads))).hexdigest()
    actual_output = (
        evidence_record["generation_id"], evidence_record["revision_id"],
        evidence_record["output_root"], evidence_record["output_inventory_sha256"],
        evidence_record["seal_raw_sha256"],
    )
    expected_output = (
        ctx.identity.video_generation_id, ctx.identity.video_revision_id,
        ctx.expected_scope.output_root, inventory_sha,
        hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    )
    if actual_output != expected_output:
        raise OrdinaryV2OutputInspectionDenied("BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _read_and_validate_ordinary_payloads(ctx: _OrdinaryInspectionContext) -> dict[str, bytes]:
    from persistent_local_index.video_persistence import _validate_seal_payload
    paths, identity = ctx.paths, ctx.identity
    payloads: dict[str, bytes] = {}
    database_fd, database_before = _open_regular_nofollow(paths.database)
    try:
        for name in _CORE_ARTIFACT_FILES:
            payloads[name], _ = _read_stable(paths.root / name)
        payloads["index.sqlite"], _ = _read_fd_stable(database_fd, paths.database, database_before)
        mirror = _parse_canonical(payloads["committed-mirror.json"])
        expected_mirror = {
            "video_generation_id": identity.video_generation_id,
            "video_revision_id": identity.video_revision_id,
            "committed_window_count": len(identity.expected_coverage),
            "committed_vector_bytes": len(identity.expected_coverage) * identity.space["dimension"] * 4,
        }
        if mirror != expected_mirror:
            raise OrdinaryV2OutputInspectionDenied("COMMITTED_MIRROR_MISMATCH")
        seal_record = _parse_canonical(payloads["seal-receipt.json"])
        _validate_seal_payload(
            paths, identity, seal_record, manifest_payload=payloads["manifest.json"],
            seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
            vector_payload=payloads["vectors.f32"], database_fd=database_fd,
        )
        if ctx.ev.expected_build_evidence_sha256 is not None:
            _reconcile_published_or_provisional_evidence(ctx, payloads)
        return payloads
    except OrdinaryV2OutputInspectionDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2OutputInspectionDenied("SEALED_OUTPUT_VALIDATION_FAILED") from exc
    finally:
        os.close(database_fd)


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
    from persistent_local_index.storage import WriterLock

    _validate_ordinary_build_core_inputs(paths, expected_scope, independently_pinned_workload)
    _validate_ordinary_build_rights_and_clock(expected_scope, source_rights_proof, now_utc)
    identity = independently_pinned_workload
    _validate_ordinary_build_workload_and_root(paths, expected_scope, identity)
    ev = _OrdinaryBuildEvidenceExpectations(
        expected_build_evidence_sha256=expected_build_evidence_sha256,
        build_release=build_release, reservation=reservation,
        binding_sha256=binding_sha256,
        provisional_build_evidence=provisional_build_evidence,
        output_lock_held=output_lock_held,
    )
    _validate_ordinary_build_evidence_expectations(expected_scope, ev)
    ctx = _OrdinaryInspectionContext(
        paths=paths, expected_scope=expected_scope, identity=identity,
        source_rights_proof=source_rights_proof, ev=ev,
    )
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        _check_locked_ordinary_build_directory(paths, ev)
        payloads = _read_and_validate_ordinary_payloads(ctx)

    artifact_inventory = _compute_ordinary_artifact_inventory(payloads)
    seal_domain_sha = hashlib.sha256(_SEAL_RECEIPT_DOMAIN_PREFIX + payloads["seal-receipt.json"]).hexdigest()
    provenance = "RECONCILED" if expected_build_evidence_sha256 is not None else "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    return ObservedOrdinaryV2BuildOutput(
        identity.video_generation_id, identity.video_revision_id,
        expected_scope.attempt_id, expected_scope.reservation_id, expected_scope.workload_sha256,
        artifact_inventory, hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest(),
        seal_domain_sha, identity.immutable_manifest_sha256,
        str(_parse_canonical(payloads["seal-receipt.json"])["logical_records_sha256"]),
        "COMPLETE", source_rights_proof.test_only,
        provenance_disposition=provenance,
        _seal=_OBSERVATION_SEAL,
    )


__all__ = [
    "OrdinaryV2OutputInspectionDenied", "ObservedOrdinaryV2BuildOutput",
    "inspect_sealed_ordinary_v2_build_output",
]
