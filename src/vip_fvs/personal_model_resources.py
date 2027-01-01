"""Independent process RSS sampling for the supervised personal model worker.

RSS observations are OS process measurements. They are not model-reported
telemetry, MPS driver allocation, or a hard memory ceiling.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import subprocess
import sys
import time
from typing import Callable


class ResourceMonitorError(RuntimeError):
    """An enabled independent RSS monitor could not produce a trusted sample."""


@dataclass(frozen=True)
class RSSSample:
    process_id: int
    rss_bytes: int
    observed_monotonic_ns: int


@dataclass(frozen=True)
class RSSThreshold:
    sample: RSSSample
    limit_bytes: int

    @property
    def code(self) -> str:
        return "RSS_THRESHOLD_EXCEEDED"


def sample_process_rss_bytes(process_id: int, *, timeout: float = 0.25) -> int:
    """Read current RSS for a registered child using native macOS task info or BSD ps."""
    if type(process_id) is not int or process_id <= 0:
        raise ValueError("PROCESS_ID_INVALID")
    if sys.platform == "darwin":
        # sys/proc_info.h PROC_PIDTASKINFO, six uint64 and twelve int32.
        # The second field is pti_resident_size in bytes. Reject ABI drift.
        import ctypes
        if process_id > 0x7fffffff:
            raise ValueError("PROCESS_ID_INVALID")
        info = (ctypes.c_uint64 * 12)()
        try:
            read = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True).proc_pidinfo
            read.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                             ctypes.c_void_p, ctypes.c_int)
            ctypes.set_errno(0)
            size = read(process_id, 4, 0, info, ctypes.sizeof(info))
        except (OSError, AttributeError) as exc:
            raise ResourceMonitorError("RSS_SAMPLE_UNAVAILABLE") from exc
        if size != ctypes.sizeof(info) or not info[1]:
            logging.error("RSS_NATIVE_FAILURE pid=%d returned=%d errno=%d rss=%d monotonic_ns=%d",
                          process_id, size, ctypes.get_errno(), info[1], time.monotonic_ns())
            raise ResourceMonitorError("RSS_SAMPLE_UNAVAILABLE")
        return info[1]
    try:
        result = subprocess.run(
            ["/bin/ps", "-o", "rss=", "-p", str(process_id)],
            check=False, capture_output=True, text=True, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ResourceMonitorError("RSS_SAMPLE_UNAVAILABLE") from exc
    value = result.stdout.strip()
    if result.returncode != 0 or not value or not value.isascii() or not value.isdecimal():
        raise ResourceMonitorError("RSS_SAMPLE_UNAVAILABLE")
    kib = int(value)
    if kib <= 0:
        raise ResourceMonitorError("RSS_SAMPLE_UNAVAILABLE")
    return kib * 1024


class ProcessRSSMonitor:
    """Periodic, fail-closed current-RSS sampler for one direct-child PID."""

    def __init__(self, limit_bytes: int, *, interval: float = 0.1,
                 sampler: Callable[[int], int] = sample_process_rss_bytes) -> None:
        if type(limit_bytes) is not int or limit_bytes <= 0:
            raise ValueError("RSS_LIMIT_INVALID")
        if type(interval) not in (int, float) or interval < 0:
            raise ValueError("RSS_SAMPLE_INTERVAL_INVALID")
        if not callable(sampler):
            raise ValueError("RSS_SAMPLER_INVALID")
        self.limit_bytes = limit_bytes
        self.interval = float(interval)
        self._sampler = sampler
        self.latest: RSSSample | None = None

    def check(self, process_id: int, *, force: bool = False) -> RSSThreshold | None:
        now = time.monotonic_ns()
        previous = self.latest
        if (not force and previous is not None and previous.process_id == process_id
                and previous.rss_bytes <= self.limit_bytes
                and now - previous.observed_monotonic_ns < self.interval * 1e9):
            return None
        # A failed refresh must never leave permission evidence from a prior read.
        self.latest = None
        value = self._sampler(process_id)
        if type(value) is not int or value <= 0:
            raise ResourceMonitorError("RSS_SAMPLE_INVALID")
        sample = RSSSample(process_id, value, time.monotonic_ns())
        self.latest = sample
        if value > self.limit_bytes:
            return RSSThreshold(sample, self.limit_bytes)
        return None
