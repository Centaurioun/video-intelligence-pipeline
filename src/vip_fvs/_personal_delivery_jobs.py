"""Private job, playback-probe, owner-socket, and CLI helpers for personal_delivery."""
from __future__ import annotations

import errno
import fcntl
import json
import logging
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from .personal_library_jobs import ExecutionObservation
from .personal_model_client import PersonalModelExecutionError


PREPARATION_ERROR_CODES = frozenset({
    "STAGING_EXHAUSTED",
    "SAMPLE_LIMIT_EXCEEDED",
    "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED",
    "CONCURRENT_WRITER",
    "DECODE_FAILED",
    "DECODE_TIMEOUT",
    "INVALID_SOURCE_INVENTORY",
    "UNVERIFIED_NATIVE_TIMING",
})

_ERROR_CODE_PATTERN = re.compile(r"[A-Z][A-Z0-9_]{1,63}")


class TerminalExecutionObserver:
    """Observation adapter marking a cancelled execution as no longer running."""

    def __init__(self, job_id: str, execution_id: str) -> None:
        self._job_id = job_id
        self._execution_id = execution_id

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        matched = (job_id, execution_id) == (self._job_id, self._execution_id)
        return ExecutionObservation(matched, job_id, execution_id, running=False)


def bounded_job_error_code(exc: Exception, default: str) -> str:
    raw = getattr(exc, "code", None)
    if not isinstance(raw, str) or not raw:
        raw = str(exc)
    code = raw.partition(":")[0].strip()
    if _ERROR_CODE_PATTERN.fullmatch(code) is not None:
        return code
    return default


def job_error_path(state: Path, job_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", job_id)
    return state / f"job-error-{safe}.json"


def write_job_error_file(state: Path, job_id: str, code: str) -> None:
    if not state.is_dir():
        return
    target = job_error_path(state, job_id)
    fd, tmp_name = tempfile.mkstemp(dir=state, prefix=".tmp-job-err-")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"job_id": job_id, "error_code": code}, handle)
        os.replace(tmp_name, target)
    except OSError:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass


def read_job_error_file(state: Path, job_id: str) -> str | None:
    path = job_error_path(state, job_id)
    if not os.path.lexists(path) or path.is_symlink():
        return None
    try:
        from .source_adapter import _read_regular_file_bytes
        raw = _read_regular_file_bytes(
            path, allowed_root=state, max_bytes=1024, code_prefix="JOB_ERROR_RECORD",
        )
        data = json.loads(raw)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("job_id") != job_id:
        return None
    code = data.get("error_code")
    if isinstance(code, str) and _ERROR_CODE_PATTERN.fullmatch(code):
        return code
    return None


def is_cancellation_model_error(exc: Exception, jobs, job_id: str) -> bool:
    if not isinstance(exc, PersonalModelExecutionError):
        return False
    code = getattr(exc, "code", str(exc))
    return code in {"CANCELED", "WORKER_REQUEST_CANCELED"} and jobs.get(job_id).state == "CANCELLING"


def bind_preview_generation(
    preview_service,
    library_id: str,
    staging_generation_id: str,
    manifest_sha256: str,
) -> bool:
    try:
        preview_service.bind_generation(library_id, staging_generation_id, manifest_sha256)
        return True
    except OSError:
        logging.warning(
            "Preview generation binding failed for %s -> %s",
            staging_generation_id,
            manifest_sha256,
        )
        return False


def record_process_failure(jobs, job_id: str, exc: Exception, *, read_job_error, record_job_error) -> None:
    current_job = jobs.get(job_id)
    if current_job.state == "PREPARING":
        code = str(exc)
        if code not in PREPARATION_ERROR_CODES:
            code = "PREPARATION_FAILED"
        jobs.transition(job_id, "FAILED", error_code=code)
    elif current_job.state in {"RUNNING", "CANCELLING"}:
        jobs.transition(job_id, "FAILED", error_code=bounded_job_error_code(exc, "INDEXING_FAILED"))
    elif current_job.state == "COMPLETE" and read_job_error(job_id) is None:
        record_job_error(job_id, bounded_job_error_code(exc, "PUBLICATION_FAILED"))
    else:
        logging.error("Library operation ended in %s (%s)", current_job.state, type(exc).__name__)


