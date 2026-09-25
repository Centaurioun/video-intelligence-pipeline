#!/usr/bin/env python3
"""TARGET 1 (method A): lock-refused SECOND WRITER on a brand-new generation id.

Harness holds ONLY the WriterLock (the lock's own directory + lock file are the
documented baseline).  A separate OS PROCESS then calls the public
index_inputs().  Full recursive snapshot (relative path -> size + mtime_ns +
sha256 of every file byte) is diffed before/after.

Expected (repair holds): the child is refused with CONCURRENT_WRITER and the
diff is EXACTLY EMPTY; only generations/, generations/<id>/, writer.lock exist;
no manifest.json, index.sqlite, vectors.f32, thumbs/, staging/, no
generation_state row.

Run:
  PYTHONPATH=src:experiments .venv/bin/python p1_lock_refused.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    db_report,
    diff_snapshots,
    file_paths,
    make_spec,
    snapshot,
    workdir,
)


def child(index_root: str, media: str) -> dict:
    from persistent_local_index.indexer import index_inputs

    from _common import make_image_embedder, make_spec

    try:
        summary = index_inputs(
            Path(media), Path(index_root), make_spec(), make_image_embedder()
        )
        return {"outcome": "INDEXED", "summary": summary.generation_id}
    except Exception as exc:  # noqa: BLE001 - evidence capture
        return {"outcome": type(exc).__name__, "message": str(exc)}


def main() -> int:
    from persistent_local_index.storage import WriterLock, generation_paths

    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        print("CHILD_JSON=" + json.dumps(child(sys.argv[2], sys.argv[3])))
        return 0

    results = []
    for iteration in (1, 2):
        root = workdir(f"p1-{iteration}")
        index_root = root / "index"
        media = root / "media"
        media.mkdir(parents=True)
        spec = make_spec()
        generation_root = index_root / "generations" / spec.generation_id
        lock_path = generation_paths(generation_root).lock

        with WriterLock(lock_path):  # harness holds ONLY the lock
            before = snapshot(index_root)
            import subprocess

            proc = subprocess.run(
                [
                    sys.executable, str(Path(__file__).resolve()),
                    "--child", str(index_root), str(media),
                ],
                capture_output=True, text=True, cwd=str(Path(__file__).resolve().parent),
                env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
            )
            after = snapshot(index_root)

        child_json = {}
        for line in proc.stdout.splitlines():
            if line.startswith("CHILD_JSON="):
                child_json = json.loads(line[len("CHILD_JSON="):])

        d = diff_snapshots(before, after)
        db = db_report(generation_root / "index.sqlite")
        results.append(
            {
                "iteration": iteration,
                "index_root": str(index_root),
                "generation_id": spec.generation_id,
                "harness_lock_path": str(lock_path),
                "child_rc": proc.returncode,
                "child_stderr_tail": proc.stderr[-400:],
                "child_outcome": child_json,
                "tree_after": sorted(after),
                "files_after": file_paths(after),
                "diff_before_after": d,
                "diff_empty": d == {"added": {}, "removed": [], "changed": {}},
                "forbidden_present": {
                    name: (generation_root / name).exists()
                    for name in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging", "writer.lock")
                },
                "sqlite_report": db,
                "unexpected_wal_shm": sorted(
                    p.name for p in generation_root.glob("*-wal")
                ) + sorted(p.name for p in generation_root.glob("*-shm")),
            }
        )

    ok = all(
        r["child_outcome"].get("outcome") == "RuntimeError"
        and r["child_outcome"].get("message") == "CONCURRENT_WRITER"
        and r["diff_empty"]
        and not any(r["forbidden_present"][k] for k in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging"))
        and r["sqlite_report"] == {"exists": False}
        for r in results
    )
    verdict = "REPAIR_HOLDS" if ok else "DEFECT"
    print(json.dumps({"target": 1, "method": "A_harness_holds_lock_child_process", "runs": results, "verdict": verdict}, indent=2))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
