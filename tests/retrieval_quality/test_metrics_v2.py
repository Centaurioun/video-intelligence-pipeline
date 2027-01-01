import math
import copy
import json
from pathlib import Path

import pytest

from experiments.retrieval_quality.metrics_v2 import EvaluationIdentity, evaluate_v2

Q = "1" * 64
G = "2" * 64


def score(queries, rankings=(), judgments=()):
    ranking_rows = [{"query_digest": Q, "generation_digest": G, **row} for row in rankings]
    judgment_rows = [{"query_digest": Q, "generation_digest": G, **row} for row in judgments]
    return evaluate_v2(queries, ranking_rows, judgment_rows, EvaluationIdentity(Q, G))


def test_underfilled_top_k_uses_returned_denominator():
    rankings = [
        {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.9},
        {"query_id": "q1", "candidate_id": "b", "rank": 2, "score": 0.8},
    ]
    judgments = [{"query_id": "q1", "candidate_id": c, "grade": 1, "judged": True} for c in ("a", "b")]
    result = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert result["metrics"]["broad"]["P@5"] == 1.0
    assert result["metrics"]["broad"]["P@10"] == 1.0
    assert result["denominators"]["broad"]["P@5"] == result["denominators"]["broad"]["P@10"] == 2
    assert result["denominators"]["broad"]["R@10"] == 2
    assert result["denominators"]["broad"]["nDCG@10"] > 0
    assert sum(row["candidate_id"] in {"a", "b"} for row in rankings) / 5 == pytest.approx(0.4)
    assert sum(row["candidate_id"] in {"a", "b"} for row in rankings) / 10 == pytest.approx(0.2)


def test_exact_k_denominator_and_successful_empty_are_explicit():
    rankings = [{"query_id": "q1", "candidate_id": f"c{i}", "rank": i + 1, "score": 1-i/10} for i in range(5)]
    judgments = [{"query_id": "q1", "candidate_id": f"c{i}", "grade": int(i == 0), "judged": True} for i in range(5)]
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert out["denominators"]["broad"]["P@5"] == 5
    empty = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], [], [{"query_id": "q1", "candidate_id": "relevant", "grade": 1, "judged": True}])["q1"]
    assert empty["population"] == "zero_results"
    assert empty["metrics"]["broad"]["P@5"] is None
    assert empty["metrics"]["broad"]["R@10"] == 0.0
    assert empty["metrics"]["broad"]["nDCG@10"] == 0.0
    assert empty["denominators"]["broad"]["R@10"] == 1
    assert empty["denominators"]["broad"]["nDCG@10"] > 0


def test_missing_execution_and_no_positive_complete_or_incomplete_are_distinct():
    missing = score([{"query_id": "q1", "execution_status": "missing", "judged_pool_complete": False, "has_positive": False}])["q1"]
    assert missing["population"] == "execution_missing"
    no_positive_complete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False}], [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .2}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert no_positive_complete["population"] == "no_positive"
    assert no_positive_complete["metrics"]["broad"]["R@10"] is None
    no_positive_incomplete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": False}], [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .2}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert no_positive_incomplete["population"] == "pool_incomplete"
    assert no_positive_incomplete["metrics"]["broad"]["nDCG@10"] is None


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
    assert out["metrics"]["broad"]["first_relevant_rank"] == 1
    assert out["metrics"]["broad"]["R@10"] is None
    assert out["denominators"]["broad"]["R@10"] is None
    assert out["denominators"]["broad"]["nDCG@10"] is None
    assert out["recall_status"] == "NOT_COMPUTABLE_INCOMPLETE_POOL"


def test_no_positive_complete_empty_is_not_conflated_with_zero_result():
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False}], [],
                [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])["q1"]
    assert out["population"] == "zero_results"
    assert out["metrics"]["broad"]["P@5"] is None
    assert out["denominators"]["broad"]["P@5"] == 0
    assert out["recall_status"] == "NOT_DEFINED_NO_POSITIVES"
    assert out["denominators"]["broad"]["R@10"] == 0
    assert out["denominators"]["broad"]["nDCG@10"] == 0.0


