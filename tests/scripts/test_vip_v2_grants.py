from dataclasses import replace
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


def _profile_a_binding(**changes):
    values = {
        "portfolio_id": "vip-v2-execution-portfolio-20261009-v1",
        "h0_id": "H0",
        "attempt_id": "attempt-1",
        "source_tree": "f" * 40,
        "consumed_contracts": (("atlas", "a" * 64), ("task-packet", "b" * 64)),
        "intent_contract_name": "task-packet",
        "issuer_id": "owner-test",
        "signature_namespace": "vip-v2-owner-grant-v1",
        "command_argv": ("/usr/bin/python3", "-m", "pytest", "test.py"),
        "resolved_at": NOW,
        "time_assurance": "LOCAL_OS_CLOCK_ASSUMED",
        "time_continuity": "SAME_BOOT",
        "trust_capability": "LOCAL_CONSISTENCY_ONLY",
        "rollback_status": "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED",
        "revocation_sequence": 7,
        "revocation_snapshot_digest": "c" * 64,
    }
    values.update(changes)
    return TrustedGrantBinding(
        grant_id="VIPV2-OWNER-20261013-A2",
        source_sha="c395009d4f7057836aab67bbeef83b922ccd44ae",
        node_id="A1",
        operation="write-and-test",
        paths=OWNED_PATHS,
        command=None,
        resource="LIGHTWEIGHT_CPU_TEST/A2",
        expires_at="2026-10-27T20:59:00Z",
        revoked=False,
        **values,
    )


def _strict_verify(binding=None, **strict_kwargs):
    selected = _profile_a_binding() if binding is None else binding
    strict = {
        "expected_source_tree": "f" * 40,
        "expected_consumed_contracts": {"atlas": "a" * 64, "task-packet": "b" * 64},
        "intent_contract_name": "task-packet",
        "command_argv": ("/usr/bin/python3", "-m", "pytest", "test.py"),
    }
    strict.update(strict_kwargs)
    caller_now = strict.pop("now", None)
    command = strict.pop("command", None)
    return verify_owner_grant(
        _intent(),
        _grant(),
        operation="write-and-test",
        paths=OWNED_PATHS,
        command=command,
        resource="LIGHTWEIGHT_CPU_TEST/A2",
        now=caller_now,
        trusted_binding_verifier=lambda _raw: selected,
        **strict,
    )


def test_profile_a_binding_strict_mode_uses_embedded_time_and_preserves_assurance():
    binding = _strict_verify()
    assert binding.time_assurance == "LOCAL_OS_CLOCK_ASSUMED"
    assert binding.trust_capability == "LOCAL_CONSISTENCY_ONLY"
    assert binding.attempt_id == _intent().attempt_id


def test_profile_a_binding_strict_mode_refuses_partial_context_without_legacy_fallback():
    with pytest.raises(ControlContractError, match="strict|profile|context"):
        verify_owner_grant(
            _intent(), _grant(), operation="write-and-test", paths=OWNED_PATHS,
            command=None, resource="LIGHTWEIGHT_CPU_TEST/A2", now=None,
            trusted_binding_verifier=_fake_trusted_verifier,
            expected_source_tree="f" * 40,
        )


@pytest.mark.parametrize("field,value", [
    ("attempt_id", "attempt-2"),
    ("portfolio_id", "another-portfolio"),
    ("signature_namespace", "git"),
    ("time_assurance", "AUTHENTICATED_UTC"),
    ("trust_capability", "HARDWARE_MONOTONIC"),
    ("rollback_status", "ROLLBACK_PREVENTED"),
    ("command_argv", ("/bin/sh", "-c", "pytest")),
    ("resolved_at", datetime(2026, 10, 13, 12, 0)),
    ("revocation_snapshot_digest", "not-a-digest"),
])
def test_profile_a_binding_strict_mode_refuses_mismatched_or_elevated_evidence(field, value):
    with pytest.raises(ControlContractError):
        _strict_verify(replace(_profile_a_binding(), **{field: value}))


def test_profile_a_binding_strict_mode_requires_named_intent_contract_digest():
    with pytest.raises(ControlContractError):
        _strict_verify(intent_contract_name="atlas")


def test_profile_a_binding_strict_mode_rejects_caller_time_and_legacy_command():
    with pytest.raises(ControlContractError):
        _strict_verify(now=NOW)
    with pytest.raises(ControlContractError):
        _strict_verify(command="unbound shell string")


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
