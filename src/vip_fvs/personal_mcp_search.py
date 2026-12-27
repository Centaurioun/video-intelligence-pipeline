"""Read-only personal MCP search options, response projection and diagnostics."""
from __future__ import annotations

import os

from .personal_library_publication import MissingSearchPublication, validate_library_query


_COMPACT_FIELDS = (
    "rank", "occurrence_id", "source_revision_id", "stream_index",
    "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
    "evidence_class", "binding_eligible", "window_fingerprint", "score",
)


def _compact_search_result(result):
    """Project fresh records so later detailed requests keep the original data."""
    hits = [{field: hit[field] for field in _COMPACT_FIELDS} for hit in result["hits"]]
    return dict(result, hits=hits)


def _is_hidden_path_field(key, allow_relative_path):
    if key == "relative_path":
        return not allow_relative_path
    return key == "path" or key.endswith("_path")


def _strip_path_fields(hit, allow_relative_path=False):
    return {
        key: value for key, value in hit.items()
        if not _is_hidden_path_field(key, allow_relative_path)
    }


def _project_search_result(result, *, compact=False, allow_relative_path_disclosure=False):
    """Project fresh hit records with fail-closed filesystem path redaction."""
    if compact:
        return _compact_search_result(result)
    allow_paths = allow_relative_path_disclosure is True
    hits = [_strip_path_fields(hit, allow_paths) for hit in result["hits"]]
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


def mcp_search(
    service,
    scope,
    search,
    arguments,
    *,
    allow_relative_path_disclosure: bool = False,
):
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
    projected = _project_search_result(
        result,
        compact=compact,
        allow_relative_path_disclosure=allow_relative_path_disclosure,
    )
    return dict(status="OK", **projected)
