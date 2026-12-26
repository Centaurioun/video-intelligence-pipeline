"""Private persistent content-addressed frame staging cache outside sealed index/."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import threading
import time
from typing import Callable, Iterable, Sequence

from .eg2_runtime import OrderedVideoWindow
from .personal_frame_cache_io import (
    BundleStoreOptions,
    DEFAULT_FRAME_CACHE_BYTES,
    FrameBundleSpec,
    _MAX_BUNDLE_META_BYTES,
    _ensure_private_dir,
    _extract_bundle_digests,
    _is_hex64,
    _load_all_windows,
    _lstat_owned_hex64,
    _parse_bundle_doc,
    _read_private_regular_file,
    _safe_unlink_owned_regular,
    _serialize_bundle_doc,
    _validate_cache_root,
    _write_private_file_atomic,
)
from .personal_production import FRAME_LIMIT, StagedFrame

__all__ = [
    "BundleStoreOptions",
    "DEFAULT_FRAME_CACHE_BYTES",
    "FrameBundleSpec",
    "FrameStagingCache",
]


@dataclass
class _BundleEntry:
    key: str
    frame_digests: tuple[str, ...]
    meta_bytes: int
    last_access_ns: int
    committed: bool = False
    pin_count: int = 0


class FrameStagingCache:
    """Private, bounded, content-addressed frame cache with LRU eviction.

    Stored strictly outside sealed ``index/`` and outside any source root.
    Keyed by ``(source_sha256, sampling_policy_id, frame_profile)``.
    """

    def __init__(
        self,
        root: Path,
        *,
        max_bytes: int = DEFAULT_FRAME_CACHE_BYTES,
        forbidden_roots: Sequence[Path] = (),
    ) -> None:
        if type(max_bytes) is not int or max_bytes < FRAME_LIMIT:
            raise ValueError("INVALID_FRAME_CACHE_QUOTA")
        self.root = _validate_cache_root(root, forbidden_roots)
        self.frames_dir = self.root / "frames"
        self.bundles_dir = self.root / "bundles"
        self.tmp_dir = self.root / "tmp"
        for directory in (self.root, self.frames_dir, self.bundles_dir, self.tmp_dir):
            _ensure_private_dir(directory)
        self.max_bytes = max_bytes
        self._lock = threading.RLock()
        self._cond = threading.Condition(self._lock)
        self._bundles: dict[str, _BundleEntry] = {}
        self._frame_sizes: dict[str, int] = {}
        self._frame_refs: dict[str, int] = {}
        self._pinned_frames: dict[str, int] = {}
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self._scan_existing()

    @staticmethod
    def bundle_key(source_sha256: str, sampling_policy_id: str, frame_profile: str) -> str:
        raw = json.dumps(
            [source_sha256, sampling_policy_id, frame_profile],
            separators=(",", ":"),
            ensure_ascii=True,
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _scan_existing(self) -> None:
        with self._lock:
            self._bundles.clear()
            self._frame_sizes.clear()
            self._frame_refs.clear()
            self._scan_frames_locked()
            self._scan_bundles_locked()

    def _scan_frames_locked(self) -> None:
        for item in self.frames_dir.iterdir():
            info = _lstat_owned_hex64(item)
            if info is not None:
                self._frame_sizes[item.name] = info.st_size

    def _scan_bundles_locked(self) -> None:
        for item in self.bundles_dir.iterdir():
            info = _lstat_owned_hex64(item)
            if info is None:
                continue
            digests = _extract_bundle_digests(item)
            if digests is None:
                continue
            self._bundles[item.name] = _BundleEntry(
                key=item.name,
                frame_digests=digests,
                meta_bytes=info.st_size,
                last_access_ns=info.st_mtime_ns,
                committed=True,
                pin_count=0,
            )
            self._inc_frame_refs_locked(digests)

    def _inc_frame_refs_locked(self, digests: Iterable[str]) -> None:
        for digest in set(digests):
            self._frame_refs[digest] = self._frame_refs.get(digest, 0) + 1

    def _dec_frame_ref_locked(self, digest: str, *, unlink_if_unused: bool = False) -> int:
        new_ref = self._frame_refs.get(digest, 0) - 1
        if new_ref > 0:
            self._frame_refs[digest] = new_ref
            return 0
        self._frame_refs.pop(digest, None)
        if not unlink_if_unused or self._pinned_frames.get(digest, 0) > 0:
            return 0
        freed = _safe_unlink_owned_regular(self.frames_dir / digest)
        self._frame_sizes.pop(digest, None)
        return freed

    def total_bytes(self) -> int:
        with self._lock:
            return sum(self._frame_sizes.values()) + sum(e.meta_bytes for e in self._bundles.values())

    def frame_path(self, digest: str) -> Path:
        if not _is_hex64(digest):
            raise ValueError("INVALID_STAGING_FILE")
        return self.frames_dir / digest

    def bundle_path(self, key: str) -> Path:
        if not _is_hex64(key):
            raise ValueError("INVALID_STAGING_FILE")
        return self.bundles_dir / key

    def _evict_orphan_frames_locked(self) -> int:
        freed = 0
        orphans = [
            d for d in list(self._frame_sizes)
            if self._frame_refs.get(d, 0) <= 0 and self._pinned_frames.get(d, 0) <= 0
        ]
        for digest in orphans:
            freed += self._try_unlink_frame_locked(digest)
        return freed

    def _try_unlink_frame_locked(self, digest: str) -> int:
        freed = 0
        try:
            freed = _safe_unlink_owned_regular(self.frames_dir / digest)
        except ValueError:
            pass
        self._frame_sizes.pop(digest, None)
        return freed

    def _evict_bundle_locked(self, key: str) -> int:
        entry = self._bundles.pop(key, None)
        if entry is None:
            return 0
        freed = _safe_unlink_owned_regular(self.bundles_dir / key)
        for digest in set(entry.frame_digests):
            freed += self._dec_frame_ref_locked(digest, unlink_if_unused=True)
        self.evictions += 1
        return freed

    def _has_pinned_entries_locked(self) -> bool:
        if any(e.pin_count > 0 for e in self._bundles.values()):
            return True
        return any(c > 0 for c in self._pinned_frames.values())

    def _evict_one_unpinned_locked(self) -> bool:
        candidates = [e for e in self._bundles.values() if e.pin_count == 0]
        if not candidates:
            return False
        candidates.sort(key=lambda e: (0 if e.committed else 1, e.last_access_ns, e.key))
        self._evict_bundle_locked(candidates[0].key)
        return True

    def _has_room_for_locked(self, needed_bytes: int) -> bool:
        if self.total_bytes() + needed_bytes <= self.max_bytes:
            return True
        self._evict_orphan_frames_locked()
        return self.total_bytes() + needed_bytes <= self.max_bytes

    def _try_make_room_locked(self, needed_bytes: int, cancelled: Callable[[], bool]) -> bool:
        while True:
            if cancelled():
                raise InterruptedError
            if self._has_room_for_locked(needed_bytes):
                return True
            if not self._evict_one_unpinned_locked():
                return False

    def _evict_to_fit_locked(
        self,
        needed_bytes: int,
        cancelled: Callable[[], bool],
        wait_timeout: float,
    ) -> None:
        while not self._try_make_room_locked(needed_bytes, cancelled):
            if not self._has_pinned_entries_locked():
                raise ValueError("STAGING_EXHAUSTED")
            self._cond.wait(timeout=wait_timeout)

    def evict_to_fit(
        self,
        needed_bytes: int,
        *,
        cancelled: Callable[[], bool] = lambda: False,
        wait_timeout: float = 0.05,
    ) -> None:
        """Evict LRU unpinned entries (committed first) until needed_bytes fits quota.

        If pinned in-flight entries prevent freeing enough space, blocks with
        backpressure until the consumer commits/unpins entries or cancellation
        is requested. Raises ``STAGING_EXHAUSTED`` only when no pinned entries
        exist and the single item cannot fit in ``max_bytes``.
        """
        if needed_bytes > self.max_bytes:
            raise ValueError("STAGING_EXHAUSTED")
        with self._cond:
            self._evict_to_fit_locked(needed_bytes, cancelled, wait_timeout)

    def _pin_frame_if_requested_locked(self, digest: str, pin: bool) -> None:
        if pin:
            self._pinned_frames[digest] = self._pinned_frames.get(digest, 0) + 1

    def _reuse_existing_frame_locked(self, target: Path, digest: str, pin: bool) -> StagedFrame:
        staged = StagedFrame(target, digest)
        staged.read()
        self._frame_sizes[digest] = os.lstat(target).st_size
        self._pin_frame_if_requested_locked(digest, pin)
        return staged

    def stage_frame_bytes(
        self,
        data: bytes,
        digest: str,
        *,
        pin: bool = False,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> StagedFrame:
        if not _is_hex64(digest) or len(data) > FRAME_LIMIT:
            raise ValueError("INVALID_STAGING_FILE")
        target = self.frame_path(digest)
        with self._cond:
            if os.path.lexists(target):
                return self._reuse_existing_frame_locked(target, digest, pin)
            self.evict_to_fit(len(data), cancelled=cancelled)
            _write_private_file_atomic(self.frames_dir, target, data)
            self._frame_sizes[digest] = len(data)
            self._pin_frame_if_requested_locked(digest, pin)
            staged = StagedFrame(target, digest)
            staged.read()
            return staged

    def unpin_frames(self, digests: Iterable[str]) -> None:
        with self._cond:
            for digest in digests:
                self._unpin_single_frame_locked(digest)
            self._cond.notify_all()

    def _unpin_single_frame_locked(self, digest: str) -> None:
        cur = self._pinned_frames.get(digest, 0)
        if cur <= 1:
            self._pinned_frames.pop(digest, None)
        else:
            self._pinned_frames[digest] = cur - 1

    def _replace_bundle_refs_locked(self, old: _BundleEntry | None, digests: tuple[str, ...]) -> None:
        if old is not None:
            for digest in set(old.frame_digests):
                self._dec_frame_ref_locked(digest, unlink_if_unused=False)
        self._inc_frame_refs_locked(digests)

    def _build_bundle_entry(
        self,
        key: str,
        digests: tuple[str, ...],
        meta_bytes: int,
        opts: BundleStoreOptions,
    ) -> _BundleEntry:
        old = self._bundles.get(key)
        base_pins = 0 if old is None else old.pin_count
        was_committed = False if old is None else old.committed
        return _BundleEntry(
            key=key,
            frame_digests=digests,
            meta_bytes=meta_bytes,
            last_access_ns=time.monotonic_ns(),
            committed=opts.committed or was_committed,
            pin_count=base_pins + int(opts.pin),
        )

    def _commit_bundle_locked(
        self,
        key: str,
        raw: bytes,
        digests: tuple[str, ...],
        opts: BundleStoreOptions,
    ) -> None:
        old = self._bundles.get(key)
        extra = max(0, len(raw) - (0 if old is None else old.meta_bytes))
        if extra > 0:
            self.evict_to_fit(extra, cancelled=opts.cancelled)
        _write_private_file_atomic(self.bundles_dir, self.bundle_path(key), raw)
        self._replace_bundle_refs_locked(old, digests)
        self._bundles[key] = self._build_bundle_entry(key, digests, len(raw), opts)
        self._cond.notify_all()

    def store_bundle(
        self,
        spec: FrameBundleSpec,
        windows: Sequence[OrderedVideoWindow],
        options: BundleStoreOptions | None = None,
    ) -> tuple[OrderedVideoWindow, ...]:
        opts = BundleStoreOptions() if options is None else options
        key = self.bundle_key(spec.source_sha256, spec.sampling_policy_id, spec.frame_profile)
        raw, digests = _serialize_bundle_doc(
            (spec.source_sha256, spec.sampling_policy_id, spec.frame_profile), windows,
        )
        with self._cond:
            self._commit_bundle_locked(key, raw, digests, opts)
        return tuple(windows)

    def _record_bundle_hit_locked(
        self,
        key: str,
        digests: tuple[str, ...],
        meta_bytes: int,
        pin: bool,
    ) -> None:
        now_ns = time.monotonic_ns()
        entry = self._bundles.get(key)
        if entry is None:
            entry = _BundleEntry(
                key=key,
                frame_digests=digests,
                meta_bytes=meta_bytes,
                last_access_ns=now_ns,
                committed=False,
                pin_count=0,
            )
            self._bundles[key] = entry
            self._inc_frame_refs_locked(digests)
        else:
            entry.last_access_ns = now_ns
        if pin:
            entry.pin_count += 1
        self.hits += 1

    def load_bundle(
        self,
        spec: FrameBundleSpec,
        *,
        pin: bool = False,
        verify_frames: bool = True,
    ) -> tuple[OrderedVideoWindow, ...] | None:
        """Load and verify a cached bundle.

        Returns ``None`` on cache miss (bundle or any frame missing).
        Raises ``ValueError('INVALID_STAGING_FILE')`` on symlink / ownership /
        hardlink violations (fail closed).
        Raises ``ValueError('STAGING_DIGEST_MISMATCH')`` on corrupt metadata or
        frame digest mismatch.
        """
        key = self.bundle_key(spec.source_sha256, spec.sampling_policy_id, spec.frame_profile)
        meta_path = self.bundle_path(key)
        with self._lock:
            if not os.path.lexists(meta_path):
                self.misses += 1
                return None
            raw = _read_private_regular_file(meta_path, max_bytes=_MAX_BUNDLE_META_BYTES)
            win_docs = _parse_bundle_doc(raw, (spec.source_sha256, spec.sampling_policy_id, spec.frame_profile))
            windows, digests = _load_all_windows(self.frames_dir, win_docs, verify_frames=verify_frames)
            if windows is None:
                self.misses += 1
                return None
            self._record_bundle_hit_locked(key, digests, len(raw), pin)
            return windows

    def _purge_if_corrupt_frame_locked(self, digest: str) -> None:
        f_path = self.frames_dir / digest
        if not os.path.lexists(f_path):
            return
        try:
            StagedFrame(f_path, digest).read()
        except ValueError as exc:
            if str(exc) != "STAGING_DIGEST_MISMATCH":
                raise
            _safe_unlink_owned_regular(f_path)
            self._frame_sizes.pop(digest, None)

    def _invalidate_entry_frames_locked(self, entry: _BundleEntry | None) -> None:
        if entry is None:
            return
        for digest in set(entry.frame_digests):
            self._dec_frame_ref_locked(digest, unlink_if_unused=False)
            self._purge_if_corrupt_frame_locked(digest)

    def invalidate_corrupt_bundle(self, source_sha256: str, sampling_policy_id: str, frame_profile: str) -> None:
        """Safely remove a corrupt regular bundle and any corrupt regular frames it references.

        Never unlinks symlinks or non-owned files (raises ``INVALID_STAGING_FILE``).
        """
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        with self._cond:
            entry = self._bundles.pop(key, None)
            meta_path = self.bundle_path(key)
            if os.path.lexists(meta_path):
                _safe_unlink_owned_regular(meta_path)
            self._invalidate_entry_frames_locked(entry)
            self._cond.notify_all()

    def pin_bundle(self, source_sha256: str, sampling_policy_id: str, frame_profile: str) -> None:
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        with self._cond:
            entry = self._bundles.get(key)
            if entry is not None:
                entry.pin_count += 1
                entry.last_access_ns = time.monotonic_ns()

    def unpin_bundle(
        self,
        source_sha256: str,
        sampling_policy_id: str,
        frame_profile: str,
        *,
        committed: bool = False,
    ) -> None:
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        with self._cond:
            entry = self._bundles.get(key)
            if entry is not None:
                entry.pin_count = max(0, entry.pin_count - 1)
                entry.committed = entry.committed or committed
            self._cond.notify_all()

    def mark_committed(self, source_sha256: str, sampling_policy_id: str, frame_profile: str) -> None:
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        with self._cond:
            entry = self._bundles.get(key)
            if entry is not None:
                entry.committed = True
            self._cond.notify_all()

    def notify_cancelled(self) -> None:
        with self._cond:
            self._cond.notify_all()
