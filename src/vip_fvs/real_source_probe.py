"""Measured, local-only ffprobe boundary for real-source FVS inputs.

This module is deliberately independent of the synthetic Gate-0 inventory
seam.  It records the bytes observed before and after a read-only ``ffprobe``
invocation, retains both the exact subprocess JSON and a canonical projection,
and refuses ambiguous or malformed timing evidence.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._probe_custody_io import (
    ProbeCustodyError,
    create_isolated_probe_root,
    create_private_temp_file,
    ensure_private_directory,
    seal_probe_artifact,
    seal_probe_artifact_from_file,
    stream_hash_regular_nofollow,
    unlink_quiet,
    validate_explicit_run_dir,
    validate_regular_source,
)
from ._probe_json_stream import write_canonical_json_and_digest

DEFAULT_PROBE_TIMEOUT_SECONDS = 600.0
_MAX_STDERR_DETAIL_BYTES = 4096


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


def _bounded_stderr_detail(stderr: Any, *, limit: int = _MAX_STDERR_DETAIL_BYTES) -> str:
    if isinstance(stderr, bytes):
        return stderr[:limit].decode("utf-8", errors="replace")
    return str(stderr)[:limit]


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


def _seal_probe_artifact(path: Path, data: bytes | Path) -> None:
    try:
        if isinstance(data, Path):
            seal_probe_artifact_from_file(path, data)
        else:
            seal_probe_artifact(path, data)
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _publish_probe_artifacts(
    artifact_root: Path,
    raw_probe: bytes | Path,
    canonical: bytes | Path,
) -> tuple[Path, Path]:
    try:
        ensure_private_directory(artifact_root, reason="PROBE_ARTIFACT_REFUSED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc
    raw_ref = artifact_root / "probe-raw.json"
    canonical_ref = artifact_root / "probe-canonical.json"
    _seal_probe_artifact(raw_ref, raw_probe)
    _seal_probe_artifact(canonical_ref, canonical)
    return raw_ref, canonical_ref


def _read_source(path: Path) -> tuple[int, str]:
    try:
        return stream_hash_regular_nofollow(path, reason="LOCAL_SOURCE_REQUIRED")
    except (ProbeCustodyError, OSError, ValueError) as exc:
        raise _refusal("LOCAL_SOURCE_REQUIRED", str(exc)) from exc


def _run_probe_process(
    argv: list[str],
    *,
    timeout_seconds: float | None,
    stdout_file: Any = None,
) -> subprocess.CompletedProcess:
    """Kill and wait for FFprobe after a timeout or interruption while communicating."""
    stdout_target = stdout_file if stdout_file is not None else subprocess.PIPE
    process = subprocess.Popen(argv, shell=False, stdout=stdout_target, stderr=subprocess.PIPE)
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    except BaseException:
        process.kill()
        process.communicate()
        raise
    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)


def _create_spool_file(spool_root: Path, *, prefix: str) -> tuple[int, Path]:
    try:
        return create_private_temp_file(
            spool_root, prefix=prefix, suffix=".json.tmp", reason="PROBE_ARTIFACT_REFUSED",
        )
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


def _write_runner_stdout_to_spool(completed: Any, spool_stream: Any, spool_path: Path) -> None:
    spool_stream.flush()
    if spool_path.stat().st_size > 0:
        return
    stdout = getattr(completed, "stdout", None)
    if stdout is None:
        return
    if isinstance(stdout, bytes):
        spool_stream.write(stdout)
    elif isinstance(stdout, str):
        spool_stream.write(stdout.encode("utf-8"))
    else:
        raise _refusal("PROBE_INVALID_JSON")
    spool_stream.flush()


def _invoke_probe_command(
    argv: list[str],
    *,
    runner: Callable[..., Any] | None,
    timeout_seconds: float | None,
    raw_stream: Any,
) -> Any:
    if runner is not None:
        return runner(
            argv, shell=False, capture_output=True, check=False, timeout=timeout_seconds,
        )
    if timeout_seconds is None:
        return _run_probe_process(argv, timeout_seconds=timeout_seconds, stdout_file=raw_stream)
    return subprocess.run(
        argv,
        shell=False,
        stdout=raw_stream,
        stderr=subprocess.PIPE,
        check=False,
        timeout=timeout_seconds,
    )


def _run_probe_into_stream(
    argv: list[str],
    *,
    runner: Callable[..., Any] | None,
    timeout_seconds: float | None,
    raw_stream: Any,
    raw_spool_path: Path,
) -> None:
    try:
        completed = _invoke_probe_command(
            argv, runner=runner, timeout_seconds=timeout_seconds, raw_stream=raw_stream,
        )
    except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
        raise _refusal("PROBE_NONZERO_EXIT", str(exc)) from exc
    if getattr(completed, "returncode", 1) != 0:
        stderr = getattr(completed, "stderr", b"")
        raise _refusal("PROBE_NONZERO_EXIT", _bounded_stderr_detail(stderr))
    _write_runner_stdout_to_spool(completed, raw_stream, raw_spool_path)
    os.fsync(raw_stream.fileno())


def _execute_probe_to_spool(
    argv: list[str],
    *,
    runner: Callable[..., Any] | None,
    timeout_seconds: float | None,
    spool_root: Path,
) -> Path:
    raw_fd, raw_spool_path = _create_spool_file(spool_root, prefix="probe-raw")
    try:
        with os.fdopen(raw_fd, "wb") as raw_stream:
            raw_fd = -1
            _run_probe_into_stream(
                argv,
                runner=runner,
                timeout_seconds=timeout_seconds,
                raw_stream=raw_stream,
                raw_spool_path=raw_spool_path,
            )
    except BaseException:
        if raw_fd >= 0:
            os.close(raw_fd)
        unlink_quiet(raw_spool_path)
        raise
    return raw_spool_path


def _load_spooled_probe_json(raw_spool_path: Path) -> Mapping[str, Any]:
    try:
        with open(raw_spool_path, encoding="utf-8") as stream:
            payload = json.load(stream)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _refusal("PROBE_INVALID_JSON") from exc
    if not isinstance(payload, Mapping):
        raise _refusal("PROBE_INVALID_JSON")
    return payload


def _stage_canonical_probe(payload: Mapping[str, Any], spool_root: Path) -> tuple[Path, str]:
    canon_fd, canonical_spool_path = _create_spool_file(spool_root, prefix="probe-canonical")
    try:
        probe_digest = write_canonical_json_and_digest(payload, canon_fd)
    except BaseException:
        os.close(canon_fd)
        unlink_quiet(canonical_spool_path)
        raise
    os.close(canon_fd)
    return canonical_spool_path, probe_digest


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


def _validate_probe_timeout(timeout_seconds: float | None) -> None:
    if timeout_seconds is None:
        return
    if type(timeout_seconds) not in (int, float):
        raise _refusal("INVALID_PROBE_TIMEOUT")
    if math.isfinite(timeout_seconds) and timeout_seconds > 0:
        return
    raise _refusal("INVALID_PROBE_TIMEOUT")


def _validate_probe_request(
    source_path: str | Path,
    executable: str | Path,
    source_revision_id: str,
    policy_identity: str,
    timeout_seconds: float | None,
) -> tuple[Path, Path]:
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
    _validate_probe_timeout(timeout_seconds)
    return path, executable_path


def _assert_source_digest_stable(path: Path, expected_size: int, expected_digest: str) -> int:
    current_size, current_digest = _read_source(path)
    if (current_size, current_digest) != (expected_size, expected_digest):
        raise _refusal("SOURCE_DIGEST_MISMATCH")
    return current_size


def _cleanup_spool_artifacts(
    spool_root: Path,
    raw_spool_path: Path | None,
    canonical_spool_path: Path | None,
    *,
    keep_spool_root: bool,
) -> None:
    if raw_spool_path is not None:
        unlink_quiet(raw_spool_path)
    if canonical_spool_path is not None:
        unlink_quiet(canonical_spool_path)
    if not keep_spool_root:
        shutil.rmtree(spool_root, ignore_errors=True)


def _run_spooled_probe(
    path: Path,
    argv: list[str],
    *,
    before_size: int,
    source_digest: str,
    selected_stream_index: int | None,
    validated_run_dir: Path | None,
    runner: Callable[..., Any] | None,
    timeout_seconds: float | None,
) -> tuple[Mapping[str, Any], int, int, int, int, str, Path, Path]:
    spool_root = _resolve_probe_root(None, path.parent)
    raw_spool_path: Path | None = None
    canonical_spool_path: Path | None = None
    keep_spool_root = False
    try:
        raw_spool_path = _execute_probe_to_spool(
            argv, runner=runner, timeout_seconds=timeout_seconds, spool_root=spool_root,
        )
        payload = _load_spooled_probe_json(raw_spool_path)
        stream, stream_index = _select_stream(payload, selected_stream_index)
        num, den = _timebase(stream.get("time_base"))
        after_size = _assert_source_digest_stable(path, before_size, source_digest)

        canonical_spool_path, probe_digest = _stage_canonical_probe(payload, spool_root)
        root = validated_run_dir if validated_run_dir is not None else spool_root
        raw_ref, canonical_ref = _publish_probe_artifacts(
            root / "probe" / probe_digest, raw_spool_path, canonical_spool_path,
        )
        # Publication is part of the measured boundary: a source mutation during
        # artifact creation invalidates the entire observation and fails closed.
        _assert_source_digest_stable(path, before_size, source_digest)
        keep_spool_root = validated_run_dir is None
    finally:
        _cleanup_spool_artifacts(
            spool_root, raw_spool_path, canonical_spool_path, keep_spool_root=keep_spool_root,
        )
    return payload, stream_index, num, den, after_size, probe_digest, raw_ref, canonical_ref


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
    path, executable_path = _validate_probe_request(
        source_path, executable, source_revision_id, policy_identity, timeout_seconds,
    )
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
    (
        payload, stream_index, num, den, after_size, probe_digest, raw_ref, canonical_ref,
    ) = _run_spooled_probe(
        path,
        argv,
        before_size=before_size,
        source_digest=source_digest,
        selected_stream_index=selected_stream_index,
        validated_run_dir=validated_run_dir,
        runner=runner,
        timeout_seconds=timeout_seconds,
    )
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
