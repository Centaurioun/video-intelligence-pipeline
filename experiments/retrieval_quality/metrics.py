"""Pure offline retrieval metrics; deliberately separate from Gate-0 results."""

import math


def evaluate(queries, rankings, judgments, *, query_digest, generation_digest):
    """Score query-specific rankings against explicit judged pools.

    Rows are mappings. Query rows have ``query_id`` and ``has_positive``;
    ranking rows additionally have ``rank``, ``candidate_id``, ``query_digest``
    and ``generation_digest``. Judgment rows have ``grade`` (0..3) and
    ``judged``. Unjudged queries and no-positive queries stay explicit in output.
    """
    query_rows_seq = tuple(queries)
    query_rows = {row["query_id"]: row for row in query_rows_seq}
    if len(query_rows) != len(query_rows_seq):
        raise ValueError("duplicate query_id")
    ranking_rows = tuple(rankings)
    judgment_rows = tuple(judgments)
    for row in ranking_rows:
        if row.get("query_digest") != query_digest or row.get("generation_digest") != generation_digest:
            raise ValueError("query/generation digest mismatch")
        if not isinstance(row.get("rank"), int) or row["rank"] < 1:
            raise ValueError("rank must be a positive integer")
    for row in judgment_rows:
        if row.get("query_digest") != query_digest or row.get("generation_digest") != generation_digest:
            raise ValueError("query/generation digest mismatch")
        if not isinstance(row.get("grade"), int) or isinstance(row["grade"], bool) or row["grade"] not in range(4):
            raise ValueError("judgment grade must be an integer from 0 through 3")
    if any(row["query_id"] not in query_rows for row in ranking_rows + judgment_rows):
        raise ValueError("unknown query_id")
    by_query_rank = {}
    for row in ranking_rows:
        query_rankings = by_query_rank.setdefault(row["query_id"], [])
        if any(existing["candidate_id"] == row["candidate_id"] for existing in query_rankings):
            raise ValueError("duplicate ranked candidate")
        query_rankings.append(row)
    by_query_judgment = {}
    for row in judgment_rows:
        query_judgments = by_query_judgment.setdefault(row["query_id"], {})
        if row["candidate_id"] in query_judgments:
            raise ValueError("duplicate judgment")
        query_judgments[row["candidate_id"]] = row
    result = {}
    for qid in sorted(query_rows):
        ranked = sorted(by_query_rank.get(qid, ()), key=lambda r: (r["rank"], str(r["candidate_id"])))
        pool = by_query_judgment.get(qid, {})
        if any(row["candidate_id"] not in pool or not pool[row["candidate_id"]]["judged"] for row in ranked):
            raise ValueError("ranked candidate is not judged")
        judged = [r for r in pool.values() if r["judged"]]
        if not judged:
            result[qid] = {"population": "unjudged", "metrics": None}
            continue
        relevant = {r["candidate_id"] for r in judged if r["grade"] > 0}
        complete = query_rows[qid].get("judged_pool_complete") is True and all(row["judged"] for row in pool.values())
        if not relevant:
            if query_rows[qid].get("has_positive") is False and complete:
                result[qid] = {"population": "no_positive", "metrics": None, "judged_pool_complete": True}
                continue
            result[qid] = {
                "population": "not_found_in_ranked_pool",
                "metrics": {"P@1": 0.0, "P@5": 0.0, "P@10": 0.0,
                            "first_relevant_rank": None, "RR": 0.0,
                            "nDCG@10": 0.0, "recall": None},
                "judged_pool_complete": complete,
            }
            continue
        grades = {r["candidate_id"]: r["grade"] for r in judged}
        relevant_ranks = [i for i, r in enumerate(ranked, 1) if r["candidate_id"] in relevant]
        metrics = {}
        for k in (1, 5, 10):
            metrics[f"P@{k}"] = sum(r["candidate_id"] in relevant for r in ranked[:k]) / k
        first = min(relevant_ranks, default=None)
        metrics["first_relevant_rank"] = first
        metrics["RR"] = 0.0 if first is None else 1 / first
        dcg = sum((2 ** grades.get(r["candidate_id"], 0) - 1) / math.log2(i + 1)
                  for i, r in enumerate(ranked[:10], 1))
        ideal = sorted((r["grade"] for r in judged), reverse=True)[:10]
        idcg = sum((2 ** grade - 1) / math.log2(i + 1) for i, grade in enumerate(ideal, 1))
        metrics["nDCG@10"] = dcg / idcg
        metrics["recall"] = (sum(candidate in {r["candidate_id"] for r in ranked} for candidate in relevant) / len(relevant)
                              if complete else None)
        result[qid] = {"population": "positive", "metrics": metrics, "judged_pool_complete": complete}
    return result
