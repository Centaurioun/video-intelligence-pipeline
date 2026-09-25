#!/usr/bin/env python3
"""TARGET 2: generation-state side effects of a REFUSED writer.

Scenarios (all with a full recursive inventory incl. hidden files, *.tmp,
*-wal/*-shm and the sqlite schema + generation_state rows):

  S1 lock-refused writer (fresh id, harness holds only the lock)
  S2 sibling-refused writer, DIFFERENT semantic space under a sibling id
  S3 sibling-refused writer, SAME space, different generation_id text
  S4 foreign-manifest refusal for the SAME generation id
  S5 pre-flight refusal (SOURCE_REVISION_REQUIRES_FILE_INPUT) -- before the lock
  S6 ATTACK: manifest absent + sqlite present with a generation_id that differs
     only in PATH TEXT (id "g1" vs id "g1/" -- the same directory).  Does the
     refused writer stay non-mutating, or does it rewrite manifest.json /
     create index.sqlite before `_ensure_generation_state` refuses it?

Only S6 is expected to be able to leave MORE than generations/<id>/ +
writer.lock.  The probe reports exactly which process created what.

Run twice:
  PYTHONPATH=src:experiments .venv/bin/python p2_side_effects.py
"""
from __future__ import annotations

import dataclasses
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    db_report,
    diff_snapshots,
    make_image_embedder,
    make_spec,
    snapshot,
    workdir,
)


def inventory(root: Path) -> dict:
    tree = snapshot(root)
    return {
        "tree": tree,
        "files": sorted(k for k, v in tree.items() if v.get("kind") == "file"),
        "tmp_leftovers": sorted(k for k in tree if ".tmp" in k or k.endswith("~")),
        "wal_shm": sorted(k for k in tree if k.endswith("-wal") or k.endswith("-shm")),
        "unexpected": sorted(
            k
            for k in tree
            if Path(k).name
            not in {
                "generations", "writer.lock", "manifest.json", "index.sqlite",
                "vectors.f32", "thumbs", "staging", ".", "media",
            }
            and not k.startswith("generations/")
        ),
    }


def call_index_inputs(index_root: Path, media: Path, spec, expect_ok=False):
    from persistent_local_index.indexer import index_inputs

    try:
        index_inputs(media, index_root, spec, make_image_embedder())
        return {"outcome": "INDEXED"}
    except Exception as exc:  # noqa: BLE001
        return {"outcome": type(exc).__name__, "message": str(exc)}


