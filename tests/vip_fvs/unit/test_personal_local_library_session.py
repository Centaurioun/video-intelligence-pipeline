from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from gate0.canonical_json import canonical_bytes


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _authorization(**changes):
    now = datetime.now(timezone.utc).replace(microsecond=0)
    completed_at = (now - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
    issued_at = (now - timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
    expires_at = (now + timedelta(hours=12)).isoformat().replace("+00:00", "Z")
    root = changes.pop("_root", None)
    direct_path = changes.pop("_direct_path", None)
    if direct_path is None:
        direct_path, direct_sha256 = "/trusted/direct-modality.json", _digest("direct-modality")
    else:
        direct_sha256 = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    if root is None:
        state_root_path, device, inode = "/private/library-state", 1, 2
    else:
        stat = root.stat()
        state_root_path, device, inode = str(root), stat.st_dev, stat.st_ino
    artifact_inventory = {name: _digest(name) for name in (
        "manifest.json", "index.sqlite", "vectors.f32", "committed-mirror.json",
        "finalization-intent.json", "seal-receipt.json")}
    technical = {
        "model": {"identity": "model", "revision": "r1", "weights_sha256": _digest("mw"), "artifact_inventory_sha256": _digest("mi")},
        "processor": {"identity": "processor", "revision": "r1", "artifact_inventory_sha256": _digest("pi")},
        "runtime": {"identity": "runtime", "version": "1", "runtime_lock_sha256": _digest("rl"), "implementation_sha256": _digest("ri"), "package_set_sha256": _digest("rp")},
        "application": {"identity": "app", "version": "1", "implementation_sha256": _digest("ai")},
        "modality_profile": {"identity": "profile", "point_fingerprint": _digest("pf"), "video_fingerprint": _digest("vf")},
    }
    startup_config = {"schema_id": "vip.personal-local.startup.v1", "workload_manifest_sha256": _digest("workload"),
                      "application_identity": "app", "runtime_identity": "runtime", "technical_commitments": technical,
                      "model_root": "/private/models", "output_root": state_root_path, "attempt_namespace": "attempts",
                      "max_wall_clock_seconds": 30.0,
                      "resource_ceilings": {"max_rss_bytes": 2_000_000, "max_mps_driver_bytes": 2_000_000,
                                            "max_temp_bytes": 2_000_000, "max_encoded_inputs": 10, "max_constructors": 2},
                      "retention_policy": {"retain_source_media": False, "retain_prepared_inputs": False,
                                           "retain_vectors": True, "retain_debug_artifacts": False, "expires_after_days": 365}}
    completion_record = {
        "schema_id": "vip.personal-local.completion.v1", "attempt_id": "attempt-001",
        "completion_id": "completion-001", "consent_sha256": _digest("consent"),
        "terminal_disposition": "SUCCEEDED", "source_identity": "occurrence-001",
        "source_revision_id": "source-revision-001", "source_sha256": _digest("source"),
        "temporal_binding_sha256": _digest("temporal"),
        "workload_manifest_sha256": _digest("workload"), "encoded_input_count": 2,
        "technical_commitments": technical,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None, "temp_bytes": None, "classification": "UNAVAILABLE"},
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                 "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 1, "elapsed_wall_clock_ms": 1},
        "artifact_inventory_sha256": hashlib.sha256(canonical_bytes({
            "manifest": artifact_inventory["manifest.json"], "database": artifact_inventory["index.sqlite"],
            "vectors": artifact_inventory["vectors.f32"], "committed_mirror": artifact_inventory["committed-mirror.json"],
            "finalization_intent": artifact_inventory["finalization-intent.json"],
            "seal": artifact_inventory["seal-receipt.json"],
        })).hexdigest(),
    }
    completion_sha256 = hashlib.sha256(canonical_bytes(completion_record)).hexdigest()
    terminal = {"schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": "attempt-001",
                "disposition": "SUCCEEDED", "reservation_sha256": _digest("reservation"),
                "finished_at": completed_at, "completion_sha256": completion_sha256}
    member = {"attempt_id": "attempt-001", "video_generation_id": _digest("generation"),
              "video_revision_id": "6b843f6e-e3c4-4a8e-89e1-31a1bb4c7079",
              "startup_sha256": hashlib.sha256(canonical_bytes(startup_config)).hexdigest(),
              "startup_config": startup_config,
              "workload_manifest_sha256": _digest("workload"), "reservation_sha256": _digest("reservation"),
              "completion_sha256": completion_sha256, "completion_record": completion_record,
              "terminal_sha256": hashlib.sha256(canonical_bytes(terminal)).hexdigest(),
              "finished_at": completed_at,
              "artifact_inventory": artifact_inventory,
              "artifact_sizes": {name: 8 for name in artifact_inventory}, "occurrence_id": "occurrence-001",
              "source_revision_id": "source-revision-001", "source_sha256": _digest("source"),
              "temporal_binding_sha256": _digest("temporal"), "persisted_window_count": 1}
    value = {
        "schema_id": "vip.personal-local.library-search-session-authorization.v1",
        "authorization_reference": "local-owner-ref-001",
        "session_id": "library-session-001",
        "snapshot_sha256": _digest("snapshot"),
        "members": [member],
        "compatibility_sha256": _digest("compatibility"),
        "runtime_identity": "embeddinggemma2-mediapipe-v2",
        "query_implementation_sha256": _digest("query-impl"),
        "library_implementation_sha256": _digest("library-impl"),
        "direct_modality_identity_path": str(direct_path),
        "direct_modality_identity_sha256": direct_sha256,
        "state_root_path": state_root_path, "state_root_device": device, "state_root_inode": inode,
        "operation_scope": "SEARCH_ONLY", "issued_at": issued_at,
        "expires_at": expires_at, "max_query_seconds": 30.0,
        "max_query_chars": 4096, "max_members": 2, "max_occurrences": 2, "max_window_rows": 100,
        "max_result_candidates": 50, "max_vector_bytes": 4096, "max_artifact_bytes": 8192,
        "max_member_artifact_bytes": 4096, "max_top_k": 10,
        "query_budget": 2, "constructor_budget": 2, "max_rss_bytes": 1_000_000,
        "max_mps_driver_bytes": 1_000_000, "max_temp_bytes": 1_000_000,
    }
    value.update(changes)
    return value


def test_library_session_authorization_is_closed_canonical_and_digest_bound():
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSessionAuthorization

    raw = canonical_bytes(_authorization())
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    assert auth.sha256 == hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError):
        PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(raw + b" ",
            expected_sha256=hashlib.sha256(raw + b" ").hexdigest())
    extra = _authorization(unreviewed=True)
    extra_raw = canonical_bytes(extra)
    with pytest.raises(ValueError, match="FIELDS"):
        PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
            extra_raw, expected_sha256=hashlib.sha256(extra_raw).hexdigest())


