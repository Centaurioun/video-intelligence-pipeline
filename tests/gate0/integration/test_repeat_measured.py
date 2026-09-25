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

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate0.repeat import (
    IDENTITY_BEARING_RUNTIME_KEYS,
    OBSERVATION_ONLY_RUNTIME_KEYS,
    compare_replays,
    frozen_input_digest,
    repeat_identity_projection,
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
    """SUPERSEDED (R7 DEFECT 4): the record route can no longer measure EQUAL.

    Old expectation: `measure_repeat_comparison(expected_record=..., observed_record=...)`
    returned MEASURED EQUAL for two *independent copies of the same bytes*.
    The owner-approved architecture states that "the same bytes copied to
    another path are NOT independent repeat provenance" (C2_DESIGN section 6.1:
    MEASURED_EQUAL requires DISTINCT_REPEAT_ATTEMPT_OBSERVATION). The record
    route therefore remains only a projection/pre-condition helper and now
    refuses with the named REPEAT_OBSERVATIONS_NOT_INDEPENDENT refusal. The
    MEASURED EQUAL it used to pin is preserved on the observation route in
    `test_byte_identical_projections_with_distinct_attempts_are_measured_equal`.
    """
    record = _record()
    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=record, observed_record=_record())

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.equal is not True
    assert outcome.compared is False
    assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"
    assert outcome.evidence is not None
    derived = frozen_input_digest("frozen-index", record)
    # The refusal still carries the honestly re-derived identities it did not
    # compare, so nothing about the record projection is hidden.
    assert outcome.evidence.expected_input_digest == derived
    assert outcome.evidence.observed_input_digest == derived
    assert outcome.evidence.expected_projection_digest == outcome.evidence.observed_projection_digest


def test_record_route_alone_can_never_measure_equal():
    """R7 DEFECT 4: no record-route shape may reach a MEASURED EQUAL.

    Every combination that used to be able to reach EQUAL through the record
    route -- the same object twice, two equal copies, two independently
    constructed equal records -- must refuse, because a persisted record is
    not a repeat-attempt observation.
    """
    record = _record()
    for left, right in ((record, record), (dict(record), dict(record)),
                        (_record(), _record())):
        outcome = measure_repeat_comparison(mode="frozen-index",
                                            expected_record=left, observed_record=right)
        assert outcome.state == COMPARISON_NOT_PERFORMED
        assert outcome.equal is None
        assert outcome.compared is False
        assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"


def test_record_route_still_reports_a_genuine_pre_condition_difference():
    """A record whose declared identity disagrees with its bytes stays honest.

    The refusal above is about INDEPENDENCE, not about suppressing detectable
    disagreement: a self-inconsistent persisted record is still a named
    DIFFERENT pre-condition result, because reporting DIFFERENT is fail-closed
    (it can never reach PASS) while silently refusing it would hide a real
    defect. EQUAL is the only outcome the record route may not produce.
    """
    clean = _record()
    declared_only_tamper = _record(source_revision_ids=["tampered"])

    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=declared_only_tamper,
                                        observed_record=clean)

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference == "$.source_revision_ids"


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
    """Declared top-level identity must agree with the persisted frozen_input bytes.

    SUPERSEDED (R7 DEFECT 4) by
    `test_record_route_still_reports_a_genuine_pre_condition_difference`, which
    pins the same MEASURED DIFFERENT pre-condition result alongside the new
    refusal-route test. The assertion strength is unchanged; only the
    duplicate was folded into the two explicit record-route contract tests, so
    that the record route's remaining DIFFERENT behaviour and its new
    never-EQUAL behaviour are each asserted once, by name.
    """
    clean = _record()
    declared_only_tamper = _record(source_revision_ids=["tampered"])

    outcome = measure_repeat_comparison(mode="frozen-index",
                                        expected_record=declared_only_tamper,
                                        observed_record=clean)

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference is not None
    assert outcome.state != EQUAL


def test_closure_api_measures_the_callers_claimed_digest_and_never_trusts_it():
    """SUPERSEDED (R7 DEFECT 4): the record route measures no equality at all.

    Old expectation: an honest `claimed_input_digest` agreeing with the
    re-derived record identity returned MEASURED EQUAL. That EQUAL came from two
    copies of one persisted record, which the approved architecture rejects.
    The property this test exists for -- a caller claim can never be trusted or
    force equality -- is preserved and strengthened: the honest claim now
    refuses (nothing about a record can establish independence), and a forged
    claim refuses too. The measured claimed-digest path is pinned on the
    observation route in
    `test_cli_cannot_forge_equal_with_a_matching_digest_argument_alone`.
    """
    clean = _record()
    rederived = frozen_input_digest("frozen-index", clean)

    # The honest claim agrees with the re-derived identity -- and still refuses,
    # because a persisted record is not a repeat-attempt observation.
    agreed = measure_repeat_comparison(mode="frozen-index", expected_record=clean,
                                       observed_record=_record(), claimed_input_digest=rederived)
    assert agreed.state == COMPARISON_NOT_PERFORMED
    assert agreed.equal is None
    assert agreed.equal is not True
    assert agreed.evidence.claimed_input_digest == rederived
    assert agreed.evidence.observed_input_digest == rederived

    # A literal claim that disagrees with the persisted bytes is not trusted.
    forged = measure_repeat_comparison(mode="frozen-index", expected_record=clean,
                                       observed_record=_record(), claimed_input_digest="0" * 64)
    assert forged.state != EQUAL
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


# =========================================================================
# Lane I5b (I-R5 completion): the PRODUCTION CLI path is measured.
#
# The tests below drive the real `python -m gate0.cli repeat ...` process. On
# the pre-I5b code every refusal below was collapsed into the literal
# `"equal": true` record, so they document the forgery the wiring removes:
#
#   HOLE 1  `comparison["equal"] = True` on a replay whose persisted input
#           identity did not match the caller's claimed identity, returning 0.
#   HOLE 2  the return-0 short-circuit over a stored `equal: true` record, so a
#           persisted assertion was trusted instead of re-measured.
#   HOLE 3  `observed_input_digest` echoed `--frozen-input-digest` verbatim
#           rather than re-deriving it from the persisted frozen_input bytes.
# =========================================================================

import json
import os
import subprocess
import sys
from pathlib import Path

from gate0.repeat import REPEAT_IDENTITY_KEYS

_REPO_ROOT = Path(__file__).resolve().parents[3]

_MANIFEST_BASE = {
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


def _cli_manifest(*, revision_ids=("rev-1",), candidates=None, frozen_mode=None, **changes) -> dict:
    """A self-consistent persisted run record, exactly as the CLI reads it.

    ``frozen_mode`` is stashed inside the persisted ``frozen_input`` provenance
    record *before* the digests are computed, so it is the mode the record's
    identity actually binds.
    """
    manifest = json.loads(json.dumps(_MANIFEST_BASE))
    manifest["source_revision_ids"] = list(revision_ids)
    if candidates is not None:
        manifest["ranked_candidates"] = candidates
    manifest["frozen_input"] = {key: manifest[key] for key in (
        "source_revision_ids", "sample_manifest_digest", "representation_digests",
        "ranking_digest", "metrics_digest", "config_digest")}
    if frozen_mode is not None:
        manifest["frozen_input"]["mode"] = frozen_mode
    manifest["frozen_input_digests"] = {
        name: frozen_input_digest(name, manifest) for name in ("frozen-index", "full-pipeline")
        if frozen_mode in (None, name)}
    manifest["frozen_input_digest"] = manifest["frozen_input_digests"].get(
        "frozen-index", "0" * 64)
    manifest.update(changes)
    return manifest


def _persist(tmp_path: Path, manifest: dict) -> Path:
    run = tmp_path / "out" / "run-1"
    run.mkdir(parents=True, exist_ok=True)
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run


def _repeat_cli(run: Path, digest: str, *, mode: str = "frozen-index") -> subprocess.CompletedProcess:
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(run.parents[1]),
               "--output-root", str(run.parent), "--run-id", "run-1", "--mode", mode,
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    # Same bootstrap as tests/gate0/conftest.py: prepend this worktree's src/.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(_REPO_ROOT / "src"), *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]])}
    return subprocess.run(command, cwd=_REPO_ROOT, text=True, capture_output=True, env=env)


def _emit(result: subprocess.CompletedProcess) -> dict:
    assert result.stdout.strip(), (result.returncode, result.stdout, result.stderr)
    return json.loads(result.stdout)


def _records(run: Path) -> dict:
    return json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))


