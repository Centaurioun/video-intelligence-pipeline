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

Lane I5 (family I-R5) extends this file with the *closure* requirements:
identity-bearing tool/runtime identity is retained by `repeat_projection`; the
tri-state outcome is sealed so an `EQUAL` cannot be forged by a literal; the new
`measure_repeat_comparison` closure re-derives both compared input identities
from persisted records instead of trusting a caller digest; and the measured
decision boundary (`decide_gate_measured`, plus `report`/`render_gate_decision`
accepting the measured outcome) is the only route on which a caller-supplied
status *string* cannot reach PASS.
"""

from __future__ import annotations

import pytest

from gate0.repeat import (
    IDENTITY_BEARING_RUNTIME_KEYS,
    OBSERVATION_ONLY_RUNTIME_KEYS,
    compare_replays,
    frozen_input_digest,
    repeat_projection,
)
from gate0.stages.report import (
    COMPARISON_NOT_PERFORMED,
    DIFFERENT,
    EQUAL,
    NOT_RUN,
    REPEAT_PROVENANCE_MEASURED,
    REPEAT_PROVENANCE_UNPROVEN,
    ReplayComparisonOutcome,
    RepeatComparisonForgeryError,
    UnmeasuredRepeatStatusError,
    compare_replay_projections,
    decide_gate,
    decide_gate_measured,
    measure_repeat_comparison,
    report,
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


# =========================================================================
# Lane I5 (I-R5): identity-bearing tool identity, sealed measured outcomes,
# the re-deriving closure API, and the provenance-carrying decision boundary.
# =========================================================================

_DECLARED_RUNTIME_IDENTITY = frozenset({
    # Exactly the declared `$defs.runtime` fields of schemas/gate0/run_manifest.json.
    "python_version", "os_release_digest", "runtime_executable_digest",
    "dependency_lock_digest", "config_digest", "blas_thread_control_digest",
    "tool_environment_digest",
})
_HOST_OBSERVATIONS = frozenset({"host", "rss", "thermal", "temperature", "timing", "timing_ms"})


def _record(**changes):
    """A persisted run record shaped like tests/gate0/.../test_cli_repeatability.py."""
    record = {
        "run_id": "run-1",
        "status": "REPORTED",
        "source_revision_ids": ["rev-1"],
        "sample_manifest_digest": "b" * 64,
        "representation_digests": ["c" * 64],
        "ranking_digest": "d" * 64,
        "metrics_digest": "e" * 64,
        "config_digest": "f" * 64,
        "ranked_candidates": [{"candidate_id": "cand-1", "score": 1.0, "rank": 1}],
        "runtime": {"python_version": "3.11.9", "tool_environment_digest": "1" * 64,
                    "timing_ms": 1, "host": "a"},
    }
    record["frozen_input"] = {key: record[key] for key in (
        "source_revision_ids", "sample_manifest_digest", "representation_digests",
        "ranking_digest", "metrics_digest", "config_digest")}
    record["frozen_input_digests"] = {
        mode: frozen_input_digest(mode, record) for mode in ("frozen-index", "full-pipeline")}
    record["frozen_input_digest"] = record["frozen_input_digests"]["frozen-index"]
    record.update(changes)
    return record


class _StubMetric:
    def __init__(self, numerator: int):
        self.numerator = numerator

    def to_dict(self):
        return {"numerator": self.numerator}


class _StubResult:
    """Minimal evaluation result: decide_gate only reads `.numerator`; report digest only `.to_dict`."""

    def __init__(self, *, semantic: int = 24, paired: int = 12, family: int = 6):
        self.metrics = {
            "hit_at_10.metadata": _StubMetric(12),
            "hit_at_10.semantic": _StubMetric(semantic),
            "paired_lift.semantic_minus_metadata": _StubMetric(paired),
        }
        for name in ("APPEARANCE", "VISIBLE_ACTION", "INTERACTION",
                     "SCENE_COMPOSITION_CAMERA_MOVEMENT"):
            self.metrics[f"family_hit_at_10.semantic.{name.lower()}"] = _StubMetric(family)


# --- A: identity-bearing runtime/tool identity vs pure host observation ----

def test_identity_and_observation_runtime_vocabularies_are_explicit_and_disjoint():
    assert IDENTITY_BEARING_RUNTIME_KEYS == _DECLARED_RUNTIME_IDENTITY
    assert _HOST_OBSERVATIONS <= OBSERVATION_ONLY_RUNTIME_KEYS
    assert not (IDENTITY_BEARING_RUNTIME_KEYS & OBSERVATION_ONLY_RUNTIME_KEYS)
    # "runtime" itself is a container of declared identity, never an observation.
    assert "runtime" not in OBSERVATION_ONLY_RUNTIME_KEYS
    assert "runtime" not in IDENTITY_BEARING_RUNTIME_KEYS


def test_identity_runtime_keys_are_bound_to_the_declared_schema_definition():
    """The split is the schema's declared `$defs.runtime`, not an ad-hoc list.

    A schema change that introduces (or removes) a declared runtime identity
    field must force this projection split to be revisited rather than silently
    dropping tool identity again.
    """
    import json
    from pathlib import Path

    schema = json.loads((Path(__file__).resolve().parents[3] / "schemas/gate0/run_manifest.json")
                        .read_text(encoding="utf-8"))
    runtime = schema["$defs"]["runtime"]

    assert set(runtime["required"]) == set(IDENTITY_BEARING_RUNTIME_KEYS)
    assert set(runtime["properties"]) == set(IDENTITY_BEARING_RUNTIME_KEYS)
    assert set(OBSERVATION_ONLY_RUNTIME_KEYS).isdisjoint(runtime["properties"])


def test_tool_environment_digest_difference_is_different_not_equal():
    """Two replays differing only in tool identity must NOT compare equal."""
    left = {"candidate_id": "c",
            "runtime": {"tool_environment_digest": "a" * 64, "timing_ms": 1,
                        "python_version": "3.11.9"}}
    right = {"candidate_id": "c",
             "runtime": {"tool_environment_digest": "b" * 64, "timing_ms": 1,
                         "python_version": "3.11.9"}}

    assert repeat_projection(left) != repeat_projection(right)
    assert repeat_projection(left)["runtime"]["tool_environment_digest"] == "a" * 64
    assert compare_replays(left, right).equal is False

    outcome = compare_replay_projections(left, right)
    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference is not None
    assert "tool_environment_digest" in outcome.first_difference


def test_timing_rss_thermal_and_host_are_excluded_observations():
    """Host observations may differ; they must not fabricate a difference."""
    left = {"candidate_id": "c",
            "runtime": {"tool_environment_digest": "a" * 64, "timing_ms": 1, "rss": 10,
                        "thermal": "warm", "temperature": 41, "host": "a"}}
    right = {"candidate_id": "c",
             "runtime": {"tool_environment_digest": "a" * 64, "timing_ms": 99, "rss": 999,
                         "thermal": "cool", "temperature": 22, "host": "b"}}

    assert repeat_projection(left) == repeat_projection(right)
    assert compare_replays(left, right).equal is True

    outcome = compare_replay_projections(left, right)
    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.compared is True


# --- B: the outcome cannot be forged by a literal --------------------------

def test_equal_outcome_carries_measured_evidence():
    outcome = compare_replay_projections(_projection(), _projection())

    assert outcome.state == EQUAL
    assert outcome.evidence is not None
    assert outcome.evidence.compared is True
    assert outcome.evidence.expected_present is True
    assert outcome.evidence.observed_present is True
    assert outcome.evidence.expected_projection_digest == outcome.evidence.observed_projection_digest
    assert len(outcome.evidence.expected_projection_digest) == 64
    assert len(outcome.evidence.observed_projection_digest) == 64


def test_different_outcome_carries_the_digests_it_actually_compared():
    outcome = compare_replay_projections(_projection("cand-1"), _projection("cand-2"))

    assert outcome.state == DIFFERENT
    assert outcome.evidence is not None
    assert outcome.evidence.compared is True
    assert outcome.evidence.expected_projection_digest != outcome.evidence.observed_projection_digest


def test_literal_outcome_construction_is_refused_by_name():
    """A caller literal must not be able to mint an EQUAL measured outcome."""
    with pytest.raises(RepeatComparisonForgeryError):
        ReplayComparisonOutcome(state=EQUAL, equal=True, first_difference=None, reason="",
                                compared=True, evidence_state="MEASURED")

    with pytest.raises(RepeatComparisonForgeryError):
        ReplayComparisonOutcome(state=EQUAL, equal=True, first_difference=None, reason="",
                                compared=True, evidence_state="MEASURED", evidence=None)


def test_absent_projection_never_yields_equal():
    for left, right in ((None, None), (None, _projection()), (_projection(), None)):
        outcome = compare_replay_projections(left, right)
        assert outcome.state == COMPARISON_NOT_PERFORMED
        assert outcome.equal is None
        assert outcome.compared is False
        assert outcome.equal is not True
        assert outcome.reason


# --- C: the re-deriving closure API ---------------------------------------

def test_closure_api_measures_equal_from_two_persisted_records():
    record = _record()
    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=record, observed_record=_record())

    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.compared is True
    assert outcome.evidence is not None
    derived = frozen_input_digest("frozen-index", record)
    assert outcome.evidence.expected_input_digest == derived
    assert outcome.evidence.observed_input_digest == derived
    assert outcome.evidence.expected_projection_digest == outcome.evidence.observed_projection_digest


def test_closure_api_absent_record_is_a_named_refusal_never_equal():
    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=None, observed_record=None)

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.compared is False
    assert outcome.equal is not True
    assert outcome.reason


def test_closure_api_rejects_a_tampered_frozen_input():
    clean = _record()
    tampered = _record()
    tampered["frozen_input"] = {**tampered["frozen_input"], "source_revision_ids": ["tampered"]}

    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=clean, observed_record=tampered)

    assert outcome.state in {DIFFERENT, COMPARISON_NOT_PERFORMED}
    assert outcome.equal is not True
    assert outcome.state != EQUAL


def test_closure_api_rejects_a_self_inconsistent_record():
    """Declared top-level identity must agree with the persisted frozen_input bytes."""
    clean = _record()
    declared_only_tamper = _record(source_revision_ids=["tampered"])

    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=declared_only_tamper,
                                        observed_record=clean)

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference is not None


def test_closure_api_measures_the_callers_claimed_digest_and_never_trusts_it():
    clean = _record()
    rederived = frozen_input_digest("frozen-index", clean)

    # The honest claim agrees with the re-derived identity.
    agreed = measure_repeat_comparison(mode="frozen-index", expected_record=clean,
                                       observed_record=_record(), claimed_input_digest=rederived)
    assert agreed.state == EQUAL
    assert agreed.evidence.claimed_input_digest == rederived
    assert agreed.evidence.observed_input_digest == rederived

    # A literal claim that disagrees with the persisted bytes cannot force EQUAL.
    forged = measure_repeat_comparison(mode="frozen-index", expected_record=clean,
                                       observed_record=_record(), claimed_input_digest="0" * 64)
    assert forged.state == DIFFERENT
    assert forged.equal is False
    assert forged.equal is not True


# --- D: the provenance-carrying decision boundary --------------------------

def test_bare_status_string_is_refused_by_the_measured_decision_boundary():
    result = _StubResult()

    # The pure reducer is the legacy pinned form; the *measured boundary* is
    # what refuses an assertion with no measured comparison behind it.
    assert decide_gate(result, validity="VALID", policy_status="ALLOW",
                       repeat_status="EQUAL") == "PASS"
    with pytest.raises(UnmeasuredRepeatStatusError):
        decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                             repeat_comparison="EQUAL")
    with pytest.raises(UnmeasuredRepeatStatusError):
        decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                             repeat_comparison="PASS")


def test_measured_equal_outcome_is_the_only_measured_route_to_pass():
    outcome = compare_replay_projections(_projection(), _projection())
    assert outcome.state == EQUAL

    result = _StubResult()
    assert decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                                repeat_comparison=outcome) == "PASS"


def test_measured_different_outcome_cannot_reach_pass():
    outcome = compare_replay_projections(_projection("cand-1"), _projection("cand-2"))
    assert outcome.state == DIFFERENT

    result = _StubResult()
    decision = decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                                    repeat_comparison=outcome)
    assert decision != "PASS"
    assert decision == "INVALID_PROTOCOL"


def test_unperformed_comparison_stays_not_run_at_the_boundary():
    outcome = compare_replay_projections(_projection(), None)
    assert outcome.state == COMPARISON_NOT_PERFORMED

    result = _StubResult()
    decision = decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                                    repeat_comparison=outcome)
    assert decision == NOT_RUN
    assert decision != "PASS"


def test_report_publisher_records_provenance_and_only_a_measured_equal_passes():
    measured = compare_replay_projections(_projection(), _projection())
    result = _StubResult()

    proved = report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1",),
                    validity="VALID", policy_status="ALLOW", repeat_status=measured)
    assert proved.gate_decision == "PASS"
    assert proved.repeat_provenance == REPEAT_PROVENANCE_MEASURED

    unproved = report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1",),
                      validity="VALID", policy_status="ALLOW", repeat_status="EQUAL")
    assert unproved.repeat_provenance == REPEAT_PROVENANCE_UNPROVEN


def test_report_publisher_accepts_the_measured_object_and_refuses_different():
    different = compare_replay_projections(_projection("cand-1"), _projection("cand-2"))
    result = _StubResult()

    projection = report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1",),
                        validity="VALID", policy_status="ALLOW", repeat_status=different)

    assert projection.gate_decision != "PASS"
    assert projection.repeat_provenance == REPEAT_PROVENANCE_MEASURED