def test_r10_is_a_cutoff_and_incomplete_ndcg_is_not_reported():
    rankings = [{"query_id": "q1", "candidate_id": f"c{i:02}", "rank": i + 1, "score": 1.0 - i / 100} for i in range(12)]
    judgments = [{"query_id": "q1", "candidate_id": f"c{i:02}", "grade": int(i == 11), "judged": True} for i in range(12)]
    complete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}], rankings, judgments)["q1"]
    assert complete["metrics"]["broad"]["R@10"] == 0.0
    assert complete["metrics"]["broad"]["nDCG@10"] == 0.0
    assert complete["denominators"]["broad"]["R@10"] == 1
    assert complete["denominators"]["broad"]["nDCG@10"] > 0
    incomplete = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}], rankings, judgments)["q1"]
    assert incomplete["metrics"]["broad"]["R@10"] is None
    assert incomplete["metrics"]["broad"]["nDCG@10"] is None
    assert incomplete["denominators"]["broad"]["R@10"] is None
    assert incomplete["denominators"]["broad"]["nDCG@10"] is None


def test_has_positive_is_required_and_must_match_complete_judgments():
    with pytest.raises(ValueError, match="has_positive must be boolean"):
        score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True}], [], [])
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    with pytest.raises(ValueError, match="contradicts"):
        score(query, [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.4}], [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}])


def test_empty_retrieval_with_incomplete_pool_stays_zero_results_and_metrics_unavailable():
    out = score([{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}], [], [])["q1"]
    assert out["population"] == "zero_results"
    assert out["metrics"]["broad"]["P@5"] is None
    assert out["metrics"]["broad"]["RR"] is None
    assert out["metrics"]["broad"]["R@10"] is None
    assert out["metrics"]["broad"]["nDCG@10"] is None
    assert out["metrics"]["strict"]["RR"] is None


def test_query_and_generation_digests_must_be_exact_sha256():
    with pytest.raises(ValueError, match="query_digest"):
        evaluate_v2([], [], [], EvaluationIdentity("q" * 64, G))
    with pytest.raises(ValueError, match="generation_digest"):
        evaluate_v2([], [], [], EvaluationIdentity(Q, "g" * 64))


def test_rows_must_match_the_frozen_query_and_generation_digests():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    ranking = {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .9, "query_digest": "3" * 64, "generation_digest": G}
    judgment = {"query_id": "q1", "candidate_id": "a", "grade": 1, "judged": True, "query_digest": Q, "generation_digest": G}
    with pytest.raises(ValueError, match="ranking digest mismatch"):
        evaluate_v2(query, [ranking], [judgment], EvaluationIdentity(Q, G))
    ranking["query_digest"] = Q; judgment["generation_digest"] = "4" * 64
    with pytest.raises(ValueError, match="judgment digest mismatch"):
        evaluate_v2(query, [ranking], [judgment], EvaluationIdentity(Q, G))



def test_strict_and_broad_axes_are_separate_and_ndcg_uses_documented_graded_gain():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    rankings = [
        {"query_id": "q1", "candidate_id": "broad", "rank": 1, "score": .9},
        {"query_id": "q1", "candidate_id": "strict", "rank": 2, "score": .8},
        {"query_id": "q1", "candidate_id": "strong", "rank": 3, "score": .7},
    ]
    judgments = [
        {"query_id": "q1", "candidate_id": "broad", "grade": 1, "judged": True},
        {"query_id": "q1", "candidate_id": "strict", "grade": 2, "judged": True},
        {"query_id": "q1", "candidate_id": "strong", "grade": 3, "judged": True},
    ]
    out = score(query, rankings, judgments)["q1"]
    assert out["metrics"]["broad"]["P@1"] == 1.0
    assert out["metrics"]["strict"]["P@1"] == 0.0
    expected_broad = (1 + 3 / math.log2(3) + 7 / 2) / (7 + 3 / math.log2(3) + 1 / 2)
    expected_strict = (3 / math.log2(3) + 7 / 2) / (7 + 3 / math.log2(3))
    assert out["metrics"]["broad"]["nDCG@10"] == pytest.approx(expected_broad)
    assert out["metrics"]["strict"]["nDCG@10"] == pytest.approx(expected_strict)
    assert out["denominators"]["strict"]["R@10"] == 2
    assert out["denominators"]["broad"]["R@10"] == 3
    assert out["gain_mapping"] == {"0": 0, "1": 1, "2": 3, "3": 7}


