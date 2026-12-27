"""Typed Personal MCP adapter, shared scope authorization, and error envelopes."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
import os
from pathlib import Path
from typing import Any

from .personal_library_jobs import JobStore
from .personal_library_registry import LibraryId, PersonalLibraryRegistry
from .personal_model_client import PersonalModelExecutionError

PERSONAL_MCP_OPERATIONS: frozenset[str] = frozenset({
    "library_list",
    "library_status",
    "library_search",
})
_DISCOVERY_FAILED = "DISCOVERY_FAILED"


class PersonalMcpErrorCode(str, Enum):
    """Governed public refusal codes for read-only Personal MCP tools."""

    LIBRARY_SCOPE_DENIED = "LIBRARY_SCOPE_DENIED"
    LIBRARY_NOT_FOUND = "LIBRARY_NOT_FOUND"
    LIBRARY_UNPUBLISHED = "LIBRARY_UNPUBLISHED"
    LIBRARY_MODEL_UNAVAILABLE = "LIBRARY_MODEL_UNAVAILABLE"
    LIBRARY_QUERY_INVALID = "LIBRARY_QUERY_INVALID"
    LIBRARY_QUERY_TOO_LONG = "LIBRARY_QUERY_TOO_LONG"
    LIBRARY_CLIENT_PROFILE_MISMATCH = "LIBRARY_CLIENT_PROFILE_MISMATCH"
    LIBRARY_INDEX_PROFILE_MISMATCH = "LIBRARY_INDEX_PROFILE_MISMATCH"
    BRIDGE_ARGUMENTS_INVALID = "BRIDGE_ARGUMENTS_INVALID"


PERSONAL_MCP_ERROR_CODES: frozenset[str] = frozenset(
    code.value for code in PersonalMcpErrorCode
)
_VALUE_ERROR_CODES: frozenset[str] = PERSONAL_MCP_ERROR_CODES - {
    PersonalMcpErrorCode.LIBRARY_NOT_FOUND.value,
}
_ENVELOPE_ERROR_CODES: frozenset[str] = PERSONAL_MCP_ERROR_CODES | {_DISCOVERY_FAILED}
_EXACT_REFUSAL_CODES: dict[type[Exception], frozenset[str]] = {
    KeyError: frozenset({PersonalMcpErrorCode.LIBRARY_NOT_FOUND.value}),
    ValueError: _VALUE_ERROR_CODES,
}


class PersonalMcpRefusalError(Exception):
    """Typed domain refusal raised at the Personal MCP adapter boundary."""

    def __init__(self, code: PersonalMcpErrorCode) -> None:
        if not isinstance(code, PersonalMcpErrorCode):
            raise TypeError("PERSONAL_MCP_ERROR_CODE_REQUIRED")
        self.code = code
        super().__init__(code.value)


def is_library_authorized(item: Any, allowed: Path | None) -> bool:
    """Return True iff a registered library matches the allowed-root policy."""
    if allowed is None:
        return True
    return Path(item.root_path) == allowed


def authorized_library_ids(registry: Any, allowed: Path | None) -> list[str]:
    """Return registered library IDs authorized under the allowed-root policy."""
    return [
        item.library_id
        for item in registry.libraries()
        if is_library_authorized(item, allowed)
    ]


def _has_valid_error_header(payload: object) -> bool:
    if not isinstance(payload, dict) or payload.get("status") != "ERROR":
        return False
    code = payload.get("error_code")
    return type(code) is str and code in _ENVELOPE_ERROR_CODES


def _is_valid_search_error_envelope(payload: dict[str, Any]) -> bool:
    hits = payload.get("hits")
    return set(payload) == {"status", "error_code", "hits"} and type(hits) is list and not hits


def is_valid_personal_mcp_error_envelope(operation: str, payload: object) -> bool:
    """Validate that a Personal MCP error payload matches its per-tool schema."""
    if not _has_valid_error_header(payload):
        return False
    assert isinstance(payload, dict)
    if operation == "library_search":
        return _is_valid_search_error_envelope(payload)
    return set(payload) == {"status", "error_code"}


def assert_personal_mcp_error_envelope(operation: str, payload: object) -> dict[str, object]:
    """Assert per-tool error envelope schema compliance and return the payload."""
    if not is_valid_personal_mcp_error_envelope(operation, payload):
        raise ValueError("PERSONAL_MCP_ERROR_ENVELOPE_INVALID")
    return payload  # type: ignore[return-value]


def _normalize_error_code(code: PersonalMcpErrorCode | str) -> str:
    raw = code.value if isinstance(code, PersonalMcpErrorCode) else code
    if type(raw) is str and raw in PERSONAL_MCP_ERROR_CODES:
        return raw
    return _DISCOVERY_FAILED


def build_personal_mcp_error_envelope(
    operation: str,
    code: PersonalMcpErrorCode | str,
) -> dict[str, object]:
    """Build and validate a fail-closed per-operation Personal MCP error envelope."""
    payload: dict[str, object] = {
        "status": "ERROR",
        "error_code": _normalize_error_code(code),
    }
    if operation == "library_search":
        payload["hits"] = []
    return assert_personal_mcp_error_envelope(operation, payload)


def _single_str_arg(exc: Exception) -> str | None:
    if len(exc.args) != 1 or type(exc.args[0]) is not str:
        return None
    return exc.args[0]


def project_personal_mcp_refusal_code(exc: Exception) -> str | None:
    """Project typed Personal MCP refusals or exact governed KeyError/ValueError."""
    if isinstance(exc, PersonalMcpRefusalError):
        return exc.code.value
    allowed = _EXACT_REFUSAL_CODES.get(type(exc))
    code = _single_str_arg(exc)
    if allowed is not None and code in allowed:
        return code
    return None


def _is_missing_current_pointer(index_root: Path, args: Mapping[str, Any]) -> bool:
    library_id = args.get("library_id")
    if type(library_id) is not str:
        return False
    try:
        LibraryId(library_id)
    except ValueError:
        return False
    return not os.path.lexists(index_root / library_id / "current")


def _is_unpublished_search_error(
    exc: Exception,
    operation: str,
    index_root: Path | None,
    args: Mapping[str, Any] | None,
) -> bool:
    if not isinstance(exc, FileNotFoundError) or operation != "library_search":
        return False
    if index_root is None:
        return False
    return _is_missing_current_pointer(index_root, args or {})


def translate_personal_mcp_exception(
    exc: Exception,
    operation: str,
    *,
    index_root: Path | None = None,
    args: Mapping[str, Any] | None = None,
) -> PersonalMcpRefusalError | None:
    """Translate governed runtime exceptions into PersonalMcpRefusalError."""
    if isinstance(exc, PersonalMcpRefusalError):
        return exc
    if isinstance(exc, PersonalModelExecutionError):
        return PersonalMcpRefusalError(PersonalMcpErrorCode.LIBRARY_MODEL_UNAVAILABLE)
    if _is_unpublished_search_error(exc, operation, index_root, args):
        return PersonalMcpRefusalError(PersonalMcpErrorCode.LIBRARY_UNPUBLISHED)
    projected = project_personal_mcp_refusal_code(exc)
    return PersonalMcpRefusalError(PersonalMcpErrorCode(projected)) if projected else None


@dataclass(frozen=True)
class PersonalMcpAdapter:
    """Adapter owning Personal MCP scope resolution, invocation, and error envelopes."""

    state: Path
    client: Any
    allowed: Path | None = None

    def call_operation(self, operation: str, args: Mapping[str, Any]) -> dict[str, object]:
        """Execute one read-only Personal MCP operation with typed refusal translation."""
        from .personal_delivery import DeliveryService

        db = PersonalLibraryRegistry(self.state / "registry")
        store = JobStore(self.state / "jobs")
        try:
            view = DeliveryService(
                self.state, db, store, self.client, allowed=self.allowed, desktop=False,
            )
            ids = authorized_library_ids(db, self.allowed)
            return view.mcp_handlers(ids)[operation](**args)
        except Exception as exc:
            refusal = translate_personal_mcp_exception(
                exc, operation, index_root=self.state / "index", args=args,
            )
            if refusal is not None:
                raise refusal from exc
            raise
        finally:
            store.close()
            db.close()

    def invoke(self, operation: str, args: Mapping[str, Any]) -> dict[str, object]:
        """Execute one read-only Personal MCP operation and project errors fail-closed."""
        try:
            return self.call_operation(operation, args)
        except PersonalMcpRefusalError as exc:
            return build_personal_mcp_error_envelope(operation, exc.code)
        except Exception:
            return build_personal_mcp_error_envelope(operation, _DISCOVERY_FAILED)

    def handlers(self) -> dict[str, Any]:
        """Return MCP handler callables for the three read-only Personal MCP tools."""
        return {
            op: (lambda _op=op, **kwargs: self.invoke(_op, kwargs))
            for op in ("library_list", "library_status", "library_search")
        }