@pytest.mark.parametrize("mutation", ["revision", "identifier", "timestamp", "startup_extra",
                                      "startup_missing", "completion_extra", "completion_missing",
                                      "member_aggregate"])
def test_member_authorization_uses_m1_closed_canonical_contract(mutation):
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSessionAuthorization

    value = _authorization()
    member = value["members"][0]
    if mutation == "revision":
        member["video_revision_id"] = "6b843f6e-e3c4-1a8e-89e1-31a1bb4c7079"
    elif mutation == "identifier":
        member["attempt_id"] = "bad identifier"
    elif mutation == "timestamp":
        member["finished_at"] = "2026-12-13T00:00:00+00:00"
    elif mutation.startswith("startup_"):
        if mutation.endswith("extra"):
            member["startup_config"]["unexpected"] = True
        else:
            del member["startup_config"]["model_root"]
        member["startup_sha256"] = hashlib.sha256(canonical_bytes(member["startup_config"])).hexdigest()
    elif mutation.startswith("completion_"):
        if mutation.endswith("extra"):
            member["completion_record"]["unexpected"] = True
        else:
            del member["completion_record"]["completion_id"]
        member["completion_sha256"] = hashlib.sha256(canonical_bytes(member["completion_record"])).hexdigest()
    elif mutation == "member_aggregate":
        value["max_member_artifact_bytes"] = 10
        member["artifact_sizes"] = {name: 2 for name in member["artifact_sizes"]}
    terminal = {"schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": member["attempt_id"],
                "disposition": "SUCCEEDED", "reservation_sha256": member["reservation_sha256"],
                "finished_at": member["finished_at"], "completion_sha256": member["completion_sha256"]}
    member["terminal_sha256"] = hashlib.sha256(canonical_bytes(terminal)).hexdigest()
    raw = canonical_bytes(value)
    with pytest.raises(ValueError):
        PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest())


def test_invalid_member_refuses_before_session_initialization(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct)
    value["members"][0]["video_revision_id"] = "6b843f6e-e3c4-1a8e-89e1-31a1bb4c7079"
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path", "direct_modality_identity_sha256")}
    with pytest.raises(ValueError, match="CANONICAL_CONTRACT"):
        initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)
    assert not (tmp_path / "library-search-sessions-v1").exists()


