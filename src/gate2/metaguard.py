"""Meta-guard: a preregistered protocol must be able to return the clean negative.

Design reference: section 9.6, wired to criterion M2-9.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from gate2.decision import Disposition

CLEAN_NEGATIVE = Disposition.NO_DEFICIT_OBSERVED.value


@dataclass(frozen=True)
class MetaGuardResult:
    reachable: bool
    reason: str | None


def check_clean_negative_reachable(*, declared_dispositions: Sequence[str],
                                   bounds: Mapping[str, float],
                                   observations_are_complete: bool,
                                   requested_outcome: str | None = None) -> MetaGuardResult:
    if requested_outcome is not None:
        return MetaGuardResult(False, f"mechanism preselection requested: {requested_outcome!r}")
    if CLEAN_NEGATIVE not in declared_dispositions:
        return MetaGuardResult(False, f"{CLEAN_NEGATIVE} is not a declared terminal branch")
    if not bounds:
        return MetaGuardResult(False,
                               "no experiment-local bound is declared, so the negative is vacuous")
    if not observations_are_complete:
        return MetaGuardResult(False,
                               "observations are incomplete, so the negative cannot be decided")
    return MetaGuardResult(True, None)
