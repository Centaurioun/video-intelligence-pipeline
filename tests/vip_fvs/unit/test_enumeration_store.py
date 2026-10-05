from __future__ import annotations

import json
import inspect
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from vip_fvs.enumeration_store import (
    EnumerationStore,
    DurableRecordUnresolvedError,
    RegistryDriftError,
    TrustRegistryReleasePin,
    TrustRegistry,
    load_trust_registry_from_bytes,
    load_production_registry,
    verify_registry_pin,
)
import vip_fvs.enumeration_store as enumeration_store_module
from vip_fvs.enumeration_contracts import canonical_json_bytes, registry_body
from vip_fvs import enumeration_contracts as contracts


def synthetic_registry(generation: int = 1, *, implementation_id: str = "mock-producer-impl") -> bytes:
    body = {
        "schema_version": "vip_fvs.enumeration_trust_registry.v1",
        "registry_generation": generation,
        "producers": [
            {
                "producer_id": "synthetic-producer-1",
                "implementation_id": implementation_id,
                "implementation_digest": "1" * 64,
                "allowed_configuration_digests": ["2" * 64],
                "artifact_schema_version": "vip_fvs.completed_enumeration_artifact.v1",
                "status": "ACCEPTED",
            }
        ],
        "issuers": [
            {
                "issuer_id": "synthetic-issuer-1",
                "roles": ["ENUMERATE_SOURCE_SCOPE_POLICY", "ENUMERATION_RECEIPT"],
                "allowed_policy_config_digests": ["3" * 64],
                "status": "ACCEPTED",
            }
        ],
    }
    return canonical_json_bytes(body)


def load_synthetic(raw: bytes):
    generation, digest, producers, issuers = load_trust_registry_from_bytes(raw)
    from vip_fvs.enumeration_store import verify_registry_pin
    return verify_registry_pin((generation, digest, producers, issuers),
                               TrustRegistryReleasePin(generation, digest))


def policy_decision(decision_id: str):
    values = {
        "schema_version": contracts.POLICY_SCHEMA,
        "decision_id": decision_id,
        "source_scope_id": "scope:synthetic-source",
        "scope_definition_digest": "4" * 64,
        "source_view_ref": "synthetic-view",
        "source_view_digest": "5" * 64,
        "purpose": "ENUMERATE_SOURCE_SCOPE",
        "decision": "ALLOW",
        "issuer_id": "synthetic-issuer-1",
        "issued_at": "2026-10-05T10:00:00.000000Z",
        "not_before": "2026-10-05T10:00:00.000000Z",
        "expires_at": "2026-10-06T10:00:00.000000Z",
        "revocation_ref": "c03:policy-revocation-status:" + decision_id.rsplit(":", 1)[1],
        "policy_config_digest": "3" * 64,
    }
    return contracts.ScopePolicyDecision(**values, decision_digest=contracts.canonical_digest(values))


def revocation_record(decision, revocation_id: str, reason_code: str = "POLICY_WITHDRAWN"):
    values = {
        "schema_version": contracts.REVOCATION_SCHEMA,
        "revocation_id": revocation_id,
        "decision_id": decision.decision_id,
        "decision_digest": decision.decision_digest,
        "issuer_id": "synthetic-issuer-1",
        "revoked_at": "2026-10-05T11:00:00.000000Z",
        "reason_code": reason_code,
    }
    return contracts.RevocationRecord(**values, revocation_digest=contracts.canonical_digest(values))


def authorized_store(root, monkeypatch):
    raw = synthetic_registry()
    loaded = load_synthetic(raw)
    import vip_fvs.enumeration_store as store_module
    monkeypatch.setattr(store_module, "load_production_registry", lambda *_args, **_kwargs: loaded)
    return EnumerationStore(
        root / "store",
        release_pin=TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest),
        authenticated_writer_provider=lambda: "synthetic-issuer-1",
    )


def authority_id(kind: str, value: str) -> str:
    from uuid import UUID
    return f"c03:{kind}:{UUID(int=int(value), version=4)}"


