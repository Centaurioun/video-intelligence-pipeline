"""T6e2: publish through the ABSOLUTE spelling and, simultaneously, through a
RELATIVE spelling of the SAME physical index root.

Both writers take the root-locked publication path (different generation ids),
so this directly tests whether ``flock`` on the directory inode serializes
across path spellings.

    PYTHONPATH=src:experiments .venv/bin/python p8_relabs.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    _env,
    make_spec_with_id,
    spec_payload,
)

ROOT = Path("/tmp/falsify-l2-concurrency")
HERE = Path(__file__).resolve().parent


def spawn(workdir: Path, root_spelling, spec, cwd: str, index: int):
    spec_file = workdir / f"spec-{index}.json"
    spec_file.write_text(json.dumps(spec_payload(spec)))
    ready = workdir / f"ready-{index}"
    out = workdir / f"out-{index}.json"
    args = [
        sys.executable,
        str(HERE / "_worker.py"),
        "--root",
        str(root_spelling),
        "--spec",
        str(spec_file),
        "--barrier",
        str(workdir / "GO"),
        "--ready",
        str(ready),
        "--out",
        str(out),
        "--mode",
        "open",
    ]
    proc = subprocess.Popen(
        args,
        env=_env(),
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return {"proc": proc, "out": out, "ready": ready, "spec": spec}


def one(round_index: int, a_spelling: str) -> dict:
    """a_spelling: 'abs' or 'rel' for the FIRST writer; the other uses the
    opposite spelling."""
    root = Path(tempfile.mkdtemp(prefix=f"p8-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    s1 = make_spec_with_id("spell-one")
    s2 = make_spec_with_id("spell-two")
    for s in (s1, s2):
        (gens / s.generation_id).mkdir(parents=True, exist_ok=True)
    rel = os.path.relpath(root, str(ROOT))
    abs_spelling = str(root)
    rel_spelling = rel
    first = abs_spelling if a_spelling == "abs" else rel_spelling
    second = rel_spelling if a_spelling == "abs" else abs_spelling

    workdir = Path(tempfile.mkdtemp(prefix="p8-w-", dir=str(ROOT)))
    p1 = spawn(workdir, first, s1, str(ROOT) if "/" not in first[:1] else "/", 0)
    p2 = spawn(workdir, second, s2, str(ROOT), 1)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if p1["ready"].exists() and p2["ready"].exists():
            break
        time.sleep(0.005)
    (workdir / "GO").write_text("GO")
    results = []
    for p in (p1, p2):
        stdout, stderr = p["proc"].communicate(timeout=60)
        payload = json.loads(p["out"].read_text()) if p["out"].exists() else {
            "ok": False,
            "error": stderr[-200:],
        }
        results.append({"spelling": str(p["spec"].generation_id), "payload": payload})
    published = sorted(
        d.name for d in gens.iterdir() if (d / "manifest.json").is_file()
    )
    return {
        "round": round_index,
        "first_spelling_kind": a_spelling,
        "root_abs": abs_spelling,
        "root_rel": rel_spelling,
        "results": results,
        "published_manifests": published,
        "exactly_one": len(published) == 1,
    }


def main() -> int:
    evidence = {"probe": "p8_relabs", "runs": []}
    ok = True
    for round_index in (1, 2, 3, 4):
        for kind in ("abs", "rel"):
            rec = one(round_index, kind)
            evidence["runs"].append(rec)
            if not rec["exactly_one"]:
                ok = False
            print(
                f"round {round_index} first={kind}: published={rec['published_manifests']} "
                f"exactly_one={rec['exactly_one']} "
                f"outcomes={[r['payload'].get('ok') for r in rec['results']]}"
            )
    evidence["all_ok"] = ok
    (ROOT / "p8_relabs.evidence.json").write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"all_ok": ok, "evidence": str(ROOT / 'p8_relabs.evidence.json')}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
