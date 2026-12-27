from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

_UNIT_DIR = str(Path(__file__).resolve().parents[1] / "unit")
if _UNIT_DIR not in sys.path:
    sys.path.insert(0, _UNIT_DIR)

from gate0.canonical_json import canonical_bytes
from test_ordinary_v2_output_evidence import _personal_local_attempt
from test_personal_local_library_session import _authorization


def _bounds():
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    return PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=1_000_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=10,
        max_result_candidates=10, max_vector_bytes=20_000,
    )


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
    import pytest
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
    import pytest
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
