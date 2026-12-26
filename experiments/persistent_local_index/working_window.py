"""Working-window v2 lifecycle operations (open, append, remove, abort)."""

from __future__ import annotations

import os
import shutil
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.siglip2_native import (
    authentic_session_matches_space,
    is_loader_issued_authentic_session,
)
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    _V2_WRITE_PERMIT,
    _reject_sibling_generation_with_other_space,
    connect_db,
    generation_paths,
    load_manifest,
    open_or_create_generation,
    validate_manifest_compatibility,
)
from persistent_local_index.working_window_state import (
    GENERATION_STATE_UNSEALED_WORKING,
    WORKING_GENERATIONS_DIRNAME,
    WorkingStateMetadata,
    make_tree_writable,
    read_working_state,
    write_working_state,
)


@dataclass(frozen=True)
class WorkingGenerationWindow:
    """Isolated UNSEALED_WORKING staging workspace for schema v2 batch appends."""

    window_id: str
    index_root: Path
    workspace_root: Path
    paths: GenerationPaths
    spec: GenerationSpec
    lifecycle_state: str
    base_attestation_sha256: str | None
    base_receipt_sha256: str | None
    base_artifact_revision: int
    execution_authorization_ref: str


@dataclass(frozen=True)
class SealedWorkingGenerationResult:
    """Result returned after checkpoint sealing and atomic v2 publication."""

    generation_id: str
    space_id: str
    paths: GenerationPaths
    receipt: object
    receipt_sha256: str
    artifact_revision: int
    committed_rows: int
    committed_vector_bytes: int


def validate_v2_working_session(spec: GenerationSpec, session: object) -> None:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("WORKING_WINDOW_REQUIRES_SCHEMA_V2")
    if not is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")


def _validate_execution_auth_ref(execution_authorization_ref: object) -> None:
    if not isinstance(execution_authorization_ref, str) or not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")


def _copy_required_artifacts(source: GenerationPaths, destination: GenerationPaths) -> None:
    for filename in ("manifest.json", "index.sqlite", "vectors.f32"):
        src_file = source.root / filename
        if not src_file.is_file():
            raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{filename}")
        dst_file = destination.root / filename
        shutil.copy2(src_file, dst_file)
        os.chmod(dst_file, 0o644)


def _copy_thumbs_dir(source_thumbs: Path, destination_thumbs: Path) -> None:
    if not source_thumbs.is_dir():
        return
    for thumb in source_thumbs.iterdir():
        if thumb.is_file() and not thumb.is_symlink():
            dst_thumb = destination_thumbs / thumb.name
            shutil.copy2(thumb, dst_thumb)
            os.chmod(dst_thumb, 0o644)


def _copy_sealed_generation_to_working(source: GenerationPaths, destination: GenerationPaths) -> None:
    """Copy a verified sealed v2 generation into an isolated writable working directory."""
    destination.root.mkdir(parents=True, exist_ok=True)
    destination.thumbs.mkdir(parents=True, exist_ok=True)
    destination.staging.mkdir(parents=True, exist_ok=True)
    _copy_required_artifacts(source, destination)
    _copy_thumbs_dir(source.thumbs, destination.thumbs)
    src_provenance = source.root / "provenance"
    if src_provenance.is_dir():
        shutil.copytree(src_provenance, destination.root / "provenance", symlinks=False)
    destination.lock.touch(exist_ok=True)
    os.chmod(destination.lock, 0o644)


def _verify_and_copy_prior(
    prior_paths: GenerationPaths,
    working_paths: GenerationPaths,
    spec: GenerationSpec,
    base_attestation_sha256: str,
) -> tuple[str, int]:
    from persistent_local_index.generation_provenance import verify_generation_attestation

    verified = verify_generation_attestation(prior_paths, base_attestation_sha256)
    if verified.receipt.get("space_id") != spec.space_id:
        raise ValueError(
            f"SEMANTIC_SPACE_MISMATCH:space_id:expected={spec.space_id!r}:"
            f"existing={verified.receipt.get('space_id')!r}"
        )
    validate_manifest_compatibility(load_manifest(prior_paths.manifest), spec)
    _copy_sealed_generation_to_working(prior_paths, working_paths)
    return verified.receipt_sha256, int(verified.receipt["artifact_revision"])


