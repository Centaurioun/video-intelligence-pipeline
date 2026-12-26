import json
import math

import pytest

from experiments.retrieval_quality.metrics_v2 import (
    EVALUATOR_NAME,
    EVALUATOR_STATUS,
    EVALUATOR_VERSION,
    PROTOCOL_VERSION,
    EvaluationDigests,
    evaluate_v2,
    serialize_evaluation,
)


Q = "q" * 64
G = "g" * 64
DIGESTS = EvaluationDigests(query_digest=Q, generation_digest=G)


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


def test_underfilled_top_k_uses_actual_returned_count_denominator():
    # Discriminating fixture: 2 relevant results returned at k=5 and k=10.
    # Fixed-cutoff counterfactuals would be 2/5 = 0.4 and 2/10 = 0.2;
    # VIP protocol actual-returned-count denominators require 2/2 = 1.0.
    queries = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True}]
    rankings = [_ranking("q1", "c1", 1), _ranking("q1", "c2", 2)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q1", "c2", 2)]

    report = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)
    entry = report["queries"]["q1"]

    assert entry["population"] == "positive"
    assert entry["execution_status"] == "completed"
    assert entry["metrics_computable"] is True
    assert entry["metrics"]["P@1"] == pytest.approx(1.0)
    assert entry["metrics"]["P@5"] == pytest.approx(1.0)
    assert entry["metrics"]["P@5"] != pytest.approx(0.4)
    assert entry["metrics"]["P@10"] == pytest.approx(1.0)
    assert entry["metrics"]["P@10"] != pytest.approx(0.2)
    assert entry["denominators"] == {"P@1": 1, "P@5": 2, "P@10": 2}
    assert entry["metrics"]["first_relevant_rank"] == 1
    assert entry["metrics"]["RR"] == pytest.approx(1.0)
    assert entry["metrics"]["recall"] == pytest.approx(1.0)


def test_underfilled_top_k_mixed_relevance_uses_returned_denominator():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", "c1", 1), _ranking("q1", "c2", 2)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q1", "c2", 0)]

    entry = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]["q1"]

    assert entry["metrics"]["P@1"] == pytest.approx(1.0)
    assert entry["metrics"]["P@5"] == pytest.approx(0.5)
    assert entry["metrics"]["P@10"] == pytest.approx(0.5)
    assert entry["denominators"] == {"P@1": 1, "P@5": 2, "P@10": 2}


def _contiguous_fixture(qid, prefix, count, relevant_ranks):
    rankings = [_ranking(qid, f"{prefix}{i}", i) for i in range(1, count + 1)]
    judgments = [
        _judgment(qid, f"{prefix}{i}", 2 if i in relevant_ranks else 0)
        for i in range(1, count + 1)
    ]
    return rankings, judgments


def test_exact_k_and_over_k_denominators_cap_at_cutoff():
    queries = [
        {"query_id": "q_exact5", "judged_pool_complete": True},
        {"query_id": "q_over10", "judged_pool_complete": True},
    ]
    r5, j5 = _contiguous_fixture("q_exact5", "c", 5, {1, 3})
    r12, j12 = _contiguous_fixture("q_over10", "d", 12, {1, 3})

    result = evaluate_v2(queries, r5 + r12, j5 + j12, digests=DIGESTS)["queries"]

    assert result["q_exact5"]["denominators"] == {"P@1": 1, "P@5": 5, "P@10": 5}
    assert result["q_exact5"]["metrics"]["P@5"] == pytest.approx(2 / 5)
    assert result["q_exact5"]["metrics"]["P@10"] == pytest.approx(2 / 5)
    assert result["q_over10"]["denominators"] == {"P@1": 1, "P@5": 5, "P@10": 10}
    assert result["q_over10"]["metrics"]["P@5"] == pytest.approx(2 / 5)
    assert result["q_over10"]["metrics"]["P@10"] == pytest.approx(2 / 10)


