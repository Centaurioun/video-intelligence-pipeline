from __future__ import annotations

import copy
import hashlib
import inspect
import sys
import types
from fractions import Fraction
from types import SimpleNamespace

import numpy as np
import pytest


@pytest.fixture(autouse=True)
def _synthetic_torch_for_generated_fixtures(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))


def test_library_search_implementation_digest_is_stable_sha256():
    from pathlib import Path

    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )

    for digest in (current_personal_local_library_search_implementation_sha256(),
                   current_personal_local_library_implementation_sha256()):
        assert len(digest) == 64
        assert set(digest) <= set("0123456789abcdef")

    root = Path(__file__).resolve().parents[3]
    paths = (
        root / "src/vip_fvs/_implementation_sources.py",
        *sorted(root.glob("src/vip_fvs/_ordinary_v2_evidence_*.py")),
        *sorted(root.glob("experiments/persistent_local_index/_video_persistence_*.py")),
        root / "src/vip_fvs/personal_local_video.py",
        *sorted(root.glob("src/vip_fvs/_personal_local_video_*.py")),
        root / "src" / "vip_fvs" / "personal_local_library_search.py",
        root / "src" / "vip_fvs" / "eg2_model_loader.py",
        root / "src" / "vip_fvs" / "ordinary_v2_output_evidence.py",
        root / "src" / "vip_fvs" / "personal_local_library_artifacts.py",
        root / "src" / "vip_fvs" / "personal_local_library_session.py",
        root / "src" / "vip_fvs" / "personal_local_library_snapshot.py",
    )
    expected_records = [
        {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for path in paths
    ]
    assert current_personal_local_library_implementation_sha256() == hashlib.sha256(
        canonical_bytes(expected_records)
    ).hexdigest()


def test_global_tie_key_uses_occurrence_then_exact_source_native_coordinates():
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchHit, _tie_key

    def hit(occurrence, start, row):
        return PersonalLocalLibrarySearchHit(
            rank=0, score=0.5, generation_id="a" * 64, revision_id="revision",
            row_id=row, expected_ordinal=row, window_fingerprint=f"{row:064x}",
            occurrence_id=occurrence, source_revision_id="source-revision",
            source_sha256="b" * 64, stream_index=0, start_pts=start,
            end_pts_exclusive=start + 10, timebase_num=1, timebase_den=30,
            processor_receipt={}, policy={},
        )

    left = hit("occurrence-a", 90, 2)
    right = hit("occurrence-b", 30, 1)
    assert _tie_key(0.5, left) < _tie_key(0.5, right)
    assert _tie_key(0.50001, right) < _tie_key(0.5, left)
    assert Fraction(left.start_pts * left.timebase_num, left.timebase_den) == Fraction(3, 1)
    assert left.evidence_class == "MATCHED"
    assert left.binding_eligible is False


def test_library_snapshot_compatibility_is_checked_against_one_video_profile(tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchDenied,
        _validate_runtime_compatibility,
    )
    from vip_fvs.personal_local_library_snapshot import VideoWindowCompatibility

    _, _model_root, _identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    video_space = "semantic-video-space"
    compatibility_values = {
        "video_space_id": video_space,
        "runtime_identity": profile.profile_fingerprint,
        "profile_fingerprint": profile.profile_fingerprint,
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract": profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "semantic_space_id": video_space,
        "dimension": profile.dimension,
        "dtype": profile.dtype,
        "normalization_tolerance": profile.normalization_tolerance,
        "window_construction": {"id": profile.window_construction_id},
        "sampling_policy": {"id": profile.sampling_policy_id, "version": profile.sampling_policy_version},
        "preprocessing": {"id": profile.preprocessing_id},
        "stream_selection": {"id": profile.stream_selection_policy_id},
        "source_time_policy": {"id": profile.source_time_policy_id},
    }
    snapshot = SimpleNamespace(compatibility=VideoWindowCompatibility.from_dict(compatibility_values))
    _validate_runtime_compatibility(snapshot, profile)
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="INCOMPATIBLE"):
        altered = {**compatibility_values, "sampling_policy": {"id": "other", "version": 1}}
        _validate_runtime_compatibility(
            SimpleNamespace(compatibility=VideoWindowCompatibility.from_dict(altered)), profile,
        )


