"""Index-root and generation-spec preflight helpers for multi-source retrieval."""
from __future__ import annotations

from pathlib import Path
import stat

from .semantic_index import SemanticIndexEngine, SemanticSpace


def resolve_index_root_path(index_root: str | Path) -> Path:
    """Resolve and validate ``index_root`` without following symlinks."""
    root_path = Path(index_root)
    try:
        root_lstat = root_path.lstat()
    except FileNotFoundError:
        return root_path
    if stat.S_ISLNK(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_SYMLINK_REFUSED")
    if not stat.S_ISDIR(root_lstat.st_mode):
        raise ValueError("INDEX_ROOT_NOT_DIRECTORY")
    return root_path


def _require_nonempty_engine_id(value: object, error_code: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(error_code)
    return value


def _validate_generation_schema(spec: object, expected_attestation_sha256: str | None) -> None:
    schema_version = getattr(spec, "schema_version", 1)
    if schema_version not in (1, 2):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    if schema_version == 2 and expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")


def resolve_generation_spec(
    engine: SemanticIndexEngine,
    semantic_space: SemanticSpace,
    generation_spec: object | None = None,
    expected_attestation_sha256: str | None = None,
) -> tuple[object, str, str]:
    """Build and validate the engine generation spec, returning ``(spec, generation_id, space_id)``."""
    spec = generation_spec or engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = _require_nonempty_engine_id(
        getattr(spec, "generation_id", None), "ENGINE_GENERATION_ID_MISSING"
    )
    space_id = _require_nonempty_engine_id(
        getattr(spec, "space_id", None), "ENGINE_SPACE_ID_MISSING"
    )
    _validate_generation_schema(spec, expected_attestation_sha256)
    return spec, generation_id, space_id
