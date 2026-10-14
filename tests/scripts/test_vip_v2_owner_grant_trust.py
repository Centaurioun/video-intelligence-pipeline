from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from vip_v2_portfolio import owner_grant_trust as trust


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
PORTFOLIO = "vip-v2-execution-portfolio-20261009-v1"
COMMIT = "a" * 40
TREE = "b" * 40
CONTRACTS = {"atlas": "c" * 64, "task-packet": "d" * 64}
PUBLIC_LINE = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA test-only"
SIGNATURE = b"synthetic-signature-not-cryptographic"


def _scope(**changes):
    values = {
        "portfolio_id": PORTFOLIO,
        "h0_id": "H0",
        "node_id": "F4-GIT-01",
        "grant_id": "test-grant-01",
        "attempt_id": "attempt-test-01",
        "source_commit": COMMIT,
        "source_tree": TREE,
        "consumed_contracts": CONTRACTS,
        "operations": ["write-and-test"],
        "paths": [
            "scripts/vip_v2_portfolio/owner_grant_trust.py",
            "tests/scripts/test_vip_v2_owner_grant_trust.py",
        ],
        "commands": [["/usr/bin/python3", "-m", "pytest", "tests/scripts/test_vip_v2_owner_grant_trust.py"]],
        "resources": ["LIGHTWEIGHT_CPU_TEST/F4-GIT-01"],
    }
    values.update(changes)
    return values


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _envelope(**changes):
    value = {
        "schema": "VIP_V2_OWNER_GRANT_V1",
        **_scope(),
        "issuer_id": "owner-test",
        "issued_at": "2026-10-13T11:00:00Z",
        "expires_at": "2026-10-13T13:00:00Z",
    }
    value.update(changes)
    return _canonical(value)


def _snapshot(**changes):
    value = {
        "schema": "VIP_V2_REVOCATION_SNAPSHOT_V1",
        "sequence": 7,
        "generated_at": "2026-10-13T11:30:00Z",
        "revoked_grant_ids": [],
        "revoked_attempt_ids": [],
    }
    value.update(changes)
    return _canonical(value)


def _trust_inputs(snapshot=None, *, high_water_sequence=7, high_water_digest=None, known_grants=frozenset(), known_attempts=frozenset(), proof=b"trusted-test-proof"):
    raw_snapshot = _snapshot() if snapshot is None else snapshot
    digest = hashlib.sha256(raw_snapshot).hexdigest() if high_water_digest is None else high_water_digest
    evidence = trust.TrustStateEvidence(
        revocation_snapshot=raw_snapshot,
        revocation_signature=SIGNATURE,
        high_water_sequence=high_water_sequence,
        high_water_digest=digest,
        known_revoked_grant_ids=known_grants,
        known_revoked_attempt_ids=known_attempts,
        proof=proof,
        clock_observation=trust.ClockObservation(NOW, 1_000_000_000, "00000000-0000-0000-0000-000000000001"),
    )
    return evidence


def _anchors():
    line = (PUBLIC_LINE + "\n").encode("ascii")
    return trust.TrustAnchors(
        owner_grant_allowed_signers=b"owner-test " + line.split(maxsplit=1)[1],
        revocation_allowed_signers=b"revoker-test " + line.split(maxsplit=1)[1],
        revocation_issuer="revoker-test",
    )


@dataclass
class _FakeRun:
    accepted_grant: bytes
    accepted_snapshot: bytes
    calls: list

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        namespace = args[args.index("-n") + 1]
        principal = args[args.index("-I") + 1]
        allowed_signers = Path(args[args.index("-f") + 1]).read_text()
        payload = kwargs.get("input")
        ok = (
            namespace == trust.GRANT_SIGNATURE_NAMESPACE and payload == self.accepted_grant
            and principal == "owner-test" and allowed_signers.startswith("owner-test ")
        ) or (
            namespace == trust.REVOCATION_SIGNATURE_NAMESPACE and payload == self.accepted_snapshot
            and principal == "revoker-test" and allowed_signers.startswith("revoker-test ")
        )
        return subprocess.CompletedProcess(args, 0 if ok else 1, b"", b"synthetic rejection")


@pytest.fixture
def signed_fixture(monkeypatch):
    envelope = _envelope()
    snapshot = _snapshot()
    fake = _FakeRun(envelope, snapshot, [])
    monkeypatch.setattr(trust.subprocess, "run", fake)
    state_calls = []

    def trusted_state_verifier(evidence, observation):
        state_calls.append(evidence)
        if evidence.proof != b"trusted-test-proof":
            raise trust.OwnerGrantVerificationError("protected trust state verification failed")
        return trust.AuthenticatedTrustState(
            high_water_sequence=evidence.high_water_sequence,
            high_water_digest=evidence.high_water_digest,
            known_revoked_grant_ids=evidence.known_revoked_grant_ids,
            known_revoked_attempt_ids=evidence.known_revoked_attempt_ids,
            resolved_local_time=trust.resolve_local_time(observation, evidence.clock_observation),
        )

    return envelope, snapshot, fake, state_calls, trusted_state_verifier


