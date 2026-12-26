import json
import math

import pytest

from experiments.retrieval_quality.metrics import evaluate

Q = "q" * 64
G = "g" * 64


def run(*, complete=True):
    queries = [{"query_id": "q1", "judged_pool_complete": complete}]
    rankings = [
        {"query_id": "q1", "candidate_id": "a", "rank": 1, "query_digest": Q, "generation_digest": G},
        {"query_id": "q1", "candidate_id": "z", "rank": 2, "query_digest": Q, "generation_digest": G},
        *[{"query_id": "q1", "candidate_id": f"n{i}", "rank": i + 3, "query_digest": Q, "generation_digest": G} for i in range(9)],
    ]
    judgments = [
        {"query_id": "q1", "candidate_id": "a", "grade": 3, "judged": True, "query_digest": Q, "generation_digest": G},
        {"query_id": "q1", "candidate_id": "z", "grade": 1, "judged": True, "query_digest": Q, "generation_digest": G},
        *[{"query_id": "q1", "candidate_id": f"n{i}", "grade": 0, "judged": True, "query_digest": Q, "generation_digest": G} for i in range(9)],
    ]
    return evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)


def test_query_metrics_tie_break_and_complete_pool_recall():
    result = run()["q1"]
    assert result["population"] == "positive"
    assert result["metrics"]["P@1"] == 1
    assert result["metrics"]["P@5"] == pytest.approx(2 / 5)
    assert result["metrics"]["P@10"] == pytest.approx(2 / 10)
    assert result["metrics"]["first_relevant_rank"] == 1
    assert result["metrics"]["RR"] == 1
    assert result["metrics"]["nDCG@10"] > 0
    assert result["metrics"]["recall"] == 1


@pytest.mark.parametrize("field", ["query_digest", "generation_digest"])
def test_digest_join_mismatch_is_rejected(field):
    row = {"query_id": "q", "candidate_id": "c", "rank": 1, "query_digest": Q, "generation_digest": G}
    row[field] = "x" * 64
    with pytest.raises(ValueError, match="digest mismatch"):
        evaluate([{"query_id": "q"}], [row], [], query_digest=Q, generation_digest=G)


def test_no_positive_unjudged_and_incomplete_pool_populations():
    unjudged = evaluate([{"query_id": "q"}], [], [], query_digest=Q, generation_digest=G)
    assert unjudged["q"]["population"] == "unjudged"
    zero = {"query_id": "q", "candidate_id": "c", "grade": 0, "judged": True, "query_digest": Q, "generation_digest": G}
    no_positive = evaluate([{"query_id": "q", "has_positive": False,
                             "judged_pool_complete": True}], [], [zero],
                           query_digest=Q, generation_digest=G)
    assert no_positive["q"]["population"] == "no_positive"
    assert run(complete=False)["q1"]["metrics"]["recall"] is None


def test_incomplete_top_k_without_positive_is_not_a_no_positive_query():
    ranking = [{"query_id": "q", "candidate_id": "c", "rank": 1,
                "query_digest": Q, "generation_digest": G}]
    judgment = {"query_id": "q", "candidate_id": "c", "grade": 0,
                "judged": True, "query_digest": Q, "generation_digest": G}
    result = evaluate([{"query_id": "q", "has_positive": True,
                        "judged_pool_complete": False}], ranking, [judgment],
                      query_digest=Q, generation_digest=G)["q"]
    assert result["population"] == "not_found_in_ranked_pool"
    assert result["metrics"]["P@1"] == 0
    assert result["metrics"]["RR"] == 0
    assert result["metrics"]["nDCG@10"] is None
    assert result["metrics"]["recall"] is None
    assert '"nDCG@10": null' in json.dumps(result)


def test_ranked_candidate_without_a_final_judgment_fails_closed():
    ranking = [{"query_id": "q", "candidate_id": "c", "rank": 1,
                "query_digest": Q, "generation_digest": G}]
    with pytest.raises(ValueError, match="ranked candidate is not judged"):
        evaluate([{"query_id": "q"}], ranking, [],
                 query_digest=Q, generation_digest=G)


def test_duplicate_candidate_judgments_fail_closed():
    judgment = {"query_id": "q", "candidate_id": "c", "grade": 0,
                "judged": True, "query_digest": Q, "generation_digest": G}
    with pytest.raises(ValueError, match="duplicate judgment"):
        evaluate([{"query_id": "q"}], [], [judgment, judgment],
                 query_digest=Q, generation_digest=G)


def test_duplicate_candidate_rankings_fail_closed():
    ranking = {"query_id": "q", "candidate_id": "c", "rank": 1,
               "query_digest": Q, "generation_digest": G}
    judgment = {"query_id": "q", "candidate_id": "c", "grade": 1,
                "judged": True, "query_digest": Q, "generation_digest": G}
    with pytest.raises(ValueError, match="duplicate ranked candidate"):
        evaluate([{"query_id": "q"}], [ranking, dict(ranking, rank=2)],
                 [judgment], query_digest=Q, generation_digest=G)


