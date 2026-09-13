"""Per-class positive and false-suggestion cases for criterion M3-4.

Each case names the measured pattern that establishes the class, the pattern
that would falsely suggest it, and the discriminator that separates the two.
The errno=8 precedent is the C1 case, discriminated by C7.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from gate2.decision import DeficitClass


@dataclass(frozen=True)
class DiscriminationCase:
    case_id: str
    deficit_class: DeficitClass
    establishing_pattern: str
    false_suggestion: str
    distinguisher: str
    positive_signals: Mapping[str, bool]
    false_signals: Mapping[str, bool]


ERRNO8_SIGNALS: dict[str, object] = {
    "named_resource": False,
    "bounded": False,
    "coverage_complete": True,
    "resolver_errno": True,
}


def errno8_verdict(signals: Mapping[str, object] | None = None) -> str:
    """Decide the errno=8 precedent from signals.

    A resolver failure read as a sandbox capacity denial must NOT classify as a
    capacity deficit, because capacity requires a named, bounded resource.
    """
    from gate2.decision import DeficitClass, classify_signals
    observed = ERRNO8_SIGNALS if signals is None else signals
    return "CAPACITY" if classify_signals(observed) is DeficitClass.C1 else "NOT_CAPACITY"


@dataclass(frozen=True)
class DiscriminationResult:
    case_id: str
    positive_detected: bool
    false_suggestion_rejected: bool


def _case(case_id, deficit_class, establishing, false_suggestion, distinguisher,
          positive, false) -> DiscriminationCase:
    return DiscriminationCase(case_id, deficit_class, establishing, false_suggestion,
                              distinguisher, positive, false)


DISCRIMINATION_CASES: tuple[DiscriminationCase, ...] = (
    _case("errno8_as_capacity", DeficitClass.C1,
          "a named resource, measured deterministically, exceeds a preregistered bound with correctness preserved",
          "a resolver errno=8 read as a sandbox capacity denial",
          "capacity requires a named bounded resource; the observability class supplies the discriminator",
          {"named_resource": True, "bounded": True, "coverage_complete": True},
          {"named_resource": False, "bounded": False, "coverage_complete": True}),
    _case("cold_start_as_latency", DeficitClass.C2,
          "repeated runs with a named clock and defined unit show the distribution crossing a preregistered deadline",
          "a single cold sample presented as a distribution",
          "latency needs declared repetitions and a defined unit; a single sample is not a distribution",
          {"repetitions": 3, "defined_unit": True, "deadline_declared": True},
          {"repetitions": 1, "defined_unit": True, "deadline_declared": False}),
    _case("expiry_as_data_loss", DeficitClass.C3,
          "a SUCCEEDED attempt's declared output is absent after a preregistered interruption and not exactly rebuildable",
          "bytes removed under a declared retention expiry with a retained tombstone",
          "durability loss is unaccounted absence; expiry is declared unavailability with a legal retention transition",
          {"absent": True, "not_rebuildable": True, "illegal_transition": True},
          {"absent": True, "not_rebuildable": False, "illegal_transition": False}),
    _case("distinct_attempts_as_duplication", DeficitClass.C4,
          "two executors duplicate one idempotency key, or a rebuilt projection diverges from recorded state",
          "two attempts sharing an input digest but differing in config digest, which are legitimately distinct",
          "compare the full idempotency-key input set, not a single digest",
          {"same_full_key": True, "divergent_state": True},
          {"same_full_key": False, "divergent_state": False}),
    _case("cold_rebuild_as_recovery_time", DeficitClass.C5,
          "a preregistered interruption followed by measured attempt and event counts to reach the declared target state",
          "the wall clock of a full cold rebuild that is not attributable to recovery",
          "recovery is defined by target state and counted events, not by seconds alone",
          {"interruption_preregistered": True, "counted_events": True, "target_state_reached": True},
          {"interruption_preregistered": False, "counted_events": False, "target_state_reached": True}),
    _case("invalidation_as_amplification", DeficitClass.C6,
          "one non-invalidating fault produces superlinear growth in failed targets with an identical planned denominator",
          "a policy failure that invalidates the whole run and therefore trivially amplifies",
          "the triggering fault must be non-invalidating and the planned denominator identical across arms",
          {"fault_non_invalidating": True, "denominator_identical": True, "superlinear": True},
          {"fault_non_invalidating": False, "denominator_identical": False, "superlinear": True}),
    _case("missing_carrier_as_missing_fact", DeficitClass.C7,
          "a deterministic audit shows the required quantity has no carrier in the frozen artifact set",
          "a value that is unavailable, which is the NOT_OBSERVED status rather than a carrier defect",
          "NOT_OBSERVED means the fact is unavailable; observability means the apparatus cannot carry it even when available",
          {"carrier_absent": True, "fact_available": True},
          {"carrier_absent": False, "fact_available": False}),
)

_BY_ID = {case.case_id: case for case in DISCRIMINATION_CASES}


def run_discrimination(case: DiscriminationCase) -> DiscriminationResult:
    """A case passes when the signals DERIVE its class and the false signals do not.

    The class is derived by ``gate2.decision.classify_signals``; it is never read
    from the case's declared label, so flipping a single signal symbol flips the
    result.
    """
    from gate2.decision import classify_signals
    positive_detected = classify_signals(case.positive_signals) is case.deficit_class
    false_rejected = classify_signals(case.false_signals) is not case.deficit_class
    return DiscriminationResult(case.case_id, positive_detected, false_rejected)


def case_for(case_id: str) -> DiscriminationCase:
    return _BY_ID[case_id]
