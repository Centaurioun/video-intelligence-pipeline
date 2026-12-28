import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _parent_value(tmp_path, **overrides):
    from vip_fvs.personal_local_search import current_personal_local_search_implementation_sha256
    from vip_fvs.personal_local_search_session import current_personal_local_search_session_implementation_sha256

    state_root = tmp_path.resolve()
    stat = state_root.stat()
    identity_path = state_root / "direct-identity.json"
    identity_path.write_bytes(b"{}")
    value = {
        "schema_id": "vip.personal-local.search-session-authorization.v1",
        "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
        "authorization_reference": "owner-delegation://R279-S1/session/session-one",
        "session_id": "session-one",
        "generation_id": "a" * 64,
        "revision_id": "11111111-1111-4111-8111-111111111111",
        "attempt_id": "attempt-one",
        "startup_sha256": "b" * 64,
        "reservation_sha256": "c" * 64,
        "build_evidence_sha256": "d" * 64,
        "artifact_inventory_sha256": "e" * 64,
        "source_sha256": "f" * 64,
        "source_revision_id": "source-revision-one",
        "query_implementation_sha256": current_personal_local_search_implementation_sha256(),
        "session_implementation_sha256": current_personal_local_search_session_implementation_sha256(),
        "runtime_identity": "runtime-one",
        "model_identity": "model-one",
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(b"{}").hexdigest(),
        "state_root_path": str(state_root),
        "state_root_device": stat.st_dev,
        "state_root_inode": stat.st_ino,
        "operation_scope": "SEARCH_ONLY",
        "issued_at": "2026-12-13T10:00:00Z",
        "expires_at": "2026-12-13T11:00:00Z",
        "max_top_k": 8,
        "query_budget": 2,
        "constructor_budget": 2,
        "max_wall_clock_seconds": 30,
        "max_rss_bytes": 536870912,
        "max_mps_driver_bytes": 536870912,
        "max_temp_bytes": 1073741824,
    }
    value.update(overrides)
    return value


def test_session_authorization_is_closed_canonical_and_independently_pinned(tmp_path):
    from vip_fvs.personal_local_search_session import PersonalLocalSearchSessionAuthorization

    value = _parent_value(tmp_path)
    raw = _canonical(value)
    digest = hashlib.sha256(raw).hexdigest()
    auth = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    assert auth.session_id == "session-one"
    assert auth.query_budget == 2
    with pytest.raises(ValueError, match="DIGEST"):
        PersonalLocalSearchSessionAuthorization.from_canonical_bytes(raw, expected_sha256="0" * 64)

    value["unexpected"] = "authority"
    raw = _canonical(value)
    with pytest.raises(ValueError, match="FIELDS"):
        PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


@pytest.mark.parametrize("changes, reason", [
    ({"operation_scope": "BUILD_AND_SEARCH"}, "SCOPE"),
    ({"query_budget": 0}, "BUDGET"),
    ({"constructor_budget": -1}, "BUDGET"),
    ({"max_top_k": 0}, "TOP_K"),
    ({"authorization_reference": "  "}, "REFERENCE"),
    ({"expires_at": "2026-12-13T09:00:00Z"}, "EXPIRY"),
])
def test_session_authorization_rejects_authority_expansion(changes, reason, tmp_path):
    from vip_fvs.personal_local_search_session import PersonalLocalSearchSessionAuthorization

    value = _parent_value(tmp_path, **changes)
    raw = _canonical(value)
    with pytest.raises(ValueError, match=reason):
        PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


