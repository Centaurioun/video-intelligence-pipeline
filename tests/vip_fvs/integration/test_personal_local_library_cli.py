from __future__ import annotations

import json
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


def test_cli_batch_run_refuses_missing_consent_event_and_resume_capabilities(capsys):
    from vip_fvs.cli_personal_local_library import main

    assert main(["batch-run", "--proposal-sha256", "a" * 64]) == 2
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "REFUSED"
    assert output["error_code"] == "PERSONAL_LOCAL_BATCH_CAPABILITY_UNAVAILABLE"
    assert output["missing_capabilities"] == [
        "BATCH_CONSENT_TO_ATTEMPT_BINDING", "OBSERVED_PRODUCER_PROGRESS_EVENTS",
        "VERIFIED_PRODUCER_RESUME",
    ]
    assert "No build was started" in output["action"]


def test_cli_batch_run_rejects_invalid_proposal_digest(capsys):
    from vip_fvs.cli_personal_local_library import main

    assert main(["batch-run", "--proposal-sha256", "not-a-digest"]) == 2
    output = json.loads(capsys.readouterr().out)
    assert output["error_code"] == "PERSONAL_LOCAL_BATCH_PROPOSAL_DIGEST_INVALID"
    assert output["status"] == "REFUSED"


def test_later_source_binding_is_preflighted_before_any_producer_call(monkeypatch, tmp_path):
    import hashlib
    from test_personal_local_video import _pinned, _preview_payload
    from gate0.canonical_json import canonical_bytes
    from persistent_local_index.video_persistence import VideoBuildSpec
    from vip_fvs.cli_personal_local_library import run_personal_local_batch
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds
    from vip_fvs.personal_local_video import (
        PersonalLocalBatchGrant, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
    )

    preview_payloads = []
    startups = []
    for index, source in enumerate(("source-A", "source-B")):
        payload = _preview_payload()
        payload.update({
            "preview_id": f"preview-{index}", "source_identity": source,
            "source_revision_id": f"revision-{index}",
            "output_root": str(tmp_path / "state"),
            "model_root": str(tmp_path / "model"),
        })
        preview = _pinned(PersonalLocalWorkloadPreview, payload)
        startup = _pinned(PersonalLocalStartupConfig, {
            "schema_id": PersonalLocalStartupConfig.SCHEMA_ID,
            "workload_manifest_sha256": preview.workload_manifest_sha256,
            "application_identity": preview.application_identity,
            "runtime_identity": preview.runtime_identity,
            "technical_commitments": payload["technical_commitments"],
            "model_root": preview.model_root, "output_root": preview.output_root,
            "attempt_namespace": preview.attempt_namespace,
            "max_wall_clock_seconds": preview.max_wall_clock_seconds,
            "resource_ceilings": payload["resource_ceilings"],
            "retention_policy": payload["retention_policy"],
        })
        preview_payloads.append((preview, payload))
        startups.append(startup)

    # Source B's consented revision is stale while the first source remains valid.
    grant_members = [{
        "source_identity": preview.source_identity, "source_revision_id": preview.source_revision_id,
        "source_sha256": preview.source_sha256, "preview_sha256": preview.sha256,
        "attempt_ids": [f"attempt-{index}-1", f"attempt-{index}-2"],
    } for index, (preview, _payload) in enumerate(preview_payloads)]
    profile = preview_payloads[0][1]["technical_commitments"]["modality_profile"]
    limits = [{
        "output_root": startup.output_root,
        "resource_ceilings": dict(startup.resource_ceilings),
        "max_wall_clock_seconds": startup.max_wall_clock_seconds,
        "encoding_budget": preview.encoding_budget,
        "retention_policy": dict(startup.retention_policy),
    } for (preview, _payload), startup in zip(preview_payloads, startups, strict=True)]
    grant = _pinned(PersonalLocalBatchGrant, {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID, "grant_id": "grant-1",
        "proposal_sha256": "a" * 64,
        "profile_sha256": hashlib.sha256(canonical_bytes(profile)).hexdigest(),
        "limits_sha256": hashlib.sha256(canonical_bytes(limits)).hexdigest(),
        "accepted_at": "2026-12-17T12:00:00Z", "active_session_id": "session-1",
        "accepted": True, "members": grant_members,
    })
    stale_payload = dict(preview_payloads[1][1])
    stale_payload["source_revision_id"] = "changed-after-consent"
    stale_raw = canonical_bytes(stale_payload)
    stale_preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        stale_raw, expected_sha256=hashlib.sha256(stale_raw).hexdigest(),
    )
    rows = tuple({
        "startup": startup, "startup_sha256": startup.sha256,
        "preview": (preview if index == 0 else stale_preview),
        "preview_sha256": (preview.sha256 if index == 0 else stale_preview.sha256),
        "workload": object(), "pts_timebase_sha256": "e" * 64,
        "direct_modality_identity": None, "artifact_root": tmp_path / f"artifacts-{index}",
    } for index, ((preview, _payload), startup) in enumerate(zip(preview_payloads, startups, strict=True)))

    prepared = []
    from vip_fvs import ordinary_v2_build, ordinary_v2_output_evidence
    monkeypatch.setattr(ordinary_v2_build, "prepare_personal_local_video_inputs",
                        lambda *args, **kwargs: (prepared.append(kwargs) or VideoBuildSpec.synthetic_fixture(), (object(),)))
    monkeypatch.setattr(ordinary_v2_output_evidence, "require_personal_local_preview_identity", lambda *args: None)
    from vip_fvs import personal_local_video
    monkeypatch.setattr(personal_local_video, "run_personal_local_video_workflow",
                        lambda **kwargs: pytest.fail("producer invoked before complete batch preflight"))
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    with pytest.raises(ValueError, match="ORDER_OR_SCOPE_MISMATCH"):
        run_personal_local_batch(
            grant=grant, expected_grant_sha256=grant.sha256, members=rows,
            preparation_bounds=bounds,
        )
    assert len(prepared) == 1