def resolve_relative_media_path(root_path: Path, window: dict) -> Path:
    rel = window.get("relative_path")
    if not isinstance(rel, str) or not rel:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return root_path / rel_path


def stage_playback_target(fd: int, path: Path, window: dict, stage: Path | None):
    if stage is None:
        return None, path
    from .personal_production import _stage_verified_copy

    expected_sha256 = window.get("source_sha256")
    if not isinstance(expected_sha256, str) or not expected_sha256:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    copy_dir, copy_path = _stage_verified_copy(fd, stage, expected_sha256)
    staged_stat = os.lstat(copy_path)
    if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
        copy_dir.cleanup()
        raise ValueError("INVALID_STAGING_FILE")
    return copy_dir, copy_path


def probe_video_stream(probe_target: Path) -> dict:
    ffprobe = os.environ.get("VIP_FFPROBE") or shutil.which("ffprobe")
    if not ffprobe:
        raise ValueError("FFPROBE_UNAVAILABLE")
    raw = subprocess.check_output([
        ffprobe, "-v", "error",
        "-protocol_whitelist", "file",
        "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
        "-select_streams", "V:0",
        "-show_entries", "stream=index,time_base,start_pts,duration_ts",
        "-of", "json", str(probe_target),
    ], timeout=15)
    stream, = json.loads(raw)["streams"]
    return stream


def validate_playback_stream(stream: dict, window: dict, stream_timing_fn):
    tb, start, end = stream_timing_fn(stream)
    same_index = stream["index"] == window["stream_index"]
    in_range = start <= window["start_pts"] < end
    same_tb = (tb.numerator, tb.denominator) == (window["timebase_num"], window["timebase_den"])
    if not (same_index and in_range and same_tb):
        raise ValueError("PLAYBACK_TIMING_MISMATCH")
    return tb, start


def validate_owner_socket_entry(sock_path: Path) -> None:
    info = os.lstat(sock_path)
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
        raise RuntimeError("OWNER_SOCKET_INVALID")


def _open_orphan_lock_fd(lock_path: Path) -> int | None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(lock_path, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID") from exc
        raise


def validate_orphan_mps_lock(mps_lock_path: Path | None) -> None:
    from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path

    lock_path = Path(mps_lock_path) if mps_lock_path is not None else resolve_trusted_global_mps_lock_path()
    lock_fd = _open_orphan_lock_fd(lock_path)
    if lock_fd is None:
        return
    try:
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid():
            raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID")
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("OWNER_ORPHAN_LOCK_BUSY") from exc
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
    finally:
        os.close(lock_fd)


def _is_valid_workspace_root(workspace: Path) -> bool:
    if not workspace.is_absolute() or workspace.resolve() != workspace:
        return False
    if not workspace.exists():
        return False
    ws_stat = workspace.stat()
    return ws_stat.st_uid == os.getuid() and not (ws_stat.st_mode & 0o077)


def _is_valid_release_path(workspace: Path, release: Path, module_file: Path) -> bool:
    if release.parent != workspace / "runtime/releases":
        return False
    if release != (workspace / "runtime/current").resolve():
        return False
    if not module_file.resolve().is_relative_to(release / "application"):
        return False
    return not (workspace / ".generated-only").exists()


def validate_release_environment(workspace: Path, release: Path, module_file: Path) -> None:
    if not (_is_valid_workspace_root(workspace) and _is_valid_release_path(workspace, release, module_file)):
        raise ValueError("PRIVATE_RELEASE_REQUIRED")


def prepare_private_state_dir(workspace: Path) -> Path:
    state = workspace / "personal"
    state.mkdir(mode=0o700, exist_ok=True)
    info = state.stat()
    if state.is_symlink() or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("PRIVATE_STATE_REQUIRED")
    return state


def load_production_config_and_settings(workspace: Path):
    from .eg2_candidate_identity import _PINNED_MODEL
    from .personal_production import ProductionConfig

    settings = json.loads((workspace / "config/runtime.json").read_text())
    model, = settings["models"]
    if model["revision"] != _PINNED_MODEL["model_revision"]:
        raise ValueError("MODEL_REVISION_MISMATCH")
    config = ProductionConfig(settings["authority"], Path(model["path"]))
    allowed = Path(settings["allowed_root"]) if settings["allowed_root"] else None
    return settings, config, allowed
