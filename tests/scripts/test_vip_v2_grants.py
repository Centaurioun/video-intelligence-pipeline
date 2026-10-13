from datetime import datetime, timezone

import pytest

from vip_v2_portfolio.contracts import AdmissionIntent, ControlContractError
from vip_v2_portfolio.grants import (
    TrustedGrantBinding,
    verify_owner_grant,
)


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
OWNED_PATHS = (
    "scripts/vip_v2_portfolio/grants.py",
    "tests/scripts/test_vip_v2_grants.py",
)
TEST_COMMAND = (
    "PYTHONPATH=scripts "
    "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python "
    "-m pytest tests/scripts/test_vip_v2_grants.py -q"
)


def _intent():
    return AdmissionIntent(
        portfolio_id="vip-v2-execution-portfolio-20261009-v1",
        h0_id="H0",
        node_id="A1",
        source_sha="c395009d4f7057836aab67bbeef83b922ccd44ae",
        contract_sha="b" * 64,
        grant_id="VIPV2-OWNER-20261013-A2",
        attempt_id="attempt-1",
        requested_paths=OWNED_PATHS,
        resource_keys=("LIGHTWEIGHT_CPU_TEST/A2",),
    )


def _grant(**overrides):
    grant = {
        "grant_id": "VIPV2-OWNER-20261013-A2",
        "source_sha": "c395009d4f7057836aab67bbeef83b922ccd44ae",
        "node_id": "A1",
        "operation": "write-and-test",
        "paths": list(OWNED_PATHS),
        "command": TEST_COMMAND,
        "resource": "LIGHTWEIGHT_CPU_TEST/A2",
        "expires_at": "2026-10-27T20:59:00Z",
        "revoked": False,
        "proof": "owner-attestation",
    }
    grant.update(overrides)
    return grant


def _fake_trusted_verifier(raw):
    if raw.get("proof") != "owner-attestation":
        raise ControlContractError("owner grant trust verification failed")
    return TrustedGrantBinding(
        grant_id=raw["grant_id"],
        source_sha=raw["source_sha"],
        node_id=raw["node_id"],
        operation=raw["operation"],
        paths=tuple(raw["paths"]),
        command=raw["command"],
        resource=raw["resource"],
        expires_at=raw["expires_at"],
        revoked=raw["revoked"],
    )


def _verify(grant=None, verifier=_fake_trusted_verifier, **kwargs):
    return verify_owner_grant(
        _intent(),
        _grant() if grant is None else grant,
        operation="write-and-test",
        paths=OWNED_PATHS,
        command=TEST_COMMAND,
        resource="LIGHTWEIGHT_CPU_TEST/A2",
        now=NOW,
        trusted_binding_verifier=verifier,
        **kwargs,
    )


def test_explicit_fake_trusted_binding_accepts_exact_live_grant():
    assert _verify().grant_id == "VIPV2-OWNER-20261013-A2"


def test_missing_owner_verifier_fails_closed():
    with pytest.raises(ControlContractError, match="trusted owner verifier"):
        _verify(verifier=None)


def test_forged_grant_fails_trusted_verifier():
    with pytest.raises(ControlContractError, match="trust verification"):
        _verify(grant=_grant(proof="forged"))


def test_expired_grant_is_rejected():
    with pytest.raises(ControlContractError, match="expired"):
        _verify(grant=_grant(expires_at="2026-10-13T11:59:59Z"))


def test_revoked_grant_is_rejected():
    with pytest.raises(ControlContractError, match="revoked"):
        _verify(grant=_grant(revoked=True))


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_sha", "d" * 40),
        ("node_id", "A2"),
        ("operation", "delete"),
        ("paths", ["other.py"]),
        ("command", "pytest"),
        ("resource", "MODEL_MPS"),
    ],
)
def test_wrong_grant_binding_is_rejected(field, value):
    with pytest.raises(ControlContractError):
        _verify(grant=_grant(**{field: value}))
