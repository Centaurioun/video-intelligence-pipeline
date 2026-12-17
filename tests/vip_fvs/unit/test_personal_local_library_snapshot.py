from __future__ import annotations

import hashlib

import pytest
from gate0.canonical_json import canonical_bytes


def _digest(marker: str) -> str:
    return hashlib.sha256(marker.encode()).hexdigest()


def _member(attempt: str = "attempt-a", *, occurrence: str = "occ-a") -> dict[str, object]:
    workload = _digest("workload-" + attempt)
    startup_config = {"schema_id": "vip.personal-local.startup.v1",
                      "workload_manifest_sha256": workload, "output_root": "/library"}
    inventory = {
        "manifest.json": _digest("manifest"),
        "index.sqlite": _digest("database"),
        "vectors.f32": _digest("vectors"),
        "committed-mirror.json": _digest("mirror"),
        "finalization-intent.json": _digest("intent"),
        "seal-receipt.json": _digest("seal"),
    }
    reservation = _digest("reservation-" + attempt)
    temporal = _digest("temporal-" + attempt)
    completion_record = {"schema_id": "vip.personal-local.completion.v1", "attempt_id": attempt,
                         "terminal_disposition": "SUCCEEDED", "workload_manifest_sha256": workload,
                         "artifact_inventory_sha256": hashlib.sha256(canonical_bytes({
                             "manifest": inventory["manifest.json"], "database": inventory["index.sqlite"],
                             "vectors": inventory["vectors.f32"], "committed_mirror": inventory["committed-mirror.json"],
                             "finalization_intent": inventory["finalization-intent.json"],
                             "seal": inventory["seal-receipt.json"],
                         })).hexdigest(),
                         "source_identity": occurrence, "source_revision_id": "revision-" + attempt,
                         "source_sha256": _digest("source-bytes"),
                         "temporal_binding_sha256": temporal}
    completion_sha = hashlib.sha256(canonical_bytes(completion_record)).hexdigest()
    finished = "2026-12-12T12:00:00Z"
    terminal = {"schema_id": "vip.personal-local.attempt-terminal.v1", "attempt_id": attempt,
                "disposition": "SUCCEEDED", "reservation_sha256": reservation,
                "finished_at": finished, "completion_sha256": completion_sha}
    return {
        "attempt_id": attempt,
        "video_generation_id": _digest("generation-" + attempt),
        "video_revision_id": "6b843f6e-e3c4-4a8e-89e1-31a1bb4c7079",
        "startup_sha256": hashlib.sha256(canonical_bytes(startup_config)).hexdigest(),
        "startup_config": startup_config,
        "workload_manifest_sha256": workload,
        "reservation_sha256": reservation,
        "completion_sha256": completion_sha,
        "completion_record": completion_record,
        "terminal_sha256": hashlib.sha256(canonical_bytes(terminal)).hexdigest(),
        "finished_at": finished,
        "artifact_inventory": inventory,
        "artifact_sizes": {
            "manifest.json": 100,
            "index.sqlite": 200,
            "vectors.f32": 8,
            "committed-mirror.json": 80,
            "finalization-intent.json": 90,
            "seal-receipt.json": 110,
        },
        "occurrence_id": occurrence,
        "source_revision_id": "revision-" + attempt,
        "source_sha256": _digest("source-bytes"),
        "temporal_binding_sha256": temporal,
        "persisted_window_count": 1,
    }


def _compatibility() -> dict[str, object]:
    return {
        "video_space_id": "vip.video-space.v1",
        "runtime_identity": "runtime-v1",
        "profile_fingerprint": _digest("profile"),
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": "model-v1",
        "processor_identity": "processor-v1",
        "encoder_contract": "encoder-v1",
        "d01_fingerprint": _digest("d01"),
        "semantic_space_id": "semantic-v1",
        "dimension": 2,
        "dtype": "<f4",
        "normalization_tolerance": 1e-5,
        "window_construction": {"id": "window-v1"},
        "sampling_policy": {"id": "sample-v1", "version": 1},
        "preprocessing": {"id": "preprocess-v1"},
        "stream_selection": {"id": "stream-v1"},
        "source_time_policy": {"id": "pts-v1"},
    }


