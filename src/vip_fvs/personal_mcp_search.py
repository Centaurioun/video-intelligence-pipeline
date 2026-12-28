"""Read-only personal MCP list/search pagination, projection and diagnostics."""
from __future__ import annotations

import os

from .personal_library_publication import (
    MissingSearchPublication,
    validate_library_query,
)
from .personal_mcp_cursor import (
    DEFAULT_LIST_LIMIT,
    CursorContext,
    decode_and_validate_cursor,
    encode_cursor,
    library_list_generation,
    resolve_client_id,
    validate_cursor_generation,
)

_COMPACT_FIELDS = (
    "rank", "occurrence_id", "source_revision_id", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "evidence_class", "binding_eligible", "window_fingerprint", "score",
)
_LIST_ALLOWED_KEYS = frozenset({"limit", "cursor"})


def _compact_search_result(result):
    """Project fresh records so later detailed requests keep the original data."""
    hits = [{field: hit[field] for field in _COMPACT_FIELDS} for hit in result["hits"]]
    return {**result, "hits": hits}


def _search_options(args):
    compact = args.pop("compact", False)
    if type(compact) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    has_mode = "mode" in args
    mode = args.pop("mode") if has_mode else "MOMENT"
    if type(mode) is not str or mode not in ("MOMENT", "VIDEO"):
        raise ValueError("LIBRARY_QUERY_INVALID")
    cursor = args.pop("cursor", None)
    options = {"mode": mode} if has_mode else {}
    return compact, mode, cursor, options


def _missing_publication(pointer):
    code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
    return {"status": "ERROR", "error_code": code, "hits": []}


def _list_options(arguments):
    if type(arguments) is not dict or set(arguments) - _LIST_ALLOWED_KEYS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    limit = arguments.get("limit", DEFAULT_LIST_LIMIT)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return limit, arguments.get("cursor")


def mcp_list_libraries(service, scope, arguments, *, client_id: str | None = None):
    """List authorized libraries with opaque cursor pagination."""
    limit, cursor = _list_options(arguments)
    libraries = sorted(
        (
            {"library_id": item.library_id, "name": item.name}
            for item in service.registry.libraries()
            if scope is None or item.library_id in scope
        ),
        key=lambda item: (item["library_id"], item["name"]),
    )
    total = len(libraries)
    generation = library_list_generation(libraries)
    context = CursorContext(
        operation="library_list",
        client_id=resolve_client_id(service.client, client_id),
        scope=tuple(sorted(scope)) if scope is not None else (),
    )
    offset = 0
    if cursor is not None:
        decoded = decode_and_validate_cursor(cursor, context)
        validate_cursor_generation(decoded, generation, total)
        offset = decoded.offset
    page = libraries[offset:offset + limit]
    next_offset = offset + len(page)
    has_more = bool(page) and next_offset < total
    next_cursor = encode_cursor(context, generation, next_offset) if has_more else None
    return {
        "status": "OK",
        "libraries": page,
        "next_cursor": next_cursor,
        "has_more": has_more,
        "total": total,
    }


def mcp_search(service, scope, search, arguments, *, client_id: str | None = None):
    """Check the authorized library before revealing model or publication state."""
    args = arguments.copy()
    compact, mode, cursor, options = _search_options(args)
    service.validate_arguments("library_search", args)
    key = service._scoped_library(args["library_id"], scope).library_id
    top_k = args.get("top_k", 10)
    validate_library_query(args["query"], top_k)
    context = CursorContext(
        operation="library_search",
        client_id=resolve_client_id(service.client, client_id),
        scope=tuple(sorted(scope)) if scope is not None else (),
        library_id=key,
        query=args["query"],
        mode=mode,
    )
    decoded = decode_and_validate_cursor(cursor, context) if cursor is not None else None
    offset = decoded.offset if decoded is not None else 0
    if offset > 0:
        options["offset"] = offset
    if service.client is None:
        return {"status": "ERROR", "error_code": "LIBRARY_MODEL_UNAVAILABLE", "hits": []}
    try:
        result = search(service.index, key, service.jobs, service.client,
                        args["query"], top_k=top_k, **options)
    except MissingSearchPublication:
        return _missing_publication(service.index / key / "current")
    total = result.get("total", len(result["hits"]))
    generation = str(result.get("generation", ""))
    if decoded is not None:
        validate_cursor_generation(decoded, generation, total)
    next_offset = offset + len(result["hits"])
    has_more = bool(result["hits"]) and next_offset < total
    next_cursor = encode_cursor(context, generation, next_offset) if has_more else None
    if compact:
        result = _compact_search_result(result)
    return {
        "status": "OK",
        **result,
        "total": total,
        "has_more": has_more,
        "next_cursor": next_cursor,
    }
