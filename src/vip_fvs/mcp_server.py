"""Official MCP stdio adapter for bounded VIP discovery."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

from .mcp_tools import build_product_handlers


_FILTER_PROPERTIES = {
    "codec": {"type": "string"},
    "min_width": {"type": "integer", "minimum": 1},
    "max_width": {"type": "integer", "minimum": 1},
    "min_height": {"type": "integer", "minimum": 1},
    "max_height": {"type": "integer", "minimum": 1},
    "stream_index": {"type": "integer", "minimum": 0},
}
_FILTER_SCHEMA = {"type": "object", "properties": _FILTER_PROPERTIES,
                  "additionalProperties": False}
_TOP_K = {"type": "integer", "minimum": 1, "maximum": 100}
_READ_ONLY = types.ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
_TOOLS = (
    types.Tool(name="search", description="Search the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "metadata_filter": _FILTER_SCHEMA}, "required": ["query"], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="search_intelligence", description="Expand terminology and search the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "per_query_top_k": _TOP_K, "metadata_filter": _FILTER_SCHEMA},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="similarity", description="Find similar moments or videos in the trusted local VIP index.", inputSchema={
        "type": "object", "properties": {"candidate_ref": {"type": "string"},
        "mode": {"type": "string", "enum": ["MOMENT", "VIDEO"]}, "top_k": _TOP_K},
        "required": ["candidate_ref", "mode"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="candidate_detail", description="Resolve a candidate reference from this server session.", inputSchema={
        "type": "object", "properties": {"candidate_ref": {"type": "string"}},
        "required": ["candidate_ref"], "additionalProperties": False}, annotations=_READ_ONLY),
    types.Tool(name="search_hybrid", description="Run trusted hybrid dense and FTS5 lexical POINT search.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K,
        "per_query_top_k": _TOP_K}, "required": ["query"], "additionalProperties": False},
        annotations=_READ_ONLY),
    types.Tool(name="search_video", description="Search admitted ordered-video windows.", inputSchema={
        "type": "object", "properties": {"query": {"type": "string"}, "top_k": _TOP_K},
        "required": ["query"], "additionalProperties": False}, annotations=_READ_ONLY),
)


def _valid_arguments(name: str, args: object) -> bool:
    if type(args) is not dict:
        return False
    schemas = {tool.name: tool.input_schema for tool in _TOOLS}
    schema = schemas.get(name)
    if schema is None or set(args) - set(schema["properties"]):
        return False
    if not set(schema["required"]).issubset(args):
        return False
    for key, value in args.items():
        if key == "metadata_filter":
            if type(value) is not dict or set(value) - set(_FILTER_PROPERTIES):
                return False
            if any(type(item) is not str for field, item in value.items()
                   if field == "codec"):
                return False
            if any(type(item) is not int or item < _FILTER_PROPERTIES[field].get("minimum", 0)
                   for field, item in value.items() if field != "codec"):
                return False
        elif key in {"top_k", "per_query_top_k"}:
            if type(value) is not int or not 1 <= value <= 100:
                return False
        elif key == "mode":
            if type(value) is not str or value not in {"MOMENT", "VIDEO"}:
                return False
        elif type(value) is not str:
            return False
    return True


def _json_result(value: object, *, is_error: bool = False) -> types.CallToolResult:
    return types.CallToolResult(
        content=[types.TextContent(text=json.dumps(value, ensure_ascii=False, separators=(",", ":")))],
        isError=is_error,
    )


def _invoke_handler(handler: Any, arguments: dict[str, Any]) -> types.CallToolResult:
    try:
        return _json_result(handler(**arguments))
    except Exception:
        return _json_result(
            {"status": "ERROR", "error_code": "DISCOVERY_FAILED", "candidates": []},
            is_error=True,
        )


def _build_server(args: argparse.Namespace) -> Server:
    from .cli import _product_runtime, _validate_cli_dir_nofollow, _validate_cli_input_file_nofollow
    from .semantic_index import PersistentLocalSemanticIndexEngine
    from .source_adapter import load_multi_source_manifest

    manifest_path = Path(args.manifest)
    index_root = Path(args.index_root)
    profile_path = Path(args.model_profile_json) if args.model_profile_json else None
    _validate_cli_input_file_nofollow(manifest_path, "MANIFEST")
    _validate_cli_dir_nofollow(index_root, "INDEX_ROOT")
    if profile_path is not None:
        _validate_cli_input_file_nofollow(profile_path, "MODEL_PROFILE")
    runtime, _ = _product_runtime(argparse.Namespace(
        fake_embedder=True, model_profile_json=profile_path, model_root=None,
        model_identity=None, model_revision=None, weights_sha256=None,
        pilot_authorization=None, output_root=None,
    ), index_operation=False)
    handlers = build_product_handlers(
        index_root=index_root, manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime, semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
    )
    discovery_lock = asyncio.Lock()

    async def list_tools(_context: Any, _params: Any) -> types.ListToolsResult:
        return types.ListToolsResult(tools=list(_TOOLS))

    async def call_tool(_context: Any, params: types.CallToolRequestParams) -> types.CallToolResult:
        name = params.name
        arguments = params.arguments if params.arguments is not None else {}
        if name not in handlers:
            return _json_result({"error_code": "MCP_TOOL_UNKNOWN"}, is_error=True)
        if not _valid_arguments(name, arguments):
            return _json_result({"error_code": "MCP_ARGUMENTS_INVALID"}, is_error=True)
        async with discovery_lock:
            return _invoke_handler(handlers[name], arguments)

    return Server("vip-fvs", version="1", on_list_tools=list_tools, on_call_tool=call_tool)


async def _serve(server: Server) -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--index-root", required=True)
    parser.add_argument("--fake-embedder", action="store_true", required=True,
                        help="require deterministic synthetic runtime; models are never loaded")
    parser.add_argument("--model-profile-json",
                        help="trusted local synthetic profile used to bind the index")
    args = parser.parse_args(argv)
    try:
        asyncio.run(_serve(_build_server(args)))
        return 0
    except Exception:
        sys.stderr.write("MCP_SERVER_STARTUP_FAILED\n")
        sys.stderr.flush()
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
