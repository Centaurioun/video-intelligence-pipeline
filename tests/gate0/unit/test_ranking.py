import math

import pytest

from gate0.arms.semantic import RepresentationRecord
from gate0.ranking import RankingError, rank_candidates
from gate0.temporal import Rational


def rep(rid, revision, window, vector, *, start=Rational(0, 1), status="SUCCEEDED"):
    return RepresentationRecord(
        space_id="semantic_visual", representation_id=rid, revision_id=revision,
        window_id=window, sampling_manifest_digest="a" * 64,
        model_identity="local", processor_digest="b" * 64,
        preprocessing_digest="c" * 64, pooling="MEAN_TARGET_SLOTS",
        dimension=len(vector) if vector is not None else 0, dtype="float64",
        normalization="L2", metric="COSINE", generation_attempt_id="attempt",
        representation_status=status, failure_reason=None if status == "SUCCEEDED" else "SAMPLE_FAILED",
        vector_digest="d" * 64 if status == "SUCCEEDED" else None,
        vector_digest_algorithm="SHA-256" if status == "SUCCEEDED" else None,
        vector_encoding="float64_le_row_major" if status == "SUCCEEDED" else None,
        vector_length=len(vector) if status == "SUCCEEDED" else None,
        accumulation_order="target_tick_ascending_serial" if status == "SUCCEEDED" else None,
    )


def test_rank_candidates_uses_exact_cosine_and_frozen_total_tie_order():
    rows = [
        rep("c2", "rev-b", "w2", (0.0, 1.0), start=Rational(1, 2)),
        rep("c1", "rev-a", "w9", (1.0, 0.0), start=Rational(2, 4)),
        rep("c3", "rev-a", "w1", (1.0, 0.0), start=Rational(1, 2)),
    ]
    result = rank_candidates((1.0, 0.0), rows, query_id="q1", vectors={"c2": (0.0, 1.0), "c1": (1.0, 0.0), "c3": (1.0, 0.0)})
    assert [item.candidate_id for item in result] == ["c3", "c1", "c2"]
    assert result[0].score == 1.0
    assert result[0].gold_accessed is False
    assert result[0].representation_id == "c3"


def test_failed_vectors_are_retained_as_status_rows_but_not_primary_rank():
    rows = [rep("ok", "r", "w", (1.0, 0.0)), rep("bad", "r", "w2", None, status="FAILED")]
    result = rank_candidates((1.0, 0.0), rows, query_id="q", vectors={"ok": (1.0, 0.0)})
    assert [item.candidate_id for item in result] == ["ok", "bad"]
    assert result[0].rank == 1 and result[0].score == 1.0
    assert result[1].rank is None and result[1].score is None
    assert result[1].score_status == "FAILED"


@pytest.mark.parametrize("vector", [(math.nan, 0.0), (math.inf, 0.0), (0.0, 0.0)])
def test_nonfinite_or_zero_vectors_remain_failed_status_rows(vector):
    row = rep("bad", "r", "w", vector)
    with pytest.raises(RankingError, match="rank-eligible representation"):
        rank_candidates((1.0, 0.0), [row], query_id="q", vectors={"bad": vector})


def test_non_normalized_vectors_are_rejected():
    with pytest.raises(RankingError, match="normalized"):
        rank_candidates((1.0, 0.0), [rep("bad", "r", "w", (2.0, 0.0))], query_id="q", vectors={"bad": (2.0, 0.0)})


def test_colliding_total_order_key_is_an_error():
    rows = [rep("same", "r", "w", (1.0, 0.0)), rep("same", "r", "w", (1.0, 0.0))]
    with pytest.raises(RankingError, match="collision"):
        rank_candidates((1.0, 0.0), rows, query_id="q", vectors={"same": (1.0, 0.0)})


def test_rational_window_start_is_reduced_for_ties():
    rows = [rep("later", "r", "w2", (1.0, 0.0), start=Rational(1, 2)), rep("earlier", "r", "w1", (1.0, 0.0), start=Rational(2, 4))]
    result = rank_candidates((1.0, 0.0), rows, query_id="q", vectors={"later": (1.0, 0.0), "earlier": (1.0, 0.0)}, window_starts={"later": (1, 2), "earlier": (2, 4)})
    assert [item.candidate_id for item in result] == ["earlier", "later"]
    assert result[0].tie_key[2] == (1, 2)


def test_ranker_does_not_accept_gold_or_judgment_inputs():
    with pytest.raises(TypeError):
        rank_candidates((1.0, 0.0), [], query_id="q", gold_events=())
