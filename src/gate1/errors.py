"""Closed error vocabulary for Gate 1."""

from enum import StrEnum


class ErrorCode(StrEnum):
    NON_CANONICAL_VALUE = "NON_CANONICAL_VALUE"
    INVALID_IDENTIFIER = "INVALID_IDENTIFIER"
    INVALID_DOMAIN_VALUE = "INVALID_DOMAIN_VALUE"


class Gate1Error(Exception):
    """A closed, machine-readable Gate 1 error."""

    def __init__(self, code: ErrorCode | str, detail: str = "") -> None:
        try:
            self.code = ErrorCode(code)
        except ValueError as exc:
            raise ValueError(f"Unknown Gate 1 error code: {code}") from exc
        super().__init__(detail or self.code.value)
        self.detail = detail
