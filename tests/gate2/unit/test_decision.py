"""Pinning tests for the pure fail-closed Gate-2 decision reducer (Root-L Task 7).

The 13 blueprint nodes (9 historical + 4 gap-closure) plus the mandated
schema/validator structural-agreement node live here.  Every node carries at
least one POSITIVE CONTROL that reaches a later lattice disposition than its
negative cases, so an always-fail-closed stub cannot pass the suite.

Two seams are used deliberately:

* the autouse ``_stable_execution_identity`` fixture replaces
  ``gate2.preregistration.resolve_execution_identity`` (the documented seam from
  ``tests/gate2/unit/test_preregistration.py``) so sealing does not depend on a
  byte-clean gate2 surface; this writer is forbidden to commit;
* ``_unvalidated_preregistration`` is a DOCUMENTED TEST-ONLY helper that
  bypasses ``SealedPreregistration.__post_init__`` to reach the level-1
  defensive re-check.  It is never part of any production API.

``gate2.faults`` and ``gate2.recovery`` do not exist in this worktree and are
owned by a parallel lane, so every ``RecoveryAssessment`` here is constructed
directly from ``gate2.contracts``.
"""

from __future__ import annotations

import builtins
import inspect
import json
import os
import platform
import random
import re
import socket
import time
import typing
from collections.abc import Mapping as MappingABC
from collections.abc import Sequence as SequenceABC
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import Path

import pytest

from gate0.canonical_json import canonical_bytes
from gate2 import decision as decision_module
from gate2 import preregistration as preregistration_module
from gate2.contracts import (
    PREREGISTRATION_REQUIRED_FIELDS,
    AccountingSummary,
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    DecisionResult,
    Disposition,
    MetricObservation,
    MetricSummary,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    SealedPreregistration,
)
from gate2.decision import (
    DECISION_DOCUMENT_FIELDS,
    DECISION_RECORD_TYPE,
    DECISION_SCHEMA_VERSION,
    DIRECTION_BY_OPERATOR,
    DISPOSITION_VALUES,
    MIN_INDEPENDENT_ATTEMPTS,
    REASON_CODES,
    REASON_CODE_PATTERN,
    REASON_LEVELS,
    REASON_PATTERN,
    RULE_VERSION,
    THRESHOLD_OPERATORS,
    boundary_direction,
    decision_document,
    derive_disposition,
    validate_decision_document,
)
from gate2.preregistration import (
    CONSUMED_SUBSTRATE_BASELINE_SHA,
    GOVERNED_ARTIFACT_TYPES,
    amend_preregistration,
    artifact_policy_allowed,
    seal_preregistration,
    validate_candidate_pair,
)

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "decision.json"

ATTEMPTS = ("attempt-1", "attempt-2", "attempt-3")
FIXTURE_DIGEST = "2" * 64
OTHER_DIGEST = "3" * 64
CROSSED = (120.0, 131.0, 145.0)
UNCROSSED = (40.0, 44.0, 52.0)
CAUSE_A = "cause-a"
CAUSE_B = "cause-b"
MECHANISM_A = {
    "mechanism_id": "mechanism-a", "cause_id": CAUSE_A, "addresses_metric_id": "query_latency",
    "description": "short vector append truncates the committed generation",
}
MECHANISM_A_OTHER_METRIC = {
    "mechanism_id": "mechanism-a", "cause_id": CAUSE_A, "addresses_metric_id": "thumbnail_latency",
    "description": "a mechanism that does not address the deficit metric",
}
MECHANISM_A2 = {
    "mechanism_id": "mechanism-b", "cause_id": CAUSE_A, "addresses_metric_id": "query_latency",
    "description": "a second mechanism mapped to the same surviving cause",
}
MECHANISM_B = {
    "mechanism_id": "mechanism-c", "cause_id": CAUSE_B, "addresses_metric_id": "query_latency",
    "description": "a second declared cause",
}

COMPLETED = AttemptTerminalState.COMPLETED
OMITTED = AttemptTerminalState.OMITTED
VALID = ProtocolValidity.VALID
INVALID = ProtocolValidity.INVALID
OBSERVED = Availability.OBSERVED
NOT_OBSERVED = Availability.NOT_OBSERVED


@pytest.fixture(autouse=True)
def _stable_execution_identity(monkeypatch):
    """Use the documented preregistration seam so sealing does not need a commit."""
    monkeypatch.setattr(
        "gate2.preregistration.resolve_execution_identity",
        lambda: ("a" * 40, "1" * 64),
    )


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def host_runtime_identity():
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


def _base_payload():
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-baseline-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "1" * 64,
        "root_c_commit": CONSUMED_SUBSTRATE_BASELINE_SHA,
        "workload_generator": "synthetic",
        "workload_version": "1",
        "seed": 7,
        "scenario": "bounded-search-baseline",
        "fixture_digests": {"fixture-1": FIXTURE_DIGEST},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": list(ATTEMPTS),
        "fresh_process_requirements": {attempt_id: True for attempt_id in ATTEMPTS},
        "fault_point": "pre-sqlite-commit",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [
            {"metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
             "aggregation": "raw", "required": True, "denominator": "attempted attempts", "exclusions": []},
            {"metric_id": "thumbnail_latency", "unit": "ms", "derivation": "monotonic-clock",
             "aggregation": "raw", "required": False, "denominator": "completed attempts", "exclusions": []},
        ],
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 90},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": {
            name: {"decision": "ALLOW", "decision_id": f"policy-{name}"}
            for name in GOVERNED_ARTIFACT_TYPES
        },
        "scope": Scope.SYNTHETIC_LOCAL.value,
        "allowed_exclusions": [],
        "candidate_mechanisms": [],
        "blocked_pre_attempt_state": {
            "permitted": False, "reason": "this protocol never permits a blocked pre-attempt state",
        },
    }


def _payload(**overrides):
    payload = _base_payload()
    payload.update(overrides)
    return payload


def sealed(**overrides):
    return seal_preregistration(_payload(**overrides))


def _unvalidated_preregistration(payload):
    """TEST-ONLY: build a SealedPreregistration without running its validator.

    ``seal_preregistration`` rejects a denied artifact policy (correctly), so the
    level-1 defensive re-check inside ``derive_disposition`` can only be reached
    through this bypass.  It mirrors the record's own construction and is never
    part of the production API.
    """
    record = object.__new__(SealedPreregistration)
    object.__setattr__(record, "payload", payload)
    object.__setattr__(record, "digest", "f" * 64)
    return record


def att(attempt_id, process_id, state=COMPLETED, validity=VALID, run_id="run-1", prereg_id=None):
    return AttemptRecord(run_id, attempt_id, process_id, state, validity, prereg_id)


def obs(attempt_id, value, *, metric_id="query_latency", unit="ms", availability=OBSERVED,
        reason=None, digest=FIXTURE_DIGEST, run_id="run-1"):
    return MetricObservation(
        metric_id=metric_id, unit=unit, value=value, derivation="monotonic-clock",
        source_digest=digest, run_id=run_id, attempt_id=attempt_id, evidence_class=None,
        availability=availability, reason=reason,
    )


def summary(rows, metric_id="query_latency", unit="ms"):
    rows = tuple(rows)
    observed = [row.value for row in rows if row.availability is OBSERVED]
    stats = (min(observed), max(observed), sum(observed) / len(observed)) if len(observed) >= 2 else (None, None, None)
    return MetricSummary(metric_id, unit, rows, len(rows), *stats)


