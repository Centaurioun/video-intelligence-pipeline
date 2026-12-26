"""Stable product-facing boundary for persistent local semantic indexing."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Protocol, Sequence, runtime_checkable

import numpy as np

from persistent_local_index import indexer, model_space, search
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.search import LocatedSearchHit, SearchHit
from ._attestation_dispatch import validate_expected_attestation_sha256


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
        image_embedder: ImageEmbedder,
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

    def __init__(
        self,
        *,
        schema_version: int = model_space.SCHEMA_VERSION,
        provenance_contract_version: int | None = None,
    ) -> None:
        self._schema_version = schema_version
        self._provenance_contract_version = provenance_contract_version

    def build_generation_spec(self, space: SemanticSpace) -> GenerationSpec:
        if (
            self._schema_version == model_space.SCHEMA_VERSION
            and self._provenance_contract_version is None
        ):
            return model_space.build_generation_spec(space)
        return model_space.build_generation_spec(
            space,
            schema_version=self._schema_version,
            provenance_contract_version=self._provenance_contract_version,
        )

    def index_source(
        self, input_path: Path, index_root: Path, spec: GenerationSpec,
        image_embedder: ImageEmbedder,
    ) -> IndexSummary:
        return indexer.index_inputs(input_path, index_root, spec, image_embedder)

    def open_working_generation(
        self,
        index_root: Path,
        spec: GenerationSpec,
        image_embedder: object,
        *,
        base_attestation_sha256: str | None = None,
        execution_authorization_ref: str,
    ) -> indexer.WorkingGenerationWindow:
        return indexer.open_working_generation(
            index_root,
            spec,
            image_embedder,
            base_attestation_sha256=base_attestation_sha256,
            execution_authorization_ref=execution_authorization_ref,
        )

    def index_source_in_working_generation(
        self,
        input_path: Path,
        window: indexer.WorkingGenerationWindow,
        image_embedder: object,
    ) -> indexer.SourceIndexResult:
        return indexer.append_source_to_working_generation(window, input_path, image_embedder)

    def remove_source_location_in_working_generation(
        self,
        window: indexer.WorkingGenerationWindow,
        source_path: Path,
    ) -> indexer.LocationRemovalResult:
        return indexer.remove_source_location_from_working_generation(window, source_path)

    def seal_working_generation(
        self,
        window: indexer.WorkingGenerationWindow,
        image_embedder: object,
        *,
        base_attestation_sha256: str | None = None,
    ) -> indexer.SealedWorkingGenerationResult:
        return indexer.seal_working_generation(
            window,
            image_embedder,
            base_attestation_sha256=base_attestation_sha256,
        )

    def abort_working_generation(self, window: indexer.WorkingGenerationWindow) -> None:
        indexer.abort_working_generation(window)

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
