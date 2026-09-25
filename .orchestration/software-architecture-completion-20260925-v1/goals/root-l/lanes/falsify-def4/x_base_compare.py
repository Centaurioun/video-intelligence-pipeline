#!/usr/bin/env python3
"""CONTROL / pre-existing classification: run the same attacks against the
PRE-REPAIR (base SHA 93a2379) package and against the repaired package.

  CONTROL A  harness holds only the lock -> refused writer's artifacts.
             BASE is expected to show manifest.json / index.sqlite / vectors.f32 /
             thumbs / staging / generation_state (this is exactly Root-K DEF-4),
             REPAIR is expected to show only the lock artifacts.  This proves the
             probe has real detection power.
  CONTROL B  two OS processes, DIFFERENT generation ids, same index root, natural
             race, 15 rounds -> rounds where BOTH succeed (one-generation-per-root
             invariant violated).  Determines pre-existing vs introduced.
  CONTROL C  manifest lost + generation_id text collision ("g1" vs "g1/") ->
             does the refused writer rewrite manifest.json?  Determines
             pre-existing vs introduced for the S6 residual hole.

The base package is materialized READ-ONLY from git (`git show BASE:<path>`) into
/tmp/falsify-def4/base-pkg; nothing in the repository is touched.

Run:
  .venv/bin/python x_base_compare.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
BASE_SHA = "0c76c8fc7bc59985da4ab732fd64b9b3305cec9f"  # = e90e8659^ (true pre-repair tree)
BASE_PKG = HERE / "base-pkg"
REPAIR_PKG = REPO / "experiments"

CHILD_PREAMBLE = r'''
import json, os, sys, time, sqlite3, hashlib
from pathlib import Path
pkg = os.environ["FALSIFY_PKG"]
sys.path.insert(0, pkg)
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
import numpy as np
def make_spec(**ov):
    base = dict(model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc", image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2")
    base.update(ov)
    return build_generation_spec(SemanticSpace(**base))
def det(seed):
    d = hashlib.sha256(seed.encode()).digest()
    rng = np.random.default_rng(int.from_bytes(d[:8], "big"))
    v = rng.standard_normal(768).astype(np.float32)
    return (v / np.linalg.norm(v)).astype(np.float32)
def embedder(paths):
    rows = [det(hashlib.sha256(Path(p).read_bytes()).hexdigest()) for p in paths]
    return np.stack(rows).astype(np.float32) if rows else np.zeros((0,768), dtype=np.float32)
def snap(root):
    root = Path(root); out = {}
    if not root.exists(): return out
    for e in sorted(root.rglob("*")):
        st = e.lstat(); rec = {"size": st.st_size}
        rec["kind"] = "dir" if e.is_dir() else "file"
        if rec["kind"] == "file":
            rec["sha256"] = hashlib.sha256(e.read_bytes()).hexdigest()
        out[str(e.relative_to(root))] = rec
    return out
mode = sys.argv[1]
if mode == "controlA":
    index_root, media = Path(sys.argv[2]), Path(sys.argv[3])
    from persistent_local_index.indexer import index_inputs
    from persistent_local_index.storage import generation_paths
    spec = make_spec()
    gen = index_root / "generations" / spec.generation_id
    lock = generation_paths(gen).lock
    from persistent_local_index.storage import WriterLock
    with WriterLock(lock):
        before = snap(index_root)
        try:
            index_inputs(media, index_root, spec, embedder)
            outcome = "INDEXED"
        except Exception as exc:
            outcome = f"{type(exc).__name__}:{exc}"
        after = snap(index_root)
    db = gen / "index.sqlite"
    gs_rows = None; tables = None
    if db.exists():
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        gs_rows = con.execute("SELECT COUNT(*) FROM generation_state").fetchone()[0]
        con.close()
    added = sorted(set(after) - set(before)); changed = sorted(k for k in set(before)&set(after) if before[k]!=after[k])
    print("RESULT=" + json.dumps({"outcome": outcome, "added": added, "changed": changed,
        "files": sorted(k for k,v in after.items() if v["kind"]=="file"),
        "tables": tables, "generation_state_rows": gs_rows}))
elif mode == "race":
    index_root, media, gate, out, which = (Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6])
    from persistent_local_index.indexer import index_inputs
    spec = make_spec() if which == "a" else make_spec(processor_digest="other-space")
    while not Path(gate).exists():
        time.sleep(0.0005)
    try:
        s = index_inputs(media, index_root, spec, embedder)
        res = {"outcome": "INDEXED", "generation_id": s.generation_id}
    except Exception as exc:
        res = {"outcome": f"{type(exc).__name__}:{exc}"}
    Path(out).write_text(json.dumps(res))
elif mode == "s6":
    root = Path(sys.argv[2]); index_root = root / "index"; media = root / "media"
    media.mkdir(parents=True, exist_ok=True)
    import dataclasses
    from persistent_local_index.storage import open_or_create_generation
    from persistent_local_index.indexer import index_inputs
    spec_a = dataclasses.replace(make_spec(), generation_id="g1")
    open_or_create_generation(index_root, spec_a)
    gen = index_root / "generations" / "g1"
    man_before = json.loads((gen / "manifest.json").read_text())
    (gen / "manifest.json").unlink()
    spec_b = dataclasses.replace(make_spec(), generation_id="g1/")
    try:
        index_inputs(media, index_root, spec_b, embedder)
        outcome = "INDEXED"
    except Exception as exc:
        outcome = f"{type(exc).__name__}:{exc}"
    man_after = json.loads((gen / "manifest.json").read_text()) if (gen / "manifest.json").exists() else None
    print("RESULT=" + json.dumps({"outcome": outcome,
        "manifest_before_generation_id": man_before["generation_id"],
        "manifest_after_exists": man_after is not None,
        "manifest_after_generation_id": man_after["generation_id"] if man_after else None,
        "manifest_after_committed_rows": man_after["committed_rows"] if man_after else None}))
'''


def materialize_base() -> None:
    pkg = BASE_PKG / "persistent_local_index"
    if pkg.exists():
        shutil.rmtree(BASE_PKG)
    dest = BASE_PKG / "persistent_local_index"
    shutil.copytree(REPAIR_PKG / "persistent_local_index", dest)
    shutil.rmtree(dest / "__pycache__", ignore_errors=True)
    for name in ("indexer.py", "storage.py"):
        blob = subprocess.run(
            ["git", "show", f"{BASE_SHA}:experiments/persistent_local_index/{name}"],
            cwd=str(REPO), capture_output=True, text=True, check=True,
        ).stdout
        (dest / name).write_text(blob)


def run_child(pkg: Path, args: list[str], timeout: int = 120) -> dict | None:
    script = HERE / "_base_child.py"
    env = dict(os.environ)
    env["FALSIFY_PKG"] = str(pkg)
    env["PYTHONPATH"] = f"{pkg}:{REPO / 'src'}"
    p = subprocess.run(
        [sys.executable, str(script)] + args, env=env, capture_output=True,
        text=True, timeout=timeout, cwd=str(HERE),
    )
    for line in (p.stdout or "").splitlines():
        if line.startswith("RESULT="):
            return json.loads(line[len("RESULT="):])
    return {"no_result": True, "stderr": (p.stderr or "")[-400:], "rc": p.returncode}


def control_a(pkg: Path, tag: str) -> dict:
    root = HERE / f"basecmp-A-{tag}"
    shutil.rmtree(root, ignore_errors=True)
    index_root = root / "index"
    media = root / "media"
    media.mkdir(parents=True)
    return run_child(pkg, ["controlA", str(index_root), str(media)])


def control_b(pkg: Path, tag: str, rounds: int = 15) -> dict:
    violations = 0
    details = []
    for i in range(rounds):
        root = HERE / f"basecmp-B-{tag}-{i}"
        shutil.rmtree(root, ignore_errors=True)
        index_root = root / "index"
        media = root / "media"
        media.mkdir(parents=True)
        gate = root / "GO"
        outs = [root / f"r{j}.json" for j in (0, 1)]
        env = dict(os.environ)
        env["FALSIFY_PKG"] = str(pkg)
        env["PYTHONPATH"] = f"{pkg}:{REPO / 'src'}"
        procs = [
            subprocess.Popen(
                [sys.executable, str(HERE / "_base_child.py"), "race",
                 str(index_root), str(media), str(gate), str(outs[j]), ("a" if j == 0 else "b")],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=str(HERE),
            )
            for j in (0, 1)
        ]
        time.sleep(0.25)
        gate.touch()
        for pr in procs:
            pr.wait(timeout=60)
        res = [json.loads(o.read_text()) for o in outs if o.exists()]
        winners = [r for r in res if r["outcome"] == "INDEXED"]
        if len(winners) == 2:
            violations += 1
        details.append({"round": i, "outcomes": [r["outcome"] for r in res],
                        "both_succeeded": len(winners) == 2})
    return {"rounds": rounds, "both_succeeded_rounds": violations, "details": details}


def control_c(pkg: Path, tag: str) -> dict:
    root = HERE / f"basecmp-C-{tag}"
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    return run_child(pkg, ["s6", str(root)])


def main() -> int:
    materialize_base()
    child = HERE / "_base_child.py"
    child.write_text(CHILD_PREAMBLE)
    results = {}
    for tag, pkg in (("base", BASE_PKG), ("repair", REPAIR_PKG)):
        results[tag] = {
            "package": str(pkg),
            "control_A_lock_refused_writer": control_a(pkg, tag),
            "control_B_different_id_race": control_b(pkg, tag),
            "control_C_manifest_loss_id_collision": control_c(pkg, tag),
        }
    print(json.dumps({"control": "base_vs_repair", "results": results}, indent=2, default=str))
    print("EXIT_CODE=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