def test_constructor_completion_without_query_success_cannot_return_result(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path", "direct_modality_identity_sha256")}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            return "must not escape"

    with pytest.raises(ValueError, match="OUTCOME_MISSING"):
        session.execute_authorized_query("query", top_k=1, executor=Executor())
    assert session.read_ledger_for_test()[-1]["payload"]["disposition"] == "FAILED_AFTER_CONSTRUCTOR"


def test_explicit_failed_outcome_cannot_return_executor_result(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path", "direct_modality_identity_sha256")}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("FAILED_AFTER_CONSTRUCTOR", constructor_entries=1,
                                 query_encoding_attempts=None, query_encoding_successes=None)
            return "must not escape"

    with pytest.raises(ValueError, match="COMPLETION_NOT_VALIDATED"):
        session.execute_authorized_query("query", top_k=1, executor=Executor())


def test_completed_outcome_rejects_contradictory_query_observations(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path", "direct_modality_identity_sha256")}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=0)

    with pytest.raises(ValueError, match="COMPLETION_OBSERVATIONS_INVALID"):
        session.execute_authorized_query("query", top_k=1, executor=Executor())
    outcome = session.read_ledger_for_test()[-1]["payload"]
    assert outcome["disposition"] == "FAILED_AFTER_CONSTRUCTOR"
    assert outcome["query_encoding_attempts"] is None
    assert outcome["query_encoding_successes"] is None


def test_library_session_reserves_query_and_constructor_atomically_and_never_redebits_claim(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    authorization_value = _authorization(
        _root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1,
    )
    raw = canonical_bytes(authorization_value)
    preview = {name: authorization_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
        expected_authorization_sha256=hashlib.sha256(raw).hexdigest(),
    )

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)
            return "result"

    assert session.execute_authorized_query("find the moment", top_k=1, executor=Executor()) == "result"
    ledger = session.read_ledger_for_test()
    assert [event["event"] for event in ledger] == [
        "RESERVED", "CONSTRUCTOR_CLAIMED", "CONSTRUCTOR_COMPLETED", "OUTCOME",
    ]
    assert sum(event["event"] == "RESERVED" for event in ledger) == 1
    assert ledger[-1]["payload"]["disposition"] == "COMPLETED"
    with pytest.raises(ValueError, match="BUDGET"):
        session.execute_authorized_query("another query", top_k=1, executor=Executor())


def test_concurrent_queries_cannot_overspend_either_budget(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
        expected_authorization_sha256=hashlib.sha256(raw).hexdigest(),
    )

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)
            return lease.query_id

    def run(index):
        try:
            return session.execute_authorized_query(f"query {index}", top_k=1, executor=Executor())
        except ValueError:
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = tuple(pool.map(run, range(8)))
    assert sum(result is not None for result in results) == 1
    assert sum(event["event"] == "RESERVED" for event in session.read_ledger_for_test()) == 1


def test_crash_after_reservation_reopens_as_unknown_and_keeps_budget_consumed(tmp_path):
    from vip_fvs.personal_local_library_session import (
        initialize_new_authorized_library_session,
        open_existing_authorized_library_session,
    )

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    digest = hashlib.sha256(raw).hexdigest()
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
        expected_authorization_sha256=digest,
    )

    class CrashingExecutor:
        def execute(self, _lease):
            raise SystemExit("simulated process interruption")

    with pytest.raises(SystemExit):
        session.execute_authorized_query("find the moment", top_k=1, executor=CrashingExecutor())
    session.close()
    reopened = open_existing_authorized_library_session(
        stable_authorization_record=raw, expected_authorization_sha256=digest,
    )
    reservation = next(item for item in reopened.read_ledger_for_test() if item["event"] == "RESERVED")
    assert reservation["payload"]["terminal_outcome"] == "UNKNOWN_AFTER_CRASH"

    class Executor:
        def execute(self, _lease):
            return None

    with pytest.raises(ValueError, match="BUDGET"):
        reopened.execute_authorized_query("retry", top_k=1, executor=Executor())


def test_lease_carries_exact_snapshot_and_both_implementation_pins_and_claim_is_one_shot(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    captured = []

    class Executor:
        def execute(self, lease):
            captured.append(lease)
            assert lease.snapshot_sha256 == value["snapshot_sha256"]
            assert lease.query_implementation_sha256 == value["query_implementation_sha256"]
            assert lease.library_implementation_sha256 == value["library_implementation_sha256"]
            assert lease.construction_gate.query_implementation_sha256 == value["query_implementation_sha256"]
            assert lease.construction_gate.library_implementation_sha256 == value["library_implementation_sha256"]
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)
            with pytest.raises(ValueError, match="ALREADY_CLAIMED"):
                lease.construction_gate.claim_constructor()
            return "ok"

    assert session.execute_authorized_query("query", top_k=1, executor=Executor()) == "ok"
    assert captured[0].construction_gate.debit_id == captured[0].query_id


