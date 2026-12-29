"""Shared signing fixtures and payload builders for pinned trust window unit tests."""
from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
from typing import Any, Mapping

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import pilot_operational_status as status_mod
from vip_fvs import pilot_trust_config as trust_mod
from vip_fvs._pilot_authority_common import (
    PILOT_OPERATIONAL_RELEASE_DOMAIN,
    PILOT_OPERATIONAL_RELEASE_SCHEMA,
    PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN,
)
from vip_fvs.pilot_operational_status import (
    STATUS_DOMAIN,
    STATUS_SCHEMA,
    status_snapshot_sha256,
)
from vip_fvs.pilot_trust_config import (
    HELPER_PATH,
    OWNER_LOCAL_CONFIG_SCHEMA,
    ROLE_CONFIG_SCOPE,
    VerifiedOperationalTrustConfig,
    parse_operational_trust_config,
)
from vip_fvs.source_authority.contracts import ALGORITHM, TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

HEX_A = "a" * 64
HEX_B = "b" * 64
HEX_C = "c" * 64
HEX_D = "d" * 64
SHA1_HEX = "1" * 40


class InMemoryP256Verifier:
    """Deterministic ECDSA P-256 verifier for model-free unit tests."""

    def verify(self, public_key_bytes: bytes, message: bytes, signature: bytes) -> bool:
        public_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public_key_bytes)
        public_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        return True


class SignerFixture:
    """In-memory P-256 keypair and canonical envelope signer."""

    def __init__(self, issuer_ref: str = "issuer-local-1") -> None:
        self.issuer_ref = issuer_ref
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        self.public_key_bytes = self._private_key.public_key().public_bytes(
            Encoding.X962, PublicFormat.UncompressedPoint
        )
        self.fingerprint = fingerprint_public_key(self.public_key_bytes)
        self.verifier = InMemoryP256Verifier()

    def sign_envelope(self, payload: Mapping[str, Any], domain: bytes) -> tuple[bytes, str]:
        raw_payload = canonical_bytes(dict(payload))
        digest = hashlib.sha256(raw_payload).hexdigest()
        sig = self._private_key.sign(domain + raw_payload, ec.ECDSA(hashes.SHA256()))
        envelope = {
            "algorithm": ALGORITHM,
            "payload": dict(payload),
            "signature": base64.b64encode(sig).decode("ascii"),
        }
        return canonical_bytes(envelope), digest

    def make_trust_config(
        self,
        *,
        effective_at: str,
        expires_at: str,
        roles: tuple[str, ...] = ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"),
    ) -> VerifiedOperationalTrustConfig:
        doc = {
            "schema_id": OWNER_LOCAL_CONFIG_SCHEMA,
            "config_id": "cfg-ot-2026-016",
            "issuer_ref": self.issuer_ref,
            "algorithm": ALGORITHM,
            "public_key_x963": base64.b64encode(self.public_key_bytes).decode("ascii"),
            "fingerprint_sha256": self.fingerprint,
            "provenance_ref": "prov-ot-2026-016",
            "effective_at": effective_at,
            "expires_at": expires_at,
            "scope_id": ROLE_CONFIG_SCOPE,
            "permitted_roles": list(roles),
            "helper": {
                "path": str(HELPER_PATH),
                "bundle_identifier": "com.centaurioun.vip.SourceAuthorityHelper",
                "team_identifier": "TEAM123456",
                "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
                "leaf_certificate_sha256": HEX_A,
                "executable_sha256": HEX_B,
                "entitlements": {},
                "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
            },
        }
        raw = canonical_bytes(doc)
        parsed = parse_operational_trust_config(raw, approved_sha256=hashlib.sha256(raw).hexdigest())
        trust_store = TrustStore(
            {self.issuer_ref: TrustAnchor(self.issuer_ref, self.fingerprint, self.public_key_bytes)},
            self.verifier,
        )
        return VerifiedOperationalTrustConfig(
            parsed, trust_store, _seal=trust_mod._VERIFIED_CONFIG_SEAL
        )


@dataclass(frozen=True)
class StatusSpec:
    """Compact parameter bundle for operational status test payloads."""

    config_sha256: str
    release_sha256: str
    issued_at: str
    expires_at: str
    attempt_id: str = "attempt-1"
    sequence: int = 1


