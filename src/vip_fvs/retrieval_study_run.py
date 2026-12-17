"""Pure orchestration for frozen, human-judged retrieval study runs.

This module accepts already-produced retrieval records. It never executes retrieval,
loads a model, accesses media, or reads/writes files or network resources.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
import hashlib
import hmac
import json
import math
from fractions import Fraction
from types import MappingProxyType
from typing import Any, Mapping, Sequence

if __package__:
    from .retrieval_study_adapter import (
        JudgmentBundles, StudyQuery, TemporalCandidate, VideoCandidate,
        build_judgment_bundles, cluster_moments, freeze_study_labels, recompute_metrics,
    )
else:  # direct-module test import avoids unrelated package initialization
    from retrieval_study_adapter import (
        JudgmentBundles, StudyQuery, TemporalCandidate, VideoCandidate,
        build_judgment_bundles, cluster_moments, freeze_study_labels, recompute_metrics,
    )


@dataclass(frozen=True)
class ArmSpec:
    arm_id: str
    role: str


@dataclass(frozen=True)
class StudyRunSpec:
    study_id: str
    queries: tuple[StudyQuery, ...]
    arms: tuple[ArmSpec, ...]
    source_snapshot_digest: str
    corpus_manifest_digest: str
    retrieval_config_digests: tuple[tuple[str, str], ...]
    model_tool_identity: str
    run_id: str
    query_answerability: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class PairResult:
    query_id: str
    arm_id: str
    execution_status: str
    video_candidates: tuple[VideoCandidate, ...] = ()
    temporal_candidates: tuple[TemporalCandidate, ...] = ()
    explicit_abstention: bool = False
    failure_code: str | None = None
    study_id: str | None = None
    run_id: str | None = None
    source_snapshot_digest: str | None = None
    corpus_manifest_digest: str | None = None
    retrieval_config_digest: str | None = None
    model_tool_identity: str | None = None


@dataclass(frozen=True)
class PairLedgerRow:
    query_id: str
    arm_id: str
    status: str
    execution_status: str
    candidate_count: int
    explicit_abstention: bool
    failure_code: str | None


@dataclass(frozen=True)
class StudyRunResult:
    study_id: str
    provenance: Mapping[str, Any]
    ledger: tuple[PairLedgerRow, ...]
    coverage: Mapping[str, int]
    public_judgments: tuple[Mapping[str, Any], ...]
    private_resolvers: tuple[Mapping[str, Any], ...]
    private_rankings: tuple[Mapping[str, Any], ...]
    primary_metrics_k5: Mapping[str, Any]
    primary_metrics_k10: Mapping[str, Any]
    sensitivity_metrics_k5: Mapping[str, Any]
    sensitivity_metrics_k10: Mapping[str, Any]
    artifact_digest: str


def pair_result_from_personal_local_search(
    result: Any,
    *,
    query_id: str,
    arm_id: str,
    spec: StudyRunSpec,
    video_id_by_occurrence: Mapping[str, str],
) -> PairResult:
    """Adapt a completed generated Personal Local result into study candidates.

    A returned zero-score hit remains a candidate. An empty hit tuple is a
    completed empty result; this adapter never infers explicit abstention.
    The caller must supply the study's frozen occurrence-to-video mapping and
    the query/arm provenance represented by ``spec``.
    """
    if __package__:
        from .retrieval_study_adapter import TemporalCandidate
    else:
        from retrieval_study_adapter import TemporalCandidate

    if (type(getattr(result, "hits", None)) is not tuple
            or type(getattr(result, "snapshot_sha256", None)) is not str):
        raise ValueError("PERSONAL_LOCAL_RESULT_REQUIRED")
    if not isinstance(spec, StudyRunSpec) or arm_id not in dict(spec.retrieval_config_digests):
        raise ValueError("INVALID_STUDY_ADAPTER_CONTEXT")
    if query_id not in {query.query_id for query in spec.queries}:
        raise ValueError("UNKNOWN_STUDY_QUERY")
    if result.snapshot_sha256 != spec.source_snapshot_digest:
        raise ValueError("PAIR_SOURCE_SNAPSHOT_MISMATCH")
    videos: list[VideoCandidate] = []
    moments: list[TemporalCandidate] = []
    for hit in result.hits:
        try:
            occurrence_id = hit.occurrence_id
            revision_id = hit.source_revision_id
            rank = hit.rank
            score = float(hit.score)
            video_id = video_id_by_occurrence.get(occurrence_id)
        except (AttributeError, TypeError, ValueError) as exc:
            raise ValueError("INVALID_PERSONAL_LOCAL_HIT") from exc
        if type(video_id) is not str or not video_id.strip():
            raise ValueError("STUDY_VIDEO_IDENTITY_MISSING")
        candidate_id = f"{arm_id}:{occurrence_id}:{rank}"
        videos.append(VideoCandidate(candidate_id, arm_id, query_id, video_id,
                                     revision_id, rank, score))
        moments.append(TemporalCandidate(
            candidate_id + ":moment", arm_id, query_id, video_id, occurrence_id,
            revision_id, f"stream:{hit.stream_index}", hit.timebase_num,
            hit.timebase_den, hit.start_pts, hit.end_pts_exclusive, rank,
            score, hit.window_fingerprint,
        ))
    return PairResult(
        query_id, arm_id, "COMPLETED", tuple(videos), tuple(moments),
        study_id=spec.study_id, run_id=spec.run_id,
        source_snapshot_digest=spec.source_snapshot_digest,
        corpus_manifest_digest=spec.corpus_manifest_digest,
        retrieval_config_digest=dict(spec.retrieval_config_digests)[arm_id],
        model_tool_identity=spec.model_tool_identity,
    )


_ALLOWED_ARMS = {
    "semantic": "PRIMARY",
    "metadata": "PRIMARY",
    "metadata_forced_top_k_sensitivity": "SENSITIVITY",
}
_DIGEST_LENGTH = 64


def _freeze(value: Any) -> Any:
    """Recursively copy mutable containers into immutable result values."""
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(item) for item in value)
    return value


def _canonical_value(value: Any) -> Any:
    """Convert result values to deterministic JSON-compatible data."""
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _canonical_value(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Mapping):
        if any(type(key) is not str for key in value):
            raise ValueError("NON_TEXT_ARTIFACT_KEY")
        return {key: _canonical_value(value[key]) for key in sorted(value)}
    if isinstance(value, Fraction):
        return {"$fraction": [value.numerator, value.denominator]}
    if isinstance(value, (tuple, list)):
        return [_canonical_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        normalized = [_canonical_value(item) for item in value]
        return sorted(normalized, key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))
    if value is None or type(value) in {str, int, bool}:
        return value
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("NONFINITE_ARTIFACT_NUMBER")
        return value
    raise ValueError("UNSUPPORTED_ARTIFACT_VALUE")


def _artifact_digest(payload: Mapping[str, Any]) -> str:
    canonical = json.dumps(_canonical_value(payload), ensure_ascii=False, allow_nan=False,
                           sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _text(value: Any, name: str) -> str:
    if type(value) is not str or not value.strip() or "\0" in value:
        raise ValueError(f"INVALID_{name.upper()}")
    return value


def _validate_spec(spec: StudyRunSpec) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if not isinstance(spec, StudyRunSpec):
        raise ValueError("INVALID_STUDY_SPEC")
    _text(spec.study_id, "study_id")
    _text(spec.run_id, "run_id")
    for field in ("source_snapshot_digest", "corpus_manifest_digest"):
        value = getattr(spec, field)
        if type(value) is not str or len(value) != _DIGEST_LENGTH or any(c not in "0123456789abcdef" for c in value):
            raise ValueError(f"INVALID_{field.upper()}")
    _text(spec.model_tool_identity, "model_tool_identity")
    if type(spec.queries) is not tuple or not spec.queries or any(not isinstance(q, StudyQuery) for q in spec.queries):
        raise ValueError("INVALID_QUERY_UNIVERSE")
    for query in spec.queries:
        _text(query.query_id, "query_id")
        _text(query.text, "query_text")
        if type(query.confirmed_no_match) is not bool:
            raise ValueError("INVALID_NO_MATCH_STATUS")
    query_ids = tuple(q.query_id for q in spec.queries)
    if len(set(query_ids)) != len(query_ids):
        raise ValueError("DUPLICATE_QUERY")
    if type(spec.arms) is not tuple or not spec.arms or any(not isinstance(a, ArmSpec) for a in spec.arms):
        raise ValueError("INVALID_ARM_UNIVERSE")
    arm_ids = tuple(a.arm_id for a in spec.arms)
    if (len(set(arm_ids)) != len(arm_ids) or set(arm_ids) != set(_ALLOWED_ARMS)
            or any(_ALLOWED_ARMS.get(a.arm_id) != a.role for a in spec.arms)):
        raise ValueError("INVALID_ARM_UNIVERSE")
    if not {"semantic", "metadata"}.issubset(arm_ids):
        raise ValueError("PRIMARY_ARMS_REQUIRED")
    if type(spec.retrieval_config_digests) is not tuple:
        raise ValueError("INVALID_CONFIG_DIGEST_UNIVERSE")
    configs = dict(spec.retrieval_config_digests)
    if len(configs) != len(spec.retrieval_config_digests) or set(configs) != set(arm_ids):
        raise ValueError("INVALID_CONFIG_DIGEST_UNIVERSE")
    if any(type(d) is not str or len(d) != _DIGEST_LENGTH or any(c not in "0123456789abcdef" for c in d)
           for d in configs.values()):
        raise ValueError("INVALID_CONFIG_DIGEST")
    if type(spec.query_answerability) is not tuple:
        raise ValueError("INVALID_QUERY_ANSWERABILITY")
    answerability = dict(spec.query_answerability)
    if (len(answerability) != len(spec.query_answerability) or set(answerability) - set(query_ids)
            or any(value not in {"ANSWERABLE", "CONFIRMED_NO_MATCH", "UNKNOWN_OR_NOT_EVALUABLE"}
                   for value in answerability.values())):
        raise ValueError("INVALID_QUERY_ANSWERABILITY")
    if any(q.confirmed_no_match and answerability.get(q.query_id, "CONFIRMED_NO_MATCH") != "CONFIRMED_NO_MATCH"
           for q in spec.queries):
        raise ValueError("CONFLICTING_QUERY_ANSWERABILITY")
    return query_ids, arm_ids


def _validate_pair(pair: PairResult, query_id: str, arm_id: str, spec: StudyRunSpec) -> int:
    if not isinstance(pair, PairResult) or (pair.query_id, pair.arm_id) != (query_id, arm_id):
        raise ValueError("PAIR_IDENTITY_MISMATCH")
    provenance = (pair.study_id, pair.run_id, pair.source_snapshot_digest, pair.corpus_manifest_digest,
                  pair.retrieval_config_digest, pair.model_tool_identity)
    if any(value is None for value in provenance):
        raise ValueError("MISSING_EXECUTION_PROVENANCE")
    if pair.study_id != spec.study_id:
        raise ValueError("PAIR_STUDY_IDENTITY_MISMATCH")
    if pair.run_id != spec.run_id:
        raise ValueError("PAIR_RUN_IDENTITY_MISMATCH")
    if pair.source_snapshot_digest != spec.source_snapshot_digest:
        raise ValueError("PAIR_SOURCE_SNAPSHOT_MISMATCH")
    if pair.corpus_manifest_digest != spec.corpus_manifest_digest:
        raise ValueError("PAIR_CORPUS_MANIFEST_MISMATCH")
    if pair.retrieval_config_digest != dict(spec.retrieval_config_digests)[arm_id]:
        raise ValueError("PAIR_RETRIEVAL_CONFIG_MISMATCH")
    if pair.model_tool_identity != spec.model_tool_identity:
        raise ValueError("PAIR_MODEL_TOOL_IDENTITY_MISMATCH")
    if pair.execution_status not in {"COMPLETED", "FAILED", "NOT_RUN"}:
        raise ValueError("INVALID_EXECUTION_STATUS")
    if pair.execution_status == "FAILED":
        if (type(pair.failure_code) is not str or not 1 <= len(pair.failure_code) <= 64
                or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in pair.failure_code)):
            raise ValueError("INVALID_FAILURE_CODE")
    elif pair.failure_code is not None:
        raise ValueError("UNEXPECTED_FAILURE_CODE")
    if type(pair.video_candidates) is not tuple or type(pair.temporal_candidates) is not tuple:
        raise ValueError("MUTABLE_CANDIDATE_COLLECTION")
    if type(pair.explicit_abstention) is not bool:
        raise ValueError("INVALID_ABSTENTION_STATUS")
    candidates: tuple[Any, ...] = (*pair.video_candidates, *pair.temporal_candidates)
    if pair.execution_status != "COMPLETED" and (candidates or pair.explicit_abstention):
        raise ValueError("RESULTS_WITH_NONCOMPLETED_STATUS")
    if pair.explicit_abstention and candidates:
        raise ValueError("INVALID_ABSTENTION_EXECUTION_STATE")
    for item in pair.video_candidates:
        if not isinstance(item, VideoCandidate):
            raise ValueError("INVALID_VIDEO_CANDIDATE")
    for item in pair.temporal_candidates:
        if not isinstance(item, TemporalCandidate):
            raise ValueError("INVALID_TEMPORAL_CANDIDATE")
    if any(item.query_id != query_id or item.arm_id != arm_id for item in candidates):
        raise ValueError("CANDIDATE_PAIR_MISMATCH")
    ids = [_text(item.candidate_id, "candidate_id") for item in candidates]
    if len(ids) != len(set(ids)):
        raise ValueError("DUPLICATE_CANDIDATE_ID")
    ranks = [item.rank for item in candidates]
    if any(type(rank) is not int or rank < 1 or rank > 10 for rank in ranks):
        raise ValueError("INVALID_CANDIDATE_RANK")
    if len(pair.video_candidates) > 10 or len(pair.temporal_candidates) > 10:
        raise ValueError("CANDIDATE_LIMIT_EXCEEDED")
    for rows in (pair.video_candidates, pair.temporal_candidates):
        if len({item.rank for item in rows}) != len(rows):
            raise ValueError("DUPLICATE_CANDIDATE_RANK")
    return len(candidates)


def run_study(
    spec: StudyRunSpec,
    pair_results: Sequence[PairResult],
    *,
    run_seed: bytes,
    adjudicated_labels: Mapping[str, Mapping[str, Any]] | None = None,
) -> StudyRunResult:
    """Assemble blinded artifacts and fixed-universe metrics from frozen inputs.

    ``run_seed`` must be a unique 32-byte CSPRNG secret supplied by the caller;
    it is never returned or persisted. Domain-separated HMAC keys isolate public
    judge identifiers from public presentation ordering.
    """
    query_ids, arm_ids = _validate_spec(spec)
    if type(run_seed) is not bytes or len(run_seed) != 32:
        raise ValueError("INVALID_RUN_SEED")
    judge_seed = hmac.new(run_seed, b"vip-study-judge-id-v1", hashlib.sha256).hexdigest()
    order_key = hmac.new(run_seed, b"vip-study-public-order-v1", hashlib.sha256).digest()
    query_by_id = {q.query_id: q for q in spec.queries}
    expected = {(q, a) for q in query_ids for a in arm_ids}
    provided: dict[tuple[str, str], PairResult] = {}
    all_candidate_ids: set[str] = set()
    for pair in pair_results:
        key = (getattr(pair, "query_id", None), getattr(pair, "arm_id", None))
        if key not in expected:
            raise ValueError("UNKNOWN_PAIR")
        if key in provided:
            raise ValueError("DUPLICATE_PAIR")
        _validate_pair(pair, *key, spec)
        candidate_ids = {item.candidate_id for item in (*pair.video_candidates, *pair.temporal_candidates)}
        if all_candidate_ids.intersection(candidate_ids):
            raise ValueError("DUPLICATE_STUDY_CANDIDATE_ID")
        all_candidate_ids.update(candidate_ids)
        provided[key] = pair

    ledger: list[PairLedgerRow] = []
    videos: list[VideoCandidate] = []
    moments: list[TemporalCandidate] = []
    statuses: dict[tuple[str, str], str] = {}
    abstentions: set[tuple[str, str]] = set()
    for qid in query_ids:
        for aid in arm_ids:
            pair = provided.get((qid, aid))
            if pair is None:
                state, execution, count, abstained, failure_code = "MISSING", "MISSING", 0, False, None
            else:
                execution = pair.execution_status
                count = len(pair.video_candidates) + len(pair.temporal_candidates)
                abstained = pair.explicit_abstention
                failure_code = pair.failure_code
                state = ("FAILED" if execution == "FAILED" else "NOT_RUN" if execution == "NOT_RUN" else
                         "EXPLICIT_ABSTENTION" if abstained else "COMPLETED_WITH_RESULTS" if count else "COMPLETED_EMPTY")
                videos.extend(pair.video_candidates)
                moments.extend(pair.temporal_candidates)
            ledger.append(PairLedgerRow(qid, aid, state, execution, count, abstained, failure_code))
            statuses[(qid, aid)] = "COMPLETED" if execution == "COMPLETED" else execution
            if abstained:
                abstentions.add((qid, aid))

    # Pool judgments separately per frozen query, then HMAC-shuffle only public presentation.
    public_rows: list[Mapping[str, Any]] = []
    private_resolvers: list[Mapping[str, Any]] = []
    private_rankings: list[Mapping[str, Any]] = []
    for qid in query_ids:
        query_videos = tuple(v for v in videos if v.query_id == qid)
        query_moments = tuple(m for m in moments if m.query_id == qid)
        clusters = cluster_moments(query_moments)
        bundle: JudgmentBundles = build_judgment_bundles(query_by_id[qid], query_videos, clusters,
                                                          run_seed=judge_seed)
        public_rows.extend(bundle.public_records)
        private_resolvers.extend(bundle.private_resolvers)
        private_rankings.extend(bundle.private_rankings)
    public_rows.sort(key=lambda row: hmac.new(
        order_key, (row["judge_id"] + "\0public-order-v1").encode(), hashlib.sha256).digest())
    public_frozen = _freeze(tuple(public_rows))
    resolver_frozen = _freeze(tuple(private_resolvers))
    ranking_frozen = _freeze(tuple(private_rankings))

    labels = dict(adjudicated_labels or {})
    known_judges = {row["judge_id"] for row in resolver_frozen}
    if set(labels) - known_judges:
        raise ValueError("UNKNOWN_ADJUDICATED_LABEL")
    frozen_labels = freeze_study_labels({}, labels).adjudicated
    labels_by_candidate: dict[str, Mapping[str, Any]] = {}
    video_judgments: dict[str, Mapping[str, Any]] = {}
    for row in ranking_frozen:
        label = frozen_labels.get(row["judge_id"])
        if label is None:
            continue
        if row["kind"] == "video":
            video_judgments[row["judge_id"]] = label
        else:
            labels_by_candidate[row["candidate_id"]] = label

    def metrics(k: int, selected_arms: tuple[str, ...]):
        video_rows = tuple(r for r in ranking_frozen if r["kind"] == "video" and r["arm_id"] in selected_arms and r["rank"] <= k)
        slot_rows = tuple({"query_id": m.query_id, "arm_id": m.arm_id, "candidate_id": m.candidate_id}
                          for m in moments if m.arm_id in selected_arms and m.rank <= k)
        pair_status = {(q, a): statuses.get((q, a), "MISSING") for q in query_ids for a in selected_arms}
        return recompute_metrics(
            top_k=k, slots=slot_rows, labels=labels_by_candidate,
            video_rankings=video_rows, video_judgments=video_judgments,
            queries=spec.queries, arms=selected_arms, execution_statuses=pair_status,
            query_answerability=dict(spec.query_answerability),
            abstentions=frozenset(pair for pair in abstentions if pair[1] in selected_arms),
            metadata_has_moment_localization=False,
        )

    primary_arms = ("semantic", "metadata")
    sensitivity_arms = ("metadata_forced_top_k_sensitivity",)
    primary_k5 = _freeze(metrics(5, primary_arms))
    primary_k10 = _freeze(metrics(10, primary_arms))
    sensitivity_k5 = _freeze(metrics(5, sensitivity_arms))
    sensitivity_k10 = _freeze(metrics(10, sensitivity_arms))
    def sensitivity_pair(k: int, sensitivity_metrics: Mapping[str, Any]) -> Mapping[str, Any]:
        semantic_metrics = metrics(k, ("semantic",))
        semantic_queries = semantic_metrics["arm_metrics"]["semantic"]["per_query"]
        forced_queries = sensitivity_metrics["arm_metrics"]["metadata_forced_top_k_sensitivity"]["per_query"]
        rows: dict[str, Mapping[str, Any]] = {}
        deltas: list[int] = []
        lower_deltas: list[int] = []
        upper_deltas: list[int] = []
        uncertain = False
        for qid in sorted(query_ids):
            if statuses.get((qid, "semantic")) != "COMPLETED" or statuses.get(
                    (qid, "metadata_forced_top_k_sensitivity")) != "COMPLETED":
                rows[qid] = MappingProxyType({"status": "NOT_EVALUABLE",
                    "reason": "INCOMPLETE_PAIRED_EXECUTION", "difference": None})
                continue
            sem = semantic_queries[qid]
            forced = forced_queries[qid]
            delta = sem["video_useful_lower"] - forced["video_useful_lower"]
            low = sem["video_useful_lower"] - forced["video_useful_upper"]
            high = sem["video_useful_upper"] - forced["video_useful_lower"]
            is_uncertain = bool(sem["video_judgment_incomplete"] or forced["video_judgment_incomplete"])
            uncertain = uncertain or is_uncertain
            deltas.append(delta)
            lower_deltas.append(low)
            upper_deltas.append(high)
            rows[qid] = MappingProxyType({"status": "EVALUABLE_WITH_UNCERTAINTY" if is_uncertain else "EVALUABLE",
                "semantic_success": sem["video_useful_lower"], "forced_top_k_success": forced["video_useful_lower"],
                "difference": delta, "difference_lower": low, "difference_upper": high,
                "judgment_incomplete": is_uncertain})
        count = len(deltas)
        return _freeze({
            "paired_video_by_query_semantic_vs_forced_top_k": rows,
            "paired_semantic_forced_top_k_coverage": {
                "frozen_query_count": len(query_ids),
                "completed_paired_queries": count,
                "not_evaluable_queries": len(query_ids) - count,
            },
            "paired_video_difference_semantic_vs_forced_top_k": {
                "status": ("EVALUABLE_WITH_UNCERTAINTY" if uncertain else "EVALUABLE") if count else "NOT_EVALUABLE",
                "numerator": sum(deltas), "denominator": count,
                "numerator_unit": "paired_query_video_success_difference_semantic_minus_forced_top_k",
                "denominator_unit": "queries_with_semantic_and_forced_top_k_completed",
                "lower_numerator": sum(lower_deltas), "upper_numerator": sum(upper_deltas),
                "value": Fraction(sum(deltas), count) if count else None,
            },
        })
    sensitivity_k5 = _freeze({**dict(sensitivity_k5), **dict(sensitivity_pair(5, sensitivity_k5))})
    sensitivity_k10 = _freeze({**dict(sensitivity_k10), **dict(sensitivity_pair(10, sensitivity_k10))})
    primary_rows = [row for row in ledger if row.arm_id in primary_arms]
    coverage = _freeze({
        "frozen_pair_count": len(ledger),
        "primary_pair_universe": len(query_ids) * len(primary_arms),
        "completed_primary_pairs": sum(row.execution_status == "COMPLETED" for row in primary_rows),
        "completed_primary_query_pairs": sum(
            statuses.get((q, a)) == "COMPLETED" for q in query_ids for a in primary_arms
        ),
        "completed_paired_queries": sum(
            statuses.get((q, "semantic")) == statuses.get((q, "metadata")) == "COMPLETED" for q in query_ids
        ),
    })
    provenance = _freeze({
        "run_id": spec.run_id,
        "source_snapshot_digest": spec.source_snapshot_digest,
        "corpus_manifest_digest": spec.corpus_manifest_digest,
        "retrieval_config_digests": dict(spec.retrieval_config_digests),
        "model_tool_identity": spec.model_tool_identity,
        "query_answerability": dict(spec.query_answerability),
    })
    ledger_frozen = _freeze(tuple(ledger))
    artifact_payload = {
        "study_id": spec.study_id,
        "provenance": provenance,
        "ledger": ledger_frozen,
        "coverage": coverage,
        "public_judgments": public_frozen,
        "private_resolvers": resolver_frozen,
        "private_rankings": ranking_frozen,
        "primary_metrics_k5": primary_k5,
        "primary_metrics_k10": primary_k10,
        "sensitivity_metrics_k5": sensitivity_k5,
        "sensitivity_metrics_k10": sensitivity_k10,
    }
    digest = _artifact_digest(artifact_payload)
    return StudyRunResult(spec.study_id, provenance, ledger_frozen, coverage, public_frozen, resolver_frozen,
                          ranking_frozen, primary_k5, primary_k10, sensitivity_k5, sensitivity_k10, digest)