def test_library_snapshot_is_canonical_closed_and_digest_bound():
    from vip_fvs.personal_local_library_snapshot import (
        LibraryMemberRef,
        PersonalLocalLibraryPreparationBounds,
        VideoWindowCompatibility,
        create_library_snapshot,
        read_library_snapshot_document,
    )

    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=3,
        max_manifest_bytes=20_000,
        max_member_artifact_bytes=8192,
        max_total_artifact_bytes=16384,
        max_window_rows=20,
        max_result_candidates=20,
        max_vector_bytes=4096,
    )
    members = (LibraryMemberRef.from_dict(_member("attempt-b", occurrence="occ-b")),
               LibraryMemberRef.from_dict(_member("attempt-a", occurrence="occ-a")))
    compatibility = VideoWindowCompatibility.from_dict(_compatibility())

    snapshot = create_library_snapshot(members, compatibility, bounds=bounds)
    raw = snapshot.to_canonical_bytes()
    reopened = read_library_snapshot_document(raw, expected_sha256=snapshot.sha256, bounds=bounds)

    assert tuple(member.attempt_id for member in reopened.members) == ("attempt-a", "attempt-b")
    assert reopened.sha256 == hashlib.sha256(raw).hexdigest()
    assert reopened.to_canonical_bytes() == raw
    assert reopened.compatibility == compatibility


@pytest.mark.parametrize("change", [
    {"unexpected": True},
    {"attempt_id": ""},
])
def test_library_member_ref_rejects_open_or_invalid_identity(change):
    from vip_fvs.personal_local_library_snapshot import LibraryMemberRef

    payload = _member()
    payload.update(change)
    with pytest.raises((TypeError, ValueError)):
        LibraryMemberRef.from_dict(payload)


def test_snapshot_rejects_noncanonical_bytes_and_duplicate_occurrence():
    from vip_fvs.personal_local_library_snapshot import (
        LibraryMemberRef,
        PersonalLocalLibraryPreparationBounds,
        VideoWindowCompatibility,
        create_library_snapshot,
        read_library_snapshot_document,
    )

    bounds = PersonalLocalLibraryPreparationBounds(3, 20_000, 8192, 16384, 20, 20, 4096)
    first = LibraryMemberRef.from_dict(_member("attempt-a", occurrence="same-occurrence"))
    second_payload = _member("attempt-b", occurrence="same-occurrence")
    second = LibraryMemberRef.from_dict(second_payload)
    with pytest.raises(ValueError, match="OCCURRENCE"):
        create_library_snapshot((first, second), VideoWindowCompatibility.from_dict(_compatibility()),
                                bounds=bounds)

    snapshot = create_library_snapshot((first,), VideoWindowCompatibility.from_dict(_compatibility()),
                                       bounds=bounds)
    raw = snapshot.to_canonical_bytes()
    with pytest.raises(ValueError, match="CANONICAL"):
        read_library_snapshot_document(raw + b" ", expected_sha256=hashlib.sha256(raw + b" ").hexdigest(),
                                       bounds=bounds)


@pytest.mark.parametrize("field,value", [
    ("max_members", 0),
    ("max_window_rows", -1),
    ("max_vector_bytes", True),
])
def test_preparation_bounds_require_positive_finite_exact_integers(field, value):
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    kwargs = dict(max_members=3, max_manifest_bytes=20_000, max_member_artifact_bytes=8192,
                  max_total_artifact_bytes=16384, max_window_rows=20,
                  max_result_candidates=20, max_vector_bytes=4096)
    kwargs[field] = value
    with pytest.raises((TypeError, ValueError)):
        PersonalLocalLibraryPreparationBounds(**kwargs)
