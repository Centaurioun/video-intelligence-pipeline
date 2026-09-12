#!/usr/bin/env python3
"""Minimal T00 verifier bootstrap; later cards extend this command."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gate0.config import ConfigError, load_config  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", action="store_true")
    parser.add_argument("--digests", action="store_true")
    parser.add_argument("--config-path", type=Path, default=Path("config/gate0/default.json"))
    parser.add_argument("--lock-path", type=Path, default=Path("requirements/gate0.lock"))
    args, extra = parser.parse_known_args(argv)
    if extra or not (args.config and args.digests):
        parser.error("T00 bootstrap requires --config --digests")
    try:
        result = load_config(args.config_path, lock_path=args.lock_path)
    except ConfigError as exc:
        print(f"CONFIG_INVALID: {exc}", file=sys.stderr)
        return 30
    print(f"config_digest={result.config_digest}")
    print(f"dependency_lock_digest={result.dependency_lock_digest}")
    print(f"python_version={result.python_version}")
    print("runtime_feasibility=NOT_OBSERVED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
