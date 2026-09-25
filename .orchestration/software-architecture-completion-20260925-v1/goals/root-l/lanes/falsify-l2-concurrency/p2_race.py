"""T2: DIFFERENT generation ids on the SAME index root -> exactly one publisher.

Runs the synchronized race many times (12 x 2-writer + 4 x 4-writer), plus a
forced-window variant that freezes the winner inside the root-lock window.
No assertion is made about WHICH id wins.

    PYTHONPATH=src:experiments .venv/bin/python p2_race.py
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    identity_report,
    make_space,
    make_spec,
    make_spec_with_id,
    run_race,
)

ROOT = Path("/tmp/falsify-l2-concurrency")

def distinct_specs(n: int):
    """n specs that differ ONLY by generation_id (same semantic space)."""
    space = make_space()
    return [make_spec_with_id(f"gen-{i:02d}", space=space) for i in range(n)]


def distinct_spaces(n: int):
    """n specs with DIFFERENT semantic spaces (and ids)."""
    out = []
    for i in range(n):
        space = make_space(weights_sha256=f"{i:064x}")
        out.append(make_spec_with_id(f"space-{i:02d}", space=space))
    return out


def evaluate(run: dict, specs) -> dict:
    return run


def one_race(tag: str, specs, *, pause: float = 0.0, timeout: float = 60.0,
             prelock: bool = False) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"{tag}-", dir=str(ROOT)))
    # pre-create every generation WriterLock so the race reaches the root lock
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    for spec in specs:
        (gens / spec.generation_id).mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    run = run_race(
        root,
        specs,
        mode="open",
        pause_seconds=pause,
        timeout=timeout,
        tag=tag,
        prelock=prelock,
        pause_at="prelock" if prelock else "sibling",
    )
    elapsed = time.monotonic() - start
    report = identity_report(root)
    dirs = report["generation_dirs"]
    published = [
        d
        for d, e in report["generations"].items()
        if e.get("manifest") is not None
    ]
    usable = [
        d
        for d, e in report["generations"].items()
        if e.get("manifest") is not None
        and e.get("index.sqlite")
        and e.get("generation_state")
    ]
    empty_dirs = [
        d
        for d in dirs
        if report["generations"][d].get("manifest") is None
    ]
    record = {
        "tag": tag,
        "root": str(root),
        "pause": pause,
        "prelock_engaged": run.get("prelock_engaged", False),
        "elapsed": round(elapsed, 3),
        "succeeded": run["succeeded"],
        "refused": run["refused"],
        "timeouts": run["timeouts"],
        "published_manifests": published,
        "usable_generations": usable,
        "generation_dirs": dirs,
        "empty_generation_dirs": empty_dirs,
        "n_manifests": len(published),
        "n_success": len(run["succeeded"]),
    }
    # Every race must end with exactly one publisher.  A forced-window run
    # additionally guarantees the win belongs to the frozen writer (the peers
    # must have already failed/timed out), so its refusal count may be lower.
    record["verdict_ok"] = (
        len(run["succeeded"]) == 1
        and len(published) == 1
        and len(run["timeouts"]) == 0
    )
    # a loser must never own a manifest/db/vectors/thumbs/staging or state row
    record["loser_artifacts"] = {}
    for spec in specs:
        if spec.generation_id in published:
            continue
        d = root / "generations" / spec.generation_id
        record["loser_artifacts"][spec.generation_id] = {
            "dir_exists": d.exists(),
            "manifest": (d / "manifest.json").exists(),
            "index.sqlite": (d / "index.sqlite").exists(),
            "vectors.f32": (d / "vectors.f32").exists(),
            "thumbs": (d / "thumbs").exists(),
            "staging": (d / "staging").exists(),
            "writer.lock": (d / "writer.lock").exists(),
            "state_row": any(
                e.get("generation_state")
                for e in report["generations"].values()
                if e.get("manifest") is None
            ),
        }
        # precise: does the LOSING id appear in any generation_state row?
        rows = []
        for d2, e in report["generations"].items():
            for row in e.get("generation_state") or []:
                rows.append(row)
        record["loser_artifacts"][spec.generation_id]["state_row_for_losing_id"] = any(
            spec.generation_id in row for row in rows
        )
    return record


def main() -> int:
    evidence: dict = {"probe": "p2_race", "runs": [], "rounds": 2}
    all_ok = True
    for round_index in (1, 2):
        round_records = []
        # 12 x 2-writer, distinct ids + distinct spaces
        for i in range(6):
            round_records.append(one_race(f"r{round_index}-distinctid-{i}", distinct_specs(2)))
            round_records.append(one_race(f"r{round_index}-distinctspace-{i}", distinct_spaces(2)))
        # 4 x 4-writer
        for i in range(2):
            round_records.append(one_race(f"r{round_index}-4w-id-{i}", distinct_specs(4)))
            round_records.append(one_race(f"r{round_index}-4w-space-{i}", distinct_spaces(4)))
        # forced window: the winner is frozen inside the root-lock window
        for i in range(2):
            round_records.append(
                one_race(f"r{round_index}-forced-{i}", distinct_spaces(2), pause=1.5)
            )
        # same-id 2-writer (resume path, not sibling path)
        for i in range(2):
            s = make_spec()
            round_records.append(one_race(f"r{round_index}-sameid-{i}", [s, s]))
        # pre-lock window: BOTH writers pass the unlocked manifest check before
        # either enters the root lock -> maximum TOCTOU pressure.
        # NOTE: pause must be > 0 for the worker to install the prelock patch;
        # the parent releases both writers only after BOTH have arrived.
        for i in range(2):
            round_records.append(
                one_race(
                    f"r{round_index}-prelock-{i}",
                    distinct_spaces(2),
                    pause=0.001,
                    prelock=True,
                )
            )
        evidence["runs"].append({"round": round_index, "records": round_records})
        bad = [
            r
            for r in round_records
            if r["n_manifests"] != 1
            or r["timeouts"]
            or (r["n_success"] != 1 and "sameid" not in r["tag"])
        ]
        if bad:
            all_ok = False
        print(
            f"round {round_index}: {len(round_records)} races, "
            f"bad={len(bad)}, manifests!=1 "
            f"{sum(1 for r in round_records if r['n_manifests'] != 1)}"
        )
    evidence["all_ok"] = all_ok
    out = ROOT / "p2_race.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"all_ok": all_ok, "evidence": str(out)}))
    # compact console summary
    for entry in evidence["runs"]:
        for r in entry["records"]:
            if not r["verdict_ok"] or r["loser_artifacts"]:
                print("SUSPECT", json.dumps(r)[:900])
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