def main() -> int:
    from persistent_local_index.storage import WriterLock, generation_paths, open_or_create_generation

    results: dict[str, dict] = {}

    # ---------------- S1 lock-refused, fresh id --------------------------
    root = workdir("p2-s1")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    gen_root = index_root / "generations" / spec.generation_id
    lock_path = generation_paths(gen_root).lock
    with WriterLock(lock_path):
        before = inventory(index_root)
        outcome = call_index_inputs(index_root, media, spec)
        after = inventory(index_root)
    results["S1_lock_refused_fresh_id"] = {
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "files_after": after["files"],
        "tmp_leftovers": after["tmp_leftovers"],
        "wal_shm": after["wal_shm"],
        "sqlite": db_report(gen_root / "index.sqlite"),
    }

    # ---------------- S2 sibling-refused, different space ----------------
    root = workdir("p2-s2")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = make_spec()
    open_or_create_generation(index_root, spec_a)  # legitimate first generation
    before = inventory(index_root)
    spec_b = make_spec(processor_digest="other-space")
    outcome = call_index_inputs(index_root, media, spec_b)
    after = inventory(index_root)
    results["S2_sibling_diff_space"] = {
        "spec_b_generation_id": spec_b.generation_id,
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "files_after": after["files"],
        "new_id_dir_contents": sorted(
            str(p.relative_to(root))
            for p in (index_root / "generations" / spec_b.generation_id).rglob("*")
        )
        if (index_root / "generations" / spec_b.generation_id).exists()
        else [],
        "sqlite_for_rejected_id": db_report(
            index_root / "generations" / spec_b.generation_id / "index.sqlite"
        ),
    }

    # ---------------- S3 sibling-refused, same space, other id text ------
    root = workdir("p2-s3")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = make_spec()
    open_or_create_generation(index_root, spec_a)
    before = inventory(index_root)
    spec_c = dataclasses.replace(spec_a, generation_id="custom-generation-id")
    outcome = call_index_inputs(index_root, media, spec_c)
    after = inventory(index_root)
    results["S3_sibling_same_space_other_id"] = {
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "files_after": after["files"],
        "new_id_dir_contents": sorted(
            str(p.relative_to(root))
            for p in (index_root / "generations" / "custom-generation-id").rglob("*")
        )
        if (index_root / "generations" / "custom-generation-id").exists()
        else [],
    }

    # ---------------- S4 foreign manifest, same id -----------------------
    root = workdir("p2-s4")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = make_spec()
    open_or_create_generation(index_root, spec_a)
    foreign = dataclasses.replace(
        spec_a, sampling_policy_id="a-different-policy", generation_id=spec_a.generation_id
    )
    before = inventory(index_root)
    outcome = call_index_inputs(index_root, media, foreign)
    after = inventory(index_root)
    results["S4_foreign_manifest_same_id"] = {
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "sqlite": db_report(index_root / "generations" / spec_a.generation_id / "index.sqlite"),
    }

    # ---------------- S5 pre-flight refusal (pre-lock) -------------------
    root = workdir("p2-s5")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec = make_spec()
    before = inventory(index_root)
    try:
        from persistent_local_index.indexer import index_inputs

        index_inputs(media, index_root, spec, make_image_embedder(), source_revision_id="rev-1")
        outcome = {"outcome": "INDEXED"}
    except Exception as exc:  # noqa: BLE001
        outcome = {"outcome": type(exc).__name__, "message": str(exc)}
    after = inventory(index_root)
    results["S5_preflight_refusal"] = {
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "files_after": after["files"],
    }

    # ---------------- S6 ATTACK: manifest absent, sqlite id text differs -
    root = workdir("p2-s6")
    index_root, media = root / "index", root / "media"
    media.mkdir(parents=True)
    spec_a = dataclasses.replace(make_spec(), generation_id="g1")
    paths = open_or_create_generation(index_root, spec_a)
    gen_dir = index_root / "generations" / "g1"
    assert paths.root == gen_dir, (paths.root, gen_dir)
    # Commit a real source so the sqlite is meaningful, then lose the manifest.
    from persistent_local_index.indexer import index_one_source
    from _common import synth_video

    video = synth_video(root / "media" / "a.mp4", seconds=4.0)
    index_one_source(video, paths, spec_a, make_image_embedder())
    committed_before = db_report(gen_dir / "index.sqlite")
    manifest_before = (gen_dir / "manifest.json").read_text(encoding="utf-8")
    (gen_dir / "manifest.json").unlink()  # operator-visible manifest loss
    before = inventory(index_root)
    spec_b = dataclasses.replace(make_spec(), generation_id="g1/")  # SAME dir, other text
    outcome = call_index_inputs(index_root, media, spec_b)
    after = inventory(index_root)
    manifest_after = (
        (gen_dir / "manifest.json").read_text(encoding="utf-8")
        if (gen_dir / "manifest.json").exists()
        else None
    )
    results["S6_manifest_lost_id_text_collision"] = {
        "spec_b_id_repr": repr(spec_b.generation_id),
        "same_directory": str(index_root / "generations" / spec_b.generation_id) == str(gen_dir),
        "outcome": outcome,
        "diff": diff_snapshots(before["tree"], after["tree"]),
        "manifest_existed_before": True,
        "manifest_before_generation_id": json.loads(manifest_before)["generation_id"],
        "manifest_after_exists": manifest_after is not None,
        "manifest_after_generation_id": (
            json.loads(manifest_after)["generation_id"] if manifest_after else None
        ),
        "manifest_after_committed_rows": (
            json.loads(manifest_after)["committed_rows"] if manifest_after else None
        ),
        "sqlite_before_state": committed_before.get("generation_state"),
        "sqlite_after_state": db_report(gen_dir / "index.sqlite").get("generation_state"),
        # Is the generation still usable afterwards by EITHER id?
        "reopen_with_id_g1": _try_open(index_root, spec_a),
        "reopen_with_id_g1_slash": _try_open(index_root, spec_b),
    }

    print(json.dumps({"target": 2, "scenarios": results}, indent=2, default=str))
    print("EXIT_CODE=0")
    return 0


def _try_open(index_root: Path, spec) -> dict:
    from persistent_local_index.storage import open_or_create_generation

    try:
        open_or_create_generation(index_root, spec)
        return {"outcome": "OPENED"}
    except Exception as exc:  # noqa: BLE001
        return {"outcome": type(exc).__name__, "message": str(exc)}


if __name__ == "__main__":
    raise SystemExit(main())
