"""One fresh OS process: open (or race for) a generation.

Usage: python _worker.py --root R --spec S.json --barrier P --ready P --out P
                        --mode open|inputs --pause SECONDS
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

sys.path.insert(0, os.environ.get("LANE_DIR", str(Path(__file__).resolve().parent)))
sys.path.insert(0, "/tmp/falsify-l2-concurrency")

from _common import spec_from_payload, REPO  # noqa: E402

for _p in (REPO / "src", REPO / "experiments"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--barrier", required=True)
    ap.add_argument("--ready", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", default="open")
    ap.add_argument("--pause", type=float, default=0.0)
    ap.add_argument("--pause-at", default="sibling")
    args = ap.parse_args()

    from persistent_local_index import storage

    spec = spec_from_payload(json.loads(Path(args.spec).read_text()))
    root = Path(args.root)

    pause_at = args.pause_at
    workdir = Path(args.barrier).parent
    if args.pause > 0:
        if pause_at == "sibling":
            orig = storage._reject_sibling_generation_with_other_space

            def paused(generations_dir, spec_):  # noqa: ANN001
                time.sleep(args.pause)
                return orig(generations_dir, spec_)

            storage._reject_sibling_generation_with_other_space = paused
        elif pause_at == "after_mkdir":
            orig_tree = storage._create_generation_tree

            def paused_tree(paths):  # noqa: ANN001
                res = orig_tree(paths)
                time.sleep(args.pause)
                return res

            storage._create_generation_tree = paused_tree
        elif pause_at == "prelock":
            # Force BOTH writers to arrive at the root-lock acquisition point
            # before either attempts the flock.  Each writes its own arrival
            # marker and then waits for the parent's release, so the lock is
            # genuinely contended (this widens the window to the maximum).
            release = workdir / "prelock-release"
            lock = threading.Lock()
            state = {"n": 0}
            orig_enter = storage._RootPublicationLock.__enter__

            def rendezvous_enter(self):  # noqa: ANN001
                with lock:
                    state["n"] += 1
                    n = state["n"]
                (workdir / f"prelock-arrived-{n}").write_text("1")
                deadline = time.monotonic() + 60
                while not release.exists():
                    if time.monotonic() > deadline:
                        break
                    time.sleep(0.0005)
                return orig_enter(self)

            storage._RootPublicationLock.__enter__ = rendezvous_enter

    Path(args.ready).write_text(str(os.getpid()))
    deadline = time.monotonic() + 120.0
    while not Path(args.barrier).exists():
        if time.monotonic() > deadline:
            break
        time.sleep(0.001)

    t0 = time.monotonic()
    # the generation lock path (dst) is pre-created by the parent
    dst = root / "generations" / spec.generation_id / "writer.lock"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.touch(exist_ok=True)

    payload: dict
    try:
        if args.mode == "inputs":
            with storage.WriterLock(dst):
                storage.open_or_create_generation(root, spec)
        else:
            storage.open_or_create_generation(root, spec)
        payload = {
            "ok": True,
            "generation_id": spec.generation_id,
            "elapsed": time.monotonic() - t0,
        }
    except BaseException as exc:  # noqa: BLE001
        frames = traceback.extract_tb(exc.__traceback__)
        payload = {
            "ok": False,
            "generation_id": spec.generation_id,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "frames": [f"{f.filename.split('/')[-1]}:{f.name}" for f in frames][-6:],
            "elapsed": time.monotonic() - t0,
        }
    Path(args.out).write_text(json.dumps(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