def _seed_from_prior_generation(
    prior_target: Path,
    working_paths: GenerationPaths,
    spec: GenerationSpec,
    base_attestation_sha256: str | None,
) -> tuple[str, int]:
    if not (prior_target / "manifest.json").is_file():
        raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
    if not base_attestation_sha256:
        raise ValueError("BASE_ATTESTATION_REQUIRED")
    prior_paths = generation_paths(prior_target)
    with WriterLock.existing_shared(prior_target.parent / ".creation.lock"):
        with WriterLock.existing_shared(prior_paths.lock):
            return _verify_and_copy_prior(prior_paths, working_paths, spec, base_attestation_sha256)


def _cleanup_workspace_dir(workspace_root: Path) -> None:
    if workspace_root.exists():
        make_tree_writable(workspace_root)
        shutil.rmtree(workspace_root, ignore_errors=True)


def _initialize_working_workspace(
    generations_dir: Path,
    workspace_root: Path,
    spec: GenerationSpec,
    base_attestation_sha256: str | None,
) -> tuple[GenerationPaths, str | None, int]:
    prior_target = generations_dir / spec.generation_id
    working_paths = generation_paths(workspace_root / "generations" / spec.generation_id)
    if prior_target.exists():
        receipt_sha, revision = _seed_from_prior_generation(
            prior_target, working_paths, spec, base_attestation_sha256
        )
        return working_paths, receipt_sha, revision
    if base_attestation_sha256 is not None:
        raise ValueError("BASE_ATTESTATION_UNEXPECTED_FOR_NEW_GENERATION")
    created = open_or_create_generation(workspace_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    return created, None, 0


_OPEN_OPTION_KEYS = frozenset({"base_attestation_sha256", "execution_authorization_ref"})


def _parse_open_options(options: dict[str, object]) -> tuple[str | None, str]:
    unknown = sorted(set(options) - _OPEN_OPTION_KEYS)
    if unknown:
        raise TypeError(f"open_working_generation() got unexpected keyword argument(s): {', '.join(unknown)}")
    base_attestation_sha256 = options.get("base_attestation_sha256")
    execution_authorization_ref = options.get("execution_authorization_ref")
    _validate_execution_auth_ref(execution_authorization_ref)
    return (
        None if base_attestation_sha256 is None else str(base_attestation_sha256),
        str(execution_authorization_ref),
    )


def open_working_generation(
    index_root: Path,
    spec: GenerationSpec,
    session: object,
    **options: object,
) -> WorkingGenerationWindow:
    """Open an isolated UNSEALED_WORKING v2 generation without holding .creation.lock across ingest.

    Keyword options:
        base_attestation_sha256: Optional prior sealed review attestation SHA-256.
        execution_authorization_ref: Required non-empty authorization reference.
    """
    validate_v2_working_session(spec, session)
    base_attestation_sha256, execution_authorization_ref = _parse_open_options(options)

    root = Path(index_root)
    generations_dir = root / "generations"
    _reject_sibling_generation_with_other_space(generations_dir, spec)
    window_id = f"{spec.generation_id[:16]}-{uuid.uuid4().hex[:12]}"
    workspace_root = root / WORKING_GENERATIONS_DIRNAME / window_id

    try:
        working_paths, base_receipt_sha256, base_artifact_revision = _initialize_working_workspace(
            generations_dir, workspace_root, spec, base_attestation_sha256
        )
        (workspace_root / "generations" / ".creation.lock").touch(exist_ok=True)
        write_working_state(
            working_paths,
            spec,
            WorkingStateMetadata(
                window_id=window_id,
                base_receipt_sha256=base_receipt_sha256,
                base_attestation_sha256=base_attestation_sha256,
                base_artifact_revision=base_artifact_revision,
            ),
        )
    except BaseException:
        _cleanup_workspace_dir(workspace_root)
        raise

    return WorkingGenerationWindow(
        window_id=window_id, index_root=root, workspace_root=workspace_root,
        paths=working_paths, spec=spec, lifecycle_state=GENERATION_STATE_UNSEALED_WORKING,
        base_attestation_sha256=base_attestation_sha256, base_receipt_sha256=base_receipt_sha256,
        base_artifact_revision=base_artifact_revision,
        execution_authorization_ref=execution_authorization_ref,
    )


def _check_working_state_identity(state: dict[str, object], spec: GenerationSpec) -> None:
    if state.get("generation_id") != spec.generation_id:
        raise ValueError("WORKING_WINDOW_IDENTITY_MISMATCH")
    if state.get("space_id") != spec.space_id:
        raise ValueError("WORKING_WINDOW_IDENTITY_MISMATCH")


def require_open_working_window(window: WorkingGenerationWindow) -> dict[str, object]:
    if not isinstance(window, WorkingGenerationWindow):
        raise TypeError("window must be WorkingGenerationWindow")
    if window.lifecycle_state != GENERATION_STATE_UNSEALED_WORKING:
        raise ValueError("WORKING_WINDOW_NOT_OPEN")
    state = read_working_state(window.paths)
    if state is None or state.get("lifecycle_state") != GENERATION_STATE_UNSEALED_WORKING:
        raise ValueError("WORKING_WINDOW_NOT_OPEN")
    _check_working_state_identity(state, window.spec)
    return state


def append_source_to_working_generation(
    window: WorkingGenerationWindow,
    video: Path,
    session: object,
) -> object:
    """Append one source into an isolated UNSEALED_WORKING window without sealing or global locking."""
    from persistent_local_index.indexer import index_one_source

    require_open_working_window(window)
    validate_v2_working_session(window.spec, session)
    with WriterLock(window.paths.lock):
        return index_one_source(
            video, window.paths, window.spec, session.embed_images,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )


def _supersede_if_unreferenced(conn: sqlite3.Connection, source_sha256: str) -> bool:
    remaining = conn.execute(
        "SELECT 1 FROM source_locations WHERE source_sha256=? LIMIT 1", (source_sha256,)
    ).fetchone()
    if remaining is not None:
        return False
    obj = conn.execute(
        "SELECT state FROM source_objects WHERE source_sha256=?", (source_sha256,)
    ).fetchone()
    if obj is None or obj["state"] != "COMPLETE":
        return False
    conn.execute(
        "UPDATE source_objects SET state='SUPERSEDED', active=0 "
        "WHERE source_sha256=? AND state='COMPLETE'",
        (source_sha256,),
    )
    conn.execute("UPDATE samples SET active=0 WHERE source_sha256=?", (source_sha256,))
    return True


def _remove_location_in_db(conn: sqlite3.Connection, source_path: Path) -> object:
    from persistent_local_index.indexer import LocationRemovalResult

    with conn:
        location = conn.execute(
            "SELECT source_sha256 FROM source_locations WHERE path=?", (str(source_path),)
        ).fetchone()
        if location is None:
            return LocationRemovalResult(source_path, False, None, False)
        source_sha256 = str(location["source_sha256"])
        conn.execute("DELETE FROM source_locations WHERE path=?", (str(source_path),))
        superseded = _supersede_if_unreferenced(conn, source_sha256)
    return LocationRemovalResult(source_path, True, source_sha256, superseded)


def remove_source_location_from_working_generation(
    window: WorkingGenerationWindow,
    source_path: Path,
) -> object:
    """Remove an exact stored path association inside an UNSEALED_WORKING window."""
    require_open_working_window(window)
    resolved_path = Path(source_path)
    with WriterLock(window.paths.lock):
        conn = connect_db(window.paths, _v2_write_permit=_V2_WRITE_PERMIT)
        try:
            return _remove_location_in_db(conn, resolved_path)
        finally:
            conn.close()


def abort_working_generation(window: WorkingGenerationWindow) -> None:
    """Discard an unsealed working window without modifying the active sealed generation."""
    if not isinstance(window, WorkingGenerationWindow):
        raise TypeError("window must be WorkingGenerationWindow")
    _cleanup_workspace_dir(window.workspace_root)
