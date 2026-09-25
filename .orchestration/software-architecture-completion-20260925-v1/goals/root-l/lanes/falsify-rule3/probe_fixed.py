"""Attack 1/2/4: every FIXED descendant name -- live, dangling, dir-vs-file.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_fixed.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

NAMES = list(L.__dict__.get("_N", [])) or [
    "manifest.json", "index.sqlite", "vectors.f32",
    "writer.lock", "thumbs", "staging",
]
ROOT = Path("/tmp/falsify-rule3/fixed")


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
    elif variant == "dangling":
        pass  # target absent
    victim = gen / name
    if victim.is_symlink():
        victim.unlink()
    elif victim.is_dir():
        shutil.rmtree(victim)
    elif victim.exists():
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
        "outcome": result[0], "token": L.token_of(result)[:160],
        "root_delta": L.diff_snapshots(before_root, after_root),
        "external_delta": L.diff_snapshots(before_ext, after_ext),
        "symlink_survived": (gen / name).is_symlink(),
        "outside_index_root": [str(p) for p in ext.rglob("*")],
    }


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    honest = L.build_honest(Path("/tmp/falsify-rule3/fixedbase"))
    BASE = honest["index_root"]
    GEN_ID = honest["spec"].generation_id
    SPEC = honest["spec"]
    VIDEO = honest["video"]

    rows = []
    for site in ("indexer", "storage"):
        for name in NAMES:
            for variant in ("live-file", "live-dir", "dangling"):
                rows.append(run(site, name, variant))

    print(f"{'site':8} {'name':14} {'variant':10} {'outcome':9} "
          f"{'rootDelta':22} {'extDelta':16} {'linkKept':8}")
    print("-" * 100)
    for r in rows:
        c = ",".join(r["root_delta"]["created"] + r["root_delta"]["changed"]) or "-"
        e = ",".join(r["external_delta"]["created"] + r["external_delta"]["changed"]) or "-"
        print(f"{r['site']:8} {r['name']:14} {r['variant']:10} {r['outcome']:9} "
              f"{c[:22]:22} {e[:16]:16} {str(r['symlink_survived']):8}")
    print()
    print("TOKENS:")
    seen = {}
    for r in rows:
        key = (r["outcome"], r["token"].split(":")[0], r["token"].split(":")[1] if ":" in r["token"] else "")
        seen.setdefault(key, 0)
        seen[key] += 1
    for k, v in sorted(seen.items(), key=lambda kv: str(kv[0])):
        print(f"  {v:3}x  {k}")
    print()
    (Path("/tmp/falsify-rule3/fixed_result.json")).write_text(
        json.dumps(rows, indent=2, default=str))
    print("ESCAPES:", [r for r in rows if r["external_delta"]["created"]
                       or r["external_delta"]["changed"]])
    print("NON_REFUSED:", [(r["site"], r["name"], r["variant"], r["outcome"])
                           for r in rows if r["outcome"] != "REFUSED"])
    print("ROOT_MUTATED_DESPITE_REFUSAL:",
          [(r["site"], r["name"], r["variant"], r["root_delta"])
           for r in rows if r["outcome"] == "REFUSED"
           and (r["root_delta"]["created"] or r["root_delta"]["changed"])])
