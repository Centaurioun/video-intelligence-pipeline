"""Product orchestration contract for the separate local index/query operations.

The fake engine is deliberately injected: these checks exercise coordinator
composition and provenance without media decoding, model execution, or I/O from
the persistent index implementation.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Sequence

import numpy as np
from vip_fvs.semantic_index import GenerationSpec, IndexSummary, SearchHit, SemanticSpace


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model", frozen_revision="fixture-r1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=2,
        dtype="float32", normalization="l2",
    )


class CountingEngine:
    """Small deterministic engine that records which product operation ran."""

    def __init__(self) -> None:
        from persistent_local_index.model_space import build_generation_spec

        self.spec = build_generation_spec(_space())
        self.index_calls: list[tuple[Path, Path, object, object]] = []
        self.query_calls: list[tuple[Path, object, tuple[str, ...], object, int]] = []
        self.hit = SearchHit(
            query="harbor", rank=1, score=0.875, row_id=7,
            source_path="fixture://source-a", source_sha256="a" * 64,
            pts=9000, timebase_num=1, timebase_den=90000,
            timestamp_human="00:00:00.100", thumbnail_path=None,
            thumbnail_status="MISSING",
        )

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        assert space == _space()
        return self.spec

    def index_source(self, input_path: Path, index_root: Path, spec: GenerationSpec, image_embedder):
        self.index_calls.append((Path(input_path), Path(index_root), spec, image_embedder))
        return IndexSummary(self.spec.generation_id, indexed=1, skipped=0, reused=0, failed=0, results=())

    def query(self, index_root: Path, spec: GenerationSpec, texts: Sequence[str], text_embedder,
              *, top_k: int):
        self.query_calls.append((Path(index_root), spec, tuple(texts), text_embedder, top_k))
        return {text: (dataclasses.replace(self.hit, query=text),) for text in texts}


def _runtime():
    from vip_fvs.local_semantic import checked_runtime

    def image_embedder(paths: Sequence[Path]) -> np.ndarray:
        return np.ones((len(paths), 2), dtype=np.float32)

    def text_embedder(texts: Sequence[str]) -> np.ndarray:
        return np.ones((len(texts), 2), dtype=np.float32)

    return checked_runtime(image_embedder=image_embedder, text_embedder=text_embedder,
                           semantic_space=_space(), runtime_identity="fixture-runtime")


def test_index_and_query_are_separate_and_queries_reuse_generation(tmp_path: Path) -> None:
    import vip_fvs.coordinator as coordinator

    index = getattr(coordinator, "index_local_source", None)
    query = getattr(coordinator, "query_local_index", None)
    assert callable(index), "coordinator must expose index_local_source"
    assert callable(query), "coordinator must expose query_local_index"

    source = tmp_path / "source.mp4"
    source.write_bytes(b"opaque synthetic fixture; fake engine never decodes it")
    root = tmp_path / "index"
    engine = CountingEngine()
    runtime = _runtime()

    indexed = index(source, root, runtime=runtime, engine=engine)
    assert indexed["generation_id"] == engine.spec.generation_id
    assert indexed["space_id"] == engine.spec.space_id
    assert indexed["indexed"] == 1
    assert len(engine.index_calls) == 1
    assert engine.query_calls == [], "index-local must not query or enter downstream stages"
    assert engine.index_calls[0][0] == source
    assert engine.index_calls[0][3] is runtime.image_embedder

    # Query calls intentionally receive no source path. Repetition is read-only:
    # it must not decode, image-embed, or re-index the source.
    first = query(root, "harbor", runtime=runtime, engine=engine, top_k=1)
    second = query(root, "harbor", runtime=runtime, engine=engine, top_k=1)
    assert len(engine.index_calls) == 1
    assert len(engine.query_calls) == 2
    assert all(call[3] is runtime.text_embedder for call in engine.query_calls)
    assert first == second
    for result in (first, second):
        assert result["generation_id"] == engine.spec.generation_id
        assert result["space_id"] == engine.spec.space_id
        assert result["query_count"] == 1
        assert result["hits"][0]["source_sha256"] == "a" * 64
        assert result["hits"][0]["row_id"] == 7
        assert result["hits"][0]["score"] == 0.875
        assert result["hits"][0]["pts"] == 9000


def test_product_summaries_are_compact_deterministic_json(tmp_path: Path) -> None:
    import vip_fvs.coordinator as coordinator

    index = getattr(coordinator, "index_local_source", None)
    query = getattr(coordinator, "query_local_index", None)
    assert callable(index) and callable(query), "separate local index/query API is required"
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic")
    engine = CountingEngine()
    runtime = _runtime()
    indexed = index(source, tmp_path / "index", runtime=runtime, engine=engine)
    result = query(tmp_path / "index", "harbor", runtime=runtime, engine=engine, top_k=1)
    # Summaries must be plain JSON-compatible values and stable for equal inputs.
    assert json.dumps(indexed, sort_keys=True, separators=(",", ":"))
    assert json.dumps(result, sort_keys=True, separators=(",", ":"))
    again = query(tmp_path / "index", "harbor", runtime=runtime, engine=engine, top_k=1)
    assert json.dumps(result, sort_keys=True, separators=(",", ":")) == json.dumps(
        again, sort_keys=True, separators=(",", ":")
    )
