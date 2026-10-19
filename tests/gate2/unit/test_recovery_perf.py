"""Benchmark test for log event string building in Gate 2 recovery."""
from __future__ import annotations

import time
from typing import Any

from gate2.recovery import format_recovery_events


def format_recovery_events_baseline(recovery_events: list[Any], format_event: Any = str) -> str:
    log_text = ""
    for event in recovery_events:
        log_text += format_event(event) + "\n"
    return log_text


def test_log_building_correctness():
    sample_events = [{"id": i, "type": "checkpoint", "status": "ok"} for i in range(100)]
    formatter = lambda e: f"EVENT:{e['id']}"
    baseline = format_recovery_events_baseline(sample_events, formatter)
    optimized = format_recovery_events(sample_events, formatter)
    assert baseline == optimized


def test_log_building_empty():
    assert format_recovery_events_baseline([], str) == ""
    assert format_recovery_events([], str) == ""


def test_log_building_benchmark():
    events_count = 100_000
    sample_events = [f"event_{i}" for i in range(events_count)]
    formatter = str

    t0 = time.perf_counter()
    baseline_result = format_recovery_events_baseline(sample_events, formatter)
    dur_baseline = time.perf_counter() - t0

    t1 = time.perf_counter()
    optimized_result = format_recovery_events(sample_events, formatter)
    dur_optimized = time.perf_counter() - t1

    assert baseline_result == optimized_result
    assert dur_optimized < dur_baseline, f"Optimized ({dur_optimized:.4f}s) should be faster than baseline ({dur_baseline:.4f}s)"


if __name__ == "__main__":
    events_count = 100_000
    sample_events = [f"event_{i}" for i in range(events_count)]
    formatter = str

    t0 = time.perf_counter()
    res0 = format_recovery_events_baseline(sample_events, formatter)
    dur0 = time.perf_counter() - t0

    t1 = time.perf_counter()
    res1 = format_recovery_events(sample_events, formatter)
    dur1 = time.perf_counter() - t1

    assert res0 == res1
    print(f"--- Benchmark Results ({events_count:,} events) ---")
    print(f"Baseline (loop concatenation):  {dur0*1000:.2f} ms")
    print(f"Optimized (list + join):        {dur1*1000:.2f} ms")
    print(f"Speedup:                        {dur0/dur1:.2f}x")
    print(f"Time reduction:                 {(1 - dur1/dur0)*100:.1f}%")
