"""Dedicated unit tests for the shared personal MCP error classifier."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from vip_fvs import _personal_mcp_errors as errors


class _ValueErrorSubclass(ValueError):
    """Non-exact ValueError subclass used to prove exact-type matching."""


class _FileNotFoundSubclass(FileNotFoundError):
    """Non-exact FileNotFoundError subclass used to prove exact-type matching."""


class _StrSubclass(str):
    """Non-exact str subclass used to prove exact-type matching."""


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (ValueError("LIBRARY_OFFLINE"), "LIBRARY_OFFLINE"),
        (_ValueErrorSubclass("LIBRARY_OFFLINE"), None),
        (ValueError(_StrSubclass("LIBRARY_OFFLINE")), None),
        (ValueError("LIBRARY_OFFLINE", "/private/path"), None),
        (ValueError(), None),
        (ValueError(123), None),
        (ValueError("UNKNOWN_CODE"), None),
        (RuntimeError("LIBRARY_OFFLINE"), None),
    ],
)
def test_exact_value_error_code_enforces_exact_types_and_arity(
    exc: BaseException,
    expected: str | None,
) -> None:
    allowlist = frozenset({"LIBRARY_OFFLINE"})
    assert errors.exact_value_error_code(exc, allowlist) == expected


@pytest.mark.parametrize(
    ("exc", "expected_offline", "expected_code"),
    [
        (FileNotFoundError("/Volumes/external"), True, "LIBRARY_OFFLINE"),
        (ValueError("LIBRARY_OFFLINE"), True, "LIBRARY_OFFLINE"),
        (_FileNotFoundSubclass("/Volumes/external"), False, "LIBRARY_SCOPE_DENIED"),
        (_ValueErrorSubclass("LIBRARY_OFFLINE"), False, "LIBRARY_SCOPE_DENIED"),
        (
            ValueError("LIBRARY_OFFLINE", "/Volumes/external"),
            False,
            "LIBRARY_SCOPE_DENIED",
        ),
        (ValueError(_StrSubclass("LIBRARY_OFFLINE")), False, "LIBRARY_SCOPE_DENIED"),
        (ValueError("LIBRARY_SCOPE_DENIED"), False, "LIBRARY_SCOPE_DENIED"),
        (ValueError("COLLECTION_NOT_FOUND"), False, "LIBRARY_SCOPE_DENIED"),
        (PermissionError("denied"), False, "LIBRARY_SCOPE_DENIED"),
        (KeyError("path"), False, "LIBRARY_SCOPE_DENIED"),
        (TypeError("bad rule"), False, "LIBRARY_SCOPE_DENIED"),
    ],
)
def test_folder_pin_classification_and_try_pin_folder(
    tmp_path: Path,
    exc: BaseException,
    expected_offline: bool,
    expected_code: str,
) -> None:
    assert errors.is_offline_pin_error(exc) is expected_offline
    assert errors.classify_folder_pin_error(exc) == expected_code

    def _fail(_rule, _state, _allowed):
        raise exc

    assert errors.try_pin_folder(_fail, {}, tmp_path, None) == (None, expected_code)


def test_try_pin_folder_returns_pinned_root_on_success(tmp_path: Path) -> None:
    expected = tmp_path / "approved"
    assert errors.try_pin_folder(
        lambda _rule, _state, _allowed: expected,
        {"path": str(expected)},
        tmp_path,
        None,
    ) == (expected, None)


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (ValueError("COLLECTION_NOT_FOUND"), "COLLECTION_NOT_FOUND"),
        (_ValueErrorSubclass("COLLECTION_NOT_FOUND"), "COLLECTION_UNAVAILABLE"),
        (ValueError(_StrSubclass("COLLECTION_NOT_FOUND")), "COLLECTION_UNAVAILABLE"),
        (ValueError("COLLECTION_NOT_FOUND", "extra"), "COLLECTION_UNAVAILABLE"),
        (ValueError("LIBRARY_OFFLINE"), "COLLECTION_UNAVAILABLE"),
        (ValueError("LIBRARY_CURSOR_INVALID"), "COLLECTION_UNAVAILABLE"),
        (sqlite3.OperationalError("database is locked"), "COLLECTION_UNAVAILABLE"),
        (sqlite3.DatabaseError("file is not a database"), "COLLECTION_UNAVAILABLE"),
        (OSError("input/output error"), "COLLECTION_UNAVAILABLE"),
        (KeyError("collection_id"), "COLLECTION_UNAVAILABLE"),
    ],
)
def test_classify_collection_error_detail_lookup(
    exc: BaseException,
    expected: str,
) -> None:
    assert errors.classify_collection_error(exc, detail_lookup=True) == expected


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (ValueError("LIBRARY_OFFLINE"), "LIBRARY_OFFLINE"),
        (ValueError("STALE_GENERATION"), "STALE_GENERATION"),
        (ValueError("WINDOW_TIMING_MISMATCH"), "WINDOW_TIMING_MISMATCH"),
        (ValueError("LIBRARY_CURSOR_INVALID"), "LIBRARY_CURSOR_INVALID"),
        (ValueError("LIBRARY_CURSOR_MISMATCH"), "LIBRARY_CURSOR_MISMATCH"),
        (ValueError("LIBRARY_CURSOR_STALE"), "LIBRARY_CURSOR_STALE"),
        (ValueError("BRIDGE_ARGUMENTS_INVALID"), "BRIDGE_ARGUMENTS_INVALID"),
        (ValueError("COLLECTION_NOT_FOUND"), "COLLECTION_UNAVAILABLE"),
        (_ValueErrorSubclass("LIBRARY_OFFLINE"), "COLLECTION_UNAVAILABLE"),
        (ValueError("LIBRARY_OFFLINE", "/secret"), "COLLECTION_UNAVAILABLE"),
        (sqlite3.OperationalError("LIBRARY_OFFLINE"), "COLLECTION_UNAVAILABLE"),
        (OSError("LIBRARY_OFFLINE"), "COLLECTION_UNAVAILABLE"),
    ],
)
def test_classify_collection_error_non_detail_lookup(
    exc: BaseException,
    expected: str,
) -> None:
    assert errors.classify_collection_error(exc, detail_lookup=False) == expected


@pytest.mark.parametrize("code", sorted(errors.UNIFORM_LIBRARY_ERROR_CODES))
def test_resolve_uniform_library_error_preserves_allowlisted_codes(code: str) -> None:
    entries = [
        {"library_id": "lib-1", "error_code": code},
        {"library_id": "lib-2", "error_code": code},
    ]
    assert errors.resolve_uniform_library_error(entries) == code


@pytest.mark.parametrize(
    "entries",
    [
        [],
        [
            {"library_id": "lib-1", "error_code": "LIBRARY_OFFLINE"},
            {"library_id": "lib-2", "error_code": "LIBRARY_NOT_INDEXED"},
        ],
        [{"library_id": "lib-1", "error_code": "COLLECTION_NOT_FOUND"}],
        [{"library_id": "lib-1", "error_code": "UNEXPECTED_ERROR"}],
        [{"library_id": "lib-1", "error_code": _StrSubclass("LIBRARY_OFFLINE")}],
        [{"library_id": "lib-1", "error_code": None}],
        [{"library_id": "lib-1"}],
    ],
)
def test_resolve_uniform_library_error_falls_back_on_mixed_or_unknown(
    entries: list[dict[str, object]],
) -> None:
    assert errors.resolve_uniform_library_error(entries) == "DISCOVERY_FAILED"
