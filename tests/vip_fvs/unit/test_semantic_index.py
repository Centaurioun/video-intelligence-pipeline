import ast
from pathlib import Path

import pytest

from vip_fvs import semantic_index
from persistent_local_index.model_space import SemanticSpace


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="test", frozen_revision="r1", weights_sha256="a" * 64,
        processor_digest="b" * 64, image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )


def test_protocol_and_adapter_delegate_without_loading_models(monkeypatch):
    spec = object()
    summary = object()
    result = {"q": ()}
    calls = []

    def build(space):
        calls.append(("build", space))
        return spec

    def index(path, root, got_spec, embedder):
        calls.append(("index", path, root, got_spec, embedder))
        return summary

    def query(root, got_spec, texts, embedder, *, top_k):
        calls.append(("query", root, got_spec, texts, embedder, top_k))
        return result

    monkeypatch.setattr(semantic_index.model_space, "build_generation_spec", build)
    monkeypatch.setattr(semantic_index.indexer, "index_inputs", index)
    monkeypatch.setattr(semantic_index.search, "query_generation", query)
    engine = semantic_index.PersistentLocalSemanticIndexEngine()
    image_embedder = object()
    text_embedder = object()

    assert engine.build_generation_spec(_space()) is spec
    assert engine.index_source("input", "root", spec, image_embedder) is summary
    assert engine.query("root", spec, ["q"], text_embedder, top_k=3) is result
    assert [call[0] for call in calls] == ["build", "index", "query"]
    assert calls[1][1:] == ("input", "root", spec, image_embedder)
    assert calls[2][1:] == ("root", spec, ["q"], text_embedder, 3)
    assert semantic_index.SemanticSpace is SemanticSpace


def test_protocol_declares_stable_operations():
    assert hasattr(semantic_index.SemanticIndexEngine, "build_generation_spec")
    assert hasattr(semantic_index.SemanticIndexEngine, "index_source")
    assert hasattr(semantic_index.SemanticIndexEngine, "query")
    assert isinstance(semantic_index.PersistentLocalSemanticIndexEngine(), semantic_index.SemanticIndexEngine)


@pytest.mark.parametrize("module", ["retrieval_adapter.py", "local_semantic.py"])
def test_product_callers_do_not_import_engine_modules_directly(module):
    source = Path(__file__).parents[3] / "src" / "vip_fvs" / module
    tree = ast.parse(source.read_text(encoding="utf-8"))
    forbidden = {"persistent_local_index.indexer", "persistent_local_index.search", "persistent_local_index.model_space"}
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in forbidden:
            imports.append(node.module)
        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names if alias.name in forbidden)
    assert imports == []


def test_engine_and_retrieval_adapter_forward_expected_source_sha256(monkeypatch):
    from vip_fvs import retrieval_adapter

    spec = object()
    summary = object()
    digest = "a" * 64
    seen = []

    def fake_index_inputs(path, root, got_spec, embedder, *, expected_source_sha256=None):
        seen.append(expected_source_sha256)
        return summary

    monkeypatch.setattr(semantic_index.indexer, "index_inputs", fake_index_inputs)
    wrappers = (
        semantic_index.PersistentLocalSemanticIndexEngine().index_source,
        retrieval_adapter.index_inputs,
        retrieval_adapter._DefaultFvsSemanticIndexEngine().index_source,
    )
    for wrapper in wrappers:
        assert wrapper(
            Path("clip.mp4"), Path("root"), spec, object(),
            expected_source_sha256=digest,
        ) is summary
    assert seen == [digest, digest, digest]


@pytest.mark.parametrize("bad_digest", ["", "short", "A" * 64, "g" * 64, 123])
def test_index_inputs_rejects_invalid_expected_source_sha256(tmp_path: Path, bad_digest):
    from persistent_local_index import indexer, model_space

    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"synthetic-bytes")
    spec = model_space.build_generation_spec(_space())
    with pytest.raises(ValueError, match="EXPECTED_SOURCE_SHA256_INVALID"):
        indexer.index_inputs(
            clip, tmp_path / "index", spec, lambda _paths: None,
            expected_source_sha256=bad_digest,
        )
    assert not (tmp_path / "index").exists()


def test_index_inputs_rejects_directory_when_expected_source_sha256_pinned(tmp_path: Path):
    from persistent_local_index import indexer, model_space

    media_dir = tmp_path / "media"
    media_dir.mkdir()
    (media_dir / "a.mp4").write_bytes(b"clip-a")
    spec = model_space.build_generation_spec(_space())
    with pytest.raises(ValueError, match="EXPECTED_SOURCE_SHA256_REQUIRES_SINGLE_FILE"):
        indexer.index_inputs(
            media_dir, tmp_path / "index", spec, lambda _paths: None,
            expected_source_sha256="b" * 64,
        )
    assert not (tmp_path / "index").exists()


def test_unchanged_inputs_skips_fast_path_on_digest_mismatch_symlink_or_hardlink(
    tmp_path: Path, monkeypatch
):
    import hashlib
    import os
    import numpy as np
    from persistent_local_index import indexer, media, model_space

    source = tmp_path / "clip.mp4"
    payload = b"unchanged-synthetic-bytes"
    source.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    index_root = tmp_path / "index"
    spec = model_space.build_generation_spec(_space())

    monkeypatch.setattr(
        indexer, "probe_stream",
        lambda _p: media.StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0),
    )

    def _sample(_p, _interval, staging_dir):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(b"frame")
        return [media.SampledFrame(0, 0.0, 1, 1000, "00:00:00.000", frame)]

    monkeypatch.setattr(indexer, "sample_one_pass", _sample)
    monkeypatch.setattr(
        indexer, "make_thumbnail",
        lambda src, dst: (Path(dst).parent.mkdir(parents=True, exist_ok=True), Path(dst).write_bytes(Path(src).read_bytes())),
    )

    def _embed(paths):
        vec = np.zeros(768, dtype=np.float32)
        vec[0] = 1.0
        return np.stack([vec for _ in paths])

    first = indexer.index_inputs(source, index_root, spec, _embed, expected_source_sha256=digest)
    assert first.indexed == 1

    # Matching digest hits fast path.
    fast_hit = indexer._unchanged_inputs(source, index_root, spec, None, expected_source_sha256=digest)
    assert fast_hit is not None and fast_hit[0].disposition == "SKIPPED_UNCHANGED"

    # Mismatched expected_source_sha256 skips fast path.
    other_digest = ("0" if digest[0] != "0" else "1") + digest[1:]
    assert indexer._unchanged_inputs(source, index_root, spec, None, expected_source_sha256=other_digest) is None

    # Hardlink skips fast path.
    hardlink = tmp_path / "clip_hardlink.mp4"
    os.link(source, hardlink)
    try:
        assert indexer._unchanged_inputs(source, index_root, spec, None, expected_source_sha256=digest) is None
    finally:
        hardlink.unlink()

    # Symlink skips fast path.
    target = tmp_path / "target.mp4"
    target.write_bytes(payload)
    source.unlink()
    source.symlink_to(target)
    assert indexer._unchanged_inputs(source, index_root, spec, None, expected_source_sha256=digest) is None
