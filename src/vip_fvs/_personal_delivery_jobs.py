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
import socket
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


class ReconcileExecutionOwner:
    """Observation adapter reporting authority state during interrupted-job reconciliation."""

    def __init__(self, job_id: str, execution_id: str, running: bool, lifetime: str) -> None:
        self._job_id = job_id
        self._execution_id = execution_id
        self._running = running
        self._lifetime = lifetime

    def inspect(self, jid: str, eid: str) -> ExecutionObservation:
        matched = (jid, eid) == (self._job_id, self._execution_id)
        return ExecutionObservation(
            authority_confirmed=matched,
            job_id=jid,
            execution_id=eid,
            running=self._running,
            controller_lifetime=self._lifetime if matched else None,
        )


def is_valid_binding_record(expected: object, expected_path: str) -> bool:
    if type(expected) is not list or len(expected) != 3:
        return False
    root_path, st_dev, st_ino = expected
    if type(root_path) is not str or root_path != expected_path:
        return False
    return type(st_dev) is int and type(st_ino) is int


def _is_valid_desktop_library_dir(service, path: Path) -> bool:
    if not service._is_path_in_scope(path) or not path.is_dir():
        return False
    return path.resolve() == path


def validate_desktop_library_path(service, raw_path: str) -> Path:
    if service.allowed is not None and raw_path != str(service.allowed):
        raise ValueError("LIBRARY_SCOPE_DENIED")
    path = Path(raw_path)
    if not _is_valid_desktop_library_dir(service, path):
        raise ValueError("LIBRARY_SCOPE_DENIED")
    return path


def is_retryable_failed_complete_job(service, arguments: dict) -> bool:
    job = service.jobs.latest(arguments["library_id"])
    if job is None or job.job_id != arguments["job_id"]:
        return False
    return job.state == "COMPLETE" and service._read_job_error(job.job_id) is not None


def bounded_job_error_code(exc: Exception, default: str) -> str:
    raw = getattr(exc, "code", None)
    if not isinstance(raw, str) or not raw:
        raw = str(exc)
    code = raw.partition(":")[0].strip()
    return code if _ERROR_CODE_PATTERN.fullmatch(code) is not None else default


