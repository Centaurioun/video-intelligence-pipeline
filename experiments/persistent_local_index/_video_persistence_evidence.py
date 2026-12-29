"""Ordinary build evidence, real-EG2 preconditions, and ordinary-v2 external proof verification."""

from __future__ import annotations

import hashlib
import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from pathlib import Path

from ._video_persistence_constants import (
    canonical_json_bytes,
    parse_canonical_json,
    _require_digest,
)
from ._video_persistence_types import (
    VideoRevisionPaths,
    VideoIdentity,
    _ordinary_build_reservation_locators,
    AdmissionTrustExpectation,
)
from ._video_persistence_db import _identity_from_persisted
from ._video_persistence_seals import _validate_seal_payload

def _read_build_evidence_file(path: Path) -> bytes:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ValueError("ORDINARY_BUILD_EVIDENCE_NOT_REGULAR")
        chunks: list[bytes] = []
        while chunk := os.read(fd, 1024 * 1024):
            chunks.append(chunk)
        after = os.fstat(fd)
        before_sig = (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
        after_sig = (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
        if before_sig != after_sig:
            raise ValueError("ORDINARY_BUILD_EVIDENCE_CHANGED_DURING_READ")
        return b"".join(chunks)
    finally:
        os.close(fd)


def _ordinary_evidence_matches_output_scope(
    evidence: Any,
    output_scope: Any,
    source_rights: Any,
    digests: tuple[str, str],
) -> bool:
    expected_inventory_sha, seal_raw_sha = digests
    record = dict(evidence.to_mapping())
    expected_pairs = (
        (evidence.sha256, output_scope.build_evidence_sha256),
        (record["classification"], "OPERATIONAL"),
        (record["terminal_disposition"], "SUCCEEDED"),
        (record["constructor_count"], 1),
        (record["source_id"], output_scope.source_id),
        (record["source_revision"], output_scope.source_revision),
        (record["source_rights_sha256"], output_scope.source_rights_grant_sha256),
        (record["source_rights_trust_config_sha256"], source_rights.trust_config_sha256),
        (record["source_rights_trust_status_sha256"], source_rights.status_sha256),
        (record["attempt_id"], output_scope.build_attempt_id),
        (record["generation_id"], output_scope.generation_id),
        (record["revision_id"], output_scope.revision_id),
        (record["output_inventory_sha256"], output_scope.output_inventory_sha256),
        (record["output_inventory_sha256"], expected_inventory_sha),
        (record["seal_raw_sha256"], output_scope.seal_sha256),
        (record["seal_raw_sha256"], seal_raw_sha),
        (record["model_inventory_sha256"], output_scope.model_inventory_sha256),
        (record["weights_sha256"], output_scope.weights_sha256),
        (record["processor_digest"], output_scope.processor_digest),
        (record["runtime_lock_sha256"], output_scope.runtime_lock_sha256),
        (record["effective_modality_config_sha256"], output_scope.effective_modality_config_sha256),
        (record["video_profile_fingerprint"], output_scope.profile_fingerprint),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _verify_ordinary_reservation_and_claim_records(record: Mapping[str, Any]) -> None:
    from vip_fvs.ordinary_v2_build_authority import _RESERVATION_ROOT, _checked_reservation_root

    reservation_root = _checked_reservation_root(_RESERVATION_ROOT, create=False)
    reservation_id = record["derived_reservation_id"]
    reservation_path, claim_path = _ordinary_build_reservation_locators(reservation_root, reservation_id)
    reservation_raw = _read_build_evidence_file(reservation_path)
    claim_raw = _read_build_evidence_file(claim_path)
    reservation_record = parse_canonical_json(reservation_raw)
    claim_record = parse_canonical_json(claim_raw)
    expected_reservation = {
        "schema_id": "vip07.ordinary_v2_build_reservation.v1",
        "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id,
        "signed_reservation_id": record["signed_reservation_id"],
        "release_sha256": record["release_sha256"],
        "trust_config_sha256": record["build_trust_config_sha256"],
        "status_sha256": record["build_trust_status_sha256"],
        "attempt_id": record["attempt_id"],
        "issuer_ref": reservation_record.get("issuer_ref"),
        "grant_id": reservation_record.get("grant_id"),
        "reserved_at": reservation_record.get("reserved_at"),
        "test_only": False,
    }
    expected_claim = {
        "schema_id": "vip07.ordinary_v2_build_constructor_claim.v1",
        "purpose": "ORDINARY_V2_BUILD",
        "reservation_id": reservation_id,
        "release_sha256": record["release_sha256"],
        "attempt_id": record["attempt_id"],
        "binding_sha256": record["precall_binding_sha256"],
        "claimed_at": claim_record.get("claimed_at"),
        "test_only": False,
    }
    expected_pairs = (
        (record["reservation_record_sha256"], hashlib.sha256(reservation_raw).hexdigest()),
        (record["constructor_claim_sha256"], hashlib.sha256(claim_raw).hexdigest()),
        (reservation_record, expected_reservation),
        (claim_record, expected_claim),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise ValueError("ORDINARY_BUILD_RESERVATION_OR_CONSTRUCTOR_CLAIM_MISMATCH")


@dataclass(frozen=True)
class _OrdinaryBuildEvidenceInputs:
    output_scope: object
    artifact_inventory: Mapping[str, str]
    seal_bytes: bytes
    source_rights: object


def _verify_persisted_ordinary_build_evidence(
    paths: VideoRevisionPaths,
    inputs: _OrdinaryBuildEvidenceInputs,
) -> None:
    """Reconcile versioned signed evidence to its exact persisted BUILD chain."""
    from vip_fvs.ordinary_v2_admission import VerifiedSourceRights, _PROOF_SEAL
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from vip_fvs.source_authority.contracts import OrdinaryV2OutputAttestationScopeV2

    if type(inputs.output_scope) is not OrdinaryV2OutputAttestationScopeV2:
        raise ValueError("ORDINARY_BUILD_OUTPUT_REQUIRES_VERSIONED_ATTESTATION")
    if type(inputs.source_rights) is not VerifiedSourceRights or inputs.source_rights._seal is not _PROOF_SEAL:
        raise ValueError("ORDINARY_BUILD_SOURCE_RIGHTS_PROOF_INVALID")
    if inputs.source_rights.test_only:
        raise ValueError("ORDINARY_BUILD_SOURCE_RIGHTS_PROOF_INVALID")
    raw = _read_build_evidence_file(paths.root / "ordinary-build-evidence.json")
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(parse_canonical_json(raw))
    digests = (
        hashlib.sha256(canonical_json_bytes(dict(inputs.artifact_inventory))).hexdigest(),
        hashlib.sha256(inputs.seal_bytes).hexdigest(),
    )
    if not _ordinary_evidence_matches_output_scope(evidence, inputs.output_scope, inputs.source_rights, digests):
        raise ValueError("ORDINARY_BUILD_EVIDENCE_SCOPE_OR_OUTPUT_MISMATCH")
    _verify_ordinary_reservation_and_claim_records(dict(evidence.to_mapping()))


def _validate_real_eg2_representation_preconditions(
    representation_evidence: object,
    expected_profile_fingerprint: str,
) -> Any:
    from vip_fvs.local_semantic import RealEG2Profile
    from vip_fvs.representation_admission import (
        AdmissionDisposition,
        RealEG2RepresentationEvidence,
        decide_real_eg2_representation_admission,
    )

    if type(representation_evidence) is not RealEG2RepresentationEvidence:
        raise ValueError("REAL_EG2_REPRESENTATION_EVIDENCE_REQUIRED")
    profile = representation_evidence.profile
    if type(profile) is not RealEG2Profile or profile.representation_kind != "VIDEO_WINDOW":
        raise ValueError("REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED")
    _require_digest(expected_profile_fingerprint, "REAL_EG2_PROFILE_FINGERPRINT")
    if (
        representation_evidence.expected_profile_fingerprint != expected_profile_fingerprint
        or profile.profile_fingerprint != expected_profile_fingerprint
    ):
        raise ValueError("VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    rep_decision = decide_real_eg2_representation_admission(representation_evidence)
    if rep_decision.disposition != AdmissionDisposition.VERIFIED_REUSE:
        raise ValueError(f"REAL_EG2_REPRESENTATION_NOT_VERIFIED:{rep_decision.reason}")
    _require_digest(
        representation_evidence.expected_receipt_sha256,
        "REAL_EG2_QUALIFICATION_RECEIPT_SHA256",
    )
    return representation_evidence


def _validate_real_eg2_trust_and_seal_preconditions(
    seal: Mapping[str, object],
    expected_trust: object,
) -> AdmissionTrustExpectation:
    if type(expected_trust) is not AdmissionTrustExpectation:
        raise ValueError("VIDEO_ADMISSION_TRUST_EXPECTATION_REQUIRED")
    if getattr(expected_trust, "provisional_qualification", False):
        raise ValueError("VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED")
    if getattr(expected_trust, "expected_qualification_mode", None) != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_ADMISSION_MODE_REQUIRED")
    if seal.get("qualification_mode") != "REAL_EG2":
        raise ValueError("VIDEO_REAL_EG2_MODE_REQUIRED")
    return expected_trust


def _identity_matches_real_eg2_profile(
    identity: VideoIdentity,
    profile: Any,
    expected_profile_fingerprint: str,
) -> bool:
    expected_pairs = (
        (identity.generation.get("runtime_identity"), expected_profile_fingerprint),
        (identity.space.get("model_identity"), profile.model_identity),
        (identity.space.get("processor_identity"), profile.processor_identity),
        (identity.space.get("encoder_contract_id"), profile.encoder_contract_id),
        (identity.space.get("dimension"), profile.dimension),
        (identity.space.get("normalization_tolerance"), profile.normalization_tolerance),
    )
    return all(actual == expected for actual, expected in expected_pairs)


@dataclass(frozen=True)
class _OrdinaryV2ProofInputs:
    commitment: Any
    source_rights: Any
    output_evidence: Any
    source_rights_trust: object
    output_trust: object
    source_rights_expected_scope: object
    output_expected_scope: object
    now_utc: object


def _require_ordinary_v2_proof_types(
    inputs: _OrdinaryV2ProofInputs,
    denied_message: str,
) -> None:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionCommitmentV1,
        OrdinaryV2AdmissionDenied,
        VerifiedOrdinaryV2OutputEvidence,
        VerifiedSourceRights,
    )

    if type(inputs.commitment) is not OrdinaryV2AdmissionCommitmentV1:
        raise OrdinaryV2AdmissionDenied(denied_message)
    if type(inputs.source_rights) is not VerifiedSourceRights:
        raise OrdinaryV2AdmissionDenied(denied_message)
    if type(inputs.output_evidence) is not VerifiedOrdinaryV2OutputEvidence:
        raise OrdinaryV2AdmissionDenied(denied_message)


def _verify_ordinary_v2_envelopes(inputs: _OrdinaryV2ProofInputs) -> tuple[Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        verify_ordinary_v2_output_attestation,
        verify_ordinary_v2_source_rights,
    )

    commitment = inputs.commitment
    verified_rights = verify_ordinary_v2_source_rights(
        inputs.source_rights.envelope_bytes,
        expected_sha256=commitment.source_rights_grant_sha256,
        expected_trust_config_sha256=commitment.source_rights_trust_config_sha256,
        expected_status_sha256=commitment.source_rights_trust_status_sha256,
        expected_scope=inputs.source_rights_expected_scope,
        trust=inputs.source_rights_trust,
        now_utc=inputs.now_utc,
    )
    verified_output = verify_ordinary_v2_output_attestation(
        inputs.output_evidence.envelope_bytes,
        expected_sha256=commitment.output_attestation_sha256,
        expected_trust_config_sha256=commitment.output_trust_config_sha256,
        expected_status_sha256=commitment.output_trust_status_sha256,
        expected_scope=inputs.output_expected_scope,
        trust=inputs.output_trust,
        now_utc=inputs.now_utc,
    )
    return verified_rights, verified_output


def _verify_ordinary_v2_external_proofs_for_publish(
    inputs: _OrdinaryV2ProofInputs,
) -> tuple[Any, Any]:
    from vip_fvs.ordinary_v2_admission import (
        OrdinaryV2AdmissionDenied,
        require_ordinary_v2_commitment_matches_proofs,
    )

    _require_ordinary_v2_proof_types(
        inputs, "ordinary V2 admission requires verifier-issued external proofs",
    )
    if inputs.source_rights.test_only or inputs.output_evidence.test_only:
        raise OrdinaryV2AdmissionDenied("test-only proofs cannot publish ordinary V2 admission")
    commitment = inputs.commitment
    if (
        inputs.source_rights.envelope_sha256 != commitment.source_rights_grant_sha256
        or inputs.output_evidence.envelope_sha256 != commitment.output_attestation_sha256
    ):
        raise OrdinaryV2AdmissionDenied("ordinary V2 proof digest differs from independent expectation")
    verified_rights, verified_output = _verify_ordinary_v2_envelopes(inputs)
    require_ordinary_v2_commitment_matches_proofs(commitment, verified_rights, verified_output)
    if verified_rights.test_only or verified_output.test_only:
        raise OrdinaryV2AdmissionDenied("test-only trust cannot publish ordinary V2 admission")
    return verified_rights, verified_output


def _require_canonical_ordinary_v2_index_root(
    paths: VideoRevisionPaths,
    expected_root_id: str,
    mismatch_message: str,
) -> Path:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    index_root = paths.root.parents[2]
    try:
        canonical_index_root = index_root.resolve(strict=True)
    except OSError as exc:
        raise OrdinaryV2AdmissionDenied("ordinary V2 index root is unavailable") from exc
    if str(index_root) != str(canonical_index_root) or str(canonical_index_root) != expected_root_id:
        raise OrdinaryV2AdmissionDenied(mismatch_message)
    return canonical_index_root


def _verify_ordinary_v2_candidate_revision(
    paths: VideoRevisionPaths,
    commitment: Any,
    verified_rights: Any,
    verified_output: Any,
) -> tuple[VideoIdentity, dict[str, object], dict[str, str]]:
    from vip_fvs.ordinary_v2_admission import OrdinaryV2AdmissionDenied

    stored_seal_bytes = paths.seal_receipt.read_bytes()
    seal = parse_canonical_json(stored_seal_bytes)
    identity = _identity_from_persisted(paths, commitment.generation_id, commitment.revision_id)
    _require_canonical_ordinary_v2_index_root(
        paths, commitment.index_root_id, "candidate is not the exact ordinary V2 video revision",
    )
    is_v2_real_eg2 = (
        identity.generation.get("qualification_mode") == "REAL_EG2"
        and identity.generation.get("admission_receipt_schema_id") == "vip07.video-admission-receipt.v2"
    )
    if not is_v2_real_eg2:
        raise OrdinaryV2AdmissionDenied("candidate is not the exact ordinary V2 video revision")
    _validate_seal_payload(paths, identity, seal)
    artifact_inventory = {
        "manifest": hashlib.sha256(paths.manifest.read_bytes()).hexdigest(),
        "database": hashlib.sha256(paths.database.read_bytes()).hexdigest(),
        "vectors": hashlib.sha256(paths.vectors.read_bytes()).hexdigest(),
        "seal": hashlib.sha256(stored_seal_bytes).hexdigest(),
    }
    output_scope = verified_output.payload.scope
    inventory_digest = hashlib.sha256(canonical_json_bytes(artifact_inventory)).hexdigest()
    expected_pairs = (
        (inventory_digest, output_scope.output_inventory_sha256),
        (artifact_inventory["seal"], output_scope.seal_sha256),
        (artifact_inventory["vectors"], commitment.vector_inventory_sha256),
        ((identity.video_generation_id, identity.video_revision_id), (commitment.generation_id, commitment.revision_id)),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        raise OrdinaryV2AdmissionDenied("sealed ordinary V2 artifacts differ from signed output evidence")
    try:
        _verify_persisted_ordinary_build_evidence(
            paths,
            _OrdinaryBuildEvidenceInputs(
                output_scope=output_scope,
                artifact_inventory=artifact_inventory,
                seal_bytes=stored_seal_bytes,
                source_rights=verified_rights,
            ),
        )
    except (OSError, TypeError, ValueError) as exc:
        raise OrdinaryV2AdmissionDenied(
            "ordinary V2 BUILD completion evidence is missing or mismatched"
        ) from exc
    return identity, seal, artifact_inventory
