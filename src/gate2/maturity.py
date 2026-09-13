"""Fail-closed M2/M3 maturity evaluation for Gate 2.

Maturity is computed from recorded evidence, never asserted.  M3 requires M2.
Synthetic readiness implies no deficit, no justified mechanism and no M4.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from gate0.identity import digest_json

M2_CRITERIA: tuple[str, ...] = (
    "M2-1", "M2-2", "M2-3", "M2-4", "M2-5", "M2-6", "M2-7", "M2-8", "M2-9",
)

M3_CRITERIA: tuple[str, ...] = (
    "M3-1", "M3-2", "M3-3", "M3-4", "M3-5", "M3-6", "M3-7", "M3-8",
)

ALL_CRITERIA: tuple[str, ...] = M2_CRITERIA + M3_CRITERIA

M4 = "M4_OUTCOME_GATED_READY"


class MaturityError(ValueError):
    """An unclaimable maturity was requested.  Fail closed."""


@dataclass(frozen=True)
class CriterionResult:
    criterion_id: str
    passed: bool
    evidence: str


@dataclass(frozen=True)
class MaturityReport:
    maturity: str
    m2_passed: bool
    m3_passed: bool
    failed_criteria: tuple[str, ...]
    reliability_deficit_observed: bool
    mechanism_justified: bool
    m4_ready: bool
    claims: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        document = {
            "maturity": self.maturity,
            "m2_passed": self.m2_passed,
            "m3_passed": self.m3_passed,
            "failed_criteria": list(self.failed_criteria),
            "reliability_deficit_observed": self.reliability_deficit_observed,
            "mechanism_justified": self.mechanism_justified,
            "m4_ready": self.m4_ready,
            "claims": list(self.claims),
        }
        document["report_digest"] = digest_json(document)
        return document


def evaluate_maturity(results: Mapping[str, CriterionResult], *,
                      requested_maturity: str | None = None) -> MaturityReport:
    if requested_maturity == M4:
        raise MaturityError(
            "M4_OUTCOME_GATED_READY cannot be claimed: it requires a frozen authorized real "
            "workload, a frozen upstream dependency set and a valid preregistered outcome protocol"
        )
    if requested_maturity is not None and requested_maturity not in {"M2_SCAFFOLDED",
                                                                    "M3_SYNTHETIC_READY"}:
        raise MaturityError(f"unsupported requested maturity: {requested_maturity!r}")

    failed = tuple(name for name in ALL_CRITERIA
                   if name not in results or not results[name].passed)
    m2_passed = all(results.get(name) is not None and results[name].passed for name in M2_CRITERIA)
    m3_passed = m2_passed and all(
        results.get(name) is not None and results[name].passed for name in M3_CRITERIA)

    if requested_maturity == "M2_SCAFFOLDED" and not m2_passed:
        raise MaturityError("M2_SCAFFOLDED cannot be claimed: not every M2 criterion passed")
    if requested_maturity == "M3_SYNTHETIC_READY" and not m3_passed:
        raise MaturityError("M3_SYNTHETIC_READY cannot be claimed: not every M2 and M3 "
                            "criterion passed")

    if m3_passed:
        maturity, claims = "M3_SYNTHETIC_READY", ("M3_SYNTHETIC_READY",)
    elif m2_passed:
        maturity, claims = "M2_SCAFFOLDED", ("M2_SCAFFOLDED",)
    else:
        maturity, claims = "M1_CONTRACTED", ("M1_CONTRACTED",)

    return MaturityReport(
        maturity=maturity,
        m2_passed=m2_passed,
        m3_passed=m3_passed,
        failed_criteria=failed,
        reliability_deficit_observed=False,
        mechanism_justified=False,
        m4_ready=False,
        claims=claims,
    )