def _session_fixture(monkeypatch, tmp_path, *, query_budget=2, constructor_budget=2):
    import test_personal_local_video as video_contracts
    from _vip_personal_local_test_helpers import completed_receipt
    from test_ordinary_v2_output_evidence import _personal_local_attempt
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime, SyntheticEG2Profile
    from vip_fvs.personal_local_search import current_personal_local_search_implementation_sha256
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization, current_personal_local_search_session_implementation_sha256,
    )

    profile = SyntheticEG2Profile(
        profile_id="synthetic-video-search", model_identity="synthetic-model-v1",
        processor_identity="synthetic-processor-v1", encoder_contract_id="synthetic-encoder-v1",
        preprocessing_id="synthetic-preprocess-v1", dimension=2, normalization_tolerance=1e-6,
    )
    calls = {"query": 0, "video": 0}

    def text_encoder(queries):
        import numpy as np
        calls["query"] += len(queries)
        return np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1))

    def video_encoder(windows):
        calls["video"] += len(windows)
        raise AssertionError("session search must not encode video windows")

    runtime = CheckedSyntheticEG2Runtime(profile=profile, text_encoder=text_encoder, video_encoder=video_encoder)
    (paths, identity, _, startup, preview, consent, reservation, observed, attempt_root,
     _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "session-search", profile=profile)
    completion = completed_receipt(
        video_contracts, preview, consent, reservation, observed,
    )
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": reservation.attempt_id,
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "completion_sha256": completion.sha256,
    }
    (attempt_root / "terminal.json").write_bytes(canonical_bytes(terminal))
    identity_path = tmp_path / "direct-identity.json"
    identity_path.write_bytes(b"{}")
    root_stat = attempt_root.stat()
    now = datetime.now(timezone.utc)
    value = {
        "schema_id": "vip.personal-local.search-session-authorization.v1",
        "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
        "authorization_reference": "owner-delegation://R279-S1/session/fixture",
        "session_id": "session-fixture", "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id, "attempt_id": reservation.attempt_id,
        "startup_sha256": startup.sha256, "reservation_sha256": reservation.sha256,
        "build_evidence_sha256": completion.sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "source_sha256": observed.source_sha256, "source_revision_id": observed.source_revision_id,
        "query_implementation_sha256": current_personal_local_search_implementation_sha256(),
        "session_implementation_sha256": current_personal_local_search_session_implementation_sha256(),
        "runtime_identity": runtime.profile.profile_fingerprint, "model_identity": runtime.profile.model_identity,
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(b"{}").hexdigest(),
        "state_root_path": str(attempt_root.resolve()), "state_root_device": root_stat.st_dev,
        "state_root_inode": root_stat.st_ino, "operation_scope": "SEARCH_ONLY",
        "issued_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": (now + timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        "max_top_k": 2, "query_budget": query_budget, "constructor_budget": constructor_budget,
        "max_wall_clock_seconds": startup.max_wall_clock_seconds,
        "max_rss_bytes": startup.resource_ceilings["max_rss_bytes"],
        "max_mps_driver_bytes": startup.resource_ceilings["max_mps_driver_bytes"],
        "max_temp_bytes": startup.resource_ceilings["max_temp_bytes"],
    }
    raw = _canonical(value)
    authorization = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    from vip_fvs import cli
    monkeypatch.setattr(
        cli, "_load_personal_local_search_runtime",
        lambda **kwargs: (kwargs["construction_gate"].validate_loader_request(
            direct_modality_identity=type("Identity", (), {"model_identity": authorization.model_identity})(),
            expected_profile_fingerprints=("unused", authorization.runtime_identity),
        ) or runtime),
    )
    monkeypatch.setattr(
        cli, "_sample_personal_local_search_resources",
        lambda preparation, temp_root: type("Sample", (), {
            "peak_rss_bytes": None, "mps_driver_bytes": None, "temp_bytes": None,
        })(),
    )
    from vip_fvs import personal_local_search as p1
    children = []
    original_prepare = p1.prepare_personal_local_search_authorization

    def capture_child(**kwargs):
        child = original_prepare(**kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(p1, "prepare_personal_local_search_authorization", capture_child)
    return authorization, startup, completion_raw, attempt_root, identity_path, runtime, calls, paths, children


def test_session_initialization_reopen_and_two_searches_reuse_actual_p1_path(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionDenied, initialize_new_authorized_session, open_existing_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, runtime, calls, paths, children = _session_fixture(
        monkeypatch, tmp_path,
    )
    before = {p.relative_to(paths.root): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in paths.root.rglob("*") if p.is_file()}
    session = initialize_new_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    with pytest.raises(PersonalLocalSearchSessionDenied, match="ALREADY_INITIALIZED"):
        initialize_new_authorized_session(
            authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )
    session.close()
    reopened = open_existing_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    outputs = [reopened.search(query, top_k=1) for query in ("find the blue door", "find a person entering")]
    after = {p.relative_to(paths.root): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in paths.root.rglob("*") if p.is_file()}
    assert before == after
    assert calls == {"query": 2, "video": 0}
    assert len(outputs) == 2
    assert len(children) == 2
    assert outputs[0][1].authorization_sha256 != outputs[1][1].authorization_sha256
    for (result, evidence), child in zip(outputs, children):
        assert result.hits[0].source_sha256 == auth.source_sha256
        assert result.hits[0].start_pts == 0
        assert result.hits[0].timebase_num == 1 and result.hits[0].timebase_den == 30
        assert evidence.execution.constructor_entries == 0
        assert evidence.execution.query_encoding_attempts == evidence.execution.query_encoding_successes == 1
        assert child.expires_at <= auth.expires_at
        assert child.top_k == 1
        assert child.max_wall_clock_seconds <= auth.max_wall_clock_seconds
        assert child.max_rss_bytes <= auth.max_rss_bytes
        assert child.max_mps_driver_bytes <= auth.max_mps_driver_bytes
        assert child.max_temp_bytes <= auth.max_temp_bytes
        assert f"/attempt/{child.query_attempt_id}" in child.authorization_reference
        assert evidence.execution.resource_observations["classification"] == "NOT_OBSERVED"
    debit_files = sorted((state_root / "personal-local-search-attempts" / "sessions"
                          / auth.session_id).glob("debit-*.json"))
    outcome_files = sorted((state_root / "personal-local-search-attempts" / "sessions"
                            / auth.session_id).glob("outcome-*.json"))
    debits = [json.loads(path.read_bytes()) for path in debit_files]
    outcomes = [json.loads(path.read_bytes()) for path in outcome_files]
    assert [debit["reserved_constructor_budget"] for debit in debits] == [1, 1]
    assert [outcome["constructor_entries"] for outcome in outcomes] == [0, 0]
    with pytest.raises(PersonalLocalSearchSessionDenied, match="QUERY_BUDGET_EXHAUSTED"):
        reopened.search("third query", top_k=1)
    reopened.close()


def test_reopening_missing_session_never_initializes_it(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import PersonalLocalSearchSessionDenied, open_existing_authorized_session

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(monkeypatch, tmp_path)
    with pytest.raises(PersonalLocalSearchSessionDenied, match="DIRECTORY_UNAVAILABLE|NAMESPACE_UNAVAILABLE"):
        open_existing_authorized_session(
            authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )
    assert not (state_root / "personal-local-search-attempts" / "sessions").exists()


def _concurrent_reservation_process(auth_path, startup_path, completion_path, state_root, identity_path, query):
    code = r'''
import sys, time
from pathlib import Path
from vip_fvs.personal_local_search_session import (
    PersonalLocalSearchSessionAuthorization, open_existing_authorized_session,
)
from vip_fvs.personal_local_video import PersonalLocalStartupConfig
auth_raw = Path(sys.argv[1]).read_bytes()
auth = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
    auth_raw, expected_sha256=__import__("hashlib").sha256(auth_raw).hexdigest())
startup_raw = Path(sys.argv[2]).read_bytes()
startup = PersonalLocalStartupConfig.from_canonical_bytes(startup_raw, expected_sha256=auth.startup_sha256)
session = open_existing_authorized_session(
    authorization=auth, startup=startup, startup_raw=startup_raw,
    completion_raw=Path(sys.argv[3]).read_bytes(), state_root=Path(sys.argv[4]),
    direct_modality_identity_path=Path(sys.argv[5]))
time.sleep(0.15)
try:
    print("RESERVED:" + session._reserve(sys.argv[6], 1))
except Exception as exc:
    print("DENIED:" + str(exc))
'''
    completed = subprocess.run(
        [sys.executable, "-c", code, str(auth_path), str(startup_path), str(completion_path),
         str(state_root), str(identity_path), query],
        check=False, capture_output=True, text=True,
        env={**os.environ, "PYTHONPATH": os.environ["PYTHONPATH"]},
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"reservation subprocess failed ({completed.returncode}): {completed.stderr.strip()}"
        )
    return completed.stdout.strip()


def test_concurrent_processes_cannot_overspend_final_parent_budget(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import initialize_new_authorized_session

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    session = initialize_new_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    session.close()
    auth_path = tmp_path / "session-auth.json"
    startup_path = tmp_path / "startup.json"
    auth_path.write_bytes(auth._raw)
    startup_path.write_bytes(startup.to_canonical_bytes())
    completion_path = state_root / "completion.json"
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda query: _concurrent_reservation_process(
                auth_path, startup_path, completion_path, state_root, identity_path, query,
            ),
            ("query A", "query B"),
        ))
    assert sum(value.startswith("RESERVED:") for value in results) == 1
    assert sum("SESSION_QUERY_BUDGET_EXHAUSTED" in value for value in results) == 1


def test_failure_after_parent_debit_does_not_refund_or_retry(monkeypatch, tmp_path):
    from vip_fvs import personal_local_search as p1
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionDenied, initialize_new_authorized_session, open_existing_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    session = initialize_new_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    monkeypatch.setattr(
        p1, "prepare_persistent_personal_local_search",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("injected before child consumption")),
    )
    with pytest.raises(RuntimeError, match="injected before child consumption"):
        session.search("a query", top_k=1)
    session.close()
    reopened = open_existing_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    with pytest.raises(PersonalLocalSearchSessionDenied, match="QUERY_BUDGET_EXHAUSTED"):
        reopened.search("retry query", top_k=1)
    directory = state_root / "personal-local-search-attempts" / "sessions" / auth.session_id
    assert len(list(directory.glob("debit-*.json"))) == 1
    failure = json.loads(next(directory.glob("outcome-*.json")).read_bytes())
    assert failure["disposition"] == "FAILED_UNOBSERVED"
    assert failure["constructor_entries"] is None


def test_parent_expiry_or_implementation_change_refuses_before_initialization(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization, PersonalLocalSearchSessionDenied,
        initialize_new_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(monkeypatch, tmp_path)
    expired_value = dict(auth._value)
    expired_value["issued_at"] = "2026-12-12T00:00:00Z"
    expired_value["expires_at"] = "2026-12-12T00:01:00Z"
    raw = _canonical(expired_value)
    expired = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    with pytest.raises(PersonalLocalSearchSessionDenied, match="AUTHORIZATION_EXPIRED"):
        initialize_new_authorized_session(
            authorization=expired, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )
    changed_value = dict(auth._value)
    changed_value["query_implementation_sha256"] = "0" * 64
    raw = _canonical(changed_value)
    changed = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    with pytest.raises(PersonalLocalSearchSessionDenied, match="QUERY_IMPLEMENTATION_MISMATCH"):
        initialize_new_authorized_session(
            authorization=changed, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )
    assert not (state_root / "personal-local-search-attempts" / "sessions").exists()


def test_existing_session_rejects_changed_state_root_and_corrupt_debit(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionDenied, initialize_new_authorized_session,
        open_existing_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(monkeypatch, tmp_path)
    session = initialize_new_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
    )
    session._reserve("one debit", 1)
    session.close()
    alternate_root = tmp_path / "alternate-state-root"
    alternate_root.mkdir()
    with pytest.raises(PersonalLocalSearchSessionDenied, match="STATE_ROOT_IDENTITY_MISMATCH"):
        open_existing_authorized_session(
            authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=alternate_root, direct_modality_identity_path=identity_path,
        )
    debit_path = next((state_root / "personal-local-search-attempts" / "sessions"
                       / auth.session_id).glob("debit-*.json"))
    debit_path.write_bytes(b"partial")
    with pytest.raises(PersonalLocalSearchSessionDenied, match="STATE_RECORD_INVALID"):
        open_existing_authorized_session(
            authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )


def test_parent_expiry_cannot_extend_past_verified_generation_retention(monkeypatch, tmp_path):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization, PersonalLocalSearchSessionDenied,
        initialize_new_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _ = _session_fixture(monkeypatch, tmp_path)
    overlong_value = dict(auth._value)
    overlong_value["expires_at"] = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat().replace("+00:00", "Z")
    raw = _canonical(overlong_value)
    overlong = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    with pytest.raises(PersonalLocalSearchSessionDenied, match="EXPIRY_EXCEEDS_GENERATION_RETENTION"):
        initialize_new_authorized_session(
            authorization=overlong, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root, direct_modality_identity_path=identity_path,
        )
    assert not (state_root / "personal-local-search-attempts" / "sessions").exists()


def _initialize_session_fixture(monkeypatch, tmp_path, *, query_budget=2, constructor_budget=2):
    from vip_fvs.personal_local_search_session import initialize_new_authorized_session

    fixture = _session_fixture(monkeypatch, tmp_path, query_budget=query_budget,
                               constructor_budget=constructor_budget)
    auth, startup, completion_raw, state_root, identity_path, runtime, calls, paths, children = fixture
    session = initialize_new_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root,
        direct_modality_identity_path=identity_path,
    )
    return (*fixture, session)


def _session_outcome(state_root, session_id):
    outcome_path = next((state_root / "personal-local-search-attempts" / "sessions"
                         / session_id).glob("outcome-*.json"))
    return json.loads(outcome_path.read_bytes())


def test_failure_before_constructor_records_observed_zeroes(monkeypatch, tmp_path):
    from vip_fvs import cli

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )

    def fail_before_constructor(**kwargs):
        kwargs["construction_gate"].validate_loader_request(
            direct_modality_identity=type("Identity", (), {"model_identity": auth.model_identity})(),
            expected_profile_fingerprints=("unused", auth.runtime_identity),
        )
        raise RuntimeError("failure before constructor entry")

    monkeypatch.setattr(cli, "_load_personal_local_search_runtime", fail_before_constructor)
    with pytest.raises(RuntimeError, match="before constructor entry"):
        session.search("query before constructor", top_k=1)

    outcome = _session_outcome(state_root, auth.session_id)
    assert outcome["disposition"] == "FAILED_OBSERVED"
    assert outcome["constructor_entries"] == 0
    assert outcome["query_encoding_attempts"] == 0
    assert outcome["query_encoding_successes"] == 0


def test_failure_after_constructor_preserves_constructor_observation(monkeypatch, tmp_path):
    from vip_fvs import cli

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )

    def fail_after_constructor(**kwargs):
        kwargs["construction_gate"].claim_constructor()
        raise RuntimeError("failure after constructor entry")

    monkeypatch.setattr(cli, "_load_personal_local_search_runtime", fail_after_constructor)
    with pytest.raises(RuntimeError, match="after constructor entry"):
        session.search("query after constructor", top_k=1)

    outcome = _session_outcome(state_root, auth.session_id)
    assert outcome["disposition"] == "FAILED_OBSERVED"
    assert outcome["constructor_entries"] == 1
    assert outcome["query_encoding_attempts"] == 0
    assert outcome["query_encoding_successes"] == 0


