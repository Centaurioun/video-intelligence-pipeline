"""Run the bounded F22 generated harness while sampling process RSS and temp disk."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import signal
import stat
import subprocess
import sys
import tempfile
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
HARNESS = REPO_ROOT / "scripts" / "vip_prep" / "f22_bounded_generated_prep.py"
MAX_ITERATIONS = 5
DEFAULT_TIMEOUT_SECONDS = 60
MAX_TIMEOUT_SECONDS = 300
MAX_INTERVAL_MS = 1000


def _tree_bytes(root: Path) -> int:
    total = 0
    for path in root.rglob("*"):
        try:
            metadata = path.lstat()
            if stat.S_ISLNK(metadata.st_mode):
                raise ValueError("SYMLINK_IN_TEMP_TREE")
            if stat.S_ISREG(metadata.st_mode):
                # This is logical file length, not allocated filesystem blocks.
                total += metadata.st_size
        except FileNotFoundError:
            # The harness may remove its temporary directory between traversal
            # and stat. A subsequent sample observes the surviving files.
            continue
    return total


def _rss_bytes(pid: int) -> int | None:
    """Return sampled process RSS using ps (RSS is reported in KiB)."""
    try:
        result = subprocess.run(
            ["ps", "-o", "rss=", "-p", str(pid)],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    try:
        return int(result.stdout.strip()) * 1024
    except ValueError:
        return None


def _terminate_process_tree(proc: subprocess.Popen[str], *, grace_seconds: float = 2.0) -> None:
    if os.name == "posix":
        # start_new_session=True makes the child PID the group ID. Signal the
        # group even if its leader exited: descendants can still be members.
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            pass
        # Always signal the group again: the leader may have exited while a
        # descendant still holds the group and inherited pipes.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()
        return

    # Non-POSIX fallback guarantees only direct-child cleanup. Descendant
    # process-tree termination is explicitly unsupported on those platforms.
    if proc.poll() is None:
        try:
            proc.terminate()
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            proc.wait()
    else:
        proc.wait()


def _public_command(iterations: int, interval_ms: int, timeout_seconds: int) -> list[str]:
    return [
        "<python>", "scripts/vip_benchmarks/op05_f22_resource_monitor.py",
        "--iterations", str(iterations), "--interval-ms", str(interval_ms),
        "--timeout-seconds", str(timeout_seconds), "--json-out", "<output.json>",
    ]


def _sleep_for_sample(*, deadline: float, interval_seconds: float, now: float | None = None) -> None:
    remaining = deadline - (time.perf_counter() if now is None else now)
    if remaining > 0:
        time.sleep(min(interval_seconds, remaining))


def run_monitor(
    *, iterations: int = 5, interval_ms: int = 10, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    if not 1 <= iterations <= MAX_ITERATIONS:
        raise ValueError(f"iterations must be between 1 and {MAX_ITERATIONS}")
    if not 1 <= interval_ms <= MAX_INTERVAL_MS:
        raise ValueError(f"interval_ms must be between 1 and {MAX_INTERVAL_MS}")
    if not 1 <= timeout_seconds <= MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout_seconds must be between 1 and {MAX_TIMEOUT_SECONDS}")
    with tempfile.TemporaryDirectory(prefix="vip-op05-f22-monitor-") as tmp_name:
        tmp = Path(tmp_name)
        child_json = tmp / "harness-result.json"
        env = os.environ.copy()
        env["TMPDIR"] = str(tmp)
        env["TMP"] = str(tmp)
        env["TEMP"] = str(tmp)
        env["PYTHONPATH"] = os.pathsep.join(
            part for part in ("src", "experiments", "scripts", env.get("PYTHONPATH", "")) if part
        )
        env["VIP_REQUIRE_FFMPEG"] = "1"
        command = [sys.executable, str(HARNESS), "--iterations", str(iterations), "--json-out", str(child_json)]
        start = time.perf_counter()
        proc = subprocess.Popen(
            command, cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, start_new_session=(os.name == "posix"),
        )
        peak_rss_bytes: int | None = None
        peak_temp_bytes = 0
        samples = 0
        try:
            deadline = start + timeout_seconds
            while proc.poll() is None:
                if time.perf_counter() >= deadline:
                    raise TimeoutError("F22_GENERATED_HARNESS_TIMEOUT")
                rss = _rss_bytes(proc.pid)
                if rss is not None:
                    peak_rss_bytes = max(peak_rss_bytes or 0, rss)
                peak_temp_bytes = max(peak_temp_bytes, _tree_bytes(tmp))
                samples += 1
                _sleep_for_sample(deadline=deadline, interval_seconds=interval_ms / 1000.0)
            proc.communicate()
        except BaseException:
            _terminate_process_tree(proc)
            proc.communicate()
            raise
        duration_ms = round((time.perf_counter() - start) * 1000.0, 4)
        peak_temp_bytes = max(peak_temp_bytes, _tree_bytes(tmp))
        if proc.returncode != 0:
            raise RuntimeError(f"F22_GENERATED_HARNESS_FAILED:{proc.returncode}")
        if not child_json.is_file():
            raise RuntimeError("F22_GENERATED_HARNESS_RESULT_MISSING")
        harness_result = json.loads(child_json.read_text(encoding="utf-8"))
        return {
            "schema_id": "vip.op05.f22_resource_monitor.v1",
            "status": "GENERATED_WORKLOAD_RESOURCE_SAMPLE",
            "command": _public_command(iterations, interval_ms, timeout_seconds),
            "runtime": {"platform": platform.platform(), "python_version": platform.python_version()},
            "monitor": {
                "sampling_interval_ms": interval_ms,
                "samples_observed": samples,
                "sampled_child_peak_rss_bytes": peak_rss_bytes,
                "peak_temporary_tree_bytes": peak_temp_bytes,
                "wall_duration_ms": duration_ms,
                "rss_method": "ps -o rss= -p PID; sampled child process only; may miss short peaks; excludes child-process RSS",
                "disk_method": "sum of regular-file logical lengths in isolated TMPDIR tree; sampled high-water, not allocated blocks",
            },
            "harness_result": harness_result,
            "limitations": [
                "Generated clips and explicit deterministic fake embedder only.",
                "RSS is sampled for the harness process and is not a guaranteed OS peak or descendant-process total.",
                "Temporary-tree bytes are a sampled high-water mark and may miss brief disk peaks.",
                "No real media/model/MPS/provider/archive/production workload; no scale extrapolation.",
            ],
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--interval-ms", type=int, default=10)
    parser.add_argument("--timeout-seconds", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--json-out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = run_monitor(
        iterations=args.iterations, interval_ms=args.interval_ms, timeout_seconds=args.timeout_seconds,
    )
    encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
