"""Unit tests for pinned operational trust active-window and role guards (OT-2026-016)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import inspect
from typing import Any

import pytest

from tests.vip_fvs.unit._pinned_trust_window_test_helpers import SignerFixture, iso_utc
from vip_fvs import actual_pilot_search_transport as transport
from vip_fvs import pilot_trust_config as trust_mod
from vip_fvs._pilot_authority_common import PilotAuthorityUnavailable
from vip_fvs.pilot_trust_config import (
    load_pinned_operational_trust_config,
    require_pinned_operational_role,
    require_pinned_operational_trust_active,
)


def test_require_pinned_operational_trust_active_boundary_timestamps() -> None:
    signer = SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    config = signer.make_trust_config(effective_at=iso_utc(effective), expires_at=iso_utc(expires))

    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, effective - timedelta(seconds=1))
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, iso_utc(effective - timedelta(seconds=1)))

    require_pinned_operational_trust_active(config, effective)
    require_pinned_operational_trust_active(config, iso_utc(effective))
    require_pinned_operational_trust_active(config, expires - timedelta(seconds=1))
    require_pinned_operational_trust_active(config, iso_utc(expires - timedelta(seconds=1)))

    non_utc_offset = timezone(timedelta(hours=2))
    require_pinned_operational_trust_active(
        config, (expires - timedelta(seconds=1)).astimezone(non_utc_offset)
    )

    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, expires)
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, iso_utc(expires))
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
    signer = SignerFixture()
    config = signer.make_trust_config(
        effective_at="2026-06-01T10:00:00Z",
        expires_at="2026-06-01T12:00:00Z",
    )
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_trust_active(config, bad_now)


def test_require_pinned_operational_trust_active_rejects_unsealed_config() -> None:
    signer = SignerFixture()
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

    signer = SignerFixture()
    config = signer.make_trust_config(
        effective_at="2020-01-01T00:00:00Z",
        expires_at="2020-01-02T00:00:00Z",
        roles=("RETRIEVAL",),
    )
    require_pinned_operational_role(config, "RETRIEVAL")
    require_pinned_operational_role(config, "RETRIEVAL", now_utc="2020-01-01T12:00:00Z")
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_role(config, "RETRIEVAL", now_utc="2020-01-02T00:00:00Z")
    with pytest.raises(PilotAuthorityUnavailable):
        require_pinned_operational_role(config, "RETRIEVAL", now_utc=datetime(2020, 1, 1, 12, 0, 0))


def test_transport_open_without_injected_context_rejects_expired_trust_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    signer = SignerFixture()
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

    signer = SignerFixture()
    effective = datetime(2026, 6, 1, 10, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
    active_now = datetime(2026, 6, 1, 11, 0, 0)
    config = signer.make_trust_config(effective_at=iso_utc(effective), expires_at=iso_utc(expires))

    bounded = {"issued_at": iso_utc(effective), "expires_at": iso_utc(expires)}
    assert _attestation_within_validity_window(bounded, config, active_now) is True

    too_early = {
        "issued_at": iso_utc(effective - timedelta(seconds=1)),
        "expires_at": iso_utc(expires),
    }
    assert _attestation_within_validity_window(too_early, config, active_now) is False

    too_late = {
        "issued_at": iso_utc(effective),
        "expires_at": iso_utc(expires + timedelta(seconds=1)),
    }
    assert _attestation_within_validity_window(too_late, config, active_now) is False
