from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
from test_ordinary_v2_build_authority import _build_scope, _release, _source_rights, _trust


def _build_loader_fixture(
    monkeypatch, tmp_path, *, source_rights=None, window_fingerprints=None,
    prepared_frame_ids=None, generation_id=None, revision_id=None, output_root=None,
):
    from vip_fvs.eg2_runtime import ordered_video_window_fingerprint
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    record, model_root, identity, profiles, window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    rights = source_rights or _source_rights(monkeypatch)
    trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    base_scope = _build_scope(rights.envelope_sha256, trust.status_sha256)
    scope = replace(
        base_scope,
        source_id=rights.payload.scope.source_id,
        source_revision=rights.payload.scope.source_revision,
        source_sha256=rights.payload.scope.source_sha256,
        window_fingerprints=window_fingerprints or (ordered_video_window_fingerprint(window),),
        prepared_frame_ids=prepared_frame_ids or tuple(frame.frame_id for frame in window.frames),
        generation_id=generation_id or base_scope.generation_id,
        revision_id=revision_id or base_scope.revision_id,
        output_root=output_root or base_scope.output_root,
        model_revision=identity.model_revision, model_inventory_sha256=identity.model_inventory_sha256,
        weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
        runtime_lock_sha256=identity.runtime_lock_sha256, package_set_sha256=identity.package_set_sha256,
        effective_modality_config_sha256=identity.effective_modality_config_sha256,
        point_profile_fingerprint=profiles[0].profile_fingerprint,
        video_profile_fingerprint=profiles[1].profile_fingerprint,
    )
    release, _trust_snapshot, _rights, _scope = _release(monkeypatch, rights=rights, scope=scope)
    reservation = _reserve_ordinary_v2_build_for_test(
        release, reservation_root=tmp_path / "loader-reservations", now_utc=__import__(
            "datetime"
        ).datetime(2026, 12, 11, 12, 0, tzinfo=__import__("datetime").timezone.utc),
    )
    from vip_fvs.eg2_candidate_identity import OrdinaryV2BuildPrecallBinding

    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    return model_root, identity, profiles, release, reservation, binding, scope


def test_actual_shared_loader_constructs_once_with_verified_test_only_build_authority(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope

    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    calls = []

    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class SentenceTransformer:
        def __new__(cls, *_args, **_kwargs):
            calls.append("physical-constructor")
            return Model()

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    with _ordinary_v2_build_test_scope(release, reservation):
        point_runtime, video_runtime = eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
            processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            _sentence_transformer_cls=SentenceTransformer, _torch_module=Torch(),
            _offline_override_for_test=True,
        )
    assert calls == ["physical-constructor"]
    assert point_runtime.profile.representation_kind == "POINT"
    assert video_runtime.profile.representation_kind == "VIDEO_WINDOW"
    assert point_runtime.is_test_double is True
    assert video_runtime.is_test_double is True
    with pytest.raises(ValueError, match="already claimed"):
        with _ordinary_v2_build_test_scope(release, reservation):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                model_root=model_root, model_revision=identity.model_revision,
                weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
                processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
                representation_version="direct-modality-v2", direct_modality_identity=identity,
                expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
                precall_binding=binding, expected_binding_digest=binding.sha256,
                expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
                _sentence_transformer_cls=SentenceTransformer, _torch_module=Torch(),
                _offline_override_for_test=True,
            )
    assert calls == ["physical-constructor"]


