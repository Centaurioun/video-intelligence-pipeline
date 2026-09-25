"""T1: SAME generation id / TWO fresh real OS processes.

Variants:
  A) bare storage.open_or_create_generation in both (no WriterLock)
  B) bare open, but process 2 released only after process 1 has published
     (deterministic loser; the DEF-4 "exactly empty tree diff" property)
  C) full lock discipline (WriterLock first, then open) -> typed CONCURRENT_WRITER

    PYTHONPATH=src:experiments .venv/bin/python p1_samegen.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    diff_snapshots,
    make_spec,
    run_one,
    run_race,
    snapshot,
)

ROOT = Path("/tmp/falsify-l2-concurrency")


def variant_a(round_index: int) -> dict:
    """Two processes, both bare, launched together on a fresh root."""
    root = Path(tempfile.mkdtemp(prefix=f"p1a-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    before = snapshot(root)
    run = run_race(root, [spec, spec], mode="open", tag="p1a")
    after = snapshot(root)
    return {
        "variant": "A-bare-race",
        "root": str(root),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "tree_diff": diff_snapshots(before, after),
        "n_success": len(run["succeeded"]),
        "exactly_one": len(run["succeeded"]) == 1,
    }


def variant_b(round_index: int) -> dict:
    """Deterministic loser: winner publishes first, loser process is fresh and
    its own exact tree diff must be EMPTY, including not creating
    index_root/generations itself."""
    root = Path(tempfile.mkdtemp(prefix=f"p1b-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    winner = run_one(root, spec, tag="p1b-win")
    before = snapshot(root)
    loser = run_one(root, spec, tag="p1b-lose")
    after = snapshot(root)
    diff = diff_snapshots(before, after)
    return {
        "variant": "B-deterministic-loser-bare",
        "root": str(root),
        "winner": {"ok": winner["result"].get("ok"), "rc": winner["returncode"]},
        "loser": {
            "ok": loser["result"].get("ok"),
            "error_type": loser["result"].get("error_type"),
            "error_message": loser["result"].get("error_message"),
            "rc": loser["returncode"],
        },
        "tree_diff": diff,
        "empty_tree_diff": not (diff["added"] or diff["removed"] or diff["changed"]),
    }


def variant_b_fresh_root(round_index: int) -> dict:
    """Same as B but the very first open is the loser's own id already present
    from a PRE-EXISTING published generation created by a different process."""
    root = Path(tempfile.mkdtemp(prefix=f"p1bf-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    run_one(root, spec, tag="p1bf-win")
    # remove the generations dir to test whether a loser RECREATES it
    gens = root / "generations"
    import shutil

    shutil.rmtree(gens)
    before = snapshot(root)
    loser = run_one(root, spec, tag="p1bf-lose")
    after = snapshot(root)
    diff = diff_snapshots(before, after)
    return {
        "variant": "B2-loser-with-generations-removed",
        "root": str(root),
        "loser": {
            "ok": loser["result"].get("ok"),
            "error_type": loser["result"].get("error_type"),
            "error_message": loser["result"].get("error_message"),
        },
        "tree_diff": diff,
        "generations_recreated": (root / "generations").exists(),
    }


def variant_c(round_index: int, n: int = 2) -> dict:
    """Full lock discipline: exactly one holds WriterLock, peers refuse typed."""
    root = Path(tempfile.mkdtemp(prefix=f"p1c-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    before = snapshot(root)
    run = run_race(root, [spec] * n, mode="inputs", tag="p1c")
    after = snapshot(root)
    types = sorted(
        r["type"] for r in run["refused"] if r["type"] is not None
    )
    return {
        "variant": f"C-writerlock-race-{n}w",
        "root": str(root),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "refusal_types": types,
        "tree_diff": diff_snapshots(before, after),
        "exactly_one": len(run["succeeded"]) == 1,
        "all_losers_typed_CONCURRENT_WRITER": all(
            r["message"] == "CONCURRENT_WRITER"
            or "CONCURRENT_WRITER" in (r["message"] or "")
            for r in run["refused"]
        ),
    }


def main() -> int:
    evidence = {"probe": "p1_samegen", "rounds": []}
    for round_index in (1, 2):
        record = {
            "round": round_index,
            "A": variant_a(round_index),
            "B": variant_b(round_index),
            "B2": variant_b_fresh_root(round_index),
            "C2": variant_c(round_index, 2),
            "C4": variant_c(round_index, 4),
        }
        evidence["rounds"].append(record)
        print(
            f"round {round_index}: A exactly_one={record['A']['exactly_one']} "
            f"B empty_diff={record['B']['empty_tree_diff']} "
            f"B2 recreated={record['B2']['generations_recreated']} "
            f"C2 one={record['C2']['exactly_one']} "
            f"C4 one={record['C4']['exactly_one']} "
            f"C4 typed={record['C4']['all_losers_typed_CONCURRENT_WRITER']}"
        )
    out = ROOT / "p1_samegen.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"evidence": str(out)}))
    for record in evidence["rounds"]:
        print("A", json.dumps({k: v for k, v in record["A"].items() if k != "tree_diff"})[:500])
        print("B", json.dumps(record["B"])[:700])
        print("B2", json.dumps(record["B2"])[:700])
        print("C2", json.dumps({k: v for k, v in record["C2"].items() if k != "tree_diff"})[:500])
        print("C4", json.dumps({k: v for k, v in record["C4"].items() if k != "tree_diff"})[:600])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
