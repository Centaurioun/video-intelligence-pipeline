import pytest

from vip_fvs import local_semantic
from vip_fvs import retrieval_adapter as adapter
from vip_fvs.coordinator import SyntheticVerticalSliceServices
from tests.vip_fvs.fixtures.materialize import materialize_fixture


def test_checked_fake_runtime_keeps_provenance_with_explicit_seams(monkeypatch, tmp_path):
    monkeypatch.setattr(adapter, "index_inputs", lambda *_: None)
    monkeypatch.setattr(
        adapter, "query_generation",
        lambda _root, _spec, texts, *_args, **_kwargs: {text: () for text in texts},
    )
    result = local_semantic.retrieve_local_semantic(
        {"source_path": tmp_path / "synthetic.mp4"}, "query", tmp_path / "index",
        runtime=local_semantic.fake_runtime(),
    )
    assert result.fake is True
    assert result.retrieval.fake_embedder_used is True
    assert result.fake_embedder_used is True


def test_explicit_fake_seams_preserve_declared_provenance(monkeypatch, tmp_path):
    monkeypatch.setattr(adapter, "index_inputs", lambda *_: None)
    monkeypatch.setattr(adapter, "query_generation", lambda _root, _spec, texts, *_a, **_kw: {t: () for t in texts})
    result = adapter.retrieve(
        {"source_path": tmp_path / "synthetic.mp4"}, "query", tmp_path / "index",
        image_embedder=adapter.fake_image_embedder, text_embedder=adapter.fake_text_embedder,
        semantic_space=adapter.fake_semantic_space(), fake_embedder=True,
    )
    assert result.fake_embedder_used is True


def test_query_only_discovery_does_not_use_indexing_adapter(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from persistent_local_index.model_space import build_generation_spec
    from vip_fvs.cli import _query_local_product

    def forbidden(*_args, **_kwargs):
        pytest.fail("query-only path invoked the indexing adapter")

    monkeypatch.setattr(adapter, "retrieve", forbidden)
    runtime = local_semantic.fake_runtime()
    calls = []
    class Engine:
        def build_generation_spec(self, space):
            return build_generation_spec(space)
        def query(self, root, spec, texts, embedder, *, top_k):
            calls.append((root, spec.space, texts, embedder, top_k))
            return {text: () for text in texts}
    result = _query_local_product(
        SimpleNamespace(index_root=tmp_path / "index", top_k=3),
        runtime, SimpleNamespace(text="query"), Engine(),
    )
    assert result["operation"] == "query-local"
    assert calls == [(tmp_path / "index", runtime.semantic_space, ["query"], runtime.text_embedder, 3)]


def test_coordinator_passes_checked_fake_runtime_provenance(monkeypatch, tmp_path):
    source = materialize_fixture("cfr_4s_shape", tmp_path)
    runtime = local_semantic.fake_runtime()
    observed = {}

    class RetrievalReached(Exception):
        pass

    def capture_retrieve(_binding, _query, _root, **kwargs):
        observed.update(kwargs)
        raise RetrievalReached

    monkeypatch.setattr(adapter, "retrieve", capture_retrieve)
    with pytest.raises(RetrievalReached):
        SyntheticVerticalSliceServices().run(
            source, "query", tmp_path / "index", fake_embedder=True,
            scenario="cfr_4s_shape", run_dir=tmp_path / "run",
            local_semantic_runtime=runtime,
        )
    assert observed["fake_embedder"] is runtime.fake
    assert observed["image_embedder"] is runtime.image_embedder
    assert observed["text_embedder"] is runtime.text_embedder
    assert observed["semantic_space"] is runtime.semantic_space


@pytest.mark.parametrize("contradiction", ["space", "image", "text"])
def test_explicit_fake_seams_cannot_claim_authentic_provenance(monkeypatch, tmp_path, contradiction):
    from dataclasses import replace

    def forbidden(*_args, **_kwargs):
        pytest.fail("contradictory provenance reached the index")

    monkeypatch.setattr(adapter, "index_inputs", forbidden)
    real_image = adapter.tag_embedder(lambda _paths: None, adapter.EmbedderProvenance.REAL_LOCAL_MODEL)
    real_text = adapter.tag_embedder(lambda _texts: None, adapter.EmbedderProvenance.REAL_LOCAL_MODEL)
    image = adapter.fake_image_embedder if contradiction == "image" else real_image
    text = adapter.fake_text_embedder if contradiction == "text" else real_text
    space = adapter.fake_semantic_space()
    if contradiction != "space":
        space = replace(space, model_identity="test-only-injected-space")
    with pytest.raises(ValueError, match="EMBEDDER_PROVENANCE_MISMATCH"):
        adapter.retrieve(
            {"source_path": tmp_path / "synthetic.mp4"}, "query", tmp_path / "index",
            image_embedder=image, text_embedder=text, semantic_space=space,
            fake_embedder=False,
        )