@pytest.mark.parametrize("rankings,judgments", [
    ([{"query_id": "unknown", "candidate_id": "c", "rank": 1,
       "query_digest": Q, "generation_digest": G}], []),
    ([], [{"query_id": "unknown", "candidate_id": "c", "grade": 1,
          "judged": True, "query_digest": Q, "generation_digest": G}]),
])
def test_rows_for_undeclared_query_fail_closed(rankings, judgments):
    with pytest.raises(ValueError, match="unknown query_id"):
        evaluate([{"query_id": "q"}], rankings, judgments,
                 query_digest=Q, generation_digest=G)


@pytest.mark.parametrize("bad_rank", [True, False, 0, -1, "1", 1.5, None])
def test_boolean_and_invalid_ranks_fail_closed(bad_rank):
    ranking = [{"query_id": "q", "candidate_id": "c", "rank": bad_rank,
                "query_digest": Q, "generation_digest": G}]
    judgment = [{"query_id": "q", "candidate_id": "c", "grade": 1,
                 "judged": True, "query_digest": Q, "generation_digest": G}]
    with pytest.raises(ValueError, match="rank must be a positive integer"):
        evaluate([{"query_id": "q"}], ranking, judgment,
                 query_digest=Q, generation_digest=G)


def test_duplicate_rank_within_query_fails_closed():
    rankings = [
        {"query_id": "q", "candidate_id": "a", "rank": 1, "query_digest": Q, "generation_digest": G},
        {"query_id": "q", "candidate_id": "b", "rank": 1, "query_digest": Q, "generation_digest": G},
    ]
    judgments = [
        {"query_id": "q", "candidate_id": "a", "grade": 2, "judged": True, "query_digest": Q, "generation_digest": G},
        {"query_id": "q", "candidate_id": "b", "grade": 1, "judged": True, "query_digest": Q, "generation_digest": G},
    ]
    with pytest.raises(ValueError, match="duplicate rank"):
        evaluate([{"query_id": "q"}], rankings, judgments,
                 query_digest=Q, generation_digest=G)


def test_same_rank_across_distinct_queries_is_allowed():
    queries = [{"query_id": "q1"}, {"query_id": "q2"}]
    rankings = [
        {"query_id": "q1", "candidate_id": "c1", "rank": 1, "query_digest": Q, "generation_digest": G},
        {"query_id": "q2", "candidate_id": "c2", "rank": 1, "query_digest": Q, "generation_digest": G},
    ]
    judgments = [
        {"query_id": "q1", "candidate_id": "c1", "grade": 2, "judged": True, "query_digest": Q, "generation_digest": G},
        {"query_id": "q2", "candidate_id": "c2", "grade": 3, "judged": True, "query_digest": Q, "generation_digest": G},
    ]
    result = evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)
    assert result["q1"]["metrics"]["P@1"] == 1.0
    assert result["q2"]["metrics"]["P@1"] == 1.0


def test_sparse_high_rank_hit_is_not_compressed():
    queries = [{"query_id": "q", "judged_pool_complete": True}]
    rankings = [
        {"query_id": "q", "candidate_id": "c", "rank": 50, "query_digest": Q, "generation_digest": G},
    ]
    judgments = [
        {"query_id": "q", "candidate_id": "c", "grade": 3, "judged": True, "query_digest": Q, "generation_digest": G},
    ]
    result = evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)["q"]
    assert result["population"] == "positive"
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["P@5"] == 0.0
    assert result["metrics"]["P@10"] == 0.0
    assert result["metrics"]["first_relevant_rank"] == 50
    assert result["metrics"]["RR"] == pytest.approx(1 / 50)
    assert result["metrics"]["nDCG@10"] == 0.0
    assert result["metrics"]["recall"] == 1.0


def test_sparse_top_10_rank_uses_explicit_rank_discount():
    queries = [{"query_id": "q", "judged_pool_complete": True}]
    rankings = [
        {"query_id": "q", "candidate_id": "c", "rank": 3, "query_digest": Q, "generation_digest": G},
    ]
    judgments = [
        {"query_id": "q", "candidate_id": "c", "grade": 3, "judged": True, "query_digest": Q, "generation_digest": G},
    ]
    result = evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)["q"]
    expected_ndcg = ((2 ** 3 - 1) / math.log2(3 + 1)) / ((2 ** 3 - 1) / math.log2(1 + 1))
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["P@5"] == pytest.approx(1 / 5)
    assert result["metrics"]["P@10"] == pytest.approx(1 / 10)
    assert result["metrics"]["first_relevant_rank"] == 3
    assert result["metrics"]["RR"] == pytest.approx(1 / 3)
    assert result["metrics"]["nDCG@10"] == pytest.approx(expected_ndcg)


def test_empty_ranked_list_with_non_empty_relevant_pool():
    queries = [{"query_id": "q", "judged_pool_complete": True}]
    judgments = [
        {"query_id": "q", "candidate_id": "c", "grade": 2, "judged": True, "query_digest": Q, "generation_digest": G},
    ]
    result = evaluate(queries, [], judgments, query_digest=Q, generation_digest=G)["q"]
    assert result["population"] == "positive"
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["P@5"] == 0.0
    assert result["metrics"]["P@10"] == 0.0
    assert result["metrics"]["first_relevant_rank"] is None
    assert result["metrics"]["RR"] == 0.0
    assert result["metrics"]["nDCG@10"] == 0.0
    assert result["metrics"]["recall"] == 0.0
