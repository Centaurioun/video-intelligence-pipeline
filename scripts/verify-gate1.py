#!/usr/bin/env python3
"""Gate-1 synthetic verifier CLI.

Flags:
    --schemas            verify the schemas/gate1 namespace closure
    --synthetic-only     static scan for provider/network/model/vector surfaces
    --candidate-root P   verify one written ten-artifact candidate root
    --m2                 run the aggregate check: schemas + synthetic-only +
                         exact ten-artifact closure + verification of the
                         committed positive produced artifact root

Exit codes: 0 success, 30 fail-closed verification failure.
No network operation is performed.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from gate1.artifacts import ARTIFACT_FILENAMES  # noqa: E402
from gate1.verify import (  # noqa: E402
    VerificationError,
    verify_path,
    verify_schemas,
    verify_synthetic_only,
)

EXIT_OK = 0
EXIT_VERIFICATION = 30
EXPECTED_ARTIFACT_COUNT = 10
PINNED_SYNTHETIC_ROOT = (
    REPO_ROOT / "tests" / "gate1" / "fixtures" / "positive" / "produced"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="verify-gate1.py",
        description="Fail-closed Gate-1 synthetic verifier.",
    )
    parser.add_argument("--schemas", action="store_true",
                        help="verify the schemas/gate1 namespace closure")
    parser.add_argument("--synthetic-only", action="store_true",
                        help="static scan for provider/network/model/vector surfaces")
    parser.add_argument("--candidate-root", default=None,
                        help="verify one written ten-artifact candidate root")
    parser.add_argument("--m2", action="store_true",
                        help="run the M2 aggregate check")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.schemas or args.m2:
            verify_schemas(REPO_ROOT / "schemas" / "gate1")
        if args.synthetic_only or args.m2:
            verify_synthetic_only(REPO_ROOT)
        if args.m2:
            if len(ARTIFACT_FILENAMES) != EXPECTED_ARTIFACT_COUNT:
                raise VerificationError("M2 requires the exact ten-artifact closure")
            verify_path(PINNED_SYNTHETIC_ROOT, mode="SYNTHETIC")
        if args.candidate_root:
            verify_path(Path(args.candidate_root))
    except VerificationError as exc:
        print(f"GATE1_VERIFY_FAIL: {exc}", file=sys.stderr)
        return EXIT_VERIFICATION
    print("GATE1_VERIFY_OK")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
