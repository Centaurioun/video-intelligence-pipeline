#!/usr/bin/env python3
"""Source-bound entrypoint for the direct-modality EG2 qualification harness.

The qualification module owns argument, candidate, release, and one-shot checks.
This wrapper forwards the command unchanged and pins its child process offline.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


def main(argv: list[str] | None = None) -> int:
    forwarded = list(sys.argv[1:] if argv is None else argv)
    command = [sys.executable, "-m", "vip_fvs.eg2_qualification", *forwarded]
    environment = dict(os.environ)
    source_root = str(Path(__file__).resolve().parents[1] / "src")
    current_pythonpath = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = (
        source_root if not current_pythonpath else source_root + os.pathsep + current_pythonpath
    )
    environment.update({
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    completed = subprocess.run(
        command,
        capture_output=True,
        check=False,
        env=environment,
        text=True,
    )
    if completed.stdout:
        print(completed.stdout, end="")
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr)
    return int(completed.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
