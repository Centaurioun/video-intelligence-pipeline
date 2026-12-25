"""RED-first tests for the explicit local semantic retrieval seam.

These tests deliberately use tiny injected stubs.  They prove wiring and
provenance without loading model weights or making any provider/network call.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.embedding import build_fake_profile_runtime
from persistent_local_index.model_profile import (
    ModelProfile,
    PROFILE_PROCESSOR_ASSETS,
)
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    TEXT_PREPROCESSING_CONTRACT,
    SemanticSpace,
    build_generation_spec,
)
from vip_fvs import local_semantic
from vip_fvs import retrieval_adapter as adapter
from vip_fvs import semantic_index
from vip_fvs.local_semantic import (
    CheckedLocalSemanticRuntime,
    LocalSemanticResult,
    LocalSemanticRuntimeError,
    checked_runtime,
    fake_runtime,
    retrieve_local_semantic,
)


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
    """Supplied callables and space stay active while fake_embedder=True preserves fake provenance."""
    observed = {}

    def index(_self, _source, _root, spec, image_embedder):
        observed["index"] = (spec, image_embedder)

    def query(_self, _root, spec, texts, text_embedder, *, top_k):
        observed["query"] = (spec, text_embedder, top_k)
        return {texts[0]: ()}

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", index)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", query)

    space = _real_space()
    result = adapter.retrieve(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        image_embedder=_stub_image_embedder,
        text_embedder=_stub_text_embedder,
        semantic_space=space,
        fake_embedder=True,
    )

    assert observed["index"][1] is _stub_image_embedder
    assert observed["query"][1] is _stub_text_embedder
    assert observed["index"][0].space == space
    assert result.fake_embedder_used is True
    assert result.space_id == build_generation_spec(space).space_id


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


def _closed_siglip2_profile() -> ModelProfile:
    import hashlib
    import json

    assets = tuple((name, "4" * 64) for name in PROFILE_PROCESSOR_ASSETS["vip-v2-siglip2-base-224"])
    asset_identity = {
        "identity_mapping": "vip-processor-assets-v1",
        "assets": [{"name": name, "sha256": digest} for name, digest in sorted(assets)],
    }
    processor_digest = hashlib.sha256(
        json.dumps(asset_identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="a" * 40,
        weights_sha256="1" * 64,
        processor_asset_digests=assets,
        processor_digest=processor_digest,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="vip-v2-siglip2-base-224:text-synthetic:v1",
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )


def test_retrieve_local_semantic_fake_runtime_reports_fake_provenance(monkeypatch, tmp_path):
    observed = {}

    def index(_self, _source, _root, spec, image_embedder):
        observed["image_embedder"] = image_embedder
        observed["spec"] = spec

    def query(_self, _root, spec, texts, text_embedder, *, top_k):
        observed["text_embedder"] = text_embedder
        return {texts[0]: ()}

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", index)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", query)

    runtime = fake_runtime()
    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
    )

    assert result.fake is True
    assert result.fake_embedder_used is True
    assert result.retrieval.fake_embedder_used is True
    assert observed["image_embedder"] is runtime.image_embedder
    assert observed["text_embedder"] is runtime.text_embedder
    assert result.space_id == build_generation_spec(runtime.semantic_space).space_id


def test_retrieve_local_semantic_build_fake_profile_runtime_reports_fake_provenance(monkeypatch, tmp_path):
    observed = {}

    def index(_self, _source, _root, spec, image_embedder):
        observed["image_embedder"] = image_embedder
        observed["spec"] = spec

    def query(_self, _root, spec, texts, text_embedder, *, top_k):
        observed["text_embedder"] = text_embedder
        return {texts[0]: ()}

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", index)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", query)

    runtime = build_fake_profile_runtime(_closed_siglip2_profile())
    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
    )

    assert runtime.fake is True
    assert result.fake is True
    assert result.fake_embedder_used is True
    assert observed["image_embedder"] is runtime.image_embedder
    assert observed["text_embedder"] is runtime.text_embedder
    assert result.space_id == build_generation_spec(runtime.semantic_space).space_id


def test_retrieve_local_semantic_real_runtime_reports_non_fake_provenance(monkeypatch, tmp_path):
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    runtime = checked_runtime(
        image_embedder=_stub_image_embedder,
        text_embedder=_stub_text_embedder,
        semantic_space=_real_space(),
        fake=False,
        runtime_identity="local-real-test/v1",
    )
    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
    )

    assert result.fake is False
    assert result.fake_embedder_used is False


@pytest.mark.parametrize("runtime_fake,returned_fake", [(True, False), (False, True)])
def test_retrieve_local_semantic_rejects_provenance_mismatch(
    monkeypatch, tmp_path, runtime_fake, returned_fake
):
    space = adapter.fake_semantic_space() if runtime_fake else _real_space()
    spec = build_generation_spec(space)
    runtime = checked_runtime(
        image_embedder=_stub_image_embedder,
        text_embedder=_stub_text_embedder,
        semantic_space=space,
        fake=runtime_fake,
        runtime_identity="mismatch-test",
    )

    def mismatched_retrieve(*_args, **_kwargs):
        return adapter.RetrievalResult(
            generation_id=spec.generation_id,
            space_id=spec.space_id,
            hits=(),
            invocation_ref="fvs:local-semantic",
            fake_embedder_used=returned_fake,
        )

    monkeypatch.setattr(local_semantic, "retrieve", mismatched_retrieve)

    with pytest.raises(LocalSemanticRuntimeError, match="FAKE_EMBEDDER_PROVENANCE_MISMATCH"):
        retrieve_local_semantic(
            {"source_path": tmp_path / "source.mp4"},
            "query",
            tmp_path / "index",
            runtime=runtime,
        )


@pytest.mark.parametrize("retrieval_fake,result_fake", [(False, True), (True, False)])
def test_local_semantic_result_rejects_provenance_mismatch(retrieval_fake, result_fake):
    retrieval = adapter.RetrievalResult(
        generation_id="gen-1",
        space_id="space-1",
        hits=(),
        invocation_ref="fvs:local-semantic",
        fake_embedder_used=retrieval_fake,
    )
    with pytest.raises(LocalSemanticRuntimeError, match="FAKE_EMBEDDER_PROVENANCE_MISMATCH"):
        LocalSemanticResult(retrieval=retrieval, runtime_identity="test", fake=result_fake)
