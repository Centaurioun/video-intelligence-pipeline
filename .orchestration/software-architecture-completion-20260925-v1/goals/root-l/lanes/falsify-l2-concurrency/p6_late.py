"""T7-T11: LATE REFUSAL (manifest missing, identity preflight).

  T7  manifest missing + EXISTING MATCHING db state -> open succeeds, no clobber
  T8  manifest missing + INCOMPATIBLE db generation_id/space -> refuse BEFORE any
      identity-bearing manifest write; DB logical identity, generation_state,
      committed counts and vectors.f32 BYTE-IDENTICAL
  T10 after an incompatible refusal the ORIGINAL valid spec still reopens
  T11 no identity/authority rewrite before refusal (full byte digest; SQLite
      -wal/-shm sidecars documented separately as non-identity)

    PYTHONPATH=src:experiments .venv/bin/python p6_late.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (  # noqa: E402
    ROW_WIDTH,
    db_identity,
    make_space,
    make_spec,
    make_spec_with_id,
    run_one,
    seed_committed_generation,
    sha256_file,
)

ROOT = Path("/tmp/falsify-l2-concurrency")


def dir_digest(d: Path) -> dict:
    """Byte-level digest of every regular file under ``d`` (recursive)."""
    d = Path(d)
    out = {}
    if not d.exists():
        return out
    for p in sorted(d.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(d))
            try:
                out[rel] = {
                    "size": p.stat().st_size,
                    "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                }
            except FileNotFoundError:
                out[rel] = {"raced_away": True}
    return out


def state(root: Path, generation_id: str) -> dict:
    d = root / "generations" / generation_id
    db = d / "index.sqlite"
    return {
        "manifest_present": (d / "manifest.json").is_file(),
        "manifest_sha256": sha256_file(d / "manifest.json"),
        "db_byte_sha256": sha256_file(db),
        "db_logical": db_identity(db),
        "vectors_sha256": sha256_file(d / "vectors.f32"),
        "vectors_size": (d / "vectors.f32").stat().st_size
        if (d / "vectors.f32").is_file()
        else None,
        "dir_files": dir_digest(d),
    }


def authority_digest(st: dict) -> str:
    """Identity/authority projection: everything EXCEPT SQLite internal bytes.

    A refusal must not change this projection at all.
    """
    proj = dict(st)
    proj.pop("db_byte_sha256", None)
    files = dict(proj.get("dir_files") or {})
    for sidecar in list(files):
        if sidecar.endswith("-wal") or sidecar.endswith("-shm"):
            files.pop(sidecar)
    proj["dir_files"] = files
    return hashlib.sha256(
        json.dumps(proj, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()


def sidecars(d: Path) -> list[str]:
    return sorted(
        p.name
        for p in Path(d).iterdir()
        if p.name.endswith("-wal") or p.name.endswith("-shm")
    )


# --------------------------------------------------------------------------
# T7: compatible reopen with manifest missing
# --------------------------------------------------------------------------


def t7_compatible(round_index: int) -> dict:
    root = Path(tempfile.mkdtemp(prefix=f"p6-t7-r{round_index}-", dir=str(ROOT)))
    spec = make_spec()
    seed_committed_generation(root, spec, rows=3, seed_prefix="t7")
    d = root / "generations" / spec.generation_id
    pre = state(root, spec.generation_id)
    pre_sidecars = sidecars(d)
    (d / "manifest.json").unlink()
    assert not (d / "manifest.json").exists()
    result = run_one(root, spec, tag="p6-t7")
    post = state(root, spec.generation_id)
    from persistent_local_index.model_space import load_manifest

    manifest = None
    if (d / "manifest.json").is_file():
        manifest = load_manifest(d / "manifest.json")
    return {
        "probe": "T7-manifest-missing-compatible-db",
        "root": str(root),
        "open_ok": bool(result["result"].get("ok")),
        "open_error": result["result"].get("error_message"),
        "manifest_restored": (d / "manifest.json").is_file(),
        "manifest_committed_rows": (manifest or {}).get("committed_rows"),
        "manifest_generation_id": (manifest or {}).get("generation_id"),
        "committed_counts_before": (
            pre["db_logical"] or {}
        ).get("committed_row_count"),
        "committed_counts_after": (post["db_logical"] or {}).get(
            "committed_row_count"
        ),
        "committed_preserved": pre["db_logical"] == post["db_logical"],
        "vectors_unchanged": pre["vectors_sha256"] == post["vectors_sha256"],
        "thumbs_unchanged": pre["dir_files"].get("thumbs")
        == post["dir_files"].get("thumbs"),
        "no_clobber": pre["vectors_sha256"] == post["vectors_sha256"]
        and pre["db_logical"] == post["db_logical"],
        "sidecars_before": pre_sidecars,
        "sidecars_after": sidecars(d),
    }


# --------------------------------------------------------------------------
# T8: incompatible reopen with manifest missing
# --------------------------------------------------------------------------


def t8_incompatible(round_index: int, kind: str) -> dict:
    """kind: 'generation_id' | 'space' | 'sampling_policy'

    The intruder targets the SAME generation directory as the committed state
    (a mutated spec), which is the only shape that isolates the L2-R5 persisted
    identity preflight from the cross-generation sibling check.
    """
    root = Path(tempfile.mkdtemp(prefix=f"p6-t8{kind}-r{round_index}-", dir=str(ROOT)))
    original = make_spec()
    d = root / "generations" / original.generation_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "writer.lock").touch()
    seed_committed_generation(root, original, rows=3, seed_prefix="t8")
    assert d.is_dir()

    if kind == "generation_id":
        # same root DIRECTORY, generation_id FIELD disagrees with the DB row
        # (only reachable by mutating the field after construction)
        intruder = _mutate(original, generation_id="other-id")
        object.__setattr__(intruder, "generation_id", original.generation_id)
    elif kind == "space":
        intruder = _mutate(original, space_id="f" * 64)
    elif kind == "sampling_policy":
        intruder = _mutate(original, sampling_policy_id="different-policy")
    else:  # pragma: no cover
        raise AssertionError(kind)

    (d / "manifest.json").unlink()
    pre = state(root, original.generation_id)
    pre_auth = authority_digest(pre)
    pre_sidecars = sidecars(d)
    result = run_one(root, intruder, tag=f"p6-t8-{kind}")
    post = state(root, original.generation_id)
    post_auth = authority_digest(post)
    return {
        "probe": f"T8-manifest-missing-incompatible-{kind}",
        "root": str(root),
        "target_dir": str(d),
        "intruder_same_dir": str(
            root / "generations" / intruder.generation_id
        )
        == str(d),
        "intruder_mutation": kind,
        "open_ok": bool(result["result"].get("ok")),
        "open_error_type": result["result"].get("error_type"),
        "open_error_message": result["result"].get("error_message"),
        "open_frames": result["result"].get("frames"),
        "manifest_still_absent": not (d / "manifest.json").exists(),
        "manifest_written": (d / "manifest.json").is_file(),
        "pre_authority_digest": pre_auth,
        "post_authority_digest": post_auth,
        "authority_identical": pre_auth == post_auth,
        "db_byte_identical": pre["db_byte_sha256"] == post["db_byte_sha256"],
        "db_logical_identical": pre["db_logical"] == post["db_logical"],
        "vectors_byte_identical": pre["vectors_sha256"] == post["vectors_sha256"],
        "generation_state_row_identical": pre["db_logical"] == post["db_logical"],
        "committed_counts_identical": (
            (pre["db_logical"] or {}).get("committed_row_count"),
            (pre["db_logical"] or {}).get("committed_vector_bytes"),
        )
        == (
            (post["db_logical"] or {}).get("committed_row_count"),
            (post["db_logical"] or {}).get("committed_vector_bytes"),
        ),
        "sidecars_before": pre_sidecars,
        "sidecars_after": sidecars(d),
        "sidecar_delta": sorted(set(sidecars(d)) - set(pre_sidecars)),
    }


def _mutate(spec, **fields):
    """A spec with individual identity FIELDS mutated (same generation_id)."""
    from persistent_local_index.model_space import GenerationSpec

    payload = {
        "schema_version": spec.schema_version,
        "generation_id": spec.generation_id,
        "space": spec.space,
        "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
    }
    payload.update(fields)
    return GenerationSpec(**payload)


def t10_original_still_reopens(round_index: int, kind: str) -> dict:
    """After an L2-R5 refusal the ORIGINAL valid spec must still reopen and
    reconcile successfully -- proven through the REAL indexer.index_inputs."""
    root = Path(tempfile.mkdtemp(prefix=f"p6-t10{kind}-r{round_index}-", dir=str(ROOT)))
    original = make_spec()
    d = root / "generations" / original.generation_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "writer.lock").touch()
    seed_committed_generation(root, original, rows=3, seed_prefix="t10")
    (d / "manifest.json").unlink()
    if kind == "space":
        intruder = _mutate(original, space_id="d" * 64)
    elif kind == "policy":
        intruder = _mutate(original, sampling_policy_id="other-policy")
    else:  # pragma: no cover
        raise AssertionError(kind)
    refused = run_one(root, intruder, tag=f"p6-t10-refuse-{kind}")
    reopen = run_index_inputs(root, original, round_index, kind)
    post = state(root, original.generation_id)
    from persistent_local_index.model_space import load_manifest

    manifest = (
        load_manifest(d / "manifest.json") if (d / "manifest.json").is_file() else None
    )
    return {
        "probe": f"T10-original-index-inputs-after-{kind}-refusal",
        "root": str(root),
        "intruder_same_dir": str(root / "generations" / intruder.generation_id)
        == str(d),
        "intruder_refused": not bool(refused["result"].get("ok")),
        "intruder_error": refused["result"].get("error_message"),
        "index_inputs_ok": bool(reopen.get("ok")),
        "index_inputs_error": reopen.get("error"),
        "indexed": reopen.get("indexed"),
        "manifest_restored": (d / "manifest.json").is_file(),
        "manifest_committed_rows": (manifest or {}).get("committed_rows"),
        "committed_row_count": (post["db_logical"] or {}).get("committed_row_count"),
        "vectors_size": post["vectors_size"],
        "committed_row_count_preserved": (
            (post["db_logical"] or {}).get("committed_row_count") == 3
        ),
    }


def run_index_inputs(root: Path, spec, round_index: int, kind: str) -> dict:
    """Drive the real indexer.index_inputs in a fresh process on a tiny fake
    media file (deterministic fake embedder; no network, no real media)."""
    workdir = Path(tempfile.mkdtemp(prefix="p6-indexer-", dir=str(ROOT)))
    media = workdir / "media"
    media.mkdir()
    (media / "clip.mp4").write_bytes(b"\x00" * 64)
    spec_file = workdir / "spec.json"
    from _common import spec_payload

    spec_file.write_text(json.dumps(spec_payload(spec)))
    out = workdir / "out.json"
    script = Path(__file__).resolve().parent / "_indexer_worker.py"
    env = dict(os.environ)
    env["PYTHONPATH"] = (
        "/Users/yusuf/Repos/video-intelligence-pipeline/src:"
        "/Users/yusuf/Repos/video-intelligence-pipeline/experiments:"
        + str(Path(__file__).resolve().parent)
    )
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--root",
            str(root),
            "--spec",
            str(spec_file),
            "--media",
            str(media),
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        timeout=90,
        env=env,
    )
    if out.exists():
        return json.loads(out.read_text())
    return {"ok": False, "error": (proc.stderr or "").strip()[-400:], "rc": proc.returncode}


def main() -> int:
    evidence = {"probe": "p6_late", "rounds": []}
    for round_index in (1, 2):
        record = {
            "round": round_index,
            "t7": t7_compatible(round_index),
            "t8_generation_id": t8_incompatible(round_index, "generation_id"),
            "t8_space": t8_incompatible(round_index, "space"),
            "t8_policy": t8_incompatible(round_index, "sampling_policy"),
            "t10_space": t10_original_still_reopens(round_index, "space"),
            "t10_policy": t10_original_still_reopens(round_index, "policy"),        }
        evidence["rounds"].append(record)
        for key, val in record.items():
            if key == "round":
                continue
            print(key, json.dumps(val)[:900])
        print("---")
    out = ROOT / "p6_late.evidence.json"
    out.write_text(json.dumps(evidence, indent=1))
    print(json.dumps({"evidence": str(out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
