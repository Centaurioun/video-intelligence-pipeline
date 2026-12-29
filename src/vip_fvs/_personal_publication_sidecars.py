"""Content-addressed v3 publication sidecar preparation and verified I/O."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import os
from pathlib import Path
from typing import Any, Callable

from gate0.canonical_json import canonical_bytes
from ._personal_library_streaming import (
    _assert_unchanged_fstat,
    open_regular_fd,
    regular_fstat,
    stream_fd_digest,
)
from ._personal_publication_records import _require
from .personal_library_inventory import InventorySnapshot


@dataclass(frozen=True, slots=True)
class SidecarPayload:
    relative_path: str
    sha256: str
    byte_count: int
    raw: bytes

    def as_ref(self) -> dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "sha256": self.sha256,
            "byte_count": self.byte_count,
        }


def _build_sidecar(subdir: str, raw: bytes) -> SidecarPayload:
    digest = hashlib.sha256(raw).hexdigest()
    return SidecarPayload(
        relative_path=f"{subdir}/{digest}.json",
        sha256=digest,
        byte_count=len(raw),
        raw=raw,
    )


def prepare_v3_sidecars(
    inventory: InventorySnapshot,
    manifest: Any,
) -> tuple[SidecarPayload, SidecarPayload]:
    inventory_raw = canonical_bytes(asdict(inventory))
    inventory_sidecar = _build_sidecar("inventory", inventory_raw)
    manifest_raw = manifest.canonical_bytes
    manifest_sidecar = SidecarPayload(
        relative_path=f"manifest/{manifest.sha256}.json",
        sha256=manifest.sha256,
        byte_count=len(manifest_raw),
        raw=manifest_raw,
    )
    return inventory_sidecar, manifest_sidecar


def _ensure_sidecar_subdir(
    directory: Path,
    subdir: str,
    sync_fn: Callable[[Path], None],
) -> Path:
    target = directory / subdir
    _require(not target.is_symlink(), "PUBLICATION_LINK")
    target.mkdir(mode=0o700, exist_ok=True)
    _require(not target.is_symlink(), "PUBLICATION_LINK")
    _require(target.resolve(strict=True) == target.absolute(), "PUBLICATION_LINK")
    sync_fn(directory)
    return target


def write_v3_sidecars(
    directory: Path,
    sidecars: tuple[SidecarPayload, SidecarPayload],
    store_fn: Callable[..., None],
    sync_fn: Callable[[Path], None],
) -> None:
    for subdir in ("inventory", "manifest"):
        _ensure_sidecar_subdir(directory, subdir, sync_fn)
    for sidecar in sidecars:
        store_fn(directory / sidecar.relative_path, sidecar.raw, immutable=True)


def _assert_regular_parent(directory: Path, path: Path) -> None:
    parent = path.parent
    _require(not parent.is_symlink(), "PUBLICATION_LINK")
    _require(parent.resolve(strict=True) == parent.absolute(), "PUBLICATION_LINK")
    _require(parent.parent == directory.resolve(strict=True), "PUBLICATION_LINK")


def _verify_sidecar_digest(
    actual_sha: str,
    total: int,
    ref: dict[str, Any],
    expected_sha256: str,
) -> None:
    _require(actual_sha == expected_sha256, "GENERATION_DIGEST_MISMATCH")
    _require(actual_sha == ref["sha256"], "GENERATION_DIGEST_MISMATCH")
    _require(total == ref["byte_count"], "GENERATION_MISMATCH")


def read_verified_sidecar(
    directory: Path,
    ref: dict[str, Any],
    expected_sha256: str,
) -> tuple[bytes, tuple[int, int, int, int, int]]:
    sidecar_path = directory / ref["relative_path"]
    _assert_regular_parent(directory, sidecar_path)
    fd = open_regular_fd(sidecar_path)
    with os.fdopen(fd, "rb") as handle:
        before = regular_fstat(fd)
        actual_sha, total = stream_fd_digest(fd)
        _assert_unchanged_fstat(fd, before, total, "PUBLICATION_CHANGED")
        _verify_sidecar_digest(actual_sha, total, ref, expected_sha256)
        handle.seek(0)
        raw = handle.read()
        _assert_unchanged_fstat(fd, before, len(raw), "PUBLICATION_CHANGED")
        return raw, before
