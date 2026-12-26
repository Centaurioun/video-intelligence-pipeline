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


def _row(query_id, candidate_id, **extra):
    return {
        "query_id": query_id,
        "candidate_id": candidate_id,
        "query_digest": Q,
        "generation_digest": G,
        **extra,
    }


@pytest.mark.parametrize("bad_rank", [True, False, 0, -1, "1", 1.5, None])
def test_boolean_and_invalid_ranks_fail_closed(bad_rank):
    with pytest.raises(ValueError, match="rank must be a positive integer"):
        evaluate(
            [{"query_id": "q"}],
            [_row("q", "c", rank=bad_rank)],
            [_row("q", "c", grade=1, judged=True)],
            query_digest=Q,
            generation_digest=G,
        )


def test_duplicate_rank_within_query_fails_closed():
    rankings = [_row("q", "a", rank=1), _row("q", "b", rank=1)]
    judgments = [_row("q", "a", grade=2, judged=True), _row("q", "b", grade=1, judged=True)]
    with pytest.raises(ValueError, match="duplicate rank"):
        evaluate([{"query_id": "q"}], rankings, judgments, query_digest=Q, generation_digest=G)


def test_same_rank_across_distinct_queries_is_allowed():
    queries = [{"query_id": "q1"}, {"query_id": "q2"}]
    rankings = [_row("q1", "c1", rank=1), _row("q2", "c2", rank=1)]
    judgments = [_row("q1", "c1", grade=2, judged=True), _row("q2", "c2", grade=3, judged=True)]
    result = evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)
    assert result["q1"]["metrics"]["P@1"] == 1.0
    assert result["q2"]["metrics"]["P@1"] == 1.0


@pytest.mark.parametrize(
    "ranks,grade,expected",
    [
        (
            [50],
            3,
            {
                "P@1": 0.0,
                "P@5": 0.0,
                "P@10": 0.0,
                "first_relevant_rank": 50,
                "RR": 1 / 50,
                "nDCG@10": 0.0,
                "recall": 1.0,
            },
        ),
        (
            [3],
            3,
            {
                "P@1": 0.0,
                "P@5": 1 / 5,
                "P@10": 1 / 10,
                "first_relevant_rank": 3,
                "RR": 1 / 3,
                "nDCG@10": ((2 ** 3 - 1) / math.log2(3 + 1)) / ((2 ** 3 - 1) / math.log2(1 + 1)),
                "recall": 1.0,
            },
        ),
        (
            [],
            2,
            {
                "P@1": 0.0,
                "P@5": 0.0,
                "P@10": 0.0,
                "first_relevant_rank": None,
                "RR": 0.0,
                "nDCG@10": 0.0,
                "recall": 0.0,
            },
        ),
    ],
    ids=["sparse_high_rank_50", "sparse_top_10_rank_3", "empty_ranked_list"],
)
def test_explicit_rank_scoring_for_sparse_and_empty_rankings(ranks, grade, expected):
    queries = [{"query_id": "q", "judged_pool_complete": True}]
    rankings = [_row("q", "c", rank=rank) for rank in ranks]
    judgments = [_row("q", "c", grade=grade, judged=True)]
    result = evaluate(queries, rankings, judgments, query_digest=Q, generation_digest=G)["q"]
    assert result["population"] == "positive"
    assert result["metrics"]["first_relevant_rank"] == expected["first_relevant_rank"]
    for key in ("P@1", "P@5", "P@10", "RR", "nDCG@10", "recall"):
        assert result["metrics"][key] == pytest.approx(expected[key])
