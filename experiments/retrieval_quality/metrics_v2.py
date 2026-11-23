"""Versioned strict/broad evaluator; historical ``metrics.py`` is preserved.

Grades are ordinal: 0=irrelevant, 1=broad-only, 2=strict, 3=strong strict.
Strict relevance is grade >= 2; broad relevance is grade >= 1. Graded DCG gain
is 2**grade - 1 (0, 1, 3, 7); gains outside an axis are zeroed. Recall and
ideal DCG denominators are available only for a complete judged eligible pool.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import math

_EVALUATOR_VERSION = "metrics_v2"
_GAIN = {0: 0, 1: 1, 2: 3, 3: 7}
_AXES = {"strict": lambda grade: grade >= 2, "broad": lambda grade: grade >= 1}
_CUTOFFS = (1, 5, 10)


@dataclass(frozen=True)
class EvaluationIdentity:
    query_digest: str
    generation_digest: str

    def validate(self):
        _validate_digest(self.query_digest, "query_digest")
        _validate_digest(self.generation_digest, "generation_digest")


def _validate_digest(value, name):
    valid = isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)
    if not valid:
        raise ValueError(f"{name} must be a SHA-256 digest")


def _query_map(queries):
    query_map = {}
    for row in queries:
        query_id = row.get("query_id")
        if not isinstance(query_id, str) or not query_id:
            raise ValueError("query_id must be non-empty")
        if query_id in query_map:
            raise ValueError("duplicate query_id")
        if row.get("execution_status") not in {"completed", "missing"}:
            raise ValueError("execution_status must be completed or missing")
        if not isinstance(row.get("judged_pool_complete"), bool):
            raise ValueError("judged_pool_complete must be boolean")
        if not isinstance(row.get("has_positive"), bool):
            raise ValueError("has_positive must be boolean")
        query_map[query_id] = row
    return query_map


def _validate_row_identity(row, query_map, identity, *, kind):
    query_id, candidate_id = row.get("query_id"), row.get("candidate_id")
    if query_id not in query_map:
        raise ValueError(f"{kind} references unknown query_id")
    if not isinstance(candidate_id, str) or not candidate_id:
        raise ValueError("candidate_id must be non-empty")
    if row.get("query_digest") != identity.query_digest or row.get("generation_digest") != identity.generation_digest:
        raise ValueError(f"{kind} digest mismatch")
    return query_id, candidate_id


def _ranked_rows(rankings, query_map, identity):
    by_query, seen = defaultdict(list), set()
    for row in rankings:
        query_id, candidate_id = _validate_row_identity(row, query_map, identity, kind="ranking")
        if (query_id, candidate_id) in seen:
            raise ValueError("duplicate ranked candidate")
        seen.add((query_id, candidate_id))
        rank, score = row.get("rank"), row.get("score")
        valid_rank = isinstance(rank, int) and not isinstance(rank, bool) and rank > 0
        valid_score = isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score)
        if not valid_rank:
            raise ValueError("rank must be a positive integer")
        if not valid_score:
            raise ValueError("ranking score must be finite")
        by_query[query_id].append(row)
    return by_query


def _judgment_rows(judgments, query_map, identity):
    by_query = defaultdict(dict)
    for row in judgments:
        query_id, candidate_id = _validate_row_identity(row, query_map, identity, kind="judgment")
        if candidate_id in by_query[query_id]:
            raise ValueError("duplicate judgment candidate")
        grade = row.get("grade")
        if not isinstance(grade, int) or isinstance(grade, bool) or grade not in _GAIN:
            raise ValueError("judgment grade must be integer 0 through 3")
        if not isinstance(row.get("judged"), bool):
            raise ValueError("judged must be boolean")
        by_query[query_id][candidate_id] = row
    return by_query


def _validate_rows(queries, rankings, judgments, identity):
    query_map = _query_map(queries)
    return query_map, _ranked_rows(rankings, query_map, identity), _judgment_rows(judgments, query_map, identity)


def _sort_ranked(rows):
    rows.sort(key=lambda row: (-float(row["score"]), str(row["candidate_id"])))
    expected = list(range(1, len(rows) + 1))
    if [row["rank"] for row in rows] != expected:
        raise ValueError("rank sequence must be contiguous and agree with score tie order")


def _denominators(returned_count, relevant_count=None, idcg=None):
    values = {f"P@{k}": min(k, returned_count) for k in _CUTOFFS}
    return {**values, "R@10": relevant_count, "nDCG@10": idcg}


def _gain(grade, predicate):
    return _GAIN[grade] if predicate(grade) else 0


def _discounted_gain(gains):
    return sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains[:10], 1))


def _axis_pool(pool, predicate):
    return [row for row in pool.values() if row["judged"] and predicate(row["grade"])]


def _axis_precision(rows, pool, predicate, denominators):
    values = {}
    for cutoff in _CUTOFFS:
        denominator = denominators[f"P@{cutoff}"]
        numerator = sum(predicate(pool[row["candidate_id"]]["grade"]) for row in rows[:cutoff])
        values[f"P@{cutoff}"] = numerator / denominator if denominator else None
    return values


def _first_relevant(rows, pool, predicate):
    return next((rank for rank, row in enumerate(rows, 1)
                 if predicate(pool[row["candidate_id"]]["grade"])), None)


def _axis_values(rows, pool, *, axis, complete):
    predicate = _AXES[axis]
    relevant = _axis_pool(pool, predicate)
    gains = sorted((_gain(row["grade"], predicate) for row in relevant), reverse=True)
    idcg = _discounted_gain(gains) if complete else None
    if complete and not relevant:
        idcg = 0.0
    denominator = _denominators(len(rows), len(relevant) if complete else None, idcg)
    first = _first_relevant(rows, pool, predicate)
    values = {**_axis_precision(rows, pool, predicate, denominator),
              "first_relevant_rank": first, "RR": 0.0 if first is None else 1.0 / first}
    if not complete or not relevant:
        values.update({"nDCG@10": None, "R@10": None})
    else:
        retrieved = [_gain(pool[row["candidate_id"]]["grade"], predicate) for row in rows[:10]]
        dcg = _discounted_gain(retrieved)
        values.update({"nDCG@10": dcg / idcg if idcg else 0.0,
                       "R@10": sum(predicate(pool[row["candidate_id"]]["grade"]) for row in rows[:10]) / len(relevant)})
    return values, denominator


def _empty_axis(pool, axis, returned_count, complete):
    predicate = _AXES[axis]
    relevant = _axis_pool(pool, predicate)
    gains = sorted((_gain(row["grade"], predicate) for row in relevant), reverse=True)
    idcg = _discounted_gain(gains) if complete and gains else (0.0 if complete else None)
    count = len(relevant) if complete else None
    metrics = {**{f"P@{k}": None for k in _CUTOFFS}, "first_relevant_rank": None,
               "RR": 0.0, "nDCG@10": None, "R@10": None}
    return metrics, _denominators(returned_count, count, idcg)


def _empty_axes(returned_count=0, *, complete=False, pool=None):
    pool = pool or {}
    axes = [_empty_axis(pool, axis, returned_count, complete) for axis in _AXES]
    return ({axis: axes[index][0] for index, axis in enumerate(_AXES)},
            {axis: axes[index][1] for index, axis in enumerate(_AXES)})


def _axis_status(pool, *, complete):
    if not complete:
        return {axis: "NOT_COMPUTABLE_INCOMPLETE_POOL" for axis in _AXES}
    return {axis: ("MEASURED" if _axis_pool(pool, predicate) else "NOT_DEFINED_NO_POSITIVES")
            for axis, predicate in _AXES.items()}


def _validate_query_pool(query, rows, pool):
    for row in rows:
        judgment = pool.get(row["candidate_id"])
        if judgment is None or not judgment["judged"]:
            raise ValueError("ranked candidate is unjudged")
    complete = query["judged_pool_complete"] and all(row["judged"] for row in pool.values())
    broad_positive = bool(_axis_pool(pool, _AXES["broad"]))
    if broad_positive and not query["has_positive"]:
        raise ValueError("has_positive contradicts observed positive judgment")
    if complete and query["has_positive"] != broad_positive:
        raise ValueError("has_positive contradicts complete judged pool")
    if not pool and rows:
        raise ValueError("completed results require explicit candidate judgments")
    return complete


def _empty_result(query, pool, complete):
    metrics, denominators = _empty_axes(complete=complete, pool=pool)
    for axis in _AXES:
        if complete and denominators[axis]["R@10"]:
            metrics[axis]["R@10"] = metrics[axis]["nDCG@10"] = 0.0
    broad_status = _axis_status(pool, complete=complete)["broad"]
    return {"population": "zero_results", "metrics": metrics, "denominators": denominators,
            "judged_pool_complete": complete, "axis_status": _axis_status(pool, complete=complete),
            "recall_status": broad_status}


def _no_positive_result(rows, pool, complete):
    metrics, denominators = {}, {}
    for axis in _AXES:
        metrics[axis], denominators[axis] = _axis_values(rows, pool, axis=axis, complete=complete)
        metrics[axis]["nDCG@10"] = metrics[axis]["R@10"] = None
    return {"population": "no_positive" if complete else "pool_incomplete", "metrics": metrics,
            "denominators": denominators, "judged_pool_complete": complete,
            "axis_status": _axis_status(pool, complete=complete),
            "recall_status": "NOT_DEFINED_NO_POSITIVES" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL"}


def _positive_result(rows, pool, complete):
    metrics, denominators = {}, {}
    for axis in _AXES:
        metrics[axis], denominators[axis] = _axis_values(rows, pool, axis=axis, complete=complete)
    return {"population": "positive" if complete else "pool_incomplete", "metrics": metrics,
            "denominators": denominators, "judged_pool_complete": complete,
            "axis_status": _axis_status(pool, complete=complete),
            "recall_status": "MEASURED" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL"}


def _score_query(query, rows, pool):
    if query["execution_status"] == "missing":
        metrics, denominators = _empty_axes()
        unavailable = {axis: "NOT_COMPUTABLE_MISSING_EXECUTION" for axis in _AXES}
        return {"population": "execution_missing", "metrics": None, "denominators": denominators,
                "judged_pool_complete": False, "axis_status": unavailable,
                "recall_status": "NOT_COMPUTABLE_MISSING_EXECUTION"}
    _sort_ranked(rows)
    complete = _validate_query_pool(query, rows, pool)
    if not rows:
        return _empty_result(query, pool, complete)
    if not query["has_positive"]:
        return _no_positive_result(rows, pool, complete)
    return _positive_result(rows, pool, complete)


def evaluate_v2(queries, rankings, judgments, identity: EvaluationIdentity):
    """Evaluate strict/broad relevance for a frozen query/generation pair.

    Provide immutable query and generation digests through ``EvaluationIdentity``.
    Grade thresholds are strict >=2 and broad >=1; gain mapping is
    ``2**grade - 1`` = {0: 0, 1: 1, 2: 3, 3: 7}. ``has_positive`` means a
    broad-positive item exists in the full eligible candidate pool.
    """
    if not isinstance(identity, EvaluationIdentity):
        raise TypeError("identity must be EvaluationIdentity")
    identity.validate()
    qmap, ranked, judged = _validate_rows(tuple(queries), tuple(rankings), tuple(judgments), identity)
    results = {}
    for query_id in sorted(qmap):
        record = _score_query(qmap[query_id], ranked[query_id], judged[query_id])
        record.update({"evaluator_version": _EVALUATOR_VERSION, "query_digest": identity.query_digest,
                       "generation_digest": identity.generation_digest,
                       "grade_thresholds": {"strict_min_grade": 2, "broad_min_grade": 1},
                       "gain_mapping": {str(grade): gain for grade, gain in _GAIN.items()}})
        results[query_id] = record
    return results
