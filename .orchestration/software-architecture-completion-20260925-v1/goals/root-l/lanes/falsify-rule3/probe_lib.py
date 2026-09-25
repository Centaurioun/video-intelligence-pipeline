"""Shared helpers for the lane-falsify-rule3 adversarial probes.

READ-ONLY with respect to the product tree: every mutation happens under
``/tmp/falsify-rule3`` (or a caller-supplied tmp root).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
for p in (str(REPO / "src"), str(REPO / "experiments")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np  # noqa: E402

from persistent_local_index import indexer, storage  # noqa: E402
from persistent_local_index.model_space import (  # noqa: E402
    build_generation_spec,
    SemanticSpace,
)

ROW_WIDTH = 768 * 4


def make_semantic_space(**overrides) -> SemanticSpace:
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


def make_spec(*, sampling_interval_seconds: float = 1.0, **space_overrides):
    return build_generation_spec(
        make_semantic_space(**space_overrides),
        sampling_interval_seconds=sampling_interval_seconds,
    )


def deterministic_vector(seed: str) -> np.ndarray:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    vector = rng.standard_normal(768).astype(np.float32)
    return (vector / np.linalg.norm(vector)).astype(np.float32)


def make_image_embedder():
    def embedder(paths):
        rows = [deterministic_vector(hashlib.sha256(Path(p).read_bytes()).hexdigest())
                for p in paths]
        return np.stack(rows).astype(np.float32)

    return embedder


def synth_video(path: Path, *, seconds: float = 1.0, fps: int = 2,
                size: str = "64x48", colour: str = "red") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", f"color=c={colour}:s={size}:d={seconds}:r={fps}",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True, capture_output=True,
    )
    return path


def build_honest(tmp: Path, *, seconds: float = 1.0, interval: float = 1.0,
                 colour: str = "red", name: str = "honest"):
    """Build a FULL honest generation through the public pre-lock path."""
    root = Path(tmp) / name
    index_root = root / "index_root"
    index_root.mkdir(parents=True, exist_ok=True)
    video = synth_video(root / "media" / "a.mp4", seconds=seconds, colour=colour)
    spec = make_spec(sampling_interval_seconds=interval)
    summary = indexer.index_inputs(
        video, index_root, spec, make_image_embedder(),
    )
    return {
        "index_root": index_root,
        "video": video,
        "spec": spec,
        "generation_root": index_root / "generations" / spec.generation_id,
        "summary": summary,
    }


def digest_path(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def snapshot(root: Path) -> dict:
    """Full recursive snapshot: relative path -> kind/size/sha256/link target."""
    root = Path(root)
    out: dict[str, dict] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        d = Path(dirpath)
        for n in list(dirnames) + list(filenames):
            p = d / n
            rel = str(p.relative_to(root))
            try:
                if p.is_symlink():
                    out[rel] = {"kind": "symlink", "target": os.readlink(p)}
                elif p.is_dir():
                    out[rel] = {"kind": "dir"}
                else:
                    out[rel] = {"kind": "file", "size": p.stat().st_size,
                                "sha256": digest_path(p)}
            except OSError as exc:
                out[rel] = {"kind": "error", "err": repr(exc)}
    return out


def diff_snapshots(before: dict, after: dict) -> dict:
    created = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
    return {"created": created, "removed": removed, "changed": changed}


def tree_snapshot_ext(path: Path) -> dict:
    return snapshot(path)


def external_state(paths: list[Path]) -> dict:
    """State of the external attacker targets (files OR dirs)."""
    out = {}
    for p in paths:
        p = Path(p)
        if p.is_symlink():
            out[str(p)] = {"kind": "symlink", "target": os.readlink(p)}
        elif p.is_dir():
            out[str(p)] = {"kind": "dir", "entries": sorted(
                str(c.relative_to(p)) for c in p.rglob("*"))}
        elif p.is_file():
            out[str(p)] = {"kind": "file", "size": p.stat().st_size,
                           "sha256": digest_path(p)}
        else:
            out[str(p)] = {"kind": "absent"}
    return out


def attempt_index_inputs(index_root: Path, video: Path, spec):
    """Return ('REFUSED', token) | ('OK', summary)."""
    try:
        summary = indexer.index_inputs(video, index_root, spec, make_image_embedder())
        return "OK", summary
    except Exception as exc:  # noqa: BLE001
        return "REFUSED", f"{type(exc).__name__}:{exc}"


def attempt_open_or_create(index_root: Path, spec):
    try:
        paths = storage.open_or_create_generation(index_root, spec)
        return "OK", str(paths.root)
    except Exception as exc:  # noqa: BLE001
        return "REFUSED", f"{type(exc).__name__}:{exc}"


def token_of(result) -> str:
    kind, detail = result
    return detail if kind == "REFUSED" else ""


def emit(payload: dict) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True, default=str))
