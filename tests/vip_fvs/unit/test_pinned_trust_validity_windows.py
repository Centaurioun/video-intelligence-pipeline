"""Unit tests for root-pinned operational trust validity window enforcement (OT-2026-016)."""
from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import inspect
from pathlib import Path
from typing import Any, Mapping

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import actual_pilot_search_transport as transport
from vip_fvs import pilot_operational_status as status_mod
from vip_fvs import pilot_trust_config as trust_mod
from vip_fvs._pilot_authority_common import (
    PILOT_OPERATIONAL_RELEASE_DOMAIN,
    PILOT_OPERATIONAL_RELEASE_SCHEMA,
    PILOT_PHASE_SCHEMA_VERSION,
    PILOT_PHASE_SIGNATURE_DOMAIN,
    PilotAuthorityError,
    PilotAuthorityUnavailable,
)
from vip_fvs._pilot_authority_phase import (
    revalidate_pinned_pilot_build_authority,
    revalidate_pinned_pilot_retrieval_authority,
    verify_pinned_pilot_build_authority,
    verify_pinned_pilot_retrieval_authority,
)
from vip_fvs._pilot_authority_release import (
    revalidate_pilot_operational_release,
    verify_pinned_pilot_operational_release,
)
from vip_fvs.pilot_operational_status import (
    STATUS_DOMAIN,
    STATUS_SCHEMA,
    OperationalStatusError,
    load_current_operational_status,
    status_snapshot_sha256,
)
from vip_fvs.pilot_trust_config import (
    HELPER_PATH,
    OWNER_LOCAL_CONFIG_SCHEMA,
    ROLE_CONFIG_SCOPE,
    VerifiedOperationalTrustConfig,
    load_pinned_operational_trust_config,
    parse_operational_trust_config,
    require_pinned_operational_role,
    require_pinned_operational_trust_active,
)
from vip_fvs.source_authority.contracts import ALGORITHM, TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

_HEX_A = "a" * 64
_HEX_B = "b" * 64
_HEX_C = "c" * 64
_HEX_D = "d" * 64
_SHA1 = "1" * 40


class _InMemoryP256Verifier:
    """Deterministic ECDSA P-256 verifier for model-free unit tests."""

    def verify(self, public_key_bytes: bytes, message: bytes, signature: bytes) -> bool:
        public_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), public_key_bytes)
        public_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        return True


class _SignerFixture:
    """In-memory P-256 keypair and canonical envelope signer."""

    def __init__(self, issuer_ref: str = "issuer-local-1") -> None:
        self.issuer_ref = issuer_ref
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        self.public_key_bytes = self._private_key.public_key().public_bytes(
            Encoding.X962, PublicFormat.UncompressedPoint
        )
        self.fingerprint = fingerprint_public_key(self.public_key_bytes)
        self.verifier = _InMemoryP256Verifier()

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
                "leaf_certificate_sha256": _HEX_A,
                "executable_sha256": _HEX_B,
                "entitlements": {},
                "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
            },
        }
        raw = canonical_bytes(doc)
        approved_sha = hashlib.sha256(raw).hexdigest()
        parsed = parse_operational_trust_config(raw, approved_sha256=approved_sha)
        trust_store = TrustStore(
            {self.issuer_ref: TrustAnchor(self.issuer_ref, self.fingerprint, self.public_key_bytes)},
            self.verifier,
        )
        return VerifiedOperationalTrustConfig(
            parsed, trust_store, _seal=trust_mod._VERIFIED_CONFIG_SEAL
        )


def _iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _status_payload(
    signer: _SignerFixture,
    *,
    config_sha256: str,
    release_sha256: str,
    attempt_id: str,
    issued_at: str,
    expires_at: str,
    sequence: int = 1,
) -> dict[str, Any]:
    return {
        "schema_id": STATUS_SCHEMA,
        "issuer_ref": signer.issuer_ref,
        "fingerprint": signer.fingerprint,
        "config_sha256": config_sha256,
        "release_sha256": release_sha256,
        "status_ref": "status-1",
        "attempt_id": attempt_id,
        "sequence": sequence,
        "status": "ACTIVE",
        "checked_at": issued_at,
        "issued_at": issued_at,
        "expires_at": expires_at,
    }


