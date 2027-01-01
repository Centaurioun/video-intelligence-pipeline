"""Unit tests for pinned operational trust config validity-window enforcement (OT-2026-016)."""
from __future__ import annotations

import base64
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import (
    _pilot_authority_attestation as attestation_mod,
    _pilot_authority_phase as phase_mod,
    _pilot_authority_release as release_mod,
    actual_pilot_search_transport as transport_mod,
    local_v2_authority,
    pilot_authority,
    pilot_operational_status as status_mod,
    pilot_trust_config as trust_mod,
)
from vip_fvs.pilot_authority import PilotRunBudget
from vip_fvs._pilot_authority_common import (
    IssuerStatus,
    PILOT_OPERATIONAL_RELEASE_SCHEMA,
    PILOT_OUTPUT_ATTESTATION_SCHEMA,
    PilotAuthorityError,
    PilotAuthorityUnavailable,
    PilotBuildAuthority,
    PilotTrustSnapshot,
    VerifiedPilotOperationalRelease,
    _VERIFIED_AUTHORITY_SEAL,
    _VERIFIED_OPERATIONAL_RELEASE_SEAL,
)
from vip_fvs.source_authority.contracts import ALGORITHM, TrustAnchor, fingerprint_public_key
from vip_fvs.source_authority.signature_check import TrustStore

PUBLIC_KEY = b"\x04" + b"k" * 64
FINGERPRINT = fingerprint_public_key(PUBLIC_KEY)
ISSUER_REF = "owner-local-1"
HEX_64 = "a" * 64
HEX_40 = "b" * 40
TEST_SIG_BYTES = b"test-signature"
TEST_SIG_B64 = base64.b64encode(TEST_SIG_BYTES).decode("ascii")

WINDOW_START = "2026-06-01T10:00:00Z"
WINDOW_MID = "2026-06-01T11:00:00Z"
WINDOW_END = "2026-06-01T12:00:00Z"


class _AcceptTestSigVerifier:
    def verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        return public_key == PUBLIC_KEY and signature == TEST_SIG_BYTES


@dataclass(frozen=True)
class _TrustWindow:
    effective_at: str = WINDOW_START
    expires_at: str = WINDOW_END
    permitted_roles: tuple[str, ...] = ("BUILD", "OUTPUT_ATTESTATION", "RETRIEVAL")


def _build_v3_trust_config_bytes(*, window: _TrustWindow | None = None) -> tuple[bytes, str]:
    spec = window or _TrustWindow()
    doc = {
        "schema_id": trust_mod.OWNER_LOCAL_CONFIG_SCHEMA,
        "config_id": "owner-local-cfg-1",
        "issuer_ref": ISSUER_REF,
        "algorithm": ALGORITHM,
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"),
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "owner-local-prov-1",
        "effective_at": spec.effective_at,
        "expires_at": spec.expires_at,
        "scope_id": trust_mod.ROLE_CONFIG_SCOPE,
        "permitted_roles": list(spec.permitted_roles),
        "helper": {
            "path": str(trust_mod.HELPER_PATH),
            "bundle_identifier": "com.centaurioun.vip.SourceAuthorityHelper",
            "team_identifier": "ABCDE12345",
            "signer_profile": "APPLE_DEVELOPMENT_LOCAL_V1",
            "leaf_certificate_sha256": "c" * 64,
            "executable_sha256": "d" * 64,
            "entitlements": {},
            "code_signing_options": ["CS_REQUIRE_LV", "CS_RUNTIME"],
        },
    }
    raw = canonical_bytes(doc)
    return raw, hashlib.sha256(raw).hexdigest()


