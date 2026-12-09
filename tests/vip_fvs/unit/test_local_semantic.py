"""RED-first tests for the explicit local semantic retrieval seam.

These tests deliberately use tiny injected stubs.  They prove wiring and
provenance without loading model weights or making any provider/network call.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    TEXT_PREPROCESSING_CONTRACT,
    SemanticSpace,
    build_generation_spec,
)
from vip_fvs import retrieval_adapter as adapter
from vip_fvs import semantic_index
from vip_fvs.local_semantic import CheckedLocalSemanticRuntime


def _real_space() -> SemanticSpace:
    """A completely explicit, test-only local model-space identity."""
    return SemanticSpace(
        model_identity="local-test-model",
        frozen_revision="test-revision",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype=EMBEDDING_DTYPE,
        normalization="l2",
    )


def test_local_runtime_uses_canonical_semantic_space_identity():
    """FVS runtime validation shares the stable seam's exact identity type."""
    space = _real_space()
    assert semantic_index.SemanticSpace is SemanticSpace
    assert isinstance(space, semantic_index.SemanticSpace)
    assert isinstance(
        CheckedLocalSemanticRuntime(_stub_image_embedder, _stub_text_embedder, space),
        CheckedLocalSemanticRuntime,
    )


def _stub_image_embedder(paths):
    values = list(paths)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


def _stub_text_embedder(texts):
    values = list(texts)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


def test_real_mode_requires_explicit_local_embedding_configuration(tmp_path):
    """No real invocation may silently become a fake-embedding invocation."""
    with pytest.raises(ValueError, match="EMBEDDERS_REQUIRED"):
        adapter.retrieve({"source_path": tmp_path / "source.mp4"}, "query", tmp_path / "index")

    with pytest.raises(ValueError, match="SEMANTIC_SPACE_REQUIRED"):
        adapter.retrieve(
            {"source_path": tmp_path / "source.mp4"},
            "query",
            tmp_path / "index",
            image_embedder=_stub_image_embedder,
            text_embedder=_stub_text_embedder,
        )


def test_real_mode_never_falls_back_to_fake_helpers(monkeypatch, tmp_path):
    """Explicit real seams are used even when the fake helpers are available."""
    calls = {"image": 0, "text": 0}

    def image(paths):
        calls["image"] += 1
        return _stub_image_embedder(paths)

    def text(texts):
        calls["text"] += 1
        return _stub_text_embedder(texts)

    def forbidden(*_args, **_kwargs):
        raise AssertionError("fake embedding fallback was consulted")

    monkeypatch.setattr(adapter, "fake_image_embedder", forbidden)
    monkeypatch.setattr(adapter, "fake_text_embedder", forbidden)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    result = adapter.retrieve(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        image_embedder=image,
        text_embedder=text,
        semantic_space=_real_space(),
        fake_embedder=False,
    )

    assert result.fake_embedder_used is False
    assert calls == {"image": 0, "text": 0}


def test_explicit_real_configuration_cannot_be_overridden_by_fake_flag(monkeypatch, tmp_path):
    """A supplied real space must not be silently replaced by synthetic identity."""
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    result = adapter.retrieve(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        image_embedder=_stub_image_embedder,
        text_embedder=_stub_text_embedder,
        semantic_space=_real_space(),
        fake_embedder=True,
    )

    assert result.fake_embedder_used is False
    assert result.space_id == build_generation_spec(_real_space()).space_id


def test_real_mode_propagates_semantic_space_and_invocation_ref(monkeypatch, tmp_path):
    space = _real_space()
    expected = build_generation_spec(space)
    observed = {}

    def index(_self, source, root, spec, image_embedder):
        observed["index"] = (Path(source), Path(root), spec, image_embedder)

    def query(_self, root, spec, texts, text_embedder, *, top_k):
        observed["query"] = (Path(root), spec, list(texts), text_embedder, top_k)
        return {texts[0]: ()}

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", index)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", query)

    result = adapter.retrieve(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        top_k=3,
        image_embedder=_stub_image_embedder,
        text_embedder=_stub_text_embedder,
        semantic_space=space,
        invocation_ref="run-42/attempt-7",
    )

    assert observed["index"][2] == expected
    assert observed["query"][1] == expected
    assert observed["index"][2].space is space
    assert result.generation_id == expected.generation_id
    assert result.space_id == expected.space_id
    assert result.invocation_ref == "run-42/attempt-7"
    assert result.fake_embedder_used is False


