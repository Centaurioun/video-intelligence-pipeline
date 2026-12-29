"""Fallback request contracts for installations without discovery_service."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from persistent_local_index.search import MetadataFilter

_FALLBACK_SAFE_ERROR_CODES = frozenset({
    "INDEX_DIR_MISSING",
    "INDEX_DIR_UNREADABLE",
    "INDEX_FILE_MISSING",
    "INDEX_FILE_UNREADABLE",
    "INDEX_NOT_DIRECTORY",
    "MANIFEST_MISSING",
    "GENERATION_NOT_FOUND",
    "ACTIVATION_CATALOG_CONTEXT_INCOMPLETE",
    "ACTIVATION_CATALOG_UNAVAILABLE",
    "ACTIVATION_RUNTIME_SPACE_MISMATCH",
    "ACTIVATION_SOURCE_MANIFEST_MISMATCH",
    "ACTIVE_CANDIDATE_UNAVAILABLE",
    "ATTESTED_QUERY_PATH_REQUIRED",
    "CHECKED_RUNTIME_REQUIRED",
    "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH",
    "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
    "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED",
    "DISCOVERY_CANDIDATE_IDENTITY_REQUIRED",
    "DISCOVERY_CANDIDATE_REVISION_REQUIRED",
    "DISCOVERY_CANDIDATE_GENERATION_REQUIRED",
    "DISCOVERY_CANDIDATE_SPACE_REQUIRED",
    "DISCOVERY_CANDIDATE_GENERATION_MISMATCH",
    "DISCOVERY_CANDIDATE_SPACE_MISMATCH",
    "DISCOVERY_CANDIDATE_OCCURRENCE_INVALID",
    "ENGINE_GENERATION_ID_MISSING",
    "ENGINE_QUERY_REQUIRED",
    "ENGINE_QUERY_RESULT_MISSING",
    "ENGINE_SPACE_ID_MISSING",
    "GENERATION_ATTESTATION_DIGEST_INVALID",
    "GENERATION_ATTESTATION_REQUIRED",
    "GENERATION_SCHEMA_UNSUPPORTED",
    "GENERATION_SEMANTIC_SPACE_MISMATCH",
    "SOURCE_PLAYBACK_UNAVAILABLE",
    "INDEX_ROOT_NOT_DIRECTORY",
    "INDEX_ROOT_SYMLINK_REFUSED",
    "INVALID_TOP_K",
    "INVALID_METADATA_FILTER",
    "INVALID_METADATA_FILTER_CODEC",
    "INVALID_METADATA_FILTER_MIN_WIDTH",
    "INVALID_METADATA_FILTER_MAX_WIDTH",
    "INVALID_METADATA_FILTER_MIN_HEIGHT",
    "INVALID_METADATA_FILTER_MAX_HEIGHT",
    "INVALID_METADATA_FILTER_STREAM_INDEX",
    "INVALID_METADATA_FILTER_WIDTH_RANGE",
    "INVALID_METADATA_FILTER_HEIGHT_RANGE",
    "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH",
    "NO_QUERIES",
    "OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST",
    "SEMANTIC_SPACE_REQUIRED",
    "SEMANTIC_SPACE_RUNTIME_MISMATCH",
    "SOURCE_OCCURRENCE_AMBIGUOUS",
    "SIMILARITY_SEED_UNAVAILABLE",
    "SIMILARITY_SEED_IDENTITY_MISMATCH",
    "SIMILARITY_MODE_INVALID",
    "SIMILARITY_OCCURRENCE_IDENTITY_UNAVAILABLE",
    "SIMILARITY_VIDEO_OCCURRENCE_AGGREGATION_UNAVAILABLE",
    "SIMILARITY_UNAVAILABLE",
})

_SAFE_ERROR_CODES = _FALLBACK_SAFE_ERROR_CODES

@dataclass(frozen=True)
class DiscoveryRequest:
    """Fallback request mirror when discovery_service is not mounted."""

    query: str
    top_k: int = 5
    metadata_filter: MetadataFilter | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError("DISCOVERY_QUERY_REQUIRED")
        if len(self.query) > 4096:
            raise ValueError("DISCOVERY_QUERY_TOO_LONG")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int):
            raise ValueError("INVALID_TOP_K")
        if not 1 <= self.top_k <= 100:
            raise ValueError("INVALID_TOP_K")
        if self.metadata_filter is not None and not isinstance(self.metadata_filter, MetadataFilter):
            raise ValueError("INVALID_METADATA_FILTER")

@dataclass(frozen=True)
class DiscoveryResult:
    """Fallback result mirror when discovery_service is not mounted."""

    status: str
    index_availability: str
    candidates: tuple[Any, ...] = ()
    error_code: str | None = None

class SimilarityMode(str, Enum):
    MOMENT = "MOMENT"
    VIDEO = "VIDEO"

@dataclass(frozen=True)
class SimilarityRequest:
    """Fallback similarity request mirror when discovery_service is not mounted."""

    candidate_ref: str
    mode: SimilarityMode
    top_k: int = 5

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_ref, str) or not self.candidate_ref.strip():
            raise ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        if not isinstance(self.mode, SimilarityMode):
            raise ValueError("SIMILARITY_MODE_INVALID")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or not 1 <= self.top_k <= 100:
            raise ValueError("INVALID_TOP_K")

def discover(*args: Any, **kwargs: Any) -> Any:
    from .discovery_service import discover as _discover_impl

    return _discover_impl(*args, **kwargs)

def discover_similar(*args: Any, **kwargs: Any) -> Any:
    from .discovery_service import discover_similar as _discover_similar_impl

    return _discover_similar_impl(*args, **kwargs)

def _resolve_candidate_reference(*args: Any, **kwargs: Any) -> Any:
    from .discovery_service import resolve_candidate_reference as _resolve_impl

    return _resolve_impl(*args, **kwargs)
