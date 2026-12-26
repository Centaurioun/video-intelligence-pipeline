"""Bounded archive concurrency profile and unified-memory RSS watermark gate."""
from __future__ import annotations

import gc
import os
import resource
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from persistent_local_index.checkpoints import (
    CheckpointPolicy,
    DEFAULT_CHECKPOINT_TTL_SECONDS,
    DEFAULT_CHUNK_DURATION_SECONDS,
    DEFAULT_MAX_STAGING_BYTES,
    LoadedChunkCheckpoint,
)

MAX_DECODE_WORKERS = 16


def _read_proc_statm_rss() -> int | None:
    statm = Path("/proc/self/statm")
    if not statm.is_file():
        return None
    try:
        parts = statm.read_text(encoding="utf-8").split()
        if len(parts) >= 2:
            return int(parts[1]) * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError):
        return None
    return None


def _current_process_rss_bytes() -> int:
    """Best-effort current process RSS in bytes."""
    proc_rss = _read_proc_statm_rss()
    if proc_rss is not None:
        return proc_rss
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(usage if sys.platform == "darwin" else usage * 1024)


def _require_int_in_range(value: object, low: int, high: int | None, error: str) -> None:
    if type(value) is not int or value < low:
        raise ValueError(error)
    if high is not None and value > high:
        raise ValueError(error)


def _check_watermark_order(high: int | None, low: int | None) -> None:
    if high is None or low is None:
        return
    if low > high:
        raise ValueError("RSS_LOW_WATERMARK_EXCEEDS_HIGH_WATERMARK")


def _validate_watermarks(high: int | None, low: int | None) -> None:
    if high is not None:
        _require_int_in_range(high, 1, None, f"INVALID_RSS_HIGH_WATERMARK:{high!r}")
    if low is not None:
        _require_int_in_range(low, 1, None, f"INVALID_RSS_LOW_WATERMARK:{low!r}")
    _check_watermark_order(high, low)


@dataclass(frozen=True)
class ArchiveConcurrencyProfile:
    """Bounded archive concurrency and checkpointing profile.

    ``embed_workers`` is strictly pinned to ``1`` so an ``AuthenticSiglip2Session``
    (or PyTorch MPS backend) is never shared across concurrent threads.
    """

    decode_workers: int = 1
    embed_workers: int = 1
    frame_queue_maxsize: int = 16
    batch_size: int = 8
    chunk_duration_seconds: float | None = DEFAULT_CHUNK_DURATION_SECONDS
    rss_high_watermark_bytes: int | None = None
    rss_low_watermark_bytes: int | None = None
    max_staging_bytes: int = DEFAULT_MAX_STAGING_BYTES
    checkpoint_ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS
    rss_provider: Callable[[], int] | None = None
    on_chunk_complete: Callable[[int, LoadedChunkCheckpoint], None] | None = None

    def __post_init__(self) -> None:
        _require_int_in_range(
            self.decode_workers,
            1,
            MAX_DECODE_WORKERS,
            f"INVALID_DECODE_WORKERS:{self.decode_workers!r}:must_be_in_1..{MAX_DECODE_WORKERS}",
        )
        if type(self.embed_workers) is not int or self.embed_workers != 1:
            raise ValueError("EMBED_WORKERS_MUST_BE_ONE")
        _require_int_in_range(
            self.frame_queue_maxsize, 1, None, f"INVALID_FRAME_QUEUE_MAXSIZE:{self.frame_queue_maxsize!r}"
        )
        _require_int_in_range(self.batch_size, 1, None, f"INVALID_BATCH_SIZE:{self.batch_size!r}")
        _validate_watermarks(self.rss_high_watermark_bytes, self.rss_low_watermark_bytes)
        self.checkpoint_policy()

    def checkpoint_policy(self) -> CheckpointPolicy:
        return CheckpointPolicy(
            chunk_duration_seconds=self.chunk_duration_seconds,
            max_staging_bytes=self.max_staging_bytes,
            checkpoint_ttl_seconds=self.checkpoint_ttl_seconds,
        )

    @property
    def effective_rss_low_watermark_bytes(self) -> int | None:
        if self.rss_high_watermark_bytes is None:
            return None
        if self.rss_low_watermark_bytes is not None:
            return self.rss_low_watermark_bytes
        return max(1, int(self.rss_high_watermark_bytes * 0.8))


def _default_low_watermark(high: int | None, low: int | None) -> int | None:
    if low is not None:
        return low
    if high is None:
        return None
    return max(1, int(high * 0.8))


@dataclass(frozen=True)
class WatermarkTiming:
    poll_interval_seconds: float = 0.01
    max_wait_seconds: float = 1.0


class MemoryWatermarkGate:
    """Admission gate that pauses decode workers when RSS exceeds the high watermark."""

    def __init__(
        self,
        high_watermark_bytes: int | None,
        low_watermark_bytes: int | None = None,
        *,
        rss_provider: Callable[[], int] | None = None,
        timing: WatermarkTiming | None = None,
    ) -> None:
        cfg = timing or WatermarkTiming()
        self.high_watermark_bytes = high_watermark_bytes
        self.low_watermark_bytes = _default_low_watermark(
            high_watermark_bytes, low_watermark_bytes
        )
        self._rss_provider = rss_provider or _current_process_rss_bytes
        self._poll_interval = cfg.poll_interval_seconds
        self._max_wait = cfg.max_wait_seconds
        self._cond = threading.Condition()
        self.pause_events = 0

    def notify_released(self) -> None:
        with self._cond:
            self._cond.notify_all()

    def _can_continue_waiting(
        self, deadline: float, has_other_inflight: Callable[[], bool] | None
    ) -> float:
        if has_other_inflight is not None and not has_other_inflight():
            return 0.0
        return max(0.0, deadline - time.monotonic())

    def _wait_below_low(
        self, low: int, has_other_inflight: Callable[[], bool] | None
    ) -> None:
        deadline = time.monotonic() + self._max_wait
        while self._rss_provider() > low:
            remaining = self._can_continue_waiting(deadline, has_other_inflight)
            if remaining <= 0:
                break
            with self._cond:
                self._cond.wait(timeout=min(self._poll_interval, remaining))

    def wait_for_admission(
        self, *, has_other_inflight: Callable[[], bool] | None = None
    ) -> None:
        if self.high_watermark_bytes is None:
            return
        if self._rss_provider() < self.high_watermark_bytes:
            return
        low = self.low_watermark_bytes or self.high_watermark_bytes
        with self._cond:
            self.pause_events += 1
        gc.collect()
        self._wait_below_low(low, has_other_inflight)
