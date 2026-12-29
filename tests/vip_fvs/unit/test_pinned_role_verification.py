from __future__ import annotations

import base64
import hashlib
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import actual_pilot_search_transport as transport
from vip_fvs import local_v2_authority as local_auth
from vip_fvs import pilot_trust_config as ptc
from vip_fvs._pilot_authority_attestation import _load_output_attestation_config
from vip_fvs._pilot_authority_common import IssuerStatus
from vip_fvs._pilot_authority_phase import _load_matching_pinned_role_config
from vip_fvs._pilot_authority_release import verify_pinned_pilot_operational_release
from vip_fvs.pilot_authority import PilotAuthorityUnavailable
from vip_fvs.source_authority.contracts import TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

PUBLIC_KEY = b"\x04" + b"k" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)
KEY_B64 = base64.b64encode(PUBLIC_KEY).decode("ascii")
EFFECTIVE_AT = "2026-12-10T00:00:00Z"
EXPIRES_AT = "2026-12-20T00:00:00Z"
NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
BEFORE_EFFECTIVE = datetime(2026, 12, 9, 23, 59, 59, tzinfo=UTC)
AT_EFFECTIVE = datetime(2026, 12, 10, 0, 0, 0, tzinfo=UTC)
AT_EXPIRES = datetime(2026, 12, 20, 0, 0, 0, tzinfo=UTC)
AFTER_EXPIRES = datetime(2026, 12, 21, 0, 0, 0, tzinfo=UTC)


class _DummyVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"ok"


def _make_verified_config(
    permitted_roles: tuple[str, ...],
    *,
    effective_at: str = EFFECTIVE_AT,
    expires_at: str = EXPIRES_AT,
) -> ptc.VerifiedOperationalTrustConfig:
    document = {
        "schema_id": ptc.OWNER_LOCAL_CONFIG_SCHEMA,
        "config_id": "owner-local-root-1",
        "issuer_ref": "local-owner-1",
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": KEY_B64,
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "root-pinned-test",
        "effective_at": effective_at,
        "expires_at": expires_at,
        "scope_id": ptc.ROLE_CONFIG_SCOPE,
        "permitted_roles": list(permitted_roles),
        "helper": {
            "path": str(ptc.HELPER_PATH),
            "bundle_identifier": "com.centaurioun.vip.SourceAuthorityHelper",
            "team_identifier": "ABCDE12345",
            "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
            "leaf_certificate_sha256": "1" * 64,
            "executable_sha256": "2" * 64,
            "entitlements": {},
            "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
        },
    }
    raw = canonical_bytes(document)
    parsed = ptc.parse_operational_trust_config(raw, approved_sha256=hashlib.sha256(raw).hexdigest())
    anchor = TrustAnchor(parsed.issuer_ref, parsed.fingerprint_sha256, parsed.public_key)
    trust_store = TrustStore({parsed.issuer_ref: anchor}, _DummyVerifier())
    return ptc.VerifiedOperationalTrustConfig(parsed, trust_store, _seal=ptc._VERIFIED_CONFIG_SEAL)


def _local_v2_bytes(
    purpose: str,
    *,
    classification: str = "OWNER_CONTROLLED_LOCAL",
    effective_at: str = EFFECTIVE_AT,
    expires_at: str = EXPIRES_AT,
) -> tuple[bytes, bytes]:
    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1",
        "config_id": f"local-{purpose}",
        "issuer_ref": "local-owner-1",
        "algorithm": "ECDSA_P256_SHA256",
        "public_key_x963": KEY_B64,
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "local-test",
        "classification": classification,
        "permitted_purposes": [purpose],
        "helper_path": str(ptc.HELPER_PATH),
        "helper_bundle_identifier": "com.centaurioun.vip.SourceAuthorityHelper",
        "helper_team_identifier": "ABCDE12345",
        "effective_at": effective_at,
        "expires_at": expires_at,
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1",
        "issuer_ref": "local-owner-1",
        "fingerprint_sha256": FINGERPRINT,
        "status": "ACTIVE",
        "checked_at": "2026-12-10T01:00:00Z",
        "valid_until": "2026-12-19T23:00:00Z",
        "sequence": 1,
        "revoked_grant_ids": [],
    }
    return canonical_bytes(config), canonical_bytes(status)


