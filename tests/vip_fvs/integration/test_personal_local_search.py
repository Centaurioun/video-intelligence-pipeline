from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import numpy as np
import pytest

_UNIT_DIR = str(Path(__file__).resolve().parents[1] / "unit")
if _UNIT_DIR not in sys.path:
    sys.path.insert(0, _UNIT_DIR)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _profile():
    from vip_fvs.local_semantic import SyntheticEG2Profile

    return SyntheticEG2Profile(
        profile_id="synthetic-video-search", model_identity="synthetic-model-v1",
        processor_identity="synthetic-processor-v1", encoder_contract_id="synthetic-encoder-v1",
        preprocessing_id="synthetic-preprocess-v1", dimension=2, normalization_tolerance=1e-6,
    )


def _completion(contracts, preview, consent, reservation, observed):
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt

    return contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "persistent-search-success",
        "consent_sha256": consent.sha256, "attempt_id": reservation.attempt_id,
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256, "encoded_input_count": 2,
        "temporal_binding_sha256": preview.temporal_binding_sha256,
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                  "temp_bytes": None, "classification": "UNAVAILABLE"},
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                 "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                 "query_encoding_successes": 1, "persisted_window_count": 1,
                                 "elapsed_wall_clock_ms": 1000},
    })


def _authorization(*, authorization_id, query, paths, identity, startup, reservation, completion,
                    inventory_sha256, runtime, **overrides):
    from vip_fvs.personal_local_search import current_personal_local_search_implementation_sha256
    now = datetime.now(timezone.utc)
    value = {
        "schema_id": "vip.personal-local.search-authorization.v2",
        "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
        "authorization_reference": f"owner-delegation://R279-P1/search/{authorization_id}",
        "authorization_id": authorization_id, "generation_id": identity.video_generation_id,
        "query_attempt_id": f"attempt-{authorization_id}",
        "revision_id": identity.video_revision_id, "attempt_id": reservation.attempt_id,
        "startup_sha256": startup.sha256, "reservation_sha256": reservation.sha256,
        "build_evidence_sha256": completion.sha256, "artifact_inventory_sha256": inventory_sha256,
        "runtime_identity": runtime.profile.profile_fingerprint,
        "model_identity": runtime.profile.model_identity,
        "query_implementation_sha256": current_personal_local_search_implementation_sha256(),
        "query_sha256": hashlib.sha256(query.encode()).hexdigest(), "top_k": 1,
        "query_budget": 1, "issued_at": now.isoformat().replace("+00:00", "Z"),
        "expires_at": (now + timedelta(minutes=5)).isoformat().replace("+00:00", "Z"),
        "max_wall_clock_seconds": 10,
        "max_rss_bytes": 900, "max_mps_driver_bytes": 900,
        "max_temp_bytes": 900,
    }
    value.update(overrides)
    raw = _canonical(value)
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization
    return PersonalLocalSearchAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )


