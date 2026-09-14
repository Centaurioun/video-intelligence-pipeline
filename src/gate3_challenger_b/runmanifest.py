"""Durable run-manifest persistence helpers for Challenger B."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile


def persist_run_manifest(manifest: dict, path: str | Path) -> str:
    """Atomically persist canonical JSON and return the digest of the persisted bytes."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=target.name + ".", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise
    return hashlib.sha256(target.read_bytes()).hexdigest()


def durable_artifact_paths(run_manifest_path: str | Path, evidence_paths) -> list[str]:
    """Return the explicit staging set, with the run manifest load-bearing and first."""
    manifest = str(run_manifest_path)
    seen = {manifest}
    out = [manifest]
    for p in evidence_paths:
        s = str(p)
        if s not in seen:
            out.append(s)
            seen.add(s)
    return out
