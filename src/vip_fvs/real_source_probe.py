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
import shutil
import subprocess
import tempfile
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._probe_custody_io import (
    ProbeCustodyError,
    _fsync_dir_nofollow,
    create_isolated_probe_root,
    ensure_private_directory,
    reject_symlink_ancestors,
    seal_probe_artifact,
    stream_hash_regular_nofollow,
    validate_explicit_run_dir,
    validate_regular_source,
)
from ._streaming_hash import STREAM_SHA256_CHUNK_SIZE, stream_file_sha256
from .ffprobe_frame_rows import FfprobePayloadShapeError
from .probe_pts_index import (
    build_compact_pts_index,
    canonical_pts_index_bytes,
    stream_parse_raw_probe,
)

DEFAULT_PROBE_TIMEOUT_SECONDS = 600.0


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
    raw_probe_digest: str | None = None
    pts_index_artifact_ref: str | None = None
    pts_index_digest: str | None = None
    pts_index: Mapping[str, Any] | None = None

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


def _hash_source(path: Path) -> tuple[int, str]:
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


def _create_streamed_sibling_temp(staged_path: Path, dest_path: Path) -> Path:
    temp_dest = dest_path.parent / f".{dest_path.name}.{uuid.uuid4().hex}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = -1
    try:
        fd = os.open(os.fspath(temp_dest), flags, 0o600)
        with staged_path.open("rb") as src, os.fdopen(fd, "wb") as dst:
            fd = -1
            shutil.copyfileobj(src, dst, STREAM_SHA256_CHUNK_SIZE)
            dst.flush()
            os.fsync(dst.fileno())
    except OSError as exc:
        if fd >= 0:
            os.close(fd)
        temp_dest.unlink(missing_ok=True)
        raise _refusal("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    return temp_dest


def _verify_existing_streamed_artifact(
    dest_path: Path,
    *,
    expected_byte_count: int,
    expected_sha256: str,
) -> None:
    try:
        existing_size, existing_sha = stream_hash_regular_nofollow(
            dest_path, reason="PROBE_ARTIFACT_CONFLICT",
        )
    except (ProbeCustodyError, OSError) as exc:
        raise _refusal("PROBE_ARTIFACT_CONFLICT", str(exc)) from exc
    if existing_size != expected_byte_count or existing_sha != expected_sha256:
        raise _refusal("PROBE_ARTIFACT_CONFLICT", dest_path.name)


def _publish_streamed_file(
    staged_path: Path,
    dest_path: Path,
    *,
    expected_byte_count: int,
    expected_sha256: str,
) -> None:
    """Publish a staged raw probe file exclusively and atomically without loading it into RAM."""
    try:
        reject_symlink_ancestors(dest_path, reason="PROBE_ARTIFACT_REFUSED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc
    temp_dest = _create_streamed_sibling_temp(staged_path, dest_path)
    try:
        os.link(os.fspath(temp_dest), os.fspath(dest_path))
    except FileExistsError:
        _verify_existing_streamed_artifact(
            dest_path,
            expected_byte_count=expected_byte_count,
            expected_sha256=expected_sha256,
        )
    except OSError as exc:
        raise _refusal("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    finally:
        temp_dest.unlink(missing_ok=True)
    try:
        _fsync_dir_nofollow(dest_path.parent, reason="PROBE_ARTIFACT_REFUSED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc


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


def _write_captured_stdout_if_present(completed: Any, staged_raw: Path) -> None:
    """Populate staged raw file when a test runner/monkeypatch returned in-memory stdout."""
    stdout = getattr(completed, "stdout", None)
    if stdout is None:
        return
    if staged_raw.exists() and staged_raw.stat().st_size > 0:
        return
    if isinstance(stdout, bytes):
        staged_raw.write_bytes(stdout)
    elif isinstance(stdout, str):
        staged_raw.write_bytes(stdout.encode("utf-8"))
    else:
        raise _refusal("PROBE_INVALID_JSON")


def _validate_probe_inputs(
    source_path: str | Path,
    executable: str | Path,
    timeout_seconds: float | None,
    source_revision_id: str,
    policy_identity: str,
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
    if timeout_seconds is not None and not _is_valid_timeout(timeout_seconds):
        raise _refusal("INVALID_PROBE_TIMEOUT")
    return path, executable_path

def _is_valid_timeout(timeout_seconds: float) -> bool:
    if type(timeout_seconds) is int:
        return timeout_seconds > 0
    if type(timeout_seconds) is float:
        return math.isfinite(timeout_seconds) and timeout_seconds > 0
    return False


def _execute_probe_to_staged_file(
    argv: list[str],
    staged_raw: Path,
    *,
    timeout_seconds: float | None,
    runner: Callable[..., Any] | None,
) -> None:
    try:
        if runner is not None:
            completed = runner(argv, shell=False, capture_output=True, check=False, timeout=timeout_seconds)
        elif timeout_seconds is None:
            with staged_raw.open("wb") as raw_handle:
                completed = _run_probe_process(
                    argv, timeout_seconds=timeout_seconds, stdout_file=raw_handle,
                )
        else:
            with staged_raw.open("wb") as raw_handle:
                completed = subprocess.run(
                    argv, shell=False, stdout=raw_handle, stderr=subprocess.PIPE,
                    check=False, timeout=timeout_seconds,
                )
    except (OSError, subprocess.SubprocessError, TimeoutError) as exc:
        raise _refusal("PROBE_NONZERO_EXIT", str(exc)) from exc
    if getattr(completed, "returncode", 1) != 0:
        stderr = getattr(completed, "stderr", b"")
        detail = stderr.decode("utf-8", errors="replace") if isinstance(stderr, bytes) else str(stderr)
        raise _refusal("PROBE_NONZERO_EXIT", detail)
    _write_captured_stdout_if_present(completed, staged_raw)
    if not staged_raw.is_file():
        raise _refusal("PROBE_INVALID_JSON")


def _parse_staged_probe(staged_raw: Path) -> tuple[int, str, Any, dict[str, Any]]:
    try:
        raw_byte_count, raw_digest = stream_file_sha256(staged_raw)
    except OSError as exc:
        raise _refusal("PROBE_INVALID_JSON", str(exc)) from exc
    try:
        parsed = stream_parse_raw_probe(staged_raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, FfprobePayloadShapeError) as exc:
        raise _refusal("PROBE_INVALID_JSON") from exc
    compact_ffprobe_json: dict[str, Any] = {}
    if parsed.has_streams:
        compact_ffprobe_json["streams"] = parsed.streams
    if parsed.has_format:
        compact_ffprobe_json["format"] = parsed.format_info
    return raw_byte_count, raw_digest, parsed, compact_ffprobe_json


def _publish_staged_probe_artifacts(
    staged_raw: Path,
    *,
    raw_byte_count: int,
    raw_digest: str,
    parsed: Any,
    validated_run_dir: Path | None,
    source_path: Path,
) -> tuple[dict[str, Any], str, Path, Path]:
    pts_index = build_compact_pts_index(
        raw_probe_sha256=raw_digest,
        raw_probe_byte_count=raw_byte_count,
        parsed=parsed,
    )
    pts_index_bytes = canonical_pts_index_bytes(pts_index)
    probe_digest = _sha256(pts_index_bytes)
    root = _resolve_probe_root(validated_run_dir, source_path.parent)
    artifact_root = root / "probe" / probe_digest
    try:
        ensure_private_directory(artifact_root, reason="PROBE_ARTIFACT_REFUSED")
    except ProbeCustodyError as exc:
        raise _refusal(exc.reason, exc.detail) from exc
    raw_ref = artifact_root / "probe-raw.json"
    pts_index_ref = artifact_root / "probe-pts-index.json"
    _publish_streamed_file(
        staged_raw, raw_ref,
        expected_byte_count=raw_byte_count,
        expected_sha256=raw_digest,
    )
    _seal_probe_artifact(pts_index_ref, pts_index_bytes)
    return pts_index, probe_digest, raw_ref, pts_index_ref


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

    ``runner`` is a test seam only.  The production default redirects FFprobe
    stdout directly to a staged file on disk (``probe-raw.json``) with shell
    execution disabled, stream-hashes it in 1 MiB chunks, and stream-parses it
    into a versioned, canonical, SHA-256-sealed compact PTS index artifact
    (``probe-pts-index.json``).  No URL/protocol locator is ever passed to the
    subprocess.
    """
    path, executable_path = _validate_probe_inputs(
        source_path, executable, timeout_seconds, source_revision_id, policy_identity,
    )
    validated_run_dir = _validate_optional_run_dir(run_dir, path.parent)
    before_count, source_digest = _hash_source(path)
    # Stream metadata alone cannot support a source-native interval.  Request
    # the presentation records in the same measured payload so downstream
    # preparation can bind its endpoints to observed frame/packet PTS rather
    # than inventing them from a nominal rate or semantic timestamp.
    argv = [
        str(executable_path), "-v", "error", "-of", "json",
        "-show_streams", "-show_format", "-show_frames", "-show_packets",
        str(path),
    ]
    with tempfile.TemporaryDirectory(prefix="vip-fvs-probe-stage-") as stage_dir:
        staged_raw = Path(stage_dir) / "probe-raw.json"
        _execute_probe_to_staged_file(
            argv, staged_raw, timeout_seconds=timeout_seconds, runner=runner,
        )
        raw_byte_count, raw_digest, parsed, compact_ffprobe_json = _parse_staged_probe(staged_raw)
        stream, stream_index = _select_stream(compact_ffprobe_json, selected_stream_index)
        num, den = _timebase(stream.get("time_base"))

        after_count, after_digest = _hash_source(path)
        if after_count != before_count or after_digest != source_digest:
            raise _refusal("SOURCE_DIGEST_MISMATCH")

        pts_index, probe_digest, raw_ref, pts_index_ref = _publish_staged_probe_artifacts(
            staged_raw,
            raw_byte_count=raw_byte_count,
            raw_digest=raw_digest,
            parsed=parsed,
            validated_run_dir=validated_run_dir,
            source_path=path,
        )

    # Publication is part of the measured boundary: a source mutation during
    # artifact creation invalidates the entire observation and fails closed.
    published_count, published_digest = _hash_source(path)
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
        ffprobe_json=compact_ffprobe_json,
        probe_digest=probe_digest,
        probe_artifact_ref=str(pts_index_ref),
        raw_probe_artifact_ref=str(raw_ref),
        canonical_probe_artifact_ref=str(pts_index_ref),
        policy_identity=policy_identity,
        source_locator=source_locator or str(path),
        snapshot_evidence=dict(snapshot_evidence) if snapshot_evidence is not None else None,
        raw_probe_digest=raw_digest,
        pts_index_artifact_ref=str(pts_index_ref),
        pts_index_digest=probe_digest,
        pts_index=pts_index,
    )


def assert_source_unchanged(binding: RealSourceProbeBinding) -> None:
    """Re-hash a measured source in 1 MiB chunks and refuse if its bytes changed."""
    try:
        current_size, current_digest = stream_hash_regular_nofollow(
            binding.source_path, reason="SOURCE_DIGEST_MISMATCH",
        )
    except (ProbeCustodyError, OSError) as exc:
        raise _refusal("SOURCE_DIGEST_MISMATCH", str(exc)) from exc
    if current_size != binding.source_byte_count or current_digest != binding.source_sha256:
        raise _refusal("SOURCE_DIGEST_MISMATCH")
