"""Read-only personal MCP search options, response projection and diagnostics."""
from __future__ import annotations

import os

from .personal_library_publication import MissingSearchPublication, validate_library_query
from .personal_mcp_pagination import validate_offset


_COMPACT_FIELDS = (
    "rank", "occurrence_id", "source_revision_id", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "evidence_class", "binding_eligible", "window_fingerprint", "score",
)


def _compact_search_result(result):
    """Project fresh records so later detailed requests keep the original data."""
    hits = [{field: hit[field] for field in _COMPACT_FIELDS} for hit in result["hits"]]
    return dict(result, hits=hits)


def _options(args):
    compact = args.pop("compact", False)
    if type(compact) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    options = {"mode": args.pop("mode")} if "mode" in args else {}
    if "offset" in args:
        options["offset"] = validate_offset(args.pop("offset"))
    return compact, options


def _missing_publication(pointer):
    code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
    return dict(status="ERROR", error_code=code, hits=[])


def mcp_search(service, scope, search, arguments):
    """Check the authorized library before revealing model or publication state."""
    args = arguments.copy()
    compact, options = _options(args)
    service.validate_arguments("library_search", args)
    key = service._scoped_library(args["library_id"], scope).library_id
    top_k = args.get("top_k", 10)
    validate_library_query(args["query"], top_k)
    if service.client is None:
        return dict(status="ERROR", error_code="LIBRARY_MODEL_UNAVAILABLE", hits=[])
    try:
        result = search(service.index, key, service.jobs, service.client,
                        args["query"], top_k=top_k, **options)
    except MissingSearchPublication:
        return _missing_publication(service.index / key / "current")
    if compact:
        result = _compact_search_result(result)
    return dict(status="OK", **result)