def _load_snapshot(
    purpose: str,
    now_utc: datetime,
    *,
    classification: str = "OWNER_CONTROLLED_LOCAL",
) -> local_auth.LocalV2TrustSnapshot:
    config_raw, status_raw = _local_v2_bytes(purpose, classification=classification)
    return local_auth.load_local_v2_trust_snapshot(
        config_raw,
        status_raw,
        expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
        expected_status_sha256=hashlib.sha256(status_raw).hexdigest(),
        expected_issuer_ref="local-owner-1",
        expected_fingerprint=FINGERPRINT,
        expected_purpose=purpose,
        now_utc=now_utc,
    )


def _fake_release(config: ptc.VerifiedOperationalTrustConfig) -> SimpleNamespace:
    status = IssuerStatus(
        issuer_ref=config.parsed.issuer_ref,
        fingerprint=config.parsed.fingerprint_sha256,
        status_ref="status-1",
        status="ACTIVE",
        checked_at="2026-12-15T11:00:00Z",
        expires_at="2026-12-15T13:00:00Z",
    )
    return SimpleNamespace(
        trust_config_sha256=config.parsed.config_sha256,
        current_status=status,
    )


@pytest.mark.parametrize(
    ("purpose_or_role", "expected_role"),
    [
        ("BUILD", "BUILD"),
        ("OUTPUT_ATTESTATION", "OUTPUT_ATTESTATION"),
        ("RETRIEVAL", "RETRIEVAL"),
        ("ORDINARY_V2_BUILD", "BUILD"),
        ("ORDINARY_V2_SOURCE_RIGHTS", "BUILD"),
        ("ORDINARY_V2_OUTPUT_ATTESTATION", "OUTPUT_ATTESTATION"),
        ("LOCAL_V2_SERVING", "RETRIEVAL"),
    ],
)
def test_verify_pinned_operational_purpose_maps_all_allowed_roles(purpose_or_role, expected_role):
    config = _make_verified_config(("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"))
    assert ptc.verify_pinned_operational_purpose(config, purpose_or_role, now_utc=NOW) == expected_role
    assert ptc.verify_pinned_operational_purpose(config, purpose_or_role, now_utc=AT_EFFECTIVE) == expected_role
    offset_now = NOW.astimezone(timezone(timedelta(hours=3)))
    assert ptc.verify_pinned_operational_purpose(config, purpose_or_role, now_utc=offset_now) == expected_role


@pytest.mark.parametrize(
    ("permitted_roles", "denied_purpose"),
    [
        (("BUILD",), "OUTPUT_ATTESTATION"),
        (("BUILD",), "RETRIEVAL"),
        (("BUILD",), "ORDINARY_V2_OUTPUT_ATTESTATION"),
        (("BUILD",), "LOCAL_V2_SERVING"),
        (("RETRIEVAL",), "BUILD"),
        (("RETRIEVAL",), "ORDINARY_V2_BUILD"),
        (("RETRIEVAL",), "ORDINARY_V2_SOURCE_RIGHTS"),
        (("OUTPUT_ATTESTATION",), "LOCAL_V2_SERVING"),
    ],
)
def test_verify_pinned_operational_purpose_rejects_withheld_roles(permitted_roles, denied_purpose):
    config = _make_verified_config(permitted_roles)
    with pytest.raises(PilotAuthorityUnavailable, match="does not permit"):
        ptc.verify_pinned_operational_purpose(config, denied_purpose, now_utc=NOW)


@pytest.mark.parametrize("unknown", ["UNKNOWN_PURPOSE", "ADMIN", "", None, 123])
def test_verify_pinned_operational_purpose_rejects_unknown_purposes(unknown):
    config = _make_verified_config(("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"))
    with pytest.raises(PilotAuthorityUnavailable, match="unsupported"):
        ptc.verify_pinned_operational_purpose(config, unknown, now_utc=NOW)


@pytest.mark.parametrize(
    "bad_now",
    [datetime(2026, 12, 15, 12, 0), "2026-12-15T12:00:00Z", None],
)
def test_verify_pinned_operational_purpose_rejects_naive_or_invalid_time(bad_now):
    config = _make_verified_config(("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"))
    with pytest.raises(PilotAuthorityUnavailable, match="timezone-aware"):
        ptc.verify_pinned_operational_purpose(config, "BUILD", now_utc=bad_now)


@pytest.mark.parametrize("out_of_window", [BEFORE_EFFECTIVE, AT_EXPIRES, AFTER_EXPIRES])
def test_verify_pinned_operational_purpose_rejects_outside_validity_window(out_of_window):
    config = _make_verified_config(("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"))
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        ptc.verify_pinned_operational_purpose(config, "BUILD", now_utc=out_of_window)


