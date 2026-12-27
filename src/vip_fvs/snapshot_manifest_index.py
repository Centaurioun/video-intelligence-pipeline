"""Lightweight rebuildable manifest index for ``SourceSnapshotStore``.

Reads and validates schema-v1 ``manifest.json`` files over ``O_NOFOLLOW``
descriptors without hashing snapshot media payloads, allowing
``SourceSnapshotStore.find_verified_snapshot`` to filter candidates before
running full cryptographic ``verify()`` / ``_digest_fd``.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from vip_fvs.snapshot_manifest_validation import (
    read_manifest_bytes_nofollow,
    validate_manifest_payload,
)


_SNAPSHOT_ID_RE = re.compile(r"[0-9a-f]{32}")


def _manifest_identity(manifest: dict[str, Any]) -> tuple[str, str, str, str | None]:
    return (
        manifest["source_locator"],
        manifest["snapshot_sha256"],
        manifest["authorization_id"],
        manifest["source_revision_id"],
    )


class SnapshotManifestIndex:
    """In-memory rebuildable index mapping ``(sha256, locator) -> [snapshot_id, ...]``."""

    def __init__(self, snapshots_dir: Path) -> None:
        self._snapshots_dir = snapshots_dir
        self._by_key: dict[tuple[str, str], list[str]] = {}
        self._by_id: dict[str, tuple[str, str]] = {}

    def record(self, snapshot_id: str, snapshot_sha256: str, source_locator: str) -> None:
        key = (snapshot_sha256, source_locator)
        prior_key = self._by_id.get(snapshot_id)
        if prior_key is not None and prior_key != key:
            self.evict(snapshot_id)
        bucket = self._by_key.setdefault(key, [])
        if snapshot_id not in bucket:
            bucket.append(snapshot_id)
            bucket.sort()
        self._by_id[snapshot_id] = key

    def evict(self, snapshot_id: str) -> None:
        key = self._by_id.pop(snapshot_id, None)
        if key is None:
            return
        bucket = self._by_key.get(key)
        if bucket and snapshot_id in bucket:
            bucket.remove(snapshot_id)
        if not bucket:
            self._by_key.pop(key, None)

    def read_manifest(self, snapshot_id: str) -> dict[str, Any]:
        from vip_fvs import source_snapshot as ss

        if not isinstance(snapshot_id, str) or _SNAPSHOT_ID_RE.fullmatch(snapshot_id) is None:
            raise ss._error("SNAPSHOT_ID_INVALID")
        snapshot_dir = self._snapshots_dir / snapshot_id
        ss._owned_private_dir(snapshot_dir, create=False)
        manifest = self._load_manifest_json(snapshot_dir / "manifest.json")
        validate_manifest_payload(manifest, snapshot_id, ss._error)
        return manifest

    def _load_manifest_json(self, manifest_path: Path) -> Any:
        from vip_fvs import source_snapshot as ss

        try:
            raw = read_manifest_bytes_nofollow(
                manifest_path, ss._open_regular_nofollow, ss._error,
            )
            return json.loads(raw)
        except ss.SourceSnapshotError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ss._error("SNAPSHOT_EVIDENCE_UNREADABLE") from exc

    def _try_index_snapshot(self, snapshot_id: str) -> None:
        from vip_fvs import source_snapshot as ss

        try:
            manifest = self.read_manifest(snapshot_id)
        except ss.SourceSnapshotError:
            return
        self.record(snapshot_id, manifest["snapshot_sha256"], manifest["source_locator"])

    def _current_snapshot_ids(self) -> set[str]:
        from vip_fvs import source_snapshot as ss

        return {
            c.name for c in self._snapshots_dir.iterdir() if ss._is_snapshot_candidate(c)
        }

    def sync(self) -> None:
        if not self._snapshots_dir.is_dir():
            self._by_key.clear()
            self._by_id.clear()
            return
        current_ids = self._current_snapshot_ids()
        for stale_id in list(self._by_id.keys() - current_ids):
            self.evict(stale_id)
        for sid in sorted(current_ids - self._by_id.keys()):
            self._try_index_snapshot(sid)

    def _matches_identity(
        self, snapshot_id: str, expected_identity: tuple[str, str, str, str | None],
    ) -> bool:
        from vip_fvs import source_snapshot as ss

        try:
            manifest = self.read_manifest(snapshot_id)
        except ss.SourceSnapshotError:
            self.evict(snapshot_id)
            return False
        if _manifest_identity(manifest) == expected_identity:
            return True
        self.record(snapshot_id, manifest["snapshot_sha256"], manifest["source_locator"])
        return False

    def matching_candidates(
        self, expected_identity: tuple[str, str, str, str | None],
    ) -> list[str]:
        """Sync index and return snapshot IDs whose validated manifest matches ``expected_identity``."""
        self.sync()
        locator_str, expected_sha256, _auth_id, _rev_id = expected_identity
        candidate_ids = list(self._by_key.get((expected_sha256, locator_str), ()))
        return [
            sid for sid in candidate_ids if self._matches_identity(sid, expected_identity)
        ]
