"""Read-only personal MCP search options, response projection and diagnostics."""
from __future__ import annotations

import os

from .personal_library_publication import MissingSearchPublication, validate_library_query


_COMPACT_FIELDS = (
    "rank", "occurrence_id", "source_revision_id", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "evidence_class", "binding_eligible", "window_fingerprint", "score",
)
_PUBLIC_HIT_FIELDS = _COMPACT_FIELDS + (
    "generation_id", "revision_id", "video_space_id",
    "expected_ordinal", "vector_row_id", "source_sha256",
)


def _compact_search_result(result):
    """Project fresh records so later detailed requests keep the original data."""
    hits = [{field: hit[field] for field in _COMPACT_FIELDS} for hit in result["hits"]]
    return dict(result, hits=hits)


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


def _options(args):
    compact = args.pop("compact", False)
    if type(compact) is not bool:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    options = {"mode": args.pop("mode")} if "mode" in args else {}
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
    return dict(status="OK", **project_search_result(result, compact=compact))
