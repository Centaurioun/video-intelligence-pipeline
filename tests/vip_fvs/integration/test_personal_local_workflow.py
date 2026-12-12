from __future__ import annotations

import hashlib
import uuid
from dataclasses import replace

import numpy as np


def test_personal_local_workflow_constructs_once_persists_reopens_queries_and_publishes(
    monkeypatch, tmp_path,
):
    import torch
    from persistent_local_index.video_persistence import build_video_identity
    from vip_fvs import eg2_model_loader
    from vip_fvs import video_retrieval
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.ordinary_v2_output_evidence import personal_local_prepared_input_commitments
    from vip_fvs.personal_local_video import (
        PersonalLocalCompletionReceipt, PersonalLocalConsentRecord,
        PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        get_personal_local_attempt_state, run_personal_local_video_workflow,
    )
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_video import _pinned, _preview_payload

    _record, model_root, direct_identity, profiles, source_window, _old_identity = (
        _fixed_fake_runtime_inputs(tmp_path)
    )
    _point_spec, video_spec, _ = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=source_window,
        video_revision_id=str(uuid.uuid4()),
    )
    video_spec = replace(video_spec, qualification_mode="PERSONAL_LOCAL",
                         runtime_identity=profiles[1].profile_fingerprint)
    identity = build_video_identity(video_spec)
    windows = (source_window,)
    prepared_sha, coverage_sha, temporal_sha = personal_local_prepared_input_commitments(
        identity, windows,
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
        "runtime": {"identity": direct_identity.runtime_identity, "version": "synthetic-runtime-r1",
                    "runtime_lock_sha256": direct_identity.runtime_lock_sha256,
                    "implementation_sha256": runtime_impl_sha,
                    "package_set_sha256": direct_identity.package_set_sha256},
        "application": {"identity": "vip-r276-test", "version": "1",
                        "implementation_sha256": "6" * 64},
        "modality_profile": {"identity": direct_identity.representation_id,
                             "point_fingerprint": profiles[0].profile_fingerprint,
                             "video_fingerprint": profiles[1].profile_fingerprint},
    }
    ceilings = {"max_rss_bytes": 10**12, "max_mps_driver_bytes": 10**12,
                "max_temp_bytes": 10**12, "max_encoded_inputs": 2, "max_constructors": 1}
    retention = {"retain_source_media": True, "retain_prepared_inputs": False,
                 "retain_vectors": True, "retain_debug_artifacts": False,
                 "expires_after_days": 1}
    preview_payload = _preview_payload()
    preview_payload.update({
        "preview_id": "workflow-preview", "source_identity": source["occurrence_id"],
        "source_revision_id": source["source_revision_id"], "source_sha256": source["source_sha256"],
        "workload_manifest_sha256": "b" * 64, "prepared_input_sha256": prepared_sha,
        "ordered_coverage_sha256": coverage_sha, "temporal_binding_sha256": temporal_sha,
        "application_identity": "vip-r276-test", "model_identity": technical["model"]["identity"],
        "processor_identity": technical["processor"]["identity"],
        "runtime_identity": technical["runtime"]["identity"], "technical_commitments": technical,
        "model_root": str(model_root), "output_root": str(output_root),
        "attempt_namespace": "attempts", "query": "find the first source moment", "top_k": 1,
        "encoding_budget": 2, "max_wall_clock_seconds": 60,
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

    # The verified prepared-input seam is separately exercised in unit tests;
    # this workflow fixture supplies its exact immutable return values to keep
    # this acceptance test focused on loader → encode → persistence → reopen.
    from vip_fvs import ordinary_v2_build
    monkeypatch.setattr(ordinary_v2_build, "prepare_personal_local_video_inputs",
                        lambda *_args, **_kwargs: (video_spec, windows))
    constructor_calls = []

    class FakeModelModule:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = FakeProcessor()
            self.auto_model = FakeBackbone()

    class FakeProcessor:
        def __call__(self, *, videos, text, **_kwargs):
            frames = tuple(videos[0])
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
    workload = object()
    result, completion = run_personal_local_video_workflow(
        workload=workload, artifact_root=tmp_path, startup=startup, preview=preview,
        consent=consent, attempt_id=attempt_id, created_at="2026-12-12T12:01:00Z",
        direct_modality_identity=direct_identity,
        expected_workload_sha256=preview.workload_manifest_sha256,
        expected_pts_timebase_evidence_sha256="f" * 64,
        expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
        expected_consent_sha256=consent.sha256,
    )
    assert constructor_calls == ["constructed"]
    assert result.generation_id == identity.video_generation_id
    assert len(result.hits) == 1
    assert completion.attempt_id == attempt_id
    assert completion.execution_accounting["physical_constructor_entries"] == 1
    assert completion.execution_accounting["build_encoding_attempts"] == 1
    assert completion.execution_accounting["query_encoding_attempts"] == 1
    assert completion.terminal_disposition == "SUCCEEDED"
    assert strict_attempts == []
    assert (output_root / "attempts" / attempt_id / "completion.json").read_bytes() == (
        completion.to_canonical_bytes()
    )
    assert get_personal_local_attempt_state(
        startup=startup, attempt_id=attempt_id, expected_startup_sha256=startup.sha256,
        expected_attempt_sha256=hashlib.sha256(
            (output_root / "attempts" / attempt_id / "reservation.json").read_bytes()
        ).hexdigest(),
    ) == "SUCCEEDED"
