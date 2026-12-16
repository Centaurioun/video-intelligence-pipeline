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
import math
import re
import unicodedata
from types import MappingProxyType
from typing import Any, Mapping, Sequence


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
) -> tuple[tuple[str, str, int, int], ...]:
    """Rank by count of distinct query-token matches in frozen text fields.

    Returns ``(video_id, revision_id, 1-based rank, matched-token-count)``.
    Semantic scores are deliberately ignored.
    """
    if type(query) is not str or not query.strip() or not _positive_int(top_k):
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
    scored.sort(key=lambda item: (-item[2], item[0], item[1]))
    return tuple((vid, rev, rank, score) for rank, (vid, rev, score) in enumerate(scored[:top_k], 1))


def video_candidates_from_metadata_ranking(
    query: StudyQuery,
    ranked_rows: Sequence[tuple[str, str, int, int]],
) -> tuple[VideoCandidate, ...]:
    """Convert lexical rank output into the shared video judgment pool."""
    if not isinstance(query, StudyQuery):
        raise ValueError("INVALID_STUDY_QUERY")
    _required_text(query.query_id, "query_id")
    _required_text(query.text, "query_text")
    if type(query.confirmed_no_match) is not bool:
        raise ValueError("INVALID_NO_MATCH_STATUS")
    candidates: list[VideoCandidate] = []
    seen: set[tuple[str, str]] = set()
    for row in ranked_rows:
        if (not isinstance(row, tuple) or len(row) != 4
                or not _positive_int(row[2]) or type(row[3]) is not int or row[3] < 0):
            raise ValueError("INVALID_METADATA_RANKING_ROW")
        video_id = _required_text(row[0], "video_id")
        revision_id = _required_text(row[1], "source_revision_id")
        identity = (video_id, revision_id)
        if identity in seen:
            raise ValueError("DUPLICATE_METADATA_RANKING_IDENTITY")
        seen.add(identity)
        candidate_id = "metadata:" + hashlib.sha256(
            f"{query.query_id}\0{video_id}\0{revision_id}".encode("utf-8")
        ).hexdigest()
        candidates.append(VideoCandidate(candidate_id, "metadata", query.query_id, video_id,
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


def cluster_moments(candidates: Sequence[TemporalCandidate]) -> tuple[MomentCluster, ...]:
    """Deterministic bounded complete-link clustering in source-native PTS."""
    by_identity: dict[tuple[Any, ...], list[TemporalCandidate]] = {}
    all_ids: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, TemporalCandidate):
            raise ValueError("INVALID_TEMPORAL_CANDIDATE")
        _validate_candidate(candidate)
        if candidate.candidate_id in all_ids:
            raise ValueError("DUPLICATE_CANDIDATE_ID")
        all_ids.add(candidate.candidate_id)
        by_identity.setdefault(_candidate_key(candidate), []).append(candidate)

    finalized: list[MomentCluster] = []
    for identity, rows in sorted(by_identity.items()):
        rows.sort(key=lambda item: item.candidate_id)
        clusters: list[tuple[TemporalCandidate, ...]] = [(row,) for row in rows]
        while True:
            eligible: list[tuple[Fraction, tuple[str, ...], int, int]] = []
            for left_index in range(len(clusters)):
                for right_index in range(left_index + 1, len(clusters)):
                    left, right = clusters[left_index], clusters[right_index]
                    cross_ratios: list[Fraction] = []
                    complete_link = True
                    for first in left:
                        for second in right:
                            intersection = max(0, min(first.end_pts_exclusive, second.end_pts_exclusive)
                                               - max(first.start_pts, second.start_pts))
                            shorter = min(first.end_pts_exclusive - first.start_pts,
                                          second.end_pts_exclusive - second.start_pts)
                            if 2 * intersection < shorter:
                                complete_link = False
                                break
                            cross_ratios.append(Fraction(intersection, shorter))
                        if not complete_link:
                            break
                    if not complete_link:
                        continue
                    combined = left + right
                    span = max(item.end_pts_exclusive for item in combined) - min(item.start_pts for item in combined)
                    longest = max(item.end_pts_exclusive - item.start_pts for item in combined)
                    if 2 * span > 3 * longest:
                        continue
                    member_ids = tuple(sorted(item.candidate_id for item in combined))
                    eligible.append((min(cross_ratios), member_ids, left_index, right_index))
            if not eligible:
                break
            best_ratio = max(row[0] for row in eligible)
            best = min((row for row in eligible if row[0] == best_ratio), key=lambda row: row[1])
            _, _, left_index, right_index = best
            merged = tuple(sorted(clusters[left_index] + clusters[right_index], key=lambda item: item.candidate_id))
            clusters = [cluster for idx, cluster in enumerate(clusters) if idx not in (left_index, right_index)]
            clusters.append(merged)
            clusters.sort(key=lambda group: tuple(item.candidate_id for item in group))

        for members in clusters:
            member_ids = tuple(sorted(item.candidate_id for item in members))
            start = min(item.start_pts for item in members)
            end = max(item.end_pts_exclusive for item in members)
            representative = min(members, key=lambda item: (item.rank, item.candidate_id, item.arm_id))
            cluster_material = (*identity, start, end, *member_ids)
            digest = hashlib.sha256("\0".join(map(str, cluster_material)).encode("utf-8")).hexdigest()
            finalized.append(MomentCluster(
                cluster_id=f"cluster:{digest}", query_id=identity[0], video_id=identity[1],
                source_occurrence_id=identity[2], source_revision_id=identity[3], stream_id=identity[4],
                timebase_num=identity[5], timebase_den=identity[6], start_pts=start, end_pts_exclusive=end,
                member_ids=member_ids, representative_id=representative.candidate_id,
                raw_ranks=tuple(sorted((item.candidate_id, item.rank) for item in members)),
                raw_arms=tuple(sorted((item.candidate_id, item.arm_id) for item in members)),
                raw_scores=tuple(sorted((item.candidate_id, item.score) for item in members)),
                raw_locators=tuple(sorted((item.candidate_id, item.locator) for item in members)),
                raw_intervals=tuple(sorted((item.candidate_id, item.start_pts, item.end_pts_exclusive)
                                           for item in members)),
                duplicate_burden=len(members) - 1,
            ))
    return tuple(sorted(finalized, key=lambda item: (item.query_id, item.video_id, item.start_pts,
                                                      item.end_pts_exclusive, item.member_ids)))


def build_judgment_bundles(
    query: StudyQuery,
    videos: Sequence[VideoCandidate],
    clusters: Sequence[MomentCluster],
    *,
    run_seed: str,
) -> JudgmentBundles:
    """Create allowlisted public records and disjoint private resolver records."""
    if not isinstance(query, StudyQuery):
        raise ValueError("INVALID_STUDY_QUERY")
    query_id = _required_text(query.query_id, "query_id")
    query_text = _required_text(query.text, "query_text")
    if type(query.confirmed_no_match) is not bool:
        raise ValueError("INVALID_NO_MATCH_STATUS")
    if type(run_seed) is not str or not run_seed:
        raise ValueError("INVALID_RUN_SEED")
    seed = run_seed.encode("utf-8")

    def public_id(identity: str) -> str:
        return hmac.new(seed, identity.encode("utf-8"), hashlib.sha256).hexdigest()

    public: list[Mapping[str, Any]] = []
    resolvers: list[Mapping[str, Any]] = []
    rankings: list[Mapping[str, Any]] = []
    seen_video_candidates: set[str] = set()
    pooled_videos: dict[tuple[str, str], list[VideoCandidate]] = {}
    for video in videos:
        if not isinstance(video, VideoCandidate):
            raise ValueError("INVALID_VIDEO_CANDIDATE")
        if video.query_id != query_id:
            raise ValueError("JUDGMENT_QUERY_MISMATCH")
        _required_text(video.candidate_id, "candidate_id")
        _required_text(video.arm_id, "arm_id")
        video_identity = (_required_text(video.video_id, "video_id"),
                          _required_text(video.source_revision_id, "source_revision_id"))
        if not _positive_int(video.rank):
            raise ValueError("INVALID_VIDEO_RANK")
        if video.score is not None and (
            isinstance(video.score, bool) or not isinstance(video.score, (int, float))
            or not math.isfinite(video.score)
        ):
            raise ValueError("INVALID_VIDEO_SCORE")
        if video.candidate_id in seen_video_candidates:
            raise ValueError("DUPLICATE_VIDEO_CANDIDATE_ID")
        seen_video_candidates.add(video.candidate_id)
        pooled_videos.setdefault(video_identity, []).append(video)
    for video_identity, pooled in sorted(pooled_videos.items()):
        jid = public_id(f"{query_id}\0video\0{video_identity[0]}\0{video_identity[1]}")
        public.append(MappingProxyType({"judge_id": jid, "query_id": query_id, "query": query_text,
                                        "kind": "video", "video_label": None, "moment_label": None}))
        resolvers.append({"judge_id": jid, "query_id": query_id, "kind": "video", "video_id": video_identity[0],
                          "source_revision_id": video_identity[1],
                          "candidate_ids": tuple(sorted(item.candidate_id for item in pooled))})
        for item in sorted(pooled, key=lambda row: row.candidate_id):
            rankings.append({"kind": "video", "candidate_id": item.candidate_id, "judge_id": jid,
                             "query_id": item.query_id, "video_id": item.video_id,
                             "source_revision_id": item.source_revision_id, "arm_id": item.arm_id,
                             "rank": item.rank, "score": item.score})
    # Candidate details are provided separately from clusters through their preserved member ids;
    # cluster identity remains the pooled exact source-native judgment opportunity.
    for cluster in sorted(clusters, key=lambda item: (item.query_id, item.video_id, item.start_pts, item.member_ids)):
        if cluster.query_id != query_id:
            raise ValueError("JUDGMENT_QUERY_MISMATCH")
        interval_by_id = {cid: (start, end) for cid, start, end in cluster.raw_intervals}
        representative_start, representative_end = interval_by_id[cluster.representative_id]
        jid = public_id(f"{query_id}\0moment\0{cluster.video_id}\0{cluster.source_occurrence_id}"
                        f"\0{cluster.source_revision_id}"
                        f"\0{cluster.stream_id}\0{cluster.timebase_num}/{cluster.timebase_den}"
                        f"\0{representative_start}:{representative_end}")
        public.append(MappingProxyType({"judge_id": jid, "query_id": query_id, "query": query_text,
                                        "kind": "moment", "video_label": None, "moment_label": None}))
        resolvers.append({"judge_id": jid, "query_id": query_id, "kind": "moment", "video_id": cluster.video_id,
                          "source_occurrence_id": cluster.source_occurrence_id,
                          "source_revision_id": cluster.source_revision_id, "stream_id": cluster.stream_id,
                          "timebase_num": cluster.timebase_num, "timebase_den": cluster.timebase_den,
                          "start_pts": cluster.start_pts, "end_pts_exclusive": cluster.end_pts_exclusive,
                          "representative_id": cluster.representative_id, "member_ids": cluster.member_ids})
        arms = dict(cluster.raw_arms)
        ranks = dict(cluster.raw_ranks)
        scores = dict(cluster.raw_scores)
        locators = dict(cluster.raw_locators)
        intervals = interval_by_id
        for candidate_id, rank in cluster.raw_ranks:
            rankings.append({"kind": "moment", "candidate_id": candidate_id, "judge_id": jid,
                             "query_id": cluster.query_id, "arm_id": arms[candidate_id],
                             "rank": rank, "score": scores[candidate_id]})
            resolver = next(row for row in resolvers if row["judge_id"] == jid)
            resolver.setdefault("candidate_locators", {})[candidate_id] = locators[candidate_id]
        representative_start, representative_end = intervals[cluster.representative_id]
        resolvers[-1]["representative_start_pts"] = representative_start
        resolvers[-1]["representative_end_pts_exclusive"] = representative_end
    frozen_resolvers = []
    for row in resolvers:
        frozen_row = dict(row)
        if "candidate_locators" in frozen_row:
            frozen_row["candidate_locators"] = MappingProxyType(dict(frozen_row["candidate_locators"]))
        frozen_resolvers.append(MappingProxyType(frozen_row))
    return JudgmentBundles(tuple(public), tuple(frozen_resolvers),
                           tuple(MappingProxyType(dict(row)) for row in rankings))


def localization_overlap(
    candidate: TemporalCandidate,
    reference: TemporalCandidate | None,
) -> Mapping[str, Any]:
    """Measure source-native interval overlap only against independent gold PTS."""
    _validate_candidate(candidate)
    if reference is None:
        return {"status": "NOT_EVALUABLE", "reason": "NO_INDEPENDENT_REFERENCE"}
    _validate_candidate(reference)
    compatible = (_candidate_key(candidate)[1:] == _candidate_key(reference)[1:])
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


def recompute_metrics(
    *,
    slots: Sequence[Mapping[str, Any]],
    labels: Mapping[str, Mapping[str, Any]],
    video_rankings: Sequence[Mapping[str, Any]] = (),
    video_judgments: Mapping[str, bool] | None = None,
    top_k: int,
    queries: Sequence[StudyQuery] = (),
    confirmed_no_match_queries: frozenset[str] = frozenset(),
    abstained_queries: frozenset[str] = frozenset(),
    query_ids: frozenset[str] = frozenset(),
    metadata_has_moment_localization: bool = False,
) -> Mapping[str, Any]:
    """Recompute conservative retrieval metrics from fixed slots and frozen labels."""
    if not _positive_int(top_k):
        raise ValueError("INVALID_TOP_K")
    frozen_query_ids: set[str] = set()
    query_no_match: set[str] = set()
    for query in queries:
        if not isinstance(query, StudyQuery):
            raise ValueError("INVALID_STUDY_QUERY")
        _required_text(query.query_id, "query_id")
        _required_text(query.text, "query_text")
        if type(query.confirmed_no_match) is not bool or query.query_id in frozen_query_ids:
            raise ValueError("INVALID_OR_DUPLICATE_STUDY_QUERY")
        frozen_query_ids.add(query.query_id)
        if query.confirmed_no_match:
            query_no_match.add(query.query_id)
    confirmed_no_match_queries = frozenset(set(confirmed_no_match_queries) | query_no_match)
    query_ids = frozenset(set(query_ids) | frozen_query_ids)
    if any(type(query_id) is not str or not query_id.strip()
           for query_id in confirmed_no_match_queries | abstained_queries | query_ids):
        raise ValueError("INVALID_QUERY_SET")
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for slot in slots:
        qid, arm = slot.get("query_id"), slot.get("arm_id")
        if type(qid) is not str or type(arm) is not str:
            raise ValueError("INVALID_SLOT_IDENTITY")
        grouped.setdefault((qid, arm), []).append(slot)
    if any(len(rows) > top_k for rows in grouped.values()):
        raise ValueError("MORE_THAN_FIXED_K_SLOTS")
    total_slots = len(grouped) * top_k
    filled = sum(len(rows) for rows in grouped.values())
    useful = 0
    judgeable = 0
    cannot_judge = 0
    lower_useful = 0
    upper_useful = 0
    duplicate_burden = 0
    semantic_values: list[int] = []
    contradiction = 0
    no_match_result = 0
    query_success = 0
    useful_query_ids: set[str] = set()
    no_match_result_queries: set[str] = set()
    for (qid, _arm), rows in grouped.items():
        has_useful = False
        for slot in rows:
            cid = slot.get("candidate_id")
            label = labels.get(cid, {})
            state = label.get("judgeability", "JUDGEABLE")
            value = label.get("moment_usefulness")
            useful_label = label.get("useful")
            if state == "CANNOT_JUDGE":
                cannot_judge += 1
                upper_useful += 1
            elif (state == "JUDGEABLE" and type(useful_label) is bool
                  and type(value) is int and value in (1, 2, 3, 4, 5)):
                judgeable += 1
                positive = useful_label
                useful += int(positive)
                lower_useful += int(positive)
                upper_useful += int(positive)
                has_useful = has_useful or positive
                if positive:
                    useful_query_ids.add(qid)
                if slot.get("arm_id") == "semantic":
                    semantic_values.append(value)
                if qid in confirmed_no_match_queries and positive:
                    contradiction += 1
            else:
                raise ValueError("INVALID_USEFULNESS_LABEL")
            duplicate_burden += int(slot.get("duplicate_burden", 0))
            if type(slot.get("duplicate_burden", 0)) is not int or slot.get("duplicate_burden", 0) < 0:
                raise ValueError("INVALID_DUPLICATE_BURDEN")
        query_success += int(has_useful)
        if qid in confirmed_no_match_queries:
            if rows:
                no_match_result_queries.add(qid)
    no_match_result = len(no_match_result_queries)

    def ratio(numerator: int, denominator: int) -> Mapping[str, Any]:
        return ({"status": "EVALUABLE", "numerator": numerator, "denominator": denominator,
                 "value": Fraction(numerator, denominator)} if denominator else
                {"status": "NOT_EVALUABLE", "numerator": 0, "denominator": 0, "value": None})

    video_judgments = video_judgments or {}
    video_results: dict[tuple[str, str], dict[tuple[str, str], bool]] = {}
    for ranking in video_rankings:
        if ranking.get("kind") != "video":
            continue
        qid, arm = ranking.get("query_id"), ranking.get("arm_id")
        video_identity = (ranking.get("video_id"), ranking.get("source_revision_id"))
        judge_id = ranking.get("judge_id")
        if (type(qid) is not str or type(arm) is not str
                or any(type(value) is not str or not value for value in video_identity)
                or type(judge_id) is not str):
            raise ValueError("INVALID_VIDEO_RANKING")
        relevance = video_judgments.get(judge_id)
        if type(relevance) is not bool:
            raise ValueError("MISSING_POOLED_VIDEO_JUDGMENT")
        arm_results = video_results.setdefault((qid, arm), {})
        existing = arm_results.get(video_identity)
        if existing is not None and existing != relevance:
            raise ValueError("CONFLICTING_POOLED_VIDEO_LABELS")
        arm_results[video_identity] = relevance
    paired_diffs: list[int] = []
    video_query_ids = {qid for qid, _arm in video_results} | set(query_ids)
    for qid in sorted(video_query_ids):
        semantic_relevant = sum(video_results.get((qid, "semantic"), {}).values())
        metadata_relevant = sum(video_results.get((qid, "metadata"), {}).values())
        if (qid, "semantic") in video_results or (qid, "metadata") in video_results:
            paired_diffs.append(semantic_relevant - metadata_relevant)
    judgeability_pairs: list[tuple[str, str]] = []
    ordinal_pairs: list[tuple[int, int]] = []
    for label in labels.values():
        j = label.get("judgeability_labels")
        if isinstance(j, (tuple, list)) and len(j) == 2:
            judgeability_pairs.append((str(j[0]), str(j[1])))
        u = label.get("usefulness_labels")
        if (isinstance(u, (tuple, list)) and len(u) == 2 and isinstance(j, (tuple, list)) and len(j) == 2
                and all(x == "JUDGEABLE" for x in j)
                and all(type(x) is int and x in (1, 2, 3, 4, 5) for x in u)):
            ordinal_pairs.append((u[0], u[1]))
    no_match_count = len(confirmed_no_match_queries)
    all_query_ids = ({qid for qid, _arm in grouped} | set(confirmed_no_match_queries)
                     | set(abstained_queries) | set(query_ids))
    false_abstention = len(abstained_queries & useful_query_ids)
    paired_moment_differences: list[Fraction] = []
    if metadata_has_moment_localization:
        moment_by_query_arm: dict[tuple[str, str], list[int]] = {}
        for (qid, arm), rows in grouped.items():
            for row in rows:
                label = labels.get(row.get("candidate_id"), {})
                value = label.get("moment_usefulness")
                if (label.get("judgeability", "JUDGEABLE") == "JUDGEABLE"
                        and type(value) is int and value in (1, 2, 3, 4, 5)):
                    moment_by_query_arm.setdefault((qid, arm), []).append(value)
        for qid in sorted({key[0] for key in moment_by_query_arm}):
            semantic_values_for_query = moment_by_query_arm.get((qid, "semantic"), [])
            metadata_values_for_query = moment_by_query_arm.get((qid, "metadata"), [])
            if semantic_values_for_query and metadata_values_for_query:
                semantic_mean = Fraction(sum(semantic_values_for_query), len(semantic_values_for_query))
                metadata_mean = Fraction(sum(metadata_values_for_query), len(metadata_values_for_query))
                paired_moment_differences.append(semantic_mean - metadata_mean)
    no_match_judgeable_count = sum(
        1 for (qid, _arm), rows in grouped.items() if qid in confirmed_no_match_queries for row in rows
        if labels.get(row.get("candidate_id"), {}).get("judgeability", "JUDGEABLE") == "JUDGEABLE"
        and type(labels.get(row.get("candidate_id"), {}).get("useful")) is bool
    )
    any_result_rate = dict(ratio(no_match_result, no_match_count))
    any_result_rate.update(numerator_unit="confirmed_no_match_queries_with_any_result",
                           denominator_unit="confirmed_no_match_queries")
    useful_contradiction_rate = dict(ratio(contradiction, no_match_judgeable_count))
    useful_contradiction_rate.update(numerator_unit="judgeable_no_match_candidate_slots_labeled_useful",
                                     denominator_unit="judgeable_no_match_candidate_slots")
    return {
        "fixed_k_useful_yield": {**ratio(useful, total_slots), "lower_numerator": lower_useful,
                                 "upper_numerator": upper_useful},
        "judgeable_useful_fraction": ratio(useful, judgeable),
        "filled_slots": {**ratio(filled, total_slots)},
        "unfilled_slots": {**ratio(total_slots - filled, total_slots)},
        "judgeable_count": judgeable,
        "unjudgeable_count": cannot_judge,
        "query_success": ratio(query_success, len(grouped)),
        "paired_video_difference": {
            "status": "EVALUABLE" if paired_diffs else "NOT_EVALUABLE",
            "numerator": sum(paired_diffs), "denominator": len(paired_diffs),
            "numerator_unit": "relevant_video_count_semantic_minus_metadata",
            "denominator_unit": "queries_with_video_results",
            "value": Fraction(sum(paired_diffs), len(paired_diffs)) if paired_diffs else None,
        },
        "absolute_semantic_moment_utility": ratio(sum(semantic_values), len(semantic_values)),
        "duplicate_burden": {"numerator": duplicate_burden, "denominator": filled},
        "no_match_any_result_rate": any_result_rate,
        "no_match_useful_contradiction_rate": useful_contradiction_rate,
        "abstention": ratio(len(abstained_queries), len(all_query_ids)),
        "false_abstention": ratio(false_abstention, len(abstained_queries)),
        "judgeability_agreement": ratio(sum(a == b for a, b in judgeability_pairs), len(judgeability_pairs)),
        "ordinal_agreement": ratio(sum(a == b for a, b in ordinal_pairs), len(ordinal_pairs)),
        "paired_moment_lift": ({
            "status": "EVALUABLE", "numerator": sum(paired_moment_differences),
            "denominator": len(paired_moment_differences),
            "value": sum(paired_moment_differences, Fraction()) / len(paired_moment_differences),
        } if paired_moment_differences else {
            "status": "NOT_EVALUABLE", "numerator": 0, "denominator": 0, "value": None,
        }),
        "recall": {"status": "NOT_EVALUABLE", "reason": "RELEVANT_RESULT_UNIVERSE_NOT_ESTABLISHED"},
    }
