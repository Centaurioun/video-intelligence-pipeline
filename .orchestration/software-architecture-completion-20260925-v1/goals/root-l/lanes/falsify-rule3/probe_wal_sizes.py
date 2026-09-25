"""Attack 3b: does SQLite's incidental WAL/SHM refusal depend on the ATTACKER's
external file size/header?  If yes, rule 3 is not what stops the write.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_wal_sizes.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

ROOT = Path("/tmp/falsify-rule3/walsize")
SIZES = [0, 24, 32, 4096, 4120, 8192, 32768, 32792, 41200, 65536, 102400]


def run(site: str, name: str, size: int, filler: bytes = b"\x00") -> dict:
    case = ROOT / f"{site}__{name}__{size}"
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(BASE, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"
    ext.mkdir()
    target = ext / name
    payload = (b"SENTINEL-EXTERNAL-BYTES\n" * ((size // 24) + 1))[:size] if filler == b"S" else filler * size
    target.write_bytes(payload)
    before = L.snapshot(ext)
    victim = gen / name
    if victim.is_symlink():
        victim.unlink()
    victim.symlink_to(target)
    if site == "indexer":
        result = L.attempt_index_inputs(index_root, VIDEO, SPEC)
    else:
        result = L.attempt_open_or_create(index_root, SPEC)
    after = L.snapshot(ext)
    return {
        "site": site, "name": name, "size": size,
        "outcome": result[0], "token": L.token_of(result)[:120],
        "external_delta": L.diff_snapshots(before, after),
        "external_size_after": (target.stat().st_size if target.exists() else None),
        "symlink_survived": victim.is_symlink(),
    }


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    honest = L.build_honest(Path("/tmp/falsify-rule3/walbase"))
    BASE = honest["index_root"]
    GEN_ID = honest["spec"].generation_id
    SPEC = honest["spec"]
    VIDEO = honest["video"]

    rows = []
    for name in ("index.sqlite-wal", "index.sqlite-shm", "index.sqlite-journal"):
        for size in SIZES:
            for site in ("storage", "indexer"):
                rows.append(run(site, name, size))
    for r in rows:
        ed = r["external_delta"]
        flag = "ESCAPE" if (ed["created"] or ed["changed"]) else "no-delta"
        print(f"{r['site']:8} {r['name']:20} size={r['size']:7} {r['outcome']:8} "
              f"after={str(r['external_size_after']):8} {flag:8} "
              f"{r['token'][:60]}")
    esc = [r for r in rows if r["external_delta"]["created"] or r["external_delta"]["changed"]]
    print()
    print("TOTAL_ESCAPES:", len(esc))
    for r in esc:
        print("  ESCAPE:", r["site"], r["name"], r["size"], r["external_delta"])
    (Path("/tmp/falsify-rule3/walsize_result.json")).write_text(
        json.dumps(rows, indent=2, default=str))
