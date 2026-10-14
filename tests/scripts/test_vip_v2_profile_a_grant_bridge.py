from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess

import pytest

from vip_v2_portfolio import local_trust_state, owner_grant_trust, profile_a_grant_bridge
from vip_v2_portfolio.contracts import AdmissionIntent


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
BOOT = "00000000-0000-0000-0000-000000000001"
PORTFOLIO = "vip-v2-execution-portfolio-20261009-v1"
SOURCE = "c395009d4f7057836aab67bbeef83b922ccd44ae"
TREE = "f" * 40
CONTRACTS = {"atlas": "a" * 64, "task-packet": "b" * 64}
PATHS = (
    "scripts/vip_v2_portfolio/profile_a_grant_bridge.py",
    "tests/scripts/test_vip_v2_profile_a_grant_bridge.py",
)
ARGV = (
    "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python",
    "-m",
    "pytest",
    "-q",
    "tests/scripts/test_vip_v2_profile_a_grant_bridge.py",
)
RESOURCE = "LIGHTWEIGHT_CPU_TEST/VIPV2_PROFILE_A_A2"
SNAPSHOT_SIGNATURE = b"synthetic-revocation-signature"
GRANT_SIGNATURE = b"synthetic-owner-signature"
OWNER_PUBLIC = "owner-test ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
REVOKER_PUBLIC = "revoker-test ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def intent(**changes):
    values = {
        "portfolio_id": PORTFOLIO,
        "h0_id": "H0",
        "node_id": "A1",
        "source_sha": SOURCE,
        "contract_sha": CONTRACTS["task-packet"],
        "grant_id": "grant-synthetic-01",
        "attempt_id": "attempt-synthetic-01",
        "requested_paths": PATHS,
        "resource_keys": (RESOURCE,),
    }
    values.update(changes)
    return AdmissionIntent(**values)


def grant_record(**changes):
    value = {
        "schema": owner_grant_trust.GRANT_SCHEMA,
        "portfolio_id": PORTFOLIO,
        "h0_id": "H0",
        "node_id": "A1",
        "grant_id": "grant-synthetic-01",
        "attempt_id": "attempt-synthetic-01",
        "source_commit": SOURCE,
        "source_tree": TREE,
        "consumed_contracts": CONTRACTS,
        "operations": ["write-and-test"],
        "paths": list(PATHS),
        "commands": [list(ARGV)],
        "resources": [RESOURCE],
        "issuer_id": "owner-test",
        "issued_at": "2026-10-13T11:00:00Z",
        "expires_at": "2026-10-13T13:00:00Z",
    }
    value.update(changes)
    return value


def snapshot(**changes):
    value = {
        "schema": owner_grant_trust.REVOCATION_SCHEMA,
        "sequence": 7,
        "generated_at": "2026-10-13T12:00:00Z",
        "revoked_grant_ids": [],
        "revoked_attempt_ids": [],
    }
    value.update(changes)
    return canonical(value)


class SyntheticSSHVerifier:
    def __init__(self):
        self.accepted_grant = None
        self.accepted_snapshot = None
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        namespace = args[args.index("-n") + 1]
        principal = args[args.index("-I") + 1]
        allowed = Path(args[args.index("-f") + 1]).read_text()
        payload = kwargs.get("input")
        accepted = (
            namespace == "vip-v2-owner-grant-v1"
            and principal == "owner-test"
            and payload == self.accepted_grant
            and allowed.startswith("owner-test ")
        ) or (
            namespace == "vip-v2-revocation-snapshot-v1"
            and principal == "revoker-test"
            and payload == self.accepted_snapshot
            and allowed.startswith("revoker-test ")
        )
        return subprocess.CompletedProcess(args, 0 if accepted else 1, b"", b"synthetic signature refusal")


