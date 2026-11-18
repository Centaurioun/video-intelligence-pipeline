import csv
import hashlib
import io

import pytest

from experiments.retrieval_quality.review_input import (
    BINARY_RELEVANCE_THRESHOLD,
    score_synthetic,
    validate_review_csv,
)


SOURCE1 = "a" * 64
SOURCE2 = "c" * 64
FRAME1 = "b" * 64
FRAME2 = "d" * 64
QUERY1 = "d743799606c18daea22ec96a8f3506c8ac55cc45779d40bcc2930522774f6d52"
QUERY1_REVISED = "5e191f26a3f9ea9bfb1463eb4aac64a79572cfa48388bac2a7b631a5ae4f17ca"
QUERY2 = "14cd0461feb4d937ac9a41daa52407695ffe8546350546f839a2f944af135357"
GENERATION = "75a60bcb27680c5f966aebec6ebd1dc7bd0a11e2f65c8081220f7f88e40e2074"
FIXTURE_ID = "synthetic-fixture-retrieval-quality-01"
POOL = ("frame_id,source_id,source_revision_sha256,occurrence_id,frame_sha256\n"
        f"f1,src1,{SOURCE1},occ1,{FRAME1}\n"
        f"f2,src2,{SOURCE2},occ2,{FRAME2}\n").encode()
INTENTS = ("intent_id,query_sha256\n"
           f"i1,{QUERY1}\n"
           f"i2,{QUERY2}\n").encode()
REVISED_INTENTS = ("intent_id,query_sha256\n"
                   f"i1,{QUERY1_REVISED}\n"
                   f"i2,{QUERY2}\n").encode()
POOL_SHA = "9b690ee964ae8b82058a78516a7fa56d031004b2996e4bd6046f3e6f0e22b6c1"
INTENTS_SHA = "0bdb2bd10f0f97ca1b4ec745886df9ffa786aecad29ab016c39d751480249d7a"
REVISED_INTENTS_SHA = "abebedacf32dcf9ea5d073ee49321b45006281b67c2fd6ed4f8734924b468306"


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
        expected_reviewer_id="reviewer-a", expected_generation_sha256=GENERATION,
        synthetic_fixture_id=FIXTURE_ID,
    )


def ranking(frame, intent, rank, **overrides):
    identities = {
        "f1": ("src1", SOURCE1, "occ1", FRAME1),
        "f2": ("src2", SOURCE2, "occ2", FRAME2),
    }
    source_id, source_revision, occurrence_id, frame_sha = identities[frame]
    row = {
        "frame_id": frame, "intent_id": intent,
        "query_sha256": QUERY1 if intent == "i1" else QUERY2,
        "generation_sha256": GENERATION,
        "source_id": source_id, "source_revision_sha256": source_revision,
        "occurrence_id": occurrence_id, "frame_sha256": frame_sha, "rank": rank,
    }
    row.update(overrides)
    return row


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


def test_input_invocation_requires_explicit_synthetic_fixture_scope():
    with pytest.raises(ValueError, match="synthetic fixture ID is required"):
        validate_review_csv(
            complete_review(), frozen_pool_csv=POOL, frozen_pool_sha256=POOL_SHA,
            frozen_intents_csv=INTENTS, frozen_intents_sha256=INTENTS_SHA,
            expected_reviewer_id="reviewer-a", expected_generation_sha256=GENERATION,
            synthetic_fixture_id="production-run-1",
        )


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
            expected_generation_sha256=GENERATION, synthetic_fixture_id=FIXTURE_ID,
        )
    leaked = review_csv([("f1", "i1", "reviewer-a", 1, 1.0)],
                        header=("frame_id", "intent_id", "reviewer_id", "grade", "rank"))
    with pytest.raises(ValueError, match="unexpected review CSV columns"):
        validate(leaked)


def test_synthetic_scores_use_grade_two_binary_threshold_and_protocol_ndcg():
    result = validate(complete_review((1, 0, 2, 3)))
    rankings = [
        ranking("f1", "i1", 1),
        ranking("f2", "i1", 2),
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
        score_synthetic(complete, [ranking("f1", "i1", 1, model_id="arm-a")])


def test_ranking_must_bind_the_exact_frozen_query_revision():
    review = validate(complete_review())
    old_revision_rank = ranking("f1", "i1", 1, query_sha256=QUERY1_REVISED)

    with pytest.raises(ValueError, match="ranking query digest mismatch"):
        score_synthetic(review, [old_revision_rank])


@pytest.mark.parametrize("row_index", [0, 1])
def test_each_ranking_row_must_match_the_expected_generation(row_index):
    review = validate(complete_review())
    rows = [ranking("f1", "i1", 1), ranking("f2", "i1", 2)]
    rows[row_index]["generation_sha256"] = "e" * 64

    with pytest.raises(ValueError, match="ranking generation digest mismatch"):
        score_synthetic(review, rows)


def test_same_intent_id_cannot_reuse_rankings_from_a_revised_query():
    review = validate_review_csv(
        complete_review(), frozen_pool_csv=POOL, frozen_pool_sha256=POOL_SHA,
        frozen_intents_csv=REVISED_INTENTS, frozen_intents_sha256=REVISED_INTENTS_SHA,
        expected_reviewer_id="reviewer-a", expected_generation_sha256=GENERATION,
        synthetic_fixture_id=FIXTURE_ID,
    )

    with pytest.raises(ValueError, match="ranking query digest mismatch"):
        score_synthetic(review, [ranking("f1", "i1", 1)])


@pytest.mark.parametrize("field", [
    "source_id", "source_revision_sha256", "occurrence_id", "frame_sha256",
])
def test_ranking_must_match_pinned_source_occurrence_and_frame_content(field):
    review = validate(complete_review())

    with pytest.raises(ValueError, match="ranking sample identity mismatch"):
        score_synthetic(review, [ranking("f1", "i1", 1, **{field: "e" * 64})])