def _appended(run: Path) -> bool:
    """True when the CLI persisted any comparison/attempt/transition evidence."""
    record = _records(run)
    return bool(record.get("repeat_comparisons") or record.get("attempts")
                or record.get("stage_transitions"))


def _forged_equal(result: subprocess.CompletedProcess) -> bool:
    """The pre-repair forgery shape: rc 0 / status EQUAL / literal equal:true."""
    if result.returncode != 0:
        return False
    try:
        payload = json.loads(result.stdout)
    except (ValueError, TypeError):
        return False
    return payload.get("status") == "EQUAL" and payload.get("equal") is True


# --- C1: a genuinely identical measured replay -----------------------------

def test_cli_equal_replay_cannot_measure_equal_from_one_persisted_record(tmp_path):
    """SUPERSEDED (Root-I final closure, APPROACH_A).

    This test previously pinned the V3-002 behaviour the owner-approved
    architecture rejects: the production CLI read one persisted record twice and
    emitted rc 0 / MEASURED EQUAL from it. Production has no authorized
    executor, so even a clean, self-consistent record now fails closed by name
    and appends nothing. The re-derived-identity and MEASURED-evidence claims
    this test pinned are preserved below on the only route that can attest
    them: two independently identified observations.
    """
    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    rederived = frozen_input_digest("frozen-index", manifest)

    result = _repeat_cli(run, rederived)

    assert result.returncode == 20, result.stdout
    payload = _emit(result)
    assert payload["status"] == COMPARISON_NOT_PERFORMED
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    assert "repeat_comparisons" not in _records(run)

    from gate0.repeat import build_repeat_observation

    produced = json.loads(json.dumps(manifest))
    produced["runtime"] = {**produced["runtime"], "timing_ms": 999}
    measured = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=rederived, produced_record=manifest),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=frozen_input_digest("frozen-index", produced),
            produced_record=produced),
        claimed_input_digest=rederived)
    assert measured.state == EQUAL
    assert measured.equal is True
    assert measured.evidence.expected_input_digest == rederived
    assert measured.evidence.observed_input_digest == rederived
    assert measured.evidence.first_difference is None
    assert measured.evidence.expected_attempt_id == "predecessor:run-1"
    assert measured.evidence.observed_attempt_id == "attempt-1"


# --- C2: a tampered persisted identity never yields EQUAL ------------------

def test_cli_tampered_frozen_input_is_refused_and_appends_nothing(tmp_path):
    clean = _cli_manifest()
    clean_digest = clean["frozen_input_digest"]
    # The attack: rewrite the persisted frozen_input identity bytes and
    # recompute the record's OWN digest claims so they agree with the rewritten
    # bytes, then pass that recomputed digest. The declared top-level identity
    # still names the original artifacts, so the record is self-inconsistent:
    # re-derived bytes never substitute for the declared identity.
    tampered = json.loads(json.dumps(clean))
    tampered["frozen_input"]["source_revision_ids"] = ["TAMPERED-frozen-input-bytes"]
    tampered["frozen_input_digests"] = {
        name: frozen_input_digest(name, tampered) for name in ("frozen-index", "full-pipeline")}
    tampered["frozen_input_digest"] = tampered["frozen_input_digests"]["frozen-index"]
    forged = tampered["frozen_input_digest"]
    assert forged != clean_digest
    assert tampered["source_revision_ids"] == clean["source_revision_ids"]
    run = _persist(tmp_path, tampered)

    result = _repeat_cli(run, forged)

    assert not _forged_equal(result), f"the tampered replay was recorded equal: {result.stdout}"
    assert result.returncode != 0
    assert not _appended(run)
    refused = measure_repeat_comparison(mode="frozen-index", expected_record=tampered,
                                        observed_record=tampered, claimed_input_digest=forged)
    assert refused.state == DIFFERENT
    assert refused.first_difference == "$.source_revision_ids"


def test_cli_declared_identity_vs_persisted_bytes_is_refused(tmp_path):
    """Declared top-level identity that disagrees with the persisted bytes fails."""
    manifest = _cli_manifest()
    persisted_digest = frozen_input_digest("frozen-index", manifest)
    manifest["source_revision_ids"] = ["declared-but-not-persisted"]
    run = _persist(tmp_path, manifest)

    result = _repeat_cli(run, persisted_digest)

    assert not _forged_equal(result), f"a self-inconsistent record was recorded equal: {result.stdout}"
    assert result.returncode != 0
    assert not _appended(run)
    # The same record is refused by the closure with a named declared-vs-
    # persisted difference: the CLI does not get to decide this locally.
    refused = measure_repeat_comparison(mode="frozen-index", expected_record=manifest,
                                        observed_record=manifest,
                                        claimed_input_digest=persisted_digest)
    assert refused.state == DIFFERENT
    assert refused.equal is False
    assert refused.first_difference == "$.source_revision_ids"


def test_cli_differing_observed_replay_is_different_with_first_difference(tmp_path):
    """A predecessor whose persisted mode claim drifted is refused by name.

    SUPERSEDED by the final architecture: the record's persisted mode claim no
    longer matches the identity its bytes carry, so it is a self-inconsistent
    predecessor. That is a named pre-condition refusal, never a measured
    comparison of the record against a fresh read of itself.
    """
    clean = _cli_manifest()
    run = _persist(tmp_path, clean)
    drifted = json.loads(json.dumps(clean))
    drifted["frozen_input_digests"]["frozen-index"] = "d" * 64  # stale bytes claim
    (run / "run_manifest.json").write_text(json.dumps(drifted), encoding="utf-8")
    rederived = frozen_input_digest("frozen-index", drifted)

    result = _repeat_cli(run, clean["frozen_input_digest"])

    assert result.returncode != 0
    payload = _emit(result)
    # SUPERSEDED: the stale mode claim makes the predecessor self-inconsistent,
    # which is a named pre-condition refusal, not a measured DIFFERENT produced
    # by comparing the manifest with a fresh read of itself.
    assert payload["status"] == COMPARISON_NOT_PERFORMED
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_PREDECESSOR_INCONSISTENT"
    # The refusal must not echo a caller digest as an observed identity.
    assert payload.get("observed_input_digest") in (None, "")
    assert rederived != "d" * 64
    assert not _appended(run)
    assert not _appended(run)


# --- C3: a comparison that was not performed stays NOT_RUN ----------------

