"""CLI client for the same local VIP stdio server used by Codex."""
import argparse
import asyncio
import json
import os
from pathlib import Path

from .personal_saved_selection import load_selection, save_selection


def _add_management_commands(sub):
    sub.add_parser("folders").add_argument("--page", type=int, default=None)
    sub.add_parser("register").add_argument("folder")
    for name in ("index", "cancel", "retry"):
        command = sub.add_parser(name)
        command.add_argument("library_id")
        if name != "index":
            command.add_argument("job_id")
    collections = sub.add_parser("collections")
    paging = collections.add_mutually_exclusive_group()
    paging.add_argument("--offset", type=int, default=None)
    paging.add_argument("--page", type=int, default=None)
    sub.add_parser("collection").add_argument("collection_id")
    publish = sub.add_parser("collect", help="Share a saved selection with desktop Collections")
    publish.add_argument("selection")
    publish.add_argument("--title", required=True)


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("recall").add_argument("selection")
    _add_management_commands(sub)
    listing = sub.add_parser("list")
    listing.add_argument("--page", type=int, default=1)
    sub.add_parser("status").add_argument("library_id")
    query = sub.add_parser("search")
    query.add_argument("library_id")
    query.add_argument("--mode", choices=["MOMENT", "VIDEO"], default="VIDEO")
    query.add_argument("--top-k", type=int, default=5)
    query.add_argument("--page", type=int, default=1)
    pools = sub.add_parser("shortlist")
    pools.add_argument("library_ids", nargs="+")
    pools.add_argument("--save", help="Save only explicitly reviewed candidates locally")
    pools.add_argument("--diverse", action="store_true", default=None, help="Space out visually similar results")
    pools.add_argument("--similar-to", help="Rank by color and layout of this review_ref")
    pools.add_argument("--reviewed-refs", nargs="+", help="Keep only these review_ref values in order")
    pools.add_argument("--seconds", type=int, choices=[30, 45], default=30)
    pools.add_argument("--alternatives", type=int, default=1)
    for command in (query, pools):
        command.add_argument("--english-query", required=True,
                             help="Translate visual intent to English first. Keep names and constraints.")
    for name in ("context", "inspect", "motion", "open"):
        command = sub.add_parser(name)
        command.add_argument("library_id")
        if name != "inspect":
            command.add_argument("generation")
        command.add_argument("occurrence_id")
        command.add_argument("window_fingerprint")
        if name == "motion":
            command.add_argument("--peak", dest="motion_peak", action="store_true", default=None)
            command.add_argument("--motion-offset-ms", type=int, default=0)
        if name == "open":
            command.add_argument("--show", action="store_true", required=True,
                                 help="Show a muted player only at explicit user request.")
    args = {k: v for k, v in vars(parser.parse_args(argv)).items() if v is not None}
    action = args.pop("action")
    return _route(action, args)

_COLLECTION_OPS = {
    "collections": "collection_list",
    "collection": "collection_detail",
    "collect": "collection_save",
}


def _route_collection(action, args):
    if action == "collections" and "page" not in args:
        args.setdefault("offset", 0)
    return _COLLECTION_OPS[action], args


def _route(action, args):
    if action in _COLLECTION_OPS:
        return _route_collection(action, args)
    if action == "search":
        args["query"] = args.pop("english_query")
    if action in ("context", "inspect", "motion"):
        args["source_ref"] = args.pop("occurrence_id")
        if action == "motion":
            args.update(context_generation=args.pop("generation"), max_frames=4)
        if action == "context":
            args.update(context_generation=args.pop("generation"), max_frames=3)
        action = "inspect_frame"
    elif action == "open":
        args.pop("show")
        action = "open_moment"
    return "library_" + action, args


def _prepare(root, name, args):
    if name == "collection_save":
        saved = load_selection(root, args.pop("selection"))
        args.update({k: saved[k] for k in ("library_ids", "english_query", "reviewed_refs")})
    if name == "library_recall":
        args = load_selection(root, args["selection"])
        name = "library_shortlist"
    save = args.pop("save", None)
    if save and (not args.get("reviewed_refs") or args.get("similar_to")):
        raise ValueError("REVIEWED_SELECTION_REQUIRED")
    return name, args, save


