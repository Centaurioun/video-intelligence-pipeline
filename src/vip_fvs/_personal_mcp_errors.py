"""Single-source error registry and typed domain exception for personal MCP."""
from __future__ import annotations

PERSONAL_MCP_ERROR_CODES = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_UNAUTHORIZED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
    "LIBRARY_INDEX_VERIFICATION_FAILED",
    "LIBRARY_CURSOR_INVALID",
    "LIBRARY_CURSOR_MISMATCH",
    "LIBRARY_CURSOR_STALE",
    "BRIDGE_ARGUMENTS_INVALID",
    "VISUAL_DISCLOSURE_UNAUTHORIZED",
    "RESPONSE_BUDGET_EXCEEDED",
    "FRAME_EVIDENCE_NOT_FOUND",
    "FRAME_EVIDENCE_UNAVAILABLE",
    "COLLECTION_ACCESS_DENIED",
    "COLLECTION_NOT_FOUND",
    "COLLECTION_NAME_IN_USE",
    "LIBRARY_BUSY",
    "LIBRARY_OFFLINE",
    "STALE_GENERATION",
    "STALE_LIBRARY_GENERATION",
    "SOURCE_NOT_FOUND",
    "AMBIGUOUS_SOURCE",
    "NO_CACHED_PREVIEWS",
})


class PersonalMcpDomainError(ValueError):
    """Validated personal MCP domain refusal exception."""

    def __init__(self, code: str) -> None:
        if type(code) is not str or code not in PERSONAL_MCP_ERROR_CODES:
            raise ValueError(f"Unregistered personal MCP error code: {code!r}")
        self.code = code
        super().__init__(code)
