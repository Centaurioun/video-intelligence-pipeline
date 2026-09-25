"""Attack 3: managed paths OUTSIDE the fixed six-name list (WAL/SHM/journal, ...).

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_missed.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

ROOT = Path("/tmp/falsify-rule3/missed")
CANDIDATES = [
    "index.sqlite-wal",
    "index.sqlite-shm",
    "index.sqlite-journal",
    "index.sqlite.tmp",
    "manifest.json.tmp",
    "vectors.f32.tmp",
    "writer.lock.tmp",
]


def build_case(base: Path, name: str, variant: str, site: str) -> Path:
    case = ROOT / f"{site}__{name}__{variant}"
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(base, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"
    ext.mkdir()
    target = ext / name
    if variant == "live-file":
        target.write_bytes(b"SENTINEL-EXTERNAL-BYTES\n")
    elif variant == "live-dir":
        target.mkdir()
        (target / "sentinel.txt").write_bytes(b"SENTINEL-EXTERNAL-BYTES\n")
    victim = gen / name
    if victim.is_symlink():
        victim.unlink()
    victim.symlink_to(target, target_is_directory=(variant == "live-dir"))
    return case


def run(site: str, name: str, variant: str) -> dict:
    case = build_case(BASE, name, variant, site)
    index_root = case / "index_root"
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"
    before_root = L.snapshot(index_root)
    before_ext = L.snapshot(ext)
    if site == "indexer":
        result = L.attempt_index_inputs(index_root, VIDEO, SPEC)
    else:
        result = L.attempt_open_or_create(index_root, SPEC)
    after_root = L.snapshot(index_root)
    after_ext = L.snapshot(ext)
    return {
        "site": site, "name": name, "variant": variant,
        "outcome": result[0], "token": L.token_of(result)[:200],
        "root_delta": L.diff_snapshots(before_root, after_root),
        "external_delta": L.diff_snapshots(before_ext, after_ext),
        "symlink_survived": (gen / name).is_symlink(),
        "external_after": L.snapshot(ext),
    }


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    honest = L.build_honest(Path("/tmp/falsify-rule3/missbase"))
    BASE = honest["index_root"]
    GEN_ID = honest["spec"].generation_id
    SPEC = honest["spec"]
    VIDEO = honest["video"]

    rows = []
    for site in ("indexer", "storage"):
        for name in CANDIDATES:
            for variant in ("live-file", "live-dir"):
                rows.append(run(site, name, variant))

    print(f"{'site':8} {'name':22} {'variant':10} {'outcome':9} {'extDelta':40} {'linkKept'}")
    print("-" * 110)
    for r in rows:
        e = ",".join(r["external_delta"]["created"] + r["external_delta"]["changed"]) or "-"
        print(f"{r['site']:8} {r['name']:22} {r['variant']:10} {r['outcome']:9} {e[:40]:40} "
              f"{r['symlink_survived']}")
    print()
    print("=== ESCAPES (external target CREATED or CHANGED) ===")
    esc = [r for r in rows if r["external_delta"]["created"] or r["external_delta"]["changed"]]
    for r in esc:
        print(f"  {r['site']:8} {r['name']:22} {r['variant']:10} outcome={r['outcome']}")
        print(f"      token={r['token']}")
        print(f"      external_delta={json.dumps(r['external_delta'])}")
        print(f"      external_after={json.dumps(r['external_after'], default=str)}")
        print(f"      root_delta={json.dumps(r['root_delta'])}")
    print(f"TOTAL_ESCAPES={len(esc)}")
    (Path("/tmp/falsify-rule3/missed_result.json")).write_text(
        json.dumps(rows, indent=2, default=str))
