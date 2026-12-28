"""Input, generation, and hit-timing validation helpers for multi-source retrieval."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import math
from pathlib import Path
import stat
from typing import Any

from . import local_semantic
from ._query_v2_contract import validate_thumbnail_status
from .semantic_index import SemanticIndexEngine, SemanticSpace


@dataclass(frozen=True)
class ValidatedHitTiming:
    """Validated numeric timing and ranking fields for one semantic hit."""

    rank: int
    score: float
    pts: int
    tb_num: int
    tb_den: int
    row_id: int | None


_THUMBNAIL_ERROR_MAP = {
    "THUMBNAIL_STATUS_INVALID": "MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID",
    "THUMBNAIL_PATH_REQUIRED_FOR_PRESENT": "MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED",
    "THUMBNAIL_PATH_MUST_BE_NONE": "MULTI_SOURCE_HIT_THUMBNAIL_STATE_CONFLICT",
}


def hit_thumbnail(hit: Any) -> tuple[str, str | None]:
    try:
        return validate_thumbnail_status(
            getattr(hit, "thumbnail_status", "NOT_OBSERVED"),
            getattr(hit, "thumbnail_path", None),
        )
    except ValueError as exc:
        mapped = _THUMBNAIL_ERROR_MAP.get(str(exc))
        if mapped is not None:
            raise ValueError(mapped) from exc
        raise


def is_valid_int(value: Any, *, exact_type: bool) -> bool:
    if exact_type:
        return type(value) is int
    return isinstance(value, int) and not isinstance(value, bool)


def require_int(value: Any, *, exact_type: bool, minimum: int | None = None) -> int:
    if not is_valid_int(value, exact_type=exact_type):
        raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
    if minimum is not None and value < minimum:
        raise ValueError("MULTI_SOURCE_HIT_LOCATOR_INVALID")
    return value


def require_non_empty_str(value: Any, error_code: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(error_code)
    return value


def _is_blank_query(text: Any) -> bool:
    return not isinstance(text, str) or not text.strip()


def validate_runtime_space(runtime: Any, semantic_space: Any) -> None:
    if not isinstance(runtime, local_semantic.CheckedLocalSemanticRuntime):
        raise ValueError("CHECKED_RUNTIME_REQUIRED")
    if not isinstance(semantic_space, SemanticSpace):
        raise ValueError("SEMANTIC_SPACE_REQUIRED")
    if semantic_space != runtime.semantic_space:
        raise ValueError("SEMANTIC_SPACE_RUNTIME_MISMATCH")


def validate_retrieval_inputs(
    runtime: Any,
    semantic_space: Any,
    allow_multi: Any,
    top_k: Any,
) -> None:
    if not isinstance(allow_multi, bool):
        raise TypeError("allow_verified_multi_occurrence_attribution must be bool")
    validate_runtime_space(runtime, semantic_space)
    if not is_valid_int(top_k, exact_type=False) or top_k < 1:
        raise ValueError("INVALID_TOP_K")


def normalize_query_texts(query: str | Sequence[str]) -> list[str]:
    texts = [query] if isinstance(query, str) else list(query)
    if not texts:
        raise ValueError("NO_QUERIES")
    for text in texts:
        if _is_blank_query(text):
            raise ValueError("NO_QUERIES")
    return texts


def require_query_engine(engine: Any) -> None:
    if not callable(getattr(engine, "build_generation_spec", None)):
        raise ValueError("ENGINE_QUERY_REQUIRED")


def validate_index_root(index_root: str | Path) -> Path:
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


def resolve_generation_spec(
    engine: SemanticIndexEngine,
    semantic_space: SemanticSpace,
    *,
    generation_spec: object | None = None,
    expected_attestation_sha256: str | None = None,
) -> tuple[Any, str, str]:
    spec = generation_spec or engine.build_generation_spec(semantic_space)
    if getattr(spec, "space", None) != semantic_space:
        raise ValueError("GENERATION_SEMANTIC_SPACE_MISMATCH")
    generation_id = require_non_empty_str(
        getattr(spec, "generation_id", None), "ENGINE_GENERATION_ID_MISSING"
    )
    space_id = require_non_empty_str(
        getattr(spec, "space_id", None), "ENGINE_SPACE_ID_MISSING"
    )
    schema_version = getattr(spec, "schema_version", 1)
    if schema_version not in (1, 2):
        raise ValueError("GENERATION_SCHEMA_UNSUPPORTED")
    if schema_version == 2 and expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    return spec, generation_id, space_id


def validate_hit_score(hit: object) -> float:
    score = getattr(hit, "score", None)
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    if not math.isfinite(score):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    return float(score)


def validate_hit_timing(hit: object, *, require_row_id: bool) -> ValidatedHitTiming:
    score = validate_hit_score(hit)
    rank = require_int(getattr(hit, "rank", None), exact_type=require_row_id, minimum=1)
    pts = require_int(getattr(hit, "pts", None), exact_type=require_row_id)
    tb_num = require_int(getattr(hit, "timebase_num", None), exact_type=require_row_id, minimum=1)
    tb_den = require_int(getattr(hit, "timebase_den", None), exact_type=require_row_id, minimum=1)
    raw_row_id = getattr(hit, "row_id", None)
    if raw_row_id is None and not require_row_id:
        row_id = None
    else:
        row_id = require_int(raw_row_id, exact_type=True, minimum=0)
    return ValidatedHitTiming(
        rank=rank,
        score=score,
        pts=pts,
        tb_num=tb_num,
        tb_den=tb_den,
        row_id=row_id,
    )
