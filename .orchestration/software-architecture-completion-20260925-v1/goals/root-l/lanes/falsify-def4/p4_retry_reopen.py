#!/usr/bin/env python3
"""TARGET 4: retry / reopen after a refusal (3 sequential refusal->success cycles).

For every cycle: hold the lock (refused writer on an EXISTING generation whose
state must not be mutated), release, then run the legitimate writer and verify
complete, non-duplicated, self-consistent state.

Run:
  PYTHONPATH=src:experiments .venv/bin/python p4_retry_reopen.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    db_report,
    diff_snapshots,
    integrity_check,
    make_image_embedder,
    make_spec,
    snapshot,
    synth_video,
    workdir,
)


def counts(db: Path) -> dict:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT committed_row_count, committed_vector_bytes FROM generation_state WHERE singleton=1"
        ).fetchone()
        samples = con.execute("SELECT COUNT(*), COUNT(DISTINCT row_id), COALESCE(MAX(row_id),-1) FROM samples").fetchone()
        active = con.execute("SELECT COUNT(*) FROM samples WHERE active=1").fetchone()[0]
        return {
            "committed_rows": int(rows[0]),
            "committed_bytes": int(rows[1]),
            "sample_rows": int(samples[0]),
            "distinct_row_ids": int(samples[1]),
            "max_row_id": int(samples[2]),
            "active_rows": int(active),
        }
    finally:
        con.close()


def main() -> int:
    from persistent_local_index.indexer import index_inputs
    from persistent_local_index.model_space import load_manifest
    from persistent_local_index.storage import WriterLock, generation_paths

    root = workdir("p4")
    index_root = root / "index"
    spec = make_spec()
    gen = index_root / "generations" / spec.generation_id
    lock = generation_paths(gen).lock

    videos = [synth_video(root / "src" / f"{c}.mp4", seconds=4.0, colour=c) for c in ("red", "blue", "green")]
    media_sets = []
    for i in range(1, 4):
        d = root / f"media{i}"
        d.mkdir()
        for v in videos[:i]:
            (d / v.name).write_bytes(v.read_bytes())
        media_sets.append(d)

    cycles = []
    for i, media in enumerate(media_sets, start=1):
        # --- refused writer on the EXISTING generation must not mutate it ----
        rejected_mutation = None
        with WriterLock(lock):
            before = snapshot(index_root)
            try:
                index_inputs(media, index_root, spec, make_image_embedder())
                refused = "NOT_REFUSED"
            except Exception as exc:  # noqa: BLE001
                refused = f"{type(exc).__name__}:{exc}"
            after = snapshot(index_root)
            rejected_mutation = diff_snapshots(before, after)

        # --- legitimate writer after the holder releases ---------------------
        summary = index_inputs(media, index_root, spec, make_image_embedder())
        c = counts(gen / "index.sqlite")
        mirror = int(load_manifest(gen / "manifest.json")["committed_rows"])
        cycles.append(
            {
                "cycle": i,
                "refusal": refused,
                "refused_writer_mutation": rejected_mutation,
                "summary": {
                    "indexed": summary.indexed, "skipped": summary.skipped,
                    "reused": summary.reused, "failed": summary.failed,
                },
                "counts": c,
                "manifest_mirror": mirror,
                "vectors_size": (gen / "vectors.f32").stat().st_size,
                "integrity": integrity_check(gen / "index.sqlite"),
                "consistent": (
                    c["committed_rows"] == c["sample_rows"] == c["distinct_row_ids"]
                    and c["max_row_id"] + 1 == c["committed_rows"]
                    and c["committed_bytes"] == c["committed_rows"] * 768 * 4
                    and (gen / "vectors.f32").stat().st_size == c["committed_bytes"]
                    and mirror == c["committed_rows"]
                ),
            }
        )

    ok = all(
        c["refusal"] == "RuntimeError:CONCURRENT_WRITER"
        and c["refused_writer_mutation"] == {"added": {}, "removed": [], "changed": {}}
        and c["consistent"]
        and c["integrity"] == "ok"
        for c in cycles
    )
    rows = [c["counts"]["committed_rows"] for c in cycles]
    print(json.dumps({
        "target": 4,
        "cycles": cycles,
        "committed_rows_progression": rows,
        "no_duplicate_rows": all(
            c["counts"]["sample_rows"] == c["counts"]["distinct_row_ids"] for c in cycles
        ),
        "verdict": "REPAIR_HOLDS" if ok else "DEFECT",
    }, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
