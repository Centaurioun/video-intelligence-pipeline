"""Unit tests for root-pinned operational role enforcement in local V2 trust loading."""
from __future__ import annotations

import base64
import hashlib
from datetime import UTC, datetime
from types import MappingProxyType

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import local_v2_authority as authority
from vip_fvs import pilot_trust_config
from vip_fvs.local_v2_authority import (
    LocalV2AuthorityDenied,
    load_local_v2_trust_snapshot,
)
from vip_fvs.pilot_trust_config import (
    _VERIFIED_CONFIG_SEAL,
    HELPER_PATH,
    OPERATIONAL_ROLES,
    OWNER_LOCAL_CONFIG_SCHEMA,
    ROLE_CONFIG_SCOPE,
    VerifiedOperationalTrustConfig,
    parse_operational_trust_config,
)
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
PUBLIC_KEY = b"\x04" + b"r" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)
BUNDLE_ID = "org.example.SourceAuthorityHelper"
TEAM_ID = "ABCDE12345"

PURPOSE_ROLE_CASES = (
    ("ORDINARY_V2_BUILD", "BUILD"),
    ("ORDINARY_V2_SOURCE_RIGHTS", "BUILD"),
    ("ORDINARY_V2_OUTPUT_ATTESTATION", "OUTPUT_ATTESTATION"),
    ("LOCAL_V2_SERVING", "RETRIEVAL"),
)


class _StubVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"test-signature"


def _make_verified_v3_profile(
    permitted_roles: tuple[str, ...],
) -> VerifiedOperationalTrustConfig:
    document = {
        "schema_id": OWNER_LOCAL_CONFIG_SCHEMA,
        "config_id": "owner-local-v3-test",
        "issuer_ref": "local-owner-1",
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"),
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "root-pinned-test",
        "effective_at": "2026-12-01T00:00:00Z",
        "expires_at": "2026-12-31T23:59:59Z",
        "scope_id": ROLE_CONFIG_SCOPE,
        "permitted_roles": list(permitted_roles),
        "helper": {
            "path": str(HELPER_PATH),
            "bundle_identifier": BUNDLE_ID,
            "team_identifier": TEAM_ID,
            "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
            "leaf_certificate_sha256": "a" * 64,
            "executable_sha256": "b" * 64,
            "entitlements": {},
            "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
        },
    }
    raw = canonical_bytes(document)
    parsed = parse_operational_trust_config(
        raw, approved_sha256=hashlib.sha256(raw).hexdigest(),
    )
    store = TrustStore(
        {parsed.issuer_ref: TrustAnchor(parsed.issuer_ref, FINGERPRINT, PUBLIC_KEY)},
        _StubVerifier(),
    )
    return VerifiedOperationalTrustConfig(parsed, store, _seal=_VERIFIED_CONFIG_SEAL)


def _local_trust_bytes(
    purpose: str,
    *,
    classification: str = "OWNER_CONTROLLED_LOCAL",
    issuer_ref: str = "local-owner-1",
) -> tuple[bytes, bytes]:
    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1",
        "config_id": f"local-{purpose}",
        "issuer_ref": issuer_ref,
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"),
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "local-test-fixture",
        "classification": classification,
        "permitted_purposes": [purpose],
        "helper_path": str(HELPER_PATH),
        "helper_bundle_identifier": BUNDLE_ID,
        "helper_team_identifier": TEAM_ID,
        "effective_at": "2026-12-11T00:00:00Z",
        "expires_at": "2026-12-31T13:00:00Z",
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1",
        "issuer_ref": issuer_ref,
        "fingerprint_sha256": FINGERPRINT,
        "status": "ACTIVE",
        "checked_at": "2026-12-11T11:00:00Z",
        "valid_until": "2026-12-31T12:30:00Z",
        "sequence": 1,
        "revoked_grant_ids": [],
    }
    return canonical_bytes(config), canonical_bytes(status)


def _load_snapshot(
    purpose: str,
    *,
    classification: str = "OWNER_CONTROLLED_LOCAL",
    issuer_ref: str = "local-owner-1",
):
    config_raw, status_raw = _local_trust_bytes(
        purpose, classification=classification, issuer_ref=issuer_ref,
    )
    return load_local_v2_trust_snapshot(
        config_raw,
        status_raw,
        expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
        expected_status_sha256=hashlib.sha256(status_raw).hexdigest(),
        expected_issuer_ref=issuer_ref,
        expected_fingerprint=FINGERPRINT,
        expected_purpose=purpose,
        now_utc=NOW,
    )