def test_grade_thresholds_are_emitted_for_both_relevance_axes():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    out = score(query, [], [{"query_id": "q1", "candidate_id": "a", "grade": 2, "judged": True}])["q1"]
    assert out["grade_thresholds"] == {"strict_min_grade": 2, "broad_min_grade": 1}


def test_axis_status_keeps_broad_only_pool_distinct_from_strict_no_positive():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    ranking = [{"query_id": "q1", "candidate_id": "partial", "rank": 1, "score": .8}]
    judgment = [{"query_id": "q1", "candidate_id": "partial", "grade": 1, "judged": True}]
    out = score(query, ranking, judgment)["q1"]
    assert out["axis_status"] == {"strict": "NOT_DEFINED_NO_POSITIVES", "broad": "MEASURED"}
    assert out["denominators"]["strict"]["R@10"] == 0
    assert out["denominators"]["broad"]["R@10"] == 1
    assert out["metrics"]["strict"] == {
        "P@1": None,
        "P@5": None,
        "P@10": None,
        "first_relevant_rank": None,
        "RR": None,
        "nDCG@10": None,
        "R@10": None,
    }
    assert out["metrics"]["broad"]["P@1"] == 1.0
    assert out["metrics"]["broad"]["RR"] == 1.0


def test_no_positive_complete_query_emits_null_precision_and_rr():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False}]
    rankings = [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.4}]
    judgments = [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}]
    out = score(query, rankings, judgments)["q1"]
    assert out["population"] == "no_positive"
    for axis in ("strict", "broad"):
        assert out["axis_status"][axis] == "NOT_DEFINED_NO_POSITIVES"
        assert out["metrics"][axis] == {
            "P@1": None,
            "P@5": None,
            "P@10": None,
            "first_relevant_rank": None,
            "RR": None,
            "nDCG@10": None,
            "R@10": None,
        }


