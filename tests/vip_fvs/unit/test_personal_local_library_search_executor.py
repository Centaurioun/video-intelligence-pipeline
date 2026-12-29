"""Personal Local library search executor lease, telemetry, and multi-member ranking tests."""
from __future__ import annotations

import copy
import hashlib
import sys
import types
from types import SimpleNamespace

import numpy as np
import pytest

from gate0.canonical_json import canonical_bytes
from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
from test_personal_local_library_search import _compatibility_values
from test_personal_local_library_session import _authorization
from vip_fvs.personal_local_library_search import (
    PersonalLocalLibrarySearchExecutor,
    current_personal_local_library_implementation_sha256,
    current_personal_local_library_search_implementation_sha256,
)
from vip_fvs.personal_local_library_session import (
    PersonalLocalLibrarySearchDenied,
    initialize_new_authorized_library_session,
)
from vip_fvs.personal_local_library_snapshot import LibraryMemberRef, VideoWindowCompatibility

_PREVIEW_FIELDS = (
    "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
    "state_root_device", "state_root_inode", "direct_modality_identity_path",
    "direct_modality_identity_sha256",
)


@pytest.fixture(autouse=True)
def _synthetic_torch_for_generated_fixtures(monkeypatch):
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))


def _clone_member_entry(template: dict, ordinal: int, *, window_count: int | None = None, custom_source: bool = False) -> dict:
    item = copy.deepcopy(template)
    item["attempt_id"] = f"attempt-00{ordinal}"
    item["video_generation_id"] = hashlib.sha256(f"generation-{ordinal}".encode()).hexdigest()
    item["video_revision_id"] = f"a5c7e325-fdb5-48c2-b294-1d7a57138e4{ordinal - 1 if custom_source else 'b'}"
    item["occurrence_id"] = f"occurrence-00{ordinal}"
    item["source_revision_id"] = f"source-revision-00{ordinal}"
    item["temporal_binding_sha256"] = hashlib.sha256(f"temporal-{ordinal}".encode()).hexdigest()
    if custom_source:
        item["source_sha256"] = hashlib.sha256(f"source-{ordinal}".encode()).hexdigest()
    if window_count is not None:
        item["persisted_window_count"] = window_count
    completion = item["completion_record"]
    completion.update({
        "attempt_id": item["attempt_id"],
        "completion_id": f"completion-00{ordinal}",
        "source_identity": item["occurrence_id"],
        "source_revision_id": item["source_revision_id"],
        "temporal_binding_sha256": item["temporal_binding_sha256"],
    })
    if custom_source:
        completion["source_sha256"] = item["source_sha256"]
    item["completion_sha256"] = hashlib.sha256(canonical_bytes(completion)).hexdigest()
    reservation_sha = hashlib.sha256(f"reservation-{ordinal}".encode()).hexdigest()
    item["reservation_sha256"] = reservation_sha
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1",
        "attempt_id": item["attempt_id"],
        "disposition": "SUCCEEDED",
        "reservation_sha256": reservation_sha,
        "finished_at": item["finished_at"],
        "completion_sha256": item["completion_sha256"],
    }
    item["terminal_sha256"] = hashlib.sha256(canonical_bytes(terminal)).hexdigest()
    return item


def _init_library_session(member_dicts, compatibility, identity, auth_value):
    auth_value.update({
        "members": member_dicts,
        "compatibility_sha256": compatibility.sha256,
        "runtime_identity": identity.runtime_identity,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
    })
    raw = canonical_bytes(auth_value)
    preview = {name: auth_value[name] for name in _PREVIEW_FIELDS}
    session = initialize_new_authorized_library_session(
        trusted_local_preview=preview, stable_authorization_record=raw,
    )
    members = tuple(LibraryMemberRef.from_dict(item) for item in auth_value["members"])
    fake_library = SimpleNamespace(members=members, compatibility=compatibility)
    return session, members, fake_library


def _base_loader_request(model_root, identity, profiles) -> dict:
    return {
        "model_root": model_root,
        "model_revision": identity.model_revision,
        "weights_sha256": identity.weights_sha256,
        "processor_digest": identity.processor_digest,
        "direct_modality_identity": identity,
        "expected_profile_fingerprints": tuple(item.profile_fingerprint for item in profiles),
    }


def _setup_library_fixture(tmp_path, **auth_kwargs):
    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    direct_path = tmp_path / "direct-modality.json"
    direct_path.write_bytes(b"trusted local identity")
    compatibility = VideoWindowCompatibility.from_dict(_compatibility_values(profile))
    auth_value = _authorization(_root=tmp_path, _direct_path=direct_path, **auth_kwargs)
    return model_root, identity, profiles, compatibility, auth_value


def _make_tracked_executor_harness(profile, query_vec, mps_observation):
    class Runtime:
        def __init__(self):
            self.profile = profile
            self.queries = []

        def embed_texts(self, queries):
            self.queries.append(tuple(queries))
            return query_vec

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

    def mps_sampler(_started, _root):
        if not loader_entered["value"]:
            raise AssertionError("MPS-aware sampler called before loader")
        resource_events.append("mps-sample")
        return SimpleNamespace(peak_rss_bytes=1, mps_driver_bytes=mps_observation, temp_bytes=0)

    return runtime, loader, mps_sampler, loader_calls, resource_events


def _unit_vec(c0: float) -> bytes:
    vec = np.zeros(768, dtype=np.float64)
    vec[0] = c0
    vec[1] = np.sqrt(max(0.0, 1.0 - c0 * c0))
    return vec.astype("<f4").tobytes()


