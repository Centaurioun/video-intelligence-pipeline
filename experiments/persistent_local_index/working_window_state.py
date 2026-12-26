"""UNSEALED_WORKING lifecycle state markers and file-permission helpers."""

from __future__ import annotations

import json
import os
import stat
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from persistent_local_index.model_space import GenerationSpec

if TYPE_CHECKING:
    from persistent_local_index.storage import GenerationPaths

#: Explicit generation lifecycle states for working-window checkpoint sealing.
GENERATION_STATE_SEALED = "SEALED"
GENERATION_STATE_UNSEALED_WORKING = "UNSEALED_WORKING"
WORKING_STATE_FILENAME = ".working_state.json"
WORKING_GENERATIONS_DIRNAME = "working_generations"


@dataclass(frozen=True)
class WorkingStateMetadata:
    """Lineage and window metadata recorded in ``.working_state.json``."""

    window_id: str
    base_receipt_sha256: str | None = None
    base_attestation_sha256: str | None = None
    base_artifact_revision: int = 0


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def working_state_path(paths: GenerationPaths) -> Path:
    return paths.root / WORKING_STATE_FILENAME


def _atomic_write_bytes(destination: Path, encoded: bytes) -> None:
    handle, tmp_name = tempfile.mkstemp(
        dir=str(destination.parent), prefix=".working-state-", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, destination)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def write_working_state(
    paths: GenerationPaths,
    spec: GenerationSpec,
    metadata: WorkingStateMetadata,
) -> Path:
    """Atomically write the UNSEALED_WORKING lifecycle marker inside a working generation."""
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("WORKING_WINDOW_REQUIRES_SCHEMA_V2")
    destination = working_state_path(paths)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "lifecycle_state": GENERATION_STATE_UNSEALED_WORKING,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "schema_version": spec.schema_version,
        "provenance_contract_version": spec.provenance_contract_version,
        "window_id": metadata.window_id,
        "base_receipt_sha256": metadata.base_receipt_sha256,
        "base_attestation_sha256": metadata.base_attestation_sha256,
        "base_artifact_revision": int(metadata.base_artifact_revision),
        "created_at": _utc_now(),
    }
    encoded = (json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    _atomic_write_bytes(destination, encoded)
    return destination


def _lstat_working_marker(marker: Path) -> os.stat_result | None:
    try:
        return marker.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ValueError("GENERATION_NOT_SEALED") from exc


def _parse_working_state_json(marker: Path) -> dict[str, object]:
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("GENERATION_NOT_SEALED") from exc
    if not isinstance(payload, dict):
        raise ValueError("GENERATION_NOT_SEALED")
    return payload


def read_working_state(paths: GenerationPaths) -> dict[str, object] | None:
    """Read the working-state marker if present; fail closed if unreadable or symlinked."""
    marker = working_state_path(paths)
    info = _lstat_working_marker(marker)
    if info is None:
        return None
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise ValueError("GENERATION_NOT_SEALED")
    return _parse_working_state_json(marker)


def is_unsealed_working_generation(paths: GenerationPaths) -> bool:
    """Return True if ``paths`` represents an unsealed working generation."""
    marker = working_state_path(paths)
    try:
        info = _lstat_working_marker(marker)
    except ValueError:
        return True
    if info is not None:
        payload = read_working_state(paths)
        return payload is None or payload.get("lifecycle_state") != GENERATION_STATE_SEALED
    return WORKING_GENERATIONS_DIRNAME in paths.root.parts


def require_sealed_generation(paths: GenerationPaths) -> None:
    """Fail closed with ``GENERATION_NOT_SEALED`` if ``paths`` is an unsealed working window."""
    if is_unsealed_working_generation(paths):
        raise ValueError("GENERATION_NOT_SEALED")


def mark_generation_artifacts_readonly(paths: GenerationPaths) -> None:
    """Mark sealed generation artifacts read-only (0o444) before publication."""
    readonly_mode = stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH
    for artifact in (paths.manifest, paths.database, paths.vectors):
        if artifact.is_file():
            os.chmod(artifact, readonly_mode)


def _add_owner_write_bit(target: Path) -> None:
    if target.is_symlink():
        return
    try:
        os.chmod(target, target.stat().st_mode | stat.S_IWUSR)
    except OSError:
        pass


def make_tree_writable(root: Path) -> None:
    """Ensure files and directories under ``root`` are writable before cleanup or copy."""
    root_path = Path(root)
    if not root_path.exists():
        return
    for dirpath, _dirnames, filenames in os.walk(root_path, topdown=True, followlinks=False):
        current = Path(dirpath)
        _add_owner_write_bit(current)
        for name in filenames:
            _add_owner_write_bit(current / name)
