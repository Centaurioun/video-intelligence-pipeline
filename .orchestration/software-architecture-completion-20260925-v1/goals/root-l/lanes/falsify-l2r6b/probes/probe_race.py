#!/usr/bin/env python
"""Lane falsify-l2r6b: deterministic check-then-use RACE PoC (real 2nd process).

Mechanism (all within /tmp/falsify-l2r6b):

  1. ``index_root/generations`` is a REAL directory; the child is ABSENT.
  2. The parent (this script) takes an exclusive ``flock`` on the
     ``generations`` directory inode -- the same lock
     ``storage._RootPublicationLock`` uses.
  3. A REAL second OS process runs ``index_inputs`` for a valid 64-hex id.  It
     passes BOTH ``validate_confined_generation_root`` calls (indexer pre-lock
     and storage), creates ``generations/<id>/writer.lock`` and then BLOCKS
     inside ``_RootPublicationLock.__enter__`` waiting for the parent's flock.
  4. While the writer is blocked -- i.e. strictly AFTER both validations and
     BEFORE the first ``mkdir``/``write_manifest`` -- the parent unlinks
     ``writer.lock``, rmdirs ``generations/<id>`` and replaces it with a
     symlink to an external directory.
  5. The parent releases the flock.  The writer resumes and performs the
     unguarded ``mkdir``/``write_manifest``/``connect_db`` THROUGH the symlink.

Exit code 0 always; the JSON line on stdout carries the verdict.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
PY = REPO / ".venv/bin/python"
REP = sys.argv[1] if len(sys.argv) > 1 else "1"
BASE = Path(f"/tmp/falsify-l2r6b/run_race/r{REP}")

sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "experiments"))
from persistent_local_index.model_space import (  # noqa: E402
    SemanticSpace,
    build_generation_spec,
)

SPACE = SemanticSpace(
    model_identity="m", frozen_revision="r", weights_sha256="w", processor_digest="p",
    image_preprocessing_digest="i", text_preprocessing_contract="padding=max_length",
    embedding_dim=768, dtype="float32", normalization="l2",
)
SPEC = build_generation_spec(SPACE, sampling_interval_seconds=4.5)
GID = SPEC.generation_id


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
            h = hashlib.sha256()
            with open(str(cur), "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            out[rel] = f"file:{st.st_size}:{h.hexdigest()}"
        else:
            out[rel] = f"other:{oct(st.st_mode)}"

    rec(root, ".")
    return out


def delta(before, after):
    return [
        f"{k}: {before.get(k, '<absent>')} -> {after.get(k, '<absent>')}"
        for k in sorted(set(before) | set(after))
        if before.get(k) != after.get(k)
    ]


def main() -> int:
    if BASE.exists():
        shutil.rmtree(BASE)
    index_root = BASE / "index_root"
    external = BASE / "external"
    input_dir = BASE / "input"
    cwd = BASE / "cwd"
    for d in (index_root / "generations", external, input_dir, cwd):
        d.mkdir(parents=True)
    (external / "sentinel.txt").write_text("EXTERNAL-SENTINEL\n", encoding="utf-8")
    child = index_root / "generations" / GID

    generations_fd = os.open(str(index_root / "generations"), os.O_RDONLY)
    fcntl.flock(generations_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    env = dict(os.environ, PYTHONPATH=f"{REPO / 'src'}:{REPO / 'experiments'}",
               PYTHONUNBUFFERED="1")
    writer = subprocess.Popen(
        [str(PY), "/tmp/falsify-l2r6b/race_writer.py", str(index_root), str(input_dir)],
        cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )

    # wait until the writer has passed validation #1, created the lock file and
    # is therefore (after validation #2) blocked on the root lock we hold
    deadline = time.monotonic() + 10.0
    lock_path = child / "writer.lock"
    while time.monotonic() < deadline and not os.path.lexists(str(lock_path)):
        if writer.poll() is not None:
            break
        time.sleep(0.005)
    saw_lock = os.path.lexists(str(lock_path))
    time.sleep(0.5)  # writer is blocked inside _RootPublicationLock.__enter__

    before = snap(BASE)
    swapped = False
    swap_error = None
    try:
        os.unlink(str(lock_path))
        os.rmdir(str(child))
        os.symlink(str(external), str(child))
        swapped = os.path.islink(str(child))
    except OSError as exc:
        swap_error = f"{type(exc).__name__}: {exc}"

    fcntl.flock(generations_fd, fcntl.LOCK_UN)
    os.close(generations_fd)

    try:
        out, err = writer.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        writer.kill()
        out, err = writer.communicate()
    after = snap(BASE)
    d = delta(before, after)
    bad = [item for item in d if not item.startswith("index_root/") and not item.startswith("index_root:")]

    verdict = "SCOPE_LIMITATION_NOT_A_DEFECT" if bad else "NOT_DEFENDED_BUT_NOT_OBSERVED"
    result = {
        "probe": "race_root_lock_window",
        "rep": REP,
        "writer_pid": writer.pid,
        "saw_lock_file": saw_lock,
        "swap_performed": swapped,
        "swap_error": swap_error,
        "writer_stdout": out.strip().splitlines(),
        "writer_stderr_tail": err.strip().splitlines()[-3:],
        "writer_exit": writer.returncode,
        "sandbox_delta": d,
        "outside_index_root_delta": bad,
        "verdict": verdict if bad else "HOLDS",
    }
    print("PROBE " + json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