@dataclass(frozen=True)
class ReleaseSpec:
    """Compact parameter bundle for operational release test payloads."""

    status_snapshot_digest: str
    build_digest: str
    issued_at: str
    valid_from: str
    expires_at: str
    attempt_id: str = "attempt-1"


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_status_payload(signer: SignerFixture, spec: StatusSpec) -> dict[str, Any]:
    return {
        "schema_id": STATUS_SCHEMA,
        "issuer_ref": signer.issuer_ref,
        "fingerprint": signer.fingerprint,
        "config_sha256": spec.config_sha256,
        "release_sha256": spec.release_sha256,
        "status_ref": "status-1",
        "attempt_id": spec.attempt_id,
        "sequence": spec.sequence,
        "status": "ACTIVE",
        "checked_at": spec.issued_at,
        "issued_at": spec.issued_at,
        "expires_at": spec.expires_at,
    }


def _phase_sections() -> dict[str, Any]:
    return {
        "corpus": {
            "assets": [{"source_sha256": HEX_A, "source_revision_id": "rev-1", "authorization_ref": "auth-1"}],
            "declared_inventory_sha256": HEX_B,
            "rights_evidence_digest": HEX_C,
        },
        "sampling": {"window_construction_id": "wc-1", "sampling_policy_id": "sp-1", "sampling_policy_version": 1},
        "representation": {"profile_fingerprint": HEX_A, "technical_identity_sha256": HEX_B},
        "planned_index": {
            "identity": {
                "revision_id": "idx-rev-1", "generation_id": HEX_A, "space_id": HEX_B,
                "policy_id": HEX_C, "declared_inventory_sha256": HEX_B, "expected_coverage_sha256": HEX_D,
            },
            "window_fingerprints": [HEX_D],
        },
        "queries": {"query_sha256": HEX_C},
        "limits": {"max_assets": 1, "max_windows": 1, "max_queries": 1, "max_runtime_seconds": 60},
        "handling": {"retention_until": "2027-01-01T00:00:00Z", "recipients": ["owner"]},
    }


def build_phase_payload(
    signer: SignerFixture, *, issued_at: str, expires_at: str
) -> dict[str, Any]:
    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION, "phase": "BUILD", "authority_id": "build-auth-1",
        "issuer_ref": signer.issuer_ref, "issuer_fingerprint": signer.fingerprint,
        "issued_at": issued_at, "expires_at": expires_at,
        "status_ref": "status-1", "operation": "PILOT_BUILD",
    }
    payload.update(_phase_sections())
    return payload


def retrieval_phase_payload(
    signer: SignerFixture, *, build_digest: str, issued_at: str, expires_at: str
) -> dict[str, Any]:
    sections = _phase_sections()
    sealed = dict(sections["planned_index"]["identity"])
    sealed["immutable_manifest_sha256"] = HEX_A
    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION, "phase": "RETRIEVAL", "authority_id": "retrieval-auth-1",
        "issuer_ref": signer.issuer_ref, "issuer_fingerprint": signer.fingerprint,
        "issued_at": issued_at, "expires_at": expires_at,
        "status_ref": "status-1", "operation": "PILOT_RETRIEVAL",
        "build_authority_sha256": build_digest, "pilot_admission_receipt_sha256": HEX_B,
        "artifact_inventory": {"manifest": HEX_A, "database": HEX_B, "vectors": HEX_C, "seal": HEX_D},
        "sealed_index": sealed,
    }
    payload.update(sections)
    return payload