def _generated_batch_member(monkeypatch, tmp_path, source_name, *, fail_encoder=None, encoding_budget=4):
    import hashlib
    import importlib.metadata
    import io
    import sys
    from pathlib import Path

    import numpy as np
    from PIL import Image
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
    from test_ordinary_v2_build import _prepared_workload_mapping
    from test_personal_local_video import _pinned
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.eg2_runtime import (
        EG2ResourceSnapshot, ProcessorReceipt, VideoEmbeddingBatch,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.local_semantic import (
        CheckedSyntheticEG2Runtime, DirectModalityEG2Identity,
    )
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )
    from vip_fvs.personal_local_video import (
        PERSONAL_LOCAL_APPLICATION_IDENTITY, PERSONAL_LOCAL_APPLICATION_VERSION,
        PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        current_personal_local_application_implementation_sha256,
        preview_personal_local_video_workload,
    )

    artifact_root = tmp_path / f"{source_name}-prepared"
    (artifact_root / "frames").mkdir(parents=True)
    image_bytes = io.BytesIO()
    Image.new("RGB", (2, 2), (17, 31, 47)).save(image_bytes, format="PNG")
    frame_raw = image_bytes.getvalue()
    (artifact_root / "frames" / "frame-0.png").write_bytes(frame_raw)
    manifest = _prepared_workload_mapping(frame_artifact_bytes=frame_raw)
    revision = f"revision-{source_name}"
    occurrence = f"occurrence-{source_name}"
    authorization = f"authorization-{source_name}"
    manifest["source_identity"].update({"source_id": source_name, "source_revision_id": revision})
    manifest["declared_inventory"][0].update({
        "occurrence_id": occurrence, "source_revision_id": revision, "authorization_ref": authorization,
    })
    build = manifest["video_build_spec"]
    build["declared_inventory"][0].update({
        "occurrence_id": occurrence, "source_revision_id": revision, "authorization_ref": authorization,
    })
    coverage = build["expected_coverage"][0]
    binding = coverage["occurrence_bindings"][0]
    binding.update({"occurrence_id": occurrence, "source_revision_id": revision,
                    "authorization_ref": authorization})
    window = manifest["windows"][0]["window"]
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=manifest["windows"][0]["window_fingerprint"],
        occurrence_id=occurrence, source_revision_id=revision,
        source_sha256=window["source_sha256"], authorization_ref=authorization,
        stream_index=window["stream_index"], start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"],
        timebase_num=window["timebase_num"], timebase_den=window["timebase_den"],
    )
    manifest["occurrence_bindings"] = [dict(binding)]
    runtime_config = json.loads(Path("config/runtime/eg2-mps-py313-darwin-arm64-v2.json").read_text())
    runtime_record = runtime_config["runtime"]
    package_set = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if name:
            package_set[name.lower().replace("_", "-")] = distribution.version
    package_set_sha256 = hashlib.sha256(json.dumps(
        package_set, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    direct_identity = DirectModalityEG2Identity(
        "vip07-real-eg2-point-direct-modality-v2", 2, "synthetic-model-revision",
        "1" * 64, "2" * 64, "synthetic-processor", "3" * 64, "4" * 64,
        "5" * 64, runtime_record["lock_sha256"], runtime_record["id"], package_set_sha256,
        hashlib.sha256(Path(sys.executable).absolute().read_bytes()).hexdigest(),
        "synthetic-point-contract", "6" * 64, "synthetic-prompt", "search", "query",
        "synthetic-route", "synthetic-preprocess", "POINT",
    )
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    point_profile, profile = _build_direct_modality_eg2_profiles(direct_identity)
    # Keep the prepared source identity intact while binding its generated
    # workload to the established RealEG2 profile contract. The producer below
    # still uses only the deterministic generated encoder seam.
    build["space"].update({
        "model_identity": profile.model_identity, "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id, "dimension": profile.dimension,
        "normalization_tolerance": profile.normalization_tolerance,
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
    })
    build["policy"].update({
        "preprocessing_id": profile.preprocessing_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "window_construction_id": profile.window_construction_id,
        "stream_selection_policy_id": profile.stream_selection_policy_id,
        "source_time_policy_id": profile.source_time_policy_id,
    })
    build["runtime_identity"] = profile.profile_fingerprint
    coverage.update({
        "construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
    })
    window.update({
        "construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
    })
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    profiled_window = OrderedVideoWindow(
        window["source_sha256"], window["stream_index"], window["start_pts"],
        window["end_pts_exclusive"], window["timebase_num"], window["timebase_den"],
        window["construction_id"], window["sampling_policy_id"], window["sampling_policy_version"],
        tuple(OrderedVideoFrame(frame["frame_id"], frame["pts"], frame["decoded_input_sha256"], None)
              for frame in manifest["windows"][0]["frames"]),
    )
    fingerprint = ordered_video_window_fingerprint(profiled_window)
    manifest["windows"][0]["window_fingerprint"] = fingerprint
    coverage["window_fingerprint"] = fingerprint
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint, occurrence_id=occurrence, source_revision_id=revision,
        source_sha256=window["source_sha256"], authorization_ref=authorization,
        stream_index=window["stream_index"], start_pts=window["start_pts"],
        end_pts_exclusive=window["end_pts_exclusive"], timebase_num=window["timebase_num"],
        timebase_den=window["timebase_den"],
    )
    coverage["occurrence_bindings"] = [dict(binding)]
    manifest["occurrence_bindings"] = [dict(binding)]
    workload_raw = canonical_bytes(manifest)
    workload_sha256 = hashlib.sha256(workload_raw).hexdigest()
    pts_sha256 = ordinary_v2_pts_timebase_sha256(manifest)
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=workload_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256,
    )
    model_root = tmp_path / "generated-model-root"
    model_root.mkdir(exist_ok=True)
    output_root = tmp_path / "generated-batch-state"
    technical = {
        "model": {"identity": direct_identity.representation_id, "revision": direct_identity.model_revision,
                  "weights_sha256": direct_identity.weights_sha256,
                  "artifact_inventory_sha256": direct_identity.model_inventory_sha256},
        "processor": {"identity": direct_identity.processor_identity, "revision": "synthetic-r1",
                       "artifact_inventory_sha256": direct_identity.processor_digest},
        "runtime": {"identity": direct_identity.runtime_identity, "version": sys.version.split()[0],
                     "runtime_lock_sha256": direct_identity.runtime_lock_sha256,
                     "implementation_sha256": hashlib.sha256(Path("src/vip_fvs/eg2_model_loader.py").read_bytes()).hexdigest(),
                     "package_set_sha256": package_set_sha256},
        "application": {"identity": PERSONAL_LOCAL_APPLICATION_IDENTITY,
                        "version": PERSONAL_LOCAL_APPLICATION_VERSION,
                        "implementation_sha256": current_personal_local_application_implementation_sha256()},
        "modality_profile": {"identity": direct_identity.representation_id,
                              "point_fingerprint": point_profile.profile_fingerprint,
                              "video_fingerprint": profile.profile_fingerprint},
    }
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": PersonalLocalStartupConfig.SCHEMA_ID,
        "workload_manifest_sha256": workload_sha256,
        "application_identity": PERSONAL_LOCAL_APPLICATION_IDENTITY,
        "runtime_identity": direct_identity.runtime_identity, "technical_commitments": technical,
        "model_root": str(model_root), "output_root": str(output_root),
        "attempt_namespace": "attempts", "max_wall_clock_seconds": 60,
        "resource_ceilings": {"max_rss_bytes": 10**12, "max_mps_driver_bytes": 10**12,
                              "max_temp_bytes": 10**12, "max_encoded_inputs": encoding_budget,
                              "max_constructors": 1},
        "retention_policy": {"retain_source_media": True, "retain_prepared_inputs": False,
                             "retain_vectors": True, "retain_debug_artifacts": False,
                             "expires_after_days": 1},
    })
    preview = preview_personal_local_video_workload(
        workload=workload, artifact_root=artifact_root, startup=startup,
        expected_workload_sha256=workload_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256,
        query="find the generated frame", top_k=1, preview_id=f"preview-{source_name}",
        expected_startup_sha256=startup.sha256,
    )

    def video_encoder(windows):
        if fail_encoder is not None and fail_encoder():
            raise KeyboardInterrupt("generated interruption")
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames),
            tuple(frame.frame_id for frame in window.frames), "preflight", None, None,
        ) for window in windows)
        vectors = np.zeros((len(windows), profile.dimension), dtype=np.float32)
        vectors[:, 0] = 1.0
        return VideoEmbeddingBatch(vectors, receipts)

    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda queries: np.pad(
            np.ones((len(queries), 1), dtype=np.float32),
            ((0, 0), (0, profile.dimension - 1)),
        ),
        video_encoder=video_encoder,
    )
    monkeypatch.setattr("vip_fvs.ordinary_v2_build._verify_build_model_inventory", lambda *_args: None)
    monkeypatch.setattr("vip_fvs.eg2_model_loader.sample_local_mps_resources",
                        lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0))
    row = {
        "startup": startup, "startup_sha256": startup.sha256,
        "preview": preview, "preview_sha256": preview.sha256,
        "workload": workload, "pts_timebase_sha256": pts_sha256,
        "direct_modality_identity": direct_identity, "artifact_root": artifact_root,
    }
    return row, runtime


