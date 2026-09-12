#!/usr/bin/env python3
import json
import os
import subprocess
import sys
from pathlib import Path


FIXTURE = Path(__file__).with_name("synthetic_characterization.py")


def run(mode: str, env: dict[str, str] | None = None) -> dict:
    completed = subprocess.run([sys.executable, str(FIXTURE), "--mode", mode], capture_output=True, text=True, env=env)
    assert completed.returncode == 0, completed.stderr
    lines = completed.stdout.splitlines()
    assert len(lines) == 1
    return json.loads(lines[0])


def test_two_controller_contract_and_interval_overlap():
    result = run("two")
    assert result["schema_version"] == "issue16-b-concurrency-v1"
    assert result["useful_child_count"] == 6
    assert result["completed_tasks"] == ["A-B-01", "A-B-02", "A-B-03", "B-B-01", "B-B-02", "B-B-03"]
    assert len({record["task_id"] for record in result["task_records"]}) == 6
    assert all(record["status"] == "completed" for record in result["task_records"])
    assert all(record["start_ns"] < record["end_ns"] for record in result["task_records"])
    assert result["overlap_observed"] is True
    assert result["overlap_pairs"]
    assert result["start_span_seconds"] >= 0
    assert result["end_span_seconds"] >= 0


def test_recovery_and_repeatable_accounting():
    first = run("two")
    second = run("two")
    assert first["recovery"]["event"] == "synthetic_checkpoint_restore"
    assert first["recovery"]["checkpoint_task_id"] == "A-B-02"
    assert first["recovery"]["recovered"] is True
    assert first["recovery"]["recovery_seconds"] >= 0
    assert first["completed_tasks"] == second["completed_tasks"]
    assert [r["task_id"] for r in first["task_records"]] == [r["task_id"] for r in second["task_records"]]


def test_failure_modes_fail_closed():
    for mode in ("worker", "barrier", "duplicate"):
        env = os.environ.copy()
        env["ISSUE16_FIXTURE_FAIL_MODE"] = mode
        completed = subprocess.run([sys.executable, str(FIXTURE), "--mode", "two"], capture_output=True, text=True, env=env)
        assert completed.returncode != 0
        error = json.loads(completed.stderr.splitlines()[-1])
        assert error["status"] == "failed"
