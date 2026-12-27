"""Independent, trust-pinned proof verification for ordinary V2 admission.

This module verifies externally issued source-rights and output-attestation grants.
It does not issue grants or create an admission receipt.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
from pathlib import Path
from typing import Mapping

from gate0.canonical_json import canonical_bytes
from vip_fvs.local_v2_authority import LocalV2TrustSnapshot, _TRUST_SEAL
from vip_fvs.source_authority.contracts import (
    ExpectedGrantScope, GrantPayload, OrdinaryV2OutputAttestationScope, OrdinaryV2OutputAttestationScopeV2,
    OrdinaryV2SourceRightsScope,
)
from vip_fvs.source_authority.verification_policy import VerificationDenied, parse_grant
from vip_fvs.source_authority.verify import verify_grant


_PROOF_SEAL = object()
_ADMISSION_SEAL = object()
_COMMITMENT_FIELDS = frozenset({
    "owner_manifest_sha256", "source_id", "source_revision", "source_rights_grant_sha256",
    "source_rights_issuer_ref", "source_rights_issuer_fingerprint", "source_rights_trust_config_sha256",
    "source_rights_trust_status_sha256", "output_attestation_sha256", "output_issuer_ref",
    "output_issuer_fingerprint", "output_trust_config_sha256", "output_trust_status_sha256",
    "representation_version", "effective_modality_config_sha256", "profile_fingerprint", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
    "package_set_sha256", "index_root_id", "generation_id", "revision_id", "vector_inventory_sha256",
    "admission_receipt_sha256",
})
_COMMITMENT_DIGEST_FIELDS = _COMMITMENT_FIELDS - {
    "source_id", "source_revision", "source_rights_issuer_ref", "output_issuer_ref",
    "representation_version", "model_revision", "index_root_id", "generation_id", "revision_id",
}


class OrdinaryV2AdmissionDenied(ValueError):
    """Ordinary V2 admission proof failed its independent trust boundary."""


@dataclass(frozen=True)
class VerifiedSourceRights:
    payload: GrantPayload
    envelope_sha256: str
    trust_config_sha256: str
    status_sha256: str
    test_only: bool
    _seal: object = field(default=None, repr=False, compare=False)
    envelope_bytes: bytes = field(default=b"", repr=False, compare=False)
    _trust_snapshot: LocalV2TrustSnapshot = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if (self._seal is not _PROOF_SEAL or type(self.payload.scope) is not OrdinaryV2SourceRightsScope
                or type(self.envelope_bytes) is not bytes
                or hashlib.sha256(self.envelope_bytes).hexdigest() != self.envelope_sha256
                or type(self._trust_snapshot) is not LocalV2TrustSnapshot
                or self._trust_snapshot._seal is not _TRUST_SEAL
                or self._trust_snapshot.purpose != "ORDINARY_V2_SOURCE_RIGHTS"
                or self._trust_snapshot.config_sha256 != self.trust_config_sha256
                or self._trust_snapshot.status_sha256 != self.status_sha256):
            raise TypeError("source-rights proof is not verifier-issued")


@dataclass(frozen=True)
class VerifiedOrdinaryV2OutputEvidence:
    payload: GrantPayload
    envelope_sha256: str
    trust_config_sha256: str
    status_sha256: str
    test_only: bool
    _seal: object = field(default=None, repr=False, compare=False)
    envelope_bytes: bytes = field(default=b"", repr=False, compare=False)

    def __post_init__(self) -> None:
        if (self._seal is not _PROOF_SEAL or type(self.payload.scope) not in (
                    OrdinaryV2OutputAttestationScope, OrdinaryV2OutputAttestationScopeV2,
                )
                or type(self.envelope_bytes) is not bytes
                or hashlib.sha256(self.envelope_bytes).hexdigest() != self.envelope_sha256):
            raise TypeError("ordinary V2 output evidence is not verifier-issued")


@dataclass(frozen=True)
class OrdinaryV2AdmissionCommitmentV1:
    """Independent, acyclic expected values frozen outside builder-controlled index artifacts."""

    owner_manifest_sha256: str
    source_id: str
    source_revision: str
    source_rights_grant_sha256: str
    source_rights_issuer_ref: str
    source_rights_issuer_fingerprint: str
    source_rights_trust_config_sha256: str
    source_rights_trust_status_sha256: str
    output_attestation_sha256: str
    output_issuer_ref: str
    output_issuer_fingerprint: str
    output_trust_config_sha256: str
    output_trust_status_sha256: str
    representation_version: str
    effective_modality_config_sha256: str
    profile_fingerprint: str
    model_revision: str
    model_inventory_sha256: str
    weights_sha256: str
    processor_digest: str
    runtime_lock_sha256: str
    package_set_sha256: str
    index_root_id: str
    generation_id: str
    revision_id: str
    vector_inventory_sha256: str
    admission_receipt_sha256: str

    @classmethod
    def from_mapping(cls, value: object) -> "OrdinaryV2AdmissionCommitmentV1":
        if not isinstance(value, Mapping) or set(value) != _COMMITMENT_FIELDS:
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission expectation fields are not closed")
        if any(type(value[name]) is not str or not value[name] for name in _COMMITMENT_FIELDS - _COMMITMENT_DIGEST_FIELDS):
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission identity fields are invalid")
        if any(type(value[name]) is not str or len(value[name]) != 64
               or any(char not in "0123456789abcdef" for char in value[name])
               for name in _COMMITMENT_DIGEST_FIELDS):
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission digest is invalid")
        if value["representation_version"] != "direct-modality-v2":
            raise OrdinaryV2AdmissionDenied("ordinary V2 admission requires direct-modality-v2")
        index_root = value["index_root_id"]
        if (type(index_root) is not str or not Path(index_root).is_absolute()
                or str(Path(index_root)) != index_root
                or any(part in {".", ".."} for part in Path(index_root).parts)):
            raise OrdinaryV2AdmissionDenied("ordinary V2 commitment requires a canonical absolute index root")
        return cls(**dict(value))

    def to_dict(self) -> dict[str, str]:
        return {name: getattr(self, name) for name in _COMMITMENT_FIELDS}


@dataclass(frozen=True)
class VerifiedOrdinaryV2AdmissionCapability:
    snapshot_sha256: str
    admission_commitment_sha256: str
    generation_id: str
    revision_id: str
    _seal: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._seal is not _ADMISSION_SEAL:
            raise TypeError("ordinary V2 admission capability is reader-issued")


def _verify_external_proof(
    envelope_bytes: bytes,
    *, expected_sha256: str,
    expected_trust_config_sha256: str,
    expected_status_sha256: str,
    expected_scope: ExpectedGrantScope,
    trust: LocalV2TrustSnapshot,
    now_utc: datetime,
    purpose: str,
    scope_type: type,
) -> tuple[GrantPayload, str]:
    if type(envelope_bytes) is not bytes:
        raise OrdinaryV2AdmissionDenied("signed proof must be canonical bytes")
    if type(trust) is not LocalV2TrustSnapshot or trust._seal is not _TRUST_SEAL:
        raise OrdinaryV2AdmissionDenied("proof trust must be independently verified")
    if trust.purpose != purpose:
        raise OrdinaryV2AdmissionDenied("proof trust is pinned for a different purpose")
    if (type(expected_trust_config_sha256) is not str or trust.config_sha256 != expected_trust_config_sha256
            or type(expected_status_sha256) is not str or trust.status_sha256 != expected_status_sha256):
        raise OrdinaryV2AdmissionDenied("proof trust/status digest mismatch")
    if type(now_utc) is not datetime or now_utc.tzinfo is None or now_utc.utcoffset() is None:
        raise OrdinaryV2AdmissionDenied("proof use time must be timezone-aware")
    now = now_utc.astimezone(timezone.utc)
    if now >= trust.valid_until:
        raise OrdinaryV2AdmissionDenied("proof trust/status snapshot expired")
    if type(expected_sha256) is not str or hashlib.sha256(envelope_bytes).hexdigest() != expected_sha256:
        raise OrdinaryV2AdmissionDenied("proof envelope digest mismatch")
    if type(expected_scope) is not ExpectedGrantScope or expected_scope.purpose != purpose:
        raise OrdinaryV2AdmissionDenied("external expected scope is not purpose-pinned")
    allowed_scope_types = ((OrdinaryV2OutputAttestationScope, OrdinaryV2OutputAttestationScopeV2)
                           if purpose == "ORDINARY_V2_OUTPUT_ATTESTATION" else (scope_type,))
    if (expected_scope.operations != (purpose,) or type(expected_scope.scope) not in allowed_scope_types):
        raise OrdinaryV2AdmissionDenied("external expected scope has an incompatible closed type")
    try:
        envelope = parse_grant(envelope_bytes)
        if envelope.to_bytes() != envelope_bytes:
            raise OrdinaryV2AdmissionDenied("proof envelope is not canonically encoded")
        payload = verify_grant(envelope_bytes, trust.trust_store, now, expected_scope).payload
        if payload.boundary != "LOCAL_ONLY":
            raise OrdinaryV2AdmissionDenied("proof boundary must be local")
        if payload.grant_id in trust.revoked_grant_ids:
            raise OrdinaryV2AdmissionDenied("proof grant is revoked")
        return payload, hashlib.sha256(envelope_bytes).hexdigest()
    except (VerificationDenied, TypeError, ValueError) as exc:
        if isinstance(exc, OrdinaryV2AdmissionDenied):
            raise
        raise OrdinaryV2AdmissionDenied("signed ordinary V2 proof verification failed") from exc


def verify_ordinary_v2_source_rights(
    envelope_bytes: bytes,
    *, expected_sha256: str,
    expected_trust_config_sha256: str,
    expected_status_sha256: str,
    expected_scope: ExpectedGrantScope,
    trust: LocalV2TrustSnapshot,
    now_utc: datetime,
) -> VerifiedSourceRights:
    payload, digest = _verify_external_proof(
        envelope_bytes, expected_sha256=expected_sha256,
        expected_trust_config_sha256=expected_trust_config_sha256,
        expected_status_sha256=expected_status_sha256, expected_scope=expected_scope,
        trust=trust, now_utc=now_utc, purpose="ORDINARY_V2_SOURCE_RIGHTS",
        scope_type=OrdinaryV2SourceRightsScope,
    )
    return VerifiedSourceRights(
        payload, digest, trust.config_sha256, trust.status_sha256, trust.test_only, _PROOF_SEAL, envelope_bytes, trust,
    )


def verify_ordinary_v2_output_attestation(
    envelope_bytes: bytes,
    *, expected_sha256: str,
    expected_trust_config_sha256: str,
    expected_status_sha256: str,
    expected_scope: ExpectedGrantScope,
    trust: LocalV2TrustSnapshot,
    now_utc: datetime,
) -> VerifiedOrdinaryV2OutputEvidence:
    if (type(expected_scope) is not ExpectedGrantScope
            or type(expected_scope.scope) not in (
                OrdinaryV2OutputAttestationScope, OrdinaryV2OutputAttestationScopeV2,
            )):
        raise OrdinaryV2AdmissionDenied("output attestation expected scope is not a supported closed version")
    payload, digest = _verify_external_proof(
        envelope_bytes, expected_sha256=expected_sha256,
        expected_trust_config_sha256=expected_trust_config_sha256,
        expected_status_sha256=expected_status_sha256, expected_scope=expected_scope,
        trust=trust, now_utc=now_utc, purpose="ORDINARY_V2_OUTPUT_ATTESTATION",
        scope_type=type(expected_scope.scope),
    )
    return VerifiedOrdinaryV2OutputEvidence(
        payload, digest, trust.config_sha256, trust.status_sha256, trust.test_only, _PROOF_SEAL, envelope_bytes,
    )


def require_ordinary_v2_proof_chain(
    source_rights: VerifiedSourceRights,
    output_evidence: VerifiedOrdinaryV2OutputEvidence,
    *, expected_owner_manifest_sha256: str, expected_source_id: str,
    expected_source_revision: str, expected_source_sha256: str,
) -> None:
    """Bind independently verified output to the exact rights grant and owner scope."""
    if (type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL
            or type(output_evidence) is not VerifiedOrdinaryV2OutputEvidence
            or output_evidence._seal is not _PROOF_SEAL):
        raise OrdinaryV2AdmissionDenied("ordinary V2 proof chain requires verifier-issued proofs")
    rights = source_rights.payload.scope
    output = output_evidence.payload.scope
    if "LOCAL_VIDEO_SEARCH" not in rights.permitted_operations:
        raise OrdinaryV2AdmissionDenied("source-rights grant does not permit local video search")
    if (not all(type(value) is str and value for value in (
            expected_owner_manifest_sha256, expected_source_id, expected_source_revision, expected_source_sha256))
            or rights.owner_manifest_sha256 != expected_owner_manifest_sha256
            or output.owner_manifest_sha256 != expected_owner_manifest_sha256
            or (rights.source_id, rights.source_revision, rights.source_sha256)
            != (expected_source_id, expected_source_revision, expected_source_sha256)
            or (output.source_id, output.source_revision, output.source_rights_grant_sha256)
            != (rights.source_id, rights.source_revision, source_rights.envelope_sha256)):
        raise OrdinaryV2AdmissionDenied("ordinary V2 rights/output commitments are not acyclic and aligned")


def _is_authenticated_video_revision(snapshot: object) -> bool:
    from persistent_local_index.video_persistence import (
        AdmittedVideoRevisionHandle, AdmittedVideoRevisionSnapshot,
        _ADMITTED_VIDEO_HANDLE_SEAL, _ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )

    if type(snapshot) is AdmittedVideoRevisionSnapshot:
        return snapshot._seal is _ADMITTED_VIDEO_SNAPSHOT_SEAL
    if type(snapshot) is AdmittedVideoRevisionHandle:
        return snapshot._seal is _ADMITTED_VIDEO_HANDLE_SEAL and not snapshot.is_closed
    return False


def issue_ordinary_v2_admission_capability(
    snapshot: object,
    *, commitment: OrdinaryV2AdmissionCommitmentV1,
    source_rights: VerifiedSourceRights,
    output_evidence: VerifiedOrdinaryV2OutputEvidence,
) -> VerifiedOrdinaryV2AdmissionCapability:
    """Bind ordinary independently verified proofs to one authentic V2 snapshot or handle."""
    from persistent_local_index.video_persistence import _authenticated_snapshot_digest

    if (not _is_authenticated_video_revision(snapshot)
            or type(commitment) is not OrdinaryV2AdmissionCommitmentV1):
        raise OrdinaryV2AdmissionDenied("ordinary V2 capability requires an internally authenticated snapshot")
    if source_rights.test_only or output_evidence.test_only:
        raise OrdinaryV2AdmissionDenied("test-only grants cannot establish ordinary V2 admission")
    require_ordinary_v2_commitment_matches_proofs(commitment, source_rights, output_evidence)
    rights = source_rights.payload.scope
    output = output_evidence.payload.scope
    expected = commitment.to_dict()
    artifact_inventory = {
        key: snapshot.artifact_commitments.get(key)
        for key in ("manifest", "database", "vectors", "seal")
    }
    if any(type(value) is not str or len(value) != 64 for value in artifact_inventory.values()):
        raise OrdinaryV2AdmissionDenied("authenticated V2 snapshot lacks complete artifact inventory")
    if (hashlib.sha256(canonical_bytes(artifact_inventory)).hexdigest() != output.output_inventory_sha256
            or snapshot.artifact_commitments.get("seal") != output.seal_sha256
            or snapshot.runtime_identity != output.profile_fingerprint):
        raise OrdinaryV2AdmissionDenied("signed output attestation does not match authenticated snapshot")
    if (snapshot.generation_id != commitment.generation_id or snapshot.revision_id != commitment.revision_id
            or snapshot.generation.get("admission_receipt_schema_id") != "vip07.video-admission-receipt.v2"
            or snapshot.artifact_commitments.get("vectors") != commitment.vector_inventory_sha256
            or snapshot.artifact_commitments.get("admission") != commitment.admission_receipt_sha256):
        raise OrdinaryV2AdmissionDenied("snapshot is legacy, pilot, stale, or differs from ordinary V2 commitment")
    actual_snapshot_sha256 = _authenticated_snapshot_digest(snapshot)
    if snapshot.authentication_sha256 != actual_snapshot_sha256:
        raise OrdinaryV2AdmissionDenied("ordinary V2 snapshot authentication digest mismatch")
    require_ordinary_v2_proof_chain(
        source_rights, output_evidence,
        expected_owner_manifest_sha256=commitment.owner_manifest_sha256,
        expected_source_id=commitment.source_id,
        expected_source_revision=commitment.source_revision,
        expected_source_sha256=rights.source_sha256,
    )
    return VerifiedOrdinaryV2AdmissionCapability(
        actual_snapshot_sha256,
        hashlib.sha256(b"VIP07:ORDINARY-V2-ADMISSION-COMMITMENT:v1\x00" + canonical_bytes(expected)).hexdigest(),
        commitment.generation_id, commitment.revision_id, _ADMISSION_SEAL,
    )


def require_ordinary_v2_commitment_matches_proofs(
    commitment: OrdinaryV2AdmissionCommitmentV1,
    source_rights: VerifiedSourceRights,
    output_evidence: VerifiedOrdinaryV2OutputEvidence,
) -> None:
    if (type(commitment) is not OrdinaryV2AdmissionCommitmentV1
            or type(source_rights) is not VerifiedSourceRights or source_rights._seal is not _PROOF_SEAL
            or type(output_evidence) is not VerifiedOrdinaryV2OutputEvidence
            or output_evidence._seal is not _PROOF_SEAL):
        raise OrdinaryV2AdmissionDenied("ordinary V2 commitment comparison requires verified claims")
    rights = source_rights.payload.scope
    output = output_evidence.payload.scope
    expected = commitment.to_dict()
    proof_values = {
        "owner_manifest_sha256": rights.owner_manifest_sha256,
        "source_id": rights.source_id, "source_revision": rights.source_revision,
        "source_rights_grant_sha256": source_rights.envelope_sha256,
        "source_rights_issuer_ref": source_rights.payload.issuer_ref,
        "source_rights_issuer_fingerprint": source_rights.payload.issuer_fingerprint,
        "source_rights_trust_config_sha256": source_rights.trust_config_sha256,
        "source_rights_trust_status_sha256": source_rights.status_sha256,
        "output_attestation_sha256": output_evidence.envelope_sha256,
        "output_issuer_ref": output_evidence.payload.issuer_ref,
        "output_issuer_fingerprint": output_evidence.payload.issuer_fingerprint,
        "output_trust_config_sha256": output_evidence.trust_config_sha256,
        "output_trust_status_sha256": output_evidence.status_sha256,
        "representation_version": output.representation_version,
        "effective_modality_config_sha256": output.effective_modality_config_sha256,
        "profile_fingerprint": output.profile_fingerprint,
        "model_inventory_sha256": output.model_inventory_sha256,
        "weights_sha256": output.weights_sha256,
        "processor_digest": output.processor_digest,
        "runtime_lock_sha256": output.runtime_lock_sha256,
        "generation_id": output.generation_id, "revision_id": output.revision_id,
    }
    if any(expected[key] != value for key, value in proof_values.items()):
        raise OrdinaryV2AdmissionDenied("ordinary V2 admission commitment differs from signed proofs")
    require_ordinary_v2_proof_chain(
        source_rights, output_evidence,
        expected_owner_manifest_sha256=commitment.owner_manifest_sha256,
        expected_source_id=commitment.source_id,
        expected_source_revision=commitment.source_revision,
        expected_source_sha256=rights.source_sha256,
    )


def require_ordinary_v2_admission_capability(
    snapshot: object, capability: VerifiedOrdinaryV2AdmissionCapability,
) -> None:
    from persistent_local_index.video_persistence import _authenticated_snapshot_digest

    if (not _is_authenticated_video_revision(snapshot)
            or type(capability) is not VerifiedOrdinaryV2AdmissionCapability
            or capability._seal is not _ADMISSION_SEAL
            or capability.snapshot_sha256 != _authenticated_snapshot_digest(snapshot)
            or (capability.generation_id, capability.revision_id) != (snapshot.generation_id, snapshot.revision_id)):
        raise OrdinaryV2AdmissionDenied("ordinary V2 admission capability does not authorize this snapshot")


__all__ = [
    "OrdinaryV2AdmissionDenied", "VerifiedSourceRights", "VerifiedOrdinaryV2OutputEvidence",
    "verify_ordinary_v2_source_rights", "verify_ordinary_v2_output_attestation",
    "require_ordinary_v2_proof_chain", "OrdinaryV2AdmissionCommitmentV1",
    "VerifiedOrdinaryV2AdmissionCapability", "issue_ordinary_v2_admission_capability",
    "require_ordinary_v2_admission_capability", "require_ordinary_v2_commitment_matches_proofs",
]