def accounting(records, metric_rows, *, expected=ATTEMPTS, observed=None, required_complete=True,
               protocol_valid=True, denominator=True, failure=True):
    records = tuple(records)
    observed = tuple(record.attempt_id for record in records) if observed is None else tuple(observed)
    summaries = {
        metric_id: summary(rows, metric_id, unit)
        for metric_id, (unit, rows) in metric_rows.items()
    }
    return AccountingSummary(
        expected_attempt_ids=tuple(expected),
        observed_attempt_ids=observed,
        completed=sum(1 for record in records if record.terminal_state is COMPLETED),
        failed=sum(1 for record in records if record.terminal_state is AttemptTerminalState.FAILED),
        omitted=sum(1 for record in records if record.terminal_state is OMITTED),
        excluded=sum(1 for record in records if record.terminal_state is AttemptTerminalState.EXCLUDED),
        attempts=records,
        protocol_valid=protocol_valid,
        required_observations_complete=required_complete,
        denominator_conserved=denominator,
        failure_accounting_preserved=failure,
        metric_summaries=summaries,
    )


def assessment(attempt_id, predicates=(), *, confirmed=True, fault_point="pre-sqlite-commit",
               harness_failed=False, availability=OBSERVED, invariant=True, reason=None):
    return RecoveryAssessment(
        assessment_id=f"assessment-{attempt_id}",
        run_id="run-1",
        attempt_id=attempt_id,
        predicate_results=tuple(predicates),
        invariant_preserved=invariant,
        availability=availability,
        observed_fault_point=fault_point,
        injection_confirmed=confirmed,
        harness_failed=harness_failed,
        reason=reason,
    )


def assessments(attempt_ids, predicates=((CAUSE_A, True),), **kwargs):
    return tuple(assessment(attempt_id, predicates, **kwargs) for attempt_id in attempt_ids)


def case(values, *, attempt_ids=ATTEMPTS, process_ids=None, states=None, validities=None,
         prereg_ids=None, fresh=None, overrides=None, recovery=None, required_complete=True,
         protocol_valid=True, denominator=True, failure=True, observed=None, not_observed=(),
         extra_metric_rows=None):
    """Build one (preregistration, accounting, result) reduction case."""
    overrides = dict(overrides or {})
    if fresh is not None:
        overrides["fresh_process_requirements"] = fresh
    if tuple(attempt_ids) != ATTEMPTS:
        overrides.setdefault("expected_attempt_ids", list(attempt_ids))
        overrides.setdefault("fresh_process_requirements", {a: True for a in attempt_ids})
    prereg = sealed(**overrides)
    process_ids = tuple(process_ids) if process_ids is not None else tuple(
        f"process-{index}" for index in range(1, len(attempt_ids) + 1))
    states = tuple(states) if states is not None else (COMPLETED,) * len(attempt_ids)
    validities = tuple(validities) if validities is not None else (VALID,) * len(attempt_ids)
    prereg_ids = tuple(prereg_ids) if prereg_ids is not None else (None,) * len(attempt_ids)
    records = [
        att(attempt_id, process_id, state, validity, prereg_id=prereg_id)
        for attempt_id, process_id, state, validity, prereg_id
        in zip(attempt_ids, process_ids, states, validities, prereg_ids)
    ]
    rows = []
    for attempt_id, value in zip(attempt_ids, values):
        if attempt_id in not_observed:
            rows.append(obs(attempt_id, None, availability=NOT_OBSERVED, reason="required cell unavailable"))
        else:
            rows.append(obs(attempt_id, value))
    metric_rows = {"query_latency": ("ms", rows)}
    if extra_metric_rows:
        metric_rows.update(extra_metric_rows)
    account = accounting(records, metric_rows, expected=attempt_ids, required_complete=required_complete,
                         protocol_valid=protocol_valid, denominator=denominator, failure=failure, observed=observed)
    result = derive_disposition(prereg, account, tuple(recovery) if recovery is not None else ())
    return prereg, account, result


def run(*args, **kwargs):
    return case(*args, **kwargs)[2]


def code_of(result):
    return result.reasons[0].split(":", 1)[0]


def crossed_arrangement(**kwargs):
    kwargs.setdefault("recovery", assessments(ATTEMPTS))
    return run(CROSSED, **kwargs)


def _one_per_disposition():
    """One closed disposition value per arrangement (all eight exercised)."""
    broken = _payload()
    del broken["artifact_policy_refs"]["decision"]
    plain_records = [att(a, f"process-{i}") for i, a in enumerate(ATTEMPTS, 1)]
    plain_rows = [obs(a, value) for a, value in zip(ATTEMPTS, UNCROSSED)]
    results = {
        Disposition.NO_DEFICIT_OBSERVED: run(UNCROSSED),
        Disposition.ELIGIBLE_FOR_LATER_EVALUATION: run(
            CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS)),
        Disposition.DEFICIT_REPRODUCED: run(
            CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}),
        Disposition.CLASSIFICATION_AMBIGUOUS: run((120.0, 131.0, 52.0)),
        Disposition.NO_MECHANISM_MAPPED: run(CROSSED, recovery=assessments(ATTEMPTS)),
        Disposition.INSUFFICIENT_EVIDENCE: run(
            UNCROSSED[:2], attempt_ids=("attempt-1", "attempt-2")),
        Disposition.INVALID_PROTOCOL: run(UNCROSSED, protocol_valid=False),
        Disposition.PRECONDITION_UNMET: derive_disposition(
            _unvalidated_preregistration(broken),
            accounting(plain_records, {"query_latency": ("ms", plain_rows)}),
            ()),
    }
    assert set(results) == set(Disposition), "every closed disposition needs one arrangement"
    return results


def _projection(value):
    """Order-insensitive structural snapshot used to prove inputs are unmutated."""
    if isinstance(value, Enum):
        return ("enum", value.value)
    if is_dataclass(value) and not isinstance(value, type):
        return (type(value).__name__, tuple((f.name, _projection(getattr(value, f.name))) for f in fields(value)))
    if isinstance(value, MappingABC):
        return ("map", tuple(sorted((str(key), _projection(item)) for key, item in value.items())))
    if isinstance(value, (tuple, list)):
        return ("seq", tuple(_projection(item) for item in value))
    return value


# --------------------------------------------------------------------------- #
# node 1
# --------------------------------------------------------------------------- #

def test_clean_negative_is_reachable_only_for_valid_complete_evidence():
    positive = run(UNCROSSED)
    assert positive.validity is ProtocolValidity.VALID
    assert positive.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert positive.eligible_candidate_id is None
    assert positive.supporting_attempt_ids == ATTEMPTS

    n1 = run(UNCROSSED, validities=(VALID, VALID, INVALID), not_observed=("attempt-3",))
    assert n1.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert n1.validity is ProtocolValidity.VALID
    assert n1.eligible_candidate_id is None
    assert n1.supporting_attempt_ids == ("attempt-1", "attempt-2")
    assert n1.disposition not in (Disposition.NO_DEFICIT_OBSERVED, Disposition.DEFICIT_REPRODUCED)

    n2 = run(UNCROSSED, not_observed=("attempt-3",))
    assert n2.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert n2.validity is ProtocolValidity.VALID
    assert n2.eligible_candidate_id is None
    assert n2.supporting_attempt_ids == ("attempt-1", "attempt-2")
    assert n2.disposition not in (Disposition.NO_DEFICIT_OBSERVED, Disposition.DEFICIT_REPRODUCED)