def test_public_revocation_uses_revocation_id_without_decision_alias(tmp_path, monkeypatch):
    store = authorized_store(tmp_path, monkeypatch)
    decision = policy_decision(authority_id("scope-policy", "1"))
    other_decision = policy_decision(authority_id("scope-policy", "3"))
    revocation = revocation_record(decision, authority_id("policy-revocation", "2"))

    store.put_policy_decision(decision)
    store.put_policy_decision(other_decision)
    raw = store.put_revocation(revocation)

    assert raw == canonical_json_bytes(revocation.to_dict())
    assert store.resolve_bytes(f"revocation:{revocation.revocation_id}") == raw
    assert store.get_revocation(revocation.revocation_id) == revocation
    with pytest.raises(DurableRecordUnresolvedError):
        store.get_revocation(decision.decision_id)
    assert store.get_revocation_status(other_decision.decision_id) == "UNREVOKED"
    assert store.get_revocation_status(decision.decision_id) == "REVOKED"
    assert store._has_authority_event("revocation", revocation.revocation_id)
    assert not store._has_authority_event("revocation", decision.decision_id)
    generation = store.authority_generation
    assert store.put_revocation(revocation) == raw
    assert store.authority_generation == generation
    assert authorized_store(tmp_path, monkeypatch).get_revocation(revocation.revocation_id) == revocation

    with pytest.raises(ValueError, match="record identity mismatch"):
        store._put_typed("revocation", decision.decision_id, revocation)
    with pytest.raises(ValueError, match="unknown typed record kind"):
        store._put_typed("revocation_typo", revocation.revocation_id, revocation)
    with pytest.raises(ValueError, match="unknown typed record kind"):
        store._get_typed("revocation_typo", revocation.revocation_id, contracts.RevocationRecord)

    # The contract's closed authority-ID prefixes prevent literal cross-kind
    # identity reuse before anything reaches storage.
    with pytest.raises(ValueError):
        revocation_record(decision, decision.decision_id)


def test_public_revocation_identity_conflicts_and_one_per_decision_policy(tmp_path, monkeypatch):
    store = authorized_store(tmp_path, monkeypatch)
    decision = policy_decision(authority_id("scope-policy", "11"))
    store.put_policy_decision(decision)
    revocation = revocation_record(decision, authority_id("policy-revocation", "12"))
    store.put_revocation(revocation)

    changed_payload = revocation_record(
        decision, revocation.revocation_id, "ADMINISTRATIVE_INVALIDATION"
    )
    with pytest.raises(ValueError, match="IDENTITY_PAYLOAD_CONFLICT"):
        store.put_revocation(changed_payload)

    another_revocation = revocation_record(decision, authority_id("policy-revocation", "13"))
    with pytest.raises(ValueError, match="IDENTITY_PAYLOAD_CONFLICT"):
        store.put_revocation(another_revocation)
    assert store.get_revocation(revocation.revocation_id) == revocation
    assert store.get_revocation_status(decision.decision_id) == "REVOKED"


@pytest.mark.parametrize("iteration", range(5))
def test_concurrent_distinct_revocations_for_one_decision_commit_once(tmp_path, monkeypatch, iteration):
    from threading import Barrier, current_thread, main_thread

    root = tmp_path / f"race-{iteration}"
    first_store = authorized_store(root, monkeypatch)
    second_store = authorized_store(root, monkeypatch)
    decision = policy_decision(authority_id("scope-policy", str(100 + iteration)))
    first_store.put_policy_decision(decision)
    revocations = (
        revocation_record(decision, authority_id("policy-revocation", str(200 + iteration * 2))),
        revocation_record(decision, authority_id("policy-revocation", str(201 + iteration * 2))),
    )
    barrier = Barrier(2)
    original_glob = Path.glob
    records_dir = (root / "store" / "records").resolve()

    def gated_glob(path, pattern):
        matches = list(original_glob(path, pattern))
        if path.resolve() == records_dir and pattern == "*.json":
            authority_lock = getattr(
                enumeration_store_module, "_AUTHORITY_THREAD_LOCKS", {}
            ).get(str((root / "store").resolve()))
            if (current_thread() is not main_thread()
                    and (authority_lock is None or not authority_lock._is_owned())):
                # On the failed candidate, rendezvous after both writers have
                # taken their snapshots. With the repair, scanning happens
                # inside the per-root lock, so the second writer must wait and
                # should scan only after the first publication.
                barrier.wait(timeout=5)
        return iter(matches)

    monkeypatch.setattr(Path, "glob", gated_glob)

    def publish(pair):
        store, record = pair
        try:
            return ("success", store.put_revocation(record))
        except ValueError as exc:
            return ("refusal", str(exc))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(publish, zip((first_store, second_store), revocations)))

    successes = [result for result in results if result[0] == "success"]
    refusals = [result for result in results if result[0] == "refusal"]
    assert len(successes) == 1
    assert refusals == [("refusal", "IDENTITY_PAYLOAD_CONFLICT")]
    records = [first_store.get_revocation(record.revocation_id) for record in revocations
               if first_store.record_path(f"revocation:{record.revocation_id}").exists()]
    assert len(records) == 1
    events = [first_store._authority_event_path("revocation", record.revocation_id)
              for record in revocations]
    assert sum(path.exists() for path in events) == 1
    assert first_store.get_revocation_status(decision.decision_id) == "REVOKED"
    assert authorized_store(root, monkeypatch).get_revocation_status(decision.decision_id) == "REVOKED"


