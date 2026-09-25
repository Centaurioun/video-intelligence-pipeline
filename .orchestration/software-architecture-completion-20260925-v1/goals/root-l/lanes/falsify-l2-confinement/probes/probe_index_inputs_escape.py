#!/usr/bin/env python3
"""DECISIVE probe: L2-R6 confinement at the indexer.index_inputs PRE-LOCK join site.

Claim under test (storage.py:209-214):
    "this join is the only place a spec reaches the filesystem, so the
     confinement is re-asserted here"

Counter-hypothesis: indexer.index_inputs joins spec.generation_id into a lock
path (indexer.py:463) BEFORE calling open_or_create_generation, and
WriterLock.__enter__ (storage.py:488) does
    self._path.parent.mkdir(parents=True, exist_ok=True)
    os.open(str(self._path), O_RDWR | O_CREAT)
so a duck-typed / foreign spec that never ran GenerationSpec.__post_init__ can
make the process create directories AND a lock file OUTSIDE
index_root/generations -- even fully outside index_root -- before the
storage join-site guard has any chance to refuse.

Run:  PYTHONPATH=src:experiments .venv/bin/python probe_index_inputs_escape.py
"""
from __future__ import annotations

import json
import os
import shutil
import types
from pathlib import Path

from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.indexer import index_inputs

SANDBOX = Path("/tmp/falsify-l2-confinement/sandbox-ix")
SENTINEL = Path("/tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS")

# (label, generation_id) -- each is joined by indexer.py:463 before any guard.
CASES: list[tuple[str, str]] = [
    ("inside_index_root", "../escape"),
    ("outside_index_root", "../../escape"),
    ("deep_outside_index_root", "../../../../escape"),
    ("absolute_tmp_escape", "../../../../../../tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS"),
    ("plain_traversal_dotdot", ".."),
    ("sub_dir_traversal", "a/../../escape"),
    ("absolute_posix", "/tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS"),
]


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


def duck_spec(gid: object) -> types.SimpleNamespace:
    """A spec that never ran GenerationSpec.__post_init__ (the L2-R6 threat model)."""
    base = build_generation_spec(_space())
    return types.SimpleNamespace(
        schema_version=base.schema_version,
        generation_id=gid,
        space=base.space,
        space_id=base.space_id,
        sampling_policy_id=base.sampling_policy_id,
        sampling_policy_version=base.sampling_policy_version,
        sampling_interval_seconds=base.sampling_interval_seconds,
        selected_stream_policy=base.selected_stream_policy,
    )


def snapshot(root: Path) -> set[str]:
    if not root.exists():
        return set()
    return {str(p) for p in root.rglob("*")}


def escaped_paths(created: set[str], index_root: Path) -> list[str]:
    """Created paths whose RESOLVED location is outside index_root."""
    root = index_root.resolve()
    out = []
    for entry in created:
        try:
            resolved = Path(entry).resolve()
        except OSError:
            resolved = Path(entry)
        if root != resolved and root not in resolved.parents:
            out.append(entry)
    return sorted(out)


def run_case(label: str, gid: str) -> dict:
    if SANDBOX.exists():
        shutil.rmtree(SANDBOX)
    if SENTINEL.exists():
        shutil.rmtree(SENTINEL)
    work = SANDBOX / "cwd"
    index_root = SANDBOX / "index"
    media = SANDBOX / "media"
    work.mkdir(parents=True)
    media.mkdir(parents=True)

    before = snapshot(SANDBOX) | snapshot(SENTINEL)
    previous = Path.cwd()
    os.chdir(work)
    try:
        index_inputs(media, index_root, duck_spec(gid), lambda paths: None)
        error = None
        outcome = "ACCEPTED"
    except BaseException as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}:{exc}"
        outcome = "REFUSED"
    finally:
        os.chdir(previous)

    after = snapshot(SANDBOX) | snapshot(SENTINEL)
    created = sorted(after - before)
    escaped = escaped_paths(created, index_root)
    outside_generations = sorted(
        c for c in created
        if not (c.startswith(str(index_root / "generations") + os.sep))
    )
    return {
        "case": label,
        "generation_id": gid,
        "outcome": outcome,
        "error": error,
        "created": created,
        "outside_index_root": escaped,
        "outside_generations_dir": outside_generations,
        "ESCAPE_OUTSIDE_INDEX_ROOT": bool(escaped),
        "ARTIFACT_OUTSIDE_GENERATIONS": bool(outside_generations),
    }


def main() -> int:
    results = []
    for label, gid in CASES:
        first = run_case(label, gid)
        second = run_case(label, gid)
        first["reproduced_run2"] = (
            first["created"] == second["created"]
            and first["outcome"] == second["outcome"]
        )
        results.append(first)

    # Positive control: the honest derived 64-hex id must still work end-to-end.
    control = run_case("POSITIVE_CONTROL_honest_64hex", build_generation_spec(_space()).generation_id)
    results.append(control)

    print(json.dumps({"results": results}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
