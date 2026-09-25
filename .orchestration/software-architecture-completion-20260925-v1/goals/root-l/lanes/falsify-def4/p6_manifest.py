#!/usr/bin/env python3
"""TARGET 6: manifest mirror recovery (stale-low vs ahead vs missing).

Run:
  PYTHONPATH=src:experiments .venv/bin/python p6_manifest.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    committed,
    db_report,
    integrity_check,
    make_image_embedder,
    make_spec,
    manifest_mirror,
    synth_video,
    vector_prefix_hash,
    workdir,
)


def setup(root: Path):
    from persistent_local_index.indexer import index_inputs

    index_root = root / "index"
    spec = make_spec()
    media = root / "media"
    media.mkdir(parents=True)
    synth_video(media / "a.mp4", seconds=4.0, colour="red")
    synth_video(media / "b.mp4", seconds=8.0, colour="blue")
    summary = index_inputs(media, index_root, spec, make_image_embedder())
    gen = index_root / "generations" / spec.generation_id
    empty = root / "empty"
    empty.mkdir()
    return index_root, empty, spec, gen, summary


def set_mirror(gen: Path, value: int) -> None:
    p = gen / "manifest.json"
    payload = json.loads(p.read_text())
    payload["committed_rows"] = value
    p.write_text(json.dumps(payload, indent=2) + "\n")


def run_writer(index_root: Path, spec, media: Path) -> dict:
    from persistent_local_index.indexer import index_inputs

    try:
        s = index_inputs(media, index_root, spec, make_image_embedder())
        return {"outcome": "INDEXED", "indexed": s.indexed, "skipped": s.skipped}
    except Exception as exc:  # noqa: BLE001
        return {"outcome": type(exc).__name__, "message": str(exc)}


def main() -> int:
    out: dict[str, object] = {}

    # ---- T6.1 stale-LOW mirror: tolerated and repaired -------------------
    root = workdir("p6-t1")
    index_root, empty, spec, gen, summary = setup(root)
    rows0, bytes0 = committed(gen / "index.sqlite")
    prefix0 = vector_prefix_hash(gen / "vectors.f32", bytes0)
    set_mirror(gen, 0)
    before = {"rows": rows0, "bytes": bytes0, "mirror": manifest_mirror(gen / "manifest.json")}
    outcome = run_writer(index_root, spec, empty)
    out["T6.1_stale_low_mirror"] = {
        "baseline": before,
        "source_rows_indexed": rows0,
        "outcome": outcome,
        "mirror_after": manifest_mirror(gen / "manifest.json"),
        "rows_after": committed(gen / "index.sqlite"),
        "vectors_prefix_unchanged": vector_prefix_hash(gen / "vectors.f32", bytes0) == prefix0,
        "integrity": integrity_check(gen / "index.sqlite"),
    }

    # ---- T6.2 AHEAD mirror: must fail closed and mutate NOTHING ----------
    root = workdir("p6-t2")
    index_root, empty, spec, gen, summary = setup(root)
    rows0, bytes0 = committed(gen / "index.sqlite")
    prefix0 = vector_prefix_hash(gen / "vectors.f32", bytes0)
    with (gen / "vectors.f32").open("ab") as fh:
        fh.write(b"\x55" * 2048)
    set_mirror(gen, rows0 + 5)
    v_before = (gen / "vectors.f32").stat().st_size
    m_before = (gen / "manifest.json").read_bytes()
    outcome = run_writer(index_root, spec, empty)
    out["T6.2_ahead_mirror"] = {
        "baseline": {"rows": rows0, "bytes": bytes0, "mirror": rows0 + 5},
        "outcome": outcome,
        "rows_after": committed(gen / "index.sqlite"),
        "vectors_size_unchanged": (gen / "vectors.f32").stat().st_size == v_before,
        "manifest_bytes_unchanged": (gen / "manifest.json").read_bytes() == m_before,
        "vectors_prefix_unchanged": vector_prefix_hash(gen / "vectors.f32", bytes0) == prefix0,
        "integrity": integrity_check(gen / "index.sqlite"),
        # recoverability: restore the mirror -> writer must succeed again
        "recovered_after_mirror_fix": None,
    }
    set_mirror(gen, rows0)
    out["T6.2_ahead_mirror"]["recovered_after_mirror_fix"] = run_writer(index_root, spec, empty)

    # ---- T6.3 missing manifest on a committed generation ----------------
    root = workdir("p6-t3")
    index_root, empty, spec, gen, summary = setup(root)
    rows0, bytes0 = committed(gen / "index.sqlite")
    prefix0 = vector_prefix_hash(gen / "vectors.f32", bytes0)
    (gen / "manifest.json").unlink()
    outcome = run_writer(index_root, spec, empty)
    out["T6.3_missing_manifest_recovered"] = {
        "baseline": {"rows": rows0, "bytes": bytes0},
        "outcome": outcome,
        "manifest_exists_after": (gen / "manifest.json").exists(),
        "mirror_after": manifest_mirror(gen / "manifest.json"),
        "rows_after": committed(gen / "index.sqlite"),
        "committed_rows_preserved": committed(gen / "index.sqlite") == (rows0, bytes0),
        "vectors_prefix_unchanged": vector_prefix_hash(gen / "vectors.f32", bytes0) == prefix0,
        "integrity": integrity_check(gen / "index.sqlite"),
    }

    # ---- T6.4 a manifest refresh must NEVER write ahead of SQLite -------
    root = workdir("p6-t4")
    index_root, empty, spec, gen, summary = setup(root)
    (gen / "manifest.json").unlink()  # force a manifest (re)write path
    run_writer(index_root, spec, empty)
    rows1, _ = committed(gen / "index.sqlite")
    out["T6.4_mirror_never_ahead"] = {
        "sqlite_rows": rows1,
        "mirror": manifest_mirror(gen / "manifest.json"),
        "mirror_le_sqlite": manifest_mirror(gen / "manifest.json") <= rows1,
        "mirror_eq_sqlite": manifest_mirror(gen / "manifest.json") == rows1,
    }

    # ---- T6.5 committed rows survive an intervening FAILED writer -------
    root = workdir("p6-t5")
    index_root, empty, spec, gen, summary = setup(root)
    rows0, bytes0 = committed(gen / "index.sqlite")
    prefix0 = vector_prefix_hash(gen / "vectors.f32", bytes0)
    set_mirror(gen, rows0 + 999)  # ahead -> writer fails closed
    failed = run_writer(index_root, spec, empty)
    set_mirror(gen, rows0)
    recovered = run_writer(index_root, spec, empty)
    c = db_report(gen / "index.sqlite")
    out["T6.5_rows_survive_failed_writer"] = {
        "failed_writer": failed,
        "recovered_writer": recovered,
        "rows_recovered": committed(gen / "index.sqlite"),
        "rows_preserved": committed(gen / "index.sqlite") == (rows0, bytes0),
        "vectors_prefix_unchanged": vector_prefix_hash(gen / "vectors.f32", bytes0) == prefix0,
        "generation_state": c["generation_state"],
        "tables": c["tables"],
        "integrity": integrity_check(gen / "index.sqlite"),
    }

    ok = (
        out["T6.1_stale_low_mirror"]["mirror_after"] == rows0
        and out["T6.1_stale_low_mirror"]["rows_after"] == (rows0, bytes0)
        and out["T6.1_stale_low_mirror"]["vectors_prefix_unchanged"]
        and out["T6.2_ahead_mirror"]["outcome"]["message"].startswith("MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE")
        and out["T6.2_ahead_mirror"]["vectors_size_unchanged"]
        and out["T6.2_ahead_mirror"]["manifest_bytes_unchanged"]
        and out["T6.2_ahead_mirror"]["recovered_after_mirror_fix"]["outcome"] == "INDEXED"
        and out["T6.3_missing_manifest_recovered"]["committed_rows_preserved"]
        and out["T6.3_missing_manifest_recovered"]["mirror_after"] == rows0
        and out["T6.4_mirror_never_ahead"]["mirror_eq_sqlite"]
        and out["T6.5_rows_survive_failed_writer"]["rows_preserved"]
        and out["T6.5_rows_survive_failed_writer"]["vectors_prefix_unchanged"]
    )
    print(json.dumps({"target": 6, "scenarios": out, "verdict": "REPAIR_HOLDS" if ok else "DEFECT"}, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
