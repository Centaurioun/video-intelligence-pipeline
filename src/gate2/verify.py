"""Map each M2/M3 criterion to exactly one derived evidence key."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from gate2.maturity import (
    ALL_CRITERIA,
    M2_CRITERIA,
    M3_CRITERIA,
    CriterionResult,
    MaturityReport,
    evaluate_maturity,
)

M2_EVIDENCE: dict[str, str] = {
    "M2-1": "preregistration_validates",
    "M2-2": "placeholder_rejected",
    "M2-3": "fault_protocol_repeatable",
    "M2-4": "frozen_surface_unchanged",
    "M2-5": "verifier_fails_closed",
    "M2-6": "no_mechanism_dependency",
    "M2-7": "local_only_zero_egress",
    "M2-8": "branch_closure_recorded",
    "M2-9": "metaguard_reachable",
}

M3_EVIDENCE: dict[str, str] = {
    "M3-1": "two_runs_identical",
    "M3-2": "clean_negative_exercised",
    "M3-3": "conservation_fail_closed",
    "M3-4": "class_discrimination_complete",
    "M3-5": "dispositions_adoption_false",
    "M3-6": "bounds_numeric_non_placeholder",
    "M3-7": "scope_receipt_present",
    "M3-8": "no_forbidden_claim",
}

EVIDENCE_KEYS: tuple[str, ...] = tuple(M2_EVIDENCE.values()) + tuple(M3_EVIDENCE.values())


@dataclass(frozen=True)
class EvidenceBundle:
    present: Mapping[str, bool] = field(default_factory=dict)


def evaluate_bundle(bundle: EvidenceBundle) -> MaturityReport:
    results: dict[str, CriterionResult] = {}
    for criterion_id, key in {**M2_EVIDENCE, **M3_EVIDENCE}.items():
        value = bool(bundle.present.get(key, False))
        results[criterion_id] = CriterionResult(
            criterion_id, value, f"{key}={'present' if value else 'missing'}")
    for name in ALL_CRITERIA:
        results.setdefault(name, CriterionResult(name, False, "no evidence mapping"))
    return evaluate_maturity(results)
