"""Versioned strict/broad evaluator; historical ``metrics.py`` is preserved.

Grades are ordinal: 0=irrelevant, 1=broad-only, 2=strict, 3=strong strict.
Strict relevance is grade >= 2; broad relevance is grade >= 1. Graded DCG gain
is 2**grade - 1 (0, 1, 3, 7); gains outside an axis are zeroed. Recall and
ideal DCG denominators are available only for a complete judged eligible pool.
"""
from __future__ import annotations

import math
from collections import defaultdict

_EVALUATOR_VERSION = "metrics_v2"
_GAIN = {0: 0, 1: 1, 2: 3, 3: 7}
_AXES = {"strict": lambda grade: grade >= 2, "broad": lambda grade: grade >= 1}
_CUTOFFS = (1, 5, 10)


def _validate_digest(value, name):
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{name} must be a SHA-256 digest")


def _validate_rows(queries, rankings, judgments, query_digest, generation_digest):
    qmap = {}
    for row in queries:
        qid = row.get("query_id")
        if not isinstance(qid, str) or not qid:
            raise ValueError("query_id must be non-empty")
        if qid in qmap:
            raise ValueError("duplicate query_id")
        if row.get("execution_status") not in {"completed", "missing"}:
            raise ValueError("execution_status must be completed or missing")
        if not isinstance(row.get("judged_pool_complete"), bool):
            raise ValueError("judged_pool_complete must be boolean")
        if not isinstance(row.get("has_positive"), bool):
            raise ValueError("has_positive must be boolean")
        qmap[qid] = row

    ranked, seen_ranked = defaultdict(list), set()
    for row in rankings:
        qid, cid = row.get("query_id"), row.get("candidate_id")
        if qid not in qmap:
            raise ValueError("ranking references unknown query_id")
        if not isinstance(cid, str) or not cid:
            raise ValueError("candidate_id must be non-empty")
        if row.get("query_digest") != query_digest or row.get("generation_digest") != generation_digest:
            raise ValueError("ranking digest mismatch")
        if (qid, cid) in seen_ranked:
            raise ValueError("duplicate ranked candidate")
        seen_ranked.add((qid, cid))
        rank, score = row.get("rank"), row.get("score")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            raise ValueError("rank must be a positive integer")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
            raise ValueError("ranking score must be finite")
        ranked[qid].append(row)

    judged = defaultdict(dict)
    for row in judgments:
        qid, cid = row.get("query_id"), row.get("candidate_id")
        if qid not in qmap:
            raise ValueError("judgment references unknown query_id")
        if not isinstance(cid, str) or not cid:
            raise ValueError("candidate_id must be non-empty")
        if row.get("query_digest") != query_digest or row.get("generation_digest") != generation_digest:
            raise ValueError("judgment digest mismatch")
        if cid in judged[qid]:
            raise ValueError("duplicate judgment candidate")
        grade = row.get("grade")
        if not isinstance(grade, int) or isinstance(grade, bool) or grade not in _GAIN:
            raise ValueError("judgment grade must be integer 0 through 3")
        if not isinstance(row.get("judged"), bool):
            raise ValueError("judged must be boolean")
        judged[qid][cid] = row

    return qmap, ranked, judged


def _sort_ranked(rows):
    rows.sort(key=lambda row: (-float(row["score"]), str(row["candidate_id"])))
    if [row["rank"] for row in rows] != list(range(1, len(rows) + 1)):
        raise ValueError("rank sequence must be contiguous and agree with score tie order")


def _denominators(returned_count, relevant_count=None, idcg=None):
    return {**{f"P@{k}": min(k, returned_count) for k in _CUTOFFS},
            "R@10": relevant_count, "nDCG@10": idcg}


def _axis_values(rows, pool, *, axis, complete):
    is_relevant = _AXES[axis]
    pool_relevant = [row for row in pool.values() if row["judged"] and is_relevant(row["grade"])]
    relevant_count = len(pool_relevant) if complete else None
    gains = [_GAIN[row["grade"]] if is_relevant(row["grade"]) else 0 for row in pool_relevant]
    ideal = sorted(gains, reverse=True)[:10]
    idcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(ideal, 1)) if complete and gains else (0.0 if complete else None)
    denominators = _denominators(len(rows), relevant_count, idcg)
    positives_exist = bool(pool_relevant)

    precision = {}
    for k in _CUTOFFS:
        denom = denominators[f"P@{k}"]
        precision[f"P@{k}"] = (sum(is_relevant(pool[row["candidate_id"]]["grade"]) for row in rows[:k]) / denom
                                if denom else None)
    first = next((index for index, row in enumerate(rows, 1)
                  if is_relevant(pool[row["candidate_id"]]["grade"])), None)
    values = {**precision, "first_relevant_rank": first,
              "RR": 0.0 if first is None else 1.0 / first}
    if not complete:
        values.update({"nDCG@10": None, "R@10": None})
    elif not positives_exist:
        values.update({"nDCG@10": None, "R@10": None})
    else:
        dcg = sum((_GAIN[pool[row["candidate_id"]]["grade"]] if is_relevant(pool[row["candidate_id"]]["grade"]) else 0)
                   / math.log2(index + 1) for index, row in enumerate(rows[:10], 1))
        values.update({"nDCG@10": dcg / idcg if idcg else 0.0,
                       "R@10": sum(is_relevant(pool[row["candidate_id"]]["grade"]) for row in rows[:10]) / relevant_count})
    return values, denominators, positives_exist


