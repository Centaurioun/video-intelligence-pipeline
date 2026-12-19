#!/usr/bin/env python3
"""Generated macOS RSS sampler and stop-injection probe; never imports VIP/model code."""
from __future__ import annotations
import json, os, signal, subprocess, sys, tempfile, time
from pathlib import Path

PY = sys.executable

def worker(root: Path) -> None:
    # The held allocation is generated, touched memory to ensure resident pages.
    phase = Path(os.environ["VIP_PHASE"])
    phase.write_text("construction")
    time.sleep(.1)
    allocation = bytearray(64 * 1024 * 1024)
    for i in range(0, len(allocation), 4096): allocation[i] = 1
    phase.write_text("inference")
    time.sleep(.1)
    phase.write_text("idle")
    time.sleep(30)

def rss(pid: int) -> int | None:
    try:
        # macOS `ps` RSS is KiB. This is an external process observation.
        out = subprocess.check_output(["/bin/ps", "-o", "rss=", "-p", str(pid)], text=True).strip()
        return int(out) * 1024
    except (subprocess.CalledProcessError, ValueError): return None

def stop_phase(base: Path, target: str) -> dict:
    phase = base / (target + ".phase")
    proc = subprocess.Popen([PY, __file__, "worker"], env={**os.environ, "VIP_PHASE": str(phase)})
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and (not phase.exists() or phase.read_text() != target):
        if proc.poll() is not None: break
        time.sleep(.002)
    observed = phase.read_text() if phase.exists() else "NOT_REACHED"
    start = time.monotonic_ns()
    if proc.poll() is None: proc.terminate()
    try: code = proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill(); code = proc.wait(timeout=2)
    return {"target_phase": target, "observed_phase": observed, "pid": proc.pid,
            "exit_code": code, "termination_to_wait_ms": (time.monotonic_ns()-start)/1e6,
            "process_absent_after_wait": proc.poll() is not None}

def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "worker":
        worker(Path(".")); return
    root = Path(tempfile.mkdtemp(prefix="vip-rul399-resource-", dir="/tmp")); root.chmod(0o700)
    # RSS enforcement experiment uses a direct child, independent external sampler,
    # a generated 32 MiB threshold, 5 ms sampling interval, and parent termination.
    phase = root / "monitor.phase"
    proc = subprocess.Popen([PY, __file__, "worker"], env={**os.environ, "VIP_PHASE": str(phase)})
    threshold = 32 * 1024 * 1024; samples=[]; detected=None
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and proc.poll() is None:
        val = rss(proc.pid)
        if val is not None: samples.append({"t_ns": time.monotonic_ns(), "rss_bytes": val})
        if val is not None and val >= threshold:
            detected=time.monotonic_ns(); proc.terminate(); break
        time.sleep(.005)
    if proc.poll() is None: proc.kill()
    code=proc.wait(timeout=2)
    stop=[stop_phase(root, p) for p in ("construction", "inference", "idle")]
    print(json.dumps({"scope":"generated child processes only","pid":proc.pid,
        "threshold_bytes":threshold,"sample_interval_ms":5,"samples":samples,
        "threshold_detected":detected is not None,"exit_code":code,
        "process_absent_after_wait":proc.poll() is not None,"stop_injections":stop},indent=2))

if __name__ == "__main__": main()