# --------------------------------------------------------------------------- #
# node 2
# --------------------------------------------------------------------------- #

def test_required_not_observed_and_invalid_attempt_cannot_be_negative():
    # (a) required cell NOT_OBSERVED on one attempt; the completeness flag is
    # deliberately left True so the reducer must derive the omission itself.
    _, _, a = case(UNCROSSED, not_observed=("attempt-3",), required_complete=True)
    assert a.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(a) == "INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"
    assert "DETAIL_METRIC:query_latency" in a.reasons
    assert a.supporting_attempt_ids == ("attempt-1", "attempt-2")
    assert a.disposition not in (Disposition.NO_DEFICIT_OBSERVED, Disposition.DEFICIT_REPRODUCED)

    # (b) required metric unavailable everywhere: still not a clean negative.
    _, _, b = case(UNCROSSED, not_observed=ATTEMPTS, required_complete=True)
    assert b.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(b) == "INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"
    assert b.supporting_attempt_ids == ()
    assert b.disposition not in (Disposition.NO_DEFICIT_OBSERVED, Disposition.DEFICIT_REPRODUCED)

    # (c) positive control: an OPTIONAL NOT_OBSERVED cell never blocks the run
    # and is retained on the observation row with its own reason.
    optional_rows = {"thumbnail_latency": ("ms", [
        obs("attempt-2", None, metric_id="thumbnail_latency", availability=NOT_OBSERVED,
            reason="thumbnail not recorded for this attempt"),
    ])}
    _, account, c = case(UNCROSSED, extra_metric_rows=optional_rows)
    assert c.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert c.validity is ProtocolValidity.VALID
    assert c.supporting_attempt_ids == ATTEMPTS
    retained = account.metric_summaries["thumbnail_latency"].raw_observations[0]
    assert retained.availability is NOT_OBSERVED
    assert retained.reason


# --------------------------------------------------------------------------- #
# node 3
# --------------------------------------------------------------------------- #

def test_precondition_precedes_invalid_protocol_and_invalid_precedes_insufficient_evidence():
    # (a) denied artifact policy AND simultaneously invalid + incomplete accounting.
    broken = _payload()
    del broken["artifact_policy_refs"]["decision"]
    assert not artifact_policy_allowed(broken)
    records = [att(a, f"process-{i}") for i, a in enumerate(ATTEMPTS, 1)]
    rows = [obs(a, value) for a, value in zip(ATTEMPTS, UNCROSSED)]
    a = derive_disposition(
        _unvalidated_preregistration(broken),
        accounting(records, {"query_latency": ("ms", rows)}, required_complete=False, protocol_valid=False),
        ())
    assert a.disposition is Disposition.PRECONDITION_UNMET
    assert a.validity is ProtocolValidity.INVALID
    assert a.eligible_candidate_id is None
    assert a.supporting_attempt_ids == ()
    assert code_of(a) == "PRECONDITION_POLICY_DENIED"
    assert a.disposition not in (Disposition.INVALID_PROTOCOL, Disposition.INSUFFICIENT_EVIDENCE)

    # (b) protocol invalidity outranks insufficient evidence.
    b = run(UNCROSSED, protocol_valid=False, required_complete=False)
    assert b.disposition is Disposition.INVALID_PROTOCOL
    assert b.validity is ProtocolValidity.INVALID
    assert b.supporting_attempt_ids == ()
    assert code_of(b) == "INVALID_PROTOCOL_ACCOUNTING"
    assert b.disposition is not Disposition.INSUFFICIENT_EVIDENCE

    # (b2) identity drift is a level-2 cause too.
    drifted = run(UNCROSSED, prereg_ids=("prereg-other", None, None), required_complete=False)
    assert drifted.disposition is Disposition.INVALID_PROTOCOL
    assert code_of(drifted) == "INVALID_IDENTITY_DRIFT"
    assert drifted.supporting_attempt_ids == ()

    # (c) positive control: the reducer is not an always-fail-closed function.
    c = run(UNCROSSED)
    assert c.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert c.validity is ProtocolValidity.VALID


# --------------------------------------------------------------------------- #
# node 4
# --------------------------------------------------------------------------- #

