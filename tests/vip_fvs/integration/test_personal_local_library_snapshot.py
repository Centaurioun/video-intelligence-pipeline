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