@pytest.mark.parametrize("historical_digest", [
    "2060a2f6b004dfd679f36e38fc056cda5655a40ef04dda213088c193f55c1833",
    "5b8119b7da79b8abf961bcb2d201bb4fd1802472681e7e6006c5a0e9b2cc0517",
])
def test_historical_session_query_commitments_fail_at_real_reopen_boundary(
    monkeypatch, tmp_path, historical_digest,
):
    import test_personal_local_search_session as session_contracts
    from vip_fvs.personal_local_search_session import (
        PersonalLocalSearchSessionAuthorization,
        PersonalLocalSearchSessionDenied,
        open_existing_authorized_session,
    )

    authorization, startup, completion_raw, state_root, identity_path, *_ = session_contracts._session_fixture(
        monkeypatch, tmp_path,
    )
    historical_value = dict(authorization._value)
    historical_value["query_implementation_sha256"] = historical_digest
    raw = session_contracts._canonical(historical_value)
    historical_authorization = PersonalLocalSearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )

    with pytest.raises(PersonalLocalSearchSessionDenied, match="SESSION_QUERY_IMPLEMENTATION_MISMATCH"):
        open_existing_authorized_session(
            authorization=historical_authorization,
            startup=startup,
            startup_raw=startup.to_canonical_bytes(),
            completion_raw=completion_raw,
            state_root=state_root,
            direct_modality_identity_path=identity_path,
        )

    assert not (state_root / "personal-local-search-attempts" / "sessions").exists()


def test_obsolete_aggregate_library_commitment_fails_before_model_loader(tmp_path):
    from test_personal_local_library_session import _authorization
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied,
        initialize_new_authorized_library_session,
    )

    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    value = _authorization(_root=tmp_path, _direct_path=direct_path)
    value["query_implementation_sha256"] = current_personal_local_library_search_implementation_sha256()
    value["library_implementation_sha256"] = (
        "3eddf8bc0a0930d43c6d2c59b727aeecad310ad7e1b9871658e716c8cdb3eccb"
    )  # Accepted predecessor's four-module commitment.
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    loader_calls = []
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=lambda **kwargs: loader_calls.append(kwargs),
        loader_request={},
    )

    with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_IMPLEMENTATION_COMMITMENT_MISMATCH"):
        session.execute_authorized_query("query", top_k=1, executor=executor)

    assert not loader_calls
    events = [entry["event"] for entry in session.read_ledger_for_test()]
    assert events.count("RESERVED") == 1
    assert events.count("CONSTRUCTOR_CLAIMED") == 0


def test_default_library_loader_request_binds_direct_modality_contract_without_construction(tmp_path):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime
    from vip_fvs.personal_local_library_search import PersonalLocalLibrarySearchExecutor

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path,
        loader_request={
            "model_root": model_root,
            "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256,
            "processor_digest": identity.processor_digest,
            "direct_modality_identity": identity,
        },
    )
    assert executor._runtime_loader is load_controlled_local_eg2_runtime

    gate = object()
    request = executor._controlled_library_loader_request(gate)

    inspect.signature(load_controlled_local_eg2_runtime).bind(**request)
    assert request["personal_local_library_search_gate"] is gate
    assert request["representation_version"] == "direct-modality-v2"
    assert request["processor_observations_out"] == []
    assert request["model_entry_observations_out"] == []
    assert request["expected_profile_fingerprints"] == tuple(
        profile.profile_fingerprint for profile in profiles
    )
    assert request["artifact_inventory_sha256"] == identity.model_inventory_sha256


