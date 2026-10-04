#!/usr/bin/env python3
"""Read-only verification CLI for a canonical G01 convergence matrix."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.remaining_work_convergence import ConvergenceMatrixError
from scripts.remaining_work_convergence_pairs import verify_complete_matrix


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def verify_matrix_path(matrix_path: Path, repo_root: Path) -> dict[str, object]:
    """Read the matrix once and validate its parsed value against those exact bytes."""

    try:
        raw = matrix_path.read_bytes()
    except OSError as exc:
        raise ConvergenceMatrixError("MATRIX_READ_FAILED", str(exc)) from exc
    try:
        document = json.loads(
            raw.decode("utf-8"),
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ConvergenceMatrixError("JSON_INVALID", str(exc)) from exc
    if not isinstance(document, Mapping):
        raise ConvergenceMatrixError("SCHEMA_INVALID", "matrix document must be a JSON object")
    verify_complete_matrix(document, raw, repo_root)
    candidates = document.get("candidates")
    if not isinstance(candidates, list):  # Full verifier normally catches this via schema.
        raise ConvergenceMatrixError("SCHEMA_INVALID", "candidates must be an array")
    return {
        "matrix_digest": document["matrix_digest"],
        "candidates": [
            {
                "task_id": candidate["task_id"],
                "candidate_sha": candidate["candidate_sha"],
                "tree_sha": candidate["tree_sha"],
            }
            for candidate in candidates
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = verify_matrix_path(args.matrix, args.repo_root)
    except ConvergenceMatrixError as exc:
        print(
            json.dumps(
                {"error_code": exc.code, "message": exc.message, "status": "BLOCKED"},
                separators=(",", ":"),
            ),
            file=sys.stderr,
        )
        return 2
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