def test_zero_result_query_is_non_computable_and_distinct_from_execution_missing():
    queries = [
        {"query_id": "q_zero", "execution_status": "zero_result", "judged_pool_complete": True},
        {
            "query_id": "q_missing_explicit",
            "execution_status": "execution_missing",
            "failure_reason": "retrieval_stage_interrupted",
            "judged_pool_complete": True,
        },
        {"query_id": "q_missing_implicit", "judged_pool_complete": True},
    ]
    judgments = [
        _judgment("q_zero", "c1", 2),
        _judgment("q_missing_explicit", "c1", 2),
        _judgment("q_missing_implicit", "c1", 2),
    ]

    result = evaluate_v2(queries, [], judgments, digests=DIGESTS)["queries"]

    zero = result["q_zero"]
    assert zero["population"] == "zero_result"
    assert zero["execution_status"] == "zero_result"
    assert zero["metrics_computable"] is False
    assert zero["non_computable_reason"] == "ZERO_RESULTS_RETURNED"
    assert zero["metrics"] is None
    assert zero["denominators"] == {"P@1": 0, "P@5": 0, "P@10": 0}
    assert zero["judged_pool_complete"] is True

    missing = result["q_missing_explicit"]
    assert missing["population"] == "execution_missing"
    assert missing["execution_status"] == "execution_missing"
    assert missing["metrics_computable"] is False
    assert missing["non_computable_reason"] == "EXECUTION_MISSING"
    assert missing["metrics"] is None
    assert missing["denominators"] is None
    assert missing["failure_reason"] == "retrieval_stage_interrupted"
    assert missing["judged_pool_complete"] is True

    implicit_missing = result["q_missing_implicit"]
    assert implicit_missing["population"] == "execution_missing"
    assert implicit_missing["execution_status"] == "execution_missing"
    assert implicit_missing["metrics_computable"] is False
    assert implicit_missing["denominators"] is None


@pytest.mark.parametrize("sparse_ranks", [[50], [1, 3], [2, 3], [4, 8]])
def test_sparse_rank_gaps_are_rejected_by_missing_position_rule(sparse_ranks):
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", f"c{idx}", rank) for idx, rank in enumerate(sparse_ranks, 1)]
    judgments = [_judgment("q1", f"c{idx}", 2) for idx in range(1, len(sparse_ranks) + 1)]
    with pytest.raises(ValueError, match="missing rank positions"):
        evaluate_v2(queries, rankings, judgments, digests=DIGESTS)


def test_unsorted_contiguous_ranks_are_accepted_and_scored_by_explicit_rank():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [
        _ranking("q1", "c4", 4),
        _ranking("q1", "c2", 2),
        _ranking("q1", "c1", 1),
        _ranking("q1", "c3", 3),
    ]
    judgments = [
        _judgment("q1", "c1", 0),
        _judgment("q1", "c2", 3),
        _judgment("q1", "c3", 0),
        _judgment("q1", "c4", 1),
    ]
    entry = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]["q1"]
    expected_dcg = (2**3 - 1) / math.log2(2 + 1) + (2**1 - 1) / math.log2(4 + 1)
    expected_idcg = (2**3 - 1) / math.log2(2) + (2**1 - 1) / math.log2(3)
    assert entry["metrics"]["P@1"] == pytest.approx(0.0)
    assert entry["metrics"]["P@5"] == pytest.approx(2 / 4)
    assert entry["metrics"]["P@10"] == pytest.approx(2 / 4)
    assert entry["denominators"] == {"P@1": 1, "P@5": 4, "P@10": 4}
    assert entry["metrics"]["first_relevant_rank"] == 2
    assert entry["metrics"]["RR"] == pytest.approx(0.5)
    assert entry["metrics"]["nDCG@10"] == pytest.approx(expected_dcg / expected_idcg)
    assert entry["metrics"]["recall"] == pytest.approx(1.0)


def test_contiguous_high_rank_beyond_top_10_scores_accurately():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", f"c{i}", i) for i in range(1, 51)]
    judgments = [_judgment("q1", f"c{i}", 3 if i == 50 else 0) for i in range(1, 51)]

    entry = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]["q1"]
    assert entry["population"] == "positive"
    assert entry["metrics"]["P@1"] == 0.0
    assert entry["metrics"]["P@5"] == 0.0
    assert entry["metrics"]["P@10"] == 0.0
    assert entry["denominators"] == {"P@1": 1, "P@5": 5, "P@10": 10}
    assert entry["metrics"]["first_relevant_rank"] == 50
    assert entry["metrics"]["RR"] == pytest.approx(1 / 50)
    assert entry["metrics"]["nDCG@10"] == 0.0
    assert entry["metrics"]["recall"] == 1.0