def test_real_eg2_runtime_rejects_synthetic_interchange_and_invalid_outputs():
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch
    from vip_fvs.local_semantic import (
        CheckedRealEG2Runtime,
        CheckedSyntheticEG2Runtime,
        LocalSemanticRuntimeError,
        RealEG2Profile,
        SyntheticEG2Profile,
        resolve_real_eg2_runtime,
    )

    real_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
        dimension=768,
    )
    alt_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Document",
        representation_kind="VIDEO_WINDOW",
        dimension=768,
    )
    assert real_profile.profile_fingerprint != alt_profile.profile_fingerprint

    synthetic_profile = SyntheticEG2Profile(
        profile_id="syn-1",
        model_identity="syn-m",
        processor_identity="syn-p",
        encoder_contract_id="syn-c",
        preprocessing_id="syn-pre",
        dimension=768,
        normalization_tolerance=1e-6,
    )
    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_PROFILE_REQUIRED"):
        resolve_real_eg2_runtime(
            profile=synthetic_profile,
            text_encoder=lambda q: np.zeros((len(q), 768), dtype=np.float32),
            video_encoder=lambda w: None,
        )


    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_PROFILE_INCOMPATIBLE"):
        RealEG2Profile(
            profile_id="bad-dim",
            model_identity="google/embeddinggemma-2",
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="1" * 64,
            processor_digest="2" * 64,
            processor_identity="EmbeddingGemma2Processor",
            encoder_contract_id="vip07-real-eg2-contract-v1",
            preprocessing_id="vip07-real-eg2-preproc-v1",
            prompt_name="Retrieval-query",
            representation_kind="VIDEO_WINDOW",
            dimension=256,
        )

    invoked = {"text": 0}
    unit_vec = np.zeros((1, 768), dtype=np.float32)
    unit_vec[0, 0] = 1.0

    def text_enc(queries):
        invoked["text"] += 1
        return np.repeat(unit_vec, len(queries), axis=0)

    def video_enc(windows):
        receipts = tuple(
            ProcessorReceipt(
                window_fingerprint="a" * 64,
                frame_ids=tuple(f.frame_id for f in w.frames),
                decoded_input_sha256s=tuple(f.decoded_input_sha256 for f in w.frames),
                retained_frame_count=len(w.frames),
                output_frame_ids=tuple(f.frame_id for f in w.frames),
                evidence_scope="preflight",
                processor_tensor_sha256=None,
                model_consumed_tensor_sha256=None,
            )
            for w in windows
        )
        return VideoEmbeddingBatch(vectors=np.repeat(unit_vec, len(windows), axis=0), receipts=receipts)

    rt = resolve_real_eg2_runtime(
        profile=real_profile, text_encoder=text_enc, video_encoder=video_enc, is_test_double=True
    )
    assert isinstance(rt, CheckedRealEG2Runtime)
    assert not isinstance(rt, CheckedSyntheticEG2Runtime)

    # Invalid queries refuse before encoder invocation
    with pytest.raises(LocalSemanticRuntimeError, match="EG2_QUERY_TEXT_INVALID"):
        rt.embed_texts(["   "])
    assert invoked["text"] == 0

    # Non-finite / wrong-dtype / unnormalized vectors refuse
    bad_rt = resolve_real_eg2_runtime(
        profile=real_profile,
        text_encoder=lambda q: np.full((len(q), 768), np.nan, dtype=np.float32),
        video_encoder=video_enc,
        is_test_double=True,
    )
    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_QUERY_EMBEDDINGS_INVALID"):
        bad_rt.embed_texts(["arabesque"])

    # P13-R01: resolve_real_eg2_runtime can never produce a controlled actual runtime
    from vip_fvs.local_semantic import is_controlled_real_runtime, validate_p13_real_eg2_profile
    untrusted_rt = resolve_real_eg2_runtime(
        profile=real_profile, text_encoder=text_enc, video_encoder=video_enc
    )
    assert untrusted_rt.is_test_double is True
    assert is_controlled_real_runtime(untrusted_rt) is False

    # P13-R08: unapproved token budget or prompt refuses under P1.3 policy validator
    validate_p13_real_eg2_profile(real_profile)
    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_P13_POLICY_INCOMPATIBLE"):
        validate_p13_real_eg2_profile(alt_profile)

    bad_tokens = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
        video_soft_tokens=280,
    )
    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_P13_POLICY_INCOMPATIBLE"):
        validate_p13_real_eg2_profile(bad_tokens)


