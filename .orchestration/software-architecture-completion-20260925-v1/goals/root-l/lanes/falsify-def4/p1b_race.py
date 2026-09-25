#!/usr/bin/env python3
"""TARGET 1 (method B): N OS processes race a BRAND-NEW generation SIMULTANEOUSLY.

Amplified rounds (attribution): the process that wins the flock sleeps 0.7 s
*inside* open_or_create_generation (i.e. after the lock is held, before any
generation state is created).  That freezes the tree for the whole duration of
every loser's attempt, so each loser's own before/after snapshot diff is
unambiguous attribution: any change would have to be the loser's.

Natural rounds (mutual exclusion, no instrumentation): 8 processes released by
a gate file, 5 rounds.  Winners are classified by recorded attempt intervals; a
round is a violation only if two winners' attempt intervals OVERLAP (flock must
make that impossible).  A late winner that observed the previous winner's
committed state is a legitimate sequential resume and is recorded as such.

Expected (repair holds): at most one overlapping winner; every loser fails with
CONCURRENT_WRITER and (amplified) mutates nothing; only the winner creates
manifest.json/index.sqlite/vectors.f32/thumbs/staging and the single
generation_state row.

Run:
  PYTHONPATH=src:experiments .venv/bin/python p1b_race.py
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


def child(index_root: str, media: str, gate: str, out: str, sleep_s: str) -> int:
    from persistent_local_index.indexer import index_inputs

    from _common import make_image_embedder, make_spec

    delay = float(sleep_s)
    if delay > 0:
        import persistent_local_index.indexer as ix

        real = ix.open_or_create_generation

        def slow(*a, **k):
            time.sleep(delay)
            return real(*a, **k)

        ix.open_or_create_generation = slow

    while not Path(gate).exists():
        time.sleep(0.0005)

    t_attempt = time.time()
    before = snapshot(Path(index_root))
    saw_manifest_before = (Path(index_root) / "generations" / make_spec().generation_id / "manifest.json").exists()
    try:
        summary = index_inputs(
            Path(media), Path(index_root), make_spec(), make_image_embedder()
        )
        outcome = {"outcome": "INDEXED", "indexed": summary.indexed}
    except Exception as exc:  # noqa: BLE001
        outcome = {"outcome": type(exc).__name__, "message": str(exc)}
    t_end = time.time()
    after = snapshot(Path(index_root))
    Path(out).write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "t_attempt": t_attempt,
                "t_end": t_end,
                "saw_manifest_before": saw_manifest_before,
                "outcome": outcome,
                "winner_claimed": outcome.get("outcome") == "INDEXED",
                "own_diff": diff_snapshots(before, after),
                "tree_at_end": sorted(after),
            }
        )
    )
    return 0


def run_round(parent: Path, n: int, delay: float, round_id: str) -> dict:
    root = parent / f"round-{round_id}"
    index_root = root / "index"
    media = root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    gate = root / "GO"
    results_dir = root / "results"
    results_dir.mkdir()
    procs = []
    env = {"PYTHONPATH": "src:experiments", "PATH": "/usr/bin:/bin:/opt/homebrew/bin"}
    for i in range(n):
        out = results_dir / f"child{i}.json"
        procs.append(
            subprocess.Popen(
                [
                    sys.executable, str(Path(__file__).resolve()),
                    "--child", str(index_root), str(media), str(gate), str(out), str(delay),
                ],
                cwd=str(Path(__file__).resolve().parent),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        )
    time.sleep(0.4)  # let every child reach the gate
    gate.touch()
    rcs = [p.wait() for p in procs]
    stderrs = [(p.stderr.read() if p.stderr else "")[-400:] for p in procs]
    children = []
    for i in range(n):
        f = results_dir / f"child{i}.json"
        if f.exists():
            children.append(json.loads(f.read_text()))
        else:
            children.append(
                {
                    "pid": None,
                    "outcome": {"outcome": "HARNESS_NO_RESULT", "message": stderrs[i]},
                    "winner_claimed": False,
                    "own_diff": None,
                    "tree_at_end": [],
                    "no_result": True,
                    "saw_manifest_before": None,
                    "t_attempt": None,
                    "t_end": None,
                }
            )

    generation_root = index_root / "generations" / spec.generation_id
    tree = snapshot(index_root)
    winners = [c for c in children if c["winner_claimed"]]
    losers = [c for c in children if not c["winner_claimed"]]
    overlapping = []
    for i in range(len(winners)):
        for j in range(i + 1, len(winners)):
            a, b = winners[i], winners[j]
            if a["t_attempt"] < b["t_end"] and b["t_attempt"] < a["t_end"]:
                overlapping.append([a["pid"], b["pid"]])
    return {
        "round": round_id,
        "n": n,
        "amplified_delay_s": delay,
        "child_rcs": rcs,
        "winner_count": len(winners),
        "winners": [
            {
                "pid": w["pid"],
                "saw_manifest_before": w["saw_manifest_before"],
                "t_attempt": w["t_attempt"],
                "t_end": w["t_end"],
            }
            for w in winners
        ],
        "overlapping_winner_pairs": overlapping,
        "losers": [
            {
                "pid": l["pid"],
                "outcome": l["outcome"],
                "own_diff": l["own_diff"],
                "own_diff_empty": l["own_diff"] == {"added": {}, "removed": [], "changed": {}},
            }
            for l in losers
        ],
        "loser_own_diffs_all_empty": all(
            l["own_diff"] == {"added": {}, "removed": [], "changed": {}} for l in losers
        ),
        "files_after": sorted(k for k, v in tree.items() if v.get("kind") == "file"),
        "forbidden_present": {
            name: (generation_root / name).exists()
            for name in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging")
        },
        "sqlite_report": db_report(generation_root / "index.sqlite"),
    }


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        return child(*sys.argv[2:])

    parent = workdir("p1b-race")
    amplified = [run_round(parent, 2, 0.7, f"amp-{i}") for i in (1, 2)]
    natural = [run_round(parent, 8, 0.0, f"nat-{i}") for i in (1, 2, 3, 4, 5)]

    def losers_are_refusals(r: dict) -> bool:
        return all(
            l["outcome"].get("message") == "CONCURRENT_WRITER" and not l.get("no_result")
            for l in r["losers"]
        )

    amp_ok = all(
        r["winner_count"] == 1
        and losers_are_refusals(r)
        and all(r["forbidden_present"].values())
        and len(r["sqlite_report"].get("generation_state") or []) == 1
        for r in amplified
    )
    nat_ok = all(
        r["overlapping_winner_pairs"] == []
        and losers_are_refusals(r)
        and all(r["forbidden_present"].values())
        and len(r["sqlite_report"].get("generation_state") or []) == 1
        for r in natural
    )
    ok = amp_ok and nat_ok
    payload = {
        "target": 1,
        "method": "B_simultaneous_multiprocess_race",
        "amplified_rounds": amplified,
        "natural_rounds": natural,
        "amp_ok": amp_ok,
        "nat_ok": nat_ok,
        "verdict": "REPAIR_HOLDS" if ok else "DEFECT",
    }
    print(json.dumps(payload, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
