"""Stable product-facing boundary for persistent local semantic indexing."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol, Sequence, runtime_checkable

import numpy as np

from persistent_local_index import indexer, model_space, search
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.search import LocatedSearchHit, SearchHit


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


class PersistentLocalSemanticIndexEngine:
    """Delegate the stable interface to the existing persistent engine."""

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        return model_space.build_generation_spec(space)

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder,
        *,
        base_attestation_sha256: str | None = None,
        execution_authorization_ref: str | None = None,
    ) -> IndexSummary:
        kwargs: dict[str, object] = {}
        if base_attestation_sha256 is not None:
            kwargs["base_attestation_sha256"] = base_attestation_sha256
        if execution_authorization_ref is not None:
            kwargs["execution_authorization_ref"] = execution_authorization_ref
        return indexer.index_inputs(
            input_path, index_root, spec, image_embedder, **kwargs
        )

    def index_sources(
        self, input_paths: Sequence[Path], index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder,
        *,
        base_attestation_sha256: str | None = None,
        execution_authorization_ref: str | None = None,
    ) -> IndexSummary:
        kwargs: dict[str, object] = {}
        if base_attestation_sha256 is not None:
            kwargs["base_attestation_sha256"] = base_attestation_sha256
        if execution_authorization_ref is not None:
            kwargs["execution_authorization_ref"] = execution_authorization_ref
        return indexer.index_source_batch(
            input_paths, index_root, spec, image_embedder, **kwargs
        )

    def query(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
        verification_mode: str | None = None,
    ) -> dict[str, tuple[SearchHit, ...]]:
        kwargs: dict[str, object] = {}
        if expected_attestation_sha256 is not None:
            kwargs["expected_attestation_sha256"] = expected_attestation_sha256
        if verification_mode is not None:
            kwargs["verification_mode"] = verification_mode
        return search.query_generation(
            index_root, spec, texts, text_embedder, top_k=top_k, **kwargs
        )

    def query_multi_locations(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
        verification_mode: str | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        kwargs: dict[str, object] = {}
        if expected_attestation_sha256 is not None:
            kwargs["expected_attestation_sha256"] = expected_attestation_sha256
        if verification_mode is not None:
            kwargs["verification_mode"] = verification_mode
        return search.query_generation_with_locations(
            index_root, spec, texts, text_embedder, top_k=top_k, **kwargs
        )


__all__ = [
    "GenerationSpec", "IndexSummary", "LocatedSearchHit", "SearchHit", "SemanticIndexEngine",
    "SemanticSpace", "PersistentLocalSemanticIndexEngine",
]
