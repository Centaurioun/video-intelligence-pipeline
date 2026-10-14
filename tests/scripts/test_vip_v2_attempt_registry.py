from concurrent.futures import ThreadPoolExecutor
import threading

import pytest

from vip_v2_portfolio.attempt_registry import AttemptRegistry, AttemptRegistryError
from vip_v2_portfolio.journal import AppendOnlyJournal, JournalConflict, JournalPublishError, RefSnapshot
from vip_v2_portfolio.lease_registry import LeaseClaim, LeaseRegistry
from vip_v2_portfolio.profile_a_grant_bridge import ProfileAGrantBridgeResult
from test_vip_v2_profile_a_grant_bridge import make_case, verify


class Store:
    supports_atomic_expected_head = True

    def __init__(self):
        self.snapshot = RefSnapshot(None, b"")
        self.lock = threading.Lock()
        self.fail = False
        self.barrier = None

    def read(self, _ref):
        return self.snapshot

    def publish(self, _ref, *, expected_head, new_head, content):
        if self.barrier:
            self.barrier.wait(timeout=5)
        with self.lock:
            if self.fail:
                raise OSError("injected publish failure")
            if self.snapshot.head != expected_head:
                return False
            self.snapshot = RefSnapshot(new_head, content)
            return True


def setup(tmp_path, monkeypatch):
    case = make_case(tmp_path, monkeypatch)
    bridge = verify(case)
    store = Store()
    journal = AppendOnlyJournal(store, "refs/test/attempts")
    return case, bridge, store, journal, AttemptRegistry(journal)


def test_consumes_once_with_full_scope_and_atomic_lease_snapshot(tmp_path, monkeypatch):
    _case, bridge, store, journal, registry = setup(tmp_path, monkeypatch)
    head = registry.consume(verify_intent(), bridge, expected_head=None)
    payload = journal.entries()[-1]["payload"]
    assert store.snapshot.head == head
    assert payload["attempt_id"] == "attempt-synthetic-01"
    assert payload["consumed_contracts"] == {"atlas": "a" * 64, "task-packet": "b" * 64}
    assert payload["attempt_status"] == "ATTEMPT_BOUND_BUT_NOT_CONSUMED"
    assert payload["operation_status"] == "NONOPERATIVE"
    assert payload["source_binding_status"] == "SIGNED_EXPECTED_CONTEXT_MATCH_ONLY"
    assert payload["leases"][payload["resource"]] == payload["lease"]
    assert LeaseRegistry(journal).snapshot() == {payload["resource"]: payload["lease"]}
    with pytest.raises(AttemptRegistryError, match="already been consumed"):
        registry.consume(verify_intent(), bridge, expected_head=head)


def verify_intent(**changes):
    from test_vip_v2_profile_a_grant_bridge import intent
    return intent(**changes)


def test_caller_constructed_bridge_result_is_refused(tmp_path, monkeypatch):
    _case, bridge, _store, _journal, registry = setup(tmp_path, monkeypatch)
    forged = ProfileAGrantBridgeResult(bridge.profile_a_grant, bridge.binding)
    with pytest.raises(AttemptRegistryError, match="provenance"):
        registry.consume(verify_intent(), forged, expected_head=None)


def test_existing_conflicting_lease_refuses_attempt_consumption(tmp_path, monkeypatch):
    _case, bridge, _store, journal, registry = setup(tmp_path, monkeypatch)
    leases = LeaseRegistry(journal)
    head = leases.acquire(
        LeaseClaim(bridge.binding.resource, "other-lease", "other-node", "other-attempt"),
        expected_head=None,
    )
    with pytest.raises(ValueError, match="active lease"):
        registry.consume(verify_intent(), bridge, expected_head=head)
    assert len(journal.entries()) == 1


def test_changed_labels_and_scope_drift_refuse_without_append(tmp_path, monkeypatch):
    _case, bridge, store, journal, registry = setup(tmp_path, monkeypatch)
    from dataclasses import replace
    changed = replace(bridge, operation_status="READY")
    with pytest.raises(AttemptRegistryError, match="labels"):
        registry.consume(verify_intent(), changed, expected_head=None)
    with pytest.raises(AttemptRegistryError, match="context|contract"):
        registry.consume(replace(verify_intent(), contract_sha="c" * 64), bridge, expected_head=None)
    assert store.snapshot == RefSnapshot(None, b"")
    assert journal.entries() == ()


def test_same_head_contenders_stale_head_and_publish_failure_are_atomic(tmp_path, monkeypatch):
    _case, bridge, store, journal, registry = setup(tmp_path, monkeypatch)
    store.barrier = threading.Barrier(2)

    def consume():
        try:
            return registry.consume(verify_intent(), bridge, expected_head=None)
        except (JournalConflict, AttemptRegistryError):
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        heads = list(pool.map(lambda _: consume(), range(2)))
    store.barrier = None
    assert sum(head is not None for head in heads) == 1
    head = store.snapshot.head
    assert len(journal.entries()) == 1
    stale_store = Store()
    stale_journal = AppendOnlyJournal(stale_store, "refs/test/stale")
    stale_registry = AttemptRegistry(stale_journal)
    stale_journal.append({"kind": "seed"}, expected_head=None)
    with pytest.raises(JournalConflict):
        stale_registry.consume(verify_intent(), bridge, expected_head=None)
    failed_store = Store()
    failed_journal = AppendOnlyJournal(failed_store, "refs/test/fail")
    failed_registry = AttemptRegistry(failed_journal)
    failed_store.fail = True
    with pytest.raises(JournalPublishError):
        failed_registry.consume(verify_intent(), bridge, expected_head=None)
    assert failed_store.snapshot == RefSnapshot(None, b"")
    assert failed_journal.entries() == ()

