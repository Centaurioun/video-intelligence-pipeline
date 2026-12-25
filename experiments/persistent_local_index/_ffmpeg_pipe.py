"""Subprocess pipe helpers for bounded raw-RGB FFmpeg frame streaming."""
from __future__ import annotations

import queue
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PIL import Image

from persistent_local_index.media import (
    SHOWINFO_CONFIG_TIMEBASE,
    SHOWINFO_FRAME_TIMING,
    StreamInfo,
    _parse_and_validate_timing,
    _uses_legacy_showinfo_format,
    _validate_filter_timebase,
)


def read_exact(stream, num_bytes: int) -> bytes:
    chunks: list[bytes] = []
    remaining = num_bytes
    while remaining > 0:
        piece = stream.read(remaining)
        if not piece:
            break
        chunks.append(piece)
        remaining -= len(piece)
    return b"".join(chunks)


def build_stream_cmd(
    video: Path,
    stream_info: StreamInfo,
    expression: str,
    window: object | None = None,
) -> list[str]:
    cmd = ["ffmpeg", "-v", "info"]
    if window is not None and window.start_seconds > 0.0:
        seek_start = max(0.0, window.start_seconds - 1.0)
        cmd += ["-ss", f"{seek_start:.6f}"]
    cmd += [
        "-copyts",
        "-i", str(video),
        "-map", f"0:{stream_info.stream_index}",
        "-vf", expression,
        "-fps_mode", "passthrough",
    ]
    if window is not None and window.end_seconds is not None:
        cmd += ["-to", f"{window.end_seconds + 0.5:.6f}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]
    return cmd


def _terminate_proc(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=2.0)


def _close_quietly(stream) -> None:
    try:
        stream.close()
    except OSError:
        pass


@dataclass
class _PipeConfig:
    cmd: list[str]
    stream_info: StreamInfo
    prev_selected_pts: int | None
    max_queue_size: int
    admission_wait: Callable[[], None] | None
    frame_factory: Callable[..., object]


class StreamPipeRunner:
    """Runs FFmpeg stdout/stderr reader threads feeding a bounded frame queue."""

    def __init__(self, config: _PipeConfig) -> None:
        self._cfg = config
        self._frame_bytes = config.stream_info.width * config.stream_info.height * 3
        self._proc = subprocess.Popen(
            config.cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        assert self._proc.stdout is not None and self._proc.stderr is not None
        self._pts_queue: queue.Queue = queue.Queue()
        self.frame_queue: queue.Queue = queue.Queue(maxsize=config.max_queue_size)
        self._stop_event = threading.Event()
        self._timebase_seen = False
        self._stderr_lines: list[str] = []
        self._stderr_thread = threading.Thread(target=self._read_stderr, daemon=True)
        self._stdout_thread = threading.Thread(target=self._read_stdout, daemon=True)

    def start(self) -> None:
        self._stderr_thread.start()
        self._stdout_thread.start()

    def close(self) -> None:
        self._stop_event.set()
        _terminate_proc(self._proc)
        _close_quietly(self._proc.stdout)
        _close_quietly(self._proc.stderr)
        self._stderr_thread.join(timeout=2.0)
        self._stdout_thread.join(timeout=2.0)

    def _put_frame(self, item: object) -> None:
        while not self._stop_event.is_set():
            try:
                self.frame_queue.put(item, timeout=0.05)
                return
            except queue.Full:
                continue

    def _process_stderr_line(
        self, line: str, last_pts: int | None, legacy_format: bool
    ) -> tuple[int | None, bool]:
        if "ffmpeg version " in line:
            legacy_format = _uses_legacy_showinfo_format(line)
        for raw_tb in SHOWINFO_CONFIG_TIMEBASE.findall(line):
            _validate_filter_timebase(raw_tb, self._cfg.stream_info)
            self._timebase_seen = True
        for match in SHOWINFO_FRAME_TIMING.finditer(line):
            timing = _parse_and_validate_timing(
                match, self._cfg.stream_info, last_pts, legacy_format=legacy_format
            )
            last_pts = timing[0]
            self._pts_queue.put(timing)
        return last_pts, legacy_format

    def _read_stderr(self) -> None:
        last_pts = self._cfg.prev_selected_pts
        legacy_format = False
        try:
            for raw_line in iter(self._proc.stderr.readline, b""):
                line = raw_line.decode("utf-8", errors="replace")
                self._stderr_lines.append(line)
                last_pts, legacy_format = self._process_stderr_line(
                    line, last_pts, legacy_format
                )
        except Exception as exc:  # noqa: BLE001
            self._pts_queue.put(exc)
        finally:
            self._pts_queue.put(None)

    def _next_timing(self, frames_read: int) -> tuple[int, float, str]:
        timing = self._pts_queue.get()
        if isinstance(timing, Exception):
            raise timing
        if timing is None:
            raise ValueError(f"SAMPLE_PTS_MISMATCH:extra_raw_frame_at_{frames_read}")
        return timing

    def _verify_proc_exit(self, frames_read: int) -> None:
        returncode = self._proc.wait()
        if returncode != 0 and not self._stop_event.is_set():
            tail = "".join(self._stderr_lines[-10:])
            raise subprocess.CalledProcessError(returncode, self._cfg.cmd, stderr=tail)
        if frames_read > 0 and not self._timebase_seen:
            raise ValueError("FILTER_TIMEBASE_MISSING")

    def _verify_completion(self, frames_read: int) -> None:
        leftover = self._pts_queue.get()
        if isinstance(leftover, Exception):
            raise leftover
        if leftover is not None:
            raise ValueError(f"SAMPLE_PTS_MISMATCH:extra_showinfo_after_{frames_read}")
        self._verify_proc_exit(frames_read)

    def _read_next_frame(self, frames_read: int) -> object | None:
        if self._cfg.admission_wait is not None:
            self._cfg.admission_wait()
        buf = read_exact(self._proc.stdout, self._frame_bytes)
        if not buf:
            return None
        if len(buf) != self._frame_bytes:
            raise ValueError(f"RAW_FRAME_TRUNCATED:{len(buf)}!={self._frame_bytes}")
        pts, pts_time, ts_human = self._next_timing(frames_read)
        info = self._cfg.stream_info
        image = Image.frombytes("RGB", (info.width, info.height), buf)
        return self._cfg.frame_factory(
            pts=pts,
            pts_time=pts_time,
            timebase_num=info.timebase_num,
            timebase_den=info.timebase_den,
            timestamp_human=ts_human,
            image=image,
        )

    def _pump_stdout_frames(self) -> int:
        frames_read = 0
        while not self._stop_event.is_set():
            frame = self._read_next_frame(frames_read)
            if frame is None:
                break
            frames_read += 1
            self._put_frame(frame)
        return frames_read

    def _read_stdout(self) -> None:
        try:
            frames_read = self._pump_stdout_frames()
            self._verify_completion(frames_read)
            self._put_frame(None)
        except Exception as exc:  # noqa: BLE001
            self._put_frame(exc)
