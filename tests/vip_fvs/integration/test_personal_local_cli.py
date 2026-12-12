from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import pytest
from PIL import Image


def _cli_fixture(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )
    from vip_fvs.personal_local_video import (
        PersonalLocalStartupConfig, preview_personal_local_video_workload,
    )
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

    from vip_fvs.local_semantic import DirectModalityEG2Identity

    model_root = tmp_path / "fixture-model"
    model_root.mkdir()
    direct_identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision="synthetic-revision",
        model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64,
        processor_identity="SyntheticProcessor",
        processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64,
        effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64,
        runtime_identity="synthetic-runtime",
        package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64,
        encoder_contract_id="synthetic-encoder",
        encoder_implementation_sha256="3" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text="task: search result | query: ",
        route_contract_id="route-v2",
        preprocessing_policy_id="preprocess-v2",
        capability_kind="POINT",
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


def _frozen_r278_preflight_record(tmp_path, fixture):
    import sys
    from scripts.r278_personal_local_preflight import (
        SCHEMA_ID, effective_launch_sha256,
    )

    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    preview_path.write_bytes(fixture["preview"].to_canonical_bytes())
    identity_path = tmp_path / "direct-modality.json"
    identity_raw = fixture["canonical_bytes"](
        fixture["direct_identity"].canonical_record(),
    )
    identity_path.write_bytes(identity_raw)
    preview = fixture["preview"]
    expected = {
        "artifact_root": str(fixture["artifact_root"]),
        "output_root": str(fixture["output_root"]),
        "workload_path": str(workload_path),
        "workload_sha256": fixture["workload_sha"],
        "pts_timebase_sha256": fixture["pts_sha"],
        "startup_path": str(startup_path),
        "startup_sha256": fixture["startup"].sha256,
        "preview_path": str(preview_path),
        "preview_sha256": preview.sha256,
        "direct_modality_identity_path": str(identity_path),
        "direct_modality_identity_sha256": hashlib.sha256(identity_raw).hexdigest(),
        "query": preview.query,
        "top_k": preview.top_k,
        "preview_id": preview.preview_id,
        "attempt_id": "synthetic-preflight-cancel",
    }
    argv = [
        sys.executable, "-m", "vip_fvs.cli", "personal-local-run",
        "--workload", str(workload_path),
        "--artifact-root", str(fixture["artifact_root"]),
        "--pts-timebase-sha256", fixture["pts_sha"],
        "--startup", str(startup_path), "--startup-sha256", fixture["startup"].sha256,
        "--preview", str(preview_path), "--preview-sha256", preview.sha256,
        "--direct-modality-identity", str(identity_path),
        "--attempt-id", "synthetic-preflight-cancel",
    ]
    cwd = str(Path(__file__).resolve().parents[3])
    return {
        "schema_id": SCHEMA_ID,
        "expected": expected,
        "expected_sha256": hashlib.sha256(fixture["canonical_bytes"](expected)).hexdigest(),
        "effective_argv": argv,
        "working_directory": cwd,
        "effective_launch_sha256": effective_launch_sha256(argv, cwd),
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


def test_r278_operational_preflight_uses_frozen_vector_preview_and_cli_consent_boundary(tmp_path):
    from scripts.r278_personal_local_preflight import run_operational_preflight

    fixture = _cli_fixture(tmp_path)
    record = _frozen_r278_preflight_record(tmp_path, fixture)
    result = run_operational_preflight(record)

    assert result["status"] == "MODEL_FREE_PREFLIGHT_PASS"
    assert result["preview_sha256"] == fixture["preview"].sha256
    assert result["production_preview_digest_match"] is True
    assert result["cli_reached_consent"] is True
    assert result["synthetic_consent_cancelled"] is True
    assert result["constructor_entries"] == 0
    assert result["output_root_still_absent"] is True
    assert not fixture["output_root"].exists()


def test_r278_operational_preflight_refuses_absent_output_bound_as_input_before_cli(
    tmp_path, monkeypatch,
):
    from scripts import r278_personal_local_preflight as preflight

    fixture = _cli_fixture(tmp_path)
    record = _frozen_r278_preflight_record(tmp_path, fixture)
    argv = list(record["effective_argv"])
    argv[argv.index("--artifact-root") + 1] = str(fixture["output_root"])
    record["effective_argv"] = argv
    record["effective_launch_sha256"] = preflight.effective_launch_sha256(
        argv, record["working_directory"],
    )
    invoked = []
    monkeypatch.setattr(preflight.subprocess, "run", lambda *a, **k: invoked.append((a, k)))

    with pytest.raises(preflight.PreflightRejected, match="EFFECTIVE_LAUNCH_BINDING_MISMATCH"):
        preflight.run_operational_preflight(record)
    assert invoked == []
    assert not fixture["output_root"].exists()


def test_r278_operational_preflight_refuses_other_existing_input_binding_before_cli(
    tmp_path, monkeypatch,
):
    from scripts import r278_personal_local_preflight as preflight

    fixture = _cli_fixture(tmp_path)
    record = _frozen_r278_preflight_record(tmp_path, fixture)
    incorrect_root = tmp_path / "other-existing-input"
    incorrect_root.mkdir()
    argv = list(record["effective_argv"])
    argv[argv.index("--artifact-root") + 1] = str(incorrect_root)
    record["effective_argv"] = argv
    record["effective_launch_sha256"] = preflight.effective_launch_sha256(
        argv, record["working_directory"],
    )
    invoked = []
    monkeypatch.setattr(preflight.subprocess, "run", lambda *a, **k: invoked.append((a, k)))

    with pytest.raises(preflight.PreflightRejected, match="EFFECTIVE_LAUNCH_BINDING_MISMATCH"):
        preflight.run_operational_preflight(record)
    assert invoked == []
    assert fixture["output_root"].exists() is False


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


def test_personal_local_cli_delegated_authorization_skips_prompt_and_records_scope(
    tmp_path, monkeypatch, capsys,
):
    from types import SimpleNamespace

    from gate0.canonical_json import canonical_bytes
    from vip_fvs import personal_local_video
    from vip_fvs.cli import main
    from vip_fvs.video_retrieval import VideoWindowSearchResult

    fixture = _cli_fixture(tmp_path)
    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    preview_path.write_bytes(fixture["preview"].to_canonical_bytes())
    identity_path = tmp_path / "direct-modality.json"
    identity_path.write_bytes(canonical_bytes(fixture["direct_identity"].canonical_record()))
    captured = {}
    monkeypatch.setattr("builtins.input", lambda _prompt: pytest.fail("delegated mode must not prompt"))

    def stop_before_model(**kwargs):
        captured.update(kwargs)
        return (
            VideoWindowSearchResult(
                query="find the blue door", generation_id="generation-1", revision_id="revision-1",
                video_space_id="space-1", profile_fingerprint="f" * 64, hits=(),
            ),
            SimpleNamespace(sha256="c" * 64, attempt_id="cli-delegated"),
        )

    monkeypatch.setattr(personal_local_video, "run_personal_local_video_workflow", stop_before_model)
    reference = "R278-SYNTHETIC-AUTHORIZATION-TEST"
    prepared_path = tmp_path / "delegated-authorization.json"
    prepare_status = main([
        "personal-local-prepare-authorization",
        "--preview", str(preview_path), "--preview-sha256", fixture["preview"].sha256,
        "--attempt-id", "cli-delegated", "--authorization-reference", reference,
        "--output", str(prepared_path),
    ])
    prepare_response = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert prepare_status == 0
    assert prepare_response["status"] == "DELEGATED_AUTHORIZATION_PREPARED"
    authorization_sha256 = prepare_response["authorization_sha256"]
    status = main([
        "personal-local-run", "--workload", str(workload_path),
        "--artifact-root", str(fixture["artifact_root"]),
        "--pts-timebase-sha256", fixture["pts_sha"],
        "--startup", str(startup_path), "--startup-sha256", fixture["startup"].sha256,
        "--preview", str(preview_path), "--preview-sha256", fixture["preview"].sha256,
        "--direct-modality-identity", str(identity_path), "--attempt-id", "cli-delegated",
        "--delegated-authorization-record", str(prepared_path),
        "--delegated-authorization-sha256", authorization_sha256,
    ])
    responses = [json.loads(line) for line in capsys.readouterr().out.splitlines()]

    assert status == 0
    assert responses[0]["status"] == "DELEGATED_AUTHORIZATION_RECORDED"
    assert responses[0]["authorization_reference"] == reference
    assert responses[1]["status"] == "SUCCEEDED"
    assert responses[1]["authorization_mode"] == "DELEGATED_OWNER_AUTHORIZED"
    assert responses[1]["authorization_reference"] == reference
    consent = captured["consent"]
    assert consent.schema_id == personal_local_video.PersonalLocalConsentRecord.DELEGATED_SCHEMA_ID
    assert consent.authorization_mode == "DELEGATED_OWNER_AUTHORIZED"
    assert consent.authorization_reference == reference
    assert consent.preview_sha256 == fixture["preview"].sha256
    assert consent.attempt_id == "cli-delegated"
    assert "accepted" not in consent.to_mapping()
    stable_copy = personal_local_video.PersonalLocalConsentRecord.create_delegated(
        authorization_id=consent.authorization_id, authorization_reference=reference,
        preview_sha256=fixture["preview"].sha256, attempt_id="cli-delegated",
        authorized_at=consent.authorized_at,
    )
    assert stable_copy.sha256 == consent.sha256

    personal_local_video.reserve_personal_local_attempt(
        startup=fixture["startup"], preview=fixture["preview"], consent=consent,
        attempt_id="cli-delegated", created_at=captured["created_at"],
        expected_startup_sha256=fixture["startup"].sha256,
        expected_preview_sha256=fixture["preview"].sha256,
        expected_consent_sha256=consent.sha256,
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_CONSENT_ALREADY_CONSUMED"):
        personal_local_video.reserve_personal_local_attempt(
            startup=fixture["startup"], preview=fixture["preview"], consent=consent,
            attempt_id="cli-delegated", created_at=captured["created_at"],
            expected_startup_sha256=fixture["startup"].sha256,
            expected_preview_sha256=fixture["preview"].sha256,
            expected_consent_sha256=consent.sha256,
        )
    altered_preview_mapping = dict(fixture["preview"].to_mapping())
    altered_preview_mapping["preview_id"] = "changed-preview"
    altered_preview_raw = canonical_bytes(altered_preview_mapping)
    altered_preview = personal_local_video.PersonalLocalWorkloadPreview.from_canonical_bytes(
        altered_preview_raw,
        expected_sha256=hashlib.sha256(altered_preview_raw).hexdigest(),
    )
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_CONSENT_STALE"):
        consent.require_preview(altered_preview)
    use_marker = json.loads(
        (fixture["output_root"] / "attempts" / "consumed-consents" / f"{consent.sha256}.json").read_bytes()
    )
    assert use_marker["authorization_mode"] == "DELEGATED_OWNER_AUTHORIZED"
    assert use_marker["authorization_reference"] == reference
    assert use_marker["preview_sha256"] == fixture["preview"].sha256
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_INVALID"):
        personal_local_video.PersonalLocalConsentRecord.create_delegated(
            authorization_reference=" ", preview_sha256=fixture["preview"].sha256,
            authorization_id="authorization-1", attempt_id="cli-delegated",
            authorized_at="2026-12-12T12:00:00Z",
        )


def test_delegated_authorization_rejects_attempt_mismatch_before_workflow(tmp_path, monkeypatch, capsys):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli import main
    from vip_fvs import personal_local_video

    fixture = _cli_fixture(tmp_path)
    authorization = personal_local_video.PersonalLocalConsentRecord.create_delegated(
        authorization_id="stable-authorization-1", authorization_reference="R278-TEST",
        preview_sha256=fixture["preview"].sha256, attempt_id="bound-attempt",
        authorized_at="2026-12-12T12:00:00Z",
    )
    authorization_path = tmp_path / "authorization.json"
    authorization_path.write_bytes(authorization.to_canonical_bytes())
    workload_path = tmp_path / "workload.json"
    workload_path.write_bytes(fixture["workload"])
    startup_path = tmp_path / "startup.json"
    startup_path.write_bytes(fixture["startup"].to_canonical_bytes())
    preview_path = tmp_path / "preview.json"
    preview_path.write_bytes(fixture["preview"].to_canonical_bytes())
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(canonical_bytes(fixture["direct_identity"].canonical_record()))
    monkeypatch.setattr(personal_local_video, "run_personal_local_video_workflow",
                        lambda **_kwargs: pytest.fail("attempt mismatch reached workflow"))

    status = main([
        "personal-local-run", "--workload", str(workload_path),
        "--artifact-root", str(fixture["artifact_root"]),
        "--pts-timebase-sha256", fixture["pts_sha"], "--startup", str(startup_path),
        "--startup-sha256", fixture["startup"].sha256, "--preview", str(preview_path),
        "--preview-sha256", fixture["preview"].sha256,
        "--direct-modality-identity", str(identity_path), "--attempt-id", "different-attempt",
        "--delegated-authorization-record", str(authorization_path),
        "--delegated-authorization-sha256", authorization.sha256,
    ])
    assert status == 1
    assert "PERSONAL_LOCAL_DELEGATED_AUTHORIZATION_ATTEMPT_MISMATCH" in capsys.readouterr().out
