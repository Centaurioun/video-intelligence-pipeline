"""The approved Gate-2 evidence-to-mechanism decision procedure.

Implements design sections 9.4-9.8: steps S5/S7, dispositions BR-1..BR-9,
deficit classes C1..C7, and the nine mechanisms.  Every mechanism row carries
``adoption: false``; no branch may recommend a mechanism.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping

from gate0.identity import digest_json
from gate2.measure import NOT_OBSERVED, Measurement


class DeficitClass(str, Enum):
    C1 = "C1-capacity"
    C2 = "C2-latency"
    C3 = "C3-durability"
    C4 = "C4-concurrency"
    C5 = "C5-recovery-time"
    C6 = "C6-failure-amplification"
    C7 = "C7-observability"


class Disposition(str, Enum):
    NO_DEFICIT_OBSERVED = "BR-1"
    RUN_INVALID_POLICY_OR_IDENTITY = "BR-2"
    PROTOCOL_INVALID = "BR-3"
    DEFICIT_NOT_REPRODUCED = "BR-4"
    CLASSIFICATION_AMBIGUOUS = "BR-5"
    NO_MECHANISM_MAPPED = "BR-6"
    INSUFFICIENT_OBSERVABILITY = "BR-7"
    MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION = "BR-8"
    PRECONDITION_UNMET = "BR-9"


MECHANISMS: tuple[str, ...] = (
    "persistence",
    "cache",
    "queue",
    "scheduler",
    "retry-backoff",
    "lease",
    "vector-persistence",
    "drive-materialization",
    "proxy-lifecycle",
)

# At most one mechanism per deficit class.  C1 and C7 map to none: a capacity
# bound (C1) needs the resource named and bounded before a mechanism is even
# discussable, and an observability defect (C7) terminates at BR-7.
MECHANISM_BY_CLASS: dict[DeficitClass, tuple[str, ...]] = {
    DeficitClass.C1: (),
    DeficitClass.C2: ("scheduler",),
    DeficitClass.C3: ("persistence",),
    DeficitClass.C4: ("lease",),
    DeficitClass.C5: ("retry-backoff",),
    DeficitClass.C6: ("queue",),
    DeficitClass.C7: (),
}

REQUIRED_MEASURED_PATTERN: dict[str, str] = {
    "persistence": "a SUCCEEDED attempt's declared output absent after a preregistered interruption and not exactly rebuildable, with conservation broken",
    "cache": "repeated work over identical idempotency keys exceeding a preregistered share",
    "queue": "measured arrival rate exceeding deterministic service rate under the frozen workload",
    "scheduler": "measured starvation of a declared target, or a makespan regression against the serial baseline",
    "retry-backoff": "measured recurrence of a transient failure class where retry-as-new-attempt succeeds",
    "lease": "measured duplicate execution of one idempotency key by two or more executors",
    "vector-persistence": "measured rebuild-time share above the preregistered bound with representation digests fixed",
    "drive-materialization": "measured coverage shortfall attributable to unavailable bytes, with an effective ALLOW decision",
    "proxy-lifecycle": "measured orphan/leak count above zero after a preregistered lifecycle protocol",
}


def classify_signals(signals: Mapping[str, Any]) -> "DeficitClass | None":
    """Derive at most one deficit class from measured signals.

    The class is *derived from the signals*, never read off a declared label, so
    flipping a signal changes the verdict.  ``None`` means no class is
    established.  Rules follow the design's discrimination summary.
    """
    def on(name: str) -> bool:
        return bool(signals.get(name, False))

    def at_least(name: str, threshold: int) -> bool:
        value = signals.get(name, 0)
        return isinstance(value, int) and not isinstance(value, bool) and value >= threshold

    if on("named_resource") and on("bounded") and on("coverage_complete"):
        return DeficitClass.C1
    if at_least("repetitions", 2) and on("defined_unit") and on("deadline_declared"):
        return DeficitClass.C2
    if on("absent") and on("not_rebuildable") and on("illegal_transition"):
        return DeficitClass.C3
    if on("same_full_key") and on("divergent_state"):
        return DeficitClass.C4
    if on("interruption_preregistered") and on("counted_events") and on("target_state_reached"):
        return DeficitClass.C5
    if on("fault_non_invalidating") and on("denominator_identical") and on("superlinear"):
        return DeficitClass.C6
    if on("carrier_absent") and on("fact_available"):
        return DeficitClass.C7
    return None


@dataclass(frozen=True)
class DecisionResult:
    disposition: Disposition
    mechanism_eligible: bool
    smallest_missing_mechanism: str | None
    mechanisms: tuple[dict[str, Any], ...]
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        document = {
            "disposition": self.disposition.value,
            "mechanism_eligible": self.mechanism_eligible,
            "smallest_missing_mechanism": self.smallest_missing_mechanism,
            "mechanisms": list(self.mechanisms),
            "notes": list(self.notes),
        }
        document["disposition_digest"] = digest_json(document)
        return document


def _rows(eligible_for: str | None) -> tuple[dict[str, Any], ...]:
    return tuple({
        "mechanism": name,
        "adoption": False,
        "eligible_for_later_evaluation": name == eligible_for,
        "required_measured_pattern": REQUIRED_MEASURED_PATTERN[name],
    } for name in MECHANISMS)


def _result(disposition: Disposition, note: str,
            eligible: str | None = None) -> DecisionResult:
    return DecisionResult(disposition, eligible is not None, eligible, _rows(eligible), (note,))


def decide(*, bounds: Mapping[str, float], observations: Mapping[str, Measurement],
           classification: Mapping[str, Any], unmet_preconditions: tuple[str, ...] = (),
           policy_decision: str = "ALLOW", crossing_reproduced: bool = True,
           protocol_valid: bool = True) -> DecisionResult:
    """Apply steps S5 and S7 and return exactly one disposition."""
    if unmet_preconditions:
        return _result(Disposition.PRECONDITION_UNMET,
                       f"unmet preconditions: {','.join(unmet_preconditions)}")
    if policy_decision != "ALLOW":
        return _result(Disposition.RUN_INVALID_POLICY_OR_IDENTITY,
                       "policy/identity failure invalidates the run; no deficit inference")
    if not protocol_valid:
        return _result(Disposition.PROTOCOL_INVALID,
                       "coverage, binding or evidence-shape defect; no deficit inference")

    crossing: list[DeficitClass] = []
    carrier_missing = False
    for metric_id, bound in bounds.items():
        measurement = observations.get(metric_id)
        if measurement is None or measurement.value is NOT_OBSERVED:
            carrier_missing = True
            continue
        if measurement.value > bound:
            mapped = classification.get(metric_id)
            crossing.extend(mapped if isinstance(mapped, tuple) else (mapped,))

    if not crossing:
        if carrier_missing:
            return _result(Disposition.INSUFFICIENT_OBSERVABILITY,
                           "no artifact carrier exists for a preregistered bound")
        return _result(Disposition.NO_DEFICIT_OBSERVED,
                       "the simpler design met every preregistered bound")

    if not crossing_reproduced:
        return _result(Disposition.DEFICIT_NOT_REPRODUCED, "the crossing did not reproduce")

    distinct = set(crossing)
    if len(distinct) > 1:
        return _result(Disposition.CLASSIFICATION_AMBIGUOUS,
                       "more than one deficit class survived falsification")

    deficit_class = crossing[0]
    if deficit_class is DeficitClass.C7:
        return _result(Disposition.INSUFFICIENT_OBSERVABILITY,
                       "observability deficit terminates at BR-7 and justifies no mechanism")

    mapped = MECHANISM_BY_CLASS.get(deficit_class, ())
    if not mapped:
        return _result(Disposition.NO_MECHANISM_MAPPED,
                       f"no listed mechanism addresses {deficit_class.value}")

    return _result(Disposition.MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION,
                   "adoption still requires separate authority and a second preregistered comparison",
                   eligible=mapped[0])
