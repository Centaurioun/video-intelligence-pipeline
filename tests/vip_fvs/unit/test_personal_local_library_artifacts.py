from __future__ import annotations

import hashlib

import pytest

from test_ordinary_v2_output_evidence import _personal_local_attempt


def _persistent_reader_inputs(monkeypatch, tmp_path):
    from gate0.canonical_json import canonical_bytes
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs.personal_local_video import PersonalLocalCompletionReceipt

    result = _personal_local_attempt(monkeypatch, tmp_path, attempt_id="library-reader")
    old_paths, identity, _windows, startup, preview, consent, reservation, observed, attempt_root, contracts, _gate, _accounting = result
    paths = video_revision_paths(attempt_root, identity.video_generation_id, identity.video_revision_id)
    completion = contracts._pinned(PersonalLocalCompletionReceipt, {
        "schema_id": "vip.personal-local.completion.v1", "completion_id": "completion-library-reader",
        "consent_sha256": consent.sha256, "attempt_id": "library-reader",
        "terminal_disposition": "SUCCEEDED", "source_identity": preview.source_identity,
        "source_revision_id": preview.source_revision_id, "source_sha256": preview.source_sha256,
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "encoded_input_count": 2, "temporal_binding_sha256": preview.temporal_binding_sha256,
        "execution_accounting": {"physical_constructor_entries": 1, "build_encoding_attempts": 1,
                                  "build_encoding_successes": 1, "query_encoding_attempts": 1,
                                  "query_encoding_successes": 1, "persisted_window_count": 1,
                                  "elapsed_wall_clock_ms": 1000},
        "technical_commitments": preview.technical_commitments,
        "resource_observations": {"rss_bytes": None, "mps_driver_bytes": None,
                                   "temp_bytes": None, "classification": "UNAVAILABLE"},
    })
    completion_raw = completion.to_canonical_bytes()
    (attempt_root / "completion.json").write_bytes(completion_raw)
    (attempt_root / "terminal.json").write_bytes(canonical_bytes({
        "schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": "library-reader",
        "disposition": "SUCCEEDED", "reservation_sha256": reservation.sha256,
        "finished_at": "2026-12-12T12:02:00Z", "completion_sha256": completion.sha256,
    }))
    return {"_context": {
        "state_root": tmp_path / "output", "startup": startup, "completion": completion,
        "attempt_root": attempt_root,
    }, **{
        "paths": paths,
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "completion_raw": completion_raw,
        "expected_completion_sha256": hashlib.sha256(completion_raw).hexdigest(),
        "expected_artifact_inventory_sha256": observed.artifact_inventory_sha256,
        "startup_raw": startup.to_canonical_bytes(),
        "expected_startup_sha256": startup.sha256,
        "attempt_id": "library-reader",
        "expected_reservation_sha256": reservation.sha256,
    }}


def _reader_args(inputs):
    return {name: value for name, value in inputs.items() if name != "_context"}


def test_persistent_library_reader_requires_exact_read_bounds_type(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import read_persistent_personal_local_video_snapshot

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    with pytest.raises(ValueError, match="READ_BOUNDS"):
        read_persistent_personal_local_video_snapshot(**_reader_args(inputs), aggregate_read_bounds={})


def test_persistent_library_reader_enforces_actual_file_and_row_bounds(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_output_evidence import (
        OrdinaryV2OutputInspectionDenied,
        read_persistent_personal_local_video_snapshot,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryReadBounds

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    too_small = PersonalLocalLibraryReadBounds(1, 64, 1, 1, 1)
    with pytest.raises(OrdinaryV2OutputInspectionDenied, match="ARTIFACT_BYTES"):
        read_persistent_personal_local_video_snapshot(**_reader_args(inputs), aggregate_read_bounds=too_small)

    bounded = PersonalLocalLibraryReadBounds(2_000_000, 4_000_000, 1, 1, 2_000_000)
    snapshot, observed = read_persistent_personal_local_video_snapshot(
        **_reader_args(inputs), aggregate_read_bounds=bounded,
    )
    assert len(snapshot.records) == 1
    assert observed.persisted_window_count == 1


def test_verified_member_snapshot_publication_is_write_once_and_reopenable(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_artifacts import (
        publish_library_snapshot,
        read_library_snapshot,
        verify_library_member,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    member, compatibility = verify_library_member(
        state_root=inputs["_context"]["state_root"], generation_id=inputs["generation_id"],
        revision_id=inputs["revision_id"], startup_raw=inputs["startup_raw"],
        expected_startup_sha256=inputs["expected_startup_sha256"],
        completion_raw=inputs["completion_raw"],
        expected_completion_sha256=inputs["expected_completion_sha256"],
        attempt_id=inputs["attempt_id"],
        expected_reservation_sha256=inputs["expected_reservation_sha256"],
        preparation_bounds=bounds,
    )
    published = publish_library_snapshot(
        state_root=inputs["_context"]["state_root"], members=(member,), compatibility=compatibility,
        preparation_bounds=bounds,
    )
    duplicate = publish_library_snapshot(
        state_root=inputs["_context"]["state_root"], members=(member,), compatibility=compatibility,
        preparation_bounds=bounds,
    )
    reopened = read_library_snapshot(
        state_root=inputs["_context"]["state_root"], expected_snapshot_sha256=published.sha256,
        preparation_bounds=bounds,
    )
    assert duplicate.canonical_bytes == published.canonical_bytes
    assert reopened.sha256 == published.sha256
    assert reopened.members == (member,)
