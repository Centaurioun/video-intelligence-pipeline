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
    assert seen["evidence"].expected_attempt_id == "predecessor:run-1"
    assert seen["evidence"].observed_attempt_id != seen["evidence"].expected_attempt_id
    assert "ranked_candidates" in REPEAT_IDENTITY_KEYS
    record = _records(run)["repeat_comparisons"][0]
    assert record["expected_observation_id"] == "predecessor:run-1"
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
    different = measure_repeat_comparison(
        mode="frozen-index", expected_record=_record(), observed_record=_record(
            ranked_candidates=[{"candidate_id": "cand-999", "score": 1.0, "rank": 1}]))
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
    """The pinned first-difference path for a mode-bound frozen-input change."""
    record = _record()
    assert frozen_input_digest("frozen-index", record) != "2" * 64

    outcome = measure_repeat_comparison(
        mode="frozen-index",
        expected_observation=_observation(record, attempt_id="predecessor:run-1"),
        observed_observation=_observation(record, attempt_id="attempt-1", digest="2" * 64),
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
