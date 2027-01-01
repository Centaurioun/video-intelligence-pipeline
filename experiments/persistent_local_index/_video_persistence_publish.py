"""Idempotent admission receipt publication across standard, pilot, real-EG2, and ordinary-v2 modes."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path

from ._video_persistence_constants import (
    _VIDEO_SEAL_RECEIPT_DOMAIN,
    _is_nonempty_str,
    canonical_json_bytes,
    parse_canonical_json,
    _domain_sha,
    _require_digest,
    _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS,
    _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    AdmissionTrustExpectation,
    AdmissionDecision,
    _admission_receipt_sha256,
    _pilot_admission_receipt_sha256,
    _actual_pilot_admission_receipt_sha256,
)
from ._video_persistence_db import _write_new_file
from ._video_persistence_seals import (
    _hash_four_sealed_artifacts,
    _load_and_verify_stored_seal,
)
from ._video_persistence_pilot_reconcile import (
    _verify_actual_pilot_authority,
    _reconcile_persisted_actual_pilot_artifacts,
)
from ._video_persistence_evidence import (
    _validate_real_eg2_representation_preconditions,
    _validate_real_eg2_trust_and_seal_preconditions,
    _identity_matches_real_eg2_profile,
    _OrdinaryV2ProofInputs,
    _verify_ordinary_v2_external_proofs_for_publish,
    _verify_ordinary_v2_candidate_revision,
)

def _require_admitted_decision(decision: object) -> AdmissionDecision:
    if type(decision) is not AdmissionDecision or decision.decision != "ADMITTED":
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    if not _is_nonempty_str(decision.trusted_authorization_ref):
        raise ValueError("VIDEO_ADMISSION_DECISION_INVALID")
    return decision


def _write_idempotent_receipt_or_raise(
    receipt_path: Path,
    payload: bytes,
    conflict_error: Exception,
) -> None:
    if receipt_path.exists():
        if receipt_path.read_bytes() != payload:
            raise conflict_error
    else:
        _write_new_file(receipt_path, payload)


def publish_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    decision: AdmissionDecision,
    expected_trust: AdmissionTrustExpectation,
) -> dict[str, object]:
    from persistent_local_index.storage import WriterLock

    checked_decision = _require_admitted_decision(decision)
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("VIDEO_REAL_MODE_CANNOT_RECEIVE_ORDINARY_ADMISSION")
    if (expected_trust.video_generation_id, expected_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id"),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    _require_digest(expected_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        _load_and_verify_stored_seal(
            paths, seal, expected_trust.video_generation_id, expected_trust.video_revision_id,
        )
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": checked_decision.decision,
            "trusted_authorization_ref": checked_decision.trusted_authorization_ref,
        }
        if _admission_receipt_sha256(receipt) != expected_trust.admission_receipt_sha256:
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt


def record_provisional_real_eg2_qualification(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    trusted_authorization_ref: str,
) -> tuple[dict[str, object], str]:
    """Record a provisional REAL_EG2 qualification receipt; never grants ordinary ADMITTED."""
    from persistent_local_index.storage import WriterLock

    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_PROVISIONAL_REAL_EG2_MODE_REQUIRED")
    if not _is_nonempty_str(trusted_authorization_ref):
        raise ValueError("VIDEO_PROVISIONAL_AUTH_REF_REQUIRED")
    with WriterLock(paths.lock):
        _load_and_verify_stored_seal(paths, seal, str(seal["generation_id"]), str(seal["revision_id"]))
        receipt = {
            "schema_id": "vip07.video-provisional-qualification-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": "PROVISIONAL_QUALIFICATION",
            "trusted_authorization_ref": trusted_authorization_ref,
        }
        payload = canonical_json_bytes(receipt)
        digest = _admission_receipt_sha256(receipt)
        if not paths.admission_receipt.exists():
            _write_new_file(paths.admission_receipt, payload)
        return receipt, digest


def publish_pilot_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    build_authority_sha256: str,
    trusted_authorization_ref: str,
) -> tuple[dict[str, object], str]:
    """Publish a distinct pilot-only receipt after the immutable seal exists."""
    _require_digest(build_authority_sha256, "PILOT_BUILD_AUTHORITY_SHA256")
    if not _is_nonempty_str(trusted_authorization_ref):
        raise ValueError("PILOT_TRUSTED_AUTHORIZATION_REF_INVALID")
    if seal.get("qualification_mode") != "SYNTHETIC":
        raise ValueError("PILOT_ADMISSION_MODEL_FREE_ONLY")
    required = (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)
    if not all(file_path.is_file() for file_path in required):
        raise ValueError("PILOT_ADMISSION_SEALED_ARTIFACTS_MISSING")
    if parse_canonical_json(paths.seal_receipt.read_bytes()) != dict(seal):
        raise ValueError("PILOT_ADMISSION_SEAL_MISMATCH")
    receipt = {
        "schema_id": "vip07.pilot-video-admission-receipt.v1",
        "generation_id": seal["generation_id"],
        "revision_id": seal["revision_id"],
        "build_authority_sha256": build_authority_sha256,
        "artifact_inventory": _hash_four_sealed_artifacts(paths),
        "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "PILOT_ONLY_ADMITTED",
        "trusted_authorization_ref": trusted_authorization_ref,
    }
    digest = _pilot_admission_receipt_sha256(receipt)
    _write_idempotent_receipt_or_raise(
        paths.admission_receipt,
        canonical_json_bytes(receipt),
        ValueError("PILOT_ADMISSION_RECEIPT_CONFLICT"),
    )
    return receipt, digest


def publish_actual_pilot_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    *,
    operational_authorization: object,
    operational_authority_verifier: object,
    output_evidence_sha256: str,
) -> tuple[dict[str, object], str]:
    """Publish actual-pilot admission only after current operational verification."""
    from persistent_local_index.storage import WriterLock

    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("ACTUAL_PILOT_REAL_EG2_MODE_REQUIRED")
    _require_digest(output_evidence_sha256, "ACTUAL_PILOT_OUTPUT_EVIDENCE_SHA256")
    verified = _verify_actual_pilot_authority(operational_authorization, operational_authority_verifier)
    required = (paths.manifest, paths.database, paths.vectors, paths.seal_receipt)
    if not all(file_path.is_file() for file_path in required):
        raise ValueError("ACTUAL_PILOT_SEALED_ARTIFACTS_MISSING")
    with WriterLock(paths.lock):
        inventory, reconciled = _reconcile_persisted_actual_pilot_artifacts(
            paths, seal, verified, output_evidence_sha256,
        )
        receipt = {
            "schema_id": "vip07.actual-pilot-video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "operational_authorization": verified,
            **reconciled,
            "artifact_inventory": inventory,
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE",
            "decision": "ACTUAL_PILOT_ONLY_ADMITTED",
        }
        if set(receipt) != _ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS:
            raise ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_FIELDS_INVALID")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("ACTUAL_PILOT_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt, _actual_pilot_admission_receipt_sha256(receipt)


def publish_real_eg2_video_admission(
    paths: VideoRevisionPaths,
    seal: Mapping[str, object],
    decision: AdmissionDecision,
    expected_trust: AdmissionTrustExpectation,
    *,
    representation_evidence: object,
    expected_profile_fingerprint: str,
) -> tuple[dict[str, object], str]:
    """Explicit generation-level admission for REAL_EG2 video revisions; never promotes provisional."""
    from persistent_local_index.storage import WriterLock

    checked_decision = _require_admitted_decision(decision)
    checked_trust = _validate_real_eg2_trust_and_seal_preconditions(seal, expected_trust)
    checked_rep = _validate_real_eg2_representation_preconditions(
        representation_evidence, expected_profile_fingerprint,
    )
    if (checked_trust.video_generation_id, checked_trust.video_revision_id) != (
        seal.get("generation_id"), seal.get("revision_id"),
    ):
        raise ValueError("VIDEO_ADMISSION_TRUST_IDENTITY_MISMATCH")
    if checked_trust.admission_receipt_sha256 is not None:
        _require_digest(checked_trust.admission_receipt_sha256, "ADMISSION_RECEIPT_SHA256")
    with WriterLock(paths.lock):
        identity = _load_and_verify_stored_seal(
            paths, seal, checked_trust.video_generation_id, checked_trust.video_revision_id,
        )
        if not _identity_matches_real_eg2_profile(identity, checked_rep.profile, expected_profile_fingerprint):
            raise ValueError("VIDEO_REAL_EG2_GENERATION_PROFILE_MISMATCH")
        receipt = {
            "schema_id": "vip07.video-admission-receipt.v1",
            "generation_id": seal["generation_id"],
            "revision_id": seal["revision_id"],
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(dict(seal))),
            "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": seal["coverage_state"],
            "decision": checked_decision.decision,
            "trusted_authorization_ref": checked_decision.trusted_authorization_ref,
            "qualification_mode": "REAL_EG2",
            "profile_fingerprint": expected_profile_fingerprint,
            "qualification_receipt_sha256": checked_rep.expected_receipt_sha256,
        }
        digest = _admission_receipt_sha256(receipt)
        if checked_trust.admission_receipt_sha256 is not None and digest != checked_trust.admission_receipt_sha256:
            raise ValueError("VIDEO_ADMISSION_TRUST_DIGEST_MISMATCH")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            canonical_json_bytes(receipt),
            ValueError("VIDEO_ADMISSION_RECEIPT_CONFLICT"),
        )
        return receipt, digest


def publish_ordinary_v2_video_admission(
    paths: VideoRevisionPaths,
    *,
    commitment: object,
    source_rights: object,
    output_evidence: object,
    source_rights_trust: object,
    output_trust: object,
    source_rights_expected_scope: object,
    output_expected_scope: object,
    now_utc: object,
) -> tuple[dict[str, object], str]:
    """Publish an ordinary V2 receipt only from separately pinned, production proofs."""
    from persistent_local_index.storage import WriterLock
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    inputs = _OrdinaryV2ProofInputs(
        commitment=commitment,
        source_rights=source_rights,
        output_evidence=output_evidence,
        source_rights_trust=source_rights_trust,
        output_trust=output_trust,
        source_rights_expected_scope=source_rights_expected_scope,
        output_expected_scope=output_expected_scope,
        now_utc=now_utc,
    )
    verified_rights, verified_output = _verify_ordinary_v2_external_proofs_for_publish(inputs)
    with WriterLock(paths.lock):
        identity, seal, artifact_inventory = _verify_ordinary_v2_candidate_revision(
            paths, inputs.commitment, verified_rights, verified_output,
        )
        receipt = {
            **{k: v for k, v in inputs.commitment.to_dict().items() if k != "admission_receipt_sha256"},
            "schema_id": "vip07.video-admission-receipt.v2",
            "output_inventory_sha256": verified_output.payload.scope.output_inventory_sha256,
            "artifact_inventory": artifact_inventory,
            "seal_receipt_sha256": _domain_sha(_VIDEO_SEAL_RECEIPT_DOMAIN, canonical_json_bytes(seal)),
            "immutable_manifest_sha256": identity.immutable_manifest_sha256,
            "logical_records_sha256": seal["logical_records_sha256"],
            "coverage_state": "COMPLETE",
            "decision": "ADMITTED",
        }
        if set(receipt) != _ORDINARY_V2_ADMISSION_RECEIPT_FIELDS:
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission receipt schema mismatch")
        payload = canonical_json_bytes(receipt)
        digest = hashlib.sha256(payload).hexdigest()
        if digest != inputs.commitment.admission_receipt_sha256:
            raise OrdinaryV2AdmissionDenied("ordinary V2 receipt digest differs from independent expectation")
        _write_idempotent_receipt_or_raise(
            paths.admission_receipt,
            payload,
            OrdinaryV2AdmissionDenied("ordinary V2 admission receipt conflict"),
        )
        return receipt, digest
