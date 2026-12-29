"""Pure helpers for synthetic, blinded retrieval-utility studies.

This module deliberately performs no I/O. It adapts frozen retrieval outputs
and human labels into reproducible study records; it does not rank production
results or establish operational/product qualification.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import hashlib
import hmac
import itertools
import math
import re
import unicodedata
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Sequence


@dataclass(frozen=True)
class MetadataVideo:
    """A video and explicitly selected textual metadata for the lexical arm."""

    video_id: str
    revision_id: str
    title: str = ""
    description: str = ""
    tags: tuple[str, ...] = ()
    semantic_score: float | None = None  # intentionally ignored by lexical ranking


@dataclass(frozen=True)
class StudyQuery:
    """A frozen query item supplied identically to each comparison arm."""

    query_id: str
    text: str
    confirmed_no_match: bool = False


@dataclass(frozen=True)
class VideoCandidate:
    """A ranked video result from one arm, pooled by source video identity."""

    candidate_id: str
    arm_id: str
    query_id: str
    video_id: str
    source_revision_id: str
    rank: int
    score: float | None = None


@dataclass(frozen=True)
class TemporalCandidate:
    """A source-native half-open candidate window from one retrieval arm."""

    candidate_id: str
    arm_id: str
    query_id: str
    video_id: str
    source_occurrence_id: str
    source_revision_id: str
    stream_id: str
    timebase_num: int
    timebase_den: int
    start_pts: int
    end_pts_exclusive: int
    rank: int
    score: float | None = None
    locator: str = ""


@dataclass(frozen=True)
class MomentCluster:
    cluster_id: str
    query_id: str
    video_id: str
    source_occurrence_id: str
    source_revision_id: str
    stream_id: str
    timebase_num: int
    timebase_den: int
    start_pts: int
    end_pts_exclusive: int
    member_ids: tuple[str, ...]
    representative_id: str
    raw_ranks: tuple[tuple[str, int], ...]
    raw_arms: tuple[tuple[str, str], ...]
    raw_scores: tuple[tuple[str, float | None], ...]
    raw_locators: tuple[tuple[str, str], ...]
    raw_intervals: tuple[tuple[str, int, int], ...]
    duplicate_burden: int


@dataclass(frozen=True)
class StudyLabels:
    """Independent judgments and adjudicated labels remain distinct values."""

    independent: Mapping[str, tuple[Mapping[str, Any], ...]]
    adjudicated: Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class JudgmentBundles:
    public_records: tuple[Mapping[str, Any], ...]
    private_resolvers: tuple[Mapping[str, Any], ...]
    private_rankings: tuple[Mapping[str, Any], ...]


def freeze_study_labels(
    independent: Mapping[str, Sequence[Mapping[str, Any]]],
    adjudicated: Mapping[str, Mapping[str, Any]],
) -> StudyLabels:
    """Copy and freeze independent judge inputs separately from adjudications."""
    independent_frozen: dict[str, tuple[Mapping[str, Any], ...]] = {}
    adjudicated_frozen: dict[str, Mapping[str, Any]] = {}
    for judge_id, rows in independent.items():
        _required_text(judge_id, "judge_id")
        independent_frozen[judge_id] = tuple(_freeze_value(row) for row in rows)
    for judge_id, row in adjudicated.items():
        _required_text(judge_id, "judge_id")
        adjudicated_frozen[judge_id] = _freeze_value(row)
    return StudyLabels(MappingProxyType(independent_frozen), MappingProxyType(adjudicated_frozen))


def _positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_value(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze_value(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze_value(item) for item in value)
    return value


def _required_text(value: Any, field: str) -> str:
    if type(value) is not str or not value.strip() or "\0" in value:
        raise ValueError(f"INVALID_{field.upper()}")
    return value


def _tokenize(text: str) -> frozenset[str]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return frozenset(re.findall(r"[^\W_]+", normalized, flags=re.UNICODE))


def _candidate_key(candidate: TemporalCandidate) -> tuple[Any, ...]:
    return (
        candidate.query_id, candidate.video_id, candidate.source_occurrence_id,
        candidate.source_revision_id, candidate.stream_id,
        candidate.timebase_num, candidate.timebase_den,
    )


def _validate_candidate(candidate: TemporalCandidate) -> None:
    for name in ("candidate_id", "arm_id", "query_id", "video_id", "source_occurrence_id",
                 "source_revision_id", "stream_id"):
        _required_text(getattr(candidate, name), name)
    if (not _positive_int(candidate.timebase_num) or not _positive_int(candidate.timebase_den)
            or math.gcd(candidate.timebase_num, candidate.timebase_den) != 1):
        raise ValueError("INVALID_CANONICAL_TIMEBASE")
    if (type(candidate.start_pts) is not int or type(candidate.end_pts_exclusive) is not int
            or candidate.end_pts_exclusive <= candidate.start_pts):
        raise ValueError("INVALID_HALF_OPEN_PTS_INTERVAL")
    if not _positive_int(candidate.rank):
        raise ValueError("INVALID_CANDIDATE_RANK")
    if candidate.score is not None and (
        isinstance(candidate.score, bool) or not isinstance(candidate.score, (float, int))
        or not math.isfinite(candidate.score)
    ):
        raise ValueError("INVALID_CANDIDATE_SCORE")
    if type(candidate.locator) is not str:
        raise ValueError("INVALID_PRIVATE_LOCATOR")


def rank_metadata_videos(
    query: str, videos: Sequence[MetadataVideo], *, top_k: int,
    zero_match_policy: str = "MATCHES_ONLY",
) -> tuple[tuple[str, str, int, int], ...]:
    """Rank by count of distinct query-token matches in frozen text fields.

    Returns ``(video_id, revision_id, 1-based rank, matched-token-count)``.
    Semantic scores are deliberately ignored.
    """
    if (type(query) is not str or not query.strip() or not _positive_int(top_k)
            or zero_match_policy not in {"FORCED_TOP_K", "MATCHES_ONLY"}):
        raise ValueError("INVALID_METADATA_QUERY_OR_TOP_K")
    query_tokens = _tokenize(query)
    if not query_tokens:
        raise ValueError("EMPTY_METADATA_QUERY_TOKENS")
    seen: set[tuple[str, str]] = set()
    scored: list[tuple[str, str, int]] = []
    for video in videos:
        if not isinstance(video, MetadataVideo):
            raise ValueError("INVALID_METADATA_VIDEO")
        video_id = _required_text(video.video_id, "video_id")
        revision_id = _required_text(video.revision_id, "revision_id")
        identity = (video_id, revision_id)
        if identity in seen:
            raise ValueError("DUPLICATE_METADATA_VIDEO_REVISION")
        seen.add(identity)
        if (type(video.title) is not str or type(video.description) is not str
                or type(video.tags) is not tuple or any(type(tag) is not str for tag in video.tags)):
            raise ValueError("INVALID_FROZEN_METADATA_FIELDS")
        tokens = _tokenize(" ".join((video.title, video.description, *video.tags)))
        scored.append((video_id, revision_id, len(query_tokens & tokens)))
    if zero_match_policy == "MATCHES_ONLY":
        scored = [item for item in scored if item[2] > 0]
    scored.sort(key=lambda item: (-item[2], item[0], item[1]))
    return tuple((vid, rev, rank, score) for rank, (vid, rev, score) in enumerate(scored[:top_k], 1))


def video_candidates_from_metadata_ranking(
    query: StudyQuery,
    ranked_rows: Sequence[tuple[str, str, int, int]],
    *, arm_id: str = "metadata", zero_match_policy: str = "MATCHES_ONLY",
) -> tuple[VideoCandidate, ...]:
    """Convert lexical rank output into the shared video judgment pool."""
    if not isinstance(query, StudyQuery):
        raise ValueError("INVALID_STUDY_QUERY")
    _required_text(query.query_id, "query_id")
    _required_text(query.text, "query_text")
    _required_text(arm_id, "arm_id")
    if zero_match_policy not in {"MATCHES_ONLY", "FORCED_TOP_K"}:
        raise ValueError("INVALID_METADATA_ZERO_MATCH_POLICY")
    if zero_match_policy == "FORCED_TOP_K" and arm_id != "metadata_forced_top_k_sensitivity":
        raise ValueError("FORCED_TOP_K_REQUIRES_SENSITIVITY_ARM_ID")
    if zero_match_policy == "MATCHES_ONLY" and arm_id != "metadata":
        raise ValueError("MATCHES_ONLY_REQUIRES_PRIMARY_METADATA_ARM_ID")
    if type(query.confirmed_no_match) is not bool:
        raise ValueError("INVALID_NO_MATCH_STATUS")
    candidates: list[VideoCandidate] = []
    seen: set[tuple[str, str]] = set()
    seen_ranks: set[int] = set()
    for row in ranked_rows:
        if (not isinstance(row, tuple) or len(row) != 4
                or not _positive_int(row[2]) or row[2] in seen_ranks
                or type(row[3]) is not int or row[3] < 0):
            raise ValueError("INVALID_METADATA_RANKING_ROW")
        seen_ranks.add(row[2])
        video_id = _required_text(row[0], "video_id")
        revision_id = _required_text(row[1], "source_revision_id")
        identity = (video_id, revision_id)
        if identity in seen:
            raise ValueError("DUPLICATE_METADATA_RANKING_IDENTITY")
        seen.add(identity)
        if zero_match_policy == "MATCHES_ONLY" and row[3] == 0:
            raise ValueError("ZERO_SCORE_IN_MATCHES_ONLY_RANKING")
        candidate_id = f"{arm_id}:" + hashlib.sha256(
            f"{query.query_id}\0{video_id}\0{revision_id}".encode("utf-8")
        ).hexdigest()
        candidates.append(VideoCandidate(candidate_id, arm_id, query.query_id, video_id,
                                         revision_id, row[2], row[3]))
    return tuple(candidates)


def temporal_candidate_from_video_window_hit(
    hit: Any,
    *,
    candidate_id: str,
    arm_id: str,
    query_id: str,
    video_id: str,
    source_occurrence_id: str | None = None,
) -> TemporalCandidate:
    """Adapt the existing VIDEO_WINDOW hit contract without losing source identity."""
    bindings = getattr(hit, "occurrence_bindings", None)
    if not isinstance(bindings, tuple) or not bindings:
        raise ValueError("VIDEO_WINDOW_SOURCE_BINDING_MISSING")
    if source_occurrence_id is None:
        if len(bindings) != 1:
            raise ValueError("VIDEO_WINDOW_SOURCE_BINDING_AMBIGUOUS")
        binding = bindings[0]
    else:
        matching = [item for item in bindings
                    if getattr(item, "occurrence_id", None) == source_occurrence_id]
        if len(matching) != 1:
            raise ValueError("VIDEO_WINDOW_SOURCE_BINDING_AMBIGUOUS")
        binding = matching[0]
    try:
        candidate = TemporalCandidate(
            candidate_id=candidate_id, arm_id=arm_id, query_id=query_id, video_id=video_id,
            source_occurrence_id=binding.occurrence_id, source_revision_id=binding.source_revision_id,
            stream_id=f"stream:{hit.stream_index}", timebase_num=hit.timebase_num,
            timebase_den=hit.timebase_den, start_pts=hit.start_pts,
            end_pts_exclusive=hit.end_pts_exclusive, rank=hit.rank, score=hit.score,
        )
    except AttributeError as exc:
        raise ValueError("INVALID_VIDEO_WINDOW_HIT_CONTRACT") from exc
    _validate_candidate(candidate)
    if type(hit.stream_index) is not int or hit.stream_index < 0:
        raise ValueError("INVALID_VIDEO_WINDOW_STREAM_ID")
    return candidate


_ORDINAL_MAP: Mapping[str, int] = MappingProxyType({
    "NOT_USEFUL": 0,
    "PARTLY_USEFUL": 1,
    "USEFUL": 2,
})
_ORDINAL_VALUES: Mapping[str | int, int] = MappingProxyType({
    "NOT_USEFUL": 0,
    "PARTLY_USEFUL": 1,
    "USEFUL": 2,
    0: 0,
    1: 1,
    2: 2,
})
_VALID_EXECUTION_STATUSES = frozenset({"COMPLETED", "FAILED", "NOT_RUN", "MISSING"})
_VALID_ANSWERABILITY = frozenset({"ANSWERABLE", "CONFIRMED_NO_MATCH", "UNKNOWN_OR_NOT_EVALUABLE"})
_VALID_JUDGEABILITY = frozenset({"JUDGEABLE", "CANNOT_JUDGE"})
_VALID_USEFULNESS = frozenset({"NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"})


def _require(condition: bool, error_code: str) -> None:
    if not condition:
        raise ValueError(error_code)


def _all_nonempty_strs(values: Iterable[Any]) -> bool:
    return all(type(value) is str and bool(value.strip()) for value in values)


def _ratio(numerator: int, denominator: int) -> Mapping[str, Any]:
    if not denominator:
        return {"status": "NOT_EVALUABLE", "numerator": 0, "denominator": 0, "value": None}
    return {
        "status": "EVALUABLE",
        "numerator": numerator,
        "denominator": denominator,
        "value": Fraction(numerator, denominator),
    }


def _incomplete_ratio(numerator: int, denominator: int, complete: bool) -> Mapping[str, Any]:
    if complete:
        return _ratio(numerator, denominator)
    return {
        "status": "NOT_EVALUABLE",
        "reason": "INCOMPLETE_EXECUTION_UNIVERSE",
        "numerator": numerator,
        "denominator": denominator,
        "value": None,
    }


def _within_cluster_span_bound(combined: Sequence[TemporalCandidate]) -> bool:
    span = max(item.end_pts_exclusive for item in combined) - min(item.start_pts for item in combined)
    longest = max(item.end_pts_exclusive - item.start_pts for item in combined)
    return 2 * span <= 3 * longest


def _complete_link_merge_ratio(
    left: tuple[TemporalCandidate, ...],
    right: tuple[TemporalCandidate, ...],
) -> Fraction | None:
    cross_ratios: list[Fraction] = []
    for first in left:
        for second in right:
            overlap_end = min(first.end_pts_exclusive, second.end_pts_exclusive)
            overlap_start = max(first.start_pts, second.start_pts)
            intersection = max(0, overlap_end - overlap_start)
            shorter = min(
                first.end_pts_exclusive - first.start_pts,
                second.end_pts_exclusive - second.start_pts,
            )
            if 2 * intersection < shorter:
                return None
            cross_ratios.append(Fraction(intersection, shorter))
    if not _within_cluster_span_bound(left + right):
        return None
    return min(cross_ratios)


def _collect_eligible_merges(
    clusters: Sequence[tuple[TemporalCandidate, ...]],
) -> list[tuple[Fraction, tuple[str, ...], int, int]]:
    eligible: list[tuple[Fraction, tuple[str, ...], int, int]] = []
    for left_index in range(len(clusters)):
        for right_index in range(left_index + 1, len(clusters)):
            merge_ratio = _complete_link_merge_ratio(clusters[left_index], clusters[right_index])
            if merge_ratio is None:
                continue
            combined = clusters[left_index] + clusters[right_index]
            member_ids = tuple(sorted(item.candidate_id for item in combined))
            eligible.append((merge_ratio, member_ids, left_index, right_index))
    return eligible


def _find_best_merge(
    clusters: Sequence[tuple[TemporalCandidate, ...]],
) -> tuple[int, int] | None:
    eligible = _collect_eligible_merges(clusters)
    if not eligible:
        return None
    best_ratio = max(row[0] for row in eligible)
    best = min((row for row in eligible if row[0] == best_ratio), key=lambda row: row[1])
    return best[2], best[3]


def _merge_identity_clusters(
    rows: list[TemporalCandidate],
) -> list[tuple[TemporalCandidate, ...]]:
    rows.sort(key=lambda item: item.candidate_id)
    clusters: list[tuple[TemporalCandidate, ...]] = [(row,) for row in rows]
    while True:
        best_pair = _find_best_merge(clusters)
        if best_pair is None:
            return clusters
        left_index, right_index = best_pair
        merged = tuple(
            sorted(clusters[left_index] + clusters[right_index], key=lambda item: item.candidate_id)
        )
        clusters = [
            cluster for idx, cluster in enumerate(clusters)
            if idx not in (left_index, right_index)
        ]
        clusters.append(merged)
        clusters.sort(key=lambda group: tuple(item.candidate_id for item in group))


def _finalize_moment_cluster(
    identity: tuple[Any, ...],
    members: tuple[TemporalCandidate, ...],
) -> MomentCluster:
    member_ids: list[str] = []
    raw_ranks: list[tuple[str, int]] = []
    raw_arms: list[tuple[str, str]] = []
    raw_scores: list[tuple[str, float | None]] = []
    raw_locators: list[tuple[str, str]] = []
    raw_intervals: list[tuple[str, int, int]] = []
    for item in sorted(members, key=lambda member: member.candidate_id):
        member_ids.append(item.candidate_id)
        raw_ranks.append((item.candidate_id, item.rank))
        raw_arms.append((item.candidate_id, item.arm_id))
        raw_scores.append((item.candidate_id, item.score))
        raw_locators.append((item.candidate_id, item.locator))
        raw_intervals.append((item.candidate_id, item.start_pts, item.end_pts_exclusive))
    start = min(item.start_pts for item in members)
    end = max(item.end_pts_exclusive for item in members)
    representative = min(members, key=lambda item: (item.rank, item.candidate_id, item.arm_id))
    cluster_material = (*identity, start, end, *member_ids)
    digest = hashlib.sha256("\0".join(map(str, cluster_material)).encode("utf-8")).hexdigest()
    return MomentCluster(
        cluster_id=f"cluster:{digest}",
        query_id=identity[0],
        video_id=identity[1],
        source_occurrence_id=identity[2],
        source_revision_id=identity[3],
        stream_id=identity[4],
        timebase_num=identity[5],
        timebase_den=identity[6],
        start_pts=start,
        end_pts_exclusive=end,
        member_ids=tuple(member_ids),
        representative_id=representative.candidate_id,
        raw_ranks=tuple(raw_ranks),
        raw_arms=tuple(raw_arms),
        raw_scores=tuple(raw_scores),
        raw_locators=tuple(raw_locators),
        raw_intervals=tuple(raw_intervals),
        duplicate_burden=len(members) - 1,
    )


def cluster_moments(candidates: Sequence[TemporalCandidate]) -> tuple[MomentCluster, ...]:
    """Deterministic bounded complete-link clustering in source-native PTS."""
    by_identity: dict[tuple[Any, ...], list[TemporalCandidate]] = {}
    all_ids: set[str] = set()
    for candidate in candidates:
        _require(isinstance(candidate, TemporalCandidate), "INVALID_TEMPORAL_CANDIDATE")
        _validate_candidate(candidate)
        _require(candidate.candidate_id not in all_ids, "DUPLICATE_CANDIDATE_ID")
        all_ids.add(candidate.candidate_id)
        by_identity.setdefault(_candidate_key(candidate), []).append(candidate)
    finalized: list[MomentCluster] = []
    for identity, rows in sorted(by_identity.items()):
        for members in _merge_identity_clusters(rows):
            finalized.append(_finalize_moment_cluster(identity, members))
    return tuple(sorted(
        finalized,
        key=lambda item: (
            item.query_id, item.video_id, item.start_pts, item.end_pts_exclusive, item.member_ids,
        ),
    ))


@dataclass(frozen=True)
class _BundleContext:
    query_id: str
    query_text: str
    seed: bytes


@dataclass
class _BundleAccumulator:
    public: list[Mapping[str, Any]]
    resolvers: list[dict[str, Any]]
    rankings: list[dict[str, Any]]


def _pool_video_candidates(
    videos: Sequence[VideoCandidate],
    query_id: str,
) -> dict[tuple[str, str], list[VideoCandidate]]:
    seen_video_candidates: set[str] = set()
    pooled_videos: dict[tuple[str, str], list[VideoCandidate]] = {}
    for video in videos:
        _require(isinstance(video, VideoCandidate), "INVALID_VIDEO_CANDIDATE")
        _require(video.query_id == query_id, "JUDGMENT_QUERY_MISMATCH")
        _required_text(video.candidate_id, "candidate_id")
        _required_text(video.arm_id, "arm_id")
        video_identity = (
            _required_text(video.video_id, "video_id"),
            _required_text(video.source_revision_id, "source_revision_id"),
        )
        _require(_positive_int(video.rank), "INVALID_VIDEO_RANK")
        if video.score is not None:
            _require(
                not isinstance(video.score, bool) and isinstance(video.score, (int, float)),
                "INVALID_VIDEO_SCORE",
            )
            _require(math.isfinite(video.score), "INVALID_VIDEO_SCORE")
        _require(video.candidate_id not in seen_video_candidates, "DUPLICATE_VIDEO_CANDIDATE_ID")
        seen_video_candidates.add(video.candidate_id)
        pooled_videos.setdefault(video_identity, []).append(video)
    return pooled_videos


def _append_video_bundle_rows(
    ctx: _BundleContext,
    pooled_videos: Mapping[tuple[str, str], list[VideoCandidate]],
    acc: _BundleAccumulator,
) -> None:
    for video_identity, pooled in sorted(pooled_videos.items()):
        identity = f"{ctx.query_id}\0video\0{video_identity[0]}\0{video_identity[1]}"
        jid = hmac.new(ctx.seed, identity.encode("utf-8"), hashlib.sha256).hexdigest()
        acc.public.append(MappingProxyType({
            "judge_id": jid, "query_id": ctx.query_id, "query": ctx.query_text,
            "kind": "video", "video_label": None, "moment_label": None,
        }))
        acc.resolvers.append({
            "judge_id": jid, "query_id": ctx.query_id, "kind": "video",
            "video_id": video_identity[0], "source_revision_id": video_identity[1],
            "candidate_ids": tuple(sorted(item.candidate_id for item in pooled)),
        })
        for item in sorted(pooled, key=lambda row: row.candidate_id):
            acc.rankings.append({
                "kind": "video", "candidate_id": item.candidate_id, "judge_id": jid,
                "query_id": item.query_id, "video_id": item.video_id,
                "source_revision_id": item.source_revision_id, "arm_id": item.arm_id,
                "rank": item.rank, "score": item.score,
            })


def _append_moment_bundle_row(
    ctx: _BundleContext,
    cluster: MomentCluster,
    acc: _BundleAccumulator,
) -> None:
    _require(cluster.query_id == ctx.query_id, "JUDGMENT_QUERY_MISMATCH")
    interval_by_id = {cid: (start, end) for cid, start, end in cluster.raw_intervals}
    rep_start, rep_end = interval_by_id[cluster.representative_id]
    identity = (
        f"{ctx.query_id}\0moment\0{cluster.video_id}\0{cluster.source_occurrence_id}"
        f"\0{cluster.source_revision_id}"
        f"\0{cluster.stream_id}\0{cluster.timebase_num}/{cluster.timebase_den}"
        f"\0{rep_start}:{rep_end}"
    )
    jid = hmac.new(ctx.seed, identity.encode("utf-8"), hashlib.sha256).hexdigest()
    acc.public.append(MappingProxyType({
        "judge_id": jid, "query_id": ctx.query_id, "query": ctx.query_text,
        "kind": "moment", "video_label": None, "moment_label": None,
    }))
    resolver: dict[str, Any] = {
        "judge_id": jid, "query_id": ctx.query_id, "kind": "moment",
        "video_id": cluster.video_id, "source_occurrence_id": cluster.source_occurrence_id,
        "source_revision_id": cluster.source_revision_id, "stream_id": cluster.stream_id,
        "timebase_num": cluster.timebase_num, "timebase_den": cluster.timebase_den,
        "start_pts": cluster.start_pts, "end_pts_exclusive": cluster.end_pts_exclusive,
        "representative_id": cluster.representative_id, "member_ids": cluster.member_ids,
    }
    acc.resolvers.append(resolver)
    arms = dict(cluster.raw_arms)
    scores = dict(cluster.raw_scores)
    locators = dict(cluster.raw_locators)
    candidate_locators: dict[str, Any] = {}
    for candidate_id, rank in cluster.raw_ranks:
        acc.rankings.append({
            "kind": "moment", "candidate_id": candidate_id, "judge_id": jid,
            "query_id": cluster.query_id, "arm_id": arms[candidate_id],
            "rank": rank, "score": scores[candidate_id],
        })
        candidate_locators[candidate_id] = locators[candidate_id]
    if candidate_locators:
        resolver["candidate_locators"] = MappingProxyType(candidate_locators)
    resolver["representative_start_pts"] = rep_start
    resolver["representative_end_pts_exclusive"] = rep_end


def build_judgment_bundles(
    query: StudyQuery,
    videos: Sequence[VideoCandidate],
    clusters: Sequence[MomentCluster],
    *,
    run_seed: str,
) -> JudgmentBundles:
    """Create allowlisted public records and disjoint private resolver records."""
    _require(isinstance(query, StudyQuery), "INVALID_STUDY_QUERY")
    query_id = _required_text(query.query_id, "query_id")
    query_text = _required_text(query.text, "query_text")
    _require(type(query.confirmed_no_match) is bool, "INVALID_NO_MATCH_STATUS")
    _require(type(run_seed) is str and len(run_seed.encode("utf-8")) >= 32, "INVALID_RUN_SEED")
    ctx = _BundleContext(query_id=query_id, query_text=query_text, seed=run_seed.encode("utf-8"))
    acc = _BundleAccumulator(public=[], resolvers=[], rankings=[])
    pooled_videos = _pool_video_candidates(videos, ctx.query_id)
    _append_video_bundle_rows(ctx, pooled_videos, acc)
    # Candidate details are provided separately from clusters through their preserved member ids;
    # cluster identity remains the pooled exact source-native judgment opportunity.
    sorted_clusters = sorted(
        clusters,
        key=lambda item: (item.query_id, item.video_id, item.start_pts, item.member_ids),
    )
    for cluster in sorted_clusters:
        _append_moment_bundle_row(ctx, cluster, acc)
    return JudgmentBundles(
        tuple(acc.public),
        tuple(MappingProxyType(dict(row)) for row in acc.resolvers),
        tuple(MappingProxyType(dict(row)) for row in acc.rankings),
    )


def localization_overlap(
    candidate: TemporalCandidate,
    reference: TemporalCandidate | None,
) -> Mapping[str, Any]:
    """Measure source-native interval overlap only against independent gold PTS."""
    _validate_candidate(candidate)
    if reference is None:
        return {"status": "NOT_EVALUABLE", "reason": "NO_INDEPENDENT_REFERENCE"}
    _validate_candidate(reference)
    compatible = _candidate_key(candidate) == _candidate_key(reference)
    if not compatible:
        return {"status": "NOT_EVALUABLE", "reason": "INCOMPATIBLE_SOURCE_TIMEBASE"}
    intersection = max(0, min(candidate.end_pts_exclusive, reference.end_pts_exclusive)
                       - max(candidate.start_pts, reference.start_pts))
    union = (
        max(candidate.end_pts_exclusive, reference.end_pts_exclusive)
        - min(candidate.start_pts, reference.start_pts)
    )
    return {"status": "EVALUABLE", "intersection_pts": intersection, "union_pts": union,
            "iou": Fraction(intersection, union)}


def _extract_judgeability_pair(label: Mapping[str, Any]) -> tuple[str, str] | None:
    pair = label.get("judgeability_labels")
    if not isinstance(pair, (tuple, list)) or len(pair) != 2:
        return None
    if any(item not in _VALID_JUDGEABILITY for item in pair):
        raise ValueError("INVALID_JUDGEABILITY_PAIR")
    return str(pair[0]), str(pair[1])


def _validate_partial_judgeability_ordinal_pair(
    judgeability_pair: tuple[str, str],
    usefulness: Sequence[Any],
) -> None:
    for state, value in zip(judgeability_pair, usefulness):
        _require(
            state != "CANNOT_JUDGE" or value is None,
            "ORDINAL_LABEL_ON_UNJUDGEABLE_PAIR",
        )
    for state, value in zip(judgeability_pair, usefulness):
        _require(
            state != "JUDGEABLE" or value in _ORDINAL_MAP,
            "INVALID_THREE_LEVEL_ORDINAL_LABEL",
        )


def _extract_ordinal_pair(
    label: Mapping[str, Any],
    judgeability_pair: tuple[str, str] | None,
) -> tuple[int, int] | None:
    usefulness = label.get("usefulness_labels")
    if not isinstance(usefulness, (tuple, list)) or len(usefulness) != 2:
        return None
    _require(judgeability_pair is not None, "ORDINAL_LABEL_WITHOUT_JUDGEABILITY_PAIR")
    if judgeability_pair == ("JUDGEABLE", "JUDGEABLE"):
        _require(
            all(item in _VALID_USEFULNESS for item in usefulness),
            "INVALID_THREE_LEVEL_ORDINAL_LABEL",
        )
        return _ORDINAL_MAP[usefulness[0]], _ORDINAL_MAP[usefulness[1]]
    _validate_partial_judgeability_ordinal_pair(judgeability_pair, usefulness)
    return None


def _kappa_weight(method: str, left_cat: int, right_cat: int) -> Fraction:
    span = 2  # n_categories - 1 for 3 ordinal categories
    if method == "LINEAR":
        return Fraction(1) - Fraction(abs(left_cat - right_cat), span)
    return Fraction(1) - Fraction((left_cat - right_cat) ** 2, span * span)


def _compute_weighted_kappa(
    method: str,
    ordinal_pairs: Sequence[tuple[int, int]],
) -> Mapping[str, Any]:
    if not ordinal_pairs:
        return {
            "status": "NOT_EVALUABLE",
            "weighting": method,
            "numerator": 0,
            "denominator": 0,
            "observed_weighted_agreement": None,
            "expected_weighted_agreement": None,
            "weighted_kappa": None,
        }
    count = len(ordinal_pairs)
    observed = sum((_kappa_weight(method, a, b) for a, b in ordinal_pairs), Fraction()) / count
    left_counts = [0, 0, 0]
    right_counts = [0, 0, 0]
    for left_cat, right_cat in ordinal_pairs:
        left_counts[left_cat] += 1
        right_counts[right_cat] += 1
    expected_total = Fraction()
    for i in range(3):
        for j in range(3):
            expected_total += _kappa_weight(method, i, j) * left_counts[i] * right_counts[j]
    expected = expected_total / (count * count)
    if expected == 1:
        return {
            "status": "NOT_EVALUABLE",
            "reason": "DEGENERATE_KAPPA_DENOMINATOR",
            "weighting": method,
            "numerator": count,
            "denominator": count,
            "observed_weighted_agreement": observed,
            "expected_weighted_agreement": expected,
            "weighted_kappa": None,
        }
    return {
        "status": "EVALUABLE",
        "reason": None,
        "weighting": method,
        "numerator": count,
        "denominator": count,
        "observed_weighted_agreement": observed,
        "expected_weighted_agreement": expected,
        "weighted_kappa": (observed - expected) / (1 - expected),
    }


def _build_ordinal_agreement_counts(
    ordinal_contingency: Sequence[Sequence[int]],
    valid_pair_count: int,
    excluded_pair_count: int,
) -> Mapping[str, Any]:
    return MappingProxyType({
        "categories": ("NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"),
        "contingency_3x3": tuple(tuple(row) for row in ordinal_contingency),
        "left_marginals": tuple(sum(row) for row in ordinal_contingency),
        "right_marginals": tuple(
            sum(ordinal_contingency[i][j] for i in range(3)) for j in range(3)
        ),
        "valid_pair_count": valid_pair_count,
        "excluded_pair_count": excluded_pair_count,
    })


def _compute_ordinal_agreement(
    label_rows: Sequence[Mapping[str, Any]],
) -> Mapping[str, Any]:
    """Compute judgeability, exact, and linear/quadratic weighted kappa over label pairs."""
    judgeability_pairs: list[tuple[str, str]] = []
    ordinal_pairs: list[tuple[int, int]] = []
    ordinal_contingency = [[0, 0, 0], [0, 0, 0], [0, 0, 0]]
    excluded_count = 0
    for label in label_rows:
        j_pair = _extract_judgeability_pair(label)
        if j_pair is not None:
            judgeability_pairs.append(j_pair)
        o_pair = _extract_ordinal_pair(label, j_pair)
        if o_pair is None:
            excluded_count += 1
        else:
            ordinal_pairs.append(o_pair)
            ordinal_contingency[o_pair[0]][o_pair[1]] += 1
    agreement_weights = {
        method: _compute_weighted_kappa(method, ordinal_pairs)
        for method in ("LINEAR", "QUADRATIC")
    }
    return {
        "judgeability_agreement": _ratio(
            sum(a == b for a, b in judgeability_pairs), len(judgeability_pairs)
        ),
        "ordinal_exact_agreement": _ratio(
            sum(a == b for a, b in ordinal_pairs), len(ordinal_pairs)
        ),
        "ordinal_agreement_counts": _build_ordinal_agreement_counts(
            ordinal_contingency, len(ordinal_pairs), excluded_count
        ),
        "ordinal_weighted_agreement": MappingProxyType(agreement_weights),
        "ordinal_agreement_designation": MappingProxyType({
            "primary": "LINEAR", "sensitivity": ("QUADRATIC",),
        }),
    }


@dataclass(frozen=True)
class _MetricsRequest:
    slots: Sequence[Mapping[str, Any]]
    labels: Mapping[str, Mapping[str, Any]]
    video_rankings: Sequence[Mapping[str, Any]]
    video_judgments: Mapping[str, Mapping[str, Any]]
    top_k: int
    queries: Sequence[StudyQuery]
    arms: Sequence[str]
    execution_statuses: Mapping[tuple[str, str], str] | None
    query_answerability: Mapping[str, str] | None
    abstentions: frozenset[tuple[str, str]]
    confirmed_no_match_queries: frozenset[str]
    abstained_queries: frozenset[str]
    query_ids: frozenset[str]
    metadata_has_moment_localization: bool
    gallery_size: int | None
    require_complete_query_answerability: bool
    independent_moment_labels: Mapping[str, Mapping[str, Any]] | None
    independent_video_labels: Mapping[str, Mapping[str, Any]] | None


@dataclass(frozen=True)
class _MetricsUniverse:
    top_k: int
    gallery_size: int | None
    arm_ids: tuple[str, ...]
    frozen_query_ids: frozenset[str]
    pairs: frozenset[tuple[str, str]]
    grouped_slots: Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]]
    video_rankings_by_pair: Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]]
    statuses: Mapping[tuple[str, str], str]
    answerability: Mapping[str, str]
    confirmed_no_match_queries: frozenset[str]
    answerability_complete: bool
    abstain_pairs: frozenset[tuple[str, str]]
    labels: Mapping[str, Mapping[str, Any]]
    video_judgments: Mapping[str, Mapping[str, Any]]
    metadata_has_moment_localization: bool
    nonempty_pairs: frozenset[tuple[str, str]]


@dataclass
class _ArmAccumulator:
    filled_count: int = 0
    judgeable_count: int = 0
    cannot_count: int = 0
    missing_label_count: int = 0
    lower: int = 0
    upper: int = 0
    query_success_count: int = 0
    query_success_upper: int = 0
    query_success_den: int = 0
    duplicate_burden: int = 0
    partial_useful_count: int = 0
    inclusive_useful_count: int = 0
    no_match_any: int = 0
    no_match_judged_useful: int = 0
    no_match_den: int = 0
    video_success_count: int = 0
    video_useful_count: int = 0
    video_partly_useful_count: int = 0
    video_useful_lower_count: int = 0
    video_useful_upper_count: int = 0
    video_judged_count: int = 0
    video_unjudgeable_count: int = 0
    video_missing_judgment_count: int = 0


@dataclass(frozen=True)
class _QuerySlotStats:
    lower: int
    upper: int
    has_known_useful: bool
    has_uncertain: bool


@dataclass(frozen=True)
class _QueryVideoStats:
    lower: int
    upper: int
    partial: int
    uncertain: bool
    returned_video_count: int


def _validate_result_records_and_arms(req: _MetricsRequest) -> tuple[str, ...]:
    _require(all(isinstance(row, Mapping) for row in req.slots), "INVALID_RESULT_RECORD")
    _require(all(isinstance(row, Mapping) for row in req.video_rankings), "INVALID_RESULT_RECORD")
    _require(
        all(row.get("kind") == "video" for row in req.video_rankings),
        "INVALID_VIDEO_RANKING_KIND",
    )
    observed_arms = {slot.get("arm_id") for slot in req.slots}
    observed_arms.update(row.get("arm_id") for row in req.video_rankings)
    _require(_all_nonempty_strs(observed_arms), "INVALID_OBSERVED_ARM_ID")
    arm_ids = tuple(req.arms) if req.arms else tuple(sorted(observed_arms))
    _require(_all_nonempty_strs(arm_ids), "INVALID_OR_DUPLICATE_ARM_UNIVERSE")
    _require(len(set(arm_ids)) == len(arm_ids), "INVALID_OR_DUPLICATE_ARM_UNIVERSE")
    return arm_ids


def _resolve_query_universe(
    req: _MetricsRequest,
) -> tuple[frozenset[str], frozenset[str]]:
    frozen_query_ids: set[str] = set()
    query_no_match: set[str] = set()
    for query in req.queries:
        _require(isinstance(query, StudyQuery), "INVALID_STUDY_QUERY")
        _required_text(query.query_id, "query_id")
        _required_text(query.text, "query_text")
        _require(
            type(query.confirmed_no_match) is bool and query.query_id not in frozen_query_ids,
            "INVALID_OR_DUPLICATE_STUDY_QUERY",
        )
        frozen_query_ids.add(query.query_id)
        if query.confirmed_no_match:
            query_no_match.add(query.query_id)
    confirmed_no_match = frozenset(set(req.confirmed_no_match_queries) | query_no_match)
    merged_query_ids = frozenset(set(req.query_ids) | frozen_query_ids)
    all_seed_ids = confirmed_no_match | req.abstained_queries | merged_query_ids
    _require(_all_nonempty_strs(all_seed_ids), "INVALID_QUERY_SET")
    return confirmed_no_match, merged_query_ids


def _finalize_query_universe(
    req: _MetricsRequest,
    arm_ids: tuple[str, ...],
    confirmed_no_match: frozenset[str],
    merged_query_ids: frozenset[str],
) -> frozenset[str]:
    frozen_query_ids = set(merged_query_ids) | set(req.abstained_queries)
    result_query_ids = [row.get("query_id") for row in req.video_rankings]
    result_query_ids.extend(slot.get("query_id") for slot in req.slots)
    _require(_all_nonempty_strs(result_query_ids), "INVALID_RESULT_QUERY_ID")
    frozen_query_ids.update(result_query_ids)
    _require(confirmed_no_match.issubset(frozen_query_ids), "NO_MATCH_UNKNOWN_QUERY")
    _require(not arm_ids or bool(frozen_query_ids), "EMPTY_OR_INVALID_QUERY_UNIVERSE")
    _require(_all_nonempty_strs(frozen_query_ids), "EMPTY_OR_INVALID_QUERY_UNIVERSE")
    return frozenset(frozen_query_ids)


def _group_and_validate_slots(
    slots: Sequence[Mapping[str, Any]],
    pairs: frozenset[tuple[str, str]],
    top_k: int,
) -> Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]]:
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for slot in slots:
        qid, arm = slot.get("query_id"), slot.get("arm_id")
        _require(type(qid) is str and type(arm) is str, "INVALID_SLOT_IDENTITY")
        pair = (qid, arm)
        _require(pair in pairs, "INVALID_SLOT_IDENTITY")
        grouped.setdefault(pair, []).append(slot)
    _require(all(len(rows) <= top_k for rows in grouped.values()), "MORE_THAN_FIXED_K_SLOTS")
    return {pair: tuple(rows) for pair, rows in grouped.items()}


def _all_pairs_with_rows_completed(
    rows_by_pair: Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]],
    statuses: Mapping[tuple[str, str], str],
    pairs: frozenset[tuple[str, str]],
) -> bool:
    return all(statuses[pair] == "COMPLETED" for pair in pairs if rows_by_pair.get(pair))


def _resolve_execution_statuses(
    execution_statuses: Mapping[tuple[str, str], str] | None,
    pairs: frozenset[tuple[str, str]],
    grouped_slots: Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]],
    video_by_pair: Mapping[tuple[str, str], tuple[Mapping[str, Any], ...]],
) -> dict[tuple[str, str], str]:
    statuses = dict(execution_statuses or {})
    _require(
        execution_statuses is None or set(statuses) == pairs,
        "INCOMPLETE_EXECUTION_UNIVERSE",
    )
    for pair in pairs:
        has_rows = bool(grouped_slots.get(pair)) or bool(video_by_pair.get(pair))
        statuses.setdefault(pair, "COMPLETED" if has_rows else "MISSING")
    _require(
        all(status in _VALID_EXECUTION_STATUSES for status in statuses.values()),
        "INVALID_EXECUTION_STATUS",
    )
    _require(
        _all_pairs_with_rows_completed(grouped_slots, statuses, pairs),
        "RESULTS_WITH_INCOMPLETE_EXECUTION",
    )
    _require(
        _all_pairs_with_rows_completed(video_by_pair, statuses, pairs),
        "VIDEO_RESULTS_WITH_INCOMPLETE_EXECUTION",
    )
    return statuses


def _validate_raw_answerability(
    req: _MetricsRequest,
    frozen_query_ids: frozenset[str],
) -> tuple[dict[str, str], bool]:
    raw_answerability = dict(req.query_answerability or {})
    _require(set(raw_answerability).issubset(frozen_query_ids), "ANSWERABILITY_UNKNOWN_QUERY")
    _require(
        all(state in _VALID_ANSWERABILITY for state in raw_answerability.values()),
        "INVALID_QUERY_ANSWERABILITY",
    )
    answerability_complete = set(raw_answerability) == set(frozen_query_ids)
    requires_complete = req.require_complete_query_answerability or bool(raw_answerability)
    _require(not requires_complete or answerability_complete, "INCOMPLETE_QUERY_ANSWERABILITY")
    return raw_answerability, answerability_complete


def _resolve_query_answerability(
    req: _MetricsRequest,
    frozen_query_ids: frozenset[str],
    confirmed_no_match: frozenset[str],
) -> tuple[dict[str, str], frozenset[str], bool]:
    answerability, answerability_complete = _validate_raw_answerability(req, frozen_query_ids)
    for qid in confirmed_no_match:
        answerability.setdefault(qid, "CONFIRMED_NO_MATCH")
    _require(
        all(answerability.get(qid) in (None, "CONFIRMED_NO_MATCH") for qid in confirmed_no_match),
        "CONFLICTING_QUERY_ANSWERABILITY",
    )
    updated_no_match = frozenset(
        set(confirmed_no_match)
        | {qid for qid, state in answerability.items() if state == "CONFIRMED_NO_MATCH"}
    )
    _require(updated_no_match.issubset(frozen_query_ids), "NO_MATCH_UNKNOWN_QUERY")
    return answerability, updated_no_match, answerability_complete


def _build_metrics_universe(req: _MetricsRequest) -> _MetricsUniverse:
    _require(_positive_int(req.top_k), "INVALID_TOP_K")
    _require(
        req.gallery_size is None or _positive_int(req.gallery_size),
        "INVALID_GALLERY_SIZE",
    )
    _require(
        type(req.require_complete_query_answerability) is bool,
        "INVALID_QUERY_ANSWERABILITY_FLAG",
    )
    confirmed_no_match, merged_query_ids = _resolve_query_universe(req)
    arm_ids = _validate_result_records_and_arms(req)
    frozen_query_ids = _finalize_query_universe(req, arm_ids, confirmed_no_match, merged_query_ids)
    pairs = frozenset(itertools.product(frozen_query_ids, arm_ids))
    grouped_slots = _group_and_validate_slots(req.slots, pairs, req.top_k)
    video_rows: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for row in req.video_rankings:
        video_rows.setdefault((row.get("query_id"), row.get("arm_id")), []).append(row)
    video_by_pair = {pair: tuple(rows) for pair, rows in video_rows.items()}
    statuses = _resolve_execution_statuses(
        req.execution_statuses, pairs, grouped_slots, video_by_pair
    )
    answerability, confirmed_no_match, answerability_complete = _resolve_query_answerability(
        req, frozen_query_ids, confirmed_no_match
    )
    abstain_pairs = set(req.abstentions)
    if req.abstained_queries:
        _require(len(arm_ids) == 1, "AMBIGUOUS_LEGACY_ABSTENTION_ARM")
        abstain_pairs.update((qid, arm_ids[0]) for qid in req.abstained_queries)
    _require(abstain_pairs.issubset(pairs), "ABSTENTION_UNKNOWN_QUERY_ARM")
    _require(
        all(statuses[pair] == "COMPLETED" for pair in abstain_pairs),
        "INVALID_ABSTENTION_EXECUTION_STATE",
    )
    nonempty_pairs = frozenset(grouped_slots) | frozenset(video_by_pair)
    _require(abstain_pairs.isdisjoint(nonempty_pairs), "INVALID_ABSTENTION_EXECUTION_STATE")
    return _MetricsUniverse(
        top_k=req.top_k,
        gallery_size=req.gallery_size,
        arm_ids=arm_ids,
        frozen_query_ids=frozen_query_ids,
        pairs=pairs,
        grouped_slots=grouped_slots,
        video_rankings_by_pair=video_by_pair,
        statuses=statuses,
        answerability=answerability,
        confirmed_no_match_queries=confirmed_no_match,
        answerability_complete=answerability_complete,
        abstain_pairs=frozenset(abstain_pairs),
        labels=req.labels,
        video_judgments=req.video_judgments,
        metadata_has_moment_localization=req.metadata_has_moment_localization,
        nonempty_pairs=nonempty_pairs,
    )


def _validate_pooled_video_judgment(relevance: Any) -> Mapping[str, Any] | None:
    if relevance is None:
        return None
    _require(isinstance(relevance, Mapping), "INVALID_POOLED_VIDEO_JUDGMENT")
    judgeability = relevance.get("judgeability")
    usefulness = relevance.get("usefulness")
    _require(judgeability in _VALID_JUDGEABILITY, "INVALID_POOLED_VIDEO_JUDGEABILITY")
    valid_usefulness = (
        usefulness in _VALID_USEFULNESS if judgeability == "JUDGEABLE" else usefulness is None
    )
    _require(valid_usefulness, "INVALID_POOLED_VIDEO_USEFULNESS")
    return MappingProxyType(dict(relevance))


def _validate_video_ranking_fields(
    ranking: Mapping[str, Any],
    universe: _MetricsUniverse,
) -> tuple[str, str, tuple[str, str], str, int]:
    qid, arm = ranking.get("query_id"), ranking.get("arm_id")
    video_id, revision_id = ranking.get("video_id"), ranking.get("source_revision_id")
    judge_id = ranking.get("judge_id")
    rank = ranking.get("rank")
    _require(type(qid) is str and type(arm) is str, "INVALID_VIDEO_RANKING")
    _require((qid, arm) in universe.pairs, "INVALID_VIDEO_RANKING")
    _require(type(video_id) is str and bool(video_id), "INVALID_VIDEO_RANKING")
    _require(type(revision_id) is str and bool(revision_id), "INVALID_VIDEO_RANKING")
    _require(type(judge_id) is str and _positive_int(rank), "INVALID_VIDEO_RANKING")
    _require(rank <= universe.top_k, "INVALID_VIDEO_RANKING")
    return qid, arm, (video_id, revision_id), judge_id, rank


def _validate_video_rankings(
    video_rankings: Sequence[Mapping[str, Any]],
    universe: _MetricsUniverse,
) -> None:
    video_results: dict[tuple[str, str], dict[tuple[str, str], Mapping[str, Any] | None]] = {}
    pooled_video_labels: dict[tuple[str, str, str], Mapping[str, Any] | None] = {}
    video_ranks: set[tuple[str, str, int]] = set()
    video_candidate_ids: set[tuple[str, str, str]] = set()
    for ranking in video_rankings:
        qid, arm, video_identity, judge_id, rank = _validate_video_ranking_fields(ranking, universe)
        candidate_id = ranking.get("candidate_id")
        if candidate_id is not None:
            _required_text(candidate_id, "candidate_id")
            candidate_key = (qid, arm, candidate_id)
            _require(candidate_key not in video_candidate_ids, "DUPLICATE_VIDEO_CANDIDATE_ID")
            video_candidate_ids.add(candidate_key)
        rank_key = (qid, arm, rank)
        _require(rank_key not in video_ranks, "DUPLICATE_VIDEO_RANK_SLOT")
        video_ranks.add(rank_key)
        canonical_relevance = _validate_pooled_video_judgment(universe.video_judgments.get(judge_id))
        pooled_key = (qid, video_identity[0], video_identity[1])
        if pooled_key in pooled_video_labels:
            _require(pooled_video_labels[pooled_key] == canonical_relevance, "CONFLICTING_POOLED_VIDEO_LABELS")
        pooled_video_labels[pooled_key] = canonical_relevance
        arm_results = video_results.setdefault((qid, arm), {})
        if video_identity in arm_results:
            _require(arm_results[video_identity] == canonical_relevance, "CONFLICTING_POOLED_VIDEO_LABELS")
        arm_results[video_identity] = canonical_relevance


def _score_paired_arm_videos(
    universe: _MetricsUniverse,
    qid: str,
    arm: str,
) -> tuple[int, int, bool]:
    ranked = sorted(universe.video_rankings_by_pair.get((qid, arm), ()), key=lambda row: row["rank"])
    distinct: set[tuple[str, str]] = set()
    useful_found = False
    uncertain_found = False
    for row in ranked:
        identity = (row["video_id"], row["source_revision_id"])
        if identity in distinct:
            continue
        distinct.add(identity)
        judgment = universe.video_judgments.get(row["judge_id"])
        if not judgment or judgment.get("judgeability") == "CANNOT_JUDGE":
            uncertain_found = True
        else:
            useful_found |= (
                judgment.get("judgeability") == "JUDGEABLE"
                and judgment.get("usefulness") == "USEFUL"
            )
    return int(useful_found), int(useful_found or uncertain_found), uncertain_found


def _build_paired_query_comparison_row(
    universe: _MetricsUniverse,
    qid: str,
) -> tuple[Mapping[str, Any], tuple[int, int, int, bool] | None]:
    both_done = (
        universe.statuses[(qid, "semantic")] == "COMPLETED"
        and universe.statuses[(qid, "metadata")] == "COMPLETED"
    )
    if not both_done:
        return MappingProxyType({
            "status": "NOT_EVALUABLE",
            "reason": "INCOMPLETE_PAIRED_EXECUTION",
            "semantic_success": None,
            "metadata_success": None,
            "difference": None,
        }), None
    sem_succ, sem_upper, sem_unc = _score_paired_arm_videos(universe, qid, "semantic")
    meta_succ, meta_upper, meta_unc = _score_paired_arm_videos(universe, qid, "metadata")
    query_uncertain = sem_unc or meta_unc
    delta = sem_succ - meta_succ
    d_lower = sem_succ - meta_upper
    d_upper = sem_upper - meta_succ
    row = MappingProxyType({
        "status": "EVALUABLE_WITH_UNCERTAINTY" if query_uncertain else "EVALUABLE",
        "semantic_success": sem_succ,
        "metadata_success": meta_succ,
        "difference": delta,
        "difference_lower": d_lower,
        "difference_upper": d_upper,
        "semantic_success_upper": sem_upper,
        "metadata_success_upper": meta_upper,
        "judgment_incomplete": query_uncertain,
    })
    return row, (delta, d_lower, d_upper, query_uncertain)


def _compute_paired_video_comparison(
    universe: _MetricsUniverse,
) -> tuple[Mapping[str, Mapping[str, Any]], dict[str, Any]]:
    paired_rows: dict[str, Mapping[str, Any]] = {}
    deltas: list[int] = []
    delta_lowers: list[int] = []
    delta_uppers: list[int] = []
    paired_uncertain = False
    if {"semantic", "metadata"}.issubset(set(universe.arm_ids)):
        for qid in sorted(universe.frozen_query_ids):
            row, delta_entry = _build_paired_query_comparison_row(universe, qid)
            paired_rows[qid] = row
            if delta_entry is not None:
                delta, d_lower, d_upper, query_uncertain = delta_entry
                deltas.append(delta)
                delta_lowers.append(d_lower)
                delta_uppers.append(d_upper)
                paired_uncertain |= query_uncertain
    has_deltas = bool(deltas)
    total_delta = sum(deltas)
    delta_count = len(deltas)
    evaluable_status = "EVALUABLE_WITH_UNCERTAINTY" if paired_uncertain else "EVALUABLE"
    summary = {
        "status": evaluable_status if has_deltas else "NOT_EVALUABLE",
        "numerator": total_delta,
        "denominator": delta_count,
        "numerator_unit": "paired_query_video_success_difference_semantic_minus_metadata",
        "denominator_unit": "queries_with_both_arms_completed",
        "lower_numerator": sum(delta_lowers),
        "upper_numerator": sum(delta_uppers),
        "value": Fraction(total_delta, delta_count) if has_deltas else None,
    }
    return MappingProxyType(paired_rows), summary


def _has_agreement_pair_keys(row: Any) -> bool:
    if not isinstance(row, Mapping):
        return False
    return "judgeability_labels" in row or "usefulness_labels" in row


def _compute_agreement_bundle(
    req: _MetricsRequest,
) -> tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]:
    labels_agreement = _compute_ordinal_agreement(tuple(req.labels.values()))
    moment_agreement = (
        _compute_ordinal_agreement(tuple(req.independent_moment_labels.values()))
        if req.independent_moment_labels is not None
        else labels_agreement
    )
    video_rows = (
        tuple(req.independent_video_labels.values())
        if req.independent_video_labels is not None
        else tuple(filter(_has_agreement_pair_keys, req.video_judgments.values()))
    )
    video_agreement = _compute_ordinal_agreement(video_rows)
    has_legacy_label_pairs = any(map(_has_agreement_pair_keys, req.labels.values()))
    use_labels = has_legacy_label_pairs or req.independent_moment_labels is None
    primary_agreement = labels_agreement if use_labels else moment_agreement
    return primary_agreement, moment_agreement, video_agreement


def _score_slot_label(
    label: Mapping[str, Any] | None,
    is_no_match_query: bool,
    acc: _ArmAccumulator,
) -> tuple[int, int, bool, bool]:
    if label is None:
        acc.missing_label_count += 1
        return 0, 1, False, True
    state = label.get("judgeability", "JUDGEABLE")
    if state == "CANNOT_JUDGE":
        acc.cannot_count += 1
        return 0, 1, False, True
    raw_score = label.get("moment_usefulness")
    score = _ORDINAL_VALUES.get(raw_score) if type(raw_score) in (str, int) else None
    useful_label = label.get("useful")
    _require(state == "JUDGEABLE" and type(useful_label) is bool, "INVALID_USEFULNESS_LABEL")
    _require(score is not None, "INVALID_USEFULNESS_LABEL")
    expected_useful = score == 2
    acc.partial_useful_count += int(score == 1)
    acc.inclusive_useful_count += int(score >= 1)
    _require(useful_label == expected_useful, "CONFLICTING_USEFULNESS_BOOLEAN_AND_ORDINAL")
    acc.judgeable_count += 1
    acc.no_match_judged_useful += int(is_no_match_query and expected_useful)
    useful_int = int(expected_useful)
    return useful_int, useful_int, expected_useful, False


def _score_query_slots(
    universe: _MetricsUniverse,
    pair: tuple[str, str],
    acc: _ArmAccumulator,
) -> _QuerySlotStats:
    rows = universe.grouped_slots.get(pair, ())
    acc.filled_count += len(rows)
    q_lower = 0
    q_upper = 0
    q_has_known_useful = False
    q_has_uncertain = False
    seen_candidate: set[str] = set()
    seen_rank: set[int] = set()
    is_no_match = pair[0] in universe.confirmed_no_match_queries
    for index, slot in enumerate(rows):
        cid = _required_text(slot.get("candidate_id"), "candidate_id")
        rank = slot.get("rank", index + 1)
        _require(_positive_int(rank) and rank <= universe.top_k, "DUPLICATE_OR_INVALID_SLOT_RANK_OR_CANDIDATE")
        _require(
            rank not in seen_rank and cid not in seen_candidate,
            "DUPLICATE_OR_INVALID_SLOT_RANK_OR_CANDIDATE",
        )
        seen_rank.add(rank)
        seen_candidate.add(cid)
        s_lower, s_upper, s_useful, s_uncertain = _score_slot_label(
            universe.labels.get(cid), is_no_match, acc
        )
        q_lower += s_lower
        q_upper += s_upper
        q_has_known_useful |= s_useful
        q_has_uncertain |= s_uncertain
        burden = slot.get("duplicate_burden", 0)
        _require(type(burden) is int and burden >= 0, "INVALID_DUPLICATE_BURDEN")
        acc.duplicate_burden += burden
    return _QuerySlotStats(q_lower, q_upper, q_has_known_useful, q_has_uncertain)


def _score_query_videos(
    universe: _MetricsUniverse,
    pair: tuple[str, str],
    acc: _ArmAccumulator,
) -> _QueryVideoStats:
    ranked_videos = sorted(
        universe.video_rankings_by_pair.get(pair, ()), key=lambda row: row["rank"]
    )
    distinct_videos: set[tuple[str, str]] = set()
    video_success = False
    q_lower = 0
    q_upper = 0
    q_partial = 0
    q_uncertain = False
    for ranking in ranked_videos:
        identity = (ranking["video_id"], ranking["source_revision_id"])
        if identity in distinct_videos:
            continue
        distinct_videos.add(identity)
        judgment = universe.video_judgments.get(ranking["judge_id"])
        if judgment is None:
            acc.video_missing_judgment_count += 1
            q_upper += 1
            q_uncertain = True
        elif judgment["judgeability"] == "CANNOT_JUDGE":
            acc.video_unjudgeable_count += 1
            q_upper += 1
            q_uncertain = True
        else:
            acc.video_judged_count += 1
            usefulness = judgment["usefulness"]
            q_partial += int(usefulness == "PARTLY_USEFUL")
            is_useful = usefulness == "USEFUL"
            q_lower += int(is_useful)
            q_upper += int(is_useful)
            video_success = video_success or is_useful
    acc.video_success_count += int(video_success)
    acc.video_useful_count += q_lower
    acc.video_partly_useful_count += q_partial
    acc.video_useful_lower_count += q_lower
    acc.video_useful_upper_count += q_upper
    return _QueryVideoStats(q_lower, q_upper, q_partial, q_uncertain, len(distinct_videos))


def _score_arm_queries(
    universe: _MetricsUniverse,
    arm: str,
    acc: _ArmAccumulator,
) -> dict[str, Mapping[str, Any]]:
    per_query: dict[str, Mapping[str, Any]] = {}
    for qid in sorted(universe.frozen_query_ids):
        pair = (qid, arm)
        if universe.statuses[pair] != "COMPLETED":
            per_query[qid] = MappingProxyType({
                "execution_status": universe.statuses[pair],
                "result_count": None,
                "filled_slots": None,
                "unfilled_slots": None,
                "useful_lower": None,
                "useful_upper": None,
            })
            continue
        slot_stats = _score_query_slots(universe, pair, acc)
        acc.lower += slot_stats.lower
        acc.upper += slot_stats.upper
        success_possible = slot_stats.has_known_useful or slot_stats.has_uncertain
        if universe.answerability.get(qid) == "ANSWERABLE":
            acc.query_success_den += 1
            acc.query_success_count += int(slot_stats.has_known_useful)
            acc.query_success_upper += int(success_possible)
        if qid in universe.confirmed_no_match_queries:
            acc.no_match_den += 1
            acc.no_match_any += int(pair in universe.nonempty_pairs)
        video_stats = _score_query_videos(universe, pair, acc)
        row_count = len(universe.grouped_slots.get(pair, ()))
        per_query[qid] = MappingProxyType({
            "execution_status": "COMPLETED",
            "result_count": row_count,
            "result_count_by_level": MappingProxyType({
                "moment": row_count,
                "video": video_stats.returned_video_count,
            }),
            "returned_video_count": video_stats.returned_video_count,
            "returned_moment_count": row_count,
            "gallery_size": universe.gallery_size,
            "filled_slots": row_count,
            "unfilled_slots": universe.top_k - row_count,
            "useful_lower": slot_stats.lower,
            "useful_upper": slot_stats.upper,
            "query_success_lower": int(slot_stats.has_known_useful),
            "query_success_upper": int(success_possible),
            "judgment_missing": slot_stats.has_uncertain,
            "video_useful_lower": video_stats.lower,
            "video_useful_upper": video_stats.upper,
            "video_partly_useful": video_stats.partial,
            "video_judgment_incomplete": video_stats.uncertain,
        })
    return per_query


@dataclass(frozen=True)
class _ArmRateContext:
    arm: str
    expected_pairs: tuple[tuple[str, str], ...]
    completed_pairs: tuple[tuple[str, str], ...]
    answerable_universe: tuple[str, ...]
    no_match_universe: tuple[str, ...]
    answerable_pairs: tuple[tuple[str, str], ...]
    completed_no_match_pairs: tuple[tuple[str, str], ...]
    denominator: int
    all_complete: bool
    slots_den: int
    answerable_complete: bool
    no_match_complete: bool


def _completed_pairs_for_queries(
    universe: _MetricsUniverse,
    query_ids: Iterable[str],
    arm: str,
) -> tuple[tuple[str, str], ...]:
    return tuple((qid, arm) for qid in query_ids if universe.statuses[(qid, arm)] == "COMPLETED")


def _build_arm_rate_context(universe: _MetricsUniverse, arm: str) -> _ArmRateContext:
    expected_pairs = tuple((qid, arm) for qid in universe.frozen_query_ids)
    completed_pairs = _completed_pairs_for_queries(universe, universe.frozen_query_ids, arm)
    answerable_universe = tuple(
        qid for qid in universe.frozen_query_ids if universe.answerability.get(qid) == "ANSWERABLE"
    )
    no_match_universe = tuple(universe.frozen_query_ids & universe.confirmed_no_match_queries)
    answerable_pairs = _completed_pairs_for_queries(universe, answerable_universe, arm)
    completed_no_match_pairs = _completed_pairs_for_queries(universe, no_match_universe, arm)
    denominator = len(expected_pairs) * universe.top_k
    all_complete = len(completed_pairs) == len(expected_pairs)
    return _ArmRateContext(
        arm=arm,
        expected_pairs=expected_pairs,
        completed_pairs=completed_pairs,
        answerable_universe=answerable_universe,
        no_match_universe=no_match_universe,
        answerable_pairs=answerable_pairs,
        completed_no_match_pairs=completed_no_match_pairs,
        denominator=denominator,
        all_complete=all_complete,
        slots_den=denominator if all_complete else 0,
        answerable_complete=len(answerable_pairs) == len(answerable_universe),
        no_match_complete=len(completed_no_match_pairs) == len(no_match_universe),
    )


def _build_arm_abstention_rates(
    universe: _MetricsUniverse,
    ctx: _ArmRateContext,
    acc: _ArmAccumulator,
) -> dict[str, Any]:
    false_abs = sum(pair in universe.abstain_pairs for pair in ctx.answerable_pairs)
    no_match_abstain = sum(pair in universe.abstain_pairs for pair in ctx.completed_no_match_pairs)
    no_match_empty = sum(pair not in universe.nonempty_pairs for pair in ctx.completed_no_match_pairs)
    completed_empty = sum(pair not in universe.nonempty_pairs for pair in ctx.completed_pairs)
    answerable_empty = sum(
        pair not in universe.nonempty_pairs and pair not in universe.abstain_pairs
        for pair in ctx.answerable_pairs
    )
    return {
        "false_abstention": _incomplete_ratio(
            false_abs, len(ctx.answerable_universe), ctx.answerable_complete
        ),
        "abstention": _incomplete_ratio(
            no_match_abstain, len(ctx.no_match_universe), ctx.no_match_complete
        ),
        "explicit_abstention_rate": _incomplete_ratio(
            len(universe.abstain_pairs & set(ctx.completed_pairs)),
            len(ctx.expected_pairs),
            ctx.all_complete,
        ),
        "completed_empty_result_rate": _incomplete_ratio(
            completed_empty, len(ctx.expected_pairs), ctx.all_complete
        ),
        "answerable_query_empty_result_failure": _incomplete_ratio(
            answerable_empty, len(ctx.answerable_universe), ctx.answerable_complete
        ),
        "confirmed_no_match_completed_empty_rate": _incomplete_ratio(
            no_match_empty, len(ctx.no_match_universe), ctx.no_match_complete
        ),
        "false_abstention_numerator_unit": (
            "answerable_completed_query_arm_pairs_with_no_candidate_or_explicit_abstention"
        ),
        "false_abstention_denominator_unit": "answerable_completed_query_arm_pairs",
        "confirmed_no_match_any_result_rate": _incomplete_ratio(
            acc.no_match_any, len(ctx.no_match_universe), ctx.no_match_complete
        ),
        "confirmed_no_match_judged_useful_slot_count": acc.no_match_judged_useful,
        "confirmed_no_match_judged_useful_rate": _incomplete_ratio(
            acc.no_match_judged_useful,
            len(ctx.no_match_universe) * universe.top_k,
            ctx.no_match_complete,
        ),
    }


def _build_arm_slot_rates(
    universe: _MetricsUniverse,
    ctx: _ArmRateContext,
    acc: _ArmAccumulator,
) -> dict[str, Any]:
    moment_applicable = ctx.arm == "semantic" or universe.metadata_has_moment_localization
    unfilled_slots = (
        _ratio(ctx.denominator - acc.filled_count, ctx.slots_den)
        if ctx.all_complete
        else {"status": "NOT_EVALUABLE", "numerator": None, "denominator": ctx.denominator, "value": None}
    )
    moment_usefulness = (
        {
            **_ratio(acc.lower, ctx.slots_den),
            "lower_numerator": acc.lower,
            "upper_numerator": acc.upper,
            "denominator_unit": "frozen_query_arm_moment_slots",
        }
        if moment_applicable
        else {"status": "NOT_APPLICABLE", "numerator": None, "denominator": None, "value": None}
    )
    semantic_utility = (
        {
            **_ratio(acc.lower, ctx.slots_den),
            "lower_numerator": acc.lower,
            "upper_numerator": acc.upper,
            "denominator_unit": "frozen_query_arm_slots",
        }
        if ctx.arm == "semantic"
        else None
    )
    moment_endpoint_status = "EVALUABLE" if moment_applicable else "NOT_APPLICABLE"
    return {
        "fixed_k_useful_yield": {
            **_incomplete_ratio(acc.lower, ctx.denominator, ctx.all_complete),
            "lower_numerator": acc.lower,
            "upper_numerator": acc.upper,
            "denominator_unit": "frozen_query_arm_slots",
        },
        "judgeable_useful_fraction": _ratio(acc.lower, acc.judgeable_count),
        "filled_slots": _ratio(acc.filled_count, ctx.slots_den),
        "unfilled_slots": unfilled_slots,
        "judgeable_count": acc.judgeable_count,
        "unjudgeable_count": acc.cannot_count,
        "partly_useful_count": acc.partial_useful_count,
        "inclusive_useful_count": acc.inclusive_useful_count,
        "missing_label_count": acc.missing_label_count,
        "duplicate_burden": {"numerator": acc.duplicate_burden, "denominator": acc.filled_count},
        "query_success": _ratio(acc.query_success_count, acc.query_success_den),
        "query_success_lower_numerator": acc.query_success_count,
        "query_success_upper_numerator": acc.query_success_upper,
        "endpoint_applicability": {
            "video_discovery": "EVALUABLE",
            "moment_usefulness": moment_endpoint_status,
            "temporal_localization": moment_endpoint_status,
        },
        "moment_usefulness": moment_usefulness,
        "absolute_semantic_moment_utility": semantic_utility,
    }


def _compute_arm_metrics(universe: _MetricsUniverse, arm: str) -> Mapping[str, Any]:
    acc = _ArmAccumulator()
    per_query = _score_arm_queries(universe, arm, acc)
    ctx = _build_arm_rate_context(universe, arm)
    unknown_query_count = (
        len(universe.frozen_query_ids) - len(ctx.answerable_universe) - len(ctx.no_match_universe)
    )
    unfilled_video_slots = sum(
        max(0, universe.top_k - len(universe.video_rankings_by_pair.get(pair, ())))
        for pair in ctx.completed_pairs
    )
    rates: dict[str, Any] = {
        "arm_id": arm,
        "top_k": universe.top_k,
        "gallery_size": universe.gallery_size,
        "frozen_query_count": len(universe.frozen_query_ids),
        "query_answerability_complete": universe.answerability_complete,
        "answerable_query_count": len(ctx.answerable_universe),
        "confirmed_no_match_query_count": len(ctx.no_match_universe),
        "unknown_or_unclassified_query_count": unknown_query_count,
        "failed_execution_count": sum(universe.statuses[p] == "FAILED" for p in ctx.expected_pairs),
        "missing_execution_count": sum(
            universe.statuses[p] in {"NOT_RUN", "MISSING"} for p in ctx.expected_pairs
        ),
        "per_query": MappingProxyType(per_query),
        "execution_complete": ctx.all_complete,
        "result_count": acc.filled_count,
        "video_useful_count": acc.video_useful_count,
        "video_partly_useful_count": acc.video_partly_useful_count,
        "video_useful_lower_count": acc.video_useful_lower_count,
        "video_useful_upper_count": acc.video_useful_upper_count,
        "video_judgeable_count": acc.video_judged_count,
        "video_unjudgeable_count": acc.video_unjudgeable_count,
        "video_missing_judgment_count": acc.video_missing_judgment_count,
        "video_useful_yield": _incomplete_ratio(
            acc.video_useful_count, ctx.denominator, ctx.all_complete
        ),
        "video_useful_yield_lower_numerator": acc.video_useful_lower_count,
        "video_useful_yield_upper_numerator": acc.video_useful_upper_count + unfilled_video_slots,
        "video_discovery_success": _ratio(acc.video_success_count, len(ctx.completed_pairs)),
    }
    rates.update(_build_arm_slot_rates(universe, ctx, acc))
    rates.update(_build_arm_abstention_rates(universe, ctx, acc))
    return MappingProxyType(rates)


def _paired_moment_differences(
    universe: _MetricsUniverse,
    arm_metrics: Mapping[str, Mapping[str, Any]],
) -> list[Fraction]:
    semantic_pq = arm_metrics["semantic"]["per_query"]
    metadata_pq = arm_metrics["metadata"]["per_query"]
    return [
        Fraction(semantic_pq[qid]["useful_lower"] - metadata_pq[qid]["useful_lower"], universe.top_k)
        for qid in sorted(universe.frozen_query_ids)
        if universe.statuses[(qid, "semantic")] == "COMPLETED"
        and universe.statuses[(qid, "metadata")] == "COMPLETED"
    ]


def _compute_paired_moment_metric(
    universe: _MetricsUniverse,
    arm_metrics: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    if not universe.metadata_has_moment_localization:
        has_metadata = "metadata" in universe.arm_ids
        return {
            "status": "NOT_APPLICABLE" if has_metadata else "NOT_EVALUABLE",
            "reason": (
                "METADATA_HAS_NO_MOMENT_LOCALIZATION" if has_metadata else "PAIRED_ARMS_NOT_AVAILABLE"
            ),
            "numerator": None,
            "denominator": None,
            "value": None,
        }
    _require(
        {"semantic", "metadata"}.issubset(set(universe.arm_ids)),
        "MOMENT_LOCALIZATION_REQUIRES_PAIRED_ARMS",
    )
    moment_differences = _paired_moment_differences(universe, arm_metrics)
    total = sum(moment_differences, Fraction())
    count = len(moment_differences)
    return {
        "status": "EVALUABLE" if count else "NOT_EVALUABLE",
        "numerator": total,
        "denominator": count,
        "denominator_unit": "queries_with_both_arms_completed",
        "value": total / count if count else None,
    }


def recompute_metrics(
    *,
    slots: Sequence[Mapping[str, Any]],
    labels: Mapping[str, Mapping[str, Any]],
    video_rankings: Sequence[Mapping[str, Any]] = (),
    video_judgments: Mapping[str, Mapping[str, Any]] | None = None,
    top_k: int,
    queries: Sequence[StudyQuery] = (),
    arms: Sequence[str] = (),
    execution_statuses: Mapping[tuple[str, str], str] | None = None,
    query_answerability: Mapping[str, str] | None = None,
    abstentions: frozenset[tuple[str, str]] = frozenset(),
    confirmed_no_match_queries: frozenset[str] = frozenset(),
    abstained_queries: frozenset[str] = frozenset(),
    query_ids: frozenset[str] = frozenset(),
    metadata_has_moment_localization: bool = False,
    gallery_size: int | None = None,
    require_complete_query_answerability: bool = False,
    independent_moment_labels: Mapping[str, Mapping[str, Any]] | None = None,
    independent_video_labels: Mapping[str, Mapping[str, Any]] | None = None,
) -> Mapping[str, Any]:
    """Recompute per-arm metrics over an explicit query × arm × fixed-K universe.

    An absent execution record is MISSING, never a completed empty result. Callers
    must record COMPLETED explicitly for every query-arm pair whose empty output is
    intended to count as zero-filled slots.
    """
    req = _MetricsRequest(
        slots=slots, labels=labels, video_rankings=video_rankings,
        video_judgments=video_judgments or {}, top_k=top_k, queries=queries, arms=arms,
        execution_statuses=execution_statuses, query_answerability=query_answerability,
        abstentions=abstentions, confirmed_no_match_queries=confirmed_no_match_queries,
        abstained_queries=abstained_queries, query_ids=query_ids,
        metadata_has_moment_localization=metadata_has_moment_localization,
        gallery_size=gallery_size,
        require_complete_query_answerability=require_complete_query_answerability,
        independent_moment_labels=independent_moment_labels,
        independent_video_labels=independent_video_labels,
    )
    universe = _build_metrics_universe(req)
    _validate_video_rankings(req.video_rankings, universe)
    paired_by_query, paired_result = _compute_paired_video_comparison(universe)
    primary_agreement, moment_agreement, video_agreement = _compute_agreement_bundle(req)
    arm_metrics = {arm: _compute_arm_metrics(universe, arm) for arm in universe.arm_ids}
    paired_moment_metric = _compute_paired_moment_metric(universe, arm_metrics)
    return {
        "arm_metrics": MappingProxyType(arm_metrics),
        "paired_video_by_query": paired_by_query,
        "paired_video_difference": paired_result,
        "gallery_size": universe.gallery_size,
        "query_answerability_complete": universe.answerability_complete,
        "judgeability_agreement": primary_agreement["judgeability_agreement"],
        "ordinal_exact_agreement": primary_agreement["ordinal_exact_agreement"],
        "ordinal_agreement_counts": primary_agreement["ordinal_agreement_counts"],
        "ordinal_weighted_agreement": primary_agreement["ordinal_weighted_agreement"],
        "ordinal_agreement_designation": primary_agreement["ordinal_agreement_designation"],
        "moment_ordinal_agreement": MappingProxyType(moment_agreement),
        "video_ordinal_agreement": MappingProxyType(video_agreement),
        "paired_moment_lift": paired_moment_metric,
        "recall": {"status": "NOT_EVALUABLE", "reason": "RELEVANT_RESULT_UNIVERSE_NOT_ESTABLISHED"},
    }