def _verify(envelope, snapshot, verifier, *, expected=None, evidence=None, now=NOW, monotonic_ns=1_000_000_000):
    return trust.verify_owner_grant(
        envelope,
        SIGNATURE,
        expected_scope=_scope() if expected is None else expected,
        anchors=_anchors(),
        trust_state_evidence=_trust_inputs(snapshot) if evidence is None else evidence,
        trust_state_verifier=verifier,
        current_observation=trust.ClockObservation(now, monotonic_ns, "00000000-0000-0000-0000-000000000001"),
        ssh_keygen="/usr/bin/ssh-keygen",
    )


def test_accepts_exact_synthetic_scope_and_verified_current_trust_state(signed_fixture):
    envelope, snapshot, fake, state_calls, verifier = signed_fixture
    accepted = _verify(envelope, snapshot, verifier)
    assert accepted.grant_id == "test-grant-01"
    assert accepted.attempt_id == "attempt-test-01"
    assert len(fake.calls) == 2
    assert [call[0][call[0].index("-n") + 1] for call in fake.calls] == [
        trust.GRANT_SIGNATURE_NAMESPACE,
        trust.REVOCATION_SIGNATURE_NAMESPACE,
    ]
    assert all(call[1]["shell"] is False for call in fake.calls)
    assert all(call[1]["cwd"] for call in fake.calls)
    assert all(set(call[1]["env"]) == {"PATH", "LC_ALL"} for call in fake.calls)
    assert len(state_calls) == 1


def test_profile_a_classification_and_scope_refusal_precede_state_callback(signed_fixture):
    envelope, _snapshot_bytes, _fake, state_calls, verifier = signed_fixture
    accepted = trust.verify_owner_grant(
        envelope,
        SIGNATURE,
        expected_scope=_scope(),
        anchors=_anchors(),
        trust_state_evidence=_trust_inputs(),
        trust_state_verifier=verifier,
        current_observation=trust.ClockObservation(
            NOW, 1_000_000_000, "00000000-0000-0000-0000-000000000001"
        ),
        ssh_keygen="/usr/bin/ssh-keygen",
    )
    assert accepted.time_assurance == "LOCAL_OS_CLOCK_ASSUMED"
    assert accepted.trust_capability == "LOCAL_CONSISTENCY_ONLY"
    assert accepted.rollback_status == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    assert accepted.time_continuity == "SAME_BOOT"

    state_calls.clear()
    with pytest.raises(trust.OwnerGrantVerificationError, match="scope"):
        trust.verify_owner_grant(
            envelope,
            SIGNATURE,
            expected_scope=_scope(grant_id="wrong-grant"),
            anchors=_anchors(),
            trust_state_evidence=_trust_inputs(),
            trust_state_verifier=verifier,
            current_observation=trust.ClockObservation(
                NOW, 1_000_000_000, "00000000-0000-0000-0000-000000000001"
            ),
            ssh_keygen="/usr/bin/ssh-keygen",
        )
    assert state_calls == []


def test_verifier_refuses_clock_or_trust_assurance_downgrade(signed_fixture):
    envelope, snapshot, _fake, _state_calls, _verifier = signed_fixture
    evidence = _trust_inputs(snapshot)

    def bad_assurance(_evidence, observation):
        return trust.AuthenticatedTrustState(
            high_water_sequence=evidence.high_water_sequence,
            high_water_digest=evidence.high_water_digest,
            known_revoked_grant_ids=evidence.known_revoked_grant_ids,
            known_revoked_attempt_ids=evidence.known_revoked_attempt_ids,
            resolved_local_time=trust.ResolvedLocalTime(NOW, "AUTHENTICATED_UTC", "SAME_BOOT", False),
        )

    with pytest.raises(trust.OwnerGrantVerificationError, match="resolved local time"):
        _verify(envelope, snapshot, bad_assurance, evidence=evidence)