def test_deficit_needs_three_independent_fresh_attempts_same_direction():
    # P: unanimous crossing, three fresh processes, unique cause, one mapped mechanism.
    _, _, positive = case(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]},
                          recovery=assessments(ATTEMPTS))
    assert positive.validity is ProtocolValidity.VALID
    assert positive.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert positive.eligible_candidate_id == "mechanism-a"
    assert positive.supporting_attempt_ids == ATTEMPTS
    assert len(positive.supporting_attempt_ids) >= MIN_INDEPENDENT_ATTEMPTS
    assert code_of(positive) == "ELIGIBLE_CANDIDATE_SUPPORTED"

    # The level-4 outcome of the same evidence, with no causal predicate evidence
    # and no required injection, is DEFICIT_REPRODUCED (no cause/mechanism claim).
    _, _, deficit = case(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]})
    assert deficit.disposition is Disposition.DEFICIT_REPRODUCED
    assert deficit.validity is ProtocolValidity.VALID
    assert deficit.eligible_candidate_id is None
    assert deficit.supporting_attempt_ids == ATTEMPTS
    assert code_of(deficit) == "OUTCOME_DEFICIT_REPRODUCED"

    # N1: only two COMPLETED valid attempts -> repetitions are absent.
    n1 = run(CROSSED, states=(COMPLETED, COMPLETED, OMITTED), not_observed=("attempt-3",),
             overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert n1.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(n1) == "INSUFFICIENT_REPETITIONS"

    # N2a: two attempts share one process identity.
    n2a = run(CROSSED, process_ids=("process-1", "process-9", "process-9"),
              overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert n2a.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(n2a) == "INSUFFICIENT_INDEPENDENCE"

    # N2b: one attempt is not declared a fresh process.
    n2b = run(CROSSED,
              fresh={"attempt-1": True, "attempt-2": True, "attempt-3": False},
              overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert n2b.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(n2b) == "INSUFFICIENT_INDEPENDENCE"

    # N3: not unanimous -> non-decisive -> CLASSIFICATION_AMBIGUOUS, never a deficit.
    n3 = run((120.0, 131.0, 52.0), overrides={"candidate_mechanisms": [MECHANISM_A]},
             recovery=assessments(ATTEMPTS))
    assert n3.disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert code_of(n3) == "AMBIGUOUS_MIXED_BOUNDARY_DIRECTION"
    assert n3.eligible_candidate_id is None
    assert n3.disposition not in (Disposition.DEFICIT_REPRODUCED, Disposition.ELIGIBLE_FOR_LATER_EVALUATION)

    # N4: the frozen contract has no independently settable per-attempt direction.
    # The derived direction label is a pure function of the ONE preregistered
    # operator, so direction can never disagree inside a run; the reachable
    # non-unanimity is a mixed crossing (N3).  Pin both facts structurally.
    assert set(DIRECTION_BY_OPERATOR) == set(THRESHOLD_OPERATORS)
    for operator in THRESHOLD_OPERATORS:
        assert boundary_direction(operator) in {"ABOVE", "BELOW", "EXACT"}
    assert len({boundary_direction(operator) for operator in THRESHOLD_OPERATORS}) == 3
    with pytest.raises(ValueError):
        boundary_direction("neq")

    # N5: unanimous crossing with broken conservation is insufficient evidence.
    n5a = run(CROSSED, denominator=False, overrides={"candidate_mechanisms": [MECHANISM_A]},
              recovery=assessments(ATTEMPTS))
    assert n5a.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(n5a) == "INSUFFICIENT_DENOMINATOR"
    assert n5a.disposition is not Disposition.DEFICIT_REPRODUCED

    n5b = run(CROSSED, failure=False, overrides={"candidate_mechanisms": [MECHANISM_A]},
              recovery=assessments(ATTEMPTS))
    assert n5b.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(n5b) == "INSUFFICIENT_FAILURE_ACCOUNTING"
    assert n5b.disposition is not Disposition.DEFICIT_REPRODUCED


# --------------------------------------------------------------------------- #
# node 5
# --------------------------------------------------------------------------- #

def test_mixed_direction_or_nonindependent_attempts_cannot_reproduce_deficit():
    # (a) mixed boundary direction.
    a = run((120.0, 131.0, 52.0), overrides={"candidate_mechanisms": [MECHANISM_A]},
            recovery=assessments(ATTEMPTS))
    assert a.disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert code_of(a) == "AMBIGUOUS_MIXED_BOUNDARY_DIRECTION"
    assert a.eligible_candidate_id is None
    assert a.disposition is not Disposition.DEFICIT_REPRODUCED

    # (b) unanimous crossings that are not independent.
    b = run(CROSSED, process_ids=("process-1", "process-9", "process-9"),
            overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert b.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(b) == "INSUFFICIENT_INDEPENDENCE"
    assert b.eligible_candidate_id is None
    assert b.disposition is not Disposition.DEFICIT_REPRODUCED

    # (c) positive control.
    c = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert c.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert c.eligible_candidate_id == "mechanism-a"


# --------------------------------------------------------------------------- #
# node 6
# --------------------------------------------------------------------------- #

def test_ambiguous_cause_and_unmapped_mechanism_are_not_eligible():
    # (a) the declared cause is refuted by the falsification predicate.
    a = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]},
            recovery=assessments(ATTEMPTS, ((CAUSE_A, False),)))
    assert a.disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert code_of(a) == "AMBIGUOUS_CAUSE_NOT_UNIQUE"
    assert a.eligible_candidate_id is None

    # (b) two causes survive.
    b = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A, MECHANISM_B]},
            recovery=assessments(ATTEMPTS, ((CAUSE_A, True), (CAUSE_B, True))))
    assert b.disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert code_of(b) == "AMBIGUOUS_CAUSE_NOT_UNIQUE"
    assert b.eligible_candidate_id is None

    # (c1) a unique surviving cause whose only declared mechanism does not
    # address the deficit metric.
    c1 = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A_OTHER_METRIC]},
             recovery=assessments(ATTEMPTS))
    assert c1.disposition is Disposition.NO_MECHANISM_MAPPED
    assert code_of(c1) == "NO_MECHANISM_MAPPED"
    assert c1.eligible_candidate_id is None

    # (c2) an EMPTY candidate map forces NO_MECHANISM_MAPPED and makes
    # ELIGIBLE_FOR_LATER_EVALUATION unreachable.
    c2 = run(CROSSED, recovery=assessments(ATTEMPTS))
    assert c2.disposition is Disposition.NO_MECHANISM_MAPPED
    assert c2.eligible_candidate_id is None
    assert c2.disposition is not Disposition.ELIGIBLE_FOR_LATER_EVALUATION

    # (d) a unique surviving cause with two mapped mechanisms.
    d = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A, MECHANISM_A2]},
            recovery=assessments(ATTEMPTS))
    assert d.disposition is Disposition.CLASSIFICATION_AMBIGUOUS
    assert code_of(d) == "AMBIGUOUS_MULTIPLE_MECHANISMS"
    assert d.eligible_candidate_id is None

    for result in (a, b, c1, c2, d):
        assert result.disposition is not Disposition.ELIGIBLE_FOR_LATER_EVALUATION
        assert result.eligible_candidate_id is None

    # (e) positive control: exactly one surviving cause and exactly one mechanism.
    e = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert e.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert e.eligible_candidate_id == "mechanism-a"
    assert len(e.supporting_attempt_ids) >= MIN_INDEPENDENT_ATTEMPTS


# --------------------------------------------------------------------------- #
# node 7
# --------------------------------------------------------------------------- #

def _eligible_baseline():
    prereg = sealed(candidate_mechanisms=[MECHANISM_A])
    records = [att(a, f"process-{i}") for i, a in enumerate(ATTEMPTS, 1)]
    rows = [obs(a, value) for a, value in zip(ATTEMPTS, CROSSED)]
    account = accounting(records, {"query_latency": ("ms", rows)})
    decision = derive_disposition(prereg, account, assessments(ATTEMPTS))
    assert decision.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    return prereg, account, decision


def _amended_candidate(baseline, mutate):
    payload = json.loads(canonical_bytes(baseline.payload))
    mutate(payload)
    payload["preregistration_id"] = "prereg-candidate-2"
    payload["generation_id"] = "generation-candidate-2"
    payload["parent_generation_id"] = baseline.payload["generation_id"]
    return amend_preregistration(baseline, payload)


