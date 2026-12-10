"""Closed one-run authorization boundary for LOCAL_EXPLORATORY."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pytest


_QUERY = "Bale barında egzersiz yapan dansçıyı bul."
_NOW = "2026-12-10T12:00:00Z"


def _local_record():
    from test_eg2_candidate_identity import _record

    record = _record()
    query_sha256 = hashlib.sha256(_QUERY.encode("utf-8")).hexdigest()
    command = [
        record["lexical_interpreter"], "-m", "vip_fvs.local_exploratory",
        "--manifest", "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/workload.json",
        "--binding", "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/binding.json",
        "--grant", "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/grant.json",
        "--preflight", "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/preflight.json",
        "--receipt", "/Users/yusuf/VIP-Workspace/evidence/vip07_r223/receipt.json",
        "--qualification-binding", "/Users/yusuf/VIP-Workspace/evidence/vip07_r223/binding.json",
    ]
    record.update({
        "schema_id": "vip07.eg2-local-exploratory-binding.v1",
        "task_id": "VIP07-R251-ISOLATED-LOCAL-EXPLORATORY-EXECUTION",
        "campaign_id": "vip07-r251-local-exploratory-001",
        "operational_scope": "LOCAL_EXPLORATORY",
        "resource_ceilings": {
            "max_model_loads": 1,
            "max_encoded_inputs": 4,
            "max_wall_clock_seconds": 180,
            "max_rss_bytes": 8 * 1024**3,
            "max_mps_driver_bytes": 12 * 1024**3,
            "max_temp_bytes": 32 * 1024**2,
        },
        "command": command,
        "output_root": "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/attempt-001",
        "attempt_id": "r251-attempt-001",
        "exploratory_execution": {
            "source": {
                "source_id": "R246-S07",
                "source_revision_id": "revision-s07-001",
                "source_sha256": "5" * 64,
                "authorization_ref": "R249-OWNER-SOURCE-RIGHTS",
            },
            "workload": {
                "manifest_sha256": "6" * 64,
                "workload_sha256": "7" * 64,
                "query": _QUERY,
                "query_sha256": query_sha256,
                "windows_sha256": "8" * 64,
            },
            "execution": {
                "command": command,
                "configuration_sha256": "9" * 64,
                "runtime_identity": record["runtime_identity"],
                "attempt_id": "r251-attempt-001",
                "preflight_sha256": "a" * 64,
            },
            "authorization": {
                "owner_permission_ref": "R249-OWNER-SOURCE-RIGHTS",
                "architect_directive_id": "R252-ONE-RUN-LOCAL-EXPLORATORY-GRANT",
            },
            "handling": {
                "evidence_namespace": "/Users/yusuf/VIP-Workspace/evidence/vip07_r251/attempt-001",
                "retention_until": "2026-12-24T00:00:00Z",
                "network_access": False,
                "admission": "NONE",
            },
        },
    })
    from vip_fvs.eg2_candidate_identity import local_exploratory_configuration_sha256

    record["exploratory_execution"]["execution"]["configuration_sha256"] = (
        local_exploratory_configuration_sha256(record)
    )
    return record


def _expected_values(record):
    expected = {key: value for key, value in record.items() if key != "exploratory_execution"}
    for section, values in record["exploratory_execution"].items():
        for key, value in values.items():
            expected[f"exploratory_execution.{section}.{key}"] = value
    return expected


def _grant_payload(binding, *, test_only=False, expires_at="2026-12-10T13:00:00Z"):
    record = binding.canonical_record()
    return {
        "schema_id": "vip07.local-exploratory-one-run-grant.v1",
        "grant_id": "r252-attempt-001-grant",
        "directive_id": "R252-ONE-RUN-LOCAL-EXPLORATORY-GRANT",
        "owner_permission_ref": record["exploratory_execution"]["authorization"]["owner_permission_ref"],
        "classification": "LOCAL_EXPLORATORY",
        "test_only": test_only,
        "binding_sha256": binding.sha256,
        "source_sha256": record["exploratory_execution"]["source"]["source_sha256"],
        "source_revision_id": record["exploratory_execution"]["source"]["source_revision_id"],
        "workload_sha256": record["exploratory_execution"]["workload"]["workload_sha256"],
        "manifest_sha256": record["exploratory_execution"]["workload"]["manifest_sha256"],
        "query_sha256": record["exploratory_execution"]["workload"]["query_sha256"],
        "attempt_id": record["attempt_id"],
        "evidence_namespace": record["exploratory_execution"]["handling"]["evidence_namespace"],
        "command_sha256": hashlib.sha256(json.dumps(
            record["command"], separators=(",", ":"), ensure_ascii=True,
        ).encode("ascii")).hexdigest(),
        "configuration_sha256": record["exploratory_execution"]["execution"]["configuration_sha256"],
        "runtime_identity": record["runtime_identity"],
        "resource_ceilings": record["resource_ceilings"],
        "valid_from": "2026-12-10T11:00:00Z",
        "expires_at": expires_at,
    }


def _grant_bytes(binding, **kwargs):
    payload = _grant_payload(binding, **kwargs)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def test_local_exploratory_binding_has_a_distinct_closed_schema_and_scope():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, local_exploratory_configuration_sha256,
    )

    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    assert binding.sha256 != hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    ).hexdigest()
    record["exploratory_execution"]["authorization"]["unexpected"] = "must refuse"
    with pytest.raises(ValueError, match="SCHEMA_FIELDS|EXPLORATORY"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_local_exploratory_binding_refuses_any_nonapproved_command_entrypoint():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    record = _local_record()
    unapproved = [record["lexical_interpreter"], "-c", "print('unbound execution')"]
    record["command"] = unapproved
    record["exploratory_execution"]["execution"]["command"] = unapproved
    with pytest.raises(ValueError, match="EXPLORATORY_COMMAND"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_local_exploratory_binding_refuses_duplicate_or_extra_cli_arguments():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, local_exploratory_configuration_sha256,
    )

    record = _local_record()
    command = [*record["command"], "--binding", "/tmp/alternate-binding.json"]
    record["command"] = command
    record["exploratory_execution"]["execution"]["command"] = command
    record["exploratory_execution"]["execution"]["configuration_sha256"] = (
        local_exploratory_configuration_sha256(record)
    )
    with pytest.raises(ValueError, match="EXPLORATORY_COMMAND"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_local_exploratory_binding_refuses_configuration_hash_not_derived_from_scope():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding

    record = _local_record()
    record["exploratory_execution"]["execution"]["configuration_sha256"] = "f" * 64
    with pytest.raises(ValueError, match="EXPLORATORY_CONFIGURATION_DIGEST"):
        EG2CandidatePrecallBinding.from_mapping(record)


def test_missing_exploratory_grant_refuses_before_loader_boundary():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, validate_trusted_precall_binding,
    )

    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    constructor = []
    with pytest.raises(ValueError, match="LOCAL_EXPLORATORY_AUTHORIZATION_UNAVAILABLE"):
        validate_trusted_precall_binding(
            binding, expected_digest=binding.sha256, expected_values=_expected_values(record),
            before_load=lambda: constructor.append("called"),
        )
    assert constructor == []


def test_changed_exploratory_binding_value_refuses_before_loader_boundary():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, validate_trusted_precall_binding,
    )

    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected = _expected_values(record)
    expected["exploratory_execution.workload.query_sha256"] = "f" * 64
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_MISMATCH"):
        validate_trusted_precall_binding(
            binding, expected_digest=binding.sha256, expected_values=expected,
        )


def test_test_only_grant_cannot_be_promoted_to_local_exploratory_authority():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
    from vip_fvs.local_exploratory import verify_local_exploratory_grant

    binding = EG2CandidatePrecallBinding.from_mapping(_local_record())
    raw = _grant_bytes(binding, test_only=True)
    with pytest.raises(ValueError, match="TEST_ONLY|NONQUALIFYING"):
        verify_local_exploratory_grant(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(), binding=binding,
        )


def test_grant_digest_and_source_workload_command_identity_substitutions_refuse():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, local_exploratory_configuration_sha256,
    )
    from vip_fvs.local_exploratory import verify_local_exploratory_grant

    original = EG2CandidatePrecallBinding.from_mapping(_local_record())
    raw = _grant_bytes(original)
    with pytest.raises(ValueError, match="DIGEST_MISMATCH"):
        verify_local_exploratory_grant(
            raw, expected_sha256="f" * 64, binding=original,
        )

    changed_record = original.canonical_record()
    changed_record["exploratory_execution"]["workload"]["query"] += " modified"
    changed_record["exploratory_execution"]["workload"]["query_sha256"] = hashlib.sha256(
        changed_record["exploratory_execution"]["workload"]["query"].encode("utf-8")
    ).hexdigest()
    changed_record["exploratory_execution"]["execution"]["configuration_sha256"] = (
        local_exploratory_configuration_sha256(changed_record)
    )
    changed = EG2CandidatePrecallBinding.from_mapping(changed_record)
    with pytest.raises(ValueError, match="SCOPE_MISMATCH"):
        verify_local_exploratory_grant(
            raw, expected_sha256=hashlib.sha256(raw).hexdigest(), binding=changed,
        )


def test_local_exploratory_binding_cannot_enter_actual_pilot_release_scope():
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding, operational_release_scope

    binding = EG2CandidatePrecallBinding.from_mapping(_local_record())
    with pytest.raises(ValueError, match="EG2_OPERATIONAL_RELEASE_UNAVAILABLE"):
        with operational_release_scope(
            binding, status_revalidator=lambda: object(), consume_reservation=lambda _proof: True,
            now_utc=lambda: datetime(2026, 12, 10, 12, tzinfo=timezone.utc),
        ):
            pytest.fail("exploratory classification entered the operational release scope")


def test_grant_expiry_is_checked_at_scope_entry_and_preload():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, local_exploratory_scope,
        validate_trusted_precall_binding,
    )
    from vip_fvs.local_exploratory import verify_local_exploratory_grant

    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    raw = _grant_bytes(binding, expires_at="2026-12-10T11:59:59Z")
    grant = verify_local_exploratory_grant(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), binding=binding,
    )
    with pytest.raises(ValueError, match="EXPIRED"):
        with local_exploratory_scope(binding, grant, now_utc=lambda: datetime(2026, 12, 10, 12, tzinfo=timezone.utc)):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=_expected_values(record),
            )


def test_one_run_authority_is_consumed_before_loader_and_never_refunded():
    from vip_fvs.eg2_candidate_identity import (
        EG2CandidatePrecallBinding, local_exploratory_scope,
        validate_trusted_precall_binding,
    )
    from vip_fvs.local_exploratory import verify_local_exploratory_grant

    record = _local_record()
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    raw = _grant_bytes(binding)
    grant = verify_local_exploratory_grant(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(), binding=binding,
    )
    constructor = []
    with pytest.raises(ValueError, match="CONSUMED"):
        with local_exploratory_scope(binding, grant, now_utc=lambda: datetime(2026, 12, 10, 12, tzinfo=timezone.utc)):
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=_expected_values(record),
                before_load=lambda: constructor.append("constructor-failed"),
            )
            assert constructor == ["constructor-failed"]
            validate_trusted_precall_binding(
                binding, expected_digest=binding.sha256, expected_values=_expected_values(record),
            )
    assert constructor == ["constructor-failed"]


def _synthetic_windows(profile, source_sha256):
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    windows = []
    for ordinal in range(3):
        start_pts = 90_000 + ordinal * 90_000
        frames = tuple(
            OrderedVideoFrame(
                frame_id=f"fixture-w{ordinal}-f{frame_index}",
                pts=start_pts + frame_index * 5_000,
                decoded_input_sha256=hashlib.sha256(f"fixture:{ordinal}:{frame_index}".encode()).hexdigest(),
                payload=None,
            )
            for frame_index in range(8)
        )
        windows.append(OrderedVideoWindow(
            source_sha256=source_sha256, stream_index=0, start_pts=start_pts,
            end_pts_exclusive=start_pts + 45_000, timebase_num=1, timebase_den=30_000,
            construction_id=profile.window_construction_id,
            sampling_policy_id=profile.sampling_policy_id,
            sampling_policy_version=profile.sampling_policy_version,
            frames=frames,
        ))
    return tuple(windows)


def test_ephemeral_ranking_returns_all_three_attributed_windows_in_score_order():
    from test_video_retrieval import _profile
    from vip_fvs.local_exploratory import rank_local_exploratory_windows

    record = _local_record()
    profile = _profile()
    source = record["exploratory_execution"]["source"]
    windows = _synthetic_windows(profile, source["source_sha256"])
    vectors = np.asarray(
        [[0.0, 1.0], [0.8, 0.6], [1.0, 0.0]], dtype="float32",
    )
    query = np.asarray([1.0, 0.0], dtype="float32")

    result = rank_local_exploratory_windows(
        query=_QUERY, query_vector=query, video_vectors=vectors, windows=windows,
        profile=profile, binding_record=record,
    )

    assert result.classification == "LOCAL_EXPLORATORY"
    assert result.operational_admission == "NONE"
    assert result.production_qualified is False
    assert result.ground_truth == "NOT_ESTABLISHED"
    assert [hit.rank for hit in result.hits] == [1, 2, 3]
    assert [hit.start_pts for hit in result.hits] == [windows[2].start_pts, windows[1].start_pts, windows[0].start_pts]
    assert all(hit.source_id == "R246-S07" and hit.timebase_den == 30_000 for hit in result.hits)
    assert all(hit.semantic_relevance == "NOT_OBSERVED" for hit in result.hits)


def test_ephemeral_ranking_refuses_window_metadata_outside_frozen_source_contract():
    from dataclasses import replace

    from test_video_retrieval import _profile
    from vip_fvs.local_exploratory import rank_local_exploratory_windows

    record = _local_record()
    profile = _profile()
    source_sha256 = record["exploratory_execution"]["source"]["source_sha256"]
    windows = list(_synthetic_windows(profile, source_sha256))
    windows[1] = replace(windows[1], source_sha256="d" * 64)
    with pytest.raises(ValueError, match="LOCAL_EXPLORATORY_WINDOW_IDENTITY_INVALID"):
        rank_local_exploratory_windows(
            query=_QUERY, query_vector=np.asarray([1.0, 0.0], dtype="float32"),
            video_vectors=np.asarray([[1.0, 0.0]] * 3, dtype="float32"),
            windows=tuple(windows), profile=profile, binding_record=record,
        )


def test_budgeted_fixture_encodes_exactly_four_inputs_and_stops_before_fifth():
    import numpy as np

    from test_video_retrieval import _profile
    from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits, EG2ResourceSnapshot
    from vip_fvs.local_exploratory import _budgeted_local_encodings

    profile = _profile()
    windows = _synthetic_windows(profile, "5" * 64)
    calls = []

    class VideoRuntime:
        def encode_video_windows(self, inputs):
            calls.append(("video", len(inputs)))
            return SimpleNamespace(vectors=np.asarray([[0.0, 1.0], [0.8, 0.6], [1.0, 0.0]], dtype="float32"))

    class PointRuntime:
        def embed_texts(self, inputs):
            calls.append(("text", len(inputs)))
            return np.asarray([[1.0, 0.0]], dtype="float32")

    session = EG2QualificationSession(
        EG2ResourceLimits(max_model_loads=1, max_encoded_inputs=4), campaign_id="fixture-r251",
    )
    session.execute_model_load(lambda: "test-only-runtime")
    query_vector, video_vectors = _budgeted_local_encodings(
        session=session, point_runtime=PointRuntime(), video_runtime=VideoRuntime(),
        windows=windows, query=_QUERY,
        resource_sampler=lambda: EG2ResourceSnapshot(0.0, 0, 0, 0, 0),
    )
    assert query_vector.tolist() == [1.0, 0.0]
    assert video_vectors.shape == (3, 2)
    assert calls == [("video", 3), ("text", 1)]
    assert session.model_loads == 1
    assert session.encoded_inputs == 4

    with pytest.raises(ValueError, match="EG2_INPUT_BUDGET_EXCEEDED"):
        session.execute_operation("text", 1, lambda: calls.append(("unexpected", 1)))
    assert session.terminal_stopped is True
    assert calls == [("video", 3), ("text", 1)]


def test_second_fixture_model_load_exhausts_campaign_without_invocation():
    from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits

    session = EG2QualificationSession(
        EG2ResourceLimits(max_model_loads=1, max_encoded_inputs=4), campaign_id="fixture-r251-load-limit",
    )
    calls = []
    session.execute_model_load(lambda: calls.append("first"))
    with pytest.raises(ValueError, match="EG2_MODEL_LOAD_LIMIT_EXCEEDED"):
        session.execute_model_load(lambda: calls.append("second"))
    assert calls == ["first"]
    assert session.terminal_stopped is True
    assert session.model_loads == 1


def test_failed_fixture_encoder_is_terminal_and_consumes_reserved_input():
    from test_video_retrieval import _profile
    from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits, EG2ResourceSnapshot
    from vip_fvs.local_exploratory import _budgeted_local_encodings

    session = EG2QualificationSession(
        EG2ResourceLimits(max_model_loads=1, max_encoded_inputs=4), campaign_id="fixture-r251-failed",
    )
    windows = _synthetic_windows(_profile(), "5" * 64)
    calls = []

    class BrokenVideoRuntime:
        def encode_video_windows(self, _inputs):
            calls.append("video")
            raise RuntimeError("synthetic encoder failure")

    with pytest.raises(RuntimeError, match="synthetic encoder failure"):
        _budgeted_local_encodings(
            session=session, point_runtime=object(), video_runtime=BrokenVideoRuntime(),
            windows=windows, query=_QUERY,
            resource_sampler=lambda: EG2ResourceSnapshot(0.0, 0, 0, 0, 0),
        )
    assert calls == ["video"]
    assert session.encoded_inputs == 3
    assert session.terminal_stopped is True
    assert session.stop_reason == "EG2_OPERATION_FAILED:RuntimeError"
