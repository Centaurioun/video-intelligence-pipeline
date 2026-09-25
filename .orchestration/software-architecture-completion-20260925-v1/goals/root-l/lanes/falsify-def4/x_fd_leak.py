#!/usr/bin/env python3
"""Cheap high-value checks: WriterLock file-descriptor hygiene over 50 refusals.

Four loops of 50:
  L1 direct WriterLock refusal (another fd in the same process holds the lock)
  L2 index_inputs refusal (product path; separate OS process holds the lock)
  L3 exception raised INSIDE the with-body
  L4 normal acquire/release
FD count is sampled with os.listdir('/dev/fd') plus lsof when available.

Run:
  PYTHONPATH=src:experiments .venv/bin/python x_fd_leak.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import make_image_embedder, make_spec, workdir  # noqa: E402

ITER = 50


def fd_count() -> int:
    try:
        return len(os.listdir("/dev/fd"))
    except OSError:
        return -1


def lsof_count(pid: int) -> int:
    try:
        out = subprocess.run(["lsof", "-p", str(pid)], capture_output=True, text=True)
        return max(0, len(out.stdout.splitlines()) - 1)
    except Exception:  # noqa: BLE001
        return -1


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--hold":
        from persistent_local_index.storage import WriterLock

        with WriterLock(Path(sys.argv[2])):
            print("HOLDING", flush=True)
            sys.stdin.read()
        return 0

    from persistent_local_index.indexer import index_inputs
    from persistent_local_index.storage import WriterLock, generation_paths

    root = workdir("xfd")
    index_root = root / "index"
    empty = root / "empty"
    empty.mkdir(parents=True)
    spec = make_spec()
    lock = generation_paths(index_root / "generations" / spec.generation_id).lock

    results: dict[str, object] = {}

    # L1: direct WriterLock refusals
    with WriterLock(lock):
        before = fd_count()
        for _ in range(ITER):
            try:
                with WriterLock(lock):
                    pass
            except RuntimeError:
                pass
        after = fd_count()
    results["L1_direct_refusal"] = {"iterations": ITER, "fd_before": before, "fd_after": after,
                                    "delta": after - before}

    # L2: product path refusals with an external process holding the lock
    holder = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--hold", str(lock)],
        cwd=str(Path(__file__).resolve().parent),
        env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    assert holder.stdout.readline().strip() == "HOLDING"
    before = fd_count()
    lsof_before = lsof_count(os.getpid())
    outcomes = []
    for _ in range(ITER):
        try:
            index_inputs(empty, index_root, spec, make_image_embedder())
            outcomes.append("INDEXED")
        except RuntimeError as exc:
            outcomes.append(str(exc))
    after = fd_count()
    lsof_after = lsof_count(os.getpid())
    holder.stdin.close()
    holder.wait(timeout=10)
    results["L2_product_path_refusal"] = {
        "iterations": ITER, "fd_before": before, "fd_after": after, "delta": after - before,
        "lsof_before": lsof_before, "lsof_after": lsof_after,
        "distinct_outcomes": sorted(set(outcomes)),
    }

    # L3: exception inside the with-body
    before = fd_count()
    for _ in range(ITER):
        try:
            with WriterLock(lock):
                raise ValueError("x")
        except ValueError:
            pass
    after = fd_count()
    results["L3_exception_in_body"] = {"iterations": ITER, "fd_before": before, "fd_after": after,
                                       "delta": after - before}

    # L4: normal acquire/release
    before = fd_count()
    for _ in range(ITER):
        with WriterLock(lock):
            pass
    after = fd_count()
    results["L4_normal_acquire_release"] = {"iterations": ITER, "fd_before": before,
                                            "fd_after": after, "delta": after - before}

    ledger = results
    ok = all(
        ledger[k]["delta"] == 0
        for k in ("L1_direct_refusal", "L2_product_path_refusal", "L3_exception_in_body",
                  "L4_normal_acquire_release")
    ) and ledger["L2_product_path_refusal"]["distinct_outcomes"] == ["CONCURRENT_WRITER"]
    results["verdict"] = "NO_FD_LEAK" if ok else "FD_LEAK_OR_UNEXPECTED"
    print(json.dumps({"check": "fd_leak", "results": results}, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
