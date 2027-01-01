"""Read-only personal MCP list/search pagination, projection and diagnostics."""
from __future__ import annotations

import os
from dataclasses import dataclass

from ._personal_mcp_errors import PersonalMcpDomainError
from .personal_library_publication import (
    MissingSearchPublication,
    PublicationVerificationError,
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
_PUBLIC_HIT_FIELDS = _COMPACT_FIELDS + (
    "generation_id", "revision_id", "video_space_id",
    "expected_ordinal", "vector_row_id", "source_sha256",
    "matched_variant",
)
_LIST_ALLOWED_KEYS = frozenset({"limit", "cursor"})


@dataclass(frozen=True)
class McpSessionScope:
    """Authorized library scope and optional client binding for MCP handlers."""

    authorized_ids: frozenset[str] | None
    client_id: str | None = None
    allow_relative_path: bool = False


@dataclass(frozen=True)
class _SearchRequest:
    key: str
    query: str
    top_k: int
    compact: bool
    allow_relative_path: bool
    mode: str
    cursor: object
    options: dict[str, object]

    @property
    def expand_terms(self) -> bool:
        return self.options.get("expand_terms") is True


def _unpack_session_scope(
    scope: frozenset[str] | McpSessionScope | None,
) -> tuple[frozenset[str] | None, str | None]:
    if isinstance(scope, McpSessionScope):
        return scope.authorized_ids, scope.client_id
    return scope, None


def _compact_hit(hit):
    projected = {field: hit[field] for field in _COMPACT_FIELDS}
    if "matched_variant" in hit:
        projected["matched_variant"] = hit["matched_variant"]
    return projected


def _compact_search_result(result):
    """Project fresh records so later detailed requests keep the original data."""
    hits = [_compact_hit(hit) for hit in result["hits"]]
    return {**result, "hits": hits}


def _project_hit(hit, fields):
    return {field: hit[field] for field in fields if field in hit}


def project_search_result(result, *, compact=False, allow_relative_path_disclosure=False):
    """Project fresh hit records using an explicit public-schema allowlist."""
    if compact:
        return _compact_search_result(result)
    extra = ("relative_path",) if allow_relative_path_disclosure is True else ()
    fields = _PUBLIC_HIT_FIELDS + extra
    hits = [_project_hit(hit, fields) for hit in result["hits"]]
    return dict(result, hits=hits)


def _search_options(args):
    compact = args.pop("compact", False)
    expand_terms = args.pop("expand_terms", False)
    if type(compact) is not bool or type(expand_terms) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    has_mode = "mode" in args
    mode = args.pop("mode") if has_mode else "MOMENT"
    if type(mode) is not str or mode not in ("MOMENT", "VIDEO"):
        raise ValueError("LIBRARY_QUERY_INVALID")
    cursor = args.pop("cursor", None)
    options = {"mode": mode} if has_mode else {}
    if expand_terms:
        options["expand_terms"] = True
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


def _next_page_cursor(
    context: CursorContext,
    generation: str,
    next_offset: int,
    has_more: bool,
) -> str | None:
    return encode_cursor(context, generation, next_offset) if has_more else None


def mcp_list_libraries(service, scope, arguments):
    """List authorized libraries with opaque cursor pagination."""
    authorized_ids, client_id = _unpack_session_scope(scope)
    limit, cursor = _list_options(arguments)
    libraries = sorted(
        (
            {"library_id": item.library_id, "name": item.name}
            for item in service.registry.libraries()
            if authorized_ids is None or item.library_id in authorized_ids
        ),
        key=lambda item: (item["library_id"], item["name"]),
    )
    total = len(libraries)
    generation = library_list_generation(libraries)
    context = CursorContext(
        operation="library_list",
        client_id=resolve_client_id(service.client, client_id),
        scope=tuple(sorted(authorized_ids)) if authorized_ids is not None else (),
    )
    offset = 0
    if cursor is not None:
        decoded = decode_and_validate_cursor(cursor, context)
        validate_cursor_generation(decoded, generation, total)
        offset = decoded.offset
    page = libraries[offset:offset + limit]
    next_offset = offset + len(page)
    has_more = bool(page) and next_offset < total
    return {
        "status": "OK",
        "libraries": page,
        "next_cursor": _next_page_cursor(context, generation, next_offset, has_more),
        "has_more": has_more,
        "total": total,
    }


def _parse_search_request(service, scope, arguments) -> _SearchRequest:
    authorized_ids, _ = _unpack_session_scope(scope)
    args = arguments.copy()
    compact, mode, cursor, options = _search_options(args)
    service.validate_arguments("library_search", args)
    key = service._scoped_library(args["library_id"], authorized_ids).library_id
    top_k = args.get("top_k", 10)
    validate_library_query(args["query"], top_k)
    return _SearchRequest(
        key=key,
        query=args["query"],
        top_k=top_k,
        compact=compact,
        allow_relative_path=isinstance(scope, McpSessionScope) and scope.allow_relative_path,
        mode=mode,
        cursor=cursor,
        options=options,
    )


def _search_context(service, authorized_ids, client_id, request: _SearchRequest) -> CursorContext:
    return CursorContext(
        operation="library_search",
        client_id=resolve_client_id(service.client, client_id),
        scope=tuple(sorted(authorized_ids)) if authorized_ids is not None else (),
        library_id=request.key,
        query=request.query,
        mode=request.mode,
        expand_terms=request.expand_terms,
    )


def _verified_assistance(results):
    """Require a shared query plan across all successfully searched libraries."""
    records = [result.get("query_assistance") for result in results]
    first = records[0]
    if type(first) is not dict or not first or any(record != first for record in records[1:]):
        raise PersonalMcpDomainError("LIBRARY_INDEX_VERIFICATION_FAILED")
    return first


def _format_search_page(
    result: dict[str, object],
    request: _SearchRequest,
    context: CursorContext,
    decoded,
) -> dict[str, object]:
    offset = decoded.offset if decoded is not None else 0
    hits = result["hits"]
    total = result.get("total", len(hits))
    generation = str(result.get("generation", ""))
    if decoded is not None:
        validate_cursor_generation(decoded, generation, total)
    if request.expand_terms:
        _verified_assistance((result,))
    next_offset = offset + len(hits)
    has_more = bool(hits) and next_offset < total
    body = project_search_result(
        result, compact=request.compact, allow_relative_path_disclosure=request.allow_relative_path,
    )
    return {
        "status": "OK",
        **body,
        "total": total,
        "has_more": has_more,
        "next_cursor": _next_page_cursor(context, generation, next_offset, has_more),
    }


def mcp_search(service, scope, search, arguments):
    """Check the authorized library before revealing model or publication state."""
    authorized_ids, client_id = _unpack_session_scope(scope)
    if "library_id" not in arguments:
        return _all_videos(service, scope, search, arguments)
    request = _parse_search_request(service, scope, arguments)
    context = _search_context(service, authorized_ids, client_id, request)
    decoded = decode_and_validate_cursor(request.cursor, context) if request.cursor is not None else None
    offset = decoded.offset if decoded is not None else 0
    options = dict(request.options, offset=offset) if offset > 0 else request.options
    if service.client is None:
        return {"status": "ERROR", "error_code": "LIBRARY_MODEL_UNAVAILABLE", "hits": []}
    try:
        result = search(service.index, request.key, service.jobs, service.client,
                        request.query, top_k=request.top_k, **options)
    except PublicationVerificationError:
        page = {"status": "ERROR", "error_code": "LIBRARY_INDEX_VERIFICATION_FAILED", "hits": []}
    except MissingSearchPublication:
        page = _missing_publication(service.index / request.key / "current")
    else:
        page = _format_search_page(result, request, context, decoded)
    _verify_all_authorized(service, (request.key,))
    return page


def _authorized_library_keys(service, authorized):
    keys = sorted(
        item.library_id for item in service.registry.libraries()
        if authorized is not None and item.library_id in authorized
    )
    if not keys:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    return keys


def _verify_all_authorized(service, keys):
    authorized_now = getattr(service, "is_authorized", None)
    if authorized_now and not all(authorized_now(service.registry.get(k)) for k in keys):
        raise ValueError("LIBRARY_SCOPE_DENIED")


def _all_videos_generation(groups, unavailable):
    import hashlib
    import json
    if len({g["compatibility_sha256"] for g in groups.values()}) != 1:
        raise PersonalMcpDomainError("LIBRARY_INDEX_VERIFICATION_FAILED")
    generations = {k: g["generation"] for k, g in groups.items()}
    digest = hashlib.sha256(
        json.dumps([generations, unavailable], sort_keys=True).encode()
    ).hexdigest()
    return generations, digest


def _all_videos(service, scope, search, arguments):
    authorized, client_id = _unpack_session_scope(scope)
    keys = _authorized_library_keys(service, authorized)
    req = _parse_search_request(service, scope, dict(arguments, library_id=keys[0]))
    ctx = CursorContext("library_search_all", resolve_client_id(service.client, client_id),
                        tuple(keys), query=req.query, mode=req.mode, expand_terms=req.expand_terms)
    cursor = decode_and_validate_cursor(req.cursor, ctx) if req.cursor is not None else None
    offset = cursor.offset if cursor else 0
    if service.client is None:
        return {"status": "ERROR", "error_code": "LIBRARY_MODEL_UNAVAILABLE", "hits": []}
    groups, unavailable = {}, {}
    options = dict(req.options, mode=req.mode, _prefix=offset)
    for key in keys:
        service._scoped_library(key, authorized)
        try:
            groups[key] = search(service.index, key, service.jobs, service.client, req.query,
                                 top_k=req.top_k, **options)
        except MissingSearchPublication:
            unavailable[key] = _missing_publication(service.index / key / "current")["error_code"]
        except PublicationVerificationError:
            unavailable[key] = "LIBRARY_INDEX_VERIFICATION_FAILED"
    _verify_all_authorized(service, keys)
    if not groups:
        return dict(status="ERROR", hits=[], error_code=next(iter(unavailable.values())),
                    unavailable=unavailable)
    generations, generation = _all_videos_generation(groups, unavailable)
    total = sum(g["total"] for g in groups.values())
    if cursor:
        validate_cursor_generation(cursor, generation, total)
    hits = _combined_page(groups, req, offset)
    more = offset + len(hits) < total
    partial = unavailable or any(g["coverage"] != "COMPLETE" for g in groups.values())
    page = dict(status="OK", hits=hits, generations=generations, unavailable=unavailable,
                coverage="PARTIAL" if partial else "COMPLETE", total=total, has_more=more,
                next_cursor=_next_page_cursor(ctx, generation, offset + len(hits), more))
    if req.expand_terms:
        page["query_assistance"] = _verified_assistance(groups.values())
    return page


def _combined_page(groups, request, offset):
    ranked = []
    for key, group in groups.items():
        projected = project_search_result(group, compact=request.compact,
                                          allow_relative_path_disclosure=request.allow_relative_path)
        ranked.extend(dict(hit, library_id=key, generation=group["generation"])
                      for hit in projected["hits"])
    ranked.sort(key=lambda h: (-h["score"], h["library_id"], h["rank"]))
    return [dict(hit, rank=i) for i, hit in
            enumerate(ranked[offset:offset + request.top_k], offset + 1)]
