"""Private MCP surface policy, dispatch, and error helpers for personal_delivery."""
from __future__ import annotations

import contextlib
import json
import uuid
from dataclasses import dataclass
from pathlib import Path

from ._personal_delivery_jobs import is_valid_binding_record
from ._personal_mcp_session import (
    PersonalMcpSessionPolicy,
    apply_personal_mcp_disclosure,
    apply_trusted_local_capabilities,
    validate_personal_mcp_policy,
)
from .personal_frame_evidence import (
    FrameDisclosurePolicy,
    inspect_personal_frame_evidence,
)
from .personal_mcp_cursor import (
    DEFAULT_LIST_LIMIT,
    CursorContext,
    PageRequest,
    library_list_generation,
    paginate_items,
    parse_page_request,
    resolve_client_id,
)

PERSONAL_MCP_ERROR_CODES = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_UNAUTHORIZED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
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
})


@dataclass(frozen=True)
class McpDispatchContext:
    """Bundled invocation parameters for a single personal MCP operation."""

    operation: str
    args: dict
    session_policy: object
    effective_policy: FrameDisclosurePolicy
    moment_opener: object


_EMPTY_LIST_ALLOWED_KEYS = frozenset({"limit", "cursor"})


def _frame_disclosure_allowed(session_policy, effective_policy: FrameDisclosurePolicy) -> bool:
    return bool(session_policy.allow_frame_bytes) and effective_policy.allow_frame_disclosure is True


def _parse_empty_library_list_request(args: object) -> PageRequest:
    if type(args) is not dict or set(args) - _EMPTY_LIST_ALLOWED_KEYS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return parse_page_request(args.get("limit", DEFAULT_LIST_LIMIT), args.get("cursor"))


def _empty_library_list_response(ctx: McpDispatchContext) -> dict[str, object]:
    try:
        request = _parse_empty_library_list_request(ctx.args)
        context = CursorContext(
            operation="library_list",
            client_id=resolve_client_id(None, ctx.session_policy.session_id),
            scope=(),
        )
        page = paginate_items([], context, library_list_generation([]), request)
    except ValueError as exc:
        return personal_mcp_error_response("library_list", exc)
    return {
        "status": "OK",
        "libraries": page["items"],
        "next_cursor": page["next_cursor"],
        "has_more": page["has_more"],
        "total": page["total"],
    }


def check_personal_mcp_preconditions(ctx: McpDispatchContext) -> dict | None:
    denied = validate_personal_mcp_policy(ctx.session_policy, ctx.operation, ctx.args)
    if denied is not None:
        return denied
    if ctx.operation == "library_list" and not ctx.session_policy.has_any_library_access():
        return _empty_library_list_response(ctx)
    if ctx.operation in ("library_inspect_frame", "library_filmstrip", "library_contact_sheet") and not _frame_disclosure_allowed(
        ctx.session_policy, ctx.effective_policy,
    ):
        return {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}
    return None


def _portable_result(view, ids, ctx):
    if isinstance(getattr(view, "state", None), Path):
        from .portable_mcp import dispatch
        result = dispatch(view, ids, ctx)
        if result is not None:
            return apply_personal_mcp_disclosure(ctx.session_policy, ctx.operation, result)


def dispatch_personal_mcp_view(view, ids: list[str], ctx: McpDispatchContext):
    if ctx.operation == "library_open_moment":
        if ctx.moment_opener is None:
            return {"status": "ERROR", "error_code": "PLAYBACK_DENIED"}
        return ctx.moment_opener.open(view, ids, ctx.args)
    if ctx.operation == "library_inspect_frame":
        return inspect_personal_frame_evidence(view, ids, ctx.args, ctx.effective_policy)
    result = _portable_result(view, ids, ctx)
    if result is not None:
        return result
    result = view.mcp_handlers(
        ids,
        client_id=ctx.session_policy.session_id,
        allow_relative_path=ctx.session_policy.allow_relative_path,
    )[ctx.operation](**ctx.args)
    return apply_personal_mcp_disclosure(ctx.session_policy, ctx.operation, result)


def _is_root_in_scope(state: Path, path: Path, allowed: Path) -> bool:
    if not path.is_absolute() or path != allowed:
        return False
    return not (path.is_relative_to(state) or state.is_relative_to(path))


def _has_valid_root_binding(state: Path, item: object, allowed: Path) -> bool:
    path = Path(item.root_path)
    if not _is_root_in_scope(state, path, allowed):
        return False
    try:
        from .source_adapter import _read_regular_file_bytes
        expected = json.loads(_read_regular_file_bytes(
            state / item.library_id,
            allowed_root=state,
            max_bytes=4096,
            code_prefix="LIBRARY_BINDING",
        ))
    except (OSError, ValueError):
        return False
    return is_valid_binding_record(expected, str(path))