def test_failure_after_query_attempt_preserves_partial_observations(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs import cli

    auth, startup, completion_raw, state_root, identity_path, runtime, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )

    def fail_encoding(_queries):
        raise RuntimeError("failure after query attempt")

    monkeypatch.setattr(cli, "_load_personal_local_search_runtime",
                        lambda **kwargs: replace(runtime, text_encoder=fail_encoding))
    with pytest.raises(RuntimeError, match="after query attempt"):
        session.search("query encoder fails", top_k=1)

    outcome = _session_outcome(state_root, auth.session_id)
    assert outcome["disposition"] == "FAILED_OBSERVED"
    assert outcome["constructor_entries"] == 0
    assert outcome["query_encoding_attempts"] == 1
    assert outcome["query_encoding_successes"] == 0


def test_failure_after_query_success_preserves_success_before_publication(monkeypatch, tmp_path):
    from vip_fvs import cli, video_retrieval

    auth, startup, completion_raw, state_root, identity_path, runtime, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    original_search = video_retrieval.search_video_window_snapshot

    def fail_after_success_observation(**kwargs):
        original_search(**kwargs)
        raise RuntimeError("failure after query success observation")

    monkeypatch.setattr(cli, "_load_personal_local_search_runtime", lambda **kwargs: runtime)
    monkeypatch.setattr(video_retrieval, "search_video_window_snapshot", fail_after_success_observation)
    with pytest.raises(RuntimeError, match="after query success observation"):
        session.search("query succeeds before publication", top_k=1)

    outcome = _session_outcome(state_root, auth.session_id)
    assert outcome["disposition"] == "FAILED_OBSERVED"
    assert outcome["constructor_entries"] == 0
    assert outcome["query_encoding_attempts"] == 1
    assert outcome["query_encoding_successes"] == 1