def _empty_axes(returned_count=0, *, complete=False, pool=None):
    pool = pool or {}
    metrics, denominators = {}, {}
    for axis, is_relevant in _AXES.items():
        count = sum(row["judged"] and is_relevant(row["grade"]) for row in pool.values()) if complete else None
        idcg = None
        if complete:
            gains = sorted((_GAIN[row["grade"]] for row in pool.values()
                            if row["judged"] and is_relevant(row["grade"])), reverse=True)[:10]
            idcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, 1)) if gains else 0.0
        metrics[axis] = {**{f"P@{k}": None for k in _CUTOFFS}, "first_relevant_rank": None,
                         "RR": 0.0, "nDCG@10": None, "R@10": None}
        denominators[axis] = _denominators(returned_count, count, idcg)
    return metrics, denominators


def _axis_status(pool, *, complete):
    if not complete:
        return {axis: "NOT_COMPUTABLE_INCOMPLETE_POOL" for axis in _AXES}
    return {axis: ("MEASURED" if any(row["judged"] and is_relevant(row["grade"]) for row in pool.values())
                   else "NOT_DEFINED_NO_POSITIVES")
            for axis, is_relevant in _AXES.items()}


def _score_query(query, rows, pool):
    if query["execution_status"] == "missing":
        metrics, denominators = _empty_axes()
        return {"population": "execution_missing", "metrics": None, "denominators": denominators,
                "judged_pool_complete": False,
                "axis_status": {axis: "NOT_COMPUTABLE_MISSING_EXECUTION" for axis in _AXES},
                "recall_status": "NOT_COMPUTABLE_MISSING_EXECUTION"}

    _sort_ranked(rows)
    for row in rows:
        judgment = pool.get(row["candidate_id"])
        if judgment is None or not judgment["judged"]:
            raise ValueError("ranked candidate is unjudged")
    complete = query["judged_pool_complete"] and all(row["judged"] for row in pool.values())
    broad_positive = any(row["judged"] and row["grade"] >= 1 for row in pool.values())
    if broad_positive and not query["has_positive"]:
        raise ValueError("has_positive contradicts observed positive judgment")
    if complete and query["has_positive"] != broad_positive:
        raise ValueError("has_positive contradicts complete judged pool")

    if not pool and rows:
        raise ValueError("completed results require explicit candidate judgments")
    if not rows:
        metrics, denominators = _empty_axes(complete=complete, pool=pool)
        status = "NOT_COMPUTABLE_INCOMPLETE_POOL" if not complete else ("MEASURED" if query["has_positive"] else "NOT_DEFINED_NO_POSITIVES")
        for axis in _AXES:
            if complete and denominators[axis]["R@10"]:
                metrics[axis]["R@10"] = 0.0
                metrics[axis]["nDCG@10"] = 0.0
        return {"population": "zero_results", "metrics": metrics, "denominators": denominators,
                "judged_pool_complete": complete, "axis_status": _axis_status(pool, complete=complete),
                "recall_status": status}

    if not query["has_positive"]:
        metrics, denominators = {}, {}
        for axis in _AXES:
            values, denom, _ = _axis_values(rows, pool, axis=axis, complete=complete)
            if not complete:
                values["nDCG@10"] = values["R@10"] = None
            else:
                values["nDCG@10"] = values["R@10"] = None
            metrics[axis], denominators[axis] = values, denom
        return {"population": "no_positive" if complete else "pool_incomplete", "metrics": metrics,
                "denominators": denominators, "judged_pool_complete": complete,
                "axis_status": _axis_status(pool, complete=complete),
                "recall_status": "NOT_DEFINED_NO_POSITIVES" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL"}

    metrics, denominators = {}, {}
    for axis in _AXES:
        metrics[axis], denominators[axis], _ = _axis_values(rows, pool, axis=axis, complete=complete)
    return {"population": "positive" if complete else "pool_incomplete", "metrics": metrics,
            "denominators": denominators, "judged_pool_complete": complete,
            "axis_status": _axis_status(pool, complete=complete),
            "recall_status": "MEASURED" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL"}


def evaluate_v2(queries, rankings, judgments, *, query_digest, generation_digest):
    """Evaluate strict/broad relevance for a frozen query/generation pair.

    Grade thresholds are strict >=2 and broad >=1. Gain mapping is explicit as
    ``2**grade - 1`` = {0: 0, 1: 1, 2: 3, 3: 7}. Query ``has_positive`` means
    at least one broad-positive item in the full eligible pool.
    """
    _validate_digest(query_digest, "query_digest")
    _validate_digest(generation_digest, "generation_digest")
    qmap, ranked, judged = _validate_rows(tuple(queries), tuple(rankings), tuple(judgments), query_digest, generation_digest)
    result = {}
    for qid in sorted(qmap):
        record = _score_query(qmap[qid], ranked[qid], judged[qid])
        record.update({"evaluator_version": _EVALUATOR_VERSION, "query_digest": query_digest,
                       "generation_digest": generation_digest,
                       "grade_thresholds": {"strict_min_grade": 2, "broad_min_grade": 1},
                       "gain_mapping": {str(grade): gain for grade, gain in _GAIN.items()}})
        result[qid] = record
    return result