def test_cli_unusable_comparison_record_is_not_run_never_equal(tmp_path):
    # The persisted frozen_input declares a different mode, so its identity
    # cannot be re-derived for the mode under test: the comparison is refused.
    manifest = _cli_manifest(frozen_mode="full-pipeline")
    run = _persist(tmp_path, manifest)

    result = _repeat_cli(run, manifest["frozen_input_digests"]["full-pipeline"])

    assert result.returncode != 0
    payload = _emit(result)
    assert payload["status"] == COMPARISON_NOT_PERFORMED
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert not _appended(run)


# --- C4: no caller assertion alone can manufacture EQUAL ------------------

def test_cli_cannot_forge_equal_with_a_matching_digest_argument_alone(tmp_path):
    """A bare digest argument cannot measure EQUAL (superseded CLI expectation).

    The production CLI no longer echoes a caller digest at all: without an
    executor it refuses by name with `equal: null`, which can never be a forged
    EQUAL. The measured refusal of a forged claim is pinned on the observation
    route below.
    """
    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    rederived = frozen_input_digest("frozen-index", manifest)
    other = _cli_manifest(revision_ids=["rev-2"])
    forged = other["frozen_input_digests"]["frozen-index"]
    assert forged != rederived

    result = _repeat_cli(run, forged)

    assert not _forged_equal(result), f"a bare digest argument forged EQUAL: {result.stdout}"
    assert result.returncode != 0
    payload = _emit(result)
    assert payload["equal"] is None
    assert payload["equal"] is not True
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    assert not _appended(run)

    from gate0.repeat import build_repeat_observation

    measured = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=rederived, produced_record=manifest),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=rederived, produced_record=manifest),
        claimed_input_digest=forged)
    assert measured.state == DIFFERENT
    assert measured.equal is False
    assert measured.first_difference == "$.frozen_input_digest"
    assert measured.evidence.observed_input_digest == rederived
    assert measured.evidence.observed_input_digest != forged


def test_cli_persisted_equal_true_record_is_never_trusted_without_an_executor(tmp_path):
    """SUPERSEDED (Root-I final closure, APPROACH_A).

    The stale record still asserts equality over the OLD bytes, but the
    production path no longer re-measures a single persisted record at all: it
    refuses by name (`equal: null`) and leaves the stored assertion untouched.
    A persisted `equal: true` is an assertion, never a measurement, and here is
    never authority either.
    """
    clean = _cli_manifest()
    clean_digest = clean["frozen_input_digest"]
    manifest = _cli_manifest(revision_ids=["TAMPERED-after-the-record"])
    manifest["repeat_comparisons"] = [{
        "comparison_id": "comparison-stale", "attempt_id": "attempt-stale",
        "mode": "frozen-index", "expected_input_digest": clean_digest,
        "observed_input_digest": clean_digest, "equal": True, "evidence_state": "MEASURED",
        "source_revision_ids": ["rev-1"], "metrics_digest": "e" * 64,
        "created_at": "1970-01-01T00:00:00Z", "first_difference": None,
        "expected_observation_id": "predecessor:run-1",
        "observed_observation_id": "attempt-stale",
        "expected_projection_digest": "0" * 64, "observed_projection_digest": "0" * 64,
    }]
    run = _persist(tmp_path, manifest)

    result = _repeat_cli(run, clean_digest)

    assert not _forged_equal(result), f"the stored record was trusted: {result.stdout}"
    assert result.returncode != 0
    payload = _emit(result)
    assert payload["equal"] is None
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    # The stored record was not rewritten or duplicated by a refused comparison.
    records = _records(run)["repeat_comparisons"]
    assert len(records) == 1 and records[0]["comparison_id"] == "comparison-stale"
    assert not _records(run).get("attempts")
    assert not _records(run).get("stage_transitions")


# --- C5: the measurement cannot be bypassed by a stored-record shortcut ----

def test_cli_stored_record_shortcut_cannot_reach_a_measured_success(tmp_path, monkeypatch):
    """SUPERSEDED (Root-I final closure, APPROACH_A).

    The old test drove the single-record production route and asserted it
    re-measured. In the approved architecture that route does not exist: a
    stored `equal: true` row grants nothing, the production path performs no
    measurement at all, and it cannot return success.
    """
    import gate0.cli as cli

    calls = []
    from gate0.stages import report as report_module

    real = report_module.measure_repeat_comparison

    def recording_measure(*args, **kwargs):
        calls.append(kwargs)
        return real(*args, **kwargs)

    monkeypatch.setattr(cli, "measure_repeat_comparison", recording_measure, raising=False)
    manifest = _cli_manifest()
    digest = manifest["frozen_input_digest"]
    manifest["repeat_comparisons"] = [{
        "comparison_id": "comparison-stale", "attempt_id": "attempt-stale",
        "mode": "frozen-index", "expected_input_digest": digest,
        "observed_input_digest": digest, "equal": True, "evidence_state": "MEASURED",
        "source_revision_ids": ["rev-1"], "metrics_digest": "e" * 64,
        "created_at": "1970-01-01T00:00:00Z", "first_difference": None,
        "expected_observation_id": "predecessor:run-1",
        "observed_observation_id": "attempt-stale",
        "expected_projection_digest": "0" * 64, "observed_projection_digest": "0" * 64,
    }]
    run = _persist(tmp_path, manifest)

    rc = cli._repeat(["--run", str(run), "--config", "config/gate0/default.json",
                      "--input-root", str(tmp_path), "--output-root", str(tmp_path / "out"),
                      "--run-id", "run-1", "--mode", "frozen-index",
                      "--predecessor-run-id", "run-1", "--frozen-input-digest", digest])

    assert rc == 20
    assert calls == [], "the production path measured instead of refusing"
    # The stored record is neither replaced nor duplicated by a refusal.
    assert len(_records(run)["repeat_comparisons"]) == 1
    assert not _records(run).get("attempts")
    assert not _records(run).get("stage_transitions")


def test_cli_measured_outcome_is_not_a_literal_assignment(tmp_path, monkeypatch):
    """SUPERSEDED (Root-I final closure, APPROACH_A): re-driven through the seam.

    The old test asserted rc 0 on the single-record production route. The
    property it pinned -- the emitted equality follows the SEALED measured
    outcome of two independent observations, not a literal -- is preserved by
    driving the same in-process boundary with an injected honest executor.
    """
    import gate0.cli as cli

    seen = {}
    from gate0.stages import report as report_module
    real = report_module.measure_repeat_comparison

    def observe_measure(**kwargs):
        outcome = real(**kwargs)
        seen["state"] = outcome.state
        seen["evidence"] = outcome.evidence
        return outcome

    monkeypatch.setattr(cli, "measure_repeat_comparison", observe_measure, raising=False)
    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)

    def honest_executor(*, mode, predecessor, run_dir, config_path, input_root):
        produced = json.loads(json.dumps(predecessor))
        produced["runtime"] = {**produced.get("runtime", {}), "timing_ms": 999}
        return produced

    rc = cli._repeat(["--run", str(run), "--config", "config/gate0/default.json",
                      "--input-root", str(tmp_path), "--output-root", str(tmp_path / "out"),
                      "--run-id", "run-1", "--mode", "frozen-index",
                      "--predecessor-run-id", "run-1",
                      "--frozen-input-digest", manifest["frozen_input_digest"]],
                     repeat_executor=honest_executor)

    assert rc == 0
    assert seen["state"] == EQUAL
    # R7 DEFECT 1: the predecessor identity is an opaque id, not the
    # colon-bearing `predecessor:<run_id>` literal that violated `$defs.id`.
    assert seen["evidence"].expected_attempt_id.startswith("predecessor_")
    assert ":" not in seen["evidence"].expected_attempt_id
    assert seen["evidence"].observed_attempt_id != seen["evidence"].expected_attempt_id
    assert "ranked_candidates" in REPEAT_IDENTITY_KEYS
    record = _records(run)["repeat_comparisons"][0]
    assert record["expected_observation_id"] == seen["evidence"].expected_attempt_id
    assert record["observed_observation_id"] != record["expected_observation_id"]


