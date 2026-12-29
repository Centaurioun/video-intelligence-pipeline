import hashlib
from datetime import datetime, timedelta, timezone

import pytest


def _canonical(value):
    import json

    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def _authorization(**overrides):
    from vip_fvs import personal_local_search
    from vip_fvs.personal_local_search import current_personal_local_search_implementation_sha256

    issued = personal_local_search.datetime.now(timezone.utc).replace(microsecond=0)
    expires = issued + timedelta(minutes=5)

    value = {
        "schema_id": "vip.personal-local.search-authorization.v2",
        "authorization_mode": "DELEGATED_OWNER_AUTHORIZED",
        "authorization_reference": "owner-delegation://R279-P1/search-attempt-1",
        "authorization_id": "search-1",
        "query_attempt_id": "search-attempt-1",
        "attempt_id": "attempt-1",
        "startup_sha256": "d" * 64,
        "reservation_sha256": "e" * 64,
        "generation_id": "a" * 64,
        "revision_id": "11111111-1111-4111-8111-111111111111",
        "build_evidence_sha256": "b" * 64,
        "artifact_inventory_sha256": "c" * 64,
        "runtime_identity": "video-profile-v1",
        "model_identity": "model-v1",
        "query_implementation_sha256": current_personal_local_search_implementation_sha256(),
        "query_sha256": hashlib.sha256(b"find the blue door").hexdigest(),
        "top_k": 3,
        "query_budget": 1,
        "issued_at": issued.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "max_wall_clock_seconds": 30,
        "max_rss_bytes": 536870912,
        "max_mps_driver_bytes": 536870912,
        "max_temp_bytes": 1073741824,
    }
    value.update(overrides)
    raw = _canonical(value)
    return value, raw, hashlib.sha256(raw).hexdigest()


@pytest.fixture(autouse=True)
def freeze_search_authorization_clock(monkeypatch):
    from vip_fvs import personal_local_search

    fixed_now = datetime(2030, 1, 2, 3, 4, 0, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_now if tz is not None else fixed_now.replace(tzinfo=None)

    monkeypatch.setattr(personal_local_search, "datetime", FrozenDateTime)


def test_query_authorization_requires_independent_digest_and_closed_fields():
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    assert authorization.authorization_id == "search-1"
    assert authorization.query_budget == 1
    with pytest.raises(ValueError, match="DIGEST"):
        PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256="0" * 64)

    value, _, _ = _authorization(unexpected="field")
    raw = _canonical(value)
    with pytest.raises(ValueError, match="FIELDS"):
        PersonalLocalSearchAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


def test_query_authorization_preparation_returns_independently_pinned_stable_record():
    from datetime import datetime, timedelta, timezone
    from vip_fvs import personal_local_search
    from vip_fvs.personal_local_search import prepare_personal_local_search_authorization

    authorization = prepare_personal_local_search_authorization(
        authorization_mode="DELEGATED_OWNER_AUTHORIZED",
        authorization_reference="owner-delegation://R279-P1/prepared-attempt",
        authorization_id="prepared-query", query_attempt_id="prepared-attempt",
        generation_id="a" * 64, revision_id="11111111-1111-4111-8111-111111111111",
        attempt_id="build-attempt", startup_sha256="d" * 64, reservation_sha256="e" * 64,
        build_evidence_sha256="b" * 64, artifact_inventory_sha256="c" * 64,
        runtime_identity="video-profile-v1", model_identity="model-v1", query="a blue door",
        top_k=2, max_wall_clock_seconds=10, max_rss_bytes=100, max_mps_driver_bytes=100,
        max_temp_bytes=100,
        expires_at=(personal_local_search.datetime.now(timezone.utc) + timedelta(minutes=5))
        .isoformat().replace("+00:00", "Z"),
    )
    assert authorization.authorization_reference.endswith("prepared-attempt")
    assert authorization.query_sha256 == hashlib.sha256(b"a blue door").hexdigest()
    assert authorization.query_budget == 1
    assert len(authorization.sha256) == 64


