"""In-memory manifest mirror with stat-change detection and batched flush."""
from __future__ import annotations

import atexit
from collections.abc import Callable
import json
import os
from pathlib import Path
import weakref


def _flush_store_ref(owner_ref: weakref.ReferenceType) -> None:
    owner = owner_ref()
    if owner is None:
        return
    try:
        owner.flush()
    except OSError:
        pass


class ManifestMirror:
    """Tracks a JSON manifest in memory, reloading on external stat change."""

    def __init__(self, manifest_path: Path, write_fn: Callable[[Path, bytes], None]) -> None:
        self._path = manifest_path
        self._write_fn = write_fn
        self._data: dict[str, dict] | None = None
        self._stat: tuple[int, int, int, int] | None = None
        self._dirty = False
        self._batch_depth = 0

    def register_atexit(self, owner: object) -> None:
        atexit.register(_flush_store_ref, weakref.ref(owner))

    def _stat_key(self) -> tuple[int, int, int, int] | None:
        try:
            st = os.stat(self._path)
        except OSError:
            return None
        return (st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)

    def load(self) -> dict[str, dict]:
        current_stat = self._stat_key()
        if self._data is not None and current_stat == self._stat:
            return self._data
        self._data = self._read_disk(current_stat)
        self._stat = current_stat
        self._dirty = False
        return self._data

    def _read_disk(self, current_stat: tuple[int, int, int, int] | None) -> dict[str, dict]:
        if current_stat is None:
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return raw if isinstance(raw, dict) else {}

    def save(self, manifest: dict[str, dict]) -> None:
        encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self._write_fn(self._path, encoded)
        self._data = manifest
        self._stat = self._stat_key()
        self._dirty = False

    def mark_dirty(self) -> None:
        self._dirty = True

    def flush_if_dirty(self) -> bool:
        if not self._dirty or self._data is None:
            return False
        self.save(self._data)
        return True

    def enter_batch(self) -> None:
        self._batch_depth += 1

    def exit_batch(self) -> None:
        self._batch_depth -= 1
        if self._batch_depth == 0:
            self.flush_if_dirty()

    def should_flush(self, *, evicted: bool, defer: bool) -> bool:
        if self._batch_depth > 0:
            return False
        return evicted or not defer


class PinnedFrameExtractor:
    """Extracts one video frame from a pinned FD via /dev/fd with staged fallback."""

    def __init__(self, stage_dir: Path, run_fn: Callable) -> None:
        self._stage_dir = stage_dir
        self._run_fn = run_fn
        self._ffmpeg: str | None = None

    def _run_ffmpeg_frame(self, target: str, window: dict, pass_fd: int | None = None):
        seek_sec = max(
            0.0,
            (int(window["start_pts"]) * int(window["timebase_num"])) / float(int(window["timebase_den"])),
        )
        cmd = [
            self._ffmpeg, "-v", "error",
            "-protocol_whitelist", "file",
            "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
            "-ss", f"{seek_sec:.6f}",
            "-i", target,
            "-map", f"0:{int(window['stream_index'])}",
            "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1",
        ]
        kwargs = {}
        if pass_fd is not None:
            os.lseek(pass_fd, 0, os.SEEK_SET)
            kwargs["pass_fds"] = (pass_fd,)
        return self._run_fn(cmd, capture_output=True, timeout=15, **kwargs)

    def _run_with_fallback(self, fd: int, window: dict, expected_sha256: str) -> bytes | None:
        import shutil
        import stat
        from .personal_production import _record_dev_fd_fallback, _stage_verified_copy

        self._ffmpeg = os.environ.get("VIP_FFMPEG") or shutil.which("ffmpeg")
        if not self._ffmpeg:
            return None
        proc = self._run_ffmpeg_frame(f"/dev/fd/{fd}", window, pass_fd=fd)
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
        _record_dev_fd_fallback("_extract_on_demand")
        self._stage_dir.mkdir(exist_ok=True, mode=0o700)
        copy_dir, copy_path = _stage_verified_copy(fd, self._stage_dir, expected_sha256)
        try:
            staged_stat = os.lstat(copy_path)
            if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                return None
            proc = self._run_ffmpeg_frame(str(copy_path), window)
            return proc.stdout if proc.returncode == 0 and proc.stdout else None
        finally:
            copy_dir.cleanup()

    def extract(self, path: Path, window: dict, expected_sha256: str) -> bytes | None:
        from .personal_production import _assert_source_stable, _open_pinned_source, _verify_fd_sha256

        fd, before = _open_pinned_source(path)
        try:
            _verify_fd_sha256(fd, expected_sha256)
            raw_png = self._run_with_fallback(fd, window, expected_sha256)
            _assert_source_stable(fd, before)
            return raw_png
        finally:
            os.close(fd)
