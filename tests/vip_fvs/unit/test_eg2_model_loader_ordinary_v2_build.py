from __future__ import annotations

from dataclasses import replace
import hashlib
import json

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
