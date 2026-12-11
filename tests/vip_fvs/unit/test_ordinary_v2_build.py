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
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs.ordinary_v2_build import _build_prepared_video_revision_for_test
    from vip_fvs.ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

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
    evidence_path = video_revision_paths(
        tmp_path / "index", receipt.generation_id, receipt.revision_id,
    ).root / "ordinary-build-evidence.json"
    assert __import__("hashlib").sha256(evidence_path.read_bytes()).hexdigest() == receipt.build_evidence_sha256
    observed = inspect_sealed_ordinary_v2_build_output(
        video_revision_paths(tmp_path / "index", receipt.generation_id, receipt.revision_id),
        expected_scope=scope, independently_pinned_workload=identity,
        source_rights_proof=release._source_rights, now_utc=NOW,
        expected_build_evidence_sha256=receipt.build_evidence_sha256,
        build_release=release, reservation=reservation, binding_sha256=binding.sha256,
    )
    assert observed.provenance_disposition == "RECONCILED"
    assert observed.test_only is True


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


def test_public_production_build_boundary_unconditionally_rejects_test_only_authority(monkeypatch, tmp_path):
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, build_ordinary_v2_video_index

    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    with pytest.raises(OrdinaryV2BuildDenied, match="PRODUCTION_BUILD_AUTHORITY_INVALID"):
        build_ordinary_v2_video_index(
            model_root=model_root, direct_identity=direct_identity, profiles=profiles,
            source_rights=release._source_rights, release=release, reservation=reservation,
            binding=binding, expected_scope=scope, video_spec=spec, windows=(window,),
            index_root=tmp_path / "index",
        )
    assert not (tmp_path / "index").exists()


def test_build_completion_evidence_has_closed_canonical_schema_and_digest():
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence

    record = {
        "schema_id": "vip07.ordinary-v2-build-evidence.v1",
        "classification": "TEST_ONLY_NONQUALIFYING",
        "release_sha256": "a" * 64,
        "source_rights_sha256": "b" * 64,
        "source_rights_trust_config_sha256": "c" * 64,
        "source_rights_trust_status_sha256": "d" * 64,
        "source_id": "source-1",
        "source_revision": "revision-1",
        "build_trust_config_sha256": "e" * 64,
        "build_trust_status_sha256": "f" * 64,
        "attempt_id": "attempt-1",
        "derived_reservation_id": "derived-reservation-1",
        "signed_reservation_id": "signed-reservation-1",
        "reservation_record_sha256": "e" * 64,
        "constructor_claim_sha256": "f" * 64,
        "precall_binding_sha256": "0" * 64,
        "workload_sha256": "1" * 64,
        "window_fingerprints": ["2" * 64],
        "prepared_frame_ids": ["frame-0"],
        "pts_timebase_evidence_sha256": "3" * 64,
        "application_commit": "4" * 40,
        "application_tree": "5" * 40,
        "implementation_digests": {"src/vip_fvs/ordinary_v2_build.py": "6" * 64},
        "model_revision": "model-1",
        "model_inventory_sha256": "7" * 64,
        "weights_sha256": "8" * 64,
        "processor_digest": "9" * 64,
        "runtime_lock_sha256": "a" * 64,
        "package_set_sha256": "b" * 64,
        "effective_modality_config_sha256": "c" * 64,
        "point_profile_fingerprint": "d" * 64,
        "video_profile_fingerprint": "e" * 64,
        "encoded_input_count": 1,
        "constructor_count": 1,
        "resource_observations": {"rss_bytes": 100, "mps_driver_bytes": None, "temp_bytes": 10},
        "resource_ceilings": {"max_model_loads": 1, "max_encoded_inputs": 1,
                               "max_wall_clock_seconds": 60, "max_rss_bytes": 1024,
                               "max_mps_driver_bytes": 2048, "max_temp_bytes": 4096},
        "terminal_disposition": "SUCCEEDED",
        "output_root": "/tmp/index",
        "generation_id": "generation-1",
        "revision_id": "revision-1",
        "output_inventory_sha256": "f" * 64,
        "seal_raw_sha256": "0" * 64,
    }
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(record)
    assert evidence.to_bytes() == canonical_bytes(record)
    assert evidence.sha256 == __import__("hashlib").sha256(evidence.to_bytes()).hexdigest()
    with pytest.raises(ValueError, match="closed"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "unrecognized": True})
    with pytest.raises(ValueError, match="resource observation"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record, "resource_observations": {"rss_bytes": -1, "mps_driver_bytes": None, "temp_bytes": 10},
        })
    with pytest.raises(ValueError, match="workload lists"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "window_fingerprints": ["not-a-digest"]})
    with pytest.raises(ValueError, match="implementation path"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record, "implementation_digests": {"src/vip_fvs/../secrets.py": "6" * 64},
        })
    with pytest.raises(ValueError, match="output root"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "output_root": "/tmp/../index"})
