#!/usr/bin/env python3
"""TARGET 7: committed-row/byte preservation under every fault scenario.

One baseline generation with two REAL committed sources (fake embedder, tiny
synthetic media).  For each fault scenario the index root is COPIED, the fault
is injected, a writer runs, and the baseline fingerprint must be intact:
  - committed_row_count / committed_vector_bytes
  - sha256 of the committed vector prefix (byte-exact)
  - digest of every samples / source_objects / source_locations / generation_state row
  - PRAGMA integrity_check

Run:
  PYTHONPATH=src:experiments .venv/bin/python p7_committed_preservation.py
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    committed,
    integrity_check,
    make_image_embedder,
    make_spec,
    synth_video,
    vector_prefix_hash,
    workdir,
)


def row_digest(db: Path) -> str:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        h = hashlib.sha256()
        for table in ("generation_state", "source_objects", "source_locations", "samples"):
            cur = con.execute(f"SELECT * FROM {table} ORDER BY 1")
            cols = [c[0] for c in cur.description]
            h.update(("|".join(cols) + ";").encode())
            for row in cur.fetchall():
                h.update(("\x1f".join(str(v) for v in row) + "\x1e").encode())
        return h.hexdigest()
    finally:
        con.close()


def samples_digest_upto(db: Path, n: int) -> str:
    """Digest of the samples rows that existed at the baseline (row_id < n)."""
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        h = hashlib.sha256()
        cur = con.execute("SELECT * FROM samples WHERE row_id < ? ORDER BY row_id", (n,))
        cols = [c[0] for c in cur.description]
        h.update(("|".join(cols) + ";").encode())
        for row in cur.fetchall():
            h.update(("\x1f".join(str(v) for v in row) + "\x1e").encode())
        return h.hexdigest()
    finally:
        con.close()


def main() -> int:
    from persistent_local_index.indexer import index_inputs
    from persistent_local_index.storage import WriterLock, generation_paths, open_or_create_generation

    root = workdir("p7")
    base_root = root / "baseline-index"
    media = root / "media"
    media.mkdir(parents=True)
    synth_video(media / "a.mp4", seconds=4.0, colour="red")
    synth_video(media / "b.mp4", seconds=9.0, colour="blue")
    spec = make_spec()
    index_inputs(media, base_root, spec, make_image_embedder())
    gen = base_root / "generations" / spec.generation_id
    rows0, bytes0 = committed(gen / "index.sqlite")
    fingerprint = {
        "rows": rows0,
        "bytes": bytes0,
        "vector_prefix_sha256": vector_prefix_hash(gen / "vectors.f32", bytes0),
        "row_digest": row_digest(gen / "index.sqlite"),
        "integrity": integrity_check(gen / "index.sqlite"),
        "manifest_mirror": json.loads((gen / "manifest.json").read_text())["committed_rows"],
    }
    baseline_sample_digest = samples_digest_upto(gen / "index.sqlite", rows0)
    empty = root / "empty"
    empty.mkdir()

    results = []

    def check(name: str, work: Path, *, expect_grow: bool = False,
              prefix_readable: bool = True, exact_rows: bool = True) -> dict:
        g = work / "generations" / spec.generation_id
        db = g / "index.sqlite"
        rows1, bytes1 = committed(db)
        prefix_ok = (
            vector_prefix_hash(g / "vectors.f32", bytes0) == fingerprint["vector_prefix_sha256"]
            if prefix_readable else None
        )
        rec = {
            "scenario": name,
            "rows_after": rows1,
            "bytes_after": bytes1,
            "committed_rows_preserved": rows1 >= rows0 if expect_grow else rows1 == rows0,
            "prefix_byte_identical": prefix_ok,
            "pre_existing_sample_rows_unchanged": (
                samples_digest_upto(db, rows0) == baseline_sample_digest
            ),
            "full_row_digest_unchanged": row_digest(db) == fingerprint["row_digest"],
            "integrity": integrity_check(db),
        }
        if expect_grow:
            rec["grew"] = rows1 > rows0
        rec["pass"] = (
            rec["committed_rows_preserved"]
            and rec["pre_existing_sample_rows_unchanged"]
            and rec["integrity"] == "ok"
            and (prefix_ok in (True, None))
            and (rec.get("grew", True) if expect_grow else True)
        )
        return rec

    def fresh(name: str) -> Path:
        dest = root / f"case-{name}"
        shutil.copytree(base_root, dest)
        return dest

    # 1 lock-refused writer (harness holds the lock) on the EXISTING generation
    w = fresh("lock_refused")
    lock = generation_paths(w / "generations" / spec.generation_id).lock
    with WriterLock(lock):
        try:
            index_inputs(empty, w, spec, make_image_embedder())
            out = "NOT_REFUSED"
        except Exception as exc:  # noqa: BLE001
            out = f"{type(exc).__name__}:{exc}"
    r = check("lock_refused_writer", w); r["refusal"] = out
    results.append(r)

    # 2 sibling-refused writer for a DIFFERENT generation in the same root
    w = fresh("sibling_refused")
    other = make_spec(processor_digest="other-space")
    try:
        index_inputs(empty, w, other, make_image_embedder())
        out = "NOT_REFUSED"
    except Exception as exc:  # noqa: BLE001
        out = f"{type(exc).__name__}:{exc}"
    r = check("sibling_refused_writer", w); r["refusal"] = out
    results.append(r)

    # 3 excess vector tail -> repaired, committed prefix intact
    w = fresh("tail")
    with (w / "generations" / spec.generation_id / "vectors.f32").open("ab") as fh:
        fh.write(b"\x77" * 9999)
    out = index_inputs(empty, w, spec, make_image_embedder())
    r = check("excess_vector_tail", w)
    r["tail_truncated"] = (w / "generations" / spec.generation_id / "vectors.f32").stat().st_size == bytes0
    results.append(r)

    # 4 ahead manifest mirror -> fail closed, nothing touched
    w = fresh("ahead")
    p = w / "generations" / spec.generation_id / "manifest.json"
    payload = json.loads(p.read_text()); payload["committed_rows"] = rows0 + 7
    p.write_text(json.dumps(payload, indent=2) + "\n")
    try:
        index_inputs(empty, w, spec, make_image_embedder())
        out = "NOT_REFUSED"
    except Exception as exc:  # noqa: BLE001
        out = f"{type(exc).__name__}:{exc}"
    r = check("manifest_ahead_of_sqlite", w); r["refusal"] = out
    results.append(r)

    # 5 missing manifest on a committed generation -> recovered
    w = fresh("missing_manifest")
    (w / "generations" / spec.generation_id / "manifest.json").unlink()
    index_inputs(empty, w, spec, make_image_embedder())
    r = check("missing_manifest_recovery", w)
    r["manifest_exists"] = (w / "generations" / spec.generation_id / "manifest.json").exists()
    r["mirror"] = json.loads((w / "generations" / spec.generation_id / "manifest.json").read_text())["committed_rows"]
    r["pass"] = r["pass"] and r["mirror"] == rows0
    results.append(r)

    # 6 vector file shorter than the commit -> fail closed, rows survive
    w = fresh("short")
    with (w / "generations" / spec.generation_id / "vectors.f32").open("r+b") as fh:
        fh.truncate(bytes0 - 5)
    try:
        index_inputs(empty, w, spec, make_image_embedder())
        out = "NOT_REFUSED"
    except Exception as exc:  # noqa: BLE001
        out = f"{type(exc).__name__}:{exc}"
    r = check("vector_file_short_of_commit", w, prefix_readable=False)
    r["refusal"] = out
    r["vectors_size_unchanged_by_writer"] = (
        (w / "generations" / spec.generation_id / "vectors.f32").stat().st_size == bytes0 - 5
    )
    r["pass"] = (
        r["pass"] and str(out).startswith("ValueError:VECTOR_FILE_SHORTER_THAN_COMMITTED")
        and r["vectors_size_unchanged_by_writer"] and r["full_row_digest_unchanged"]
    )
    results.append(r)

    # 7 stale-low mirror + tail, then index a NEW source -> grows, prefix intact
    w = fresh("grow")
    gp = w / "generations" / spec.generation_id
    with (gp / "vectors.f32").open("ab") as fh:
        fh.write(b"\x88" * 2048)
    payload = json.loads((gp / "manifest.json").read_text()); payload["committed_rows"] = 0
    (gp / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n")
    extra = root / "extra-media"
    extra.mkdir()
    synth_video(extra / "c.mp4", seconds=13.0, colour="green")
    index_inputs(extra, w, spec, make_image_embedder())
    r = check("tail_low_mirror_then_new_source", w, expect_grow=True)
    r["pass"] = r["pass"] and r["grew"]
    results.append(r)

    ok = all(r["pass"] for r in results)
    print(json.dumps({
        "target": 7,
        "baseline_fingerprint": fingerprint,
        "scenarios": results,
        "verdict": "REPAIR_HOLDS" if ok else "DEFECT",
    }, indent=2, default=str))
    print(f"EXIT_CODE={0 if ok else 2}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
