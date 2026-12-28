"""Request-scoped shortlist fan-out and direct O(1) collection_save verification."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from typing import Any

from ._personal_request_scope import (
    RequestGenerationScope,
    ReviewRefRecord,
    ReviewRefRegistry,
    WindowLookupKey,
    compute_review_ref,
)


@dataclass(frozen=True)
class ShortlistContext:
    """Shared MCP surface dependencies for one request-scoped library_shortlist call."""

    service: Any
    policy: Any
    frame_policy: Any
    review_registry: ReviewRefRegistry | None = None


@dataclass(frozen=True)
class DirectReviewRequest:
    """Validated collection_save review_ref verification inputs."""

    session_id: str
    english_query: str
    library_ids: tuple[str, ...]
    reviewed_refs: tuple[str, ...]


def _timing_matches(hit: dict[str, Any], window: dict[str, Any]) -> bool:
    fields = ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
    return all(int(hit[k]) == int(window[k]) for k in fields)


def _stale_error() -> dict[str, Any]:
    return {"status": "ERROR", "error_code": "STALE_REVIEW"}


def _lookup_key_for_record(record: ReviewRefRecord) -> WindowLookupKey:
    return WindowLookupKey(
        library_id=record.library_id,
        generation_id=record.generation,
        occurrence_id=record.occurrence_id,
        window_fingerprint=record.window_fingerprint,
    )


def _record_binding_valid(request: DirectReviewRequest, record: ReviewRefRecord) -> bool:
    if record.english_query != request.english_query:
        return False
    if record.library_id not in request.library_ids:
        return False
    return compute_review_ref(_lookup_key_for_record(record), request.english_query) == record.review_ref


def _verify_record_window(scope: RequestGenerationScope, record: ReviewRefRecord) -> bool:
    try:
        _gen, _row_idx, window, _binding, entry = scope.lookup_window(_lookup_key_for_record(record))
    except (ValueError, KeyError, FileNotFoundError, OSError):
        return False
    return entry is not None and _timing_matches(record.hit, window)


def _verify_single_record(
    scope: RequestGenerationScope,
    allowed: set[str],
    request: DirectReviewRequest,
    record: ReviewRefRecord,
) -> dict[str, Any] | None:
    if not _record_binding_valid(request, record):
        return _stale_error()
    if record.library_id not in allowed:
        return {"status": "ERROR", "error_code": "LIBRARY_SCOPE_DENIED"}
    if not _verify_record_window(scope, record):
        return _stale_error()
    return None


def _ensure_request_scope(ws: Any) -> RequestGenerationScope:
    scope = getattr(ws._service, "_request_scope", None)
    if scope is None:
        scope = RequestGenerationScope(ws._service)
        ws._service._request_scope = scope
    return scope


def _verify_all_records(
    scope: RequestGenerationScope,
    allowed: set[str],
    request: DirectReviewRequest,
    records: list[ReviewRefRecord],
) -> dict[str, Any]:
    for record in records:
        failure = _verify_single_record(scope, allowed, request, record)
        if failure is not None:
            return failure
    return {"status": "OK", "hits": [dict(record.hit) for record in records]}


def verify_reviewed_refs_direct(
    ws: Any,
    allowed: set[str],
    review_registry: ReviewRefRegistry | None,
    request: DirectReviewRequest,
) -> dict[str, Any] | None:
    """Verify reviewed_refs against current sealed generations in O(1) without search.

    Returns None when any ref is unknown to the session registry so the caller
    can fall back to the deduplicated shortlist path.
    """
    if review_registry is None:
        return None
    records = review_registry.lookup_all(request.session_id, list(request.reviewed_refs))
    if records is None:
        return None
    return _verify_all_records(_ensure_request_scope(ws), allowed, request, records)


def _scoped_search_handler(view: Any, authorized_ids: list[str], policy: Any):
    from ._personal_mcp_session import apply_personal_mcp_disclosure, validate_personal_mcp_policy
    from .personal_delivery import _personal_mcp_error_response

    mcp_ops = view.mcp_handlers(
        authorized_ids,
        client_id=policy.session_id,
        allow_relative_path=policy.allow_relative_path,
    )
    search_op = mcp_ops["library_search"]

    def invoke(**search_args):
        denied = validate_personal_mcp_policy(policy, "library_search", search_args)
        if denied is not None:
            return denied
        try:
            result = search_op(**search_args)
            return apply_personal_mcp_disclosure(policy, "library_search", result)
        except (ValueError, KeyError) as exc:
            return _personal_mcp_error_response("library_search", exc)

    return invoke


def _frame_disclosure_allowed(policy: Any, frame_policy: Any) -> bool:
    if not policy.allow_frame_bytes or frame_policy is None:
        return False
    return frame_policy.allow_frame_disclosure is True


def _invoke_scoped_inspect(
    view: Any,
    authorized_ids: list[str],
    policies: tuple[Any, Any],
    inspect_args: dict[str, Any],
) -> dict[str, Any]:
    from ._personal_mcp_session import validate_personal_mcp_policy
    from .personal_delivery import _personal_mcp_error_response
    from .personal_frame_evidence import inspect_personal_frame_evidence

    policy, frame_policy = policies
    denied = validate_personal_mcp_policy(policy, "library_inspect_frame", inspect_args)
    if denied is not None:
        return denied
    try:
        return inspect_personal_frame_evidence(view, authorized_ids, inspect_args, frame_policy)
    except (ValueError, KeyError) as exc:
        return _personal_mcp_error_response("library_inspect_frame", exc)


def _scoped_inspect_handler(view: Any, authorized_ids: list[str], policy: Any, frame_policy: Any):
    if not _frame_disclosure_allowed(policy, frame_policy):
        return None
    policies = (policy, frame_policy)
    return lambda **inspect_args: _invoke_scoped_inspect(view, authorized_ids, policies, inspect_args)


def _authorized_library_ids(db: Any, view: Any, policy: Any) -> list[str]:
    return [
        item.library_id for item in db.libraries()
        if policy.allows_library(item.library_id) and view.is_authorized(item)
    ]


def _record_shortlist_hits(ctx: ShortlistContext, english_query: str, result: dict[str, Any]) -> None:
    if result.get("status") != "OK" or ctx.review_registry is None:
        return
    ctx.review_registry.record_hits(ctx.policy.session_id, english_query, result["hits"])


def _execute_shortlist_in_view(ctx: ShortlistContext, db: Any, store: Any, args: dict[str, Any]) -> dict[str, Any]:
    from .personal_delivery import DeliveryService
    from .personal_preview_adapter import PersonalPreviewService
    from .personal_shortlist import shortlist

    state = ctx.service.state
    view = DeliveryService(
        state, db, store, ctx.service.client,
        allowed=ctx.service.allowed, desktop=False,
        session_policy=ctx.policy, restore_on_init=False,
    )
    view._request_scope = RequestGenerationScope(view)
    view.preview_service = PersonalPreviewService(state, service=view)
    authorized_ids = _authorized_library_ids(db, view, ctx.policy)
    search_fn = _scoped_search_handler(view, authorized_ids, ctx.policy)
    inspect_fn = _scoped_inspect_handler(view, authorized_ids, ctx.policy, ctx.frame_policy)
    result = shortlist(search_fn, inspect=inspect_fn, **args)
    _record_shortlist_hits(ctx, args["english_query"], result)
    return result


def run_scoped_shortlist(ctx: ShortlistContext, args: dict[str, Any]) -> dict[str, Any]:
    """Run library_shortlist reusing one registry, job store, service, and generation cache."""
    from ._personal_mcp_session import validate_personal_mcp_policy
    from .personal_library_jobs import JobStore
    from .personal_library_registry import PersonalLibraryRegistry

    denied = validate_personal_mcp_policy(ctx.policy, "library_shortlist", args)
    if denied is not None:
        return denied
    state = ctx.service.state
    with closing(PersonalLibraryRegistry(state / "registry")) as db, closing(JobStore(state / "jobs")) as store:
        return _execute_shortlist_in_view(ctx, db, store, args)


def prepare_verified_hits(ws: Any, query: str, hits: list[dict[str, Any]]) -> list[Any]:
    """Pre-verify all hit candidates before entering SQLite atomic_batch()."""
    return [ws.prepare_verified_window_reference(dict(hit, query=query)) for hit in hits]


def resolve_reviewed_hits(
    scope: tuple[Any, set[str]],
    manager: Any,
    search: Any,
    args: dict[str, Any],
) -> dict[str, Any]:
    """Verify reviewed_refs in O(1) via session registry, falling back to scoped shortlist."""
    from .personal_shortlist import shortlist

    ws, allowed = scope
    direct_request = DirectReviewRequest(
        session_id=manager.policy.session_id,
        english_query=args["english_query"],
        library_ids=tuple(args["library_ids"]),
        reviewed_refs=tuple(args["reviewed_refs"]),
    )
    registry = manager.review_registry or getattr(manager.service, "_review_registry", None)
    result = verify_reviewed_refs_direct(ws, allowed, registry, direct_request)
    if result is not None:
        return result
    fallback = search if search is not None else _scoped_search_handler(
        ws._service, sorted(allowed), manager.policy,
    )
    return shortlist(fallback, **args)
