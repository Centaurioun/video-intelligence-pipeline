"""Unit tests for release, phase, and status verifiers enforcing pinned trust windows (OT-2026-016)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.vip_fvs.unit._pinned_trust_window_test_helpers import (
    HEX_A,
    SignerFixture,
    StatusSpec,
    build_phase_payload,
    build_status_payload,
    iso_utc,
    patch_status_datetime,
    retrieval_phase_payload,
    setup_pinned_release_context,
)
from vip_fvs import pilot_operational_status as status_mod
from vip_fvs import pilot_trust_config as trust_mod
from vip_fvs._pilot_authority_common import (
    PILOT_OPERATIONAL_RELEASE_DOMAIN,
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
    OperationalStatusError,
    load_current_operational_status,
)


def test_release_verification_rejects_inactive_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = setup_pinned_release_context(monkeypatch)
    effective, expires = ctx["effective"], ctx["expires"]

    with pytest.raises(PilotAuthorityUnavailable):
        verify_pinned_pilot_operational_release(
            ctx["release_env"],
            expected_digest=ctx["release_digest"],
            now=effective - timedelta(seconds=1),
            expected_payload=ctx["release_payload"],
        )
    with pytest.raises(PilotAuthorityUnavailable):
        verify_pinned_pilot_operational_release(
            ctx["release_env"],
            expected_digest=ctx["release_digest"],
            now=expires,
            expected_payload=ctx["release_payload"],
        )


def test_release_verification_rejects_bounds_exceeding_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = setup_pinned_release_context(monkeypatch)
    signer = ctx["signer"]
    effective, expires, active_now = ctx["effective"], ctx["expires"], ctx["active_now"]

    wider_payload = dict(ctx["release_payload"])
    wider_payload["expires_at"] = iso_utc(expires + timedelta(seconds=1))
    wider_env, wider_digest = signer.sign_envelope(wider_payload, PILOT_OPERATIONAL_RELEASE_DOMAIN)
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_operational_release(
            wider_env,
            expected_digest=wider_digest,
            now=active_now,
            expected_payload=wider_payload,
        )

    earlier_payload = dict(ctx["release_payload"])
    earlier_payload["valid_from"] = iso_utc(effective - timedelta(seconds=1))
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


def test_release_revalidation_fails_closed_after_config_expiry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = setup_pinned_release_context(monkeypatch)
    verified_release = verify_pinned_pilot_operational_release(
        ctx["release_env"],
        expected_digest=ctx["release_digest"],
        now=ctx["active_now"],
        expected_payload=ctx["release_payload"],
    )
    with pytest.raises(PilotAuthorityUnavailable):
        revalidate_pilot_operational_release(verified_release, now=ctx["expires"])


def test_build_phase_verifier_enforces_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = setup_pinned_release_context(monkeypatch)
    signer = ctx["signer"]
    effective, expires, active_now = ctx["effective"], ctx["expires"], ctx["active_now"]
    release = verify_pinned_pilot_operational_release(
        ctx["release_env"],
        expected_digest=ctx["release_digest"],
        now=active_now,
        expected_payload=ctx["release_payload"],
    )

    bad_payload = build_phase_payload(
        signer, issued_at=iso_utc(effective), expires_at=iso_utc(expires + timedelta(seconds=1))
    )
    bad_env, bad_digest = signer.sign_envelope(bad_payload, PILOT_PHASE_SIGNATURE_DOMAIN)
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_build_authority(
            bad_env,
            expected_digest=bad_digest,
            expected_payload=bad_payload,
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


def test_retrieval_phase_verifier_enforces_config_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ctx = setup_pinned_release_context(monkeypatch)
    signer = ctx["signer"]
    effective, expires, active_now = ctx["effective"], ctx["expires"], ctx["active_now"]
    release = verify_pinned_pilot_operational_release(
        ctx["release_env"],
        expected_digest=ctx["release_digest"],
        now=active_now,
        expected_payload=ctx["release_payload"],
    )
    verified_build = verify_pinned_pilot_build_authority(
        ctx["build_env"],
        expected_digest=ctx["build_digest"],
        expected_payload=ctx["build_payload"],
        operational_release=release,
        now=active_now,
    )

    bad_payload = retrieval_phase_payload(
        signer,
        build_digest=ctx["build_digest"],
        issued_at=iso_utc(effective - timedelta(seconds=1)),
        expires_at=iso_utc(expires),
    )
    bad_env, bad_digest = signer.sign_envelope(bad_payload, PILOT_PHASE_SIGNATURE_DOMAIN)
    with pytest.raises(PilotAuthorityError):
        verify_pinned_pilot_retrieval_authority(
            bad_env,
            expected_digest=bad_digest,
            expected_payload=bad_payload,
            build_authority=verified_build,
            operational_release=release,
            now=active_now,
        )

    ret_payload = retrieval_phase_payload(
        signer,
        build_digest=ctx["build_digest"],
        issued_at=iso_utc(effective),
        expires_at=iso_utc(expires),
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


def test_load_current_operational_status_accepts_bounded_active_window(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    signer = SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    active_now = datetime(2026, 6, 1, 11, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=iso_utc(effective), expires_at=iso_utc(expires))
    status_file = tmp_path / "operational-status.json"

    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: config)
    monkeypatch.setattr(status_mod, "STATUS_PATH", status_file)
    monkeypatch.setattr(status_mod, "HIGH_WATER_PATH", tmp_path / "high-water")
    patch_status_datetime(monkeypatch, active_now)

    spec = StatusSpec(
        config_sha256=config.parsed.config_sha256,
        release_sha256=HEX_A,
        issued_at=iso_utc(active_now),
        expires_at=iso_utc(active_now + timedelta(minutes=10)),
    )
    ok_raw, _ = signer.sign_envelope(build_status_payload(signer, spec), STATUS_DOMAIN)
    status_file.write_bytes(ok_raw)
    loaded = load_current_operational_status(
        expected_release_sha256=HEX_A, expected_attempt_id="attempt-1"
    )
    assert loaded.sequence == 1


def test_load_current_operational_status_rejects_overlong_and_inactive_windows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    signer = SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    near_expiry = expires - timedelta(minutes=2)
    config = signer.make_trust_config(effective_at=iso_utc(effective), expires_at=iso_utc(expires))
    status_file = tmp_path / "operational-status.json"

    monkeypatch.setattr(trust_mod, "load_pinned_operational_trust_config", lambda: config)
    monkeypatch.setattr(status_mod, "STATUS_PATH", status_file)
    monkeypatch.setattr(status_mod, "HIGH_WATER_PATH", tmp_path / "high-water")
    patch_status_datetime(monkeypatch, near_expiry)

    spec = StatusSpec(
        config_sha256=config.parsed.config_sha256,
        release_sha256=HEX_A,
        issued_at=iso_utc(near_expiry),
        expires_at=iso_utc(expires + timedelta(minutes=1)),
        sequence=2,
    )
    overlong_raw, _ = signer.sign_envelope(build_status_payload(signer, spec), STATUS_DOMAIN)
    status_file.write_bytes(overlong_raw)
    with pytest.raises(OperationalStatusError):
        load_current_operational_status(
            expected_release_sha256=HEX_A, expected_attempt_id="attempt-1"
        )

    patch_status_datetime(monkeypatch, expires)
    with pytest.raises(PilotAuthorityUnavailable):
        load_current_operational_status(
            expected_release_sha256=HEX_A, expected_attempt_id="attempt-1"
        )

    patch_status_datetime(monkeypatch, effective - timedelta(seconds=1))
    with pytest.raises(PilotAuthorityUnavailable):
        load_current_operational_status(
            expected_release_sha256=HEX_A, expected_attempt_id="attempt-1"
        )