def resolve_allowed_root_library_ids(state: Path, allowed: Path) -> frozenset[str]:
    """Resolve authorized live library IDs bound to a single allowed root."""
    registry_path = state / "registry"
    if not registry_path.is_file():
        return frozenset()
    from .personal_library_registry import PersonalLibraryRegistry

    with contextlib.closing(PersonalLibraryRegistry(registry_path)) as db:
        return frozenset(
            item.library_id
            for item in db.libraries()
            if _has_valid_root_binding(state, item, allowed)
        )


def build_main_session_policy(
    workspace: Path,
    state: Path,
    allowed: Path | None,
    allow_frames: bool,
) -> PersonalMcpSessionPolicy:
    """Build production PersonalMcpSessionPolicy for single-folder or unrestricted MCP."""
    session_id = f"mcp-{uuid.uuid4().hex}"
    if allowed is not None:
        return PersonalMcpSessionPolicy(
            session_id=session_id,
            allowed_library_ids=resolve_allowed_root_library_ids(state, allowed),
            allowed_portable_library_ids=frozenset(),
            allow_all_registered=False,
            allow_frame_bytes=allow_frames,
        )
    from .portable_catalog import grants

    return PersonalMcpSessionPolicy(
        session_id=session_id,
        allowed_library_ids=frozenset(),
        allowed_portable_library_ids=grants(workspace),
        allow_all_registered=True,
        allow_frame_bytes=allow_frames,
    )


def effective_personal_mcp_policy(service, session_policy):
    if session_policy is None:
        return PersonalMcpSessionPolicy(session_id=f"mcp-{uuid.uuid4().hex}")
    state = getattr(service, "state", None)
    if not isinstance(state, Path):
        return session_policy
    from .personal_management_settings import session_capabilities

    caps = session_capabilities(state.parent / "config" / "management.json")
    return apply_trusted_local_capabilities(session_policy, caps)


def personal_mcp_allows_frame_inspect(
    policy,
    frame_policy: FrameDisclosurePolicy | None,
) -> bool:
    if not policy.allow_frame_bytes or frame_policy is None:
        return False
    return frame_policy.allow_frame_disclosure is True


def personal_mcp_allows_moment_open(policy, moment_opener) -> bool:
    if not moment_opener:
        return False
    return any(policy.allows_library(k) for k in moment_opener.permitted())


def personal_mcp_operations(
    service,
    policy,
    frame_policy: FrameDisclosurePolicy | None,
    moment_opener,
) -> tuple[str, ...]:
    ops = tuple(service.mcp_handlers([]))
    if personal_mcp_allows_frame_inspect(policy, frame_policy):
        ops += ("library_inspect_frame", "library_filmstrip", "library_contact_sheet")
    if personal_mcp_allows_moment_open(policy, moment_opener):
        ops += ("library_open_moment",)
    return ops


def _attach_management_if_allowed(handlers, service, policy) -> None:
    if not policy.has_any_management_capability():
        return
    from .personal_management import attach_management

    attach_management(handlers, service, policy, service.state.parent / "config" / "management.json")


def attach_personal_mcp_search_extensions(handlers, service, policy, session_client) -> None:
    if "library_search" not in handlers:
        return
    if session_client is not None:
        handlers["library_search"].clear_session_cache = session_client.clear_cache
    if not policy.has_any_library_access():
        return
    from .personal_shortlist import shortlist

    handlers["library_shortlist"] = lambda **kw: shortlist(
        handlers["library_search"], inspect=handlers.get("library_inspect_frame"), **kw,
    )
    _attach_management_if_allowed(handlers, service, policy)


def _extract_personal_mcp_error_text(exc: Exception) -> str:
    if not isinstance(exc, KeyError) or not exc.args:
        return str(exc)
    first = exc.args[0]
    return first if isinstance(first, str) else str(exc)


def _error_payload_for_operation(operation: str, code: str) -> dict[str, object]:
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    elif operation == "library_list":
        payload["libraries"] = []
    return payload


def personal_mcp_error_response(operation: str, exc: Exception) -> dict[str, object]:
    code = _extract_personal_mcp_error_text(exc).partition(":")[0].strip()
    if code not in PERSONAL_MCP_ERROR_CODES:
        code = "DISCOVERY_FAILED"
    return _error_payload_for_operation(operation, code)
