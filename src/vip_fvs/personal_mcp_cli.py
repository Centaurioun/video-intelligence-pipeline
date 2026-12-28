"""CLI client for the same local VIP stdio server used by Codex."""
import argparse
import asyncio
import json
import os
from pathlib import Path


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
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
    pools.add_argument("--reviewed-refs", nargs="+", help="Keep only these review_ref values in order")
    pools.add_argument("--seconds", type=int, choices=[30, 45], default=30)
    pools.add_argument("--alternatives", type=int, default=1)
    for command in (query, pools):
        command.add_argument("--english-query", required=True,
                             help="Translate visual intent to English first. Keep names and constraints.")
    for name in ("context", "inspect", "open"):
        command = sub.add_parser(name)
        command.add_argument("library_id")
        if name != "inspect":
            command.add_argument("generation")
        command.add_argument("occurrence_id")
        command.add_argument("window_fingerprint")
        if name == "open":
            command.add_argument("--show", action="store_true", required=True,
                                 help="Show a muted player only at explicit user request.")
    args = {k: v for k, v in vars(parser.parse_args(argv)).items() if v is not None}
    action = args.pop("action")
    if action == "search":
        args["query"] = args.pop("english_query")
    if action in ("context", "inspect"):
        args["source_ref"] = args.pop("occurrence_id")
        if action == "context":
            args.update(context_generation=args.pop("generation"), max_frames=3)
        action = "inspect_frame"
    elif action == "open":
        args.pop("show")
        action = "open_moment"
    return "library_" + action, args


async def request(name, args):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    root = Path(os.environ.get("VIP_WORKSPACE", Path.home() / "VIP-Discovery"))
    server = StdioServerParameters(command="/bin/sh", args=[str(root / "codex-mcp/vip.sh")],
                                  env={"VIP_WORKSPACE": str(root)})
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()
        return await fetch_page(session, name, args, args.pop("page", 1))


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
    result = asyncio.run(request(*parse()))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    raise SystemExit(int(result.get("status") == "ERROR"))
