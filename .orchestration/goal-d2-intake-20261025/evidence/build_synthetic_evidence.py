#!/usr/bin/env python3
"""Generate the PKT-D2-1 synthetic evidence reports (no real Owner input).

Run from the worktree root:

    PYTHONPATH=src:experiments:scripts \
      /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
      .orchestration/goal-d2-intake-20261025/evidence/build_synthetic_evidence.py

It writes three deterministic reports into this directory:

* ``synthetic-complete-report.json`` / ``.md`` -- every text-closable row has a
  passing deterministic check, but the fixture is synthetic, so 0 VERIFIED.
* ``synthetic-declared-report.json`` -- the same declarations marked
  OWNER_SIGNED: 7 VERIFIED rows, authenticity still DECLARED_NOT_AUTHENTICATED.
* ``empty-baseline-report.json`` -- the checklist Part B baseline 0/7/21/2.

These files are EVIDENCE OF TOOL BEHAVIOUR ONLY.  They are not Owner inputs, not
Owner approval, and not a D-3 authorization.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
VENV_PYTHON = "/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python"
CLI = REPO / "scripts" / "verify_gate0_d2_inputs.py"
TEST_MODULE = REPO / "tests" / "gate0" / "unit" / "test_verify_gate0_d2_inputs.py"


def _load_test_builders():
    spec = importlib.util.spec_from_file_location("_d2_evidence_builders", TEST_MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_cli(package_dir: Path, output_format: str) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = "src:experiments:scripts"
    completed = subprocess.run(
        [VENV_PYTHON, str(CLI), "--package", str(package_dir), "--format", output_format],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert completed.returncode in (0, 1, 2), completed.stderr
    assert "Traceback" not in completed.stderr, completed.stderr
    return completed.returncode, completed.stdout


def _table(report: dict) -> str:
    lines = [
        "| ID | Domain | Declared | State | Check | Ruling | Title |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in report["results"]:
        lines.append(
            f"| {row['field_id']} | {row['domain']} | {row['declared_status']} | "
            f"{row['state']} | {row['validator_check']} | "
            f"{row['unresolved_ruling'] or '-'} | {row['title']} |"
        )
    return "\n".join(lines)


def main() -> int:
    builders = _load_test_builders()
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        complete = builders._write_package(root / "complete", records=builders._complete_records())
        declared = builders._write_package(root / "declared", records=builders._complete_records(),
                                           fixture=False)
        empty = builders._write_package(root / "empty")

        cases = [
            ("synthetic-complete", complete, "json", "md"),
            ("synthetic-declared", declared, "json", None),
            ("empty-baseline", empty, "json", None),
        ]
        summary = []
        for name, package_dir, fmt, also in cases:
            code, output = _run_cli(package_dir, fmt)
            (HERE / f"{name}-report.json").write_text(output, encoding="utf-8")
            report = json.loads(output)
            summary.append((name, code, report["counts"], report["attestation_state"],
                            report["authenticity"], report["complete"]))
            if also == "md":
                _, markdown = _run_cli(package_dir, "markdown")
                (HERE / f"{name}-report.md").write_text(markdown, encoding="utf-8")
                table = _table(report)
                (HERE / "synthetic-complete-thirty-field-table.md").write_text(
                    table + "\n", encoding="utf-8")

    for name, code, counts, attestation_state, authenticity, complete in summary:
        print(f"{name}: exit={code} counts={counts} attestation_state={attestation_state} "
              f"authenticity={authenticity} complete={complete}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