def test_incomplete_pool_rr_is_null_without_hit_and_reciprocal_rank_with_hit():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True}]
    miss_out = score(
        query,
        [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.9}],
        [{"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True}],
    )["q1"]
    assert miss_out["axis_status"] == {"strict": "NOT_COMPUTABLE_INCOMPLETE_POOL", "broad": "NOT_COMPUTABLE_INCOMPLETE_POOL"}
    assert miss_out["metrics"]["broad"]["P@1"] == 0.0
    assert miss_out["metrics"]["broad"]["first_relevant_rank"] is None
    assert miss_out["metrics"]["broad"]["RR"] is None
    assert miss_out["metrics"]["strict"]["RR"] is None

    hit_out = score(
        query,
        [
            {"query_id": "q1", "candidate_id": "a", "rank": 1, "score": 0.9},
            {"query_id": "q1", "candidate_id": "b", "rank": 2, "score": 0.8},
        ],
        [
            {"query_id": "q1", "candidate_id": "a", "grade": 0, "judged": True},
            {"query_id": "q1", "candidate_id": "b", "grade": 1, "judged": True},
        ],
    )["q1"]
    assert hit_out["metrics"]["broad"]["P@1"] == 0.0
    assert hit_out["metrics"]["broad"]["P@5"] == 0.5
    assert hit_out["metrics"]["broad"]["first_relevant_rank"] == 2
    assert hit_out["metrics"]["broad"]["RR"] == 0.5
    assert hit_out["metrics"]["strict"]["first_relevant_rank"] is None
    assert hit_out["metrics"]["strict"]["RR"] is None


def test_zero_result_and_measured_miss_preserve_zero_rr_when_positives_exist():
    query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}]
    zero_out = score(query, [], [{"query_id": "q1", "candidate_id": "pos", "grade": 1, "judged": True}])["q1"]
    assert zero_out["metrics"]["broad"]["RR"] == 0.0
    assert zero_out["metrics"]["broad"]["R@10"] == 0.0
    assert zero_out["metrics"]["broad"]["nDCG@10"] == 0.0
    assert zero_out["metrics"]["broad"]["P@1"] is None
    assert zero_out["metrics"]["strict"]["RR"] is None
    assert zero_out["metrics"]["strict"]["R@10"] is None
    assert zero_out["metrics"]["strict"]["nDCG@10"] is None

    miss_out = score(
        query,
        [{"query_id": "q1", "candidate_id": "neg", "rank": 1, "score": 0.5}],
        [
            {"query_id": "q1", "candidate_id": "neg", "grade": 0, "judged": True},
            {"query_id": "q1", "candidate_id": "pos", "grade": 2, "judged": True},
        ],
    )["q1"]
    for axis in ("strict", "broad"):
        assert miss_out["axis_status"][axis] == "MEASURED"
        assert miss_out["metrics"][axis]["P@1"] == 0.0
        assert miss_out["metrics"][axis]["first_relevant_rank"] is None
        assert miss_out["metrics"][axis]["RR"] == 0.0


def test_empty_judgment_pool_claiming_complete_raises_value_error():
    for has_positive in (False, True):
        query = [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": has_positive}]
        with pytest.raises(ValueError, match="non-empty judgment pool"):
            score(query, [], [])


def test_metrics_v2_schema_allows_null_rr():
    import jsonschema

    schema_path = Path(__file__).resolve().parents[2] / "schemas/retrieval_quality/metrics_v2.schema.json"
    schema = json.loads(schema_path.read_text())
    result = score(
        [
            {"query_id": "q_no_pos", "execution_status": "completed", "judged_pool_complete": True, "has_positive": False},
            {"query_id": "q_incomplete", "execution_status": "completed", "judged_pool_complete": False, "has_positive": True},
        ],
        [{"query_id": "q_no_pos", "candidate_id": "a", "rank": 1, "score": 0.5}],
        [{"query_id": "q_no_pos", "candidate_id": "a", "grade": 0, "judged": True}],
    )
    assert result["q_no_pos"]["metrics"]["broad"]["RR"] is None
    assert result["q_incomplete"]["metrics"]["broad"]["RR"] is None
    jsonschema.validate(result, schema)


def test_metrics_v2_schema_rejects_unknown_axis_denominator_and_status_properties():
    import jsonschema

    schema_path = Path(__file__).resolve().parents[2] / "schemas/retrieval_quality/metrics_v2.schema.json"
    schema = json.loads(schema_path.read_text())
    result = score(
        [{"query_id": "q1", "execution_status": "completed", "judged_pool_complete": True, "has_positive": True}],
        [{"query_id": "q1", "candidate_id": "a", "rank": 1, "score": .9}],
        [{"query_id": "q1", "candidate_id": "a", "grade": 2, "judged": True}],
    )
    jsonschema.validate(result, schema)
    mutations = [
        lambda value: value["q1"]["metrics"].update(extra={}),
        lambda value: value["q1"]["denominators"].update(extra={}),
        lambda value: value["q1"]["axis_status"].update(extra="MEASURED"),
    ]
    for mutate in mutations:
        malformed = copy.deepcopy(result)
        mutate(malformed)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(malformed, schema)
