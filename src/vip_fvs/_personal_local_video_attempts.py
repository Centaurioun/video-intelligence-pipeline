"""Durable consent consumption, attempt reservation, and journal state transitions."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

from ._personal_local_video_fs import (
    _attempt_directory,
    _directory_open_flags,
    _locked_attempt_directory,
    _open_personal_local_directory,
    _read_regular_file_at,
    _write_once_at,
)
from ._personal_local_video_records import (
    PersonalLocalAttemptRecord,
    PersonalLocalCompletionReceipt,
    PersonalLocalConsentRecord,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
    _ALLOWED_FAILURE_CLASSIFICATIONS,
    _TERMINAL_DISPOSITIONS,
    _is_nonnegative_accounting_mapping,
    _object_without_duplicate_keys,
    _parse_timestamp,
    require_personal_local_startup_matches_preview,
)

@dataclass(frozen=True)
class _PinnedConsentContext:
    startup: PersonalLocalStartupConfig
    preview: PersonalLocalWorkloadPreview
    consent: PersonalLocalConsentRecord
    expected_startup_sha256: str
    expected_preview_sha256: str
    expected_consent_sha256: str


@dataclass(frozen=True)
class _AttemptPinRef:
    startup: PersonalLocalStartupConfig
    attempt_id: str
    expected_startup_sha256: str
    expected_attempt_sha256: str


def _validate_pinned_consent_context(ctx: _PinnedConsentContext) -> None:
    ctx.startup.validate_independently(expected_sha256=ctx.expected_startup_sha256)
    ctx.preview.validate_independently(expected_sha256=ctx.expected_preview_sha256)
    ctx.consent.validate_independently(expected_sha256=ctx.expected_consent_sha256)
    require_personal_local_startup_matches_preview(
        ctx.startup,
        ctx.preview,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
    )
    ctx.consent.require_preview(ctx.preview)


def _build_consent_consumption_marker(
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
) -> bytes:
    if consent.schema_id == PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID:
        payload: dict[str, Any] = {
            "schema_id": "vip.personal-local.delegated-authorization-use.v1",
            "consent_sha256": expected_consent_sha256,
            "attempt_id": attempt_id,
            "preview_sha256": expected_preview_sha256,
            "authorization_mode": consent.authorization_mode,
            "authorization_id": consent.authorization_id,
            "authorization_reference": consent.authorization_reference,
        }
    else:
        payload = {
            "schema_id": "vip.personal-local.consent-use.v1",
            "consent_sha256": expected_consent_sha256,
            "attempt_id": attempt_id,
            "preview_sha256": expected_preview_sha256,
        }
    return canonical_bytes(payload)


def _consume_consent_and_create_attempt_dir(
    namespace_fd: int,
    attempt_id: str,
    consent_sha256: str,
    marker_bytes: bytes,
) -> int:
    dir_flags = _directory_open_flags()
    try:
        os.mkdir("consumed-consents", mode=0o700, dir_fd=namespace_fd)
        os.fsync(namespace_fd)
    except FileExistsError:
        pass
    consent_dir_fd = os.open("consumed-consents", dir_flags, dir_fd=namespace_fd)
    try:
        _write_once_at(
            consent_dir_fd,
            consent_sha256 + ".json",
            marker_bytes,
            duplicate_code="PERSONAL_LOCAL_CONSENT_ALREADY_CONSUMED",
        )
    finally:
        os.close(consent_dir_fd)
    try:
        os.mkdir(attempt_id, mode=0o700, dir_fd=namespace_fd)
    except FileExistsError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED") from exc
    os.fsync(namespace_fd)
    return os.open(attempt_id, dir_flags, dir_fd=namespace_fd)


def _persist_initial_attempt_files(attempt_fd: int, reservation_raw: bytes) -> None:
    _write_once_at(
        attempt_fd,
        "reservation.json",
        reservation_raw,
        duplicate_code="PERSONAL_LOCAL_ATTEMPT_ALREADY_RESERVED",
    )
    lock_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    lock_fd = os.open(".state.lock", lock_flags, 0o600, dir_fd=attempt_fd)
    try:
        os.fsync(lock_fd)
        os.fsync(attempt_fd)
    finally:
        os.close(lock_fd)


def reserve_personal_local_attempt(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    created_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
) -> PersonalLocalAttemptRecord:
    """Durably reserve a single attempt before any constructor can be entered."""
    if type(startup) is not PersonalLocalStartupConfig or type(preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_INPUT_TYPE_INVALID")
    if type(consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_CONSENT_TYPE_INVALID")
    ctx = _PinnedConsentContext(
        startup=startup,
        preview=preview,
        consent=consent,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
    )
    _validate_pinned_consent_context(ctx)
    consent.require_attempt(attempt_id)
    _parse_timestamp(created_at, "PERSONAL_LOCAL_ATTEMPT_TIME_INVALID")
    directory = _attempt_directory(startup, attempt_id)
    marker = _build_consent_consumption_marker(
        consent, attempt_id, expected_preview_sha256, expected_consent_sha256,
    )
    namespace_fd = _open_personal_local_directory(directory.parent, create=True)
    try:
        attempt_fd = _consume_consent_and_create_attempt_dir(
            namespace_fd, attempt_id, expected_consent_sha256, marker,
        )
    finally:
        os.close(namespace_fd)
    raw = canonical_bytes({
        "schema_id": PersonalLocalAttemptRecord.SCHEMA_ID,
        "attempt_id": attempt_id,
        "preview_sha256": expected_preview_sha256,
        "consent_sha256": expected_consent_sha256,
        "output_namespace": f"{startup.attempt_namespace}/{attempt_id}",
        "state": "RESERVED",
        "created_at": created_at,
    })
    record = PersonalLocalAttemptRecord.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    try:
        _persist_initial_attempt_files(attempt_fd, raw)
    finally:
        os.close(attempt_fd)
    return record


def _load_verified_reservation_at(
    directory_fd: int,
    attempt_id: str,
    expected_attempt_sha256: str,
    *,
    missing_as_not_reserved: bool,
) -> PersonalLocalAttemptRecord:
    try:
        raw = _read_regular_file_at(directory_fd, "reservation.json")
    except PersonalLocalContractError as exc:
        if missing_as_not_reserved:
            raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
        raise
    digest = hashlib.sha256(raw).hexdigest() if missing_as_not_reserved else expected_attempt_sha256
    record = PersonalLocalAttemptRecord.from_canonical_bytes(raw, expected_sha256=digest)
    if record.sha256 != expected_attempt_sha256 or record.attempt_id != attempt_id:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_IDENTITY_MISMATCH")
    return record


def _is_valid_terminal_document(
    terminal: object,
    terminal_raw: bytes,
    attempt_id: str,
    expected_attempt_sha256: str,
) -> bool:
    if type(terminal) is not dict:
        return False
    disposition = terminal.get("disposition")
    expected_fields = {"schema_id", "attempt_id", "disposition", "reservation_sha256", "finished_at"}
    if disposition == "SUCCEEDED":
        expected_fields.add("completion_sha256")
    if set(terminal) != expected_fields or canonical_bytes(terminal) != terminal_raw:
        return False
    if terminal["schema_id"] != "vip.personal-local.attempt-terminal.v1":
        return False
    if terminal["attempt_id"] != attempt_id or terminal["reservation_sha256"] != expected_attempt_sha256:
        return False
    return disposition in _TERMINAL_DISPOSITIONS


def _verify_succeeded_completion_at(
    directory_fd: int,
    record: PersonalLocalAttemptRecord,
    attempt_id: str,
    expected_completion_sha256: str,
) -> None:
    completion_raw = _read_regular_file_at(directory_fd, "completion.json")
    completion = PersonalLocalCompletionReceipt.from_canonical_bytes(
        completion_raw, expected_sha256=expected_completion_sha256,
    )
    if completion.attempt_id != attempt_id or completion.consent_sha256 != record.consent_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")


def _parse_and_verify_terminal_state(
    directory_fd: int,
    record: PersonalLocalAttemptRecord,
    attempt_id: str,
    expected_attempt_sha256: str,
) -> str:
    try:
        terminal_raw = _read_regular_file_at(directory_fd, "terminal.json")
    except PersonalLocalContractError as exc:
        if "UNAVAILABLE" in str(exc):
            return "RESERVED"
        raise
    try:
        terminal = json.loads(
            terminal_raw.decode("utf-8"), object_pairs_hook=_object_without_duplicate_keys,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID") from exc
    if not _is_valid_terminal_document(terminal, terminal_raw, attempt_id, expected_attempt_sha256):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_INVALID")
    _parse_timestamp(terminal["finished_at"], "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    if terminal["disposition"] == "SUCCEEDED":
        _verify_succeeded_completion_at(
            directory_fd, record, attempt_id, terminal["completion_sha256"],
        )
    return terminal["disposition"]


def get_personal_local_attempt_state(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> str:
    if type(startup) is not PersonalLocalStartupConfig:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_STARTUP_TYPE_INVALID")
    startup.validate_independently(expected_sha256=expected_startup_sha256)
    directory = _attempt_directory(startup, attempt_id)
    try:
        directory_fd = _open_personal_local_directory(directory, create=False)
    except OSError as exc:
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_NOT_RESERVED") from exc
    try:
        record = _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=True,
        )
        return _parse_and_verify_terminal_state(
            directory_fd, record, attempt_id, expected_attempt_sha256,
        )
    finally:
        os.close(directory_fd)


def _require_reserved_attempt_state(ref: _AttemptPinRef, not_reserved_code: str) -> None:
    state = get_personal_local_attempt_state(
        startup=ref.startup,
        attempt_id=ref.attempt_id,
        expected_startup_sha256=ref.expected_startup_sha256,
        expected_attempt_sha256=ref.expected_attempt_sha256,
    )
    if state != "RESERVED":
        raise PersonalLocalContractError(not_reserved_code)


def finish_personal_local_attempt(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    disposition: str,
    finished_at: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    if disposition not in ("FAILED", "INTERRUPTED"):
        raise PersonalLocalContractError("PERSONAL_LOCAL_ATTEMPT_TERMINAL_DISPOSITION_INVALID")
    _parse_timestamp(finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_ATTEMPT_TERMINAL")
        _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=False,
        )
        terminal = {
            "schema_id": "vip.personal-local.attempt-terminal.v1",
            "attempt_id": attempt_id,
            "disposition": disposition,
            "reservation_sha256": expected_attempt_sha256,
            "finished_at": finished_at,
        }
        _write_once_at(
            directory_fd,
            "terminal.json",
            canonical_bytes(terminal),
            duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL",
        )


def publish_personal_local_failure_evidence(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    failure_phase: str,
    failure_code: str,
    execution_accounting: Mapping[str, int],
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Persist bounded failure context and consumed counters before FAILED terminal state."""
    if (failure_phase, failure_code) not in _ALLOWED_FAILURE_CLASSIFICATIONS:
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_EVIDENCE_CLASSIFICATION_INVALID")
    if not _is_nonnegative_accounting_mapping(execution_accounting):
        raise PersonalLocalContractError("PERSONAL_LOCAL_FAILURE_ACCOUNTING_INVALID")
    record = {
        "schema_id": "vip.personal-local.failure.v1",
        "attempt_id": attempt_id,
        "reservation_sha256": expected_attempt_sha256,
        "failure_phase": failure_phase,
        "failure_code": failure_code,
        "execution_accounting": dict(execution_accounting),
    }
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_FAILURE_ATTEMPT_NOT_RESERVED")
        _write_once_at(
            directory_fd,
            "failure.json",
            canonical_bytes(record),
            duplicate_code="PERSONAL_LOCAL_FAILURE_ALREADY_PUBLISHED",
        )


