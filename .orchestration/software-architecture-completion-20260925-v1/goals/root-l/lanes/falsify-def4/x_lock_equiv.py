#!/usr/bin/env python3
"""HIGHEST-VALUE ATTACK: is the lock path taken by index_inputs ALWAYS the lock
path that open_or_create_generation uses for the same spec?

For each generation_id text in a battery (normal hex, path separator, trailing
slash, dot segments, '..', absolute, empty, unicode, long) this probe:
  1. derives the lock path the way index_inputs does:
     generation_paths(index_root / "generations" / spec.generation_id).lock
  2. records the lock path index_inputs ACTUALLY passes to WriterLock
     (patched subclass)
  3. records the GenerationPaths object open_or_create_generation returns
  4. compares all three textually and by os.path.realpath
  5. reports whether the WRITER_LOCK_PATH_MISMATCH guard fired
  6. reports where the generation state actually landed (escape detection)

Run:
  PYTHONPATH=src:experiments .venv/bin/python x_lock_equiv.py
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import make_image_embedder, make_spec, workdir  # noqa: E402


def subprocess_acquire(lock_path) -> str:
    """Fresh OS process tries to acquire lock_path; returns ACQUIRED/REFUSED."""
    import subprocess

    p = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent / "_acquire_once.py"), str(lock_path)],
        capture_output=True, text=True,
        env={"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"},
        cwd=str(Path(__file__).resolve().parent),
    )
    return p.stdout.strip() or p.stderr.strip()[-200:]


REPO_EXPERIMENTS = "/Users/yusuf/Repos/video-intelligence-pipeline/experiments"

IDS = [
    "<derived>",
    "g1",
    "g1/",
    "g1//",
    "./g1",
    "g1/.",
    "a/b",
    "sub/../g1",
    "..",
    "../escape-target",
    "../../escape-target2",
    ".hidden",
    "with space",
    "ünïcødé-ġ1",
    "x" * 200,
    "",       # empty -> the generations directory itself
    ".",      # single dot -> the generations directory itself
]


def probe_one(index_root: Path, gen_id: str, empty: Path) -> dict:
    import persistent_local_index.indexer as ix
    from persistent_local_index.storage import WriterLock, generation_paths

    spec = dataclasses.replace(make_spec(), generation_id=gen_id)
    derived = generation_paths(index_root / "generations" / spec.generation_id).lock
    recorded: dict = {}

    class Recorder(WriterLock):
        def __init__(self, path):
            recorded["index_inputs_lock_arg"] = str(Path(path))
            super().__init__(path)

    real_ooc = ix.open_or_create_generation

    def rec_ooc(*a, **k):
        paths = real_ooc(*a, **k)
        recorded["generation_lock"] = str(paths.lock)
        recorded["generation_root"] = str(paths.root)
        return paths

    ix.WriterLock = Recorder
    ix.open_or_create_generation = rec_ooc
    try:
        ix.index_inputs(empty, index_root, spec, make_image_embedder())
        outcome = "INDEXED"
    except BaseException as exc:  # noqa: BLE001
        outcome = f"{type(exc).__name__}:{exc}"
    finally:
        ix.WriterLock = WriterLock
        ix.open_or_create_generation = real_ooc

    a = recorded.get("index_inputs_lock_arg")
    b = str(derived)
    c = recorded.get("generation_lock")
    rec = {
        "generation_id_repr": repr(gen_id),
        "outcome": outcome,
        "guard_fired": outcome.startswith("RuntimeError:WRITER_LOCK_PATH_MISMATCH"),
        "derived_lock": b,
        "index_inputs_lock_arg": a,
        "generation_lock": c,
        "textually_equal_derived_vs_index_inputs": a == b,
        "textually_equal_derived_vs_generation": c == b,
        "realpath_equal_derived_vs_generation": (
            os.path.realpath(b) == os.path.realpath(c) if a is not None and c is not None else None
        ),
        "generation_root": recorded.get("generation_root"),
        "root_inside_index_root": (
            str(recorded.get("generation_root", "")).startswith(str(index_root))
            if recorded.get("generation_root")
            else None
        ),
        "lock_inside_index_root": (
            str(b).startswith(str(index_root))
        ),
        "state_landed_at": sorted(
            str(p.relative_to(index_root))
            for p in index_root.rglob("manifest.json")
        ) if index_root.exists() else [],
    }
    return rec


def main() -> int:
    rows = []
    for gen_id in IDS:
        root = workdir("xlock")
        index_root = root / "index"
        empty = root / "empty"
        empty.mkdir(parents=True)
        if gen_id == "<derived>":
            gen_id_use = make_spec().generation_id
        else:
            gen_id_use = gen_id
        rows.append(probe_one(index_root, gen_id_use, empty))

    # Escape evidence: does an absolute generation_id write outside the index root?
    escape_checks = []
    for gen_id in ("../../escape-target2", "/tmp/falsify-def4/escape-absolute"):
        root = workdir("xescape")
        index_root = root / "index"
        empty = root / "empty"
        empty.mkdir(parents=True)
        rec = probe_one(index_root, gen_id, empty)
        expected_escape = (
            (root / "escape-target2").resolve()
            if gen_id.startswith("..")
            else Path("/tmp/falsify-def4/escape-absolute")
        )
        rec["escaped_state_exists_outside_index_root"] = (expected_escape / "manifest.json").exists()
        rec["escaped_path"] = str(expected_escape)
        escape_checks.append(rec)

    # ---- theoretical reachability of WRITER_LOCK_PATH_MISMATCH -----------
    # GenerationSpec is a frozen dataclass, so generation_id cannot change
    # between the two reads in production.  The ONLY way to make the guard fire
    # is a duck-typed object that returns a different generation_id on the first
    # and subsequent reads.  Verify the guard then fails closed AND releases the
    # lock it did take.
    shifty_root = workdir("xshifty")
    shifty_index = shifty_root / "index"
    shifty_empty = shifty_root / "empty"
    shifty_empty.mkdir(parents=True)
    real_spec = make_spec()

    class Shifty:
        def __init__(self, real):
            object.__setattr__(self, "_real", real)
            object.__setattr__(self, "_reads", 0)

        def __getattr__(self, name):
            if name == "generation_id":
                reads = object.__getattribute__(self, "_reads") + 1
                object.__setattr__(self, "_reads", reads)
                return "g1" if reads == 1 else "g2"
            return getattr(object.__getattribute__(self, "_real"), name)

        def __setattr__(self, name, value):
            setattr(object.__getattribute__(self, "_real"), name, value)

    shifty = Shifty(real_spec)
    import persistent_local_index.indexer as ix2
    from persistent_local_index.storage import WriterLock as WL2

    try:
        ix2.index_inputs(shifty_empty, shifty_index, shifty, make_image_embedder())
        shifty_outcome = "INDEXED"
    except BaseException as exc:  # noqa: BLE001
        shifty_outcome = f"{type(exc).__name__}:{exc}"
    g2 = shifty_index / "generations" / "g2"
    after_guard = subprocess_acquire(shifty_index / "generations" / "g1" / "writer.lock")
    shifty_probe = {
        "outcome": shifty_outcome,
        "guard_fired": shifty_outcome.startswith("RuntimeError:WRITER_LOCK_PATH_MISMATCH"),
        "g1_lock_released_after_guard": after_guard,
        "g2_state_created_before_guard": sorted(
            str(pth.relative_to(shifty_index)) for pth in g2.rglob("*")
        ) if g2.exists() else [],
        "note": "requires a duck-typed spec that violates the GenerationSpec type contract",
    }

    mismatches = [
        r for r in rows
        if r["index_inputs_lock_arg"] is not None
        and (r["textually_equal_derived_vs_index_inputs"] is False
             or r["textually_equal_derived_vs_generation"] is False)
    ]
    guard_fired = [r for r in rows if r["guard_fired"]]
    ok = not mismatches
    print(json.dumps({
        "attack": "lock_path_equivalence",
        "battery": rows,
        "escape_checks": escape_checks,
        "mismatch_count": len(mismatches),
        "guard_fired_count": len(guard_fired),
        "shifty_spec_probe": shifty_probe,
        "verdict": "EQUIVALENT_ALWAYS" if ok else "MISMATCH_FOUND",
    }, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
