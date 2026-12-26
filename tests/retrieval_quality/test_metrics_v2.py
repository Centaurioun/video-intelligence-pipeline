import json
import math

import pytest

from experiments.retrieval_quality.metrics_v2 import evaluate_v2


Q = "q" * 64
G = "g" * 64


def _ranking(qid, cid, rank):
    return {
        "query_id": qid,
        "candidate_id": cid,
        "rank": rank,
        "query_digest": Q,
        "generation_digest": G,
    }


def _judgment(qid, cid, grade, *, judged=True):
    return {
        "query_id": qid,
        "candidate_id": cid,
        "grade": grade,
        "judged": judged,
        "query_digest": Q,
        "generation_digest": G,
    }


@pytest.mark.parametrize("bad_rank", [True, False, 0, -1, 1.5, "1", None])
def test_boolean_and_non_positive_ranks_are_rejected(bad_rank):
    queries = [{"query_id": "q1"}]
    rankings = [_ranking("q1", "c1", bad_rank)]
    judgments = [_judgment("q1", "c1", 2)]
    with pytest.raises(ValueError, match="rank must be a positive integer"):
        evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)


def test_duplicate_rank_within_same_query_is_rejected():
    queries = [{"query_id": "q1"}]
    rankings = [_ranking("q1", "c1", 1), _ranking("q1", "c2", 1)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q1", "c2", 1)]
    with pytest.raises(ValueError, match="duplicate rank"):
        evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)


def test_same_rank_across_distinct_queries_is_allowed():
    queries = [
        {"query_id": "q1", "judged_pool_complete": True},
        {"query_id": "q2", "judged_pool_complete": True},
    ]
    rankings = [_ranking("q1", "c1", 1), _ranking("q2", "c2", 1)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q2", "c2", 2)]
    result = evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)
    assert result["q1"]["metrics"]["P@1"] == 1.0
    assert result["q2"]["metrics"]["P@1"] == 1.0


def test_sparse_high_rank_beyond_top_10_does_not_compress_to_rank_1():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", "c1", 50)]
    judgments = [_judgment("q1", "c1", 3)]
    result = evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)["q1"]
    assert result["population"] == "positive"
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["P@5"] == 0.0
    assert result["metrics"]["P@10"] == 0.0
    assert result["metrics"]["first_relevant_rank"] == 50
    assert result["metrics"]["RR"] == pytest.approx(1 / 50)
    assert result["metrics"]["nDCG@10"] == 0.0
    assert result["metrics"]["recall"] == 1.0


def test_sparse_in_top_10_rank_scores_by_explicit_rank():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", "c2", 8), _ranking("q1", "c1", 4)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q1", "c2", 1)]
    result = evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)["q1"]
    expected_dcg = (2**3 - 1) / math.log2(4 + 1) + (2**1 - 1) / math.log2(8 + 1)
    expected_idcg = (2**3 - 1) / math.log2(2) + (2**1 - 1) / math.log2(3)
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["P@5"] == pytest.approx(1 / 5)
    assert result["metrics"]["P@10"] == pytest.approx(2 / 10)
    assert result["metrics"]["first_relevant_rank"] == 4
    assert result["metrics"]["RR"] == pytest.approx(1 / 4)
    assert result["metrics"]["nDCG@10"] == pytest.approx(expected_dcg / expected_idcg)
    assert result["metrics"]["recall"] == 1.0


def test_zero_denominator_ndcg_is_none_and_serializes_to_json_null():
    queries = [{"query_id": "q1", "has_positive": True, "judged_pool_complete": False}]
    rankings = [_ranking("q1", "c1", 1)]
    judgments = [_judgment("q1", "c1", 0)]
    result = evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)
    entry = result["q1"]
    assert entry["population"] == "not_found_in_ranked_pool"
    assert entry["judged_pool_complete"] is False
    assert entry["metrics"]["P@1"] == 0.0
    assert entry["metrics"]["P@5"] == 0.0
    assert entry["metrics"]["P@10"] == 0.0
    assert entry["metrics"]["first_relevant_rank"] is None
    assert entry["metrics"]["RR"] == 0.0
    assert entry["metrics"]["nDCG@10"] is None
    assert entry["metrics"]["recall"] is None
    assert json.loads(json.dumps(result))["q1"]["metrics"]["nDCG@10"] is None