def test_failed_partial_observations_survive_restart_without_refund(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs import cli
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionDenied, open_existing_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, runtime, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    monkeypatch.setattr(cli, "_load_personal_local_search_runtime",
                        lambda **kwargs: replace(runtime, text_encoder=lambda _queries: (_ for _ in ()).throw(
                            RuntimeError("restart partial observation"))))
    with pytest.raises(RuntimeError, match="restart partial observation"):
        session.search("query fails after restart accounting", top_k=1)
    session.close()

    outcome_before = _session_outcome(state_root, auth.session_id)
    reopened = open_existing_authorized_session(
        authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
        completion_raw=completion_raw, state_root=state_root,
        direct_modality_identity_path=identity_path,
    )
    assert _session_outcome(state_root, auth.session_id) == outcome_before
    with pytest.raises(PersonalLocalSearchSessionDenied, match="QUERY_BUDGET_EXHAUSTED"):
        reopened.search("query after failed debit", top_k=1)


@pytest.mark.parametrize("changes, reason", [
    ({"query_budget": 10001}, "SESSION_BUDGET_OR_TOP_K_UNBOUNDED"),
    ({"constructor_budget": 10001}, "SESSION_BUDGET_OR_TOP_K_UNBOUNDED"),
    ({"max_top_k": 1001}, "SESSION_BUDGET_OR_TOP_K_UNBOUNDED"),
    ({"max_wall_clock_seconds": True}, "SESSION_WALL_CLOCK_INVALID"),
    ({"max_wall_clock_seconds": 0}, "SESSION_WALL_CLOCK_INVALID"),
    ({"state_root_path": "relative/path"}, "SESSION_STATE_ROOT_PATH_INVALID"),
    ({"state_root_path": "/tmp/../escape"}, "SESSION_STATE_ROOT_PATH_INVALID"),
    ({"query_budget": True}, "SESSION_QUERY_BUDGET_INVALID"),
])
def test_session_authorization_rejects_unbounded_bool_and_unsafe_paths(changes, reason, tmp_path):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization, PersonalLocalSearchSessionDenied,
    )

    value = _parent_value(tmp_path, **changes)
    raw = _canonical(value)
    with pytest.raises(PersonalLocalSearchSessionDenied, match=reason):
        PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