def test_sealed_generation_supports_repeated_query_only_search_without_frames(monkeypatch, tmp_path):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from test_ordinary_v2_output_evidence import _personal_local_attempt
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchDenied, execute_prepared_personal_local_search,
        prepare_persistent_personal_local_search, search_persistent_personal_local_generation,
    )

    profile = _profile()
    calls = {"query": 0, "video": 0}
    def text_encoder(queries):
        calls["query"] += len(queries)
        return np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1))
    def video_encoder(windows):
        calls["video"] += len(windows)
        raise AssertionError("persistent search must not encode video windows")
    runtime = CheckedSyntheticEG2Runtime(profile=profile, text_encoder=text_encoder, video_encoder=video_encoder)
    (paths, identity, _, startup, preview, consent, reservation, observed, attempt_root,
     _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "persistent-search-e2e", profile=profile)
    completion = _completion(contracts, preview, consent, reservation, observed)
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": reservation.attempt_id,
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": "2026-12-13T10:01:00Z", "completion_sha256": completion.sha256,
    }
    (attempt_root / "terminal.json").write_bytes(canonical_bytes(terminal))
    before = {
        path.relative_to(paths.root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in (paths.root, *paths.root.rglob("*"))
    }
    assert not (attempt_root / "frames").exists()

    results = []
    for number, query in enumerate(("find the blue door", "show the blue door"), start=1):
        authorization = _authorization(
            authorization_id=f"query-{number}", query=query, paths=paths, identity=identity,
            startup=startup, reservation=reservation, completion=completion,
            inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime,
        )
        result, evidence = search_persistent_personal_local_generation(
            paths=paths, authorization=authorization, completion_raw=completion_raw,
            expected_completion_sha256=completion.sha256, startup_raw=startup.to_canonical_bytes(),
            expected_startup_sha256=startup.sha256, query=query, runtime=runtime,
        )
        results.append((result, evidence))

    after = {
        path.relative_to(paths.root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in (paths.root, *paths.root.rglob("*"))
    }
    assert before == after
    assert calls == {"query": 2, "video": 0}
    assert len(results) == 2
    for result, evidence in results:
        assert result.hits[0].source_sha256 == identity.declared_inventory[0]["source_sha256"]
        assert result.hits[0].occurrence_bindings[0].source_revision_id == identity.declared_inventory[0]["source_revision_id"]
        assert result.hits[0].start_pts == 0 and result.hits[0].timebase_num == 1 and result.hits[0].timebase_den == 30
        assert evidence.execution.constructor_entries == 0
        assert evidence.execution.query_encoding_attempts == evidence.execution.query_encoding_successes == 1
        assert evidence.execution.resource_observations["classification"] == "NOT_OBSERVED"
        assert evidence.execution.resource_observations["boundary_samples"][-1]["boundary"] == "before_success_return"

    query = "fail after query encoding"
    authorization = _authorization(
        authorization_id="post-query-limit", query=query, paths=paths, identity=identity,
        startup=startup, reservation=reservation, completion=completion,
        inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime, max_rss_bytes=100,
    )
    preparation = prepare_persistent_personal_local_search(
        paths=paths, authorization=authorization, completion_raw=completion_raw,
        expected_completion_sha256=completion.sha256, startup_raw=startup.to_canonical_bytes(),
        expected_startup_sha256=startup.sha256, query=query,
    )
    samples = iter((10, 101))
    with pytest.raises(PersonalLocalSearchDenied, match="RESOURCE_LIMIT_EXCEEDED"):
        execute_prepared_personal_local_search(
            preparation, runtime,
            resource_sampler=lambda: type("Sample", (), {
                "peak_rss_bytes": next(samples), "mps_driver_bytes": 1, "temp_bytes": 1,
            })(),
        )
    assert calls == {"query": 3, "video": 0}


def test_service_rejects_expired_generation_retention_before_consuming_query(monkeypatch, tmp_path):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from test_ordinary_v2_output_evidence import _personal_local_attempt
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied
    from vip_fvs.personal_local_video import PersonalLocalAttemptRecord

    original_preview_payload = contracts._preview_payload
    def one_day_retention_preview():
        payload = original_preview_payload()
        payload["retention_policy"]["expires_after_days"] = 1
        return payload
    monkeypatch.setattr(contracts, "_preview_payload", one_day_retention_preview)
    (paths, identity, _, startup, preview, consent, reservation, observed, attempt_root,
     _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "persistent-search-expired")

    reservation_value = json.loads(reservation.to_canonical_bytes())
    reservation_value["created_at"] = datetime.now(timezone.utc).isoformat()
    reservation_raw = canonical_bytes(reservation_value)
    expired_reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
        reservation_raw, expected_sha256=hashlib.sha256(reservation_raw).hexdigest(),
    )
    (attempt_root / "reservation.json").write_bytes(reservation_raw)
    completion = _completion(contracts, preview, consent, expired_reservation, observed)
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    (attempt_root / "terminal.json").write_bytes(canonical_bytes({
        "schema_id": "vip.personal-local.attempt-terminal.v1",
        "attempt_id": expired_reservation.attempt_id, "disposition": "SUCCEEDED",
        "reservation_sha256": expired_reservation.sha256,
        "finished_at": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat(),
        "completion_sha256": completion.sha256,
    }))
    runtime = __import__("vip_fvs.local_semantic", fromlist=["CheckedSyntheticEG2Runtime"]).CheckedSyntheticEG2Runtime(
        profile=_profile(), text_encoder=lambda queries: np.asarray([[1.0, 0.0]], dtype=np.float32),
        video_encoder=lambda windows: pytest.fail("expired generation must not encode video"),
    )
    authorization = _authorization(
        authorization_id="expired-retention", query="find the blue door",
        paths=paths, identity=identity, startup=startup, reservation=expired_reservation,
        completion=completion, inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime,
    )
    from vip_fvs.personal_local_search import search_persistent_personal_local_generation
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="RETENTION_EXPIRED"):
        search_persistent_personal_local_generation(
            paths=paths, authorization=authorization, completion_raw=completion_raw,
            expected_completion_sha256=completion.sha256, startup_raw=startup.to_canonical_bytes(),
            expected_startup_sha256=startup.sha256, query="find the blue door", runtime=runtime,
        )
    assert not (tmp_path / "output" / "personal-local-search-attempts" / "attempt-expired-retention.json").exists()


