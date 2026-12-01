"""Thin shared discovery boundary over the existing multi-source retriever.

External callers provide only search intent and a result bound. Index, manifest,
runtime, generation attestation and occurrence policy remain internal inputs.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
import secrets
from threading import RLock
from typing import TYPE_CHECKING, Literal, Mapping, Sequence

if TYPE_CHECKING:
    from gate0.inventory import InventoryPayload
    from .local_semantic import CheckedLocalSemanticRuntime
    from .semantic_index import SemanticIndexEngine, SemanticSpace
    from .source_adapter import MultiSourceManifest

MAX_DISCOVERY_TOP_K = 100
MAX_DISCOVERY_QUERY_CHARS = 4096
_AVAILABILITY_STATES = frozenset({"AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"})
_INDEX_UNAVAILABLE_CODES = frozenset({
    "INDEX_DIR_MISSING",
    "INDEX_DIR_UNREADABLE",
    "INDEX_FILE_MISSING",
    "INDEX_FILE_UNREADABLE",
    "INDEX_NOT_DIRECTORY",
    "MANIFEST_MISSING",
    "GENERATION_NOT_FOUND",
})
_SAFE_ERROR_CODES = _INDEX_UNAVAILABLE_CODES | frozenset({
    "ATTESTED_QUERY_PATH_REQUIRED",
    "CHECKED_RUNTIME_REQUIRED",
    "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH",
    "DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION",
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
    "INDEX_ROOT_NOT_DIRECTORY",
    "INDEX_ROOT_SYMLINK_REFUSED",
    "INVALID_TOP_K",
    "MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH",
    "NO_QUERIES",
    "OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST",
    "SEMANTIC_SPACE_REQUIRED",
    "SEMANTIC_SPACE_RUNTIME_MISMATCH",
    "SOURCE_OCCURRENCE_AMBIGUOUS",
})


@dataclass(frozen=True)
class DiscoveryRequest:
    """User-controlled search input; contains no index or filesystem locator."""

    query: str
    top_k: int = 5

    def __post_init__(self) -> None:
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError("DISCOVERY_QUERY_REQUIRED")
        if len(self.query) > MAX_DISCOVERY_QUERY_CHARS:
            raise ValueError("DISCOVERY_QUERY_TOO_LONG")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int):
            raise ValueError("INVALID_TOP_K")
        if not 1 <= self.top_k <= MAX_DISCOVERY_TOP_K:
            raise ValueError("INVALID_TOP_K")


@dataclass(frozen=True)
class _CandidateReferenceBinding:
    candidate: object = field(repr=False)
    public_candidate: "DiscoveryCandidate" = field(repr=False)
    generation_id: str
    semantic_space_id: str
    source_revision_id: str
    source_occurrence_id: str | None


class DiscoveryReferenceStore:
    """Per-context store; refs live until context disposal, clear(), or eviction."""

    def __init__(self, max_candidates: int = MAX_DISCOVERY_TOP_K) -> None:
        if type(max_candidates) is not int or max_candidates < 1:
            raise ValueError("INVALID_DISCOVERY_REFERENCE_LIMIT")
        self._max_candidates = max_candidates
        self._bindings: OrderedDict[str, _CandidateReferenceBinding] = OrderedDict()
        self._scope: tuple[object, ...] | None = None
        self._lock = RLock()

    def activate_scope(self, scope: tuple[object, ...]) -> None:
        with self._lock:
            if self._scope != scope:
                self._bindings.clear()
                self._scope = scope

    def is_scope_active(self, scope: tuple[object, ...]) -> bool:
        with self._lock:
            return self._scope == scope

    def register(
        self,
        candidate_ref: str,
        binding: _CandidateReferenceBinding,
        *,
        scope: tuple[object, ...],
    ) -> bool:
        with self._lock:
            if self._scope != scope:
                return False
            self._bindings[candidate_ref] = binding
            self._bindings.move_to_end(candidate_ref)
            while len(self._bindings) > self._max_candidates:
                self._bindings.popitem(last=False)
            return True

    def resolve(
        self, candidate_ref: str, *, scope: tuple[object, ...]
    ) -> _CandidateReferenceBinding:
        if not isinstance(candidate_ref, str) or not candidate_ref or len(candidate_ref) > 128:
            raise ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        with self._lock:
            if self._scope != scope:
                raise ValueError("DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION")
            binding = self._bindings.get(candidate_ref)
        if binding is None:
            raise ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        return binding

    def clear(self) -> None:
        with self._lock:
            self._bindings.clear()


@dataclass(frozen=True)
class DiscoveryExecutionContext:
    """Trusted local execution inputs kept separate from the public request."""

    index_root: Path
    manifest: "MultiSourceManifest"
    runtime: "CheckedLocalSemanticRuntime"
    semantic_space: "SemanticSpace"
    engine: "SemanticIndexEngine"
    expected_attestation_sha256: str | None = None
    allow_verified_multi_occurrence_attribution: bool = False
    inventory_payloads: Sequence["InventoryPayload"] = ()
    source_manifest_paths: Sequence[str | Path] = ()
    allowed_inventory_root: str | Path | None = None
    source_availability_by_revision: Mapping[str, str] = field(default_factory=dict)
    reference_store: DiscoveryReferenceStore = field(
        default_factory=DiscoveryReferenceStore, repr=False, compare=False
    )
    _reference_scope_id: str = field(
        default_factory=lambda: secrets.token_urlsafe(24), repr=False, compare=False
    )


@dataclass(frozen=True)
class DiscoveryCandidate:
    """Path-free candidate view suitable for a shared search response."""

    candidate_ref: str
    generation_ref: str
    semantic_space_ref: str
    source_revision_ref: str
    source_occurrence_ref: str | None
    query: str
    rank: int
    score: float
    candidate_type: str
    evidence_class: str
    binding_eligible: bool
    source_sample_pts: int
    source_timebase_num: int
    source_timebase_den: int
    selected_stream_index: int | None
    stream_attribution_state: str
    occurrence_identity_state: str
    source_availability: str
    preview_availability: str
    interval_availability: str = "UNAVAILABLE"


@dataclass(frozen=True)
class DiscoveryResult:
    """Safe result envelope; index identity and private locators stay internal."""

    status: Literal["OK", "NO_MATCH", "UNAVAILABLE", "ERROR"]
    index_availability: Literal["AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"]
    candidates: tuple[DiscoveryCandidate, ...]
    error_code: str | None = None


def _availability(value: object) -> str:
    if not isinstance(value, str) or value not in _AVAILABILITY_STATES:
        raise ValueError("INVALID_DISCOVERY_AVAILABILITY")
    return str(value)


def _preview_availability(candidate: object) -> str:
    status = getattr(candidate, "thumbnail_status", None)
    if status == "PRESENT":
        return "AVAILABLE"
    if status == "MISSING":
        return "UNAVAILABLE"
    return "NOT_OBSERVED"


def _identity_ref(
    identity_refs: dict[tuple[str, str], str], kind: str, value: object
) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError("DISCOVERY_CANDIDATE_IDENTITY_REQUIRED")
    key = (kind, value)
    if key not in identity_refs:
        identity_refs[key] = secrets.token_urlsafe(24)
    return identity_refs[key]


def _public_candidate(
    candidate: object,
    *,
    rank: int,
    context: DiscoveryExecutionContext,
    identity_refs: dict[tuple[str, str], str],
    expected_generation_id: str,
    expected_space_id: str,
) -> DiscoveryCandidate:
    revision_id = getattr(candidate, "revision_id", None)
    if not isinstance(revision_id, str) or not revision_id:
        raise ValueError("DISCOVERY_CANDIDATE_REVISION_REQUIRED")
    generation_id = getattr(candidate, "generation_id", None)
    space_id = getattr(candidate, "space_id", None)
    if not isinstance(generation_id, str) or not generation_id:
        raise ValueError("DISCOVERY_CANDIDATE_GENERATION_REQUIRED")
    if not isinstance(space_id, str) or not space_id:
        raise ValueError("DISCOVERY_CANDIDATE_SPACE_REQUIRED")
    if generation_id != expected_generation_id:
        raise ValueError("DISCOVERY_CANDIDATE_GENERATION_MISMATCH")
    if space_id != expected_space_id:
        raise ValueError("DISCOVERY_CANDIDATE_SPACE_MISMATCH")
    occurrence_id = getattr(candidate, "occurrence_id", None)
    if occurrence_id is not None and (not isinstance(occurrence_id, str) or not occurrence_id):
        raise ValueError("DISCOVERY_CANDIDATE_OCCURRENCE_INVALID")
    candidate_ref = secrets.token_urlsafe(24)
    source_state = _availability(
        context.source_availability_by_revision.get(revision_id, "NOT_OBSERVED")
    )
    return DiscoveryCandidate(
        candidate_ref=candidate_ref,
        generation_ref=_identity_ref(identity_refs, "generation", generation_id),
        semantic_space_ref=_identity_ref(identity_refs, "space", space_id),
        source_revision_ref=_identity_ref(identity_refs, "revision", revision_id),
        source_occurrence_ref=_identity_ref(identity_refs, "occurrence", occurrence_id),
        query=candidate.query,
        rank=rank,
        score=candidate.score,
        candidate_type=candidate.candidate_type,
        evidence_class=candidate.evidence_class,
        binding_eligible=candidate.binding_eligible,
        source_sample_pts=candidate.source_sample_pts,
        source_timebase_num=candidate.source_timebase_num,
        source_timebase_den=candidate.source_timebase_den,
        selected_stream_index=candidate.selected_stream_index,
        stream_attribution_state=candidate.stream_attribution_state,
        occurrence_identity_state=candidate.occurrence_identity_state,
        source_availability=source_state,
        preview_availability=_preview_availability(candidate),
    )


def _retrieve_multi_source(*args, **kwargs):
    from .multi_source_retrieval import retrieve_multi_source

    return retrieve_multi_source(*args, **kwargs)


def _resolve_candidate_reference(
    context: DiscoveryExecutionContext, candidate_ref: str
) -> _CandidateReferenceBinding:
    """Resolve only inside the trusted local context; never expose this binding directly."""
    if not isinstance(context, DiscoveryExecutionContext):
        raise TypeError("DISCOVERY_EXECUTION_CONTEXT_REQUIRED")
    spec = context.engine.build_generation_spec(context.semantic_space)
    reference_scope = _reference_scope(context, spec)
    context.reference_store.activate_scope(reference_scope)
    binding = context.reference_store.resolve(candidate_ref, scope=reference_scope)
    if not context.reference_store.is_scope_active(reference_scope):
        raise ValueError("DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION")
    return binding


def _reference_scope(
    context: DiscoveryExecutionContext, spec: object
) -> tuple[object, ...]:
    return (
        context._reference_scope_id,
        context.index_root,
        getattr(context.manifest, "manifest_digest", None),
        getattr(spec, "generation_id", None),
        getattr(spec, "space_id", None),
        context.expected_attestation_sha256,
    )


def _error_code(error: Exception) -> str:
    first = str(error).partition(":")[0]
    if first in _SAFE_ERROR_CODES:
        return first
    return "DISCOVERY_FAILED"


def discover(
    request: DiscoveryRequest, *, context: DiscoveryExecutionContext
) -> DiscoveryResult:
    """Run the canonical retriever and return bounded, path-free candidates."""
    if not isinstance(request, DiscoveryRequest):
        raise TypeError("DISCOVERY_REQUEST_REQUIRED")
    if not isinstance(context, DiscoveryExecutionContext):
        raise TypeError("DISCOVERY_EXECUTION_CONTEXT_REQUIRED")
    try:
        return _discover(request, context=context)
    except Exception as exc:
        code = _error_code(exc)
        if code in _INDEX_UNAVAILABLE_CODES:
            return DiscoveryResult("UNAVAILABLE", "UNAVAILABLE", (), code)
        if isinstance(exc, OSError):
            return DiscoveryResult(
                "UNAVAILABLE", "NOT_OBSERVED", (), "DISCOVERY_STORAGE_UNAVAILABLE"
            )
        return DiscoveryResult("ERROR", "NOT_OBSERVED", (), code)


def _discover(
    request: DiscoveryRequest, *, context: DiscoveryExecutionContext
) -> DiscoveryResult:
    spec = context.engine.build_generation_spec(context.semantic_space)
    if getattr(spec, "schema_version", None) == 2 and context.expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
    reference_scope = _reference_scope(context, spec)
    context.reference_store.activate_scope(reference_scope)
    raw = _retrieve_multi_source(
        context.index_root,
        context.manifest,
        request.query,
        runtime=context.runtime,
        semantic_space=context.semantic_space,
        engine=context.engine,
        top_k=request.top_k,
        allow_verified_multi_occurrence_attribution=(
            context.allow_verified_multi_occurrence_attribution
        ),
        inventory_payloads=context.inventory_payloads,
        source_manifest_paths=context.source_manifest_paths,
        allowed_inventory_root=context.allowed_inventory_root,
        expected_attestation_sha256=context.expected_attestation_sha256,
    )
    if not context.reference_store.is_scope_active(reference_scope):
        return DiscoveryResult(
            "ERROR", "NOT_OBSERVED", (), "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH"
        )
    selected = tuple(raw.candidates[:request.top_k])
    identity_refs: dict[tuple[str, str], str] = {}
    candidates = tuple(
        _public_candidate(
            candidate,
            rank=rank,
            context=context,
            identity_refs=identity_refs,
            expected_generation_id=spec.generation_id,
            expected_space_id=spec.space_id,
        )
        for rank, candidate in enumerate(selected, start=1)
    )
    for internal, public in zip(selected, candidates):
        registered = context.reference_store.register(
            public.candidate_ref,
            _CandidateReferenceBinding(
                candidate=internal,
                public_candidate=public,
                generation_id=internal.generation_id,
                semantic_space_id=internal.space_id,
                source_revision_id=internal.revision_id,
                source_occurrence_id=internal.occurrence_id,
            ),
            scope=reference_scope,
        )
        if not registered:
            return DiscoveryResult(
                "ERROR", "NOT_OBSERVED", (), "DISCOVERY_CONTEXT_CHANGED_DURING_SEARCH"
            )
    return DiscoveryResult(
        status="OK" if candidates else "NO_MATCH",
        index_availability="AVAILABLE",
        candidates=candidates,
    )


__all__ = [
    "MAX_DISCOVERY_TOP_K",
    "MAX_DISCOVERY_QUERY_CHARS",
    "DiscoveryRequest",
    "DiscoveryReferenceStore",
    "DiscoveryExecutionContext",
    "DiscoveryCandidate",
    "DiscoveryResult",
    "discover",
]

