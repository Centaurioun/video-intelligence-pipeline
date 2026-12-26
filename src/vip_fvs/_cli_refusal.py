"""CLI refusal parsing, sanitized error emission, and preview status mapping."""
from __future__ import annotations

import json
import re
from typing import Any

_CLI_ERROR_CODE_RE = re.compile(r"[A-Z][A-Z0-9_-]{0,119}")
_CLI_SAFE_DETAIL_TOKEN_RE = re.compile(r"(?:--[a-z][a-z0-9-]{0,63}|[A-Z][A-Z0-9_-]{1,119})")
_STRUCTURED_REFUSAL_COMMANDS = frozenset({
    "analyze-local",
    "index-local",
    "index-multi",
    "query-local",
    "query-multi",
})


def _preview_cli_status(receipt_status: str) -> str:
    if receipt_status == "SUCCEEDED":
        return "PASS"
    if receipt_status == "BLOCKED":
        return "BLOCKED"
    if receipt_status in {"FAILED", "REFUSED"}:
        return "FAIL"
    raise ValueError("INVALID_PREVIEW_RECEIPT_STATUS")


def _sanitize_cli_refusal_detail(raw_detail: str) -> str | None:
    safe_tokens = [
        part.strip()
        for part in raw_detail.split(",")
        if _CLI_SAFE_DETAIL_TOKEN_RE.fullmatch(part.strip())
    ]
    detail = ",".join(safe_tokens)[:256].rstrip(",")
    return detail or None


def _parse_cli_refusal(message: str) -> tuple[str, str | None]:
    """Extract a structured uppercase refusal code and sanitized parameter tokens."""
    raw_code, sep, raw_detail = message.partition(":")
    if not _CLI_ERROR_CODE_RE.fullmatch(raw_code):
        return "PRODUCT_COMMAND_FAILED", None
    if not sep:
        return raw_code, None
    return raw_code, _sanitize_cli_refusal_detail(raw_detail)


def _emit_cli_error(command: str, exc: Exception) -> int:
    if command in _STRUCTURED_REFUSAL_COMMANDS:
        error_code, error_detail = _parse_cli_refusal(str(exc))
        payload: dict[str, Any] = {
            "command": command,
            "error_code": error_code,
            "error_type": type(exc).__name__,
            "error": error_code,
        }
        if error_detail is not None:
            payload["error_detail"] = error_detail
        print(json.dumps(payload, sort_keys=True))
    else:
        print(json.dumps({"all_checks_passed": False, "error": str(exc)}, sort_keys=True))
    return getattr(exc, "exit_code", 2 if command == "analyze-local" else 1)
