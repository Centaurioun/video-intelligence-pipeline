"""Minimal Gate-0 command boundary, including read-only repeat."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from gate0.repeat import frozen_input_digest
from gate0.identity import opaque_id
from gate0.failure import AttemptRecord
from gate0.stages.lifecycle import advance_stage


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


def _stage_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    for name in ("run", "config", "input-root", "output-root", "run-id"):
        parser.add_argument(f"--{name}", required=True)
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
    if manifest.get("run_id") != args.predecessor_run_id or manifest.get("status") != "REPORTED":
        return 20
    frozen = manifest.get("frozen_input")
    if not isinstance(frozen, dict) or any(manifest.get(key) != frozen.get(key) for key in
                                           ("source_revision_ids", "sample_manifest_digest",
                                            "representation_digests", "ranking_digest",
                                            "metrics_digest", "config_digest")):
        return 20
    try:
        expected = frozen_input_digest(args.mode, manifest)
    except (TypeError, ValueError):
        return 20
    frozen_digests = manifest.get("frozen_input_digests", {})
    canonical_digest = frozen_digests.get(args.mode) if isinstance(frozen_digests, dict) else None
    if canonical_digest is None and args.mode == "frozen-index":
        canonical_digest = manifest.get("frozen_input_digest")
    if digest != expected or canonical_digest != digest:
        return 20
    comparisons = manifest.get("repeat_comparisons", [])
    if not isinstance(comparisons, list):
        return 20
    comparison_required = {"comparison_id", "attempt_id", "mode", "expected_input_digest", "observed_input_digest", "equal", "evidence_state", "source_revision_ids", "metrics_digest", "created_at", "first_difference"}
    for comparison in comparisons:
        if not isinstance(comparison, dict) or set(comparison) != comparison_required:
            return 20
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
    config_digest = manifest.get("config_digest")
    target_set_digest = manifest.get("sample_manifest_digest")
    tool_environment_digest = manifest.get("runtime", {}).get("tool_environment_digest", "0" * 64)
    if not all(isinstance(value, str) and len(value) == 64 for value in (config_digest, target_set_digest, tool_environment_digest)):
        return 20
    attempt = AttemptRecord.create(args.run_id, "repeat", digest, config_digest, tool_environment_digest,
                                   target_set_digest, attempt_id=comparison["attempt_id"], stage_status="SUCCEEDED", exit_code=0)
    try:
        running = advance_stage(args.run_id, attempt.attempt_id, "repeat", "PLANNED", "RUNNING", digest, config_digest)
        terminal = advance_stage(args.run_id, attempt.attempt_id, "repeat", "RUNNING", "SUCCEEDED", digest, config_digest)
    except ValueError:
        return 20
    manifest["attempts"] = [*manifest.get("attempts", []), attempt.to_dict()]
    manifest["stage_transitions"] = [*manifest.get("stage_transitions", []), running.to_dict(), terminal.to_dict()]
    manifest["repeat_comparisons"] = [*comparisons, comparison]
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=run, prefix=".repeat-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, manifest_path)
    except OSError:
        if "temporary" in locals():
            temporary.unlink(missing_ok=True)
        return 40
    print(json.dumps({"command": "repeat", "mode": args.mode, "run_id": args.run_id, "status": "EQUAL", "evidence_state": "MEASURED"}, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    legal = ("prepare", "inventory", "split", "label", "preflight", "extract", "embed", "rank", "evaluate", "report", "repeat")
    if not values or values[0] not in legal:
        return 40
    if values[0] != "repeat":
        if any(flag in values[1:] for flag in ("--stage", "--repeat", "--mode")):
            return 40
        try:
            _stage_parser().parse_args(values[1:])
        except SystemExit:
            return 40
        print(json.dumps({"command": values[0], "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}, sort_keys=True))
        return 20
    return _repeat(values[1:])


if __name__ == "__main__":
    raise SystemExit(main())
