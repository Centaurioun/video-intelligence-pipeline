"""U1/U3 (proper): HARD LINK at a fixed descendant name of a ZERO-ROW real
generation -- the author's disclosed scenario (external 21 bytes -> 3072).

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_hardlink.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

ROOT = Path("/tmp/falsify-rule3/hardlink")


def st(p: Path) -> dict:
    p = Path(p)
    if p.is_symlink():
        return {"kind": "symlink", "target": os.readlink(p)}
    if p.is_dir():
        return {"kind": "dir", "entries": sorted(str(c.relative_to(p)) for c in p.rglob("*"))}
    if p.is_file():
        return {"kind": "file", "size": p.stat().st_size,
                "sha256": L.digest_path(p)[:16], "nlink": os.stat(p).st_nlink}
    return {"kind": "absent"}


def make_empty_root(tmp: Path) -> dict:
    index_root = tmp / "index_root"
    index_root.mkdir(parents=True, exist_ok=True)
    from persistent_local_index import storage
    spec = L.make_spec()
    paths = storage.open_or_create_generation(index_root, spec)
    return {"index_root": index_root, "spec": spec, "paths": paths,
            "gen": index_root / "generations" / spec.generation_id}


def prep_attack(base_gen: Path, case: Path, name: str) -> dict:
    """Build a fresh case dir: empty-row generation + hard link at ``name``."""
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(base_gen.parent.parent, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"; ext.mkdir()
    target = ext / name
    seed = {"vectors.f32": b"X" * 21, "writer.lock": b"",
            "manifest.json": (gen / "manifest.json").read_bytes(),
            "index.sqlite": (gen / "index.sqlite").read_bytes()}[name]
    target.write_bytes(seed)
    victim = gen / name
    if victim.is_file():
        victim.unlink()
    os.link(target, victim)
    return {"index_root": index_root, "gen": gen, "external": ext, "target": target}


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    base = make_empty_root(ROOT / "base")
    BASE_ROOT = base["index_root"]
    GEN_ID = base["spec"].generation_id
    SPEC = base["spec"]
    print("empty generation id:", GEN_ID)
    for k, v in sorted(L.snapshot(BASE_ROOT).items()):
        print("   ", k, v)
    VIDEO = L.synth_video(ROOT / "media" / "a.mp4", colour="red")
    print("video:", VIDEO)

    rows = []
    for name in ("vectors.f32", "index.sqlite", "manifest.json", "writer.lock"):
        for site in ("storage", "indexer"):
            case = ROOT / f"{site}__{name}"
            ctx = prep_attack(BASE_ROOT / "generations" / GEN_ID, case, name)
            before_ext = st(ctx["target"])
            before_root = L.snapshot(ctx["index_root"])
            if site == "indexer":
                result = L.attempt_index_inputs(ctx["index_root"], VIDEO, SPEC)
            else:
                result = L.attempt_open_or_create(ctx["index_root"], SPEC)
            after_ext = st(ctx["target"])
            row = {
                "name": name, "site": site,
                "outcome": result[0], "token": L.token_of(result)[:120],
                "external_before": before_ext, "external_after": after_ext,
                "external_delta": before_ext != after_ext,
                "nlink_target_now": os.stat(ctx["target"]).st_nlink,
                "root_delta": L.diff_snapshots(before_root, L.snapshot(ctx["index_root"])),
            }
            rows.append(row)
            print(f"\n{name:14} {site:8} outcome={row['outcome']} "
                  f"ext_delta={row['external_delta']}")
            print(f"   before={json.dumps(before_ext)}")
            print(f"   after ={json.dumps(after_ext)}")
            print(f"   token={row['token']}")
    esc = [r for r in rows if r["external_delta"]]
    print("\n=== HARD-LINK EXTERNAL DELTAS: %d/%d ===" % (len(esc), len(rows)))
    for r in esc:
        print(f"   {r['name']:14} {r['site']:8} "
              f"{r['external_before'].get('size')} -> {r['external_after'].get('size')} bytes")
    (Path("/tmp/falsify-rule3/hardlink_result.json")).write_text(
        json.dumps(rows, indent=2, default=str))
