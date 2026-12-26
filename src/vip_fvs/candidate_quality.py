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

# Coupled to the v1 persistent local index sampling policy (`coarse-pts-4.5s`,
# `SAMPLING_INTERVAL_SECONDS = 4.5` in `experiments/persistent_local_index/model_space.py`)
# without introducing a runtime import from `experiments/persistent_local_index`.
DEFAULT_NEAR_DUPLICATE_WINDOW_SECONDS = Fraction(9, 2)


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


@dataclass(frozen=True)
class CandidateQualityConfig:
    """Deterministic cross-source diversity and quality analysis parameters."""

    max_per_occurrence: int | None = None
    max_per_content_digest: int | None = None
    near_duplicate_window_seconds: Fraction = DEFAULT_NEAR_DUPLICATE_WINDOW_SECONDS
    prefer_cross_source_diversity: bool = True
    require_verified_stream: bool = False

    def __post_init__(self) -> None:
        for name in ("max_per_occurrence", "max_per_content_digest"):
            val = getattr(self, name)
            if val is not None and (type(val) is not int or val < 1):
                raise ValueError(f"{name} must be a positive integer or None")
        win = self.near_duplicate_window_seconds
        if isinstance(win, tuple) and len(win) == 2:
            if type(win[0]) is not int or type(win[1]) is not int or win[1] <= 0:
                raise ValueError("near_duplicate_window_seconds tuple must be (int, positive int)")
            win = Fraction(win[0], win[1])
            object.__setattr__(self, "near_duplicate_window_seconds", win)
        elif not isinstance(win, Fraction):
            raise TypeError("near_duplicate_window_seconds must be Fraction or (num, den)")
        if win < 0:
            raise ValueError("near_duplicate_window_seconds must be non-negative")
        if not isinstance(self.prefer_cross_source_diversity, bool):
            raise TypeError("prefer_cross_source_diversity must be bool")
        if not isinstance(self.require_verified_stream, bool):
            raise TypeError("require_verified_stream must be bool")

    def to_record(self) -> dict[str, Any]:
        return {
            "max_per_occurrence": self.max_per_occurrence,
            "max_per_content_digest": self.max_per_content_digest,
            "near_duplicate_window_seconds": {
                "numerator": self.near_duplicate_window_seconds.numerator,
                "denominator": self.near_duplicate_window_seconds.denominator,
            },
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


def group_presentation_duplicates(
    candidates: Sequence[MultiSourceRetrievalCandidate],
    *,
    near_duplicate_window_seconds: Fraction = DEFAULT_NEAR_DUPLICATE_WINDOW_SECONDS,
) -> tuple[DuplicateGroup, ...]:
    """Group identical-content occurrences and near-duplicate same-source points for presentation only."""
    if not isinstance(near_duplicate_window_seconds, Fraction) or near_duplicate_window_seconds < 0:
        raise ValueError("near_duplicate_window_seconds must be a non-negative Fraction")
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
        by_time = sorted(bucket, key=lambda c: (_exact_pts_fraction(c), _candidate_sort_key(c)))
        cluster: list[MultiSourceRetrievalCandidate] = [by_time[0]]
        for cand in by_time[1:]:
            if _exact_pts_fraction(cand) - _exact_pts_fraction(cluster[0]) <= near_duplicate_window_seconds:
                cluster.append(cand)
            else:
                if len(cluster) >= 2:
                    members = tuple(sorted(cluster, key=_candidate_sort_key))
                    groups.append(
                        DuplicateGroup(
                            group_id=_group_id("TEMPORAL_PROXIMITY_SAME_SOURCE", members),
                            group_kind="TEMPORAL_PROXIMITY_SAME_SOURCE",
                            source_sha256=sha,
                            representative=members[0],
                            members=members,
                            distinct_occurrence_count=1,
                        )
                    )
                cluster = [cand]
        if len(cluster) >= 2:
            members = tuple(sorted(cluster, key=_candidate_sort_key))
            groups.append(
                DuplicateGroup(
                    group_id=_group_id("TEMPORAL_PROXIMITY_SAME_SOURCE", members),
                    group_kind="TEMPORAL_PROXIMITY_SAME_SOURCE",
                    source_sha256=sha,
                    representative=members[0],
                    members=members,
                    distinct_occurrence_count=1,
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


def _member_key(candidate: MultiSourceRetrievalCandidate) -> tuple[str, str, int | None, int]:
    return (
        candidate.revision_id,
        candidate.source_path,
        candidate.row_id,
        candidate.source_sample_pts,
    )


def _index_duplicate_group_ids(
    groups: Sequence[DuplicateGroup],
) -> dict[tuple[str, str, int | None, int], tuple[str, ...]]:
    ids_by_member: dict[tuple[str, str, int | None, int], list[str]] = {}
    for grp in groups:
        for member in grp.members:
            ids = ids_by_member.setdefault(_member_key(member), [])
            if grp.group_id not in ids:
                ids.append(grp.group_id)
    return {key: tuple(ids) for key, ids in ids_by_member.items()}


def _round_robin_candidates(
    ordered: Sequence[MultiSourceRetrievalCandidate],
) -> list[tuple[MultiSourceRetrievalCandidate, int]]:
    queues: dict[tuple[str, str], list[MultiSourceRetrievalCandidate]] = {}
    for cand in ordered:
        queues.setdefault(_occurrence_group_key(cand), []).append(cand)
    occ_order = sorted(
        queues.keys(),
        key=lambda k: (_candidate_sort_key(queues[k][0]), k[0].encode("utf-8"), k[1].encode("utf-8")),
    )
    stream: list[tuple[MultiSourceRetrievalCandidate, int]] = []
    round_idx = 0
    while any(queues[k] for k in occ_order):
        for k in occ_order:
            if queues[k]:
                stream.append((queues[k].pop(0), round_idx))
        round_idx += 1
    return stream


def _within_diversity_caps(
    cand: MultiSourceRetrievalCandidate,
    occ_counts: Mapping[tuple[str, str], int],
    sha_counts: Mapping[str, int],
    cfg: CandidateQualityConfig,
) -> bool:
    key = _occurrence_group_key(cand)
    ok_occ = cfg.max_per_occurrence is None or occ_counts.get(key, 0) < cfg.max_per_occurrence
    ok_sha = (
        cfg.max_per_content_digest is None
        or sha_counts.get(cand.source_sha256, 0) < cfg.max_per_content_digest
    )
    return ok_occ and ok_sha


def _partition_candidates_by_caps(
    ordered: Sequence[MultiSourceRetrievalCandidate],
    cfg: CandidateQualityConfig,
) -> tuple[
    list[tuple[MultiSourceRetrievalCandidate, Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"]]],
    list[MultiSourceRetrievalCandidate],
]:
    selected_list: list[tuple[MultiSourceRetrievalCandidate, Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"]]] = []
    deferred_list: list[MultiSourceRetrievalCandidate] = []
    occ_counts: dict[tuple[str, str], int] = {}
    sha_counts: dict[str, int] = {}
    if cfg.prefer_cross_source_diversity:
        stream = _round_robin_candidates(ordered)
    else:
        stream = [(cand, idx) for idx, cand in enumerate(ordered)]
    for cand, order_marker in stream:
        if _within_diversity_caps(cand, occ_counts, sha_counts, cfg):
            key = _occurrence_group_key(cand)
            occ_counts[key] = occ_counts.get(key, 0) + 1
            sha_counts[cand.source_sha256] = sha_counts.get(cand.source_sha256, 0) + 1
            is_primary = order_marker == 0 and not selected_list
            disp: Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"] = (
                "SELECTED_PRIMARY" if is_primary else "SELECTED_DIVERSIFIED"
            )
            selected_list.append((cand, disp))
        else:
            deferred_list.append(cand)
    return selected_list, deferred_list


def _build_ranked_view(
    cand: MultiSourceRetrievalCandidate,
    div_rank: int,
    disposition: Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED", "DEFERRED_BY_DIVERSITY_CAP"],
    group_ids_by_member: Mapping[tuple[str, str, int | None, int], tuple[str, ...]],
) -> RankedCandidateView:
    pts_frac = _exact_pts_fraction(cand)
    member_group_ids = group_ids_by_member.get(_member_key(cand), ())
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


def _build_candidate_views(
    selected_list: Sequence[tuple[MultiSourceRetrievalCandidate, Literal["SELECTED_PRIMARY", "SELECTED_DIVERSIFIED"]]],
    deferred_list: Sequence[MultiSourceRetrievalCandidate],
    group_ids_by_member: Mapping[tuple[str, str, int | None, int], tuple[str, ...]],
) -> tuple[tuple[RankedCandidateView, ...], tuple[RankedCandidateView, ...]]:
    selected_views = tuple(
        _build_ranked_view(cand, idx, disp, group_ids_by_member)
        for idx, (cand, disp) in enumerate(selected_list, start=1)
    )
    deferred_views = tuple(
        _build_ranked_view(cand, len(selected_views) + idx, "DEFERRED_BY_DIVERSITY_CAP", group_ids_by_member)
        for idx, cand in enumerate(deferred_list, start=1)
    )
    return selected_views, deferred_views


def _compute_manifest_coverage(
    ordered: Sequence[MultiSourceRetrievalCandidate],
    manifest: MultiSourceManifest | None,
) -> tuple[int, int, tuple[dict[str, str], ...]]:
    represented_keys = {_occurrence_group_key(c) for c in ordered}
    if manifest is None:
        count = len(represented_keys)
        return count, count, ()
    unrepresented = tuple(
        {
            "revision_id": entry.revision_id,
            "source_path": str(entry.source_path),
            "source_sha256": entry.source_sha256,
        }
        for entry in manifest.entries
        if (entry.revision_id, str(entry.source_path)) not in represented_keys
    )
    manifest_count = len(manifest.entries)
    return manifest_count, manifest_count - len(unrepresented), unrepresented


def _build_coverage_report(
    ordered: Sequence[MultiSourceRetrievalCandidate],
    manifest: MultiSourceManifest | None,
    runtime: CheckedLocalSemanticRuntime | None,
) -> CoverageLimitationReport:
    manifest_count, represented_count, unrepresented = _compute_manifest_coverage(ordered, manifest)
    emb_mode, quality_claimed, notice = _detect_embedding_mode(ordered, runtime)
    unestablished_count = sum(c.stream_attribution_state != "VERIFIED" for c in ordered)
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
    return CoverageLimitationReport(
        embedding_mode=emb_mode,
        semantic_quality_claimed=quality_claimed,
        synthetic_embeddings_notice=notice,
        manifest_occurrence_count=manifest_count,
        represented_occurrence_count=represented_count,
        unrepresented_occurrences=unrepresented,
        empty_result_status="HAS_CANDIDATES" if ordered else "NO_MATCHING_CANDIDATES",
        unestablished_stream_count=unestablished_count,
        limitations=tuple(limitations),
    )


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
        ordered, near_duplicate_window_seconds=cfg.near_duplicate_window_seconds
    )
    group_ids_by_member = _index_duplicate_group_ids(groups)
    selected_list, deferred_list = _partition_candidates_by_caps(ordered, cfg)
    selected_views, deferred_views = _build_candidate_views(
        selected_list, deferred_list, group_ids_by_member
    )
    coverage = _build_coverage_report(ordered, manifest, runtime)

    first = ordered[0] if ordered else None
    resolved_query = query or getattr(first, "query", "")
    return CandidateQualityReport(
        query=resolved_query,
        manifest_digest=getattr(manifest, "manifest_digest", None),
        generation_id=getattr(first, "generation_id", None),
        space_id=getattr(first, "space_id", None),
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
    "DEFAULT_NEAR_DUPLICATE_WINDOW_SECONDS",
    "DuplicateGroup",
    "QueryFormulationComparison",
    "QueryFormulationEntry",
    "RankedCandidateView",
    "SYNTHETIC_FAKE_EMBEDDINGS_NOTICE",
    "compare_query_formulations",
    "diversify_candidates",
    "group_presentation_duplicates",
]
