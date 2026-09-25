#!/usr/bin/env python3
"""TARGET 3: lock ordering / release on every exception path / no deadlock.

T3.1 same generation, second writer (separate OS process) while held -> CONCURRENT_WRITER
T3.2 reentrant acquisition in the SAME process -> CONCURRENT_WRITER; outer lock intact
T3.3 exception raised inside the `with WriterLock` body -> lock released
T3.4 real failure inside open_or_create_generation (sibling-space refusal) -> lock released,
     later legitimate writer succeeds
T3.5 forced WRITER_LOCK_PATH_MISMATCH guard -> raises, and the acquired lock is RELEASED
T3.6 no lock inversion / no deadlock: two processes, same root, DIFFERENT generation ids,
     both start simultaneously -> both terminate (no hang); report which state each produced
T3.7 sequential DIFFERENT ids, same root -> second is refused by the sibling guard

Run:
  PYTHONPATH=src:experiments .venv/bin/python p3_lock_ordering.py
"""
from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    db_report,
    make_image_embedder,
    make_spec,
    snapshot,
    workdir,
)


def child_acquire(lock_path: str) -> int:
    from persistent_local_index.storage import WriterLock

    try:
        with WriterLock(Path(lock_path)):
            print("ACQUIRED")
    except Exception as exc:  # noqa: BLE001
        print(f"REFUSED:{type(exc).__name__}:{exc}")
    return 0


def child_index(index_root: str, media: str, spec_kind: str, gate: str | None) -> int:
    from persistent_local_index.indexer import index_inputs

    from _common import make_image_embedder, make_spec

    spec = make_spec() if spec_kind == "a" else make_spec(processor_digest="other-space")
    if gate:
        while not Path(gate).exists():
            time.sleep(0.0005)
    try:
        s = index_inputs(Path(media), Path(index_root), spec, make_image_embedder())
        print("INDEXED:" + s.generation_id)
    except Exception as exc:  # noqa: BLE001
        print(f"REFUSED:{type(exc).__name__}:{exc}")
    return 0


def run_child(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(Path(__file__).resolve())] + args,
        cwd=str(Path(__file__).resolve().parent),
        env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
        capture_output=True, text=True, timeout=60,
    )