def test_candidate_pair_requires_exact_preregistration_and_preserves_all_invariants():
    baseline, account, baseline_decision = _eligible_baseline()
    baseline_bytes = canonical_bytes(baseline.payload)
    decision_before = _projection(baseline_decision)
    account_before = _projection(account)

    # (i)/(ii) an exactly-paired candidate validates, and the permissible
    # identity differences do not trip the comparison.
    candidate = _amended_candidate(baseline, lambda payload: None)
    assert validate_candidate_pair(candidate, baseline, baseline_decision) is None
    assert candidate.payload["parent_generation_id"] == baseline.payload["generation_id"]
    assert candidate.payload["generation_id"] != baseline.payload["generation_id"]
    assert candidate.payload["preregistration_id"] != baseline.payload["preregistration_id"]

    # (iii) every must_match field drifts on its own and is named.
    drifts = {
        "protocol_version": lambda p: p.update({"protocol_version": "1.1"}),
        "workload_generator": lambda p: p.update({"workload_generator": "synthetic-v2"}),
        "workload_version": lambda p: p.update({"workload_version": "2"}),
        "seed": lambda p: p.update({"seed": 8}),
        "scenario": lambda p: p.update({"scenario": "bounded-search-candidate"}),
        "fixture_digests": lambda p: p.update({"fixture_digests": {"fixture-1": OTHER_DIGEST}}),
        "dimension_bounds": lambda p: p.update({"dimension_bounds": {"rows": {"minimum": 1, "maximum": 9}}}),
        "expected_run_ids": lambda p: p.update({"expected_run_ids": ["run-1", "run-2"]}),
        "expected_attempt_ids": lambda p: p.update({
            "expected_attempt_ids": ["attempt-1", "attempt-2"],
            "fresh_process_requirements": {"attempt-1": True, "attempt-2": True},
        }),
        "fresh_process_requirements": lambda p: p.update({
            "fresh_process_requirements": {"attempt-1": True, "attempt-2": True, "attempt-3": False},
        }),
        "fault_point": lambda p: p.update({"fault_point": "post-sqlite-commit"}),
        "fault_schedule": lambda p: p.update({"fault_schedule": "every-attempt"}),
        "fault_injection_confirmation": lambda p: p.update({
            "fault_injection_confirmation": {"required": True, "method": "declared-crash-injection"},
        }),
        "metrics": lambda p: p["metrics"][0].update({"unit": "seconds"}),
        "threshold": lambda p: p["threshold"].update({"value": 91}),
        "runtime_identity": lambda p: p["runtime_identity"].update({"host_label": "probe"}),
        "environment_identity": lambda p: p.update({"environment_identity": {"platform": "elsewhere"}}),
        "configuration_identity": lambda p: p.update({"configuration_identity": {"mode": "candidate"}}),
        "resource_bounds": lambda p: p.update({"resource_bounds": {"max_rows": 11, "max_seconds": 30}}),
    }
    assert len(drifts) == 19
    for field, mutate in drifts.items():
        drifted = _amended_candidate(baseline, mutate)
        with pytest.raises(ValueError, match=field):
            validate_candidate_pair(drifted, baseline, baseline_decision)

    # (iv) the five invariants asserted directly from the retained records.
    # source immutability: no sealed byte and no record changed across the whole
    # comparison, and no source is rewritten, deleted, or dropped.
    assert canonical_bytes(baseline.payload) == baseline_bytes
    assert _projection(baseline_decision) == decision_before
    assert _projection(account) == account_before
    # provenance/deterministic accounting: every attempt is retained exactly once
    # with exactly one terminal state, and the counts conserve the population.
    attempt_ids = [record.attempt_id for record in account.attempts]
    assert len(set(attempt_ids)) == len(attempt_ids)
    assert set(attempt_ids) == set(account.observed_attempt_ids)
    assert account.completed + account.failed + account.omitted + account.excluded == len(account.observed_attempt_ids)
    # policy: both generations keep an effective ALLOW decision.
    assert artifact_policy_allowed(baseline.payload) and artifact_policy_allowed(candidate.payload)
    assert baseline_decision.disposition is not Disposition.PRECONDITION_UNMET
    # recovery: no failure disappears from the denominator/failure accounting.
    assert account.failure_accounting_preserved is True

    # A comparison whose arm population does not match its own preregistration
    # fails closed at level 2 with no eligibility.
    mismatched = AccountingSummary(
        expected_attempt_ids=ATTEMPTS,
        observed_attempt_ids=ATTEMPTS,
        completed=3, failed=0, omitted=0, excluded=0,
        attempts=tuple(account.attempts) + (att("attempt-foreign", "process-9"),),
        protocol_valid=True,
        required_observations_complete=True,
        denominator_conserved=True,
        failure_accounting_preserved=True,
        metric_summaries=account.metric_summaries,
    )
    inadmissible = derive_disposition(baseline, mismatched, assessments(ATTEMPTS))
    assert inadmissible.disposition is Disposition.INVALID_PROTOCOL
    assert code_of(inadmissible) == "INVALID_ARM_MISMATCH"
    assert inadmissible.eligible_candidate_id is None


# --------------------------------------------------------------------------- #
# node 8
# --------------------------------------------------------------------------- #

def test_eligibility_never_means_adoption():
    prereg, account, result = _eligible_baseline()

    assert [field.name for field in fields(DecisionResult)] == [
        "validity", "disposition", "eligible_candidate_id", "reasons", "supporting_attempt_ids", "rule_version",
    ]
    forbidden_fields = {"adopted", "enabled", "implemented", "promoted", "intervention", "selected_mechanism"}
    assert forbidden_fields.isdisjoint(field.name for field in fields(DecisionResult))

    public_functions = {
        name for name, value in vars(decision_module).items()
        if callable(value) and getattr(value, "__module__", None) == decision_module.__name__
        and not name.startswith("_")
    }
    assert public_functions == {
        "derive_disposition", "decision_document", "validate_decision_document", "boundary_direction",
    }
    assert not any(re.search(r"(adopt|enable|install|promote|activate|select|apply|implement|mechanism)", name)
                   for name in decision_module.__all__)
    for name in ("adopt", "enable_mechanism", "install_mechanism", "promote", "activate"):
        assert not hasattr(decision_module, name)

    assert result.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert isinstance(result.eligible_candidate_id, str) and result.eligible_candidate_id
    assert result.eligible_candidate_id == "mechanism-a"

    # No write and no adoption escalation: the reducer opens nothing, and there is
    # no second callable that consumes a DecisionResult and returns a state.
    opened = []
    monkeypatch = pytest.MonkeyPatch()

    def forbidden_open(*args, **kwargs):
        opened.append(args)
        raise AssertionError("the reducer must not open files")

    try:
        monkeypatch.setattr(builtins, "open", forbidden_open)
        again = derive_disposition(prereg, account, assessments(ATTEMPTS))
    finally:
        monkeypatch.undo()
    assert again == result
    assert opened == []
    for name in public_functions:
        function = getattr(decision_module, name)
        parameters = list(inspect.signature(function).parameters.values())
        assert not (len(parameters) == 1 and parameters[0].annotation is DecisionResult
                    and name not in {"decision_document", "validate_decision_document"})
    assert decision_document(result)["disposition"] == Disposition.ELIGIBLE_FOR_LATER_EVALUATION.value


# --------------------------------------------------------------------------- #
# node 9
# --------------------------------------------------------------------------- #

def test_free_text_and_preselected_mechanism_cannot_override_reducer():
    # interface: exactly three closed parameters, no varargs, no defaults.
    signature = inspect.signature(derive_disposition)
    parameters = tuple(signature.parameters.values())
    assert len(parameters) == 3
    assert tuple(parameter.name for parameter in parameters) == ("preregistration", "accounting", "recovery")
    for parameter in parameters:
        assert parameter.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert parameter.default is inspect.Parameter.empty
    hints = typing.get_type_hints(derive_disposition)
    assert hints["preregistration"] is SealedPreregistration
    assert hints["accounting"] is AccountingSummary
    assert typing.get_origin(hints["recovery"]) is SequenceABC
    assert hints["return"] is DecisionResult
    for name in ("preregistration", "accounting", "recovery"):
        assert hints[name] not in (str, MappingABC, typing.Any, object)
        assert typing.get_origin(hints[name]) is not typing.Union

    prereg, account, _ = _eligible_baseline()
    recovery = assessments(ATTEMPTS)
    first = derive_disposition(prereg, account, recovery)
    second = derive_disposition(prereg, account, recovery)
    assert first == second
    assert canonical_bytes(decision_document(first)) == canonical_bytes(decision_document(second))

    # behaviour: free text cannot even be expressed as an argument.
    with pytest.raises(TypeError):
        derive_disposition(prereg, account, recovery, notes="deficit reproduced")
    with pytest.raises(TypeError):
        derive_disposition(prereg, account, recovery, conclusion="eligible")
    with pytest.raises(TypeError):
        derive_disposition(prereg, account, recovery, candidate_map={"cause-a": "mechanism-a"})
    with pytest.raises(TypeError):
        derive_disposition(prereg, account, {"cause-a": "mechanism-a"})
    with pytest.raises(TypeError):
        derive_disposition(prereg, account, "deficit reproduced")

    # preselection: no preregistration field can name an active intervention.
    for field_name in ("intervention", "selected_mechanism", "chosen_candidate",
                       "preselected_mechanism", "free_text", "conclusion", "notes"):
        with pytest.raises(ValueError, match="unknown"):
            sealed(**{field_name: "deficit reproduced"})

    # gate: a declared mechanism with insufficient evidence stays non-eligible.
    preselected = run(UNCROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]})
    assert preselected.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert preselected.eligible_candidate_id is None
    two_attempts = run(CROSSED[:2], attempt_ids=("attempt-1", "attempt-2"),
                       overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(("attempt-1", "attempt-2")))
    assert two_attempts.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert two_attempts.eligible_candidate_id is None

    # positive control: the same declaration reaches eligibility only after the
    # full reproduced-deficit gate is satisfied.
    positive = run(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}, recovery=assessments(ATTEMPTS))
    assert positive.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert positive.eligible_candidate_id == "mechanism-a"


