from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

import pytest

from vip_v2_portfolio import local_trust_state as state
from vip_v2_portfolio import owner_grant_trust as trust


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
OBS = state.ClockObservation(NOW, 10_000_000_000, "00000000-0000-0000-0000-000000000001")
AUTHORIZE_BOOTSTRAP = lambda snapshot, signature, observation: True
ANCHORS = trust.TrustAnchors(b"owner", b"revoker", "revoker")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def snapshot(sequence, **changes):
    value = {
        "schema": trust.REVOCATION_SCHEMA,
        "sequence": sequence,
        "generated_at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revoked_grant_ids": [],
        "revoked_attempt_ids": [],
    }
    value.update(changes)
    return canonical(value)


def signature_for(snapshot_bytes):
    return b"test-signature:" + hashlib.sha256(snapshot_bytes).hexdigest().encode()


def make_store(root, monkeypatch):
    def verify_signature(snapshot_bytes, signature, **_kwargs):
        if signature != signature_for(snapshot_bytes):
            raise trust.OwnerGrantVerificationError("synthetic signature rejected")
    monkeypatch.setattr(state, "_verify_snapshot_signature", verify_signature)
    return state.LocalTrustStateStore(
        root,
        anchors=ANCHORS,
        ssh_keygen="/usr/bin/ssh-keygen",
    )