def _install_pinned_trust_files(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    window: _TrustWindow | None = None,
) -> str:
    config_file = tmp_path / "operational-trust.json"
    digest_file = tmp_path / "operational-trust.sha256"
    helper_file = tmp_path / "SourceAuthorityHelper"
    helper_file.write_bytes(b"helper")
    monkeypatch.setattr(trust_mod, "HELPER_PATH", helper_file)
    raw, digest = _build_v3_trust_config_bytes(window=window)
    config_file.write_bytes(raw)
    digest_file.write_text(digest + "\n", encoding="ascii")
    monkeypatch.setattr(trust_mod, "CONFIG_PATH", config_file)
    monkeypatch.setattr(trust_mod, "APPROVED_DIGEST_PATH", digest_file)
    monkeypatch.setattr(trust_mod, "root_protected_deployment_path", lambda _p: True)
    monkeypatch.setattr(trust_mod, "MacOSSignatureVerifier", lambda _rt: _AcceptTestSigVerifier())
    return digest


def _make_sealed_trust_config(
    *, window: _TrustWindow | None = None
) -> trust_mod.VerifiedOperationalTrustConfig:
    raw, digest = _build_v3_trust_config_bytes(window=window)
    parsed = trust_mod.parse_operational_trust_config(raw, approved_sha256=digest)
    store = TrustStore(
        {ISSUER_REF: TrustAnchor(ISSUER_REF, FINGERPRINT, PUBLIC_KEY)},
        _AcceptTestSigVerifier(),
    )
    return trust_mod.VerifiedOperationalTrustConfig(
        parsed, store, _seal=trust_mod._VERIFIED_CONFIG_SEAL
    )


def _signed_envelope(payload: dict[str, Any]) -> tuple[bytes, str]:
    envelope = {
        "algorithm": ALGORITHM,
        "payload": payload,
        "signature": TEST_SIG_B64,
    }
    return canonical_bytes(envelope), hashlib.sha256(canonical_bytes(payload)).hexdigest()


def _make_status_envelope(
    config_sha256: str,
    *,
    overrides: dict[str, Any] | None = None,
) -> tuple[bytes, dict[str, Any]]:
    payload: dict[str, Any] = {
        "schema_id": status_mod.STATUS_SCHEMA,
        "issuer_ref": ISSUER_REF,
        "fingerprint": FINGERPRINT,
        "config_sha256": config_sha256,
        "release_sha256": HEX_64,
        "status_ref": "status-1",
        "attempt_id": "attempt-1",
        "sequence": 1,
        "status": "ACTIVE",
        "checked_at": "2026-06-01T10:58:00Z",
        "issued_at": "2026-06-01T10:58:00Z",
        "expires_at": "2026-06-01T11:10:00Z",
    }
    extra = overrides or {}
    payload.update(extra)
    if "issued_at" in extra and "checked_at" not in extra:
        payload["checked_at"] = extra["issued_at"]
    raw, _ = _signed_envelope(payload)
    return raw, payload


def _make_release_payload(
    status_payload: dict[str, Any],
    *,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": PILOT_OPERATIONAL_RELEASE_SCHEMA,
        "release_id": "release-1",
        "issuer_ref": ISSUER_REF,
        "issuer_fingerprint": FINGERPRINT,
        "status_ref": status_payload["status_ref"],
        "status_snapshot_sha256": status_mod.status_snapshot_sha256(status_payload),
        "operation": "BUILD",
        "source_id": "src-1",
        "corpus_id": "corpus-1",
        "attempt_id": status_payload["attempt_id"],
        "reservation_id": "res-1",
        "evidence_namespace": "/tmp/vip-evidence",
        "operational_scope_sha256": HEX_64,
        "build_authority_sha256": HEX_64,
        "workload_sha256": HEX_64,
        "operational_validator_sha256": HEX_64,
        "execution_identity_sha256": HEX_64,
        "runtime_representation_identity_sha256": HEX_64,
        "source_window_authorization_sha256": HEX_64,
        "authorization_refs": ["auth-1"],
        "source_commit": HEX_40,
        "source_tree": HEX_40,
        "source_implementation_digests": {
            "local_semantic": HEX_64,
            "model_loader": HEX_64,
            "qualification": HEX_64,
            "observer": HEX_64,
        },
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 10,
            "max_wall_clock_seconds": 60,
            "max_rss_bytes": 1024,
            "max_mps_driver_bytes": 1024,
            "max_temp_bytes": 1024,
        },
        "issued_at": "2026-06-01T10:30:00Z",
        "valid_from": "2026-06-01T10:30:00Z",
        "expires_at": "2026-06-01T11:30:00Z",
    }
    if overrides:
        payload.update(overrides)
    return payload