# --------------------------------------------------------------------------- #
# node 10
# --------------------------------------------------------------------------- #

def test_unconfirmed_injection_is_insufficient_evidence_but_wrong_fault_point_invalidates_protocol():
    required_confirmation = {
        "fault_injection_confirmation": {"required": True, "method": "declared-crash-injection"},
    }
    unconfirmed = assessments(ATTEMPTS, (), confirmed=False)
    assert unconfirmed[0].injection_confirmed is False

    # (a) a required fault observation that was never confirmed is ABSENT evidence.
    a = run(UNCROSSED, overrides=required_confirmation, recovery=unconfirmed)
    assert a.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(a) == "INSUFFICIENT_REQUIRED_OBSERVATION_NOT_OBSERVED"
    assert a.disposition is not Disposition.INVALID_PROTOCOL

    # (b) the WRONG fault point is protocol invalidity.
    b = run(UNCROSSED, overrides=required_confirmation,
            recovery=assessments(ATTEMPTS, (), confirmed=False, fault_point="post-commit"))
    assert b.disposition is Disposition.INVALID_PROTOCOL
    assert code_of(b) == "INVALID_WRONG_FAULT_POINT"
    assert b.disposition is not Disposition.INSUFFICIENT_EVIDENCE

    # (c) a harness failure is protocol invalidity, not substrate evidence.
    c = run(UNCROSSED, overrides=required_confirmation,
            recovery=assessments(ATTEMPTS, (), harness_failed=True))
    assert c.disposition is Disposition.INVALID_PROTOCOL
    assert code_of(c) == "INVALID_HARNESS_MALFUNCTION"
    assert c.disposition is not Disposition.INSUFFICIENT_EVIDENCE

    # (d) positive control: a confirmed injection at the declared point reaches
    # level 4; the same evidence with unanimous crossings reproduces a deficit.
    d = run(UNCROSSED, overrides=required_confirmation, recovery=assessments(ATTEMPTS))
    assert d.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert d.validity is ProtocolValidity.VALID
    d2 = run(CROSSED, overrides={**required_confirmation, "candidate_mechanisms": [MECHANISM_A]},
             recovery=assessments(ATTEMPTS))
    assert d2.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert d2.validity is ProtocolValidity.VALID


# --------------------------------------------------------------------------- #
# node 11
# --------------------------------------------------------------------------- #

def _independent_disposition(prereg, account, recovery):
    """Independent ordered-predicate recomputation over the frozen inputs only.

    Nothing from ``gate2.decision`` is imported or called: this is the Task-9
    independence requirement expressed as a test-local ladder.
    """
    payload = prereg.payload
    governed = set(GOVERNED_ARTIFACT_TYPES)
    refs = payload.get("artifact_policy_refs")
    policy_ok = (
        isinstance(refs, MappingABC) and set(refs) == governed
        and all(isinstance(ref, MappingABC) and set(ref) == {"decision", "decision_id"}
                and ref["decision"] == "ALLOW" and isinstance(ref["decision_id"], str)
                and ref["decision_id"].strip() for ref in refs.values())
    )
    if set(payload) != set(PREREGISTRATION_REQUIRED_FIELDS) or payload.get("scope") != "synthetic_local" or not policy_ok:
        return Disposition.PRECONDITION_UNMET, None
    if account.protocol_valid is not True:
        return Disposition.INVALID_PROTOCOL, None
    for item in recovery:
        if item.harness_failed:
            return Disposition.INVALID_PROTOCOL, None
        if item.observed_fault_point not in (None, payload["fault_point"]):
            return Disposition.INVALID_PROTOCOL, None
    threshold_metric = payload["threshold"]["metric_id"]
    main_summary = account.metric_summaries.get(threshold_metric)
    if account.required_observations_complete is not True or main_summary is None:
        return Disposition.INSUFFICIENT_EVIDENCE, None
    for spec in payload["metrics"]:
        if not spec["required"]:
            continue
        metric_summary = account.metric_summaries.get(spec["metric_id"])
        if metric_summary is None:
            return Disposition.INSUFFICIENT_EVIDENCE, None
        available = {row.attempt_id for row in metric_summary.raw_observations if row.availability is OBSERVED}
        for record in account.attempts:
            if (record.validity is VALID and record.terminal_state is COMPLETED
                    and record.attempt_id not in available):
                return Disposition.INSUFFICIENT_EVIDENCE, None
    if payload["fault_injection_confirmation"].get("required") is True:
        needed = {record.attempt_id for record in account.attempts
                  if record.validity is VALID and record.terminal_state is COMPLETED}
        confirmed = {item.attempt_id for item in recovery if item.injection_confirmed
                     and item.observed_fault_point == payload["fault_point"] and not item.harness_failed}
        if not needed or not needed <= confirmed:
            return Disposition.INSUFFICIENT_EVIDENCE, None
    if account.denominator_conserved is not True or account.failure_accounting_preserved is not True:
        return Disposition.INSUFFICIENT_EVIDENCE, None
    fresh = payload["fresh_process_requirements"]
    available_ids = {row.attempt_id for row in main_summary.raw_observations if row.availability is OBSERVED}
    decisive = sorted(
        (record for record in account.attempts
         if record.validity is VALID and record.terminal_state is COMPLETED
         and record.attempt_id in available_ids and fresh.get(record.attempt_id) is True),
        key=lambda record: record.attempt_id)
    independent = {}
    for record in decisive:
        independent.setdefault(record.process_id, record)
    # Literal 3, deliberately NOT imported from the producer module: the frozen
    # floor is re-derived independently here (Task-9 independence requirement).
    if len(independent) < 3:
        return Disposition.INSUFFICIENT_EVIDENCE, None
    supporting = tuple(record.attempt_id for record in independent.values())
    operator = payload["threshold"]["operator"]
    bound = payload["threshold"]["value"]
    values = {row.attempt_id: row.value for row in main_summary.raw_observations if row.availability is OBSERVED}
    comparisons = {
        "lt": lambda value: value < bound, "lte": lambda value: value <= bound,
        "gt": lambda value: value > bound, "gte": lambda value: value >= bound,
        "eq": lambda value: value == bound,
    }
    # Crossing = the preregistered requirement is violated.
    outcomes = [not comparisons[operator](values[attempt_id]) for attempt_id in supporting]
    if not any(outcomes):
        return Disposition.NO_DEFICIT_OBSERVED, None
    if not all(outcomes):
        return Disposition.CLASSIFICATION_AMBIGUOUS, None
    declared = tuple(payload["candidate_mechanisms"])
    if not declared:
        return Disposition.NO_MECHANISM_MAPPED, None
    supporting_assessments = tuple(item for item in recovery if item.attempt_id in set(supporting))
    if not supporting_assessments or not any(item.predicate_results for item in supporting_assessments):
        return Disposition.DEFICIT_REPRODUCED, None
    causes = []
    for mechanism in declared:
        if mechanism["cause_id"] not in causes:
            causes.append(mechanism["cause_id"])
    survivors = [
        cause for cause in causes
        if all(any(name == cause and outcome for name, outcome in item.predicate_results)
               for item in supporting_assessments)
    ]
    if len(survivors) != 1:
        return Disposition.CLASSIFICATION_AMBIGUOUS, None
    mapped = [mechanism["mechanism_id"] for mechanism in declared
              if mechanism["cause_id"] == survivors[0]
              and mechanism["addresses_metric_id"] == payload["threshold"]["metric_id"]]
    if not mapped:
        return Disposition.NO_MECHANISM_MAPPED, None
    if len(mapped) > 1:
        return Disposition.CLASSIFICATION_AMBIGUOUS, None
    return Disposition.ELIGIBLE_FOR_LATER_EVALUATION, mapped[0]