def make_case(tmp_path, monkeypatch, *, revoked_attempts=(), grant_changes=None, snapshot_changes=None):
    raw_grant = grant_record(**(grant_changes or {}))
    envelope = canonical(raw_grant)
    raw_snapshot = snapshot(revoked_attempt_ids=list(revoked_attempts), **(snapshot_changes or {}))
    fake_ssh = SyntheticSSHVerifier()
    fake_ssh.accepted_grant = envelope
    fake_ssh.accepted_snapshot = raw_snapshot
    monkeypatch.setattr(owner_grant_trust.subprocess, "run", fake_ssh)

    def verify_snapshot(payload, signature, **_kwargs):
        if payload != raw_snapshot or signature != SNAPSHOT_SIGNATURE:
            raise owner_grant_trust.OwnerGrantVerificationError("synthetic revocation signature rejected")

    monkeypatch.setattr(local_trust_state, "_verify_snapshot_signature", verify_snapshot)
    anchors = owner_grant_trust.TrustAnchors(
        owner_grant_allowed_signers=(OWNER_PUBLIC + "\n").encode("ascii"),
        revocation_allowed_signers=(REVOKER_PUBLIC + "\n").encode("ascii"),
        revocation_issuer="revoker-test",
    )
    store = local_trust_state.LocalTrustStateStore(
        tmp_path / "trust-state", anchors=anchors, ssh_keygen="/usr/bin/ssh-keygen"
    )
    observation = local_trust_state.ClockObservation(NOW, 10_000_000_000, BOOT)
    store.initialize_snapshot(
        raw_snapshot,
        SNAPSHOT_SIGNATURE,
        current_observation=observation,
        bootstrap_authorizer=lambda *_args: True,
    )
    return {
        "grant": raw_grant,
        "envelope": envelope,
        "snapshot": raw_snapshot,
        "anchors": anchors,
        "store": store,
        "observation": observation,
        "fake_ssh": fake_ssh,
    }


def verify(case, *, mapping=None, envelope=None, intent_value=None, **changes):
    values = {
        "anchors": case["anchors"],
        "trust_state_store": case["store"],
        "current_observation": case["observation"],
        "operation": "write-and-test",
        "paths": PATHS,
        "command_argv": ARGV,
        "resource": RESOURCE,
        "expected_source_tree": TREE,
        "expected_consumed_contracts": CONTRACTS,
        "intent_contract_name": "task-packet",
        "ssh_keygen": "/usr/bin/ssh-keygen",
    }
    values.update(changes)
    return profile_a_grant_bridge.verify_profile_a_grant_for_intent(
        intent_value or intent(),
        case["grant"] if mapping is None else mapping,
        case["envelope"] if envelope is None else envelope,
        GRANT_SIGNATURE,
        **values,
    )


def test_composes_real_profile_a_and_a2_apis_with_synthetic_signatures(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    result = verify(case)
    assert result.profile_a_grant.issuer_id == "owner-test"
    assert result.binding.attempt_id == intent().attempt_id
    assert result.binding.time_assurance == "LOCAL_OS_CLOCK_ASSUMED"
    assert result.binding.trust_capability == "LOCAL_CONSISTENCY_ONLY"
    assert result.binding.rollback_status == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    assert result.attempt_status == "ATTEMPT_BOUND_BUT_NOT_CONSUMED"
    assert result.operation_status == "NONOPERATIVE"
    assert result.source_binding_status == "SIGNED_EXPECTED_CONTEXT_MATCH_ONLY"
    assert [call[0][call[0].index("-n") + 1] for call in case["fake_ssh"].calls] == [
        owner_grant_trust.GRANT_SIGNATURE_NAMESPACE,
        owner_grant_trust.REVOCATION_SIGNATURE_NAMESPACE,
    ]


def test_repeated_attempt_binding_is_not_consumed_or_claimed_replay_protected(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    first = verify(case)
    second = verify(case)
    assert first.binding.attempt_id == second.binding.attempt_id
    assert first.attempt_status == second.attempt_status == "ATTEMPT_BOUND_BUT_NOT_CONSUMED"


def test_canonical_mapping_must_equal_the_signed_envelope(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    changed = dict(case["grant"], attempt_id="other-attempt")
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="canonical|envelope"):
        verify(case, mapping=changed)
    assert case["fake_ssh"].calls == []


def test_signature_namespace_or_signature_failure_refuses_before_a2_binding(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    monkeypatch.setattr(owner_grant_trust, "GRANT_SIGNATURE_NAMESPACE", "wrong-test-namespace")
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="Profile A"):
        verify(case)


@pytest.mark.parametrize("grant_changes", [
    {"expires_at": "2026-10-13T11:59:59Z"},
    {"issued_at": "2026-10-13T12:00:01Z"},
])
def test_expired_or_future_grant_refuses(tmp_path, monkeypatch, grant_changes):
    case = make_case(tmp_path, monkeypatch, grant_changes=grant_changes)
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="Profile A"):
        verify(case)


def test_missing_pinned_issuer_anchor_refuses(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    case["anchors"] = replace(case["anchors"], owner_grant_allowed_signers=b"")
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="Profile A"):
        verify(case)


@pytest.mark.parametrize("field,value", [
    ("portfolio_id", "other-portfolio"),
    ("h0_id", "other-h0"),
    ("attempt_id", "other-attempt"),
    ("source_commit", "d" * 40),
    ("source_tree", "e" * 40),
    ("consumed_contracts", {"atlas": "0" * 64, "task-packet": "b" * 64}),
    ("operations", ["delete"]),
    ("paths", ["other.py"]),
    ("commands", [["/bin/sh", "-c", "pytest"]]),
    ("resources", ["MODEL_MPS"]),
])
def test_signed_scope_mismatch_refuses(tmp_path, monkeypatch, field, value):
    case = make_case(tmp_path, monkeypatch)
    altered = canonical(dict(case["grant"], **{field: value}))
    case["fake_ssh"].accepted_grant = altered
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError):
        verify(case, mapping=json.loads(altered), envelope=altered)