def main() -> int:
    from persistent_local_index.storage import WriterLock, generation_paths, open_or_create_generation

    if len(sys.argv) > 1 and sys.argv[1] == "--acquire":
        return child_acquire(sys.argv[2])
    if len(sys.argv) > 1 and sys.argv[1] == "--index":
        gate = (sys.argv[4] or None) if len(sys.argv) > 4 else None
        return child_index(sys.argv[2], sys.argv[3], sys.argv[5] if len(sys.argv) > 5 else "a", gate)

    out: dict[str, object] = {}

    # ---- T3.1 same generation, second writer in another OS process -------
    root = workdir("p3-t1")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    lock = generation_paths(index_root / "generations" / spec.generation_id).lock
    with WriterLock(lock):
        p = run_child(["--index", str(index_root), str(media), "", "a"])
        out["T3.1_second_writer_other_process"] = {
            "stdout": p.stdout.strip(), "rc": p.returncode,
        }
        # T3.2 reentrant / nested acquisition in the same process
        nested = None
        try:
            with WriterLock(lock):
                nested = "ACQUIRED_SECOND_TIME"
        except Exception as exc:  # noqa: BLE001
            nested = f"{type(exc).__name__}:{exc}"
        out["T3.2_reentrant_same_process"] = {"result": nested}
        # outer lock must still be held after the failed nested attempt
        p2 = run_child(["--acquire", str(lock)])
        out["T3.2_outer_lock_intact_after_nested_failure"] = p2.stdout.strip()

    # ---- T3.3 exception inside the with body releases the lock ----------
    root = workdir("p3-t3")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    lock = generation_paths(index_root / "generations" / spec.generation_id).lock
    raised = None
    try:
        with WriterLock(lock):
            raise ValueError("boom-inside-with-body")
    except ValueError as exc:
        raised = str(exc)
    after_exc = run_child(["--acquire", str(lock)])
    out["T3.3_exception_in_body"] = {
        "raised": raised, "child_acquire_after": after_exc.stdout.strip(),
    }

    # ---- T3.4 failure inside open_or_create_generation releases the lock -
    root = workdir("p3-t4")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = make_spec()
    open_or_create_generation(index_root, spec_a)
    spec_b = make_spec(processor_digest="other-space")
    from persistent_local_index.indexer import index_inputs

    try:
        index_inputs(media, index_root, spec_b, make_image_embedder())
        refused = "NOT_REFUSED"
    except Exception as exc:  # noqa: BLE001
        refused = f"{type(exc).__name__}:{exc}"
    lock_b = generation_paths(index_root / "generations" / spec_b.generation_id).lock
    after_refusal = run_child(["--acquire", str(lock_b)])
    # the ORIGINAL generation must still be openable and indexable afterwards
    legit = run_child(["--index", str(index_root), str(media), "", "a"])
    out["T3.4_open_failure_release"] = {
        "refusal": refused,
        "child_acquire_rejected_id_lock_after": after_refusal.stdout.strip(),
        "legitimate_writer_after": legit.stdout.strip(),
    }

    # ---- T3.5 forced WRITER_LOCK_PATH_MISMATCH guard --------------------
    root = workdir("p3-t5")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    lock = generation_paths(index_root / "generations" / spec.generation_id).lock
    import persistent_local_index.indexer as ix

    real = ix.open_or_create_generation
    other_root = root / "somewhere-else"

    def wrong_path(*a, **k):
        paths = real(*a, **k)
        return dataclasses.replace(paths, lock=other_root / "writer.lock")

    ix.open_or_create_generation = wrong_path
    try:
        ix.index_inputs(media, index_root, spec, make_image_embedder())
        guard = "GUARD_DID_NOT_FIRE"
    except Exception as exc:  # noqa: BLE001
        guard = f"{type(exc).__name__}:{exc}"
    finally:
        ix.open_or_create_generation = real
    after_guard = run_child(["--acquire", str(lock)])
    out["T3.5_writer_lock_path_mismatch_guard"] = {
        "guard": guard,
        "real_lock_released_after_guard": after_guard.stdout.strip(),
        "wrong_lock_created": (other_root / "writer.lock").exists(),
    }

    # ---- T3.6 different ids, same root, SIMULTANEOUS (deadlock probe) ---
    root = workdir("p3-t6")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    gate = root / "GO"
    p_a = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--index", str(index_root), str(media), str(gate), "a"],
        cwd=str(Path(__file__).resolve().parent),
        env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    p_b = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--index", str(index_root), str(media), str(gate), "b"],
        cwd=str(Path(__file__).resolve().parent),
        env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    time.sleep(0.3)
    gate.touch()
    t0 = time.time()
    try:
        a_out = p_a.communicate(timeout=30)[0].strip()
        b_out = p_b.communicate(timeout=30)[0].strip()
        hung = False
    except subprocess.TimeoutExpired:
        p_a.kill(); p_b.kill(); a_out = b_out = "TIMEOUT"; hung = True
    elapsed = time.time() - t0
    tree = snapshot(index_root)
    out["T3.6_different_ids_same_root_simultaneous"] = {
        "hung": hung,
        "elapsed_s": round(elapsed, 3),
        "a_out": a_out,
        "b_out": b_out,
        "generation_dirs": sorted(
            str(p.relative_to(index_root)) for p in (index_root / "generations").glob("*")
        ),
        "manifests": sorted(
            str(p.relative_to(index_root)) for p in (index_root / "generations").glob("*/manifest.json")
        ),
        "files": sorted(k for k, v in tree.items() if v.get("kind") == "file"),
    }
    # Consequence: both generations remain live/resumable in ONE index root,
    # which the sequential sibling guard (T3.7) forbids.
    spec_a = make_spec()
    spec_b = make_spec(processor_digest="other-space")
    resume = {}
    for tag, sp in (("a", spec_a), ("b", spec_b)):
        try:
            g = open_or_create_generation(index_root, sp)
            resume[tag] = {"open": "OPENED", "generation_id": g.root.name}
        except Exception as exc:  # noqa: BLE001
            resume[tag] = {"open": f"{type(exc).__name__}:{exc}"}
    out["T3.6_different_ids_same_root_simultaneous"]["both_generations_resumable"] = resume
    out["T3.6_invariant_violated"] = (
        len(out["T3.6_different_ids_same_root_simultaneous"]["manifests"]) == 2
    )

    # ---- T3.7 sequential different ids, same root -----------------------
    root = workdir("p3-t7")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = make_spec()
    open_or_create_generation(index_root, spec_a)
    spec_b = make_spec(processor_digest="other-space")
    try:
        open_or_create_generation(index_root, spec_b)
        seq = "OPENED"
    except Exception as exc:  # noqa: BLE001
        seq = f"{type(exc).__name__}:{exc}"
    out["T3.7_sequential_different_ids"] = {"result": seq}

    print(json.dumps({"target": 3, "results": out}, indent=2, default=str))
    print("EXIT_CODE=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
