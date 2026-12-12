from __future__ import annotations

import hashlib
import io
import json

from PIL import Image


def _cli_fixture(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )
    from vip_fvs.personal_local_video import (
        PersonalLocalStartupConfig, preview_personal_local_video_workload,
    )
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_ordinary_v2_build import _prepared_workload_mapping
    from test_personal_local_video import _pinned, _preview_payload

    image = Image.new("RGB", (2, 2), (12, 34, 56))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    artifact_bytes = buffer.getvalue()
    workload_mapping = _prepared_workload_mapping(frame_artifact_bytes=artifact_bytes)
    workload_raw = canonical_bytes(workload_mapping)
    workload_sha = hashlib.sha256(workload_raw).hexdigest()
    pts_sha = ordinary_v2_pts_timebase_sha256(workload_mapping)
    artifact_root = tmp_path / "artifacts"
    (artifact_root / "frames").mkdir(parents=True)
    (artifact_root / "frames" / "frame-0.png").write_bytes(artifact_bytes)
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=workload_sha,
        expected_pts_timebase_evidence_sha256=pts_sha,
    )

    _record, model_root, direct_identity, _profiles, _window, _video_identity = (
        _fixed_fake_runtime_inputs(tmp_path)
    )
    startup_payload = _preview_payload()
    output_root = tmp_path / "local-output"
    startup_payload.update({
        "workload_manifest_sha256": workload_sha,
        "model_root": str(model_root), "output_root": str(output_root),
        "attempt_namespace": "attempts", "max_wall_clock_seconds": 60,
        "resource_ceilings": {"max_rss_bytes": 10**9, "max_mps_driver_bytes": 10**9,
                              "max_temp_bytes": 10**9, "max_encoded_inputs": 12,
                              "max_constructors": 1},
    })
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": workload_sha,
        "application_identity": startup_payload["application_identity"],
        "runtime_identity": startup_payload["runtime_identity"],
        "technical_commitments": startup_payload["technical_commitments"],
        "model_root": startup_payload["model_root"], "output_root": startup_payload["output_root"],
        "attempt_namespace": startup_payload["attempt_namespace"],
        "max_wall_clock_seconds": startup_payload["max_wall_clock_seconds"],
        "resource_ceilings": startup_payload["resource_ceilings"],
        "retention_policy": startup_payload["retention_policy"],
    })
    preview = preview_personal_local_video_workload(
        workload=workload, artifact_root=artifact_root, startup=startup,
        expected_workload_sha256=workload_sha,
        expected_pts_timebase_evidence_sha256=pts_sha,
        query="find the blue door", top_k=3, preview_id="cli-preview-1",
        expected_startup_sha256=startup.sha256,
    )
    return {
        "workload": workload_raw, "workload_sha": workload_sha, "pts_sha": pts_sha,
        "artifact_root": artifact_root, "startup": startup, "preview": preview,
        "direct_identity": direct_identity, "output_root": output_root,
        "canonical_bytes": canonical_bytes,
    }


def test_personal_local_preview_cli_publishes_new_digest_pinned_preview(tmp_path, capsys):
    from vip_fvs.cli import main

    fixture = _cli_fixture(tmp_path)
    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    status = main([
        "personal-local-preview", "--workload", str(workload_path),
        "--workload-sha256", fixture["workload_sha"],
        "--pts-timebase-sha256", fixture["pts_sha"],
        "--artifact-root", str(fixture["artifact_root"]),
        "--startup", str(startup_path), "--startup-sha256", fixture["startup"].sha256,
        "--query", "find the blue door", "--top-k", "3", "--preview-id", "cli-preview-1",
        "--output", str(preview_path),
    ])
    result = json.loads(capsys.readouterr().out)
    assert status == 0
    assert result["status"] == "PREVIEW_READY"
    assert hashlib.sha256(preview_path.read_bytes()).hexdigest() == result["preview_sha256"]
    assert result["preview"]["operations"] == ["build", "query"]


def test_personal_local_cli_cancellation_precedes_attempt_and_constructor(tmp_path, monkeypatch, capsys):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli import main

    fixture = _cli_fixture(tmp_path)
    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    preview_path.write_bytes(fixture["preview"].to_canonical_bytes())
    identity_path = tmp_path / "direct-modality.json"
    identity_path.write_bytes(canonical_bytes(fixture["direct_identity"].canonical_record()))
    monkeypatch.setattr("builtins.input", lambda _prompt: "n")

    status = main([
        "personal-local-run", "--workload", str(workload_path),
        "--artifact-root", str(fixture["artifact_root"]),
        "--pts-timebase-sha256", fixture["pts_sha"],
        "--startup", str(startup_path), "--startup-sha256", fixture["startup"].sha256,
        "--preview", str(preview_path), "--preview-sha256", fixture["preview"].sha256,
        "--direct-modality-identity", str(identity_path), "--attempt-id", "cancelled-attempt",
    ])
    result = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert status == 0
    assert result["status"] == "CANCELLED"
    assert result["constructor_entries"] == 0
    assert not (fixture["output_root"] / "attempts").exists()


def test_personal_local_cli_success_returns_source_attributed_native_temporal_hits(
    tmp_path, monkeypatch, capsys,
):
    from types import SimpleNamespace
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli import main
    from vip_fvs import personal_local_video
    from vip_fvs.video_retrieval import VideoWindowSearchHit, VideoWindowSearchResult

    fixture = _cli_fixture(tmp_path)
    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    preview_path.write_bytes(fixture["preview"].to_canonical_bytes())
    identity_path = tmp_path / "direct-modality.json"
    identity_path.write_bytes(canonical_bytes(fixture["direct_identity"].canonical_record()))
    monkeypatch.setattr("builtins.input", lambda _prompt: "yes")

    hit = VideoWindowSearchHit(
        rank=1, score=0.9, generation_id="generation-1", revision_id="revision-1",
        video_space_id="space-1", profile_fingerprint="f" * 64, vector_row_id=0,
        expected_ordinal=0, window_fingerprint="a" * 64, source_sha256="b" * 64,
        stream_index=3, start_pts=90000, end_pts_exclusive=99000,
        timebase_num=1, timebase_den=90000, occurrence_bindings=(), frames=(),
        policy={}, processor_receipt={},
    )
    result = VideoWindowSearchResult(
        query="find the blue door", generation_id="generation-1", revision_id="revision-1",
        video_space_id="space-1", profile_fingerprint="f" * 64, hits=(hit,),
    )
    monkeypatch.setattr(
        personal_local_video, "run_personal_local_video_workflow",
        lambda **_kwargs: (result, SimpleNamespace(sha256="c" * 64, attempt_id="cli-success")),
    )

    status = main([
        "personal-local-run", "--workload", str(workload_path),
        "--artifact-root", str(fixture["artifact_root"]),
        "--pts-timebase-sha256", fixture["pts_sha"],
        "--startup", str(startup_path), "--startup-sha256", fixture["startup"].sha256,
        "--preview", str(preview_path), "--preview-sha256", fixture["preview"].sha256,
        "--direct-modality-identity", str(identity_path), "--attempt-id", "cli-success",
    ])
    response = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert status == 0
    assert response["status"] == "SUCCEEDED"
    assert response["hits"][0]["source_sha256"] == "b" * 64
    assert (response["hits"][0]["stream_index"], response["hits"][0]["start_pts"],
            response["hits"][0]["end_pts_exclusive"], response["hits"][0]["timebase_num"],
            response["hits"][0]["timebase_den"]) == (3, 90000, 99000, 1, 90000)