def _make_sealed_release(
    config: trust_mod.VerifiedOperationalTrustConfig,
    *,
    build_digest: str = HEX_64,
) -> VerifiedPilotOperationalRelease:
    status = IssuerStatus(
        issuer_ref=ISSUER_REF,
        fingerprint=FINGERPRINT,
        status_ref="status-1",
        status="ACTIVE",
        checked_at="2026-06-01T10:58:00Z",
        sequence=1,
        authenticated_sha256="e" * 64,
        config_sha256=config.parsed.config_sha256,
        release_sha256=HEX_64,
        attempt_id="attempt-1",
        expires_at="2026-06-01T11:10:00Z",
    )
    snapshot = PilotTrustSnapshot(
        config.trust_store,
        {ISSUER_REF: status},
        config.parsed.config_sha256,
    )
    payload = {
        "operation": "BUILD",
        "build_authority_sha256": build_digest,
        "attempt_id": "attempt-1",
        "workload_sha256": HEX_64,
        "reservation_id": "res-1",
        "issuer_ref": ISSUER_REF,
        "issuer_fingerprint": FINGERPRINT,
    }
    return VerifiedPilotOperationalRelease(
        release_id="release-1",
        digest=HEX_64,
        envelope_bytes=b"{}",
        payload=payload,
        trust_snapshot=snapshot,
        status_revalidator=lambda: snapshot,
        test_only=False,
        current_status=status,
        trust_config_sha256=config.parsed.config_sha256,
        _seal=_VERIFIED_OPERATIONAL_RELEASE_SEAL,
    )


def _make_sealed_build_authority(
    config: trust_mod.VerifiedOperationalTrustConfig,
    release: VerifiedPilotOperationalRelease,
    *,
    digest: str = HEX_64,
) -> PilotBuildAuthority:
    budget = PilotRunBudget(
        "build-1",
        digest,
        {"max_queries": 1, "max_assets": 1, "max_windows": 1, "max_wall_clock_seconds": 60},
        HEX_64,
        (HEX_64,),
        allow_open_queries=False,
        _seal=PilotRunBudget._SEAL,
    )
    return PilotBuildAuthority(
        authority_id="build-1",
        digest=digest,
        payload={"issuer_ref": ISSUER_REF, "issued_at": WINDOW_START, "expires_at": WINDOW_END},
        run_budget=budget,
        _seal=_VERIFIED_AUTHORITY_SEAL,
        test_only=False,
        trust_config_sha256=config.parsed.config_sha256,
        envelope_bytes=b"{}",
        expected_payload={},
        operational_release=release,
    )


# ---------------------------------------------------------------------------
# 1. Loader contract tests
# ---------------------------------------------------------------------------


