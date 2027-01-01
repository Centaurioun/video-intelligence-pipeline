"""Private MCP surface policy, dispatch, and error helpers for personal_delivery."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from ._personal_mcp_errors import (
    PERSONAL_MCP_ERROR_CODES as PERSONAL_MCP_ERROR_CODES,
    personal_mcp_refusal_code,
)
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


_PORTABLE_LIVE_FALLBACK_OPS = frozenset({"library_list", "library_status", "library_search"})


def _portable_result(view, ids, ctx):
    if not isinstance(getattr(view, "state", None), Path):
        return None
    from .portable_mcp import dispatch
    try:
        result = dispatch(view, ids, ctx)
    except OSError:
        if ids and ctx.operation in _PORTABLE_LIVE_FALLBACK_OPS:
            return None
        raise
    if result is not None:
        return apply_personal_mcp_disclosure(ctx.session_policy, ctx.operation, result)
    return None


def dispatch_personal_mcp_view(view, ids: list[str], ctx: McpDispatchContext):
    if ctx.operation == "library_open_moment":
        if ctx.moment_opener is None:
            return {"status": "ERROR", "error_code": "PLAYBACK_DENIED"}
        return ctx.moment_opener.open(view, ids, ctx.args)
    if ctx.operation == "library_inspect_frame":
        return inspect_personal_frame_evidence(view, ids, ctx.args, ctx.effective_policy)
    result = _portable_result(view, ids, ctx)
    if result is None:
        result = view.mcp_handlers(
            ids,
            client_id=ctx.session_policy.session_id,
            allow_relative_path=ctx.session_policy.allow_relative_path,
        )[ctx.operation](**ctx.args)
        result = apply_personal_mcp_disclosure(ctx.session_policy, ctx.operation, result)
    if ctx.operation in ("library_list", "library_status"):
        from .personal_mcp_search import _verify_all_authorized

        live_ids = ids
        if ctx.operation == "library_status":
            key = ctx.args.get("library_id")
            live_ids = [key] if key in ids else []
        _verify_all_authorized(view, live_ids)
    return result


def build_main_session_policy(
    workspace: Path,
    state: Path,
    allowed: Path | None,
    allow_frames: bool,
) -> PersonalMcpSessionPolicy:
    """Build production PersonalMcpSessionPolicy for single-folder or no-root MCP."""
    session_id = f"mcp-{uuid.uuid4().hex}"
    if allowed is not None:
        return PersonalMcpSessionPolicy(
            session_id=session_id,
            allowed_library_ids=frozenset(),
            allowed_portable_library_ids=frozenset(),
            allow_all_registered=True,
            allow_frame_bytes=allow_frames,
        )
    from .portable_catalog import grants

    reader_ids = grants(workspace)
    return PersonalMcpSessionPolicy(
        session_id=session_id,
        allowed_library_ids=reader_ids,
        allowed_portable_library_ids=reader_ids,
        allow_all_registered=False,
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


def _portable_shortlist_bindings(service, policy, keys, live_bindings):
    if service.allowed is not None:
        return {}
    from .portable_catalog import get_reader

    bindings = {}
    for key in keys:
        if key in live_bindings or not policy.allows_portable_library(key):
            continue
        reader = get_reader(service.state.parent, key)
        if reader is not None and reader.search:
            bindings[key] = reader
    return bindings


def _shortlist_bindings(service, policy, keys):
    """Snapshot only the requested grants, using a connection local to this call."""
    from contextlib import closing
    from .personal_library_registry import PersonalLibraryRegistry

    selected = {key for key in keys if policy.allows_library(key)}
    bindings = {}
    with closing(PersonalLibraryRegistry(service.state / "registry")) as registry:
        for item in registry.libraries():
            key = item.library_id
            if key in selected:
                selected.remove(key)
                binding = service._read_authorization_binding(item)
                if binding is not None:
                    bindings[key] = tuple(binding)
    bindings.update(_portable_shortlist_bindings(service, policy, keys, bindings))
    return bindings


def _checked_shortlist(handlers, service, policy, args):
    from .personal_shortlist import shortlist

    keys = args["library_ids"]
    before = _shortlist_bindings(service, policy, keys)
    contributors = set()

    def search(**request):
        page = handlers["library_search"](**request)
        if page.get("status") == "OK":
            contributors.add(request["library_id"])
        return page

    result = shortlist(search, inspect=handlers.get("library_inspect_frame"), **args)
    # A later page or a visual comparison can outlive a grant used by an earlier page.
    if not contributors.issubset(before) or before != _shortlist_bindings(service, policy, keys):
        return {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    return result


def attach_personal_mcp_search_extensions(handlers, service, policy, session_client) -> None:
    if "library_search" not in handlers:
        return
    if session_client is not None:
        handlers["library_search"].clear_session_cache = session_client.clear_cache
    if not policy.has_any_library_access():
        return
    handlers["library_shortlist"] = lambda **kw: _checked_shortlist(handlers, service, policy, kw)
    _attach_management_if_allowed(handlers, service, policy)


def _error_payload_for_operation(operation: str, code: str) -> dict[str, object]:
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    elif operation == "library_list":
        payload["libraries"] = []
    return payload


def personal_mcp_error_response(operation: str, exc: Exception) -> dict[str, object]:
    code = personal_mcp_refusal_code(exc) or "DISCOVERY_FAILED"
    return _error_payload_for_operation(operation, code)