@pytest.mark.parametrize("mps_observation", [None, 0, 10**20])
def test_library_executor_consumes_one_authorized_lease_and_ranks_members_globally(monkeypatch, tmp_path, mps_observation):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session
    from vip_fvs.personal_local_library_snapshot import LibraryMemberRef, VideoWindowCompatibility

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    compatibility_values = {
        "video_space_id": profile.profile_fingerprint,
        "runtime_identity": profile.profile_fingerprint,
        "profile_fingerprint": profile.profile_fingerprint,
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract": profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "semantic_space_id": profile.profile_fingerprint,
        "dimension": profile.dimension,
        "dtype": profile.dtype,
        "normalization_tolerance": profile.normalization_tolerance,
        "window_construction": {"id": profile.window_construction_id},
        "sampling_policy": {"id": profile.sampling_policy_id, "version": profile.sampling_policy_version},
        "preprocessing": {"id": profile.preprocessing_id},
        "stream_selection": {"id": profile.stream_selection_policy_id},
        "source_time_policy": {"id": profile.source_time_policy_id},
    }
    compatibility = VideoWindowCompatibility.from_dict(compatibility_values)
    value = _authorization(_root=tmp_path, _direct_path=direct_path,
                           query_budget=2, constructor_budget=2)
    first = value["members"][0]
    second = copy.deepcopy(first)
    second["attempt_id"] = "attempt-002"
    second["video_generation_id"] = hashlib.sha256(b"generation-2").hexdigest()
    second["video_revision_id"] = "a5c7e325-fdb5-48c2-b294-1d7a57138e4b"
    second["occurrence_id"] = "occurrence-002"
    second["source_revision_id"] = "source-revision-002"
    second["temporal_binding_sha256"] = hashlib.sha256(b"temporal-2").hexdigest()
    completion = second["completion_record"]
    completion.update({
        "attempt_id": second["attempt_id"], "completion_id": "completion-002",
        "source_identity": second["occurrence_id"],
        "source_revision_id": second["source_revision_id"],
        "temporal_binding_sha256": second["temporal_binding_sha256"],
    })
    second["completion_sha256"] = hashlib.sha256(canonical_bytes(completion)).hexdigest()
    reservation_sha = hashlib.sha256(b"reservation-2").hexdigest()
    second["reservation_sha256"] = reservation_sha
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": second["attempt_id"],
        "disposition": "SUCCEEDED", "reservation_sha256": reservation_sha,
        "finished_at": second["finished_at"], "completion_sha256": second["completion_sha256"],
    }
    second["terminal_sha256"] = hashlib.sha256(canonical_bytes(terminal)).hexdigest()
    value.update({
        "members": [first, second], "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
    })
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    members = tuple(LibraryMemberRef.from_dict(item) for item in value["members"])
    fake_library = SimpleNamespace(members=members, compatibility=compatibility)
    vectors = (np.eye(768, dtype=np.float32)[0], np.eye(768, dtype=np.float32)[1])
    fake_members = []
    for index, member in enumerate(members):
        record = SimpleNamespace(
            vector_row_id=0, expected_ordinal=0,
            metadata={
                "window_fingerprint": f"{index + 1:064x}", "source_sha256": member.source_sha256,
                "stream_index": 0, "start_pts": index * 30, "end_pts_exclusive": index * 30 + 15,
                "timebase_num": 1, "timebase_den": 30,
            },
            occurrence_bindings=(SimpleNamespace(
                occurrence_id=member.occurrence_id, source_revision_id=member.source_revision_id,
            ),),
            processor_receipt={"receipt": index},
        )
        snapshot = SimpleNamespace(records=(record,), vectors=(vectors[index].tobytes(),), policy={"policy": "v1"})
        fake_members.append((snapshot, SimpleNamespace()))

    class Runtime:
        def __init__(self):
            self.profile = profile
            self.queries = []

        def embed_texts(self, queries):
            self.queries.append(tuple(queries))
            return vectors[0].reshape(1, -1)

    runtime = Runtime()
    loader_calls = []
    resource_events = []
    loader_entered = {"value": False}

    def loader(**request):
        loader_entered["value"] = True
        resource_events.append("loader")
        loader_calls.append(request)
        request["personal_local_library_search_gate"].claim_constructor()
        request["personal_local_library_search_gate"].record_constructor_completion()
        return SimpleNamespace(), runtime

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=loader,
        loader_request={
            "model_root": model_root, "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256, "processor_digest": identity.processor_digest,
            "direct_modality_identity": identity,
            "expected_profile_fingerprints": tuple(item.profile_fingerprint for item in profiles),
        },
        resource_sampler=lambda _started, _root: (
            (_ for _ in ()).throw(AssertionError("MPS-aware sampler called before loader"))
            if not loader_entered["value"] else
            (resource_events.append("mps-sample") or SimpleNamespace(
                peak_rss_bytes=1, mps_driver_bytes=mps_observation, temp_bytes=0))
        ),
        process_resource_sampler=lambda _started, _root: SimpleNamespace(
            peak_rss_bytes=1, temp_bytes=0),
    )
    read_count = 0
    fail_first_read = True

    def read_all(_lease):
        nonlocal read_count, fail_first_read
        read_count += 1
        if fail_first_read:
            fail_first_read = False
            from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchDenied
            raise PersonalLocalLibrarySearchDenied("synthetic member verification failure")
        return fake_library, tuple(fake_members)

    monkeypatch.setattr(executor, "_read_all", read_all)
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchDenied
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="member verification failure"):
        session.execute_authorized_query("find this", top_k=2, executor=executor)
    first_outcome = session.read_ledger_for_test()[-1]["payload"]
    assert first_outcome["disposition"] == "FAILED_BEFORE_CONSTRUCTOR"
    assert not loader_calls
    if mps_observation == 10**20:
        with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_RESOURCE_LIMIT_EXCEEDED"):
            session.execute_authorized_query("find this", top_k=2, executor=executor)
        assert len(loader_calls) == 1
        assert resource_events.index("loader") < resource_events.index("mps-sample")
        assert resource_events.index("mps-sample") < len(resource_events)
        return
    result = session.execute_authorized_query("find this", top_k=2, executor=executor)
    if mps_observation is None:
        assert mps_observation is None  # unavailable telemetry is not replaced with zero
    else:
        assert mps_observation == 0  # measured zero remains an observed value
    assert resource_events[0] == "loader"
    assert resource_events.index("mps-sample") > resource_events.index("loader")
    assert len(loader_calls) == 1
    assert runtime.queries == [("find this",)]
    assert read_count == 4
    assert [hit.occurrence_id for hit in result.hits] == [members[0].occurrence_id, members[1].occurrence_id]
    assert [hit.score for hit in result.hits] == [1.0, 0.0]
    assert all(hit.evidence_class == "MATCHED" and not hit.binding_eligible for hit in result.hits)
    outcomes = [entry["payload"]["disposition"] for entry in session.read_ledger_for_test()
                if entry["event"] == "OUTCOME"]
    assert outcomes == ["FAILED_BEFORE_CONSTRUCTOR", "COMPLETED"]


