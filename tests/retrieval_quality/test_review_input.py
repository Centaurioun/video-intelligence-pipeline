import csv
import hashlib
import io

import pytest

from experiments.retrieval_quality.review_input import (
    BINARY_RELEVANCE_THRESHOLD,
    score_synthetic,
    validate_review_csv,
)


POOL = b"frame_id\nf1\nf2\n"
INTENTS = b"intent_id\ni1\ni2\n"
POOL_SHA = "1bfa6c376ad3bea22142f4e96ddbd7bff717008338c3f14df41f08efefa6f8a3"
INTENTS_SHA = "deb221b9edb30dda801b11c65cb6a07e0138f1bfd32bbb1252e7df3321802ca5"


def review_csv(rows, header=("frame_id", "intent_id", "reviewer_id", "grade")):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode()


def complete_review(grades=(1, 2, 0, 3)):
    keys = [(frame, intent) for frame in ("f1", "f2") for intent in ("i1", "i2")]
    return review_csv([(frame, intent, "reviewer-a", grade)
                       for (frame, intent), grade in zip(keys, grades)])


def validate(data):
    return validate_review_csv(
        data, frozen_pool_csv=POOL, frozen_pool_sha256=POOL_SHA,
        frozen_intents_csv=INTENTS, frozen_intents_sha256=INTENTS_SHA,
        expected_reviewer_id="reviewer-a",
    )


def test_validates_complete_pinned_grid_and_hashes_exact_review_bytes():
    data = complete_review()
    result = validate(data)

    assert result.status == "COMPLETE"
    assert result.input_sha256 == hashlib.sha256(data).hexdigest()
    assert result.expected_row_count == result.row_count == 4
    assert result.reviewer_id == "reviewer-a"
    assert result.synthetic_only is True
    assert result.human_gold_accepted is result.owner_gold_accepted is False
    assert BINARY_RELEVANCE_THRESHOLD == 2


def test_missing_expected_rows_are_incomplete_not_malformed():
    result = validate(review_csv([("f1", "i1", "reviewer-a", 3)]))

    assert result.status == "INCOMPLETE"
    assert result.missing_keys == (("f1", "i2"), ("f2", "i1"), ("f2", "i2"))


@pytest.mark.parametrize("rows,match", [
    ([('f1', 'i1', 'reviewer-a', 1), ('f1', 'i1', 'reviewer-a', 2)], "duplicate"),
    ([('foreign', 'i1', 'reviewer-a', 1)], "outside frozen grid"),
    ([('f1', 'i1', 'someone-else', 1)], "reviewer identity mismatch"),
    ([('f1', 'i1', 'reviewer-a', 4)], "grade must be an integer from 0 through 3"),
])
def test_refuses_duplicate_foreign_identity_or_invalid_grade(rows, match):
    with pytest.raises(ValueError, match=match):
        validate(review_csv(rows))


def test_refuses_unpinned_frozen_inputs_and_ranking_leakage_columns():
    with pytest.raises(ValueError, match="frozen pool digest mismatch"):
        validate_review_csv(
            complete_review(), frozen_pool_csv=POOL + b"f3\n", frozen_pool_sha256=POOL_SHA,
            frozen_intents_csv=INTENTS, frozen_intents_sha256=INTENTS_SHA,
            expected_reviewer_id="reviewer-a",
        )
    leaked = review_csv([("f1", "i1", "reviewer-a", 1, 1.0)],
                        header=("frame_id", "intent_id", "reviewer_id", "grade", "rank"))
    with pytest.raises(ValueError, match="unexpected review CSV columns"):
        validate(leaked)


def test_synthetic_scores_use_grade_two_binary_threshold_and_protocol_ndcg():
    result = validate(complete_review((1, 0, 2, 3)))
    rankings = [
        {"frame_id": "f1", "intent_id": "i1", "rank": 1},
        {"frame_id": "f2", "intent_id": "i1", "rank": 2},
    ]

    scores = score_synthetic(result, rankings)["i1"]

    assert scores["Success@1"] == 0
    assert scores["Success@5"] == 1
    assert scores["Success@10"] == 1
    assert scores["pooled_nDCG@10"] > 0


def test_incomplete_review_and_ranking_metadata_cannot_be_scored():
    incomplete = validate(review_csv([("f1", "i1", "reviewer-a", 3)]))
    with pytest.raises(ValueError, match="complete review grid required"):
        score_synthetic(incomplete, [])

    complete = validate(complete_review())
    with pytest.raises(ValueError, match="ranking rows must contain only"):
        score_synthetic(complete, [{"frame_id": "f1", "intent_id": "i1", "rank": 1, "model_id": "arm-a"}])