def test_execution_boundaries_recheck_absolute_query_authorization_expiry(monkeypatch, tmp_path):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from test_ordinary_v2_output_evidence import _personal_local_attempt
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchDenied, prepare_persistent_personal_local_search,
    )

    profile = _profile()
    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda _queries: pytest.fail("expired authority must not encode query"),
        video_encoder=lambda _windows: pytest.fail("persistent search must not encode video"),
    )
    (paths, identity, _, startup, preview, consent, reservation, observed, attempt_root,
     _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "expiry-boundaries", profile=profile)
    completion = _completion(contracts, preview, consent, reservation, observed)
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    (attempt_root / "terminal.json").write_bytes(canonical_bytes({
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": reservation.attempt_id,
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": "2026-12-13T10:01:00Z", "completion_sha256": completion.sha256,
    }))

    import vip_fvs.personal_local_search as search_module
    actual_datetime = datetime
    wall_clock = {"now": actual_datetime.now(timezone.utc)}

    class ControlledDateTime(actual_datetime):
        @classmethod
        def now(cls, tz=None):
            value = wall_clock["now"]
            return value.astimezone(tz) if tz is not None else value.replace(tzinfo=None)

    def preparation(name):
        query = "expiry boundary " + name
        authorization = _authorization(
            authorization_id=name, query=query, paths=paths, identity=identity,
            startup=startup, reservation=reservation, completion=completion,
            inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime,
            expires_at=(wall_clock["now"] + timedelta(seconds=1)).isoformat().replace("+00:00", "Z"),
        )
        wall_clock["now"] = actual_datetime.fromisoformat(
            authorization.issued_at.replace("Z", "+00:00")
        ) + timedelta(milliseconds=100)
        return prepare_persistent_personal_local_search(
            paths=paths, authorization=authorization, completion_raw=completion_raw,
            expected_completion_sha256=completion.sha256, startup_raw=startup.to_canonical_bytes(),
            expected_startup_sha256=startup.sha256, query=query,
        )

    monkeypatch.setattr(search_module, "datetime", ControlledDateTime)
    before_constructor = preparation("expires-before-constructor")
    wall_clock["now"] += timedelta(seconds=2)
    with pytest.raises(PersonalLocalSearchDenied, match="AUTHORIZATION_EXPIRED"):
        before_constructor.construction_gate.claim_constructor()
    assert before_constructor.construction_gate._claimed is False

    wall_clock["now"] = actual_datetime.now(timezone.utc)
    between_constructor_and_query = preparation("expires-before-query-encoding")
    gate = between_constructor_and_query.construction_gate
    gate.claim_constructor()
    gate.constructor_completed()
    wall_clock["now"] += timedelta(seconds=2)
    with pytest.raises(PersonalLocalSearchDenied, match="AUTHORIZATION_EXPIRED"):
        gate.check_boundary("before_query_encoding")

    wall_clock["now"] = actual_datetime.now(timezone.utc)
    before_success = preparation("expires-before-success")
    gate = before_success.construction_gate
    gate.claim_constructor()
    gate.constructor_completed()
    wall_clock["now"] += timedelta(seconds=2)
    with pytest.raises(PersonalLocalSearchDenied, match="AUTHORIZATION_EXPIRED"):
        gate.check_boundary("before_success_return")


