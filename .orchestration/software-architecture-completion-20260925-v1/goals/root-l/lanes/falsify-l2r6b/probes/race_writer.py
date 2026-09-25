#!/usr/bin/env python
"""Race PoC writer (separate OS process) for lane falsify-l2r6b.

Called by probe_race.py as a real second process.  It opens a generation in an
index root whose ``generations/<id>`` directory is swapped for a symlink by the
parent WHILE this process is blocked on the index-root publication lock.
"""
from __future__ import annotations

import sys
from pathlib import Path
from dataclasses import replace

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "experiments"))

from persistent_local_index import indexer  # noqa: E402
from persistent_local_index.model_space import (  # noqa: E402
    SemanticSpace,
    build_generation_spec,
)

SPACE = SemanticSpace(
    model_identity="m", frozen_revision="r", weights_sha256="w", processor_digest="p",
    image_preprocessing_digest="i", text_preprocessing_contract="padding=max_length",
    embedding_dim=768, dtype="float32", normalization="l2",
)


def main() -> int:
    index_root = Path(sys.argv[1])
    input_dir = Path(sys.argv[2])
    spec = build_generation_spec(SPACE, sampling_interval_seconds=4.5)
    print(f"WRITER_START id={spec.generation_id} pid={__import__('os').getpid()}",
          flush=True)
    try:
        summary = indexer.index_inputs(
            input_dir, index_root, spec,
            lambda paths: (_ for _ in ()).throw(AssertionError("embedder called")),
        )
        print(f"WRITER_RESULT OK {summary!r}", flush=True)
    except BaseException as exc:  # noqa: BLE001
        print(f"WRITER_RESULT EXC {type(exc).__name__}: {exc}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
