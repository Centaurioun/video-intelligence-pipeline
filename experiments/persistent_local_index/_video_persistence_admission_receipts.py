"""Admission trust mode flags, payload bundle loading, and mode-specific receipt validation."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ._video_persistence_constants import (
    _SEAL_RECEIPT_FIELDS,
    canonical_json_bytes,
    parse_canonical_json,
    _require_digest,
    _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS,
    _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS,
    _ACTUAL_PILOT_AUTHORITY_FIELDS,
    _BASE_ADMISSION_RECEIPT_FIELDS,
    _PILOT_ADMISSION_RECEIPT_FIELDS,
    _REAL_EG2_EXTRA_ADMISSION_FIELDS,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    video_revision_paths,
    AdmissionTrustExpectation,
    PilotAdmissionTrustExpectation,
    ActualPilotAdmissionTrustExpectation,
    _admission_receipt_sha256,
    _pilot_admission_receipt_sha256,
    _actual_pilot_admission_receipt_sha256,
)
from ._video_persistence_seals import _require_no_sqlite_sidecars
from ._video_persistence_pilot_reconcile import _verify_actual_pilot_authority

@dataclass(frozen=True)
class _AdmissionModeFlags:
    allow_provisional: bool
    allow_pilot: bool
    allow_actual_pilot: bool
    allow_ordinary_v2: bool
    pilot: bool
    actual_pilot: bool
    personal_local: bool


@dataclass(frozen=True)
class _LoadedAdmittedPayloads:
    from_memory: bool
    manifest_bytes: bytes
    database_bytes: bytes
    vector_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    manifest: dict[str, object]
    seal: dict[str, object]
    admission: dict[str, object]


def _is_permitted_trust_expectation(
    expected_trust: object,
    allow_pilot: bool,
    allow_actual_pilot: bool,
    flags: tuple[bool, bool, bool],
) -> bool:
    pilot, actual_pilot, personal_local = flags
    if type(expected_trust) is AdmissionTrustExpectation or personal_local:
        return True
    if allow_pilot and pilot:
        return True
    return bool(allow_actual_pilot and actual_pilot)


def _admission_trust_flags(
    expected_trust: Any,
    allow_pilot: bool,
    allow_actual_pilot: bool,
) -> tuple[bool, bool, bool]:
    from vip_fvs.personal_local_retrieval import PersonalLocalAdmissionTrustExpectation

    pilot = type(expected_trust) is PilotAdmissionTrustExpectation
    actual_pilot = type(expected_trust) is ActualPilotAdmissionTrustExpectation
    personal_local = type(expected_trust) is PersonalLocalAdmissionTrustExpectation
    if not _is_permitted_trust_expectation(
        expected_trust, allow_pilot, allow_actual_pilot, (pilot, actual_pilot, personal_local),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if type(expected_trust.video_generation_id) is not str or type(expected_trust.video_revision_id) is not str:
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_INVALID")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    return pilot, actual_pilot, personal_local


def _check_admission_paths(
    paths: VideoRevisionPaths,
    expected_trust: Any,
    payloads: Mapping[str, bytes] | None,
) -> None:
    expected_paths = video_revision_paths(
        paths.root.parents[2], expected_trust.video_generation_id, expected_trust.video_revision_id,
    )
    if expected_paths.root != paths.root:
        raise ValueError("VIDEO_REVISION_PATH_IDENTITY_MISMATCH")
    if payloads is None:
        if not all(p.is_file() for p in (paths.manifest, paths.database, paths.vectors)):
            raise ValueError("VIDEO_REVISION_INCOMPLETE")
        if not all(p.is_file() for p in (paths.seal_receipt, paths.admission_receipt)):
            raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")
    _require_no_sqlite_sidecars(paths.database, "VIDEO_READONLY_SQLITE_SIDECAR_PRESENT")


def _load_admitted_payload_bundle(
    paths: VideoRevisionPaths,
    payloads: Mapping[str, bytes] | None,
) -> _LoadedAdmittedPayloads:
    try:
        manifest_bytes = paths.manifest.read_bytes() if payloads is None else payloads["manifest"]
        database_bytes = paths.database.read_bytes() if payloads is None else payloads["database"]
        vector_bytes = paths.vectors.read_bytes() if payloads is None else payloads["vectors"]
        seal_bytes = paths.seal_receipt.read_bytes() if payloads is None else payloads["seal"]
        admission_bytes = paths.admission_receipt.read_bytes() if payloads is None else payloads["admission"]
        return _LoadedAdmittedPayloads(
            from_memory=payloads is not None,
            manifest_bytes=manifest_bytes,
            database_bytes=database_bytes,
            vector_bytes=vector_bytes,
            seal_bytes=seal_bytes,
            admission_bytes=admission_bytes,
            manifest=parse_canonical_json(manifest_bytes),
            seal=parse_canonical_json(seal_bytes),
            admission=parse_canonical_json(admission_bytes),
        )
    except ValueError as exc:
        raise ValueError("VIDEO_ADMISSION_RECORD_INVALID") from exc


def _compute_expected_admission_digest(
    admission: Mapping[str, object],
    flags: _AdmissionModeFlags,
) -> str:
    if flags.allow_ordinary_v2:
        return hashlib.sha256(canonical_json_bytes(admission)).hexdigest()
    if flags.actual_pilot or flags.personal_local:
        return _actual_pilot_admission_receipt_sha256(admission)
    if flags.pilot:
        return _pilot_admission_receipt_sha256(admission)
    return _admission_receipt_sha256(admission)


def _resolve_expected_qualification_mode(
    expected_trust: Any,
    flags: _AdmissionModeFlags,
) -> str:
    if any((flags.allow_ordinary_v2, flags.actual_pilot, flags.personal_local)):
        mode = "REAL_EG2"
    elif flags.pilot:
        mode = "SYNTHETIC"
    elif flags.allow_provisional:
        mode = "REAL_EG2"
    else:
        mode = getattr(expected_trust, "expected_qualification_mode", "SYNTHETIC")
    if mode not in {"SYNTHETIC", "REAL_EG2"}:
        raise ValueError("VIDEO_ADMISSION_MODE_INVALID")
    if not flags.allow_provisional and getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    return mode


def _expected_admission_key_set(
    flags: _AdmissionModeFlags,
    expected_mode: str,
) -> frozenset[str]:
    if flags.allow_ordinary_v2:
        return _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS
    if flags.actual_pilot or flags.personal_local:
        return _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS
    if flags.pilot:
        return _PILOT_ADMISSION_RECEIPT_FIELDS
    is_standard_real_eg2 = (not flags.allow_provisional) and (expected_mode == "REAL_EG2")
    if is_standard_real_eg2:
        return _BASE_ADMISSION_RECEIPT_FIELDS | _REAL_EG2_EXTRA_ADMISSION_FIELDS
    return _BASE_ADMISSION_RECEIPT_FIELDS


def _check_admission_keys(
    seal: Mapping[str, object],
    admission: Mapping[str, object],
    expected_mode: str,
    expected_admission_keys: frozenset[str] | set[str],
) -> None:
    if set(seal) != _SEAL_RECEIPT_FIELDS or set(admission) != set(expected_admission_keys):
        raise ValueError("VIDEO_ADMISSION_RECORD_FIELDS_INVALID")
    if seal.get("schema_id") != "vip07.video-seal-receipt.v1" or seal.get("qualification_mode") != expected_mode:
        raise ValueError("VIDEO_SEAL_RECEIPT_INVALID")


def _check_ordinary_receipt(admission: Mapping[str, object]) -> None:
    expected = ("vip07.video-admission-receipt.v2", "ADMITTED", "COMPLETE", "direct-modality-v2")
    actual = (
        admission.get("schema_id"),
        admission.get("decision"),
        admission.get("coverage_state"),
        admission.get("representation_version"),
    )
    if actual != expected:
        raise ValueError("VIDEO_ORDINARY_V2_ADMISSION_RECEIPT_INVALID")


def _check_provisional_receipt(admission: Mapping[str, object]) -> None:
    expected = ("vip07.video-provisional-qualification-receipt.v1", "PROVISIONAL_QUALIFICATION", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or not admission.get("trusted_authorization_ref"):
        raise ValueError("VIDEO_PROVISIONAL_RECEIPT_INVALID")


def _check_pilot_receipt(admission: Mapping[str, object], expected_trust: Any) -> None:
    expected = (
        "vip07.pilot-video-admission-receipt.v1",
        "PILOT_ONLY_ADMITTED",
        "COMPLETE",
        expected_trust.build_authority_sha256,
    )
    actual = (
        admission.get("schema_id"),
        admission.get("decision"),
        admission.get("coverage_state"),
        admission.get("build_authority_sha256"),
    )
    if actual != expected:
        raise ValueError("VIDEO_PILOT_ADMISSION_RECEIPT_INVALID")


def _has_valid_personal_historical_header(
    admission: Mapping[str, object],
    operational_identity: object,
) -> bool:
    expected = ("vip07.actual-pilot-video-admission-receipt.v1", "ACTUAL_PILOT_ONLY_ADMITTED", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or type(operational_identity) is not dict:
        return False
    return set(operational_identity) == _ACTUAL_PILOT_AUTHORITY_FIELDS


def _personal_historical_digests_align(
    admission: Mapping[str, object],
    operational_identity: Mapping[str, object],
) -> bool:
    expected_pairs = (
        (operational_identity.get("output_evidence_sha256"), admission.get("output_evidence_sha256")),
        (admission.get("execution_output_evidence_sha256"), admission.get("output_evidence_sha256")),
        (
            operational_identity.get("runtime_representation_identity_sha256"),
            admission.get("runtime_representation_identity_sha256"),
        ),
        (
            operational_identity.get("source_window_authorization_sha256"),
            admission.get("source_window_authorization_sha256"),
        ),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _check_personal_receipt(admission: Mapping[str, object]) -> None:
    operational_identity = admission.get("operational_authorization")
    if not _has_valid_personal_historical_header(admission, operational_identity):
        raise ValueError("PERSONAL_LOCAL_HISTORICAL_ADMISSION_INVALID")
    assert isinstance(operational_identity, dict)
    top_digest_keys = (
        "output_evidence_sha256",
        "execution_output_evidence_sha256",
        "runtime_representation_identity_sha256",
        "source_window_authorization_sha256",
    )
    for key in top_digest_keys:
        _require_digest(admission.get(key), "PERSONAL_LOCAL_" + key.upper())
    for key in _ACTUAL_PILOT_AUTHORITY_FIELDS - {"authorization_ref"}:
        _require_digest(operational_identity.get(key), "PERSONAL_LOCAL_ORIGINAL_" + key.upper())
    if not _personal_historical_digests_align(admission, operational_identity):
        raise ValueError("PERSONAL_LOCAL_HISTORICAL_EVIDENCE_IDENTITY_MISMATCH")


def _check_actual_pilot_receipt(
    expected_trust: Any,
    admission: Mapping[str, object],
) -> dict[str, object]:
    verified_authority = _verify_actual_pilot_authority(
        expected_trust.operational_authorization, expected_trust.operational_authority_verifier,
    )
    expected_pairs = (
        (admission.get("schema_id"), "vip07.actual-pilot-video-admission-receipt.v1"),
        (admission.get("decision"), "ACTUAL_PILOT_ONLY_ADMITTED"),
        (admission.get("coverage_state"), "COMPLETE"),
        (admission.get("operational_authorization"), verified_authority),
        (
            admission.get("runtime_representation_identity_sha256"),
            verified_authority["runtime_representation_identity_sha256"],
        ),
        (
            admission.get("source_window_authorization_sha256"),
            verified_authority["source_window_authorization_sha256"],
        ),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("VIDEO_ACTUAL_PILOT_ADMISSION_RECEIPT_INVALID")
    _require_digest(admission.get("output_evidence_sha256"), "ACTUAL_PILOT_OUTPUT_EVIDENCE_SHA256")
    _require_digest(
        admission.get("execution_output_evidence_sha256"),
        "ACTUAL_PILOT_EXECUTION_OUTPUT_EVIDENCE_SHA256",
    )
    return verified_authority


def _check_standard_admission_receipt(
    admission: Mapping[str, object],
    expected_mode: str,
) -> None:
    expected = ("vip07.video-admission-receipt.v1", "ADMITTED", "COMPLETE")
    actual = (admission.get("schema_id"), admission.get("decision"), admission.get("coverage_state"))
    if actual != expected or not admission.get("trusted_authorization_ref"):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")
    if expected_mode == "REAL_EG2" and admission.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_ADMISSION_RECEIPT_INVALID")


def _dispatch_mode_receipt_check(
    expected_trust: Any,
    admission: Mapping[str, object],
    flags: _AdmissionModeFlags,
    expected_mode: str,
) -> dict[str, object] | None:
    if flags.actual_pilot:
        return _check_actual_pilot_receipt(expected_trust, admission)
    if flags.personal_local:
        _check_personal_receipt(admission)
        return None
    if flags.pilot:
        _check_pilot_receipt(admission, expected_trust)
        return None
    if flags.allow_provisional:
        _check_provisional_receipt(admission)
        return None
    if flags.allow_ordinary_v2:
        _check_ordinary_receipt(admission)
        return None
    _check_standard_admission_receipt(admission, expected_mode)
    return None


def _validate_admission_receipt_by_mode(
    expected_trust: Any,
    admission: Mapping[str, object],
    flags: _AdmissionModeFlags,
    expected_mode: str,
) -> dict[str, object] | None:
    verified_authority = _dispatch_mode_receipt_check(
        expected_trust, admission, flags, expected_mode,
    )
    requires_auth_ref_str = not any((flags.actual_pilot, flags.personal_local, flags.allow_ordinary_v2))
    if requires_auth_ref_str and type(admission.get("trusted_authorization_ref")) is not str:
        raise ValueError("VIDEO_ADMISSION_RECEIPT_FIELDS_INVALID")
    if type(admission.get("decision")) is not str or type(admission.get("coverage_state")) is not str:
        raise ValueError("VIDEO_ADMISSION_RECEIPT_FIELDS_INVALID")
    return verified_authority