def _direct_modality_identity(identity_type, *, representation_id, capability_kind):
    return identity_type(
        representation_id=representation_id,
        representation_version=2,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        model_inventory_sha256="1" * 64,
        weights_sha256="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest="3" * 64,
        tokenizer_inventory_sha256="4" * 64,
        effective_modality_config_sha256="5" * 64,
        runtime_lock_sha256="6" * 64,
        runtime_identity="eg2-mps-py313-macos-arm64-v2-test",
        package_set_sha256="7" * 64,
        lexical_interpreter_sha256="8" * 64,
        encoder_contract_id=f"{representation_id}:encoder-v2",
        encoder_implementation_sha256="9" * 64,
        prompt_name="Retrieval-query",
        prompt_task="query",
        prompt_text="task: search result | query: ",
        route_contract_id=f"{representation_id}:route-v2",
        preprocessing_policy_id=f"{representation_id}:preprocess-v2",
        capability_kind=capability_kind,
    )


def _direct_modality_profile(identity):
    from vip_fvs.local_semantic import RealEG2Profile

    return RealEG2Profile(
        profile_id=identity.representation_id,
        model_identity="google/embeddinggemma-2",
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        processor_identity=identity.processor_identity,
        encoder_contract_id=identity.encoder_contract_id,
        preprocessing_id=identity.preprocessing_policy_id,
        prompt_name=identity.prompt_name,
        representation_kind=identity.capability_kind,
        artifact_inventory_sha256=identity.model_inventory_sha256,
        representation_identity=identity,
    )


def test_p13_profile_fingerprints_remain_exact():
    from vip_fvs.eg2_model_loader import _build_real_eg2_profiles

    point, video = _build_real_eg2_profiles(
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        artifact_inventory_sha256="3" * 64,
    )

    assert point.profile_fingerprint == "5926d96af5a46af2b047a80d3303c31012fb0f8b79c7c7a765ccddf6348bc8f3"
    assert video.profile_fingerprint == "700dcbda74eacbe5d12c85ec893388ee613866de6019c5389331520abc3d4cf5"


def test_direct_modality_profile_builder_creates_distinct_pair_with_shared_model_identity():
    import hashlib

    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    digest = lambda name: hashlib.sha256(name.encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        model_inventory_sha256=digest("inventory"),
        weights_sha256=digest("weights"),
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=digest("processor"),
        tokenizer_inventory_sha256=digest("tokenizer"),
        effective_modality_config_sha256=digest("modality"),
        runtime_lock_sha256=digest("lock"),
        runtime_identity="eg2-v2-runtime",
        package_set_sha256=digest("packages"),
        lexical_interpreter_sha256=digest("interpreter"),
        encoder_contract_id="point-direct-v2",
        encoder_implementation_sha256=digest("loader"),
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text="task: search result | query: ",
        route_contract_id="direct-modality-v2",
        preprocessing_policy_id="direct-point-v2",
        capability_kind="POINT",
    )

    point, video = _build_direct_modality_eg2_profiles(identity)

    assert point.profile_id == "vip07-real-eg2-point-direct-modality-v2"
    assert video.profile_id == "vip07-real-eg2-video-direct-modality-v2"
    assert point.profile_fingerprint != video.profile_fingerprint
    assert point.representation_identity.model_inventory_sha256 == video.representation_identity.model_inventory_sha256
    assert point.normalization_tolerance == video.normalization_tolerance == 1e-6


def test_direct_modality_identity_requires_complete_committed_fields():
    import vip_fvs.local_semantic as local_semantic

    identity_type = getattr(local_semantic, "DirectModalityEG2Identity", None)
    assert identity_type is not None, "versioned direct-modality profile identity is required"
    with pytest.raises(ValueError, match="DIRECT_MODALITY_IDENTITY_INCOMPATIBLE"):
        identity_type(**{
            **_direct_modality_identity(
                identity_type,
                representation_id="vip07-real-eg2-point-direct-modality-v2",
                capability_kind="POINT",
            ).__dict__,
            "tokenizer_inventory_sha256": "not-a-digest",
        })


