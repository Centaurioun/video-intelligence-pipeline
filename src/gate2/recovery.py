"""Pure before/after recovery comparison against Root-C's observed oracle (Task 6).

``evaluate_recovery`` is a pure function of the frozen fault records and two
read-only Root-C observations: it holds no hidden state, reads no wall clock,
generates no uuid4, and never writes.  Recovery is asserted ONLY against what
Root-C's own read-only observation surface exposes -- the authoritative SQLite
committed row/byte counts and whether the committed prefix is readable and
queryable.  There is no general crash, power-loss, rollback or reconstruction
claim anywhere in this module.

Precedence (decision D-L-2, adjudication ``G1_CONFIRMED_INJECTION``)
-------------------------------------------------------------------
1. HARNESS FAILURE (``harness_failed=True``) -- the harness could not prove it
   reached the declared point.  This is protocol invalidity, not evidence about
   Root-C, and the assessment is ``NOT_OBSERVED``.
2. UNCONFIRMED injection (``event.confirmed`` is not True, harness did not fail)
   -- the declared fault is NEVER scored as observed: ``NOT_OBSERVED`` with a
   reason, no predicate results, and certainly not a deficit.
3. WRONG FAULT POINT (confirmed, but ``event.injection_point`` !=
   ``spec.injection_point``) -- the declared point was not observed; the
   actually-observed point is recorded.
4. Otherwise the fault WAS observed: the closed predicate set is evaluated over
   the before/after observations and ``availability=OBSERVED``.  Note that
   availability is about *observation*: a confirmed fault whose recovery
   invariant is violated is still ``OBSERVED`` with
   ``invariant_preserved=False``.

Why these predicates
--------------------
The read-only observation record exposes the SQLite-authoritative committed
rows/bytes plus query availability.  The remaining committed-state corruption
conditions are observed *through* those facts rather than re-derived here: a
manifest mirror ahead of SQLite, a short vector file and unaligned committed
bytes all make the query opener fail closed, which surfaces as an unavailable
query leg, and an internally inconsistent (rows, bytes) pair is exactly what
``after_committed_prefix_consistent`` checks.  This keeps the oracle on the
authoritative surface instead of inventing a second product check.
"""
from __future__ import annotations

from typing import Any, Mapping, Optional

from gate0.identity import opaque_id
from gate2 import faults
from gate2.contracts import Availability, FaultEvent, FaultSpec, RecoveryAssessment
from gate2.contracts import RootCObservation as ContractRootCObservation
from gate2.rootc_observe import RootCObservation
from persistent_local_index.storage import DEFAULT_ROW_WIDTH_BYTES

__all__ = (
    "RECOVERY_PREDICATES",
    "evaluate_recovery",
    "recovery_assessment_document",
    "recovery_oracle",
)

#: Closed recovery predicate vocabulary, in evaluation order.
RECOVERY_PREDICATES: tuple[str, ...] = (
    "after_committed_rows_observed",
    "after_committed_bytes_observed",
    "after_committed_prefix_consistent",
    "after_query_path_available",
    "committed_rows_not_regressed",
    "committed_bytes_not_regressed",
)

#: What each predicate is actually derived from (documentation, not a claim).
PREDICATE_DERIVATIONS: Mapping[str, str] = {
    "after_committed_rows_observed": "after.committed_rows is a non-negative integer",
    "after_committed_bytes_observed": "after.committed_bytes is a non-negative integer",
    "after_committed_prefix_consistent": (
        "after.committed_bytes == after.committed_rows * Root-C row width"
    ),
    "after_query_path_available": (
        "after.query_result is present and the observation records no unavailability"
    ),
    "committed_rows_not_regressed": "after.committed_rows >= before.committed_rows",
    "committed_bytes_not_regressed": "after.committed_bytes >= before.committed_bytes",
}


def recovery_oracle() -> Mapping[str, str]:
    """The closed predicate vocabulary with the Root-C fact each predicate reads."""
    return dict(PREDICATE_DERIVATIONS)


def _count(value: Any) -> Optional[int]:
    return value if type(value) is int and value >= 0 else None


def _facts(observation: Any, *, label: str) -> dict:
    """Normalise one read-only observation into the oracle's fact map."""
    if isinstance(observation, RootCObservation):
        not_observed = dict(observation.not_observed or {})
        return {
            "committed_rows": observation.committed_rows,
            "committed_bytes": observation.committed_bytes,
            "query_available": bool(
                observation.query_result is not None and not not_observed
            ),
            "not_observed": not_observed,
        }
    if isinstance(observation, ContractRootCObservation):
        payload = observation.value
        if isinstance(payload, Mapping):
            return dict(payload)
        return {observation.predicate: payload, "availability": observation.availability.value}
    if isinstance(observation, Mapping):
        return dict(observation)
    raise TypeError(
        f"{label} must be a gate2.rootc_observe.RootCObservation, a"
        " gate2.contracts.RootCObservation, or a fact mapping"
    )


def _predicate_results(before: Mapping[str, Any], after: Mapping[str, Any]) -> tuple:
    before_rows = _count(before.get("committed_rows"))
    before_bytes = _count(before.get("committed_bytes"))
    after_rows = _count(after.get("committed_rows"))
    after_bytes = _count(after.get("committed_bytes"))
    consistent = (
        after_rows is not None
        and after_bytes is not None
        and after_bytes == after_rows * DEFAULT_ROW_WIDTH_BYTES
    )
    return (
        ("after_committed_rows_observed", after_rows is not None),
        ("after_committed_bytes_observed", after_bytes is not None),
        ("after_committed_prefix_consistent", consistent),
        ("after_query_path_available", bool(after.get("query_available"))),
        (
            "committed_rows_not_regressed",
            before_rows is not None and after_rows is not None and after_rows >= before_rows,
        ),
        (
            "committed_bytes_not_regressed",
            before_bytes is not None and after_bytes is not None and after_bytes >= before_bytes,
        ),
    )


