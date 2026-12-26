"""Structured CLI refusal error type and vip_fvs.cli_error.v1 serializer."""
from __future__ import annotations

from collections.abc import Mapping
import re
from typing import Any

CLI_ERROR_SCHEMA = "vip_fvs.cli_error.v1"

_ERROR_CODE_RE = re.compile(r"[A-Z][A-Z0-9_-]{0,119}")
_SUBCODE_RE = re.compile(r"[A-Z][A-Z0-9_:-]{0,119}")
_FLAG_RE = re.compile(r"--[a-z][a-z0-9-]{0,63}")
_SAFE_TOKEN_RE = re.compile(r"[A-Za-z0-9_.-]{1,64}")
_SAFE_PATTERNS = (_FLAG_RE, _SUBCODE_RE, _SAFE_TOKEN_RE)
_FORBIDDEN_MARKERS = ("/", "\\", "~", "..", "\x00", "://")
_SENSITIVE_KEY_PARTS = (
    "path", "file", "dir", "root", "query", "text", "prompt",
    "secret", "token", "password", "passwd", "credential", "key",
    "auth", "cookie", "home", "user", "uri", "url",
)


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(part in lowered for part in _SENSITIVE_KEY_PARTS)


def _has_forbidden_marker(value: str) -> bool:
    return any(marker in value for marker in _FORBIDDEN_MARKERS)


def _is_safe_string(value: str) -> bool:
    if not value or len(value) > 120:
        return False
    if _has_forbidden_marker(value):
        return False
    return any(pattern.fullmatch(value) for pattern in _SAFE_PATTERNS)


def _sanitize_sequence(items: list[Any] | tuple[Any, ...]) -> list[Any]:
    result: list[Any] = []
    for item in items:
        cleaned = _sanitize_value(item)
        if cleaned is not None:
            result.append(cleaned)
    return result


def _is_scalar_primitive(value: Any) -> bool:
    return value is None or isinstance(value, (bool, int, float))


def _sanitize_value(value: Any) -> Any:
    if _is_scalar_primitive(value):
        return value
    if isinstance(value, str):
        return value if _is_safe_string(value) else None
    if isinstance(value, (list, tuple)):
        return _sanitize_sequence(value)
    return sanitize_error_details(value) if isinstance(value, Mapping) else None


def sanitize_error_details(details: Mapping[str, Any]) -> dict[str, Any]:
    """Return a JSON-safe details mapping stripped of paths, raw queries, and secrets."""
    sanitized: dict[str, Any] = {}
    for raw_key, raw_value in details.items():
        key = str(raw_key)
        if not _SAFE_TOKEN_RE.fullmatch(key) or _is_sensitive_key(key):
            continue
        cleaned = _sanitize_value(raw_value)
        if cleaned is not None:
            sanitized[key] = cleaned
    return sanitized


class StructuredRefusalError(ValueError):
    """Typed CLI refusal carrying a machine code, sanitized details, and exit code."""

    def __init__(
        self,
        code: str,
        *,
        details: Mapping[str, Any] | None = None,
        exit_code: int = 1,
        message: str | None = None,
    ) -> None:
        if not isinstance(code, str) or not _ERROR_CODE_RE.fullmatch(code):
            raise ValueError("INVALID_REFUSAL_CODE")
        self.code = code
        self.details: dict[str, Any] = sanitize_error_details(details or {})
        self.exit_code = int(exit_code)
        super().__init__(message if message is not None else code)


def _extract_flag_list(tail: str) -> list[str]:
    parts = [part.strip() for part in tail.split(",") if part.strip()]
    return parts if parts and all(_FLAG_RE.fullmatch(part) for part in parts) else []


def _parse_legacy_tail(tail: str) -> dict[str, Any]:
    if not tail:
        return {}
    if _SUBCODE_RE.fullmatch(tail):
        return {"subcode": tail}
    flags = _extract_flag_list(tail)
    return {"missing_flags": flags} if flags else {}


def _error_envelope(command: str, code: str, exc: Exception, details: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": CLI_ERROR_SCHEMA,
        "command": command,
        "error_code": code,
        "error_type": type(exc).__name__,
        "error": code,
        "details": details,
    }


def format_cli_error_envelope(command: str, exc: Exception) -> dict[str, Any]:
    """Serialize a structured or legacy CLI refusal as vip_fvs.cli_error.v1."""
    if isinstance(exc, StructuredRefusalError):
        return _error_envelope(command, exc.code, exc, sanitize_error_details(exc.details))
    head, sep, tail = str(exc).strip().partition(":")
    if _ERROR_CODE_RE.fullmatch(head):
        details = _parse_legacy_tail(tail.strip()) if sep else {}
        return _error_envelope(command, head, exc, details)
    return _error_envelope(command, "PRODUCT_COMMAND_FAILED", exc, {})


__all__ = [
    "CLI_ERROR_SCHEMA",
    "StructuredRefusalError",
    "format_cli_error_envelope",
    "sanitize_error_details",
]