def _patch_root_profile(
    monkeypatch: pytest.MonkeyPatch, permitted_roles: tuple[str, ...],
) -> VerifiedOperationalTrustConfig:
    profile = _make_verified_v3_profile(permitted_roles)
    monkeypatch.setattr(
        pilot_trust_config, "load_pinned_operational_trust_config", lambda *, now_utc=None: profile,
    )
    monkeypatch.setattr(
        authority, "_build_signature_verifier", lambda _runtime: _StubVerifier(),
    )
    return profile


def test_owner_local_purpose_roles_mapping_is_closed_and_read_only() -> None:
    assert isinstance(authority._OWNER_LOCAL_PURPOSE_ROLES, MappingProxyType)
    assert dict(authority._OWNER_LOCAL_PURPOSE_ROLES) == dict(PURPOSE_ROLE_CASES)
    assert set(authority._OWNER_LOCAL_PURPOSE_ROLES.values()) <= OPERATIONAL_ROLES
    with pytest.raises(TypeError):
        authority._OWNER_LOCAL_PURPOSE_ROLES["EXTRA_PURPOSE"] = "BUILD"  # type: ignore[index]


@pytest.mark.parametrize(("purpose", "expected_role"), PURPOSE_ROLE_CASES)
def test_owner_local_trust_accepts_pinned_role_and_calls_role_verifier(
    monkeypatch: pytest.MonkeyPatch, purpose: str, expected_role: str,
) -> None:
    profile = _patch_root_profile(monkeypatch, (expected_role,))
    observed_calls: list[tuple[object, str]] = []
    real_require = pilot_trust_config.require_pinned_operational_role

    def _spy(config, role: str) -> None:
        observed_calls.append((config, role))
        real_require(config, role)

    monkeypatch.setattr(pilot_trust_config, "require_pinned_operational_role", _spy)

    snapshot = _load_snapshot(purpose)

    assert snapshot.classification == "OWNER_CONTROLLED_LOCAL"
    assert snapshot.purpose == purpose
    assert snapshot.test_only is False
    assert observed_calls == [(profile, expected_role)]


@pytest.mark.parametrize(("purpose", "withheld_role"), PURPOSE_ROLE_CASES)
def test_owner_local_trust_denies_when_root_policy_withholds_mapped_role(
    monkeypatch: pytest.MonkeyPatch, purpose: str, withheld_role: str,
) -> None:
    other_roles = tuple(sorted(OPERATIONAL_ROLES - {withheld_role}))
    _patch_root_profile(monkeypatch, other_roles)

    with pytest.raises(LocalV2AuthorityDenied, match=withheld_role):
        _load_snapshot(purpose)


@pytest.mark.parametrize("purpose", ["UNMAPPED_LOCAL_V2_PURPOSE", "BUILD", "RETRIEVAL", "OUTPUT_ATTESTATION"])
def test_owner_local_trust_denies_unknown_purpose_even_when_listed_locally(
    monkeypatch: pytest.MonkeyPatch, purpose: str,
) -> None:
    _patch_root_profile(monkeypatch, tuple(sorted(OPERATIONAL_ROLES)))
    with pytest.raises(LocalV2AuthorityDenied, match="unmapped purpose"):
        _load_snapshot(purpose)


def test_owner_local_trust_preserves_profile_identity_mismatch_denial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_root_profile(monkeypatch, tuple(sorted(OPERATIONAL_ROLES)))

    with pytest.raises(LocalV2AuthorityDenied, match="does not match"):
        _load_snapshot("LOCAL_V2_SERVING", issuer_ref="other-issuer")


def test_test_only_trust_snapshot_does_not_require_root_pinned_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        authority, "_build_signature_verifier", lambda _runtime: _StubVerifier(),
    )

    monkeypatch.setattr(
        pilot_trust_config, "load_pinned_operational_trust_config",
        lambda **kwargs: pytest.fail("test-only snapshots must not read deployment trust"),
    )
    snapshot = _load_snapshot("LOCAL_V2_SERVING", classification="TEST_ONLY")

    assert snapshot.classification == "TEST_ONLY"
    assert snapshot.test_only is True
    assert snapshot.purpose == "LOCAL_V2_SERVING"