def evaluate_recovery(
    spec: FaultSpec,
    event: FaultEvent,
    before: Any,
    after: Any,
    *,
    injection: Optional[faults.InjectionRecord] = None,
) -> RecoveryAssessment:
    """Compare before/after Root-C observations against the preregistered oracle.

    The binding three-argument call form is preserved; ``injection`` optionally
    supplies the typed :class:`gate2.faults.InjectionRecord` that justifies the
    event, which is cross-checked against the event rather than trusted.  Without
    it, the harness-failure distinction is still derivable because
    :data:`gate2.faults.HARNESS_FAILED_INJECTION_POINT` is part of the closed
    injection vocabulary carried by the frozen ``FaultEvent``.
    """
    if not isinstance(spec, FaultSpec):
        raise TypeError("spec must be FaultSpec")
    if not isinstance(event, FaultEvent):
        raise TypeError("event must be FaultEvent")
    if event.fault_id != spec.fault_id:
        raise faults.FaultModelError(
            f"FAULT_EVENT_SPEC_MISMATCH:{event.fault_id}!={spec.fault_id}"
        )
    if injection is not None:
        if not isinstance(injection, faults.InjectionRecord):
            raise TypeError("injection must be gate2.faults.InjectionRecord")
        if injection.event_id != event.event_id:
            raise faults.FaultModelError("INJECTION_RECORD_EVENT_MISMATCH")
        if injection.fault_id != event.fault_id:
            raise faults.FaultModelError("INJECTION_RECORD_FAULT_MISMATCH")
        if injection.confirmed != event.confirmed:
            raise faults.FaultConfirmationError("INJECTION_RECORD_CONTRADICTS_EVENT")
        if injection.injection_point != event.injection_point:
            raise faults.FaultModelError("INJECTION_RECORD_POINT_MISMATCH")

    before_facts = _facts(before, label="before")
    after_facts = _facts(after, label="after")
    # Deterministic identity: derived from the event, never from a clock, pid or uuid4.
    assessment_id = f"recovery-{event.event_id}"

    harness_failed = (
        injection is not None and injection.kind is faults.InjectionKind.HARNESS_FAILED
    ) or event.injection_point == faults.HARNESS_FAILED_INJECTION_POINT
    if harness_failed:
        reason = injection.reason if injection is not None and injection.reason else None
        if not reason:
            reason = "the declared injection point was not proven to execute"
        return RecoveryAssessment(
            assessment_id=assessment_id,
            run_id=event.run_id,
            attempt_id=event.attempt_id,
            predicate_results=(),
            invariant_preserved=False,
            availability=Availability.NOT_OBSERVED,
            observed_fault_point=None,
            injection_confirmed=False,
            harness_failed=True,
            reason=f"HARNESS_FAILED:{reason}",
        )

    if event.confirmed is not True:
        label = injection.kind.value if injection is not None else "UNPROVEN"
        return RecoveryAssessment(
            assessment_id=assessment_id,
            run_id=event.run_id,
            attempt_id=event.attempt_id,
            predicate_results=(),
            invariant_preserved=False,
            availability=Availability.NOT_OBSERVED,
            observed_fault_point=None,
            injection_confirmed=False,
            harness_failed=False,
            reason=f"INJECTION_NOT_CONFIRMED:{label}:{event.injection_point}",
        )

    if event.injection_point != spec.injection_point:
        return RecoveryAssessment(
            assessment_id=assessment_id,
            run_id=event.run_id,
            attempt_id=event.attempt_id,
            predicate_results=(),
            invariant_preserved=False,
            availability=Availability.NOT_OBSERVED,
            observed_fault_point=event.injection_point,
            injection_confirmed=True,
            harness_failed=False,
            reason=(
                f"WRONG_FAULT_POINT:declared={spec.injection_point}"
                f":observed={event.injection_point}"
            ),
        )

    predicate_results = _predicate_results(before_facts, after_facts)
    return RecoveryAssessment(
        assessment_id=assessment_id,
        run_id=event.run_id,
        attempt_id=event.attempt_id,
        predicate_results=predicate_results,
        invariant_preserved=all(result for _, result in predicate_results),
        availability=Availability.OBSERVED,
        observed_fault_point=event.injection_point,
        injection_confirmed=True,
        harness_failed=False,
        reason=None,
    )


def recovery_assessment_document(assessment: RecoveryAssessment) -> dict:
    """The strict-closed wire form of one widened recovery assessment.

    ``record_id`` is derived from the row's own identity so that this standalone
    wire form is schema-valid on its own; the bundle path
    (``artifacts.recovery_document``) derives exactly the same value.
    """
    if not isinstance(assessment, RecoveryAssessment):
        raise TypeError("assessment must be RecoveryAssessment")
    return {
        "record_id": opaque_id(
            "recovery",
            [assessment.run_id, assessment.attempt_id, assessment.assessment_id],
        ),
        "record_kind": "RECOVERY_ASSESSMENT",
        "assessment_id": assessment.assessment_id,
        "run_id": assessment.run_id,
        "attempt_id": assessment.attempt_id,
        "predicate_results": [
            {"name": name, "result": result}
            for name, result in assessment.predicate_results
        ],
        "invariant_preserved": assessment.invariant_preserved,
        "availability": assessment.availability.value,
        "observed_fault_point": assessment.observed_fault_point,
        "injection_confirmed": assessment.injection_confirmed,
        "harness_failed": assessment.harness_failed,
        "reason": assessment.reason,
    }