def _phase_sections() -> dict[str, Any]:
    return {
        "corpus": {
            "assets": [{
                "source_sha256": _HEX_A,
                "source_revision_id": "rev-1",
                "authorization_ref": "auth-1",
            }],
            "declared_inventory_sha256": _HEX_B,
            "rights_evidence_digest": _HEX_C,
        },
        "sampling": {
            "window_construction_id": "wc-1",
            "sampling_policy_id": "sp-1",
            "sampling_policy_version": 1,
        },
        "representation": {
            "profile_fingerprint": _HEX_A,
            "technical_identity_sha256": _HEX_B,
        },
        "planned_index": {
            "identity": {
                "revision_id": "idx-rev-1",
                "generation_id": _HEX_A,
                "space_id": _HEX_B,
                "policy_id": _HEX_C,
                "declared_inventory_sha256": _HEX_B,
                "expected_coverage_sha256": _HEX_D,
            },
            "window_fingerprints": [_HEX_D],
        },
        "queries": {"query_sha256": _HEX_C},
        "limits": {
            "max_assets": 1,
            "max_windows": 1,
            "max_queries": 1,
            "max_runtime_seconds": 60,
        },
        "handling": {
            "retention_until": "2027-01-01T00:00:00Z",
            "recipients": ["owner"],
        },
    }


def _build_phase_payload(
    signer: _SignerFixture, *, issued_at: str, expires_at: str
) -> dict[str, Any]:
    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION,
        "phase": "BUILD",
        "authority_id": "build-auth-1",
        "issuer_ref": signer.issuer_ref,
        "issuer_fingerprint": signer.fingerprint,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "status_ref": "status-1",
        "operation": "PILOT_BUILD",
    }
    payload.update(_phase_sections())
    return payload


def _retrieval_phase_payload(
    signer: _SignerFixture, *, build_digest: str, issued_at: str, expires_at: str
) -> dict[str, Any]:
    sections = _phase_sections()
    sealed = dict(sections["planned_index"]["identity"])
    sealed["immutable_manifest_sha256"] = _HEX_A
    payload = {
        "schema_version": PILOT_PHASE_SCHEMA_VERSION,
        "phase": "RETRIEVAL",
        "authority_id": "retrieval-auth-1",
        "issuer_ref": signer.issuer_ref,
        "issuer_fingerprint": signer.fingerprint,
        "issued_at": issued_at,
        "expires_at": expires_at,
        "status_ref": "status-1",
        "operation": "PILOT_RETRIEVAL",
        "build_authority_sha256": build_digest,
        "pilot_admission_receipt_sha256": _HEX_B,
        "artifact_inventory": {
            "manifest": _HEX_A,
            "database": _HEX_B,
            "vectors": _HEX_C,
            "seal": _HEX_D,
        },
        "sealed_index": sealed,
    }
    payload.update(sections)
    return payload


