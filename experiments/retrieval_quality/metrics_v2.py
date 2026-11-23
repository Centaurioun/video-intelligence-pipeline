"""Versioned RQ/01 metric evaluator; historical metrics.py is preserved."""

import math
from collections import defaultdict


def _denominators(returned_count, *, relevant_count=None, idcg=None):
    values = {f"P@{k}": min(k, returned_count) for k in (1, 5, 10)}
    values["R@10"] = relevant_count
    values["nDCG@10"] = idcg
    return values


def evaluate_v2(queries, rankings, judgments, *, query_digest, generation_digest):
    """Score one frozen query/generation pair using protocol-v2 semantics.

    Query rows require ``execution_status`` (``completed`` or ``missing``),
    ``judged_pool_complete`` and boolean ``has_positive``. Ranking rows require
    query/candidate IDs, unique contiguous positive ranks, and finite unrounded
    scores. Judgment rows require a grade in 0..3 and a boolean ``judged``.
    Returned records disclose P@k denominators and Recall@10 availability.
    """
    for name, value in (("query_digest", query_digest), ("generation_digest", generation_digest)):
        if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
            raise ValueError(f"{name} must be a SHA-256 digest")
    queries = tuple(queries)
    rankings = tuple(rankings)
    judgments = tuple(judgments)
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

    ranked = defaultdict(list)
    seen_ranked = set()
    for row in rankings:
        qid, cid = row.get("query_id"), row.get("candidate_id")
        if qid not in qmap:
            raise ValueError("ranking references unknown query_id")
        if not isinstance(cid, str) or not cid:
            raise ValueError("candidate_id must be non-empty")
        if row.get("query_digest") != query_digest or row.get("generation_digest") != generation_digest:
            raise ValueError("ranking digest mismatch")
        key = (qid, cid)
        if key in seen_ranked:
            raise ValueError("duplicate ranked candidate")
        seen_ranked.add(key)
        rank = row.get("rank")
        if not isinstance(rank, int) or isinstance(rank, bool) or rank < 1:
            raise ValueError("rank must be a positive integer")
        score = row.get("score")
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError("ranking score is required")
        if not math.isfinite(score):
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
        if not isinstance(grade, int) or isinstance(grade, bool) or grade not in range(4):
            raise ValueError("judgment grade must be integer 0 through 3")
        if not isinstance(row.get("judged"), bool):
            raise ValueError("judged must be boolean")
        judged[qid][cid] = row

    result = {}
    for qid in sorted(qmap):
        query = qmap[qid]
        if query["execution_status"] == "missing":
            result[qid] = {"population": "execution_missing", "metrics": None,
                           "denominators": _denominators(0),
                           "judged_pool_complete": False,
                           "recall_status": "NOT_COMPUTABLE_MISSING_EXECUTION"}
            continue
        rows = ranked[qid]
        rows.sort(key=lambda r: (-float(r["score"]), str(r["candidate_id"])))
        if [r["rank"] for r in rows] != list(range(1, len(rows) + 1)):
            raise ValueError("rank sequence must be contiguous and agree with score tie order")
        pool = judged[qid]
        for row in rows:
            judgment = pool.get(row["candidate_id"])
            if judgment is None or not judgment["judged"]:
                raise ValueError("ranked candidate is unjudged")
        complete = query["judged_pool_complete"] and all(r["judged"] for r in pool.values())
        has_judged_positive = any(r["grade"] > 0 for r in pool.values() if r["judged"])
        if has_judged_positive and not query["has_positive"]:
            raise ValueError("has_positive contradicts observed positive judgment")
        if complete and query["has_positive"] != has_judged_positive:
            raise ValueError("has_positive contradicts complete judged pool")
        if not query["has_positive"] and (complete or rows):
            if complete:
                denom = _denominators(len(rows), relevant_count=0, idcg=0.0)
                vals = {f"P@{k}": (0.0 if denom[f"P@{k}"] else None) for k in (1, 5, 10)}
                vals.update({"first_relevant_rank": None, "RR": 0.0, "nDCG@10": None, "R@10": None})
                result[qid] = {"population": "no_positive", "metrics": vals, "denominators": denom,
                               "judged_pool_complete": True, "recall_status": "NOT_DEFINED_NO_POSITIVES"}
            else:
                result[qid] = {"population": "pool_incomplete", "metrics": {"P@1": 0.0 if rows else None, "P@5": 0.0 if rows else None, "P@10": 0.0 if rows else None,
                               "first_relevant_rank": None, "RR": 0.0, "nDCG@10": None, "R@10": None},
                               "denominators": _denominators(len(rows)),
                               "judged_pool_complete": False, "recall_status": "NOT_COMPUTABLE_INCOMPLETE_POOL"}
            continue
        if rows and query["has_positive"] and not has_judged_positive and not complete:
            denom = _denominators(len(rows))
            result[qid] = {"population": "pool_incomplete", "metrics": {
                **{f"P@{k}": sum(r["candidate_id"] in pool and pool[r["candidate_id"]]["grade"] > 0 for r in rows[:k]) / denom[f"P@{k}"] for k in (1, 5, 10)},
                "first_relevant_rank": None, "RR": 0.0, "nDCG@10": None, "R@10": None},
                "denominators": denom, "judged_pool_complete": False,
                "recall_status": "NOT_COMPUTABLE_INCOMPLETE_POOL"}
            continue
        if not rows:
            relevant_count = sum(1 for r in pool.values() if r["judged"] and r["grade"] > 0)
            zero_idcg = sum(1.0 / math.log2(i + 1) for i in range(1, min(10, relevant_count) + 1)) if complete else None
            result[qid] = {"population": "zero_results", "metrics": {"P@1": None, "P@5": None, "P@10": None,
                           "first_relevant_rank": None, "RR": 0.0,
                           "nDCG@10": 0.0 if complete and relevant_count else (None if not complete or not relevant_count else 0.0),
                           "R@10": 0.0 if complete and relevant_count else None},
                           "denominators": _denominators(0, relevant_count=relevant_count if complete else None, idcg=zero_idcg),
                           "judged_pool_complete": complete,
                           "recall_status": "MEASURED" if complete and relevant_count else ("NOT_DEFINED_NO_POSITIVES" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL")}
            continue
        if not pool:
            raise ValueError("completed results require explicit candidate judgments")
        relevant = {cid for cid, r in pool.items() if r["judged"] and r["grade"] > 0}
        metrics = {}
        denominators = _denominators(len(rows), relevant_count=len(relevant) if complete else None)
        for k in (1, 5, 10):
            denom = denominators[f"P@{k}"]
            metrics[f"P@{k}"] = sum(r["candidate_id"] in relevant for r in rows[:k]) / denom
        first = next((i for i, r in enumerate(rows, 1) if r["candidate_id"] in relevant), None)
        metrics["first_relevant_rank"] = first
        metrics["RR"] = 0.0 if first is None else 1.0 / first
        if complete:
            dcg = sum((1.0 if r["candidate_id"] in relevant else 0.0) / math.log2(i + 1)
                      for i, r in enumerate(rows[:10], 1))
            ideal_count = min(10, len(relevant))
            idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_count + 1))
            denominators["nDCG@10"] = idcg
            metrics["nDCG@10"] = dcg / idcg if idcg else 0.0
            metrics["R@10"] = sum(r["candidate_id"] in relevant for r in rows[:10]) / len(relevant)
        else:
            metrics["nDCG@10"] = None
            metrics["R@10"] = None
        result[qid] = {"population": "positive", "metrics": metrics,
                       "denominators": denominators, "judged_pool_complete": complete,
                       "recall_status": "MEASURED" if complete else "NOT_COMPUTABLE_INCOMPLETE_POOL"}
    for record in result.values():
        record["evaluator_version"] = "metrics_v2"
        record["query_digest"] = query_digest
        record["generation_digest"] = generation_digest
    return result