def test_initial_genesis_and_update_retain_canonical_predecessor_chain(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, second_snapshot = snapshot(7), snapshot(8)
    first = store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    second = store.commit_snapshot(second_snapshot, signature_for(second_snapshot), current_observation=OBS)
    assert first.high_water_sequence == 7
    assert second.high_water_sequence == 8
    assert second.capability_status == "LOCAL_CONSISTENCY_ONLY"
    assert second.rollback_status == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    assert store.verify_local_state(current_observation=OBS).high_water_sequence == 8
    assert len(list((tmp_path / "transactions").glob("*.json"))) == 2
    checkpoint = json.loads((tmp_path / "checkpoint.json").read_bytes())
    assert checkpoint["clock_observation"]["assurance"] == "LOCAL_OS_CLOCK_ASSUMED"
    assert checkpoint["clock_observation"]["continuity"] == "SAME_BOOT"
    assert checkpoint["capability_status"] == "LOCAL_CONSISTENCY_ONLY"
    assert checkpoint["rollback_status"] == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"


def test_bootstrap_requires_explicit_literal_true_authorization(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    candidate = snapshot(7)
    with pytest.raises(state.LocalTrustStateError, match="bootstrap"):
        store.initialize_snapshot(candidate, signature_for(candidate), current_observation=OBS, bootstrap_authorizer=lambda *_: 1)
    assert not (tmp_path / "checkpoint.json").exists()
    assert list((tmp_path / "transactions").glob("*.json")) == []


def test_restart_persists_and_advances_the_prior_clock_observation(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    current = state.ClockObservation(NOW + timedelta(seconds=30), OBS.monotonic_ns + 30_000_000_000, OBS.boot_id)
    recovered = store.recover(current_observation=current)
    assert recovered.resolved_local_time.assurance == "LOCAL_OS_CLOCK_ASSUMED"
    assert recovered.resolved_local_time.continuity == "SAME_BOOT"
    saved = json.loads((tmp_path / "checkpoint.json").read_bytes())["clock_observation"]
    assert saved["wall_utc"] == current.wall_utc.isoformat(timespec="microseconds").replace("+00:00", "Z")
    assert saved["monotonic_ns"] == current.monotonic_ns


@pytest.mark.parametrize("current", [
    state.ClockObservation(NOW - timedelta(seconds=1), OBS.monotonic_ns + 1_000_000_000, OBS.boot_id),
    state.ClockObservation(NOW + timedelta(seconds=4), OBS.monotonic_ns + 1_000_000_000, OBS.boot_id),
    state.ClockObservation(NOW, OBS.monotonic_ns - 1, OBS.boot_id),
])
def test_restart_refuses_wall_rollback_discontinuity_and_monotonic_reversal(tmp_path, monkeypatch, current):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    before = (tmp_path / "checkpoint.json").read_bytes()
    with pytest.raises(state.LocalTrustStateError, match="clock"):
        store.recover(current_observation=current)
    assert (tmp_path / "checkpoint.json").read_bytes() == before


def test_boot_boundary_is_assumed_and_does_not_claim_authenticated_time(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    rebooted = state.ClockObservation(NOW + timedelta(seconds=2), 5, "00000000-0000-0000-0000-000000000002")
    recovered = store.recover(current_observation=rebooted)
    assert recovered.resolved_local_time.continuity == "BOOT_BOUNDARY_ASSUMED"
    assert recovered.resolved_local_time.assurance == "LOCAL_OS_CLOCK_ASSUMED"


def test_corrupt_or_missing_clock_observation_refuses_without_fallback(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    path = tmp_path / "checkpoint.json"
    old = json.loads(path.read_bytes())
    del old["clock_observation"]
    path.write_bytes(canonical(old))
    with pytest.raises(state.LocalTrustStateError, match="schema|clock"):
        store.recover(current_observation=OBS)


def test_missing_checkpoint_with_retained_history_refuses_without_rebootstrap(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    (tmp_path / "checkpoint.json").unlink()
    with pytest.raises(state.LocalTrustStateError, match="checkpoint|genesis"):
        store.recover(current_observation=OBS)


def test_transaction_and_checkpoint_staging_together_are_ambiguous(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first, second = snapshot(7), snapshot(8)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    raw = store._make_transaction(second, signature_for(second), predecessor=store._records_and_head()[1])
    store.pending_path.write_bytes(raw)
    store.checkpoint_pending_path.write_bytes((tmp_path / "checkpoint.json").read_bytes())
    with pytest.raises(state.LocalTrustStateError, match="coexist|ambiguous"):
        store.recover(current_observation=OBS)


def test_interrupted_checkpoint_replacement_recovers_complete_head_and_clock(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first, second = snapshot(7), snapshot(8)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    real_replace = state.os.replace
    failed = False

    def interrupt_checkpoint(source, destination):
        nonlocal failed
        if Path(source) == store.checkpoint_pending_path and Path(destination) == store.checkpoint_path and not failed:
            failed = True
            raise OSError("injected interruption before checkpoint replacement")
        return real_replace(source, destination)

    monkeypatch.setattr(state.os, "replace", interrupt_checkpoint)
    with pytest.raises(OSError, match="injected interruption"):
        store.commit_snapshot(second, signature_for(second), current_observation=OBS)
    monkeypatch.setattr(state.os, "replace", real_replace)
    recovered = store.recover(current_observation=OBS)
    assert recovered.high_water_sequence == 8
    assert recovered.resolved_local_time.assurance == "LOCAL_OS_CLOCK_ASSUMED"
    assert not store.checkpoint_pending_path.exists()


def test_expired_active_head_refuses_restart_but_allows_fresh_successor_commit(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    later = state.ClockObservation(NOW + timedelta(seconds=3601), OBS.monotonic_ns + 3_601_000_000_000, OBS.boot_id)
    with pytest.raises(trust.OwnerGrantVerificationError, match="stale"):
        store.recover(current_observation=later)
    fresh = snapshot(8, generated_at=(NOW + timedelta(seconds=3601)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert store.commit_snapshot(fresh, signature_for(fresh), current_observation=later).high_water_sequence == 8


def test_restart_recovers_one_complete_pending_successor(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._records_and_head()[1])
    (tmp_path / ".pending").write_bytes(pending)
    assert store.recover(current_observation=OBS).high_water_sequence == 8
    assert not (tmp_path / ".pending").exists()


def test_restart_recovers_one_durable_successor_before_checkpoint_replace(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._records_and_head()[1])
    tx = json.loads(pending)
    final_path = tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json"
    final_path.write_bytes(pending)
    assert store.recover(current_observation=OBS).high_water_sequence == 8


@pytest.mark.parametrize(
    "crash_point",
    ["after_pending_sync", "after_transaction_sync", "after_checkpoint_sync"],
)
def test_crash_points_have_only_old_or_uniquely_recovered_new_head(tmp_path, monkeypatch, crash_point):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    with pytest.raises(state.SimulatedCrash):
        next_snapshot = snapshot(8)
        store.commit_snapshot(next_snapshot, signature_for(next_snapshot), current_observation=OBS, crash_at=crash_point)
    assert store.recover(current_observation=OBS).high_water_sequence == 8


@pytest.mark.parametrize("damage", ["truncate_pending", "bad_transaction_digest", "bad_snapshot_digest", "bad_signature"])
def test_incomplete_or_corrupt_recovery_evidence_fails_closed(tmp_path, monkeypatch, damage):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._records_and_head()[1])
    record = json.loads(pending)
    if damage == "truncate_pending":
        pending = pending[:-5]
    elif damage == "bad_transaction_digest":
        record["transaction_digest"] = "0" * 64
        pending = canonical(record)
    elif damage == "bad_snapshot_digest":
        record["snapshot_digest"] = "0" * 64
        without_digest = {k: v for k, v in record.items() if k != "transaction_digest"}
        record["transaction_digest"] = hashlib.sha256(canonical(without_digest)).hexdigest()
        pending = canonical(record)
    else:
        record["signature_b64"] = "c2lnLWJhZA=="
        without_digest = {k: v for k, v in record.items() if k != "transaction_digest"}
        record["transaction_digest"] = hashlib.sha256(canonical(without_digest)).hexdigest()
        pending = canonical(record)
    (tmp_path / ".pending").write_bytes(pending)
    with pytest.raises(state.LocalTrustStateError):
        store.recover(current_observation=OBS)


def test_forked_predecessor_conflicting_sequence_and_multiple_successors_fail(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    tx = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._records_and_head()[1])
    record = json.loads(tx)
    record["predecessor"]["transaction_digest"] = "f" * 64
    body = {k: v for k, v in record.items() if k != "transaction_digest"}
    record["transaction_digest"] = hashlib.sha256(canonical(body)).hexdigest()
    path = tmp_path / "transactions" / f"{record['sequence']:020d}-{record['transaction_digest']}.json"
    path.write_bytes(canonical(record))
    with pytest.raises(state.LocalTrustStateError, match="predecessor|fork|chain"):
        store.recover(current_observation=OBS)


def test_two_valid_transactions_at_same_sequence_are_a_conflict(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    predecessor = store._records_and_head()[1]
    for revoked in ([], ["grant-x"]):
        tx_raw = store._make_transaction(
            (row := snapshot(8, revoked_grant_ids=revoked)), signature_for(row), predecessor=predecessor
        )
        tx = json.loads(tx_raw)
        path = tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json"
        path.write_bytes(tx_raw)
    with pytest.raises(state.LocalTrustStateError, match="fork|gap|replay"):
        store.recover(current_observation=OBS)


def test_multiple_durable_successors_beyond_checkpoint_are_ambiguous(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot, last_snapshot = snapshot(7), snapshot(8), snapshot(9)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    first = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._records_and_head()[1])
    parsed = store._record(first, now=NOW, check_freshness=True)
    second = store._make_transaction(last_snapshot, signature_for(last_snapshot), predecessor=parsed)
    for raw in (first, second):
        tx = json.loads(raw)
        (tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json").write_bytes(raw)
    with pytest.raises(state.LocalTrustStateError, match="more than one|successor"):
        store.recover(current_observation=OBS)


def test_directory_sync_failure_refuses_commit_then_recovers_unique_durable_successor(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    original_sync = store._fsync_directory
    transaction_syncs = 0

    def fail_transaction_directory(directory):
        nonlocal transaction_syncs
        if directory == store.transactions_dir:
            transaction_syncs += 1
            if transaction_syncs == 1:
                raise state.LocalTrustStateError("injected directory sync failure")
        original_sync(directory)

    monkeypatch.setattr(store, "_fsync_directory", fail_transaction_directory)
    with pytest.raises(state.LocalTrustStateError, match="sync failure"):
        next_snapshot = snapshot(8)
        store.commit_snapshot(next_snapshot, signature_for(next_snapshot), current_observation=OBS)
    monkeypatch.setattr(store, "_fsync_directory", original_sync)
    assert store.recover(current_observation=OBS).high_water_sequence == 8


def test_replay_detected_against_retained_history_fails_closed(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, second_snapshot = snapshot(7), snapshot(8)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    store.commit_snapshot(second_snapshot, signature_for(second_snapshot), current_observation=OBS)
    with pytest.raises(state.LocalTrustStateError, match="sequence|replay|stale"):
        store.commit_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS)


def test_revoked_grant_and_attempt_are_immediately_rejected(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    revoked = snapshot(7, revoked_grant_ids=["grant-1"], revoked_attempt_ids=["attempt-1"])
    result = store.initialize_snapshot(revoked, signature_for(revoked), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    assert result.known_revoked_grant_ids == frozenset({"grant-1"})
    assert result.known_revoked_attempt_ids == frozenset({"attempt-1"})
    evidence = store.to_evidence()
    with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
        store.assert_not_revoked(evidence, grant_id="grant-1", attempt_id="other")
    with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
        store.assert_not_revoked(evidence, grant_id="other", attempt_id="attempt-1")


def test_clock_checkpoint_change_invalidates_previously_read_evidence(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    evidence = store.to_evidence()
    old = (tmp_path / "checkpoint.json").read_bytes()
    checkpoint = json.loads(old)
    checkpoint["clock_observation"]["wall_utc"] = (NOW + timedelta(seconds=1)).isoformat(timespec="microseconds").replace("+00:00", "Z")
    (tmp_path / "checkpoint.json").write_bytes(canonical(checkpoint))
    changed = (tmp_path / "checkpoint.json").read_bytes()
    with pytest.raises(trust.OwnerGrantVerificationError, match="changed"):
        store.trust_state_verifier()(evidence, OBS)
    assert (tmp_path / "checkpoint.json").read_bytes() == changed


def test_checkpoint_pointer_must_bind_the_same_retained_chain_head(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first = snapshot(7)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    evidence = store.to_evidence()
    changed = json.loads(evidence.proof)
    changed["head_sequence"] = 6
    changed["head_transaction_digest"] = "0" * 64
    forged_checkpoint = canonical(changed)
    (tmp_path / "checkpoint.json").write_bytes(forged_checkpoint)
    forged_evidence = replace(evidence, proof=forged_checkpoint)
    with pytest.raises(trust.OwnerGrantVerificationError, match="checkpoint|head"):
        store.trust_state_verifier()(forged_evidence, OBS)
    assert (tmp_path / "checkpoint.json").read_bytes() == forged_checkpoint


def test_pending_update_with_wrong_predecessor_sequence_is_not_renamed(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first, second = snapshot(7), snapshot(8)
    store.initialize_snapshot(first, signature_for(first), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    raw = store._make_transaction(second, signature_for(second), predecessor=store._records_and_head()[1])
    record = json.loads(raw)
    record["predecessor"]["sequence"] = 6
    without_digest = {key: value for key, value in record.items() if key != "transaction_digest"}
    record["transaction_digest"] = hashlib.sha256(canonical(without_digest)).hexdigest()
    malformed = canonical(record)
    store.pending_path.write_bytes(malformed)
    with pytest.raises(state.LocalTrustStateError, match="successor|predecessor"):
        store.recover(current_observation=OBS)
    assert store.pending_path.read_bytes() == malformed
    assert len(list(store.transactions_dir.glob("*.json"))) == 1


@pytest.mark.parametrize("generated_at", [
    (NOW - timedelta(seconds=3601)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    (NOW + timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
])
def test_stale_and_future_snapshot_timestamps_fail_closed(tmp_path, monkeypatch, generated_at):
    store = make_store(tmp_path, monkeypatch)
    with pytest.raises(trust.OwnerGrantVerificationError, match="stale|future"):
        candidate = snapshot(7, generated_at=generated_at)
        store.initialize_snapshot(candidate, signature_for(candidate), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)


def test_snapshot_at_exact_3600_seconds_is_accepted(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    exact = snapshot(7, generated_at=(NOW - timedelta(seconds=3600)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert store.initialize_snapshot(exact, signature_for(exact), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP).high_water_sequence == 7


@pytest.mark.parametrize("observation", [
    None,
    state.ClockObservation(NOW, -1, "00000000-0000-0000-0000-000000000001"),
    state.ClockObservation(NOW, 1, "not-a-uuid"),
])
def test_missing_or_malformed_local_observation_fails_closed(tmp_path, monkeypatch, observation):
    store = make_store(tmp_path, monkeypatch)
    with pytest.raises(state.LocalTrustStateError, match="clock"):
        candidate = snapshot(7)
        store.initialize_snapshot(candidate, signature_for(candidate), current_observation=observation, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)


def test_state_directory_checkpoint_mismatch_does_not_fall_back(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.initialize_snapshot(first_snapshot, signature_for(first_snapshot), current_observation=OBS, bootstrap_authorizer=AUTHORIZE_BOOTSTRAP)
    checkpoint_path = tmp_path / "checkpoint.json"
    checkpoint = json.loads(checkpoint_path.read_bytes())
    checkpoint["head_sequence"] = 6
    checkpoint_path.write_bytes(canonical(checkpoint))
    with pytest.raises(state.LocalTrustStateError, match="checkpoint|head|chain"):
        store.recover(current_observation=OBS)
