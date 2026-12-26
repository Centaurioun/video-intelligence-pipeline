"""Explicit checkpoint sealing and atomic publication for v2 working windows."""

from __future__ import annotations

import os
import shutil
from dataclasses import asdict
from pathlib import Path

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    _V2_WRITE_PERMIT,
    _reject_sibling_generation_with_other_space,
    connect_db,
    generation_paths,
    load_manifest,
    read_generation_state,
    reconcile_vector_tail,
    validate_manifest_compatibility,
)
from persistent_local_index.working_window import (
    SealedWorkingGenerationResult,
    WorkingGenerationWindow,
    require_open_working_window,
    validate_v2_working_session,
)
from persistent_local_index.working_window_state import (
    make_tree_writable,
    mark_generation_artifacts_readonly,
    working_state_path,
)


def _resolve_effective_base_attestation(
    window: WorkingGenerationWindow,
    base_attestation_sha256: str | None,
) -> str | None:
    if base_attestation_sha256 is None:
        return window.base_attestation_sha256
    if window.base_attestation_sha256 is not None and base_attestation_sha256 != window.base_attestation_sha256:
        raise ValueError("BASE_ATTESTATION_MISMATCH")
    return base_attestation_sha256


def _verify_generation_state(conn: object, spec: GenerationSpec) -> None:
    state = read_generation_state(conn)
    if state["generation_id"] != spec.generation_id:
        raise ValueError("GENERATION_MANIFEST_STATE_MISMATCH")
    if state["space_id"] != spec.space_id:
        raise ValueError("GENERATION_MANIFEST_STATE_MISMATCH")


def _truncate_wal_checkpoint(conn: object) -> None:
    busy, frames, checkpointed = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if busy:
        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
    if frames >= 0 and checkpointed != frames:
        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")


def _checkpoint_working_sqlite(window: WorkingGenerationWindow) -> None:
    from persistent_local_index.indexer import _row_width_bytes

    spec = window.spec
    validate_manifest_compatibility(load_manifest(window.paths.manifest), spec)
    conn = connect_db(window.paths, _v2_write_permit=_V2_WRITE_PERMIT)
    try:
        _verify_generation_state(conn, spec)
        reconcile_vector_tail(
            window.paths, conn, _row_width_bytes(spec), _v2_write_permit=_V2_WRITE_PERMIT
        )
        _truncate_wal_checkpoint(conn)
    finally:
        conn.close()


def _verify_live_prior(
    prior_paths: GenerationPaths,
    spec: GenerationSpec,
    window: WorkingGenerationWindow,
    effective_base: str,
) -> None:
    from persistent_local_index.generation_provenance import verify_generation_attestation

    live_prior = verify_generation_attestation(prior_paths, effective_base)
    if live_prior.receipt.get("space_id") != spec.space_id:
        raise ValueError(
            f"SEMANTIC_SPACE_MISMATCH:space_id:expected={spec.space_id!r}:"
            f"existing={live_prior.receipt.get('space_id')!r}"
        )
    if window.base_receipt_sha256 is not None and live_prior.receipt_sha256 != window.base_receipt_sha256:
        raise ValueError("BASE_ATTESTATION_MISMATCH")


def _replace_with_rollback(source: Path, target: Path, backup: Path) -> None:
    os.replace(target, backup)
    try:
        os.replace(source, target)
    except BaseException:
        os.replace(backup, target)
        raise


def _swap_existing_target(
    window: WorkingGenerationWindow,
    target: Path,
    effective_base: str | None,
) -> Path:
    if not effective_base:
        raise ValueError("BASE_ATTESTATION_REQUIRED")
    prior_paths = generation_paths(target)
    with WriterLock.existing_exclusive(prior_paths.lock):
        _verify_live_prior(prior_paths, window.spec, window, effective_base)
        old_backup = window.workspace_root / ".replaced_prior"
        _replace_with_rollback(window.paths.root, target, old_backup)
    return old_backup


def _publish_sealed_generation(
    window: WorkingGenerationWindow,
    effective_base: str | None,
) -> Path | None:
    generations_dir = window.index_root / "generations"
    generations_dir.mkdir(parents=True, exist_ok=True)
    target = generations_dir / window.spec.generation_id
    with WriterLock.blocking_exclusive(generations_dir / ".creation.lock"):
        _reject_sibling_generation_with_other_space(generations_dir, window.spec)
        if target.exists():
            return _swap_existing_target(window, target, effective_base)
        if effective_base is not None:
            raise ValueError("BASE_ATTESTATION_TARGET_MISSING")
        os.replace(window.paths.root, target)
    return None


def _restore_marker_on_failure(window: WorkingGenerationWindow, marker_path: Path, saved_bytes: bytes) -> None:
    if window.paths.root.exists():
        make_tree_writable(window.paths.root)
        marker_path.write_bytes(saved_bytes)


def _cleanup_paths(*targets: Path | None) -> None:
    for target in targets:
        if target is not None and target.exists():
            make_tree_writable(target)
            shutil.rmtree(target, ignore_errors=True)


def _finalize_and_publish(
    window: WorkingGenerationWindow,
    session: object,
    effective_base: str | None,
) -> tuple[object, str, Path | None]:
    from persistent_local_index.generation_provenance import _canonical_digest, finalize_generation_receipt

    receipt = finalize_generation_receipt(
        window.paths, window.spec, session=session,
        revision=window.base_artifact_revision + 1,
        base_receipt_sha256=window.base_receipt_sha256,
        base_attestation_sha256=effective_base,
        execution_authorization_ref=window.execution_authorization_ref,
    )
    _, receipt_sha256 = _canonical_digest(asdict(receipt))
    mark_generation_artifacts_readonly(window.paths)
    old_backup = _publish_sealed_generation(window, effective_base)
    return receipt, receipt_sha256, old_backup


def _build_sealed_result(
    window: WorkingGenerationWindow,
    receipt: object,
    receipt_sha256: str,
) -> SealedWorkingGenerationResult:
    published_paths = generation_paths(window.index_root / "generations" / window.spec.generation_id)
    return SealedWorkingGenerationResult(
        generation_id=window.spec.generation_id, space_id=window.spec.space_id,
        paths=published_paths, receipt=receipt, receipt_sha256=receipt_sha256,
        artifact_revision=int(receipt.artifact_revision),
        committed_rows=int(receipt.committed_rows),
        committed_vector_bytes=int(receipt.committed_vector_bytes),
    )


def seal_working_generation(
    window: WorkingGenerationWindow,
    session: object,
    *,
    base_attestation_sha256: str | None = None,
) -> SealedWorkingGenerationResult:
    """Checkpoint SQLite, seal the v2 receipt once, mark artifacts read-only, and publish atomically."""
    require_open_working_window(window)
    validate_v2_working_session(window.spec, session)
    effective_base = _resolve_effective_base_attestation(window, base_attestation_sha256)

    marker_path = working_state_path(window.paths)
    saved_marker_bytes = marker_path.read_bytes()

    with WriterLock(window.paths.lock):
        _checkpoint_working_sqlite(window)
        marker_path.unlink()
        try:
            receipt, receipt_sha256, old_backup = _finalize_and_publish(window, session, effective_base)
        except BaseException:
            _restore_marker_on_failure(window, marker_path, saved_marker_bytes)
            raise

    _cleanup_paths(old_backup, window.workspace_root)
    return _build_sealed_result(window, receipt, receipt_sha256)
