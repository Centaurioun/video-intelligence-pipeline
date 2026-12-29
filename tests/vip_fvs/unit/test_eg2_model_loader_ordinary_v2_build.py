from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
from test_ordinary_v2_build_authority import _build_scope, _release, _source_rights, _trust


@pytest.fixture(autouse=True)
def _synthetic_torch_fixture(monkeypatch):
    """Supply only the tensor constructors used by generated identity fixtures."""
    import sys
    import types
    import numpy as np
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape),
    ))


def _populate_synthetic_eg2_artifacts(model_root: Path, monkeypatch) -> tuple[str, str, str, str]:
    from persistent_local_index.model_space import canonical_json
    from vip_fvs import eg2_model_loader
    from vip_fvs._eg2_artifact_io import compute_direct_modality_tokenizer_digest

    defaults = {
        "config.json": b'{"architectures":["EmbeddingGemma2"]}',
        "model.safetensors": b"synthetic-eg2-weights-fixture",
        "modules.json": b"[]",
        "preprocessor_config.json": b"{}",
        "processor_config.json": b'{"processor_class":"EmbeddingGemma2Processor"}',
        "tokenizer.model": b"synthetic-tokenizer-model",
        "tokenizer_config.json": b"{}",
        "1_Pooling/config.json": b"{}",
        "2_Normalize/config.json": b"{}",
    }
    for rel_path, content in defaults.items():
        target = model_root / rel_path
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
    weights_sha = hashlib.sha256((model_root / "model.safetensors").read_bytes()).hexdigest()
    processor_sha = hashlib.sha256((model_root / "processor_config.json").read_bytes()).hexdigest()
    patched_required = tuple(
        (rel, weights_sha if rel == "model.safetensors" else processor_sha if rel == "processor_config.json" else None)
        for rel, _expected in eg2_model_loader.EG2_REQUIRED_ARTIFACTS
    )
    monkeypatch.setattr(eg2_model_loader, "EG2_REQUIRED_ARTIFACTS", patched_required)
    inventory = eg2_model_loader.verify_eg2_artifact_inventory(model_root)
    inventory_sha = hashlib.sha256(canonical_json(inventory).encode("utf-8")).hexdigest()
    tokenizer_sha = compute_direct_modality_tokenizer_digest(
        model_root, eg2_model_loader._DIRECT_MODALITY_TOKENIZER_NAMES,
    )
    return weights_sha, processor_sha, inventory_sha, tokenizer_sha


def _build_loader_fixture(
    monkeypatch, tmp_path, *, source_rights=None, window_fingerprints=None,
    prepared_frame_ids=None, generation_id=None, revision_id=None, output_root=None,
):
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.eg2_runtime import ordered_video_window_fingerprint
    from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test

    record, model_root, identity, profiles, window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    weights_sha, processor_sha, inventory_sha, tokenizer_sha = _populate_synthetic_eg2_artifacts(
        model_root, monkeypatch,
    )
    identity = replace(
        identity,
        weights_sha256=weights_sha,
        processor_digest=processor_sha,
        model_inventory_sha256=inventory_sha,
        tokenizer_inventory_sha256=tokenizer_sha,
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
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
    import sys
    import types
    import numpy as np

    # The shared identity fixture only needs shaped synthetic frame payloads.
    # Keep this generated test independent of a real Torch installation.
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape),
    ))

    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    calls = []
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_args, **_kwargs: (
        calls.append("initial-telemetry") or EG2ResourceSnapshot(
            elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
            mps_driver_bytes=1, temp_bytes=1,
        )
    ))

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
        class mps:
            @staticmethod
            def synchronize():
                calls.append("mps-synchronize")
            @staticmethod
            def current_allocated_memory():
                calls.append("initial-telemetry")
                return 0
            @staticmethod
            def driver_allocated_memory():
                return 0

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
    assert calls == ["mps-synchronize", "initial-telemetry", "physical-constructor"]
    # Controlled MPS setup and the initial resource sample must precede the
    # physical constructor (the injected Torch double keeps this generated-only).
    assert calls.index("mps-synchronize") < calls.index("physical-constructor")
    assert point_runtime.profile.representation_kind == "POINT"
    assert video_runtime.profile.representation_kind == "VIDEO_WINDOW"
    assert point_runtime.is_test_double is True
    assert video_runtime.is_test_double is True
    calls.clear()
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
    assert calls == ["mps-synchronize", "initial-telemetry"]