def test_reducer_is_pure_deterministic_and_recomputable_from_frozen_inputs():
    prereg, account, recovery = _eligible_baseline()
    recovery = assessments(ATTEMPTS)
    before = (_projection(prereg), _projection(account), _projection(recovery))
    payload_bytes = canonical_bytes(prereg.payload)

    first = derive_disposition(prereg, account, recovery)
    second = derive_disposition(prereg, account, recovery)
    fresh_prereg, fresh_account, _ = case(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]},
                                          recovery=assessments(ATTEMPTS))
    third = derive_disposition(fresh_prereg, fresh_account, assessments(ATTEMPTS))
    assert first == second == third
    assert canonical_bytes(decision_document(first)) == canonical_bytes(decision_document(third))
    assert (first.rule_version, second.rule_version, third.rule_version) == (RULE_VERSION,) * 3
    assert (_projection(prereg), _projection(account), _projection(recovery)) == before
    assert canonical_bytes(prereg.payload) == payload_bytes

    # I/O and nondeterminism sentinels.
    monkeypatch = pytest.MonkeyPatch()
    def forbidden(*args, **kwargs):
        raise AssertionError("the reducer must not touch the environment, clock, socket, or filesystem")
    try:
        monkeypatch.setattr(builtins, "open", forbidden)
        monkeypatch.setattr(Path, "open", forbidden)
        monkeypatch.setattr(socket, "socket", forbidden)
        monkeypatch.setattr(time, "time", forbidden)
        monkeypatch.setattr(random, "random", forbidden)
        monkeypatch.setattr(os, "getenv", forbidden)
        sentinel_result = derive_disposition(prereg, account, recovery)
    finally:
        monkeypatch.undo()
    assert sentinel_result == first

    # Independent recomputation over a matrix of arrangements.
    broken = _payload()
    del broken["artifact_policy_refs"]["decision"]
    records = [att(a, f"process-{i}") for i, a in enumerate(ATTEMPTS, 1)]
    rows = [obs(a, value) for a, value in zip(ATTEMPTS, UNCROSSED)]

    def frozen_triple(values, **kwargs):
        recovery_rows = kwargs.pop("recovery", None)
        preregistration_row, accounting_row, _ = case(values, **kwargs)
        return preregistration_row, accounting_row, tuple(recovery_rows) if recovery_rows is not None else ()

    matrix = [
        frozen_triple(UNCROSSED),
        frozen_triple(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]},
                      recovery=assessments(ATTEMPTS)),
        frozen_triple(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]}),
        frozen_triple(CROSSED, recovery=assessments(ATTEMPTS)),
        frozen_triple((120.0, 131.0, 52.0)),
        frozen_triple(CROSSED, denominator=False, overrides={"candidate_mechanisms": [MECHANISM_A]},
                      recovery=assessments(ATTEMPTS)),
        (
            _unvalidated_preregistration(broken),
            accounting(records, {"query_latency": ("ms", rows)}),
            (),
        ),
    ]
    seen = set()
    for preregistration, accounting_summary, recovery_rows in matrix:
        produced = derive_disposition(preregistration, accounting_summary, recovery_rows)
        independent = _independent_disposition(preregistration, accounting_summary, recovery_rows)
        assert (produced.disposition, produced.eligible_candidate_id) == independent
        seen.add(produced.disposition)
    assert {Disposition.NO_DEFICIT_OBSERVED, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
            Disposition.DEFICIT_REPRODUCED, Disposition.NO_MECHANISM_MAPPED,
            Disposition.CLASSIFICATION_AMBIGUOUS, Disposition.INSUFFICIENT_EVIDENCE,
            Disposition.PRECONDITION_UNMET} <= seen


# --------------------------------------------------------------------------- #
# node 12
# --------------------------------------------------------------------------- #

def test_rule_version_is_frozen_and_reasons_are_structured_codes():
    expected_codes = {
        Disposition.PRECONDITION_UNMET: ("PRECONDITION_POLICY_DENIED", 1),
        Disposition.INVALID_PROTOCOL: ("INVALID_PROTOCOL_ACCOUNTING", 2),
        Disposition.INSUFFICIENT_EVIDENCE: ("INSUFFICIENT_REPETITIONS", 3),
        Disposition.NO_DEFICIT_OBSERVED: ("OUTCOME_CLEAN_NEGATIVE", 4),
        Disposition.DEFICIT_REPRODUCED: ("OUTCOME_DEFICIT_REPRODUCED", 4),
        Disposition.CLASSIFICATION_AMBIGUOUS: ("AMBIGUOUS_MIXED_BOUNDARY_DIRECTION", 5),
        Disposition.NO_MECHANISM_MAPPED: ("NO_MECHANISM_MAPPED", 5),
        Disposition.ELIGIBLE_FOR_LATER_EVALUATION: ("ELIGIBLE_CANDIDATE_SUPPORTED", 6),
    }
    for disposition, result in _one_per_disposition().items():
        code, level = expected_codes[disposition]
        assert result.rule_version == RULE_VERSION == "gate2-decision-v1"
        assert result.disposition is disposition
        assert result.reasons and isinstance(result.reasons, tuple)
        for reason in result.reasons:
            assert isinstance(reason, str)
            assert re.match(REASON_PATTERN, reason)
            assert reason.split(":", 1)[0] in REASON_CODES
        assert code_of(result) == code
        assert REASON_LEVELS[code] == level
        assert result.reasons[1:] == tuple(sorted(result.reasons[1:]))
        document = decision_document(result)
        assert validate_decision_document(document) == result

    # rule_version is invariant under every legal input identity change.
    baseline = run(UNCROSSED)
    assert baseline.rule_version == RULE_VERSION
    probes = (
        {"scenario": "bounded-search-probe-2"},
        {"protocol_version": "2.0"},
        {"preregistration_id": "prereg-probe-2"},
        {"generation_id": "generation-probe-2"},
        {"threshold": {"metric_id": "query_latency", "operator": "lte", "value": 91}},
    )
    for override in probes:
        probed = run(UNCROSSED, overrides=override)
        assert probed.rule_version == RULE_VERSION
        assert probed.disposition is Disposition.NO_DEFICIT_OBSERVED

    # ``schema_version`` is NOT a legal identity probe: the schema const is
    # ``"1.0"`` and an unknown protocol schema version must fail closed at the
    # sealing path (falsifier finding XX-01) rather than reach the reducer.
    with pytest.raises(preregistration_module.UnsupportedSchemaVersionError) as excinfo:
        run(UNCROSSED, overrides={"schema_version": "9.9"})
    assert excinfo.value.code == "UNKNOWN_PROTOCOL_SCHEMA_VERSION"
    # positive control: the frozen const still reduces to the same rule_version.
    assert run(UNCROSSED, overrides={"schema_version": "1.0"}).rule_version == RULE_VERSION

    eligible = _one_per_disposition()[Disposition.ELIGIBLE_FOR_LATER_EVALUATION]
    assert "DETAIL_MECHANISM:mechanism-a" in eligible.reasons
    assert "DETAIL_CAUSE:cause-a" in eligible.reasons
    assert "DETAIL_ATTEMPT:attempt-1" in eligible.reasons
    assert set(REASON_LEVELS) == set(REASON_CODES)