def _signed_ledger_record(record):
    from gate0.canonical_json import canonical_bytes

    raw = canonical_bytes(record)
    return canonical_bytes({**record, "record_sha256": hashlib.sha256(raw).hexdigest()})


def _make_debit_record(auth, *, sequence=1, debit_id="00000001-aaaaaaaaaaaaaaaaaaaaaaaa", **overrides):
    record = {
        "schema_id": "vip.personal-local.search-session-debit.v1",
        "parent_sha256": auth.sha256,
        "session_id": auth.session_id,
        "sequence": sequence,
        "debit_id": debit_id,
        "query_sha256": "1" * 64,
        "top_k": 1,
        "reserved_query_budget": 1,
        "reserved_constructor_budget": 1,
        "reserved_at": "2026-12-13T10:01:00Z",
    }
    record.update(overrides)
    return record


def _make_outcome_record(auth, *, debit_id="00000001-aaaaaaaaaaaaaaaaaaaaaaaa", disposition="SUCCEEDED",
                         constructor_entries=0, query_encoding_attempts=1, query_encoding_successes=1, **overrides):
    record = {
        "schema_id": "vip.personal-local.search-session-outcome.v1",
        "parent_sha256": auth.sha256,
        "session_id": auth.session_id,
        "debit_id": debit_id,
        "disposition": disposition,
        "constructor_entries": constructor_entries,
        "query_encoding_attempts": query_encoding_attempts,
        "query_encoding_successes": query_encoding_successes,
        "recorded_at": "2026-12-13T10:01:05Z",
    }
    record.update(overrides)
    return record


