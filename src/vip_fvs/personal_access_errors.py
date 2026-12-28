"""Typed Personal MCP domain errors and two-stage library access guard."""
from __future__ import annotations


class PersonalDomainError(ValueError):
    """Base ValueError subclass carrying an explicit structured MCP error_code."""

    error_code: str = "PERSONAL_DOMAIN_ERROR"

    def __init__(self, error_code: str | None = None) -> None:
        code = self.error_code if error_code is None else error_code
        self.error_code = code
        super().__init__(code)


class LibraryOfflineError(PersonalDomainError):
    """Raised when an independently authorized library root is unreachable."""

    error_code = "LIBRARY_OFFLINE"


class StaleGenerationError(PersonalDomainError):
    """Raised when a client references a superseded library generation."""

    error_code = "STALE_GENERATION"


class WindowTimingMismatchError(PersonalDomainError):
    """Raised when a window reference timing does not match the indexed window."""

    error_code = "WINDOW_TIMING_MISMATCH"


def _policy_allows_library(policy: object, library_id: str) -> bool:
    allows = getattr(policy, "allows_library", None)
    if callable(allows):
        return bool(allows(library_id))
    return isinstance(policy, (frozenset, set, list, tuple)) and library_id in policy


def require_authorized_online(
    service: object,
    policy: object,
    item: object,
    *,
    denial_code: str,
) -> None:
    """Enforce Stage 1 authorization before Stage 2 mount reachability."""
    if not _policy_allows_library(policy, item.library_id) or not service.is_authorized(item):
        raise PersonalDomainError(denial_code)
    if not service.restore(item):
        raise LibraryOfflineError()
