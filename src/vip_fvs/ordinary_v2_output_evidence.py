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
from typing import Mapping

from gate0.canonical_json import canonical_bytes


_OBSERVATION_SEAL = object()
_PERSONAL_LOCAL_OBSERVATION_SEAL = object()
_HEX_DIGITS = frozenset("0123456789abcdef")
_CHUNK_BYTES = 1024 * 1024
_SEAL_RECEIPT_DOMAIN = b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00"
_EXPECTED_FILES = frozenset({
    "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json", "staging",
})
_EXPECTED_FILES_BY_PERSISTED_EVIDENCE = {
    False: _EXPECTED_FILES,
    True: _EXPECTED_FILES | {"ordinary-build-evidence.json"},
}
_NON_SQLITE_ARTIFACTS = (
    "manifest.json", "vectors.f32", "committed-mirror.json",
    "finalization-intent.json", "seal-receipt.json",
)
_ALL_SEALED_FILES = ("index.sqlite",) + _NON_SQLITE_ARTIFACTS
_PERSONAL_LOCAL_INVENTORY_MAP = (
    ("manifest", "manifest.json"), ("database", "index.sqlite"), ("vectors", "vectors.f32"),
    ("committed_mirror", "committed-mirror.json"),
    ("finalization_intent", "finalization-intent.json"), ("seal", "seal-receipt.json"),
)
_ORDINARY_V2_INVENTORY_MAP = (
    ("manifest", "manifest.json"), ("database", "index.sqlite"),
    ("vectors", "vectors.f32"), ("seal", "seal-receipt.json"),
)
_CEILING_FIELDS = (
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds",
    "max_rss_bytes", "max_mps_driver_bytes", "max_temp_bytes",
)
_OBSERVATION_CEILING_PAIRS = (
    ("rss_bytes", "max_rss_bytes"), ("mps_driver_bytes", "max_mps_driver_bytes"),
    ("temp_bytes", "max_temp_bytes"),
)
_MODEL_EVIDENCE_FIELDS = (
    "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest",
    "runtime_lock_sha256", "package_set_sha256", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint",
)
_SQLITE_SIDECAR_SUFFIXES = ("-wal", "-shm", "-journal")
_WINDOW_QUERY = (
    "SELECT w.vector_row_id,w.window_fingerprint,w.metadata_json,r.canonical_json "
    "FROM video_windows w JOIN video_processor_receipts r USING(vector_row_id) "
    "ORDER BY w.vector_row_id"
)
_OCCURRENCE_QUERY = (
    "SELECT occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
    "FROM video_window_occurrences WHERE vector_row_id=? ORDER BY occurrence_id"
)


class OrdinaryV2OutputInspectionDenied(ValueError):
    """The sealed output could not be reconciled to independent expectations."""


@dataclass(frozen=True)
class _ReadBudget:
    max_member: int
    max_total: int
    meter: list[int]


@dataclass(frozen=True)
class _PersonalLocalAuthorityRequest:
    startup: object
    preview: object
    consent: object
    attempt_id: str
    expected_startup_sha256: str
    expected_preview_sha256: str
    expected_consent_sha256: str
    expected_attempt_sha256: str


@dataclass(frozen=True)
class _PersistentSnapshotRequest:
    paths: object
    generation_id: str
    revision_id: str
    completion_raw: bytes
    expected_completion_sha256: str
    expected_artifact_inventory_sha256: str
    startup_raw: bytes
    expected_startup_sha256: str
    attempt_id: str
    expected_reservation_sha256: str
    aggregate_read_bounds: object | None


@dataclass(frozen=True)
class _OrdinaryV2CoreInputs:
    paths: object
    expected_scope: object
    identity: object
    source_rights_proof: object
    now_utc: object


@dataclass(frozen=True)
class _OrdinaryV2EvidenceRequest:
    expected_build_evidence_sha256: str | None
    build_release: object | None
    reservation: object | None
    binding_sha256: str | None
    provisional_build_evidence: object | None


@dataclass(frozen=True)
class _ClaimEvidenceBundle:
    reservation_raw: bytes
    claim_raw: bytes
    reservation_record: object
    claim_record: object


def _require(condition: bool, error_code: str) -> None:
    if not condition:
        raise OrdinaryV2OutputInspectionDenied(error_code)


def _is_hex_sha256(value: object) -> bool:
    if type(value) is not str:
        return False
    return len(value) == 64 and all(char in _HEX_DIGITS for char in value)


def _is_aware_datetime(value: object) -> bool:
    if not isinstance(value, datetime):
        return False
    return value.tzinfo is not None and value.utcoffset() is not None


def _is_real_directory(path: Path) -> bool:
    info = path.lstat()
    return not stat.S_ISLNK(info.st_mode) and stat.S_ISDIR(info.st_mode)


def _parse_canonical(raw: bytes) -> object:
    value = json.loads(raw.decode("utf-8", "strict"))
    if canonical_bytes(value) != raw:
        raise ValueError("noncanonical JSON")
    return value


def _stat_identity(info: os.stat_result, *, include_ctime: bool) -> tuple[int, ...]:
    base = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    return (*base, info.st_ctime_ns) if include_ctime else base


def _artifact_inventory_digests(
    payloads: Mapping[str, bytes], artifact_map: tuple[tuple[str, str], ...],
) -> dict[str, str]:
    return {key: hashlib.sha256(payloads[filename]).hexdigest() for key, filename in artifact_map}


def _slice_vectors(vectors_payload: bytes, dimension: int) -> tuple[bytes, ...]:
    stride = dimension * 4
    return tuple(vectors_payload[offset:offset + stride] for offset in range(0, len(vectors_payload), stride))


def _require_empty_staging_dir(staging: Path, error_code: str) -> None:
    staging_info = staging.lstat()
    _require(stat.S_ISDIR(staging_info.st_mode), error_code)
    _require(not staging.is_symlink(), error_code)
    _require(not any(staging.iterdir()), error_code)


def _require_closed_unadmitted_personal_local(paths: object) -> None:
    _require(set(os.listdir(paths.root)) == _EXPECTED_FILES, "OUTPUT_INVENTORY_NOT_CLOSED")
    admitted = paths.admission_receipt.exists() or paths.admission_receipt.is_symlink()
    _require(not admitted, "PERSONAL_LOCAL_MUST_REMAIN_UNADMITTED")


def _parse_retention_expiry(retention_policy: Mapping[str, object], terminal_finished_at: str) -> datetime:
    try:
        finished = datetime.fromisoformat(terminal_finished_at.replace("Z", "+00:00"))
        if not _is_aware_datetime(finished):
            raise ValueError("timezone required")
        return finished.astimezone(timezone.utc) + timedelta(days=retention_policy["expires_after_days"])
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID") from exc