def test_generated_batch_reuses_completed_member_and_restarts_interrupted_source(monkeypatch, tmp_path):
    import hashlib
    from datetime import datetime, timezone
    from pathlib import Path
    from test_personal_local_video import _pinned
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli_personal_local_library import run_personal_local_batch
    from vip_fvs.personal_local_library_artifacts import read_library_snapshot
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds
    from vip_fvs.personal_local_video import PersonalLocalBatchGrant

    calls = {"video": 0, "text": 0}
    should_interrupt = {"enabled": True}

    def fail_second_source_once():
        calls["video"] += 1
        if should_interrupt["enabled"] and calls["video"] == 2:
            return True
        return False

    row_a, runtime = _generated_batch_member(monkeypatch, tmp_path, "source-A",
                                               fail_encoder=fail_second_source_once)
    row_b, _ = _generated_batch_member(monkeypatch, tmp_path, "source-B", encoding_budget=3)
    rows = (row_a, row_b)
    profiles = [dict(row["preview"].technical_commitments["modality_profile"]) for row in rows]
    limits = [{
        "output_root": row["startup"].output_root,
        "resource_ceilings": dict(row["startup"].resource_ceilings),
        "max_wall_clock_seconds": row["startup"].max_wall_clock_seconds,
        "encoding_budget": row["preview"].encoding_budget,
        "retention_policy": dict(row["startup"].retention_policy),
    } for row in rows]
    proposal = {
        "schema_id": "vip.personal-local.batch-proposal.v1",
        "profile_sha256": hashlib.sha256(canonical_bytes(profiles[0])).hexdigest(),
        "limits_sha256": hashlib.sha256(canonical_bytes(limits)).hexdigest(),
        "members": [{
            "source_identity": row["preview"].source_identity,
            "source_revision_id": row["preview"].source_revision_id,
            "source_sha256": row["preview"].source_sha256,
            "preview_sha256": row["preview"].sha256,
            "attempt_ids": [f"attempt-{index}-first", f"attempt-{index}-restart"],
        } for index, row in enumerate(rows)],
    }
    proposal_sha256 = hashlib.sha256(canonical_bytes(proposal)).hexdigest()
    grant = _pinned(PersonalLocalBatchGrant, {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID, "grant_id": "generated-batch-grant",
        "proposal_sha256": proposal_sha256,
        "profile_sha256": proposal["profile_sha256"], "limits_sha256": proposal["limits_sha256"],
        "accepted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "active_session_id": "generated-session", "accepted": True,
        "members": proposal["members"],
    })
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    grant_document = json.loads(grant.to_canonical_bytes())
    for changed_field, expected_error in (
        ("profile_sha256", "PROFILE_OR_LIMITS_GRANT_MISMATCH"),
        ("limits_sha256", "PROFILE_OR_LIMITS_GRANT_MISMATCH"),
        ("proposal_sha256", "PROPOSAL_DIGEST_MISMATCH"),
    ):
        changed_document = {**grant_document, changed_field: "e" * 64}
        changed_raw = canonical_bytes(changed_document)
        changed_grant = PersonalLocalBatchGrant.from_canonical_bytes(
            changed_raw, expected_sha256=hashlib.sha256(changed_raw).hexdigest(),
        )
        with pytest.raises(ValueError, match=expected_error):
            run_personal_local_batch(
                grant=changed_grant, expected_grant_sha256=changed_grant.sha256,
                members=rows, preparation_bounds=bounds, _synthetic_test_runtime=runtime,
            )
    assert calls["video"] == 0
    observed = []
    with pytest.raises(KeyboardInterrupt):
        run_personal_local_batch(
            grant=grant, expected_grant_sha256=grant.sha256, members=rows,
            preparation_bounds=bounds, _synthetic_test_runtime=runtime,
            on_event=observed.append,
        )
    assert calls["video"] == 2
    assert [event["event"] for event in observed].count("SUCCEEDED") == 1
    assert [event["event"] for event in observed].count("INTERRUPTED") == 1
    assert not (Path(row_b["startup"].output_root) / "library-snapshot-v1.json").exists()

    # Reload every immutable grant/member record from canonical bytes to model
    # a fresh coordinator invocation with no retained batch state.
    fresh_grant = PersonalLocalBatchGrant.from_canonical_bytes(
        grant.to_canonical_bytes(), expected_sha256=grant.sha256,
    )
    fresh_rows = tuple({
        **row,
        "startup": type(row["startup"]).from_canonical_bytes(
            row["startup"].to_canonical_bytes(), expected_sha256=row["startup_sha256"],
        ),
        "preview": type(row["preview"]).from_canonical_bytes(
            row["preview"].to_canonical_bytes(), expected_sha256=row["preview_sha256"],
        ),
    } for row in rows)
    should_interrupt["enabled"] = False
    observed_after_restart = []
    reopened = run_personal_local_batch(
        grant=fresh_grant, expected_grant_sha256=fresh_grant.sha256, members=fresh_rows,
        preparation_bounds=bounds, _synthetic_test_runtime=runtime,
        on_event=observed_after_restart.append,
    )
    assert calls["video"] == 3  # A was not re-encoded; B received one new attempt.
    assert reopened.sha256
    assert len(reopened.members) == 2
    assert any(event["event"] == "MEMBER_REUSED" for event in observed_after_restart)
    persisted = read_library_snapshot(
        state_root=Path(row_a["startup"].output_root),
        expected_snapshot_sha256=reopened.sha256, preparation_bounds=bounds,
    )
    assert persisted.sha256 == reopened.sha256

    from test_personal_local_library_session import _authorization
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchDenied, PersonalLocalLibrarySearchSession,
        PersonalLocalLibrarySearchSessionAuthorization,
    )
    from vip_fvs.local_semantic import SyntheticEG2Profile
    from vip_fvs.personal_local_library_search import _validate_runtime_compatibility
    identity_path = tmp_path / "direct-modality.json"
    identity_path.write_bytes(canonical_bytes(row_a["direct_modality_identity"].canonical_record()))
    authorization_value = _authorization(
        _root=Path(row_a["startup"].output_root), _direct_path=identity_path,
    )
    authorization_value.update({
        "snapshot_sha256": reopened.sha256,
        "members": [member.to_dict() for member in reopened.members],
        "compatibility_sha256": reopened.compatibility.sha256,
        "runtime_identity": row_a["preview"].runtime_identity,
        "max_artifact_bytes": 2_000_000,
        "max_member_artifact_bytes": 2_000_000,
        "max_vector_bytes": 2_000_000,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
    })
    authorization_raw = canonical_bytes(authorization_value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=hashlib.sha256(authorization_raw).hexdigest(),
    )
    search_session = PersonalLocalLibrarySearchSession(
        authorization=authorization, directory=tmp_path / "search-session", initialize=True,
    )
    # The existing profile builder and compatibility validator remain active;
    # only protected model execution is replaced by deterministic generated data.
    def deterministic_search_loader(**kwargs):
        gate = kwargs["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return runtime, runtime

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=Path(row_a["startup"].output_root),
        loader_request={
            "direct_modality_identity": row_a["direct_modality_identity"],
            "model_root": row_a["preview"].model_root,
            "model_revision": row_a["direct_modality_identity"].model_revision,
            "weights_sha256": row_a["direct_modality_identity"].weights_sha256,
            "processor_digest": row_a["direct_modality_identity"].processor_digest,
        },
        runtime_loader=deterministic_search_loader,
        resource_sampler=lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0),
        process_resource_sampler=lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0),
    )
    search_result = search_session.execute_authorized_query(
        "find the generated frame", top_k=2, executor=executor,
    )
    assert search_result.snapshot_sha256 == reopened.sha256
    assert len(search_result.hits) == 2
    assert {hit.occurrence_id for hit in search_result.hits} == {
        row_a["preview"].source_identity, row_b["preview"].source_identity,
    }
    assert search_result.hits[0].occurrence_id == row_a["preview"].source_identity
    assert search_result.hits[0].source_revision_id == row_a["preview"].source_revision_id
    assert search_result.hits[0].stream_index == 0
    assert (search_result.hits[0].start_pts, search_result.hits[0].end_pts_exclusive,
            search_result.hits[0].timebase_num, search_result.hits[0].timebase_den) == (0, 2, 1, 30)
    with pytest.raises(PersonalLocalLibrarySearchDenied, match="LIBRARY_RUNTIME_PROFILE_INVALID"):
        _validate_runtime_compatibility(persisted, SyntheticEG2Profile(
            "unsupported-test-profile", "synthetic-model", "synthetic-processor",
            "synthetic-contract", "synthetic-preprocess", 2, 1e-6,
        ))
    from vip_fvs.personal_local_video import _attempt_directory
    interrupted_dir = _attempt_directory(
        row_b["startup"], grant.members[1]["attempt_ids"][0],
    )
    restarted_dir = _attempt_directory(
        row_b["startup"], grant.members[1]["attempt_ids"][1],
    )
    interrupted_accounting = json.loads((interrupted_dir / "failure.json").read_text())["execution_accounting"]
    restarted_accounting = json.loads((restarted_dir / "completion.json").read_text())["execution_accounting"]
    total_authorized_work = sum(interrupted_accounting[key] for key in (
        "build_encoding_attempts", "query_encoding_attempts",
    )) + sum(restarted_accounting[key] for key in (
        "build_encoding_attempts", "query_encoding_attempts",
    ))
    assert total_authorized_work == row_b["preview"].encoding_budget
    search_session.close()


