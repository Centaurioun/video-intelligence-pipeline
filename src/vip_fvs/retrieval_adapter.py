"""Functional-slice bridge to the pinned persistent local semantic index.

This module deliberately owns orchestration, not indexing or ranking semantics.
The latter remain in ``experiments.persistent_local_index`` at the pinned
interface.  Fake embeddings are deterministic test/dev plumbing and are never
reported as measured model evidence.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from persistent_local_index.indexer import index_inputs
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    TEXT_PREPROCESSING_CONTRACT,
    SemanticSpace,
    build_generation_spec,
)
from persistent_local_index.search import SearchHit, query_generation


@dataclass(frozen=True)
class IndexResult:
    """One-source indexing outcome with generation and invocation identity."""

    generation_id: str
    space_id: str
    invocation_ref: str
    fake_embedder_used: bool
    source_revision_id: str | None
    summary: Any

    @property
    def fake(self) -> bool:
        return self.fake_embedder_used


@dataclass(frozen=True)
class SearchResult:
    """Persisted-index query output with generation and invocation identity."""

    generation_id: str
    space_id: str
    hits: tuple[SearchHit, ...]
    invocation_ref: str
    fake_embedder_used: bool
    source_revision_ids: tuple[str, ...]

    @property
    def fake(self) -> bool:
        return self.fake_embedder_used


@dataclass(frozen=True)
class RetrievalResult:
    """Query output plus immutable generation and invocation provenance."""

    generation_id: str
    space_id: str
    hits: tuple[SearchHit, ...]
    invocation_ref: str
    fake_embedder_used: bool
    source_revision_ids: tuple[str, ...] = ()

    @property
    def fake(self) -> bool:
        return self.fake_embedder_used


def _binding_value(binding: Any, name: str) -> Any:
    """Read a SourceBinding field while allowing the Task-1 object to evolve."""
    if isinstance(binding, dict):
        return binding[name]
    return getattr(binding, name)


def _fake_vector(value: str, *, salt: str) -> np.ndarray:
    """Generate a stable, normalized 768-D vector without model or I/O access."""
    # Expand a SHA-256 stream into exactly 768 float32 values.  The explicit
    # bytes-to-values mapping is stable across processes and Python versions.
    chunks = bytearray()
    counter = 0
    while len(chunks) < EMBEDDING_DIM * 4:
        chunks.extend(hashlib.sha256(f"vip-fvs-fake:{salt}:{value}:{counter}".encode()).digest())
        counter += 1
    raw = np.frombuffer(bytes(chunks[: EMBEDDING_DIM * 4]), dtype="<u4").astype(np.float32)
    values = (raw / np.float32(2**32 - 1)) * np.float32(2.0) - np.float32(1.0)
    norm = np.linalg.norm(values.astype(np.float64))
    return np.ascontiguousarray(values / norm, dtype=np.float32)


def fake_image_embedder(paths: Sequence[Path]) -> np.ndarray:
    """Deterministic image seam keyed by the image bytes it is handed.

    Keying on content rather than on path text is what makes the synthetic
    operational path reproducible.  The indexer stages frames under a
    per-source unique directory, so a path-keyed seam returns different vectors
    for byte-identical frames on every fresh index root and silently flips
    retrieval rank order for the same command and the same inputs.

    An unreadable path falls back to keying on the path text so the seam stays
    total and deterministic rather than raising from inside an embedder.
    """
    if not paths:
        raise ValueError("NO_IMAGES")
    values = []
    for path in paths:
        try:
            payload = Path(path).read_bytes()
        except OSError:
            key = str(Path(path))
        else:
            key = hashlib.sha256(payload).hexdigest()
        values.append(_fake_vector(key, salt="image"))
    return np.stack(values).astype(np.float32)


def fake_text_embedder(texts: Sequence[str]) -> np.ndarray:
    """Deterministic text seam used only for local/synthetic execution."""
    values = [_fake_vector(str(text), salt="text") for text in texts]
    if not values:
        raise ValueError("NO_TEXTS")
    return np.stack(values).astype(np.float32)


def fake_semantic_space() -> SemanticSpace:
    """Return a visibly synthetic semantic-space identity for fake runs."""
    return SemanticSpace(
        model_identity="vip-fvs-fake-embedder",
        frozen_revision="synthetic-v1",
        weights_sha256="0" * 64,
        processor_digest="0" * 64,
        image_preprocessing_digest="0" * 64,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype=EMBEDDING_DTYPE,
        normalization="l2",
    )


def _runtime_components(*, fake_embedder, image_embedder, text_embedder, semantic_space):
    explicit = any(value is not None for value in (image_embedder, text_embedder, semantic_space))
    if explicit:
        if image_embedder is None or text_embedder is None:
            raise ValueError("EMBEDDERS_REQUIRED")
        if semantic_space is None:
            raise ValueError("SEMANTIC_SPACE_REQUIRED")
        explicit_fake = (
            bool(fake_embedder)
            and image_embedder is fake_image_embedder
            and text_embedder is fake_text_embedder
        )
        return image_embedder, text_embedder, semantic_space, explicit_fake
    if not fake_embedder:
        raise ValueError("EMBEDDERS_REQUIRED")
    return fake_image_embedder, fake_text_embedder, fake_semantic_space(), True


def _source_revision_id(binding: Any) -> str | None:
    """Read a revision identifier from any supported source-binding shape.

    Three shapes reach this adapter:

    * the Gate-0 ``SourceBinding``, which carries ``revision_id`` (or a
      ``revision_ref.revision_id``);
    * a plain mapping with the same two keys;
    * the Root-G real-source binding ``RealSourceProbeBinding``, which carries
      the logical revision as ``source_revision_id`` and has neither
      ``revision_id`` nor ``revision_ref``.

    All three must yield the logical revision.  Ignoring the Root-G shape would
    silently persist a NULL revision for every real source, so the identity of
    the source that produced a persisted row could no longer be recovered.
    """
    if isinstance(binding, dict):
        direct = binding.get("revision_id")
        revision_ref = binding.get("revision_ref")
        probe_revision = binding.get("source_revision_id")
    else:
        direct = getattr(binding, "revision_id", None)
        revision_ref = getattr(binding, "revision_ref", None)
        probe_revision = getattr(binding, "source_revision_id", None)
    if direct is not None:
        return str(direct)
    if isinstance(revision_ref, dict):
        value = revision_ref.get("revision_id")
    else:
        value = getattr(revision_ref, "revision_id", None)
    if value is not None:
        return str(value)
    return None if probe_revision is None else str(probe_revision)


def index_source(
    source_binding: Any,
    index_root: Path,
    *,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | None = None,
    text_embedder: Callable[[Sequence[str]], np.ndarray] | None = None,
    semantic_space: SemanticSpace | None = None,
    fake_embedder: bool = False,
    invocation_ref: str = "retrieval-invocation",
) -> IndexResult:
    """Index one bound source using the caller's checked local runtime."""
    image_embedder, _, space, fake = _runtime_components(
        fake_embedder=fake_embedder, image_embedder=image_embedder,
        text_embedder=text_embedder, semantic_space=semantic_space,
    )
    spec = build_generation_spec(space)
    source_revision_id = _source_revision_id(source_binding)
    source_path = Path(_binding_value(source_binding, "source_path"))
    if source_path.is_dir():
        raise ValueError("SOURCE_BINDING_MUST_BE_FILE")
    summary = index_inputs(
        source_path, Path(index_root), spec, image_embedder,
        source_revision_id=source_revision_id,
    )
    return IndexResult(
        generation_id=spec.generation_id, space_id=spec.space_id,
        invocation_ref=str(invocation_ref), fake_embedder_used=fake,
        source_revision_id=source_revision_id, summary=summary,
    )


