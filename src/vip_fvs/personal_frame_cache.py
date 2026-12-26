"""Private persistent content-addressed frame staging cache outside sealed index/."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
import time
from typing import Callable, Iterable, Sequence

from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from .personal_production import FRAME_LIMIT, StagedFrame


DEFAULT_FRAME_CACHE_BYTES = 2 << 30  # 2 GiB default quota
_HEX64_CHARS = frozenset("0123456789abcdef")


def _is_hex64(value: object) -> bool:
    return type(value) is str and len(value) == 64 and all(ch in _HEX64_CHARS for ch in value)


def _ensure_private_dir(path: Path) -> None:
    if os.path.lexists(path):
        info = os.lstat(path)
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("INVALID_STAGING_FILE")
        if info.st_uid != os.getuid() or (info.st_mode & 0o077):
            raise ValueError("PRIVATE_STAGE_REQUIRED")
    else:
        path.mkdir(mode=0o700, parents=False, exist_ok=False)
        os.chmod(path, 0o700)
    if path.resolve() != path:
        raise ValueError("PRIVATE_STAGE_REQUIRED")


def _read_private_regular_file(path: Path, *, max_bytes: int) -> bytes:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        raise
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("INVALID_STAGING_FILE") from exc
        raise
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise ValueError("INVALID_STAGING_FILE")
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("STAGING_DIGEST_MISMATCH")
    return data


def _write_private_file_atomic(directory: Path, target: Path, data: bytes) -> None:
    if os.path.lexists(target):
        info = os.lstat(target)
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise ValueError("INVALID_STAGING_FILE")
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp-", dir=directory)
    tmp_path = Path(tmp_name)
    try:
        os.fchmod(fd, 0o600)
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            view = view[written:]
        os.close(fd)
        fd = -1
        os.replace(tmp_path, target)
    except Exception:
        if fd >= 0:
            os.close(fd)
        tmp_path.unlink(missing_ok=True)
        raise


def _safe_unlink_owned_regular(path: Path) -> int:
    """Unlink a regular file owned by current user without following symlinks."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return 0
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError("INVALID_STAGING_FILE")
    size = info.st_size
    path.unlink(missing_ok=True)
    return size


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
        root = Path(root)
        if not root.is_absolute():
            raise ValueError("PRIVATE_STAGE_REQUIRED")
        if os.path.lexists(root):
            info = os.lstat(root)
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ValueError("INVALID_STAGING_FILE")
        resolved_parent = root.parent.resolve()
        if resolved_parent != root.parent:
            raise ValueError("PRIVATE_STAGE_REQUIRED")
        for forbidden in forbidden_roots:
            f_path = Path(forbidden).resolve()
            if root == f_path or root.is_relative_to(f_path) or f_path.is_relative_to(root):
                raise ValueError("INVALID_STAGING_LOCATION")
        _ensure_private_dir(root)
        self.root = root
        self.frames_dir = root / "frames"
        self.bundles_dir = root / "bundles"
        self.tmp_dir = root / "tmp"
        _ensure_private_dir(self.frames_dir)
        _ensure_private_dir(self.bundles_dir)
        _ensure_private_dir(self.tmp_dir)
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
            for item in self.frames_dir.iterdir():
                if item.name.startswith(".tmp-"):
                    continue
                try:
                    info = os.lstat(item)
                except FileNotFoundError:
                    continue
                if stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode) and info.st_uid == os.getuid():
                    if _is_hex64(item.name):
                        self._frame_sizes[item.name] = info.st_size
            for item in self.bundles_dir.iterdir():
                if item.name.startswith(".tmp-"):
                    continue
                try:
                    info = os.lstat(item)
                except FileNotFoundError:
                    continue
                if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
                    continue
                if not _is_hex64(item.name):
                    continue
                try:
                    raw = _read_private_regular_file(item, max_bytes=4 << 20)
                    payload = json.loads(raw.decode("utf-8"))
                    digests = tuple(
                        frame["decoded_input_sha256"]
                        for win in payload.get("windows", ())
                        for frame in win.get("frames", ())
                        if _is_hex64(frame.get("decoded_input_sha256"))
                    )
                except (OSError, ValueError, KeyError, TypeError):
                    continue
                entry = _BundleEntry(
                    key=item.name,
                    frame_digests=digests,
                    meta_bytes=info.st_size,
                    last_access_ns=info.st_mtime_ns,
                    committed=True,
                    pin_count=0,
                )
                self._bundles[item.name] = entry
                for d in set(digests):
                    self._frame_refs[d] = self._frame_refs.get(d, 0) + 1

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
            path = self.frames_dir / digest
            try:
                freed += _safe_unlink_owned_regular(path)
            except ValueError:
                pass
            self._frame_sizes.pop(digest, None)
        return freed

    def _evict_bundle_locked(self, key: str) -> int:
        entry = self._bundles.pop(key, None)
        if entry is None:
            return 0
        freed = 0
        meta_path = self.bundles_dir / key
        freed += _safe_unlink_owned_regular(meta_path)
        for digest in set(entry.frame_digests):
            new_ref = self._frame_refs.get(digest, 0) - 1
            if new_ref <= 0:
                self._frame_refs.pop(digest, None)
                if self._pinned_frames.get(digest, 0) <= 0:
                    freed += _safe_unlink_owned_regular(self.frames_dir / digest)
                    self._frame_sizes.pop(digest, None)
            else:
                self._frame_refs[digest] = new_ref
        self.evictions += 1
        return freed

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
            while True:
                if cancelled():
                    raise InterruptedError
                if self.total_bytes() + needed_bytes <= self.max_bytes:
                    return
                self._evict_orphan_frames_locked()
                if self.total_bytes() + needed_bytes <= self.max_bytes:
                    return
                # Prefer evicting committed unpinned entries first, then any unpinned entries (LRU).
                candidates = [e for e in self._bundles.values() if e.pin_count == 0]
                if candidates:
                    candidates.sort(key=lambda e: (0 if e.committed else 1, e.last_access_ns, e.key))
                    self._evict_bundle_locked(candidates[0].key)
                    continue
                # No unpinned bundles left. If pinned bundles exist, apply backpressure.
                has_pinned = any(e.pin_count > 0 for e in self._bundles.values()) or any(
                    c > 0 for c in self._pinned_frames.values()
                )
                if not has_pinned:
                    raise ValueError("STAGING_EXHAUSTED")
                self._cond.wait(timeout=wait_timeout)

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
                # Validate existing file before reusing.
                staged = StagedFrame(target, digest)
                staged.read()
                info = os.lstat(target)
                self._frame_sizes[digest] = info.st_size
                if pin:
                    self._pinned_frames[digest] = self._pinned_frames.get(digest, 0) + 1
                return staged
            self.evict_to_fit(len(data), cancelled=cancelled)
            _write_private_file_atomic(self.frames_dir, target, data)
            self._frame_sizes[digest] = len(data)
            if pin:
                self._pinned_frames[digest] = self._pinned_frames.get(digest, 0) + 1
            staged = StagedFrame(target, digest)
            staged.read()
            return staged

    def unpin_frames(self, digests: Iterable[str]) -> None:
        with self._cond:
            for d in digests:
                cur = self._pinned_frames.get(d, 0)
                if cur <= 1:
                    self._pinned_frames.pop(d, None)
                else:
                    self._pinned_frames[d] = cur - 1
            self._cond.notify_all()

    def store_bundle(
        self,
        source_sha256: str,
        sampling_policy_id: str,
        frame_profile: str,
        windows: Sequence[OrderedVideoWindow],
        *,
        pin: bool = False,
        committed: bool = False,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> tuple[OrderedVideoWindow, ...]:
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        serialized_windows = []
        frame_digests: list[str] = []
        for win in windows:
            win_frames = []
            for frame in win.frames:
                frame_digests.append(frame.decoded_input_sha256)
                win_frames.append({
                    "frame_id": frame.frame_id,
                    "pts": frame.pts,
                    "decoded_input_sha256": frame.decoded_input_sha256,
                })
            serialized_windows.append({
                "source_sha256": win.source_sha256,
                "stream_index": win.stream_index,
                "start_pts": win.start_pts,
                "end_pts_exclusive": win.end_pts_exclusive,
                "timebase_num": win.timebase_num,
                "timebase_den": win.timebase_den,
                "construction_id": win.construction_id,
                "sampling_policy_id": win.sampling_policy_id,
                "sampling_policy_version": win.sampling_policy_version,
                "frames": win_frames,
            })
        doc = {
            "schema": "vip.personal-frame-cache-bundle.v1",
            "source_sha256": source_sha256,
            "sampling_policy_id": sampling_policy_id,
            "frame_profile": frame_profile,
            "windows": serialized_windows,
        }
        raw = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        meta_path = self.bundle_path(key)
        with self._cond:
            old = self._bundles.get(key)
            old_meta_bytes = old.meta_bytes if old is not None else 0
            extra = max(0, len(raw) - old_meta_bytes)
            if extra > 0:
                self.evict_to_fit(extra, cancelled=cancelled)
            _write_private_file_atomic(self.bundles_dir, meta_path, raw)
            now_ns = time.monotonic_ns()
            if old is not None:
                for d in set(old.frame_digests):
                    new_ref = self._frame_refs.get(d, 0) - 1
                    if new_ref <= 0:
                        self._frame_refs.pop(d, None)
                    else:
                        self._frame_refs[d] = new_ref
            unique_digests = set(frame_digests)
            for d in unique_digests:
                self._frame_refs[d] = self._frame_refs.get(d, 0) + 1
            pin_count = (old.pin_count if old is not None else 0) + (1 if pin else 0)
            self._bundles[key] = _BundleEntry(
                key=key,
                frame_digests=tuple(frame_digests),
                meta_bytes=len(raw),
                last_access_ns=now_ns,
                committed=committed or (old.committed if old is not None else False),
                pin_count=pin_count,
            )
            self._cond.notify_all()
        return tuple(windows)

    def load_bundle(
        self,
        source_sha256: str,
        sampling_policy_id: str,
        frame_profile: str,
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
        key = self.bundle_key(source_sha256, sampling_policy_id, frame_profile)
        meta_path = self.bundle_path(key)
        with self._lock:
            if not os.path.lexists(meta_path):
                self.misses += 1
                return None
            raw = _read_private_regular_file(meta_path, max_bytes=4 << 20)
            try:
                doc = json.loads(raw.decode("utf-8"))
                if (type(doc) is not dict
                        or doc.get("schema") != "vip.personal-frame-cache-bundle.v1"
                        or doc.get("source_sha256") != source_sha256
                        or doc.get("sampling_policy_id") != sampling_policy_id
                        or doc.get("frame_profile") != frame_profile
                        or type(doc.get("windows")) is not list
                        or not doc["windows"]):
                    raise ValueError("STAGING_DIGEST_MISMATCH")
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("STAGING_DIGEST_MISMATCH") from exc

            windows: list[OrderedVideoWindow] = []
            frame_digests: list[str] = []
            for win_doc in doc["windows"]:
                frames: list[OrderedVideoFrame] = []
                for f_doc in win_doc["frames"]:
                    digest = f_doc["decoded_input_sha256"]
                    if not _is_hex64(digest):
                        raise ValueError("STAGING_DIGEST_MISMATCH")
                    f_path = self.frame_path(digest)
                    if not os.path.lexists(f_path):
                        self.misses += 1
                        return None
                    staged = StagedFrame(f_path, digest)
                    if verify_frames:
                        staged.read()
                    frames.append(OrderedVideoFrame(
                        frame_id=f_doc["frame_id"],
                        pts=int(f_doc["pts"]),
                        decoded_input_sha256=digest,
                        payload=staged,
                    ))
                    frame_digests.append(digest)
                windows.append(OrderedVideoWindow(
                    source_sha256=win_doc["source_sha256"],
                    stream_index=int(win_doc["stream_index"]),
                    start_pts=int(win_doc["start_pts"]),
                    end_pts_exclusive=int(win_doc["end_pts_exclusive"]),
                    timebase_num=int(win_doc["timebase_num"]),
                    timebase_den=int(win_doc["timebase_den"]),
                    construction_id=win_doc["construction_id"],
                    sampling_policy_id=win_doc["sampling_policy_id"],
                    sampling_policy_version=int(win_doc["sampling_policy_version"]),
                    frames=tuple(frames),
                ))

            now_ns = time.monotonic_ns()
            entry = self._bundles.get(key)
            if entry is None:
                entry = _BundleEntry(
                    key=key,
                    frame_digests=tuple(frame_digests),
                    meta_bytes=len(raw),
                    last_access_ns=now_ns,
                    committed=False,
                    pin_count=0,
                )
                self._bundles[key] = entry
                for d in set(frame_digests):
                    self._frame_refs[d] = self._frame_refs.get(d, 0) + 1
            else:
                entry.last_access_ns = now_ns
            if pin:
                entry.pin_count += 1
            self.hits += 1
            return tuple(windows)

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
            if entry is not None:
                for d in set(entry.frame_digests):
                    new_ref = self._frame_refs.get(d, 0) - 1
                    if new_ref <= 0:
                        self._frame_refs.pop(d, None)
                    else:
                        self._frame_refs[d] = new_ref
                    f_path = self.frames_dir / d
                    if os.path.lexists(f_path):
                        try:
                            StagedFrame(f_path, d).read()
                        except ValueError as exc:
                            if str(exc) == "STAGING_DIGEST_MISMATCH":
                                _safe_unlink_owned_regular(f_path)
                                self._frame_sizes.pop(d, None)
                            else:
                                raise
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
                if entry.pin_count > 0:
                    entry.pin_count -= 1
                if committed:
                    entry.committed = True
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