def test_monotonic_deadline_blocks_late_constructor_claim_and_records_failure(tmp_path):
    import time
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, max_query_seconds=0.01,
                           query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )

    class LateExecutor:
        def execute(self, lease):
            time.sleep(0.02)
            lease.construction_gate.claim_constructor()

    with pytest.raises(ValueError, match="DEADLINE"):
        session.execute_authorized_query("query", top_k=1, executor=LateExecutor())
    ledger = session.read_ledger_for_test()
    assert ledger[-1]["event"] == "OUTCOME"
    assert ledger[-1]["payload"]["disposition"] == "FAILED_BEFORE_CONSTRUCTOR"
    assert ledger[-1]["payload"]["constructor_entries"] == 0


def test_completed_outcome_requires_constructor_claim_and_completion(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, query_budget=1, constructor_budget=1)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class InvalidExecutor:
        def execute(self, lease):
            lease.record_outcome("COMPLETED", constructor_entries=0,
                                 query_encoding_attempts=0, query_encoding_successes=0)

    with pytest.raises(ValueError, match="CONSTRUCTOR_INCOMPLETE"):
        session.execute_authorized_query("query", top_k=1, executor=InvalidExecutor())
    assert session.read_ledger_for_test()[-1]["payload"]["disposition"] == "FAILED_BEFORE_CONSTRUCTOR"


def test_reopen_requires_existing_state_and_never_initializes(tmp_path):
    from vip_fvs.personal_local_library_session import open_existing_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, session_id="missing-session")
    raw = canonical_bytes(value)
    digest = hashlib.sha256(raw).hexdigest()
    directory = tmp_path / "library-search-sessions-v1" / value["session_id"]
    with pytest.raises((FileNotFoundError, ValueError)):
        open_existing_authorized_library_session(
            stable_authorization_record=raw, expected_authorization_sha256=digest,
        )
    assert not directory.exists()


def test_reopen_rejects_tampered_ledger_chain(tmp_path):
    from vip_fvs.personal_local_library_session import (
        initialize_new_authorized_library_session, open_existing_authorized_library_session,
    )

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct)
    raw = canonical_bytes(value)
    digest = hashlib.sha256(raw).hexdigest()
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)

    session.execute_authorized_query("query", top_k=1, executor=Executor())
    directory = tmp_path / "library-search-sessions-v1" / value["session_id"]
    ledger = directory / "debits.jsonl"
    payload = bytearray(ledger.read_bytes())
    payload[20] ^= 1
    ledger.write_bytes(payload)
    session.close()
    with pytest.raises(ValueError, match="LEDGER_INVALID"):
        open_existing_authorized_library_session(
            stable_authorization_record=raw, expected_authorization_sha256=digest,
        )


def test_reopen_rejects_canonical_ledger_record_with_broken_hash_chain(tmp_path):
    from vip_fvs.personal_local_library_session import (
        initialize_new_authorized_library_session, open_existing_authorized_library_session,
    )

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct)
    raw = canonical_bytes(value)
    digest = hashlib.sha256(raw).hexdigest()
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=1)

    session.execute_authorized_query("query", top_k=1, executor=Executor())
    ledger = tmp_path / "library-search-sessions-v1" / value["session_id"] / "debits.jsonl"
    item = json.loads(ledger.read_text().splitlines()[0])
    item["payload"]["top_k"] = 2
    ledger.write_bytes(canonical_bytes(item) + b"\n")
    session.close()
    with pytest.raises(ValueError, match="CHAIN_INVALID"):
        open_existing_authorized_library_session(
            stable_authorization_record=raw, expected_authorization_sha256=digest,
        )


def test_expired_absolute_grant_cannot_create_session_state(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct,
                           issued_at="2026-12-10T00:00:00Z", expires_at="2026-12-11T00:00:00Z")
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    with pytest.raises(ValueError, match="EXPIRED"):
        initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)
    assert not (tmp_path / "library-search-sessions-v1" / value["session_id"]).exists()


