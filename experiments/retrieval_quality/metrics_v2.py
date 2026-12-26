"""Versioned offline retrieval metrics (v2); keeps legacy metrics.py frozen.

Corrects boolean/duplicate rank validation, explicit-rank scoring, and
zero-denominator nDCG@10 semantics (returning None instead of 0.0) without
mutating historical metrics.py or Gate-0 artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class EvaluationDigests:
    """Expected query and generation digests pinned for a v2 evaluation run."""

    query_digest: str
    generation_digest: str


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


def _precision_at_k(ranked, relevant, cutoff):
    hits = 0
    for row in ranked:
        if row["rank"] <= cutoff and row["candidate_id"] in relevant:
            hits += 1
    return hits / cutoff


def _compute_recall(ranked, relevant, complete):
    if not complete:
        return None
    ranked_ids = {row["candidate_id"] for row in ranked}
    return len(relevant & ranked_ids) / len(relevant)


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
    return {"population": "positive", "metrics": metrics, "judged_pool_complete": complete}


def _score_empty_relevant(query_row, complete):
    if query_row.get("has_positive") is False and complete:
        return {"population": "no_positive", "metrics": None, "judged_pool_complete": True}
    return {
        "population": "not_found_in_ranked_pool",
        "metrics": {
            "P@1": 0.0,
            "P@5": 0.0,
            "P@10": 0.0,
            "first_relevant_rank": None,
            "RR": 0.0,
            "nDCG@10": None,
            "recall": None,
        },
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
    return all(row["judged"] for row in pool.values())


def _score_query(query_row, ranked, pool):
    _require_ranked_judged(ranked, pool)
    judged = [row for row in pool.values() if row["judged"]]
    if not judged:
        return {"population": "unjudged", "metrics": None}
    relevant = {row["candidate_id"] for row in judged if row["grade"] > 0}
    complete = _is_pool_complete(query_row, pool)
    if not relevant:
        return _score_empty_relevant(query_row, complete)
    return _score_positive_query(ranked, judged, relevant, complete)


def evaluate_v2(queries, rankings, judgments, *, digests: EvaluationDigests):
    """Score query-specific rankings against explicit judged pools using v2 rules.

    Rejects boolean, non-positive, and duplicate ranks per query; scores P@K,
    first_relevant_rank, RR, and DCG@10 from explicit ``rank`` values; and emits
    ``None`` for ``nDCG@10`` whenever ``relevant`` is empty or ``idcg == 0``.
    """
    if not isinstance(digests, EvaluationDigests):
        raise TypeError("digests must be an EvaluationDigests instance")
    query_rows = _index_queries(queries)
    by_query_rank = _group_rankings(tuple(rankings), query_rows, digests)
    by_query_judgment = _group_judgments(tuple(judgments), query_rows, digests)
    result = {}
    for qid in sorted(query_rows):
        ranked = sorted(by_query_rank.get(qid, ()), key=lambda row: row["rank"])
        pool = by_query_judgment.get(qid, {})
        result[qid] = _score_query(query_rows[qid], ranked, pool)
    return result
