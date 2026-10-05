#!/usr/bin/env python3
"""External one-shot supervisor; standard library only, no model imports."""

from __future__ import annotations

import datetime
import json
import os
import pathlib
import subprocess
import sys


RUN = pathlib.Path(__file__).resolve().parent
CONFIG = json.loads((RUN / "frozen-config.json").read_text(encoding="utf-8"))
COMMAND = [CONFIG["runtime"]["executable"], str(RUN / "harness.py")]
ENV = os.environ.copy()
ENV.update(CONFIG["execution"]["offline_environment"])


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


started = utc_now()
with (RUN / "model-process.stdout.log").open("wb") as stdout, (RUN / "model-process.stderr.log").open("wb") as stderr:
    child = subprocess.Popen(COMMAND, cwd=RUN.parents[2], env=ENV, stdout=stdout, stderr=stderr)
    pid = child.pid
    exit_code = child.wait()
ended = utc_now()

execution_path = RUN / "execution-record.json"
execution = json.loads(execution_path.read_text(encoding="utf-8")) if execution_path.exists() else {}
process_count = {
    "schema": "h3-b05-224-gen3-process-count.v1",
    "MODEL_PROCESS_INVOCATIONS": 1,
    "supervisor_observed_launches": 1,
    "pid": pid,
    "start_timestamp_utc": started,
    "end_timestamp_utc": ended,
    "command": COMMAND,
    "harness_sha256": __import__("hashlib").sha256((RUN / "harness.py").read_bytes()).hexdigest(),
    "model_load_events": execution.get("model_load_events", []),
    "repeat_evaluations": execution.get("repeat_evaluations", []),
    "process_exit": exit_code,
    "process_status": execution.get("status", "EXECUTION_RECORD_MISSING_OR_INCOMPLETE"),
    "evidence_source": "external one-shot standard-library supervisor; one Popen and one wait; count written after child exit",
}
(RUN / "process-count.json").write_text(json.dumps(process_count, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"MODEL_PROCESS_INVOCATIONS": 1, "pid": pid, "process_exit": exit_code}, sort_keys=True))
raise SystemExit(exit_code)
