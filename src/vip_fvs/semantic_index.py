"""Stable product-facing boundary for persistent local semantic indexing."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol, Sequence, runtime_checkable

import numpy as np

from persistent_local_index import indexer, model_space, search
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.search import (LocatedSearchHit, MetadataFilter,
                                           MetadataFilterCoverage, SearchHit)


ImageEmbedder = Callable[[Sequence[Path]], np.ndarray]
TextEmbedder = Callable[[Sequence[str]], np.ndarray]


@runtime_checkable
class SemanticIndexEngine(Protocol):
    """Injectable API for generation identity, one-source indexing, and query."""

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec: ...

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder,
    ) -> IndexSummary: ...

    def query(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
    ) -> dict[str, tuple[SearchHit, ...]]: ...


@runtime_checkable
class MultiLocationSemanticIndexEngine(SemanticIndexEngine, Protocol):
    def query_multi_locations(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
        metadata_filter: MetadataFilter | None = None,
        coverage_out: list[MetadataFilterCoverage] | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]: ...


@runtime_checkable
class SimilaritySemanticIndexEngine(SemanticIndexEngine, Protocol):
    def query_similar(
        self, index_root: Path, spec: GenerationSpec, seed_row_id: int, *,
        mode: str, top_k: int, expected_attestation_sha256: str | None = None,
        expected_source_sha256: str | None = None, expected_pts: int | None = None,
        expected_timebase_num: int | None = None, expected_timebase_den: int | None = None,
        expected_stream_index: int | None = None,
    ) -> tuple[LocatedSearchHit, ...]: ...


class PersistentLocalSemanticIndexEngine:
    """Delegate the stable interface to the existing persistent engine."""

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        return model_space.build_generation_spec(space)

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder,
    ) -> IndexSummary:
        return indexer.index_inputs(input_path, index_root, spec, image_embedder)

    def query(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
    ) -> dict[str, tuple[SearchHit, ...]]:
        return search.query_generation(index_root, spec, texts, text_embedder, top_k=top_k)

    def query_multi_locations(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
        metadata_filter: MetadataFilter | None = None,
        coverage_out: list[MetadataFilterCoverage] | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        return search.query_generation_with_locations(
            index_root, spec, texts, text_embedder, top_k=top_k,
            expected_attestation_sha256=expected_attestation_sha256,
            metadata_filter=metadata_filter,
            coverage_out=coverage_out,
        )

    def query_similar(
        self, index_root: Path, spec: GenerationSpec, seed_row_id: int, *,
        mode: str, top_k: int, expected_attestation_sha256: str | None = None,
        expected_source_sha256: str | None = None, expected_pts: int | None = None,
        expected_timebase_num: int | None = None, expected_timebase_den: int | None = None,
        expected_stream_index: int | None = None,
    ) -> tuple[LocatedSearchHit, ...]:
        return search.query_generation_similar(
            index_root, spec, seed_row_id, mode=mode, top_k=top_k,
            expected_attestation_sha256=expected_attestation_sha256,
            expected_source_sha256=expected_source_sha256, expected_pts=expected_pts,
            expected_timebase_num=expected_timebase_num, expected_timebase_den=expected_timebase_den,
            expected_stream_index=expected_stream_index,
        )

    def resolve_canonical_points(
        self, index_root: Path, spec: GenerationSpec, *,
        source_sha256: str, stream_index: int,
        expected_attestation_sha256: str | None = None,
    ) -> tuple[search.LocatedSampleMeta, ...]:
        return search.resolve_located_canonical_points(
            index_root,
            spec,
            source_sha256=source_sha256,
            stream_index=stream_index,
            expected_attestation_sha256=expected_attestation_sha256,
        )


__all__ = [
    "GenerationSpec", "IndexSummary", "LocatedSearchHit", "SearchHit",
    "SemanticIndexEngine", "MultiLocationSemanticIndexEngine", "SimilaritySemanticIndexEngine",
    "SemanticSpace", "PersistentLocalSemanticIndexEngine",
]
