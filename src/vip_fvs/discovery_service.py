"""Thin shared discovery boundary over the existing multi-source retriever.

External callers provide only search intent and a result bound. Index, manifest,
runtime, generation attestation and occurrence policy remain internal inputs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import secrets
from typing import TYPE_CHECKING, Mapping, Sequence

if TYPE_CHECKING:
    from gate0.inventory import InventoryPayload
    from .local_semantic import CheckedLocalSemanticRuntime
    from .semantic_index import SemanticIndexEngine, SemanticSpace
    from .source_adapter import MultiSourceManifest

MAX_DISCOVERY_TOP_K = 100
_AVAILABILITY_STATES = frozenset({"AVAILABLE", "UNAVAILABLE", "NOT_OBSERVED"})


@dataclass(frozen=True)
class DiscoveryRequest:
    """User-controlled search input; contains no index or filesystem locator."""

    query: str
    top_k: int = 5

    def __post_init__(self) -> None:
        if not isinstance(self.query, str) or not self.query.strip():
            raise ValueError("DISCOVERY_QUERY_REQUIRED")
        if isinstance(self.top_k, bool) or not isinstance(self.top_k, int):
            raise ValueError("INVALID_TOP_K")
        if not 1 <= self.top_k <= MAX_DISCOVERY_TOP_K:
            raise ValueError("INVALID_TOP_K")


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


@dataclass(frozen=True)
class DiscoveryCandidate:
    """Path-free candidate view suitable for a shared search response."""

    candidate_ref: str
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


@dataclass(frozen=True)
class DiscoveryResult:
    """Safe result envelope; index identity and private locators stay internal."""

    status: str
    index_availability: str
    candidates: tuple[DiscoveryCandidate, ...]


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


def _public_candidate(candidate: object, *, rank: int, context: DiscoveryExecutionContext) -> DiscoveryCandidate:
    revision_id = getattr(candidate, "revision_id", None)
    if not isinstance(revision_id, str) or not revision_id:
        raise ValueError("DISCOVERY_CANDIDATE_REVISION_REQUIRED")
    source_state = _availability(
        context.source_availability_by_revision.get(revision_id, "NOT_OBSERVED")
    )
    return DiscoveryCandidate(
        candidate_ref=secrets.token_urlsafe(24),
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


def discover(
    request: DiscoveryRequest, *, context: DiscoveryExecutionContext
) -> DiscoveryResult:
    """Run the canonical retriever and return bounded, path-free candidates."""
    if not isinstance(request, DiscoveryRequest):
        raise TypeError("DISCOVERY_REQUEST_REQUIRED")
    if not isinstance(context, DiscoveryExecutionContext):
        raise TypeError("DISCOVERY_EXECUTION_CONTEXT_REQUIRED")
    spec = context.engine.build_generation_spec(context.semantic_space)
    if getattr(spec, "schema_version", None) == 2 and context.expected_attestation_sha256 is None:
        raise ValueError("GENERATION_ATTESTATION_REQUIRED")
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
    selected = tuple(raw.candidates[:request.top_k])
    candidates = tuple(
        _public_candidate(candidate, rank=rank, context=context)
        for rank, candidate in enumerate(selected, start=1)
    )
    return DiscoveryResult(
        status="OK" if candidates else "NO_MATCH",
        index_availability="AVAILABLE",
        candidates=candidates,
    )


__all__ = [
    "MAX_DISCOVERY_TOP_K",
    "DiscoveryRequest",
    "DiscoveryExecutionContext",
    "DiscoveryCandidate",
    "DiscoveryResult",
    "discover",
]