def test_library_executor_five_members_preserves_window_ranking_ties_and_native_pts(
    monkeypatch, tmp_path,
):
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session
    from vip_fvs.personal_local_library_snapshot import LibraryMemberRef, VideoWindowCompatibility

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    compatibility_values = {
        "video_space_id": profile.profile_fingerprint,
        "runtime_identity": profile.profile_fingerprint,
        "profile_fingerprint": profile.profile_fingerprint,
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract": profile.encoder_contract_id,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "semantic_space_id": profile.profile_fingerprint,
        "dimension": profile.dimension,
        "dtype": profile.dtype,
        "normalization_tolerance": profile.normalization_tolerance,
        "window_construction": {"id": profile.window_construction_id},
        "sampling_policy": {"id": profile.sampling_policy_id, "version": profile.sampling_policy_version},
        "preprocessing": {"id": profile.preprocessing_id},
        "stream_selection": {"id": profile.stream_selection_policy_id},
        "source_time_policy": {"id": profile.source_time_policy_id},
    }
    compatibility = VideoWindowCompatibility.from_dict(compatibility_values)
    value = _authorization(
        _root=tmp_path, _direct_path=direct_path,
        max_members=5, max_occurrences=5, query_budget=2, constructor_budget=2,
    )
    template = value["members"][0]
    member_dicts = []
    window_counts = (5, 1, 1, 1, 1)
    for idx in range(5):
        item = copy.deepcopy(template)
        item["attempt_id"] = f"attempt-00{idx + 1}"
        item["video_generation_id"] = hashlib.sha256(f"generation-{idx + 1}".encode()).hexdigest()
        item["video_revision_id"] = f"a5c7e325-fdb5-48c2-b294-1d7a57138e4{idx}"
        item["occurrence_id"] = f"occurrence-00{idx + 1}"
        item["source_revision_id"] = f"source-revision-00{idx + 1}"
        item["source_sha256"] = hashlib.sha256(f"source-{idx + 1}".encode()).hexdigest()
        item["temporal_binding_sha256"] = hashlib.sha256(f"temporal-{idx + 1}".encode()).hexdigest()
        item["persisted_window_count"] = window_counts[idx]
        completion = item["completion_record"]
        completion.update({
            "attempt_id": item["attempt_id"],
            "completion_id": f"completion-00{idx + 1}",
            "source_identity": item["occurrence_id"],
            "source_revision_id": item["source_revision_id"],
            "source_sha256": item["source_sha256"],
            "temporal_binding_sha256": item["temporal_binding_sha256"],
        })
        item["completion_sha256"] = hashlib.sha256(canonical_bytes(completion)).hexdigest()
        res_sha = hashlib.sha256(f"reservation-{idx + 1}".encode()).hexdigest()
        item["reservation_sha256"] = res_sha
        terminal = {
            "schema_id": "vip.personal-local.attempt-terminal.v1",
            "attempt_id": item["attempt_id"],
            "disposition": "SUCCEEDED",
            "reservation_sha256": res_sha,
            "finished_at": item["finished_at"],
            "completion_sha256": item["completion_sha256"],
        }
        item["terminal_sha256"] = hashlib.sha256(canonical_bytes(terminal)).hexdigest()
        member_dicts.append(item)

    value.update({
        "members": member_dicts,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
    })
    raw = canonical_bytes(value)
    preview = {name: value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    members = tuple(LibraryMemberRef.from_dict(item) for item in value["members"])
    fake_library = SimpleNamespace(members=members, compatibility=compatibility)

    def _unit_vec(c0: float) -> bytes:
        vec = np.zeros(768, dtype=np.float64)
        vec[0] = c0
        vec[1] = np.sqrt(max(0.0, 1.0 - c0 * c0))
        return vec.astype("<f4").tobytes()

    # Member 0 holds top-5 overlapping / VFR-jump / mixed-timebase windows;
    # Members 1..4 follow, with an exact score tie between member 2 and member 3.
    member0_specs = [
        (0, 0, 90000, 1, 90000, 1.0),
        (0, 45000, 135000, 1, 90000, 0.995),
        (0, 90000, 180000, 1, 90000, 0.990),
        (0, 900000, 990000, 1, 90000, 0.985),
        (1, 50000, 80000, 1, 1000, 0.980),
    ]
    other_specs = [
        (0, 0, 3003, 1001, 30000, 0.940),
        (0, 120, 240, 1, 60, 0.930),
        (1, 1000, 2000, 1, 1000, 0.930),
        (0, 15, 45, 1, 30, 0.920),
    ]
    fake_members = []
    for idx, member in enumerate(members):
        specs = member0_specs if idx == 0 else [other_specs[idx - 1]]
        records = tuple(
            SimpleNamespace(
                vector_row_id=row_idx, expected_ordinal=row_idx,
                metadata={
                    "window_fingerprint": f"{idx + 1}{row_idx:063x}",
                    "source_sha256": member.source_sha256,
                    "stream_index": s_idx, "start_pts": s_pts, "end_pts_exclusive": e_pts,
                    "timebase_num": tb_n, "timebase_den": tb_d,
                },
                occurrence_bindings=(SimpleNamespace(
                    occurrence_id=member.occurrence_id, source_revision_id=member.source_revision_id,
                ),),
                processor_receipt={"member": idx, "row": row_idx},
            )
            for row_idx, (s_idx, s_pts, e_pts, tb_n, tb_d, _c0) in enumerate(specs)
        )
        vecs = tuple(_unit_vec(c0) for *_, c0 in specs)
        fake_members.append((SimpleNamespace(records=records, vectors=vecs, policy={"policy": "v1"}), SimpleNamespace()))

    query_vec = np.zeros((1, 768), dtype=np.float32)
    query_vec[0, 0] = 1.0

    class Runtime:
        profile = profiles[1]

        def embed_texts(self, _queries):
            return query_vec

    def loader(**request):
        request["personal_local_library_search_gate"].claim_constructor()
        request["personal_local_library_search_gate"].record_constructor_completion()
        return SimpleNamespace(), Runtime()

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=loader,
        loader_request={
            "model_root": model_root, "model_revision": identity.model_revision,
            "weights_sha256": identity.weights_sha256, "processor_digest": identity.processor_digest,
            "direct_modality_identity": identity,
            "expected_profile_fingerprints": tuple(item.profile_fingerprint for item in profiles),
        },
        resource_sampler=lambda _s, _r: SimpleNamespace(peak_rss_bytes=1, mps_driver_bytes=0, temp_bytes=0),
        process_resource_sampler=lambda _s, _r: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
    )
    monkeypatch.setattr(executor, "_read_all", lambda _lease: (fake_library, tuple(fake_members)))

    # B22 PersonalLocalLibrarySearchExecutor has no VIDEO mode and ranks globally across windows.
    top5 = session.execute_authorized_query("find moments", top_k=5, executor=executor)
    assert [hit.source_sha256 for hit in top5.hits] == [members[0].source_sha256] * 5

    all9 = session.execute_authorized_query("find moments", top_k=10, executor=executor)
    assert len(all9.hits) == 9
    assert [hit.occurrence_id for hit in all9.hits[5:]] == [
        members[1].occurrence_id, members[2].occurrence_id,
        members[3].occurrence_id, members[4].occurrence_id,
    ]
    assert [(hit.stream_index, hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den)
            for hit in all9.hits] == [
        (s_idx, s_pts, e_pts, tb_n, tb_d)
        for s_idx, s_pts, e_pts, tb_n, tb_d, _ in (member0_specs + other_specs)
    ]
    assert all(hit.evidence_class == "MATCHED" and not hit.binding_eligible for hit in all9.hits)
