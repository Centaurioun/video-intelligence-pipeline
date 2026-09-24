"""Mode-first synthetic-only control entry point.

The guard accepts exactly ``SYNTHETIC`` and rejects every other value before any path
resolution, directory creation, input read, provider/model resolution, or network
activity. It takes no SHA, Git object, or eligibility input, and no dormant real-mode
route is implemented anywhere in Gate 1.
"""

from typing import Literal

from .errors import ErrorCode, Gate1Error

Mode = Literal["SYNTHETIC"]

_SYNTHETIC_MODE = "SYNTHETIC"

# A real prerequisite is parked, never inferred from a SHA-shaped or shape-valid value.
REAL_PREREQUISITE_STATUS = "NOT_OBSERVED"


def require_synthetic_mode(raw_mode: object) -> None:
    """Accept exactly ``SYNTHETIC``; reject REAL, malformed, and future values first.

    This is a pure string check: it performs no I/O and consults no repository state,
    so an out-of-scope request cannot create, read, or resolve anything.
    """
    if not isinstance(raw_mode, str) or raw_mode != _SYNTHETIC_MODE:
        raise Gate1Error(
            ErrorCode.INVALID_DOMAIN_VALUE,
            f"MODE_OUT_OF_SCOPE: only {_SYNTHETIC_MODE} is accepted in the current Root-E scope",
        )
