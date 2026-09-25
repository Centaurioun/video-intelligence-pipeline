#!/usr/bin/env python3
"""Path-normalization check for the new `index_root = Path(index_root)`.

Variants: pathlib.Path, str, str with trailing separator, str with '.'/'..'
segments, symlinked root, relative root (subprocess with cwd=<tmp>), '.' root.
For each: index_inputs must succeed, exactly one generation must exist, the
lock file must be at the derived normalized path, and the lock path actually
taken must equal the generation's own lock path.

Run:
  PYTHONPATH=src:experiments .venv/bin/python x_path_norm.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import make_image_embedder, make_spec, snapshot, workdir  # noqa: E402


def child(index_root: str, cwd: str) -> int:
    os.chdir(cwd)
    from persistent_local_index.indexer import index_inputs

    from _common import make_image_embedder, make_spec

    root = Path(cwd)
    empty = root / "empty"
    empty.mkdir(exist_ok=True)
    try:
        s = index_inputs(empty, index_root, make_spec(), make_image_embedder())
        gen_dirs = sorted(p.name for p in (Path(cwd) / index_root / "generations").glob("*"))
        print("CHILD_JSON=" + json.dumps({"outcome": "INDEXED", "generation_id": s.generation_id,
                                          "generation_dirs": gen_dirs}))
    except Exception as exc:  # noqa: BLE001
        print("CHILD_JSON=" + json.dumps({"outcome": f"{type(exc).__name__}:{exc}"}))
    return 0


def probe(index_root_value, root: Path, label: str) -> dict:
    from persistent_local_index.indexer import index_inputs
    from persistent_local_index.storage import WriterLock, generation_paths

    index_root = root / "index"
    index_root.mkdir(parents=True, exist_ok=True)
    empty = root / "empty"
    empty.mkdir(parents=True, exist_ok=True)
    spec = make_spec()
    recorded: dict = {}
    import persistent_local_index.indexer as ix

    real_wl = ix.WriterLock

    class Recorder(real_wl):
        def __init__(self, path):
            recorded["lock_taken"] = str(Path(path))
            super().__init__(path)

    real_ooc = ix.open_or_create_generation

    def rec_ooc(*a, **k):
        p = real_ooc(*a, **k)
        recorded["generation_lock"] = str(p.lock)
        return p

    ix.WriterLock = Recorder
    ix.open_or_create_generation = rec_ooc
    try:
        s = index_inputs(empty, index_root_value, spec, make_image_embedder())
        outcome = "INDEXED"
    except Exception as exc:  # noqa: BLE001
        outcome = f"{type(exc).__name__}:{exc}"
        s = None
    finally:
        ix.WriterLock = real_wl
        ix.open_or_create_generation = real_ooc

    gen_dirs = sorted(p.name for p in (Path(index_root_value) / "generations").glob("*"))
    derived = str(generation_paths(Path(index_root_value) / "generations" / spec.generation_id).lock)
    return {
        "label": label,
        "index_root_input": repr(index_root_value),
        "index_root_type": type(index_root_value).__name__,
        "outcome": outcome,
        "generation_id": getattr(s, "generation_id", None),
        "generation_dirs": gen_dirs,
        "lock_taken": recorded.get("lock_taken"),
        "derived_lock": derived,
        "lock_matches_derived_realpath": (
            os.path.realpath(recorded["lock_taken"]) == os.path.realpath(derived)
            if recorded.get("lock_taken") else None
        ),
        "lock_taken_equals_generation_lock": (
            os.path.realpath(recorded["lock_taken"]) == os.path.realpath(recorded["generation_lock"])
            if recorded.get("lock_taken") and recorded.get("generation_lock") else None
        ),
        "lock_file_exists": Path(recorded["lock_taken"]).exists() if recorded.get("lock_taken") else None,
        "single_generation_dir": len(gen_dirs) == 1,
    }


def main() -> int:
    rows = []
    # 1 Path object
    root = workdir("xnorm-path")
    rows.append(probe(root / "index", root, "pathlib.Path"))
    # 2 str
    root = workdir("xnorm-str")
    rows.append(probe(str(root / "index"), root, "str"))
    # 3 str with trailing separator
    root = workdir("xnorm-trail")
    rows.append(probe(str(root / "index") + "/", root, "str_trailing_separator"))
    # 4 str with . and .. segments
    root = workdir("xnorm-dots")
    rows.append(probe(f"{root}/index/./sub/..", root, "str_dot_and_dotdot_segments"))
    # 5 symlinked root
    root = workdir("xnorm-symlink")
    real = root / "real-index"
    real.mkdir(parents=True)
    link = root / "link-index"
    link.symlink_to(real)
    rows.append(probe(link, root, "symlinked_index_root"))

    # 6 relative root and 7 '.' root in a subprocess with cwd=<tmp>
    for label, value in (("relative_root", "index"), ("dot_root", ".")):
        root = workdir(f"xnorm-{label}")
        os.makedirs(root / "index", exist_ok=True)
        p = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--child", value, str(root)],
            cwd=str(Path(__file__).resolve().parent),
            env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
            capture_output=True, text=True,
        )
        child_json = {}
        for line in p.stdout.splitlines():
            if line.startswith("CHILD_JSON="):
                child_json = json.loads(line[len("CHILD_JSON="):])
        tree = snapshot(root)
        rows.append({
            "label": label,
            "index_root_input": repr(value),
            "index_root_type": "str",
            "outcome": child_json.get("outcome"),
            "generation_id": child_json.get("generation_id"),
            "generation_dirs": child_json.get("generation_dirs"),
            "files": sorted(k for k, v in tree.items() if v.get("kind") == "file"),
            "lock_taken": "n/a (subprocess; lock path = <root>/index/generations/<id>/writer.lock)",
            "derived_lock": None,
            "lock_matches_derived_realpath": None,
            "lock_taken_equals_generation_lock": None,
            "lock_file_exists": any(k.endswith("writer.lock") for k in tree),
            "single_generation_dir": len(child_json.get("generation_dirs") or []) == 1,
            "stderr_tail": p.stderr[-300:],
        })

    ok = all(
        r["outcome"] == "INDEXED"
        and r["single_generation_dir"]
        and r["lock_file_exists"]
        and r.get("lock_matches_derived_realpath") in (True, None)
        and r.get("lock_taken_equals_generation_lock") in (True, None)
        for r in rows
    )
    print(json.dumps({"check": "path_normalization", "variants": rows,
                      "verdict": "NORMALIZATION_CONSISTENT" if ok else "DEFECT"}, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        raise SystemExit(child(sys.argv[2], sys.argv[3]))
    raise SystemExit(main())