def job_error_path(state: Path, job_id: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", job_id)
    return state / f"job-error-{safe}.json"


def _unlink_quietly(path: str) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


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
        _unlink_quietly(tmp_name)


def _load_job_error_json(state: Path, path: Path) -> object | None:
    try:
        from .source_adapter import _read_regular_file_bytes
        raw = _read_regular_file_bytes(
            path, allowed_root=state, max_bytes=1024, code_prefix="JOB_ERROR_RECORD",
        )
        return json.loads(raw)
    except (OSError, ValueError):
        return None


def _parse_job_error_code(data: object, job_id: str) -> str | None:
    if not isinstance(data, dict) or data.get("job_id") != job_id:
        return None
    code = data.get("error_code")
    return code if isinstance(code, str) and _ERROR_CODE_PATTERN.fullmatch(code) else None


def read_job_error_file(state: Path, job_id: str) -> str | None:
    path = job_error_path(state, job_id)
    if not os.path.lexists(path) or path.is_symlink():
        return None
    return _parse_job_error_code(_load_job_error_json(state, path), job_id)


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


def _preparation_failure_code(exc: Exception) -> str:
    code = str(exc)
    return code if code in PREPARATION_ERROR_CODES else "PREPARATION_FAILED"


def record_process_failure(service, jobs, job_id: str, exc: Exception) -> None:
    current_job = jobs.get(job_id)
    if current_job.state == "PREPARING":
        jobs.transition(job_id, "FAILED", error_code=_preparation_failure_code(exc))
    elif current_job.state in {"RUNNING", "CANCELLING"}:
        jobs.transition(job_id, "FAILED", error_code=bounded_job_error_code(exc, "INDEXING_FAILED"))
    elif current_job.state == "COMPLETE" and service._read_job_error(job_id) is None:
        service._record_job_error(job_id, bounded_job_error_code(exc, "PUBLICATION_FAILED"))
    else:
        logging.error("Library operation ended in %s (%s)", current_job.state, type(exc).__name__)


def _parse_relative_media_path(rel: object) -> Path | None:
    if not isinstance(rel, str) or not rel:
        return None
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        return None
    return rel_path


def resolve_relative_media_path(root_path: Path, window: dict) -> Path:
    rel_path = _parse_relative_media_path(window.get("relative_path"))
    if rel_path is None:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    return root_path / rel_path


def _is_valid_staged_file(copy_path: Path) -> bool:
    staged_stat = os.lstat(copy_path)
    return stat.S_ISREG(staged_stat.st_mode) and staged_stat.st_nlink == 1


def stage_playback_target(fd: int, path: Path, window: dict, stage: Path | None):
    if stage is None:
        return None, path
    from .personal_production import _stage_verified_copy

    expected_sha256 = window.get("source_sha256")
    if not isinstance(expected_sha256, str) or not expected_sha256:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    copy_dir, copy_path = _stage_verified_copy(fd, stage, expected_sha256)
    if not _is_valid_staged_file(copy_path):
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
    actual = (stream["index"], tb.numerator, tb.denominator)
    expected = (window["stream_index"], window["timebase_num"], window["timebase_den"])
    if actual != expected or not (start <= window["start_pts"] < end):
        raise ValueError("PLAYBACK_TIMING_MISMATCH")
    return tb, start


def validate_owner_socket_entry(sock_path: Path) -> None:
    info = os.lstat(sock_path)
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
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


def _check_orphan_lock_fd(lock_fd: int) -> None:
    lock_info = os.fstat(lock_fd)
    if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid():
        raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        raise RuntimeError("OWNER_ORPHAN_LOCK_BUSY") from exc
    fcntl.flock(lock_fd, fcntl.LOCK_UN)


def validate_orphan_mps_lock(mps_lock_path: Path | None) -> None:
    from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path

    lock_path = Path(mps_lock_path) if mps_lock_path is not None else resolve_trusted_global_mps_lock_path()
    lock_fd = _open_orphan_lock_fd(lock_path)
    if lock_fd is None:
        return
    try:
        _check_orphan_lock_fd(lock_fd)
    finally:
        os.close(lock_fd)


def connect_or_respawn_owner(sock_path: Path, spawn, mps_lock_path: Path | None) -> None:
    validate_owner_socket_entry(sock_path)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(1.0)
    try:
        sock.connect(str(sock_path))
    except ConnectionRefusedError:
        validate_orphan_mps_lock(mps_lock_path)
        os.unlink(sock_path)
        spawn()
    except OSError as exc:
        raise RuntimeError("OWNER_UNAVAILABLE") from exc
    finally:
        sock.close()


def open_owner_log(path: Path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise RuntimeError("OWNER_LOG_INVALID")
    return os.fdopen(fd, "ab")


def _close_quietly(action, first_error):
    try:
        action()
    except Exception as exc:
        if first_error is None:
            return exc
    return first_error


def close_personal_desktop_resources(server, collection_store, service) -> None:
    first_error = None
    if server is not None:
        first_error = _close_quietly(server.close, first_error)
    if collection_store is not None:
        first_error = _close_quietly(collection_store.close, first_error)
    for thread in list(service.threads):
        first_error = _close_quietly(thread.join, first_error)
    if first_error is not None:
        raise first_error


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
    if state.is_symlink():
        raise ValueError("PRIVATE_STATE_REQUIRED")
    info = state.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("PRIVATE_STATE_REQUIRED")
    return state


_MAX_PRIVATE_CONFIG_BYTES = 256 * 1024
_PRIVATE_CONFIG_ERROR = "PRIVATE_CONFIG_REQUIRED"


def _is_owner_private_stat(info: os.stat_result) -> bool:
    if info.st_uid != os.getuid():
        return False
    return (info.st_mode & 0o077) == 0


def _verify_private_config_dir(dir_fd: int) -> None:
    info = os.fstat(dir_fd)
    if not stat.S_ISDIR(info.st_mode) or not _is_owner_private_stat(info):
        raise ValueError(_PRIVATE_CONFIG_ERROR)


def _verify_private_config_file(file_fd: int) -> None:
    info = os.fstat(file_fd)
    if not stat.S_ISREG(info.st_mode) or not _is_owner_private_stat(info):
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    if info.st_size > _MAX_PRIVATE_CONFIG_BYTES:
        raise ValueError(_PRIVATE_CONFIG_ERROR)


def _read_verified_config_fd(file_fd: int) -> str:
    _verify_private_config_file(file_fd)
    with os.fdopen(file_fd, "rb", closefd=False) as stream:
        raw = stream.read(_MAX_PRIVATE_CONFIG_BYTES + 1)
    if len(raw) > _MAX_PRIVATE_CONFIG_BYTES:
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    return raw.decode("utf-8")


def _open_private_config_fd(
    path_or_name: Path | str,
    flags: int,
    dir_fd: int | None = None,
) -> int:
    try:
        return os.open(path_or_name, flags, dir_fd=dir_fd)
    except OSError as exc:
        raise ValueError(_PRIVATE_CONFIG_ERROR) from exc


def read_private_config_text(config_dir: Path, filename: str) -> str:
    if filename in {"", ".", ".."} or Path(filename).name != filename:
        raise ValueError(_PRIVATE_CONFIG_ERROR)
    dir_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    file_flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    dir_fd = _open_private_config_fd(config_dir, dir_flags)
    try:
        _verify_private_config_dir(dir_fd)
        file_fd = _open_private_config_fd(filename, file_flags, dir_fd=dir_fd)
        try:
            return _read_verified_config_fd(file_fd)
        finally:
            os.close(file_fd)
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(_PRIVATE_CONFIG_ERROR) from exc
    finally:
        os.close(dir_fd)


def load_production_config_and_settings(workspace: Path):
    from .eg2_candidate_identity import _PINNED_MODEL
    from .personal_production import ProductionConfig

    settings = json.loads(read_private_config_text(workspace / "config", "runtime.json"))
    model, = settings["models"]
    if model["revision"] != _PINNED_MODEL["model_revision"]:
        raise ValueError("MODEL_REVISION_MISMATCH")
    model_path = Path(model["path"])
    if model_path.parts[:1] == ("~",):
        model_path = model_path.expanduser()
    config = ProductionConfig(settings["authority"], model_path)
    allowed = Path(settings["allowed_root"]) if settings["allowed_root"] else None
    return settings, config, allowed