def _release_payload(
    signer: _SignerFixture,
    *,
    status_snapshot_digest: str,
    build_digest: str,
    issued_at: str,
    valid_from: str,
    expires_at: str,
    attempt_id: str = "attempt-1",
) -> dict[str, Any]:
    return {
        "schema_version": PILOT_OPERATIONAL_RELEASE_SCHEMA,
        "release_id": "release-1",
        "issuer_ref": signer.issuer_ref,
        "issuer_fingerprint": signer.fingerprint,
        "status_ref": "status-1",
        "operation": "BUILD",
        "source_id": "src-1",
        "corpus_id": "corpus-1",
        "attempt_id": attempt_id,
        "reservation_id": "res-1",
        "evidence_namespace": "/tmp/vip-evidence",
        "authorization_refs": ["auth-1"],
        "source_commit": _SHA1,
        "source_tree": _SHA1,
        "source_implementation_digests": {
            "local_semantic": _HEX_A,
            "model_loader": _HEX_B,
            "qualification": _HEX_C,
            "observer": _HEX_D,
        },
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 1,
            "max_wall_clock_seconds": 60,
            "max_rss_bytes": 1024,
            "max_mps_driver_bytes": 1024,
            "max_temp_bytes": 1024,
        },
        "status_snapshot_sha256": status_snapshot_digest,
        "operational_scope_sha256": _HEX_A,
        "build_authority_sha256": build_digest,
        "workload_sha256": _HEX_B,
        "operational_validator_sha256": _HEX_C,
        "execution_identity_sha256": _HEX_D,
        "runtime_representation_identity_sha256": _HEX_A,
        "source_window_authorization_sha256": _HEX_B,
        "issued_at": issued_at,
        "valid_from": valid_from,
        "expires_at": expires_at,
    }


def _verified_status_from_payload(
    signer: _SignerFixture, payload: Mapping[str, Any], now_utc: datetime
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


def _patch_status_datetime(monkeypatch: pytest.MonkeyPatch, fixed_now: datetime) -> None:
    class _FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            resolved = fixed_now if tz is None else fixed_now.astimezone(tz)
            return cls(
                resolved.year,
                resolved.month,
                resolved.day,
                resolved.hour,
                resolved.minute,
                resolved.second,
                resolved.microsecond,
                tzinfo=resolved.tzinfo,
            )

    monkeypatch.setattr(status_mod, "datetime", _FixedDateTime)


def test_require_pinned_operational_trust_active_boundary_timestamps() -> None:
    signer = _SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=_iso_utc(effective), expires_at=_iso_utc(expires))

    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, effective - timedelta(seconds=1))
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, _iso_utc(effective - timedelta(seconds=1)))

    require_pinned_operational_trust_active(config, effective)
    require_pinned_operational_trust_active(config, _iso_utc(effective))
    require_pinned_operational_trust_active(config, expires - timedelta(seconds=1))
    require_pinned_operational_trust_active(config, _iso_utc(expires - timedelta(seconds=1)))

    non_utc_offset = timezone(timedelta(hours=2))
    require_pinned_operational_trust_active(
        config, (expires - timedelta(seconds=1)).astimezone(non_utc_offset)
    )

    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, expires)
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, _iso_utc(expires))
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, expires + timedelta(seconds=1))


@pytest.mark.parametrize(
    "bad_now",
    [
        datetime(2026, 6, 1, 11, 0, 0),
        "2026-06-01T11:00:00+00:00",
        "2026-06-01T11:00:00.000Z",
        "2026-02-30T11:00:00Z",
        "not-a-timestamp",
        None,
        1234567890,
    ],
)
def test_require_pinned_operational_trust_active_rejects_naive_or_malformed_timestamps(
    bad_now: Any,
) -> None:
    signer = _SignerFixture()
    config = signer.make_trust_config(
        effective_at="2026-06-01T10:00:00Z",
        expires_at="2026-06-01T12:00:00Z",
    )
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, bad_now)


def test_require_pinned_operational_trust_active_rejects_unsealed_config() -> None:
    signer = _SignerFixture()
    config = signer.make_trust_config(
        effective_at="2026-06-01T10:00:00Z",
        expires_at="2026-06-01T12:00:00Z",
    )

    @dataclass(frozen=True)
    class _FakeConfig:
        parsed: Any
        trust_store: Any
        _seal: object = object()

    fake: Any = _FakeConfig(config.parsed, config.trust_store)
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(fake, "2026-06-01T11:00:00Z")


