#!/usr/bin/env python3
"""CLI wrapper for the bounded native Stage-A harness."""
import argparse, json
from pathlib import Path
from gate0.feasibility.macos_stage_a import run_stage_a

def main() -> int:
    p = argparse.ArgumentParser();
    for n in ("model-root", "synthetic-root", "synthetic-media", "ffmpeg", "ffprobe", "output-receipt", "runtime-json"):
        p.add_argument("--" + n, required=True)
    p.add_argument("--weights-sha256", required=True)
    a = p.parse_args()
    runtime = json.loads(Path(a.runtime_json).read_text())
    run_stage_a(model_root=Path(a.model_root), synthetic_root=Path(a.synthetic_root), synthetic_media=Path(a.synthetic_media), ffmpeg_path=Path(a.ffmpeg), ffprobe_path=Path(a.ffprobe), output_receipt=Path(a.output_receipt), runtime_identity=runtime, expected_weights_sha256=a.weights_sha256)
    return 0
if __name__ == "__main__": raise SystemExit(main())
