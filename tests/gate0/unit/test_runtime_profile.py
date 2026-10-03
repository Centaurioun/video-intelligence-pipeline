import hashlib
from pathlib import Path

import pytest

from gate0.runtime_profile import RuntimeIdentity, observe_runtime_identity, sha256_file


def _inputs(tmp_path: Path):
    requested = tmp_path / "python3"
    requested.write_bytes(b"python")
    lock = tmp_path / "stage-a.lock"
    lock.write_bytes(b"lock")
    return requested, lock


def test_sha256_file_is_content_stable(tmp_path):
    p = tmp_path / "tool"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_runtime_identity_requires_cpu(tmp_path):
    requested, lock = _inputs(tmp_path)
    with pytest.raises(ValueError, match="STAGE_A_CPU_ONLY"):
        observe_runtime_identity(requested, lock, lock_digest=sha256_file(lock), device="mps")


def test_runtime_identity_requires_exact_profile_and_lock(tmp_path, monkeypatch):
    requested, lock = _inputs(tmp_path)
    monkeypatch.setattr("gate0.runtime_profile.platform.system", lambda: "Darwin")
    monkeypatch.setattr("gate0.runtime_profile.platform.machine", lambda: "arm64")
    with pytest.raises(ValueError, match="STAGE_A_LOCK_DIGEST_MISMATCH"):
        observe_runtime_identity(requested, lock, lock_digest="0" * 64)


def test_runtime_identity_rejects_missing_or_wrong_interpreter(tmp_path, monkeypatch):
    requested, lock = _inputs(tmp_path)
    monkeypatch.setattr("gate0.runtime_profile.platform.system", lambda: "Darwin")
    monkeypatch.setattr("gate0.runtime_profile.platform.machine", lambda: "arm64")
    with pytest.raises(ValueError, match="STAGE_A_PYTHON_NOT_FOUND"):
        observe_runtime_identity(tmp_path / "missing", lock, lock_digest=sha256_file(lock))


def test_runtime_identity_rejects_requested_resolution_drift(tmp_path, monkeypatch):
    requested, lock = _inputs(tmp_path)
    monkeypatch.setattr("gate0.runtime_profile.platform.system", lambda: "Darwin")
    monkeypatch.setattr("gate0.runtime_profile.platform.machine", lambda: "arm64")
    with pytest.raises(ValueError, match="STAGE_A_PYTHON_VERSION"):
        observe_runtime_identity(requested, lock, lock_digest=sha256_file(lock), python_version="3.13.0")


def test_runtime_identity_accepts_explicit_frozen_identity(tmp_path, monkeypatch):
    requested, lock = _inputs(tmp_path)
    monkeypatch.setattr("gate0.runtime_profile.platform.system", lambda: "Darwin")
    monkeypatch.setattr("gate0.runtime_profile.platform.machine", lambda: "arm64")
    result = observe_runtime_identity(
        requested, lock, lock_digest=sha256_file(lock), python_version="3.14.7",
        expected_python_digest=sha256_file(requested),
    )
    assert isinstance(result, RuntimeIdentity)
    assert result.profile_id == "macos_native_dev_cpu_v1"
    assert result.python_executable == str(requested.resolve())
    assert result.python_digest == sha256_file(requested)
    assert result.device == "cpu"
