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
    if type(run_seed) is not str or len(run_seed.encode("utf-8")) < 32:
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


def _compute_ordinal_agreement(
    label_rows: Sequence[Mapping[str, Any]],
) -> Mapping[str, Any]:
    """Compute judgeability, exact, and linear/quadratic weighted kappa over label pairs."""
    judgeability_pairs: list[tuple[str, str]] = []
    ordinal_pairs: list[tuple[int, int]] = []
    ordinal_contingency = [[0, 0, 0] for _ in range(3)]
    ordinal_excluded_count = 0
    ordinal_map = {"NOT_USEFUL": 0, "PARTLY_USEFUL": 1, "USEFUL": 2}
    for label in label_rows:
        j = label.get("judgeability_labels")
        if isinstance(j, (tuple, list)) and len(j) == 2:
            if any(x not in {"JUDGEABLE", "CANNOT_JUDGE"} for x in j):
                raise ValueError("INVALID_JUDGEABILITY_PAIR")
            judgeability_pairs.append((str(j[0]), str(j[1])))
        u = label.get("usefulness_labels")
        if isinstance(u, (tuple, list)) and len(u) == 2:
            if not isinstance(j, (tuple, list)) or len(j) != 2:
                raise ValueError("ORDINAL_LABEL_WITHOUT_JUDGEABILITY_PAIR")
            if all(x == "JUDGEABLE" for x in j):
                if not all(x in ordinal_map for x in u):
                    raise ValueError("INVALID_THREE_LEVEL_ORDINAL_LABEL")
                ordinal_pairs.append((ordinal_map[u[0]], ordinal_map[u[1]]))
                ordinal_contingency[ordinal_map[u[0]]][ordinal_map[u[1]]] += 1
            elif any(state == "CANNOT_JUDGE" and value is not None for state, value in zip(j, u)):
                raise ValueError("ORDINAL_LABEL_ON_UNJUDGEABLE_PAIR")
            elif any(state == "JUDGEABLE" and value not in ordinal_map for state, value in zip(j, u)):
                raise ValueError("INVALID_THREE_LEVEL_ORDINAL_LABEL")
            else:
                ordinal_excluded_count += 1
        else:
            ordinal_excluded_count += 1

    def ratio(numerator: int, denominator: int) -> Mapping[str, Any]:
        return ({"status": "EVALUABLE", "numerator": numerator, "denominator": denominator,
                 "value": Fraction(numerator, denominator)} if denominator else
                {"status": "NOT_EVALUABLE", "numerator": 0, "denominator": 0, "value": None})

    agreement_weights: dict[str, Mapping[str, Any]] = {}
    for method in ("LINEAR", "QUADRATIC"):
        n_categories = 3
        weight = lambda i, j: (
            (Fraction(1) - Fraction(abs(i - j), n_categories - 1))
            if method == "LINEAR"
            else (Fraction(1) - Fraction((i - j) ** 2, (n_categories - 1) ** 2))
        )
        if not ordinal_pairs:
            agreement_weights[method] = {
                "status": "NOT_EVALUABLE", "weighting": method,
                "numerator": 0, "denominator": 0,
                "observed_weighted_agreement": None,
                "expected_weighted_agreement": None, "weighted_kappa": None,
            }
        else:
            n = len(ordinal_pairs)
            observed = sum((weight(a, b) for a, b in ordinal_pairs), Fraction()) / n
            left_counts = [sum(a == i for a, _ in ordinal_pairs) for i in (0, 1, 2)]
            right_counts = [sum(b == i for _, b in ordinal_pairs) for i in (0, 1, 2)]
            expected = sum(
                (weight(i, j) * left_counts[i] * right_counts[j] for i in range(3) for j in range(3)),
                Fraction(),
            ) / (n * n)
            kappa = None if expected == 1 else (observed - expected) / (1 - expected)
            agreement_weights[method] = {
                "status": "EVALUABLE" if kappa is not None else "NOT_EVALUABLE",
                "reason": None if kappa is not None else "DEGENERATE_KAPPA_DENOMINATOR",
                "weighting": method, "numerator": n, "denominator": n,
                "observed_weighted_agreement": observed,
                "expected_weighted_agreement": expected,
                "weighted_kappa": kappa,
            }

    return {
        "judgeability_agreement": ratio(sum(a == b for a, b in judgeability_pairs), len(judgeability_pairs)),
        "ordinal_exact_agreement": ratio(sum(a == b for a, b in ordinal_pairs), len(ordinal_pairs)),
        "ordinal_agreement_counts": MappingProxyType({
            "categories": ("NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"),
            "contingency_3x3": tuple(tuple(row) for row in ordinal_contingency),
            "left_marginals": tuple(sum(row) for row in ordinal_contingency),
            "right_marginals": tuple(sum(ordinal_contingency[i][j] for i in range(3)) for j in range(3)),
            "valid_pair_count": len(ordinal_pairs),
            "excluded_pair_count": ordinal_excluded_count,
        }),
        "ordinal_weighted_agreement": MappingProxyType(agreement_weights),
        "ordinal_agreement_designation": MappingProxyType({
            "primary": "LINEAR", "sensitivity": ("QUADRATIC",),
        }),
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
    if not _positive_int(top_k):
        raise ValueError("INVALID_TOP_K")
    if gallery_size is not None and not _positive_int(gallery_size):
        raise ValueError("INVALID_GALLERY_SIZE")
    if type(require_complete_query_answerability) is not bool:
        raise ValueError("INVALID_QUERY_ANSWERABILITY_FLAG")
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
    if (any(not isinstance(slot, Mapping) for slot in slots)
            or any(not isinstance(row, Mapping) for row in video_rankings)):
        raise ValueError("INVALID_RESULT_RECORD")
    if any(row.get("kind") != "video" for row in video_rankings):
        raise ValueError("INVALID_VIDEO_RANKING_KIND")
    observed_arms = {slot.get("arm_id") for slot in slots}
    observed_arms.update(row.get("arm_id") for row in video_rankings)
    if any(type(arm) is not str or not arm.strip() for arm in observed_arms):
        raise ValueError("INVALID_OBSERVED_ARM_ID")
    arm_ids = tuple(arms) if arms else tuple(sorted(observed_arms))
    if (any(type(arm) is not str or not arm.strip() for arm in arm_ids)
            or len(set(arm_ids)) != len(arm_ids)):
        raise ValueError("INVALID_OR_DUPLICATE_ARM_UNIVERSE")
    frozen_query_ids.update(query_ids)
    frozen_query_ids.update(abstained_queries)
    result_query_ids = [row.get("query_id") for row in video_rankings]
    result_query_ids.extend(slot.get("query_id") for slot in slots)
    if any(type(qid) is not str or not qid.strip() for qid in result_query_ids):
        raise ValueError("INVALID_RESULT_QUERY_ID")
    frozen_query_ids.update(result_query_ids)
    if not frozen_query_ids:
        frozen_query_ids.update(slot.get("query_id") for slot in slots)
    if any(qid not in frozen_query_ids for qid in confirmed_no_match_queries):
        raise ValueError("NO_MATCH_UNKNOWN_QUERY")
    if (arm_ids and not frozen_query_ids) or any(type(qid) is not str or not qid.strip() for qid in frozen_query_ids):
        raise ValueError("EMPTY_OR_INVALID_QUERY_UNIVERSE")
    pairs = {(qid, arm) for qid in frozen_query_ids for arm in arm_ids}
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for slot in slots:
        qid, arm = slot.get("query_id"), slot.get("arm_id")
        if type(qid) is not str or type(arm) is not str or (qid, arm) not in pairs:
            raise ValueError("INVALID_SLOT_IDENTITY")
        grouped.setdefault((qid, arm), []).append(slot)
    if any(len(rows) > top_k for rows in grouped.values()):
        raise ValueError("MORE_THAN_FIXED_K_SLOTS")
    statuses = dict(execution_statuses or {})
    if execution_statuses is not None and set(statuses) != pairs:
        raise ValueError("INCOMPLETE_EXECUTION_UNIVERSE")
    for pair in pairs:
        has_video_rows = any(row.get("query_id") == pair[0] and row.get("arm_id") == pair[1]
                             for row in video_rankings)
        statuses.setdefault(pair, "COMPLETED" if grouped.get(pair) or has_video_rows else "MISSING")
    if any(state not in {"COMPLETED", "FAILED", "NOT_RUN", "MISSING"} for state in statuses.values()):
        raise ValueError("INVALID_EXECUTION_STATUS")
    if any(grouped.get(pair) and statuses[pair] != "COMPLETED" for pair in pairs):
        raise ValueError("RESULTS_WITH_INCOMPLETE_EXECUTION")
    if any(any(row.get("query_id") == pair[0] and row.get("arm_id") == pair[1]
               for row in video_rankings) and statuses[pair] != "COMPLETED" for pair in pairs):
        raise ValueError("VIDEO_RESULTS_WITH_INCOMPLETE_EXECUTION")
    def has_any_result(pair: tuple[str, str]) -> bool:
        return bool(grouped.get(pair)) or any(row.get("query_id") == pair[0] and row.get("arm_id") == pair[1]
                                               for row in video_rankings)
    raw_answerability = dict(query_answerability or {})
    if any(qid not in frozen_query_ids for qid in raw_answerability):
        raise ValueError("ANSWERABILITY_UNKNOWN_QUERY")
    if any(value not in {"ANSWERABLE", "CONFIRMED_NO_MATCH", "UNKNOWN_OR_NOT_EVALUABLE"}
           for value in raw_answerability.values()):
        raise ValueError("INVALID_QUERY_ANSWERABILITY")
    if ((require_complete_query_answerability or raw_answerability)
            and set(raw_answerability) != set(frozen_query_ids)):
        raise ValueError("INCOMPLETE_QUERY_ANSWERABILITY")
    answerability = dict(raw_answerability)
    for qid in confirmed_no_match_queries:
        answerability.setdefault(qid, "CONFIRMED_NO_MATCH")
    if any(answerability.get(qid) not in (None, "CONFIRMED_NO_MATCH") for qid in confirmed_no_match_queries):
        raise ValueError("CONFLICTING_QUERY_ANSWERABILITY")
    confirmed_no_match_queries = frozenset(set(confirmed_no_match_queries) |
                                           {qid for qid, state in answerability.items()
                                            if state == "CONFIRMED_NO_MATCH"})
    if any(qid not in frozen_query_ids for qid in confirmed_no_match_queries):
        raise ValueError("NO_MATCH_UNKNOWN_QUERY")
    answerability_complete = set(raw_answerability) == set(frozen_query_ids)
    abstain_pairs = set(abstentions)
    if abstained_queries:
        if len(arm_ids) != 1:
            raise ValueError("AMBIGUOUS_LEGACY_ABSTENTION_ARM")
        abstain_pairs.update((qid, arm_ids[0]) for qid in abstained_queries)
    if any(pair not in pairs for pair in abstain_pairs):
        raise ValueError("ABSTENTION_UNKNOWN_QUERY_ARM")
    if any(statuses[pair] != "COMPLETED" or has_any_result(pair) for pair in abstain_pairs):
        raise ValueError("INVALID_ABSTENTION_EXECUTION_STATE")

    def ratio(numerator: int, denominator: int) -> Mapping[str, Any]:
        return ({"status": "EVALUABLE", "numerator": numerator, "denominator": denominator,
                 "value": Fraction(numerator, denominator)} if denominator else
                {"status": "NOT_EVALUABLE", "numerator": 0, "denominator": 0, "value": None})

    def incomplete_ratio(numerator: int, denominator: int, complete: bool) -> Mapping[str, Any]:
        return ratio(numerator, denominator) if complete else {
            "status": "NOT_EVALUABLE", "reason": "INCOMPLETE_EXECUTION_UNIVERSE",
            "numerator": numerator, "denominator": denominator, "value": None}

    video_judgments = video_judgments or {}
    video_results: dict[tuple[str, str], dict[tuple[str, str], Mapping[str, Any] | None]] = {}
    pooled_video_labels: dict[tuple[str, str, str], Mapping[str, Any] | None] = {}
    video_ranks: set[tuple[str, str, int]] = set()
    video_candidate_ids: set[tuple[str, str, str]] = set()
    for ranking in video_rankings:
        if ranking.get("kind") != "video":
            continue
        qid, arm = ranking.get("query_id"), ranking.get("arm_id")
        video_identity = (ranking.get("video_id"), ranking.get("source_revision_id"))
        judge_id = ranking.get("judge_id")
        rank = ranking.get("rank")
        if (type(qid) is not str or type(arm) is not str
                or any(type(value) is not str or not value for value in video_identity)
                or type(judge_id) is not str or (qid, arm) not in pairs
                or not _positive_int(rank) or rank > top_k):
            raise ValueError("INVALID_VIDEO_RANKING")
        rank_key = (qid, arm, rank)
        candidate_id = ranking.get("candidate_id")
        if candidate_id is not None:
            _required_text(candidate_id, "candidate_id")
            candidate_key = (qid, arm, candidate_id)
            if candidate_key in video_candidate_ids:
                raise ValueError("DUPLICATE_VIDEO_CANDIDATE_ID")
            video_candidate_ids.add(candidate_key)
        if rank_key in video_ranks:
            raise ValueError("DUPLICATE_VIDEO_RANK_SLOT")
        video_ranks.add(rank_key)
        relevance = video_judgments.get(judge_id)
        if relevance is not None:
            if not isinstance(relevance, Mapping):
                raise ValueError("INVALID_POOLED_VIDEO_JUDGMENT")
            judgeability = relevance.get("judgeability")
            usefulness = relevance.get("usefulness")
            if judgeability not in {"JUDGEABLE", "CANNOT_JUDGE"}:
                raise ValueError("INVALID_POOLED_VIDEO_JUDGEABILITY")
            if (judgeability == "JUDGEABLE" and usefulness not in {"NOT_USEFUL", "PARTLY_USEFUL", "USEFUL"}
                    or judgeability == "CANNOT_JUDGE" and usefulness is not None):
                raise ValueError("INVALID_POOLED_VIDEO_USEFULNESS")
        canonical_relevance = (MappingProxyType(dict(relevance)) if relevance is not None else None)
        pooled_key = (qid, video_identity[0], video_identity[1])
        previous = pooled_video_labels.get(pooled_key)
        if pooled_key in pooled_video_labels and previous != canonical_relevance:
            raise ValueError("CONFLICTING_POOLED_VIDEO_LABELS")
        pooled_video_labels[pooled_key] = canonical_relevance
        arm_results = video_results.setdefault((qid, arm), {})
        existing = arm_results.get(video_identity)
        if video_identity in arm_results and existing != canonical_relevance:
            raise ValueError("CONFLICTING_POOLED_VIDEO_LABELS")
        arm_results[video_identity] = canonical_relevance
    paired_rows: dict[str, Mapping[str, Any]] = {}
    paired_deltas: list[int] = []
    paired_delta_lowers: list[int] = []
    paired_delta_uppers: list[int] = []
    paired_video_uncertain = False
    if {"semantic", "metadata"}.issubset(set(arm_ids)):
        for qid in sorted(frozen_query_ids):
            semantic_done = statuses[(qid, "semantic")] == "COMPLETED"
            metadata_done = statuses[(qid, "metadata")] == "COMPLETED"
            if not semantic_done or not metadata_done:
                paired_rows[qid] = MappingProxyType({"status": "NOT_EVALUABLE",
                    "reason": "INCOMPLETE_PAIRED_EXECUTION", "semantic_success": None,
                    "metadata_success": None, "difference": None})
                continue
            arm_success: dict[str, int] = {}
            arm_success_upper: dict[str, int] = {}
            query_video_uncertain = False
            for arm in ("semantic", "metadata"):
                ranked = sorted((row for row in video_rankings
                                 if row.get("query_id") == qid and row.get("arm_id") == arm),
                                key=lambda row: row["rank"])
                distinct: set[tuple[str, str]] = set()
                useful_found = False
                uncertain_found = False
                for row in ranked:
                    identity = (row["video_id"], row["source_revision_id"])
                    if identity in distinct:
                        continue
                    distinct.add(identity)
                    judgment = video_judgments.get(row["judge_id"])
                    if judgment and judgment.get("judgeability") == "JUDGEABLE" and judgment.get("usefulness") == "USEFUL":
                        useful_found = True
                    elif not judgment or judgment.get("judgeability") == "CANNOT_JUDGE":
                        uncertain_found = True
                arm_success[arm] = int(useful_found)
                arm_success_upper[arm] = int(useful_found or uncertain_found)
                query_video_uncertain = query_video_uncertain or uncertain_found
            paired_video_uncertain = paired_video_uncertain or query_video_uncertain
            delta = arm_success["semantic"] - arm_success["metadata"]
            paired_deltas.append(delta)
            paired_delta_lowers.append(arm_success["semantic"] - arm_success_upper["metadata"])
            paired_delta_uppers.append(arm_success_upper["semantic"] - arm_success["metadata"])
            paired_rows[qid] = MappingProxyType({"status": "EVALUABLE_WITH_UNCERTAINTY" if query_video_uncertain else "EVALUABLE",
                "semantic_success": arm_success["semantic"],
                "metadata_success": arm_success["metadata"], "difference": delta,
                "difference_lower": paired_delta_lowers[-1], "difference_upper": paired_delta_uppers[-1],
                "semantic_success_upper": arm_success_upper["semantic"],
                "metadata_success_upper": arm_success_upper["metadata"],
                "judgment_incomplete": query_video_uncertain})
    labels_agreement = _compute_ordinal_agreement(tuple(labels.values()))
    if independent_moment_labels is not None:
        moment_agreement = _compute_ordinal_agreement(tuple(independent_moment_labels.values()))
    else:
        moment_agreement = labels_agreement
    if independent_video_labels is not None:
        video_agreement = _compute_ordinal_agreement(tuple(independent_video_labels.values()))
    else:
        video_agreement = _compute_ordinal_agreement(tuple(
            row for row in video_judgments.values()
            if isinstance(row, Mapping) and ("judgeability_labels" in row or "usefulness_labels" in row)
        ))
    has_legacy_label_pairs = any(
        isinstance(row, Mapping) and ("judgeability_labels" in row or "usefulness_labels" in row)
        for row in labels.values()
    )
    primary_agreement = labels_agreement if (has_legacy_label_pairs or independent_moment_labels is None) else moment_agreement
    paired_moment_differences: list[Fraction] = []
    if metadata_has_moment_localization:
        moment_by_query_arm: dict[tuple[str, str], list[int]] = {}
        for (qid, arm), rows in grouped.items():
            for row in rows:
                label = labels.get(row.get("candidate_id"), {})
                value = label.get("moment_usefulness")
                ordinal_map = {"NOT_USEFUL": 0, "PARTLY_USEFUL": 1, "USEFUL": 2}
                score = ordinal_map.get(value) if type(value) is str else value if type(value) is int and value in (0, 1, 2) else None
                if label.get("judgeability", "JUDGEABLE") == "JUDGEABLE" and score is not None:
                    moment_by_query_arm.setdefault((qid, arm), []).append(score)
        for qid in sorted({key[0] for key in moment_by_query_arm}):
            semantic_values_for_query = moment_by_query_arm.get((qid, "semantic"), [])
            metadata_values_for_query = moment_by_query_arm.get((qid, "metadata"), [])
            if semantic_values_for_query and metadata_values_for_query:
                semantic_mean = Fraction(sum(semantic_values_for_query), len(semantic_values_for_query))
                metadata_mean = Fraction(sum(metadata_values_for_query), len(metadata_values_for_query))
                paired_moment_differences.append(semantic_mean - metadata_mean)
    arm_metrics: dict[str, Mapping[str, Any]] = {}
    for arm in arm_ids:
        completed_pairs = [(qid, arm) for qid in frozen_query_ids if statuses[(qid, arm)] == "COMPLETED"]
        expected_pairs = [(qid, arm) for qid in frozen_query_ids]
        denominator = len(expected_pairs) * top_k
        filled_count = useful_count = judgeable_count = cannot_count = missing_label_count = 0
        lower = upper = query_success_count = query_success_upper = duplicate_burden = 0
        partial_useful_count = inclusive_useful_count = 0
        answerable_pairs = [(qid, arm) for qid in frozen_query_ids
                            if answerability.get(qid) == "ANSWERABLE" and statuses[(qid, arm)] == "COMPLETED"]
        false_abs = sum(1 for pair in answerable_pairs if pair in abstain_pairs)
        completed_no_match_pairs = [(qid, arm) for qid in frozen_query_ids
                                    if answerability.get(qid) == "CONFIRMED_NO_MATCH"
                                    and statuses[(qid, arm)] == "COMPLETED"]
        no_match_abstain = sum(pair in abstain_pairs for pair in completed_no_match_pairs)
        no_match_empty = sum(not has_any_result(pair) for pair in completed_no_match_pairs)
        no_match_query_universe = [qid for qid in frozen_query_ids if qid in confirmed_no_match_queries]
        no_match_complete = len(completed_no_match_pairs) == len(no_match_query_universe)
        answerable_query_universe = [qid for qid in frozen_query_ids if answerability.get(qid) == "ANSWERABLE"]
        answerable_complete = len(answerable_pairs) == len(answerable_query_universe)
        completed_query_pairs = [(qid, arm) for qid in frozen_query_ids if statuses[(qid, arm)] == "COMPLETED"]
        completed_empty_pairs = [pair for pair in completed_query_pairs if not has_any_result(pair)]
        answerable_empty_pairs = [pair for pair in answerable_pairs
                                  if not has_any_result(pair) and pair not in abstain_pairs]
        per_query: dict[str, Mapping[str, Any]] = {}
        no_match_any = 0
        no_match_judged_useful = 0
        no_match_den = 0
        video_success_count = video_useful_count = video_partly_useful_count = 0
        video_useful_lower_count = video_useful_upper_count = 0
        video_judged_count = video_unjudgeable_count = video_missing_judgment_count = 0
        query_success_den = 0
        for qid in sorted(frozen_query_ids):
            pair = (qid, arm)
            rows = grouped.get(pair, [])
            if statuses[pair] != "COMPLETED":
                per_query[qid] = MappingProxyType({"execution_status": statuses[pair], "result_count": None,
                    "filled_slots": None, "unfilled_slots": None, "useful_lower": None, "useful_upper": None})
                continue
            filled_count += len(rows)
            q_lower = q_upper = 0
            q_has_known_useful = False
            q_has_uncertain = False
            seen_candidate: set[str] = set()
            seen_rank: set[int] = set()
            for index, slot in enumerate(rows):
                cid = _required_text(slot.get("candidate_id"), "candidate_id")
                rank = slot.get("rank", index + 1)
                if not _positive_int(rank) or rank > top_k or rank in seen_rank or cid in seen_candidate:
                    raise ValueError("DUPLICATE_OR_INVALID_SLOT_RANK_OR_CANDIDATE")
                seen_rank.add(rank)
                seen_candidate.add(cid)
                label = labels.get(cid)
                if label is None:
                    missing_label_count += 1
                    q_upper += 1
                    q_has_uncertain = True
                else:
                    state = label.get("judgeability", "JUDGEABLE")
                    value = label.get("moment_usefulness")
                    ordinal_map = {"NOT_USEFUL": 0, "PARTLY_USEFUL": 1, "USEFUL": 2}
                    score = ordinal_map.get(value) if type(value) is str else value if type(value) is int and value in (0, 1, 2) else None
                    useful_label = label.get("useful")
                    if state == "CANNOT_JUDGE":
                        cannot_count += 1
                        q_upper += 1
                        q_has_uncertain = True
                    elif state == "JUDGEABLE" and type(useful_label) is bool and score is not None:
                        expected_useful = score == 2
                        partial_useful_count += int(score == 1)
                        inclusive_useful_count += int(score >= 1)
                        if useful_label != expected_useful:
                            raise ValueError("CONFLICTING_USEFULNESS_BOOLEAN_AND_ORDINAL")
                        judgeable_count += 1
                        q_lower += int(expected_useful)
                        q_upper += int(expected_useful)
                        q_has_known_useful = q_has_known_useful or expected_useful
                        if qid in confirmed_no_match_queries and expected_useful:
                            no_match_judged_useful += 1
                    else:
                        raise ValueError("INVALID_USEFULNESS_LABEL")
                burden = slot.get("duplicate_burden", 0)
                if type(burden) is not int or burden < 0:
                    raise ValueError("INVALID_DUPLICATE_BURDEN")
                duplicate_burden += burden
            lower += q_lower
            upper += q_upper + max(0, top_k - len(rows)) * 0
            success_possible = q_has_known_useful or q_has_uncertain
            if answerability.get(qid) == "ANSWERABLE":
                query_success_den += 1
                query_success_count += int(q_has_known_useful)
                query_success_upper += int(success_possible)
            if qid in confirmed_no_match_queries:
                no_match_den += 1
                no_match_any += int(has_any_result(pair))
            ranked_videos = sorted((row for row in video_rankings
                                    if row.get("query_id") == qid and row.get("arm_id") == arm),
                                   key=lambda row: row["rank"])
            distinct_videos: set[tuple[str, str]] = set()
            video_success = False
            q_video_lower = q_video_upper = q_video_partial = 0
            q_video_uncertain = False
            for ranking in ranked_videos:
                identity = (ranking["video_id"], ranking["source_revision_id"])
                if identity in distinct_videos:
                    continue
                distinct_videos.add(identity)
                judgment = video_judgments.get(ranking["judge_id"])
                if judgment is None:
                    video_missing_judgment_count += 1
                    q_video_upper += 1
                    q_video_uncertain = True
                elif judgment["judgeability"] == "CANNOT_JUDGE":
                    video_unjudgeable_count += 1
                    q_video_upper += 1
                    q_video_uncertain = True
                else:
                    video_judged_count += 1
                    usefulness = judgment["usefulness"]
                    q_video_partial += int(usefulness == "PARTLY_USEFUL")
                    q_video_lower += int(usefulness == "USEFUL")
                    q_video_upper += int(usefulness == "USEFUL")
                if judgment and judgment.get("judgeability") == "JUDGEABLE" and judgment.get("usefulness") == "USEFUL":
                    video_success = True
            video_success_count += int(video_success)
            video_useful_count += q_video_lower
            video_partly_useful_count += q_video_partial
            video_useful_lower_count += q_video_lower
            video_useful_upper_count += q_video_upper
            returned_video_count = len({(item["video_id"], item["source_revision_id"]) for item in ranked_videos})
            per_query[qid] = MappingProxyType({"execution_status": "COMPLETED", "result_count": len(rows),
                "result_count_by_level": MappingProxyType({"moment": len(rows),
                    "video": returned_video_count}),
                "returned_video_count": returned_video_count,
                "returned_moment_count": len(rows),
                "gallery_size": gallery_size,
                "filled_slots": len(rows), "unfilled_slots": top_k - len(rows),
                "useful_lower": q_lower, "useful_upper": q_upper,
                "query_success_lower": int(q_has_known_useful),
                "query_success_upper": int(success_possible),
                "judgment_missing": q_has_uncertain,
                "video_useful_lower": q_video_lower, "video_useful_upper": q_video_upper,
                "video_partly_useful": q_video_partial, "video_judgment_incomplete": q_video_uncertain})
        all_complete = len(completed_pairs) == len(expected_pairs)
        slots_den = denominator if all_complete else 0
        unknown_query_count = (
            len(frozen_query_ids) - len(answerable_query_universe) - len(no_match_query_universe)
        )
        rates = {
            "arm_id": arm,
            "top_k": top_k,
            "gallery_size": gallery_size,
            "frozen_query_count": len(frozen_query_ids),
            "query_answerability_complete": answerability_complete,
            "answerable_query_count": len(answerable_query_universe),
            "confirmed_no_match_query_count": len(no_match_query_universe),
            "unknown_or_unclassified_query_count": unknown_query_count,
            "fixed_k_useful_yield": {**incomplete_ratio(lower, denominator, all_complete), "lower_numerator": lower,
                                      "upper_numerator": upper, "denominator_unit": "frozen_query_arm_slots"},
            "judgeable_useful_fraction": ratio(sum(
                int(labels[row["candidate_id"]]["useful"]) for pair in completed_pairs
                for row in grouped.get(pair, []) if row["candidate_id"] in labels
                and labels[row["candidate_id"]].get("judgeability", "JUDGEABLE") == "JUDGEABLE"
                and type(labels[row["candidate_id"]].get("useful")) is bool), judgeable_count),
            "filled_slots": ratio(filled_count, slots_den),
            "unfilled_slots": ratio(denominator - filled_count, slots_den) if all_complete else
                              {"status": "NOT_EVALUABLE", "numerator": None, "denominator": denominator, "value": None},
            "judgeable_count": judgeable_count, "unjudgeable_count": cannot_count,
            "partly_useful_count": partial_useful_count,
            "inclusive_useful_count": inclusive_useful_count,
            "missing_label_count": missing_label_count,
            "duplicate_burden": {"numerator": duplicate_burden, "denominator": filled_count},
            "query_success": ratio(query_success_count, query_success_den),
            "query_success_lower_numerator": query_success_count,
            "query_success_upper_numerator": query_success_upper,
            "false_abstention": incomplete_ratio(false_abs, len(answerable_query_universe), answerable_complete),
            "abstention": incomplete_ratio(no_match_abstain, len(no_match_query_universe), no_match_complete),
            "explicit_abstention_rate": incomplete_ratio(
                len(abstain_pairs & set(completed_query_pairs)), len(expected_pairs), all_complete),
            "completed_empty_result_rate": incomplete_ratio(
                len(completed_empty_pairs), len(expected_pairs), all_complete),
            "answerable_query_empty_result_failure": incomplete_ratio(len(answerable_empty_pairs), len(answerable_query_universe), answerable_complete),
            "failed_execution_count": sum(statuses[pair] == "FAILED" for pair in expected_pairs),
            "missing_execution_count": sum(statuses[pair] in {"NOT_RUN", "MISSING"} for pair in expected_pairs),
            "video_useful_count": video_useful_count,
            "video_partly_useful_count": video_partly_useful_count,
            "video_useful_lower_count": video_useful_lower_count,
            "video_useful_upper_count": video_useful_upper_count,
            "video_judgeable_count": video_judged_count,
            "video_unjudgeable_count": video_unjudgeable_count,
            "video_missing_judgment_count": video_missing_judgment_count,
            "video_useful_yield": incomplete_ratio(video_useful_count, denominator, all_complete),
            "video_useful_yield_lower_numerator": video_useful_lower_count,
            "video_useful_yield_upper_numerator": video_useful_upper_count +
                sum(max(0, top_k - len([r for r in video_rankings if r.get("query_id") == qid and r.get("arm_id") == arm]))
                    for qid in frozen_query_ids if statuses[(qid, arm)] == "COMPLETED"),
            "endpoint_applicability": {"video_discovery": "EVALUABLE",
                "moment_usefulness": "EVALUABLE" if arm == "semantic" or metadata_has_moment_localization else "NOT_APPLICABLE",
                "temporal_localization": "EVALUABLE" if arm == "semantic" or metadata_has_moment_localization else "NOT_APPLICABLE"},
            "moment_usefulness": ({**ratio(lower, slots_den), "lower_numerator": lower,
                "upper_numerator": upper, "denominator_unit": "frozen_query_arm_moment_slots"}
                if arm == "semantic" or metadata_has_moment_localization else
                {"status": "NOT_APPLICABLE", "numerator": None, "denominator": None, "value": None}),
            "confirmed_no_match_completed_empty_rate": incomplete_ratio(
                no_match_empty, len(no_match_query_universe), no_match_complete),
            "false_abstention_numerator_unit": "answerable_completed_query_arm_pairs_with_no_candidate_or_explicit_abstention",
            "false_abstention_denominator_unit": "answerable_completed_query_arm_pairs",
            "confirmed_no_match_any_result_rate": incomplete_ratio(no_match_any, len(no_match_query_universe), no_match_complete),
            "confirmed_no_match_judged_useful_slot_count": no_match_judged_useful,
            "confirmed_no_match_judged_useful_rate": incomplete_ratio(
                no_match_judged_useful, len(no_match_query_universe) * top_k, no_match_complete),
            "video_discovery_success": ratio(video_success_count, len(completed_pairs)),
            "per_query": MappingProxyType(per_query),
            "execution_complete": all_complete,
            "result_count": filled_count,
            "absolute_semantic_moment_utility": ({**ratio(lower, slots_den), "lower_numerator": lower,
                "upper_numerator": upper, "denominator_unit": "frozen_query_arm_slots"} if arm == "semantic" else None),
        }
        arm_metrics[arm] = MappingProxyType(rates)

    paired_result = {"status": ("EVALUABLE_WITH_UNCERTAINTY" if paired_video_uncertain else "EVALUABLE")
                if paired_deltas else "NOT_EVALUABLE",
        "numerator": sum(paired_deltas), "denominator": len(paired_deltas),
        "numerator_unit": "paired_query_video_success_difference_semantic_minus_metadata",
        "denominator_unit": "queries_with_both_arms_completed",
        "lower_numerator": sum(paired_delta_lowers), "upper_numerator": sum(paired_delta_uppers),
        "value": Fraction(sum(paired_deltas), len(paired_deltas)) if paired_deltas else None}
    if metadata_has_moment_localization and not {"semantic", "metadata"}.issubset(set(arm_ids)):
        raise ValueError("MOMENT_LOCALIZATION_REQUIRES_PAIRED_ARMS")
    if metadata_has_moment_localization:
        moment_differences = []
        for qid in sorted(frozen_query_ids):
            if statuses[(qid, "semantic")] != "COMPLETED" or statuses[(qid, "metadata")] != "COMPLETED":
                continue
            semantic_lower = arm_metrics["semantic"]["per_query"][qid]["useful_lower"]
            metadata_lower = arm_metrics["metadata"]["per_query"][qid]["useful_lower"]
            moment_differences.append(Fraction(semantic_lower - metadata_lower, top_k))
        paired_moment_metric = {"status": "EVALUABLE" if moment_differences else "NOT_EVALUABLE",
            "numerator": sum(moment_differences, Fraction()), "denominator": len(moment_differences),
            "denominator_unit": "queries_with_both_arms_completed",
            "value": sum(moment_differences, Fraction()) / len(moment_differences) if moment_differences else None}
    else:
        paired_moment_metric = {"status": "NOT_APPLICABLE" if "metadata" in arm_ids else "NOT_EVALUABLE",
            "reason": "METADATA_HAS_NO_MOMENT_LOCALIZATION" if "metadata" in arm_ids else "PAIRED_ARMS_NOT_AVAILABLE",
            "numerator": None, "denominator": None, "value": None}
    return {"arm_metrics": MappingProxyType(arm_metrics), "paired_video_by_query": MappingProxyType(paired_rows),
        "paired_video_difference": paired_result,
        "gallery_size": gallery_size,
        "query_answerability_complete": answerability_complete,
        "judgeability_agreement": primary_agreement["judgeability_agreement"],
        "ordinal_exact_agreement": primary_agreement["ordinal_exact_agreement"],
        "ordinal_agreement_counts": primary_agreement["ordinal_agreement_counts"],
        "ordinal_weighted_agreement": primary_agreement["ordinal_weighted_agreement"],
        "ordinal_agreement_designation": primary_agreement["ordinal_agreement_designation"],
        "moment_ordinal_agreement": MappingProxyType(moment_agreement),
        "video_ordinal_agreement": MappingProxyType(video_agreement),
        "paired_moment_lift": paired_moment_metric,
        "recall": {"status": "NOT_EVALUABLE", "reason": "RELEVANT_RESULT_UNIVERSE_NOT_ESTABLISHED"}}