def test_require_pinned_operational_role_optional_now_and_loader_parser_invariants() -> None:
    assert list(inspect.signature(load_pinned_operational_trust_config).parameters) == []
    assert "require_pinned_operational_trust_active" in trust_mod.__all__

    signer = _SignerFixture()
    config = signer.make_trust_config(
        effective_at="2020-01-01T00:00:00Z",
        expires_at="2020-01-02T00:00:00Z",
        roles=("RETRIEVAL",),
    )
    # Clock-free parser accepted historical window and role check without now_utc remains compatible.
    require_pinned_operational_role(config, "RETRIEVAL")
    require_pinned_operational_role(config, "RETRIEVAL", now_utc="2020-01-01T12:00:00Z")
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_role(config, "RETRIEVAL", now_utc="2020-01-02T00:00:00Z")
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_role(config, "RETRIEVAL", now_utc=datetime(2020, 1, 1, 12, 0, 0))


def _setup_pinned_release_context(
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, Any]:
    signer = _SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    active_now = datetime(2026, 6, 1, 11, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=_iso_utc(effective), expires_at=_iso_utc(expires))
    build_payload = _build_phase_payload(
        signer, issued_at=_iso_utc(effective), expires_at=_iso_utc(expires)
    )
    build_env, build_digest = signer.sign_envelope(build_payload, PILOT_PHASE_SIGNATURE_DOMAIN)
    status_snapshot = status_snapshot_sha256({
        "issuer_ref": signer.issuer_ref,
        "fingerprint": signer.fingerprint,
        "status_ref": "status-1",
        "status": "ACTIVE",
        "checked_at": _iso_utc(active_now),
    })
    release_payload = _release_payload(
        signer,
        status_snapshot_digest=status_snapshot,
        build_digest=build_digest,
        issued_at=_iso_utc(effective),
        valid_from=_iso_utc(effective),
        expires_at=_iso_utc(expires),
    )
    release_env, release_digest = signer.sign_envelope(
        release_payload, PILOT_OPERATIONAL_RELEASE_DOMAIN
    )
    verified_status = _verified_status_from_payload(
        signer,
        _status_payload(
            signer,
            config_sha256=config.parsed.config_sha256,
            release_sha256=release_digest,
            attempt_id="attempt-1",
            issued_at=_iso_utc(active_now),
            expires_at=_iso_utc(active_now + timedelta(minutes=10)),
        ),
        active_now,
    )
    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: config)
    monkeypatch.setattr(
        status_mod,
        "load_current_operational_status",
        lambda *, expected_release_sha256, expected_attempt_id: verified_status,
    )
    return {
        "signer": signer,
        "effective": effective,
        "expires": expires,
        "active_now": active_now,
        "config": config,
        "build_payload": build_payload,
        "build_env": build_env,
        "build_digest": build_digest,
        "release_payload": release_payload,
        "release_env": release_env,
        "release_digest": release_digest,
    }


def test_release_verification_and_revalidation_enforce_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = _setup_pinned_release_context(monkeypatch)
    signer = ctx["signer"]
    effective, expires, active_now = ctx["effective"], ctx["expires"], ctx["active_now"]
    release_payload = ctx["release_payload"]
    release_env, release_digest = ctx["release_env"], ctx["release_digest"]

    # Premature and expired configs fail closed.
    with pytest.raises(PilotAuthorityUnavailable):
        verify_pinned_pilot_operational_release(
            release_env,
            expected_digest=release_digest,
            now=effective - timedelta(seconds=1),
            expected_payload=release_payload,
        )
    with pytest.raises(PilotAuthorityUnavailable):
        verify_pinned_pilot_operational_release(
            release_env,
            expected_digest=release_digest,
            now=expires,
            expected_payload=release_payload,
        )

    # Release validity exceeding config window fails closed.
    wider_payload = dict(release_payload)
    wider_payload["expires_at"] = _iso_utc(expires + timedelta(seconds=1))
    wider_env, wider_digest = signer.sign_envelope(wider_payload, PILOT_OPERATIONAL_RELEASE_DOMAIN)
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_operational_release(
            wider_env,
            expected_digest=wider_digest,
            now=active_now,
            expected_payload=wider_payload,
        )

    earlier_payload = dict(release_payload)
    earlier_payload["valid_from"] = _iso_utc(effective - timedelta(seconds=1))
    earlier_env, earlier_digest = signer.sign_envelope(
        earlier_payload, PILOT_OPERATIONAL_RELEASE_DOMAIN
    )
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_operational_release(
            earlier_env,
            expected_digest=earlier_digest,
            now=active_now,
            expected_payload=earlier_payload,
        )

    # Active verification succeeds, then revalidation fails closed after config expiry.
    verified_release = verify_pinned_pilot_operational_release(
        release_env,
        expected_digest=release_digest,
        now=active_now,
        expected_payload=release_payload,
    )
    with pytest.raises(PilotAuthorityUnavailable):
        revalidate_pilot_operational_release(verified_release, now=expires)


