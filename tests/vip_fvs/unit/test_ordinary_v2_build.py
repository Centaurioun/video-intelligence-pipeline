from __future__ import annotations

import uuid

import numpy as np
import pytest

from test_eg2_model_loader_ordinary_v2_build import _build_loader_fixture
from test_ordinary_v2_build_authority import NOW, _source_rights


def _prepared_fixture(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs

    revision_id = str(uuid.uuid4())
    _record, _model_root, _direct_identity, profiles, window, _old_identity = _fixed_fake_runtime_inputs(tmp_path)
    _point_spec, spec, identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=window,
        video_revision_id=revision_id,
    )
    inventory = identity.declared_inventory[0]
    rights = _source_rights(
        monkeypatch, source_revision=inventory["source_revision_id"], source_sha256=inventory["source_sha256"],
    )
    fixture = _build_loader_fixture(
        monkeypatch, tmp_path, source_rights=rights,
        window_fingerprints=(spec.expected_coverage[0]["window_fingerprint"],),
        prepared_frame_ids=tuple(frame.frame_id for frame in window.frames),
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        output_root=str(tmp_path / "index"),
    )
    return spec, identity, window, fixture


def test_private_build_composes_shared_loader_one_constructor_and_sealed_unadmitted_output(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_build import _build_prepared_video_revision_for_test

    spec, identity, window, (model_root, direct_identity, profiles, release, reservation, binding, scope) = _prepared_fixture(monkeypatch, tmp_path)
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

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append("constructor")
            return Model()

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    receipt = _build_prepared_video_revision_for_test(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=scope,
        video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
        torch_module=Torch(), index_root=tmp_path / "index",
    )
    assert calls == ["constructor"]
    assert receipt.generation_id == identity.video_generation_id
    assert receipt.revision_id == identity.video_revision_id
    assert receipt.window_fingerprints == (scope.window_fingerprints[0],)
    assert receipt.test_only is True
    assert receipt.admission_state == "NOT_ADMITTED"
    assert receipt.semantic_quality == "NOT_OBSERVED"


def test_private_build_rejects_window_substitution_before_model_construction(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _build_prepared_video_revision_for_test

    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    calls = []

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append("constructor")
            raise AssertionError("must refuse before constructor")

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    altered = replace(window, sampling_policy_version=window.sampling_policy_version + 1)
    with pytest.raises(OrdinaryV2BuildDenied, match="WINDOW_ORDER_OR_IDENTITY"):
        _build_prepared_video_revision_for_test(
            model_root=model_root, direct_identity=direct_identity, profiles=profiles,
            release=release, reservation=reservation, binding=binding, expected_scope=scope,
            video_spec=spec, windows=(altered,), sentence_transformer_cls=Constructor,
            torch_module=Torch(), index_root=tmp_path / "index",
        )
    assert calls == []
