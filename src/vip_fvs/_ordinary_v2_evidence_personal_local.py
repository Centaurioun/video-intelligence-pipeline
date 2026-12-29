"""Personal Local authority validation and sealed-output inspection."""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, Mapping, Sequence

from gate0.canonical_json import canonical_bytes

from ._ordinary_v2_evidence_stable_read import (
    _read_stable,
    _resolve_open_regular_nofollow,
)
from ._ordinary_v2_evidence_types import (
    ObservedPersonalLocalOutput,
    OrdinaryV2OutputInspectionDenied,
    _EXPECTED_FILES,
    _PersonalLocalAuthorityBundle,
    _SEAL_RECEIPT_DOMAIN_PREFIX,
    _build_observed_personal_local_output,
    _compute_personal_local_inventory,
    _is_aware_datetime,
    _parse_canonical,
    _require_safe_empty_staging,
)


def _parse_retention_expiry(retention_policy: Mapping[object, object], terminal_finished_at: object) -> datetime:
    if type(terminal_finished_at) is not str:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_TIMESTAMP_INVALID")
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
    if not isinstance(retention_policy, Mapping) or retention_policy.get("retain_vectors") is not True:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_VECTOR_RETENTION_DISALLOWED")
    expires = _parse_retention_expiry(retention_policy, terminal_finished_at)
    now = now_utc or datetime.now(timezone.utc)
    if not _is_aware_datetime(now):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_CLOCK_INVALID")
    if now.astimezone(timezone.utc) >= expires:
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_RETENTION_EXPIRED")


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


def _validate_prepared_windows(identity: object, prepared_windows: object) -> None:
    from persistent_local_index.video_persistence import VideoIdentity
    from .eg2_runtime import OrderedVideoWindow

    if type(identity) is not VideoIdentity or type(prepared_windows) not in (tuple, list):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")
    if not prepared_windows or any(type(window) is not OrderedVideoWindow for window in prepared_windows):
        raise OrdinaryV2OutputInspectionDenied("PERSONAL_LOCAL_PREPARED_INPUTS_INVALID")


def personal_local_prepared_input_commitments(identity: object, prepared_windows: object) -> tuple[str, str, str]:
    """Recompute preview input, ordered-coverage and source-native temporal digests."""
    from persistent_local_index.video_persistence import canonical_json_bytes
    from .eg2_runtime import ordered_video_window_fingerprint

    _validate_prepared_windows(identity, prepared_windows)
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
    database_fd, _ = _resolve_open_regular_nofollow()(paths.database)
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