# --------------------------------------------------------------------------- #
# node 13
# --------------------------------------------------------------------------- #

def test_single_or_insufficient_repetition_cannot_claim_clean_negative_or_deficit():
    assert MIN_INDEPENDENT_ATTEMPTS == 3

    # (a)/(b) the same frozen floor applies to the clean-negative direction.
    one = run((40.0,), attempt_ids=("attempt-1",))
    assert one.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(one) == "INSUFFICIENT_REPETITIONS"
    assert one.disposition is not Disposition.NO_DEFICIT_OBSERVED

    two = run(UNCROSSED[:2], attempt_ids=("attempt-1", "attempt-2"))
    assert two.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert code_of(two) == "INSUFFICIENT_REPETITIONS"
    assert two.disposition is not Disposition.NO_DEFICIT_OBSERVED

    # (c) two unanimous crossings can never become a deficit or eligibility.
    three = run(CROSSED[:2], attempt_ids=("attempt-1", "attempt-2"),
                overrides={"candidate_mechanisms": [MECHANISM_A]},
                recovery=assessments(("attempt-1", "attempt-2")))
    assert three.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert three.disposition not in (Disposition.DEFICIT_REPRODUCED, Disposition.ELIGIBLE_FOR_LATER_EVALUATION)
    assert three.eligible_candidate_id is None

    # (d) positive controls on both sides of the floor.
    _, _, clean = case(UNCROSSED)
    assert clean.disposition is Disposition.NO_DEFICIT_OBSERVED
    _, _, reproduced = case(CROSSED, overrides={"candidate_mechanisms": [MECHANISM_A]},
                            recovery=assessments(ATTEMPTS))
    assert reproduced.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert len(reproduced.supporting_attempt_ids) == MIN_INDEPENDENT_ATTEMPTS
    # Every supporting attempt of the reproduced deficit genuinely crosses the
    # single preregistered boundary in the same derived direction.
    bound = 90
    values = dict(zip(ATTEMPTS, CROSSED))
    assert all(values[attempt_id] > bound for attempt_id in reproduced.supporting_attempt_ids)
    assert len({DIRECTION_BY_OPERATOR["lte"] for _ in reproduced.supporting_attempt_ids}) == 1


# --------------------------------------------------------------------------- #
# node 14 (mandated schema/validator structural agreement)
# --------------------------------------------------------------------------- #

def test_decision_schema_and_hand_written_validator_agree_structurally():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert tuple(schema["required"]) == DECISION_DOCUMENT_FIELDS
    assert tuple(schema["properties"]) == DECISION_DOCUMENT_FIELDS
    assert set(schema["required"]) == set(schema["properties"]) == set(decision_module.DECISION_DOCUMENT_FIELDS)
    assert schema["properties"]["schema_version"]["const"] == DECISION_SCHEMA_VERSION
    assert schema["properties"]["record_type"]["const"] == DECISION_RECORD_TYPE
    assert schema["properties"]["rule_version"]["const"] == RULE_VERSION == "gate2-decision-v1"
    assert schema["properties"]["validity"]["enum"] == [member.value for member in ProtocolValidity]
    assert schema["properties"]["disposition"]["enum"] == list(DISPOSITION_VALUES)
    assert set(schema["properties"]["disposition"]["enum"]) == {member.value for member in Disposition}
    assert "null" in schema["properties"]["eligible_candidate_id"]["type"]
    reasons = schema["properties"]["reasons"]
    assert reasons["type"] == "array" and reasons["minItems"] == 1
    assert reasons["items"]["type"] == "string" and reasons["items"]["minLength"] == 1
    assert reasons["items"]["pattern"] == REASON_CODE_PATTERN
    alternation = REASON_CODE_PATTERN.split("(?:", 1)[1].split(")", 1)[0]
    assert set(alternation.split("|")) == set(REASON_CODES)
    assert re.match(REASON_PATTERN, "OUTCOME_CLEAN_NEGATIVE")
    supporting = schema["properties"]["supporting_attempt_ids"]
    assert supporting["type"] == "array" and supporting["uniqueItems"] is True
    assert supporting["items"] == {"type": "string", "minLength": 1}

    for disposition, result in _one_per_disposition().items():
        document = decision_document(result)
        assert tuple(document) == DECISION_DOCUMENT_FIELDS
        assert set(document) == set(schema["required"]) == set(schema["properties"])
        assert document["rule_version"] == schema["properties"]["rule_version"]["const"]
        assert document["disposition"] in schema["properties"]["disposition"]["enum"]
        assert validate_decision_document(document) == result
        assert canonical_bytes(document) == canonical_bytes(decision_document(validate_decision_document(document)))

    # The hand-written validator is strict-closed and rejects drift.
    good = decision_document(_one_per_disposition()[Disposition.NO_DEFICIT_OBSERVED])
    for mutate in (
        lambda doc: doc.update({"unexpected": True}),
        lambda doc: doc.pop("rule_version"),
        lambda doc: doc.update({"rule_version": "gate2-decision-v2"}),
        lambda doc: doc.update({"disposition": "NOT_OBSERVED"}),
        lambda doc: doc.update({"validity": "NOT_OBSERVED"}),
        lambda doc: doc.update({"reasons": []}),
        lambda doc: doc.update({"reasons": ["free text narrative"]}),
        lambda doc: doc.update({"supporting_attempt_ids": ["attempt-1", "attempt-1"]}),
        lambda doc: doc.update({"eligible_candidate_id": "mechanism-a"}),
    ):
        document = dict(good)
        document["reasons"] = list(good["reasons"])
        document["supporting_attempt_ids"] = list(good["supporting_attempt_ids"])
        mutate(document)
        with pytest.raises((TypeError, ValueError)):
            validate_decision_document(document)