def test_personal_local_gate_checks_consent_and_identity_before_one_fake_construction(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from vip_fvs import eg2_model_loader
    from vip_fvs.personal_local_video import (
        PersonalLocalConsentRecord, PersonalLocalStartupConfig, PersonalLocalWorkloadPreview,
        open_personal_local_construction_gate,
    )

    model_root = tmp_path / "model"
    model_root.mkdir()
    (model_root / "sentence_bert_config.json").write_text(json.dumps(
        {"modality_config": {"text": {"enabled": True}, "message": {"enabled": True}}}
    ))
    (model_root / "config_sentence_transformers.json").write_text(json.dumps(
        {"prompts": {"Retrieval-query": "task: search result | query: "}}
    ))
    tokenizer = model_root / "tokenizer.json"
    tokenizer.write_bytes(b"test-only loader tokenizer")
    tokenizer_rows = [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer.read_bytes()).hexdigest()}]
    tokenizer_sha = hashlib.sha256(json.dumps(
        tokenizer_rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    effective_sha = hashlib.sha256(json.dumps(
        {"text": {"enabled": True}}, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    record, _model_root, identity, profiles, _window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    identity = replace(identity, tokenizer_inventory_sha256=tokenizer_sha,
                       effective_modality_config_sha256=effective_sha)
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    profiles = _build_direct_modality_eg2_profiles(identity)
    technical = {
        "model": {"identity": identity.representation_id, "revision": identity.model_revision,
                  "weights_sha256": identity.weights_sha256,
                  "artifact_inventory_sha256": identity.model_inventory_sha256},
        "processor": {"identity": identity.processor_identity, "revision": "processor-r1",
                      "artifact_inventory_sha256": identity.processor_digest},
        "runtime": {"identity": identity.runtime_identity, "version": "test-runtime",
                    "runtime_lock_sha256": identity.runtime_lock_sha256,
                    "implementation_sha256": hashlib.sha256(
                        Path(eg2_model_loader.__file__).read_bytes()
                    ).hexdigest(), "package_set_sha256": identity.package_set_sha256},
        "application": {"identity": "vip-test", "version": "1", "implementation_sha256": "5" * 64},
        "modality_profile": {"identity": identity.representation_id,
                              "point_fingerprint": profiles[0].profile_fingerprint,
                              "video_fingerprint": profiles[1].profile_fingerprint},
    }
    ceilings = {"max_rss_bytes": 10000, "max_mps_driver_bytes": 10000, "max_temp_bytes": 10000,
                "max_encoded_inputs": 2, "max_constructors": 1}
    retention = {"retain_source_media": True, "retain_prepared_inputs": False,
                 "retain_vectors": True, "retain_debug_artifacts": False, "expires_after_days": 1}
    preview_payload = {
        "schema_id": "vip.personal-local.preview.v1", "preview_id": "p1", "source_identity": "s1",
        "source_revision_id": "sr1", "source_sha256": "a" * 64, "workload_manifest_sha256": "b" * 64,
        "prepared_input_sha256": "c" * 64, "ordered_coverage_sha256": "d" * 64,
        "temporal_binding_sha256": "e" * 64, "application_identity": "vip-test",
        "model_identity": identity.representation_id, "processor_identity": identity.processor_identity,
        "runtime_identity": identity.runtime_identity, "technical_commitments": technical,
        "operations": ["build", "query"], "model_root": str(model_root), "output_root": str(tmp_path / "out"),
        "attempt_namespace": "attempts",
        "query": "query", "top_k": 1, "constructor_budget": 1, "encoding_budget": 2,
        "max_wall_clock_seconds": 10, "resource_ceilings": ceilings, "retention_policy": retention,
    }
    preview_raw = canonical_bytes(preview_payload)
    preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        preview_raw, expected_sha256=hashlib.sha256(preview_raw).hexdigest(),
    )
    startup_payload = {
        "schema_id": "vip.personal-local.startup.v1", "workload_manifest_sha256": "b" * 64,
        "application_identity": "vip-test", "runtime_identity": identity.runtime_identity,
        "technical_commitments": technical, "model_root": str(model_root),
        "output_root": str(tmp_path / "out"), "attempt_namespace": "attempts",
        "max_wall_clock_seconds": 10, "resource_ceilings": ceilings, "retention_policy": retention,
    }
    startup_raw = canonical_bytes(startup_payload)
    startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup_raw, expected_sha256=hashlib.sha256(startup_raw).hexdigest(),
    )
    consent_payload = {"schema_id": "vip.personal-local.consent.v1", "consent_id": "c1",
                       "preview_sha256": preview.sha256, "accepted_at": "2026-12-12T12:00:00Z",
                       "active_session_id": "session-1", "accepted": True}
    consent_raw = canonical_bytes(consent_payload)
    consent = PersonalLocalConsentRecord.from_canonical_bytes(
        consent_raw, expected_sha256=hashlib.sha256(consent_raw).hexdigest(),
    )
    calls = []
    fail_constructor = {"enabled": False}
    pins = dict(expected_startup_sha256=startup.sha256, expected_preview_sha256=preview.sha256,
                expected_consent_sha256=consent.sha256)
    with pytest.raises(ValueError, match="EXTERNAL_DIGEST_MISMATCH"):
        open_personal_local_construction_gate(
            startup=startup, preview=preview, consent=consent, attempt_id="invalid-consent",
            created_at="2026-12-12T12:01:00Z",
            **{**pins, "expected_consent_sha256": "0" * 64},
        )
    gate, _reservation = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=consent, attempt_id="attempt-1",
        created_at="2026-12-12T12:01:00Z", **pins,
    )
    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            return self.module

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append(1)
            if fail_constructor["enabled"]:
                raise RuntimeError("synthetic constructor failure")
            return Model()

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    args = dict(
        model_root=model_root, model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
        processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
        representation_version="direct-modality-v2", direct_modality_identity=identity,
        expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
        personal_local_gate=gate, model_entry_observations_out=[], _sentence_transformer_cls=Constructor,
        personal_local_application_identity="vip-test", personal_local_application_version="1",
        personal_local_application_implementation_sha256="5" * 64,
        _torch_module=Torch(), _offline_override_for_test=True,
    )
    assert calls == []
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    changed_runtime_identity = replace(identity, runtime_lock_sha256="f" * 64)
    changed_runtime_profiles = _build_direct_modality_eg2_profiles(changed_runtime_identity)
    invalid_requests = (
        ({**args, "model_revision": "wrong"}, "COMMITMENT_MISMATCH"),
        ({**args, "personal_local_application_identity": "other-app"}, "COMMITMENT_MISMATCH"),
        ({**args, "personal_local_application_version": "other-version"}, "COMMITMENT_MISMATCH"),
        ({**args, "personal_local_application_implementation_sha256": "f" * 64}, "COMMITMENT_MISMATCH"),
        ({**args, "direct_modality_identity": changed_runtime_identity,
          "expected_profile_fingerprints": tuple(p.profile_fingerprint for p in changed_runtime_profiles)},
         "COMMITMENT_MISMATCH"),
        ({**args, "expected_profile_fingerprints": ("f" * 64, "e" * 64)}, "PROFILE_BINDING_MISMATCH"),
    )
    for request, error in invalid_requests:
        with pytest.raises(ValueError, match=error):
            eg2_model_loader.load_controlled_local_eg2_runtime(**request)
    assert calls == []
    with pytest.raises(ValueError, match="REQUIRES_DIRECT_MODALITY_V2"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            **{**args, "representation_version": "p13-v1"},
        )
    assert calls == []
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    start_together = Barrier(2)

    def concurrent_load():
        start_together.wait()
        try:
            return eg2_model_loader.load_controlled_local_eg2_runtime(**args)
        except ValueError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = tuple(pool.map(lambda _index: concurrent_load(), range(2)))
    runtimes = next(result for result in results if isinstance(result, tuple))
    refusals = [result for result in results if isinstance(result, ValueError)]
    assert len(refusals) == 1 and "CONSTRUCTOR_ALREADY_CLAIMED" in str(refusals[0])
    assert calls == [1]
    first_claim = tmp_path / "out" / "attempts" / "attempt-1" / "constructor-claim.json"
    assert json.loads(first_claim.read_text()) == {
        "schema_id": "vip.personal-local.constructor-claim.v1",
        "attempt_id": "attempt-1", "reservation_sha256": _reservation.sha256,
    }
    def captured_model(encoder):
        return next(cell.cell_contents for cell in encoder.__closure__
                    if type(cell.cell_contents) is Model)
    assert captured_model(runtimes[0].text_encoder) is captured_model(runtimes[1].text_encoder)
    with pytest.raises(ValueError, match="CONSTRUCTOR_ALREADY_CLAIMED"):
        eg2_model_loader.load_controlled_local_eg2_runtime(**args)
    assert calls == [1]

    retry_consent_payload = {**consent_payload, "consent_id": "c2"}
    retry_consent_raw = canonical_bytes(retry_consent_payload)
    retry_consent = PersonalLocalConsentRecord.from_canonical_bytes(
        retry_consent_raw, expected_sha256=hashlib.sha256(retry_consent_raw).hexdigest(),
    )
    retry_gate, _retry_reservation = open_personal_local_construction_gate(
        startup=startup, preview=preview, consent=retry_consent, attempt_id="attempt-failing-constructor",
        created_at="2026-12-12T12:02:00Z",
        **{**pins, "expected_consent_sha256": retry_consent.sha256},
    )
    fail_constructor["enabled"] = True
    retry_args = {**args, "personal_local_gate": retry_gate}
    with pytest.raises(RuntimeError, match="synthetic constructor failure"):
        eg2_model_loader.load_controlled_local_eg2_runtime(**retry_args)
    assert calls == [1, 1]
    failed_claim = tmp_path / "out" / "attempts" / "attempt-failing-constructor" / "constructor-claim.json"
    assert failed_claim.is_file()
    with pytest.raises(ValueError, match="CONSTRUCTOR_ALREADY_CLAIMED"):
        eg2_model_loader.load_controlled_local_eg2_runtime(**retry_args)
    assert calls == [1, 1]
    restarted_preview = PersonalLocalWorkloadPreview.from_canonical_bytes(
        preview.to_canonical_bytes(), expected_sha256=preview.sha256,
    )
    restarted_startup = PersonalLocalStartupConfig.from_canonical_bytes(
        startup.to_canonical_bytes(), expected_sha256=startup.sha256,
    )
    restarted_consent = PersonalLocalConsentRecord.from_canonical_bytes(
        retry_consent.to_canonical_bytes(), expected_sha256=retry_consent.sha256,
    )
    with pytest.raises(ValueError, match="CONSENT_ALREADY_CONSUMED"):
        open_personal_local_construction_gate(
            startup=restarted_startup, preview=restarted_preview, consent=restarted_consent,
            attempt_id="attempt-after-restart", created_at="2026-12-12T12:03:00Z",
            **{**pins, "expected_consent_sha256": restarted_consent.sha256},
        )


def test_shared_loader_refuses_test_only_build_authority_without_private_fixture_scope(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader

    model_root, identity, profiles, _release_value, _reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    calls = []

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append(True)
            raise AssertionError("constructor must not be reached")

    with pytest.raises(ValueError, match="AUTHORITY_UNAVAILABLE|BUILD_BINDING_REQUIRED|TEST_ONLY"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
            processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            _sentence_transformer_cls=Constructor, _torch_module=Torch(), _offline_override_for_test=True,
        )
    assert calls == []


def test_test_only_build_authority_cannot_select_real_default_constructor(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope

    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    with _ordinary_v2_build_test_scope(release, reservation):
        with pytest.raises(ValueError, match="EXPLICIT_CONSTRUCTOR_DOUBLES"):
            eg2_model_loader.load_controlled_local_eg2_runtime(
                model_root=model_root, model_revision=identity.model_revision,
                weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
                processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
                representation_version="direct-modality-v2", direct_modality_identity=identity,
                expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
                precall_binding=binding, expected_binding_digest=binding.sha256,
                expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            )