@pytest.mark.parametrize("changes", [
    {"operation": "delete"},
    {"paths": ("other.py",)},
    {"command_argv": ("/bin/sh", "-c", "pytest")},
    {"resource": "MODEL_MPS"},
    {"expected_consumed_contracts": {"atlas": "a" * 64, "task-packet": "0" * 64}},
])
def test_invocation_scope_must_match_signed_grant_and_intent(tmp_path, monkeypatch, changes):
    case = make_case(tmp_path, monkeypatch)
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError):
        verify(case, **changes)


def test_known_attempt_revocation_refuses(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch, revoked_attempts=("attempt-synthetic-01",))
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="revoked"):
        verify(case)


def test_corrupt_or_missing_checkpoint_refuses_closed(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    case["store"].checkpoint_path.write_bytes(b"corrupt")
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError):
        verify(case)


def test_checkpoint_pointer_mismatch_refuses_closed(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    checkpoint = json.loads(case["store"].checkpoint_path.read_bytes())
    checkpoint["head_sequence"] -= 1
    case["store"].checkpoint_path.write_bytes(canonical(checkpoint))
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError):
        verify(case)


def test_stale_snapshot_refuses_even_when_retained_state_is_structurally_complete(tmp_path, monkeypatch):
    stale_snapshot = snapshot(generated_at="2026-10-13T10:59:59Z")
    case = make_case(tmp_path, monkeypatch)
    store = case["store"]
    case["fake_ssh"].accepted_snapshot = stale_snapshot
    monkeypatch.setattr(
        local_trust_state,
        "_verify_snapshot_signature",
        lambda raw, signature, **_kwargs: None
        if raw == stale_snapshot and signature == SNAPSHOT_SIGNATURE
        else (_ for _ in ()).throw(AssertionError("synthetic snapshot signature mismatch")),
    )
    validate = store._validate_snapshot
    monkeypatch.setattr(
        store,
        "_validate_snapshot",
        lambda raw, sig, *, now, check_freshness=True: validate(
            raw, sig, now=now, check_freshness=False
        ),
    )
    # Rebuild a structurally complete test state with an intentionally stale
    # signed snapshot; then restore the real freshness validator before bridge.
    for path in store.transactions_dir.glob("*.json"):
        path.unlink()
    store.checkpoint_path.unlink()
    store.initialize_snapshot(
        stale_snapshot,
        SNAPSHOT_SIGNATURE,
        current_observation=case["observation"],
        bootstrap_authorizer=lambda *_args: True,
    )
    monkeypatch.setattr(store, "_validate_snapshot", validate)
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="freshness|stale|Profile A"):
        verify(case)


def test_clock_rollback_refuses_without_consuming_attempt(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    bad_clock = replace(
        case["observation"],
        wall_utc=NOW - timedelta(seconds=10),
        monotonic_ns=case["observation"].monotonic_ns + 1_000_000_000,
    )
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError, match="clock|Profile A"):
        verify(case, current_observation=bad_clock)
    assert case["store"].to_evidence().known_revoked_attempt_ids == frozenset()


def test_incomplete_retained_state_refuses_without_bootstrap(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    next(case["store"].transactions_dir.glob("*.json")).unlink()
    with pytest.raises(profile_a_grant_bridge.ProfileAGrantBridgeError):
        verify(case)


def test_nonoperative_result_never_claims_ready_or_consumes_attempt(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    result = verify(case)
    assert result.operation_status == "NONOPERATIVE"
    assert result.attempt_status == "ATTEMPT_BOUND_BUT_NOT_CONSUMED"
    assert not hasattr(result, "ready")


def test_normal_result_construction_cannot_forge_verified_provenance():
    result = profile_a_grant_bridge.ProfileAGrantBridgeResult(
        profile_a_grant=object(), binding=object()
    )
    assert not result._has_verified_provenance()