@pytest.mark.parametrize("changes,reason", [
    ({"query_budget": 2}, "BUDGET"),
    ({"top_k": 0}, "TOP_K"),
    ({"query_sha256": "not-a-digest"}, "QUERY_DIGEST"),
    ({"expires_at": "2026-12-13T09:59:00Z"}, "EXPIRY"),
    ({"authorization_mode": "INTERACTIVE_OWNER_CONFIRMED"}, "AUTHORIZATION_MODE"),
    ({"authorization_reference": " "}, "AUTHORIZATION_REFERENCE"),
    ({"authorization_reference": ""}, "AUTHORIZATION_REFERENCE"),
    ({"query_attempt_id": "../escape"}, "QUERY_ATTEMPT_ID"),
    ({"max_rss_bytes": 0}, "RESOURCE_LIMIT"),
])
def test_query_authorization_rejects_unbounded_or_invalid_claims(changes, reason):
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization

    _, raw, _ = _authorization(**changes)
    with pytest.raises(ValueError, match=reason):
        PersonalLocalSearchAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        )


def test_two_attempt_specific_delegated_references_are_valid_without_app_source_changes():
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization

    grants = []
    for attempt, reference in (
        ("attempt-owner-a", "owner-delegation://R279-P1/query/owner-a"),
        ("attempt-owner-b", "owner-delegation://R279-P1/query/owner-b"),
    ):
        value, _, _ = _authorization(query_attempt_id=attempt, authorization_reference=reference)
        raw = _canonical(value)
        grants.append(PersonalLocalSearchAuthorization.from_canonical_bytes(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
        ))
    assert grants[0].authorization_reference != grants[1].authorization_reference
    assert grants[0].query_attempt_id != grants[1].query_attempt_id


def test_query_authorization_is_not_a_personal_local_build_consent():
    from vip_fvs.personal_local_search import PersonalLocalSearchAuthorization
    from vip_fvs.personal_local_video import PersonalLocalConsentRecord

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    assert type(authorization) is not PersonalLocalConsentRecord
    with pytest.raises(ValueError):
        PersonalLocalConsentRecord.from_canonical_bytes(raw, expected_sha256=digest)


def test_query_authorization_consumption_is_one_shot_and_outside_generation(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchDenied, PersonalLocalSearchAuthorization, consume_search_authorization,
    )

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    generation_root = tmp_path / "video_generations" / authorization.generation_id / authorization.revision_id
    generation_root.mkdir(parents=True)
    first = consume_search_authorization(tmp_path, authorization)
    assert first.path.parent == tmp_path / "personal-local-search-attempts"
    assert not any(generation_root.iterdir())
    with pytest.raises(PersonalLocalSearchDenied, match="REPLAY"):
        consume_search_authorization(tmp_path, authorization)


def test_query_evidence_reports_query_accounting_separate_from_build():
    from vip_fvs.personal_local_search import PersonalLocalSearchExecutionEvidence

    evidence = PersonalLocalSearchExecutionEvidence(
        constructor_entries=0, query_encoding_attempts=1, query_encoding_successes=1,
    )
    assert evidence.constructor_entries == 0
    assert evidence.query_encoding_attempts == evidence.query_encoding_successes == 1


def test_search_constructor_gate_is_distinct_from_build_construction_gate(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchConstructionGate,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )
    from vip_fvs.personal_local_video import PersonalLocalConstructionGate

    assert PersonalLocalSearchConstructionGate is not PersonalLocalConstructionGate
    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    consumed = consume_search_authorization(tmp_path, authorization)
    gate = _create_personal_local_search_construction_gate(authorization, consumed)
    gate.validate_loader_request(
        direct_modality_identity=type("Identity", (), {"model_identity": authorization.model_identity})(),
        expected_profile_fingerprints=("point", authorization.runtime_identity),
    )
    with pytest.raises(ValueError, match="BINDING_MISMATCH"):
        gate.validate_loader_request(
            direct_modality_identity=type("Identity", (), {"model_identity": "other"})(),
            expected_profile_fingerprints=("point", "other-runtime"),
        )
    gate.claim_constructor()
    with pytest.raises(ValueError, match="ALREADY_CLAIMED"):
        gate.claim_constructor()


