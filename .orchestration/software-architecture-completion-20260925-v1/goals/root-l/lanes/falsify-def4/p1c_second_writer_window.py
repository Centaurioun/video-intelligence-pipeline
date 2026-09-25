#!/usr/bin/env python3
"""TARGET 1 (method A2): refused second writer observed ONLY while the holder is
inside its critical section -- plus syscall-level attribution of every mutating
path the refused writer attempts.

HOLDER child: calls the real index_inputs() on a brand-new generation id with a
patch that, immediately after the locks is acquired (i.e. inside index_inputs but
before open_or_create_generation is reached), writes READY and then sleeps 1.0 s.

LOSER child: blocks until READY exists, then snapshots, calls index_inputs(),
and must fail with CONCURRENT_WRITER.  Because the holder provably creates
NOTHING during that 1.0 s window (it is sleeping before
open_or_create_generation), a non-empty loser before/after diff would be the
loser's own mutation.

The loser also records every mutating os.open/os.mkdir/Path.touch it attempts
under the index root, so attribution does not depend on timing at all.

Run:
  PYTHONPATH=src:experiments .venv/bin/python p1c_second_writer_window.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import db_report, diff_snapshots, make_spec, snapshot, workdir  # noqa: E402


def holder(index_root: str, media: str, ready: str, sleep_s: str) -> int:
    import persistent_local_index.indexer as ix

    real = ix.open_or_create_generation

    def gated(*a, **k):
        Path(ready).write_text("LOCK_HELD")
        time.sleep(float(sleep_s))
        return real(*a, **k)

    ix.open_or_create_generation = gated
    try:
        ix.index_inputs(Path(media), Path(index_root), make_spec(), _embedder())
        print("HOLDER_JSON=" + json.dumps({"outcome": "INDEXED"}))
    except Exception as exc:  # noqa: BLE001
        print("HOLDER_JSON=" + json.dumps({"outcome": type(exc).__name__, "message": str(exc)}))
    return 0


def _embedder():
    from _common import make_image_embedder

    return make_image_embedder()


def loser(index_root: str, media: str, ready: str, out: str) -> int:
    from persistent_local_index.indexer import index_inputs

    from _common import make_image_embedder, make_spec

    events: list[tuple[str, str, int]] = []
    real_open, real_mkdir = os.open, os.mkdir
    root_s = str(Path(index_root))

    def spying_open(path, flags, *a, **k):
        try:
            p = os.fspath(path)
        except TypeError:  # pragma: no cover
            p = str(path)
        if isinstance(p, str) and p.startswith(root_s) and (
            flags & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_APPEND)
        ):
            events.append(("os.open", p, int(flags)))
        return real_open(path, flags, *a, **k)

    def spying_mkdir(path, *a, **k):
        p = os.fspath(path)
        if isinstance(p, str) and p.startswith(root_s):
            events.append(("os.mkdir", p, 0))
        return real_mkdir(path, *a, **k)

    os.open = spying_open
    os.mkdir = spying_mkdir

    deadline = time.time() + 10
    while not Path(ready).exists() and time.time() < deadline:
        time.sleep(0.001)

    events.clear()
    before = snapshot(Path(index_root))
    try:
        index_inputs(Path(media), Path(index_root), make_spec(), make_image_embedder())
        outcome = {"outcome": "INDEXED"}
    except Exception as exc:  # noqa: BLE001
        outcome = {"outcome": type(exc).__name__, "message": str(exc)}
    after = snapshot(Path(index_root))
    Path(out).write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "outcome": outcome,
                "own_diff": diff_snapshots(before, after),
                "mutating_syscalls": events,
                "ready_seen": Path(ready).exists(),
            }
        )
    )
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--holder":
        return holder(*sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "--loser":
        return loser(*sys.argv[2:])

    runs = []
    for iteration in (1, 2):
        root = workdir(f"p1c-{iteration}")
        index_root = root / "index"
        media = root / "media"
        media.mkdir(parents=True)
        ready = root / "READY"
        out = root / "loser.json"
        spec = make_spec()
        env = {"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
        h = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--holder",
             str(index_root), str(media), str(ready), "1.0"],
            cwd=str(Path(__file__).resolve().parent), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        l = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--loser",
             str(index_root), str(media), str(ready), str(out)],
            cwd=str(Path(__file__).resolve().parent), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        l_rc = l.wait()
        h_out, h_err = h.communicate()
        loser_json = json.loads(out.read_text()) if out.exists() else {"no_result": l.stderr.read()}
        generation_root = index_root / "generations" / spec.generation_id
        runs.append(
            {
                "iteration": iteration,
                "holder_rc": h.returncode,
                "holder_stdout": h_out.strip().splitlines()[-1:] ,
                "holder_stderr_tail": h_err[-300:],
                "loser_rc": l_rc,
                "loser": loser_json,
                "loser_diff_empty": loser_json.get("own_diff")
                == {"added": {}, "removed": [], "changed": {}},
                "loser_mutating_syscalls": loser_json.get("mutating_syscalls"),
                "final_forbidden_present": {
                    n: (generation_root / n).exists()
                    for n in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging")
                },
                "final_sqlite": db_report(generation_root / "index.sqlite"),
            }
        )

    def expected_syscalls(events) -> bool:
        """Only the lock mechanism's own writes may appear."""
        allowed_suffixes = ("/writer.lock",)
        for kind, path, flags in events or []:
            if kind == "os.mkdir":
                continue  # mkdir(parents=True, exist_ok=True) on locks' own dir
            if not path.endswith(allowed_suffixes):
                return False
        return True

    ok = all(
        r["loser"]["outcome"].get("message") == "CONCURRENT_WRITER"
        and r["loser_diff_empty"]
        and expected_syscalls(r["loser_mutating_syscalls"])
        and all(r["final_forbidden_present"].values())
        and len(r["final_sqlite"].get("generation_state") or []) == 1
        for r in runs
    )
    print(json.dumps({"target": 1, "method": "A2_holder_inside_critical_section_plus_syscall_capture",
                      "runs": runs, "verdict": "REPAIR_HOLDS" if ok else "DEFECT"}, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