def search_index(
    index_root: Path,
    query: str | Sequence[str],
    *,
    top_k: int = 5,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | None = None,
    text_embedder: Callable[[Sequence[str]], np.ndarray] | None = None,
    semantic_space: SemanticSpace | None = None,
    fake_embedder: bool = False,
    invocation_ref: str = "retrieval-invocation",
) -> SearchResult:
    """Search an existing persisted generation without source-media access."""
    if top_k < 1:
        raise ValueError("INVALID_TOP_K")
    _, text_embedder, space, fake = _runtime_components(
        fake_embedder=fake_embedder, image_embedder=image_embedder,
        text_embedder=text_embedder, semantic_space=semantic_space,
    )
    spec = build_generation_spec(space)
    texts = [str(query)] if isinstance(query, str) else [str(item) for item in query]
    raw = query_generation(Path(index_root), spec, texts, text_embedder, top_k=top_k)
    hits = tuple(hit for text in texts for hit in raw[text])
    revisions = tuple(sorted({
        str(value) for hit in hits
        if (value := getattr(hit, "source_revision_id", None)) is not None
    }))
    return SearchResult(
        generation_id=spec.generation_id, space_id=spec.space_id, hits=hits,
        invocation_ref=str(invocation_ref), fake_embedder_used=fake,
        source_revision_ids=revisions,
    )


def retrieve(
    source_binding: Any,
    query: str | Sequence[str],
    index_root: Path,
    *,
    top_k: int = 5,
    fake_embedder: bool = False,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | None = None,
    text_embedder: Callable[[Sequence[str]], np.ndarray] | None = None,
    semantic_space: SemanticSpace | None = None,
    invocation_ref: str = "retrieval-invocation",
) -> RetrievalResult:
    """Index the bound source, then query the persisted generation."""
    indexed = index_source(
        source_binding, index_root, image_embedder=image_embedder,
        text_embedder=text_embedder, semantic_space=semantic_space,
        fake_embedder=fake_embedder, invocation_ref=invocation_ref,
    )
    searched = search_index(
        index_root, query, top_k=top_k, image_embedder=image_embedder,
        text_embedder=text_embedder, semantic_space=semantic_space,
        fake_embedder=fake_embedder, invocation_ref=invocation_ref,
    )
    return RetrievalResult(
        generation_id=searched.generation_id, space_id=searched.space_id,
        hits=searched.hits, invocation_ref=searched.invocation_ref,
        fake_embedder_used=searched.fake_embedder_used,
        source_revision_ids=searched.source_revision_ids or (
            (indexed.source_revision_id,) if indexed.source_revision_id else ()
        ),
    )


__all__ = [
    "IndexResult",
    "SearchResult",
    "RetrievalResult",
    "index_source",
    "search_index",
    "fake_image_embedder",
    "fake_text_embedder",
    "fake_semantic_space",
    "retrieve",
]
