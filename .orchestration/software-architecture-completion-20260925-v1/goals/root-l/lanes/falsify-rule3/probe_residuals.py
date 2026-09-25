"""Disclosed residuals: U1/U3 (HARD LINK at a fixed name), U5 (random staging
child), and the DYNAMIC child thumbs/<row>.jpg.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_residuals.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

ROOT = Path("/tmp/falsify-rule3/resid")
FILE_NAMES = ["manifest.json", "index.sqlite", "vectors.f32", "writer.lock"]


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


# ---------------------------------------------------------------- U1/U3
def hardlink_case(site: str, name: str, *, second_source: bool) -> dict:
    case = ROOT / f"hard__{site}__{name}"
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(BASE, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"; ext.mkdir()
    target = ext / name
    target.write_bytes(b"HARDLINK-EXTERNAL-PAYLOAD\n")  # 26 bytes
    victim = gen / name
    if victim.is_file() and not victim.is_symlink():
        victim.unlink()
    elif victim.is_dir():
        shutil.rmtree(victim)
    try:
        os.link(target, victim)
    except OSError as exc:
        return {"site": site, "name": name, "error": f"os.link failed: {exc}"}
    before_ext = st(target)
    before_root = L.snapshot(index_root)
    video = VIDEO2 if second_source else VIDEO
    if site == "indexer":
        result = L.attempt_index_inputs(index_root, video, SPEC)
    else:
        result = L.attempt_open_or_create(index_root, SPEC)
    return {
        "site": site, "name": name, "islink_at_name": os.path.islink(victim),
        "outcome": result[0], "token": L.token_of(result)[:120],
        "external_before": before_ext, "external_after": st(target),
        "external_delta": before_ext != st(target),
        "root_delta": L.diff_snapshots(before_root, L.snapshot(index_root)),
    }


# ---------------------------------------------------------------- U5
def u5_case(site: str) -> dict:
    """Freeze the RNG so the random staging suffix becomes predictable."""
    case = ROOT / f"u5__{site}"
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(BASE, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"; ext.mkdir()

    video = VIDEO2
    sha = L.indexer._sha256_file(video) if hasattr(L.indexer, "_sha256_file") else None
    if sha is None:
        import hashlib
        sha = hashlib.sha256(video.read_bytes()).hexdigest()
    frozen = uuid.UUID("00000000-0000-4000-8000-00000000abcd")
    staging_name = f"{sha[:16]}-{frozen.hex[:8]}"
    staging_path = gen / "staging" / staging_name
    os.symlink(ext, staging_path)          # symlink at the RANDOM-suffixed child
    before_ext = st(ext)
    before_root = L.snapshot(index_root)

    real_uuid4 = uuid.uuid4
    uuid.uuid4 = lambda: frozen
    try:
        if site == "indexer":
            result = L.attempt_index_inputs(index_root, video, SPEC)
        else:
            result = L.attempt_open_or_create(index_root, SPEC)
    finally:
        uuid.uuid4 = real_uuid4
    return {
        "site": site, "staging_name": staging_name,
        "outcome": result[0], "token": L.token_of(result)[:120],
        "external_before": before_ext, "external_after": st(ext),
        "external_delta": before_ext != st(ext),
        "root_delta": L.diff_snapshots(before_root, L.snapshot(index_root)),
    }


# ---------------------------------------------------------------- thumbs/<row>.jpg
def thumbs_child_case() -> dict:
    case = ROOT / "thumbs_child"
    if case.exists():
        shutil.rmtree(case)
    case.mkdir(parents=True)
    index_root = case / "index_root"
    shutil.copytree(BASE, index_root, symlinks=True)
    gen = index_root / "generations" / GEN_ID
    ext = case / "external"; ext.mkdir()
    target = ext / "1.jpg"
    target.write_bytes(b"EXTERNAL-JPEG-SENTINEL\n")
    link = gen / "thumbs" / "1.jpg"
    os.symlink(target, link)
    before_ext = st(target)
    before_root = L.snapshot(index_root)
    result = L.attempt_index_inputs(index_root, VIDEO2, SPEC)
    return {
        "outcome": result[0], "token": L.token_of(result)[:120],
        "external_before": before_ext, "external_after": st(target),
        "external_delta": before_ext != st(target),
        "link_still_symlink": link.is_symlink(),
        "link_now": st(link),
        "root_delta": L.diff_snapshots(before_root, L.snapshot(index_root)),
    }


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    honest = L.build_honest(Path("/tmp/falsify-rule3/residbase"))
    BASE = honest["index_root"]
    GEN_ID = honest["spec"].generation_id
    SPEC = honest["spec"]
    VIDEO = honest["video"]
    VIDEO2 = L.synth_video(Path("/tmp/falsify-rule3/residbase") / "media" / "b.mp4",
                           colour="blue")
    print(f"GEN_ID={GEN_ID}\nVIDEO={VIDEO}\nVIDEO2={VIDEO2}\n")

    out = {"u1_u3": [], "thumbs_child": None, "u5": []}
    print("=== U1/U3 HARD LINK at a fixed managed descendant name ===")
    for name in FILE_NAMES:
        for site in ("storage", "indexer"):
            r = hardlink_case(site, name, second_source=True)
            out["u1_u3"].append(r)
            print(f"  {name:14} {site:8} islink={r.get('islink_at_name')} "
                  f"outcome={r.get('outcome')} ext_delta={r.get('external_delta')} "
                  f"{r.get('external_before')} -> {r.get('external_after')}")
            if r.get("error"):
                print("      ", r["error"])
    print("\n=== dynamic child thumbs/<row>.jpg (symlink) ===")
    out["thumbs_child"] = thumbs_child_case()
    print(" ", json.dumps({k: v for k, v in out["thumbs_child"].items()
                           if k != "root_delta"}, default=str))
    print("  root_delta:", json.dumps(out["thumbs_child"]["root_delta"], default=str))
    print("\n=== U5 staging/<sha16>-<uuid8> with frozen RNG ===")
    for site in ("storage", "indexer"):
        r = u5_case(site)
        out["u5"].append(r)
        print(f"  {site:8} staging={r['staging_name']} outcome={r['outcome']}")
        print(f"     external_before={json.dumps(r['external_before'])}")
        print(f"     external_after ={json.dumps(r['external_after'])}")
        print(f"     external_delta={r['external_delta']} token={r['token']}")
        print(f"     root_delta={json.dumps(r['root_delta'])}")
    (Path("/tmp/falsify-rule3/resid_result.json")).write_text(
        json.dumps(out, indent=2, default=str))
