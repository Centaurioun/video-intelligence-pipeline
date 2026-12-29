"""Stable product-facing boundary for persistent local semantic indexing."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal, Protocol, Sequence, runtime_checkable

import numpy as np

from persistent_local_index import indexer, model_space, search
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.search import (LocatedSearchHit, MetadataFilter,
                                           MetadataFilterCoverage, SearchHit)
from ._attestation_dispatch import validate_expected_attestation_sha256


ImageEmbedder = Callable[[Sequence[Path]], np.ndarray]
TextEmbedder = Callable[[Sequence[str]], np.ndarray]


@dataclass(frozen=True)
class ImagePointCandidate:
    rank: int
    similarity_score: float
    row_id: int
    candidate_source_sha256: str
    source_revision_id: str | None
    occurrence_id: str | None
    occurrence_identity_state: Literal["VERIFIED", "UNVERIFIED"]
    stream_index: int | None
    stream_attribution_state: Literal["VERIFIED", "UNVERIFIED"]
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    provenance_ref: str | None


@dataclass(frozen=True)
class ImagePointSearchResult:
    reference_id: str
    reference_media_sha256: str
    reference_source_revision_id: str
    reference_provenance_ref: str
    target_representation: Literal["POINT"]
    target_generation_id: str
    semantic_space_id: str
    generation_attestation_sha256: str
    metadata_snapshot_sha256: str
    candidates: tuple[ImagePointCandidate, ...]
    metadata_filter_coverage: MetadataFilterCoverage | None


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
        *, expected_source_sha256: str | None = None,
        expected_stream_index: int | None = None,
    ) -> IndexSummary:
        kwargs: dict[str, object] = {}
        if expected_source_sha256 is not None:
            kwargs["expected_source_sha256"] = expected_source_sha256
        if expected_stream_index is not None:
            kwargs["expected_stream_index"] = expected_stream_index
        return indexer.index_inputs(
            input_path, index_root, spec, image_embedder, **kwargs  # type: ignore[arg-type]
        )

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
        metadata_filter: MetadataFilter | None = None,
        coverage_out: list[MetadataFilterCoverage] | None = None,
    ) -> dict[str, tuple[LocatedSearchHit, ...]]:
        validate_expected_attestation_sha256(expected_attestation_sha256)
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

    def query_image_reference(
        self,
        index_root: Path,
        spec: GenerationSpec,
        request: object,
        *,
        registry: object,
        startup_context: object,
        runtime: object,
        expected_attestation_sha256: str,
        metadata_snapshot: object,
        expected_metadata_snapshot_sha256: str,
        expected_metadata_scope: object,
        expected_manifest_digest: str,
        top_k: int,
        metadata_filter: MetadataFilter | None = None,
    ) -> ImagePointSearchResult:
        """Consume one admitted image and rank it against one attested POINT snapshot."""
        import math

        from persistent_local_index import generation_provenance
        from persistent_local_index.storage import WriterLock
        from vip_fvs import point_metadata_snapshot
        from vip_fvs.lexical_sidecar import LexicalScope
        from vip_fvs.point_metadata_snapshot import _runtime_identity
        from vip_fvs.query_modality import ActivatedReferenceQuery, QueryModality
        from vip_fvs.reference_admission import (
            ServerReferenceRegistry,
            TrustedServerStartupContext,
            prepare_and_consume_reference_query,
        )

        if type(top_k) is not int or top_k < 1:
            raise ValueError("INVALID_TOP_K")
        if not isinstance(spec, GenerationSpec):
            raise TypeError("GENERATION_SPEC_REQUIRED")
        if spec.schema_version != 2 or spec.provenance_contract_version != 1:
            raise ValueError("IMAGE_POINT_REQUIRES_SCHEMA_V2")
        if not isinstance(request, ActivatedReferenceQuery) or request.modality is not QueryModality.IMAGE_REFERENCE:
            raise ValueError("IMAGE_REFERENCE_QUERY_REQUIRED")
        if not isinstance(registry, ServerReferenceRegistry):
            raise TypeError("REFERENCE_REGISTRY_REQUIRED")
        if not isinstance(startup_context, TrustedServerStartupContext):
            raise TypeError("REFERENCE_TRUSTED_CONTEXT_REQUIRED")
        if startup_context.generation_spec != spec:
            raise ValueError("REFERENCE_GENERATION_SPEC_MISMATCH")
        if (startup_context.expected_generation_id != spec.generation_id
                or startup_context.expected_space_id != spec.space_id):
            raise ValueError("REFERENCE_GENERATION_TARGET_MISMATCH")
        if not isinstance(expected_metadata_scope, LexicalScope):
            raise TypeError("LEXICAL_SCOPE_REQUIRED")
        runtime_identity = _runtime_identity(runtime)
        scope = expected_metadata_scope
        if (scope.generation_id != spec.generation_id or scope.representation != "POINT"
                or scope.semantic_space_id != spec.space_id or scope.runtime_identity != runtime_identity):
            raise ValueError("POINT_METADATA_SNAPSHOT_SCOPE_MISMATCH")
        if not isinstance(expected_attestation_sha256, str) or not expected_attestation_sha256:
            raise ValueError("GENERATION_ATTESTATION_REQUIRED")
        if not isinstance(expected_metadata_snapshot_sha256, str) or not expected_metadata_snapshot_sha256:
            raise ValueError("POINT_METADATA_SNAPSHOT_COMMITMENT_REQUIRED")
        if not isinstance(expected_manifest_digest, str) or not expected_manifest_digest:
            raise ValueError("POINT_METADATA_MANIFEST_COMMITMENT_REQUIRED")

        index_root = Path(index_root)
        paths = search._validate_generation_tree_links(index_root, spec)
        creation_lock = index_root / "generations" / ".creation.lock"
        search._assert_optional_regular_single_link(creation_lock, "CREATION_LOCK")
        search._assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
        coverage: list[MetadataFilterCoverage] = []
        with WriterLock.existing_shared(creation_lock):
            with WriterLock.existing_shared(paths.lock):
                generation_provenance.verify_generation_attestation(
                    paths, expected_attestation_sha256
                )
                verified_snapshot = point_metadata_snapshot.verify_point_metadata_snapshot(
                    metadata_snapshot,
                    expected_snapshot_sha256=expected_metadata_snapshot_sha256,
                    expected_scope=scope,
                    expected_manifest_digest=expected_manifest_digest,
                    expected_attestation_sha256=expected_attestation_sha256,
                )
                consumed = prepare_and_consume_reference_query(
                    request,
                    registry=registry,
                    startup_context=startup_context,
                    runtime=runtime,
                )
                entry = registry.entries.get(consumed.reference_id)
                if (entry is None or consumed.modality != QueryModality.IMAGE_REFERENCE.value
                        or consumed.target_representation != "POINT"
                        or consumed.generation_id != spec.generation_id
                        or consumed.space_id != spec.space_id
                        or consumed.expected_registry_snapshot_sha256 != startup_context.expected_registry_snapshot_sha256
                        or consumed.runtime_implementation_id != startup_context.expected_runtime_implementation_id
                        or consumed.profile_fingerprint != startup_context.expected_profile_fingerprint
                        or entry.source_revision_id != consumed.source_revision_id):
                    raise ValueError("REFERENCE_CONSUMPTION_TARGET_MISMATCH")

                vector = np.asarray(consumed.embedding, dtype=np.float32)
                if (vector.ndim != 1 or vector.shape[0] != spec.space.embedding_dim
                        or consumed.embedding_dim != spec.space.embedding_dim
                        or not np.all(np.isfinite(vector))):
                    raise ValueError("REFERENCE_EMBEDDING_DIM_INVALID")
                norm = float(np.linalg.norm(vector))
                if not math.isfinite(norm) or abs(norm - 1.0) > 1e-4:
                    raise ValueError("REFERENCE_EMBEDDING_UNNORMALIZED")

                ranked = search._query_generation_with_locations_locked(
                    index_root,
                    spec,
                    (),
                    lambda _queries: np.empty((0, spec.space.embedding_dim), dtype=np.float32),
                    top_k=top_k,
                    metadata_filter=metadata_filter,
                    coverage_out=coverage,
                    direct_query_vectors=vector.reshape(1, -1),
                )[None]
                candidates: list[ImagePointCandidate] = []
                for hit in ranked:
                    matches = [
                        record for record in verified_snapshot.records
                        if record.lifecycle == "ACTIVE"
                        and record.source_digest == hit.source_sha256
                        and record.source_sample_pts == hit.pts
                        and record.source_timebase_num == hit.timebase_num
                        and record.source_timebase_den == hit.timebase_den
                        and record.selected_stream_index == hit.stream_index
                    ]
                    attributed = matches[0] if len(matches) == 1 else None
                    candidates.append(ImagePointCandidate(
                        rank=hit.rank,
                        similarity_score=hit.score,
                        row_id=hit.row_id,
                        candidate_source_sha256=hit.source_sha256,
                        source_revision_id=attributed.source_revision_id if attributed else None,
                        occurrence_id=attributed.occurrence_id if attributed else None,
                        occurrence_identity_state="VERIFIED" if attributed else "UNVERIFIED",
                        stream_index=hit.stream_index,
                        stream_attribution_state=(
                            "VERIFIED" if attributed is not None and hit.stream_index is not None
                            else "UNVERIFIED"
                        ),
                        source_sample_pts=hit.pts,
                        source_timebase_num=hit.timebase_num,
                        source_timebase_den=hit.timebase_den,
                        provenance_ref=attributed.provenance_ref if attributed else None,
                    ))
                return ImagePointSearchResult(
                    reference_id=consumed.reference_id,
                    reference_media_sha256=consumed.reference_media_sha256,
                    reference_source_revision_id=consumed.source_revision_id,
                    reference_provenance_ref=entry.provenance_ref,
                    target_representation="POINT",
                    target_generation_id=spec.generation_id,
                    semantic_space_id=spec.space_id,
                    generation_attestation_sha256=expected_attestation_sha256,
                    metadata_snapshot_sha256=verified_snapshot.snapshot_digest,
                    candidates=tuple(candidates),
                    metadata_filter_coverage=coverage[0] if coverage else None,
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
    "ImagePointCandidate", "ImagePointSearchResult",
    "SemanticIndexEngine", "MultiLocationSemanticIndexEngine", "SimilaritySemanticIndexEngine",
    "SemanticSpace", "PersistentLocalSemanticIndexEngine",
]
