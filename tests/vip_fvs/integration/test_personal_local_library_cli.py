from __future__ import annotations

import json

from test_personal_local_library_artifacts import _persistent_reader_inputs


def _bounds():
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    return PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )


def _published_snapshot(monkeypatch, tmp_path):
    from vip_fvs.personal_local_library_artifacts import publish_library_snapshot

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    from vip_fvs.personal_local_library_artifacts import verify_library_member
    member, compatibility = verify_library_member(
        state_root=inputs["_context"]["state_root"], generation_id=inputs["generation_id"],
        revision_id=inputs["revision_id"], startup_raw=inputs["startup_raw"],
        expected_startup_sha256=inputs["expected_startup_sha256"],
        completion_raw=inputs["completion_raw"],
        expected_completion_sha256=inputs["expected_completion_sha256"],
        attempt_id=inputs["attempt_id"], expected_reservation_sha256=inputs["expected_reservation_sha256"],
        preparation_bounds=_bounds(),
    )
    snapshot = publish_library_snapshot(
        state_root=inputs["_context"]["state_root"], members=(member,), compatibility=compatibility,
        preparation_bounds=_bounds(),
    )
    return inputs["_context"]["state_root"], snapshot, member


def test_cli_preview_reopens_exact_snapshot_and_displays_identity_and_retention(
    monkeypatch, tmp_path, capsys,
):
    from vip_fvs.cli_personal_local_library import main

    root, snapshot, member = _published_snapshot(monkeypatch, tmp_path)
    assert main([
        "preview", "--state-root", str(root), "--snapshot-sha256", snapshot.sha256,
        "--max-members", "2", "--max-manifest-bytes", "100000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "5", "--max-result-candidates", "5", "--max-vector-bytes", "2000000",
    ]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["snapshot_sha256"] == snapshot.sha256
    assert "members" not in output
    assert output["display_members"][0]["attempt_id"] == member.attempt_id
    assert output["display_members"][0]["occurrence_id"] == member.occurrence_id
    assert output["display_members"][0]["source_revision_id"] == member.source_revision_id
    assert output["display_members"][0]["retention_expires_at"].endswith("Z")


def test_cli_preview_refuses_changed_snapshot_before_showing_members(monkeypatch, tmp_path, capsys):
    from vip_fvs.cli_personal_local_library import main

    root, snapshot, _member = _published_snapshot(monkeypatch, tmp_path)
    assert main([
        "preview", "--state-root", str(root), "--snapshot-sha256", "0" * 64,
        "--max-members", "2", "--max-manifest-bytes", "100000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "5", "--max-result-candidates", "5", "--max-vector-bytes", "2000000",
    ]) == 2
    captured = capsys.readouterr()
    assert "library-snapshots-v1" in captured.err
    assert captured.out == ""


def test_cli_publish_verifies_member_artifact_before_write_once_publication(monkeypatch, tmp_path, capsys):
    from vip_fvs.cli_personal_local_library import main

    inputs = _persistent_reader_inputs(monkeypatch, tmp_path)
    state_root = inputs["_context"]["state_root"]
    startup_path = tmp_path / "startup.json"
    completion_path = tmp_path / "completion.json"
    startup_path.write_bytes(inputs["startup_raw"])
    completion_path.write_bytes(inputs["completion_raw"])
    manifest_path = tmp_path / "members.json"
    manifest_path.write_text(json.dumps({
        "schema_id": "vip.personal-local.library-member-inputs.v1",
        "members": [{
            "generation_id": inputs["generation_id"], "revision_id": inputs["revision_id"],
            "startup_record": str(startup_path), "startup_sha256": inputs["expected_startup_sha256"],
            "completion_record": str(completion_path),
            "completion_sha256": inputs["expected_completion_sha256"],
            "attempt_id": inputs["attempt_id"],
            "reservation_sha256": inputs["expected_reservation_sha256"],
        }],
    }), encoding="utf-8")
    assert main([
        "publish", "--state-root", str(state_root), "--members-manifest", str(manifest_path),
        "--max-members", "2", "--max-manifest-bytes", "100000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "5", "--max-result-candidates", "5", "--max-vector-bytes", "2000000",
    ]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["member_count"] == 1
    assert "state_root" not in output
    assert output["snapshot_sha256"]
    assert (state_root / "library-snapshots-v1" / f"{output['snapshot_sha256']}.json").is_file()


def test_cli_query_requires_digest_bound_existing_authorization(monkeypatch, tmp_path, capsys):
    from vip_fvs.cli_personal_local_library import main

    root, snapshot, _member = _published_snapshot(monkeypatch, tmp_path)
    auth_path = tmp_path / "authorization.json"
    auth_path.write_text("{}", encoding="utf-8")
    identity_path = tmp_path / "identity.json"
    identity_path.write_text("{}", encoding="utf-8")
    assert main([
        "query", "--state-root", str(root), "--snapshot-sha256", snapshot.sha256,
        "--max-members", "2", "--max-manifest-bytes", "100000",
        "--max-member-artifact-bytes", "2000000", "--max-total-artifact-bytes", "4000000",
        "--max-window-rows", "5", "--max-result-candidates", "5", "--max-vector-bytes", "2000000",
        "--authorization-record", str(auth_path), "--authorization-sha256", "0" * 64,
        "--query", "find a moment", "--model-root", str(tmp_path),
        "--direct-modality-identity", str(identity_path), "--processor-digest", "a" * 64,
        "--model-revision", "r1", "--weights-sha256", "b" * 64,
    ]) == 2
    assert "LIBRARY_AUTHORIZATION_DIGEST_MISMATCH" in capsys.readouterr().err
    assert not (root / "library-search-sessions-v1").exists()