def test_build_and_retrieval_phase_verifiers_enforce_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = _setup_pinned_release_context(monkeypatch)
    signer = ctx["signer"]
    effective, expires, active_now = ctx["effective"], ctx["expires"], ctx["active_now"]

    release = verify_pinned_pilot_operational_release(
        ctx["release_env"],
        expected_digest=ctx["release_digest"],
        now=active_now,
        expected_payload=ctx["release_payload"],
    )

    # BUILD phase exceeding config window fails closed.
    bad_build_payload = _build_phase_payload(
        signer,
        issued_at=_iso_utc(effective),
        expires_at=_iso_utc(expires + timedelta(seconds=1)),
    )
    bad_build_env, bad_build_digest = signer.sign_envelope(
        bad_build_payload, PILOT_PHASE_SIGNATURE_DOMAIN
    )
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_build_authority(
            bad_build_env,
            expected_digest=bad_build_digest,
            expected_payload=bad_build_payload,
            operational_release=release,
            now=active_now,
        )

    verified_build = verify_pinned_pilot_build_authority(
        ctx["build_env"],
        expected_digest=ctx["build_digest"],
        expected_payload=ctx["build_payload"],
        operational_release=release,
        now=active_now,
    )
    with pytest.raises(PilotAuthorityUnavailable):
        revalidate_pinned_pilot_build_authority(verified_build, now=expires)

    # RETRIEVAL phase exceeding config window fails closed.
    bad_ret_payload = _retrieval_phase_payload(
        signer,
        build_digest=ctx["build_digest"],
        issued_at=_iso_utc(effective - timedelta(seconds=1)),
        expires_at=_iso_utc(expires),
    )
    bad_ret_env, bad_ret_digest = signer.sign_envelope(
        bad_ret_payload, PILOT_PHASE_SIGNATURE_DOMAIN
    )
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_retrieval_authority(
            bad_ret_env,
            expected_digest=bad_ret_digest,
            expected_payload=bad_ret_payload,
            build_authority=verified_build,
            operational_release=release,
            now=active_now,
        )

    ret_payload = _retrieval_phase_payload(
        signer,
        build_digest=ctx["build_digest"],
        issued_at=_iso_utc(effective),
        expires_at=_iso_utc(expires),
    )
    ret_env, ret_digest = signer.sign_envelope(ret_payload, PILOT_PHASE_SIGNATURE_DOMAIN)
    verified_retrieval = verify_pinned_pilot_retrieval_authority(
        ret_env,
        expected_digest=ret_digest,
        expected_payload=ret_payload,
        build_authority=verified_build,
        operational_release=release,
        now=active_now,
    )
    with pytest.raises(PilotAuthorityUnavailable):
        revalidate_pinned_pilot_retrieval_authority(verified_retrieval, now=expires)


