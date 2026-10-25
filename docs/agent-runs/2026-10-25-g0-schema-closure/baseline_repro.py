#!/usr/bin/env python3
"""Task-0 baseline reproduction for Gate-0 schema/media closure.

Runs the Wave-2 generated-media ten-stage chain over disposable locally generated
MP4s, then applies the checked-in closed schemas to the published artifact
payloads and reports each failure's literal JSON pointer.

Read-only with respect to repository source: all inputs/outputs live in a
temporary directory.  Evidence written to --evidence-dir (JSON summary) only.
"""
from __future__ import annotations

import argparse
import json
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
from gate0.media_experiment import load_media_corpus  # noqa: E402

STAGES = ("prepare", "inventory", "split", "label", "preflight", "extract", "embed", "rank")
ARTIFACT_FILENAMES = (
    "source_manifest.json", "discovery_authorizations.jsonl", "policy_decisions.jsonl",
    "split_manifest.json", "queries.jsonl", "gold_events.jsonl", "window_judgments.jsonl",
    "window_sample_manifest.jsonl", "run_manifest.json", "ranked_candidates.jsonl",
    "runtime_and_failure_ledger.json", "metrics.json", "gate_decision.md",
)


def run_stage(stage: str, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "gate0.cli", stage,
         "--run", str(RUN_DIR), "--config", "config/gate0/default.json",
         "--input-root", str(INPUT_ROOT), "--output-root", str(OUTPUT_ROOT),
         "--run-id", RUN_ID, *extra],
        cwd=REPO_ROOT, env={**__import__("os").environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True, text=True, check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()
    evidence_dir = Path(args.evidence_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    global TMP, INPUT_ROOT, OUTPUT_ROOT, RUN_DIR, RUN_ID
    TMP = Path(tempfile.mkdtemp(prefix="g0-schema-baseline-"))
    INPUT_ROOT = TMP / "inputs"
    OUTPUT_ROOT = TMP / "outputs"
    OUTPUT_ROOT.mkdir()
    RUN_ID = "run_media_schema_baseline"
    RUN_DIR = OUTPUT_ROOT / RUN_ID
    build_media_corpus.build_media_input(INPUT_ROOT)

    # review input projected from synthetic labels over the media window universe
    config = json.loads((REPO_ROOT / "config/gate0/default.json").read_text(encoding="utf-8"))
    corpus = json.loads((INPUT_ROOT / "media-corpus.json").read_text(encoding="utf-8"))
    labels = generate.load_json(INPUT_ROOT / generate.LABELS_FILE)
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
    review_path = REVIEW_ROOT / f"{RUN_ID}.json"
    generate.write_review_input(review_path, labels, windows, config["blinding"]["token_map"])

    stages: list[dict[str, object]] = []
    ok = True
    for stage in STAGES:
        result = run_stage(stage)
        stages.append({"stage": stage, "returncode": result.returncode, "stdout_tail": result.stdout[-400:], "stderr_tail": result.stderr[-400:]})
        if result.returncode != 0:
            ok = False
            print(f"STAGE_FAILED {stage} rc={result.returncode}\n{result.stdout}\n{result.stderr}")
            break
    if ok:
        result = run_stage("evaluate", "--review-input", str(review_path))
        stages.append({"stage": "evaluate", "returncode": result.returncode, "stdout_tail": result.stdout[-400:], "stderr_tail": result.stderr[-400:]})
        ok = result.returncode == 0
    if ok:
        result = run_stage("report")
        stages.append({"stage": "report", "returncode": result.returncode, "stdout_tail": result.stdout[-800:], "stderr_tail": result.stderr[-400:]})
        report_expected = result.returncode == 20
    else:
        report_expected = False

    verifier = subprocess.run(
        [sys.executable, "scripts/verify-gate0.py", "--schema-payloads", "--candidate-root", str(RUN_DIR)],
        cwd=REPO_ROOT, env={**__import__("os").environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True, text=True, check=False,
    )

    # literal JSON pointer diagnosis using the same closed schemas
    from jsonschema import Draft202012Validator
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("vg0", REPO_ROOT / "scripts" / "verify-gate0.py")
    vg0 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(vg0)  # type: ignore[union-attr]
    registry = json.loads((REPO_ROOT / "schemas/gate0/registry.json").read_text(encoding="utf-8"))
    candidate = vg0.load_candidate_root(RUN_DIR)
    diagnoses: dict[str, object] = {}
    for name in ARTIFACT_FILENAMES:
        if name == "gate_decision.md":
            text = candidate[name]
            diagnoses[name] = {"pass": bool(text) and "\r" not in text, "errors": []}
            continue
        schema = vg0.load_payload_schema(REPO_ROOT, registry["schemas"][name])
        if name.endswith(".jsonl"):
            record_schema = vg0.strip_record_envelope(schema)
            validator = Draft202012Validator(record_schema)
            errors = []
            rows = candidate[name]
            for index, row in enumerate(rows):
                if not isinstance(row, dict) or "payload" not in row:
                    errors.append({"pointer": f"$[{index}]", "message": "missing payload"})
                    continue
                for error in validator.iter_errors({"payload": row["payload"]}):
                    errors.append({"pointer": "/" + "/".join(str(p) for p in error.absolute_path), "message": error.message, "row": index})
            diagnoses[name] = {"pass": not errors, "errors": errors[:12], "error_count": len(errors), "rows": len(rows)}
        else:
            validator = Draft202012Validator(schema)
            errors = [{"pointer": "/" + "/".join(str(p) for p in e.absolute_path), "message": e.message} for e in validator.iter_errors(candidate[name])]
            diagnoses[name] = {"pass": not errors, "errors": errors[:12], "error_count": len(errors)}

    summary = {
        "base_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True).stdout.strip(),
        "python": sys.version,
        "ffprobe": subprocess.run(["ffprobe", "-version"], capture_output=True, text=True).stdout.splitlines()[0],
        "stages": stages,
        "report_returncode": stages[-1]["returncode"] if stages else None,
        "report_returncode_expected_20": report_expected,
        "verifier_returncode": verifier.returncode,
        "verifier_stdout": verifier.stdout,
        "verifier_stderr": verifier.stderr,
        "diagnoses": diagnoses,
        "artifact_count": len([p for p in RUN_DIR.iterdir() if p.is_file()]) if RUN_DIR.is_dir() else 0,
    }
    (evidence_dir / "baseline_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("report_returncode", "verifier_returncode", "verifier_stdout", "artifact_count")}, indent=2))
    print("FAILING:", [n for n, d in diagnoses.items() if not d["pass"]])
    for name, d in diagnoses.items():
        if not d["pass"]:
            print(f"-- {name}: {d['error_count'] if 'error_count' in d else len(d['errors'])} errors")
            for err in d["errors"][:6]:
                print(f"   {err['pointer']}: {err['message'][:160]}")
    review_path.unlink(missing_ok=True)
    if not args.keep:
        shutil.rmtree(TMP, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
