"""T5: the losing generation id must not be reopenable as a working generation.

Also documents what the refused caller leaves behind (WriterLock artifact).
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    make_space,
    make_spec,
    make_spec_with_id,
    run_one,
    run_race,
)

ROOT = Path("/tmp/falsify-l2-concurrency")


def probe_loser_refused_and_unusable(round_index: int, n: int) -> dict:
    """Run an n-writer distinct-id race, then try to OPEN every loser id."""
    root = Path(tempfile.mkdtemp(prefix=f"p5-n{n}-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    specs = [make_spec_with_id(f"p5-{n}-{i:02d}") for i in range(n)]
    for s in specs:
        (gens / s.generation_id).mkdir(parents=True, exist_ok=True)
    run = run_race(root, specs, mode="open", tag=f"p5-{n}")
    winner = run["succeeded"][0]
    losers = [s for s in specs if s.generation_id != winner]
    retries = []
    for s in losers:
        retry = run_one(root, s, tag=f"p5-retry-{s.generation_id}")
        d = root / "generations" / s.generation_id
        retries.append(
            {
                "generation_id": s.generation_id,
                "retry_ok": bool(retry["result"].get("ok")),
                "retry_error_type": retry["result"].get("error_type"),
                "retry_error_message": retry["result"].get("error_message"),
                "manifest_present": (d / "manifest.json").is_file(),
                "db_present": (d / "index.sqlite").is_file(),
                "vectors_present": (d / "vectors.f32").is_file(),
                "thumbs_present": (d / "thumbs").is_dir(),
                "staging_present": (d / "staging").is_dir(),
                "dir_entries": sorted(p.name for p in d.iterdir()) if d.is_dir() else [],
            }
        )
    # a lost id must not appear in ANY generation_state row
    import sqlite3

    ids_in_state = []
    for d in gens.iterdir():
        db = d / "index.sqlite"
        if not db.is_file():
            continue
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            try:
                ids_in_state += [
                    r[0] for r in con.execute("SELECT generation_id FROM generation_state")
                ]
            except sqlite3.Error:
                pass
        finally:
            con.close()
    return {
        "probe": f"loser-unusable-{n}w",
        "root": str(root),
        "winner": winner,
        "loser_ids_retried": [s.generation_id for s in losers],
        "retries": retries,
        "generation_ids_in_any_state_row": ids_in_state,
        "loser_never_in_state": all(
            s.generation_id not in ids_in_state for s in losers
        ),
        "all_retries_refused": all(not r["retry_ok"] for r in retries),
        "no_loser_manifest_db_vectors": all(
            not (r["manifest_present"] or r["db_present"] or r["vectors_present"])
            for r in retries
        ),
    }


def probe_loser_after_winner_removed(round_index: int) -> dict:
    """When the ONLY published generation is removed, the previously refused id
    must become publishable (root is no longer pinned)."""
    root = Path(tempfile.mkdtemp(prefix=f"p5-clear-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    s1 = make_spec_with_id("first-id")
    s2 = make_spec_with_id("second-id")
    for s in (s1, s2):
        (gens / s.generation_id).mkdir(parents=True, exist_ok=True)
    run = run_race(root, [s1, s2], mode="open", tag="p5-clear")
    winner = run["succeeded"][0]
    loser = s2 if winner == s1.generation_id else s1
    shutil.rmtree(root / "generations" / winner)
    retry = run_one(root, loser, tag="p5-clear-retry")
    return {
        "probe": "loser-publishable-after-winner-removed",
        "root": str(root),
        "winner": winner,
        "loser": loser.generation_id,
        "retry_ok": bool(retry["result"].get("ok")),
        "retry_error": retry["result"].get("error_message"),
        "loser_manifest": (
            root / "generations" / loser.generation_id / "manifest.json"
        ).is_file(),
    }


def probe_roommate_absent_manifest_case(round_index: int) -> dict:
    """A generation dir left with ONLY writer.lock (no manifest/db) must not
    block a different id: the sibling scan skips manifest-less dirs."""
    root = Path(tempfile.mkdtemp(prefix=f"p5-empty-r{round_index}-", dir=str(ROOT)))
    gens = root / "generations"
    gens.mkdir(parents=True, exist_ok=True)
    orphan = gens / "orphan-empty"
    orphan.mkdir()
    (orphan / "writer.lock").touch()
    (orphan / "vectors.f32").write_bytes(b"")  # partial tree, no manifest
    spec = make_spec()
    r = run_one(root, spec, tag="p5-empty")
    return {
        "probe": "manifest-less-sibling-does-not-block",
        "root": str(root),
        "ok": bool(r["result"].get("ok")),
        "error": r["result"].get("error_message"),
        "orphan_still_there": orphan.exists(),
    }


def main() -> int:
    evidence = {"probe": "p5_loser", "rounds": []}
    for round_index in (1, 2):
        record = {
            "round": round_index,
            "two_writer": probe_loser_refused_and_unusable(round_index, 2),
            "four_writer": probe_loser_refused_and_unusable(round_index, 4),
            "after_winner_removed": probe_loser_after_winner_removed(round_index),
            "manifest_less_sibling": probe_roommate_absent_manifest_case(round_index),
        }
        evidence["rounds"].append(record)
        for key, val in record.items():
            if key == "round":
                continue
            print(key, json.dumps(val)[:800])
        print("---")
    out = ROOT / "p5_loser.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"evidence": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
