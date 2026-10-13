from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

import pytest

from vip_v2_portfolio import local_trust_state as state
from vip_v2_portfolio import owner_grant_trust as trust


NOW = datetime(2026, 10, 13, 12, 0, tzinfo=timezone.utc)
TIME = state.TrustedTimeEvidence(
    anchor_utc=NOW,
    monotonic_anchor_ns=10_000,
    monotonic_now_ns=10_000,
    anchor_boot_id="boot-a",
    current_boot_id="boot-a",
    provenance="test-time-anchor",
)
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
        time_evidence_verifier=lambda evidence: evidence.provenance == "test-time-anchor",
    )


def test_initial_genesis_and_update_retain_canonical_predecessor_chain(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, second_snapshot = snapshot(7), snapshot(8)
    first = store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    second = store.commit_snapshot(second_snapshot, signature_for(second_snapshot), time_evidence=TIME)
    assert first.high_water_sequence == 7
    assert second.high_water_sequence == 8
    assert second.capability_status == "LOCAL_CONSISTENCY_ONLY"
    assert second.rollback_status == "WHOLE_STATE_ROLLBACK_NOT_CERTIFIED"
    assert store.verify_local_state(time_evidence=TIME).high_water_sequence == 8
    assert len(list((tmp_path / "transactions").glob("*.json"))) == 2


def test_restart_recovers_one_complete_pending_successor(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._recover_lockedless(now=NOW))
    (tmp_path / ".pending").write_bytes(pending)
    assert store.recover(time_evidence=TIME).high_water_sequence == 8
    assert not (tmp_path / ".pending").exists()


def test_restart_recovers_one_durable_successor_before_checkpoint_replace(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._recover_lockedless(now=NOW))
    tx = json.loads(pending)
    final_path = tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json"
    final_path.write_bytes(pending)
    assert store.recover(time_evidence=TIME).high_water_sequence == 8


@pytest.mark.parametrize(
    "crash_point",
    ["after_pending_sync", "after_transaction_sync", "after_checkpoint_replace", "after_checkpoint_sync"],
)
def test_crash_points_have_only_old_or_uniquely_recovered_new_head(tmp_path, monkeypatch, crash_point):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    with pytest.raises(state.SimulatedCrash):
        next_snapshot = snapshot(8)
        store.commit_snapshot(next_snapshot, signature_for(next_snapshot), time_evidence=TIME, crash_at=crash_point)
    assert store.recover(time_evidence=TIME).high_water_sequence == 8


@pytest.mark.parametrize("damage", ["truncate_pending", "bad_transaction_digest", "bad_snapshot_digest", "bad_signature"])
def test_incomplete_or_corrupt_recovery_evidence_fails_closed(tmp_path, monkeypatch, damage):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    pending = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._recover_lockedless(now=NOW))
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
        store.recover(time_evidence=TIME)


def test_forked_predecessor_conflicting_sequence_and_multiple_successors_fail(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot = snapshot(7), snapshot(8)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    tx = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._recover_lockedless(now=NOW))
    record = json.loads(tx)
    record["predecessor"]["transaction_digest"] = "f" * 64
    body = {k: v for k, v in record.items() if k != "transaction_digest"}
    record["transaction_digest"] = hashlib.sha256(canonical(body)).hexdigest()
    path = tmp_path / "transactions" / f"{record['sequence']:020d}-{record['transaction_digest']}.json"
    path.write_bytes(canonical(record))
    with pytest.raises(state.LocalTrustStateError, match="predecessor|fork|chain"):
        store.recover(time_evidence=TIME)