def _build_two_member_snapshots(members, vectors):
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
    return tuple(fake_members)


def _build_five_member_snapshots(members, member0_specs, other_specs):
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
    return tuple(fake_members)


@pytest.mark.parametrize("mps_observation", [None, 0, 10**20])
def test_library_executor_consumes_one_authorized_lease_and_ranks_members_globally(monkeypatch, tmp_path, mps_observation):
    model_root, identity, profiles, compatibility, value = _setup_library_fixture(
        tmp_path, query_budget=2, constructor_budget=2,
    )
    first = value["members"][0]
    session, members, fake_library = _init_library_session(
        [first, _clone_member_entry(first, 2)], compatibility, identity, value,
    )
    vectors = (np.eye(768, dtype=np.float32)[0], np.eye(768, dtype=np.float32)[1])
    fake_members = _build_two_member_snapshots(members, vectors)
    runtime, loader, mps_sampler, loader_calls, resource_events = _make_tracked_executor_harness(
        profiles[1], vectors[0].reshape(1, -1), mps_observation,
    )
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=loader,
        loader_request=_base_loader_request(model_root, identity, profiles),
        resource_sampler=mps_sampler,
        process_resource_sampler=lambda _started, _root: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
    )
    read_state = {"count": 0, "fail_first": True}

    def read_all(_lease):
        read_state["count"] += 1
        if read_state["fail_first"]:
            read_state["fail_first"] = False
            raise PersonalLocalLibrarySearchDenied("synthetic member verification failure")
        return fake_library, fake_members

    monkeypatch.setattr(executor, "_read_all", read_all)
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="member verification failure"):
        session.execute_authorized_query("find this", top_k=2, executor=executor)
    assert session.read_ledger_for_test()[-1]["payload"]["disposition"] == "FAILED_BEFORE_CONSTRUCTOR"
    assert not loader_calls

    if mps_observation == 10**20:
        with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_RESOURCE_LIMIT_EXCEEDED"):
            session.execute_authorized_query("find this", top_k=2, executor=executor)
        assert len(loader_calls) == 1
        assert resource_events.index("loader") < resource_events.index("mps-sample") < len(resource_events)
        return

    result = session.execute_authorized_query("find this", top_k=2, executor=executor)
    assert mps_observation in (None, 0)
    assert resource_events[0] == "loader"
    assert resource_events.index("mps-sample") > resource_events.index("loader")
    assert len(loader_calls) == 1
    assert runtime.queries == [("find this",)]
    assert read_state["count"] == 4
    assert [hit.occurrence_id for hit in result.hits] == [members[0].occurrence_id, members[1].occurrence_id]
    assert [hit.score for hit in result.hits] == [1.0, 0.0]
    assert all(hit.evidence_class == "MATCHED" and not hit.binding_eligible for hit in result.hits)
    outcomes = [
        entry["payload"]["disposition"]
        for entry in session.read_ledger_for_test()
        if entry["event"] == "OUTCOME"
    ]
    assert outcomes == ["FAILED_BEFORE_CONSTRUCTOR", "COMPLETED"]


def test_library_executor_five_members_preserves_window_ranking_ties_and_native_pts(
    monkeypatch, tmp_path,
):
    model_root, identity, profiles, compatibility, value = _setup_library_fixture(
        tmp_path, max_members=5, max_occurrences=5, query_budget=2, constructor_budget=2,
    )
    template = value["members"][0]
    member_dicts = [
        _clone_member_entry(template, idx + 1, window_count=count, custom_source=True)
        for idx, count in enumerate((5, 1, 1, 1, 1))
    ]
    session, members, fake_library = _init_library_session(
        member_dicts, compatibility, identity, value,
    )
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
    fake_members = _build_five_member_snapshots(members, member0_specs, other_specs)
    query_vec = np.zeros((1, 768), dtype=np.float32)
    query_vec[0, 0] = 1.0
    _, loader, mps_sampler, _, _ = _make_tracked_executor_harness(profiles[1], query_vec, 0)
    executor = PersonalLocalLibrarySearchExecutor(
        state_root=tmp_path, runtime_loader=loader,
        loader_request=_base_loader_request(model_root, identity, profiles),
        resource_sampler=mps_sampler,
        process_resource_sampler=lambda _s, _r: SimpleNamespace(peak_rss_bytes=1, temp_bytes=0),
    )
    monkeypatch.setattr(executor, "_read_all", lambda _lease: (fake_library, fake_members))

    top5 = session.execute_authorized_query("find moments", top_k=5, executor=executor)
    assert [hit.source_sha256 for hit in top5.hits] == [members[0].source_sha256] * 5

    all9 = session.execute_authorized_query("find moments", top_k=10, executor=executor)
    assert len(all9.hits) == 9
    assert [hit.occurrence_id for hit in all9.hits[5:]] == [
        members[1].occurrence_id, members[2].occurrence_id,
        members[3].occurrence_id, members[4].occurrence_id,
    ]
    assert [
        (hit.stream_index, hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den)
        for hit in all9.hits
    ] == [
        (s_idx, s_pts, e_pts, tb_n, tb_d)
        for s_idx, s_pts, e_pts, tb_n, tb_d, _ in (member0_specs + other_specs)
    ]
    assert all(hit.evidence_class == "MATCHED" and not hit.binding_eligible for hit in all9.hits)
