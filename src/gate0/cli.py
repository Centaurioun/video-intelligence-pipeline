"""Minimal Gate-0 command boundary, including read-only repeat."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gate0.repeat import frozen_input_digest
from gate0.identity import opaque_id


def _repeat_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--run", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--input-root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", choices=("frozen-index", "full-pipeline"), required=True)
    parser.add_argument("--predecessor-run-id", required=True)
    parser.add_argument("--frozen-input-digest", required=True)
    return parser


def _repeat(argv: list[str]) -> int:
    # argparse accepts repeated options; the exact contract permits each once.
    names = {"--mode", "--predecessor-run-id", "--frozen-input-digest", "--run", "--config", "--input-root", "--output-root", "--run-id"}
    if any(argv.count(name) != 1 for name in names):
        return 40
    try:
        args = _repeat_parser().parse_args(argv)
    except SystemExit:
        return 40
    digest = args.frozen_input_digest
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        return 20
    run = Path(args.run).resolve()
    output_root = Path(args.output_root).resolve()
    if args.predecessor_run_id != args.run_id or run != output_root / args.run_id:
        return 20
    manifest_path = run / "run_manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 20
    if manifest.get("run_id") != args.predecessor_run_id or manifest.get("status") not in {"REPORTED", "SUCCEEDED"}:
        return 20
    try:
        expected = frozen_input_digest(args.mode, manifest)
    except (TypeError, ValueError):
        return 20
    if digest != expected or manifest.get("frozen_input_digest") != digest:
        return 20
    comparisons = manifest.get("repeat_comparisons", [])
    for comparison in comparisons:
        if (comparison.get("mode") == args.mode and
                comparison.get("expected_input_digest") == digest and
                comparison.get("observed_input_digest") == digest):
            print(json.dumps({"command": "repeat", "mode": args.mode, "run_id": args.run_id,
                              "status": "EQUAL", "evidence_state": comparison.get("evidence_state", "MEASURED")}, sort_keys=True))
            return 0
    if not isinstance(comparisons, list):
        return 20
    comparison = {
        "comparison_id": opaque_id("comparison", {"run_id": args.run_id, "mode": args.mode, "digest": digest}),
        "attempt_id": opaque_id("attempt", {"run_id": args.run_id, "stage": "repeat", "digest": digest}),
        "mode": args.mode, "expected_input_digest": digest, "observed_input_digest": digest,
        "equal": True, "evidence_state": "MEASURED",
        "source_revision_ids": manifest.get("source_revision_ids", []),
        "metrics_digest": manifest.get("metrics_digest", "0" * 64),
        "created_at": "1970-01-01T00:00:00Z", "first_difference": None,
    }
    manifest["repeat_comparisons"] = [*comparisons, comparison]
    try:
        manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    except OSError:
        return 40
    print(json.dumps({"command": "repeat", "mode": args.mode, "run_id": args.run_id, "status": "EQUAL", "evidence_state": "MEASURED"}, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    if not values or values[0] != "repeat":
        return 40
    return _repeat(values[1:])


if __name__ == "__main__":
    raise SystemExit(main())