def test_load_current_operational_status_enforces_config_window_and_bounds(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    signer = _SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=_iso_utc(effective), expires_at=_iso_utc(expires))
    status_file = tmp_path / "operational-status.json"
    high_water_dir = tmp_path / "high-water"

    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: config)
    monkeypatch.setattr(status_mod, "STATUS_PATH", status_file)
    monkeypatch.setattr(status_mod, "HIGH_WATER_PATH", high_water_dir)

    # Active config + bounded status succeeds.
    active_now = datetime(2026, 6, 1, 11, 0, 0, tzinfo=timezone.utc)
    _patch_status_datetime(monkeypatch, active_now)
    ok_raw, _ = signer.sign_envelope(
        _status_payload(
            signer,
            config_sha256=config.parsed.config_sha256,
            release_sha256=_HEX_A,
            attempt_id="attempt-1",
            issued_at=_iso_utc(active_now),
            expires_at=_iso_utc(active_now + timedelta(minutes=10)),
            sequence=1,
        ),
        STATUS_DOMAIN,
    )
    status_file.write_bytes(ok_raw)
    loaded = load_current_operational_status(
        expected_release_sha256=_HEX_A, expected_attempt_id="attempt-1"
    )
    assert loaded.sequence == 1

    # Status expiring after config.expires_at fails closed.
    near_expiry = expires - timedelta(minutes=2)
    _patch_status_datetime(monkeypatch, near_expiry)
    overlong_raw, _ = signer.sign_envelope(
        _status_payload(
            signer,
            config_sha256=config.parsed.config_sha256,
            release_sha256=_HEX_A,
            attempt_id="attempt-1",
            issued_at=_iso_utc(near_expiry),
            expires_at=_iso_utc(expires + timedelta(minutes=1)),
            sequence=2,
        ),
        STATUS_DOMAIN,
    )
    status_file.write_bytes(overlong_raw)
    with pytest.raises(OperationalStatusError):
        load_current_operational_status(
            expected_release_sha256=_HEX_A, expected_attempt_id="attempt-1"
        )

    # Expired and premature configs fail closed with PilotAuthorityUnavailable.
    _patch_status_datetime(monkeypatch, expires)
    with pytest.raises(PilotAuthorityUnavailable):
        load_current_operational_status(
            expected_release_sha256=_HEX_A, expected_attempt_id="attempt-1"
        )

    _patch_status_datetime(monkeypatch, effective - timedelta(seconds=1))
    with pytest.raises(PilotAuthorityUnavailable):
        load_current_operational_status(
            expected_release_sha256=_HEX_A, expected_attempt_id="attempt-1"
        )


def test_transport_open_without_injected_context_rejects_expired_trust_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    signer = _SignerFixture()
    expired_config = signer.make_trust_config(
        effective_at="2020-01-01T00:00:00Z",
        expires_at="2020-01-02T00:00:00Z",
        roles=("RETRIEVAL",),
    )
    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: expired_config)

    @dataclass
    class _StubConfig:
        authority_mode: str = "HARDWARE_SE"

    stub_config: Any = _StubConfig()
    with pytest.raises(PilotAuthorityUnavailable):
        transport._open_without_injected_context(stub_config, None, b"{}", None)


def test_output_attestation_continues_to_enforce_config_window() -> None:
    from vip_fvs._pilot_authority_attestation import _attestation_within_validity_window

    signer = _SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    active_now = datetime(2026, 6, 1, 11, 0, 0)
    config = signer.make_trust_config(effective_at=_iso_utc(effective), expires_at=_iso_utc(expires))

    bounded = {
        "issued_at": _iso_utc(effective),
        "expires_at": _iso_utc(expires),
    }
    assert _attestation_within_validity_window(bounded, config, active_now) is True

    too_early = {
        "issued_at": _iso_utc(effective - timedelta(seconds=1)),
        "expires_at": _iso_utc(expires),
    }
    assert _attestation_within_validity_window(too_early, config, active_now) is False

    too_late = {
        "issued_at": _iso_utc(effective),
        "expires_at": _iso_utc(expires + timedelta(seconds=1)),
    }
    assert _attestation_within_validity_window(too_late, config, active_now) is False
