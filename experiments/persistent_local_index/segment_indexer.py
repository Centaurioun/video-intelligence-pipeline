"""Schema v3 atomic batch indexing and v1/v2 batch commit orchestration."""
from __future__ import annotations

from dataclasses import dataclass
import shutil
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_commit import (
    build_index_summary,
    checkpoint_sqlite,
    commit_v3_under_locks,
)
from persistent_local_index.segment_staging import (
    StageConfig,
    ensure_v3_generation_dir_for_staging,
    stage_one_source_v3,
)
from persistent_local_index.segment_types import DEFAULT_MAX_SEGMENT_BYTES
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    _V2_WRITE_PERMIT,
    connect_db,
    reconcile_vector_tail,
)


@dataclass(frozen=True)
class BatchIndexRequest:
    """Core inputs for a single-commit batch indexing call."""

    input_paths: Sequence[Path]
    index_root: Path
    spec: GenerationSpec
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | object


@dataclass(frozen=True)
class BatchIndexOptions:
    """Optional provenance and segment-sizing parameters for batch indexing."""

    base_attestation_sha256: str | None = None
    execution_authorization_ref: str | None = None
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES


def _require_nonempty_auth_ref(execution_authorization_ref: str | None) -> None:
    if not execution_authorization_ref or not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")


def require_authentic_session_and_auth(
    session: object,
    spec: GenerationSpec,
    execution_authorization_ref: str | None,
) -> None:
    from persistent_local_index import indexer

    if not indexer.is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if not indexer.authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
    _require_nonempty_auth_ref(execution_authorization_ref)


def _cleanup_staging_dirs(staging_dirs: set[Path]) -> None:
    for staging_dir in staging_dirs:
        shutil.rmtree(staging_dir, ignore_errors=True)


def _publish_batch_thumbnails(
    generation: GenerationPaths,
    thumbnails: Sequence[tuple[int, Sequence[Path]]],
) -> None:
    from persistent_local_index import indexer

    for row_start, thumb_paths in thumbnails:
        indexer._publish_thumbnails(generation, row_start, thumb_paths)


def _run_v3_locked_commit(
    generation: GenerationPaths,
    spec: GenerationSpec,
    staged_items: list[dict[str, object]],
    ctx: dict[str, object],
):
    with WriterLock.blocking_exclusive(generation.root.parent / ".creation.lock"):
        with WriterLock.existing_exclusive(generation.lock):
            return commit_v3_under_locks(generation, spec, staged_items, ctx)


def _collect_active_staging_dirs(staged_items: Sequence[dict[str, object]]) -> set[Path]:
    return {
        item["staging_dir"] for item in staged_items if item.get("staging_dir") is not None
    }


def index_sources_batch_v3(
    request: BatchIndexRequest,
    options: BatchIndexOptions = BatchIndexOptions(),
):
    """Stage segments outside exclusive locks and commit in one atomic Merkle transaction."""
    spec = request.spec
    session = request.image_embedder
    require_authentic_session_and_auth(session, spec, options.execution_authorization_ref)
    generation, existed_before = ensure_v3_generation_dir_for_staging(
        Path(request.index_root), spec, base_attestation_sha256=options.base_attestation_sha256
    )
    stage_cfg = StageConfig(spec, session.embed_images, options.max_segment_bytes)
    staged_items = [stage_one_source_v3(video, generation, stage_cfg) for video in request.input_paths]
    active_dirs = _collect_active_staging_dirs(staged_items)
    ctx = {
        "existed_before": existed_before,
        "base_attestation_sha256": options.base_attestation_sha256,
        "execution_authorization_ref": options.execution_authorization_ref,
        "session": session,
        "active_staging_dirs": active_dirs,
    }
    try:
        results, thumbnails = _run_v3_locked_commit(generation, spec, staged_items, ctx)
        _publish_batch_thumbnails(generation, thumbnails)
    finally:
        _cleanup_staging_dirs(active_dirs)
    return build_index_summary(spec.generation_id, results)


def _checkpoint_generation_db(generation: GenerationPaths) -> None:
    conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        checkpoint_sqlite(conn)
    finally:
        conn.close()


def _next_v2_revision(prior_attestation) -> tuple[int, str | None]:
    if not prior_attestation:
        return 1, None
    return int(prior_attestation.receipt.get("artifact_revision", 0)) + 1, prior_attestation.receipt_sha256


def _seal_v2_batch_if_changed(
    generation: GenerationPaths,
    spec: GenerationSpec,
    prior_attestation,
    seal_ctx: tuple[object, str | None, str],
) -> None:
    from persistent_local_index.generation_provenance import (
        artifact_set,
        finalize_generation_receipt,
    )

    _checkpoint_generation_db(generation)
    if prior_attestation and prior_attestation.receipt.get("artifacts") == artifact_set(generation, spec)[0]:
        return
    session, base_att, auth_ref = seal_ctx
    revision, base_receipt = _next_v2_revision(prior_attestation)
    finalize_generation_receipt(
        generation, spec, session=session, revision=revision,
        base_receipt_sha256=base_receipt,
        base_attestation_sha256=base_att, execution_authorization_ref=auth_ref,
    )


def _prepare_legacy_session(
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | object,
    execution_authorization_ref: str | None,
) -> tuple[bool, object | None, Callable[[Sequence[Path]], np.ndarray], object | None]:
    authentic_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    if not authentic_v2:
        return False, None, image_embedder, None
    require_authentic_session_and_auth(image_embedder, spec, execution_authorization_ref)
    return True, image_embedder, image_embedder.embed_images, _V2_WRITE_PERMIT


def _reconcile_legacy_tail(generation: GenerationPaths, spec: GenerationSpec, permit: object | None) -> None:
    from persistent_local_index import indexer

    conn = connect_db(generation, _v2_write_permit=permit)
    try:
        reconcile_vector_tail(generation, conn, indexer._row_width_bytes(spec), _v2_write_permit=permit)
    finally:
        conn.close()


def _has_no_failures(results: Sequence) -> bool:
    return not any(r.disposition == "FAILED" for r in results)


def _index_sources_batch_legacy(
    request: BatchIndexRequest,
    options: BatchIndexOptions,
):
    from persistent_local_index import indexer

    spec = request.spec
    authentic_v2, session, embed_fn, permit = _prepare_legacy_session(
        spec, request.image_embedder, options.execution_authorization_ref
    )
    with indexer._index_generation_lock(
        Path(request.index_root), spec, session=session,
        base_attestation_sha256=options.base_attestation_sha256,
    ) as (generation, prior_attestation):
        _reconcile_legacy_tail(generation, spec, permit)
        results = tuple(
            indexer.index_one_source(video, generation, spec, embed_fn, _v2_write_permit=permit)
            for video in request.input_paths
        )
        if authentic_v2 and _has_no_failures(results):
            _seal_v2_batch_if_changed(
                generation, spec, prior_attestation,
                (session, options.base_attestation_sha256, options.execution_authorization_ref),
            )
    return build_index_summary(spec.generation_id, results)


def index_sources_batch_impl(
    request: BatchIndexRequest,
    options: BatchIndexOptions = BatchIndexOptions(),
):
    """Index an explicit sequence of sources in a single generation commit."""
    if request.spec.schema_version == 3 and request.spec.provenance_contract_version == 2:
        return index_sources_batch_v3(request, options)
    return _index_sources_batch_legacy(request, options)
