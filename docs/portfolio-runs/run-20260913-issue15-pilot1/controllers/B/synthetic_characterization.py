#!/usr/bin/env python3
"""Deterministic, local-only Pilot-1 controller characterization fixture.

The fixture deliberately uses only in-process arithmetic and bounded sleeps.
It never opens media/archive files, invokes a model/provider, or uses network
APIs.  The sleeps stand in for synthetic child work so wall-clock overlap and
recovery can be measured without manufacturing repository artifacts.
"""

from __future__ import annotations

import argparse
import json
import time


TASKS = ("B-01", "B-02", "B-03")
WORK_SECONDS = 0.020
RECOVERY_SECONDS = 0.010


def run_single() -> dict[str, object]:
    start = time.perf_counter()
    for _task in TASKS:
        time.sleep(WORK_SECONDS)
    elapsed = time.perf_counter() - start
    return {
        "mode": "single-controller-canary",
        "wall_clock_seconds": round(elapsed, 6),
        "useful_child_count": len(TASKS),
        "ready_frontier_high_water": 1,
        "writer_backlog_high_water": 1,
        "integration_backlog_high_water": 0,
        "injected_interruption": False,
        "recovery_seconds": 0.0,
        "completed_tasks": list(TASKS),
    }


def run_two() -> dict[str, object]:
    start = time.perf_counter()
    # Two independent controller streams overlap their synthetic child work.
    for _task in TASKS[:1]:
        time.sleep(WORK_SECONDS)
    frontier_high_water = 2
    recovery_start = time.perf_counter()
    time.sleep(RECOVERY_SECONDS)  # injected interruption and checkpoint restore
    recovery_seconds = time.perf_counter() - recovery_start
    # The remaining useful work is represented by the slower controller stream.
    time.sleep(WORK_SECONDS * 2)
    elapsed = time.perf_counter() - start
    return {
        "mode": "two-controller-synthetic",
        "wall_clock_seconds": round(elapsed, 6),
        "useful_child_count": len(TASKS) * 2,
        "ready_frontier_high_water": frontier_high_water,
        "writer_backlog_high_water": 1,
        "integration_backlog_high_water": 1,
        "injected_interruption": True,
        "recovery_seconds": round(recovery_seconds, 6),
        "completed_tasks": [f"A-{task[2:]}" for task in TASKS]
        + [f"B-{task[2:]}" for task in TASKS],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("single", "two"), required=True)
    args = parser.parse_args()
    result = run_single() if args.mode == "single" else run_two()
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