def test_query_authorization_binds_current_query_implementation_and_changed_scope(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
        current_personal_local_search_implementation_sha256,
    )

    value, _, _ = _authorization(query_implementation_sha256="0" * 64)
    raw = _canonical(value)
    grant = PersonalLocalSearchAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    consumed = consume_search_authorization(tmp_path, grant)
    gate = _create_personal_local_search_construction_gate(grant, consumed)
    with pytest.raises(PersonalLocalSearchDenied, match="IMPLEMENTATION_MISMATCH"):
        gate.validate_loader_request(
            direct_modality_identity=type("Identity", (), {"model_identity": grant.model_identity})(),
            expected_profile_fingerprints=("point", grant.runtime_identity),
        )
    assert len(current_personal_local_search_implementation_sha256()) == 64

    changed, _, _ = _authorization(query_implementation_sha256=current_personal_local_search_implementation_sha256(),
                                   generation_id="9" * 64)
    changed_raw = _canonical(changed)
    changed_grant = PersonalLocalSearchAuthorization.from_canonical_bytes(
        changed_raw, expected_sha256=hashlib.sha256(changed_raw).hexdigest(),
    )
    with pytest.raises(TypeError, match="NOT_ISSUED"):
        _create_personal_local_search_construction_gate(changed_grant, consumed)


def test_query_execution_gate_checks_constructor_boundaries_and_limits(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )

    _, raw, digest = _authorization(max_rss_bytes=100)
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    samples = iter((900,))
    gate.configure_execution_budget(
        started_monotonic=0.0, clock=lambda: 0.0,
        resource_sampler=lambda: type("Sample", (), {
            "peak_rss_bytes": next(samples), "mps_driver_bytes": 1, "temp_bytes": 1,
        })(),
    )
    with pytest.raises(PersonalLocalSearchDenied, match="RESOURCE_LIMIT_EXCEEDED"):
        gate.claim_constructor()
    assert not gate._claimed


def test_query_execution_gate_refuses_post_constructor_limit_before_query(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )

    _, raw, digest = _authorization(max_rss_bytes=100)
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    samples = iter((1, 900))
    gate.configure_execution_budget(
        started_monotonic=0.0, clock=lambda: 0.0,
        resource_sampler=lambda: type("Sample", (), {
            "peak_rss_bytes": next(samples), "mps_driver_bytes": 1, "temp_bytes": 1,
        })(),
    )
    gate.claim_constructor()
    with pytest.raises(PersonalLocalSearchDenied, match="RESOURCE_LIMIT_EXCEEDED"):
        gate.constructor_completed()


def test_query_execution_gate_refuses_after_query_before_success(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )

    _, raw, digest = _authorization(max_rss_bytes=100)
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    samples = iter((1, 1, 1, 900))
    gate.configure_execution_budget(
        started_monotonic=0.0, clock=lambda: 0.0,
        resource_sampler=lambda: type("Sample", (), {
            "peak_rss_bytes": next(samples), "mps_driver_bytes": 1, "temp_bytes": 1,
        })(),
    )
    gate.claim_constructor()
    gate.constructor_completed()
    gate.check_boundary("before_query_encoding")
    with pytest.raises(PersonalLocalSearchDenied, match="RESOURCE_LIMIT_EXCEEDED"):
        gate.check_boundary("after_query_encoding")


def test_query_resource_report_marks_unavailable_metrics_not_observed(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, _create_personal_local_search_construction_gate,
        consume_search_authorization,
    )

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    gate.configure_execution_budget(
        started_monotonic=0.0, clock=lambda: 0.0,
        resource_sampler=lambda: type("Sample", (), {
            "peak_rss_bytes": 20, "mps_driver_bytes": None, "temp_bytes": 30,
        })(),
    )
    gate.check_boundary("preconstruction")
    report = gate.resource_report()
    assert report["classification"] == "PARTIAL"
    assert report["rss_bytes_status"] == report["temp_bytes_status"] == "SAMPLED"
    assert report["mps_driver_bytes_status"] == "NOT_OBSERVED"
    assert report["semantics"]["continuous_constructor_interruption"] == "NOT_OBSERVED"


