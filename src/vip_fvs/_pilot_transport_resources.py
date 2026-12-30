"""Manage exclusive MPS access and measure local runtime resource use."""
from __future__ import annotations

from contextlib import contextmanager
import errno
import fcntl
import os
from pathlib import Path
import resource
import stat
import sys
import tempfile
import time

from ._pilot_transport_config import DEFAULT_GLOBAL_MPS_LOCK_PATH


def _prepare_mps_lock_parent(parent: Path) -> None:
    if parent.is_symlink():
        raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not stat.S_ISDIR(parent.lstat().st_mode):
        raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")


class GlobalMPSConcurrencyLock:
    """Cross-process non-blocking exclusive lock enforcing global MPS limit = 1."""

    def __init__(self, lock_path: str | Path = DEFAULT_GLOBAL_MPS_LOCK_PATH) -> None:
        self.lock_path = Path(lock_path)

    def _open_lock_fd(self) -> int:
        _prepare_mps_lock_parent(self.lock_path.parent)
        if self.lock_path.is_symlink():
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
        except OSError as exc:
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_INVALID")
            return fd
        except Exception:
            os.close(fd)
            raise

    def acquire_nonblocking_fd(self) -> int:
        """Acquire non-blocking exclusive MPS lock and return the held file descriptor."""
        fd = self._open_lock_fd()
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError as exc:
            os.close(fd)
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
        except OSError as exc:
            os.close(fd)
            if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES):
                raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_CONTENTION") from exc
            raise ValueError("ACTUAL_PILOT_GLOBAL_MPS_LOCK_UNAVAILABLE") from exc
        except BaseException:
            os.close(fd)
            raise

    @staticmethod
    def release_fd(fd: int) -> None:
        """Release and close a file descriptor obtained from acquire_nonblocking_fd()."""
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    @contextmanager
    def acquire(self):
        fd = self.acquire_nonblocking_fd()
        try:
            yield self.lock_path
        finally:
            self.release_fd(fd)


def _regular_file_size_nofollow(entry_path: str) -> int:
    try:
        info = os.lstat(entry_path)
    except OSError:
        return 0
    return int(info.st_size) if stat.S_ISREG(info.st_mode) else 0


def _measure_temp_dir_bytes(temp_dir: Path) -> int:
    """Measure regular-file bytes under temp_dir safely without following symlinks."""
    if not temp_dir.exists() or temp_dir.is_symlink():
        return 0
    total = 0
    for root, _dirs, files in os.walk(temp_dir, followlinks=False):
        total += sum(_regular_file_size_nofollow(os.path.join(root, name)) for name in files)
    return total


def _read_torch_mps_allocated_bytes() -> int:
    torch_mod = sys.modules.get("torch")
    if torch_mod is None:
        return 0
    mps_backend = getattr(getattr(torch_mod, "backends", None), "mps", None)
    is_available = getattr(mps_backend, "is_available", None)
    if not callable(is_available) or not is_available():
        return 0
    allocated_fn = getattr(getattr(torch_mod, "mps", None), "driver_allocated_memory", None)
    return int(allocated_fn()) if callable(allocated_fn) else 0


def _measure_standalone_session_telemetry(
    started_monotonic: float,
    text_query_inputs: int,
    *,
    temp_root: Path | None = None,
) -> object:
    """Measure real local process/session telemetry without importing torch."""
    from .pilot_retrieval import StandaloneRetrievalSessionTelemetry

    elapsed_seconds = max(0.0, time.monotonic() - started_monotonic)
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_rss_bytes = int(usage) if sys.platform == "darwin" else int(usage) * 1024
    temp_dir = Path(temp_root) if temp_root is not None else Path(tempfile.gettempdir())
    return StandaloneRetrievalSessionTelemetry(
        model_loads=1,
        video_inputs=0,
        image_inputs=0,
        text_query_inputs=text_query_inputs,
        is_test_double=False,
        terminal_stopped=False,
        elapsed_seconds=elapsed_seconds,
        peak_rss_bytes=peak_rss_bytes,
        mps_driver_bytes=_read_torch_mps_allocated_bytes(),
        temp_bytes=_measure_temp_dir_bytes(temp_dir),
    )
