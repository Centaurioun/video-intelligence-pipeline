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
from vip_fvs.local_semantic import (
    fake_runtime, index_local_semantic, retrieve_local_semantic,
    search_local_semantic,
)
from types import SimpleNamespace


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


def _stub_image_embedder(paths):
    values = list(paths)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


def _stub_text_embedder(texts):
    values = list(texts)
    assert values
    return np.ones((len(values), EMBEDDING_DIM), dtype=np.float32)


def test_every_local_semantic_entrypoint_refuses_a_duck_typed_unchecked_runtime(tmp_path):
    """Fail-closed runtime enforcement must hold at ALL three entry points.

    A duck-typed object exposing the same attributes is not a checked runtime.
    Accepting one would let an unvalidated model/space cross the FVS boundary and
    silently mint provenance about a runtime nobody checked, so each entry point
    must refuse it independently rather than relying on a caller's good faith.
    """
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime, LocalSemanticRuntimeError

    duck = SimpleNamespace(
        image_embedder=lambda paths: np.zeros((len(paths), EMBEDDING_DIM), dtype="float32"),
        text_embedder=lambda texts: np.zeros((len(texts), EMBEDDING_DIM), dtype="float32"),
        semantic_space=_real_space(),
        fake=False,
        runtime_identity="duck-runtime",
    )

    with pytest.raises(LocalSemanticRuntimeError, match="CHECKED_RUNTIME_REQUIRED"):
        index_local_semantic(object(), tmp_path / "idx", runtime=duck)
    with pytest.raises(LocalSemanticRuntimeError, match="CHECKED_RUNTIME_REQUIRED"):
        search_local_semantic(tmp_path / "idx", "q", runtime=duck)
    with pytest.raises(LocalSemanticRuntimeError, match="CHECKED_RUNTIME_REQUIRED"):
        retrieve_local_semantic(object(), "q", tmp_path / "idx", runtime=duck)

    # Control: the guard rejects the unchecked shape, not every shape.
    assert isinstance(fake_runtime(), CheckedLocalSemanticRuntime)
    assert not isinstance(duck, CheckedLocalSemanticRuntime)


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
    monkeypatch.setattr(adapter, "index_inputs", lambda *args, **kwargs: None)
    monkeypatch.setattr(adapter, "query_generation", lambda *_args, **_kwargs: {"query": ()})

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
    monkeypatch.setattr(adapter, "index_inputs", lambda *args, **kwargs: None)
    monkeypatch.setattr(adapter, "query_generation", lambda *_args, **_kwargs: {"query": ()})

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

    def index(source, root, spec, image_embedder, *, source_revision_id=None):
        observed["index"] = (Path(source), Path(root), spec, image_embedder)

    def query(root, spec, texts, text_embedder, *, top_k):
        observed["query"] = (Path(root), spec, list(texts), text_embedder, top_k)
        return {texts[0]: ()}

    monkeypatch.setattr(adapter, "index_inputs", index)
    monkeypatch.setattr(adapter, "query_generation", query)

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


def test_explicit_index_then_persisted_search_preserves_identity_and_source_revision(
    monkeypatch, tmp_path
):
    runtime = fake_runtime()
    binding = {"source_path": tmp_path / "source.mp4", "revision_id": "rev-7"}
    expected = build_generation_spec(runtime.semantic_space)
    hit = adapter.SearchHit(
        query="query", rank=0, score=1.0, row_id=2,
        source_path=str(binding["source_path"]), source_sha256="a" * 64,
        pts=123, timebase_num=1, timebase_den=90000,
        timestamp_human="00:00:01.366", thumbnail_path="thumb.jpg",
        thumbnail_status="PRESENT",
    )
    calls = {}

    def index_inputs(source, root, spec, image_embedder, *, source_revision_id):
        calls["index"] = (source, root, spec, source_revision_id)
        return object()

    def query_generation(root, spec, texts, text_embedder, *, top_k):
        calls["query"] = (root, spec, tuple(texts), top_k)
        return {texts[0]: (hit,)}

    monkeypatch.setattr(adapter, "index_inputs", index_inputs)
    monkeypatch.setattr(adapter, "query_generation", query_generation)

    indexed = index_local_semantic(
        binding, tmp_path / "index", runtime=runtime,
        invocation_ref="run-7/attempt-1",
    )
    searched = search_local_semantic(
        tmp_path / "index", "query", runtime=runtime,
        invocation_ref="run-7/attempt-2", top_k=3,
    )

    assert calls["index"][2] == expected
    assert calls["index"][3] == "rev-7"
    assert indexed.generation_id == expected.generation_id
    assert indexed.space_id == expected.space_id
    assert indexed.invocation_ref == "run-7/attempt-1"
    assert indexed.source_revision_id == "rev-7"
    assert indexed.fake is True
    assert searched.generation_id == expected.generation_id
    assert searched.space_id == expected.space_id
    assert searched.invocation_ref == "run-7/attempt-2"
    assert searched.fake is True
    assert searched.hits == (hit,)
    assert (searched.hits[0].pts, searched.hits[0].timebase_num,
            searched.hits[0].timebase_den, searched.hits[0].source_sha256,
            searched.hits[0].source_path) == (
                123, 1, 90000, "a" * 64, str(binding["source_path"])
            )


def test_combined_retrieval_is_index_then_search_compatibility_composition(
    monkeypatch, tmp_path
):
    runtime = fake_runtime()
    events = []

    def index(source_binding, index_root, *, runtime, invocation_ref):
        events.append(("index", invocation_ref))
        return SimpleNamespace(generation_id="g", space_id="s", source_revision_id="rev")

    def search(index_root, query, *, runtime, invocation_ref, top_k):
        events.append(("search", invocation_ref))
        return SimpleNamespace(generation_id="g", space_id="s", hits=(),
                               invocation_ref=invocation_ref, fake=True,
                               source_revision_ids=("rev",))

    monkeypatch.setattr("vip_fvs.local_semantic.index_local_semantic", index)
    monkeypatch.setattr("vip_fvs.local_semantic.search_local_semantic", search)
    result = retrieve_local_semantic(
        {"source_path": tmp_path / "source.mp4", "revision_id": "rev"},
        "q", tmp_path / "index", runtime=runtime, invocation_ref="run/attempt",
    )
    assert events == [("index", "run/attempt"), ("search", "run/attempt")]
    assert result.generation_id == "g"
    assert result.space_id == "s"
    assert result.invocation_ref == "run/attempt"
    assert result.fake is True
    assert result.source_revision_ids == ("rev",)


def test_source_revision_can_be_read_from_nested_revision_ref(monkeypatch, tmp_path):
    seen = {}

    def index_inputs(source, root, spec, image_embedder, *, source_revision_id):
        seen["revision"] = source_revision_id
        return object()

    monkeypatch.setattr(adapter, "index_inputs", index_inputs)
    result = index_local_semantic(
        {"source_path": tmp_path / "source.mp4",
         "revision_ref": {"revision_id": "rev-nested"}},
        tmp_path / "index", runtime=fake_runtime(),
    )
    assert seen["revision"] == "rev-nested"
    assert result.source_revision_id == "rev-nested"


def test_one_source_index_rejects_directory_bindings(tmp_path):
    source_dir = tmp_path / "sources"
    source_dir.mkdir()
    with pytest.raises(ValueError, match="SOURCE_BINDING_MUST_BE_FILE"):
        index_local_semantic(
            {"source_path": source_dir}, tmp_path / "index", runtime=fake_runtime()
        )