def build_release_payload(signer: SignerFixture, spec: ReleaseSpec) -> dict[str, Any]:
    return {
        "schema_version": PILOT_OPERATIONAL_RELEASE_SCHEMA, "release_id": "release-1",
        "issuer_ref": signer.issuer_ref, "issuer_fingerprint": signer.fingerprint,
        "status_ref": "status-1", "operation": "BUILD",
        "source_id": "src-1", "corpus_id": "corpus-1", "attempt_id": spec.attempt_id,
        "reservation_id": "res-1", "evidence_namespace": "/tmp/vip-evidence",
        "authorization_refs": ["auth-1"], "source_commit": SHA1_HEX, "source_tree": SHA1_HEX,
        "source_implementation_digests": {
            "local_semantic": HEX_A, "model_loader": HEX_B, "qualification": HEX_C, "observer": HEX_D,
        },
        "resource_ceilings": {
            "max_model_loads": 1, "max_encoded_inputs": 1, "max_wall_clock_seconds": 60,
            "max_rss_bytes": 1024, "max_mps_driver_bytes": 1024, "max_temp_bytes": 1024,
        },
        "status_snapshot_sha256": spec.status_snapshot_digest, "operational_scope_sha256": HEX_A,
        "build_authority_sha256": spec.build_digest, "workload_sha256": HEX_B,
        "operational_validator_sha256": HEX_C, "execution_identity_sha256": HEX_D,
        "runtime_representation_identity_sha256": HEX_A, "source_window_authorization_sha256": HEX_B,
        "issued_at": spec.issued_at, "valid_from": spec.valid_from, "expires_at": spec.expires_at,
    }


def verified_status_from_payload(
    signer: SignerFixture, payload: Mapping[str, Any], now_utc: datetime
) -> status_mod.VerifiedOperationalStatus:
    raw, _ = signer.sign_envelope(payload, STATUS_DOMAIN)
    trust_store = TrustStore(
        {signer.issuer_ref: TrustAnchor(signer.issuer_ref, signer.fingerprint, signer.public_key_bytes)},
        signer.verifier,
    )
    return status_mod._verify_envelope(
        raw,
        trust_store=trust_store,
        now_utc=now_utc,
        expected_config_sha256=payload["config_sha256"],
        expected_release_sha256=payload["release_sha256"],
        expected_attempt_id=payload["attempt_id"],
        test_only=False,
    )


def patch_status_datetime(monkeypatch: pytest.MonkeyPatch, fixed_now: datetime) -> None:
    class _FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            res = fixed_now if tz is None else fixed_now.astimezone(tz)
            return cls(
                res.year, res.month, res.day, res.hour, res.minute, res.second,
                res.microsecond, tzinfo=res.tzinfo,
            )

    monkeypatch.setattr(status_mod, "datetime", _FixedDateTime)


def _signed_release_bundle(
    signer: SignerFixture, build_digest: str, effective: datetime, expires: datetime
) -> tuple[dict[str, Any], bytes, str]:
    active_now = effective + timedelta(hours=1)
    status_snapshot = status_snapshot_sha256({
        "issuer_ref": signer.issuer_ref,
        "fingerprint": signer.fingerprint,
        "status_ref": "status-1",
        "status": "ACTIVE",
        "checked_at": iso_utc(active_now),
    })
    spec = ReleaseSpec(
        status_snapshot_digest=status_snapshot,
        build_digest=build_digest,
        issued_at=iso_utc(effective),
        valid_from=iso_utc(effective),
        expires_at=iso_utc(expires),
    )
    payload = build_release_payload(signer, spec)
    env, digest = signer.sign_envelope(payload, PILOT_OPERATIONAL_RELEASE_DOMAIN)
    return payload, env, digest


def setup_pinned_release_context(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    signer = SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    active_now = datetime(2026, 6, 1, 11, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=iso_utc(effective), expires_at=iso_utc(expires))
    build_payload = build_phase_payload(signer, issued_at=iso_utc(effective), expires_at=iso_utc(expires))
    build_env, build_digest = signer.sign_envelope(build_payload, PILOT_PHASE_SIGNATURE_DOMAIN)
    release_payload, release_env, release_digest = _signed_release_bundle(
        signer, build_digest, effective, expires
    )
    status_spec = StatusSpec(
        config_sha256=config.parsed.config_sha256,
        release_sha256=release_digest,
        issued_at=iso_utc(active_now),
        expires_at=iso_utc(active_now + timedelta(minutes=10)),
    )
    verified_status = verified_status_from_payload(
        signer, build_status_payload(signer, status_spec), active_now
    )
    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: config)
    monkeypatch.setattr(
        status_mod,
        "load_current_operational_status",
        lambda *, expected_release_sha256, expected_attempt_id: verified_status,
    )
    return {
        "signer": signer, "effective": effective, "expires": expires, "active_now": active_now,
        "config": config, "build_payload": build_payload, "build_env": build_env,
        "build_digest": build_digest, "release_payload": release_payload,
        "release_env": release_env, "release_digest": release_digest,
    }