def test_verify_pinned_operational_purpose_rejects_unsealed_and_preserves_low_level_helper():
    config = _make_verified_config(("BUILD",))
    ptc.require_pinned_operational_role(config, "BUILD")
    with pytest.raises(PilotAuthorityUnavailable, match="does not permit"):
        ptc.require_pinned_operational_role(config, "RETRIEVAL")
    fake_unsealed = SimpleNamespace(parsed=config.parsed, _seal=object())
    with pytest.raises(PilotAuthorityUnavailable, match="unavailable"):
        ptc.verify_pinned_operational_purpose(fake_unsealed, "BUILD", now_utc=NOW)


@pytest.mark.parametrize(
    ("purpose", "permitted_roles"),
    [
        ("ORDINARY_V2_BUILD", ("BUILD",)),
        ("ORDINARY_V2_SOURCE_RIGHTS", ("BUILD",)),
        ("ORDINARY_V2_OUTPUT_ATTESTATION", ("OUTPUT_ATTESTATION",)),
        ("LOCAL_V2_SERVING", ("RETRIEVAL",)),
    ],
)
def test_owner_local_snapshot_allows_matching_pinned_role(monkeypatch, purpose, permitted_roles):
    pinned = _make_verified_config(permitted_roles)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    monkeypatch.setattr(local_auth, "_build_signature_verifier", lambda _runtime: _DummyVerifier())
    snapshot = _load_snapshot(purpose, NOW)
    assert snapshot.classification == "OWNER_CONTROLLED_LOCAL"
    assert snapshot.purpose == purpose


