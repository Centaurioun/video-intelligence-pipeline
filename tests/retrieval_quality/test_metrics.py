import pytest

from experiments.retrieval_quality.metrics import evaluate


Q = "q" * 64
G = "g" * 64


def run(*, complete=True):
    queries = [{"query_id": "q1", "judged_pool_complete": complete}]
    rankings = [
        {"query_id": "q1", "candidate_id": "z", "rank": 1, "query_digest": Q, "generation_digest": G},
        {"query_id": "q1", "candidate_id": "a", "rank": 1, "query_digest": Q, "generation_digest": G},
        *[{"query_id": "q1", "candidate_id": f"n{i}", "rank": i + 2, "query_digest": Q, "generation_digest": G} for i in range(9)],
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
    assert result["metrics"]["nDCG@10"] == 0
    assert result["metrics"]["recall"] is None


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
