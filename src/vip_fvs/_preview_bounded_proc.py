"""Bounded streaming subprocess runner with cancellation and process-group cleanup."""
from __future__ import annotations

from dataclasses import dataclass
import os
import selectors
import signal
import subprocess
import time
from typing import Callable


@dataclass(frozen=True)
class ProcBudget:
    timeout_seconds: float
    max_stdout_bytes: int
    max_stderr_bytes: int


@dataclass(frozen=True)
class BoundedProcResult:
    ok: bool
    refusal_code: str | None
    returncode: int | None
    stdout: bytes
    stderr: bytes
    elapsed_seconds: float
    pid: int


def _terminate_process_group(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        pass


def _make_abort(code: str, start: float, pid: int) -> BoundedProcResult:
    return BoundedProcResult(
        ok=False, refusal_code=code, returncode=None,
        stdout=b"", stderr=b"", elapsed_seconds=time.monotonic() - start, pid=pid,
    )


def _read_pipe_chunk(sel: selectors.BaseSelector, stream, buf: bytearray, spec: tuple[int, str]) -> str | None:
    limit, limit_code = spec
    remaining = limit + 1 - len(buf)
    try:
        chunk = os.read(stream.fileno(), min(65536, max(1, remaining)))
    except BlockingIOError:
        return None
    if not chunk:
        sel.unregister(stream)
        return None
    buf.extend(chunk)
    return limit_code if len(buf) > limit else None


def _register_pipes(sel: selectors.BaseSelector, proc: subprocess.Popen[bytes]) -> None:
    for stream, tag in ((proc.stdout, "out"), (proc.stderr, "err")):
        assert stream is not None
        os.set_blocking(stream.fileno(), False)
        sel.register(stream, selectors.EVENT_READ, data=tag)


def _poll_step(sel, bufs: dict[str, bytearray], specs: dict[str, tuple[int, str]], timeout: float) -> str | None:
    for key, _ in sel.select(timeout=timeout):
        err = _read_pipe_chunk(sel, key.fileobj, bufs[key.data], specs[key.data])
        if err is not None:
            return err
    return None


def _drain_pipes(
    proc: subprocess.Popen[bytes],
    budget: ProcBudget,
    deadline: float,
    cancelled: Callable[[], bool],
) -> tuple[str | None, bytearray, bytearray]:
    bufs = {"out": bytearray(), "err": bytearray()}
    specs = {
        "out": (budget.max_stdout_bytes, "STDOUT_LIMIT_EXCEEDED"),
        "err": (budget.max_stderr_bytes, "STDERR_LIMIT_EXCEEDED"),
    }
    sel = selectors.DefaultSelector()
    try:
        _register_pipes(sel, proc)
        while sel.get_map():
            if cancelled():
                return "CANCELLED", bufs["out"], bufs["err"]
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return "TIMEOUT_EXCEEDED", bufs["out"], bufs["err"]
            err = _poll_step(sel, bufs, specs, min(0.05, remaining))
            if err is not None:
                return err, bufs["out"], bufs["err"]
    finally:
        sel.close()
    return None, bufs["out"], bufs["err"]


def _wait_for_exit(proc: subprocess.Popen[bytes], deadline: float, cancelled: Callable[[], bool]) -> str | None:
    while proc.poll() is None:
        if cancelled():
            return "CANCELLED"
        if time.monotonic() >= deadline:
            return "TIMEOUT_EXCEEDED"
        time.sleep(0.01)
    return None


def _build_exit_result(proc: subprocess.Popen[bytes], out: bytes, err: bytes, start: float) -> BoundedProcResult:
    elapsed = time.monotonic() - start
    if proc.returncode != 0:
        return BoundedProcResult(
            ok=False, refusal_code="SUBPROCESS_FAILED", returncode=proc.returncode,
            stdout=b"", stderr=err, elapsed_seconds=elapsed, pid=proc.pid,
        )
    return BoundedProcResult(
        ok=True, refusal_code=None, returncode=0,
        stdout=out, stderr=err, elapsed_seconds=elapsed, pid=proc.pid,
    )


def _close_pipes(proc: subprocess.Popen[bytes]) -> None:
    for pipe in (proc.stdout, proc.stderr):
        if pipe is not None:
            pipe.close()


def run_bounded_subprocess(
    cmd: list[str],
    budget: ProcBudget,
    cancelled: Callable[[], bool] | None = None,
) -> BoundedProcResult:
    """Run a child process with live stdout/stderr caps, timeout, and cancellation."""
    is_cancelled = cancelled or (lambda: False)
    start = time.monotonic()
    if is_cancelled():
        return _make_abort("CANCELLED", start, 0)
    proc = subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, start_new_session=True,
    )
    deadline = start + budget.timeout_seconds
    try:
        abort_code, out_buf, err_buf = _drain_pipes(proc, budget, deadline, is_cancelled)
        abort_code = abort_code or _wait_for_exit(proc, deadline, is_cancelled)
        if abort_code is not None:
            _terminate_process_group(proc)
            return _make_abort(abort_code, start, proc.pid)
        return _build_exit_result(proc, bytes(out_buf), bytes(err_buf), start)
    finally:
        _terminate_process_group(proc)
        _close_pipes(proc)