def test_revocation_record_without_authority_event_stays_unresolved(tmp_path, monkeypatch):
    store = authorized_store(tmp_path, monkeypatch)
    decision = policy_decision(authority_id("scope-policy", "901"))
    store.put_policy_decision(decision)
    revocation = revocation_record(decision, authority_id("policy-revocation", "902"))
    generation_before_revocation = store.authority_generation

    def interrupt_before_event(*_args):
        raise OSError("simulated crash before authority-event publication")

    monkeypatch.setattr(store, "_record_authority_event_locked", interrupt_before_event)
    with pytest.raises(OSError, match="simulated crash"):
        store.put_revocation(revocation)
    assert store.record_path(f"revocation:{revocation.revocation_id}").exists()
    assert not store._authority_event_path("revocation", revocation.revocation_id).exists()
    assert store.authority_generation == generation_before_revocation

    fresh_store = authorized_store(tmp_path, monkeypatch)
    with pytest.raises(DurableRecordUnresolvedError):
        fresh_store.get_revocation_status(decision.decision_id)
    with pytest.raises(DurableRecordUnresolvedError):
        fresh_store.put_revocation(revocation)


def test_registry_pin_validates_synthetic_bytes_and_refuses_generation_or_digest_drift():
    raw = synthetic_registry()
    loaded = load_synthetic(raw)
    pin = TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest)
    assert verify_registry_pin(loaded, pin) == loaded
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        verify_registry_pin(loaded, TrustRegistryReleasePin(2, loaded.registry_digest))
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        verify_registry_pin(loaded, TrustRegistryReleasePin(1, "0" * 64))


def test_empty_registry_authorizes_no_producers_or_issuers():
    raw = canonical_json_bytes(registry_body(registry_generation=1, producers=(), issuers=()))
    generation, digest, producers, issuers = load_trust_registry_from_bytes(raw)
    loaded = load_synthetic(raw)
    assert (generation, digest, producers, issuers) == (1, loaded.registry_digest, (), ())
    assert loaded.producers == ()
    assert loaded.issuers == ()
    with pytest.raises(ValueError, match="UNKNOWN_PRODUCER"):
        loaded.require_producer("synthetic-producer-1")
    with pytest.raises(ValueError, match="UNKNOWN_ISSUER"):
        loaded.require_issuer("synthetic-issuer-1", "ENUMERATION_RECEIPT")
    with pytest.raises(ValueError, match="synthetic"):
        loaded.require_production_authority()


def test_registry_objects_cannot_be_caller_constructed_as_production_authority():
    with pytest.raises(TypeError):
        TrustRegistry(1, "0" * 64, (), (), False, True)


def test_registry_rejects_unknown_producer_issuer_and_wrong_role():
    loaded = load_synthetic(synthetic_registry())
    with pytest.raises(ValueError, match="UNKNOWN_PRODUCER"):
        loaded.require_producer("unregistered-producer")
    with pytest.raises(ValueError, match="UNKNOWN_ISSUER"):
        loaded.require_issuer("unregistered-issuer", "ENUMERATION_RECEIPT")
    with pytest.raises(ValueError, match="WRONG_ISSUER_ROLE"):
        loaded.require_issuer("synthetic-issuer-1", "NOT_A_ROLE")


def test_registry_rejects_invalid_order_or_digest_pin_and_synthetic_not_production():
    raw = synthetic_registry()
    loaded = load_synthetic(raw)
    changed = load_synthetic(synthetic_registry(generation=2))
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        load_trust_registry_from_bytes(synthetic_registry(generation=2), expected_generation=1, expected_digest=loaded.registry_digest)
    with pytest.raises(ValueError, match="synthetic"):
        loaded.require_production_authority()
    with pytest.raises(ValueError, match="release pin"):
        verify_registry_pin(loaded, None)


