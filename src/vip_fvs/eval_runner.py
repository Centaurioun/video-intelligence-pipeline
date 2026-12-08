"""Private composition helpers for synthetic P6 route evaluation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from .eval_contracts import (
    CandidateMappingResult,
    CoordinateOriginAuthority,
    MappingOutcome,
    VerifiedMovementAnnotationManifest,
    map_candidate_to_movement_instances_v3,
)
from .eval_metrics import (
    EVIDENCE_METRIC_INPUT_SCHEMA_VERSION,
    ArmIdentity,
    CandidateMappingState,
    QueryMetricInput,
    QueryMetricsResult,
    RankPrefixSupport,
    RankedCandidate,
    RetrievalExecutionStatus,
    compute_query_metrics,
)
from .visual_rag_contracts import (
    PointCandidateIdentity,
    RationalTimebase,
    VideoWindowCandidateIdentity,
)


@dataclass(frozen=True)
class CandidateProjection:
    """One route rank and its mapping disposition, retaining ambiguity."""

    rank: int
    score: float | None
    identity: object | None
    ranked_candidate: RankedCandidate | None
    mapping_outcome: MappingOutcome | None = None

    @property
    def mapping_state(self) -> CandidateMappingState:
        if self.ranked_candidate is not None:
            return self.ranked_candidate.mapping_state
        return CandidateMappingState.INVALID_OR_INCOMPATIBLE

    @property
    def movement_instance_id(self) -> str | None:
        return self.ranked_candidate.movement_instance_id if self.ranked_candidate is not None else None


@dataclass(frozen=True)
class RouteCandidateProjection:
    """Ordered per-hit projection without expanding occurrence bindings."""

    candidates: tuple[CandidateProjection, ...]
    scoring_refused: bool = False


@dataclass(frozen=True)
class RouteExecutionRecord:
    """One actual route attempt and its optional evidence-qualified metric result."""

    execution_status: RetrievalExecutionStatus
    route_result: object | None
    query_provenance: object | None
    candidates: RouteCandidateProjection | None
    query_metric_input: QueryMetricInput | None
    metric_result: QueryMetricsResult | None
    error_code: str | None


def compose_candidate_projection(
    route_result: object,
    *,
    query_modality: str,
    target_representation: str,
    verified_manifest: VerifiedMovementAnnotationManifest | None = None,
    expected_manifest_commitment: str | None = None,
    candidate_origin_authorities: tuple[CoordinateOriginAuthority, ...] = (),
    expected_candidate_origin_authority_commitments: tuple[str, ...] = (),
    candidate_reference_context: object | None = None,
) -> RouteCandidateProjection:
    """Project one item per returned rank, marking multi-occurrence windows ambiguous."""
    if (query_modality, target_representation) not in {
        ("TEXT", "POINT"),
        ("TEXT", "VIDEO_WINDOW"),
        ("IMAGE", "POINT"),
        ("VIDEO", "VIDEO_WINDOW"),
    }:
        raise ValueError("unsupported route modality / representation pair")

    raw_hits = _field(route_result, "hits")
    if raw_hits is None:
        raw_hits = _field(route_result, "candidates")
    if not isinstance(raw_hits, (tuple, list)):
        raise ValueError("route result has no ordered candidate sequence")

    mapping_enabled = verified_manifest is not None
    if mapping_enabled and (
        not isinstance(verified_manifest, VerifiedMovementAnnotationManifest)
        or type(expected_manifest_commitment) is not str
        or verified_manifest.commitment != expected_manifest_commitment
        or verified_manifest.manifest.manifest_digest != expected_manifest_commitment
        or type(candidate_origin_authorities) is not tuple
        or type(expected_candidate_origin_authority_commitments) is not tuple
        or len(candidate_origin_authorities) != len(expected_candidate_origin_authority_commitments)
        or any(not isinstance(a, CoordinateOriginAuthority) for a in candidate_origin_authorities)
        or any(a.commitment != root for a, root in zip(
            candidate_origin_authorities, expected_candidate_origin_authority_commitments
        ))
        or any(a not in verified_manifest.manifest.origin_authorities
               for a in candidate_origin_authorities)
    ):
        raise ValueError("independent V3 mapping authority is missing or inconsistent")
    if not mapping_enabled and (candidate_origin_authorities
            or expected_candidate_origin_authority_commitments or expected_manifest_commitment is not None):
        raise ValueError("verified annotation manifest is required for V3 mapping")

    projected: list[CandidateProjection] = []
    scoring_refused = False
    for hit in raw_hits:
        rank = _field(hit, "rank")
        if type(rank) is not int or rank <= 0 or (projected and rank <= projected[-1].rank):
            raise ValueError("route candidate ranks must be positive and strictly ordered")
        raw_identity = _field(hit, "identity")
        if raw_identity is None:
            raw_identity = _field(hit, "candidate_identity")
        if raw_identity is None:
            raw_identity = hit
        score = _field(hit, "score")
        if score is None:
            score = _field(hit, "dense_score")
        bindings = _field(raw_identity, "occurrence_bindings")
        if bindings is None:
            bindings = _field(hit, "occurrence_bindings")
        ambiguous = (
            target_representation == "VIDEO_WINDOW"
            and isinstance(bindings, (tuple, list))
            and len(bindings) > 1
        )
        if ambiguous:
            ranked = RankedCandidate(rank, None, CandidateMappingState.AMBIGUOUS)
            projected.append(CandidateProjection(rank, score, raw_identity, ranked, MappingOutcome.AMBIGUOUS))
            continue
        if not mapping_enabled:
            ranked = RankedCandidate(rank, None, CandidateMappingState.UNMAPPED)
            projected.append(CandidateProjection(rank, score, raw_identity, ranked, MappingOutcome.UNMAPPED))
            continue
        try:
            candidate = _candidate_identity(
                hit, raw_identity, query_modality=query_modality,
                target_representation=target_representation,
                candidate_reference_context=candidate_reference_context,
                candidate_origin_authorities=candidate_origin_authorities,
                expected_candidate_origin_authority_commitments=(
                    expected_candidate_origin_authority_commitments
                ),
            )
            authority = _origin_authority_for(
                candidate, bindings, candidate_origin_authorities,
                expected_candidate_origin_authority_commitments,
            )
            result: CandidateMappingResult = map_candidate_to_movement_instances_v3(
                candidate, verified_manifest,
                candidate_origin_authority=authority,
                expected_candidate_origin_authority_commitment=authority.commitment,
            )
        except (KeyError, TypeError, ValueError):
            result = CandidateMappingResult(MappingOutcome.INVALID_OR_INCOMPATIBLE, ())
            candidate = raw_identity
        if result.outcome == MappingOutcome.UNIQUE_MAPPED:
            ranked = RankedCandidate(rank, result.matched_instance_ids[0], CandidateMappingState.MAPPED)
        elif result.outcome == MappingOutcome.AMBIGUOUS:
            ranked = RankedCandidate(rank, None, CandidateMappingState.AMBIGUOUS)
        elif result.outcome == MappingOutcome.UNMAPPED:
            ranked = RankedCandidate(rank, None, CandidateMappingState.UNMAPPED)
        else:
            ranked = None
            scoring_refused = True
        projected.append(CandidateProjection(rank, score, candidate, ranked, result.outcome))

    return RouteCandidateProjection(tuple(projected), scoring_refused)


def _field(value: Any, name: str) -> Any:
    if isinstance(value, dict):
        return value.get(name)
    return getattr(value, name, None)


def compose_route_execution(
    route_callable: object,
    *,
    query_metric_input: QueryMetricInput,
    arm_identity: ArmIdentity,
    policy: object,
    expected_eligible_universe_digest: str,
    route_arguments: dict[str, object] | None = None,
    verified_manifest: VerifiedMovementAnnotationManifest | None = None,
    candidate_origin_authorities: tuple[CoordinateOriginAuthority, ...] = (),
    expected_candidate_origin_authority_commitments: tuple[str, ...] = (),
    candidate_reference_context: object | None = None,
) -> RouteExecutionRecord:
    """Invoke one existing route, preserve its ordered identities, then score under frozen P6 authority."""
    if not isinstance(query_metric_input, QueryMetricInput):
        raise TypeError("evidence-qualified QueryMetricInput template is required")
    if (query_metric_input.schema_version != EVIDENCE_METRIC_INPUT_SCHEMA_VERSION
            or query_metric_input.authority_binding is None
            or query_metric_input.eligible_universe_digest != expected_eligible_universe_digest
            or query_metric_input.policy != policy):
        raise ValueError("independently committed metric inputs or policy mismatch")
    if not isinstance(arm_identity, ArmIdentity):
        raise TypeError("actual ArmIdentity is required")
    if not callable(route_callable):
        return RouteExecutionRecord(
            RetrievalExecutionStatus.UNEXECUTED, None, None, None, None, None,
            "ROUTE_NOT_INVOKED",
        )

    try:
        result = route_callable(**(route_arguments or {}))
    except Exception:
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, None, None, None, None, None,
            "ROUTE_INVOCATION_FAILED",
        )
    status = _field(result, "status")
    provenance = _route_query_provenance(result, arm_identity.query_modality)
    if status in {"ERROR", "UNAVAILABLE", "ABSTAIN"}:
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            _field(result, "error_code") or status,
        )
    if status not in {"OK", "NO_MATCH", "SUCCESS"}:
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            "ROUTE_STATUS_UNRECOGNIZED",
        )
    if not _route_result_matches_arm(
        result, arm_identity, route_callable=route_callable,
        candidate_reference_context=candidate_reference_context,
    ):
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            "ROUTE_ARM_IDENTITY_MISMATCH",
        )
    route_hits = _field(result, "hits")
    if route_hits is None:
        route_hits = _field(result, "candidates")
    if route_hits and verified_manifest is None:
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            "CANDIDATE_ORIGIN_AUTHORITY_UNAVAILABLE",
        )
    if verified_manifest is not None and (
        verified_manifest.commitment
        != query_metric_input.authority_binding.expected_annotation_commitment
    ):
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            "ANNOTATION_AUTHORITY_MISMATCH",
        )

    try:
        projection = compose_candidate_projection(
            result,
            query_modality=arm_identity.query_modality,
            target_representation=arm_identity.target_representation,
            verified_manifest=verified_manifest,
            expected_manifest_commitment=(verified_manifest.commitment
                if verified_manifest is not None else None),
            candidate_origin_authorities=candidate_origin_authorities,
            expected_candidate_origin_authority_commitments=(
                expected_candidate_origin_authority_commitments
            ),
            candidate_reference_context=candidate_reference_context,
        )
    except (TypeError, ValueError, KeyError):
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, None, None, None,
            "ROUTE_CANDIDATE_COMPOSITION_INVALID",
        )
    if projection.scoring_refused:
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, projection, None, None,
            "CANDIDATE_MAPPING_INVALID_OR_INCOMPATIBLE",
        )

    ranks = tuple(candidate.rank for candidate in projection.candidates)
    if ranks != tuple(range(1, len(ranks) + 1)):
        return RouteExecutionRecord(
            RetrievalExecutionStatus.FAILED, result, provenance, projection, None, None,
            "ROUTE_RANK_PREFIX_INVALID",
        )
    execution_status = (RetrievalExecutionStatus.SUCCESS if not ranks
                        else RetrievalExecutionStatus.SUCCESS_TRUNCATED)
    metric_input = replace(
        query_metric_input,
        submitted_ranking=tuple(
            candidate.ranked_candidate for candidate in projection.candidates
            if candidate.ranked_candidate is not None
        ),
        execution_status=execution_status,
        arm_identity=arm_identity,
        policy=policy,
        rank_prefix_support=RankPrefixSupport(
            emitted_candidate_count=len(ranks),
            complete_prefix_length=len(ranks),
            eligible_universe_digest=expected_eligible_universe_digest,
            exhaustion_verified=False,
        ),
    )
    metric = compute_query_metrics(
        metric_input, policy=policy,
        expected_input_commitment=metric_input.input_commitment,
    )
    return RouteExecutionRecord(
        execution_status, result, provenance, projection, metric_input, metric, None,
    )


def _route_query_provenance(result: object, query_modality: str) -> object | None:
    if query_modality == "IMAGE":
        return _field(result, "reference")
    if query_modality == "VIDEO":
        return {
            "query_media_sha256": _field(result, "query_media_sha256"),
            "query_provenance": _field(result, "query_provenance"),
        }
    return _field(result, "query")


def _route_result_matches_arm(
    result: object,
    arm: ArmIdentity,
    *,
    route_callable: object,
    candidate_reference_context: object | None,
) -> bool:
    """Match the existing trusted invocation/result contract to its declared arm."""
    if (arm.query_modality, arm.target_representation) == ("IMAGE", "POINT"):
        return (
            _field(result, "operation") == "search-by-image"
            and _field(result, "query_modality") == "IMAGE_REFERENCE"
            and _field(_field(result, "target"), "representation") == "POINT"
        )
    if (arm.query_modality, arm.target_representation) == ("VIDEO", "VIDEO_WINDOW"):
        return (
            _field(result, "operation") == "search_by_video"
            and _field(result, "query_modality") == "VIDEO_REFERENCE"
            and _field(result, "representation_kind") == "VIDEO_WINDOW"
        )
    if (arm.query_modality, arm.target_representation) == ("TEXT", "VIDEO_WINDOW"):
        return (
            _field(result, "operation") == "query-video"
            and type(_field(result, "query")) is str
            and _field(result, "representation_kind") == "VIDEO_WINDOW"
        )
    if (arm.query_modality, arm.target_representation) == ("TEXT", "POINT"):
        from .discovery_service import _resolve_candidate_reference

        candidates = _field(result, "candidates")
        closure = getattr(route_callable, "__closure__", None) or ()
        freevars = getattr(getattr(route_callable, "__code__", None), "co_freevars", ())
        captured = dict(zip(freevars, (cell.cell_contents for cell in closure)))
        if not isinstance(candidates, (list, tuple)):
            return False
        if (getattr(route_callable, "__module__", None) != "vip_fvs.mcp_tools"
                or getattr(route_callable, "__qualname__", None)
                    != "build_search_tool.<locals>.search"
                or captured.get("context") is not candidate_reference_context
                or _field(result, "index_availability") not in {"AVAILABLE", "UNAVAILABLE"}
                or any(type(_field(candidate, "candidate_ref")) is not str
                       for candidate in candidates)):
            return False
        if candidates and candidate_reference_context is None:
            return False
        try:
            for public in candidates:
                binding = _resolve_candidate_reference(
                    candidate_reference_context, _field(public, "candidate_ref"),
                )
                internal = binding.candidate
                if (getattr(internal, "candidate_type", None) != "POINT"
                        or binding.source_revision_id != getattr(internal, "revision_id", None)
                        or binding.source_occurrence_id != getattr(internal, "occurrence_id", None)):
                    return False
        except (AttributeError, TypeError, ValueError):
            return False
        return True
    return False


def _candidate_identity(hit: object, identity: object, *, query_modality: str,
                        target_representation: str,
                        candidate_reference_context: object | None = None,
                        candidate_origin_authorities: tuple[CoordinateOriginAuthority, ...] = (),
                        expected_candidate_origin_authority_commitments: tuple[str, ...] = (),
                        ) -> PointCandidateIdentity | VideoWindowCandidateIdentity:
    if target_representation == "POINT":
        if query_modality == "IMAGE":
            raw = _field(identity, "candidate_identity") or identity
            timebase = _field(raw, "timebase")
            if not isinstance(timebase, RationalTimebase):
                timebase = RationalTimebase(
                    _field(raw, "timebase_num"), _field(raw, "timebase_den"),
                )
            values = (
                _field(raw, "generation_id"), _field(raw, "semantic_space_id"),
                _field(raw, "point_key"), _field(raw, "source_revision_id"),
                _field(raw, "source_sha256"), _field(raw, "occurrence_id"),
                _field(raw, "selected_stream_index"), _field(raw, "source_sample_pts"),
                timebase.num, timebase.den,
                _field(raw, "coordinate_domain"),
            )
        else:
            candidate_ref = _field(identity, "candidate_ref") or _field(hit, "candidate_ref")
            if candidate_reference_context is None or type(candidate_ref) is not str:
                raise ValueError("existing candidate reference binding is required for Text→POINT")
            from .discovery_service import _resolve_candidate_reference
            from .lexical_sidecar import PointIdentity as StablePointIdentity, stable_point_key
            from .point_metadata_snapshot import _runtime_identity

            binding = _resolve_candidate_reference(candidate_reference_context, candidate_ref)
            candidate = binding.candidate
            if (getattr(candidate, "occurrence_identity_state", None) != "VERIFIED"
                    or getattr(candidate, "stream_attribution_state", None) != "VERIFIED"
                    or not getattr(candidate, "source_sha256", None)
                    or not getattr(candidate, "occurrence_id", None)
                    or getattr(candidate, "selected_stream_index", None) is None):
                raise ValueError("resolved Text→POINT candidate identity is incomplete")
            stable_identity = StablePointIdentity(
                binding.generation_id, binding.source_revision_id, "POINT",
                binding.semantic_space_id, _runtime_identity(candidate_reference_context.runtime),
                candidate.occurrence_id, candidate.source_sample_pts,
                candidate.source_timebase_num, candidate.source_timebase_den,
                candidate.selected_stream_index, candidate.occurrence_identity_state,
                candidate.stream_attribution_state,
            )
            values = (
                binding.generation_id, binding.semantic_space_id,
                stable_point_key(stable_identity), binding.source_revision_id,
                candidate.source_sha256, candidate.occurrence_id,
                candidate.selected_stream_index, candidate.source_sample_pts,
                candidate.source_timebase_num, candidate.source_timebase_den,
                _coordinate_domain_from_authority(
                    source_sha256=candidate.source_sha256,
                    source_revision_id=binding.source_revision_id,
                    occurrence_id=candidate.occurrence_id,
                    selected_stream_index=candidate.selected_stream_index,
                    timebase=RationalTimebase(
                        candidate.source_timebase_num, candidate.source_timebase_den,
                    ),
                    authorities=candidate_origin_authorities,
                    expected_commitments=expected_candidate_origin_authority_commitments,
                ),
            )
        return PointCandidateIdentity(
            *values[:8], RationalTimebase(values[8], values[9]), values[10],
        )
    raw_bindings = _field(identity, "occurrence_bindings")
    if raw_bindings is None:
        raw_bindings = _field(hit, "occurrence_bindings")
    if not isinstance(raw_bindings, (list, tuple)) or len(raw_bindings) != 1:
        raise ValueError("video window must have exactly one source occurrence binding")
    occurrence = raw_bindings[0]
    if _field(occurrence, "occurrence_identity_state") not in (None, "VERIFIED"):
        raise ValueError("video window occurrence identity is not verified")
    stream = _field(identity, "selected_stream_index")
    if stream is None:
        stream = _field(identity, "stream_index")
    timebase = RationalTimebase(_field(identity, "timebase_num"), _field(identity, "timebase_den"))
    coordinate_domain = _field(identity, "coordinate_domain")
    if coordinate_domain is None:
        source_binding = raw_bindings[0]
        coordinate_domain = _coordinate_domain_from_authority(
            source_sha256=_field(identity, "source_sha256"),
            source_revision_id=_field(source_binding, "source_revision_id"),
            occurrence_id=_field(source_binding, "occurrence_id"),
            selected_stream_index=stream,
            timebase=timebase,
            source_id=_field(source_binding, "source_id"),
            authorities=candidate_origin_authorities,
            expected_commitments=expected_candidate_origin_authority_commitments,
        )
    return VideoWindowCandidateIdentity(
        _field(identity, "generation_id"), _field(identity, "revision_id"),
        _field(identity, "video_space_id"), _field(identity, "profile_fingerprint"),
        _field(identity, "window_fingerprint"), _field(identity, "source_sha256"),
        stream, _field(identity, "start_pts"), _field(identity, "end_pts_exclusive"),
        timebase,
        _field(occurrence, "occurrence_id"),
        coordinate_domain,
    )


def _coordinate_domain_from_authority(
    *,
    source_sha256: str,
    source_revision_id: str,
    occurrence_id: str,
    selected_stream_index: int,
    timebase: RationalTimebase,
    authorities: tuple[CoordinateOriginAuthority, ...],
    expected_commitments: tuple[str, ...],
    source_id: str | None = None,
) -> str:
    if (type(authorities) is not tuple or type(expected_commitments) is not tuple
            or len(authorities) != len(expected_commitments)
            or any(not isinstance(authority, CoordinateOriginAuthority)
                   or authority.commitment != root
                   for authority, root in zip(authorities, expected_commitments))):
        raise ValueError("independent coordinate-origin authority is missing or inconsistent")
    matches = tuple(authority for authority in authorities
        if authority.source_sha256 == source_sha256
        and authority.source_revision_id == source_revision_id
        and authority.occurrence_id == occurrence_id
        and authority.selected_stream_index == selected_stream_index
        and authority.timebase == timebase
        and (source_id is None or authority.source_id == source_id))
    if len(matches) != 1:
        raise ValueError("candidate coordinate domain is missing or ambiguous")
    return matches[0].coordinate_domain


def _origin_authority_for(candidate: PointCandidateIdentity | VideoWindowCandidateIdentity,
                          bindings: object, authorities: tuple[CoordinateOriginAuthority, ...],
                          expected_commitments: tuple[str, ...]) -> CoordinateOriginAuthority:
    source_revision_id = (candidate.source_revision_id if isinstance(candidate, PointCandidateIdentity)
                          else _field(bindings[0], "source_revision_id"))
    source_id = _field(bindings[0], "source_id") if isinstance(bindings, (list, tuple)) and bindings else None
    matches = tuple(a for a, expected in zip(authorities, expected_commitments)
        if a.commitment == expected and a.source_sha256 == candidate.source_sha256
        and a.source_revision_id == source_revision_id and a.occurrence_id == candidate.occurrence_id
        and a.selected_stream_index == candidate.selected_stream_index
        and a.timebase == candidate.timebase and a.coordinate_domain == candidate.coordinate_domain
        and (source_id is None or a.source_id == source_id))
    if len(matches) != 1:
        raise ValueError("candidate origin authority is missing or ambiguous")
    return matches[0]