def test_direct_modality_point_and_video_profiles_are_distinct():
    import vip_fvs.local_semantic as local_semantic

    identity_type = getattr(local_semantic, "DirectModalityEG2Identity", None)
    assert identity_type is not None, "versioned direct-modality profile identity is required"
    point_id = _direct_modality_identity(
        identity_type,
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        capability_kind="POINT",
    )
    video_id = _direct_modality_identity(
        identity_type,
        representation_id="vip07-real-eg2-video-direct-modality-v2",
        capability_kind="VIDEO_WINDOW",
    )
    point, video = _direct_modality_profile(point_id), _direct_modality_profile(video_id)

    assert point.profile_fingerprint != video.profile_fingerprint
    assert point.model_revision == video.model_revision
    assert point.weights_sha256 == video.weights_sha256
    assert point.runtime_identity == video.runtime_identity
    assert point_id.canonical_record()["capability_kind"] == "POINT"
    assert video_id.canonical_record()["capability_kind"] == "VIDEO_WINDOW"


def test_v2_real_vectors_use_one_e_minus_six_norm_tolerance():
    import vip_fvs.local_semantic as local_semantic

    identity_type = getattr(local_semantic, "DirectModalityEG2Identity", None)
    assert identity_type is not None, "versioned direct-modality profile identity is required"
    identity = _direct_modality_identity(
        identity_type,
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        capability_kind="POINT",
    )
    profile = _direct_modality_profile(identity)

    valid = np.zeros((1, 768), dtype=np.float32)
    valid[0, 0] = 1.0000005
    local_semantic._validate_real_eg2_vectors(valid, 1, profile, "INVALID")
    loose_only = np.zeros((1, 768), dtype=np.float32)
    loose_only[0, 0] = 1.000005
    with pytest.raises(ValueError, match="INVALID"):
        local_semantic._validate_real_eg2_vectors(loose_only, 1, profile, "INVALID")


