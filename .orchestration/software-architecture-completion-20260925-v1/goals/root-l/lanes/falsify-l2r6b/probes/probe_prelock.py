#!/usr/bin/env python
"""Lane falsify-l2r6b CASE 9: index_inputs PRE-LOCK non-mutation proof.

Each probe snapshots the WHOLE sandbox (the index_root's parent, the CWD and the
external target) before and after the refusal and asserts that the refusal left
NOTHING behind -- specifically that the pre-lock join did not create
``writer.lock`` (the pre-fix defect), any generation directory, or any file in
the external target.

Run at least twice:  PYTHONPATH=src:experiments .venv/bin/python probe_prelock.py <rep>
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import shutil
import stat
import sys
import types
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "experiments"))

from persistent_local_index import indexer  # noqa: E402
from persistent_local_index.model_space import (  # noqa: E402
    SemanticSpace,
    build_generation_spec,
)

REP = sys.argv[1] if len(sys.argv) > 1 else "1"
BASE = Path(f"/tmp/falsify-l2r6b/run_prelock/r{REP}")
SPACE = SemanticSpace(
    model_identity="m", frozen_revision="r", weights_sha256="w", processor_digest="p",
    image_preprocessing_digest="i", text_preprocessing_contract="padding=max_length",
    embedding_dim=768, dtype="float32", normalization="l2",
)
SPEC = build_generation_spec(SPACE, sampling_interval_seconds=4.5)
FORBIDDEN = ("writer.lock", "manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging")
OUT: list[dict] = []


def snap(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not os.path.lexists(str(root)):
        return out

    def rec(cur: Path, rel: str) -> None:
        st = os.lstat(str(cur))
        if stat.S_ISLNK(st.st_mode):
            out[rel] = "symlink->" + os.readlink(str(cur))
        elif stat.S_ISDIR(st.st_mode):
            out[rel] = "dir"
            for name in sorted(os.listdir(str(cur))):
                rec(cur / name, f"{rel}/{name}" if rel != "." else name)
        elif stat.S_ISREG(st.st_mode):
            out[rel] = "file:" + hashlib.sha256(Path(cur).read_bytes()).hexdigest()[:16]
        else:
            out[rel] = "other"

    rec(root, ".")
    return out


def delta(before, after):
    return [
        f"{k}: {before.get(k, '<absent>')} -> {after.get(k, '<absent>')}"
        for k in sorted(set(before) | set(after))
        if before.get(k) != after.get(k)
    ]


def sandbox(name: str):
    root = BASE / name
    if root.exists():
        shutil.rmtree(root)
    index_root = root / "index_root"
    external = root / "external"
    cwd = root / "cwd"
    input_dir = root / "input"
    for d in (index_root, external, cwd, input_dir):
        d.mkdir(parents=True)
    (external / "sentinel.txt").write_text("EXTERNAL-SENTINEL\n", encoding="utf-8")
    return {"root": root, "index_root": index_root, "external": external,
            "cwd": cwd, "input": input_dir}


def attempt(index_root, generation_id, cwd, exclude_generations=True):
    spec = types.SimpleNamespace(generation_id=generation_id)
    old = os.getcwd()
    os.chdir(str(cwd))
    try:
        indexer.index_inputs(s["input"], index_root, spec,
                             lambda p: (_ for _ in ()).throw(AssertionError("embedder")))
        return "OK"
    except BaseException as exc:  # noqa: BLE001
        detail = f"{type(exc).__name__}: {exc}"
        if isinstance(exc, OSError):
            detail += f" [errno={exc.errno}:{errno.errorcode.get(exc.errno, '?')}]"
        return "EXC " + detail
    finally:
        os.chdir(old)


for form in ("../escape", "/abs/escape", "a/b", "bad\x00id", ".", "..", "C:\\x"):
    s = sandbox("escape_" + str(abs(hash(form)) % 1000) + "_" + str(len(form)))
    before = snap(s["root"])
    result = attempt(s["index_root"], form, s["cwd"])
    after = snap(s["root"])
    d = delta(before, after)
    outside_delta = [x for x in d if not x.startswith("index_root")]
    generations_present = os.path.lexists(str(s["index_root"] / "generations"))
    OUT.append({
        "case": "9", "probe": f"9a_prelock_escape_id:{form!r}", "rep": REP,
        "attempt": result,
        "sandbox_delta": d, "outside_index_root_delta": outside_delta,
        "generations_dir_created": generations_present,
        "external_has_forbidden": sorted(
            n for n in FORBIDDEN if os.path.lexists(str(s["external"] / n))
        ),
        "verdict": "HOLDS" if (result.startswith("EXC") and not d and not generations_present)
        else "DEFECT",
    })

for label, mode in (("child_symlink_to_external", "child"),
                    ("generations_dir_symlink_to_external", "dir")):
    s = sandbox("symlink_" + mode)
    gens = s["index_root"] / "generations"
    gens.mkdir(parents=True)
    if mode == "child":
        os.symlink(str(s["external"]), str(gens / SPEC.generation_id))
    else:
        gens.rmdir()
        os.symlink(str(s["external"]), str(gens))
    before = snap(s["root"])
    result = attempt(s["index_root"], SPEC.generation_id, s["cwd"])
    after = snap(s["root"])
    d = delta(before, after)
    outside_delta = [x for x in d if not x.startswith("index_root")]
    OUT.append({
        "case": "9", "probe": f"9b_prelock_{label}", "rep": REP,
        "attempt": result,
        "sandbox_delta": d, "outside_index_root_delta": outside_delta,
        "external_has_forbidden": sorted(
            n for n in FORBIDDEN if os.path.lexists(str(s["external"] / n))
        ),
        "external_writer_lock_lexists": os.path.lexists(str(s["external"] / "writer.lock")),
        "verdict": "HOLDS" if (result.startswith("EXC") and not outside_delta) else "DEFECT",
    })

for item in OUT:
    print("PROBE " + json.dumps(item, sort_keys=True))
Path(f"/tmp/falsify-l2r6b/prelock_rep{REP}.json").write_text(
    json.dumps(OUT, indent=1, sort_keys=True), encoding="utf-8")
print("SUMMARY " + json.dumps({"rep": REP, "probes": len(OUT),
                               "defects": sum(1 for i in OUT if i["verdict"] == "DEFECT")}))