def test_query_sampler_is_given_query_owned_temp_scope_not_retained_generation(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from vip_fvs import cli, eg2_model_loader

    retained_root = tmp_path / "attempt" / "video_generations" / "generation" / "revision"
    retained_root.mkdir(parents=True)
    (retained_root / "index.sqlite").write_bytes(b"retained index")
    query_temp = tmp_path / "query-owned-temp"
    query_temp.mkdir()
    observed = []
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources",
                        lambda started, root: observed.append((started, root)) or "sample")
    result = cli._sample_personal_local_search_resources(
        SimpleNamespace(started_monotonic=1.0), query_temp,
    )
    assert result == "sample"
    assert observed == [(1.0, query_temp)]
    assert retained_root not in query_temp.parents


def test_query_deadline_is_checked_before_constructor(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    gate.configure_execution_budget(
        started_monotonic=0.0, clock=lambda: authorization.max_wall_clock_seconds + 1,
        resource_sampler=None,
    )
    with pytest.raises(PersonalLocalSearchDenied, match="DEADLINE_EXCEEDED"):
        gate.claim_constructor()
    assert not gate._claimed


def test_query_constructor_rechecks_consumed_scope_immediately_before_entry(tmp_path):
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, PersonalLocalSearchDenied,
        _create_personal_local_search_construction_gate, consume_search_authorization,
    )

    _, raw, digest = _authorization()
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(raw, expected_sha256=digest)
    consumed = consume_search_authorization(tmp_path, authorization)
    gate = _create_personal_local_search_construction_gate(authorization, consumed)
    gate.validate_loader_request(
        direct_modality_identity=type("Identity", (), {"model_identity": authorization.model_identity})(),
        expected_profile_fingerprints=("point", authorization.runtime_identity),
    )
    consumed.path.write_bytes(b"changed scope")
    with pytest.raises(PersonalLocalSearchDenied, match="MARKER_INVALID"):
        gate.claim_constructor()
    assert not gate._claimed


def test_controlled_loader_rejects_incompatible_query_gate_combinations_and_has_valid_control(monkeypatch, tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs import eg2_model_loader
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, _create_personal_local_search_construction_gate,
        consume_search_authorization, current_personal_local_search_implementation_sha256,
    )

    from dataclasses import replace
    from test_eg2_model_loader_ordinary_v2_build import _populate_synthetic_eg2_artifacts

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    weights_sha, processor_sha, inventory_sha, tokenizer_sha = _populate_synthetic_eg2_artifacts(
        model_root, monkeypatch,
    )
    identity = replace(
        identity,
        weights_sha256=weights_sha,
        processor_digest=processor_sha,
        model_inventory_sha256=inventory_sha,
        tokenizer_inventory_sha256=tokenizer_sha,
    )
    profiles = eg2_model_loader._build_direct_modality_eg2_profiles(identity)
    value, _, _ = _authorization(
        query_implementation_sha256=current_personal_local_search_implementation_sha256(),
        runtime_identity=profiles[1].profile_fingerprint, model_identity="google/embeddinggemma-2",
    )
    raw = _canonical(value)
    authorization = PersonalLocalSearchAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    gate = _create_personal_local_search_construction_gate(
        authorization, consume_search_authorization(tmp_path, authorization),
    )
    physical_entries = []

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            physical_entries.append("constructor")
            raise RuntimeError("physical-entry-observed")

    request = {
        "model_root": model_root, "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256, "processor_digest": identity.processor_digest,
        "artifact_inventory_sha256": identity.model_inventory_sha256,
        "representation_version": "direct-modality-v2", "direct_modality_identity": identity,
        "expected_profile_fingerprints": tuple(profile.profile_fingerprint for profile in profiles),
        "personal_local_search_gate": gate, "processor_observations_out": [],
        "model_entry_observations_out": [], "_sentence_transformer_cls": Constructor,
        "_torch_module": Torch(), "_offline_override_for_test": True,
    }
    for forbidden in ("personal_local_gate", "precall_binding"):
        bad_request = {**request, forbidden: object()}
        with pytest.raises(ValueError, match="COMBINATION_REFUSED"):
            eg2_model_loader.load_controlled_local_eg2_runtime(**bad_request)
        assert physical_entries == []

    with pytest.raises(ValueError, match="REQUIRES_DIRECT_MODALITY_V2"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **{**request, "representation_version": "p13-v1", "direct_modality_identity": None,
               "expected_profile_fingerprints": None},
        )
    assert physical_entries == []

    with pytest.raises(RuntimeError, match="physical-entry-observed"):
        eg2_model_loader.load_controlled_local_eg2_runtime(**request)
    assert physical_entries == ["constructor"]