@pytest.mark.parametrize(
    ("purpose", "permitted_roles"),
    [
        ("ORDINARY_V2_BUILD", ("RETRIEVAL",)),
        ("ORDINARY_V2_SOURCE_RIGHTS", ("OUTPUT_ATTESTATION",)),
        ("ORDINARY_V2_OUTPUT_ATTESTATION", ("BUILD",)),
        ("LOCAL_V2_SERVING", ("BUILD",)),
        ("UNMAPPED_LOCAL_PURPOSE", ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL")),
    ],
)
def test_owner_local_snapshot_denies_withheld_role_or_unknown_purpose(
    monkeypatch, purpose, permitted_roles
):
    pinned = _make_verified_config(permitted_roles)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    monkeypatch.setattr(local_auth, "_build_signature_verifier", lambda _runtime: _DummyVerifier())
    with pytest.raises(local_auth.LocalV2AuthorityDenied, match="denies purpose"):
        _load_snapshot(purpose, NOW)


@pytest.mark.parametrize(
    ("root_effective", "root_expires"),
    [
        ("2026-12-16T00:00:00Z", "2026-12-20T00:00:00Z"),
        ("2026-12-10T00:00:00Z", "2026-12-15T12:00:00Z"),
    ],
)
def test_owner_local_snapshot_denies_expired_or_future_root_config(
    monkeypatch, root_effective, root_expires
):
    pinned = _make_verified_config(
        ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"),
        effective_at=root_effective,
        expires_at=root_expires,
    )
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    monkeypatch.setattr(local_auth, "_build_signature_verifier", lambda _runtime: _DummyVerifier())
    with pytest.raises(local_auth.LocalV2AuthorityDenied, match="validity window"):
        _load_snapshot("LOCAL_V2_SERVING", NOW)


def test_test_only_local_snapshot_remains_isolated_from_root_config(monkeypatch):
    def _fail_root_load():
        raise AssertionError("TEST_ONLY must not load root-pinned config")

    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", _fail_root_load)
    monkeypatch.setattr(local_auth, "_build_signature_verifier", lambda _runtime: _DummyVerifier())
    snapshot = _load_snapshot("LOCAL_V2_SERVING", NOW, classification="TEST_ONLY")
    assert snapshot.test_only is True


@pytest.mark.parametrize(
    ("permitted_roles", "check_now", "match"),
    [
        (("RETRIEVAL",), NOW, "does not permit BUILD"),
        (("BUILD",), BEFORE_EFFECTIVE, "validity window"),
        (("BUILD",), AT_EXPIRES, "validity window"),
        (("BUILD",), "2026-12-20T00:00:00Z", "validity window"),
        (("BUILD",), datetime(2026, 12, 15, 12, 0), "timezone-aware"),
    ],
)
def test_pilot_release_verifier_enforces_unified_role_and_validity(
    monkeypatch, permitted_roles, check_now, match
):
    pinned = _make_verified_config(permitted_roles)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    with pytest.raises(PilotAuthorityUnavailable, match=match):
        verify_pinned_pilot_operational_release(
            b"{}",
            expected_digest="0" * 64,
            now=check_now,
            expected_payload={"attempt_id": "a1"},
        )


@pytest.mark.parametrize(
    ("permitted_roles", "check_now", "match"),
    [
        (("BUILD",), NOW, "does not permit OUTPUT_ATTESTATION"),
        (("OUTPUT_ATTESTATION",), BEFORE_EFFECTIVE, "validity window"),
        (("OUTPUT_ATTESTATION",), AT_EXPIRES, "validity window"),
        (("OUTPUT_ATTESTATION",), datetime(2026, 12, 15, 12, 0), "timezone-aware"),
    ],
)
def test_pilot_attestation_loader_enforces_unified_role_and_validity(
    monkeypatch, permitted_roles, check_now, match
):
    pinned = _make_verified_config(permitted_roles)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    with pytest.raises(PilotAuthorityUnavailable, match=match):
        _load_output_attestation_config(_fake_release(pinned), check_now)


@pytest.mark.parametrize("role", ["BUILD", "RETRIEVAL"])
@pytest.mark.parametrize(
    "case",
    [
        (("OUTPUT_ATTESTATION",), NOW, "does not permit"),
        (("BUILD", "RETRIEVAL"), BEFORE_EFFECTIVE, "validity window"),
        (("BUILD", "RETRIEVAL"), AT_EXPIRES, "validity window"),
        (("BUILD", "RETRIEVAL"), datetime(2026, 12, 15, 12, 0), "timezone-aware"),
    ],
)
def test_pilot_phase_loader_enforces_unified_role_and_validity(monkeypatch, role, case):
    permitted_roles, check_now, match = case
    pinned = _make_verified_config(permitted_roles)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    with pytest.raises(PilotAuthorityUnavailable, match=match):
        _load_matching_pinned_role_config(_fake_release(pinned), role, check_now)


@pytest.mark.parametrize(
    ("permitted_roles", "window", "match"),
    [
        (("BUILD",), ("2020-01-01T00:00:00Z", "2099-01-01T00:00:00Z"), "does not permit RETRIEVAL"),
        (("RETRIEVAL",), ("2020-01-01T00:00:00Z", "2021-01-01T00:00:00Z"), "validity window"),
        (("RETRIEVAL",), ("2098-01-01T00:00:00Z", "2099-01-01T00:00:00Z"), "validity window"),
    ],
)
def test_transport_open_without_context_enforces_unified_role_and_validity(
    monkeypatch, permitted_roles, window, match
):
    effective_at, expires_at = window
    pinned = _make_verified_config(permitted_roles, effective_at=effective_at, expires_at=expires_at)
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    fake_cfg = SimpleNamespace(authority_mode="HARDWARE_SE")
    with pytest.raises(PilotAuthorityUnavailable, match=match):
        transport._open_without_injected_context(fake_cfg, None, b"{}", None)


def test_pilot_callers_allow_active_matching_pinned_roles(monkeypatch):
    pinned = _make_verified_config(
        ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL"),
        effective_at="2020-01-01T00:00:00Z",
        expires_at="2099-01-01T00:00:00Z",
    )
    monkeypatch.setattr(ptc, "load_pinned_operational_trust_config", lambda: pinned)
    release = _fake_release(pinned)
    assert _load_output_attestation_config(release, NOW) is pinned
    loaded, _snapshot, _status = _load_matching_pinned_role_config(release, "BUILD", NOW)
    assert loaded is pinned
    loaded_ret, _snapshot_ret, _status_ret = _load_matching_pinned_role_config(
        release, "RETRIEVAL", NOW
    )
    assert loaded_ret is pinned
    seen: list[datetime] = []
    monkeypatch.setattr(
        transport, "_check_live_hardware_se_status", lambda _c, _s, ts: seen.append(ts)
    )
    with pytest.raises(ValueError, match="ACTUAL_PILOT_LIVE_SUPERVISED_SESSION_REQUIRED"):
        transport._open_without_injected_context(
            SimpleNamespace(authority_mode="HARDWARE_SE"), None, b"{}", None
        )
    assert len(seen) == 1 and seen[0].tzinfo is not None
