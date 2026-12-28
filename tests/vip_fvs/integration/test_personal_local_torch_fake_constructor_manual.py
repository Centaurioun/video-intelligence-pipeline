"""Dedicated manual-qualification suite for torch fake-constructor tests.

Isolates the 11 synthetic tests that depend on ``_fixed_fake_runtime_inputs``
(``tests/vip_fvs/unit/test_eg2_candidate_identity.py``), which imports ``torch``
to construct ``torch.Tensor`` dummy video frames for real-Tensor validation in
``run_test_only_operational_fake_constructor``.

Run locally in a `.venv` with `torch` installed; excluded from hosted Linux CI
under `requirements/ci-synthetic.lock`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
_UNIT_DIR = _REPO_ROOT / "tests" / "vip_fvs" / "unit"
for _path in (_REPO_ROOT, _UNIT_DIR):
    _text = str(_path)
    if _text not in sys.path:
        sys.path.insert(0, _text)

from gate0.canonical_json import canonical_bytes
from test_ordinary_v2_output_evidence import _personal_local_attempt
from test_personal_local_library_session import _authorization
from vip_fvs.personal_local_search_transport import (
    open_personal_local_library_search_from_transport_args,
)


def _bounds():
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    return PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=1_000_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=10,
        max_result_candidates=10, max_vector_bytes=20_000,
    )


def _snapshot_bounds():
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    return PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )


def _read_json_result(result):
    return json.loads(result.content[0].text)


def _make_member(monkeypatch, tmp_path, *, attempt_id, occurrence_id, profile, vector,
                 window_timing=None, original_fixture=None):
    from persistent_local_index.video_persistence import VideoBuildSpec
    from vip_fvs.personal_local_library_artifacts import verify_library_member

    original = original_fixture or VideoBuildSpec.synthetic_fixture
    source_revision = "source-revision-" + occurrence_id
    authorization_ref = "authorization-" + occurrence_id

    def fixture(cls, *, window_start_pts=0):
        spec = original(window_start_pts=window_start_pts)
        space = dict(spec.space)
        space.update({
            "model_identity": profile.model_identity,
            "processor_identity": profile.processor_identity,
            "encoder_contract_id": profile.encoder_contract_id,
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": profile.dimension,
            "dtype": profile.dtype,
            "normalization_tolerance": profile.normalization_tolerance,
        })
        policy = dict(spec.policy)
        policy.update({
            "window_construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
            "preprocessing_id": profile.preprocessing_id,
            "stream_selection_policy_id": profile.stream_selection_policy_id,
            "source_time_policy_id": profile.source_time_policy_id,
        })
        inventory = dict(spec.declared_inventory[0])
        inventory.update({"occurrence_id": occurrence_id, "source_revision_id": source_revision,
                          "authorization_ref": authorization_ref})
        coverage = dict(spec.expected_coverage[0])
        coverage.update({
            "construction_id": profile.window_construction_id,
            "sampling_policy_id": profile.sampling_policy_id,
            "sampling_policy_version": profile.sampling_policy_version,
        })
        if window_timing is not None:
            coverage.update(window_timing)
        from vip_fvs.eg2_runtime import (
            OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint,
        )
        window = OrderedVideoWindow(
            coverage["source_sha256"], coverage["stream_index"], coverage["start_pts"],
            coverage["end_pts_exclusive"], coverage["timebase_num"], coverage["timebase_den"],
            coverage["construction_id"], coverage["sampling_policy_id"],
            coverage["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", coverage["start_pts"], "b" * 64, None),),
        )
        coverage["window_fingerprint"] = ordered_video_window_fingerprint(window)
        binding = dict(coverage["occurrence_bindings"][0])
        binding.update({"occurrence_id": occurrence_id, "source_revision_id": source_revision,
                        "authorization_ref": authorization_ref})
        from persistent_local_index.video_persistence import temporal_binding_sha256
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=coverage["window_fingerprint"], occurrence_id=occurrence_id,
            source_revision_id=source_revision, source_sha256=coverage["source_sha256"],
            authorization_ref=authorization_ref, stream_index=coverage["stream_index"],
            start_pts=coverage["start_pts"], end_pts_exclusive=coverage["end_pts_exclusive"],
            timebase_num=coverage["timebase_num"], timebase_den=coverage["timebase_den"],
        )
        coverage["occurrence_bindings"] = (binding,)
        return replace(spec, space=space, policy=policy, runtime_identity=profile.profile_fingerprint,
                       declared_inventory=(inventory,), expected_coverage=(coverage,))

    monkeypatch.setattr(VideoBuildSpec, "synthetic_fixture", classmethod(fixture))

    # Build a canonical prepared-workload record from the exact synthetic spec
    # consumed by this member fixture, then bind the startup to its digest.
    spec = fixture(VideoBuildSpec)
    inventory = json.loads(canonical_bytes(spec.declared_inventory))
    coverage = json.loads(canonical_bytes((
        {**dict(spec.expected_coverage[0]), "expected_ordinal": 0},
    )))
    frames = [{
        "frame_id": "frame-0", "pts": coverage[0]["start_pts"],
        "decoded_input_sha256": "b" * 64, "artifact_locator": "frames/frame-0.png",
        "artifact_sha256": "b" * 64, "media_type": "image/png", "width": 1,
        "height": 1, "byte_length": 4,
    }]
    manifest = {
        "schema_id": "vip07.ordinary-v2-prepared-workload.v1",
        "source_identity": {
            "source_id": occurrence_id, "source_revision_id": source_revision,
            "source_sha256": inventory[0]["source_sha256"],
        },
        "declared_inventory": inventory,
        "video_build_spec": {
            "space": json.loads(canonical_bytes(spec.space)),
            "policy": json.loads(canonical_bytes(spec.policy)),
            "runtime_identity": spec.runtime_identity,
            "declared_inventory": inventory, "expected_coverage": coverage,
            "revision_id": spec.revision_id, "qualification_mode": spec.qualification_mode,
            "video_storage_schema_version": spec.video_storage_schema_version,
            "processor_receipt_schema_id": spec.processor_receipt_schema_id,
            "seal_receipt_schema_id": spec.seal_receipt_schema_id,
            "admission_receipt_schema_id": spec.admission_receipt_schema_id,
        },
        "occurrence_bindings": [binding for row in coverage
                                for binding in row["occurrence_bindings"]],
        "windows": [{
            "window": {key: row[key] for key in (
                "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
                "timebase_num", "timebase_den", "construction_id", "sampling_policy_id",
                "sampling_policy_version",
            )},
            "window_fingerprint": row["window_fingerprint"], "frames": frames,
        } for row in coverage],
    }
    import test_personal_local_video as contracts
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )
    workload_raw = canonical_bytes(manifest)
    workload_digest = hashlib.sha256(workload_raw).hexdigest()
    load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=workload_digest,
        expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(manifest),
    )
    base_preview_payload = contracts._preview_payload()
    monkeypatch.setattr(contracts, "_preview_payload", lambda: {
        **base_preview_payload, "workload_manifest_sha256": workload_digest,
    })

    class VideoDouble:
        def encode_video_windows(self, _windows):
            return SimpleNamespace(vectors=(vector,))

    (_paths, identity, windows, startup, preview, consent, reservation,
     observed, attempt_root, contracts, _gate, _accounting) = _personal_local_attempt(
        monkeypatch, tmp_path, attempt_id, runtime=VideoDouble(), profile=profile,
    )
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt, _attempt_directory
    completion = contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-" + attempt_id,
        "consent_sha256": consent.sha256, "attempt_id": attempt_id,
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": len(windows) + 1, "temporal_binding_sha256": preview.temporal_binding_sha256,
        "execution_accounting": {
            "physical_constructor_entries": 1, "build_encoding_attempts": 1,
            "build_encoding_successes": 1, "query_encoding_attempts": 1,
            "query_encoding_successes": 1, "persisted_window_count": len(windows),
            "elapsed_wall_clock_ms": 1000,
        },
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    completion_raw = completion.to_canonical_bytes()
    attempt_root = _attempt_directory(startup, attempt_id)
    (attempt_root / "completion.json").write_bytes(completion_raw)
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt_id,
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": "2026-12-12T12:02:00Z",
        "completion_sha256": hashlib.sha256(completion_raw).hexdigest(),
    }
    (attempt_root / "terminal.json").write_bytes(canonical_bytes(terminal))
    startup_raw = startup.to_canonical_bytes()
    member, compatibility = verify_library_member(
        state_root=tmp_path / "output", generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id, startup_raw=startup_raw,
        expected_startup_sha256=startup.sha256, completion_raw=completion_raw,
        expected_completion_sha256=hashlib.sha256(completion_raw).hexdigest(),
        attempt_id=attempt_id, expected_reservation_sha256=reservation.sha256,
        preparation_bounds=_bounds(),
    )
    return member, compatibility, startup, completion_raw, terminal


def test_fixed_runtime_harness_uses_one_nonqualifying_fake_constructor(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_eg2_candidate_identity import (
        _fixed_fake_runtime_inputs,
        _reserve_attempt,
        _run_fixed_fake_runtime,
        _signed_operational_fixture,
        _verified_build_for_video_identity,
    )
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.video_retrieval import rank_provisional_real_eg2_video_windows
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation, append_video_window, begin_video_finalization,
        open_video_revision, read_provisional_real_eg2_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization, video_revision_paths,
    )

    record, model_root, identity, profiles, ordered_window, video_identity = _fixed_fake_runtime_inputs(tmp_path)
    record["operational_execution"]["source_workload"]["evidence_namespace"] = str(tmp_path / "r234-evidence")
    record, _payload, _envelope, _digest, _trust, _current, proof = _signed_operational_fixture(record=record)
    reservation_dir = _reserve_attempt(record, tmp_path)
    result = _run_fixed_fake_runtime(record, proof, reservation_dir, model_root, identity, profiles, ordered_window)
    assert result.constructor_calls == 1
    assert result.qualifying is False
    assert result.provenance == "TEST_ONLY_FAKE_CONSTRUCTOR"
    assert result.shared_loader_pair is True
    assert result.point_runtime is not result.video_runtime
    assert result.point_runtime.is_test_double is True
    assert result.video_runtime.is_test_double is True
    assert result.video_batch is not None
    assert result.video_batch.vectors.shape == (1, profiles[1].dimension)
    assert len(result.processor_observations) == 1
    video_entries = [row for row in result.model_entry_observations if "video_correspondence" in row]
    assert len(video_entries) == 1
    assert video_entries[0]["video_correspondence"]["matched"] is True

    point_spec, video_spec, video_identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=ordered_window,
        video_revision_id="00000000-0000-4000-8000-000000000002",
    )
    video_paths = video_revision_paths(
        tmp_path / "synthetic-video-index", video_identity.video_generation_id,
        video_identity.video_revision_id,
    )
    occurrence_bindings = video_spec.expected_coverage[0]["occurrence_bindings"]
    with open_video_revision(video_paths, video_identity, create=True) as store:
        append_video_window(
            store, ordered_window, result.video_batch.receipts[0], occurrence_bindings,
            result.video_batch.vectors[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(video_paths, video_identity)
    admission, admission_digest = record_provisional_real_eg2_qualification(
        video_paths, seal, trusted_authorization_ref="r240-test-only-nonqualifying",
    )
    trust = AdmissionTrustExpectation(
        video_identity.video_generation_id, video_identity.video_revision_id, admission_digest,
        provisional_qualification=True, expected_qualification_mode="REAL_EG2",
    )
    ranked = rank_provisional_real_eg2_video_windows(
        video_paths, video_identity.video_generation_id, video_identity.video_revision_id,
        trust, result.video_runtime, "synthetic query", top_k=1,
        allow_test_double_for_model_free_harness=True,
    )
    assert admission["decision"] == "PROVISIONAL_QUALIFICATION"
    assert ranked.hits[0].start_pts == 90
    assert ranked.hits[0].timebase_num == 1 and ranked.hits[0].timebase_den == 30
    persisted = read_provisional_real_eg2_video_revision(video_paths, trust)
    assert persisted.generation_id == video_identity.video_generation_id
    assert persisted.revision_id == video_identity.video_revision_id
    assert len(persisted.records) == 1
    assert len(persisted.vectors) == 1
    assert persisted.vectors[0] == result.video_batch.vectors[0].astype("<f4").tobytes()
    from persistent_local_index.video_persistence import _reconcile_pilot_build_to_authenticated_snapshot
    build_authority, build_payload, sign_build = _verified_build_for_video_identity(video_identity)
    reconciled = _reconcile_pilot_build_to_authenticated_snapshot(build_authority, persisted)
    assert reconciled["build_authority_sha256"] == build_authority.digest
    independent_index = hashlib.sha256(canonical_bytes({
        "runtime_identity": persisted.runtime_identity,
        "space": dict(persisted.space), "policy": dict(persisted.policy),
    })).hexdigest()
    independent_coverage = hashlib.sha256(canonical_bytes({
        "declared_inventory": [dict(row) for row in persisted.declared_inventory],
        "expected_coverage": [dict(row) for row in persisted.expected_coverage],
    })).hexdigest()
    expected_output = hashlib.sha256(
        b"VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1\x00" + canonical_bytes({
            "observed_index_representation_sha256": independent_index,
            "observed_inventory_coverage_sha256": independent_coverage,
            "generation_id": persisted.seal["generation_id"],
            "revision_id": persisted.seal["revision_id"],
            "immutable_manifest_sha256": persisted.seal["immutable_manifest_sha256"],
            "logical_records_sha256": persisted.seal["logical_records_sha256"],
            "artifact_inventory": {key: persisted.artifact_commitments[key]
                                   for key in ("manifest", "database", "vectors", "seal")},
        })
    ).hexdigest()
    assert reconciled["observed_inventory_coverage_sha256"] == independent_coverage
    assert reconciled["execution_output_evidence_sha256"] == expected_output

    # Contradictory authorized commitments and observed persisted identities fail independently.
    changed_profile = dict(build_payload)
    changed_profile["representation"] = dict(build_payload["representation"], profile_fingerprint="0" * 64)
    bad_envelope, bad_trust = sign_build(changed_profile)
    from vip_fvs.pilot_authority import verify_pilot_build_authority
    bad_build = verify_pilot_build_authority(
        bad_envelope, expected_digest=hashlib.sha256(canonical_bytes(changed_profile)).hexdigest(),
        trust_snapshot=bad_trust, now="2026-12-10T12:00:00Z", expected_payload=changed_profile,
    )
    with pytest.raises(ValueError, match="PILOT_BUILD_REPRESENTATION_MISMATCH"):
        _reconcile_pilot_build_to_authenticated_snapshot(bad_build, persisted)
    with pytest.raises(ValueError, match="PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED"):
        _reconcile_pilot_build_to_authenticated_snapshot(build_authority, replace(persisted, runtime_identity="0" * 64))
    for section, key, value, reason in (
        ("planned_index", "identity", dict(build_payload["planned_index"]["identity"], revision_id="changed-revision"),
         "PILOT_BUILD_INDEX_IDENTITY_MISMATCH"),
        ("corpus", "assets", [{**build_payload["corpus"]["assets"][0], "authorization_ref": "changed-auth"}],
         "PILOT_BUILD_SOURCE_SCOPE_MISMATCH"),
        ("sampling", "sampling_policy_id", "changed-sampling", "PILOT_BUILD_SAMPLING_POLICY_MISMATCH"),
        ("planned_index", "window_fingerprints", ["0" * 64], "PILOT_BUILD_WINDOW_COVERAGE_MISMATCH"),
    ):
        changed = dict(build_payload)
        changed[section] = dict(build_payload[section])
        changed[section][key] = value
        envelope, trust_snapshot = sign_build(changed)
        authority = verify_pilot_build_authority(
            envelope, expected_digest=hashlib.sha256(canonical_bytes(changed)).hexdigest(),
            trust_snapshot=trust_snapshot, now="2026-12-10T12:00:00Z", expected_payload=changed,
        )
        with pytest.raises(ValueError, match=reason):
            _reconcile_pilot_build_to_authenticated_snapshot(authority, persisted)
    for observed_change in (
        {"generation": {**dict(persisted.generation), "video_policy_id": "0" * 64}},
        {"declared_inventory": (dict(persisted.declared_inventory[0], authorization_ref="changed-auth"),)},
        {"policy": {**dict(persisted.policy), "sampling_policy_id": "changed-sampling"}},
        {"expected_coverage": (dict(persisted.expected_coverage[0], window_fingerprint="0" * 64),)},
        {"artifact_commitments": {**dict(persisted.artifact_commitments), "vectors": "0" * 64}},
    ):
        with pytest.raises(ValueError, match="PILOT_BUILD_SNAPSHOT_NOT_AUTHENTICATED"):
            _reconcile_pilot_build_to_authenticated_snapshot(build_authority, replace(persisted, **observed_change))


def test_controlled_loader_rejects_incompatible_query_gate_combinations_and_has_valid_control(monkeypatch, tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_search import _authorization as _search_authorization, _canonical
    from vip_fvs import eg2_model_loader, personal_local_search
    from vip_fvs.personal_local_search import (
        PersonalLocalSearchAuthorization, _create_personal_local_search_construction_gate,
        consume_search_authorization, current_personal_local_search_implementation_sha256,
    )

    fixed_now = datetime(2030, 1, 2, 3, 4, 0, tzinfo=timezone.utc)

    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_now if tz is not None else fixed_now.replace(tzinfo=None)

    monkeypatch.setattr(personal_local_search, "datetime", FrozenDateTime)

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    value, _, _ = _search_authorization(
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


def test_opener_preserves_default_loader_and_sampler_without_fake_embedder(monkeypatch, tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime

    _, model_root, identity, _, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes(identity.canonical_record())
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    auth_value = _authorization(
        _root=state_root,
        _direct_path=identity_path,
        runtime_identity=identity.runtime_identity,
    )
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "auth.json"
    auth_path.write_bytes(auth_raw)

    session = SimpleNamespace(close=lambda: None)
    monkeypatch.setattr(
        "vip_fvs.personal_local_library_session.open_existing_authorized_library_session",
        lambda **_kwargs: session,
    )
    args = SimpleNamespace(
        personal_local_library_search_authorization_record=str(auth_path),
        expected_personal_local_library_search_authorization_sha256=auth_sha,
        personal_local_library_model_root=str(model_root),
        personal_local_library_model_revision=identity.model_revision,
        personal_local_library_weights_sha256=identity.weights_sha256,
        personal_local_library_processor_digest=identity.processor_digest,
        fake_embedder=False,
    )
    opened_session, executor = open_personal_local_library_search_from_transport_args(args)
    assert opened_session is session
    assert executor._runtime_loader is load_controlled_local_eg2_runtime
    assert executor._resource_sampler is None


def test_opener_with_fake_embedder_binds_synthetic_loader_and_process_sampler(monkeypatch, tmp_path):
    import sys
    import numpy as np
    from gate0.canonical_json import canonical_bytes
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.personal_local_library_search import (
        _sample_process_resources,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes(identity.canonical_record())
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    auth_value = _authorization(
        _root=state_root,
        _direct_path=identity_path,
        runtime_identity=identity.runtime_identity,
        query_implementation_sha256=current_personal_local_library_search_implementation_sha256(),
        library_implementation_sha256=current_personal_local_library_implementation_sha256(),
    )
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "auth.json"
    auth_path.write_bytes(auth_raw)
    preview = {name: auth_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview,
        stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    args = SimpleNamespace(
        personal_local_library_search_authorization_record=str(auth_path),
        expected_personal_local_library_search_authorization_sha256=auth_sha,
        personal_local_library_model_root=str(model_root),
        personal_local_library_model_revision=identity.model_revision,
        personal_local_library_weights_sha256=identity.weights_sha256,
        personal_local_library_processor_digest=identity.processor_digest,
        fake_embedder=True,
    )
    opened_session, executor = open_personal_local_library_search_from_transport_args(args)
    try:
        assert executor._resource_sampler is _sample_process_resources
        assert executor._runtime_loader is not None

        # Verify loader works without torch/sentence_transformers in sys.modules.
        monkeypatch.setitem(sys.modules, "torch", None)
        monkeypatch.setitem(sys.modules, "sentence_transformers", None)
        captured_runtimes = []

        class ProbeExecutor:
            def execute(self, active_lease):
                request = executor._controlled_library_loader_request(active_lease.construction_gate)
                point_rt, video_rt = executor._runtime_loader(**request)
                assert point_rt is None
                assert video_rt.profile == profiles[1]
                vecs1 = video_rt.embed_texts(("find leap", "second query"))
                vecs2 = video_rt.embed_texts(("find leap", "second query"))
                assert vecs1.shape == (2, profiles[1].dimension)
                assert vecs1.dtype == np.float32
                assert np.allclose(vecs1, vecs2)
                norms = np.linalg.norm(vecs1.astype(np.float64), axis=1)
                assert np.allclose(norms, 1.0, atol=1e-6)
                captured_runtimes.append(video_rt)
                active_lease.record_outcome(
                    "COMPLETED", constructor_entries=1,
                    query_encoding_attempts=1, query_encoding_successes=1,
                )
                return "ok"

        assert opened_session.execute_authorized_query("find leap", top_k=1, executor=ProbeExecutor()) == "ok"
        assert len(captured_runtimes) == 1
    finally:
        opened_session.close()


def test_cli_composes_two_sealed_members_and_reopens_one_durable_search_session(monkeypatch, tmp_path, capsys):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs import cli_personal_local_library as cli
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor, current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    from persistent_local_index.video_persistence import VideoBuildSpec
    original_fixture = VideoBuildSpec.synthetic_fixture
    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    root = tmp_path / "output"
    members = []
    startups = []
    compatibility = None
    for attempt, occurrence in (("m4-member-a", "occurrence-m4-a"),
                                ("m4-member-b", "occurrence-m4-b")):
        member, found_compatibility, startup, _completion, _terminal = _make_member(
            monkeypatch, tmp_path, attempt_id=attempt, occurrence_id=occurrence,
            profile=profile, vector=vector,
            window_timing=(
                {"start_pts": 1001, "end_pts_exclusive": 2003,
                 "timebase_num": 1001, "timebase_den": 30000}
                if occurrence == "occurrence-m4-a" else None
            ),
            original_fixture=original_fixture,
        )
        members.append(member)
        startups.append(startup)
        if compatibility is not None:
            assert found_compatibility == compatibility
        compatibility = found_compatibility
    assert members[0].source_sha256 == members[1].source_sha256
    assert members[0].attempt_id != members[1].attempt_id
    assert members[0].occurrence_id != members[1].occurrence_id
    assert members[0].source_revision_id != members[1].source_revision_id
    assert members[0].workload_manifest_sha256 != members[1].workload_manifest_sha256
    assert startups[0].sha256 != startups[1].sha256
    assert members[0].video_generation_id != members[1].video_generation_id
    assert members[0].finished_at.endswith("Z")
    assert type(members[0].to_dict()["startup_config"]["retention_policy"]["expires_after_days"]) is int
    snapshot = publish_library_snapshot(
        state_root=root, members=tuple(members), compatibility=compatibility,
        preparation_bounds=_bounds(),
    )
    assert snapshot.compatibility == compatibility

    assert cli.main([
        "preview", "--state-root", str(root), "--snapshot-sha256", snapshot.sha256,
        "--max-members", "2", "--max-manifest-bytes", "1000000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "10", "--max-result-candidates", "10", "--max-vector-bytes", "20000",
    ]) == 0
    preview_output = json.loads(capsys.readouterr().out)
    assert [row["attempt_id"] for row in preview_output["display_members"]] == [
        member.attempt_id for member in members
    ]
    assert [row["occurrence_id"] for row in preview_output["display_members"]] == [
        member.occurrence_id for member in members
    ]
    assert all(row["retention_expires_at"].endswith("Z")
               for row in preview_output["display_members"])

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    value = _authorization(_root=root, _direct_path=direct_path,
                           query_budget=3, constructor_budget=3)
    value.update({
        "members": [member.to_dict() for member in members],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "expires_at": "2027-01-10T12:02:00Z",
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000, "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000, "max_window_rows": 10,
        "max_result_candidates": 10, "max_top_k": 5,
        "max_rss_bytes": 1000, "max_mps_driver_bytes": 1000, "max_temp_bytes": 1000,
    })
    auth_raw = canonical_bytes(value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "stable-authorization.json"
    auth_path.write_bytes(auth_raw)

    class RuntimeDouble:
        def __init__(self):
            self.profile = profile
            self.queries = []

        def embed_texts(self, queries):
            self.queries.append(tuple(queries))
            if tuple(queries) == ("unseen song",):
                no_match_vector = np.zeros(profile.dimension, dtype=np.float32)
                no_match_vector[1] = 1.0
                return no_match_vector.reshape(1, -1)
            return vector.reshape(1, -1)

    runtime = RuntimeDouble()
    constructor_calls = []

    def loader(**request):
        constructor_calls.append(request)
        gate = request["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return object(), runtime

    def executor_factory(*, state_root, loader_request):
        return PersonalLocalLibrarySearchExecutor(
            state_root=state_root, loader_request=loader_request, runtime_loader=loader,
            resource_sampler=lambda *_args: SimpleNamespace(
                peak_rss_bytes=1, mps_driver_bytes=1, temp_bytes=0,
            ),
            process_resource_sampler=lambda *_args: SimpleNamespace(
                peak_rss_bytes=1, temp_bytes=0,
            ),
        )

    monkeypatch.setattr(cli, "PersonalLocalLibrarySearchExecutor", executor_factory)
    shared_results = []

    class CapturingSession:
        def __init__(self, session):
            self._session = session

        def execute_authorized_query(self, *args, **kwargs):
            result = self._session.execute_authorized_query(*args, **kwargs)
            shared_results.append(result)
            return result

        def close(self):
            self._session.close()

    for factory_name in ("initialize_new_authorized_library_session",
                         "open_existing_authorized_library_session"):
        original_factory = getattr(cli, factory_name)

        def capture_session(*args, _factory=original_factory, **kwargs):
            return CapturingSession(_factory(*args, **kwargs))

        monkeypatch.setattr(cli, factory_name, capture_session)

    common = [
        "--state-root", str(root), "--snapshot-sha256", snapshot.sha256,
        "--max-members", "2", "--max-manifest-bytes", "1000000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "10", "--max-result-candidates", "10", "--max-vector-bytes", "20000",
        "--authorization-record", str(auth_path), "--authorization-sha256", auth_sha,
        "--model-root", str(model_root), "--direct-modality-identity", str(direct_path),
        "--processor-digest", identity.processor_digest, "--model-revision", identity.model_revision,
        "--weights-sha256", identity.weights_sha256,
    ]
    mismatched = dict(value)
    mismatched["members"] = [members[0].to_dict()]
    mismatched_raw = canonical_bytes(mismatched)
    mismatched_auth = tmp_path / "mismatched-authorization.json"
    mismatched_auth.write_bytes(mismatched_raw)
    bad_common = list(common)
    bad_common[bad_common.index(str(auth_path))] = str(mismatched_auth)
    bad_common[bad_common.index(auth_sha)] = hashlib.sha256(mismatched_raw).hexdigest()
    assert cli.main(["query", *bad_common, "--query", "must refuse", "--top-k", "2", "--initialize"]) == 2
    assert "LIBRARY_AUTHORIZATION_PREVIEW_MISMATCH" in capsys.readouterr().err
    session_dir = root / "library-search-sessions-v1" / value["session_id"]
    assert not session_dir.exists()
    stale_revision = dict(value)
    stale_revision["members"] = [member.to_dict() for member in members]
    stale_revision["members"][0]["source_revision_id"] = "stale-source-revision"
    stale_revision_raw = canonical_bytes(stale_revision)
    stale_revision_path = tmp_path / "stale-revision-authorization.json"
    stale_revision_path.write_bytes(stale_revision_raw)
    stale_common = list(common)
    stale_common[stale_common.index(str(auth_path))] = str(stale_revision_path)
    stale_common[stale_common.index(auth_sha)] = hashlib.sha256(stale_revision_raw).hexdigest()
    assert cli.main(["query", *stale_common, "--query", "stale revision", "--top-k", "2", "--initialize"]) == 2
    assert "LIBRARY_MEMBER_CANONICAL_CONTRACT_INVALID" in capsys.readouterr().err
    assert not session_dir.exists()
    assert constructor_calls == []
    assert cli.main(["query", *common, "--query", "blue door", "--top-k", "2", "--initialize"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert cli.main(["query", *common, "--query", "blue door again", "--top-k", "2"]) == 0
    second = json.loads(capsys.readouterr().out)
    assert cli.main(["query", *common, "--query", "unseen song", "--top-k", "2"]) == 0
    no_match_control = json.loads(capsys.readouterr().out)

    assert [hit["occurrence_id"] for hit in first["hits"]] == ["occurrence-m4-a", "occurrence-m4-b"]
    assert [
        (hit["expected_ordinal"], hit["window_fingerprint"])
        for hit in first["hits"]
    ] == [
        (hit.expected_ordinal, hit.window_fingerprint)
        for hit in shared_results[0].hits
    ]
    assert [
        (hit["expected_ordinal"], hit["window_fingerprint"])
        for hit in second["hits"]
    ] == [
        (hit.expected_ordinal, hit.window_fingerprint)
        for hit in shared_results[1].hits
    ]
    assert all(hit["source_sha256"] == members[0].source_sha256 for hit in first["hits"])
    assert first["snapshot_sha256"] == second["snapshot_sha256"] == snapshot.sha256
    assert first["compatibility_sha256"] == second["compatibility_sha256"] == compatibility.sha256
    assert compatibility.to_dict()["profile_fingerprint"] == profile.profile_fingerprint
    assert [hit["rank"] for hit in first["hits"]] == [1, 2]
    assert [
        (hit["stream_index"], hit["start_pts"], hit["end_pts_exclusive"],
         hit["timebase_num"], hit["timebase_den"])
        for hit in first["hits"]
    ] == [(0, 1001, 2003, 1001, 30000), (0, 0, 2, 1, 30)]
    assert [hit["occurrence_id"] for hit in no_match_control["hits"]] == [
        "occurrence-m4-a", "occurrence-m4-b",
    ]
    assert all(hit["score"] == 0.0 for hit in no_match_control["hits"])
    assert len({hit["source_sha256"] for hit in first["hits"]}) == 1
    assert len({hit["occurrence_id"] for hit in first["hits"]}) == 2
    assert len({hit["source_revision_id"] for hit in first["hits"]}) == 2
    assert all(hit["evidence_class"] == "MATCHED" and not hit["binding_eligible"] for hit in first["hits"])
    assert first["query_sha256"] == hashlib.sha256(b"blue door").hexdigest()
    assert second["query_sha256"] == hashlib.sha256(b"blue door again").hexdigest()
    assert [item for item in runtime.queries] == [
        ("blue door",), ("blue door again",), ("unseen song",),
    ]
    assert len(constructor_calls) == 3
    events = [json.loads(line)["event"] for line in (session_dir / "debits.jsonl").read_text().splitlines()]
    assert events.count("RESERVED") == 3
    assert events.count("OUTCOME") == 3


def test_b22_golden_snapshot_vfr_rational_pts_ordering_and_contract_s1_refusal(monkeypatch, tmp_path):
    """Verify B22 matrix: VFR rational-PTS tie/order, duplicates, no-match, wrong-revision & gcd!=1 refusal."""
    import math
    from fractions import Fraction
    from persistent_local_index.video_persistence import VideoBuildSpec
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchDenied,
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSessionAuthorization,
        initialize_new_authorized_library_session,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    original_fixture = VideoBuildSpec.synthetic_fixture
    hit_vector = np.zeros(profile.dimension, dtype=np.float32)
    hit_vector[0] = 1.0
    no_match_vector = np.zeros(profile.dimension, dtype=np.float32)
    no_match_vector[1] = 1.0

    # Four tied-score windows across distinct rational timebases & duplicate content:
    # - vfr-late (1/90000, start=90090000 -> 1001s)
    # - vfr-mid  (1001/30000, start=30000 -> 1001s; tie-broken by occurrence_id)
    # - vfr-early (1/90000, start=89999999 -> 999.9999888s)
    # - vfr-dup-a & vfr-dup-b share identical source_sha256 with distinct occurrence_id
    # Notice `vfr-early` vs `vfr-mid`: same score -> identical occurrence_id tie-break?
    # Wait: _tie_key sorts by (-score, occurrence_id, ...); for same occurrence or
    # across distinct occurrences, exact Fraction(start_pts*num, den) is also verified!
    # Also test same occurrence or distinct scores/rational bounds + gcd!=1 refusal.
    root = tmp_path / "output"
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=4, max_manifest_bytes=1_000_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=8_000_000, max_window_rows=10,
        max_result_candidates=10, max_vector_bytes=40_000,
    )
    specs = (
        ("b22-a", "occ-vfr-1", {"start_pts": 90090000, "end_pts_exclusive": 90180000, "timebase_num": 1, "timebase_den": 90000}),
        ("b22-b", "occ-vfr-2", {"start_pts": 30000, "end_pts_exclusive": 31001, "timebase_num": 1001, "timebase_den": 30000}),
        ("b22-c", "occ-vfr-3", {"start_pts": 29970, "end_pts_exclusive": 30000, "timebase_num": 1001, "timebase_den": 30000}),
    )
    members = []
    compatibility = None
    for attempt_id, occ_id, timing in specs:
        member, found_compat, _st, _comp, _term = _make_member(
            monkeypatch, tmp_path, attempt_id=attempt_id, occurrence_id=occ_id,
            profile=profile, vector=hit_vector, window_timing=timing,
            original_fixture=original_fixture,
        )
        if compatibility is not None:
            assert found_compat == compatibility
        compatibility = found_compat
        members.append(member)

    snapshot = publish_library_snapshot(
        state_root=root, members=tuple(members), compatibility=compatibility,
        preparation_bounds=bounds,
    )

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    auth_value = _authorization(_root=root, _direct_path=direct_path, query_budget=4, constructor_budget=4)
    auth_value.update({
        "members": [m.to_dict() for m in members],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_members": 4, "max_occurrences": 4, "max_vector_bytes": 40_000, "max_artifact_bytes": 8_000_000,
        "max_member_artifact_bytes": 2_000_000, "max_window_rows": 10,
        "max_result_candidates": 10, "max_top_k": 5,
        "max_rss_bytes": 1000, "max_mps_driver_bytes": 1000, "max_temp_bytes": 1000,
    })
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    preview = {k: auth_value[k] for k in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}

    class RuntimeDouble:
        def __init__(self):
            self.profile = profile

        def embed_texts(self, queries):
            if tuple(queries) == ("no match query",):
                return no_match_vector.reshape(1, -1)
            return hit_vector.reshape(1, -1)

    runtime = RuntimeDouble()

    def loader(**request):
        gate = request["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return object(), runtime

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=root,
        loader_request={
            "model_root": str(model_root), "direct_modality_identity": identity,
            "processor_digest": identity.processor_digest,
            "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256,
        },
        runtime_loader=loader,
        resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, mps_driver_bytes=1, temp_bytes=0),
        process_resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
    )
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    try:
        res = session.execute_authorized_query("vfr match", top_k=3, executor=executor)
        assert len(res.hits) == 3
        assert len({h.source_sha256 for h in res.hits}) == 1
        assert len({h.occurrence_id for h in res.hits}) == 3
        assert len({h.source_revision_id for h in res.hits}) == 3
        for hit in res.hits:
            assert hit.stream_index == 0
            assert hit.start_pts >= 0 and hit.end_pts_exclusive > hit.start_pts
            assert hit.timebase_num > 0 and hit.timebase_den > 0
            assert math.gcd(hit.timebase_num, hit.timebase_den) == 1
            assert hit.evidence_class == "MATCHED"
            assert hit.binding_eligible is False
        # Verify exact rational time ordering helper handles distinct timebases without float loss.
        from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchHit, _tie_key
        t_early = _tie_key(1.0, res.hits[2])  # 29970 * 1001 / 30000 = 999.999
        t_exact = _tie_key(1.0, res.hits[0])  # 90090000 / 90000 = 1001.0
        assert Fraction(res.hits[2].start_pts * res.hits[2].timebase_num, res.hits[2].timebase_den) < Fraction(
            res.hits[0].start_pts * res.hits[0].timebase_num, res.hits[0].timebase_den
        )
        assert t_early != t_exact
        # Multi-window VFR ordering on the same occurrence sorts strictly by Fraction(start_pts*num, den).
        vfr_w1 = PersonalLocalLibrarySearchHit(
            rank=0, score=0.9, generation_id="g", revision_id="r", row_id=1, expected_ordinal=1,
            window_fingerprint="a" * 64, occurrence_id="occ-same", source_revision_id="rev-same",
            source_sha256="b" * 64, stream_index=0, start_pts=30000, end_pts_exclusive=60000,
            timebase_num=1001, timebase_den=30000, processor_receipt={}, policy={},
        )
        vfr_w0 = PersonalLocalLibrarySearchHit(
            rank=0, score=0.9, generation_id="g", revision_id="r", row_id=0, expected_ordinal=0,
            window_fingerprint="c" * 64, occurrence_id="occ-same", source_revision_id="rev-same",
            source_sha256="b" * 64, stream_index=0, start_pts=89999999, end_pts_exclusive=90000000,
            timebase_num=1, timebase_den=90000, processor_receipt={}, policy={},
        )
        assert sorted([vfr_w1, vfr_w0], key=lambda h: _tie_key(h.score, h)) == [vfr_w0, vfr_w1]

        no_match = session.execute_authorized_query("no match query", top_k=3, executor=executor)
        assert all(h.score == 0.0 for h in no_match.hits)
    finally:
        session.close()

    # Wrong-revision refusal: tampering source_revision_id fails closed before scoring.
    wrong_rev_auth = dict(auth_value)
    wrong_rev_auth["session_id"] = "wrong-rev-session"
    wrong_rev_auth["members"] = [dict(m.to_dict()) for m in members]
    wrong_rev_auth["members"][0]["source_revision_id"] = "wrong-source-revision"
    wrong_rev_raw = canonical_bytes(wrong_rev_auth)
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_MEMBER_CANONICAL_CONTRACT_INVALID"):
        initialize_new_authorized_library_session(
            trusted_local_preview=preview, stable_authorization_record=wrong_rev_raw,
            expected_authorization_sha256=hashlib.sha256(wrong_rev_raw).hexdigest(),
        )

    # Non-reduced timebase (gcd(2, 60) == 2 != 1) must be refused per Contract S1.
    bad_member, bad_compat, _st, _comp, _term = _make_member(
        monkeypatch, tmp_path, attempt_id="b22-bad-gcd", occurrence_id="occ-bad-gcd",
        profile=profile, vector=hit_vector,
        window_timing={"start_pts": 0, "end_pts_exclusive": 2, "timebase_num": 2, "timebase_den": 60},
        original_fixture=original_fixture,
    )
    bad_snap = publish_library_snapshot(
        state_root=root, members=(bad_member,), compatibility=bad_compat,
        preparation_bounds=bounds,
    )
    bad_auth = dict(auth_value)
    bad_auth.update({
        "session_id": "bad-gcd-session",
        "members": [bad_member.to_dict()],
        "snapshot_sha256": bad_snap.sha256,
        "compatibility_sha256": bad_compat.sha256,
    })
    bad_auth_raw = canonical_bytes(bad_auth)
    bad_auth_sha = hashlib.sha256(bad_auth_raw).hexdigest()
    bad_preview = {k: bad_auth[k] for k in preview}
    bad_session = initialize_new_authorized_library_session(
        trusted_local_preview=bad_preview, stable_authorization_record=bad_auth_raw,
        expected_authorization_sha256=bad_auth_sha,
    )
    try:
        with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_WINDOW_TEMPORAL_PROVENANCE_INVALID"):
            bad_session.execute_authorized_query("bad timebase", top_k=1, executor=executor)
    finally:
        bad_session.close()


def test_two_member_snapshot_session_reopens_without_rebuilding_and_refuses_stale_or_incompatible_inputs(
    monkeypatch, tmp_path,
):
    """Generated producer evidence survives session closure and is reused by a fresh query session."""
    from dataclasses import replace
    import hashlib
    import json
    from pathlib import Path
    from types import SimpleNamespace

    import numpy as np

    from gate0.canonical_json import canonical_bytes
    from persistent_local_index.video_persistence import video_revision_paths
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot, read_library_snapshot
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied, initialize_new_authorized_library_session,
        open_existing_authorized_library_session,
    )
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor, current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    import vip_fvs.personal_local_video as personal_local_video

    # Count the supported producer's build-encoding accounting independently of
    # each later query runtime's text-encoding calls.
    original_accounting = personal_local_video.PersonalLocalExecutionAccounting
    build_accounting = []

    class CountingAccounting:
        def __init__(self):
            self._delegate = original_accounting()
            self.build_encoding_attempts = 0
            self.build_encoding_successes = 0
            build_accounting.append(self)

        def build_attempt(self, count=1):
            self.build_encoding_attempts += count
            self._delegate.build_attempt(count)

        def build_success(self, count=1):
            self.build_encoding_successes += count
            self._delegate.build_success(count)

        def __getattr__(self, name):
            return getattr(self._delegate, name)

    monkeypatch.setattr(personal_local_video, "PersonalLocalExecutionAccounting", CountingAccounting)

    _record, model_root, identity, profiles, _window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    root = tmp_path / "output"
    members = []
    compatibility = None
    for attempt_id, occurrence_id in (("a12-member-a", "a12-occurrence-a"),
                                     ("a12-member-b", "a12-occurrence-b")):
        member, found_compatibility, _startup, _completion, _terminal = _make_member(
            monkeypatch, tmp_path, attempt_id=attempt_id, occurrence_id=occurrence_id,
            profile=profile, vector=vector,
        )
        if compatibility is not None:
            assert found_compatibility == compatibility
        compatibility = found_compatibility
        members.append(member)

    assert len(build_accounting) == 2
    assert [(item.build_encoding_attempts, item.build_encoding_successes) for item in build_accounting] == [
        (1, 1), (1, 1),
    ]
    assert len({member.video_generation_id for member in members}) == 2
    assert len({member.source_revision_id for member in members}) == 2
    snapshot = publish_library_snapshot(
        state_root=root, members=tuple(members), compatibility=compatibility,
        preparation_bounds=_snapshot_bounds(),
    )
    reopened_snapshot = read_library_snapshot(
        state_root=root, expected_snapshot_sha256=snapshot.sha256, preparation_bounds=_snapshot_bounds(),
    )
    assert reopened_snapshot.sha256 == snapshot.sha256
    assert tuple(item.to_dict() for item in reopened_snapshot.members) == tuple(
        item.to_dict() for item in members
    )

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    authorization = _authorization(_root=root, _direct_path=direct_path,
                                   query_budget=4, constructor_budget=4)
    authorization.update({
        "members": [member.to_dict() for member in members],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000, "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000, "max_window_rows": 10,
        "max_result_candidates": 10, "max_top_k": 5,
        "max_rss_bytes": 1000, "max_mps_driver_bytes": 1000, "max_temp_bytes": 1000,
    })
    authorization_raw = canonical_bytes(authorization)
    authorization_sha = hashlib.sha256(authorization_raw).hexdigest()
    preview = {name: authorization[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}

    query_vector = vector.copy()

    class QueryRuntime:
        def __init__(self):
            self.profile = profile
            self.queries = []

        def embed_texts(self, queries):
            values = tuple(queries)
            self.queries.append(values)
            return np.repeat(query_vector.reshape(1, -1), len(values), axis=0)

    runtime = QueryRuntime()
    loader_calls = []

    def runtime_loader(**request):
        loader_calls.append(request)
        gate = request["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return object(), runtime

    def make_executor(query_identity):
        return PersonalLocalLibrarySearchExecutor(
            state_root=root,
            loader_request={
                "model_root": str(model_root), "direct_modality_identity": query_identity,
                "processor_digest": query_identity.processor_digest,
                "model_revision": query_identity.model_revision,
                "weights_sha256": query_identity.weights_sha256,
            },
            runtime_loader=runtime_loader,
            resource_sampler=lambda *_args: SimpleNamespace(
                peak_rss_bytes=1, mps_driver_bytes=1, temp_bytes=0,
            ),
            process_resource_sampler=lambda *_args: SimpleNamespace(
                peak_rss_bytes=1, temp_bytes=0,
            ),
        )

    executor = make_executor(identity)
    first_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=authorization_raw,
        expected_authorization_sha256=authorization_sha,
    )
    first_result = first_session.execute_authorized_query("blue doorway", top_k=2, executor=executor)
    first_session.close()
    assert first_session._closed is True
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_SESSION_CLOSED"):
        first_session.execute_authorized_query("closed session", top_k=2, executor=executor)

    second_session = open_existing_authorized_library_session(
        stable_authorization_record=authorization_raw, expected_authorization_sha256=authorization_sha,
    )
    assert second_session.authorization.to_dict()["session_id"] == first_session.authorization.to_dict()["session_id"]
    assert second_session.authorization.sha256 == first_session.authorization.sha256
    second_result = second_session.execute_authorized_query(
        "blue doorway from another angle", top_k=2, executor=executor,
    )
    second_session.close()

    first_identity = tuple((hit.generation_id, hit.revision_id, hit.occurrence_id) for hit in first_result.hits)
    second_identity = tuple((hit.generation_id, hit.revision_id, hit.occurrence_id) for hit in second_result.hits)
    expected_member_identity = tuple((item.video_generation_id, item.video_revision_id, item.occurrence_id)
                                     for item in reopened_snapshot.members)
    assert first_identity == second_identity == expected_member_identity
    assert first_result.snapshot_sha256 == second_result.snapshot_sha256 == snapshot.sha256
    assert first_result.compatibility_sha256 == second_result.compatibility_sha256 == compatibility.sha256
    assert first_result.query_sha256 == hashlib.sha256(b"blue doorway").hexdigest()
    assert second_result.query_sha256 == hashlib.sha256(b"blue doorway from another angle").hexdigest()
    assert runtime.queries == [("blue doorway",), ("blue doorway from another angle",)]
    assert len(loader_calls) == 2  # one query runtime construction per distinct query
    assert [(item.build_encoding_attempts, item.build_encoding_successes) for item in build_accounting] == [
        (1, 1), (1, 1),
    ]  # query/reopen performed no source-window encoding or index build

    # A changed member artifact is refused before constructing another query runtime.
    target = members[0]
    attempt_root = Path(target.to_dict()["startup_config"]["output_root"]) / "attempts-v1" / target.attempt_id
    paths = video_revision_paths(attempt_root, target.video_generation_id, target.video_revision_id)
    original_vectors = paths.vectors.read_bytes()
    paths.vectors.write_bytes(bytes((original_vectors[0] ^ 1,)) + original_vectors[1:])
    stale_session = open_existing_authorized_library_session(
        stable_authorization_record=authorization_raw, expected_authorization_sha256=authorization_sha,
    )
    try:
        with pytest.raises(ValueError, match="COMMITMENT_MISMATCH"):
            stale_session.execute_authorized_query("stale member", top_k=2, executor=executor)
    finally:
        stale_session.close()
        paths.vectors.write_bytes(original_vectors)
    assert len(loader_calls) == 2
    assert runtime.queries == [("blue doorway",), ("blue doorway from another angle",)]

    wrong_identity = replace(identity, model_revision=identity.model_revision + "-incompatible")
    incompatible_session = open_existing_authorized_library_session(
        stable_authorization_record=authorization_raw, expected_authorization_sha256=authorization_sha,
    )
    try:
        with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_VIDEO_WINDOW_RUNTIME_INCOMPATIBLE"):
            incompatible_session.execute_authorized_query(
                "wrong profile", top_k=2, executor=make_executor(wrong_identity),
            )
    finally:
        incompatible_session.close()
    assert len(loader_calls) == 2

    golden = {
        "schema_id": "vip.fin26.a12.generated-golden-snapshot.v1",
        "snapshot_sha256": snapshot.sha256,
        "snapshot_sha256_scope": "observed producer run; includes generated-root path binding",
        "snapshot_manifest": json.loads(snapshot.canonical_bytes),
        "profile_fingerprint": profile.profile_fingerprint,
        "members": [
            {"attempt_id": item.attempt_id, "generation_id": item.video_generation_id,
             "revision_id": item.video_revision_id, "occurrence_id": item.occurrence_id,
             "source_revision_id": item.source_revision_id}
            for item in reopened_snapshot.members
        ],
        "distinct_queries": ["blue doorway", "blue doorway from another angle"],
        "query_encoder_calls": len(runtime.queries),
        "source_build_encoding_attempts": sum(item.build_encoding_attempts for item in build_accounting),
        "source_build_encoding_successes": sum(item.build_encoding_successes for item in build_accounting),
        "additional_source_encodings_after_reopen": 0,
        "additional_index_builds_after_reopen": 0,
        "refusals": ["COMMITMENT_MISMATCH", "LIBRARY_VIDEO_WINDOW_RUNTIME_INCOMPATIBLE"],
    }

    # Keep the checked-in identity contract portable. The actual producer
    # manifest binds its generated root into the snapshot hash, so retain the
    # observed digest above while replacing only host-specific paths in this
    # handoff projection. Consumers regenerate and validate the real artifacts
    # through this supported producer path in their own isolated root.
    generated_root = str(tmp_path)

    def normalize_generated_paths(value):
        if isinstance(value, str) and value.startswith(generated_root):
            return "<generated-root>" + value[len(generated_root):]
        if isinstance(value, list):
            return [normalize_generated_paths(item) for item in value]
        if isinstance(value, dict):
            return {key: normalize_generated_paths(item) for key, item in value.items()}
        return value

    golden["snapshot_manifest"] = normalize_generated_paths(golden["snapshot_manifest"])
    golden_raw = canonical_bytes(golden)
    assert json.loads(golden_raw)["snapshot_sha256"] == hashlib.sha256(snapshot.canonical_bytes).hexdigest()
    assert generated_root.encode() not in golden_raw
    (tmp_path / "golden-snapshot.json").write_bytes(golden_raw)


def test_a12_cold_reopen_zero_build_and_zero_video_encoder_calls_across_distinct_queries(
    monkeypatch, tmp_path,
):
    """A12: Cold reopen across distinct queries performs 0 video/build calls and refuses stale/incompatible inputs."""
    import hashlib
    from dataclasses import replace
    from types import SimpleNamespace
    import numpy as np

    from gate0.canonical_json import canonical_bytes
    from persistent_local_index import video_persistence as vp
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs import personal_local_video as plv
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot, read_library_snapshot
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchDenied,
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        initialize_new_authorized_library_session,
        open_existing_authorized_library_session,
    )

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    root = tmp_path / "output"
    member, compatibility, _st, _comp, _term = _make_member(
        monkeypatch, tmp_path, attempt_id="a12-cold-1", occurrence_id="a12-cold-occ",
        profile=profile, vector=vector,
    )
    snapshot = publish_library_snapshot(
        state_root=root, members=(member,), compatibility=compatibility, preparation_bounds=_snapshot_bounds(),
    )

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    auth = _authorization(_root=root, _direct_path=direct_path, query_budget=5, constructor_budget=5)
    auth.update({
        "members": [member.to_dict()],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000, "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000, "max_window_rows": 10,
        "max_result_candidates": 10, "max_top_k": 5,
        "max_rss_bytes": 1000, "max_mps_driver_bytes": 1000, "max_temp_bytes": 1000,
    })
    auth_raw = canonical_bytes(auth)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    preview = {k: auth[k] for k in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}

    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    # Forbid any build/video-encoding/write call after cold reopen.
    video_build_calls = []
    real_open_video_revision = vp.open_video_revision

    def guarded_open_video_revision(*args, **kwargs):
        if kwargs.get("create"):
            video_build_calls.append("open_video_revision_create")
            raise AssertionError("must not create video revision on cold reopen")
        return real_open_video_revision(*args, **kwargs)

    monkeypatch.setattr(plv, "run_personal_local_video_workflow", lambda **kw: video_build_calls.append("workflow"))
    monkeypatch.setattr(plv, "open_personal_local_construction_gate", lambda **kw: video_build_calls.append("gate"))
    monkeypatch.setattr(vp, "open_video_revision", guarded_open_video_revision)
    monkeypatch.setattr(vp, "append_video_window", lambda *a, **kw: video_build_calls.append("append"))
    monkeypatch.setattr(vp, "begin_video_finalization", lambda *a, **kw: video_build_calls.append("finalize"))

    reopened_snapshot = read_library_snapshot(
        state_root=root, expected_snapshot_sha256=snapshot.sha256, preparation_bounds=_snapshot_bounds(),
    )
    assert reopened_snapshot.sha256 == snapshot.sha256

    text_queries = []

    class QueryOnlyRuntime:
        profile = profiles[1]

        def embed_texts(self, queries):
            text_queries.append(tuple(queries))
            return np.repeat(vector.reshape(1, -1), len(queries), axis=0)

    def loader(**request):
        gate = request["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return object(), QueryOnlyRuntime()

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=root,
        loader_request={
            "model_root": str(model_root), "direct_modality_identity": identity,
            "processor_digest": identity.processor_digest,
            "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256,
        },
        runtime_loader=loader,
        resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, mps_driver_bytes=1, temp_bytes=0),
        process_resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
    )

    reopened_session = open_existing_authorized_library_session(
        stable_authorization_record=auth_raw, expected_authorization_sha256=auth_sha,
    )
    try:
        for q in ("query one", "query two", "query three"):
            res = reopened_session.execute_authorized_query(q, top_k=1, executor=executor)
            assert res.hits[0].occurrence_id == "a12-cold-occ"
        assert video_build_calls == []
        assert text_queries == [("query one",), ("query two",), ("query three",)]

        # Incompatible profile refusal on reopened session
        bad_id = replace(identity, model_revision=identity.model_revision + "-mismatch")
        bad_exec = PersonalLocalLibrarySearchExecutor(
            state_root=root,
            loader_request={
                "model_root": str(model_root), "direct_modality_identity": bad_id,
                "processor_digest": bad_id.processor_digest,
                "model_revision": bad_id.model_revision,
                "weights_sha256": bad_id.weights_sha256,
            },
            runtime_loader=loader,
            resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, mps_driver_bytes=1, temp_bytes=0),
            process_resource_sampler=lambda *_args: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
        )
        with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_VIDEO_WINDOW_RUNTIME_INCOMPATIBLE"):
            reopened_session.execute_authorized_query("bad profile", top_k=1, executor=bad_exec)
    finally:
        reopened_session.close()


def test_generated_personal_local_hits_reach_study_runner(monkeypatch, tmp_path):
    unit_dir = str(Path(__file__).resolve().parents[1] / "unit")
    integration_dir = str(Path(__file__).resolve().parent)
    for extra_path in (unit_dir, integration_dir):
        if extra_path not in sys.path:
            sys.path.insert(0, extra_path)
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchResult
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSession
    from vip_fvs.retrieval_study_adapter import StudyQuery
    from vip_fvs.retrieval_study_run import (
        ArmSpec,
        StudyRunSpec,
        pair_result_from_personal_local_search,
        run_study,
    )

    original_execute = PersonalLocalLibrarySearchSession.execute_authorized_query
    studies = []
    retrieval_results = []

    def observe_generated_result(session, query, *, top_k, executor):
        result = original_execute(session, query, top_k=top_k, executor=executor)
        assert type(result) is PersonalLocalLibrarySearchResult
        assert result.hits, "the generated B22 retrieval must return at least one hit"
        retrieval_results.append(result)

        spec = StudyRunSpec(
            study_id="c21-generated-study",
            queries=(StudyQuery("study-query-1", query),),
            arms=(
                ArmSpec("semantic", "PRIMARY"),
                ArmSpec("metadata", "PRIMARY"),
                ArmSpec("metadata_forced_top_k_sensitivity", "SENSITIVITY"),
            ),
            source_snapshot_digest=result.snapshot_sha256,
            corpus_manifest_digest="b" * 64,
            retrieval_config_digests=(
                ("semantic", "c" * 64),
                ("metadata", "d" * 64),
                ("metadata_forced_top_k_sensitivity", "e" * 64),
            ),
            model_tool_identity="deterministic-generated-query-runtime",
            run_id=f"c21-run-{len(retrieval_results)}",
        )
        video_ids = {
            hit.occurrence_id: f"generated-video-{index}"
            for index, hit in enumerate(result.hits)
        }
        pair = pair_result_from_personal_local_search(
            result,
            query_id="study-query-1",
            arm_id="semantic",
            spec=spec,
            video_id_by_occurrence=video_ids,
        )
        initial_study = run_study(spec, (pair,), run_seed=b"C" * 32)
        synthetic_labels = {}
        for row in initial_study.private_resolvers:
            synthetic_labels[row["judge_id"]] = (
                {"judgeability": "JUDGEABLE", "usefulness": "USEFUL"}
                if row["kind"] == "video"
                else {"judgeability": "JUDGEABLE", "useful": True,
                      "moment_usefulness": "USEFUL"}
            )
        study = run_study(
            spec,
            (pair,),
            run_seed=b"C" * 32,
            adjudicated_labels=synthetic_labels,
        )
        studies.append((result, pair, study, video_ids))
        return result

    monkeypatch.setattr(
        PersonalLocalLibrarySearchSession,
        "execute_authorized_query",
        observe_generated_result,
    )

    test_two_member_snapshot_session_reopens_without_rebuilding_and_refuses_stale_or_incompatible_inputs(
        monkeypatch, tmp_path,
    )

    assert len(retrieval_results) == 2
    assert len(studies) == 2
    for result, pair, study, video_ids in studies:
        assert pair.execution_status == "COMPLETED"
        assert pair.explicit_abstention is False
        assert len(pair.video_candidates) == len(result.hits)
        assert len(pair.temporal_candidates) == len(result.hits)
        assert {
            candidate.source_occurrence_id for candidate in pair.temporal_candidates
        } == set(video_ids)
        assert {
            candidate.source_revision_id for candidate in pair.temporal_candidates
        } == {hit.source_revision_id for hit in result.hits}
        assert [candidate.rank for candidate in pair.temporal_candidates] == [
            hit.rank for hit in result.hits
        ]
        assert [candidate.score for candidate in pair.temporal_candidates] == [
            hit.score for hit in result.hits
        ]
        assert [
            (
                candidate.start_pts,
                candidate.end_pts_exclusive,
                candidate.timebase_num,
                candidate.timebase_den,
                candidate.stream_id,
            )
            for candidate in pair.temporal_candidates
        ] == [
            (
                hit.start_pts,
                hit.end_pts_exclusive,
                hit.timebase_num,
                hit.timebase_den,
                f"stream:{hit.stream_index}",
            )
            for hit in result.hits
        ]
        semantic_row = next(
            row for row in study.ledger
            if row.query_id == pair.query_id and row.arm_id == pair.arm_id
        )
        assert semantic_row.status == "COMPLETED_WITH_RESULTS"
        assert semantic_row.candidate_count == len(result.hits) * 2
        assert semantic_row.candidate_count > 0
        semantic_metrics = study.primary_metrics_k5["arm_metrics"]["semantic"]["per_query"]
        assert semantic_metrics["study-query-1"]["video_useful_lower"] == len(result.hits)


def test_mcp_stdio_subprocess_fake_embedder_runs_library_search_end_to_end(monkeypatch, tmp_path):
    import asyncio
    import os
    from pathlib import Path
    import sys

    import numpy as np
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    from gate0.canonical_json import canonical_bytes
    from gate0.identity import opaque_id
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from tests.vip_fvs.unit.test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from tests.vip_fvs.unit.test_personal_local_library_session import _authorization
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
    )

    import test_personal_local_video as video_contracts
    base_preview = video_contracts._preview_payload()
    monkeypatch.setattr(video_contracts, "_preview_payload", lambda: {
        **base_preview,
        "resource_ceilings": {
            **base_preview["resource_ceilings"],
            "max_rss_bytes": 2 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
            "max_temp_bytes": 64 * 1024 * 1024,
        },
        "retention_policy": {
            **base_preview["retention_policy"],
            "expires_after_days": 3650,
        },
    })

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    member, compatibility, _startup, _completion, _terminal = _make_member(
        monkeypatch, tmp_path, attempt_id="mcp-member-a", occurrence_id="occurrence-mcp-a",
        profile=profile, vector=vector,
        window_timing={
            "start_pts": 1001, "end_pts_exclusive": 2003,
            "timebase_num": 1001, "timebase_den": 30000,
        },
    )
    library_root = tmp_path / "output"
    snapshot = publish_library_snapshot(
        state_root=library_root, members=(member,), compatibility=compatibility,
        preparation_bounds=_bounds(),
    )
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    auth_value = _authorization(
        _root=library_root,
        _direct_path=direct_path,
        query_budget=2,
        constructor_budget=2,
    )
    auth_value.update({
        "members": [member.to_dict()],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "expires_at": "2030-01-10T12:02:00Z",
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000,
        "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000,
        "max_window_rows": 10,
        "max_result_candidates": 10,
        "max_top_k": 5,
        "max_rss_bytes": 2 * 1024 * 1024 * 1024,
        "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
        "max_temp_bytes": 64 * 1024 * 1024,
    })
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "library-auth.json"
    auth_path.write_bytes(auth_raw)
    preview = {name: auth_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview,
        stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    # Minimal manifest + index root required by mcp_server.main
    mcp_dir = tmp_path / "mcp"
    mcp_dir.mkdir()
    index_root = mcp_dir / "indexes"
    index_root.mkdir()
    dummy_source = mcp_dir / "dummy.mp4"
    dummy_source.write_bytes(b"synthetic")
    dummy_sha = hashlib.sha256(b"synthetic").hexdigest()
    discovery_auth = PolicyDecision(
        "policy-mcp-1", ("rev-mcp-1",), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence("occ-mcp-0", "rev-mcp-1", "content-mcp-0", dummy_source),),
        {"rev-mcp-1": ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        discovery_auth,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": ["rev-mcp-1"]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})
    entry = SourceManifestEntry(
        "rev-mcp-1", "content-mcp-0", dummy_source, dummy_sha, 0, "unique_probe",
        inventory.inventory_digest, discovery_auth.policy_decision_id, "PRESERVED",
        sm_artifact_id, sm_digest, "occ-mcp-0", "VERIFIED",
    )
    manifest_body = _manifest_body((entry,))
    manifest_body["manifest_digest"] = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest_path = mcp_dir / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(manifest_body))

    import mcp
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env.pop("VIP_FVS_TRUST_CONFIG", None)
    env.pop("VIP_FVS_ACTIVATION_SLOT", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    mcp_site = str(Path(mcp.__file__).resolve().parent.parent)
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (str(repo / "src"), str(repo / "experiments"), mcp_site)
    )
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m", "vip_fvs.mcp_server",
            "--manifest", str(manifest_path),
            "--index-root", str(index_root),
            "--fake-embedder",
            "--personal-local-library-search-authorization-record", str(auth_path),
            "--expected-personal-local-library-search-authorization-sha256", auth_sha,
            "--personal-local-library-model-root", str(model_root),
            "--personal-local-library-model-revision", identity.model_revision,
            "--personal-local-library-weights-sha256", identity.weights_sha256,
            "--personal-local-library-processor-digest", identity.processor_digest,
        ],
        cwd=repo,
        env=env,
    )

    async def exercise():
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                listed = await client.list_tools()
                assert "search_personal_local_library" in {tool.name for tool in listed.tools}
                response = _read_json_result(await client.call_tool(
                    "search_personal_local_library", {"query": "find the leap", "top_k": 2},
                ))
                assert response["status"] == "OK", response
                assert response["snapshot_sha256"] == snapshot.sha256
                assert response["compatibility_sha256"] == compatibility.sha256
                assert len(response["hits"]) == 1
                hit = response["hits"][0]
                assert hit["occurrence_id"] == "occurrence-mcp-a"
                assert (hit["start_pts"], hit["end_pts_exclusive"],
                        hit["timebase_num"], hit["timebase_den"]) == (1001, 2003, 1001, 30000)
                assert hit["source_availability"] == "UNKNOWN"
                assert hit["source_availability_evidence"] == "NOT_OBSERVED"
                assert str(tmp_path) not in json.dumps(response)

    asyncio.run(exercise())


def test_bridge_subprocess_fake_embedder_library_search_accept_save_and_seek_allow_deny(monkeypatch, tmp_path):
    import os
    import subprocess
    import sys
    from dataclasses import replace
    from pathlib import Path

    import numpy as np

    from gate0.canonical_json import canonical_bytes
    from gate0.identity import opaque_id
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from persistent_local_index.video_persistence import VideoBuildSpec
    from tests.vip_fvs.unit.test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from tests.vip_fvs.unit.test_personal_local_library_session import _authorization
    from vip_fvs.media_presentation_contracts import HitKey
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
    )

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    source_path = tmp_path / "ballet-sample.mp4"
    source_bytes = b"synthetic-ballet-sample-bytes"
    source_path.write_bytes(source_bytes)
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()

    original_fixture = VideoBuildSpec.synthetic_fixture

    def custom_fixture(*, window_start_pts=0):
        spec = original_fixture(window_start_pts=window_start_pts)
        return replace(
            spec,
            declared_inventory=tuple(dict(row, source_sha256=source_sha256) for row in spec.declared_inventory),
            expected_coverage=tuple(dict(row, source_sha256=source_sha256) for row in spec.expected_coverage),
        )

    import test_personal_local_video as video_contracts
    base_preview = video_contracts._preview_payload()
    monkeypatch.setattr(video_contracts, "_preview_payload", lambda: {
        **base_preview,
        "resource_ceilings": {
            **base_preview["resource_ceilings"],
            "max_rss_bytes": 2 * 1024 * 1024 * 1024,
            "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
            "max_temp_bytes": 64 * 1024 * 1024,
        },
        "retention_policy": {
            **base_preview["retention_policy"],
            "expires_after_days": 3650,
        },
    })

    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    occurrence_id = "occurrence-bridge-a"
    member, compatibility, _startup, _completion, _terminal = _make_member(
        monkeypatch, tmp_path, attempt_id="bridge-member-a", occurrence_id=occurrence_id,
        profile=profile, vector=vector,
        window_timing={
            "start_pts": 1001, "end_pts_exclusive": 2003,
            "timebase_num": 1001, "timebase_den": 30000,
        },
        original_fixture=custom_fixture,
    )
    library_root = tmp_path / "output"
    snapshot = publish_library_snapshot(
        state_root=library_root, members=(member,), compatibility=compatibility,
        preparation_bounds=_bounds(),
    )
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(canonical_bytes(identity.canonical_record()))
    direct_sha = hashlib.sha256(direct_path.read_bytes()).hexdigest()
    auth_value = _authorization(
        _root=library_root,
        _direct_path=direct_path,
        query_budget=2,
        constructor_budget=2,
    )
    auth_value.update({
        "members": [member.to_dict()],
        "snapshot_sha256": snapshot.sha256,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "expires_at": "2030-01-10T12:02:00Z",
        "direct_modality_identity_sha256": direct_sha,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
        "max_vector_bytes": 20_000,
        "max_artifact_bytes": 4_000_000,
        "max_member_artifact_bytes": 2_000_000,
        "max_window_rows": 10,
        "max_result_candidates": 10,
        "max_top_k": 5,
        "max_rss_bytes": 2 * 1024 * 1024 * 1024,
        "max_mps_driver_bytes": 2 * 1024 * 1024 * 1024,
        "max_temp_bytes": 64 * 1024 * 1024,
    })
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "library-auth.json"
    auth_path.write_bytes(auth_raw)
    preview = {name: auth_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview,
        stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    # Desktop bridge manifest, source manifest, playback policy, and collections DB
    desktop_root = tmp_path / "desktop"
    desktop_root.mkdir()
    index_root = desktop_root / "indexes"
    index_root.mkdir()
    collections_db = index_root / "collections.sqlite3"
    collections_db.touch()

    discovery_auth = PolicyDecision(
        "policy-bridge-1", (member.source_revision_id,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occurrence_id, member.source_revision_id, "content-bridge-1", source_path),),
        {member.source_revision_id: ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        discovery_auth,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": [member.source_revision_id]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    sm_path = desktop_root / "source_manifest.json"
    sm_path.write_bytes(sm_bytes)
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

    entry = SourceManifestEntry(
        member.source_revision_id, "content-bridge-1", source_path, source_sha256, 0,
        "unique_probe", inventory.inventory_digest, discovery_auth.policy_decision_id,
        "PRESERVED", sm_artifact_id, sm_digest, occurrence_id, "VERIFIED",
    )
    manifest_body = _manifest_body((entry,))
    manifest_body["manifest_digest"] = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest_path = desktop_root / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(manifest_body))

    egress_digest = "f" * 64
    policy_path = desktop_root / "playback_policy.json"

    def write_policy(decision: str) -> None:
        policy_path.write_text(json.dumps({
            "expected_egress_manifest_digest": egress_digest,
            "decisions": [{
                "policy_decision_id": f"playback-{decision.lower()}",
                "revision_scope": [member.source_revision_id],
                "purpose": "SOURCE_PLAYBACK",
                "sensitivity_consent": "SYNTHETIC",
                "allowed_artifact_types": ["source_media"],
                "provider_model_boundary": "LOCAL_ONLY",
                "retention_class": "SOURCE_REFERENCE",
                "expires_at": "2030-01-01T00:00:00Z",
                "revocation_ref": None,
                "egress_manifest_digest": egress_digest,
                "decision": decision,
                "effective_at_use": True,
            }],
        }), encoding="utf-8")

    write_policy("ALLOW")

    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}",
        PYTHONDONTWRITEBYTECODE="1",
    )
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(manifest_path),
            "--source-manifest-json", str(sm_path),
            "--attribute-verified-occurrences",
            "--source-playback-policy", str(policy_path),
            "--index-root", str(index_root),
            "--collections-db", str(collections_db),
            "--fake-embedder",
            "--personal-local-library-search-authorization-record", str(auth_path),
            "--expected-personal-local-library-search-authorization-sha256", auth_sha,
            "--personal-local-library-model-root", str(model_root),
            "--personal-local-library-model-revision", identity.model_revision,
            "--personal-local-library-weights-sha256", identity.weights_sha256,
            "--personal-local-library-processor-digest", identity.processor_digest,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=repo_root,
    )
    assert proc.stdin is not None and proc.stdout is not None

    def rpc(request_id: str, operation: str, arguments: dict):
        proc.stdin.write(json.dumps({
            "protocol_version": 1,
            "request_id": request_id,
            "operation": operation,
            "arguments": arguments,
        }, separators=(",", ":")) + "\n")
        proc.stdin.flush()
        line = proc.stdout.readline()
        assert line, f"bridge exited early: stderr={proc.stderr.read() if proc.stderr else ''}"
        return json.loads(line)

    try:
        searched = rpc("lib-1", "search_personal_local_library", {"query": "find the leap", "top_k": 1})
        assert searched["status"] == "OK", searched
        result = searched["result"]
        assert set(result) == {"query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits"}
        assert len(result["hits"]) == 1
        hit = result["hits"][0]

        ack = rpc("ack-1", "media_accept_snapshot", {
            key: result[key] for key in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")
        })
        assert ack["status"] == "OK", ack
        assert ack["result"] == {"status": "OK", "query_id": result["query_id"], "accepted_hit_count": 1}

        created = rpc("col-1", "collection_create", {"title": "Subprocess saved"})
        assert created["status"] == "OK", created
        collection_id = created["result"]["collection"]["collection_id"]

        hit_identity = {key: result[key] for key in (
            "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256"
        )}
        hit_identity.update({key: hit[key] for key in HitKey.FIELDS - set(hit_identity)})
        saved = rpc("win-1", "collection_add_window", {"collection_id": collection_id, "hit": hit_identity})
        assert saved["status"] == "OK", saved
        selection_id = saved["result"]["reference"]["selection_id"]

        allowed = rpc("seek-allow", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": selection_id,
        })
        assert allowed["status"] == "OK", allowed
        assert allowed["result"]["seek_request"] == {
            "selection_kind": "WINDOW",
            "occurrence_id": occurrence_id,
            "source_revision_id": member.source_revision_id,
            "source_sha256": source_sha256,
            "stream_index": 0,
            "target_pts": 1001,
            "end_pts_exclusive": 2003,
            "timebase_num": 1001,
            "timebase_den": 30000,
        }

        write_policy("DENY")
        denied = rpc("seek-deny", "collection_seek_request", {
            "collection_id": collection_id, "selection_id": selection_id,
        })
        assert denied["status"] == "UNAVAILABLE", denied
        assert denied["result"] == {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        proc.stdin.close()
        assert proc.wait(timeout=15) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