# --- C6: the decision cannot reach PASS from an unmeasured status ----------

def test_gate_decision_cannot_reach_pass_from_an_unmeasured_repeat_status():
    result = _StubResult()

    # An unperformed CLI comparison maps to NOT_RUN and can never PASS.
    refusal = measure_repeat_comparison(mode="frozen-index", expected_record=None,
                                        observed_record=None)
    assert refusal.state == COMPARISON_NOT_PERFORMED
    assert report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1",),
                  validity="VALID", policy_status="ALLOW",
                  repeat_status=refusal).gate_decision == NOT_RUN

    # A measured DIFFERENT comparison blocks PASS through INVALID_PROTOCOL.
    # SUPERSEDED (R7 DEFECT 4): the record route can no longer report a
    # candidate-level measured difference, so the blocking DIFFERENT is pinned
    # on the observation route, where a genuinely independent `ranked_candidates`
    # mutation is measured.
    from gate0.repeat import build_repeat_observation

    predecessor_record = _record()
    mutated_record = _record(
        ranked_candidates=[{"candidate_id": "cand-999", "score": 1.0, "rank": 1}])
    different = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            produced_record=predecessor_record),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            produced_record=mutated_record))
    assert different.state == DIFFERENT
    assert report(result, run_id="run-1", authority="owner", reviewers=("reviewer-1",),
                  validity="VALID", policy_status="ALLOW",
                  repeat_status=different).gate_decision == "INVALID_PROTOCOL"

    # The bare-string assertion path is refused outright by the measured boundary.
    with pytest.raises(UnmeasuredRepeatStatusError):
        decide_gate_measured(result, validity="VALID", policy_status="ALLOW",
                             repeat_comparison="EQUAL")
    assert decide_gate(result, validity="VALID", policy_status="ALLOW",
                       repeat_status="EQUAL") == "PASS"


# =========================================================================
# V3-003 / V3-005 (lane R6): the repeat boundary refuses by name and emits its
# measured refusal projection instead of a traceback or a silent exit.
# =========================================================================

@pytest.mark.parametrize("value", [[], "text", 5], ids=["list", "string", "integer"])
def test_cli_non_object_manifest_is_refused_without_a_traceback(tmp_path, value):
    """Valid JSON that is not an object must be the normal rc-20 refusal."""
    run = tmp_path / "out" / "run-1"
    run.mkdir(parents=True, exist_ok=True)
    (run / "run_manifest.json").write_text(json.dumps(value), encoding="utf-8")

    result = _repeat_cli(run, "a" * 64)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    assert "AttributeError" not in result.stderr, result.stderr


def test_cli_invalid_json_manifest_keeps_the_normal_rc_20_refusal(tmp_path):
    """Control: the pre-existing malformed-JSON behaviour is unchanged."""
    run = tmp_path / "out" / "run-1"
    run.mkdir(parents=True, exist_ok=True)
    (run / "run_manifest.json").write_text("{not json", encoding="utf-8")

    result = _repeat_cli(run, "a" * 64)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr


def test_cli_self_inconsistent_record_emits_a_named_refusal(tmp_path):
    """SUPERSEDED by the final architecture.

    This test previously required a MEASURED DIFFERENT outcome carrying a
    `first_difference`, which is only reachable by comparing the predecessor
    manifest against a fresh read of that same file. The owner-approved design
    forbids same-record self-comparison as a measured repeat, so a predecessor
    whose own declared identity disagrees with its persisted bytes is now a
    PRE-CONDITION failure, refused by name before any comparison is claimed.
    """
    manifest = _cli_manifest()
    persisted_digest = frozen_input_digest("frozen-index", manifest)
    manifest["source_revision_ids"] = ["declared-but-not-persisted"]
    run = _persist(tmp_path, manifest)

    result = _repeat_cli(run, persisted_digest)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert result.stdout.strip(), "the refusal projection was discarded"
    payload = _emit(result)
    assert payload["status"] == COMPARISON_NOT_PERFORMED
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_PREDECESSOR_INCONSISTENT"
    assert not _appended(run)


# ======================================================================
# R7 DEFECT 1 + DEFECT 2: a real CLI-produced repeat row must satisfy its
# own registered schema, and a hand-forged sealed row may not substitute
# for an independent repeat-attempt OBSERVATION.
# ======================================================================

_REPEAT_ROW_SCHEMA: dict | None = None
_VERIFIER_MODULE = None


def _repeat_row_schema() -> dict:
    """`$defs.repeat` with `$defs` kept, so its local `$ref`s still resolve."""
    global _REPEAT_ROW_SCHEMA
    if _REPEAT_ROW_SCHEMA is None:
        schema = json.loads((_REPO_ROOT / "schemas/gate0/run_manifest.json").read_text(encoding="utf-8"))
        _REPEAT_ROW_SCHEMA = {"$defs": schema["$defs"], **schema["$defs"]["repeat"]}
    return _REPEAT_ROW_SCHEMA


def _embedded_validator():
    """The verifier's own stdlib-only JSON-Schema subset validator."""
    global _VERIFIER_MODULE
    if _VERIFIER_MODULE is None:
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "gate0_verifier_for_repeat_rows", _REPO_ROOT / "scripts" / "verify-gate0.py")
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _VERIFIER_MODULE = module
    return _VERIFIER_MODULE


def _honest_executor(*, mode, predecessor, run_dir, config_path, input_root):
    """An honest independent repeat attempt: identity unchanged."""
    produced = json.loads(json.dumps(predecessor))
    produced["runtime"] = {**produced.get("runtime", {}), "timing_ms": 999}
    return produced


def _repeat_argv(run: Path, tmp_path: Path, digest: str, *, mode: str = "frozen-index") -> list[str]:
    return ["--run", str(run), "--config", "config/gate0/default.json",
            "--input-root", str(tmp_path), "--output-root", str(tmp_path / "out"),
            "--run-id", "run-1", "--mode", mode, "--predecessor-run-id", "run-1",
            "--frozen-input-digest", digest]


def test_cli_produced_repeat_row_validates_against_its_own_registered_schema(tmp_path):
    """R7 DEFECT 1: the produced repeat row must satisfy `$defs.repeat`.

    The candidate emitted `expected_observation_id = "predecessor:<run_id>"`,
    which contains a colon and violates `$defs.id`
    (`^[a-z0-9][a-z0-9_-]{0,127}$`). No test validated a PRODUCED row, so the
    drift survived the suite and bare `--schemas`. The row is now built from a
    real CLI invocation with an injected honest executor and validated against
    the registered schema with the repository's own embedded validator.
    """
    import gate0.cli as cli

    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    argv = _repeat_argv(run, tmp_path, manifest["frozen_input_digest"])

    rc = cli._repeat(argv, repeat_executor=_honest_executor)
    assert rc == 0

    rows = _records(run)["repeat_comparisons"]
    assert len(rows) == 1
    row = rows[0]
    errors = _embedded_validator().validate_instance(row, _repeat_row_schema())
    assert errors == [], errors
    # The opaque identity stays deterministic and colon-free, and the two
    # provenance identities remain distinct.
    assert ":" not in row["expected_observation_id"]
    assert row["expected_observation_id"] != row["observed_observation_id"]
    assert row["observed_observation_id"] == row["attempt_id"]
    assert all(char in "abcdefghijklmnopqrstuvwxyz0123456789_-"
               for char in row["expected_observation_id"])

    # Re-running the same sealed request keeps the SAME identifier (mode-scoped
    # idempotency is keyed by predecessor identity, not by the sealed row).
    invocations = []

    def counting(**kwargs):
        invocations.append(kwargs["mode"])
        return _honest_executor(**kwargs)

    assert cli._repeat(argv, repeat_executor=counting) == 0
    assert invocations == [], "the sealed repeat was re-executed"
    assert _records(run)["repeat_comparisons"] == rows


