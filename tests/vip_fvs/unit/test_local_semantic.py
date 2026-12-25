"""RED-first tests for the explicit local semantic retrieval seam.

These tests deliberately use tiny injected stubs.  They prove wiring and
provenance without loading model weights or making any provider/network call.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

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


def test_explicit_configuration_preserves_space_and_declared_provenance(monkeypatch, tmp_path):
    """The flag records provenance without replacing the supplied space."""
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


def _sample_retrieval_result(fake_embedder_used: bool) -> adapter.RetrievalResult:
    return adapter.RetrievalResult(
        generation_id="gen-1",
        space_id="space-1",
        hits=(),
        invocation_ref="run-9/attempt-2",
        fake_embedder_used=fake_embedder_used,
    )


@pytest.mark.parametrize("fake", [False, True])
def test_local_semantic_result_accepts_matching_strict_booleans(fake):
    retrieval = _sample_retrieval_result(fake)
    result = LocalSemanticResult(
        retrieval=retrieval,
        runtime_identity="runtime-id/v1",
        fake=fake,
    )
    assert result.fake is fake
    assert result.fake_embedder_used is fake
    assert result.retrieval is retrieval
    assert result.generation_id == "gen-1"
    assert result.space_id == "space-1"
    assert result.invocation_ref == "run-9/attempt-2"
    assert result.runtime_identity == "runtime-id/v1"


@pytest.mark.parametrize("retrieval_fake,result_fake", [(False, True), (True, False)])
def test_local_semantic_result_rejects_provenance_mismatch(retrieval_fake, result_fake):
    retrieval = _sample_retrieval_result(retrieval_fake)
    with pytest.raises(LocalSemanticRuntimeError, match="FAKE_EMBEDDER_PROVENANCE_MISMATCH"):
        LocalSemanticResult(retrieval=retrieval, runtime_identity="test", fake=result_fake)


@pytest.mark.parametrize(
    ("retrieval_fake", "bad_fake"),
    [
        pytest.param(True, 1, id="int_1_matches_true_by_eq"),
        pytest.param(False, 0, id="int_0_matches_false_by_eq"),
        pytest.param(True, "true", id="str_true"),
        pytest.param(False, None, id="none"),
        pytest.param(True, np.bool_(True), id="np_bool_true"),
        pytest.param(False, np.bool_(False), id="np_bool_false"),
    ],
)
def test_local_semantic_result_rejects_non_boolean_fake(retrieval_fake, bad_fake):
    retrieval = _sample_retrieval_result(retrieval_fake)
    with pytest.raises(LocalSemanticRuntimeError, match="INVALID_FAKE_MODE"):
        LocalSemanticResult(retrieval=retrieval, runtime_identity="test", fake=bad_fake)


@pytest.mark.parametrize(
    ("stub_retrieval", "result_fake"),
    [
        pytest.param(SimpleNamespace(fake_embedder_used=1), True, id="int_1_matches_true_by_eq"),
        pytest.param(SimpleNamespace(fake_embedder_used=0), False, id="int_0_matches_false_by_eq"),
        pytest.param(SimpleNamespace(fake_embedder_used="true"), True, id="str_true"),
        pytest.param(SimpleNamespace(fake_embedder_used=None), False, id="none"),
        pytest.param(SimpleNamespace(fake_embedder_used=np.bool_(True)), True, id="np_bool_true"),
        pytest.param(SimpleNamespace(), False, id="missing_attr"),
    ],
)
def test_local_semantic_result_rejects_non_boolean_retrieval_provenance(stub_retrieval, result_fake):
    with pytest.raises(LocalSemanticRuntimeError, match="INVALID_FAKE_MODE"):
        LocalSemanticResult(retrieval=stub_retrieval, runtime_identity="test", fake=result_fake)


@pytest.mark.parametrize("runtime_fake", [True, False], ids=["fake_runtime", "real_runtime"])
def test_retrieve_local_semantic_accepts_matching_provenance_and_preserves_contract(
    monkeypatch, tmp_path, runtime_fake
):
    observed = {}

    def index(_self, _source, _root, spec, image_embedder):
        observed["image_embedder"] = image_embedder
        observed["spec"] = spec

    def query(_self, _root, spec, texts, text_embedder, *, top_k):
        observed["text_embedder"] = text_embedder
        observed["query_spec"] = spec
        observed["top_k"] = top_k
        return {texts[0]: ()}

    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "index_source", index)
    monkeypatch.setattr(adapter.PersistentLocalSemanticIndexEngine, "query", query)

    runtime = (
        fake_runtime()
        if runtime_fake
        else checked_runtime(
            image_embedder=_stub_image_embedder,
            text_embedder=_stub_text_embedder,
            semantic_space=_real_space(),
            fake=False,
            runtime_identity="local-real-test/v1",
        )
    )
    expected = build_generation_spec(runtime.semantic_space)
    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4"},
        "query",
        tmp_path / "index",
        runtime=runtime,
        invocation_ref="run-77/attempt-3",
    )

    assert result.fake is runtime_fake
    assert result.fake_embedder_used is runtime_fake
    assert result.retrieval.fake_embedder_used is runtime_fake
    assert result.space_id == expected.space_id
    assert result.generation_id == expected.generation_id
    assert result.invocation_ref == "run-77/attempt-3"
    assert result.runtime_identity == runtime.runtime_identity
    assert observed["image_embedder"] is runtime.image_embedder
    assert observed["text_embedder"] is runtime.text_embedder
    assert observed["spec"].space is runtime.semantic_space


@pytest.mark.parametrize(
    ("runtime_fake", "returned_value", "expected_error"),
    [
        pytest.param(True, False, "FAKE_EMBEDDER_PROVENANCE_MISMATCH", id="fake_runtime_real_result"),
        pytest.param(False, True, "FAKE_EMBEDDER_PROVENANCE_MISMATCH", id="real_runtime_fake_result"),
        pytest.param(True, 1, "INVALID_FAKE_MODE", id="fake_runtime_int_1_result"),
        pytest.param(False, 0, "INVALID_FAKE_MODE", id="real_runtime_int_0_result"),
        pytest.param(True, "true", "INVALID_FAKE_MODE", id="fake_runtime_str_result"),
        pytest.param(False, None, "INVALID_FAKE_MODE", id="real_runtime_none_result"),
        pytest.param(True, np.bool_(True), "INVALID_FAKE_MODE", id="fake_runtime_np_bool_result"),
    ],
)
def test_retrieve_local_semantic_rejects_mismatched_or_malformed_result(
    monkeypatch, tmp_path, runtime_fake, returned_value, expected_error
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

    def mocked_retrieve(*_args, **_kwargs):
        if isinstance(returned_value, bool):
            return adapter.RetrievalResult(
                generation_id=spec.generation_id,
                space_id=spec.space_id,
                hits=(),
                invocation_ref="fvs:local-semantic",
                fake_embedder_used=returned_value,
            )
        return SimpleNamespace(
            generation_id=spec.generation_id,
            space_id=spec.space_id,
            hits=(),
            invocation_ref="fvs:local-semantic",
            fake_embedder_used=returned_value,
        )

    monkeypatch.setattr(local_semantic, "retrieve", mocked_retrieve)

    with pytest.raises(LocalSemanticRuntimeError, match=expected_error):
        retrieve_local_semantic(
            {"source_path": tmp_path / "source.mp4"},
            "query",
            tmp_path / "index",
            runtime=runtime,
        )
