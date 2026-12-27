"""Thin shared discovery boundary over the existing multi-source retriever.

External callers provide only search intent and a result bound. Index, manifest,
runtime, generation attestation and occurrence policy remain internal inputs.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field, replace
from contextlib import contextmanager
from enum import Enum
from pathlib import Path
import secrets
from threading import RLock
from typing import TYPE_CHECKING, Callable, Iterator, Literal, Mapping, Sequence
from persistent_local_index.search import MetadataFilter

if TYPE_CHECKING:
    from gate0.inventory import InventoryPayload
    from .local_semantic import CheckedLocalSemanticRuntime
    from .semantic_index import SimilaritySemanticIndexEngine, SemanticSpace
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


@dataclass(frozen=True)
class DiscoveryRequest:
    """User-controlled search input; contains no index or filesystem locator."""

    query: str
    top_k: int = 5
    metadata_filter: MetadataFilter | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError("DISCOVERY_QUERY_REQUIRED")
        if len(self.query) > MAX_DISCOVERY_QUERY_CHARS:
            raise ValueError("DISCOVERY_QUERY_TOO_LONG")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int):
            raise ValueError("INVALID_TOP_K")
        if not 1 <= self.top_k <= MAX_DISCOVERY_TOP_K:
            raise ValueError("INVALID_TOP_K")
        if self.metadata_filter is not None and not isinstance(self.metadata_filter, MetadataFilter):
            raise ValueError("INVALID_METADATA_FILTER")


class SimilarityMode(str, Enum):
    MOMENT = "MOMENT"
    VIDEO = "VIDEO"


@dataclass(frozen=True)
class SimilarityRequest:
    candidate_ref: str
    mode: SimilarityMode
    top_k: int = 5

    def __post_init__(self) -> None:
        if not isinstance(self.candidate_ref, str) or not self.candidate_ref:
            raise ValueError("DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED")
        if not isinstance(self.mode, SimilarityMode):
            raise ValueError("SIMILARITY_MODE_INVALID")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int) or not 1 <= self.top_k <= MAX_DISCOVERY_TOP_K:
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

    @property
    def capacity(self) -> int:
        return self._max_candidates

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
    engine: "SimilaritySemanticIndexEngine"
    expected_attestation_sha256: str | None = None
    allow_verified_multi_occurrence_attribution: bool = False
    inventory_payloads: Sequence["InventoryPayload"] = ()
    source_manifest_paths: Sequence[str | Path] = ()
    allowed_inventory_root: str | Path | None = None
    source_availability_by_revision: Mapping[str, str] = field(default_factory=dict)
    source_playback_policy_resolver: Callable[[str], object | None] | None = field(
        default=None, repr=False, compare=False
    )
    source_playback_egress_manifest_digest: str | None = None
    preview_cache_root: Path | None = None
    activation_catalog: object | None = field(default=None, repr=False, compare=False)
    activation_slot_id: str | None = None
    activation_runtime_resolver: Callable[[object], object] | None = field(
        default=None, repr=False, compare=False
    )
    active_generation_spec: object | None = field(default=None, repr=False, compare=False)
    expected_point_revision_id: str | None = None
    activation_epoch: int | None = None
    point_metadata_snapshot: object | None = field(default=None, repr=False, compare=False)
    expected_point_snapshot_sha256: str | None = None
    derived_storage_root: Path | None = None
    point_sidecar_path: Path | None = None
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
    query: str | None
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
    interval_start_pts: int | None = None
    interval_end_pts_exclusive: int | None = None
    interval_timebase_num: int | None = None
    interval_timebase_den: int | None = None
    interval_provenance: str | None = None


@dataclass(frozen=True)
class DiscoveryResult:
    """Safe result envelope; index identity and private locators stay internal."""

    status: Literal["OK", "NO_MATCH", "UNAVAILABLE", "ERROR"]
    index_availability: Literal["AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"]
    candidates: tuple[DiscoveryCandidate, ...]
    error_code: str | None = None
    operation: Literal["DISCOVERY", "SIMILARITY"] = "DISCOVERY"
    similarity_mode: str | None = None
    similarity_description: str | None = None
    seed_candidate_ref: str | None = None
    metadata_filter_state: Literal["COMPLETE", "PARTIAL", "NOT_APPLICABLE"] = "NOT_APPLICABLE"
    metadata_unknown_rows: int = 0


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


def _observe_candidate_source_availability(
    context: DiscoveryExecutionContext, candidate: object, revision_id: str,
) -> str:
    if revision_id in context.source_availability_by_revision:
        return _availability(context.source_availability_by_revision[revision_id])
    policy_resolver = context.source_playback_policy_resolver
    egress_digest = context.source_playback_egress_manifest_digest
    if policy_resolver is None or egress_digest is None:
        return "NOT_OBSERVED"
    try:
        from gate0.policy import resolve_policy_use_time
        from .source_playback_policy import (
            SourcePlaybackAuthorization,
            require_source_playback_allow,
        )
        policy = policy_resolver(revision_id)
        if not isinstance(policy, SourcePlaybackAuthorization):
            return "NOT_OBSERVED"
        require_source_playback_allow(
            policy,
            revision_id=revision_id,
            artifact_type="source_media",
            provider_model_boundary="LOCAL_ONLY",
            retention_class="SOURCE_REFERENCE",
            now=resolve_policy_use_time(),
            expected_egress_manifest_digest=egress_digest,
        )
    except Exception:
        return "NOT_OBSERVED"

    occurrence_id = getattr(candidate, "occurrence_id", None)
    source_digest = getattr(candidate, "source_sha256", None)
    entries = tuple(
        entry for entry in context.manifest.entries
        if entry.revision_id == revision_id
        and entry.occurrence_id == occurrence_id
        and entry.source_sha256 == source_digest
        and entry.custody_state == "PRESERVED"
        and entry.occurrence_identity_state == "VERIFIED"
    )
    if len(entries) != 1:
        return "NOT_OBSERVED"
    from .source_adapter import _observe_source_availability_nofollow
    return _observe_source_availability_nofollow(entries[0].source_path)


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
    source_state = _observe_candidate_source_availability(context, candidate, revision_id)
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
        interval_availability=getattr(candidate, "interval_availability", "UNAVAILABLE"),
        interval_start_pts=getattr(candidate, "interval_start_pts", None),
        interval_end_pts_exclusive=getattr(candidate, "interval_end_pts_exclusive", None),
        interval_timebase_num=getattr(candidate, "interval_timebase_num", None),
        interval_timebase_den=getattr(candidate, "interval_timebase_den", None),
        interval_provenance=getattr(candidate, "interval_provenance", None),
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
    spec = context.active_generation_spec or context.engine.build_generation_spec(context.semantic_space)
    reference_scope = _reference_scope(context, spec)
    context.reference_store.activate_scope(reference_scope)
    binding = context.reference_store.resolve(candidate_ref, scope=reference_scope)
    if not context.reference_store.is_scope_active(reference_scope):
        raise ValueError("DISCOVERY_CONTEXT_CHANGED_DURING_RESOLUTION")
    return binding


def resolve_candidate_reference(
    context: DiscoveryExecutionContext, candidate_ref: str
) -> _CandidateReferenceBinding:
    """Revalidate catalog selection before resolving a transient public ref."""
    with _active_context(context) as active:
        return _resolve_candidate_reference(active, candidate_ref)


def resolve_candidate_source_playback(
    context: DiscoveryExecutionContext, candidate_ref: str
) -> Path:
    """Return a local source path only for a live ref bound to unchanged manifest bytes."""
    with _active_context(context) as active:
        return _resolve_candidate_source_playback(active, candidate_ref)


def resolve_source_identity_playback(context: DiscoveryExecutionContext, occurrence_id: str) -> Path:
    """Resolve a verified manifest occurrence for library playback without a search ref."""
    path, _revision_id = resolve_source_identity_playback_binding(context, occurrence_id)
    return path


def resolve_source_identity_playback_binding(
    context: DiscoveryExecutionContext,
    occurrence_id: str,
    *,
    expected_source_revision_id: str | None = None,
) -> tuple[Path, str]:
    """Resolve playback path and revision from one active identity selection."""
    with _active_context(context) as active:
        if type(occurrence_id) is not str or not occurrence_id:
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        matches = _manifest_entries_for_occurrence(active, occurrence_id)
        matches = tuple(
            entry for entry in matches
            if entry.custody_state == "PRESERVED"
            and (expected_source_revision_id is None
                 or entry.revision_id == expected_source_revision_id)
        )
        if len(matches) != 1:
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        entry = matches[0]
        return _resolve_source_entry_playback(active, entry), entry.revision_id


def resolve_source_identity_cached_preview(context: DiscoveryExecutionContext, occurrence_id: str, preview_kind: str):
    """Resolve a revision-bound cached preview directly from a verified library identity."""
    with _active_context(context) as active:
        if active.preview_cache_root is None or type(occurrence_id) is not str or not occurrence_id:
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
        matches = _manifest_entries_for_occurrence(active, occurrence_id)
        if len(matches) != 1:
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
        from .preview_catalog import resolve_cached_preview
        disposition, metadata, artifact = resolve_cached_preview(
            active.preview_cache_root, source_revision_id=matches[0].revision_id,
            stream_index=matches[0].selected_stream_index, kind=preview_kind,
        )
        if disposition.value != "ADMITTED" or metadata is None or artifact is None:
            raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
        return metadata, artifact


def _manifest_entries_for_occurrence(
    context: DiscoveryExecutionContext, occurrence_id: str
) -> tuple[object, ...]:
    """Resolve occurrence identity from manifest or its trusted inventory evidence."""
    from .source_adapter import resolve_manifest_occurrence_ids

    try:
        resolved = resolve_manifest_occurrence_ids(
            context.manifest,
            inventory_payloads=context.inventory_payloads,
            source_manifest_paths=context.source_manifest_paths,
            allowed_root=context.allowed_inventory_root,
        )
    except (OSError, ValueError, TypeError):
        return ()
    return tuple(
        entry for entry in context.manifest.entries
        if (entry.occurrence_id == occurrence_id
            and entry.occurrence_identity_state == "VERIFIED")
        or resolved.get((entry.revision_id, str(entry.source_path))) == occurrence_id
    )


def _resolve_candidate_source_playback(
    context: DiscoveryExecutionContext, candidate_ref: str
) -> Path:
    binding = _resolve_candidate_reference(context, candidate_ref)
    candidate = binding.candidate
    source_path = getattr(candidate, "source_path", None)
    source_digest = getattr(candidate, "source_sha256", None)
    entry = next((item for item in context.manifest.entries
                  if item.revision_id == binding.source_revision_id
                  and str(item.source_path) == str(source_path)
                  and item.source_sha256 == source_digest
                  and item.custody_state == "PRESERVED"), None)
    if entry is None:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
    return _resolve_source_entry_playback(context, entry)


def _resolve_source_entry_playback(context: DiscoveryExecutionContext, entry: object) -> Path:
    try:
        from gate0.policy import resolve_policy_use_time
        from .source_playback_policy import (
            SourcePlaybackAuthorization,
            require_source_playback_allow,
        )
        policy_resolver = context.source_playback_policy_resolver
        policy = policy_resolver(entry.revision_id) if policy_resolver is not None else None
        if (not isinstance(policy, SourcePlaybackAuthorization)
                or context.source_playback_egress_manifest_digest is None):
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        require_source_playback_allow(
            policy,
            revision_id=entry.revision_id,
            artifact_type="source_media",
            provider_model_boundary="LOCAL_ONLY",
            retention_class="SOURCE_REFERENCE",
            now=resolve_policy_use_time(),
            expected_egress_manifest_digest=context.source_playback_egress_manifest_digest,
        )
        from .source_adapter import _stream_source_sha256_nofollow
        # shortcut: rehash the full file on every preview request; add a trusted cache only if measured latency requires it.
        actual_digest, _ = _stream_source_sha256_nofollow(entry.source_path)
        if actual_digest != entry.source_sha256:
            raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE")
        return entry.source_path.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError("SOURCE_PLAYBACK_UNAVAILABLE") from exc


def resolve_candidate_cached_preview(
    context: DiscoveryExecutionContext, candidate_ref: str, preview_kind: str
):
    """Resolve cached visual bytes using the canonical preview identity and safe opener."""
    with _active_context(context) as active:
        return _resolve_candidate_cached_preview(active, candidate_ref, preview_kind)


def _resolve_candidate_cached_preview(
    context: DiscoveryExecutionContext, candidate_ref: str, preview_kind: str
):
    if context.preview_cache_root is None:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    binding = _resolve_candidate_reference(context, candidate_ref)
    candidate = binding.candidate
    stream_index = getattr(candidate, "selected_stream_index", None)
    if type(stream_index) is not int or stream_index < 0:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    from .preview_catalog import resolve_cached_preview
    disposition, metadata, artifact = resolve_cached_preview(
        context.preview_cache_root,
        source_revision_id=binding.source_revision_id,
        stream_index=stream_index,
        kind=preview_kind,
    )
    if disposition.value != "ADMITTED" or metadata is None or artifact is None:
        raise ValueError("CACHED_PREVIEW_UNAVAILABLE")
    return metadata, artifact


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
        context.activation_epoch,
    )


@contextmanager
def _active_context(context: DiscoveryExecutionContext) -> Iterator[DiscoveryExecutionContext]:
    if context.activation_catalog is None and context.activation_slot_id is None:
        yield context
        return
    if context.activation_catalog is None or not context.activation_slot_id:
        raise ValueError("ACTIVATION_CATALOG_CONTEXT_INCOMPLETE")
    resolver = getattr(context.activation_catalog, "locked_active_candidate", None)
    if not callable(resolver):
        raise ValueError("ACTIVATION_CATALOG_UNAVAILABLE")
    with resolver(context.activation_slot_id) as selection:
        candidate = selection.candidate
        if candidate is None:
            raise ValueError("ACTIVE_CANDIDATE_UNAVAILABLE")
        runtime = context.runtime
        if runtime.semantic_space != candidate.spec.space:
            if context.activation_runtime_resolver is None:
                raise ValueError("ACTIVATION_RUNTIME_SPACE_MISMATCH")
            runtime = context.activation_runtime_resolver(candidate.spec.space)
            if getattr(runtime, "semantic_space", None) != candidate.spec.space:
                raise ValueError("ACTIVATION_RUNTIME_SPACE_MISMATCH")
        source_shas = {entry.source_sha256 for entry in context.manifest.entries}
        if (context.manifest.manifest_digest != candidate.source_manifest_digest
                or source_shas != set(candidate.source_sha256s)):
            raise ValueError("ACTIVATION_SOURCE_MANIFEST_MISMATCH")
        yield replace(context, index_root=candidate.index_root, runtime=runtime,
                      semantic_space=candidate.spec.space,
                      expected_attestation_sha256=candidate.attestation_sha256,
                      active_generation_spec=candidate.spec,
                      activation_epoch=selection.epoch)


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
        with _active_context(context) as active:
            return _discover(request, context=active)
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
    spec = context.active_generation_spec or context.engine.build_generation_spec(context.semantic_space)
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
        metadata_filter=request.metadata_filter,
        generation_spec=spec,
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
        metadata_filter_state=getattr(raw, "metadata_filter_state", "NOT_APPLICABLE"),
        metadata_unknown_rows=getattr(raw, "metadata_unknown_rows", 0),
    )


def discover_similar(
    request: SimilarityRequest, *, context: DiscoveryExecutionContext,
) -> DiscoveryResult:
    """Resolve and query a catalog-selected generation under its read lock."""
    if not isinstance(request, SimilarityRequest):
        raise TypeError("SIMILARITY_REQUEST_REQUIRED")
    try:
        with _active_context(context) as active:
            return _discover_similar(request, context=active)
    except Exception as exc:
        return DiscoveryResult("ERROR", "NOT_OBSERVED", (), _error_code(exc),
                               operation="SIMILARITY", similarity_mode=request.mode.value,
                               seed_candidate_ref=request.candidate_ref)


def _discover_similar(
    request: SimilarityRequest, *, context: DiscoveryExecutionContext,
) -> DiscoveryResult:
    """Use an in-context discovery reference to rank stored vectors."""
    if not isinstance(request, SimilarityRequest):
        raise TypeError("SIMILARITY_REQUEST_REQUIRED")
    try:
        binding = _resolve_candidate_reference(context, request.candidate_ref)
        seed = binding.candidate
        row_id = getattr(seed, "row_id", None)
        if type(row_id) is not int or row_id < 0:
            raise ValueError("SIMILARITY_SEED_UNAVAILABLE")
        if (not isinstance(getattr(seed, "source_sha256", None), str)
                or type(getattr(seed, "source_sample_pts", None)) is not int
                or type(getattr(seed, "source_timebase_num", None)) is not int
                or type(getattr(seed, "source_timebase_den", None)) is not int
                or getattr(seed, "stream_attribution_state", None) != "VERIFIED"
                or type(getattr(seed, "selected_stream_index", None)) is not int):
            raise ValueError("SIMILARITY_SEED_UNAVAILABLE")
        if request.mode is SimilarityMode.VIDEO and (
            getattr(seed, "occurrence_identity_state", None) != "VERIFIED"
            or not binding.source_occurrence_id
        ):
            raise ValueError("SIMILARITY_OCCURRENCE_IDENTITY_UNAVAILABLE")
        spec = context.active_generation_spec or context.engine.build_generation_spec(context.semantic_space)
        if getattr(seed, "generation_id", None) != spec.generation_id or getattr(seed, "space_id", None) != spec.space_id:
            raise ValueError("DISCOVERY_CANDIDATE_GENERATION_MISMATCH")
        query_similar = getattr(context.engine, "query_similar", None)
        if not callable(query_similar):
            raise ValueError("SIMILARITY_UNAVAILABLE")
        hits = query_similar(
            context.index_root, spec, row_id, mode=request.mode.value, top_k=request.top_k,
            expected_attestation_sha256=context.expected_attestation_sha256,
            expected_source_sha256=getattr(seed, "source_sha256", None),
            expected_pts=getattr(seed, "source_sample_pts", None),
            expected_timebase_num=getattr(seed, "source_timebase_num", None),
            expected_timebase_den=getattr(seed, "source_timebase_den", None),
            expected_stream_index=getattr(seed, "selected_stream_index", None),
        )
        from .multi_source_retrieval import (MultiSourceRetrievalCandidate,
            _candidate_sort_key, _extract_hit_locations, _resolve_hit_stream_attribution)
        candidates_internal = []
        video_best = {}
        for hit in hits:
            locs = _extract_hit_locations(hit)
            for locator in locs:
                entry = next((item for item in context.manifest.entries
                              if str(item.source_path) == locator and item.source_sha256 == hit.source_sha256), None)
                if entry is None:
                    raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
                state = entry.occurrence_identity_state or "NOT_RECORDED_IN_V1_MANIFEST"
                if request.mode is SimilarityMode.VIDEO and (
                    state != "VERIFIED" or not entry.occurrence_id
                ):
                    raise ValueError("SIMILARITY_OCCURRENCE_IDENTITY_UNAVAILABLE")
                if request.mode is SimilarityMode.MOMENT and len(locs) > 1 and (
                    state != "VERIFIED" or not entry.occurrence_id
                ):
                    raise ValueError("SIMILARITY_OCCURRENCE_IDENTITY_UNAVAILABLE")
                if (entry.occurrence_id and entry.occurrence_id == binding.source_occurrence_id
                        or not entry.occurrence_id and entry.revision_id == binding.source_revision_id):
                    continue
                selected_stream, stream_state = _resolve_hit_stream_attribution(
                    hit, entry.selected_stream_index
                )
                state = entry.occurrence_identity_state or "NOT_RECORDED_IN_V1_MANIFEST"
                value = MultiSourceRetrievalCandidate(
                    query="", rank=0, score=hit.score, revision_id=entry.revision_id,
                    content_id=entry.content_id, source_path=str(entry.source_path),
                    source_sha256=entry.source_sha256, generation_id=spec.generation_id,
                    space_id=spec.space_id, source_sample_pts=hit.pts,
                    source_timebase_num=hit.timebase_num, source_timebase_den=hit.timebase_den,
                    timestamp_human=hit.timestamp_human, thumbnail_path=hit.thumbnail_path,
                    thumbnail_status=hit.thumbnail_status, occurrence_id=entry.occurrence_id,
                    occurrence_identity_state=state, row_id=hit.row_id,
                    selected_stream_index=selected_stream,
                    stream_attribution_state=stream_state,
                    inventory_digest=entry.inventory_digest,
                )
                if request.mode is SimilarityMode.VIDEO:
                    prior = video_best.get(entry.occurrence_id)
                    if prior is None or value.score > prior.score:
                        video_best[entry.occurrence_id] = value
                else:
                    candidates_internal.append(value)
        if request.mode is SimilarityMode.VIDEO:
            candidates_internal.extend(video_best.values())
        candidates_internal.sort(key=_candidate_sort_key)
        candidates_internal = [replace(candidate, rank=i) for i, candidate in
                              enumerate(candidates_internal[:request.top_k], 1)]
        identity_refs: dict[tuple[str, str], str] = {}
        candidates = tuple(_public_candidate(c, rank=i, context=context, identity_refs=identity_refs,
                                             expected_generation_id=spec.generation_id,
                                             expected_space_id=spec.space_id)
                           for i, c in enumerate(candidates_internal, 1))
        candidates = tuple(replace(candidate, query=None) for candidate in candidates)
        scope = _reference_scope(context, spec)
        for internal, public in zip(candidates_internal, candidates):
            context.reference_store.register(public.candidate_ref, _CandidateReferenceBinding(
                candidate=internal, public_candidate=public, generation_id=spec.generation_id,
                semantic_space_id=spec.space_id, source_revision_id=internal.revision_id,
                source_occurrence_id=internal.occurrence_id,
            ), scope=scope)
        return DiscoveryResult("OK" if candidates else "NO_MATCH", "AVAILABLE", candidates,
                               operation="SIMILARITY", similarity_mode=request.mode.value,
                               similarity_description=(
                                   "Videos containing moments similar to the selected reference."
                                   if request.mode is SimilarityMode.VIDEO else None
                               ),
                               seed_candidate_ref=request.candidate_ref)
    except Exception as exc:
        return DiscoveryResult("ERROR", "NOT_OBSERVED", (), _error_code(exc),
                               operation="SIMILARITY", similarity_mode=request.mode.value,
                               similarity_description=(
                                   "Videos containing moments similar to the selected reference."
                                   if request.mode is SimilarityMode.VIDEO else None
                               ),
                               seed_candidate_ref=request.candidate_ref)


__all__ = [
    "MAX_DISCOVERY_TOP_K",
    "MAX_DISCOVERY_QUERY_CHARS",
    "DiscoveryRequest",
    "SimilarityMode",
    "SimilarityRequest",
    "DiscoveryReferenceStore",
    "DiscoveryExecutionContext",
    "DiscoveryCandidate",
    "DiscoveryResult",
    "discover",
    "discover_similar",
]