@pytest.mark.parametrize("mutator", [
    lambda row: row.update(portfolio_id="other"),
    lambda row: row.update(h0_id="other"),
    lambda row: row.update(node_id="other"),
    lambda row: row.update(grant_id="other"),
    lambda row: row.update(attempt_id="other"),
    lambda row: row.update(source_commit="e" * 40),
    lambda row: row.update(source_tree="f" * 40),
    lambda row: row.update(consumed_contracts={"atlas": "0" * 64}),
    lambda row: row.update(operations=["delete"]),
    lambda row: row.update(paths=["other.py"]),
    lambda row: row.update(commands=[["pytest"]]),
    lambda row: row.update(resources=["MODEL_MPS"]),
])
def test_refuses_any_expected_scope_mismatch(signed_fixture, mutator):
    envelope, snapshot, _, _, verifier = signed_fixture
    expected = _scope()
    mutator(expected)
    with pytest.raises(trust.OwnerGrantVerificationError, match="scope"):
        _verify(envelope, snapshot, verifier, expected=expected)


def test_refuses_tampering_even_when_json_remains_valid(signed_fixture):
    envelope, snapshot, fake, _, verifier = signed_fixture
    changed = _envelope(issued_at="2026-10-13T10:59:59Z")
    with pytest.raises(trust.OwnerGrantVerificationError, match="signature"):
        _verify(changed, snapshot, verifier)


def test_refuses_noncanonical_or_duplicate_key_envelope(signed_fixture):
    _, snapshot, _, _, verifier = signed_fixture
    noncanonical = json.dumps(json.loads(_envelope()), ensure_ascii=False).encode()
    with pytest.raises(trust.OwnerGrantVerificationError, match="canonical"):
        _verify(noncanonical, snapshot, verifier)
    duplicate = b'{"schema":"VIP_V2_OWNER_GRANT_V1","schema":"VIP_V2_OWNER_GRANT_V1"}'
    with pytest.raises(trust.OwnerGrantVerificationError, match="duplicate"):
        _verify(duplicate, snapshot, verifier)


def test_rejects_unknown_key_principal(signed_fixture):
    envelope, snapshot, _, _, verifier = signed_fixture
    anchors = _anchors()
    bad_anchors = trust.TrustAnchors(
        owner_grant_allowed_signers=b"somebody-else " + PUBLIC_LINE.encode().split(maxsplit=1)[1] + b"\n",
        revocation_allowed_signers=anchors.revocation_allowed_signers,
        revocation_issuer=anchors.revocation_issuer,
    )
    with pytest.raises(trust.OwnerGrantVerificationError, match="signature"):
        trust.verify_owner_grant(envelope, SIGNATURE, expected_scope=_scope(), anchors=bad_anchors,
            trust_state_evidence=_trust_inputs(snapshot), trust_state_verifier=verifier,
            current_observation=trust.ClockObservation(NOW, 1_000_000_000, "00000000-0000-0000-0000-000000000001"),
            ssh_keygen="/usr/bin/ssh-keygen")


@pytest.mark.parametrize("issued,expires", [
    ("2026-10-13T12:00:01Z", "2026-10-13T13:00:00Z"),
    ("2026-10-13T11:00:00Z", "2026-10-13T12:00:00Z"),
    ("2026-10-13T11:00:00+00:00", "2026-10-13T13:00:00Z"),
])
def test_rejects_future_or_expired_or_noncanonical_timestamps(signed_fixture, issued, expires):
    envelope, snapshot, _, _, verifier = signed_fixture
    with pytest.raises(trust.OwnerGrantVerificationError):
        _verify(_envelope(issued_at=issued, expires_at=expires), snapshot, verifier)


def test_known_grant_or_attempt_revocation_is_immediate(signed_fixture):
    envelope, snapshot, _, _, verifier = signed_fixture
    for evidence in (
        _trust_inputs(snapshot, known_grants=frozenset({"test-grant-01"})),
        _trust_inputs(snapshot, known_attempts=frozenset({"attempt-test-01"})),
    ):
        with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
            _verify(envelope, snapshot, verifier, evidence=evidence)