def test_default_loader_uses_current_utc_and_rejects_expired_trust(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_pinned_trust_files(monkeypatch, tmp_path)

    class Clock(datetime):
        current = WINDOW_MID

        @classmethod
        def now(cls, tz=None):
            assert tz == timezone.utc
            return cls.fromisoformat(cls.current)

    monkeypatch.setattr(trust_mod, "datetime", Clock)
    assert trust_mod.load_pinned_operational_trust_config().parsed.issuer_ref == ISSUER_REF
    Clock.current = WINDOW_END
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        trust_mod.load_pinned_operational_trust_config()


@pytest.mark.parametrize(
    "bad_now",
    [
        "2026-06-01",
        "not-a-timestamp",
        "2026-06-01T11:00:00+00:00",
        datetime(2026, 6, 1, 11, 0, 0),  # naive datetime
        12345,
    ],
)
def test_loader_rejects_malformed_or_naive_now_utc(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, bad_now: Any
) -> None:
    _install_pinned_trust_files(monkeypatch, tmp_path)
    with pytest.raises(PilotAuthorityUnavailable):
        trust_mod.load_pinned_operational_trust_config(now_utc=bad_now)


def test_loader_enforces_half_open_validity_window(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_pinned_trust_files(monkeypatch, tmp_path)

    # Before effective_at -> fail closed
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        trust_mod.load_pinned_operational_trust_config(now_utc="2026-06-01T09:59:59Z")

    # At effective_at (inclusive) -> succeeds
    loaded_start = trust_mod.load_pinned_operational_trust_config(now_utc=WINDOW_START)
    assert loaded_start.parsed.effective_at == WINDOW_START

    # Inside window with non-UTC aware datetime (13:00+02:00 == 11:00Z) -> succeeds
    aware_plus_two = datetime(2026, 6, 1, 13, 0, 0, tzinfo=timezone(timedelta(hours=2)))
    loaded_mid = trust_mod.load_pinned_operational_trust_config(now_utc=aware_plus_two)
    assert loaded_mid.parsed.issuer_ref == ISSUER_REF

    # At expires_at (exclusive) -> fail closed
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        trust_mod.load_pinned_operational_trust_config(now_utc=WINDOW_END)

    # After expires_at -> fail closed
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        trust_mod.load_pinned_operational_trust_config(now_utc="2026-06-01T12:00:01Z")


def test_parse_operational_trust_config_remains_clock_free() -> None:
    raw, digest = _build_v3_trust_config_bytes(
        window=_TrustWindow(effective_at="2019-01-01T00:00:00Z", expires_at="2019-01-02T00:00:00Z"),
    )
    parsed = trust_mod.parse_operational_trust_config(raw, approved_sha256=digest)
    assert parsed.test_only is True
    assert parsed.effective_at == "2019-01-01T00:00:00Z"


# ---------------------------------------------------------------------------
# 2. Operational status workflow
# ---------------------------------------------------------------------------


def test_load_current_operational_status_enforces_config_window_before_high_water(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config_digest = _install_pinned_trust_files(monkeypatch, tmp_path)
    status_file = tmp_path / "operational-status.json"
    hw_dir = tmp_path / "high-water"
    monkeypatch.setattr(status_mod, "STATUS_PATH", status_file)
    monkeypatch.setattr(status_mod, "HIGH_WATER_PATH", hw_dir)

    # Inactive trust config at now_utc -> fails closed at loader
    raw_ok, _ = _make_status_envelope(config_digest)
    status_file.write_bytes(raw_ok)
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        status_mod.load_current_operational_status(
            expected_release_sha256=HEX_64,
            expected_attempt_id="attempt-1",
            now_utc=WINDOW_END,
        )

    early_status, _ = _make_status_envelope(
        config_digest,
        overrides={"issued_at": "2026-06-01T09:59:00Z", "expires_at": "2026-06-01T10:05:00Z"},
    )
    status_file.write_bytes(early_status)
    with pytest.raises(status_mod.OperationalStatusError, match="exceeds pinned trust"):
        status_mod.load_current_operational_status(
            expected_release_sha256=HEX_64, expected_attempt_id="attempt-1", now_utc=WINDOW_START,
        )
    assert not hw_dir.exists()

    # Status expires_at exceeds config expires_at -> rejected before high-water write
    raw_exceeds, _ = _make_status_envelope(
        config_digest,
        overrides={"issued_at": "2026-06-01T11:55:00Z", "expires_at": "2026-06-01T12:05:00Z"},
    )
    status_file.write_bytes(raw_exceeds)
    with pytest.raises(status_mod.OperationalStatusError, match="exceeds pinned trust"):
        status_mod.load_current_operational_status(
            expected_release_sha256=HEX_64,
            expected_attempt_id="attempt-1",
            now_utc="2026-06-01T11:56:00Z",
        )
    assert not hw_dir.exists()

    # Valid status within config window -> succeeds
    status_file.write_bytes(raw_ok)
    verified = status_mod.load_current_operational_status(
        expected_release_sha256=HEX_64,
        expected_attempt_id="attempt-1",
        now_utc=WINDOW_MID,
    )
    assert verified.status == "ACTIVE"


# ---------------------------------------------------------------------------
# 3. Release verification and revalidation workflow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("overrides", [
    {"issued_at": "2026-06-01T09:59:59Z"},
    {"valid_from": "2026-06-01T09:59:59Z"},
    {"expires_at": "2026-06-01T12:30:00Z"},
])
def test_verify_and_revalidate_pinned_release_enforce_trust_window(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, overrides: dict[str, str]
) -> None:
    config_digest = _install_pinned_trust_files(monkeypatch, tmp_path)
    status_file = tmp_path / "operational-status.json"
    hw_dir = tmp_path / "high-water"
    monkeypatch.setattr(status_mod, "STATUS_PATH", status_file)
    monkeypatch.setattr(status_mod, "HIGH_WATER_PATH", hw_dir)

    # Build a valid release payload and matching status envelope
    dummy_status = {
        "issuer_ref": ISSUER_REF,
        "fingerprint": FINGERPRINT,
        "status_ref": "status-1",
        "status": "ACTIVE",
        "checked_at": "2026-06-01T10:58:00Z",
        "attempt_id": "attempt-1",
    }
    release_payload = _make_release_payload(dummy_status)
    release_bytes, release_digest = _signed_envelope(release_payload)
    status_raw, _ = _make_status_envelope(
        config_digest,
        overrides={"release_sha256": release_digest},
    )
    status_file.write_bytes(status_raw)

    # Verify succeeds at WINDOW_MID
    verified = release_mod.verify_pinned_pilot_operational_release(
        release_bytes,
        expected_digest=release_digest,
        now=WINDOW_MID,
        expected_payload=release_payload,
    )
    assert verified.digest == release_digest

    refreshed = release_mod.revalidate_pilot_operational_release(verified, now=WINDOW_MID)
    assert refreshed.digest == release_digest
    injected = replace(verified, status_revalidator=lambda: verified.trust_snapshot)
    assert release_mod.revalidate_pilot_operational_release(injected, now=WINDOW_MID).digest == release_digest

    # Revalidation passes `now` into pinned status refresher -> fails once config expires
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        release_mod.revalidate_pilot_operational_release(verified, now=WINDOW_END)

    exceeding_payload = _make_release_payload(dummy_status, overrides=overrides)
    exceeding_bytes, exceeding_digest = _signed_envelope(exceeding_payload)
    status_raw_2, _ = _make_status_envelope(
        config_digest,
        overrides={"release_sha256": exceeding_digest, "sequence": 2},
    )
    status_file.write_bytes(status_raw_2)
    with pytest.raises(PilotAuthorityError, match="exceeds pinned trust"):
        release_mod.verify_pinned_pilot_operational_release(
            exceeding_bytes,
            expected_digest=exceeding_digest,
            now=WINDOW_MID,
            expected_payload=exceeding_payload,
        )


# ---------------------------------------------------------------------------
# 4. BUILD and RETRIEVAL phase workflows
# ---------------------------------------------------------------------------


def test_pinned_build_and_retrieval_phase_pass_now_and_bound_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = _make_sealed_trust_config()
    release = _make_sealed_release(config)
    observed_nows: list[Any] = []

    def _fake_loader(*, now_utc: Any = None):
        observed_nows.append(now_utc)
        return config

    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", _fake_loader)
    monkeypatch.setattr(pilot_authority, "revalidate_pilot_operational_release", lambda rel, *, now: rel)

    # BUILD phase exceeding config.expires_at -> rejected
    bad_build = SimpleNamespace(
        authority_id="build-1",
        digest=HEX_64,
        payload={"issuer_ref": ISSUER_REF, "issued_at": WINDOW_START, "expires_at": "2026-06-01T13:00:00Z"},
        run_budget=None,
    )
    monkeypatch.setattr(pilot_authority, "verify_pilot_build_authority", lambda *a, **kw: bad_build)
    with pytest.raises(PilotAuthorityError, match="BUILD phase validity window exceeds"):
        phase_mod.verify_pinned_pilot_build_authority(
            b"{}",
            expected_digest=HEX_64,
            expected_payload={},
            operational_release=release,
            now=WINDOW_MID,
        )
    assert observed_nows == [WINDOW_MID]

    # RETRIEVAL phase exceeding config.effective_at -> rejected
    build_auth = _make_sealed_build_authority(config, release)
    bad_retrieval = SimpleNamespace(
        authority_id="ret-1",
        digest=HEX_64,
        build_authority_sha256=build_auth.digest,
        payload={"issuer_ref": ISSUER_REF, "issued_at": "2026-06-01T09:00:00Z", "expires_at": WINDOW_END},
        build_authority=build_auth,
        run_budget=build_auth.run_budget,
    )
    monkeypatch.setattr(pilot_authority, "verify_pilot_retrieval_authority", lambda *a, **kw: bad_retrieval)
    with pytest.raises(PilotAuthorityError, match="RETRIEVAL phase validity window exceeds"):
        phase_mod.verify_pinned_pilot_retrieval_authority(
            b"{}",
            expected_digest=HEX_64,
            expected_payload={},
            build_authority=build_auth,
            operational_release=release,
            now=WINDOW_MID,
        )
    assert observed_nows == [WINDOW_MID, WINDOW_MID]


# ---------------------------------------------------------------------------
# 5. Output attestation workflow
# ---------------------------------------------------------------------------


def test_output_attestation_passes_now_to_loader_and_rejects_exceeding_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = _make_sealed_trust_config()
    release = _make_sealed_release(config)
    build_auth = _make_sealed_build_authority(config, release)
    observed_output = SimpleNamespace(
        execution_output_evidence_sha256=HEX_64,
        execution_checkpoint_sha256=HEX_64,
    )
    observed_nows: list[Any] = []

    def _fake_loader(*, now_utc: Any = None):
        observed_nows.append(now_utc)
        return config

    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", _fake_loader)
    monkeypatch.setattr(
        attestation_mod, "_validate_attestation_proof_inputs", lambda *a, **kw: release
    )
    monkeypatch.setattr(
        attestation_mod, "_verify_observed_output_against_build", lambda *a, **kw: None
    )

    payload = {
        "schema_id": PILOT_OUTPUT_ATTESTATION_SCHEMA,
        "attestation_id": "att-1",
        "issuer_ref": ISSUER_REF,
        "issuer_fingerprint": FINGERPRINT,
        "status_ref": "status-1",
        "release_sha256": release.digest,
        "build_authority_sha256": build_auth.digest,
        "attempt_id": "attempt-1",
        "workload_sha256": HEX_64,
        "reservation_id": "res-1",
        "output_evidence_sha256": HEX_64,
        "build_checkpoint_sha256": HEX_64,
        "verification_result": "VERIFIED",
        "issued_at": WINDOW_START,
        "expires_at": "2026-06-01T12:30:00Z",  # exceeds config.expires_at
    }
    raw, digest = _signed_envelope(payload)
    with pytest.raises(PilotAuthorityError, match="outside current validity"):
        attestation_mod.verify_pinned_pilot_output_attestation(
            raw,
            expected_digest=digest,
            expected_payload=payload,
            operational_release=release,
            build_authority=build_auth,
            observed_output=observed_output,
            now=WINDOW_MID,
        )
    assert observed_nows == [WINDOW_MID]


# ---------------------------------------------------------------------------
# 6. Local v2 owner deployment profile workflow
# ---------------------------------------------------------------------------


def test_local_v2_owner_deployment_profile_passes_now_utc_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_pinned_trust_files(monkeypatch, tmp_path)
    config = {
        "schema_id": "vip_fvs.local_v2_trust_config.v1",
        "config_id": "local-v2-owner",
        "issuer_ref": ISSUER_REF,
        "algorithm": ALGORITHM,
        "public_key_x963": base64.b64encode(PUBLIC_KEY).decode("ascii"),
        "fingerprint_sha256": FINGERPRINT,
        "provenance_ref": "owner-local-prov-1",
        "classification": "OWNER_CONTROLLED_LOCAL",
        "permitted_purposes": ["LOCAL_V2_SERVING"],
        "helper_path": str(trust_mod.HELPER_PATH),
        "helper_bundle_identifier": "com.centaurioun.vip.SourceAuthorityHelper",
        "helper_team_identifier": "ABCDE12345",
        "effective_at": WINDOW_START,
        "expires_at": "2026-06-01T13:00:00Z",
    }
    status = {
        "schema_id": "vip_fvs.local_v2_trust_status.v1",
        "issuer_ref": ISSUER_REF,
        "fingerprint_sha256": FINGERPRINT,
        "status": "ACTIVE",
        "checked_at": "2026-06-01T11:55:00Z",
        "valid_until": "2026-06-01T12:30:00Z",
        "sequence": 1,
        "revoked_grant_ids": [],
    }
    config_raw, status_raw = canonical_bytes(config), canonical_bytes(status)
    # At 12:00Z, pinned v3 profile is expired -> denied
    with pytest.raises(local_v2_authority.LocalV2AuthorityDenied, match="pinned v3 deployment profile"):
        local_v2_authority.load_local_v2_trust_snapshot(
            config_raw,
            status_raw,
            expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
            expected_status_sha256=hashlib.sha256(status_raw).hexdigest(),
            expected_issuer_ref=ISSUER_REF,
            expected_fingerprint=FINGERPRINT,
            expected_purpose="LOCAL_V2_SERVING",
            now_utc=datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
        )


# ---------------------------------------------------------------------------
# 7. Live transport open-without-injected-context workflow
# ---------------------------------------------------------------------------


def test_transport_rejects_expired_profile_before_status_access(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _install_pinned_trust_files(monkeypatch, tmp_path)
    monkeypatch.setattr(transport_mod, "datetime", SimpleNamespace(now=lambda tz: datetime.fromisoformat(WINDOW_END)))
    monkeypatch.setattr(
        transport_mod, "_check_live_hardware_se_status",
        lambda *args: pytest.fail("expired trust must stop before status access"),
    )
    fake_config = SimpleNamespace(authority_mode="HARDWARE_SE")
    with pytest.raises(PilotAuthorityUnavailable, match="validity window"):
        transport_mod._open_without_injected_context(fake_config, None, b"{}", None)


def test_transport_status_uses_same_verification_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 6, 1, 11, tzinfo=timezone.utc)
    calls = []

    def load_status(**kwargs):
        calls.append(kwargs)
        return object()

    monkeypatch.setattr(status_mod, "load_current_operational_status", load_status)
    monkeypatch.setattr(transport_mod, "_validate_live_operational_status", lambda *args, **kwargs: None)
    config = SimpleNamespace(expected_operational_release_sha256=HEX_64, attempt_id="attempt-1")
    transport_mod._check_live_hardware_se_status(config, None, now)
    assert calls == [dict(expected_release_sha256=HEX_64, expected_attempt_id="attempt-1", now_utc=now)]