def _require_verified_observed_output(observed_output: object) -> None:
    from .ordinary_v2_output_evidence import (
        ObservedPersonalLocalOutput,
        _PERSONAL_LOCAL_OBSERVATION_SEAL,
    )

    if type(observed_output) is not ObservedPersonalLocalOutput:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")
    if observed_output._seal is not _PERSONAL_LOCAL_OBSERVATION_SEAL:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_NOT_INDEPENDENTLY_VERIFIED")


def claim_personal_local_attempt_constructor(
    *,
    startup: PersonalLocalStartupConfig,
    attempt_id: str,
    expected_startup_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Durably and exclusively claim the only physical constructor entry."""
    ref = _AttemptPinRef(startup, attempt_id, expected_startup_sha256, expected_attempt_sha256)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        _require_reserved_attempt_state(ref, "PERSONAL_LOCAL_ATTEMPT_NOT_CONSTRUCTIBLE")
        _load_verified_reservation_at(
            directory_fd, attempt_id, expected_attempt_sha256, missing_as_not_reserved=False,
        )
        claim = canonical_bytes({
            "schema_id": "vip.personal-local.constructor-claim.v1",
            "attempt_id": attempt_id,
            "reservation_sha256": expected_attempt_sha256,
        })
        _write_once_at(
            directory_fd,
            "constructor-claim.json",
            claim,
            duplicate_code="PERSONAL_LOCAL_CONSTRUCTOR_ALREADY_CLAIMED",
        )