def test_version_and_protocol_attribution_persisted_in_serialized_output():
    queries = [{"query_id": "q1", "judged_pool_complete": True}]
    rankings = [_ranking("q1", "c1", 1)]
    judgments = [_judgment("q1", "c1", 2)]

    report = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)
    expected_evaluator = {
        "name": EVALUATOR_NAME,
        "version": EVALUATOR_VERSION,
        "protocol_version": PROTOCOL_VERSION,
        "status": EVALUATOR_STATUS,
    }
    assert report["evaluator"] == expected_evaluator
    assert report["evaluator"]["status"] == "experimental"
    assert report["digests"] == {"query_digest": Q, "generation_digest": G}

    serialized = serialize_evaluation(report)
    reloaded = json.loads(serialized)
    assert reloaded["evaluator"] == expected_evaluator
    assert reloaded["digests"] == {"query_digest": Q, "generation_digest": G}
    assert reloaded["queries"]["q1"]["metrics"]["P@1"] == 1.0


def test_serialize_evaluation_rejects_unattributed_payload():
    with pytest.raises(ValueError, match="version attribution"):
        serialize_evaluation({"queries": {}})


@pytest.mark.parametrize("bad_rank", [True, False, 0, -1, 1.5, "1", None])
def test_boolean_and_non_positive_ranks_are_rejected(bad_rank):
    queries = [{"query_id": "q1"}]
    rankings = [_ranking("q1", "c1", bad_rank)]
    judgments = [_judgment("q1", "c1", 2)]
    with pytest.raises(ValueError, match="rank must be a positive integer"):
        evaluate_v2(queries, rankings, judgments, digests=DIGESTS)


def test_duplicate_rank_within_same_query_is_rejected():
    queries = [{"query_id": "q1"}]
    rankings = [_ranking("q1", "c1", 1), _ranking("q1", "c2", 1)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q1", "c2", 1)]
    with pytest.raises(ValueError, match="duplicate rank"):
        evaluate_v2(queries, rankings, judgments, digests=DIGESTS)


def test_same_rank_across_distinct_queries_is_allowed():
    queries = [
        {"query_id": "q1", "judged_pool_complete": True},
        {"query_id": "q2", "judged_pool_complete": True},
    ]
    rankings = [_ranking("q1", "c1", 1), _ranking("q2", "c2", 1)]
    judgments = [_judgment("q1", "c1", 3), _judgment("q2", "c2", 2)]
    result = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]
    assert result["q1"]["metrics"]["P@1"] == 1.0
    assert result["q2"]["metrics"]["P@1"] == 1.0


def test_contradictory_execution_status_fails_closed():
    judgments = [_judgment("q1", "c1", 2)]
    with pytest.raises(ValueError, match="completed query requires at least one ranking"):
        evaluate_v2([{"query_id": "q1", "execution_status": "completed"}], [], judgments, digests=DIGESTS)
    with pytest.raises(ValueError, match="zero_result query must not have rankings"):
        evaluate_v2(
            [{"query_id": "q1", "execution_status": "zero_result"}],
            [_ranking("q1", "c1", 1)],
            judgments,
            digests=DIGESTS,
        )
    with pytest.raises(ValueError, match="execution_missing query must not have rankings"):
        evaluate_v2(
            [{"query_id": "q1", "execution_status": "execution_missing"}],
            [_ranking("q1", "c1", 1)],
            judgments,
            digests=DIGESTS,
        )
    with pytest.raises(ValueError, match="invalid execution_status"):
        evaluate_v2([{"query_id": "q1", "execution_status": "unknown"}], [], judgments, digests=DIGESTS)