def test_create_once_store_is_durable_idempotent_and_conflict_safe(tmp_path):
    first = EnumerationStore(tmp_path)
    body = {"schema_version": "synthetic.record.v1", "record_id": "synthetic-record-1", "value": "one"}
    raw = canonical_json_bytes(body)
    assert first.create_once_bytes("synthetic-record-1", raw) == raw
    assert EnumerationStore(tmp_path).resolve_bytes("synthetic-record-1") == raw
    assert first.create_once_bytes("synthetic-record-1", raw) == raw
    with pytest.raises(ValueError, match="IDENTITY_PAYLOAD_CONFLICT"):
        first.create_once_bytes("synthetic-record-1", canonical_json_bytes(body | {"value": "two"}))
    assert EnumerationStore(tmp_path).resolve_bytes("synthetic-record-1") == raw


def test_store_fails_closed_for_partial_or_corrupt_records(tmp_path):
    store = EnumerationStore(tmp_path)
    path = store.record_path("synthetic-record-1")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'{"schema_version":')
    with pytest.raises(ValueError, match="DURABLE_RECORD_UNRESOLVED"):
        store.resolve_bytes("synthetic-record-1")
    with pytest.raises(ValueError, match="DURABLE_RECORD_UNRESOLVED"):
        store.create_once_bytes("synthetic-record-1", canonical_json_bytes({"record_id": "synthetic-record-1"}))


def test_registry_raw_bytes_digest_is_canonical_and_generation_is_validated():
    raw = synthetic_registry()
    loaded = load_synthetic(raw)
    parsed = json.loads(raw)
    reordered = json.dumps(parsed, indent=2).encode()
    assert load_trust_registry_from_bytes(reordered)[1] == loaded.registry_digest
    assert loaded.registry_generation == 1
    with pytest.raises(ValueError, match="duplicate"):
        load_trust_registry_from_bytes(b'{"schema_version":"vip_fvs.enumeration_trust_registry.v1","schema_version":"vip_fvs.enumeration_trust_registry.v1","registry_generation":1,"producers":[],"issuers":[]}')
    with pytest.raises(ValueError, match="positive"):
        load_trust_registry_from_bytes(canonical_json_bytes({
            "schema_version": "vip_fvs.enumeration_trust_registry.v1", "registry_generation": True,
            "producers": [], "issuers": [],
        }))


def test_production_registry_absence_and_missing_pin_fail_closed(tmp_path):
    absent = tmp_path / "reserved-registry.json"
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        load_production_registry(absent, None)
    with pytest.raises(DurableRecordUnresolvedError, match="DURABLE_RECORD_UNRESOLVED"):
        load_production_registry(absent, TrustRegistryReleasePin(1, "0" * 64))


def test_production_registry_rejects_synthetic_artifact_even_with_matching_pin(tmp_path):
    path = tmp_path / "registry.json"
    path.write_bytes(synthetic_registry())
    loaded = load_synthetic(path.read_bytes())
    pin = TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest)
    with pytest.raises(ValueError, match="synthetic"):
        load_production_registry(path, pin)


def test_registry_with_test_prefixed_identity_is_never_production_authority(tmp_path):
    path = tmp_path / "registry.json"
    body = json.loads(synthetic_registry(implementation_id="producer-impl"))
    body["producers"][0]["producer_id"] = "test-producer"
    body["issuers"][0]["issuer_id"] = "test-issuer"
    path.write_bytes(canonical_json_bytes(body))
    loaded = load_synthetic(path.read_bytes())
    with pytest.raises(ValueError, match="synthetic"):
        load_production_registry(path, TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest))


def test_store_record_writers_cannot_supply_identity_as_call_arguments():
    assert "authenticated_writer" not in inspect.signature(EnumerationStore.put_policy_decision).parameters
    assert "authenticated_writer" not in inspect.signature(EnumerationStore.put_receipt).parameters
    assert "trusted_producer" not in inspect.signature(EnumerationStore.put_attempt).parameters


def test_append_only_generation_events_survive_record_removal(tmp_path):
    store = EnumerationStore(tmp_path)
    assert store.authority_generation == 1
    store.create_once_bytes("decision:synthetic-decision-1",
                            canonical_json_bytes({"decision_id": "synthetic-decision-1"}))
    store._record_authority_event("decision", "synthetic-decision-1")
    assert store.authority_generation == 2
    store._record_authority_event("decision", "synthetic-decision-1")
    assert store.authority_generation == 2
    store._record_authority_event("revocation", "synthetic-revocation-1")
    generation = store.authority_generation
    assert generation == 3
    store.record_path("decision:synthetic-decision-1").unlink()
    assert store.authority_generation == generation


