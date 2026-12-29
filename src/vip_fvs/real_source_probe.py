"""Measured, local-only ffprobe boundary for real-source FVS inputs.

This module is deliberately independent of the synthetic Gate-0 inventory
seam.  It records the bytes observed before and after a read-only ``ffprobe``
invocation, retains both the exact subprocess JSON and a canonical projection,
and refuses ambiguous or malformed timing evidence.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import selectors
import subprocess
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._ffprobe_stream_parser import FfprobeStreamParseError, FfprobeStreamParser
from ._probe_custody_io import (
    ProbeCustodyError,
    create_isolated_probe_root,
    create_staged_probe_raw_file,
    ensure_private_directory,
    seal_probe_artifact,
    seal_probe_artifact_from_file,
    stream_hash_regular_nofollow,
    unlink_quiet,
    validate_explicit_run_dir,
    validate_regular_source,
)
from .ffprobe_frame_rows import FfprobePayloadShapeError

DEFAULT_PROBE_TIMEOUT_SECONDS = 600.0
_PIPE_CHUNK_SIZE = 65536
_MAX_STDERR_BYTES = 65536
_ORIGINAL_SUBPROCESS_RUN = subprocess.run


class ProbeFailure(RuntimeError):
    """A measured probe failed in the compatibility/unit contract."""


class MeasuredProbeRefusal(ProbeFailure):
    """The real-source boundary refused an unsafe or unusable observation."""


@dataclass(frozen=True)
class RealSourceProbeBinding:
    source_path: Path
    source_revision_id: str
    source_sha256: str
    source_byte_count: int
    selected_stream_index: int
    timebase_num: int
    timebase_den: int
    ffprobe_json: Mapping[str, Any]
    probe_digest: str
    probe_artifact_ref: str
    raw_probe_artifact_ref: str
    canonical_probe_artifact_ref: str
    policy_identity: str | None = None
    source_locator: str | None = None
    snapshot_evidence: Mapping[str, Any] | None = None

    @property
    def time_base(self) -> tuple[int, int]:
        return self.timebase_num, self.timebase_den

    @property
    def probe_ref(self) -> str:
        """Compatibility name used by Gate-0 probe evidence consumers."""
        return self.probe_artifact_ref


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _refusal(reason: str, detail: str = "") -> MeasuredProbeRefusal:
    # Keep the original source-adapter vocabulary in the message while
    # exposing the more specific measured-boundary reason used by adversarial
    # callers.  Both names describe the same fail-closed outcome.
    compatibility = {
        "PROBE_NONZERO_EXIT": "SOURCE_PROBE_FAILED",
        "PROBE_INVALID_JSON": "SOURCE_PROBE_MALFORMED",
        "NO_VIDEO_STREAM": "NO_ELIGIBLE_VIDEO_STREAM",
    }.get(reason)
    label = f"{compatibility} {reason}" if compatibility else reason
    return MeasuredProbeRefusal(f"{label}{(': ' + detail) if detail else ''}")


def _validate_local_source(path: Path) -> None:
    try:
        validate_regular_source(path, reason="LOCAL_SOURCE_REQUIRED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _validate_optional_run_dir(run_dir: str | Path | None, source_parent: Path) -> Path | None:
    if run_dir is None:
        return None
    try:
        return validate_explicit_run_dir(run_dir, source_parent)
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _resolve_probe_root(validated_run_dir: Path | None, source_parent: Path) -> Path:
    if validated_run_dir is not None:
        return validated_run_dir
    try:
        return create_isolated_probe_root(source_parent)
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _seal_probe_artifact(path: Path, data: bytes) -> None:
    try:
        seal_probe_artifact(path, data)
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _seal_probe_artifact_from_file(path: Path, staged_path: Path) -> None:
    try:
        seal_probe_artifact_from_file(path, staged_path)
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _publish_probe_artifacts(
    artifact_root: Path,
    staged_raw_path: Path,
    canonical: bytes,
) -> tuple[Path, Path]:
    try:
        ensure_private_directory(artifact_root, reason="PROBE_ARTIFACT_REFUSED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc
    raw_ref = artifact_root / "probe-raw.json"
    canonical_ref = artifact_root / "probe-canonical.json"
    _seal_probe_artifact_from_file(raw_ref, staged_raw_path)
    _seal_probe_artifact(canonical_ref, canonical)
    return raw_ref, canonical_ref


def _read_source(path: Path) -> tuple[int, str]:
    try:
        return stream_hash_regular_nofollow(path, reason="LOCAL_SOURCE_REQUIRED")
    except (ProbeCustodyError, OSError, ValueError) as exc:
        raise _refusal("LOCAL_SOURCE_REQUIRED", str(exc)) from exc


def _write_all_fd(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    while written < len(view):
        written += os.write(fd, view[written:])


def _close_fd_quiet(fd: int) -> None:
    if fd >= 0:
        try:
            os.close(fd)
        except OSError:
            pass


def _kill_and_reap(process: subprocess.Popen[bytes]) -> None:
    process.kill()
    for pipe in (process.stdout, process.stderr):
        if pipe is not None:
            try:
                pipe.close()
            except OSError:
                pass
    process.wait()


def _remaining_timeout(deadline: float | None, argv: list[str], timeout_seconds: float | None) -> float | None:
    if deadline is None:
        return None
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired(argv, timeout_seconds or 0.0)
    return remaining


def _feed_stdout_chunk(chunk: bytes, raw_fd: int, state: dict[str, Any]) -> None:
    _write_all_fd(raw_fd, chunk)
    if state["parse_error"] is not None:
        return
    try:
        state["parser"].feed(chunk)
    except (FfprobeStreamParseError, FfprobePayloadShapeError) as exc:
        state["parse_error"] = exc


def _append_bounded_stderr(chunk: bytes, state: dict[str, Any]) -> None:
    remaining = _MAX_STDERR_BYTES - state["stderr_size"]
    if remaining <= 0:
        return
    part = chunk[:remaining]
    state["stderr_chunks"].append(part)
    state["stderr_size"] += len(part)


def _drain_pipe_chunk(
    key_data: str,
    fd: int,
    raw_fd: int,
    state: dict[str, Any],
) -> bool:
    chunk = os.read(fd, _PIPE_CHUNK_SIZE)
    if not chunk:
        return False
    if key_data == "stdout":
        _feed_stdout_chunk(chunk, raw_fd, state)
    else:
        _append_bounded_stderr(chunk, state)
    return True


def _pump_selector_pipes(
    selector: selectors.BaseSelector,
    deadline: float | None,
    raw_fd: int,
    state: dict[str, Any],
) -> None:
    while selector.get_map():
        wait_for = _remaining_timeout(deadline, state["argv"], state["timeout_seconds"])
        events = selector.select(timeout=wait_for)
        if not events:
            raise subprocess.TimeoutExpired(state["argv"], state["timeout_seconds"] or 0.0)
        for key, _ in events:
            if not _drain_pipe_chunk(key.data, key.fd, raw_fd, state):
                selector.unregister(key.fileobj)


def _run_probe_process_streaming(
    argv: list[str],
    *,
    timeout_seconds: float | None,
    raw_fd: int,
    parser: FfprobeStreamParser,
) -> tuple[int, bytes, Exception | None]:
    """Stream FFprobe stdout directly to ``raw_fd`` and ``parser`` with strict timeout and reap."""
    process = subprocess.Popen(argv, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    deadline = None if timeout_seconds is None else time.monotonic() + timeout_seconds
    state: dict[str, Any] = {
        "argv": argv,
        "timeout_seconds": timeout_seconds,
        "parser": parser,
        "parse_error": None,
        "stderr_chunks": [],
        "stderr_size": 0,
    }
    try:
        assert process.stdout is not None and process.stderr is not None
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, "stdout")
            selector.register(process.stderr, selectors.EVENT_READ, "stderr")
            _pump_selector_pipes(selector, deadline, raw_fd, state)
        wait_for = _remaining_timeout(deadline, argv, timeout_seconds)
        returncode = process.wait(timeout=wait_for)
        return returncode, b"".join(state["stderr_chunks"]), state["parse_error"]
    except BaseException:
        _kill_and_reap(process)
        raise


def _run_probe_process(argv: list[str], *, timeout_seconds: float | None) -> subprocess.CompletedProcess:
    """Compatibility seam preserved for monkeypatch tests; production uses streaming pipes."""
    process = subprocess.Popen(argv, shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except BaseException:
        process.kill()
        process.communicate()
        raise
    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)


_DEFAULT_RUN_PROBE_PROCESS = _run_probe_process


def _feed_chunk_to_stage(chunk: bytes, raw_fd: int, parser: FfprobeStreamParser) -> None:
    _write_all_fd(raw_fd, chunk)
    parser.feed(chunk)


def _coerce_chunk_bytes(chunk: Any) -> bytes:
    if isinstance(chunk, bytes):
        return chunk
    if isinstance(chunk, str):
        return chunk.encode("utf-8")
    raise _refusal("PROBE_INVALID_JSON")


def _drain_reader_stdout(read_fn: Callable[[int], Any], raw_fd: int, parser: FfprobeStreamParser) -> None:
    while True:
        chunk = read_fn(_PIPE_CHUNK_SIZE)
        if not chunk:
            return
        _feed_chunk_to_stage(_coerce_chunk_bytes(chunk), raw_fd, parser)


def _stream_completed_stdout(stdout: Any, raw_fd: int, parser: FfprobeStreamParser) -> None:
    read_fn = getattr(stdout, "read", None)
    if callable(read_fn):
        _drain_reader_stdout(read_fn, raw_fd, parser)
        return
    raw_bytes = _coerce_chunk_bytes(stdout)
    for offset in range(0, len(raw_bytes), _PIPE_CHUNK_SIZE):
        _feed_chunk_to_stage(raw_bytes[offset:offset + _PIPE_CHUNK_SIZE], raw_fd, parser)


def _finish_parser(parser: FfprobeStreamParser) -> dict[str, Any]:
    try:
        return parser.finish()
    except (FfprobeStreamParseError, FfprobePayloadShapeError) as exc:
        raise _refusal("PROBE_INVALID_JSON", str(exc)) from exc


def _run_streaming_probe(
    argv: list[str], timeout_seconds: float | None, raw_fd: int, parser: FfprobeStreamParser,
) -> dict[str, Any]:
    try:
        returncode, stderr, parse_error = _run_probe_process_streaming(
            argv, timeout_seconds=timeout_seconds, raw_fd=raw_fd, parser=parser,
        )
    except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
        raise _refusal("PROBE_NONZERO_EXIT", str(exc)) from exc
    if returncode != 0:
        raise _refusal("PROBE_NONZERO_EXIT", stderr.decode("utf-8", errors="replace"))
    if parse_error is not None:
        raise _refusal("PROBE_INVALID_JSON", str(parse_error)) from parse_error
    return _finish_parser(parser)


def _invoke_injected_runner(
    argv: list[str], timeout_seconds: float | None, runner: Callable[..., Any] | None,
) -> Any:
    if runner is not None:
        return runner(argv, shell=False, capture_output=True, check=False, timeout=timeout_seconds)
    if _run_probe_process is not _DEFAULT_RUN_PROBE_PROCESS:
        return _run_probe_process(argv, timeout_seconds=timeout_seconds)
    return subprocess.run(argv, shell=False, capture_output=True, check=False, timeout=timeout_seconds)


def _run_injected_probe(
    argv: list[str],
    *,
    timeout_seconds: float | None,
    runner: Callable[..., Any] | None,
    raw_fd: int,
) -> dict[str, Any]:
    parser = FfprobeStreamParser()
    try:
        completed = _invoke_injected_runner(argv, timeout_seconds, runner)
    except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
        raise _refusal("PROBE_NONZERO_EXIT", str(exc)) from exc
    if getattr(completed, "returncode", 1) != 0:
        stderr = getattr(completed, "stderr", b"")
        detail = stderr.decode("utf-8", errors="replace") if isinstance(stderr, bytes) else str(stderr)
        raise _refusal("PROBE_NONZERO_EXIT", detail)
    try:
        _stream_completed_stdout(getattr(completed, "stdout", b""), raw_fd, parser)
        return parser.finish()
    except (FfprobeStreamParseError, FfprobePayloadShapeError, UnicodeDecodeError) as exc:
        raise _refusal("PROBE_INVALID_JSON", str(exc)) from exc


def _use_injected_probe(runner: Callable[..., Any] | None) -> bool:
    if runner is not None:
        return True
    return (
        subprocess.run is not _ORIGINAL_SUBPROCESS_RUN
        or _run_probe_process is not _DEFAULT_RUN_PROBE_PROCESS
    )


def _execute_probe_and_parse(
    argv: list[str],
    *,
    timeout_seconds: float | None,
    runner: Callable[..., Any] | None,
    raw_fd: int,
) -> dict[str, Any]:
    if not _use_injected_probe(runner):
        return _run_streaming_probe(argv, timeout_seconds, raw_fd, FfprobeStreamParser())
    return _run_injected_probe(
        argv, timeout_seconds=timeout_seconds, runner=runner, raw_fd=raw_fd,
    )


def _timebase(value: Any) -> tuple[int, int]:
    if isinstance(value, str):
        match = re.fullmatch(r"([0-9]+)\/([0-9]+)", value.strip())
        if not match:
            raise _refusal("INVALID_TIMEBASE")
        num, den = (int(match.group(1)), int(match.group(2)))
    elif isinstance(value, Mapping):
        num, den = value.get("num"), value.get("den")
        if (isinstance(num, bool) or not isinstance(num, int)
                or isinstance(den, bool) or not isinstance(den, int)):
            raise _refusal("INVALID_TIMEBASE")
    else:
        raise _refusal("INVALID_TIMEBASE")
    if num <= 0 or den <= 0:
        raise _refusal("INVALID_TIMEBASE")
    return num, den


def _select_stream(payload: Mapping[str, Any], selected: int | None) -> tuple[Mapping[str, Any], int]:
    streams = payload.get("streams")
    if not isinstance(streams, list):
        raise _refusal("NO_VIDEO_STREAM")
    videos = [stream for stream in streams if isinstance(stream, Mapping) and stream.get("codec_type") == "video"]
    if not videos:
        raise _refusal("NO_VIDEO_STREAM")
    if selected is None:
        if len(videos) != 1:
            raise _refusal("AMBIGUOUS_VIDEO_STREAM")
        stream = videos[0]
    else:
        stream = next((item for item in videos if item.get("index") == selected), None)
        if stream is None:
            raise _refusal("NO_VIDEO_STREAM")
    try:
        index = int(stream["index"])
    except (KeyError, TypeError, ValueError) as exc:
        raise _refusal("NO_VIDEO_STREAM") from exc
    return stream, index


def probe_real_source(
    source_path: str | Path,
    *,
    executable: str | Path,
    timeout_seconds: float | None = DEFAULT_PROBE_TIMEOUT_SECONDS,
    selected_stream_index: int | None = None,
    source_revision_id: str,
    policy_identity: str,
    run_dir: str | Path | None = None,
    runner: Callable[..., Any] | None = None,
    source_locator: str | None = None,
    snapshot_evidence: Mapping[str, Any] | None = None,
) -> RealSourceProbeBinding:
    """Probe one local path with explicit argv and persist measured evidence.

    ``runner`` is a test seam only.  The production default is
    :func:`subprocess.run` with shell execution disabled and captured output.
    No URL/protocol locator is ever passed to the subprocess.
    """
    raw_locator = str(source_path)
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", raw_locator) or "://" in raw_locator:
        raise _refusal("LOCAL_SOURCE_REQUIRED")
    path = Path(source_path)
    _validate_local_source(path)
    executable_path = Path(executable)
    # A bare executable name delegates resolution to the ambient PATH.  The
    # measured boundary accepts only a caller-provided path (absolute or
    # explicitly relative with at least one path component).
    if not str(executable).strip() or executable_path.name == str(executable).strip():
        raise _refusal("EXPLICIT_EXECUTABLE_REQUIRED")
    if not isinstance(source_revision_id, str) or not source_revision_id.strip():
        raise _refusal("SOURCE_REVISION_REQUIRED")
    if not isinstance(policy_identity, str) or not policy_identity.strip():
        raise _refusal("POLICY_IDENTITY_REQUIRED")
    if timeout_seconds is not None:
        valid_timeout = False
        if type(timeout_seconds) is int:
            valid_timeout = timeout_seconds > 0
        elif type(timeout_seconds) is float:
            valid_timeout = math.isfinite(timeout_seconds) and timeout_seconds > 0
        if not valid_timeout:
            raise _refusal("INVALID_PROBE_TIMEOUT")

    validated_run_dir = _validate_optional_run_dir(run_dir, path.parent)
    before_size, source_digest = _read_source(path)
    # Stream metadata alone cannot support a source-native interval.  Request
    # the presentation records in the same measured payload so downstream
    # preparation can bind its endpoints to observed frame/packet PTS rather
    # than inventing them from a nominal rate or semantic timestamp.
    argv = [
        str(executable_path), "-v", "error", "-of", "json",
        "-show_streams", "-show_format", "-show_frames", "-show_packets",
        str(path),
    ]
    staged_fd = -1
    staged_raw_path: Path | None = None
    try:
        try:
            staged_fd, staged_raw_path = create_staged_probe_raw_file()
        except OSError as exc:
            raise _refusal("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
        payload = _execute_probe_and_parse(
            argv, timeout_seconds=timeout_seconds, runner=runner, raw_fd=staged_fd,
        )
        os.fsync(staged_fd)
        os.close(staged_fd)
        staged_fd = -1

        stream, stream_index = _select_stream(payload, selected_stream_index)
        num, den = _timebase(stream.get("time_base"))

        after_size, after_digest = _read_source(path)
        if after_size != before_size or after_digest != source_digest:
            raise _refusal("SOURCE_DIGEST_MISMATCH")

        canonical = (
            json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        ).encode("utf-8")
        probe_digest = _sha256(canonical)
        root = _resolve_probe_root(validated_run_dir, path.parent)
        artifact_root = root / "probe" / probe_digest
        raw_ref, canonical_ref = _publish_probe_artifacts(artifact_root, staged_raw_path, canonical)
    finally:
        _close_fd_quiet(staged_fd)
        if staged_raw_path is not None:
            unlink_quiet(staged_raw_path)

    # Publication is part of the measured boundary: a source mutation during
    # artifact creation invalidates the entire observation and fails closed.
    published_size, published_digest = _read_source(path)
    if published_size != before_size or published_digest != source_digest:
        raise _refusal("SOURCE_DIGEST_MISMATCH")
    return RealSourceProbeBinding(
        source_path=path,
        source_revision_id=source_revision_id,
        source_sha256=source_digest,
        source_byte_count=after_size,
        selected_stream_index=stream_index,
        timebase_num=num,
        timebase_den=den,
        ffprobe_json=dict(payload),
        probe_digest=probe_digest,
        probe_artifact_ref=str(canonical_ref),
        raw_probe_artifact_ref=str(raw_ref),
        canonical_probe_artifact_ref=str(canonical_ref),
        policy_identity=policy_identity,
        source_locator=source_locator or str(path),
        snapshot_evidence=dict(snapshot_evidence) if snapshot_evidence is not None else None,
    )


def assert_source_unchanged(binding: RealSourceProbeBinding) -> None:
    """Re-hash a measured source and refuse if its bytes changed."""
    try:
        current_size, current_digest = stream_hash_regular_nofollow(
            binding.source_path, reason="SOURCE_DIGEST_MISMATCH",
        )
    except (ProbeCustodyError, OSError) as exc:
        raise _refusal("SOURCE_DIGEST_MISMATCH", str(exc)) from exc
    if current_size != binding.source_byte_count or current_digest != binding.source_sha256:
        raise _refusal("SOURCE_DIGEST_MISMATCH")
