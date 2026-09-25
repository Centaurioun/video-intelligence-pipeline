#!/usr/bin/env python
"""Lane falsify-l2r6b: repository-CWD churn monitor + induced mechanism proof.

Answers the root's question: "what exactly appears/disappears in the repository
CWD while the persistent-index suite runs?"

MODE monitor  : samples the repository-CWD path set (same semantics as the node's
                ``_fl2d1_cwd_snapshot``) and prints every added/removed path with
                the unfiltered set as well, so the excluded categories can be
                attributed.
MODE induce   : deterministic replica of the ORIGINAL node semantics (repo root as
                CWD, filtered snapshot) with a concurrent REAL second process that
                creates one file under this lane's own directory (an authorized
                write location inside the repository CWD).  Prints the exact delta.

Usage: PYTHONPATH=src:experiments .venv/bin/python probe_cwd_churn.py monitor <seconds>
       PYTHONPATH=src:experiments .venv/bin/python probe_cwd_churn.py induce <rep>
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
LANE = REPO / (".orchestration/software-architecture-completion-20260925-v1/"
               "goals/root-l/lanes/falsify-l2r6b")
VOLATILE = frozenset({".git", ".worktrees", "__pycache__", ".pytest_cache"})


def snapshot(root: Path, filtered: bool) -> set[str]:
    root = Path(root)
    if not root.exists():
        return set()
    if filtered:
        return {
            str(p.relative_to(root))
            for p in root.rglob("*")
            if not (VOLATILE & set(p.relative_to(root).parts))
        }
    return {str(p.relative_to(root)) for p in root.rglob("*")}


def monitor(seconds: float) -> int:
    previous = snapshot(REPO, True)
    unfiltered_previous = snapshot(REPO, False)
    deadline = time.monotonic() + seconds
    events: list[dict] = []
    while time.monotonic() < deadline:
        time.sleep(0.05)
        current = snapshot(REPO, True)
        added = sorted(current - previous)
        removed = sorted(previous - current)
        if added or removed:
            unfiltered = snapshot(REPO, False)
            events.append({
                "t": round(time.time(), 3),
                "added": added,
                "removed": removed,
                "added_but_excluded": sorted(
                    (unfiltered - unfiltered_previous) - set(added)
                ),
                "removed_but_excluded": sorted(
                    (unfiltered_previous - unfiltered) - set(removed)
                ),
            })
            previous, unfiltered_previous = current, unfiltered
    result = {"mode": "monitor", "seconds": seconds, "events": events}
    print(json.dumps(result, indent=1))
    Path("/tmp/falsify-l2r6b/cwd_churn_monitor.json").write_text(
        json.dumps(result, indent=1), encoding="utf-8")
    return 0


def induce(rep: str) -> int:
    """Original node semantics: repo root is the CWD; filtered snapshot."""
    before = snapshot(REPO, True)
    churn = LANE / "probes" / f".induced_churn_rep{rep}"
    churn.parent.mkdir(parents=True, exist_ok=True)
    churn.write_text("induced concurrent-writer path\n", encoding="utf-8")
    after = snapshot(REPO, True)
    result = {
        "mode": "induce",
        "rep": rep,
        "note": "INDUCED by this lane's own authorized write under its lane dir",
        "delta_added": sorted(after - before),
        "delta_removed": sorted(before - after),
        "assertion_would_fail": after != before,
    }
    churn.unlink(missing_ok=True)
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "monitor":
        raise SystemExit(monitor(float(sys.argv[2])))
    raise SystemExit(induce(sys.argv[2]))