@pytest.mark.parametrize("age", [3601, 7200])
def test_rejects_revocation_snapshot_older_than_3600_seconds(signed_fixture, age):
    envelope, _, _, _, verifier = signed_fixture
    old = _snapshot(generated_at=(NOW - timedelta(seconds=age)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    with pytest.raises(trust.OwnerGrantVerificationError, match="stale"):
        _verify(envelope, old, verifier)


def test_accepts_snapshot_at_exact_3600_second_boundary(signed_fixture):
    envelope, _, fake, _, verifier = signed_fixture
    boundary = _snapshot(generated_at=(NOW - timedelta(seconds=3600)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    fake.accepted_snapshot = boundary
    evidence = _trust_inputs(boundary)
    assert _verify(envelope, boundary, verifier, evidence=evidence).grant_id == "test-grant-01"


def test_rejects_future_snapshot_and_signed_snapshot_revocation(signed_fixture):
    envelope, _, fake, _, verifier = signed_fixture
    future = _snapshot(generated_at="2026-10-13T12:00:01Z")
    with pytest.raises(trust.OwnerGrantVerificationError, match="future"):
        _verify(envelope, future, verifier, evidence=_trust_inputs(future))
    revoked = _snapshot(revoked_attempt_ids=["attempt-test-01"])
    fake.accepted_snapshot = revoked
    with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
        _verify(envelope, revoked, verifier, evidence=_trust_inputs(revoked))


def test_rejects_snapshot_signature_not_bound_to_revocation_namespace(signed_fixture):
    envelope, snapshot, fake, _, verifier = signed_fixture
    fake.accepted_snapshot = b"different-snapshot"
    with pytest.raises(trust.OwnerGrantVerificationError, match="signature"):
        _verify(envelope, snapshot, verifier)


@pytest.mark.parametrize("sequence,high,digest", [
    (6, 7, None),
    (7, 7, "0" * 64),
    (8, 7, None),
])
def test_rejects_rollback_or_unpersisted_trust_snapshot(signed_fixture, sequence, high, digest):
    envelope, _, _, _, verifier = signed_fixture
    snapshot = _snapshot(sequence=sequence)
    evidence = _trust_inputs(snapshot, high_water_sequence=high, high_water_digest=digest)
    with pytest.raises(trust.OwnerGrantVerificationError, match="rollback|high-water"):
        _verify(envelope, snapshot, verifier, evidence=evidence)


def test_missing_or_unverifiable_local_trust_state_fails_closed(signed_fixture):
    envelope, snapshot, _, _, _ = signed_fixture
    with pytest.raises(trust.OwnerGrantVerificationError, match="trust state"):
        _verify(envelope, snapshot, None)
    evidence = _trust_inputs(snapshot, proof=b"untrusted")
    def reject(_):
        raise RuntimeError("untrusted evidence")
    with pytest.raises(trust.OwnerGrantVerificationError, match="trust[- ]state"):
        _verify(envelope, snapshot, reject, evidence=evidence)


def test_rejects_invalid_commit_tree_contract_fingerprint_and_duplicate_scope_values(signed_fixture):
    envelope, snapshot, _, _, verifier = signed_fixture
    for bad in (
        _envelope(source_commit="A" * 40),
        _envelope(source_tree="not-a-git-oid"),
        _envelope(consumed_contracts={"atlas": "z" * 64}),
        _envelope(paths=["scripts/a.py", "scripts/a.py"]),
    ):
        with pytest.raises(trust.OwnerGrantVerificationError):
            _verify(bad, snapshot, verifier)


def test_real_subprocess_verifier_uses_no_shell_and_fails_closed_on_bad_signature(tmp_path):
    payload = b"synthetic fixture\n"
    signature = b"not-an-openssh-signature"
    allow = tmp_path / "allowed_signers"
    sig = tmp_path / "signature"
    allow.write_bytes(_anchors().owner_grant_allowed_signers)
    sig.write_bytes(signature)
    with pytest.raises(trust.OwnerGrantVerificationError, match="signature"):
        trust._verify_ssh_signature(payload, signature, namespace=trust.GRANT_SIGNATURE_NAMESPACE,
            principal="owner-test", allowed_signers=_anchors().owner_grant_allowed_signers,
            ssh_keygen="/usr/bin/ssh-keygen")


def test_refuses_missing_absolute_ssh_keygen():
    with pytest.raises(trust.OwnerGrantVerificationError, match="ssh-keygen"):
        trust._verify_ssh_signature(b"x", SIGNATURE, namespace=trust.GRANT_SIGNATURE_NAMESPACE,
            principal="owner-test", allowed_signers=_anchors().owner_grant_allowed_signers,
            ssh_keygen="ssh-keygen")


def test_requires_profile_a_clock_observation(signed_fixture):
    envelope, snapshot, _, _, verifier = signed_fixture
    with pytest.raises(trust.OwnerGrantVerificationError, match="clock observation"):
        trust.verify_owner_grant(
            envelope,
            SIGNATURE,
            expected_scope=_scope(),
            anchors=_anchors(),
            trust_state_evidence=_trust_inputs(snapshot),
            trust_state_verifier=verifier,
            current_observation=None,
        )


def test_same_boot_monotonic_elapsed_time_counts_toward_snapshot_age(signed_fixture):
    envelope, _, fake, _, verifier = signed_fixture
    old_snapshot = _snapshot(
        generated_at=(NOW - timedelta(seconds=3600)).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    fake.accepted_snapshot = old_snapshot
    evidence = _trust_inputs(old_snapshot)
    with pytest.raises(trust.OwnerGrantVerificationError, match="stale"):
        _verify(envelope, old_snapshot, verifier, evidence=evidence, now=NOW + timedelta(seconds=3), monotonic_ns=4_000_000_000)