def _require_persistent_search_retention(
    retention_policy: object, terminal_finished_at: object, *, now_utc: datetime | None = None,
) -> None:
    """Require retained vectors through the verified successful terminal time."""
    allowed = isinstance(retention_policy, Mapping) and retention_policy.get("retain_vectors") is True
    _require(allowed, "PERSONAL_LOCAL_VECTOR_RETENTION_DISALLOWED")
    _require(type(terminal_finished_at) is str, "PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID")
    expires = _parse_retention_expiry(retention_policy, terminal_finished_at)
    now = now_utc or datetime.now(timezone.utc)
    _require(_is_aware_datetime(now), "PERSONAL_LOCAL_RETENTION_CLOCK_INVALID")
    _require(now.astimezone(timezone.utc) < expires, "PERSONAL_LOCAL_RETENTION_EXPIRED")


def _require_valid_operational_samples(
    observations: Mapping[str, object], ceilings: Mapping[str, object],
) -> None:
    for name, ceiling_name in _OBSERVATION_CEILING_PAIRS:
        value = observations[name]
        _require(type(value) is int, "BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
        _require(0 <= value <= ceilings[ceiling_name], "BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")


def _reconcile_build_execution_accounting(record: Mapping[str, object], expected_scope: object) -> None:
    """Reconcile successful BUILD counts and sampled resource observations to signed ceilings."""
    ceilings = {name: getattr(expected_scope, name) for name in _CEILING_FIELDS}
    observations = record.get("resource_observations")
    expected_summary = ("SUCCEEDED", len(expected_scope.window_fingerprints), 1, ceilings)
    actual_summary = (
        record.get("terminal_disposition"), record.get("encoded_input_count"),
        record.get("constructor_count"), record.get("resource_ceilings"),
    )
    _require(actual_summary == expected_summary, "BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    _require(isinstance(observations, dict), "BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID")
    _require(
        set(observations) == {"rss_bytes", "mps_driver_bytes", "temp_bytes"},
        "BUILD_EVIDENCE_EXECUTION_ACCOUNTING_INVALID",
    )
    if record.get("classification") == "OPERATIONAL":
        _require_valid_operational_samples(observations, ceilings)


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
            "attempt_id": self.attempt_id, "workload_manifest_sha256": self.workload_manifest_sha256,
            "source_identity": self.source_identity, "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256, "generation_id": self.generation_id,
            "revision_id": self.revision_id, "artifact_inventory": dict(self.artifact_inventory),
            "artifact_inventory_sha256": self.artifact_inventory_sha256, "seal_sha256": self.seal_sha256,
            "temporal_binding_sha256": self.temporal_binding_sha256,
            "persisted_window_count": self.persisted_window_count,
        }
        from persistent_local_index.video_persistence import canonical_json_bytes
        expected = hashlib.sha256(canonical_json_bytes(payload)).hexdigest()
        valid_seal = self._seal is _PERSONAL_LOCAL_OBSERVATION_SEAL and self._payload_sha256 == expected
        if not valid_seal:
            raise TypeError("Personal Local output observations are inspector-issued")
        object.__setattr__(self, "artifact_inventory", MappingProxyType(dict(self.artifact_inventory)))


def _build_observed_personal_local_output(values: Mapping[str, object]) -> ObservedPersonalLocalOutput:
    from persistent_local_index.video_persistence import canonical_json_bytes

    payload_sha = hashlib.sha256(canonical_json_bytes(values)).hexdigest()
    return ObservedPersonalLocalOutput(**values, _payload_sha256=payload_sha, _seal=_PERSONAL_LOCAL_OBSERVATION_SEAL)


def _build_video_snapshot(
    identity: object, records: tuple[object, ...], vectors: tuple[bytes, ...],
) -> object:
    from persistent_local_index.video_persistence import _freeze_json_value
    from .video_retrieval import ProfileNeutralVideoSnapshot

    return ProfileNeutralVideoSnapshot(
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id, runtime_identity=identity.runtime_identity,
        space=_freeze_json_value(dict(identity.space)), policy=_freeze_json_value(dict(identity.policy)),
        records=records, vectors=vectors,
    )


def _temporal_binding_digest(expected_coverage: object) -> str:
    from persistent_local_index.video_persistence import canonical_json_bytes

    temporal = [
        binding["temporal_binding_sha256"]
        for item in expected_coverage for binding in item["occurrence_bindings"]
    ]
    return hashlib.sha256(canonical_json_bytes(temporal)).hexdigest()


def _prepared_window_payload(pair: tuple[str, object]) -> dict[str, object]:
    fingerprint, window = pair
    frames = [
        {"frame_id": frame.frame_id, "pts": frame.pts, "decoded_input_sha256": frame.decoded_input_sha256}
        for frame in window.frames
    ]
    return {"window_fingerprint": fingerprint, "frames": frames}


def personal_local_prepared_input_commitments(identity: object, prepared_windows: object) -> tuple[str, str, str]:
    """Recompute preview input, ordered-coverage and source-native temporal digests."""
    from persistent_local_index.video_persistence import VideoIdentity, canonical_json_bytes
    from .eg2_runtime import OrderedVideoWindow, ordered_video_window_fingerprint

    _require(type(identity) is VideoIdentity, "PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    _require(type(prepared_windows) in (tuple, list), "PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    _require(bool(prepared_windows), "PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    _require(set(map(type, prepared_windows)) == {OrderedVideoWindow}, "PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    expected = identity.expected_coverage
    fingerprints = tuple(map(ordered_video_window_fingerprint, prepared_windows))
    _require(
        fingerprints == tuple(item["window_fingerprint"] for item in expected),
        "PERSONAL_LOCAL_ORDERED_COVERAGE_MISMATCH",
    )
    prepared = list(map(_prepared_window_payload, zip(fingerprints, prepared_windows, strict=True)))
    return (
        hashlib.sha256(canonical_json_bytes(prepared)).hexdigest(),
        identity.expected_coverage_sha256,
        _temporal_binding_digest(expected),
    )


def require_personal_local_preview_identity(
    preview: object, identity: object, prepared_windows: object,
) -> None:
    """Require independently consented source, frame, coverage and temporal pins to match persisted identity."""
    from persistent_local_index.video_persistence import VideoIdentity
    from .personal_local_video import PersonalLocalWorkloadPreview

    valid_types = type(preview) is PersonalLocalWorkloadPreview and type(identity) is VideoIdentity
    _require(valid_types, "PERSONAL_LOCAL_PREVIEW_IDENTITY_INPUT_INVALID")
    _require(len(identity.declared_inventory) == 1, "PERSONAL_LOCAL_WORKLOAD_EXPECTATION_INVALID")
    inventory_entry = identity.declared_inventory[0]
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(
        identity, prepared_windows,
    )
    actual_pins = (
        preview.source_identity, preview.source_revision_id, preview.source_sha256,
        prepared_sha, coverage_sha, temporal_sha,
    )
    expected_pins = (
        inventory_entry["occurrence_id"], inventory_entry["source_revision_id"],
        inventory_entry["source_sha256"], preview.prepared_input_sha256,
        preview.ordered_coverage_sha256, preview.temporal_binding_sha256,
    )
    _require(actual_pins == expected_pins, "PERSONAL_LOCAL_PREVIEW_COMMITMENT_MISMATCH")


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


def _read_fd_unbounded(
    fd: int, *, before: os.stat_result | None = None,
) -> tuple[bytes, os.stat_result]:
    baseline = os.fstat(fd) if before is None else before
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while chunk := os.read(fd, _CHUNK_BYTES):
        chunks.append(chunk)
    after = os.fstat(fd)
    _require(
        _stat_identity(baseline, include_ctime=False) == _stat_identity(after, include_ctime=False),
        "OUTPUT_FILE_CHANGED_DURING_READ",
    )
    return b"".join(chunks), after


def _read_fd_bounded(
    fd: int, budget: _ReadBudget, *, before: os.stat_result | None = None,
) -> tuple[bytes, os.stat_result]:
    baseline = os.fstat(fd) if before is None else before
    _require(0 <= baseline.st_size <= budget.max_member, "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    read_size = 0
    while read_size < baseline.st_size:
        request_size = min(_CHUNK_BYTES, baseline.st_size - read_size, budget.max_total - budget.meter[0])
        _require(request_size > 0, "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        chunk = os.read(fd, request_size)
        if not chunk:
            break
        read_size += len(chunk)
        budget.meter[0] += len(chunk)
        _require(read_size <= budget.max_member, "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        chunks.append(chunk)
    after = os.fstat(fd)
    _require(
        _stat_identity(baseline, include_ctime=True) == _stat_identity(after, include_ctime=True),
        "OUTPUT_FILE_CHANGED_DURING_READ",
    )
    return b"".join(chunks), after


def _read_stable(path: Path) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        return _read_fd_unbounded(fd, before=before)
    finally:
        os.close(fd)


def _bounded_descriptor_size(fd: int, maximum: int) -> int:
    info = os.fstat(fd)
    _require(stat.S_ISREG(info.st_mode), "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    _require(0 <= info.st_size <= maximum, "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
    return info.st_size


def _bounded_artifact_size(path: Path, maximum: int) -> int:
    fd, info = _open_regular_nofollow(path)
    try:
        _require(0 <= info.st_size <= maximum, "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED")
        return info.st_size
    finally:
        os.close(fd)


def _read_stable_bounded(
    path: Path, maximum: int, *, meter: list[int], max_total: int,
) -> tuple[bytes, os.stat_result]:
    fd, before = _open_regular_nofollow(path)
    try:
        return _read_fd_bounded(
            fd, _ReadBudget(max_member=maximum, max_total=max_total, meter=meter), before=before,
        )
    finally:
        os.close(fd)


def _hydrate_video_window_row(
    database: object, row: Mapping[str, object], expected_coverage: object,
) -> object:
    from persistent_local_index.video_persistence import (
        AdmittedVideoWindowRecord, VideoWindowOccurrence, _freeze_json_value,
    )

    metadata = json.loads(bytes(row["metadata_json"]).decode("utf-8"))
    bindings = tuple(
        VideoWindowOccurrence(*binding)
        for binding in database.execute(_OCCURRENCE_QUERY, (row["vector_row_id"],))
    )
    ordinal = next(
        index for index, expected in enumerate(expected_coverage)
        if expected["window_fingerprint"] == row["window_fingerprint"]
    )
    receipt = json.loads(bytes(row["canonical_json"]).decode("utf-8"))
    return AdmittedVideoWindowRecord(
        vector_row_id=row["vector_row_id"], expected_ordinal=ordinal,
        metadata=_freeze_json_value(metadata), occurrence_bindings=bindings,
        processor_receipt=_freeze_json_value(receipt),
    )


def _load_video_window_records(
    database_fd: int, expected_coverage: object, *, max_window_rows: int | None = None,
) -> tuple[object, ...]:
    from persistent_local_index.video_persistence import _open_video_database_snapshot

    database = _open_video_database_snapshot(database_fd)
    try:
        records = []
        for row in database.execute(_WINDOW_QUERY):
            records.append(_hydrate_video_window_row(database, row, expected_coverage))
            within_bound = max_window_rows is None or len(records) <= max_window_rows
            _require(within_bound, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
        return tuple(records)
    finally:
        database.close()


def _validate_personal_local_inputs(paths: object, identity: object) -> None:
    from persistent_local_index.video_persistence import VideoIdentity, VideoRevisionPaths

    valid_types = type(paths) is VideoRevisionPaths and type(identity) is VideoIdentity
    _require(valid_types, "PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    _require(identity.generation.get("qualification_mode") == "PERSONAL_LOCAL", "PERSONAL_LOCAL_PROFILE_REQUIRED")
    expected_names = (identity.video_generation_id, identity.video_revision_id)
    _require((paths.root.parent.name, paths.root.name) == expected_names, "PERSONAL_LOCAL_IDENTITY_MISMATCH")


def _verify_personal_local_reservation_files(
    attempt_root: Path, request: _PersonalLocalAuthorityRequest,
) -> None:
    from .personal_local_video import (
        PersonalLocalAttemptRecord, _object_without_duplicate_keys,
        _open_personal_local_directory, _read_regular_file_at,
    )

    attempt_fd = _open_personal_local_directory(attempt_root, create=False)
    try:
        reservation_raw = _read_regular_file_at(attempt_fd, "reservation.json")
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            reservation_raw, expected_sha256=request.expected_attempt_sha256,
        )
        claim_raw = _read_regular_file_at(attempt_fd, "constructor-claim.json")
        claim = json.loads(claim_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys)
    finally:
        os.close(attempt_fd)
    expected_claim = {
        "schema_id": "vip.personal-local.constructor-claim.v1",
        "attempt_id": request.attempt_id, "reservation_sha256": request.expected_attempt_sha256,
    }
    actual_binding = (
        reservation.attempt_id, reservation.preview_sha256, reservation.consent_sha256,
        reservation.output_namespace, claim, canonical_bytes(claim),
    )
    expected_binding = (
        request.attempt_id, request.preview.sha256, request.consent.sha256,
        f"{request.startup.attempt_namespace}/{request.attempt_id}", expected_claim, claim_raw,
    )
    _require(actual_binding == expected_binding, "PERSONAL_LOCAL_RESERVATION_BINDING_MISMATCH")


def _verify_personal_local_authority(request: _PersonalLocalAuthorityRequest) -> Path:
    from .personal_local_video import (
        PersonalLocalConsentRecord, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        _attempt_directory, get_personal_local_attempt_state,
        require_personal_local_startup_matches_preview,
    )

    _require(type(request.startup) is PersonalLocalStartupConfig, "PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    _require(type(request.preview) is PersonalLocalWorkloadPreview, "PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    _require(type(request.consent) is PersonalLocalConsentRecord, "PERSONAL_LOCAL_AUTHORITY_INPUT_INVALID")
    try:
        request.startup.validate_independently(expected_sha256=request.expected_startup_sha256)
        request.preview.validate_independently(expected_sha256=request.expected_preview_sha256)
        request.consent.validate_independently(expected_sha256=request.expected_consent_sha256)
        require_personal_local_startup_matches_preview(
            request.startup, request.preview,
            expected_startup_sha256=request.expected_startup_sha256,
            expected_preview_sha256=request.expected_preview_sha256,
        )
        request.consent.require_preview(request.preview)
        state = get_personal_local_attempt_state(
            startup=request.startup, attempt_id=request.attempt_id,
            expected_startup_sha256=request.expected_startup_sha256,
            expected_attempt_sha256=request.expected_attempt_sha256,
        )
        _require(state == "RESERVED", "PERSONAL_LOCAL_ATTEMPT_NOT_BUILDABLE")
        attempt_root = _attempt_directory(request.startup, request.attempt_id)
        _verify_personal_local_reservation_files(attempt_root, request)
        return attempt_root
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, TypeError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RESERVATION_UNVERIFIED") from exc


def _verify_personal_local_namespace(paths: object, attempt_root: Path) -> None:
    from .personal_local_video import _open_personal_local_directory

    try:
        resolved_attempt = attempt_root.resolve(strict=True)
        resolved_output = paths.root.resolve(strict=True)
        is_dir = _is_real_directory(paths.root)
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_ATTEMPT_ROOT_UNAVAILABLE") from exc
    _require(is_dir, "PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    _require(resolved_output != resolved_attempt, "PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    _require(resolved_output.is_relative_to(resolved_attempt), "PERSONAL_LOCAL_ATTEMPT_NAMESPACE_MISMATCH")
    safe_output_fd = _open_personal_local_directory(paths.root, create=False)
    os.close(safe_output_fd)


def _verify_personal_local_sealed_payloads(
    paths: object, identity: object, payloads: Mapping[str, bytes],
) -> Mapping[str, object]:
    from persistent_local_index.video_persistence import _validate_seal_payload

    manifest = _parse_canonical(payloads["manifest.json"])
    seal = _parse_canonical(payloads["seal-receipt.json"])
    profile_matches = manifest == identity.manifest and seal.get("qualification_mode") == "PERSONAL_LOCAL"
    _require(profile_matches, "PERSONAL_LOCAL_PROFILE_MISMATCH")
    expected_intent = {
        "schema_id": "vip07.video-finalization-intent.v1",
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
    }
    expected_mirror = {
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": seal.get("committed_window_count"),
        "committed_vector_bytes": seal.get("committed_vector_bytes"),
    }
    _require(_parse_canonical(payloads["finalization-intent.json"]) == expected_intent, "PERSONAL_LOCAL_FINALIZATION_MISMATCH")
    _require(_parse_canonical(payloads["committed-mirror.json"]) == expected_mirror, "PERSONAL_LOCAL_FINALIZATION_MISMATCH")
    _require_empty_staging_dir(paths.staging, "STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")
    database_fd, _ = _open_regular_nofollow(paths.database)
    try:
        _validate_seal_payload(
            paths, identity, seal, manifest_payload=payloads["manifest.json"],
            seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
            vector_payload=payloads["vectors.f32"], database_fd=database_fd,
        )
    finally:
        os.close(database_fd)
    return seal


def _inspect_personal_local_locked(
    paths: object, identity: object, preview: object, attempt_id: str,
) -> ObservedPersonalLocalOutput:
    from persistent_local_index.video_persistence import canonical_json_bytes

    try:
        _require_closed_unadmitted_personal_local(paths)
        payloads = {name: _read_stable(paths.root / name)[0] for name in _ALL_SEALED_FILES}
        seal = _verify_personal_local_sealed_payloads(paths, identity, payloads)
        inventory = _artifact_inventory_digests(payloads, _PERSONAL_LOCAL_INVENTORY_MAP)
        count = seal.get("committed_window_count")
        valid_count = type(count) is int and count == len(identity.expected_coverage)
        _require(valid_count, "PERSONAL_LOCAL_PERSISTED_WINDOW_COUNT_INVALID")
        source = identity.declared_inventory[0]
        return _build_observed_personal_local_output({
            "attempt_id": attempt_id, "workload_manifest_sha256": preview.workload_manifest_sha256,
            "source_identity": source["occurrence_id"], "source_revision_id": source["source_revision_id"],
            "source_sha256": source["source_sha256"], "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id, "artifact_inventory": inventory,
            "artifact_inventory_sha256": hashlib.sha256(canonical_json_bytes(inventory)).hexdigest(),
            "seal_sha256": hashlib.sha256(_SEAL_RECEIPT_DOMAIN + payloads["seal-receipt.json"]).hexdigest(),
            "temporal_binding_sha256": preview.temporal_binding_sha256, "persisted_window_count": count,
        })
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_OUTPUT_INVALID") from exc


def inspect_sealed_personal_local_output(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str, output_lock_held: bool = False,
) -> ObservedPersonalLocalOutput:
    """Reopen an unadmitted Personal Local revision and verify its closed artifact set."""
    from persistent_local_index.storage import WriterLock

    _validate_personal_local_inputs(paths, independently_pinned_identity)
    authority_request = _PersonalLocalAuthorityRequest(
        startup=startup, preview=preview, consent=consent, attempt_id=attempt_id,
        expected_startup_sha256=expected_startup_sha256, expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256, expected_attempt_sha256=expected_attempt_sha256,
    )
    attempt_root = _verify_personal_local_authority(authority_request)
    _require(type(attempt_id) is str and bool(attempt_id), "PERSONAL_LOCAL_WORKLOAD_EXPECTATION_INVALID")
    _require(
        preview.workload_manifest_sha256 == startup.workload_manifest_sha256,
        "PERSONAL_LOCAL_SOURCE_OR_WORKLOAD_MISMATCH",
    )
    require_personal_local_preview_identity(preview, independently_pinned_identity, prepared_windows)
    _verify_personal_local_namespace(paths, attempt_root)
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        return _inspect_personal_local_locked(paths, independently_pinned_identity, preview, attempt_id)


def read_personal_local_video_snapshot(
    paths: object, *, independently_pinned_identity: object, prepared_windows: object,
    startup: object, preview: object, consent: object, attempt_id: str,
    expected_startup_sha256: str, expected_preview_sha256: str,
    expected_consent_sha256: str, expected_attempt_sha256: str,
) -> tuple[object, ObservedPersonalLocalOutput]:
    """Reopen a reserved Personal Local output as a profile-neutral ranking snapshot."""
    from persistent_local_index.storage import WriterLock
    from persistent_local_index.video_persistence import VideoRevisionPaths

    _require(type(paths) is VideoRevisionPaths, "PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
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
            records = _load_video_window_records(database_fd, independently_pinned_identity.expected_coverage)
        finally:
            os.close(database_fd)
        vectors = _slice_vectors(_read_stable(paths.vectors)[0], independently_pinned_identity.space["dimension"])
        counts_match = len(records) == len(vectors) and len(records) == observed.persisted_window_count
        _require(counts_match, "PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
        fresh_inventory = {
            key: hashlib.sha256(_read_stable(paths.root / filename)[0]).hexdigest()
            for key, filename in _PERSONAL_LOCAL_INVENTORY_MAP
        }
        _require(fresh_inventory == dict(observed.artifact_inventory), "PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
        return _build_video_snapshot(independently_pinned_identity, records, vectors), observed


def _validate_persistent_snapshot_inputs(request: _PersistentSnapshotRequest) -> None:
    from persistent_local_index.video_persistence import VideoRevisionPaths
    from .personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    _require(type(request.paths) is VideoRevisionPaths, "PERSONAL_LOCAL_INSPECTION_INPUT_INVALID")
    bounds = request.aggregate_read_bounds
    valid_bounds = bounds is None or type(bounds) is PersonalLocalLibraryReadBounds
    _require(valid_bounds, "PERSONAL_LOCAL_AGGREGATE_READ_BOUNDS_INVALID")


def _verify_persistent_attempt_files(
    attempt_root: Path, startup: object, completion: object, request: _PersistentSnapshotRequest,
) -> None:
    from .personal_local_video import (
        PersonalLocalAttemptRecord, _open_personal_local_directory, _read_regular_file_at,
    )

    attempt_fd = _open_personal_local_directory(attempt_root, create=False)
    try:
        reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
            _read_regular_file_at(attempt_fd, "reservation.json"),
            expected_sha256=request.expected_reservation_sha256,
        )
        terminal = _parse_canonical(_read_regular_file_at(attempt_fd, "terminal.json"))
        _require(type(terminal) is dict, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
        terminal_actual = (
            terminal.get("disposition"), terminal.get("attempt_id"),
            terminal.get("reservation_sha256"), terminal.get("completion_sha256"),
        )
        terminal_expected = (
            "SUCCEEDED", request.attempt_id,
            request.expected_reservation_sha256, request.expected_completion_sha256,
        )
        _require(terminal_actual == terminal_expected, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")
        _require_persistent_search_retention(startup.retention_policy, terminal.get("finished_at"))
        persisted_completion = _read_regular_file_at(attempt_fd, "completion.json")
    finally:
        os.close(attempt_fd)
    completion_actual = (
        hashlib.sha256(persisted_completion).hexdigest(), persisted_completion,
        reservation.attempt_id, completion.attempt_id, completion.consent_sha256,
        completion.workload_manifest_sha256, completion.technical_commitments,
    )
    completion_expected = (
        request.expected_completion_sha256, request.completion_raw,
        request.attempt_id, request.attempt_id, reservation.consent_sha256,
        startup.workload_manifest_sha256, startup.technical_commitments,
    )
    _require(completion_actual == completion_expected, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_BINDING_INVALID")


def _verify_persistent_attempt_and_completion(request: _PersistentSnapshotRequest) -> object:
    from persistent_local_index.video_persistence import video_revision_paths
    from .personal_local_video import (
        PersonalLocalCompletionReceipt, PersonalLocalStartupConfig,
        _attempt_directory, get_personal_local_attempt_state,
    )

    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        request.startup_raw, expected_sha256=request.expected_startup_sha256,
    )
    attempt_root = _attempt_directory(startup, request.attempt_id)
    expected_paths = video_revision_paths(attempt_root, request.generation_id, request.revision_id)
    _require(expected_paths == request.paths, "PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID")
    _require(bool(request.attempt_id), "PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID")
    _require(
        hashlib.sha256(request.completion_raw).hexdigest() == request.expected_completion_sha256,
        "PERSONAL_LOCAL_PATH_OR_ATTEMPT_BINDING_INVALID",
    )
    for directory in (
        Path(startup.output_root), attempt_root.parent, attempt_root,
        attempt_root / "video_generations", request.paths.root.parent, request.paths.root,
    ):
        _require(_is_real_directory(directory), "PERSONAL_LOCAL_OUTPUT_PATH_UNSAFE")
    state = get_personal_local_attempt_state(
        startup=startup, attempt_id=request.attempt_id,
        expected_startup_sha256=request.expected_startup_sha256,
        expected_attempt_sha256=request.expected_reservation_sha256,
    )
    _require(state == "SUCCEEDED", "PERSONAL_LOCAL_BUILD_ATTEMPT_NOT_SUCCEEDED")
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        request.completion_raw, expected_sha256=request.expected_completion_sha256,
    )
    _verify_persistent_attempt_files(attempt_root, startup, completion, request)
    return completion


def _preflight_aggregate_artifact_bounds(paths: object, database_fd: int, bounds: object) -> None:
    artifact_sizes = {
        name: _bounded_artifact_size(paths.root / name, bounds.max_member_artifact_bytes)
        for name in _ALL_SEALED_FILES
    }
    artifact_sizes["index.sqlite"] = _bounded_descriptor_size(database_fd, bounds.max_member_artifact_bytes)
    _require(
        sum(artifact_sizes.values()) <= bounds.max_total_artifact_bytes,
        "PERSONAL_LOCAL_AGGREGATE_ARTIFACT_BYTES_EXCEEDED",
    )
    _require(
        artifact_sizes.get("vectors.f32", 0) <= bounds.max_vector_bytes,
        "PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED",
    )


def _read_persistent_artifact_payloads(
    paths: object, database_fd: int, bounds: object | None,
) -> dict[str, bytes]:
    if bounds is None:
        payloads = {name: _read_stable(paths.root / name)[0] for name in _NON_SQLITE_ARTIFACTS}
        payloads["index.sqlite"] = _read_fd_unbounded(database_fd)[0]
        return payloads
    _preflight_aggregate_artifact_bounds(paths, database_fd, bounds)
    meter = [0]
    payloads = {
        name: _read_stable_bounded(
            paths.root / name, bounds.max_member_artifact_bytes,
            meter=meter, max_total=bounds.max_total_artifact_bytes,
        )[0]
        for name in _NON_SQLITE_ARTIFACTS
    }
    budget = _ReadBudget(
        max_member=bounds.max_member_artifact_bytes, max_total=bounds.max_total_artifact_bytes, meter=meter,
    )
    payloads["index.sqlite"] = _read_fd_bounded(database_fd, budget)[0]
    return payloads


def _preflight_aggregate_row_bounds(database_fd: int, bounds: object) -> None:
    from persistent_local_index.video_persistence import _open_video_database_snapshot

    preflight_database = _open_video_database_snapshot(database_fd)
    try:
        expected_rows = preflight_database.execute("SELECT count(*) FROM video_expected_windows").fetchone()[0]
        committed_rows = preflight_database.execute("SELECT count(*) FROM video_windows").fetchone()[0]
    finally:
        preflight_database.close()
    _require(type(expected_rows) is int and type(committed_rows) is int, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    _require(expected_rows <= bounds.max_window_rows, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    _require(expected_rows <= bounds.max_result_candidates, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    _require(committed_rows <= bounds.max_window_rows, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")


def _verify_and_load_persistent_records(
    request: _PersistentSnapshotRequest, payloads: Mapping[str, bytes], database_fd: int,
) -> tuple[object, tuple[object, ...]]:
    from persistent_local_index.video_persistence import _identity_from_persisted, _validate_seal_payload

    bounds = request.aggregate_read_bounds
    if bounds is not None:
        _preflight_aggregate_row_bounds(database_fd, bounds)
    identity = _identity_from_persisted(
        request.paths, request.generation_id, request.revision_id,
        manifest_payload=payloads["manifest.json"], database_payload=payloads["index.sqlite"],
        database_fd=database_fd,
    )
    _require(identity.generation.get("qualification_mode") == "PERSONAL_LOCAL", "PERSONAL_LOCAL_PROFILE_REQUIRED")
    if bounds is not None:
        coverage_len = len(identity.expected_coverage)
        _require(coverage_len <= bounds.max_window_rows, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
        _require(coverage_len <= bounds.max_result_candidates, "PERSONAL_LOCAL_AGGREGATE_ROW_BOUND_EXCEEDED")
    seal = _parse_canonical(payloads["seal-receipt.json"])
    _require(type(seal) is dict, "PERSONAL_LOCAL_SEAL_INVALID")
    _require_empty_staging_dir(request.paths.staging, "PERSONAL_LOCAL_STAGING_DIRECTORY_INVALID")
    _validate_seal_payload(
        request.paths, identity, seal, manifest_payload=payloads["manifest.json"],
        seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
        vector_payload=payloads["vectors.f32"], database_fd=database_fd,
    )
    max_rows = None if bounds is None else bounds.max_window_rows
    return identity, _load_video_window_records(database_fd, identity.expected_coverage, max_window_rows=max_rows)


def _verify_historical_build_evidence(
    identity: object, completion: object, inventory_sha: str, request: _PersistentSnapshotRequest,
) -> str:
    temporal_sha = _temporal_binding_digest(identity.expected_coverage)
    source = identity.declared_inventory[0]
    actual = (
        inventory_sha, completion.artifact_inventory_sha256, completion.source_identity,
        completion.source_revision_id, completion.source_sha256, completion.temporal_binding_sha256,
        completion.execution_accounting["persisted_window_count"],
    )
    expected = (
        request.expected_artifact_inventory_sha256, inventory_sha, source["occurrence_id"],
        source["source_revision_id"], source["source_sha256"], temporal_sha, len(identity.expected_coverage),
    )
    _require(actual == expected, "PERSONAL_LOCAL_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    return temporal_sha


def _extract_persistent_vectors(
    payloads: Mapping[str, bytes], identity: object, bounds: object | None,
) -> tuple[bytes, ...]:
    vectors_payload = payloads["vectors.f32"]
    dimension = identity.space["dimension"]
    if bounds is not None:
        expected_bytes = len(identity.expected_coverage) * dimension * 4
        _require(len(vectors_payload) <= bounds.max_vector_bytes, "PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")
        _require(len(vectors_payload) == expected_bytes, "PERSONAL_LOCAL_AGGREGATE_VECTOR_BYTES_EXCEEDED")
    return _slice_vectors(vectors_payload, dimension)


def _read_persistent_locked(
    request: _PersistentSnapshotRequest, completion: object,
) -> tuple[object, ObservedPersonalLocalOutput]:
    from persistent_local_index.video_persistence import canonical_json_bytes

    _require_closed_unadmitted_personal_local(request.paths)
    database_fd, _ = _open_regular_nofollow(request.paths.database)
    try:
        payloads = _read_persistent_artifact_payloads(request.paths, database_fd, request.aggregate_read_bounds)
        identity, records = _verify_and_load_persistent_records(request, payloads, database_fd)
    finally:
        os.close(database_fd)
    inventory = _artifact_inventory_digests(payloads, _PERSONAL_LOCAL_INVENTORY_MAP)
    inventory_sha = hashlib.sha256(canonical_json_bytes(inventory)).hexdigest()
    temporal_sha = _verify_historical_build_evidence(identity, completion, inventory_sha, request)
    vectors = _extract_persistent_vectors(payloads, identity, request.aggregate_read_bounds)
    counts_match = len(records) == len(vectors) and len(records) == len(identity.expected_coverage)
    _require(counts_match, "PERSONAL_LOCAL_SNAPSHOT_ROW_COUNT_MISMATCH")
    observed = _build_observed_personal_local_output({
        "attempt_id": completion.attempt_id, "workload_manifest_sha256": completion.workload_manifest_sha256,
        "source_identity": completion.source_identity, "source_revision_id": completion.source_revision_id,
        "source_sha256": completion.source_sha256, "generation_id": request.generation_id,
        "revision_id": request.revision_id, "artifact_inventory": inventory,
        "artifact_inventory_sha256": inventory_sha,
        "seal_sha256": hashlib.sha256(_SEAL_RECEIPT_DOMAIN + payloads["seal-receipt.json"]).hexdigest(),
        "temporal_binding_sha256": temporal_sha, "persisted_window_count": len(records),
    })
    return _build_video_snapshot(identity, records, vectors), observed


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
    from persistent_local_index.storage import WriterLock

    request = _PersistentSnapshotRequest(
        paths=paths, generation_id=generation_id, revision_id=revision_id,
        completion_raw=completion_raw, expected_completion_sha256=expected_completion_sha256,
        expected_artifact_inventory_sha256=expected_artifact_inventory_sha256,
        startup_raw=startup_raw, expected_startup_sha256=expected_startup_sha256,
        attempt_id=attempt_id, expected_reservation_sha256=expected_reservation_sha256,
        aggregate_read_bounds=aggregate_read_bounds,
    )
    _validate_persistent_snapshot_inputs(request)
    try:
        completion = _verify_persistent_attempt_and_completion(request)
        with WriterLock.existing_shared(paths.lock):
            return _read_persistent_locked(request, completion)
    except OrdinaryV2OutputInspectionDenied:
        raise
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as exc:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PERSISTENT_SEARCH_OUTPUT_INVALID") from exc


def _validate_ordinary_v2_types_and_rights(core: _OrdinaryV2CoreInputs) -> None:
    from persistent_local_index.video_persistence import VideoIdentity, VideoRevisionPaths
    from .ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from .source_authority.contracts import OrdinaryV2BuildScope, OrdinaryV2SourceRightsScope

    _require(type(core.paths) is VideoRevisionPaths, "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    _require(type(core.expected_scope) is OrdinaryV2BuildScope, "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    _require(type(core.identity) is VideoIdentity, "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    _require(type(core.source_rights_proof) is VerifiedSourceRights, "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    _require(core.source_rights_proof._seal is _PROOF_SEAL, "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    _require(_is_aware_datetime(core.now_utc), "INSPECTION_INPUTS_NOT_VERIFIER_ISSUED")
    rights_scope = core.source_rights_proof.payload.scope
    scope = core.expected_scope
    _require(type(rights_scope) is OrdinaryV2SourceRightsScope, "SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    _require(
        core.source_rights_proof.envelope_sha256 == scope.source_rights_grant_sha256,
        "SOURCE_RIGHTS_EXPECTATION_MISMATCH",
    )
    actual_source = (rights_scope.source_id, rights_scope.source_revision, rights_scope.source_sha256)
    expected_source = (scope.source_id, scope.source_revision, scope.source_sha256)
    _require(actual_source == expected_source, "SOURCE_RIGHTS_EXPECTATION_MISMATCH")
    _require("READ_FOR_INDEX" in rights_scope.permitted_operations, "SOURCE_RIGHTS_EXPECTATION_MISMATCH")


def _validate_ordinary_v2_workload_and_root(core: _OrdinaryV2CoreInputs) -> None:
    scope, identity = core.expected_scope, core.identity
    _require(
        (identity.video_generation_id, identity.video_revision_id) == (scope.generation_id, scope.revision_id),
        "WORKLOAD_EXPECTATION_MISMATCH",
    )
    actual_fingerprints = tuple(item.get("window_fingerprint") for item in identity.expected_coverage)
    _require(actual_fingerprints == scope.window_fingerprints, "WORKLOAD_EXPECTATION_MISMATCH")
    try:
        output_root = Path(scope.output_root).resolve(strict=True)
        index_root = core.paths.root.parents[2].resolve(strict=True)
        is_dir = _is_real_directory(core.paths.root)
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_ROOT_UNAVAILABLE") from exc
    _require(output_root == index_root and is_dir, "OUTPUT_NAMESPACE_OR_ROOT_MISMATCH")
    admitted = core.paths.admission_receipt.exists() or core.paths.admission_receipt.is_symlink()
    _require(not admitted, "OUTPUT_ALREADY_ADMITTED")


def _validate_build_evidence_expectations(
    expected_scope: object, evidence_req: _OrdinaryV2EvidenceRequest,
) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from .ordinary_v2_build_authority import (
        OrdinaryV2BuildReservation, VerifiedOrdinaryV2BuildRelease,
        _RELEASE_SEAL, _RESERVATION_SEAL, _reservation_identity,
    )

    if evidence_req.expected_build_evidence_sha256 is not None:
        release, reservation = evidence_req.build_release, evidence_req.reservation
        _require(_is_hex_sha256(evidence_req.expected_build_evidence_sha256), "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        _require(type(release) is VerifiedOrdinaryV2BuildRelease, "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        _require(release._seal is _RELEASE_SEAL, "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        _require(type(reservation) is OrdinaryV2BuildReservation, "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        _require(reservation._seal is _RESERVATION_SEAL, "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        _require(_is_hex_sha256(evidence_req.binding_sha256), "BUILD_EVIDENCE_EXPECTATIONS_UNVERIFIED")
        actual_authority = (
            release.payload.scope, reservation.release_sha256,
            reservation.attempt_id, reservation.reservation_id,
        )
        expected_authority = (
            expected_scope, release.release_sha256,
            expected_scope.attempt_id, _reservation_identity(release),
        )
        _require(actual_authority == expected_authority, "BUILD_EVIDENCE_AUTHORITY_EXPECTATION_MISMATCH")
    if evidence_req.provisional_build_evidence is not None:
        provisional = evidence_req.provisional_build_evidence
        _require(evidence_req.expected_build_evidence_sha256 is not None, "PROVISIONAL_BUILD_EVIDENCE_INVALID")
        _require(type(provisional) is OrdinaryV2BuildCompletionEvidence, "PROVISIONAL_BUILD_EVIDENCE_INVALID")
        _require(provisional.sha256 == evidence_req.expected_build_evidence_sha256, "PROVISIONAL_BUILD_EVIDENCE_INVALID")


def _verify_ordinary_v2_closed_directory(paths: object, evidence_req: _OrdinaryV2EvidenceRequest) -> None:
    try:
        children = set(os.listdir(paths.root))
    except OSError as exc:
        raise OrdinaryV2OutputInspectionDenied("OUTPUT_INVENTORY_UNAVAILABLE") from exc
    needs_persisted_evidence = (
        evidence_req.expected_build_evidence_sha256 is not None
        and evidence_req.provisional_build_evidence is None
    )
    expected_files = _EXPECTED_FILES_BY_PERSISTED_EVIDENCE[needs_persisted_evidence]
    _require(children == expected_files, "OUTPUT_INVENTORY_NOT_CLOSED")
    db_prefix = str(paths.database)
    has_sidecar = any(os.path.exists(db_prefix + suffix) for suffix in _SQLITE_SIDECAR_SUFFIXES)
    _require(not has_sidecar, "SQLITE_SIDECAR_REMAINS")
    _require_empty_staging_dir(paths.staging, "STAGING_DIRECTORY_NOT_EMPTY_OR_SAFE")


def _read_and_validate_ordinary_v2_seal(
    paths: object, identity: object, database_fd: int,
) -> dict[str, bytes]:
    from persistent_local_index.video_persistence import _validate_seal_payload

    payloads = {name: _read_stable(paths.root / name)[0] for name in _NON_SQLITE_ARTIFACTS}
    payloads["index.sqlite"] = _read_fd_unbounded(database_fd)[0]
    expected_mirror = {
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": len(identity.expected_coverage),
        "committed_vector_bytes": len(identity.expected_coverage) * identity.space["dimension"] * 4,
    }
    _require(_parse_canonical(payloads["committed-mirror.json"]) == expected_mirror, "COMMITTED_MIRROR_MISMATCH")
    seal_record = _parse_canonical(payloads["seal-receipt.json"])
    _validate_seal_payload(
        paths, identity, seal_record, manifest_payload=payloads["manifest.json"],
        seal_payload=payloads["seal-receipt.json"], database_payload=payloads["index.sqlite"],
        vector_payload=payloads["vectors.f32"], database_fd=database_fd,
    )
    return payloads


def _load_claim_evidence_bundle(reservation: object) -> _ClaimEvidenceBundle:
    reservation_path = Path(reservation.record_path)
    reservation_raw, _ = _read_stable(reservation_path)
    claim_path = reservation_path.with_name(reservation.reservation_id + ".constructor-claim.json")
    claim_raw, _ = _read_stable(claim_path)
    return _ClaimEvidenceBundle(
        reservation_raw=reservation_raw, claim_raw=claim_raw,
        reservation_record=_parse_canonical(reservation_raw), claim_record=_parse_canonical(claim_raw),
    )


def _expected_reservation_and_claim_records(
    expected_scope: object, evidence_req: _OrdinaryV2EvidenceRequest, claimed_at: object,
) -> tuple[dict[str, object], dict[str, object]]:
    release, reservation = evidence_req.build_release, evidence_req.reservation
    expected_reservation = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id, "signed_reservation_id": expected_scope.reservation_id,
        "release_sha256": release.release_sha256, "trust_config_sha256": release.trust_config_sha256,
        "status_sha256": release.status_sha256, "attempt_id": expected_scope.attempt_id,
        "issuer_ref": release.payload.issuer_ref, "grant_id": release.payload.grant_id,
        "reserved_at": reservation.reserved_at, "test_only": release.test_only,
    }
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1", "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation.reservation_id, "release_sha256": release.release_sha256,
        "attempt_id": expected_scope.attempt_id, "binding_sha256": evidence_req.binding_sha256,
        "claimed_at": claimed_at, "test_only": release.test_only,
    }
    return expected_reservation, expected_claim


def _expected_ordinary_v2_evidence_fields(
    core: _OrdinaryV2CoreInputs, evidence_req: _OrdinaryV2EvidenceRequest,
    bundle: _ClaimEvidenceBundle, payloads: Mapping[str, bytes],
) -> dict[str, object]:
    scope, rights = core.expected_scope, core.source_rights_proof
    release, reservation = evidence_req.build_release, evidence_req.reservation
    inventory = _artifact_inventory_digests(payloads, _ORDINARY_V2_INVENTORY_MAP)
    expected: dict[str, object] = {
        "classification": "TEST_ONLY_NONQUALIFYING" if release.test_only else "OPERATIONAL",
        "terminal_disposition": "SUCCEEDED", "release_sha256": release.release_sha256,
        "source_rights_sha256": rights.envelope_sha256,
        "source_rights_trust_config_sha256": rights.trust_config_sha256,
        "source_rights_trust_status_sha256": rights.status_sha256,
        "source_id": scope.source_id, "source_revision": scope.source_revision,
        "build_trust_config_sha256": release.trust_config_sha256,
        "build_trust_status_sha256": release.status_sha256, "attempt_id": scope.attempt_id,
        "derived_reservation_id": reservation.reservation_id, "signed_reservation_id": scope.reservation_id,
        "reservation_record_sha256": hashlib.sha256(bundle.reservation_raw).hexdigest(),
        "constructor_claim_sha256": hashlib.sha256(bundle.claim_raw).hexdigest(),
        "precall_binding_sha256": evidence_req.binding_sha256, "workload_sha256": scope.workload_sha256,
        "pts_timebase_evidence_sha256": scope.pts_timebase_evidence_sha256,
        "application_commit": scope.application_commit, "application_tree": scope.application_tree,
        "implementation_digests": dict(scope.implementation_digests),
        "resource_ceilings": {name: getattr(scope, name) for name in _CEILING_FIELDS},
        "generation_id": core.identity.video_generation_id, "revision_id": core.identity.video_revision_id,
        "output_root": scope.output_root,
        "output_inventory_sha256": hashlib.sha256(canonical_bytes(inventory)).hexdigest(),
        "seal_raw_sha256": hashlib.sha256(payloads["seal-receipt.json"]).hexdigest(),
    }
    for name in _MODEL_EVIDENCE_FIELDS:
        expected[name] = getattr(scope, name)
    return expected


def _reconcile_ordinary_v2_build_evidence(
    core: _OrdinaryV2CoreInputs, evidence_req: _OrdinaryV2EvidenceRequest, payloads: Mapping[str, bytes],
) -> None:
    from .ordinary_v2_build import OrdinaryV2BuildCompletionEvidence

    if evidence_req.provisional_build_evidence is not None:
        evidence = evidence_req.provisional_build_evidence
    else:
        evidence_raw, _ = _read_stable(core.paths.root / "ordinary-build-evidence.json")
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(_parse_canonical(evidence_raw))
    evidence_record = dict(evidence.to_mapping())
    _reconcile_build_execution_accounting(evidence_record, core.expected_scope)
    bundle = _load_claim_evidence_bundle(evidence_req.reservation)
    expected_reservation, expected_claim = _expected_reservation_and_claim_records(
        core.expected_scope, evidence_req, bundle.claim_record.get("claimed_at"),
    )
    expected_fields = _expected_ordinary_v2_evidence_fields(core, evidence_req, bundle, payloads)
    actual_fields = {key: evidence_record[key] for key in expected_fields}
    _require(evidence.sha256 == evidence_req.expected_build_evidence_sha256, "BUILD_EVIDENCE_RECONCILIATION_FAILED")
    _require(actual_fields == expected_fields, "BUILD_EVIDENCE_RECONCILIATION_FAILED")
    _require(
        evidence_record["reservation_record_sha256"] == evidence_req.reservation.record_sha256,
        "BUILD_EVIDENCE_RECONCILIATION_FAILED",
    )
    _require(
        tuple(evidence_record["window_fingerprints"]) == core.expected_scope.window_fingerprints,
        "BUILD_EVIDENCE_RECONCILIATION_FAILED",
    )
    _require(
        tuple(evidence_record["prepared_frame_ids"]) == core.expected_scope.prepared_frame_ids,
        "BUILD_EVIDENCE_RECONCILIATION_FAILED",
    )
    _require(bundle.reservation_record == expected_reservation, "BUILD_EVIDENCE_RECONCILIATION_FAILED")
    _require(bundle.claim_record == expected_claim, "BUILD_EVIDENCE_RECONCILIATION_FAILED")


def _inspect_ordinary_v2_locked(
    core: _OrdinaryV2CoreInputs, evidence_req: _OrdinaryV2EvidenceRequest,
) -> dict[str, bytes]:
    _verify_ordinary_v2_closed_directory(core.paths, evidence_req)
    database_fd, _ = _open_regular_nofollow(core.paths.database)
    try:
        payloads = _read_and_validate_ordinary_v2_seal(core.paths, core.identity, database_fd)
        if evidence_req.expected_build_evidence_sha256 is not None:
            _reconcile_ordinary_v2_build_evidence(core, evidence_req, payloads)
        return payloads
    except OrdinaryV2OutputInspectionDenied:
        raise
    except Exception as exc:
        raise OrdinaryV2OutputInspectionDenied("SEALED_OUTPUT_VALIDATION_FAILED") from exc
    finally:
        os.close(database_fd)


def _build_observed_ordinary_v2_output(
    core: _OrdinaryV2CoreInputs, evidence_req: _OrdinaryV2EvidenceRequest, payloads: Mapping[str, bytes],
) -> ObservedOrdinaryV2BuildOutput:
    artifact_inventory = _artifact_inventory_digests(payloads, _ORDINARY_V2_INVENTORY_MAP)
    seal_domain_sha = hashlib.sha256(_SEAL_RECEIPT_DOMAIN + payloads["seal-receipt.json"]).hexdigest()
    disposition = (
        "RECONCILED" if evidence_req.expected_build_evidence_sha256 is not None
        else "NOT_RECONCILED_WITH_PERSISTED_OUTPUT"
    )
    return ObservedOrdinaryV2BuildOutput(
        core.identity.video_generation_id, core.identity.video_revision_id,
        core.expected_scope.attempt_id, core.expected_scope.reservation_id,
        core.expected_scope.workload_sha256, artifact_inventory,
        hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest(), seal_domain_sha,
        core.identity.immutable_manifest_sha256,
        str(_parse_canonical(payloads["seal-receipt.json"])["logical_records_sha256"]),
        "COMPLETE", core.source_rights_proof.test_only,
        provenance_disposition=disposition, _seal=_OBSERVATION_SEAL,
    )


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

    core = _OrdinaryV2CoreInputs(
        paths=paths, expected_scope=expected_scope, identity=independently_pinned_workload,
        source_rights_proof=source_rights_proof, now_utc=now_utc,
    )
    evidence_req = _OrdinaryV2EvidenceRequest(
        expected_build_evidence_sha256=expected_build_evidence_sha256,
        build_release=build_release, reservation=reservation,
        binding_sha256=binding_sha256, provisional_build_evidence=provisional_build_evidence,
    )
    _validate_ordinary_v2_types_and_rights(core)
    _validate_ordinary_v2_workload_and_root(core)
    _validate_build_evidence_expectations(expected_scope, evidence_req)
    lock_context = nullcontext() if output_lock_held else WriterLock.existing_shared(paths.lock)
    with lock_context:
        payloads = _inspect_ordinary_v2_locked(core, evidence_req)
    return _build_observed_ordinary_v2_output(core, evidence_req, payloads)


__all__ = [
    "OrdinaryV2OutputInspectionDenied", "ObservedOrdinaryV2BuildOutput",
    "inspect_sealed_ordinary_v2_build_output",
]
