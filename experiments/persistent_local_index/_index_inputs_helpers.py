"""Cohesive embedder-binding, v2 receipt finalization, and summary helpers for index_inputs."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from persistent_local_index.model_space import GenerationSpec, SemanticSpace
from persistent_local_index.siglip2_native import (
    authentic_session_matches_space,
    is_loader_issued_authentic_session,
)
from persistent_local_index.storage import GenerationPaths, connect_db


def resolve_v2_permits(
    spec: GenerationSpec, authentic_v2: bool, permit: object
) -> tuple[object | None, object | None]:
    """Return (schema_v2_permit, authentic_v2_permit) for index_inputs."""
    v2_permit = permit if spec.schema_version == 2 else None
    authentic_permit = permit if authentic_v2 else None
    return v2_permit, authentic_permit


def is_authentic_v2_spec(spec: GenerationSpec) -> bool:
    """Return True when the generation spec uses authentic v2 provenance."""
    return spec.schema_version == 2 and spec.provenance_contract_version == 1


def require_v2_execution_authorization(
    authentic_v2: bool, execution_authorization_ref: str | None
) -> None:
    """Fail closed when authentic v2 indexing omits an execution authorization ref."""
    if authentic_v2 and not execution_authorization_ref:
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")


def _validate_authentic_session(session: object, space: SemanticSpace) -> None:
    if not is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if not authentic_session_matches_space(session, space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")


def _resolve_produced_embedder(
    produced: object, space: SemanticSpace, *, authentic_v2: bool
) -> Callable[[Sequence[Path]], np.ndarray]:
    if authentic_v2:
        _validate_authentic_session(produced, space)
        return produced.embed_images  # type: ignore[attr-defined]
    if not callable(produced):
        raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
    return produced


@dataclass
class EmbedderBinding:
    """Holds eager or lazy embedder state for a single index_inputs invocation."""

    spec: GenerationSpec
    authentic_v2: bool
    is_lazy: bool
    factory: Callable[[], object] | None = None
    session: object | None = None
    embedder: Callable[[Sequence[Path]], np.ndarray] | None = None

    def materialize(self) -> Callable[[Sequence[Path]], np.ndarray]:
        """Materialize and validate a lazy embedder factory at most once."""
        if self.embedder is None:
            produced = self.factory()  # type: ignore[misc]
            self.embedder = _resolve_produced_embedder(
                produced, self.spec.space, authentic_v2=self.authentic_v2
            )
            self.session = produced
        return self.embedder

    def lock_session(self) -> object | None:
        """Return the cached session for authentic v2 generation locking."""
        return self.session if self.authentic_v2 else None


def resolve_embedder_binding(
    image_embedder: Any,
    spec: GenerationSpec,
    *,
    authentic_v2: bool,
    is_lazy: bool,
) -> EmbedderBinding:
    """Bind an eager or lazy image embedder while preserving v2 session checks."""
    if is_lazy:
        return EmbedderBinding(
            spec=spec,
            authentic_v2=authentic_v2,
            is_lazy=True,
            factory=image_embedder,
        )
    if authentic_v2:
        _validate_authentic_session(image_embedder, spec.space)
        embedder = image_embedder.embed_images
    else:
        embedder = image_embedder
    return EmbedderBinding(
        spec=spec,
        authentic_v2=authentic_v2,
        is_lazy=False,
        session=image_embedder,
        embedder=embedder,
    )


@dataclass(frozen=True)
class V2FinalizeRequest:
    """Parameters needed to checkpoint SQLite WAL and finalize a v2 receipt."""

    authentic_v2: bool
    results: Sequence[Any]
    prior_attestation: Any
    base_attestation_sha256: str | None
    execution_authorization_ref: str | None
    v2_write_permit: object | None


def _checkpoint_wal_truncate(
    generation: GenerationPaths, v2_write_permit: object | None
) -> None:
    conn = connect_db(generation, _v2_write_permit=v2_write_permit)
    try:
        busy, frames, checkpointed = conn.execute(
            "PRAGMA wal_checkpoint(TRUNCATE)"
        ).fetchone()
        if busy:
            raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
        if frames >= 0 and checkpointed != frames:
            raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
    finally:
        conn.close()


def _artifacts_unchanged(
    generation: GenerationPaths, spec: GenerationSpec, prior_attestation: Any
) -> bool:
    from persistent_local_index.generation_provenance import artifact_set

    if not prior_attestation:
        return False
    return prior_attestation.receipt.get("artifacts") == artifact_set(generation, spec)[0]


def _next_receipt_revision(prior_attestation: Any) -> int:
    if not prior_attestation:
        return 1
    return int(prior_attestation.receipt.get("artifact_revision", 0)) + 1


def _has_failed_result(results: Sequence[Any]) -> bool:
    return any(result.disposition == "FAILED" for result in results)


def _ensure_session_materialized(binding: EmbedderBinding) -> None:
    if binding.is_lazy and binding.session is None:
        binding.materialize()


def _write_v2_receipt(
    generation: GenerationPaths,
    spec: GenerationSpec,
    binding: EmbedderBinding,
    request: V2FinalizeRequest,
) -> None:
    from persistent_local_index.generation_provenance import finalize_generation_receipt

    _ensure_session_materialized(binding)
    prior = request.prior_attestation
    base_receipt = prior.receipt_sha256 if prior else None
    finalize_generation_receipt(
        generation,
        spec,
        session=binding.session,
        revision=_next_receipt_revision(prior),
        base_receipt_sha256=base_receipt,
        base_attestation_sha256=request.base_attestation_sha256,
        execution_authorization_ref=request.execution_authorization_ref,
    )


def checkpoint_wal_and_finalize_v2_receipt(
    generation: GenerationPaths,
    spec: GenerationSpec,
    binding: EmbedderBinding,
    request: V2FinalizeRequest,
) -> None:
    """Checkpoint WAL and write a new v2 generation receipt if artifacts changed."""
    if not request.authentic_v2 or _has_failed_result(request.results):
        return
    _checkpoint_wal_truncate(generation, request.v2_write_permit)
    if _artifacts_unchanged(generation, spec, request.prior_attestation):
        return
    _write_v2_receipt(generation, spec, binding, request)


def count_index_dispositions(results: Sequence[Any]) -> tuple[int, int, int, int]:
    """Count (indexed, skipped, reused, failed) source dispositions."""
    counts = Counter(result.disposition for result in results)
    return (
        counts["INDEXED"],
        counts["SKIPPED_UNCHANGED"],
        counts["REUSED_DUPLICATE"],
        counts["FAILED"],
    )
