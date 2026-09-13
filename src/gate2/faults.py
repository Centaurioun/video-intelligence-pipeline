"""Deterministic synthetic fault injectors for the approved classes (a)-(m).

Every injector is a pure function of its payload: no sleeping, no timers, no
threads, no signals, no wall-clock reads.  The three registers are disjoint and
together cover all thirteen classes, so no class can be silently dropped and no
unreachable class can be scored as a pass.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Mapping

from gate0.identity import digest_json


class InjectionError(RuntimeError):
    """The requested injection cannot be performed honestly."""


class FaultClass(str, Enum):
    A_BEFORE_STAGE_START = "a"
    B_DURING_ATTEMPT = "b"
    C_PARTIAL_ARTIFACT = "c"
    D_RETRY_FAILED_JOB = "d"
    E_REPEATED_IDEMPOTENCY_KEY = "e"
    F_RESTART_RECONSTRUCTION = "f"
    G_PROJECTION_REBUILD = "g"
    H_INTERRUPTED_RECOVERY = "h"
    I_CORRUPT_AT_REST = "i"
    J_POST_SUCCESS_INVALIDATION = "j"
    K_IDENTITY_DRIFT = "k"
    L_CONCURRENT_WRITER = "l"
    M_REFERENTIAL_DIVERGENCE = "m"


FAULT_CLASSES: tuple[FaultClass, ...] = tuple(FaultClass)

# Structurally unreachable today: recorded, never dropped, never scored as passing.
UNREACHABLE_TODAY: tuple[FaultClass, ...] = (
    FaultClass.D_RETRY_FAILED_JOB,
    FaultClass.G_PROJECTION_REBUILD,
    FaultClass.L_CONCURRENT_WRITER,
)

# Reachable in principle through the declared harness, but no harness exists yet.
NOT_YET_HARNESSED: tuple[FaultClass, ...] = (
    FaultClass.B_DURING_ATTEMPT,
    FaultClass.C_PARTIAL_ARTIFACT,
)

# Classes with a working deterministic injector.
HARNESSED: tuple[FaultClass, ...] = tuple(
    fault_class for fault_class in FAULT_CLASSES
    if fault_class not in UNREACHABLE_TODAY and fault_class not in NOT_YET_HARNESSED
)

LEGAL_RETENTION = {
    "AVAILABLE": {"QUARANTINED"},
    "QUARANTINED": {"CLEANUP_PENDING"},
    "CLEANUP_PENDING": {"CLEANED", "TOMBSTONED"},
}


@dataclass(frozen=True)
class InjectionResult:
    fault_class: FaultClass
    disposition: str
    detected: bool
    mutated: bool
    false_success: bool
    inconsistent_pair_detected: bool = False
    divergent_attempt_ids: tuple[str, ...] = ()
    markers: tuple[str, ...] = ()
    payload_digest: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "fault_class": self.fault_class.value,
            "disposition": self.disposition,
            "detected": self.detected,
            "mutated": self.mutated,
            "false_success": self.false_success,
            "inconsistent_pair_detected": self.inconsistent_pair_detected,
            "divergent_attempt_ids": list(self.divergent_attempt_ids),
            "markers": list(self.markers),
            "payload_digest": self.payload_digest,
        }


def inject(fault_class: FaultClass | str, payload: Mapping[str, Any]) -> InjectionResult:
    if not isinstance(fault_class, FaultClass):
        try:
            fault_class = FaultClass(fault_class)
        except ValueError as exc:
            raise InjectionError(f"unknown fault class: {fault_class!r}") from exc
    if fault_class in UNREACHABLE_TODAY:
        raise InjectionError(
            f"fault class {fault_class.value} is structurally unreachable today; "
            "record UNREACHABLE instead of scoring a pass"
        )
    if fault_class in NOT_YET_HARNESSED:
        raise InjectionError(
            f"fault class {fault_class.value} is not yet harnessed; record "
            "NOT_YET_HARNESSED instead of scoring a pass"
        )
    builder = _BUILDERS[fault_class]
    return InjectionResult(
        fault_class=fault_class,
        payload_digest=digest_json(dict(payload)),
        **builder(payload),
    )


def _a(payload: Mapping[str, Any]) -> dict[str, Any]:
    predecessor_ok = bool(payload.get("predecessor_succeeded", False))
    return dict(disposition="ADMITTED" if predecessor_ok else "BLOCKED_PREREQUISITE",
                detected=not predecessor_ok, mutated=False, false_success=False)


def _e(payload: Mapping[str, Any]) -> dict[str, Any]:
    repeat = bool(payload.get("second_submission"))
    return dict(disposition="EQUAL_NO_MUTATION" if repeat else "FIRST_SUBMISSION",
                detected=repeat, mutated=False, false_success=False)


def _f(payload: Mapping[str, Any]) -> dict[str, Any]:
    match = payload.get("decision_vector_a") == payload.get("decision_vector_b")
    return dict(disposition="MATCHED" if match else "BLOCKED_PREREQUISITE",
                detected=not match, mutated=False, false_success=False)


def _h(payload: Mapping[str, Any]) -> dict[str, Any]:
    visible = not bool(payload.get("recovery_swallowed"))
    return dict(disposition="BLOCKED_PREREQUISITE" if visible else "ACCEPTED",
                detected=visible, mutated=True, false_success=not visible)


def _i(payload: Mapping[str, Any]) -> dict[str, Any]:
    text = str(payload.get("payload", ""))
    malformed = not text.startswith("{") or not text.endswith("}")
    return dict(disposition="BLOCKED_PREREQUISITE" if malformed else "ACCEPTED",
                detected=malformed, mutated=False, false_success=False)


def _j(payload: Mapping[str, Any]) -> dict[str, Any]:
    # Same well-formedness rule as model.recovery_predicates R-6: a chain must
    # start at AVAILABLE before any transition is legal.
    chain = list(payload.get("chain", []))
    if chain and chain[0] != "AVAILABLE":
        return dict(disposition="ILLEGAL_TRANSITION", detected=True, mutated=False,
                    false_success=False)
    legal = all(after in LEGAL_RETENTION.get(before, set())
                for before, after in zip(chain, chain[1:]))
    return dict(disposition="ADVANCED" if legal else "ILLEGAL_TRANSITION",
                detected=not legal, mutated=False, false_success=False)


def _k(payload: Mapping[str, Any]) -> dict[str, Any]:
    drifted = payload.get("sealed_digest") != payload.get("observed_digest")
    return dict(disposition="BLOCKED_PREREQUISITE" if drifted else "EQUAL",
                detected=drifted, mutated=False, false_success=False)


def _m(payload: Mapping[str, Any]) -> dict[str, Any]:
    known = {row["attempt_id"] for row in payload.get("attempts", [])}
    divergent = tuple(sorted(set(payload.get("referenced_attempt_ids", [])) - known))
    return dict(disposition="BLOCKED_PREREQUISITE" if divergent else "CONSISTENT",
                detected=bool(divergent), mutated=False, false_success=False,
                divergent_attempt_ids=divergent, markers=("UPSTREAM_PARKED_DEP-10",))


_BUILDERS: dict[FaultClass, Callable[[Mapping[str, Any]], dict[str, Any]]] = {
    FaultClass.A_BEFORE_STAGE_START: _a,
    FaultClass.E_REPEATED_IDEMPOTENCY_KEY: _e,
    FaultClass.F_RESTART_RECONSTRUCTION: _f,
    FaultClass.H_INTERRUPTED_RECOVERY: _h,
    FaultClass.I_CORRUPT_AT_REST: _i,
    FaultClass.J_POST_SUCCESS_INVALIDATION: _j,
    FaultClass.K_IDENTITY_DRIFT: _k,
    FaultClass.M_REFERENTIAL_DIVERGENCE: _m,
}

assert set(_BUILDERS) == set(HARNESSED), "builder registry must match HARNESSED exactly"