def test_predecessor_identity_is_opaque_and_deterministic_across_real_cli_processes(tmp_path):
    """A real `python -m gate0.cli repeat` with an injected executor (subprocess).

    The row is produced by an actual CLI process, so the pin covers the whole
    production emit path (`python -m gate0.cli`) and not just the in-process
    helper.
    """
    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    digest = manifest["frozen_input_digest"]
    harness = tmp_path / "inject_executor_cli.py"
    harness.write_text(
        "import json, sys\n"
        "from gate0 import cli\n"
        "def honest(*, mode, predecessor, run_dir, config_path, input_root):\n"
        "    produced = json.loads(json.dumps(predecessor))\n"
        "    produced['runtime'] = {**produced.get('runtime', {}), 'timing_ms': 999}\n"
        "    return produced\n"
        "raise SystemExit(cli._repeat(sys.argv[1:], repeat_executor=honest))\n",
        encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(_REPO_ROOT / "src"),
         *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]])}
    result = subprocess.run(
        [sys.executable, str(harness), *_repeat_argv(run, tmp_path, digest)],
        cwd=_REPO_ROOT, text=True, capture_output=True, env=env)

    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    row = _records(run)["repeat_comparisons"][0]
    assert _embedded_validator().validate_instance(row, _repeat_row_schema()) == []
    assert row["expected_observation_id"].startswith("predecessor_")
    assert row["expected_observation_id"] not in (f"predecessor:run-1", row["observed_observation_id"])


def _forged_sealed_row(manifest: dict) -> dict:
    """A hand-forged row plus attempt: internally consistent, never observed.

    It claims the predecessor's own recomputable baseline as both projection
    digests and names a SUCCEEDED repeat attempt -- but no repeat-attempt
    OBSERVATION was ever produced for it.
    """
    digest = manifest["frozen_input_digest"]
    baseline = digest_bytes(canonical_bytes(repeat_identity_projection(manifest)))
    forged_attempt_id = "attempt_forged00000000000000000000000"
    manifest["attempts"] = [{
        "attempt_id": forged_attempt_id, "run_id": "run-1", "stage": "repeat",
        "idempotency_key": "a" * 64, "input_digest": digest,
        "config_digest": manifest["config_digest"],
        "started_at": "1970-01-01T00:00:00Z", "exit_code": 0, "stage_status": "SUCCEEDED",
        "output_artifact_refs": [], "failure_refs": [],
        "tool_environment_digest": manifest["runtime"]["tool_environment_digest"],
    }]
    manifest["repeat_comparisons"] = [{
        "comparison_id": "comparison_forged", "attempt_id": forged_attempt_id,
        "mode": "frozen-index", "expected_input_digest": digest,
        "observed_input_digest": digest, "equal": True, "evidence_state": "MEASURED",
        "source_revision_ids": ["rev-1"], "metrics_digest": "e" * 64,
        "created_at": "1970-01-01T00:00:00Z", "first_difference": None,
        "expected_observation_id": "predecessor_run_1",
        "observed_observation_id": forged_attempt_id,
        "expected_projection_digest": baseline, "observed_projection_digest": baseline,
    }]
    return manifest


def test_cli_forged_sealed_row_without_a_persisted_observation_is_refused(tmp_path, capsys):
    """R7 DEFECT 2: a sealed row is not authority without a persisted observation.

    Falsification verified that a hand-forged manifest with ZERO prior runs
    returned rc 0 / status EQUAL / evidence_state MEASURED with ZERO executor
    calls: the row's projection digests merely equalled the predecessor's OWN
    recomputable baseline and its `observed_observation_id` named any SUCCEEDED
    repeat attempt. MEASURED_EQUAL requires a repeat-attempt OBSERVATION, so the
    forged row must fall through to a fresh measurement (the injected honest
    executor) instead of being returned.
    """
    import gate0.cli as cli

    manifest = _forged_sealed_row(_cli_manifest())
    assert not manifest.get("frozen_input_digests", {}).get("__observed__")
    run = _persist(tmp_path, manifest)
    invocations = []

    def counting(**kwargs):
        invocations.append(kwargs["mode"])
        return _honest_executor(**kwargs)

    rc = cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                     repeat_executor=counting)
    payload = json.loads(capsys.readouterr().out)

    assert invocations == ["frozen-index"], "the forged sealed row was returned without measuring"
    assert rc == 0
    assert payload["status"] == EQUAL
    # The forged row was REPLACED by a genuinely measured one.
    written = _records(run)["repeat_comparisons"]
    assert len(written) == 1
    assert written[0]["comparison_id"] != "comparison_forged"
    assert written[0]["observed_observation_id"] != "attempt_forged00000000000000000000000"
    assert _embedded_validator().validate_instance(written[0], _repeat_row_schema()) == []


def test_cli_forged_sealed_row_without_an_executor_never_returns_equal(tmp_path, capsys):
    """The forged row may not become authority even when no executor exists."""
    import gate0.cli as cli

    manifest = _forged_sealed_row(_cli_manifest())
    run = _persist(tmp_path, manifest)

    rc = cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]))
    payload = json.loads(capsys.readouterr().out)

    assert rc == 20
    assert payload["status"] == COMPARISON_NOT_PERFORMED
    assert payload["equal"] is None
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    records = _records(run)["repeat_comparisons"]
    assert len(records) == 1 and records[0]["comparison_id"] == "comparison_forged"
    assert not _records(run).get("stage_transitions")


def test_cli_genuine_sealed_row_stays_idempotent_and_is_not_re_executed(tmp_path):
    """Do NOT weaken idempotency for a GENUINE sealed row.

    A row written by a real measured repeat (with its persisted attempt-side
    observation) is still returned by a later identical request without
    invoking the executor and without appending rows.
    """
    import gate0.cli as cli

    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    argv = _repeat_argv(run, tmp_path, manifest["frozen_input_digest"])
    invocations = []

    def counting(**kwargs):
        invocations.append(kwargs["mode"])
        return _honest_executor(**kwargs)

    assert cli._repeat(argv, repeat_executor=counting) == 0
    assert invocations == ["frozen-index"]
    sealed_rows = _records(run)["repeat_comparisons"]
    sealed_attempts = _records(run)["attempts"]
    sealed_transitions = _records(run)["stage_transitions"]

    assert cli._repeat(argv, repeat_executor=counting) == 0
    assert invocations == ["frozen-index"], "the genuine sealed repeat was re-executed"
    updated = _records(run)
    assert updated["repeat_comparisons"] == sealed_rows
    assert updated["attempts"] == sealed_attempts
    assert updated["stage_transitions"] == sealed_transitions
    # The persisted attempt carries the observation identity the row is checked
    # against, so idempotency is anchored to independent provenance.
    observation_refs = [ref for ref in sealed_attempts[0]["output_artifact_refs"]
                        if ref.get("artifact_type") == "run_manifest.json"]
    assert len(observation_refs) == 1
    assert observation_refs[0]["payload_digest"] == sealed_rows[0]["observed_projection_digest"]