def test_zero_denominator_ndcg_is_none_and_serializes_to_json_null():
    queries = [{"query_id": "q1", "has_positive": True, "judged_pool_complete": False}]
    rankings = [_ranking("q1", "c1", 1)]
    judgments = [_judgment("q1", "c1", 0)]
    report = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)
    entry = report["queries"]["q1"]
    assert entry["population"] == "not_found_in_ranked_pool"
    assert entry["judged_pool_complete"] is False
    assert entry["metrics"]["P@1"] == 0.0
    assert entry["metrics"]["P@5"] == 0.0
    assert entry["metrics"]["P@10"] == 0.0
    assert entry["denominators"] == {"P@1": 1, "P@5": 1, "P@10": 1}
    assert entry["metrics"]["first_relevant_rank"] is None
    assert entry["metrics"]["RR"] == 0.0
    assert entry["metrics"]["nDCG@10"] is None
    assert entry["metrics"]["recall"] is None
    reloaded = json.loads(serialize_evaluation(report))
    assert reloaded["queries"]["q1"]["metrics"]["nDCG@10"] is None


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
    result = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]
    assert result["q_complete"]["judged_pool_complete"] is True
    assert result["q_complete"]["metrics"]["recall"] == pytest.approx(0.5)
    assert result["q_incomplete_flag"]["judged_pool_complete"] is False
    assert result["q_incomplete_flag"]["metrics"]["recall"] is None
    assert result["q_unjudged_member"]["judged_pool_complete"] is False
    assert result["q_unjudged_member"]["metrics"]["recall"] is None


def test_no_positive_complete_pool_population():
    queries = [{"query_id": "q_no_positive", "has_positive": False, "judged_pool_complete": True}]
    rankings = [_ranking("q_no_positive", "c1", 1)]
    judgments = [_judgment("q_no_positive", "c1", 0)]
    entry = evaluate_v2(queries, rankings, judgments, digests=DIGESTS)["queries"]["q_no_positive"]
    assert entry == {
        "population": "no_positive",
        "execution_status": "completed",
        "metrics_computable": False,
        "non_computable_reason": "NO_POSITIVE_IN_COMPLETE_POOL",
        "metrics": None,
        "denominators": {"P@1": 1, "P@5": 1, "P@10": 1},
        "judged_pool_complete": True,
    }


@pytest.mark.parametrize("field", ["query_digest", "generation_digest"])
def test_digest_mismatch_in_rankings_and_judgments_is_rejected(field):
    bad_ranking = dict(_ranking("q1", "c1", 1), **{field: "x" * 64})
    with pytest.raises(ValueError, match="digest mismatch"):
        evaluate_v2([{"query_id": "q1"}], [bad_ranking], [], digests=DIGESTS)

    bad_judgment = dict(_judgment("q1", "c1", 1), **{field: "x" * 64})
    with pytest.raises(ValueError, match="digest mismatch"):
        evaluate_v2([{"query_id": "q1"}], [], [bad_judgment], digests=DIGESTS)


@pytest.mark.parametrize("bad_grade", [True, False, -1, 4, 1.0, "2"])
def test_invalid_judgment_grade_is_rejected(bad_grade):
    with pytest.raises(ValueError, match="judgment grade"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [],
            [_judgment("q1", "c1", bad_grade)],
            digests=DIGESTS,
        )


def test_duplicate_query_id_fails_closed():
    with pytest.raises(ValueError, match="duplicate query_id"):
        evaluate_v2([{"query_id": "q1"}, {"query_id": "q1"}], [], [], digests=DIGESTS)


def test_unknown_query_id_fails_closed():
    with pytest.raises(ValueError, match="unknown query_id"):
        evaluate_v2([{"query_id": "q1"}], [_ranking("other", "c1", 1)], [], digests=DIGESTS)


def test_duplicate_ranked_candidate_fails_closed():
    with pytest.raises(ValueError, match="duplicate ranked candidate"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [_ranking("q1", "c1", 1), _ranking("q1", "c1", 2)],
            [_judgment("q1", "c1", 1)],
            digests=DIGESTS,
        )


def test_duplicate_judgment_fails_closed():
    with pytest.raises(ValueError, match="duplicate judgment"):
        evaluate_v2(
            [{"query_id": "q1"}],
            [],
            [_judgment("q1", "c1", 1), _judgment("q1", "c1", 2)],
            digests=DIGESTS,
        )


def test_unjudged_ranked_candidate_fails_closed():
    with pytest.raises(ValueError, match="ranked candidate is not judged"):
        evaluate_v2([{"query_id": "q1"}], [_ranking("q1", "c1", 1)], [], digests=DIGESTS)


def test_non_evaluation_digests_is_rejected():
    with pytest.raises(TypeError, match="EvaluationDigests"):
        evaluate_v2([{"query_id": "q1"}], [], [], digests=(Q, G))
