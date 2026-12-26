"""Stable product-facing boundary for persistent local semantic indexing."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol, Sequence, runtime_checkable

import numpy as np

from persistent_local_index import indexer, model_space, search
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.search import LocatedSearchHit, SearchHit
from ._attestation_dispatch import (
    validate_expected_attestation_sha256,
    validate_expected_source_sha256,
)


ImageEmbedder = Callable[[Sequence[Path]], np.ndarray]
TextEmbedder = Callable[[Sequence[str]], np.ndarray]


@runtime_checkable
class SemanticIndexEngine(Protocol):
    """Injectable API for generation identity, one-source indexing, and query.

    This protocol is an explicit injection boundary: accepting
    ``expected_attestation_sha256`` (or ``**kwargs``) establishes call
    compatibility only, and an arbitrary injected engine may ignore it.
    """

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec: ...

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder, *,
        expected_source_sha256: str | None = None,
    ) -> IndexSummary: ...

    def query(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
    ) -> dict[str, tuple[SearchHit, ...]]: ...


class PersistentLocalSemanticIndexEngine:
    """Delegate the stable interface to the existing persistent engine.

    When ``expected_attestation_sha256`` is supplied, both ``query`` and
    ``query_multi_locations`` validate canonical lowercase SHA-256 format and
    enforce it via ``verify_generation_attestation`` before encoding, scoring,
    or delivering candidates.
    """

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        return model_space.build_generation_spec(space)

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder, *,
        expected_source_sha256: str | None = None,
    ) -> IndexSummary:
        if expected_source_sha256 is not None:
            validate_expected_source_sha256(expected_source_sha256)
            return indexer.index_inputs(
                input_path, index_root, spec, image_embedder,
                expected_source_sha256=expected_source_sha256,
            )
        return indexer.index_inputs(input_path, index_root, spec, image_embedder)

    def query(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
    ) -> dict[str, tuple[SearchHit, ...]]:
        if expected_attestation_sha256 is not None:
            validate_expected_attestation_sha256(expected_attestation_sha256)
            return search.query_generation(
                index_root, spec, texts, text_embedder, top_k=top_k,
                expected_attestation_sha256=expected_attestation_sha256,
            )
        return search.query_generation(index_root, spec, texts, text_embedder, top_k=top_k)

    def query_multi_locations(
        self, index_root: Path, spec: GenerationSpec, texts: Sequence[str],
        text_embedder: TextEmbedder, *, top_k: int,
        expected_attestation_sha256: str | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        validate_expected_attestation_sha256(expected_attestation_sha256)
        return search.query_generation_with_locations(
            index_root, spec, texts, text_embedder, top_k=top_k,
            expected_attestation_sha256=expected_attestation_sha256,
        )


__all__ = [
    "GenerationSpec", "IndexSummary", "LocatedSearchHit", "SearchHit", "SemanticIndexEngine",
    "SemanticSpace", "PersistentLocalSemanticIndexEngine",
]