def _resume_generated_batch_in_fresh_process(config_path):
    """Rebuild only generated test inputs/runtime, then resume persisted batch state."""
    import base64
    import hashlib
    import json
    from pathlib import Path
    from unittest.mock import patch

    import numpy as np
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli_personal_local_library import run_personal_local_batch
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.eg2_runtime import (
        EG2ResourceSnapshot, ProcessorReceipt, VideoEmbeddingBatch,
        ordered_video_window_fingerprint,
    )
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime, DirectModalityEG2Identity
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_prepared_workload
    from vip_fvs.personal_local_library_artifacts import read_library_snapshot
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchExecutor,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession, PersonalLocalLibrarySearchSessionAuthorization,
    )
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds
    from vip_fvs.personal_local_video import (
        PersonalLocalBatchGrant, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
    )

    config = json.loads(Path(config_path).read_text())
    grant_raw = base64.b64decode(config["grant_b64"], validate=True)
    grant_sha256 = hashlib.sha256(grant_raw).hexdigest()
    grant = PersonalLocalBatchGrant.from_canonical_bytes(
        grant_raw, expected_sha256=grant_sha256,
    )
    rows = []
    for item in config["members"]:
        startup_raw = base64.b64decode(item["startup_b64"], validate=True)
        preview_raw = base64.b64decode(item["preview_b64"], validate=True)
        workload_raw = base64.b64decode(item["workload_b64"], validate=True)
        startup = PersonalLocalStartupConfig.from_canonical_bytes(
            startup_raw, expected_sha256=hashlib.sha256(startup_raw).hexdigest(),
        )
        preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
            preview_raw, expected_sha256=hashlib.sha256(preview_raw).hexdigest(),
        )
        workload = load_ordinary_v2_prepared_workload(
            workload_raw, expected_workload_sha256=hashlib.sha256(workload_raw).hexdigest(),
            expected_pts_timebase_evidence_sha256=item["pts_timebase_sha256"],
        )
        identity = DirectModalityEG2Identity(**item["direct_modality_identity"])
        rows.append({
            "startup": startup, "startup_sha256": startup.sha256,
            "preview": preview, "preview_sha256": preview.sha256,
            "workload": workload, "pts_timebase_sha256": item["pts_timebase_sha256"],
            "direct_modality_identity": identity, "artifact_root": item["artifact_root"],
        })
    rows = tuple(rows)
    _, profile = _build_direct_modality_eg2_profiles(rows[0]["direct_modality_identity"])

    def video_encoder(windows):
        receipts = tuple(ProcessorReceipt(
            ordered_video_window_fingerprint(window),
            tuple(frame.frame_id for frame in window.frames),
            tuple(frame.decoded_input_sha256 for frame in window.frames), len(window.frames),
            tuple(frame.frame_id for frame in window.frames), "preflight", None, None,
        ) for window in windows)
        vectors = np.zeros((len(windows), profile.dimension), dtype=np.float32)
        vectors[:, 0] = 1.0
        return VideoEmbeddingBatch(vectors, receipts)

    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda queries: np.pad(
            np.ones((len(queries), 1), dtype=np.float32),
            ((0, 0), (0, profile.dimension - 1)),
        ),
        video_encoder=video_encoder,
    )
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    observed = []
    with patch("vip_fvs.ordinary_v2_build._verify_build_model_inventory", lambda *_args: None), \
            patch("vip_fvs.eg2_model_loader.sample_local_mps_resources",
                  lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0)):
        reopened = run_personal_local_batch(
            grant=grant, expected_grant_sha256=grant.sha256, members=rows,
            preparation_bounds=bounds, _synthetic_test_runtime=runtime,
            on_event=observed.append,
        )
    assert any(event["event"] == "MEMBER_REUSED"
               and event["source_identity"] == rows[0]["preview"].source_identity
               for event in observed)
    assert any(event["event"] == "SUCCEEDED"
               and event["source_identity"] == rows[1]["preview"].source_identity
               and event["attempt_id"] == grant.members[1]["attempt_ids"][1]
               for event in observed)
    assert not any(event["event"] == "SUCCEEDED"
                   and event["source_identity"] == rows[0]["preview"].source_identity
                   for event in observed)
    persisted = read_library_snapshot(
        state_root=Path(rows[0]["startup"].output_root),
        expected_snapshot_sha256=reopened.sha256, preparation_bounds=bounds,
    )
    assert persisted.sha256 == reopened.sha256 and len(persisted.members) == 2

    from test_personal_local_library_session import _authorization
    identity_path = Path(config["identity_path"])
    identity_path.write_bytes(canonical_bytes(rows[0]["direct_modality_identity"].canonical_record()))
    authorization_value = _authorization(
        _root=Path(rows[0]["startup"].output_root), _direct_path=identity_path,
    )
    authorization_value.update({
        "snapshot_sha256": reopened.sha256,
        "members": [member.to_dict() for member in reopened.members],
        "compatibility_sha256": reopened.compatibility.sha256,
        "runtime_identity": rows[0]["preview"].runtime_identity,
        "max_artifact_bytes": 2_000_000, "max_member_artifact_bytes": 2_000_000,
        "max_vector_bytes": 2_000_000,
        "query_implementation_sha256": current_personal_local_library_search_implementation_sha256(),
        "library_implementation_sha256": current_personal_local_library_implementation_sha256(),
    })
    authorization_raw = canonical_bytes(authorization_value)
    authorization = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        authorization_raw, expected_sha256=hashlib.sha256(authorization_raw).hexdigest(),
    )
    search_session = PersonalLocalLibrarySearchSession(
        authorization=authorization, directory=Path(config["search_session_path"]), initialize=True,
    )

    def deterministic_search_loader(**kwargs):
        gate = kwargs["personal_local_library_search_gate"]
        gate.claim_constructor()
        gate.record_constructor_completion()
        return runtime, runtime

    executor = PersonalLocalLibrarySearchExecutor(
        state_root=Path(rows[0]["startup"].output_root),
        loader_request={
            "direct_modality_identity": rows[0]["direct_modality_identity"],
            "model_root": rows[0]["preview"].model_root,
            "model_revision": rows[0]["direct_modality_identity"].model_revision,
            "weights_sha256": rows[0]["direct_modality_identity"].weights_sha256,
            "processor_digest": rows[0]["direct_modality_identity"].processor_digest,
        },
        runtime_loader=deterministic_search_loader,
        resource_sampler=lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0),
        process_resource_sampler=lambda *_args: EG2ResourceSnapshot(0.1, 1, None, None, 0),
    )
    result = search_session.execute_authorized_query("find the generated frame", top_k=2, executor=executor)
    assert result.snapshot_sha256 == reopened.sha256 and len(result.hits) == 2
    assert {hit.occurrence_id for hit in result.hits} == {
        rows[0]["preview"].source_identity, rows[1]["preview"].source_identity,
    }
    assert result.hits[0].occurrence_id == rows[0]["preview"].source_identity
    assert result.hits[0].source_revision_id == rows[0]["preview"].source_revision_id
    assert result.hits[0].stream_index == 0
    assert (result.hits[0].start_pts, result.hits[0].end_pts_exclusive,
            result.hits[0].timebase_num, result.hits[0].timebase_den) == (0, 2, 1, 30)
    search_session.close()


