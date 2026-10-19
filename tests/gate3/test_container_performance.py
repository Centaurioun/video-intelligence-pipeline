"""Performance benchmark and unit tests for command formatting optimization in gate3.container."""
from __future__ import annotations

import time
import pytest
from gate3.container import format_command_args


def benchmark_string_concatenation_vs_join():
    """Benchmark loop string concatenation vs str.join."""
    args = [f"arg{i}" for i in range(10000)]
    iterations = 50

    # Baseline: loop with repeated string concatenation O(N^2) allocations
    t0 = time.perf_counter()
    for _ in range(iterations):
        command = ""
        for part in args:
            command += part + " "
        command = command.strip()
    t1 = time.perf_counter()
    baseline_time = t1 - t0

    # Optimized: str.join O(N) allocation
    t2 = time.perf_counter()
    for _ in range(iterations):
        command = format_command_args(args)
    t3 = time.perf_counter()
    optimized_time = t3 - t2

    speedup = baseline_time / optimized_time if optimized_time > 0 else float("inf")
    return baseline_time, optimized_time, speedup


def test_format_command_args_correctness():
    """Verify correctness of format_command_args for various argument lists."""
    assert format_command_args([]) == ""
    assert format_command_args(["ffmpeg"]) == "ffmpeg"
    assert format_command_args(["ffmpeg", "-i", "input.mp4", "-c", "copy"]) == "ffmpeg -i input.mp4 -c copy"


def test_format_command_args_performance():
    """Verify that format_command_args provides measurable speedup over string loop concatenation."""
    baseline_time, optimized_time, speedup = benchmark_string_concatenation_vs_join()
    assert speedup > 2.0, f"Expected speedup > 2.0x, got {speedup:.2f}x (baseline={baseline_time:.4f}s, optimized={optimized_time:.4f}s)"
