"""Shared helpers for lane-falsify-def4 probes (Root-L adversarial falsification).

READ-ONLY with respect to the repository: every probe writes only under a
mkdtemp() root in /tmp.  Import path points at the repo's experiments/ tree so
the committed repair is exercised unmodified.

PYTHONPATH=src:experiments .venv/bin/python <probe>
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
for _p in (REPO / "src", REPO / "experiments"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

ROW_WIDTH = 768 * 4
BASE_SHA = "93a2379b2a3064d5b0a7233e67c83f3604c832a4"
REPAIR_SHA = "e90e8659672c45146c84fc1865f2f9840138979b"


# --------------------------------------------------------------------------
# deterministic identity + fake seams
# --------------------------------------------------------------------------


def make_space(**overrides):
    from persistent_local_index.model_space import SemanticSpace

    base = dict(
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
    base.update(overrides)
    return SemanticSpace(**base)


def make_spec(**overrides):
    from persistent_local_index.model_space import build_generation_spec

    return build_generation_spec(make_space(**overrides))


def deterministic_vector(seed: str):
    import numpy as np

    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    vector = rng.standard_normal(768).astype(np.float32)
    return (vector / np.linalg.norm(vector)).astype(np.float32)


def make_image_embedder():
    """Deterministic fake embedder bound to each image's own bytes."""
    import numpy as np

    calls: list[list[str]] = []

    def embedder(paths):
        names = [Path(p).name for p in paths]
        calls.append(names)
        rows = [deterministic_vector(hashlib.sha256(Path(p).read_bytes()).hexdigest()) for p in paths]
        return np.stack(rows).astype(np.float32) if rows else np.zeros((0, 768), dtype=np.float32)

    embedder.calls = calls  # type: ignore[attr-defined]
    return embedder


def synth_video(path: Path, *, seconds: float = 4.0, colour: str = "red") -> Path:
    """Tiny deterministic synthetic video via ffmpeg (offline, fake media)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        shutil.which("ffmpeg"), "-v", "error", "-y",
        "-f", "lavfi", "-i", f"color=c={colour}:s=64x48:d={seconds}:r=10",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return path


# --------------------------------------------------------------------------
# evidence helpers
# --------------------------------------------------------------------------


def snapshot(root: Path) -> dict:
    """Recursive rel-path -> identity record (size, mtime_ns, kind, sha256).

    Byte hashes make "mutation" detectable even when size+mtime coincide.
    """
    root = Path(root)
    out: dict[str, dict] = {}
    if not root.exists():
        return out
    st = root.lstat()
    out["."] = {"kind": "dir", "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    for entry in sorted(root.rglob("*")):
        rel = str(entry.relative_to(root))
        try:
            st = entry.lstat()
        except FileNotFoundError:
            # Another concurrent process removed the entry mid-walk.  Record it
            # explicitly rather than crashing; the caller labels the race.
            out[rel] = {"kind": "raced_away"}
            continue
        rec: dict = {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
        if entry.is_symlink():
            rec["kind"] = "symlink"
            rec["target"] = os.readlink(entry)
        elif entry.is_dir():
            rec["kind"] = "dir"
        else:
            rec["kind"] = "file"
            try:
                rec["sha256"] = hashlib.sha256(entry.read_bytes()).hexdigest()
            except FileNotFoundError:
                rec["kind"] = "raced_away"
        out[rel] = rec
    return out


def diff_snapshots(before: dict, after: dict) -> dict:
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(
        k for k in (set(before) & set(after)) if before[k] != after[k]
    )
    return {
        "added": {k: after[k] for k in added},
        "removed": removed,
        "changed": {k: {"before": before[k], "after": after[k]} for k in changed},
    }


def file_paths(tree: dict) -> list[str]:
    return sorted(k for k, v in tree.items() if v.get("kind") == "file")


def dir_paths(tree: dict) -> list[str]:
    return sorted(k for k, v in tree.items() if v.get("kind") == "dir")


def db_report(db: Path) -> dict:
    db = Path(db)
    if not db.exists():
        return {"exists": False}
    size = db.stat().st_size
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    except sqlite3.Error as exc:  # pragma: no cover
        return {"exists": True, "size": size, "open_error": str(exc)}
    try:
        tables = [
            r[0]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
        ]
        state = None
        if "generation_state" in tables:
            cur = con.execute("SELECT * FROM generation_state")
            cols = [c[0] for c in cur.description]
            state = [dict(zip(cols, row)) for row in cur.fetchall()]
        return {
            "exists": True,
            "size": size,
            "tables": tables,
            "generation_state": state,
        }
    finally:
        con.close()


def integrity_check(db: Path) -> str:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return str(con.execute("PRAGMA integrity_check").fetchone()[0])
    finally:
        con.close()


def committed(db: Path) -> tuple[int, int]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        row = con.execute(
            "SELECT committed_row_count, committed_vector_bytes FROM generation_state "
            "WHERE singleton=1"
        ).fetchone()
        return (int(row[0]), int(row[1]))
    finally:
        con.close()


def vector_prefix_hash(path: Path, nbytes: int) -> str:
    with Path(path).open("rb") as fh:
        return hashlib.sha256(fh.read(nbytes)).hexdigest()


def manifest_mirror(path: Path) -> int:
    return int(json.loads(Path(path).read_text(encoding="utf-8"))["committed_rows"])


def emit(payload: dict, exit_code: int = 0) -> None:
    print(json.dumps(payload, indent=2, default=str))
    print(f"EXIT_CODE={exit_code}")
    sys.exit(exit_code)


def workdir(name: str) -> Path:
    import tempfile

    return Path(tempfile.mkdtemp(prefix=f"falsify-def4-{name}-"))
