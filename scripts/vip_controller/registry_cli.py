"""Agent-facing commands for the private local registry."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Sequence

from .local_registry import Registry, open_registry


def main(argv: Sequence[str] | None = None, *, registry: Registry | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vip-registry")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inventory")
    listing = commands.add_parser("list")
    listing.add_argument("--status", default=None)
    removal = commands.add_parser("remove")
    removal.add_argument("--approved-plan-id", required=True)
    args = parser.parse_args(argv)
    if registry is None:
        path = os.environ.get("VIP_CONTROL_REGISTRY_PATH")
        if not path:
            parser.error("VIP_CONTROL_REGISTRY_PATH must be supplied by H0")
        registry = open_registry(Path(path))
    if args.command in {"inventory", "list"}:
        rows = registry.inventory()
        if args.command == "list" and args.status:
            rows = tuple(row for row in rows if row["status"].lower() == args.status.lower())
        print(json.dumps(rows, sort_keys=True))
        return 0
    parser.error("approved removal plans are not available in this registry instance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
