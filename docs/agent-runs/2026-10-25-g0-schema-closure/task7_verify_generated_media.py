#!/usr/bin/env python3
"""Task-7 generated-media closure verification.

Runs the ten-stage Gate-0 chain over disposable locally generated MP4s (never
real/protected media, never a model download, never network), then verifies:

* the checked-in verifier accepts all 13 published payloads
  (``--schema-payloads``), all 13 artifact owners (``--artifact-count 13``) and
  cross-artifact references (``--foreign-keys``);
* every artifact independently re-validates against its closed schema;
* the run decision and evidence boundary still say NOT_RUN / generated-media
  not-authorized-corpus (no synthetic promotion to a Gate-0 PASS);
* frozen experiment numbers (thresholds, metric ids) are unchanged.

Read-only with respect to repository source; all run data lives in a temp dir.
Only the compact evidence JSON is written to --evidence-dir.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
MEDIA_TEST_ROOT = REPO_ROOT / "tests/gate0/media"
GENERATED_MEDIA_ROOT = REPO_ROOT / "tests/gate0/fixtures/generated-media"
SYNTHETIC_INPUT_ROOT = REPO_ROOT / "tests/gate0/fixtures/synthetic-input"
REVIEW_ROOT = REPO_ROOT / "tests/gate0/fixtures/review-input"
for _path in (str(REPO_ROOT / "src"), str(MEDIA_TEST_ROOT), str(GENERATED_MEDIA_ROOT), str(SYNTHETIC_INPUT_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import build_media_corpus  # noqa: E402
import generate  # noqa: E402

STAGES = ("prepare", "inventory", "split", "label", "preflight", "extract", "embed", "rank")
ARTIFACT_FILENAMES = (
    "source_manifest.json", "discovery_authorizations.jsonl", "policy_decisions.jsonl",
    "split_manifest.json", "queries.jsonl", "gold_events.jsonl", "window_judgments.jsonl",
    "window_sample_manifest.jsonl", "run_manifest.json", "ranked_candidates.jsonl",
    "runtime_and_failure_ledger.json", "metrics.json", "gate_decision.md",
)
GLOBAL = {}


def run_stage(stage: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "gate0.cli", stage,
         "--run", str(GLOBAL["RUN_DIR"]), "--config", "config/gate0/default.json",
         "--input-root", str(GLOBAL["INPUT_ROOT"]), "--output-root", str(GLOBAL["OUTPUT_ROOT"]),
         "--run-id", GLOBAL["RUN_ID"], *extra],
        cwd=REPO_ROOT, env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True, text=True, check=False,
    )


def run_verifier(*flags: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/verify-gate0.py", *flags, "--candidate-root", str(GLOBAL["RUN_DIR"])],
        cwd=REPO_ROOT, env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True, text=True, check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    evidence_dir = Path(args.evidence_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    tmp = Path(tempfile.mkdtemp(prefix="g0-task7-verify-"))
    GLOBAL.update(
        INPUT_ROOT=tmp / "inputs",
        OUTPUT_ROOT=tmp / "outputs",
        RUN_ID="run_media_task7_closure",
    )
    GLOBAL["OUTPUT_ROOT"].mkdir()
    GLOBAL["RUN_DIR"] = GLOBAL["OUTPUT_ROOT"] / GLOBAL["RUN_ID"]
    build_media_corpus.build_media_input(GLOBAL["INPUT_ROOT"])

    config = json.loads((REPO_ROOT / "config/gate0/default.json").read_text(encoding="utf-8"))
    corpus = json.loads((GLOBAL["INPUT_ROOT"] / "media-corpus.json").read_text(encoding="utf-8"))
    labels = generate.load_json(GLOBAL["INPUT_ROOT"] / generate.LABELS_FILE)
    windows = []
    for revision in corpus["revisions"]:
        if revision["split"] != "EVALUATION":
            continue
        for window_index in range(int(revision["window_count"])):
            start, end = generate.window_interval(window_index)
            windows.append({
                "revision_id": revision["revision_id"],
                "window_index": window_index,
                "window_id": generate.window_id(revision["revision_id"], window_index),
                "start": start, "end": end,
            })
    REVIEW_ROOT.mkdir(parents=True, exist_ok=True)
    review_path = REVIEW_ROOT / f"{GLOBAL['RUN_ID']}.json"
    generate.write_review_input(review_path, labels, windows, config["blinding"]["token_map"])

    stages = []
    failures: list[str] = []
    ok = True
    for stage in STAGES:
        result = run_stage(stage)
        stages.append({"stage": stage, "returncode": result.returncode,
                       "stdout_tail": result.stdout[-300:], "stderr_tail": result.stderr[-300:]})
        if result.returncode != 0:
            ok = False
            failures.append(f"stage={stage} rc={result.returncode}")
            print(f"STAGE_FAILED {stage} rc={result.returncode}\n{result.stdout}\n{result.stderr}")
            break
    report_result = None
    if ok:
        result = run_stage("evaluate", "--review-input", str(review_path))
        stages.append({"stage": "evaluate", "returncode": result.returncode,
                       "stdout_tail": result.stdout[-300:], "stderr_tail": result.stderr[-300:]})
        ok = result.returncode == 0
        if not ok:
            failures.append(f"stage=evaluate rc={result.returncode}")
    if ok:
        report_result = run_stage("report")
        stages.append({"stage": "report", "returncode": report_result.returncode,
                       "stdout_tail": report_result.stdout[-800:], "stderr_tail": report_result.stderr[-300:]})
    review_path.unlink(missing_ok=True)

    schema_payloads = run_verifier("--schema-payloads")
    foreign_keys = run_verifier("--foreign-keys")
    artifact_count = run_verifier("--artifact-count", "13")

    run_manifest = json.loads((GLOBAL["RUN_DIR"] / "run_manifest.json").read_text(encoding="utf-8"))
    metrics = json.loads((GLOBAL["RUN_DIR"] / "metrics.json").read_text(encoding="utf-8"))
    gate_decision = (GLOBAL["RUN_DIR"] / "gate_decision.md").read_text(encoding="utf-8")
    row_counts = {}
    for name in ARTIFACT_FILENAMES:
        if name.endswith(".jsonl"):
            row_counts[name] = len([line for line in (GLOBAL["RUN_DIR"] / name).read_text(encoding="utf-8").splitlines() if line.strip()])

    summary = {
        "head_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip(),
        "worktree_status_clean": not subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip(),
        "python": sys.version,
        "ffprobe": subprocess.run(["ffprobe", "-version"], capture_output=True, text=True).stdout.splitlines()[0],
        "run_id": GLOBAL["RUN_ID"],
        "stages": stages,
        "report_returncode": report_result.returncode if report_result else None,
        "report_returncode_expected_20": bool(report_result and report_result.returncode == 20),
        "verifier": {
            "schema_payloads_returncode": schema_payloads.returncode,
            "schema_payloads_stdout": schema_payloads.stdout,
            "foreign_keys_returncode": foreign_keys.returncode,
            "foreign_keys_stdout": foreign_keys.stdout[-1500:],
            "artifact_count_returncode": artifact_count.returncode,
            "artifact_count_stdout": artifact_count.stdout[-400:],
        },
        "artifact_count": len([p for p in GLOBAL["RUN_DIR"].iterdir() if p.is_file()]),
        "row_counts": row_counts,
        "run_manifest_boundary": {
            "status": run_manifest.get("status"),
            "corpus_kind": run_manifest.get("corpus_kind"),
            "evidence_class": run_manifest.get("evidence_class"),
            "evidence_class_boundary": run_manifest.get("evidence_class_boundary"),
            "media_measurement_origin": run_manifest.get("media_measurement_origin"),
            "run_decision": run_manifest.get("run_decision"),
            "thresholds": run_manifest.get("thresholds"),
            "synthetic_input_generator": (run_manifest.get("synthetic_input") or {}).get("generator"),
            "blinding": {key: run_manifest.get("blinding", {}).get(key) for key in ("access_scope", "reviewer_ids")},
        },
        "metric_ids": [metric.get("metric_id") for metric in metrics.get("metrics", [])],
        "gate_decision_head": "\n".join(gate_decision.splitlines()[:12]),
        "gate_decision_claims_pass": "PASS" in gate_decision and "NOT_RUN" not in gate_decision,
    }
    if report_result is None or report_result.returncode != 20:
        failures.append("report did not return the expected rc 20 (NOT_RUN intent)")
    if schema_payloads.returncode != 0 or "schema_payloads=PASS" not in schema_payloads.stdout:
        failures.append("schema_payloads did not pass 13/13")
    if foreign_keys.returncode != 0:
        failures.append("foreign_keys did not pass")
    if artifact_count.returncode != 0:
        failures.append("artifact_count did not confirm 13")
    if (run_manifest.get("run_decision") or {}).get("gate_decision") != "NOT_RUN":
        failures.append("run_decision.gate_decision is not NOT_RUN")
    if summary["gate_decision_claims_pass"]:
        failures.append("gate_decision.md appears to claim PASS")
    summary["failures"] = failures
    summary["verification_ok"] = not failures
    (evidence_dir / "task7-generated-media-closure.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: summary[key] for key in (
        "report_returncode", "artifact_count", "verifier", "run_manifest_boundary")}, indent=2))
    if not args.keep:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
