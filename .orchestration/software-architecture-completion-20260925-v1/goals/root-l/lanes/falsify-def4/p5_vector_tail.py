#!/usr/bin/env python3
"""TARGET 5: vector-tail reconciliation (SQLite is authoritative).

Baseline: a generation with a REAL committed source (fake embedder, tiny
synthetic media).  Scenarios construct an excess tail / a short file / tampered
committed counts and verify the writer's repair or fail-closed behaviour, and
that committed data is never lost.

Run:
  PYTHONPATH=src:experiments .venv/bin/python p5_vector_tail.py
"""
from __future__ import annotations

import json
import shutil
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
    synth_video(media / "a.mp4", seconds=4.0)
    index_inputs(media, index_root, spec, make_image_embedder())
    gen = index_root / "generations" / spec.generation_id
    return index_root, media, spec, gen


def run_writer(index_root: Path, spec, tag: Path) -> dict:
    from persistent_local_index.indexer import index_inputs

    empty = tag / "empty-media"
    empty.mkdir(parents=True, exist_ok=True)
    try:
        index_inputs(empty, index_root, spec, make_image_embedder())
        return {"outcome": "INDEXED"}
    except Exception as exc:  # noqa: BLE001
        return {"outcome": type(exc).__name__, "message": str(exc)}


def tamper_committed(gen: Path, *, bytes_delta: int = 0, rows_delta: int = 0) -> None:
    con = sqlite3.connect(gen / "index.sqlite")
    try:
        con.execute(
            "UPDATE generation_state SET committed_vector_bytes = committed_vector_bytes + ?,"
            " committed_row_count = committed_row_count + ? WHERE singleton=1",
            (bytes_delta, rows_delta),
        )
        con.commit()
    finally:
        con.close()


def scenario(name: str, mutate, expect, *, tail_probe=True) -> dict:
    root = workdir(f"p5-{name}")
    index_root, media, spec, gen = setup(root)
    rows0, bytes0 = committed(gen / "index.sqlite")
    prefix0 = vector_prefix_hash(gen / "vectors.f32", bytes0)
    integrity0 = integrity_check(gen / "index.sqlite")
    mutate(gen)
    before_state = {
        "rows": committed(gen / "index.sqlite")[0],
        "committed_bytes": committed(gen / "index.sqlite")[1],
        "vectors_size": (gen / "vectors.f32").stat().st_size,
        "prefix_hash": vector_prefix_hash(gen / "vectors.f32", bytes0),
        "missing": not (gen / "vectors.f32").exists(),
    }
    outcome = run_writer(index_root, spec, root)
    rows1, bytes1 = committed(gen / "index.sqlite")
    rec = {
        "scenario": name,
        "baseline": {"rows": rows0, "bytes": bytes0, "prefix_hash": prefix0, "integrity": integrity0},
        "before_writer": before_state,
        "outcome": outcome,
        "after": {
            "rows": rows1,
            "committed_bytes": bytes1,
            "vectors_size": (gen / "vectors.f32").stat().st_size,
            "prefix_hash": vector_prefix_hash(gen / "vectors.f32", bytes0) if (gen / "vectors.f32").exists() else None,
            "integrity": integrity_check(gen / "index.sqlite"),
        },
    }
    rec["committed_rows_preserved"] = (rows1, bytes1) == (rows0, bytes0)
    rec["committed_prefix_byte_identical"] = (
        rec["after"]["prefix_hash"] == prefix0 and rec["after"]["prefix_hash"] is not None
    )
    rec["tail_truncated_to_committed"] = rec["after"]["vectors_size"] == bytes0
    rec["expected"] = expect
    rec["verdict"] = "AS_EXPECTED" if expect(rec, outcome) else "UNEXPECTED"
    return rec