def test_cli_search_preflights_terminal_and_consumes_distinct_grants(monkeypatch, tmp_path, capsys):
    import test_personal_local_video as contracts
    from gate0.canonical_json import canonical_bytes
    from test_ordinary_v2_output_evidence import _personal_local_attempt
    from vip_fvs import cli
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime

    profile = _profile()
    calls = {"query": 0, "loader": 0, "physical": 0}
    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda queries: (calls.__setitem__("query", calls["query"] + len(queries))
                                      or np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1))),
        video_encoder=lambda windows: (_ for _ in ()).throw(AssertionError("video encoding forbidden")),
    )
    (paths, identity, _, startup, preview, consent, reservation, observed, attempt_root,
     _, _, _) = _personal_local_attempt(monkeypatch, tmp_path, "persistent-search-cli", profile=profile)
    completion = _completion(contracts, preview, consent, reservation, observed)
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": reservation.attempt_id,
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": "2026-12-13T10:01:00Z", "completion_sha256": completion.sha256,
    }
    (attempt_root / "terminal.json").write_bytes(canonical_bytes(terminal))

    def fake_loader(*, startup, authorization, construction_gate, direct_modality_identity_path):
        del startup, direct_modality_identity_path
        calls["loader"] += 1
        construction_gate.validate_loader_request(
            direct_modality_identity=type("Identity", (), {"model_identity": authorization.model_identity})(),
            expected_profile_fingerprints=("unused-point", authorization.runtime_identity),
        )
        construction_gate.claim_constructor()
        calls["physical"] += 1
        construction_gate.constructor_completed()
        return runtime

    monkeypatch.setattr(cli, "_load_personal_local_search_runtime", fake_loader, raising=False)
    from types import SimpleNamespace
    sample_roots = []
    def sample_query_temp(preparation, temp_root):
        del preparation
        assert temp_root.is_dir()
        assert paths.root not in temp_root.parents
        sample_roots.append(temp_root)
        return SimpleNamespace(peak_rss_bytes=10, mps_driver_bytes=10, temp_bytes=10)
    monkeypatch.setattr(cli, "_sample_personal_local_search_resources", sample_query_temp, raising=False)
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(startup.to_canonical_bytes())
    completion_path = tmp_path / "completion.json"
    completion_path.write_bytes(completion_raw)
    identity_path = tmp_path / "identity.json"
    identity_path.write_text("{}")

    inv_before = {path.name: path.read_bytes() for path in paths.root.iterdir() if path.is_file()}
    granted = []
    for number, query in enumerate(("find the blue door", "show the blue door"), start=1):
        authorization = _authorization(
            authorization_id=f"cli-query-{number}", query=query, paths=paths, identity=identity,
            startup=startup, reservation=reservation, completion=completion,
            inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime,
        )
        auth_path = tmp_path / f"authorization-{number}.json"
        auth_path.write_bytes(authorization._raw)
        granted.append((authorization, auth_path, query))
        rc = cli.main([
            "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
            "--completion", str(completion_path), "--completion-sha256", completion.sha256,
            "--authorization", str(auth_path), "--authorization-sha256", authorization.sha256,
            "--direct-modality-identity", str(identity_path), "--query", query,
        ])
        assert rc == 0
        result = json.loads(capsys.readouterr().out)
        assert result["status"] == "SUCCEEDED"
        assert result["execution"]["constructor_entries"] == 1
        assert result["execution"]["query_encoding_attempts"] == result["execution"]["query_encoding_successes"] == 1

    assert calls == {"query": 2, "loader": 2, "physical": 2}
    assert len({root for root in sample_roots}) == 2
    assert all(not root.exists() for root in sample_roots)
    assert inv_before == {path.name: path.read_bytes() for path in paths.root.iterdir() if path.is_file()}

    replay_auth, replay_path, replay_query = granted[0]
    before_replay_loader = calls["loader"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(replay_path), "--authorization-sha256", replay_auth.sha256,
        "--direct-modality-identity", str(identity_path), "--query", replay_query,
    ]) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_AUTHORIZATION_REPLAY"
    assert calls["loader"] == before_replay_loader

    mismatched_auth = _authorization(
        authorization_id="mismatched-completion", query="find another item", paths=paths,
        identity=identity, startup=startup, reservation=reservation, completion=completion,
        inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime,
    )
    mismatched_path = tmp_path / "authorization-mismatch.json"
    mismatched_path.write_bytes(mismatched_auth._raw)
    completion_path.write_bytes(completion_raw + b"tampered")
    before_mismatch_loader = calls["loader"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(mismatched_path), "--authorization-sha256", mismatched_auth.sha256,
        "--direct-modality-identity", str(identity_path), "--query", "find another item",
    ]) == 1
    assert calls["loader"] == before_mismatch_loader
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_BUILD_EVIDENCE_MISMATCH"
    completion_path.write_bytes(completion_raw)

    over_limit = json.loads(granted[-1][0]._raw)
    over_limit["authorization_id"] = "over-limit-search"
    over_limit["query_attempt_id"] = "over-limit-attempt"
    over_limit["max_rss_bytes"] = startup.resource_ceilings["max_rss_bytes"] + 1
    over_raw = _canonical(over_limit)
    over_digest = hashlib.sha256(over_raw).hexdigest()
    over_path = tmp_path / "authorization-over-limit.json"
    over_path.write_bytes(over_raw)
    before_limit_loader = calls["loader"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(over_path), "--authorization-sha256", over_digest,
        "--direct-modality-identity", str(identity_path), "--query", granted[-1][2],
    ]) == 1
    assert calls["loader"] == before_limit_loader
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_LIMIT_EXCEEDS_STARTUP"

    over_wall = json.loads(granted[-1][0]._raw)
    over_wall["authorization_id"] = "over-wall-search"
    over_wall["query_attempt_id"] = "over-wall-attempt"
    over_wall["max_wall_clock_seconds"] = startup.max_wall_clock_seconds + 1
    over_wall_raw = _canonical(over_wall)
    over_wall_path = tmp_path / "authorization-over-wall.json"
    over_wall_path.write_bytes(over_wall_raw)
    before_wall_loader = calls["loader"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(over_wall_path), "--authorization-sha256", hashlib.sha256(over_wall_raw).hexdigest(),
        "--direct-modality-identity", str(identity_path), "--query", granted[-1][2],
    ]) == 1
    assert calls["loader"] == before_wall_loader
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_LIMIT_EXCEEDS_STARTUP"

    expired_value = json.loads(granted[-1][1].read_bytes())
    expired_value["authorization_id"] = "expired-query"
    expired_value["query_sha256"] = hashlib.sha256(b"expired request").hexdigest()
    expired_value["issued_at"] = "2026-12-13T09:00:00Z"
    expired_value["expires_at"] = "2026-12-13T09:01:00Z"
    expired_raw = _canonical(expired_value)
    auth_path.write_bytes(expired_raw)
    before_loader = calls["loader"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(auth_path), "--authorization-sha256", hashlib.sha256(expired_raw).hexdigest(),
        "--direct-modality-identity", str(identity_path), "--query", "expired request",
    ]) == 1
    error = json.loads(capsys.readouterr().out)
    assert error["error_code"] == "PERSONAL_LOCAL_SEARCH_AUTHORIZATION_EXPIRED"
    assert calls["loader"] == before_loader

    pre_auth = _authorization(
        authorization_id="preconstructor-over-limit", query="check before construction",
        paths=paths, identity=identity, startup=startup, reservation=reservation, completion=completion,
        inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime, max_rss_bytes=100,
    )
    pre_path = tmp_path / "preconstructor-over-limit.json"
    pre_path.write_bytes(pre_auth._raw)
    monkeypatch.setattr(cli, "_sample_personal_local_search_resources", lambda _preparation, _temp_root: SimpleNamespace(
        peak_rss_bytes=101, mps_driver_bytes=1, temp_bytes=1,
    ))
    physical_before = calls["physical"]
    query_before = calls["query"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(pre_path), "--authorization-sha256", pre_auth.sha256,
        "--direct-modality-identity", str(identity_path), "--query", "check before construction",
    ]) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_EXCEEDED"
    assert calls["physical"] == physical_before and calls["query"] == query_before

    post_auth = _authorization(
        authorization_id="postconstructor-over-limit", query="check after construction",
        paths=paths, identity=identity, startup=startup, reservation=reservation, completion=completion,
        inventory_sha256=observed.artifact_inventory_sha256, runtime=runtime, max_rss_bytes=100,
    )
    post_path = tmp_path / "postconstructor-over-limit.json"
    post_path.write_bytes(post_auth._raw)
    samples = iter((10, 101))
    monkeypatch.setattr(cli, "_sample_personal_local_search_resources", lambda _preparation, _temp_root: SimpleNamespace(
        peak_rss_bytes=next(samples), mps_driver_bytes=1, temp_bytes=1,
    ))
    physical_before = calls["physical"]
    query_before = calls["query"]
    assert cli.main([
        "personal-local-search", "--startup", str(startup_path), "--startup-sha256", startup.sha256,
        "--completion", str(completion_path), "--completion-sha256", completion.sha256,
        "--authorization", str(post_path), "--authorization-sha256", post_auth.sha256,
        "--direct-modality-identity", str(identity_path), "--query", "check after construction",
    ]) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == "PERSONAL_LOCAL_SEARCH_RESOURCE_LIMIT_EXCEEDED"
    assert calls["physical"] == physical_before + 1 and calls["query"] == query_before


