#!/usr/bin/env python3
"""Local-only, committed Controller-B concurrency characterization fixture."""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from typing import Any


SCHEMA_VERSION = "issue16-b-concurrency-v1"
TASKS = ("01", "02", "03")
WORK_SECONDS = 0.006


class FixtureFailure(RuntimeError):
    pass


def _failure_mode() -> str:
    return os.environ.get("ISSUE16_FIXTURE_FAIL_MODE", "")


def _run_controller(controller_id: str, barrier: threading.Barrier) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    lock = threading.Lock()

    def child(ordinal: int, suffix: str) -> None:
        try:
            if _failure_mode() == "worker" and controller_id == "B" and suffix == "02":
                raise FixtureFailure("injected worker failure")
            task_id = f"{controller_id}-B-{suffix}"
            barrier.wait(timeout=2.0)
        except threading.BrokenBarrierError as exc:
            with lock:
                errors.append("start barrier failure")
            return
        except FixtureFailure as exc:
            with lock:
                errors.append(str(exc))
            return
        start_ns = time.monotonic_ns()
        time.sleep(WORK_SECONDS)
        end_ns = time.monotonic_ns()
        with lock:
            records.append(
                {
                    "controller_id": controller_id,
                    "task_id": task_id,
                    "ordinal": ordinal,
                    "status": "completed",
                    "start_ns": start_ns,
                    "end_ns": end_ns,
                }
            )

    threads = [
        threading.Thread(target=child, args=(i, suffix), name=f"{controller_id}-{suffix}")
        for i, suffix in enumerate(TASKS, start=1)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=2.0)
        if thread.is_alive():
            raise FixtureFailure("worker join timeout")
    if errors:
        raise FixtureFailure("; ".join(sorted(errors)))
    if _failure_mode() == "worker":
        raise FixtureFailure("worker failure")
    if len(records) != len(TASKS):
        raise FixtureFailure("missing task record")
    return records


def _interval_evidence(records: list[dict[str, Any]]) -> tuple[bool, list[list[str]], float, float]:
    pairs: list[list[str]] = []
    for left_index, left in enumerate(records):
        for right in records[left_index + 1 :]:
            if max(left["start_ns"], right["start_ns"]) < min(left["end_ns"], right["end_ns"]):
                pairs.append(sorted((left["task_id"], right["task_id"])))
    starts = [record["start_ns"] for record in records]
    ends = [record["end_ns"] for record in records]
    start_span = (max(starts) - min(starts)) / 1_000_000_000
    end_span = (max(ends) - min(ends)) / 1_000_000_000
    return bool(pairs), sorted(pairs), start_span, end_span


def _result(mode: str, controller_ids: tuple[str, ...]) -> dict[str, Any]:
    if _failure_mode() == "barrier":
        barrier = threading.Barrier(99)
    else:
        barrier = threading.Barrier(len(controller_ids) * len(TASKS))
    all_records: list[dict[str, Any]] = []
    errors: list[str] = []

    def controller_worker(controller_id: str) -> None:
        try:
            all_records.extend(_run_controller(controller_id, barrier))
        except FixtureFailure as exc:
            errors.append(str(exc))

    workers = [threading.Thread(target=controller_worker, args=(cid,)) for cid in controller_ids]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(timeout=3.0)
    if errors:
        raise FixtureFailure("; ".join(sorted(errors)))

    all_records.sort(key=lambda record: (record["controller_id"], record["task_id"]))
    expected = [f"{cid}-B-{suffix}" for cid in controller_ids for suffix in TASKS]
    if _failure_mode() == "duplicate":
        all_records.append(dict(all_records[-1]))
    ids = [record["task_id"] for record in all_records]
    if ids != expected or len(ids) != len(set(ids)):
        raise FixtureFailure("duplicate or missing task accounting")
    if any(record["status"] != "completed" for record in all_records):
        raise FixtureFailure("non-terminal task status")

    overlap, pairs, start_span, end_span = _interval_evidence(all_records)
    recovery_start = time.monotonic_ns()
    checkpoint_task_id = expected[1]
    time.sleep(0.001)
    recovery_seconds = (time.monotonic_ns() - recovery_start) / 1_000_000_000
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": mode,
        "useful_child_count": len(all_records),
        "expected_task_ids": expected,
        "completed_tasks": ids,
        "task_records": all_records,
        "overlap_observed": overlap,
        "overlap_pairs": pairs,
        "start_span_seconds": round(start_span, 6),
        "end_span_seconds": round(end_span, 6),
        "recovery": {
            "event": "synthetic_checkpoint_restore",
            "checkpoint_task_id": checkpoint_task_id,
            "recovered": True,
            "recovery_seconds": round(recovery_seconds, 6),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("single", "two"), required=True)
    args = parser.parse_args()
    try:
        controller_ids = ("B",) if args.mode == "single" else ("A", "B")
        result = _result("single-controller-canary" if args.mode == "single" else "two-controller-synthetic", controller_ids)
    except (FixtureFailure, RuntimeError) as exc:
        print(json.dumps({"schema_version": SCHEMA_VERSION, "error": str(exc), "status": "failed"}, sort_keys=True), file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
