"""The Gate-2 branch-closure register for fault classes (a)-(m).

One row per class, recording its register and, where it cannot be exercised, the
structural reason.  This is criterion M2-8's machine-readable artifact.
"""
from __future__ import annotations

from typing import Any

from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    FaultClass,
)

_REASONS: dict[FaultClass, str] = {
    FaultClass.B_DURING_ATTEMPT: "CLI-reachable side-effect boundaries exist but no PYTHONPATH shim harness is built yet",
    FaultClass.C_PARTIAL_ARTIFACT: "live injection needs the same shim; only offline state synthesis exists",
    FaultClass.D_RETRY_FAILED_JOB: "structurally unreachable: the stage-level terminal-row block precedes attempt-level retry",
    FaultClass.G_PROJECTION_REBUILD: "no Gate-0 rebuild entrypoint; the projection is co-located with its records",
    FaultClass.L_CONCURRENT_WRITER: "out of envelope: the portfolio fixes one writer per Gate branch",
}

_CROSS_REFERENCE: dict[FaultClass, str] = {
    FaultClass.D_RETRY_FAILED_JOB: "UPSTREAM_PARKED_DEP-2",
    FaultClass.G_PROJECTION_REBUILD: "UPSTREAM_PARKED_DEP-4",
}

REPRESENTATIVE_PAYLOADS: dict[FaultClass, dict[str, Any]] = {
    FaultClass.A_BEFORE_STAGE_START: {"manifest": {"stage_transitions": []}},
    FaultClass.E_REPEATED_IDEMPOTENCY_KEY: {"second_submission": True},
    FaultClass.F_RESTART_RECONSTRUCTION: {"decision_vector_a": ["allow"],
                                          "decision_vector_b": ["allow"]},
    FaultClass.H_INTERRUPTED_RECOVERY: {"recovery_swallowed": False},
    FaultClass.I_CORRUPT_AT_REST: {"payload": "{truncated"},
    FaultClass.J_POST_SUCCESS_INVALIDATION: {"chain": ["AVAILABLE", "CLEANED"]},
    FaultClass.K_IDENTITY_DRIFT: {"sealed_digest": "a" * 64, "observed_digest": "b" * 64},
    FaultClass.M_REFERENTIAL_DIVERGENCE: {"attempts": [],
                                          "referenced_attempt_ids": ["attempt_ghost"]},
}


def branch_closure_register() -> tuple[dict[str, Any], ...]:
    rows = []
    for fault_class in FAULT_CLASSES:
        if fault_class in HARNESSED:
            register, reason = "HARNESSED", None
        elif fault_class in NOT_YET_HARNESSED:
            register, reason = "NOT_YET_HARNESSED", _REASONS[fault_class]
        else:
            register, reason = "UNREACHABLE", _REASONS[fault_class]
        rows.append({
            "fault_class": fault_class.value,
            "register": register,
            "reason": reason,
            "cross_reference": _CROSS_REFERENCE.get(fault_class),
        })
    return tuple(rows)