def test_two_valid_transactions_at_same_sequence_are_a_conflict(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    predecessor = store._recover_lockedless(now=NOW)
    for revoked in ([], ["grant-x"]):
        tx_raw = store._make_transaction(
            (row := snapshot(8, revoked_grant_ids=revoked)), signature_for(row), predecessor=predecessor
        )
        tx = json.loads(tx_raw)
        path = tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json"
        path.write_bytes(tx_raw)
    with pytest.raises(state.LocalTrustStateError, match="fork|gap|replay"):
        store.recover(time_evidence=TIME)


def test_multiple_durable_successors_beyond_checkpoint_are_ambiguous(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, next_snapshot, last_snapshot = snapshot(7), snapshot(8), snapshot(9)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    first = store._make_transaction(next_snapshot, signature_for(next_snapshot), predecessor=store._recover_lockedless(now=NOW))
    parsed = store._record(first, now=NOW, check_freshness=True)
    second = store._make_transaction(last_snapshot, signature_for(last_snapshot), predecessor=parsed)
    for raw in (first, second):
        tx = json.loads(raw)
        (tmp_path / "transactions" / f"{tx['sequence']:020d}-{tx['transaction_digest']}.json").write_bytes(raw)
    with pytest.raises(state.LocalTrustStateError, match="more than one|successor"):
        store.recover(time_evidence=TIME)


def test_directory_sync_failure_refuses_commit_then_recovers_unique_durable_successor(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    original_sync = store._fsync_directory
    transaction_syncs = 0

    def fail_transaction_directory(directory):
        nonlocal transaction_syncs
        if directory == store.transactions_dir:
            transaction_syncs += 1
            if transaction_syncs == 2:
                raise state.LocalTrustStateError("injected directory sync failure")
        original_sync(directory)

    monkeypatch.setattr(store, "_fsync_directory", fail_transaction_directory)
    with pytest.raises(state.LocalTrustStateError, match="sync failure"):
        next_snapshot = snapshot(8)
        store.commit_snapshot(next_snapshot, signature_for(next_snapshot), time_evidence=TIME)
    monkeypatch.setattr(store, "_fsync_directory", original_sync)
    assert store.recover(time_evidence=TIME).high_water_sequence == 8


def test_replay_detected_against_retained_history_fails_closed(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot, second_snapshot = snapshot(7), snapshot(8)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    store.commit_snapshot(second_snapshot, signature_for(second_snapshot), time_evidence=TIME)
    with pytest.raises(state.LocalTrustStateError, match="sequence|replay|stale"):
        store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)


def test_revoked_grant_and_attempt_are_immediately_rejected(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    revoked = snapshot(7, revoked_grant_ids=["grant-1"], revoked_attempt_ids=["attempt-1"])
    result = store.commit_snapshot(revoked, signature_for(revoked), time_evidence=TIME)
    assert result.known_revoked_grant_ids == frozenset({"grant-1"})
    assert result.known_revoked_attempt_ids == frozenset({"attempt-1"})
    evidence = store.to_evidence(time_evidence=TIME)
    with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
        store.assert_not_revoked(evidence, grant_id="grant-1", attempt_id="other")
    with pytest.raises(trust.OwnerGrantVerificationError, match="revoked"):
        store.assert_not_revoked(evidence, grant_id="other", attempt_id="attempt-1")


@pytest.mark.parametrize("generated_at", [
    (NOW - timedelta(seconds=3601)).strftime("%Y-%m-%dT%H:%M:%SZ"),
    (NOW + timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
])
def test_stale_and_future_snapshot_timestamps_fail_closed(tmp_path, monkeypatch, generated_at):
    store = make_store(tmp_path, monkeypatch)
    with pytest.raises(trust.OwnerGrantVerificationError, match="stale|future"):
        candidate = snapshot(7, generated_at=generated_at)
        store.commit_snapshot(candidate, signature_for(candidate), time_evidence=TIME)


def test_snapshot_at_exact_3600_seconds_is_accepted(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    exact = snapshot(7, generated_at=(NOW - timedelta(seconds=3600)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    assert store.commit_snapshot(exact, signature_for(exact), time_evidence=TIME).high_water_sequence == 7


@pytest.mark.parametrize("time_evidence", [
    None,
    state.TrustedTimeEvidence(NOW, 2, 1, "boot-a", "boot-a", "test-time-anchor"),
    state.TrustedTimeEvidence(NOW, 1, 2, "boot-a", "boot-b", "test-time-anchor"),
    state.TrustedTimeEvidence(NOW, 1, 2, "boot-a", "boot-a", ""),
])
def test_missing_unverifiable_cross_boot_or_negative_time_fails_closed(tmp_path, monkeypatch, time_evidence):
    store = make_store(tmp_path, monkeypatch)
    with pytest.raises(trust.OwnerGrantVerificationError, match="time|anchor|boot"):
        candidate = snapshot(7)
        store.commit_snapshot(candidate, signature_for(candidate), time_evidence=time_evidence)


def test_state_directory_checkpoint_mismatch_does_not_fall_back(tmp_path, monkeypatch):
    store = make_store(tmp_path, monkeypatch)
    first_snapshot = snapshot(7)
    store.commit_snapshot(first_snapshot, signature_for(first_snapshot), time_evidence=TIME)
    checkpoint_path = tmp_path / "checkpoint.json"
    checkpoint = json.loads(checkpoint_path.read_bytes())
    checkpoint["head_sequence"] = 6
    checkpoint_path.write_bytes(canonical(checkpoint))
    with pytest.raises(state.LocalTrustStateError, match="checkpoint|head|chain"):
        store.recover(time_evidence=TIME)