def test_cli_attempt_record_carries_the_observed_projection_identity(tmp_path):
    """R7 DEFECT 2: the observed projection identity is persisted on the ATTEMPT.

    The sealed-row validator must be able to compare the row against the
    attempt-side observation identity rather than the manifest's own
    recomputable baseline.
    """
    import gate0.cli as cli

    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    assert cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                       repeat_executor=_honest_executor) == 0
    records = _records(run)
    row = records["repeat_comparisons"][0]
    attempt = records["attempts"][0]

    assert attempt["stage"] == "repeat" and attempt["stage_status"] == "SUCCEEDED"
    assert attempt["attempt_id"] == row["observed_observation_id"]
    refs = [ref for ref in attempt["output_artifact_refs"]
            if ref.get("artifact_type") == "run_manifest.json"]
    assert len(refs) == 1, attempt["output_artifact_refs"]
    assert refs[0]["payload_digest"] == row["observed_projection_digest"]
    # The persisted attempt-side identity is the OBSERVED projection, so it is
    # not merely a copy of the predecessor's recomputable baseline.
    assert refs[0]["payload_digest"] == row["expected_projection_digest"]


# ======================================================================
# FINAL CLOSURE — Task 1: true two-side repeat provenance RED contract
#
# APPROACH_A = TRUE_TWO-SIDE_REPLAY_ATTEMPT + CANONICAL_PROJECTION_COMPARISON.
# MEASURED EQUAL requires a DISTINCT predecessor authority and a DISTINCT
# repeat-attempt observation. Two reads of the same persisted record are NOT
# an independent replay, so V3-002 must be closed here.
# ======================================================================


def test_same_persisted_record_cannot_be_both_sides_of_measured_repeat():
    """V3-002: a record may not be both sides of a MEASURED comparison."""
    record = _record()

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_record=record,
        observed_record=record,
        claimed_input_digest=frozen_input_digest("frozen-index", record),
    )

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.equal is not True
    assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"


def test_two_observations_of_the_same_attempt_cannot_be_measured_equal():
    """Distinct paths/objects are still the same provenance if the attempt is."""
    from gate0.repeat import build_repeat_observation

    record = _record()
    digest = frozen_input_digest("frozen-index", record)
    observation = build_repeat_observation(
        attempt_id="attempt-1",
        predecessor_run_id="run-1",
        mode="frozen-index",
        frozen_input_digest_value=digest,
        produced_record=record,
    )

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=observation,
        observed_observation=observation,
    )

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"


def test_ranked_candidates_mutation_is_detected_against_an_independent_observation():
    """`ranked_candidates` is repeat identity, not frozen input.

    The frozen-input digest is deliberately UNCHANGED by this mutation, so only
    an independent projection comparison can catch it.
    """
    from gate0.repeat import build_repeat_observation

    predecessor = _record()
    produced = _record()
    produced["ranked_candidates"] = [{"candidate_id": "tampered", "score": 1.0, "rank": 1}]
    digest = frozen_input_digest("frozen-index", predecessor)
    assert frozen_input_digest("frozen-index", produced) == digest

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=predecessor),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=produced),
    )

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference == "$.ranked_candidates[0].candidate_id"


def test_byte_identical_projections_with_distinct_attempts_are_measured_equal():
    """Honest positive control: independent provenance + identical identity."""
    from gate0.repeat import build_repeat_observation

    predecessor = _record()
    produced = _record()
    produced["runtime"] = {**produced["runtime"], "timing_ms": 999, "rss": 4096}
    digest = frozen_input_digest("frozen-index", predecessor)

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=predecessor),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=produced),
    )

    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.compared is True
    assert outcome.evidence is not None
    assert outcome.evidence.expected_attempt_id == "predecessor:run-1"
    assert outcome.evidence.observed_attempt_id == "attempt-1"


def test_tool_environment_identity_difference_is_detected_with_independent_provenance():
    from gate0.repeat import build_repeat_observation

    predecessor = _record()
    produced = _record()
    produced["runtime"] = {**produced["runtime"], "tool_environment_digest": "9" * 64}
    digest = frozen_input_digest("frozen-index", predecessor)

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=build_repeat_observation(
            attempt_id="predecessor:run-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=predecessor),
        observed_observation=build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value=digest, produced_record=produced),
    )

    assert outcome.state == DIFFERENT
    assert outcome.equal is False


def test_repeat_observation_re_derives_its_own_projection_identity():
    """A caller may not author a projection digest and have it trusted."""
    from gate0.repeat import RepeatObservation, build_repeat_observation

    record = _record()
    digest = frozen_input_digest("frozen-index", record)
    observation = build_repeat_observation(
        attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
        frozen_input_digest_value=digest, produced_record=record)

    assert len(observation.projection_digest) == 64
    forged = dict(attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
                  frozen_input_digest=digest, projection=observation.projection,
                  projection_digest="0" * 64)
    with pytest.raises(ValueError):
        RepeatObservation(**forged)


def test_repeat_observation_derives_the_frozen_input_digest_and_refuses_a_forged_one():
    """R7 DEFECT 3: the frozen-input digest is derived, never accepted.

    Falsification built two observations from ONE record with one arbitrary
    shared digest (`"0" * 64`) and measured EQUAL/MEASURED with distinct attempt
    ids: the caller digest was a free identity parameter. It is now derived from
    the produced record by `frozen_input_digest(mode, produced_record)`; a
    caller value that disagrees with the derived identity raises instead of
    silently becoming measured identity.
    """
    from gate0.repeat import build_repeat_observation

    record = _record()
    derived = frozen_input_digest("frozen-index", record)

    honest = build_repeat_observation(
        attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
        produced_record=record)
    assert honest.frozen_input_digest == derived

    with pytest.raises(ValueError):
        build_repeat_observation(
            attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value="0" * 64, produced_record=record)

    # The exact falsification shape: one record, one arbitrary shared digest,
    # two distinct attempt ids. It can no longer build an observation at all.
    with pytest.raises(ValueError):
        build_repeat_observation(
            attempt_id="attempt-a", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value="0" * 64, produced_record=record)
    with pytest.raises(ValueError):
        build_repeat_observation(
            attempt_id="attempt-b", predecessor_run_id="run-1", mode="frozen-index",
            frozen_input_digest_value="0" * 64, produced_record=record)


# ======================================================================
# FINAL CLOSURE — Task 2 Step 6: review-focus falsification of the
# provenance-bearing comparison (distinct predecessor, same attempt,
# frozen-input/claim paths, observation-only exclusions).
# ======================================================================


def _observation(record, *, attempt_id, predecessor_run_id="run-1", mode="frozen-index",
                 digest=None):
    from gate0.repeat import build_repeat_observation

    return build_repeat_observation(
        attempt_id=attempt_id, predecessor_run_id=predecessor_run_id, mode=mode,
        frozen_input_digest_value=digest or frozen_input_digest(mode, record),
        produced_record=record)