def test_generated_batch_recovery_reconstructs_in_a_separate_process(monkeypatch, tmp_path):
    import base64
    import hashlib
    import json
    import os
    import subprocess
    import sys
    from datetime import datetime, timezone
    from pathlib import Path

    import pytest
    from test_personal_local_video import _pinned
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.cli_personal_local_library import run_personal_local_batch
    from vip_fvs.personal_local_video import PersonalLocalBatchGrant
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds

    calls = {"video": 0}

    def fail_second_source_once():
        calls["video"] += 1
        return calls["video"] == 2

    row_a, runtime = _generated_batch_member(
        monkeypatch, tmp_path, "process-source-A", fail_encoder=fail_second_source_once,
    )
    row_b, _ = _generated_batch_member(monkeypatch, tmp_path, "process-source-B", encoding_budget=3)
    rows = (row_a, row_b)
    profiles = [dict(row["preview"].technical_commitments["modality_profile"]) for row in rows]
    limits = [{
        "output_root": row["startup"].output_root,
        "resource_ceilings": dict(row["startup"].resource_ceilings),
        "max_wall_clock_seconds": row["startup"].max_wall_clock_seconds,
        "encoding_budget": row["preview"].encoding_budget,
        "retention_policy": dict(row["startup"].retention_policy),
    } for row in rows]
    proposal = {
        "schema_id": "vip.personal-local.batch-proposal.v1",
        "profile_sha256": hashlib.sha256(canonical_bytes(profiles[0])).hexdigest(),
        "limits_sha256": hashlib.sha256(canonical_bytes(limits)).hexdigest(),
        "members": [{
            "source_identity": row["preview"].source_identity,
            "source_revision_id": row["preview"].source_revision_id,
            "source_sha256": row["preview"].source_sha256,
            "preview_sha256": row["preview"].sha256,
            "attempt_ids": [f"process-attempt-{index}-first", f"process-attempt-{index}-restart"],
        } for index, row in enumerate(rows)],
    }
    proposal_sha256 = hashlib.sha256(canonical_bytes(proposal)).hexdigest()
    grant = _pinned(PersonalLocalBatchGrant, {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID, "grant_id": "generated-process-grant",
        "proposal_sha256": proposal_sha256,
        "profile_sha256": proposal["profile_sha256"], "limits_sha256": proposal["limits_sha256"],
        "accepted_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "active_session_id": "generated-process-session", "accepted": True,
        "members": proposal["members"],
    })
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    first_events = []
    with pytest.raises(KeyboardInterrupt):
        run_personal_local_batch(
            grant=grant, expected_grant_sha256=grant.sha256, members=rows,
            preparation_bounds=bounds, _synthetic_test_runtime=runtime, on_event=first_events.append,
        )
    assert calls["video"] == 2
    assert [event["event"] for event in first_events].count("SUCCEEDED") == 1
    assert [event["event"] for event in first_events].count("INTERRUPTED") == 1
    assert not (Path(row_b["startup"].output_root) / "library-snapshot-v1.json").exists()

    config_path = tmp_path / "fresh-process-resume.json"
    identity_path = tmp_path / "fresh-process-direct-modality.json"
    config = {
        "grant_b64": base64.b64encode(grant.to_canonical_bytes()).decode("ascii"),
        "identity_path": str(identity_path),
        "search_session_path": str(tmp_path / "fresh-process-search-session"),
        "members": [{
            "startup_b64": base64.b64encode(row["startup"].to_canonical_bytes()).decode("ascii"),
            "preview_b64": base64.b64encode(row["preview"].to_canonical_bytes()).decode("ascii"),
            "workload_b64": base64.b64encode(row["workload"]._raw).decode("ascii"),
            "pts_timebase_sha256": row["pts_timebase_sha256"],
            "direct_modality_identity": row["direct_modality_identity"].canonical_record(),
            "artifact_root": str(row["artifact_root"]),
        } for row in rows],
    }
    config_path.write_bytes(canonical_bytes(config))
    repo_root = Path.cwd()
    env = {
        **os.environ,
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": os.pathsep.join(str(repo_root / part) for part in (
            "src", "experiments", "scripts", "tests/vip_fvs/unit", "tests/vip_fvs/integration",
        )),
    }
    test_file = Path(__file__).resolve()
    script = (
        "import runpy,sys; "
        "namespace=runpy.run_path(sys.argv[1]); "
        "namespace['_resume_generated_batch_in_fresh_process'](sys.argv[2])"
    )
    resumed = subprocess.run(
        [sys.executable, "-c", script, str(test_file), str(config_path)],
        cwd=repo_root, env=env, capture_output=True, text=True, check=False,
    )
    assert resumed.returncode == 0, (
        f"separate-process recovery failed (exit {resumed.returncode})\n"
        f"stdout:\n{resumed.stdout}\nstderr:\n{resumed.stderr}"
    )