def test_controlled_mps_initialization_failure_prevents_physical_constructor(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope
    import sys, types, numpy as np
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))
    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    calls = []
    class Torch:
        bfloat16 = object()
        class mps:
            @staticmethod
            def synchronize():
                calls.append("sync")
                raise RuntimeError("synthetic init failure")
        class backends:
            class mps:
                @staticmethod
                def is_available(): return True
    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append("constructor")
            raise AssertionError("must not construct")
    with _ordinary_v2_build_test_scope(release, reservation), pytest.raises(RuntimeError, match="synthetic init failure"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
            processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            _sentence_transformer_cls=Constructor, _torch_module=Torch(), _offline_override_for_test=True)
    assert calls == ["sync"]


@pytest.mark.parametrize("snapshot, expected", [
    (None, "EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED"),
    ("over", "EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED"),
])
def test_initial_resource_guard_fails_closed(monkeypatch, tmp_path, snapshot, expected):
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope
    import sys, types, numpy as np
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))
    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    events = []
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    def sample(*_args, **_kwargs):
        events.append("sample")
        if snapshot is None: return None
        return EG2ResourceSnapshot(elapsed_seconds=0.01,
            peak_rss_bytes=(scope.max_rss_bytes + 1 if snapshot == "over" else 1),
            mps_allocated_bytes=1, mps_driver_bytes=1, temp_bytes=1)
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", sample)
    class Torch:
        bfloat16 = object()
        class mps:
            @staticmethod
            def synchronize(): events.append("sync")
        class backends:
            class mps:
                @staticmethod
                def is_available(): return True
    class Constructor:
        def __new__(cls, *_args, **_kwargs): events.append("constructor"); raise AssertionError
    with _ordinary_v2_build_test_scope(release, reservation), pytest.raises((ValueError, TypeError), match=expected):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
            processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            _sentence_transformer_cls=Constructor, _torch_module=Torch(), _offline_override_for_test=True)
    assert events == ["sync", "sample"]


def test_invalid_preflight_binding_fails_before_mps(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope
    import sys, types, numpy as np
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))
    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    events=[]
    class Torch:
        bfloat16=object()
        class mps:
            @staticmethod
            def synchronize(): events.append("sync")
        class backends:
            class mps:
                @staticmethod
                def is_available(): events.append("available"); return True
    with _ordinary_v2_build_test_scope(release,reservation), pytest.raises(ValueError):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256, processor_digest=identity.processor_digest,
            processor_observations_out=[], artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2", direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            precall_binding=binding, expected_binding_digest="0"*64,
            expected_binding_values=scope.to_dict(), model_entry_observations_out=[],
            _sentence_transformer_cls=object, _torch_module=Torch(), _offline_override_for_test=True)
    assert events == []