def _completed_receipt(contracts, preview, consent, reservation, observed):
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt

    return contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-search",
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


def test_persistent_reopen_requires_successful_historical_attempt_terminal(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, read_persistent_personal_local_video_snapshot,
    )
    import test_personal_local_video as contracts
    from test_ordinary_v2_output_evidence import _personal_local_attempt

    paths, identity, _, startup, preview, consent, reservation, observed, _, _, _, _ = (
        _personal_local_attempt(monkeypatch, tmp_path, "persistent-search-reserved")
    )
    completion = _completed_receipt(contracts, preview, consent, reservation, observed)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="ATTEMPT_NOT_SUCCEEDED"):
        read_persistent_personal_local_video_snapshot(
            paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
            completion_raw=completion.to_canonical_bytes(), expected_completion_sha256=completion.sha256,
            expected_artifact_inventory_sha256=observed.artifact_inventory_sha256,
            startup_raw=startup.to_canonical_bytes(), expected_startup_sha256=startup.sha256,
            attempt_id=reservation.attempt_id, expected_reservation_sha256=reservation.sha256,
        )


def test_persistent_reopen_rejects_symlinked_revision_root(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, read_persistent_personal_local_video_snapshot,
    )
    import test_personal_local_video as contracts
    from test_ordinary_v2_output_evidence import _personal_local_attempt

    paths, identity, _, startup, preview, consent, reservation, observed, _, _, _, _ = (
        _personal_local_attempt(monkeypatch, tmp_path, "persistent-search-symlink")
    )
    completion = _completed_receipt(contracts, preview, consent, reservation, observed)
    parked = paths.root.with_name(paths.root.name + "-parked")
    paths.root.rename(parked)
    paths.root.symlink_to(parked, target_is_directory=True)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="PATH"):
        read_persistent_personal_local_video_snapshot(
            paths, generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
            completion_raw=completion.to_canonical_bytes(), expected_completion_sha256=completion.sha256,
            expected_artifact_inventory_sha256=observed.artifact_inventory_sha256,
            startup_raw=startup.to_canonical_bytes(), expected_startup_sha256=startup.sha256,
            attempt_id=reservation.attempt_id, expected_reservation_sha256=reservation.sha256,
        )


def test_persistent_search_requires_retained_unexpired_vectors():
    from datetime import datetime, timedelta, timezone
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied, _require_persistent_search_retention,
    )

    now = datetime.now(timezone.utc)
    policy = {
        "retain_source_media": True, "retain_prepared_inputs": False,
        "retain_vectors": True, "retain_debug_artifacts": False, "expires_after_days": 30,
    }
    _require_persistent_search_retention(policy, (now - timedelta(days=2)).isoformat(), now_utc=now)
    exact_expiry_start = now - timedelta(days=30)
    _require_persistent_search_retention(
        policy, exact_expiry_start.isoformat(), now_utc=now - timedelta(microseconds=1),
    )
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="RETENTION_EXPIRED"):
        _require_persistent_search_retention(policy, exact_expiry_start.isoformat(), now_utc=now)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="RETENTION_EXPIRED"):
        _require_persistent_search_retention(
            {**policy, "expires_after_days": 1}, (now - timedelta(days=2)).isoformat(), now_utc=now,
        )
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="VECTOR_RETENTION_DISALLOWED"):
        _require_persistent_search_retention(
            {**policy, "retain_vectors": False}, (now - timedelta(hours=1)).isoformat(), now_utc=now,
        )
