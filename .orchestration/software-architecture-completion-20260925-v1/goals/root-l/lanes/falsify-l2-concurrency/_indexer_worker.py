"""Drive the REAL indexer.index_inputs in a fresh process on tiny fake media.

Deterministic fake image embedder; no network, no model weights, no real media.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--media", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    from _common import deterministic_vector, spec_from_payload

    sys.path.insert(0, "/Users/yusuf/Repos/video-intelligence-pipeline/src")
    sys.path.insert(0, "/Users/yusuf/Repos/video-intelligence-pipeline/experiments")

    from persistent_local_index import indexer

    spec = spec_from_payload(json.loads(Path(args.spec).read_text()))
    payload: dict
    try:
        import numpy as np

        def embedder(paths):
            rows = [
                deterministic_vector(Path(p).read_bytes().hex()) for p in paths
            ]
            return (
                np.stack(rows).astype(np.float32)
                if rows
                else np.zeros((0, 768), dtype=np.float32)
            )

        summary = indexer.index_inputs(
            Path(args.media), Path(args.root), spec, embedder
        )
        payload = {
            "ok": True,
            "indexed": summary.indexed,
            "skipped": summary.skipped,
            "reused": summary.reused,
            "failed": summary.failed,
        }
    except BaseException as exc:  # noqa: BLE001
        import traceback

        payload = {
            "ok": False,
            "error_type": type(exc).__name__,
            "error": str(exc),
            "frames": [
                f"{f.filename.split('/')[-1]}:{f.name}"
                for f in traceback.extract_tb(exc.__traceback__)
            ][-6:],
        }
    Path(args.out).write_text(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
