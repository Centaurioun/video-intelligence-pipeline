#!/usr/bin/env python3
"""MINIMAL REPRODUCER -- L2-R6 confinement bypass at indexer.index_inputs.

One duck-typed spec whose generation_id is an ABSOLUTE path makes the product
create a directory and a writer.lock file at that absolute location, entirely
outside index_root, before storage._assert_confined_generation_root is reached.

    PYTHONPATH=src:experiments .venv/bin/python repro_minimal.py

Expected (DEFECT):   ABSOLUTE-ESCAPE CREATED: /tmp/falsify-l2-confinement/PWNED/writer.lock
Expected if fixed:   no artifact outside the sandbox; ValueError refusal only.
"""
from __future__ import annotations

import shutil
import types
from pathlib import Path

from persistent_local_index.indexer import index_inputs
from persistent_local_index.model_space import SemanticSpace, build_generation_spec

SANDBOX = Path("/tmp/falsify-l2-confinement/repro-minimal")
TARGET = Path("/tmp/falsify-l2-confinement/PWNED")

SPACE = SemanticSpace(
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


def duck_spec(generation_id: str) -> types.SimpleNamespace:
    """Never runs GenerationSpec.__post_init__ -- the documented L2-R6 threat."""
    base = build_generation_spec(SPACE)
    return types.SimpleNamespace(
        schema_version=base.schema_version,
        generation_id=generation_id,
        space=base.space,
        space_id=base.space_id,
        sampling_policy_id=base.sampling_policy_id,
        sampling_policy_version=base.sampling_policy_version,
        sampling_interval_seconds=base.sampling_interval_seconds,
        selected_stream_policy=base.selected_stream_policy,
    )


def main() -> int:
    for path in (SANDBOX, TARGET):
        if path.exists():
            shutil.rmtree(path)
    (SANDBOX / "cwd").mkdir(parents=True)
    (SANDBOX / "media").mkdir(parents=True)
    index_root = SANDBOX / "index"

    try:
        index_inputs(SANDBOX / "media", index_root, duck_spec(str(TARGET)), lambda p: None)
        print("UNEXPECTEDLY ACCEPTED")
    except BaseException as exc:  # noqa: BLE001
        print(f"refused with: {type(exc).__name__}: {exc}")

    escaped = TARGET / "writer.lock"
    print(f"index_root exists: {index_root.exists()}")
    print(f"ABSOLUTE-ESCAPE CREATED: {escaped}" if escaped.exists()
          else "no absolute escape created")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
