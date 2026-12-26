"""Experimental versioned offline retrieval metrics (v2); keeps legacy metrics.py frozen.

Status: EXPERIMENTAL — no runtime consumer or migration requirement exists for
``metrics_v2``. Do not wire runtime callers or migrate legacy ``metrics.py``
consumers until an authorized consumer exists. Historical
``experiments/retrieval_quality/metrics.py`` and historical reports remain
unchanged.

Implements the VIP v2 retrieval evaluation rules:
- Rejects boolean, non-integer, non-positive, duplicate, and sparse/gapped
  ranks (enforcing contiguous 1..N rank positions per query).
- Computes P@k using the actual returned count ``min(len(ranked), k)`` and
  exposes per-cutoff denominators.
- Represents successful zero-result queries as non-computable (``zero_result``)
  distinct from missing or unexecuted retrieval (``execution_missing``).
- Emits ``None`` for ``nDCG@10`` when ``relevant`` is empty or ``idcg == 0``.
- Attaches evaluator/protocol version attribution to every returned and
  serialized evaluation payload.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math


EVALUATOR_NAME = "experiments.retrieval_quality.metrics_v2"
EVALUATOR_VERSION = "2.0.0"
PROTOCOL_VERSION = "vip-retrieval-quality-v2"
EVALUATOR_STATUS = "experimental"

_VALID_EXECUTION_STATUSES = frozenset({None, "completed", "zero_result", "execution_missing"})
_REQUIRED_ATTRIBUTION_KEYS = frozenset({"name", "version", "protocol_version", "status"})


@dataclass(frozen=True)
class EvaluationDigests:
    """Expected query and generation digests pinned for a v2 evaluation run."""

    query_digest: str
    generation_digest: str


def _evaluator_attribution():
    return {
        "name": EVALUATOR_NAME,
        "version": EVALUATOR_VERSION,
        "protocol_version": PROTOCOL_VERSION,
        "status": EVALUATOR_STATUS,
    }


def _index_queries(queries):
    query_rows_seq = tuple(queries)
    query_rows = {row["query_id"]: row for row in query_rows_seq}
    if len(query_rows) != len(query_rows_seq):
        raise ValueError("duplicate query_id")
    return query_rows


def _validate_digests(row, digests: EvaluationDigests):
    if row.get("query_digest") != digests.query_digest:
        raise ValueError("query/generation digest mismatch")
    if row.get("generation_digest") != digests.generation_digest:
        raise ValueError("query/generation digest mismatch")


def _validate_rank(rank):
    is_valid_int = isinstance(rank, int) and not isinstance(rank, bool)
    if not is_valid_int or rank < 1:
        raise ValueError("rank must be a positive integer")


def _validate_grade(grade):
    is_valid_int = isinstance(grade, int) and not isinstance(grade, bool)
    if not is_valid_int or grade not in range(4):
        raise ValueError("judgment grade must be an integer from 0 through 3")


def _validate_known_query(qid, query_rows):
    if qid not in query_rows:
        raise ValueError("unknown query_id")


def _append_unique_ranking(bucket, row):
    rows, seen_candidates, seen_ranks = bucket
    if row["candidate_id"] in seen_candidates:
        raise ValueError("duplicate ranked candidate")
    if row["rank"] in seen_ranks:
        raise ValueError("duplicate rank")
    seen_candidates.add(row["candidate_id"])
    seen_ranks.add(row["rank"])
    rows.append(row)


def _group_rankings(ranking_rows, query_rows, expected_digests):
    buckets = {}
    for row in ranking_rows:
        _validate_digests(row, expected_digests)
        _validate_rank(row.get("rank"))
        qid = row["query_id"]
        _validate_known_query(qid, query_rows)
        bucket = buckets.setdefault(qid, ([], set(), set()))
        _append_unique_ranking(bucket, row)
    return {qid: bucket[0] for qid, bucket in buckets.items()}


def _group_judgments(judgment_rows, query_rows, expected_digests):
    by_query = {}
    for row in judgment_rows:
        _validate_digests(row, expected_digests)
        _validate_grade(row.get("grade"))
        qid = row["query_id"]
        _validate_known_query(qid, query_rows)
        query_judgments = by_query.setdefault(qid, {})
        if row["candidate_id"] in query_judgments:
            raise ValueError("duplicate judgment")
        query_judgments[row["candidate_id"]] = row
    return by_query


def _validate_contiguous_ranks(ranked):
    actual = [row["rank"] for row in ranked]
    expected = list(range(1, len(ranked) + 1))
    if actual != expected:
        raise ValueError("missing rank positions")


def _validate_status_vs_rankings(status, has_rankings):
    if status == "completed" and not has_rankings:
        raise ValueError("completed query requires at least one ranking")
    if status in {"zero_result", "execution_missing"} and has_rankings:
        raise ValueError(f"{status} query must not have rankings")


def _resolve_execution_status(query_row, ranked):
    status = query_row.get("execution_status")
    if status not in _VALID_EXECUTION_STATUSES:
        raise ValueError("invalid execution_status")
    has_rankings = bool(ranked)
    _validate_status_vs_rankings(status, has_rankings)
    if status is not None:
        return status
    return "completed" if has_rankings else "execution_missing"


def _discounted_gain(grade, rank):
    return (2 ** grade - 1) / math.log2(rank + 1)


def _compute_dcg_at_10(ranked, grades):
    total = 0.0
    for row in ranked:
        if row["rank"] <= 10:
            total += _discounted_gain(grades.get(row["candidate_id"], 0), row["rank"])
    return total


def _compute_idcg_at_10(judged):
    ideal = sorted((row["grade"] for row in judged), reverse=True)[:10]
    return sum(_discounted_gain(grade, pos) for pos, grade in enumerate(ideal, 1))


def _compute_ndcg_at_10(ranked, judged, grades):
    idcg = _compute_idcg_at_10(judged)
    if not idcg:
        return None
    return _compute_dcg_at_10(ranked, grades) / idcg


def _precision_denominators(ranked):
    count = len(ranked)
    return {"P@1": min(count, 1), "P@5": min(count, 5), "P@10": min(count, 10)}


def _precision_at_k(ranked, relevant, cutoff):
    top_k = [row for row in ranked if row["rank"] <= cutoff]
    hits = sum(row["candidate_id"] in relevant for row in top_k)
    return hits / len(top_k)


def _compute_recall(ranked, relevant, complete):
    if not complete:
        return None
    ranked_ids = {row["candidate_id"] for row in ranked}
    return len(relevant & ranked_ids) / len(relevant)


def _score_zero_result(query_row, pool):
    return {
        "population": "zero_result",
        "execution_status": "zero_result",
        "metrics_computable": False,
        "non_computable_reason": "ZERO_RESULTS_RETURNED",
        "metrics": None,
        "denominators": {"P@1": 0, "P@5": 0, "P@10": 0},
        "judged_pool_complete": _is_pool_complete(query_row, pool),
    }


def _score_execution_missing(query_row, pool):
    record = {
        "population": "execution_missing",
        "execution_status": "execution_missing",
        "metrics_computable": False,
        "non_computable_reason": "EXECUTION_MISSING",
        "metrics": None,
        "denominators": None,
        "judged_pool_complete": _is_pool_complete(query_row, pool),
    }
    if "failure_reason" in query_row:
        record["failure_reason"] = query_row["failure_reason"]
    return record


def _score_positive_query(ranked, judged, relevant, complete):
    grades = {row["candidate_id"]: row["grade"] for row in judged}
    relevant_ranks = [row["rank"] for row in ranked if row["candidate_id"] in relevant]
    first = min(relevant_ranks, default=None)
    metrics = {
        "P@1": _precision_at_k(ranked, relevant, 1),
        "P@5": _precision_at_k(ranked, relevant, 5),
        "P@10": _precision_at_k(ranked, relevant, 10),
        "first_relevant_rank": first,
        "RR": 0.0 if first is None else 1 / first,
        "nDCG@10": _compute_ndcg_at_10(ranked, judged, grades),
        "recall": _compute_recall(ranked, relevant, complete),
    }
    return {
        "population": "positive",
        "execution_status": "completed",
        "metrics_computable": True,
        "metrics": metrics,
        "denominators": _precision_denominators(ranked),
        "judged_pool_complete": complete,
    }


def _score_empty_relevant(query_row, ranked, complete):
    denominators = _precision_denominators(ranked)
    if query_row.get("has_positive") is False and complete:
        return {
            "population": "no_positive",
            "execution_status": "completed",
            "metrics_computable": False,
            "non_computable_reason": "NO_POSITIVE_IN_COMPLETE_POOL",
            "metrics": None,
            "denominators": denominators,
            "judged_pool_complete": True,
        }
    return {
        "population": "not_found_in_ranked_pool",
        "execution_status": "completed",
        "metrics_computable": True,
        "metrics": {
            "P@1": 0.0,
            "P@5": 0.0,
            "P@10": 0.0,
            "first_relevant_rank": None,
            "RR": 0.0,
            "nDCG@10": None,
            "recall": None,
        },
        "denominators": denominators,
        "judged_pool_complete": complete,
    }


def _require_ranked_judged(ranked, pool):
    for row in ranked:
        entry = pool.get(row["candidate_id"])
        if entry is None or not entry["judged"]:
            raise ValueError("ranked candidate is not judged")


def _is_pool_complete(query_row, pool):
    if query_row.get("judged_pool_complete") is not True:
        return False
    return bool(pool) and all(row["judged"] for row in pool.values())


def _score_completed_query(query_row, ranked, pool):
    _validate_contiguous_ranks(ranked)
    _require_ranked_judged(ranked, pool)
    judged = [row for row in pool.values() if row["judged"]]
    relevant = {row["candidate_id"] for row in judged if row["grade"] > 0}
    complete = _is_pool_complete(query_row, pool)
    if not relevant:
        return _score_empty_relevant(query_row, ranked, complete)
    return _score_positive_query(ranked, judged, relevant, complete)


def _score_query(query_row, ranked, pool):
    status = _resolve_execution_status(query_row, ranked)
    if status == "execution_missing":
        return _score_execution_missing(query_row, pool)
    if status == "zero_result":
        return _score_zero_result(query_row, pool)
    return _score_completed_query(query_row, ranked, pool)


def serialize_evaluation(evaluation):
    """Serialize a v2 evaluation payload to canonical JSON with version attribution."""
    if not isinstance(evaluation, dict):
        raise ValueError("evaluation must be a mapping")
    attribution = evaluation.get("evaluator")
    if not isinstance(attribution, dict) or not _REQUIRED_ATTRIBUTION_KEYS.issubset(attribution):
        raise ValueError("evaluation missing evaluator/protocol version attribution")
    return json.dumps(evaluation, sort_keys=True)


def evaluate_v2(queries, rankings, judgments, *, digests: EvaluationDigests):
    """Experimental v2 evaluator scoring rankings against explicit judged pools.

    Remains experimental until an authorized runtime consumer exists; legacy
    ``experiments/retrieval_quality/metrics.py`` is preserved unchanged.
    """
    if not isinstance(digests, EvaluationDigests):
        raise TypeError("digests must be an EvaluationDigests instance")
    query_rows = _index_queries(queries)
    by_query_rank = _group_rankings(tuple(rankings), query_rows, digests)
    by_query_judgment = _group_judgments(tuple(judgments), query_rows, digests)
    query_results = {}
    for qid in sorted(query_rows):
        ranked = sorted(by_query_rank.get(qid, ()), key=lambda row: row["rank"])
        pool = by_query_judgment.get(qid, {})
        query_results[qid] = _score_query(query_rows[qid], ranked, pool)
    return {
        "evaluator": _evaluator_attribution(),
        "digests": {
            "query_digest": digests.query_digest,
            "generation_digest": digests.generation_digest,
        },
        "queries": query_results,
    }