def test_distinct_predecessor_run_ids_are_a_measured_difference():
    """A repeat attempt bound to another predecessor is not the same replay."""
    predecessor = _record()
    produced = _record()

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(predecessor, attempt_id="predecessor:run-1"),
        observed_observation=_observation(produced, attempt_id="attempt-1",
                                          predecessor_run_id="run-2"),
    )

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference == "$.predecessor_run_id"
    assert outcome.evidence.expected_predecessor_run_id == "run-1"
    assert outcome.evidence.observed_predecessor_run_id == "run-2"


def test_two_distinct_observation_objects_with_the_same_attempt_are_refused():
    """Two paths/objects with one attempt identity are still one provenance.

    This is the 'same bytes copied to another path' attack: the two observation
    objects are genuinely distinct Python objects, but they carry the same
    repeat attempt identity, so no measured outcome may be minted.
    """
    record = _record()
    digest = frozen_input_digest("frozen-index", record)
    left = _observation(record, attempt_id="attempt-1", digest=digest)
    right = _observation(record, attempt_id="attempt-1", digest=digest)
    assert left is not right
    assert left.projection == right.projection

    outcome = measure_repeat_comparison(
        mode="frozen-index", expected_observation=left, observed_observation=right)

    assert outcome.state == COMPARISON_NOT_PERFORMED
    assert outcome.equal is None
    assert outcome.reason == "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"
    assert outcome.evidence.expected_attempt_id == "attempt-1"
    assert outcome.evidence.observed_attempt_id == "attempt-1"


def test_differing_frozen_input_digests_are_different_at_the_frozen_input_path():
    """The pinned first-difference path for a mode-bound frozen-input change.

    R7 DEFECT 3: the observed side's digest is no longer a caller parameter --
    it is DERIVED from the observed record, so the difference is produced by two
    records whose frozen-input identity genuinely differs.
    """
    record = _record()
    assert frozen_input_digest("frozen-index", record) != "2" * 64
    other = _record()
    other["frozen_input"] = {**other["frozen_input"], "source_revision_ids": ["rev-2"]}
    other["source_revision_ids"] = ["rev-2"]
    assert frozen_input_digest("frozen-index", other) != frozen_input_digest("frozen-index", record)

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(record, attempt_id="predecessor:run-1"),
        observed_observation=_observation(other, attempt_id="attempt-1"),
    )

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference == "$.frozen_input"


def test_claimed_input_digest_mismatch_is_different_at_the_frozen_input_digest_path():
    """The caller's claim is measured, never trusted; the path is pinned."""
    record = _record()
    digest = frozen_input_digest("frozen-index", record)

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(record, attempt_id="predecessor:run-1", digest=digest),
        observed_observation=_observation(record, attempt_id="attempt-1", digest=digest),
        claimed_input_digest="0" * 64,
    )

    assert outcome.state == DIFFERENT
    assert outcome.equal is False
    assert outcome.first_difference == "$.frozen_input_digest"
    assert outcome.evidence.claimed_input_digest == "0" * 64
    assert outcome.evidence.observed_input_digest == digest


def test_changed_host_observations_only_remain_measured_equal():
    """timing/rss/host/thermal/temperature are observations, never identity."""
    predecessor = _record()
    produced = _record()
    produced["runtime"] = {**produced["runtime"], "timing_ms": 999, "rss": 4096,
                           "host": "other-host", "thermal": "cool", "temperature": 22}

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(predecessor, attempt_id="predecessor:run-1"),
        observed_observation=_observation(produced, attempt_id="attempt-1"),
    )

    assert outcome.state == EQUAL
    assert outcome.equal is True
    assert outcome.evidence.expected_projection_digest == outcome.evidence.observed_projection_digest


def test_one_sided_observation_is_a_named_refusal():
    """Both sides must be provenance-bearing observations, never one side."""
    record = _record()
    observation = _observation(record, attempt_id="attempt-1")

    for expected, observed in ((observation, None), (None, observation),
                               (observation, {"attempt_id": "attempt-2"}), (record, observation)):
        outcome = measure_repeat_comparison(
            mode="frozen-index", expected_observation=expected, observed_observation=observed)
        assert outcome.state == COMPARISON_NOT_PERFORMED
        assert outcome.equal is None
        assert outcome.reason
        assert outcome.reason != "REPEAT_OBSERVATIONS_NOT_INDEPENDENT"


def test_repeat_observation_requires_identity_and_a_known_mode():
    from gate0.repeat import RepeatObservation

    record = _record()
    digest = frozen_input_digest("frozen-index", record)
    projection = _observation(record, attempt_id="attempt-1").projection
    projection_digest = _observation(record, attempt_id="attempt-1").projection_digest

    def forged(**changes):
        fields = dict(attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
                      frozen_input_digest=digest, projection=projection,
                      projection_digest=projection_digest)
        fields.update(changes)
        return RepeatObservation(**fields)

    with pytest.raises(ValueError, match="repeat observation identity is required"):
        forged(attempt_id="")
    with pytest.raises(ValueError, match="repeat observation identity is required"):
        forged(predecessor_run_id="")
    with pytest.raises(ValueError, match="unknown repeat mode"):
        forged(mode="approx-replay")
    with pytest.raises(ValueError):
        forged(frozen_input_digest="a" * 63)
    with pytest.raises(ValueError):
        forged(frozen_input_digest="A" * 64)


def test_repeat_executor_protocol_cannot_return_comparison_state():
    """The executor boundary returns a RECORD, never a verdict."""
    import inspect

    from gate0.repeat import RepeatExecutor

    signature = inspect.signature(RepeatExecutor.__call__)
    assert set(signature.parameters) == {"self", "mode", "predecessor", "run_dir",
                                         "config_path", "input_root"}
    for parameter in signature.parameters.values():
        if parameter.name in {"self", "mode"}:
            continue
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    annotations = {name: parameter.annotation for name, parameter in signature.parameters.items()}
    assert "equal" not in annotations
    assert "projection_digest" not in annotations


def test_candidate_score_and_order_mutations_are_independently_detected():
    """Score and candidate ORDER are repeat identity, not frozen input."""
    predecessor = _record()
    base_digest = frozen_input_digest("frozen-index", predecessor)

    scored = _record()
    scored["ranked_candidates"] = [{"candidate_id": "cand-1", "score": 0.5, "rank": 1}]
    assert frozen_input_digest("frozen-index", scored) == base_digest
    score_outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(predecessor, attempt_id="predecessor:run-1"),
        observed_observation=_observation(scored, attempt_id="attempt-1"))
    assert score_outcome.state == DIFFERENT
    assert score_outcome.first_difference == "$.ranked_candidates[0].score"

    reordered = _record()
    reordered["ranked_candidates"] = [{"candidate_id": "cand-1", "score": 1.0, "rank": 2},
                                      {"candidate_id": "cand-2", "score": 0.5, "rank": 1}]
    assert frozen_input_digest("frozen-index", reordered) == base_digest
    order_outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(predecessor, attempt_id="predecessor:run-1"),
        observed_observation=_observation(reordered, attempt_id="attempt-1"))
    assert order_outcome.state == DIFFERENT
    assert order_outcome.equal is False
    assert order_outcome.first_difference is not None


# ======================================================================
# R7 DEFECT 5: the verifier must validate PERSISTED repeat rows.
#
# `scripts/verify-gate0.py --repeat-comparison-closure` previously only
# checked the `replay.json` fixture digest, so a fabricated but internally
# consistent repeat row survived the verifier battery. The check is now
# `check_persisted_repeat_rows`, exercised here against a REAL row produced by
# the measured CLI path and against a forged one.
# ======================================================================