async def request(name, args):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    root = Path(os.environ.get("VIP_WORKSPACE", Path.home() / "VIP-Discovery"))
    name, args, save = _prepare(root, name, args)
    server = StdioServerParameters(command="/bin/sh", args=[str(root / "codex-mcp/vip.sh")],
                                  env={"VIP_WORKSPACE": str(root)})
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        result = await fetch_request(session, name, args)
    if save and result.get("status") == "OK":
        save_selection(root, save, args)
        result["saved"] = save
    return result


_DEFAULT_COLLECTIONS_PAGE_SIZE = 50
_MAX_CLI_OFFSET = 5000
_MAX_CURSOR_STEP = 100


async def _call_tool_payload(session, name, args):
    result = await session.call_tool(name, args)
    return result, json.loads(result.content[0].text)


def _offset_step_args(args, remaining, cursor):
    step_args = dict(args, limit=min(_MAX_CURSOR_STEP, remaining))
    if cursor is not None:
        step_args["cursor"] = cursor
    return step_args


async def _advance_to_offset(session, name, args, offset):
    cursor = None
    remaining = offset
    while remaining > 0:
        _, payload = await _call_tool_payload(session, name, _offset_step_args(args, remaining, cursor))
        if payload.get("status") != "OK":
            return None, payload
        count = len(payload.get("collections", ()))
        remaining -= count
        cursor = payload.get("next_cursor") if count > 0 else None
        if not cursor:
            return None, dict(status="OK", collections=[], has_more=False, total=payload.get("total", 0))
    return cursor, None


def _strip_next_cursor(payload):
    if payload.get("status") == "OK":
        payload.pop("next_cursor", None)
    return payload


def _valid_offset(offset):
    return type(offset) is int and 0 <= offset <= _MAX_CLI_OFFSET


async def fetch_offset(session, name, args, offset):
    if not _valid_offset(offset):
        return dict(status="ERROR", error_code="PAGE_OUT_OF_RANGE")
    if offset == 0:
        return await fetch_page(session, name, args, 1)
    cursor, done = await _advance_to_offset(session, name, args, offset)
    if done is not None:
        return done
    _, payload = await _call_tool_payload(
        session, name, dict(args, limit=_DEFAULT_COLLECTIONS_PAGE_SIZE, cursor=cursor)
    )
    return _strip_next_cursor(payload)


async def fetch_request(session, name, args):
    if "offset" in args and "page" in args:
        return dict(status="ERROR", error_code="BRIDGE_ARGUMENTS_INVALID")
    if "offset" in args:
        offset = args.pop("offset")
        return await fetch_offset(session, name, args, offset)
    page = args.pop("page", 1)
    return await fetch_page(session, name, args, page)


async def fetch_page(session, name, args, page):
    if not 1 <= page <= 100:
        return dict(status="ERROR", error_code="PAGE_OUT_OF_RANGE")
    for index in range(page):
        result = await session.call_tool(name, args)
        payload = json.loads(result.content[0].text)
        if payload.get("status") != "OK":
            return payload
        if index + 1 == page:
            if name == "library_inspect_frame":
                payload["images"] = [image.data for image in result.content[1:]]
            payload.pop("next_cursor", None)
            return payload
        if not payload.get("next_cursor"):
            return dict(status="ERROR", error_code="PAGE_NOT_FOUND")
        args = dict(args, cursor=payload["next_cursor"])


if __name__ == "__main__":
    try:
        result = asyncio.run(request(*parse()))
    except FileExistsError:
        result = dict(status="ERROR", error_code="SELECTION_NAME_IN_USE")
    except (ValueError, OSError):
        result = dict(status="ERROR", error_code="SELECTION_INVALID_OR_UNAVAILABLE")
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    raise SystemExit(int(result.get("status") == "ERROR"))