def test_a21_batch_consent_refusal_progress_interruption_and_reconciliation(monkeypatch, tmp_path, capsys):
    """A21: batch-consent refusal leaves no grant; acceptance + interruption + progress events reconcile cleanly."""
    import hashlib
    from pathlib import Path
    from gate0.canonical_json import canonical_bytes
    from vip_fvs import cli_personal_local_library as cli
    from vip_fvs.personal_local_library_snapshot import PersonalLocalLibraryPreparationBounds
    from vip_fvs.personal_local_video import PersonalLocalBatchGrant

    should_interrupt = {"enabled": True}
    calls = {"video": 0}

    def interrupt_second():
        calls["video"] += 1
        return should_interrupt["enabled"] and calls["video"] == 2

    row_a, runtime = _generated_batch_member(monkeypatch, tmp_path, "a21-src-A", fail_encoder=interrupt_second)
    row_b, _ = _generated_batch_member(monkeypatch, tmp_path, "a21-src-B", encoding_budget=3)
    rows = (row_a, row_b)
    profiles = [dict(row["preview"].technical_commitments["modality_profile"]) for row in rows]
    limits = [{
        "output_root": row["startup"].output_root,
        "resource_ceilings": dict(row["startup"].resource_ceilings),
        "max_wall_clock_seconds": row["startup"].max_wall_clock_seconds,
        "encoding_budget": row["preview"].encoding_budget,
        "retention_policy": dict(row["startup"].retention_policy),
    } for row in rows]
    proposal = {
        "schema_id": "vip.personal-local.batch-proposal.v1",
        "profile_sha256": hashlib.sha256(canonical_bytes(profiles[0])).hexdigest(),
        "limits_sha256": hashlib.sha256(canonical_bytes(limits)).hexdigest(),
        "members": [{
            "source_identity": row["preview"].source_identity,
            "source_revision_id": row["preview"].source_revision_id,
            "source_sha256": row["preview"].source_sha256,
            "preview_sha256": row["preview"].sha256,
            "attempt_ids": [f"a21-attempt-{idx}-1", f"a21-attempt-{idx}-2"],
        } for idx, row in enumerate(rows)],
    }
    proposal_raw = canonical_bytes(proposal)
    proposal_sha = hashlib.sha256(proposal_raw).hexdigest()
    proposal_path = tmp_path / "a21-proposal.json"
    proposal_path.write_bytes(proposal_raw)
    grant_path = tmp_path / "a21-grant.json"

    # 1. Explicit consent refusal via batch-consent CLI emits CANCELLED and writes no grant.
    monkeypatch.setattr("builtins.input", lambda _prompt="": "n")
    assert cli.main([
        "batch-consent", "--proposal-record", str(proposal_path),
        "--proposal-sha256", proposal_sha, "--output", str(grant_path),
    ]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.strip().splitlines()]
    assert lines[0]["status"] == "AWAITING_ONE_TIME_CONFIRMATION"
    assert lines[1]["status"] == "CANCELLED"
    assert not grant_path.exists()

    # 2. Unaccepted grant fails closed in run_personal_local_batch before producer work.
    bounds = PersonalLocalLibraryPreparationBounds(
        max_members=2, max_manifest_bytes=100_000, max_member_artifact_bytes=2_000_000,
        max_total_artifact_bytes=4_000_000, max_window_rows=5,
        max_result_candidates=5, max_vector_bytes=2_000_000,
    )
    unaccepted = {
        "schema_id": PersonalLocalBatchGrant.SCHEMA_ID, "grant_id": "a21-denied",
        "proposal_sha256": proposal_sha, "profile_sha256": proposal["profile_sha256"],
        "limits_sha256": proposal["limits_sha256"], "accepted_at": "2026-12-27T00:00:00Z",
        "active_session_id": "a21-session", "accepted": False, "members": proposal["members"],
    }
    unaccepted_raw = canonical_bytes(unaccepted)
    with pytest.raises(ValueError, match="CONSENT_REQUIRED|ACCEPTED"):
        PersonalLocalBatchGrant.from_canonical_bytes(
            unaccepted_raw, expected_sha256=hashlib.sha256(unaccepted_raw).hexdigest(),
        )

    # 3. Accepted consent records immutable 0o600 grant -> progress + interruption -> reconciliation.
    monkeypatch.setattr("builtins.input", lambda _prompt="": "yes")
    assert cli.main([
        "batch-consent", "--proposal-record", str(proposal_path),
        "--proposal-sha256", proposal_sha, "--output", str(grant_path),
    ]) == 0
    consent_out = [json.loads(line) for line in capsys.readouterr().out.strip().splitlines()]
    assert consent_out[-1]["status"] == "CONSENT_RECORDED"
    grant_raw = grant_path.read_bytes()
    grant = PersonalLocalBatchGrant.from_canonical_bytes(
        grant_raw, expected_sha256=consent_out[-1]["grant_sha256"],
    )

    first_events = []
    with pytest.raises(KeyboardInterrupt):
        cli.run_personal_local_batch(
            grant=grant, expected_grant_sha256=grant.sha256, members=rows,
            preparation_bounds=bounds, _synthetic_test_runtime=runtime,
            on_event=first_events.append,
        )
    assert any(e["event"] == "SUCCEEDED" and e["source_identity"] == row_a["preview"].source_identity for e in first_events)
    assert any(e["event"] == "INTERRUPTED" and e["source_identity"] == row_b["preview"].source_identity for e in first_events)
    assert not (Path(row_a["startup"].output_root) / "library-snapshot-v1.json").exists()

    should_interrupt["enabled"] = False
    reconcile_events = []
    snapshot = cli.run_personal_local_batch(
        grant=grant, expected_grant_sha256=grant.sha256, members=rows,
        preparation_bounds=bounds, _synthetic_test_runtime=runtime,
        on_event=reconcile_events.append,
    )
    assert calls["video"] == 3
    assert any(e["event"] == "MEMBER_REUSED" and e["source_identity"] == row_a["preview"].source_identity for e in reconcile_events)
    assert any(e["event"] == "SUCCEEDED" and e["source_identity"] == row_b["preview"].source_identity for e in reconcile_events)
    assert len(snapshot.members) == 2