def test_persisted_repeat_rows_verifier_accepts_a_real_cli_produced_row(tmp_path):
    import gate0.cli as cli

    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    assert cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                       repeat_executor=_honest_executor) == 0

    verifier = _embedded_validator()
    failures = verifier.check_persisted_repeat_rows(run, _REPO_ROOT)
    assert failures == [], failures


def test_persisted_repeat_rows_verifier_rejects_a_forged_sealed_row(tmp_path):
    verifier = _embedded_validator()

    # (a) the R7 DEFECT 1 schema violation: a colon-bearing identity.
    manifest = _cli_manifest()
    manifest["repeat_comparisons"] = [{
        "comparison_id": "comparison_one", "attempt_id": "attempt_one",
        "mode": "frozen-index", "expected_input_digest": manifest["frozen_input_digest"],
        "observed_input_digest": manifest["frozen_input_digest"], "equal": True,
        "evidence_state": "MEASURED", "source_revision_ids": ["rev-1"],
        "metrics_digest": "e" * 64, "created_at": "1970-01-01T00:00:00Z",
        "first_difference": None,
        "expected_observation_id": "predecessor:run-1",
        "observed_observation_id": "attempt_one",
        "expected_projection_digest": "a" * 64, "observed_projection_digest": "a" * 64,
    }]
    run = _persist(tmp_path, manifest)
    failures = verifier.check_persisted_repeat_rows(run, _REPO_ROOT)
    assert any("expected_observation_id" in failure for failure in failures), failures

    # (b) the R7 DEFECT 2 forgery: schema-valid, MEASURED EQUAL, but no
    # persisted attempt-side observation identity.
    forged = _forged_sealed_row(_cli_manifest())
    run_forged = _persist(tmp_path / "forged", forged)
    failures = verifier.check_persisted_repeat_rows(run_forged, _REPO_ROOT)
    assert any("OBSERVATION identity" in failure for failure in failures), failures


def test_repeat_comparison_closure_flag_runs_with_and_without_a_candidate_root(tmp_path):
    import gate0.cli as cli

    produced = tmp_path / "out"
    produced.mkdir()
    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)

    def _verify(candidate_root):
        command = [sys.executable, str(_REPO_ROOT / "scripts" / "verify-gate0.py"),
                   "--repeat-comparison-closure"]
        if candidate_root is not None:
            command += ["--candidate-root", str(candidate_root)]
        return subprocess.run(command, cwd=_REPO_ROOT, text=True, capture_output=True)

    # Without a candidate root the pre-existing fixture check still passes.
    plain = _verify(None)
    assert plain.returncode == 0, plain.stdout + plain.stderr
    assert "repeat_comparison_closure=PASS" in plain.stdout

    # A root that has not yet produced a repeat row is still PASS.
    empty = _verify(run)
    assert empty.returncode == 0, empty.stdout + empty.stderr

    # A real measured row passes; a forged one refuses with exit 30.
    assert cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                       repeat_executor=_honest_executor) == 0
    good = _verify(run)
    assert good.returncode == 0, good.stdout + good.stderr

    forged_root = tmp_path / "forged-root"
    forged_root.mkdir()
    forged_run = _persist(forged_root / "out", _forged_sealed_row(_cli_manifest()))
    bad = _verify(forged_run)
    assert bad.returncode == 30, bad.stdout + bad.stderr
    assert "OBSERVATION identity" in bad.stderr, bad.stderr


# ======================================================================
# R9 DEFECT 2 / V-REPEAT-002: a MEASURED EQUAL row must be internally
# coherent. The verifier validated the row's schema shape (which permits
# `observed_input_digest != expected_input_digest` and a non-null
# `first_difference`), so a genuine sealed row whose echoed evidence was
# edited still passed `--repeat-comparison-closure`.
# ======================================================================


def test_persisted_repeat_rows_verifier_rejects_a_contradictory_measured_echo(tmp_path):
    import gate0.cli as cli

    manifest = _cli_manifest()
    run = _persist(tmp_path, manifest)
    assert cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                       repeat_executor=_honest_executor) == 0
    verifier = _embedded_validator()
    assert verifier.check_persisted_repeat_rows(run, _REPO_ROOT) == []

    # (a) an EQUAL that names a difference and echoes another input identity.
    tampered = _records(run)
    row = tampered["repeat_comparisons"][0]
    row["observed_input_digest"] = "0" * 64
    row["first_difference"] = "$.ranked_candidates[0].score"
    (run / "run_manifest.json").write_text(json.dumps(tampered), encoding="utf-8")
    failures = verifier.check_persisted_repeat_rows(run, _REPO_ROOT)
    assert failures, "a contradictory MEASURED EQUAL row passed the verifier"
    assert any("observed_input_digest" in failure or "first_difference" in failure
               for failure in failures), failures

    # (b) the two compared projection digests must agree with each other even
    # when the observed one still matches the persisted attempt-side identity.
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert cli._repeat(_repeat_argv(run, tmp_path, manifest["frozen_input_digest"]),
                       repeat_executor=_honest_executor) == 0
    split = _records(run)
    assert split["repeat_comparisons"][0]["expected_projection_digest"] == \
        split["repeat_comparisons"][0]["observed_projection_digest"]
    split["repeat_comparisons"][0]["expected_projection_digest"] = "0" * 64
    (run / "run_manifest.json").write_text(json.dumps(split), encoding="utf-8")
    failures = verifier.check_persisted_repeat_rows(run, _REPO_ROOT)
    assert failures, "a MEASURED EQUAL row with unequal projection digests passed"
    assert any("projection" in failure for failure in failures), failures


# ======================================================================
# R9 DEFECT 3 / V-REPEAT-003: `RepeatObservation` is the public type
# `measure_repeat_comparison` accepts, so its frozen-input identity must be
# SELF-VERIFYING rather than a caller-authored literal. `__post_init__` now
# re-derives the mode-bound digest from the observation's OWN projection.
# ======================================================================


def test_repeat_observation_self_verifies_its_frozen_input_identity():
    from gate0.repeat import RepeatObservation, build_repeat_observation

    record = _record()
    honest = build_repeat_observation(
        attempt_id="attempt-1", predecessor_run_id="run-1", mode="frozen-index",
        produced_record=record)
    derived = frozen_input_digest("frozen-index", record)
    assert honest.frozen_input_digest == derived
    # The canonical projection carries every frozen-input identity key, so the
    # class can and does re-derive the identity it stores.
    assert frozen_input_digest("frozen-index", honest.projection) == derived

    forged = dict(attempt_id="attempt-a", predecessor_run_id="run-1", mode="frozen-index",
                  frozen_input_digest="0" * 64, projection=honest.projection,
                  projection_digest=honest.projection_digest)
    with pytest.raises(ValueError):
        RepeatObservation(**forged)
    # The exact falsification shape: two observations of ONE record sharing one
    # fabricated identity can no longer even be constructed.
    with pytest.raises(ValueError):
        RepeatObservation(**{**forged, "attempt_id": "attempt-b"})
    # Mode binding is part of the derivation: a full-pipeline digest cannot be
    # claimed by a frozen-index observation.
    with pytest.raises(ValueError):
        RepeatObservation(**{**forged, "mode": "full-pipeline",
                             "frozen_input_digest": derived})
    # An honest echo of the re-derived value is still accepted.
    accepted = RepeatObservation(**{**forged, "frozen_input_digest": derived})
    assert accepted.frozen_input_digest == derived
