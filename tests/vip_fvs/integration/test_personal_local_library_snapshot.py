from __future__ import annotations

from pathlib import Path
import sys

import pytest

_UNIT_DIR = str(Path(__file__).resolve().parents[1] / "unit")
if _UNIT_DIR not in sys.path:
    sys.path.insert(0, _UNIT_DIR)

from test_personal_local_library_artifacts import _persistent_reader_inputs


def _bounds():
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    return PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )


def _member_and_compatibility(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_artifacts import verify_library_member

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    member, compatibility = verify_library_member(
        state_root=inputs["_context"]["state_root"], generation_id=inputs["generation_id"],
        revision_id=inputs["revision_id"], startup_raw=inputs["startup_raw"],
        expected_startup_sha256=inputs["expected_startup_sha256"],
        completion_raw=inputs["completion_raw"], expected_completion_sha256=inputs["expected_completion_sha256"],
        attempt_id=inputs["attempt_id"], expected_reservation_sha256=inputs["expected_reservation_sha256"],
        preparation_bounds=_bounds(),
    )
    return inputs, member, compatibility


def test_corrupt_member_is_rejected_before_any_database_materialization(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot
    import persistent_local_index.video_persistence as persistence

    inputs, member, compatibility = _member_and_compatibility(monkeypatch, tmp_path)
    attempt_root = inputs["_context"]["attempt_root"]
    paths = persistence.video_revision_paths(attempt_root, inputs["generation_id"], inputs["revision_id"])
    original = paths.vectors.read_bytes()
    paths.vectors.write_bytes(bytes([original[0] ^ 0x01]) + original[1:])
    materialized = []

    def record_materialization(*args, **kwargs):
        materialized.append(True)
        return None

    monkeypatch.setattr(persistence, "_open_video_database_snapshot", record_materialization)
    with pytest.raises(ValueError, match="COMMITMENT_MISMATCH"):
        publish_library_snapshot(
            state_root=inputs["_context"]["state_root"], members=(member,),
            compatibility=compatibility, preparation_bounds=_bounds(),
        )
    assert materialized == []


def test_reopening_missing_snapshot_namespace_is_read_only(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_artifacts import read_library_snapshot

    inputs, _member, _compatibility = _member_and_compatibility(monkeypatch, tmp_path)
    root = inputs["_context"]["state_root"]
    with pytest.raises(FileNotFoundError):
        read_library_snapshot(
            state_root=root, expected_snapshot_sha256="a" * 64,
            preparation_bounds=_bounds(),
        )
    assert not (root / "library-snapshots-v1").exists()


def test_two_member_snapshot_session_reopens_without_rebuilding_and_refuses_stale_or_incompatible_inputs(
    monkeypatch, tmp_path,
):
    """Generated producer evidence survives session closure and is reused by a fresh query session."""
    from dataclasses import replace
    import hashlib
    import json
    from pathlib import Path
    from types import SimpleNamespace
    import importlib.util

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

    search_helper_spec = importlib.util.spec_from_file_location(
        "_vip_a12_personal_local_library_search_fixture",
        Path(__file__).with_name("test_personal_local_library_search.py"),
    )
    assert search_helper_spec is not None and search_helper_spec.loader is not None
    search_helper = importlib.util.module_from_spec(search_helper_spec)
    search_helper_spec.loader.exec_module(search_helper)
    _make_member = search_helper._make_member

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
        preparation_bounds=_bounds(),
    )
    reopened_snapshot = read_library_snapshot(
        state_root=root, expected_snapshot_sha256=snapshot.sha256, preparation_bounds=_bounds(),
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
    import importlib.util
    from dataclasses import replace
    from pathlib import Path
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

    search_helper_spec = importlib.util.spec_from_file_location(
        "_vip_a12_helper", Path(__file__).with_name("test_personal_local_library_search.py"),
    )
    assert search_helper_spec is not None and search_helper_spec.loader is not None
    search_helper = importlib.util.module_from_spec(search_helper_spec)
    search_helper_spec.loader.exec_module(search_helper)

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    profile = profiles[1]
    vector = np.zeros(profile.dimension, dtype=np.float32)
    vector[0] = 1.0
    root = tmp_path / "output"
    member, compatibility, _st, _comp, _term = search_helper._make_member(
        monkeypatch, tmp_path, attempt_id="a12-cold-1", occurrence_id="a12-cold-occ",
        profile=profile, vector=vector,
    )
    snapshot = publish_library_snapshot(
        state_root=root, members=(member,), compatibility=compatibility, preparation_bounds=_bounds(),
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
        state_root=root, expected_snapshot_sha256=snapshot.sha256, preparation_bounds=_bounds(),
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
