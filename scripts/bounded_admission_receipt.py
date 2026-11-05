"""Stable CLI and import facade for synthetic PR #258 receipt handling."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from _bounded_admission.contract import (
    ATTRIBUTION, AUTHORIZATION, COUNT_FIELDS, EXPECTED_NODE_IDS_SHA256, LOCK_PATH,
    NODE_BASELINE_PATH, ORIGINAL_SOURCE_BLOBS, ORIGINAL_TEST_BLOB, RECEIPT_FIELDS,
    REPOSITORY, REQUIRED_ARTIFACTS, SCHEMA, SCOPE, SOURCE_PATHS, TEST_PATH, WORKFLOW,
    ReceiptValidationError,
)
from _bounded_admission.execution import run_receipt, verify_receipt
from _bounded_admission.identity import (
    _blob, _git, _identity, _is_sha, _positive_env_int,
)
from _bounded_admission.junit import (
    _canonical_nodes, _empty_junit, _junit_population, _parse_collect_output,
    _sha256, _xml_int, load_expected_nodes, required_file_blockers,
    validate_artifact_files,
)
from _bounded_admission.validation import (
    _validate_execution_results, _validate_node_evidence, _validate_receipt_boundaries,
    _validate_receipt_header, _validate_receipt_identity, _strict_int,
    ReceiptValidationContext, validate_receipt_payload,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("run", "verify"))
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--test-file", default=TEST_PATH)
    parser.add_argument("--junit", type=Path, default=Path("bounded-admission-junit.xml"))
    parser.add_argument("--receipt", type=Path, default=Path("bounded-admission-receipt.json"))
    args = parser.parse_args()
    if args.test_file != TEST_PATH:
        print(f"bounded-admission receipt rejected: unexpected focused test {args.test_file}", file=sys.stderr)
        return 1
    junit = args.junit if args.junit.is_absolute() else args.repo_root / args.junit
    receipt = args.receipt if args.receipt.is_absolute() else args.repo_root / args.receipt
    if args.action == "run":
        return run_receipt(args.repo_root, junit, receipt)
    try:
        verify_receipt(args.repo_root, junit, receipt)
    except (ReceiptValidationError, OSError, json.JSONDecodeError) as exc:
        print(f"bounded-admission receipt rejected: {exc}", file=sys.stderr)
        return 1
    print("bounded-admission receipt PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
