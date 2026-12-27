"""Measured, local-only ffprobe boundary for real-source FVS inputs.

This module is deliberately independent of the synthetic Gate-0 inventory
seam.  It records the bytes observed before and after a read-only ``ffprobe``
invocation, retains both the exact subprocess JSON and a canonical projection,
and refuses ambiguous or malformed timing evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any, Callable, Mapping

from ._streaming_digest import stream_file_sha256

DEFAULT_PROBE_TIMEOUT_SECONDS = 600.0
PROBE_SHOW_ENTRIES = (
    "stream=index,id,codec_type,time_base,duration_ts,codec_name,width,height:"
    "format=format_name,duration,size,bit_rate:"
    "frame=stream_index,best_effort_timestamp,pts,pkt_pts,pkt_dts:"
    "packet=stream_index,pts,dts"
)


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


def _read_source(path: Path) -> tuple[int, str]:
    try:
        return stream_file_sha256(path)
    except (OSError, ValueError) as exc:
        raise _refusal("LOCAL_SOURCE_REQUIRED", str(exc)) from exc


def _run_probe_process(
    argv: list[str],
    *,
    timeout_seconds: float | None,
    stdout: Any = subprocess.PIPE,
) -> subprocess.CompletedProcess:
    """Kill and wait for FFprobe after a timeout or interruption while communicating."""
    process = subprocess.Popen(argv, shell=False, stdout=stdout, stderr=subprocess.PIPE)
    try:
        out, stderr = process.communicate(timeout=timeout_seconds)
    except BaseException:
        process.kill()
        process.communicate()
        raise
    return subprocess.CompletedProcess(argv, process.returncode, out, stderr)


def _rmdir_if_empty(directory: Path) -> None:
    try:
        directory.rmdir()
    except OSError:
        pass


def _execute_probe(
    argv: list[str],
    runner: Callable[..., Any] | None,
    timeout_seconds: float | None,
    staged_path: Path | None,
) -> Any:
    if runner is not None:
        return runner(argv, shell=False, capture_output=True, check=False, timeout=timeout_seconds)
    assert staged_path is not None
    with staged_path.open("wb") as handle:
        if timeout_seconds is None:
            return _run_probe_process(argv, timeout_seconds=timeout_seconds, stdout=handle)
        return subprocess.run(
            argv, shell=False, stdout=handle, stderr=subprocess.PIPE, check=False, timeout=timeout_seconds
        )


def _read_staged_probe_json(staged_path: Path | None) -> tuple[Any, None]:
    if staged_path is None:
        raise _refusal("PROBE_INVALID_JSON")
    with staged_path.open("r", encoding="utf-8") as handle:
        return json.load(handle), None


def _parse_probe_output(stdout: Any, staged_path: Path | None) -> tuple[Any, bytes | None]:
    if stdout is None:
        return _read_staged_probe_json(staged_path)
    if isinstance(stdout, bytes):
        return json.loads(stdout.decode("utf-8")), stdout
    if isinstance(stdout, str):
        return json.loads(stdout), stdout.encode("utf-8")
    raise _refusal("PROBE_INVALID_JSON")


def _load_probe_payload(completed: Any, staged_path: Path | None) -> tuple[Mapping[str, Any], bytes | None]:
    stdout = getattr(completed, "stdout", None)
    try:
        payload, raw_probe = _parse_probe_output(stdout, staged_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _refusal("PROBE_INVALID_JSON") from exc
    if not isinstance(payload, Mapping):
        raise _refusal("PROBE_INVALID_JSON")
    return payload, raw_probe


def _publish_probe_artifacts(
    artifact_root: Path,
    canonical: bytes,
    staged_path: Path | None,
    raw_probe: bytes | None,
) -> tuple[Path, Path]:
    artifact_root.mkdir(parents=True, exist_ok=True)
    raw_ref = artifact_root / "probe-raw.json"
    canonical_ref = artifact_root / "probe-canonical.json"
    if raw_probe is None and staged_path is not None:
        try:
            os.link(staged_path, raw_ref)
        except FileExistsError:
            pass
    else:
        raw_ref.write_bytes(raw_probe if raw_probe is not None else b"")
    canonical_ref.write_bytes(canonical)
    return raw_ref, canonical_ref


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
    if not path.is_file():
        raise _refusal("LOCAL_SOURCE_REQUIRED")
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

    before_count, source_digest = _read_source(path)
    # Stream metadata alone cannot support a source-native interval.  Request
    # the presentation records in the same measured payload so downstream
    # preparation can bind its endpoints to observed frame/packet PTS rather
    # than inventing them from a nominal rate or semantic timestamp.
    argv = [
        str(executable_path), "-v", "error", "-of", "json",
        "-show_streams", "-show_format", "-show_frames", "-show_packets",
        "-show_entries", PROBE_SHOW_ENTRIES,
        str(path),
    ]
    root = Path(run_dir) if run_dir is not None else path.parent / ".vip-fvs-probes"
    root_existed = root.exists()
    probe_dir = root / "probe"
    probe_dir_existed = probe_dir.exists()
    staged_path: Path | None = None
    try:
        if runner is None:
            probe_dir.mkdir(parents=True, exist_ok=True)
            fd, raw_temp = tempfile.mkstemp(prefix=".probe-raw.", suffix=".tmp", dir=str(probe_dir))
            os.close(fd)
            staged_path = Path(raw_temp)
        try:
            completed = _execute_probe(argv, runner, timeout_seconds, staged_path)
        except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
            raise _refusal("PROBE_NONZERO_EXIT", str(exc)) from exc
        if getattr(completed, "returncode", 1) != 0:
            stderr = getattr(completed, "stderr", b"")
            detail = stderr.decode("utf-8", errors="replace") if isinstance(stderr, bytes) else str(stderr)
            raise _refusal("PROBE_NONZERO_EXIT", detail)

        payload, raw_probe = _load_probe_payload(completed, staged_path)
        stream, stream_index = _select_stream(payload, selected_stream_index)
        num, den = _timebase(stream.get("time_base"))

        after_count, after_digest = _read_source(path)
        if after_count != before_count or after_digest != source_digest:
            raise _refusal("SOURCE_DIGEST_MISMATCH")

        canonical = (json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        probe_digest = _sha256(canonical)
        artifact_root = probe_dir / probe_digest
        raw_ref, canonical_ref = _publish_probe_artifacts(artifact_root, canonical, staged_path, raw_probe)
        # Publication is part of the measured boundary: a source mutation during
        # artifact creation invalidates the entire observation and fails closed.
        published_count, published_digest = _read_source(path)
        if published_count != before_count or published_digest != source_digest:
            raise _refusal("SOURCE_DIGEST_MISMATCH")
        return RealSourceProbeBinding(
            source_path=path,
            source_revision_id=source_revision_id,
            source_sha256=source_digest,
            source_byte_count=after_count,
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
    finally:
        if staged_path is not None:
            staged_path.unlink(missing_ok=True)
        if not probe_dir_existed:
            _rmdir_if_empty(probe_dir)
        if not root_existed:
            _rmdir_if_empty(root)


def assert_source_unchanged(binding: RealSourceProbeBinding) -> None:
    """Re-hash a measured source and refuse if its bytes changed."""
    try:
        byte_count, digest = stream_file_sha256(binding.source_path)
    except OSError as exc:
        raise _refusal("SOURCE_DIGEST_MISMATCH", str(exc)) from exc
    if byte_count != binding.source_byte_count or digest != binding.source_sha256:
        raise _refusal("SOURCE_DIGEST_MISMATCH")