def test_corrupt_authority_generation_ledger_fails_closed(tmp_path):
    store = EnumerationStore(tmp_path)
    store._record_authority_event("decision", "synthetic-decision-1")
    event_path = next((tmp_path / "authority-events").glob("*.json"))
    event_path.write_bytes(b'{"kind":"decision","id":"other"}')
    with pytest.raises(DurableRecordUnresolvedError):
        _ = store.authority_generation


def test_removed_authority_event_is_detected_instead_of_rolling_back_generation(tmp_path):
    store = EnumerationStore(tmp_path)
    store._record_authority_event("decision", "synthetic-decision-1")
    event_path = next((tmp_path / "authority-events").glob("*.json"))
    event_path.unlink()
    with pytest.raises(ValueError, match="AUTHORITY_GENERATION_CHANGED"):
        _ = store.authority_generation


def test_concurrent_authority_events_receive_unique_serial_generations(tmp_path):
    store = EnumerationStore(tmp_path)
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(lambda index: store._record_authority_event("decision", f"decision-{index}"), range(48)))
    assert store.authority_generation == 49


def test_authority_snapshot_holds_read_lock_through_generation_read(tmp_path, monkeypatch):
    import vip_fvs.enumeration_store as store_module

    loaded = load_synthetic(synthetic_registry())
    store = EnumerationStore(
        tmp_path,
        release_pin=TrustRegistryReleasePin(loaded.registry_generation, loaded.registry_digest),
    )
    lock_entered = threading.Event()
    lock_exited = threading.Event()

    from contextlib import contextmanager

    @contextmanager
    def observed_lock(*, exclusive):
        assert exclusive is False
        lock_entered.set()
        try:
            yield
        finally:
            lock_exited.set()

    monkeypatch.setattr(store, "_authority_lock", observed_lock)

    def require_lock(_path, _pin):
        assert lock_entered.is_set(), "snapshot must lock before reading registry or authority records"
        assert not lock_exited.is_set(), "snapshot must retain the read lock through validation"
        return loaded

    monkeypatch.setattr(store_module, "load_production_registry", require_lock)
    snapshot = store.snapshot_authority()
    assert snapshot.authority_generation == 1
    assert lock_exited.is_set()


def test_colon_synthetic_marker_cannot_bypass_contract_identity_validation(tmp_path):
    path = tmp_path / "registry.json"
    body = json.loads(synthetic_registry(implementation_id="producer-impl"))
    body["producers"][0]["producer_id"] = "synthetic:producer"
    body["issuers"][0]["issuer_id"] = "test:issuer"
    path.write_bytes(canonical_json_bytes(body))
    with pytest.raises(ValueError):
        load_production_registry(path, TrustRegistryReleasePin(1, "0" * 64))


def test_changed_registry_bytes_are_registry_drift_under_existing_pin():
    first = load_synthetic(synthetic_registry())
    pin = TrustRegistryReleasePin(first.registry_generation, first.registry_digest)
    changed_generation = load_synthetic(synthetic_registry(generation=2))
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        verify_registry_pin(changed_generation, pin)
    body = json.loads(synthetic_registry())
    body["producers"][0]["implementation_digest"] = "9" * 64
    changed_bytes = load_synthetic(canonical_json_bytes(body))
    assert changed_bytes.registry_generation == first.registry_generation
    with pytest.raises(RegistryDriftError, match="REGISTRY_DRIFT"):
        verify_registry_pin(changed_bytes, pin)


def test_producer_registry_lookup_checks_implementation_and_configuration():
    loaded = load_synthetic(synthetic_registry())
    assert loaded.validate_producer(
        producer_id="synthetic-producer-1", implementation_id="mock-producer-impl",
        implementation_digest="1" * 64, configuration_digest="2" * 64,
    ).status == "ACCEPTED"
    with pytest.raises(ValueError, match="PRODUCER_CONFIG_MISMATCH"):
        loaded.validate_producer(
            producer_id="synthetic-producer-1", implementation_id="caller-selected",
            implementation_digest="1" * 64, configuration_digest="2" * 64,
        )
    with pytest.raises(ValueError, match="PRODUCER_CONFIG_MISMATCH"):
        loaded.validate_producer(
            producer_id="synthetic-producer-1", implementation_id="mock-producer-impl",
            implementation_digest="1" * 64, configuration_digest="4" * 64,
        )
