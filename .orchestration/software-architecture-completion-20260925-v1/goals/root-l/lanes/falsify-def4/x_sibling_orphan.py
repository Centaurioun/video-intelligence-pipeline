#!/usr/bin/env python3
"""DEF-5 claim control: does a sibling-refused generation leave an orphan tree?

BASE (e90e8659^) created the generation/thumbs/staging directories before the
sibling guard; the repair validates first, so only the lock artifact directory
plus writer.lock should remain.  Both packages are run in subprocesses.
"""
from __future__ import annotations
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
BASE_PKG = HERE / "base-pkg"
REPAIR_PKG = REPO / "experiments"


def run(pkg: Path, root: Path) -> dict:
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    env = dict(os.environ)
    env["FALSIFY_PKG"] = str(pkg)
    env["PYTHONPATH"] = f"{pkg}:{REPO / 'src'}"
    p = subprocess.run([sys.executable, str(HERE / "_orphan_child.py"), str(root / "index")],
                       env=env, capture_output=True, text=True, cwd=str(HERE))
    for line in p.stdout.splitlines():
        if line.startswith("RESULT="):
            return json.loads(line[7:])
    return {"no_result": True, "stderr": p.stderr[-300:]}


def main() -> int:
    if not (BASE_PKG / "persistent_local_index").exists():
        print("base-pkg missing: run x_base_compare.py first")
        return 1
    res = {}
    for tag, pkg in (("base", BASE_PKG), ("repair", REPAIR_PKG)):
        res[tag] = run(pkg, HERE / f"orphan-{tag}")
    print(json.dumps({"check": "sibling_refusal_orphan_tree", "results": res}, indent=2))
    print("EXIT_CODE=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