def test_real_eg2_point_semantic_space_and_session_bundle_model_free(tmp_path, monkeypatch):
    import hashlib
    import json
    from types import SimpleNamespace
    import vip_fvs.eg2_model_loader as eg2_loader
    from vip_fvs.eg2_model_loader import EG2_REQUIRED_ARTIFACTS, load_real_eg2_session_bundle
    from vip_fvs.local_semantic import (
        CheckedLocalSemanticRuntime,
        LocalSemanticRuntimeError,
        RealEG2Profile,
        real_eg2_point_local_runtime,
        resolve_real_eg2_runtime,
        semantic_space_for_real_eg2_profile,
    )
    from persistent_local_index.model_space import canonical_json

    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256="3" * 64,
        representation_kind="POINT",
    )
    video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256="3" * 64,
        representation_kind="VIDEO_WINDOW",
    )

    space = semantic_space_for_real_eg2_profile(point_profile)
    assert space.embedding_dim == 768
    assert space.image_preprocessing_digest == point_profile.profile_fingerprint
    assert space.model_identity == "google/embeddinggemma-2"
    with pytest.raises(LocalSemanticRuntimeError, match="REAL_EG2_POINT_PROFILE_REQUIRED"):
        semantic_space_for_real_eg2_profile(video_profile)

    def _unit_vec(_items):
        vec = np.ones((len(list(_items)), 768), dtype=np.float32)
        return vec / np.linalg.norm(vec, axis=1, keepdims=True)

    pt_rt = resolve_real_eg2_runtime(
        profile=point_profile,
        text_encoder=_unit_vec,
        video_encoder=lambda w: (_ for _ in ()).throw(AssertionError("unexpected video")),
        image_encoder=_unit_vec,
        is_test_double=True,
    )
    local_rt = real_eg2_point_local_runtime(pt_rt)
    assert isinstance(local_rt, CheckedLocalSemanticRuntime)
    assert local_rt.fake is True
    assert local_rt.semantic_space == space

    # Build a minimal valid model_root + matching receipt on disk for load_real_eg2_session_bundle
    model_root = tmp_path / "eg2_model"
    model_root.mkdir()
    for rel, _expected in EG2_REQUIRED_ARTIFACTS:
        p = model_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"asset:{rel}".encode("utf-8"))
    monkeypatch.setattr(
        eg2_loader,
        "EG2_REQUIRED_ARTIFACTS",
        tuple((rel, None) for rel, _expected in EG2_REQUIRED_ARTIFACTS),
    )

    from vip_fvs.eg2_model_loader import verify_eg2_artifact_inventory
    inventory = verify_eg2_artifact_inventory(model_root)
    inv_sha = hashlib.sha256(canonical_json(inventory).encode("utf-8")).hexdigest()
    by_path = {e["path"]: e["observed_sha256"] for e in inventory}
    pt_p = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=str(by_path["model.safetensors"]),
        processor_digest=str(by_path["processor_config.json"]),
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=inv_sha,
        representation_kind="POINT",
    )
    vd_p = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256=str(by_path["model.safetensors"]),
        processor_digest=str(by_path["processor_config.json"]),
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=inv_sha,
        representation_kind="VIDEO_WINDOW",
    )
    receipt = {
        "schema_id": "vip07.real-eg2-qualification-receipt.v1",
        "campaign_id": "camp-bundle-1",
        "disposition": "QUALIFIED_REAL_EG2",
        "qualification_mode": "REAL_EG2",
        "is_qualified_real_eg2": True,
        "is_test_double": False,
        "profile_fingerprint": pt_p.profile_fingerprint,
        "profiles": {
            "point_profile_fingerprint": pt_p.profile_fingerprint,
            "video_profile_fingerprint": vd_p.profile_fingerprint,
        },
        "model_loads": 1,
        "model_loaded": True,
        "encoded_inputs": 6,
        "artifact_inventory": inventory,
        "processor_observations": [{"modality": "video", "evidence_scope": "preflight"}],
        "persistence_evidence": {"point_generation_id": "g1", "video_generation_id": "g2"},
        "retrieval_evidence": {
            "point_hit_count": 1,
            "video_hit_count": 1,
            "incompatible_synthetic_read_refused": True,
            "incompatible_profile_read_refused": True,
        },
        "resource_snapshots": [{"elapsed_seconds": 1.0, "peak_rss_bytes": 100, "mps_allocated_bytes": 100, "mps_driver_bytes": 100, "temp_bytes": 100}],
        "input_ledger": [
            {"operation": "text", "status": "EXECUTED"},
            {"operation": "image", "status": "EXECUTED"},
            {"operation": "video", "status": "EXECUTED"},
        ],
    }
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    receipt_sha = hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()

    load_calls = {"count": 0}

    class _FakeModel:
        def __init__(self, *_a, **_kw):
            load_calls["count"] += 1
        def __getitem__(self, idx):
            return SimpleNamespace(processor=lambda **_kw: {"input_ids": np.zeros((1, 4)), "num_frames": [4]})
        def encode_query(self, items, **_kw):
            return _unit_vec(items)
        def encode(self, items, **_kw):
            return _unit_vec(items)

    fake_torch = SimpleNamespace(
        bfloat16="bf16",
        backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: True)),
    )
    bundle = load_real_eg2_session_bundle(
        model_root=model_root,
        receipt_path=receipt_path,
        expected_receipt_sha256=receipt_sha,
        _sentence_transformer_cls=_FakeModel,
        _torch_module=fake_torch,
        _offline_override_for_test=True,
    )
    assert load_calls["count"] == 1
    assert bundle.model_load_count == 1
    assert bundle.is_test_double is True
    assert bundle.point_runtime.profile.representation_kind == "POINT"
    assert bundle.video_runtime.profile.representation_kind == "VIDEO_WINDOW"
    assert bundle.point_local_runtime().fake is True

    # PA-F03 / IC-05: changing an unpinned artifact (tokenizer_config.json) refuses BEFORE model load
    load_calls["count"] = 0
    (model_root / "tokenizer_config.json").write_bytes(b"tampered-tokenizer-config")
    with pytest.raises(RuntimeError, match="REAL_EG2_PRELOAD_ADMISSION_REFUSED"):
        load_real_eg2_session_bundle(
            model_root=model_root,
            receipt_path=receipt_path,
            expected_receipt_sha256=receipt_sha,
            _sentence_transformer_cls=_FakeModel,
            _torch_module=fake_torch,
            _offline_override_for_test=True,
        )
    assert load_calls["count"] == 0