def test_final_authority_revalidation_denial_prevents_construction(monkeypatch, tmp_path):
    from vip_fvs import eg2_model_loader, eg2_candidate_identity
    from vip_fvs.eg2_candidate_identity import _ordinary_v2_build_test_scope
    import sys, types, numpy as np
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape)))
    model_root, identity, profiles, release, reservation, binding, scope = _build_loader_fixture(monkeypatch, tmp_path)
    events=[]; calls={"validate":0}
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: (
        events.append("sample") or EG2ResourceSnapshot(.01, 1, 1, 1, 1)))
    original=eg2_candidate_identity._validate_ordinary_v2_build_binding_for_test
    def validate(*args, **kwargs):
        calls["validate"] += 1
        if calls["validate"] == 2: raise ValueError("synthetic final authority expiry")
        return original(*args, **kwargs)
    monkeypatch.setattr(eg2_candidate_identity,"_validate_ordinary_v2_build_binding_for_test",validate)
    class Torch:
        bfloat16=object()
        class mps:
            @staticmethod
            def synchronize(): events.append("sync")
        class backends:
            class mps:
                @staticmethod
                def is_available(): return True
    class Constructor:
        def __new__(cls,*a,**k): events.append("constructor"); raise AssertionError
    with _ordinary_v2_build_test_scope(release,reservation), pytest.raises(ValueError,match="synthetic final authority expiry"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root=model_root, model_revision=identity.model_revision, weights_sha256=identity.weights_sha256,
            processor_digest=identity.processor_digest, processor_observations_out=[],
            artifact_inventory_sha256=identity.model_inventory_sha256, representation_version="direct-modality-v2",
            direct_modality_identity=identity, expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            precall_binding=binding, expected_binding_digest=binding.sha256, expected_binding_values=scope.to_dict(),
            model_entry_observations_out=[], _sentence_transformer_cls=Constructor,_torch_module=Torch(),
            _offline_override_for_test=True)
    assert events == ["sync", "sample"]


def test_library_gate_rejects_callback_override():
    from vip_fvs import eg2_model_loader
    from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchConstructionGate
    gate = object.__new__(PersonalLocalLibrarySearchConstructionGate)
    with pytest.raises(ValueError, match="EG2_LIBRARY_SEARCH_CALLBACK_OR_BINDING_OVERRIDE_REFUSED"):
        eg2_model_loader.load_controlled_local_eg2_runtime(
            model_root="unused", model_revision="r", weights_sha256="a"*64,
            processor_digest="b"*64, processor_observations_out=[],
            representation_version="direct-modality-v2", personal_local_library_search_gate=gate,
            _before_physical_load=lambda: None, _offline_override_for_test=True,
            _sentence_transformer_cls=object, _torch_module=object())


@pytest.mark.parametrize("field,value", [
    ("elapsed_seconds", True), ("elapsed_seconds", float("nan")),
    ("elapsed_seconds", float("inf")), ("elapsed_seconds", "0.1"),
    ("mps_allocated_bytes", True), ("mps_allocated_bytes", 1.5),
    ("mps_allocated_bytes", -1),
])
def test_initial_resource_guard_rejects_malformed_telemetry(field, value):
    from dataclasses import replace
    from vip_fvs.eg2_model_loader import _AuthorizedInitialResourceGuard
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    sample = EG2ResourceSnapshot(.1, 1, 1, 1, 1)
    sample = replace(sample, **{field: value})
    guard = _AuthorizedInitialResourceGuard("a"*64, 10, 10, 10)
    with pytest.raises(ValueError, match="EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED"):
        guard.enforce(sample, "a"*64)


def test_initial_resource_guard_accepts_unavailable_allocated_telemetry():
    from vip_fvs.eg2_model_loader import _AuthorizedInitialResourceGuard
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    guard = _AuthorizedInitialResourceGuard("a"*64, 10, 10, 10)
    guard.enforce(EG2ResourceSnapshot(.1, 1, None, 1, 1), "a"*64)


def test_personal_local_gate_checks_consent_and_identity_before_one_fake_construction(monkeypatch, tmp_path):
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
    weights_sha, processor_sha, inventory_sha, tokenizer_sha = _populate_synthetic_eg2_artifacts(
        model_root, monkeypatch,
    )
    effective_sha = hashlib.sha256(json.dumps(
        {"text": {"enabled": True}}, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    record, _model_root, identity, profiles, _window, _video_identity = _fixed_fake_runtime_inputs(tmp_path)
    identity = replace(
        identity,
        weights_sha256=weights_sha,
        processor_digest=processor_sha,
        model_inventory_sha256=inventory_sha,
        tokenizer_inventory_sha256=tokenizer_sha,
        effective_modality_config_sha256=effective_sha,
    )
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
        class mps:
            @staticmethod
            def synchronize(): pass
            @staticmethod
            def current_allocated_memory(): return 0
            @staticmethod
            def driver_allocated_memory(): return 0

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
