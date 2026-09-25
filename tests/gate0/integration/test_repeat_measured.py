"""GAP-I-007 (FIX B): honest two-replay comparison for the repeat path.

`src/gate0/repeat.py::compare_replays` already implements the spec section-6
identity-bearing comparison, but nothing in `report.py` (the sole gate-decision
publisher) could express its outcome. The repeat CLI path asserted
`equal: True` as a literal instead of measuring a second replay.

This file tests the new pure comparison primitive in
`gate0.stages.report` across all three states: EQUAL, DIFFERENT (with the
first-difference path), and the named refusal COMPARISON_NOT_PERFORMED.

CLI wiring is deliberately out of scope for lane G7 (`src/gate0/cli.py` is
outside this lane's exclusive file lease); these tests pin the primitive that a
later lane will call. `test_repeat_comparison_record_matches_cli_contract`
additionally pins that the primitive's output is shape-compatible with the
`repeat_comparisons` record schema the CLI already reads.
"""

from __future__ import annotations

import pytest

from gate0.repeat import compare_replays, repeat_projection
from gate0.stages.report import (
    COMPARISON_NOT_PERFORMED,
    DIFFERENT,
    EQUAL,
    compare_replay_projections,
)


def _projection(candidate_id: str = "cand-1", score: float = 1.0):
    return repeat_projection({
        "source_revision_ids": ["rev-1"],
        "window": {"start": 0, "end": 10},
        "candidates": [{"candidate_id": candidate_id, "score": score, "rank": 1}],
        "runtime": {"timing_ms": 1, "host": "a"},
    })


# --- state 1: EQUAL -------------------------------------------------------

def test_equal_identity_bearing_projections_report_equal():
    left = _projection()
    right = _projection()

    outcome = compare_replay_projections(left, right)

    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.first_difference is None
    assert outcome.compared is True


def test_runtime_only_observations_do_not_break_equality():
    """Host observations are excluded, so they must not fabricate a difference."""
    left = repeat_projection({"candidate_id": "c", "score": 0.5, "runtime": {"timing_ms": 1}})
    right = repeat_projection({"candidate_id": "c", "score": 0.5, "runtime": {"timing_ms": 99}})

    outcome = compare_replay_projections(left, right)

    assert outcome.state == EQUAL
    assert outcome.equal is True


# --- state 2: DIFFERENT ---------------------------------------------------

def test_differing_identity_bearing_record_is_different_with_first_difference():
    left = _projection(candidate_id="cand-1")
    right = _projection(candidate_id="cand-2")

    outcome = compare_replay_projections(left, right)

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference is not None
    assert isinstance(outcome.first_difference, str) and outcome.first_difference
    assert outcome.compared is True


def test_candidate_order_difference_is_detected_not_silently_equal():
    left = repeat_projection({"candidates": [{"candidate_id": "a"}, {"candidate_id": "b"}]})
    right = repeat_projection({"candidates": [{"candidate_id": "b"}, {"candidate_id": "a"}]})

    outcome = compare_replay_projections(left, right)

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference is not None
    assert outcome.first_difference.startswith("$")


def test_first_difference_matches_compare_replays_reference_implementation():
    left = _projection(candidate_id="cand-1")
    right = _projection(candidate_id="cand-2")

    reference = compare_replays(left, right)
    outcome = compare_replay_projections(left, right)

    assert outcome.equal == reference.equal
    assert outcome.first_difference == reference.first_difference


# --- state 3: named refusal (COMPARISON_NOT_PERFORMED) --------------------

@pytest.mark.parametrize("missing", [None, "not-a-mapping", ["candidates"], 7])
def test_missing_or_non_mapping_projection_is_a_named_refusal(missing):
    outcome = compare_replay_projections(_projection(), missing)

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.compared is False
    assert outcome.first_difference is None
    # The refusal must be machine-readable and explicit, never a false equality.
    assert outcome.reason
    assert outcome.equal is not True


def test_refusal_reports_which_side_was_absent():
    left_missing = compare_replay_projections(None, _projection())
    right_missing = compare_replay_projections(_projection(), None)

    assert left_missing.state == COMPARISON_NOT_PERFORMED
    assert right_missing.state == COMPARISON_NOT_PERFORMED
    assert left_missing.reason != right_missing.reason


def test_empty_mapping_is_a_valid_projection_not_a_refusal():
    """An empty but present mapping is compared honestly (it is not 'absent')."""
    outcome = compare_replay_projections({}, {})

    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.compared is True


# --- schema compatibility with the CLI's existing record shape ------------

def test_repeat_comparison_record_matches_cli_contract():
    """The primitive must be usable to fill the CLI's `repeat_comparisons` records."""
    required = {"comparison_id", "attempt_id", "mode", "expected_input_digest",
                "observed_input_digest", "equal", "evidence_state", "source_revision_ids",
                "metrics_digest", "created_at", "first_difference"}

    equal_outcome = compare_replay_projections(_projection(), _projection())
    different_outcome = compare_replay_projections(_projection("cand-1"), _projection("cand-2"))
    refusal_outcome = compare_replay_projections(_projection(), None)

    record = {
        "comparison_id": "comparison-1", "attempt_id": "attempt-1", "mode": "frozen-index",
        "expected_input_digest": "a" * 64, "observed_input_digest": "a" * 64,
        "equal": equal_outcome.equal, "evidence_state": equal_outcome.evidence_state,
        "source_revision_ids": ["rev-1"], "metrics_digest": "e" * 64,
        "created_at": "1970-01-01T00:00:00Z", "first_difference": equal_outcome.first_difference,
    }
    assert set(record) == required
    # The CLI record writes `first_difference` as a JSON value; a measured
    # difference must carry a real path and an equality must carry null.
    assert record["first_difference"] is None
    assert different_outcome.first_difference is not None

    # A measured difference must be recordable without conflating it with a refusal.
    assert different_outcome.equal is False
    assert isinstance(different_outcome.first_difference, str)
    assert refusal_outcome.evidence_state != equal_outcome.evidence_state
