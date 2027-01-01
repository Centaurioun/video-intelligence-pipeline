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
            raise ValueError("Unregistered personal MCP error code")
        super().__init__(code)

    @property
    def code(self) -> str:
        return self.args[0]


def personal_mcp_refusal_code(exc: Exception) -> str | None:
    """Project exact domain or legacy exceptions without parsing diagnostic text."""
    kind = type(exc)
    if kind is not PersonalMcpDomainError and kind is not ValueError and kind is not KeyError:
        return None
    args = exc.args
    if len(args) != 1 or type(args[0]) is not str:
        return None
    code = args[0]
    if code not in PERSONAL_MCP_ERROR_CODES:
        return None
    if kind is PersonalMcpDomainError:
        return code
    if kind is KeyError:
        return code if code == "LIBRARY_NOT_FOUND" else None
    return code if code != "LIBRARY_NOT_FOUND" else None