def test_complete_vs_incomplete_pool_recall():
    queries = [
        {"query_id": "q_complete", "judged_pool_complete": True},
        {"query_id": "q_incomplete_flag", "judged_pool_complete": False},
        {"query_id": "q_unjudged_member", "judged_pool_complete": True},
    ]
    rankings = [
        _ranking("q_complete", "c1", 1),
        _ranking("q_incomplete_flag", "c1", 1),
        _ranking("q_unjudged_member", "c1", 1),
    ]
    judgments = [
        _judgment("q_complete", "c1", 3),
        _judgment("q_complete", "c2", 2),
        _judgment("q_incomplete_flag", "c1", 3),
        _judgment("q_incomplete_flag", "c2", 2),
        _judgment("q_unjudged_member", "c1", 3),
        _judgment("q_unjudged_member", "c2", 2, judged=False),
    ]
    result = evaluate_v2(queries, rankings, judgments, query_digest=Q, generation_digest=G)
    assert result["q_complete"]["judged_pool_complete"] is True
    assert result["q_complete"]["metrics"]["recall"] == pytest.approx(0.5)
    assert result["q_incomplete_flag"]["judged_pool_complete"] is False
    assert result["q_incomplete_flag"]["metrics"]["recall"] is None
    assert result["q_unjudged_member"]["judged_pool_complete"] is False
    assert result["q_unjudged_member"]["metrics"]["recall"] is None


def test_unjudged_and_no_positive_populations():
    queries = [
        {"query_id": "q_unjudged"},
        {"query_id": "q_no_positive", "has_positive": False, "judged_pool_complete": True},
    ]
    judgments = [_judgment("q_no_positive", "c1", 0)]
    result = evaluate_v2(queries, [], judgments, query_digest=Q, generation_digest=G)
    assert result["q_unjudged"] == {"population": "unjudged", "metrics": None}
    assert result["q_no_positive"] == {
        "population": "no_positive",
        "metrics": None,
        "judged_pool_complete": True,
    }


def test_positive_pool_with_empty_rankings_reports_zero_ndcg_when_idcg_positive():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    judgments = [_judgment("q1", "c1", 2)]
    result = evaluate_v2(queries, [], judgments, query_digest=Q, generation_digest=G)["q1"]
    assert result["population"] == "positive"
    assert result["metrics"]["P@1"] == 0.0
    assert result["metrics"]["first_relevant_rank"] is None
    assert result["metrics"]["RR"] == 0.0
    assert result["metrics"]["nDCG@10"] == 0.0
    assert result["metrics"]["recall"] == 0.0


@pytest.mark.parametrize("field", ["query_digest", "generation_digest"])
def test_digest_mismatch_in_rankings_and_judgments_is_rejected(field):
    bad_ranking = dict(_ranking("q1", "c1", 1), **{field: "x" * 64})
    with pytest.raises(ValueError, match="digest mismatch"):
        evaluate_v2([{"query_id": "q1"}], [bad_ranking], [], query_digest=Q, generation_digest=G)

    bad_judgment = dict(_judgment("q1", "c1", 1), **{field: "x" * 64})
    with pytest.raises(ValueError, match="digest mismatch"):
        evaluate_v2([{"query_id": "q1"}], [], [bad_judgment], query_digest=Q, generation_digest=G)


@pytest.mark.parametrize("bad_grade", [True, False, -1, 4, 1.0, "2"])
def test_invalid_judgment_grade_is_rejected(bad_grade):
    with pytest.raises(ValueError, match="judgment grade"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [],
            [_judgment("q1", "c1", bad_grade)],
            query_digest=Q,
            generation_digest=G,
        )


def test_duplicate_query_id_fails_closed():
    with pytest.raises(ValueError, match="duplicate query_id"):
        evaluate_v2([{"query_id": "q1"}, {"query_id": "q1"}], [], [], query_digest=Q, generation_digest=G)


def test_unknown_query_id_fails_closed():
    with pytest.raises(ValueError, match="unknown query_id"):
        evaluate_v2([{"query_id": "q1"}], [_ranking("other", "c1", 1)], [], query_digest=Q, generation_digest=G)


def test_duplicate_ranked_candidate_fails_closed():
    with pytest.raises(ValueError, match="duplicate ranked candidate"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [_ranking("q1", "c1", 1), _ranking("q1", "c1", 2)],
            [_judgment("q1", "c1", 1)],
            query_digest=Q,
            generation_digest=G,
        )


def test_duplicate_judgment_fails_closed():
    with pytest.raises(ValueError, match="duplicate judgment"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [],
            [_judgment("q1", "c1", 1), _judgment("q1", "c1", 2)],
            query_digest=Q,
            generation_digest=G,
        )


def test_unjudged_ranked_candidate_fails_closed():
    with pytest.raises(ValueError, match="ranked candidate is not judged"):
        evaluate_v2([{"query_id": "q1"}], [_ranking("q1", "c1", 1)], [], query_digest=Q, generation_digest=G)