def main() -> int:
    results = []

    # T5.1 excess tail, arbitrary misaligned length
    def m1(gen):
        with (gen / "vectors.f32").open("ab") as fh:
            fh.write(b"\xde\xad\xbe\xef" * 3086 + b"\x01")  # 12345 bytes
    results.append(
        scenario(
            "T5.1_excess_tail_12345B", m1,
            lambda r, o: o == {"outcome": "INDEXED"} and r["tail_truncated_to_committed"]
            and r["committed_prefix_byte_identical"] and r["after"]["integrity"] == "ok",
        )
    )

    # T5.2 excess tail that is an exact multiple of the row width (looks like a full row)
    def m2(gen):
        with (gen / "vectors.f32").open("ab") as fh:
            fh.write(b"\x11" * (2 * 768 * 4))
    results.append(
        scenario(
            "T5.2_excess_tail_two_exact_rows", m2,
            lambda r, o: o == {"outcome": "INDEXED"} and r["tail_truncated_to_committed"]
            and r["committed_prefix_byte_identical"],
        )
    )

    # T5.3 excess tail + stale-low manifest mirror -> both repaired
    def m3(gen):
        with (gen / "vectors.f32").open("ab") as fh:
            fh.write(b"\x22" * 5000)
        import json as _json

        p = gen / "manifest.json"
        payload = _json.loads(p.read_text())
        payload["committed_rows"] = 0
        p.write_text(_json.dumps(payload, indent=2) + "\n")
    results.append(
        scenario(
            "T5.3_tail_plus_low_mirror", m3,
            lambda r, o: o == {"outcome": "INDEXED"} and r["tail_truncated_to_committed"]
            and r["committed_prefix_byte_identical"],
        )
    )

    # T5.4 NEGATIVE/CONTROL: physical file SHORTER than committed -> must fail closed,
    # must NOT "repair" by shrinking the commit, committed rows must survive.
    def m4(gen):
        with (gen / "vectors.f32").open("r+b") as fh:
            fh.truncate(bytes0_minus(gen))
    results.append(
        scenario(
            "T5.4_short_vector_file", m4,
            lambda r, o: o.get("message", "").startswith("VECTOR_FILE_SHORTER_THAN_COMMITTED")
            and r["committed_rows_preserved"] and r["after"]["vectors_size"] != r["baseline"]["bytes"],
        )
    )

    # T5.5 tampered committed bytes not row aligned -> fail closed, vectors untouched
    def m5(gen):
        with (gen / "vectors.f32").open("ab") as fh:
            fh.write(b"\x33" * 999)
        tamper_committed(gen, bytes_delta=1)
    results.append(
        scenario(
            "T5.5_committed_bytes_not_row_aligned", m5,
            lambda r, o: o.get("message", "").startswith("COMMITTED_BYTES_NOT_ROW_ALIGNED"),
        )
    )

    # T5.6 committed rows/bytes disagree -> fail closed
    def m6(gen):
        tamper_committed(gen, rows_delta=3)
    results.append(
        scenario(
            "T5.6_committed_rows_bytes_disagree", m6,
            lambda r, o: o.get("message", "").startswith("COMMITTED_ROWS_BYTES_DISAGREE"),
        )
    )

    # T5.7 fail-closed ordering: excess tail + ahead mirror -> tail must NOT be
    # truncated before the fail-closed check (no mutation on a refused writer).
    def m7(gen):
        with (gen / "vectors.f32").open("ab") as fh:
            fh.write(b"\x44" * 4096)
        import json as _json

        p = gen / "manifest.json"
        payload = _json.loads(p.read_text())
        payload["committed_rows"] = payload["committed_rows"] + 9
        p.write_text(_json.dumps(payload, indent=2) + "\n")
    results.append(
        scenario(
            "T5.7_tail_plus_ahead_mirror_fails_closed", m7,
            lambda r, o: o.get("message", "").startswith("MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE")
            and r["before_writer"]["vectors_size"] == r["after"]["vectors_size"]
            and r["committed_rows_preserved"],
        )
    )

    ok = all(r["verdict"] == "AS_EXPECTED" for r in results)
    print(json.dumps({"target": 5, "scenarios": results, "verdict": "REPAIR_HOLDS" if ok else "DEFECT"}, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


def bytes0_minus(gen: Path) -> int:
    rows, b = committed(gen / "index.sqlite")
    return max(0, b - 1)


if __name__ == "__main__":
    raise SystemExit(main())
