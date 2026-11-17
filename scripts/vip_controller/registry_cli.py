"""Agent-facing commands for the private local registry."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Sequence

from .local_registry import Registry, open_registry, resolve_registry_path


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
        common_dir = os.environ.get("VIP_CONTROL_GIT_COMMON_DIR")
        if not path or not common_dir:
            parser.error("H0 must supply VIP_CONTROL_REGISTRY_PATH and VIP_CONTROL_GIT_COMMON_DIR")
        try:
            pinned = resolve_registry_path(Path(common_dir), configured_path=Path(path))
            registry = open_registry(pinned)
            if not registry.is_bound_to_admin_checkout(Path(common_dir)):
                parser.error("registry is not bound to the configured H0 admin checkout")
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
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
