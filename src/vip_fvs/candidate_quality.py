"""Read-only post-retrieval candidate quality, diversity, and coverage transparency.

This module provides deterministic cross-source diversity, ranking transparency,
presentation-only duplicate/near-duplicate grouping, query formulation
comparison, and explicit coverage/synthetic-embedding limitations. It never
deletes, mutates, or demotes source media, and it never turns nonbinding
``POINT``/``MATCHED`` candidates into binding edit boundaries.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import math
from typing import Any, Literal

from .local_semantic import CheckedLocalSemanticRuntime
from .multi_source_retrieval import MultiSourceRetrievalCandidate
from .reels_contracts import CANDIDATE_STREAM_IDENTITY_UNESTABLISHED
from .source_adapter import MultiSourceManifest

SYNTHETIC_FAKE_EMBEDDINGS_NOTICE = (
    "SYNTHETIC_FAKE_EMBEDDINGS_DO_NOT_DEMONSTRATE_SEMANTIC_QUALITY"
)


def _exact_pts_fraction(candidate: MultiSourceRetrievalCandidate) -> Fraction:
    if (
        type(candidate.source_sample_pts) is not int
        or type(candidate.source_timebase_num) is not int
        or type(candidate.source_timebase_den) is not int
        or candidate.source_timebase_num <= 0
        or candidate.source_timebase_den <= 0
    ):
        raise ValueError("CANDIDATE_TIMEBASE_INVALID")
    return Fraction(
        candidate.source_sample_pts * candidate.source_timebase_num,
        candidate.source_timebase_den,
    )


def _candidate_sort_key(candidate: MultiSourceRetrievalCandidate) -> tuple[Any, ...]:
    if isinstance(candidate.score, bool) or not isinstance(candidate.score, (int, float)) or not math.isfinite(candidate.score):
        raise ValueError("CANDIDATE_SCORE_INVALID")
    return (
        -float(candidate.score),
        candidate.source_sha256.encode("utf-8"),
        _exact_pts_fraction(candidate),
        candidate.revision_id.encode("utf-8"),
        candidate.source_path.encode("utf-8"),
        candidate.row_id if candidate.row_id is not None else -1,
    )


def _occurrence_key(candidate: MultiSourceRetrievalCandidate) -> str:
    return candidate.occurrence_id if candidate.occurrence_id is not None else candidate.revision_id


def _occurrence_group_key(candidate: MultiSourceRetrievalCandidate) -> tuple[str, str]:
    return (candidate.revision_id, candidate.source_path)


def _validate_candidate(candidate: MultiSourceRetrievalCandidate, *, require_verified_stream: bool) -> None:
    if not isinstance(candidate, MultiSourceRetrievalCandidate):
        raise TypeError("candidate must be MultiSourceRetrievalCandidate")
    if candidate.candidate_type != "POINT" or candidate.evidence_class != "MATCHED" or candidate.binding_eligible is not False:
        raise ValueError("CANDIDATE_NONBINDING_INVARIANT_VIOLATED")
    _exact_pts_fraction(candidate)
    if require_verified_stream:
        if (
            candidate.stream_attribution_state != "VERIFIED"
            or type(candidate.selected_stream_index) is not int
            or candidate.selected_stream_index < 0
        ):
            raise ValueError(CANDIDATE_STREAM_IDENTITY_UNESTABLISHED)


def _coerce_fraction_tuple(value: tuple[Any, Any], name: str) -> Fraction:
    num, den = value
    if type(num) is not int or type(den) is not int or den <= 0:
        raise ValueError(f"{name} tuple must be (int, positive int)")
    return Fraction(num, den)


def _coerce_non_negative_fraction(value: Any, name: str) -> Fraction:
    if isinstance(value, tuple) and len(value) == 2:
        frac = _coerce_fraction_tuple(value, name)
    elif isinstance(value, Fraction):
        frac = value
    else:
        raise TypeError(f"{name} must be Fraction or (num, den)")
    if frac < 0:
        raise ValueError(f"{name} must be non-negative")
    return frac


@dataclass(frozen=True)
class CandidateQualityConfig:
    """Deterministic cross-source diversity and quality analysis parameters.

    Direct callers of ``CandidateQualityConfig()`` outside ``cli_reels_journey.py``
    still receive the 2.0 second default ``near_duplicate_window_seconds`` unless
    they pass their index sampling interval explicitly.
    """

    max_per_occurrence: int | None = None
    max_per_content_digest: int | None = None
    near_duplicate_window_seconds: Fraction = Fraction(2, 1)
    max_cluster_span_seconds: Fraction | None = None
    prefer_cross_source_diversity: bool = True
    require_verified_stream: bool = False

    def __post_init__(self) -> None:
        for name in ("max_per_occurrence", "max_per_content_digest"):
            val = getattr(self, name)
            if val is not None and (type(val) is not int or val < 1):
                raise ValueError(f"{name} must be a positive integer or None")
        win = _coerce_non_negative_fraction(
            self.near_duplicate_window_seconds, "near_duplicate_window_seconds"
        )
        object.__setattr__(self, "near_duplicate_window_seconds", win)
        if self.max_cluster_span_seconds is not None:
            span = _coerce_non_negative_fraction(
                self.max_cluster_span_seconds, "max_cluster_span_seconds"
            )
            if span < win:
                raise ValueError(
                    "max_cluster_span_seconds must be >= near_duplicate_window_seconds"
                )
            object.__setattr__(self, "max_cluster_span_seconds", span)
        if not isinstance(self.prefer_cross_source_diversity, bool):
            raise TypeError("prefer_cross_source_diversity must be bool")
        if not isinstance(self.require_verified_stream, bool):
            raise TypeError("require_verified_stream must be bool")

    def to_record(self) -> dict[str, Any]:
        span_record = (
            {
                "numerator": self.max_cluster_span_seconds.numerator,
                "denominator": self.max_cluster_span_seconds.denominator,
            }
            if self.max_cluster_span_seconds is not None
            else None
        )
        return {
            "max_per_occurrence": self.max_per_occurrence,
            "max_per_content_digest": self.max_per_content_digest,
            "near_duplicate_window_seconds": {
                "numerator": self.near_duplicate_window_seconds.numerator,
                "denominator": self.near_duplicate_window_seconds.denominator,
            },
            "max_cluster_span_seconds": span_record,
            "prefer_cross_source_diversity": self.prefer_cross_source_diversity,
            "require_verified_stream": self.require_verified_stream,
        }


@dataclass(frozen=True)
class DuplicateGroup:
    """Presentation-only duplicate/near-duplicate group; never deletes sources."""

    group_id: str
    group_kind: Literal["IDENTICAL_CONTENT_OCCURRENCES", "TEMPORAL_PROXIMITY_SAME_SOURCE"]
    source_sha256: str
    representative: MultiSourceRetrievalCandidate
    members: tuple[MultiSourceRetrievalCandidate, ...]
    distinct_occurrence_count: int
    presentation_only: bool = True
    source_deletion_performed: bool = False

    def __post_init__(self) -> None:
        if self.presentation_only is not True:
            raise ValueError("DuplicateGroup must remain presentation_only=True")
        if self.source_deletion_performed is not False:
            raise ValueError("DuplicateGroup must never perform source deletion")
        if len(self.members) < 2:
            raise ValueError("DuplicateGroup requires at least 2 members")

    def to_record(self) -> dict[str, Any]:
        return {
            "group_id": self.group_id,
            "group_kind": self.group_kind,
            "source_sha256": self.source_sha256,
            "representative_revision_id": self.representative.revision_id,
            "representative_source_path": self.representative.source_path,
            "distinct_occurrence_count": self.distinct_occurrence_count,
            "member_count": len(self.members),
            "presentation_only": self.presentation_only,
            "source_deletion_performed": self.source_deletion_performed,
        }


@dataclass(frozen=True)
class RankedCandidateView:
    """Transparent ranking provenance for one nonbinding retrieval candidate."""

    candidate: MultiSourceRetrievalCandidate
    original_rank: int
    diversified_rank: int
    raw_score: float
    exact_pts_seconds_rational: str
    occurrence_key: str
    duplicate_group_id: str | None
    selection_disposition: Literal[
        "SELECTED_PRIMARY",
        "SELECTED_DIVERSIFIED",
        "DEFERRED_BY_DIVERSITY_CAP",
    ]
    candidate_type: Literal["POINT"] = "POINT"
    evidence_class: Literal["MATCHED"] = "MATCHED"
    binding_eligible: bool = False
    duplicate_group_ids: tuple[str, ...] = ()

    def to_record(self) -> dict[str, Any]:
        return {
            "revision_id": self.candidate.revision_id,
            "occurrence_id": self.candidate.occurrence_id,
            "source_path": self.candidate.source_path,
            "source_sha256": self.candidate.source_sha256,
            "row_id": self.candidate.row_id,
            "original_rank": self.original_rank,
            "diversified_rank": self.diversified_rank,
            "raw_score": self.raw_score,
            "exact_pts_seconds_rational": self.exact_pts_seconds_rational,
            "occurrence_key": self.occurrence_key,
            "duplicate_group_id": self.duplicate_group_id,
            "duplicate_group_ids": list(self.duplicate_group_ids),
            "selection_disposition": self.selection_disposition,
            "candidate_type": self.candidate_type,
            "evidence_class": self.evidence_class,
            "binding_eligible": self.binding_eligible,
        }


@dataclass(frozen=True)
class CoverageLimitationReport:
    """Honest accounting of embedding mode, coverage gaps, and limitations."""

    embedding_mode: Literal["SYNTHETIC_FAKE_EMBEDDINGS", "LOCAL_EMBEDDINGS"]
    semantic_quality_claimed: bool
    synthetic_embeddings_notice: str | None
    manifest_occurrence_count: int
    represented_occurrence_count: int
    unrepresented_occurrences: tuple[dict[str, str], ...]
    empty_result_status: Literal["HAS_CANDIDATES", "NO_MATCHING_CANDIDATES"]
    unestablished_stream_count: int
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.embedding_mode == "SYNTHETIC_FAKE_EMBEDDINGS" and self.semantic_quality_claimed is not False:
            raise ValueError("SYNTHETIC_FAKE_EMBEDDINGS cannot claim semantic quality")

    def to_record(self) -> dict[str, Any]:
        return {
            "embedding_mode": self.embedding_mode,
            "semantic_quality_claimed": self.semantic_quality_claimed,
            "synthetic_embeddings_notice": self.synthetic_embeddings_notice,
            "manifest_occurrence_count": self.manifest_occurrence_count,
            "represented_occurrence_count": self.represented_occurrence_count,
            "unrepresented_occurrences": list(self.unrepresented_occurrences),
            "empty_result_status": self.empty_result_status,
            "unestablished_stream_count": self.unestablished_stream_count,
            "limitations": list(self.limitations),
        }


@dataclass(frozen=True)
class CandidateQualityReport:
    """Full read-only candidate diversity, grouping, and coverage report."""

    query: str
    manifest_digest: str | None
    generation_id: str | None
    space_id: str | None
    selected_candidates: tuple[RankedCandidateView, ...]
    deferred_candidates: tuple[RankedCandidateView, ...]
    duplicate_groups: tuple[DuplicateGroup, ...]
    coverage: CoverageLimitationReport

    def to_record(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "manifest_digest": self.manifest_digest,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "selected_candidates": [item.to_record() for item in self.selected_candidates],
            "deferred_candidates": [item.to_record() for item in self.deferred_candidates],
            "duplicate_groups": [item.to_record() for item in self.duplicate_groups],
            "coverage": self.coverage.to_record(),
        }


@dataclass(frozen=True)
class QueryFormulationEntry:
    query: str
    candidate_count: int
    top_score: float | None
    distinct_occurrences: tuple[str, ...]
    mean_rank_shift: float

    def to_record(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "candidate_count": self.candidate_count,
            "top_score": self.top_score,
            "distinct_occurrences": list(self.distinct_occurrences),
            "mean_rank_shift": self.mean_rank_shift,
        }


@dataclass(frozen=True)
class QueryFormulationComparison:
    entries: tuple[QueryFormulationEntry, ...]
    pairwise_jaccard: dict[str, float]
    embedding_mode: Literal["SYNTHETIC_FAKE_EMBEDDINGS", "LOCAL_EMBEDDINGS"]
    semantic_quality_claimed: bool
    synthetic_embeddings_notice: str | None

    def to_record(self) -> dict[str, Any]:
        return {
            "entries": [entry.to_record() for entry in self.entries],
            "pairwise_jaccard": dict(self.pairwise_jaccard),
            "embedding_mode": self.embedding_mode,
            "semantic_quality_claimed": self.semantic_quality_claimed,
            "synthetic_embeddings_notice": self.synthetic_embeddings_notice,
        }


def _group_id(kind: str, members: Sequence[MultiSourceRetrievalCandidate]) -> str:
    payload = {
        "kind": kind,
        "members": [
            {
                "revision_id": c.revision_id,
                "source_path": c.source_path,
                "source_sha256": c.source_sha256,
                "pts": c.source_sample_pts,
                "tb_num": c.source_timebase_num,
                "tb_den": c.source_timebase_den,
                "row_id": c.row_id,
            }
            for c in members
        ],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return f"grp_{hashlib.sha256(raw).hexdigest()[:16]}"


def _build_temporal_group(
    cluster: Sequence[MultiSourceRetrievalCandidate],
    sha: str,
) -> DuplicateGroup:
    members = tuple(sorted(cluster, key=_candidate_sort_key))
    return DuplicateGroup(
        group_id=_group_id("TEMPORAL_PROXIMITY_SAME_SOURCE", members),
        group_kind="TEMPORAL_PROXIMITY_SAME_SOURCE",
        source_sha256=sha,
        representative=members[0],
        members=members,
        distinct_occurrence_count=1,
    )


def _cluster_temporal_bucket(
    bucket: Sequence[MultiSourceRetrievalCandidate],
    sha: str,
    near_duplicate_window_seconds: Fraction,
    effective_max_span: Fraction,
) -> list[DuplicateGroup]:
    by_time = sorted(bucket, key=lambda c: (_exact_pts_fraction(c), _candidate_sort_key(c)))
    cluster: list[MultiSourceRetrievalCandidate] = [by_time[0]]
    result: list[DuplicateGroup] = []
    for cand in by_time[1:]:
        cand_pts = _exact_pts_fraction(cand)
        within_step = cand_pts - _exact_pts_fraction(cluster[-1]) <= near_duplicate_window_seconds
        within_span = cand_pts - _exact_pts_fraction(cluster[0]) <= effective_max_span
        if within_step and within_span:
            cluster.append(cand)
            continue
        if len(cluster) >= 2:
            result.append(_build_temporal_group(cluster, sha))
        cluster = [cand]
    if len(cluster) >= 2:
        result.append(_build_temporal_group(cluster, sha))
    return result


def _collect_group_ids_by_member(
    groups: Sequence[DuplicateGroup],
) -> dict[tuple[str, str, int | None, int], tuple[str, ...]]:
    collected: dict[tuple[str, str, int | None, int], list[str]] = {}
    for grp in groups:
        for member in grp.members:
            member_key = (member.revision_id, member.source_path, member.row_id, member.source_sample_pts)
            member_groups = collected.setdefault(member_key, [])
            if grp.group_id not in member_groups:
                member_groups.append(grp.group_id)
    return {key: tuple(ids) for key, ids in collected.items()}


def group_presentation_duplicates(
    candidates: Sequence[MultiSourceRetrievalCandidate],
    *,
    near_duplicate_window_seconds: Fraction = Fraction(2, 1),
    max_cluster_span_seconds: Fraction | None = None,
) -> tuple[DuplicateGroup, ...]:
    """Group identical-content occurrences and near-duplicate same-source points for presentation only.

    Direct callers default to a 2.0 second window unless they pass their index sampling interval.
    """
    if not isinstance(near_duplicate_window_seconds, Fraction) or near_duplicate_window_seconds < 0:
        raise ValueError("near_duplicate_window_seconds must be a non-negative Fraction")
    if max_cluster_span_seconds is None:
        effective_max_span = near_duplicate_window_seconds
    else:
        effective_max_span = _coerce_non_negative_fraction(
            max_cluster_span_seconds, "max_cluster_span_seconds"
        )
        if effective_max_span < near_duplicate_window_seconds:
            raise ValueError(
                "max_cluster_span_seconds must be >= near_duplicate_window_seconds"
            )
    ordered = sorted(candidates, key=_candidate_sort_key)
    for cand in ordered:
        _validate_candidate(cand, require_verified_stream=False)

    groups: list[DuplicateGroup] = []

    # 1. Identical-content occurrences sharing (source_sha256, exact rational PTS) across distinct locators.
    by_sha_pts: dict[tuple[str, Fraction], list[MultiSourceRetrievalCandidate]] = {}
    for cand in ordered:
        by_sha_pts.setdefault((cand.source_sha256, _exact_pts_fraction(cand)), []).append(cand)
    for (sha, _pts), bucket in sorted(by_sha_pts.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        distinct_locators = {_occurrence_group_key(c) for c in bucket}
        if len(distinct_locators) >= 2:
            members = tuple(bucket)
            groups.append(
                DuplicateGroup(
                    group_id=_group_id("IDENTICAL_CONTENT_OCCURRENCES", members),
                    group_kind="IDENTICAL_CONTENT_OCCURRENCES",
                    source_sha256=sha,
                    representative=members[0],
                    members=members,
                    distinct_occurrence_count=len(distinct_locators),
                )
            )

    # 2. Temporal proximity clustering within the same (revision_id, source_path, source_sha256).
    by_source: dict[tuple[str, str, str], list[MultiSourceRetrievalCandidate]] = {}
    for cand in ordered:
        by_source.setdefault((cand.revision_id, cand.source_path, cand.source_sha256), []).append(cand)
    for (_rev, _path, sha), bucket in sorted(by_source.items()):
        if len(bucket) < 2:
            continue
        groups.extend(
            _cluster_temporal_bucket(
                bucket, sha, near_duplicate_window_seconds, effective_max_span
            )
        )

    return tuple(groups)


def _detect_embedding_mode(
    candidates: Sequence[MultiSourceRetrievalCandidate],
    runtime: CheckedLocalSemanticRuntime | None,
) -> tuple[Literal["SYNTHETIC_FAKE_EMBEDDINGS", "LOCAL_EMBEDDINGS"], bool, str | None]:
    if runtime is not None:
        if not isinstance(runtime, CheckedLocalSemanticRuntime):
            raise TypeError("runtime must be CheckedLocalSemanticRuntime or None")
        if runtime.fake or runtime.semantic_space.model_identity == "vip-fvs-fake-embedder":
            return "SYNTHETIC_FAKE_EMBEDDINGS", False, SYNTHETIC_FAKE_EMBEDDINGS_NOTICE
        return "LOCAL_EMBEDDINGS", False, None
    return "SYNTHETIC_FAKE_EMBEDDINGS", False, SYNTHETIC_FAKE_EMBEDDINGS_NOTICE


def diversify_candidates(
    candidates: Sequence[MultiSourceRetrievalCandidate],
    *,
    manifest: MultiSourceManifest | None = None,
    runtime: CheckedLocalSemanticRuntime | None = None,
    config: CandidateQualityConfig | None = None,
    query: str = "",
) -> CandidateQualityReport:
    """Apply deterministic cross-source diversity and transparency without deleting sources."""
    cfg = config if config is not None else CandidateQualityConfig()
    if manifest is not None and not isinstance(manifest, MultiSourceManifest):
        raise TypeError("manifest must be MultiSourceManifest or None")

    ordered = sorted(candidates, key=_candidate_sort_key)
    for cand in ordered:
        _validate_candidate(cand, require_verified_stream=cfg.require_verified_stream)

    groups = group_presentation_duplicates(
        ordered,
        near_duplicate_window_seconds=cfg.near_duplicate_window_seconds,
        max_cluster_span_seconds=cfg.max_cluster_span_seconds,
    )
    group_ids_by_member = _collect_group_ids_by_member(groups)

    selected_list: list[tuple[MultiSourceRetrievalCandidate, Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"]]] = []
    deferred_list: list[MultiSourceRetrievalCandidate] = []
    occ_counts: dict[tuple[str, str], int] = {}
    sha_counts: dict[str, int] = {}

    if cfg.prefer_cross_source_diversity and ordered:
        queues: dict[tuple[str, str], list[MultiSourceRetrievalCandidate]] = {}
        for cand in ordered:
            queues.setdefault(_occurrence_group_key(cand), []).append(cand)
        occ_order = sorted(
            queues.keys(),
            key=lambda k: (_candidate_sort_key(queues[k][0]), k[0].encode("utf-8"), k[1].encode("utf-8")),
        )
        round_idx = 0
        while any(queues[k] for k in occ_order):
            for k in occ_order:
                if not queues[k]:
                    continue
                cand = queues[k].pop(0)
                ok_occ = cfg.max_per_occurrence is None or occ_counts.get(k, 0) < cfg.max_per_occurrence
                ok_sha = cfg.max_per_content_digest is None or sha_counts.get(cand.source_sha256, 0) < cfg.max_per_content_digest
                if ok_occ and ok_sha:
                    occ_counts[k] = occ_counts.get(k, 0) + 1
                    sha_counts[cand.source_sha256] = sha_counts.get(cand.source_sha256, 0) + 1
                    disp: Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"] = (
                        "SELECTED_PRIMARY" if round_idx == 0 and len(selected_list) == 0 else "SELECTED_DIVERSIFIED"
                    )
                    selected_list.append((cand, disp))
                else:
                    deferred_list.append(cand)
            round_idx += 1
    else:
        for idx, cand in enumerate(ordered):
            k = _occurrence_group_key(cand)
            ok_occ = cfg.max_per_occurrence is None or occ_counts.get(k, 0) < cfg.max_per_occurrence
            ok_sha = cfg.max_per_content_digest is None or sha_counts.get(cand.source_sha256, 0) < cfg.max_per_content_digest
            if ok_occ and ok_sha:
                occ_counts[k] = occ_counts.get(k, 0) + 1
                sha_counts[cand.source_sha256] = sha_counts.get(cand.source_sha256, 0) + 1
                selected_list.append((cand, "SELECTED_PRIMARY" if idx == 0 else "SELECTED_DIVERSIFIED"))
            else:
                deferred_list.append(cand)

    def _to_view(
        cand: MultiSourceRetrievalCandidate,
        div_rank: int,
        disposition: Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED", "DEFERRED_BY_DIVERSITY_CAP"],
    ) -> RankedCandidateView:
        pts_frac = _exact_pts_fraction(cand)
        member_key = (cand.revision_id, cand.source_path, cand.row_id, cand.source_sample_pts)
        member_group_ids = group_ids_by_member.get(member_key, ())
        return RankedCandidateView(
            candidate=cand,
            original_rank=cand.rank,
            diversified_rank=div_rank,
            raw_score=float(cand.score),
            exact_pts_seconds_rational=f"{pts_frac.numerator}/{pts_frac.denominator}",
            occurrence_key=_occurrence_key(cand),
            duplicate_group_id=member_group_ids[0] if member_group_ids else None,
            duplicate_group_ids=member_group_ids,
            selection_disposition=disposition,
        )

    selected_views = tuple(
        _to_view(cand, idx, disp) for idx, (cand, disp) in enumerate(selected_list, start=1)
    )
    deferred_views = tuple(
        _to_view(cand, len(selected_views) + idx, "DEFERRED_BY_DIVERSITY_CAP")
        for idx, cand in enumerate(deferred_list, start=1)
    )

    represented_keys = {_occurrence_group_key(c) for c in ordered}
    unrepresented: list[dict[str, str]] = []
    if manifest is not None:
        manifest_count = len(manifest.entries)
        for entry in manifest.entries:
            if (entry.revision_id, str(entry.source_path)) not in represented_keys:
                unrepresented.append({
                    "revision_id": entry.revision_id,
                    "source_path": str(entry.source_path),
                    "source_sha256": entry.source_sha256,
                })
        represented_count = manifest_count - len(unrepresented)
    else:
        manifest_count = len(represented_keys)
        represented_count = len(represented_keys)

    emb_mode, quality_claimed, notice = _detect_embedding_mode(ordered, runtime)
    unestablished_count = sum(1 for c in ordered if c.stream_attribution_state != "VERIFIED")
    limitations: list[str] = [
        "NONBINDING_POINT_CANDIDATES_NOT_CUT_BOUNDARIES",
        "PRESENTATION_ONLY_GROUPING_NO_SOURCE_DELETION",
    ]
    if emb_mode == "SYNTHETIC_FAKE_EMBEDDINGS":
        limitations.append("SYNTHETIC_FAKE_EMBEDDINGS_NOT_SEMANTIC_EVALUATION")
    if unrepresented:
        limitations.append("PARTIAL_MANIFEST_COVERAGE_SOME_OCCURRENCES_UNREPRESENTED")
    if unestablished_count:
        limitations.append("UNESTABLISHED_STREAM_ATTRIBUTION_PRESENT")

    coverage = CoverageLimitationReport(
        embedding_mode=emb_mode,
        semantic_quality_claimed=quality_claimed,
        synthetic_embeddings_notice=notice,
        manifest_occurrence_count=manifest_count,
        represented_occurrence_count=represented_count,
        unrepresented_occurrences=tuple(unrepresented),
        empty_result_status="HAS_CANDIDATES" if ordered else "NO_MATCHING_CANDIDATES",
        unestablished_stream_count=unestablished_count,
        limitations=tuple(limitations),
    )

    resolved_query = query or (ordered[0].query if ordered else "")
    return CandidateQualityReport(
        query=resolved_query,
        manifest_digest=manifest.manifest_digest if manifest is not None else None,
        generation_id=ordered[0].generation_id if ordered else None,
        space_id=ordered[0].space_id if ordered else None,
        selected_candidates=selected_views,
        deferred_candidates=deferred_views,
        duplicate_groups=groups,
        coverage=coverage,
    )


def compare_query_formulations(
    results_by_query: Mapping[str, Sequence[MultiSourceRetrievalCandidate]],
    *,
    manifest: MultiSourceManifest | None = None,
    runtime: CheckedLocalSemanticRuntime | None = None,
    config: CandidateQualityConfig | None = None,
) -> QueryFormulationComparison:
    """Compare deterministic candidate quality across multiple query formulations."""
    if not isinstance(results_by_query, Mapping) or not results_by_query:
        raise ValueError("NO_QUERIES")
    queries = sorted(results_by_query.keys())
    if any(not isinstance(q, str) or not q.strip() for q in queries):
        raise ValueError("NO_QUERIES")

    entries: list[QueryFormulationEntry] = []
    sets_by_query: dict[str, set[tuple[str, Fraction]]] = {}
    all_cands: list[MultiSourceRetrievalCandidate] = []
    for q in queries:
        cands = tuple(results_by_query[q])
        all_cands.extend(cands)
        report = diversify_candidates(cands, manifest=manifest, runtime=runtime, config=config, query=q)
        top_score = max((v.raw_score for v in report.selected_candidates), default=None)
        shifts = [abs(v.diversified_rank - v.original_rank) for v in report.selected_candidates]
        mean_shift = (sum(shifts) / len(shifts)) if shifts else 0.0
        distinct_occs = tuple(sorted({v.occurrence_key for v in report.selected_candidates}))
        entries.append(
            QueryFormulationEntry(
                query=q,
                candidate_count=len(cands),
                top_score=top_score,
                distinct_occurrences=distinct_occs,
                mean_rank_shift=mean_shift,
            )
        )
        sets_by_query[q] = {
            (_occurrence_key(c), _exact_pts_fraction(c))
            for c in cands
        }

    pairwise_jaccard: dict[str, float] = {}
    for i, qa in enumerate(queries):
        for qb in queries[i + 1 :]:
            sa, sb = sets_by_query[qa], sets_by_query[qb]
            union = sa | sb
            pairwise_jaccard[f"{qa}|{qb}"] = (len(sa & sb) / len(union)) if union else 0.0

    emb_mode, quality_claimed, notice = _detect_embedding_mode(all_cands, runtime)
    return QueryFormulationComparison(
        entries=tuple(entries),
        pairwise_jaccard=pairwise_jaccard,
        embedding_mode=emb_mode,
        semantic_quality_claimed=quality_claimed,
        synthetic_embeddings_notice=notice,
    )


__all__ = [
    "CandidateQualityConfig",
    "CandidateQualityReport",
    "CoverageLimitationReport",
    "DuplicateGroup",
    "QueryFormulationComparison",
    "QueryFormulationEntry",
    "RankedCandidateView",
    "SYNTHETIC_FAKE_EMBEDDINGS_NOTICE",
    "compare_query_formulations",
    "diversify_candidates",
    "group_presentation_duplicates",
]