def test_not_yet_valid_absolute_grant_cannot_create_session_state(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    value = _authorization(
        _root=tmp_path,
        _direct_path=direct,
        issued_at=(now + timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        expires_at=(now + timedelta(days=1)).isoformat().replace("+00:00", "Z"),
    )
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    with pytest.raises(ValueError, match="LIBRARY_AUTHORIZATION_NOT_YET_VALID"):
        initialize_new_authorized_library_session(
            trusted_local_preview=preview,
            stable_authorization_record=raw,
        )
    assert not (tmp_path / "library-search-sessions-v1" / value["session_id"]).exists()


def test_private_reservation_refuses_world_writable_root(tmp_path):
    import os

    from vip_fvs.ordinary_v2_build_authority import (
        OrdinaryV2BuildAuthorityDenied,
        _checked_reservation_root,
    )

    root = tmp_path / "unsafe-reservation-root"
    root.mkdir(mode=0o700)
    os.chmod(root, 0o777)
    with pytest.raises(OrdinaryV2BuildAuthorityDenied, match="ownership or permissions are unsafe"):
        _checked_reservation_root(root, create=False)
    assert not (root / "reservation.json").exists()


def test_preview_and_state_root_identity_mismatch_refuse_before_session_creation(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct, session_id="identity-session")
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    mismatched_preview = dict(preview, snapshot_sha256=_digest("other-snapshot"))
    raw = canonical_bytes(value)
    with pytest.raises(ValueError, match="PREVIEW_MISMATCH"):
        initialize_new_authorized_library_session(
            trusted_local_preview=mismatched_preview, stable_authorization_record=raw,
        )
    assert not (tmp_path / "library-search-sessions-v1" / value["session_id"]).exists()
    value["state_root_inode"] += 1
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in preview}
    with pytest.raises(ValueError, match="STATE_ROOT_IDENTITY_CHANGED"):
        initialize_new_authorized_library_session(
            trusted_local_preview=preview, stable_authorization_record=raw,
        )
    assert not (tmp_path / "library-search-sessions-v1" / value["session_id"]).exists()


def test_authorization_effective_budget_cannot_exceed_durable_ledger_capacity():
    from vip_fvs import personal_local_library_session as library_session

    too_many = library_session._MAX_EFFECTIVE_DEBITS + 1
    value = _authorization(query_budget=too_many, constructor_budget=too_many)
    raw = canonical_bytes(value)
    with pytest.raises(ValueError, match="BUDGET_EXCEEDS_LEDGER_CAPACITY"):
        library_session.PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


def test_ledger_append_refuses_over_capacity_before_writing(monkeypatch):
    from vip_fvs import personal_local_library_session as library_session

    session = object.__new__(library_session.PersonalLocalLibrarySearchSession)
    session._directory_fd = 123
    monkeypatch.setattr(session, "_read_ledger", lambda: [])
    monkeypatch.setattr(session, "_read_file_at", lambda *_args: b"x" * library_session._MAX_LEDGER_BYTES)
    monkeypatch.setattr(library_session.os, "open", lambda *_args, **_kwargs: pytest.fail("append wrote oversized ledger"))
    with pytest.raises(ValueError, match="LEDGER_CAPACITY_EXCEEDED"):
        session._append("RESERVED", {"debit_id": "d"})


def test_failed_after_constructor_preserves_partial_and_unknown_observations(tmp_path):
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    direct = tmp_path / "direct-modality.json"
    direct.write_bytes(b"trusted identity")
    value = _authorization(_root=tmp_path, _direct_path=direct)
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(trusted_local_preview=preview, stable_authorization_record=raw)

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.record_outcome("FAILED_AFTER_CONSTRUCTOR", constructor_entries=1,
                                 query_encoding_attempts=1, query_encoding_successes=0)
            raise RuntimeError("after query attempt")

    with pytest.raises(RuntimeError, match="after query attempt"):
        session.execute_authorized_query("query", top_k=1, executor=Executor())
    outcome = session.read_ledger_for_test()[-1]["payload"]
    assert outcome["disposition"] == "FAILED_AFTER_CONSTRUCTOR"
    assert outcome["constructor_entries"] == 1
    assert outcome["query_encoding_attempts"] == 1
    assert outcome["query_encoding_successes"] == 0

    value2 = _authorization(_root=tmp_path, _direct_path=direct, session_id="unknown-session")
    raw2 = canonical_bytes(value2)
    preview2 = {name: value2[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session2 = initialize_new_authorized_library_session(trusted_local_preview=preview2, stable_authorization_record=raw2)

    class UnknownExecutor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            raise RuntimeError("outcome unknown")

    with pytest.raises(RuntimeError, match="outcome unknown"):
        session2.execute_authorized_query("query", top_k=1, executor=UnknownExecutor())
    unknown = session2.read_ledger_for_test()[-1]["payload"]
    assert unknown["constructor_entries"] is None
    assert unknown["query_encoding_attempts"] is None
    assert unknown["query_encoding_successes"] is None
