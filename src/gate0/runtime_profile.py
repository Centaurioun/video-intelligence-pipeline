"""Strict, platform-neutral identity for the native macOS Stage-A runtime."""
from __future__ import annotations

from dataclasses import dataclass, asdict
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
from typing import Any


def sha256_file(path: Path | str) -> str:
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"STAGE_A_FILE_NOT_FOUND: {p}")
    h = hashlib.sha256()
    with p.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class RuntimeIdentity:
    profile_id: str
    platform_system: str
    platform_machine: str
    python_executable: str
    python_version: str
    python_digest: str
    dependency_lock_path: str
    dependency_lock_digest: str
    ffmpeg_path: str = ""
    ffmpeg_version: str = ""
    ffmpeg_digest: str = ""
    ffprobe_path: str = ""
    ffprobe_version: str = ""
    ffprobe_digest: str = ""
    device: str = "cpu"
    requested_python_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _probe_python(path: Path) -> tuple[str, str, str]:
    code = "import json,platform,sys; print(json.dumps({'version':'.'.join(map(str,sys.version_info[:3])), 'machine':platform.machine(), 'executable':sys.executable}))"
    try:
        raw = subprocess.check_output([str(path), "-c", code], text=True, stderr=subprocess.STDOUT)
        data = json.loads(raw.strip().splitlines()[-1])
    except (OSError, subprocess.CalledProcessError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError(f"STAGE_A_PYTHON_UNPROBEABLE: {path}") from exc
    return str(data["version"]), str(data["machine"]), str(data["executable"])


def observe_runtime_identity(
    requested_python_path: Path | str,
    dependency_lock_path: Path | str,
    *,
    lock_digest: str,
    expected_python_digest: str | None = None,
    profile_id: str = "macos_native_dev_cpu_v1",
    device: str = "cpu",
    python_version: str | None = None,
    python_machine: str | None = None,
    expected_resolved_python: Path | str | None = None,
    ffmpeg_path: str = "",
    ffmpeg_version: str = "",
    ffmpeg_digest: str = "",
    ffprobe_path: str = "",
    ffprobe_version: str = "",
    ffprobe_digest: str = "",
) -> RuntimeIdentity:
    requested = Path(requested_python_path)
    lock = Path(dependency_lock_path)
    if profile_id != "macos_native_dev_cpu_v1":
        raise ValueError("STAGE_A_PROFILE_UNSUPPORTED")
    if device != "cpu":
        raise ValueError("STAGE_A_CPU_ONLY")
    if not requested.is_file():
        raise ValueError(f"STAGE_A_PYTHON_NOT_FOUND: {requested}")
    resolved = Path(os.path.realpath(requested))
    actual_py_digest = sha256_file(resolved)
    if expected_python_digest is not None and actual_py_digest != expected_python_digest:
        raise ValueError("BLOCKED_PY314_RUNTIME_IDENTITY_DRIFT: executable digest")
    if expected_resolved_python is not None and resolved != Path(expected_resolved_python).resolve():
        raise ValueError("BLOCKED_PY314_RUNTIME_IDENTITY_DRIFT: resolution")
    actual_lock_digest = sha256_file(lock)
    if actual_lock_digest != lock_digest:
        raise ValueError("STAGE_A_LOCK_DIGEST_MISMATCH")
    if python_version is None:
        python_version, python_machine, probed_executable = _probe_python(resolved)
        if Path(probed_executable).resolve() != resolved:
            raise ValueError("BLOCKED_PY314_RUNTIME_IDENTITY_DRIFT: interpreter resolution")
    elif python_machine is None:
        # Tests and receipt replays may provide an already-observed version
        # while relying on the current host architecture; avoid executing
        # arbitrary fixture bytes as a Python interpreter in that mode.
        python_machine = platform.machine()
    if python_version != "3.14.7":
        raise ValueError("STAGE_A_PYTHON_VERSION: expected 3.14.7")
    if python_machine != "arm64":
        raise ValueError("STAGE_A_PYTHON_ARCHITECTURE: expected arm64")
    if platform.system() != "Darwin":
        raise ValueError("STAGE_A_PLATFORM_SYSTEM: expected Darwin")
    if platform.machine() != "arm64":
        raise ValueError("STAGE_A_PLATFORM_ARCHITECTURE: expected arm64")
    return RuntimeIdentity(
        profile_id=profile_id, platform_system="Darwin", platform_machine="arm64",
        python_executable=str(resolved), python_version=python_version,
        python_digest=actual_py_digest, dependency_lock_path=str(lock.resolve()),
        dependency_lock_digest=actual_lock_digest, ffmpeg_path=ffmpeg_path,
        ffmpeg_version=ffmpeg_version, ffmpeg_digest=ffmpeg_digest,
        ffprobe_path=ffprobe_path, ffprobe_version=ffprobe_version,
        ffprobe_digest=ffprobe_digest, device=device,
        requested_python_path=str(requested),
    )
