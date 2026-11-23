import pytest

from experiments.retrieval_quality.metrics_v2 import evaluate_v2

Q = "1" * 64
G = "2" * 64


def score(queries, rankings=(), judgments=()):
    ranking_rows = [{"query_digest": Q, "generation_digest": G, **row} for row in rankings]
    judgment_rows = [{"query_digest": Q, "generation_digest": G, **row} for row in judgments]
    return evaluate_v2(queries, ranking_rows, judgment_rows, query_digest=Q, generation_digest=G)


def test_underfilled_top_k_uses_returned_denominator():
    rankings = [
        {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.9},
        {"query_id": "q1", "candidate_id": "b", "rank": 2, "score": 0.8},
    ]
    judgments = [{"query_id": "q1", "candidate_id": c, "grade": 1, "judged": True} for c in ("a", "b")]
    result = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert result["metrics"]["P@5"] == 1.0
    assert result["metrics"]["P@10"] == 1.0
    assert result["denominators"]["P@5"] == result["denominators"]["P@10"] == 2
    assert result["denominators"]["R@10"] == 2
    assert result["denominators"]["nDCG@10"] > 0
    assert sum(row["candidate_id"] in {"a", "b"} for row in rankings) / 5 == pytest.approx(0.4)
    assert sum(row["candidate_id"] in {"a", "b"} for row in rankings) / 10 == pytest.approx(0.2)


def test_exact_k_denominator_and_successful_empty_are_explicit():
    rankings = [{"query_id": "q1", "candidate_id": f"c{i}", "rank": i + 1, "score": 1-i/10} for i in range(5)]
    judgments = [{"query_id": "q1", "candidate_id": f"c{i}", "grade": int(i == 0), "judged": True} for i in range(5)]
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert out["denominators"]["P@5"] == 5
    empty = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], [], [{"query_id": "q1", "candidate_id": "relevant", "grade": 1, "judged": True}])["q1"]
    assert empty["population"] == "zero_results"
    assert empty["metrics"]["P@5"] is None
    assert empty["metrics"]["R@10"] == 0.0
    assert empty["metrics"]["nDCG@10"] == 0.0
    assert empty["denominators"]["R@10"] == 1
    assert empty["denominators"]["nDCG@10"] > 0


def test_missing_execution_and_no_positive_complete_or_incomplete_are_distinct():
    missing = score([{"query_id": "q1", "execution_status": "missing", "judged_pool_complete": False, "has_positive": False}])["q1"]
    assert missing["population"] == "execution_missing"
    no_positive_complete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False}], [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .2}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert no_positive_complete["population"] == "no_positive"
    assert no_positive_complete["metrics"]["R@10"] is None
    no_positive_incomplete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": False}], [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .2}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert no_positive_incomplete["population"] == "pool_incomplete"
    assert no_positive_incomplete["metrics"]["nDCG@10"] is None


def test_unjudged_ranked_candidate_and_duplicate_ids_fail_closed():
    q = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    row = {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .4}
    with pytest.raises(ValueError, match="unjudged"):
        score(q, [row], [])
    with pytest.raises(ValueError, match="duplicate"):
        score(q, [row, dict(row, rank=2)], [{"query_id": "q1", "candidate_id": "a", "grade": 1, "judged": True}])


def test_missing_score_rank_gaps_and_nonfinite_values_fail_closed():
    q = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    j = [{"query_id": "q1", "candidate_id": "a", "grade": 1, "judged": True}]
    with pytest.raises(ValueError, match="score"):
        score(q, [{"query_id": "q1", "candidate_id": "a", "rank": 1}], j)
    with pytest.raises(ValueError, match="rank"):
        score(q, [{"query_id": "q1", "candidate_id": "a", "rank": 2, "score": .5}], j)
    with pytest.raises(ValueError, match="finite"):
        score(q, [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": float("nan")}], j)


def test_ties_use_score_then_stable_candidate_id_and_incomplete_recall_is_unavailable():
    q = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}]
    rows = [
        {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .5},
        {"query_id": "q1", "candidate_id": "z", "rank": 2, "score": .5},
    ]
    js = [{"query_id": "q1", "candidate_id": c, "grade": int(c == "a"), "judged": True} for c in ("a", "z")]
    out = score(q, rows, js)["q1"]
    assert out["metrics"]["first_relevant_rank"] == 1
    assert out["metrics"]["R@10"] is None
    assert out["denominators"]["R@10"] is None
    assert out["denominators"]["nDCG@10"] is None
    assert out["recall_status"] == "NOT_COMPUTABLE_INCOMPLETE_POOL"


def test_no_positive_complete_empty_is_not_conflated_with_zero_result():
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False}], [],
                [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert out["population"] == "no_positive"
    assert out["metrics"]["P@5"] is None
    assert out["denominators"]["P@5"] == 0
    assert out["recall_status"] == "NOT_DEFINED_NO_POSITIVES"
    assert out["denominators"]["R@10"] == 0
    assert out["denominators"]["nDCG@10"] == 0.0


def test_r10_is_a_cutoff_and_incomplete_ndcg_is_not_reported():
    rankings = [{"query_id": "q1", "candidate_id": f"c{i:02}", "rank": i + 1, "score": 1.0 - i / 100} for i in range(12)]
    judgments = [{"query_id": "q1", "candidate_id": f"c{i:02}", "grade": int(i == 11), "judged": True} for i in range(12)]
    complete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert complete["metrics"]["R@10"] == 0.0
    assert complete["metrics"]["nDCG@10"] == 0.0
    assert complete["denominators"]["R@10"] == 1
    assert complete["denominators"]["nDCG@10"] > 0
    incomplete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}], rankings, judgments)["q1"]
    assert incomplete["metrics"]["R@10"] is None
    assert incomplete["metrics"]["nDCG@10"] is None
    assert incomplete["denominators"]["R@10"] is None
    assert incomplete["denominators"]["nDCG@10"] is None


def test_has_positive_is_required_and_must_match_complete_judgments():
    with pytest.raises(ValueError, match="has_positive must be boolean"):
        score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True}], [], [])
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    with pytest.raises(ValueError, match="contradicts"):
        score(query, [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.4}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])


def test_empty_retrieval_with_incomplete_pool_stays_zero_results_and_metrics_unavailable():
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}], [], [])["q1"]
    assert out["population"] == "zero_results"
    assert out["metrics"]["P@5"] is None
    assert out["metrics"]["R@10"] is None
    assert out["metrics"]["nDCG@10"] is None


def test_query_and_generation_digests_must_be_exact_sha256():
    with pytest.raises(ValueError, match="query_digest"):
        evaluate_v2([], [], [], query_digest="q" * 64, generation_digest=G)
    with pytest.raises(ValueError, match="generation_digest"):
        evaluate_v2([], [], [], query_digest=Q, generation_digest="g" * 64)


def test_rows_must_match_the_frozen_query_and_generation_digests():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    ranking = {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .9, "query_digest": "3" * 64, "generation_digest": G}
    judgment = {"query_id": "q1", "candidate_id": "a", "grade": 1, "judged": True, "query_digest": Q, "generation_digest": G}
    with pytest.raises(ValueError, match="ranking digest mismatch"):
        evaluate_v2(query, [ranking], [judgment], query_digest=Q, generation_digest=G)
    ranking["query_digest"] = Q; judgment["generation_digest"] = "4" * 64
    with pytest.raises(ValueError, match="judgment digest mismatch"):
        evaluate_v2(query, [ranking], [judgment], query_digest=Q, generation_digest=G)