def test_existing_personal_local_cli_dispatch_arguments_remain_compatible():
    from vip_fvs.cli import _parser

    common = ["--workload", "workload", "--artifact-root", "artifacts",
              "--pts-timebase-sha256", "a" * 64, "--startup", "startup",
              "--startup-sha256", "b" * 64, "--preview", "preview",
              "--preview-sha256", "c" * 64, "--direct-modality-identity", "identity"]
    assert _parser().parse_args(["personal-local-run", *common]).command == "personal-local-run"
    assert _parser().parse_args(["personal-local-query", *common]).command == "personal-local-query"


def test_cli_prepares_query_authorization_write_once(tmp_path, capsys):
    from datetime import datetime, timedelta, timezone
    from vip_fvs import cli
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization

    output = tmp_path / "search-authorization.json"
    expires = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat().replace("+00:00", "Z")
    args = [
        "personal-local-search-prepare-authorization",
        "--authorization-reference", "owner-delegation://owner/exec/persistent-query-01",
        "--authorization-id", "prepared-auth", "--query-attempt-id", "prepared-attempt",
        "--generation-id", "a" * 64, "--revision-id", "11111111-1111-4111-8111-111111111111",
        "--attempt-id", "build-attempt", "--startup-sha256", "d" * 64,
        "--reservation-sha256", "e" * 64, "--completion-sha256", "b" * 64,
        "--artifact-inventory-sha256", "c" * 64, "--runtime-identity", "video-profile-v1",
        "--model-identity", "model-v1", "--query", "a blue door", "--top-k", "2",
        "--max-wall-clock-seconds", "10", "--max-rss-bytes", "100",
        "--max-mps-driver-bytes", "100", "--max-temp-bytes", "100",
        "--expires-at", expires, "--output", str(output),
    ]
    assert cli.main(args) == 0
    first = output.read_bytes()
    result = json.loads(capsys.readouterr().out)
    record = PersonalLocalSearchAuthorization.from_canonical_bytes(
        first, expected_sha256=result["authorization_sha256"],
    )
    assert record.authorization_mode == "DELEGATED_OWNER_AUTHORIZED"
    assert record.authorization_reference == "owner-delegation://owner/exec/persistent-query-01"
    assert cli.main(args) == 1
    assert output.read_bytes() == first
    assert json.loads(capsys.readouterr().out)["status"] == "ERROR"
