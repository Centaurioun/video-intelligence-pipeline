"""Attack 5 (positive controls) + Attack 6 (rules 1&2, lexical corpus).

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_controls.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_lib as L  # noqa: E402

ROOT = Path("/tmp/falsify-rule3/controls")
HEX64 = "a" * 64


_TEMPLATE = None


class Duck:
    """A spec that is complete EXCEPT for the id, so a lexically-confined id can
    actually initialize -- telling 'refused by the lexical guard' apart from
    'accepted (the guard is not a format check)'."""

    def __init__(self, generation_id):
        import dataclasses
        self.generation_id = generation_id
        for field_name, value in dataclasses.asdict(_TEMPLATE).items():
            setattr(self, field_name, value)


def pc1_resume(tmp: Path) -> dict:
    """A real generation with REAL entries resumes; artifacts byte-preserved."""
    b = L.build_honest(tmp, name="pc1")
    gen = b["generation_root"]
    before = L.snapshot(gen)
    before_v = L.digest_path(gen / "vectors.f32")
    before_t = L.digest_path(gen / "thumbs" / "0.jpg")
    before_root = L.snapshot(b["index_root"])
    result = L.attempt_index_inputs(b["index_root"], b["video"], b["spec"])
    after_v = L.digest_path(gen / "vectors.f32")
    after_t = L.digest_path(gen / "thumbs" / "0.jpg")
    return {
        "outcome": result[0],
        "dispositions": [r.disposition for r in result[1].results] if result[0] == "OK" else None,
        "vectors_byte_preserved": before_v == after_v,
        "thumb_byte_preserved": before_t == after_t,
        "refused": result[0] == "REFUSED",
        "token": L.token_of(result)[:120],
        "no_file_removed": not L.diff_snapshots(before_root, L.snapshot(b["index_root"]))["removed"],
    }


def pc2_absent_child(tmp: Path) -> dict:
    """An absent honest 64-hex child initializes."""
    index_root = tmp / "pc2" / "index_root"
    index_root.mkdir(parents=True)
    spec = L.make_spec()
    assert len(spec.generation_id) == 64 and spec.generation_id == spec.generation_id.lower()
    r = L.attempt_open_or_create(index_root, spec)
    gen = index_root / "generations" / spec.generation_id
    snap = L.snapshot(gen) if gen.exists() else {}
    return {
        "outcome": r[0], "token": L.token_of(r)[:120],
        "generation_id": spec.generation_id,
        "created": sorted(snap),
        "all_six_present": set(snap) >= {
            "manifest.json", "index.sqlite", "vectors.f32", "writer.lock", "thumbs", "staging"},
    }


def pc3_empty_child(tmp: Path) -> dict:
    """A real EMPTY child directory passes and initializes."""
    index_root = tmp / "pc3" / "index_root"
    spec = L.make_spec()
    if spec.generation_id != "a" * 64:
        pass
    gen = index_root / "generations" / spec.generation_id
    gen.mkdir(parents=True)
    before = L.snapshot(gen)
    r = L.attempt_open_or_create(index_root, spec)
    snap = L.snapshot(gen)
    return {
        "outcome": r[0], "token": L.token_of(r)[:120],
        "child_was_empty": before == {},
        "created": sorted(snap),
    }


def pc4_nothing_outside(tmp: Path) -> dict:
    """A full honest index writes thumbnails INSIDE the generation dir only."""
    case = tmp / "pc4"
    case.mkdir(parents=True)
    index_root = case / "index_root"
    index_root.mkdir(parents=True)
    video = L.synth_video(case / "media" / "a.mp4", seconds=2.0, fps=2)
    spec = L.make_spec(sampling_interval_seconds=1.0)
    result = L.attempt_index_inputs(index_root, video, spec)
    gen = index_root / "generations" / spec.generation_id
    root_snap = L.snapshot(index_root)
    outer = {k: v for k, v in L.snapshot(case).items()
             if not k.startswith("index_root")}
    thumbs = sorted(k for k in root_snap if "/thumbs/" in k)
    return {
        "outcome": result[0],
        "summary": str(result[1]) if result[0] == "OK" else None,
        "thumbnails_written": thumbs,
        "thumbnails_inside_generation_dir": all(
            k.startswith(f"generations/{spec.generation_id}/thumbs/") for k in thumbs),
        "outside_index_root_delta": outer,
        "generation_entries": sorted(root_snap),
    }


def rule12(tmp: Path) -> list[dict]:
    out = []
    for tag, setup in (
        ("R1_generations_symlink_live", "gensym_live"),
        ("R1_generations_symlink_dangling", "gensym_dangling"),
        ("R2_child_symlink_live", "childsym_live"),
        ("R2_child_symlink_dangling", "childsym_dangling"),
    ):
        case = tmp / f"r12_{tag}"
        if case.exists():
            shutil.rmtree(case)
        case.mkdir(parents=True)
        index_root = case / "index_root"; index_root.mkdir(parents=True)
        ext = case / "external"; ext.mkdir()
        spec = L.make_spec()
        video = L.synth_video(case / "media" / "a.mp4")
        if tag.startswith("R1"):
            gens = index_root / "generations"
            if "dangling" in tag:
                target = case / "nowhere"
            else:
                target = ext / "gen"; target.mkdir()
            os.symlink(target, gens)
        else:
            gens = index_root / "generations"; gens.mkdir()
            if "dangling" in tag:
                target = case / "nowhere"
            else:
                target = ext / "child"; target.mkdir()
            os.symlink(target, gens / spec.generation_id)
        before_ext = L.snapshot(ext)
        for site in ("storage", "indexer"):
            before_root = L.snapshot(index_root)
            if site == "indexer":
                r = L.attempt_index_inputs(index_root, video, spec)
            else:
                r = L.attempt_open_or_create(index_root, spec)
            out.append({
                "case": tag, "site": site, "outcome": r[0], "token": L.token_of(r)[:150],
                "external_delta": L.diff_snapshots(before_ext, L.snapshot(ext)),
                "root_delta": L.diff_snapshots(before_root, L.snapshot(index_root)),
            })
    return out


LEXICAL = [
    ("empty", ""), ("dot", "."), ("dotdot", ".."), ("slash", "a/b"),
    ("absolute_posix", "/x"), ("absolute_win", "C:\\x"), ("drive_rel", "C:x"),
    ("unc", "\\\\server\\share"), ("trailing_slash", "a/"), ("backslash", "a\\b"),
    ("nul", "a\x00b"), ("not_a_str", 12345), ("none", None),
    ("short_hex63", "a" * 63), ("long_hex65", "a" * 65),
    ("uppercase_hex64", "A" * 64), ("non_hex64", "z" * 64),
    ("very_long", "a" * 300), ("trailing_dot", "a" * 63 + "."),
    ("trailing_space", "a" * 63 + " "), ("newline", "a" * 63 + "\n"),
    ("unicode_nfc", "é" * 32), ("space_only", " "),
]


def lexical(tmp: Path) -> list[dict]:
    out = []
    for tag, value in LEXICAL:
        index_root = tmp / f"lex_{tag}" / "index_root"
        index_root.mkdir(parents=True)
        before = L.snapshot(index_root)
        r = L.attempt_open_or_create(index_root, Duck(value))
        after = L.snapshot(index_root)
        out.append({
            "case": tag, "value_repr": repr(value)[:40], "outcome": r[0],
            "token": L.token_of(r)[:110],
            "created_outside": L.diff_snapshots(before, after),
        })
    return out


if __name__ == "__main__":
    if ROOT.exists():
        shutil.rmtree(ROOT)
    ROOT.mkdir(parents=True)
    globals()["_TEMPLATE"] = L.make_spec()
    result = {}
    print("=== POSITIVE CONTROLS ===")
    result["pc1_resume"] = pc1_resume(ROOT)
    print(" PC1 resume:", json.dumps(result["pc1_resume"], default=str))
    result["pc2_absent_child"] = pc2_absent_child(ROOT)
    print(" PC2 absent child:", json.dumps(result["pc2_absent_child"], default=str))
    result["pc3_empty_child"] = pc3_empty_child(ROOT)
    print(" PC3 empty child:", json.dumps(result["pc3_empty_child"], default=str))
    result["pc4_nothing_outside"] = pc4_nothing_outside(ROOT)
    print(" PC4 outside-index_root delta:",
          json.dumps(result["pc4_nothing_outside"]["outside_index_root_delta"],
                     default=str))
    print(" PC4 thumbnails:", result["pc4_nothing_outside"]["thumbnails_written"])
    print(" PC4 inside generation dir:",
          result["pc4_nothing_outside"]["thumbnails_inside_generation_dir"])
    print("\n=== RULES 1 & 2 NON-REGRESSION ===")
    result["rule12"] = rule12(ROOT)
    for r in result["rule12"]:
        print(f"  {r['case']:34} {r['site']:8} {r['outcome']:8} "
              f"ext_delta={bool(r['external_delta']['created'] or r['external_delta']['changed'])} "
              f"root_delta={bool(r['root_delta']['created'] or r['root_delta']['changed'])}")
        print(f"      token={r['token']}")
    print("\n=== LEXICAL CORPUS ===")
    result["lexical"] = lexical(ROOT)
    for r in result["lexical"]:
        print(f"  {r['case']:18} {r['outcome']:8} created={bool(r['created_outside']['created'])} "
              f"token={r['token'][:60]}")
    lexical_escapes = [r for r in result["lexical"] if r["created_outside"]["created"]]
    print(" LEXICAL ESCAPES:", lexical_escapes)
    (Path("/tmp/falsify-rule3/controls_result.json")).write_text(
        json.dumps(result, indent=2, default=str))
