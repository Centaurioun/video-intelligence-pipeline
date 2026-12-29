"""Shared exact-type refusal classifiers for personal MCP tools."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

from .personal_mcp_cursor import cursor_error_code

FOLDER_PIN_OFFLINE_CODES = frozenset({"LIBRARY_OFFLINE"})

COLLECTION_DETAIL_ERROR_CODES = frozenset({"COLLECTION_NOT_FOUND"})

COLLECTION_SAVE_DOMAIN_CODES = frozenset({
    "LIBRARY_OFFLINE",
    "STALE_GENERATION",
    "WINDOW_TIMING_MISMATCH",
})

UNIFORM_LIBRARY_ERROR_CODES = frozenset({
    "LIBRARY_INDEX_VERIFICATION_FAILED",
    "LIBRARY_OFFLINE",
    "LIBRARY_MODEL_UNAVAILABLE",
    "LIBRARY_NOT_INDEXED",
    "LIBRARY_GENERATION_INVALID",
    "LIBRARY_UNAUTHORIZED",
    "LIBRARY_SCOPE_DENIED",
})


def _single_str_value_error(exc: BaseException) -> str | None:
    if type(exc) is not ValueError or len(exc.args) != 1:
        return None
    code = exc.args[0]
    return code if type(code) is str else None


def exact_value_error_code(
    exc: BaseException,
    allowlist: frozenset[str],
) -> str | None:
    """Return an allowlisted code only for an exact single-string ValueError."""
    code = _single_str_value_error(exc)
    return code if code in allowlist else None


def is_offline_pin_error(exc: BaseException) -> bool:
    """Return True only for exact missing-root or offline-pin exceptions."""
    if type(exc) is FileNotFoundError:
        return True
    return exact_value_error_code(exc, FOLDER_PIN_OFFLINE_CODES) is not None


def classify_folder_pin_error(exc: BaseException) -> str:
    """Classify a folder-pin exception into offline vs scope-denied."""
    if is_offline_pin_error(exc):
        return "LIBRARY_OFFLINE"
    return "LIBRARY_SCOPE_DENIED"


def try_pin_folder(
    pin_fn: Callable[[object, Path, Path | None], Path],
    rule: object,
    state: Path,
    allowed: Path | None,
) -> tuple[Path | None, str | None]:
    """Pin an approved folder root, returning (root, None) or (None, error_code)."""
    try:
        return pin_fn(rule, state, allowed), None
    except (KeyError, ValueError, TypeError, OSError) as exc:
        return None, classify_folder_pin_error(exc)


def _classify_non_detail_collection_error(exc: BaseException) -> str:
    cursor_code = cursor_error_code(exc)
    if cursor_code is not None:
        return cursor_code
    domain_code = exact_value_error_code(exc, COLLECTION_SAVE_DOMAIN_CODES)
    if domain_code is not None:
        return domain_code
    return "COLLECTION_UNAVAILABLE"


def classify_collection_error(
    exc: BaseException,
    *,
    detail_lookup: bool = False,
) -> str:
    """Map collection handler exceptions to governed client-safe error codes."""
    if detail_lookup:
        code = exact_value_error_code(exc, COLLECTION_DETAIL_ERROR_CODES)
        return code or "COLLECTION_UNAVAILABLE"
    return _classify_non_detail_collection_error(exc)


def _single_uniform_code(unavailable: Iterable[Mapping[str, object]]) -> object:
    codes = {item.get("error_code") for item in unavailable}
    return next(iter(codes)) if len(codes) == 1 else None


def resolve_uniform_library_error(
    unavailable: Iterable[Mapping[str, object]],
) -> str:
    """Promote a single uniform allowlisted library refusal or fall back."""
    code = _single_uniform_code(unavailable)
    if type(code) is str and code in UNIFORM_LIBRARY_ERROR_CODES:
        return code
    return "DISCOVERY_FAILED"
