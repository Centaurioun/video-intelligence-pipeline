from __future__ import annotations

import hashlib
import importlib.metadata
import io
import json
import sys
import uuid
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest


def test_personal_local_workflow_constructs_once_persists_reopens_queries_and_publishes(
    monkeypatch, tmp_path, capsys,
):
    import torch
    from PIL import Image
    from persistent_local_index.video_persistence import build_video_identity
    from vip_fvs import eg2_model_loader
    from vip_fvs import video_retrieval
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.ordinary_v2_output_evidence import personal_local_prepared_input_commitments
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, PersonalLocalConsentRecord,
        PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        PERSONAL_LOCAL_APPLICATION_IDENTITY, PERSONAL_LOCAL_APPLICATION_VERSION,
        current_personal_local_application_implementation_sha256,
        get_personal_local_attempt_state, run_personal_local_video_workflow,
    )
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_video import _pinned, _preview_payload

    _record, model_root, direct_identity, profiles, source_window, _old_identity = (
        _fixed_fake_runtime_inputs(tmp_path)
    )
    package_set = {}
    for distribution in importlib.metadata.distributions():
        name = distribution.metadata.get("Name")
        if name:
            package_set[name.lower().replace("_", "-")] = distribution.version
    package_set_sha256 = hashlib.sha256(json.dumps(
        package_set, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    lexical_interpreter_sha256 = hashlib.sha256(
        __import__("pathlib").Path(sys.executable).absolute().read_bytes()
    ).hexdigest()
    direct_identity = replace(
        direct_identity, package_set_sha256=package_set_sha256,
        lexical_interpreter_sha256=lexical_interpreter_sha256,
    )
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    profiles = _build_direct_modality_eg2_profiles(direct_identity)
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
        prepare_personal_local_video_inputs,
    )
    from gate0.canonical_json import canonical_bytes
    source_bytes = b"synthetic source media bytes held immutable by the workflow"
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    source_path = tmp_path / "source.bin"
    source_path.write_bytes(source_bytes)
    artifact_root = tmp_path / "prepared"
    (artifact_root / "frames").mkdir(parents=True)
    revision_id = str(uuid.uuid4())
    windows = []
    frame_rows = []
    for window_index, (start, end) in enumerate(((90, 120), (120, 150))):
        frames = []
        rows = []
        for frame_index, pts in enumerate((start + 1, start + 2)):
            frame_id = f"window-{window_index}-frame-{frame_index}"
            image = Image.new("RGB", (2, 2), (window_index * 60, frame_index * 80, 30))
            encoded = io.BytesIO()
            image.save(encoded, format="PNG")
            raw_frame = encoded.getvalue()
            locator = f"frames/{frame_id}.png"
            (artifact_root / locator).write_bytes(raw_frame)
            digest = hashlib.sha256(raw_frame).hexdigest()
            frames.append(OrderedVideoFrame(frame_id, pts, digest, None))
            rows.append({
                "frame_id": frame_id, "pts": pts, "decoded_input_sha256": digest,
                "artifact_locator": locator, "artifact_sha256": digest,
                "media_type": "image/png", "width": 2, "height": 2,
                "byte_length": len(raw_frame),
            })
        window = OrderedVideoWindow(
            source_sha256, source_window.stream_index, start, end,
            source_window.timebase_num, source_window.timebase_den,
            source_window.construction_id, source_window.sampling_policy_id,
            source_window.sampling_policy_version, tuple(frames),
        )
        windows.append(window)
        frame_rows.append(rows)
    specs = [prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=window,
        video_revision_id=revision_id,
    )[1] for window in windows]
    video_spec = replace(
        specs[0], qualification_mode="PERSONAL_LOCAL",
        runtime_identity=profiles[1].profile_fingerprint,
        expected_coverage=tuple(
            {**json.loads(canonical_bytes(spec.expected_coverage[0])), "expected_ordinal": ordinal}
            for ordinal, spec in enumerate(specs)
        ),
    )
    inventory = json.loads(canonical_bytes(video_spec.declared_inventory))
    coverage = json.loads(canonical_bytes(video_spec.expected_coverage))
    manifest = {
        "schema_id": "vip07.ordinary-v2-prepared-workload.v1",
        "source_identity": {"source_id": "synthetic-source",
                            "source_revision_id": inventory[0]["source_revision_id"],
                            "source_sha256": source_sha256},
        "declared_inventory": inventory,
        "video_build_spec": {
            "space": json.loads(canonical_bytes(video_spec.space)),
            "policy": json.loads(canonical_bytes(video_spec.policy)),
            "runtime_identity": video_spec.runtime_identity,
            "declared_inventory": inventory, "expected_coverage": coverage,
            "revision_id": video_spec.revision_id,
            "qualification_mode": video_spec.qualification_mode,
            "video_storage_schema_version": video_spec.video_storage_schema_version,
            "processor_receipt_schema_id": video_spec.processor_receipt_schema_id,
            "seal_receipt_schema_id": video_spec.seal_receipt_schema_id,
            "admission_receipt_schema_id": video_spec.admission_receipt_schema_id,
        },
        "occurrence_bindings": [binding for row in coverage for binding in row["occurrence_bindings"]],
        "windows": [{
            "window": {key: row[key] for key in (
                "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
                "timebase_num", "timebase_den", "construction_id", "sampling_policy_id",
                "sampling_policy_version",
            )},
            "window_fingerprint": row["window_fingerprint"], "frames": rows,
        } for row, rows in zip(coverage, frame_rows, strict=True)],
    }
    workload_raw = canonical_bytes(manifest)
    workload_sha256 = hashlib.sha256(workload_raw).hexdigest()
    pts_sha256 = ordinary_v2_pts_timebase_sha256(manifest)
    workload = load_ordinary_v2_prepared_workload(
        workload_raw, expected_workload_sha256=workload_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256,
    )
    video_spec, prepared_windows = prepare_personal_local_video_inputs(
        workload, expected_workload_sha256=workload_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256, artifact_root=artifact_root,
    )
    identity = build_video_identity(video_spec)
    source_frame_bytes_before = tuple(
        (artifact_root / frame["artifact_locator"]).read_bytes()
        for row in manifest["windows"] for frame in row["frames"]
    )
    source = identity.declared_inventory[0]
    output_root = tmp_path / "personal-local"
    attempt_id = "workflow-positive"
    runtime_impl_sha = hashlib.sha256(__import__("pathlib").Path(
        eg2_model_loader.__file__
    ).read_bytes()).hexdigest()
    technical = {
        "model": {"identity": direct_identity.representation_id,
                  "revision": direct_identity.model_revision,
                  "weights_sha256": direct_identity.weights_sha256,
                  "artifact_inventory_sha256": direct_identity.model_inventory_sha256},
        "processor": {"identity": direct_identity.processor_identity,
                      "revision": "synthetic-processor-r1",
                      "artifact_inventory_sha256": direct_identity.processor_digest},
        "runtime": {"identity": direct_identity.runtime_identity, "version": sys.version.split()[0],
                    "runtime_lock_sha256": direct_identity.runtime_lock_sha256,
                    "implementation_sha256": runtime_impl_sha,
                    "package_set_sha256": package_set_sha256},
        "application": {
            "identity": PERSONAL_LOCAL_APPLICATION_IDENTITY,
            "version": PERSONAL_LOCAL_APPLICATION_VERSION,
            "implementation_sha256": current_personal_local_application_implementation_sha256(),
        },
        "modality_profile": {"identity": direct_identity.representation_id,
                             "point_fingerprint": profiles[0].profile_fingerprint,
                             "video_fingerprint": profiles[1].profile_fingerprint},
    }
    ceilings = {"max_rss_bytes": 10**12, "max_mps_driver_bytes": 10**12,
                "max_temp_bytes": 10**12, "max_encoded_inputs": 3, "max_constructors": 1}
    retention = {"retain_source_media": True, "retain_prepared_inputs": False,
                 "retain_vectors": True, "retain_debug_artifacts": False,
                 "expires_after_days": 1}
    preview_payload = _preview_payload()
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(
        identity, prepared_windows,
    )
    preview_payload.update({
        "preview_id": "workflow-preview", "source_identity": source["occurrence_id"],
        "source_revision_id": source["source_revision_id"], "source_sha256": source["source_sha256"],
        "workload_manifest_sha256": workload_sha256, "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha, "temporal_binding_sha256": temporal_sha,
        "application_identity": PERSONAL_LOCAL_APPLICATION_IDENTITY,
        "model_identity": technical["model"]["identity"],
        "processor_identity": technical["processor"]["identity"],
        "runtime_identity": technical["runtime"]["identity"], "technical_commitments": technical,
        "model_root": str(model_root), "output_root": str(output_root),
        "attempt_namespace": "attempts", "query": "find the first source moment", "top_k": 2,
        "encoding_budget": 3, "max_wall_clock_seconds": 60,
        "resource_ceilings": ceilings, "retention_policy": retention,
    })
    preview = _pinned(PersonalLocalWorkloadPreview, preview_payload)
    startup = _pinned(PersonalLocalStartupConfig, {
        "schema_id": "vip.personal-local.startup.v1",
        "workload_manifest_sha256": preview.workload_manifest_sha256,
        "application_identity": preview.application_identity,
        "runtime_identity": preview.runtime_identity,
        "technical_commitments": preview.technical_commitments,
        "model_root": preview.model_root, "output_root": preview.output_root,
        "attempt_namespace": preview.attempt_namespace,
        "max_wall_clock_seconds": preview.max_wall_clock_seconds,
        "resource_ceilings": preview.resource_ceilings,
        "retention_policy": preview.retention_policy,
    })
    consent = _pinned(PersonalLocalConsentRecord, {
        "schema_id": "vip.personal-local.consent.v1", "consent_id": "workflow-consent",
        "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
        "active_session_id": "workflow-session", "accepted": True,
    })

    # Isolate only the model-artifact inventory check: this synthetic fake model
    # deliberately has no real EG2 weights or processor files.
    from vip_fvs import ordinary_v2_build
    inventory_checks = []
    monkeypatch.setattr(
        ordinary_v2_build, "_verify_build_model_inventory",
        lambda _root, digest: inventory_checks.append(digest),
    )
    constructor_calls = []
    query_calls = []

    class FakeModelModule:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = FakeProcessor()
            self.auto_model = FakeBackbone()

    class FakeProcessor:
        def __call__(self, *, videos, text, **_kwargs):
            frames = tuple(torch.tensor(np.asarray(frame).copy()).permute(2, 0, 1) for frame in videos[0])
            return {
                "num_frames_per_video": torch.tensor([len(frames)], dtype=torch.int64),
                "pixel_values_videos": torch.stack(frames, dim=0).unsqueeze(0),
                "video_position_ids": torch.arange(len(frames), dtype=torch.int64).reshape(1, -1),
                "input_ids": torch.ones((1, max(1, len(text))), dtype=torch.int64),
            }

    class FakeBackbone:
        def forward(self, **_kwargs):
            return np.eye(1, 768, dtype=np.float32)

    class FakeModel:
        def __init__(self):
            self.module = FakeModelModule()

        def __getitem__(self, index):
            assert index == 0
            return self.module

        def encode(self, values, *, processing_kwargs, **_kwargs):
            options = processing_kwargs["video"]
            encoded = self.module.processor(
                videos=[values[0]["video"]], text=["<|video|>"], **options,
            )
            return self.module.auto_model.forward(**encoded)

        def encode_query(self, _texts, **_kwargs):
            query_calls.append("queried")
            return np.eye(1, 768, dtype=np.float32)

    class FakeConstructor:
        def __new__(cls, *_args, **_kwargs):
            constructor_calls.append("constructed")
            return FakeModel()

    class FakeTorch:
        bfloat16 = object()
        Tensor = torch.Tensor

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    original_loader = eg2_model_loader.load_controlled_local_eg2_runtime

    def controlled_fake_loader(**kwargs):
        return original_loader(
            **kwargs, _sentence_transformer_cls=FakeConstructor,
            _torch_module=FakeTorch(), _offline_override_for_test=True,
        )

    monkeypatch.setattr(eg2_model_loader, "load_controlled_local_eg2_runtime", controlled_fake_loader)
    # Test-only acceptance for the nonqualifying constructor double. The real
    # loader, durable constructor claim and exact runtime instance stay intact;
    # this does not alter production qualification or runtime trust state.
    monkeypatch.setattr(video_retrieval, "is_controlled_real_runtime", lambda _runtime: True)
    import vip_fvs.local_v2_authority as local_v2_authority
    import vip_fvs.ordinary_v2_admission as ordinary_v2_admission
    import vip_fvs.ordinary_v2_build_authority as ordinary_v2_build_authority
    import vip_fvs.source_authority.macos as macos_authority
    import vip_fvs.source_authority.macos_runtime as macos_runtime
    import vip_fvs.source_authority.verify as source_grant_verifier

    strict_attempts = []

    def refuse_strict(*_args, **_kwargs):
        strict_attempts.append(True)
        raise AssertionError("Personal Local attempted a Strict Authority operation")

    for module, names in (
        (local_v2_authority, ("load_local_v2_trust_snapshot", "verify_local_v2_serving_grant")),
        (ordinary_v2_admission, ("verify_ordinary_v2_source_rights", "verify_ordinary_v2_output_attestation")),
        (ordinary_v2_build_authority, ("verify_ordinary_v2_build_release",)),
        (source_grant_verifier, ("verify_grant",)),
        (macos_runtime, ("resolve_helper",)),
    ):
        for name in names:
            monkeypatch.setattr(module, name, refuse_strict)
    monkeypatch.setattr(macos_authority.MacOSSignatureVerifier, "sign", refuse_strict)
    mismatch_attempt_id = "workload-pin-mismatch"
    from vip_fvs.personal_local_video import PersonalLocalContractError
    with pytest.raises(PersonalLocalContractError, match="WORKLOAD.*MISMATCH"):
        run_personal_local_video_workflow(
            workload=workload, artifact_root=artifact_root, startup=startup, preview=preview,
            consent=consent, attempt_id=mismatch_attempt_id, created_at="2026-12-12T12:01:00Z",
            direct_modality_identity=direct_identity,
            expected_workload_sha256="0" * 64,
            expected_pts_timebase_evidence_sha256=pts_sha256,
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=consent.sha256,
        )
    assert not (output_root / "attempts" / mismatch_attempt_id).exists()

    # Reconcile the exact namespace field rather than trusting only its record
    # digest; this mirrors the A04 release/startup discrepancy and must stop
    # before the constructor claim or model runtime is entered.
    mismatched_preview_payload = json.loads(preview.to_canonical_bytes())
    mismatched_preview_payload["attempt_namespace"] = "attempt-001"
    mismatched_preview_raw = canonical_bytes(mismatched_preview_payload)
    mismatched_preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        mismatched_preview_raw, expected_sha256=hashlib.sha256(mismatched_preview_raw).hexdigest(),
    )
    mismatch_consent_raw = canonical_bytes({
        "schema_id": PersonalLocalConsentRecord.SCHEMA_ID,
        "consent_id": "namespace-mismatch-consent", "preview_sha256": mismatched_preview.sha256,
        "accepted_at": "2026-12-12T12:01:30Z", "active_session_id": "namespace-mismatch-session",
        "accepted": True,
    })
    mismatch_consent = PersonalLocalConsentRecord.from_canonical_bytes(
        mismatch_consent_raw, expected_sha256=hashlib.sha256(mismatch_consent_raw).hexdigest(),
    )
    namespace_mismatch_attempt_id = "namespace-binding-mismatch"
    with pytest.raises(PersonalLocalContractError, match="STARTUP_PREVIEW_MISMATCH"):
        run_personal_local_video_workflow(
            workload=workload, artifact_root=artifact_root, startup=startup,
            preview=mismatched_preview, consent=mismatch_consent,
            attempt_id=namespace_mismatch_attempt_id, created_at="2026-12-12T12:01:30Z",
            direct_modality_identity=direct_identity,
            expected_workload_sha256=preview.workload_manifest_sha256,
            expected_pts_timebase_evidence_sha256=pts_sha256,
            expected_startup_sha256=startup.sha256,
            expected_preview_sha256=mismatched_preview.sha256,
            expected_consent_sha256=mismatch_consent.sha256,
        )
    assert constructor_calls == []
    assert not (output_root / "attempts" / namespace_mismatch_attempt_id).exists()

    result, completion = run_personal_local_video_workflow(
        workload=workload, artifact_root=artifact_root, startup=startup, preview=preview,
        consent=consent, attempt_id=attempt_id, created_at="2026-12-12T12:01:00Z",
        direct_modality_identity=direct_identity,
        expected_workload_sha256=preview.workload_manifest_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256,
    )
    assert constructor_calls == ["constructed"]
    assert inventory_checks == [direct_identity.model_inventory_sha256]
    assert result.generation_id == identity.video_generation_id
    assert len(result.hits) == 2
    assert completion.attempt_id == attempt_id
    assert completion.execution_accounting["physical_constructor_entries"] == 1
    assert completion.execution_accounting["build_encoding_attempts"] == 2
    assert completion.execution_accounting["query_encoding_attempts"] == 1
    assert completion.terminal_disposition == "SUCCEEDED"
    assert strict_attempts == []
    assert tuple(
        (artifact_root / frame["artifact_locator"]).read_bytes()
        for row in manifest["windows"] for frame in row["frames"]
    ) == source_frame_bytes_before
    assert source_path.read_bytes() == source_bytes
    assert {(hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den)
            for hit in result.hits} == {(90, 120, 1, 30), (120, 150, 1, 30)}
    assert (output_root / "attempts" / attempt_id / "completion.json").read_bytes() == (
        completion.to_canonical_bytes()
    )
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id=attempt_id, expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=hashlib.sha256(
            (output_root / "attempts" / attempt_id / "reservation.json").read_bytes()
        ).hexdigest(),
    ) == "SUCCEEDED"

    # Affirmative CLI consent runs the same complete prepared-input workflow
    # and returns the inspectable native-coordinate hits.
    from vip_fvs.cli import main
    from vip_fvs.personal_local_video import preview_personal_local_video_workload
    cli_output_root = tmp_path / "cli-personal-local"
    startup_payload = json.loads(startup.to_canonical_bytes())
    startup_payload["output_root"] = str(cli_output_root)
    cli_startup = _pinned(PersonalLocalStartupConfig, startup_payload)
    cli_preview = preview_personal_local_video_workload(
        workload=workload, artifact_root=artifact_root, startup=cli_startup,
        expected_workload_sha256=workload_sha256,
        expected_pts_timebase_evidence_sha256=pts_sha256,
        query=preview.query, top_k=preview.top_k, preview_id="workflow-cli-preview",
        expected_startup_sha256=cli_startup.sha256,
    )
    workload_path = tmp_path / "workflow.json"
    workload_path.write_bytes(workload_raw)
    startup_path = tmp_path / "workflow-startup.json"
    startup_path.write_bytes(cli_startup.to_canonical_bytes())
    preview_path = tmp_path / "workflow-preview.json"
    preview_path.write_bytes(cli_preview.to_canonical_bytes())
    identity_path = tmp_path / "workflow-identity.json"
    identity_path.write_bytes(canonical_bytes(direct_identity.canonical_record()))
    monkeypatch.setattr("builtins.input", lambda _prompt: "yes")
    status = main([
        "personal-local-run", "--workload", str(workload_path),
        "--artifact-root", str(artifact_root), "--pts-timebase-sha256", pts_sha256,
        "--startup", str(startup_path), "--startup-sha256", cli_startup.sha256,
        "--preview", str(preview_path), "--preview-sha256", cli_preview.sha256,
        "--direct-modality-identity", str(identity_path), "--attempt-id", "workflow-cli-success",
    ])
    cli_stdout = capsys.readouterr().out
    cli_output = json.loads(cli_stdout.splitlines()[-1])
    assert status == 0 and cli_output["status"] == "SUCCEEDED", cli_stdout
    assert cli_output["hit_count"] == 2 and len(cli_output["hits"]) == 2
    assert all(hit["source_sha256"] == source_sha256 for hit in cli_output["hits"])
    assert {(hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"])
            for hit in cli_output["hits"]} == {(90, 120, 1, 30), (120, 150, 1, 30)}
    from vip_fvs.video_serving import build_personal_local_playback_link
    first_hit = cli_output["hits"][0]
    first_binding = first_hit["occurrence_bindings"][0]
    expected_binding = manifest["occurrence_bindings"][0]
    assert first_binding["occurrence_id"] == source["occurrence_id"]
    assert first_binding["source_revision_id"] == source["source_revision_id"]
    assert first_binding["source_sha256"] == source_sha256
    assert first_binding["temporal_binding_sha256"] == expected_binding["temporal_binding_sha256"]
    assert "authorization_ref" not in first_binding
    assert first_hit["stream_index"] == 0
    assert (first_hit["start_pts"], first_hit["end_pts_exclusive"],
            first_hit["timebase_num"], first_hit["timebase_den"]) == (90, 120, 1, 30)
    assert first_hit["frames"] and first_hit["policy"]
    assert first_hit["processor_receipt"]["frame_ids"]
    playback_link = build_personal_local_playback_link(first_hit)
    assert playback_link["source_identity"] == source["occurrence_id"]
    assert playback_link["source_revision_id"] == source["source_revision_id"]
    assert playback_link["source_sha256"] == source_sha256
    assert {key: playback_link[key] for key in (
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    )} == {key: first_hit[key] for key in (
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    )}
    assert constructor_calls == ["constructed", "constructed"]
    assert query_calls == ["queried", "queried"]
    assert strict_attempts == []

    # A deterministic public projection failure must happen before a new
    # successful completion or terminal is published.
    from vip_fvs import video_serving
    monkeypatch.setattr(
        video_serving, "project_personal_local_video_window_search_result",
        lambda _result: (_ for _ in ()).throw(ValueError("synthetic projection rejection")),
    )
    failed_attempt_id = "workflow-projection-rejected"
    failed_consent_raw = canonical_bytes({
        "schema_id": PersonalLocalConsentRecord.SCHEMA_ID,
        "consent_id": "projection-rejected-consent", "preview_sha256": preview.sha256,
        "accepted_at": "2026-12-12T12:02:00Z", "active_session_id": "projection-rejected-session",
        "accepted": True,
    })
    failed_consent = PersonalLocalConsentRecord.from_canonical_bytes(
        failed_consent_raw, expected_sha256=hashlib.sha256(failed_consent_raw).hexdigest(),
    )
    with pytest.raises(ValueError, match="synthetic projection rejection"):
        run_personal_local_video_workflow(
            workload=workload, artifact_root=artifact_root, startup=startup, preview=preview,
            consent=failed_consent, attempt_id=failed_attempt_id, created_at="2026-12-12T12:02:00Z",
            direct_modality_identity=direct_identity,
            expected_workload_sha256=preview.workload_manifest_sha256,
            expected_pts_timebase_evidence_sha256=pts_sha256,
            expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
            expected_consent_sha256=failed_consent.sha256,
        )
    failed_attempt_root = output_root / "attempts" / failed_attempt_id
    failed_reservation_sha256 = hashlib.sha256((failed_attempt_root / "reservation.json").read_bytes()).hexdigest()
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id=failed_attempt_id, expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=failed_reservation_sha256,
    ) == "FAILED"
    assert not (failed_attempt_root / "completion.json").exists()
    failure = json.loads((failed_attempt_root / "failure.json").read_bytes())
    assert failure["failure_phase"] == "PUBLIC_RESULT_PROJECTION"
    assert {key: failure["execution_accounting"][key] for key in (
        "physical_constructor_entries", "build_encoding_attempts", "build_encoding_successes",
        "query_encoding_attempts", "query_encoding_successes", "persisted_window_count",
    )} == {
        "physical_constructor_entries": 1, "build_encoding_attempts": 2,
        "build_encoding_successes": 2, "query_encoding_attempts": 1,
        "query_encoding_successes": 1, "persisted_window_count": 2,
    }
    assert constructor_calls == ["constructed", "constructed", "constructed"]
    assert query_calls == ["queried", "queried", "queried"]
    assert strict_attempts == []