@pytest.mark.parametrize("case, expected_code", [
    ("unexpected_entry", "SESSION_STATE_UNEXPECTED_ENTRY"),
    ("debit_filename_mismatch", "SESSION_DEBIT_LEDGER_INVALID"),
    ("debit_reserved_budget_invalid", "SESSION_DEBIT_LEDGER_INVALID"),
    ("debit_sequence_gap", "SESSION_DEBIT_SEQUENCE_INVALID"),
    ("debit_budget_exceeded", "SESSION_BUDGET_LEDGER_EXCEEDED"),
    ("outcome_without_debit", "SESSION_OUTCOME_WITHOUT_DEBIT"),
    ("outcome_unobserved_with_counter", "SESSION_OUTCOME_LEDGER_INVALID"),
    ("outcome_observed_all_none", "SESSION_OUTCOME_LEDGER_INVALID"),
    ("outcome_succeeded_missing_counter", "SESSION_OUTCOME_LEDGER_INVALID"),
    ("outcome_successes_exceed_attempts", "SESSION_OUTCOME_LEDGER_INVALID"),
])
def test_ledger_validation_preserves_exact_denial_codes(monkeypatch, tmp_path, case, expected_code):
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionDenied, open_existing_authorized_session,
    )

    auth, startup, completion_raw, state_root, identity_path, _, _, _, _, session = _initialize_session_fixture(
        monkeypatch, tmp_path, query_budget=1, constructor_budget=1,
    )
    session.close()
    session_dir = state_root / "personal-local-search-attempts" / "sessions" / auth.session_id

    if case == "unexpected_entry":
        (session_dir / "stray.txt").write_bytes(b"x")
    elif case == "debit_filename_mismatch":
        debit = _make_debit_record(auth, debit_id="00000001-aaaaaaaaaaaaaaaaaaaaaaaa")
        (session_dir / "debit-00000001-bbbbbbbbbbbbbbbbbbbbbbbb.json").write_bytes(_signed_ledger_record(debit))
    elif case == "debit_reserved_budget_invalid":
        debit = _make_debit_record(auth, reserved_query_budget=2)
        (session_dir / f"debit-{debit['debit_id']}.json").write_bytes(_signed_ledger_record(debit))
    elif case == "debit_sequence_gap":
        debit = _make_debit_record(auth, sequence=2, debit_id="00000002-aaaaaaaaaaaaaaaaaaaaaaaa")
        (session_dir / f"debit-{debit['debit_id']}.json").write_bytes(_signed_ledger_record(debit))
    elif case == "debit_budget_exceeded":
        for seq, suffix in ((1, "a" * 24), (2, "b" * 24)):
            debit = _make_debit_record(auth, sequence=seq, debit_id=f"{seq:08d}-{suffix}")
            (session_dir / f"debit-{debit['debit_id']}.json").write_bytes(_signed_ledger_record(debit))
    elif case == "outcome_without_debit":
        outcome = _make_outcome_record(auth)
        (session_dir / f"outcome-{outcome['debit_id']}.json").write_bytes(_signed_ledger_record(outcome))
    else:
        debit = _make_debit_record(auth)
        (session_dir / f"debit-{debit['debit_id']}.json").write_bytes(_signed_ledger_record(debit))
        outcome_overrides = {
            "outcome_unobserved_with_counter": {
                "disposition": "FAILED_UNOBSERVED", "constructor_entries": 0,
                "query_encoding_attempts": None, "query_encoding_successes": None,
            },
            "outcome_observed_all_none": {
                "disposition": "FAILED_OBSERVED", "constructor_entries": None,
                "query_encoding_attempts": None, "query_encoding_successes": None,
            },
            "outcome_succeeded_missing_counter": {
                "disposition": "SUCCEEDED", "constructor_entries": 0,
                "query_encoding_attempts": 1, "query_encoding_successes": None,
            },
            "outcome_successes_exceed_attempts": {
                "disposition": "FAILED_OBSERVED", "constructor_entries": 0,
                "query_encoding_attempts": 0, "query_encoding_successes": 1,
            },
        }[case]
        outcome = _make_outcome_record(auth, **outcome_overrides)
        (session_dir / f"outcome-{outcome['debit_id']}.json").write_bytes(_signed_ledger_record(outcome))

    with pytest.raises(PersonalLocalSearchSessionDenied, match=expected_code):
        open_existing_authorized_session(
            authorization=auth, startup=startup, startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw, state_root=state_root,
            direct_modality_identity_path=identity_path,
        )

