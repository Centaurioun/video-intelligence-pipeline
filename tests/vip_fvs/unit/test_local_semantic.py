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
from vip_fvs import local_semantic
from vip_fvs import retrieval_adapter as adapter
from vip_fvs import semantic_index
from vip_fvs.local_semantic import (
    CheckedLocalSemanticRuntime,
    LocalSemanticRuntimeError,
    build_local_semantic_runtime,
    checked_runtime,
    fake_runtime,
    retrieve_local_semantic,
)
from vip_fvs.retrieval_adapter import (
    EmbedderProvenance,
    RetrievalResult,
    fake_image_embedder,
    fake_semantic_space,
    fake_text_embedder,
    tag_embedder,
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


def _raw_stub_image_embedder(paths):
    values = list(paths)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


def _raw_stub_text_embedder(texts):
    values = list(texts)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


_stub_image_embedder = tag_embedder(
    _raw_stub_image_embedder, EmbedderProvenance.REAL_LOCAL_MODEL
)
_stub_text_embedder = tag_embedder(
    _raw_stub_text_embedder, EmbedderProvenance.REAL_LOCAL_MODEL
)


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

    def _image(paths):
        calls["image"] += 1
        return _raw_stub_image_embedder(paths)

    def _text(texts):
        calls["text"] += 1
        return _raw_stub_text_embedder(texts)

    image = tag_embedder(_image, EmbedderProvenance.REAL_LOCAL_MODEL)
    text = tag_embedder(_text, EmbedderProvenance.REAL_LOCAL_MODEL)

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


def test_explicit_configuration_preserves_space_and_declared_provenance(monkeypatch, tmp_path):
    """Typed provenance records synthetic execution without replacing the supplied space."""
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    result = adapter.retrieve(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        image_embedder=tag_embedder(_raw_stub_image_embedder, EmbedderProvenance.SYNTHETIC_FAKE),
        text_embedder=tag_embedder(_raw_stub_text_embedder, EmbedderProvenance.SYNTHETIC_FAKE),
        semantic_space=_real_space(),
        fake_embedder=True,
    )

    assert result.fake_embedder_used is True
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


def test_fake_runtime_reports_fake_embedder_used_true_through_retrieve_local_semantic(
    monkeypatch, tmp_path
):
    """fake_runtime() must preserve SYNTHETIC_FAKE provenance end to end."""
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    runtime = fake_runtime()
    assert runtime.provenance is EmbedderProvenance.SYNTHETIC_FAKE
    assert runtime.fake is True
    with pytest.raises(AttributeError):
        runtime.fake = False  # type: ignore[misc]

    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
    )

    assert result.fake is True
    assert result.fake_embedder_used is True


def test_build_fake_profile_runtime_reports_fake_embedder_used_true(
    monkeypatch, tmp_path
):
    """build_fake_profile_runtime() must preserve SYNTHETIC_FAKE provenance."""
    import hashlib
    import json
    from persistent_local_index.embedding import build_fake_profile_runtime
    from persistent_local_index.model_profile import ModelProfile

    assets = (("tokenizer.json", "4" * 64),)
    processor_payload = json.dumps(
        {
            "identity_mapping": "vip-processor-assets-v1",
            "assets": [{"name": name, "sha256": digest} for name, digest in sorted(assets)],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="a" * 40,
        weights_sha256="1" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(processor_payload).hexdigest(),
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="vip-v2-siglip2-base-224:text-synthetic:v1",
        image_size=224,
        patch_size=16,
        embedding_dim=EMBEDDING_DIM,
        output_dtype=EMBEDDING_DTYPE,
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )
    runtime = build_fake_profile_runtime(profile)
    assert runtime.provenance is EmbedderProvenance.SYNTHETIC_FAKE
    assert runtime.fake is True

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", lambda *_args: None)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", lambda *_args, **_kwargs: {"query": ()})

    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
    )

    assert result.fake is True
    assert result.fake_embedder_used is True


def test_checked_runtime_rejects_untagged_mixed_and_mismatched_provenance():
    space = _real_space()

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_REQUIRED"):
        CheckedLocalSemanticRuntime(_raw_stub_image_embedder, _stub_text_embedder, space)

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_REQUIRED"):
        checked_runtime(
            image_embedder=_stub_image_embedder,
            text_embedder=_raw_stub_text_embedder,
            semantic_space=space,
        )

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_MISMATCH"):
        CheckedLocalSemanticRuntime(
            fake_image_embedder,
            _stub_text_embedder,
            space,
            provenance=EmbedderProvenance.REAL_LOCAL_MODEL,
        )

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_MISMATCH"):
        CheckedLocalSemanticRuntime(
            fake_image_embedder,
            fake_text_embedder,
            space,
            provenance=EmbedderProvenance.REAL_LOCAL_MODEL,
        )

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_MISMATCH"):
        CheckedLocalSemanticRuntime(
            _stub_image_embedder,
            _stub_text_embedder,
            space,
            provenance=EmbedderProvenance.SYNTHETIC_FAKE,
        )

    with pytest.raises(LocalSemanticRuntimeError, match="INVALID_EMBEDDER_PROVENANCE"):
        CheckedLocalSemanticRuntime(
            _stub_image_embedder,
            _stub_text_embedder,
            space,
            provenance="REAL_LOCAL_MODEL",  # type: ignore[arg-type]
        )


def test_build_local_semantic_runtime_rejects_non_real_and_untagged():
    space = _real_space()

    with pytest.raises(LocalSemanticRuntimeError, match="REAL_RUNTIME_MUST_NOT_BE_FAKE"):
        build_local_semantic_runtime({"runtime_factory": fake_runtime})

    with pytest.raises(LocalSemanticRuntimeError, match="REAL_RUNTIME_MUST_NOT_BE_FAKE"):
        build_local_semantic_runtime(
            {
                "image_embedder": fake_image_embedder,
                "text_embedder": fake_text_embedder,
                "semantic_space": fake_semantic_space(),
                "provenance": EmbedderProvenance.SYNTHETIC_FAKE,
            }
        )

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_MISMATCH"):
        build_local_semantic_runtime(
            {
                "image_embedder": fake_image_embedder,
                "text_embedder": fake_text_embedder,
                "semantic_space": space,
            }
        )

    with pytest.raises(LocalSemanticRuntimeError, match="EMBEDDER_PROVENANCE_REQUIRED"):
        build_local_semantic_runtime(
            {
                "image_embedder": _raw_stub_image_embedder,
                "text_embedder": _raw_stub_text_embedder,
                "semantic_space": space,
            }
        )


def test_retrieve_local_semantic_fails_closed_on_result_provenance_mismatch(
    monkeypatch, tmp_path
):
    runtime = fake_runtime()
    monkeypatch.setattr(
        local_semantic,
        "retrieve",
        lambda *_args, **_kwargs: RetrievalResult(
            generation_id="gen-1",
            space_id="space-1",
            hits=(),
            invocation_ref="inv-1",
            fake_embedder_used=False,
        ),
    )

    with pytest.raises(LocalSemanticRuntimeError, match="RETRIEVAL_PROVENANCE_MISMATCH"):
        retrieve_local_semantic(
            {"source_path": tmp_path / "source.mp4"},
            "query",
            tmp_path / "index",
            runtime=runtime,
        )
