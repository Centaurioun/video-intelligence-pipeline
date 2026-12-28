"""Deterministic synthetic fault injectors for the H3-F02 apparatus."""

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
from typing import Any, Callable, Mapping


class Capability(str, Enum):
    HARNESSED = "HARNESSED"
    NOT_YET_HARNESSED = "NOT_YET_HARNESSED"
    UNREACHABLE = "UNREACHABLE"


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


class InjectionError(ValueError):
    pass


FAULT_CLASSES = tuple(FaultClass)
_UNREACHABLE = {FaultClass.D_RETRY_FAILED_JOB, FaultClass.G_PROJECTION_REBUILD}
_NOT_YET_HARNESSED = {FaultClass.B_DURING_ATTEMPT, FaultClass.C_PARTIAL_ARTIFACT}
_HARNESSED = set(FAULT_CLASSES) - _UNREACHABLE - _NOT_YET_HARNESSED

_ALLOWED_INVALIDATION_TRANSITIONS: dict[str, frozenset[str]] = {
    "AVAILABLE": frozenset({"QUARANTINED"}),
    "QUARANTINED": frozenset({"CLEANUP_PENDING"}),
    "CLEANUP_PENDING": frozenset({"CLEANED", "TOMBSTONED"}),
}


@dataclass(frozen=True)
class InjectionResult:
    fault_class: FaultClass
    disposition: str
    detected: bool
    details: Mapping[str, Any]
    payload_digest: str


def _fault(value: FaultClass | str) -> FaultClass:
    if isinstance(value, FaultClass):
        return value
    try:
        return FaultClass(value)
    except (ValueError, TypeError) as exc:
        raise InjectionError(f"unknown fault class: {value!r}") from exc


def capability(fault_class: FaultClass | str) -> Capability:
    fault_class = _fault(fault_class)
    if fault_class in _HARNESSED:
        return Capability.HARNESSED
    if fault_class in _NOT_YET_HARNESSED:
        return Capability.NOT_YET_HARNESSED
    return Capability.UNREACHABLE


def _decode_json(text: str) -> tuple[bool, Any]:
    try:
        return True, json.loads(text)
    except json.JSONDecodeError:
        return False, None


def _has_corrupt_nested_payload(decoded: Any) -> bool:
    if not isinstance(decoded, dict):
        return False
    nested = decoded.get("payload")
    if not isinstance(nested, str) or not nested.lstrip().startswith("{"):
        return False
    nested_ok, _ = _decode_json(nested)
    return not nested_ok


def _handle_before_stage_start(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    detected = not bool(payload.get("predecessor_succeeded", False))
    disposition = "BLOCKED_PREREQUISITE" if detected else "ADMITTED"
    return detected, {"disposition": disposition}


def _handle_repeated_idempotency_key(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    detected = bool(payload.get("second_submission", False))
    disposition = "EQUAL_NO_MUTATION" if detected else "FIRST_SUBMISSION"
    return detected, {"disposition": disposition}


def _handle_restart_reconstruction(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    detected = payload.get("decision_vector_a") != payload.get("decision_vector_b")
    disposition = "BLOCKED_PREREQUISITE" if detected else "MATCHED"
    return detected, {"disposition": disposition}


def _handle_interrupted_recovery(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    if payload.get("interruption_observed") is not True:
        return False, {"disposition": "ACCEPTED", "false_success": False}
    recovery_swallowed = payload.get("recovery_swallowed")
    if recovery_swallowed is True:
        return True, {"disposition": "FALSE_SUCCESS", "false_success": True}
    if recovery_swallowed is not False:
        return False, {"disposition": "RECOVERY_OUTCOME_NOT_OBSERVED", "false_success": False}
    return True, {"disposition": "BLOCKED_PREREQUISITE", "false_success": False}


def _handle_corrupt_at_rest(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    ok, decoded = _decode_json(str(payload.get("payload", "")))
    detected = (not ok) or _has_corrupt_nested_payload(decoded)
    disposition = "BLOCKED_PREREQUISITE" if detected else "ACCEPTED"
    return detected, {"disposition": disposition}


def _handle_post_success_invalidation(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    chain = list(payload.get("chain", []))
    if not chain:
        return False, {"disposition": "ADVANCED"}
    if chain[0] != "AVAILABLE":
        return True, {"disposition": "ILLEGAL_TRANSITION"}
    legal = all(
        after in _ALLOWED_INVALIDATION_TRANSITIONS.get(before, frozenset())
        for before, after in zip(chain, chain[1:])
    )
    detected = not legal
    disposition = "ILLEGAL_TRANSITION" if detected else "ADVANCED"
    return detected, {"disposition": disposition}


def _handle_identity_drift(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    detected = payload.get("sealed_digest") != payload.get("observed_digest")
    disposition = "BLOCKED_PREREQUISITE" if detected else "EQUAL"
    return detected, {"disposition": disposition}


def _handle_concurrent_writer(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    writers = sorted(str(writer) for writer in payload.get("writers", []))
    schedule = tuple((writer, turn) for turn, writer in enumerate(writers))
    detected = len(set(writers)) > 1
    disposition = "WRITE_CONFLICT" if detected else "NO_CONFLICT"
    return detected, {"schedule": schedule, "disposition": disposition}


def _handle_referential_divergence(payload: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    known = {str(row["attempt_id"]) for row in payload.get("attempts", [])}
    referenced = set(map(str, payload.get("referenced_attempt_ids", [])))
    divergent = tuple(sorted(referenced - known))
    detected = bool(divergent)
    disposition = "BLOCKED_PREREQUISITE" if detected else "CONSISTENT"
    return detected, {"divergent_attempt_ids": divergent, "disposition": disposition}


_FaultHandler = Callable[[Mapping[str, Any]], tuple[bool, dict[str, Any]]]

_HANDLERS: Mapping[FaultClass, _FaultHandler] = {
    FaultClass.A_BEFORE_STAGE_START: _handle_before_stage_start,
    FaultClass.E_REPEATED_IDEMPOTENCY_KEY: _handle_repeated_idempotency_key,
    FaultClass.F_RESTART_RECONSTRUCTION: _handle_restart_reconstruction,
    FaultClass.H_INTERRUPTED_RECOVERY: _handle_interrupted_recovery,
    FaultClass.I_CORRUPT_AT_REST: _handle_corrupt_at_rest,
    FaultClass.J_POST_SUCCESS_INVALIDATION: _handle_post_success_invalidation,
    FaultClass.K_IDENTITY_DRIFT: _handle_identity_drift,
    FaultClass.L_CONCURRENT_WRITER: _handle_concurrent_writer,
    FaultClass.M_REFERENTIAL_DIVERGENCE: _handle_referential_divergence,
}


def inject(fault_class: FaultClass | str, payload: Mapping[str, Any]) -> InjectionResult:
    """Evaluate a deterministic synthetic condition without mutating its payload."""
    fault_class = _fault(fault_class)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    state = capability(fault_class)
    if state is not Capability.HARNESSED:
        return InjectionResult(fault_class, state.value, False, {}, digest)

    detected, details = _HANDLERS[fault_class](payload)
    # PASS is reserved for a HARNESSED injector that detected the requested fault.
    disposition = "PASS" if detected else "NOT_TRIGGERED"
    return InjectionResult(fault_class, disposition, detected, details, digest)
