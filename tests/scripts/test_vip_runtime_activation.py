from __future__ import annotations

import fcntl
import hashlib
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

import pytest

from vip_runtime import launch, runtime_release
from vip_runtime.runtime_release import (
    RuntimeResolutionError,
    activate_release,
    resolve_current,
    rollback_release,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_release(workspace: Path, release_id: str, *, staged: bool = False, commit: str = "1") -> Path:
    folder = f".stage-{release_id}" if staged else release_id
    release = workspace / "runtime" / "releases" / folder
    application = release / "application"
    for name, contents in {
        "src/vip_fvs/mcp_server.py": "\n",
        "src/vip_fvs/bridge.py": "\n",
        "src/vip_fvs/personal_local_model_worker.py": "\n",
        "src/vip_fvs/source_adapter.py": "\n",
        "src/gate0/canonical_json.py": "\n",
        "src/gate3/authority.py": "\n",
        "experiments/persistent_local_index/__init__.py": "\n",
        "config/runtime/eg2-mps-py313-darwin-arm64-v2.json": "{}\n",
        "requirements/vip04-mcp.lock": "# fixture lock\n",
        "requirements/vip04-mcp.in": "# fixture direct requirements\n",
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": "# fixture lock\n",
    }.items():
        target = application / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
        os.chmod(target, 0o644)
    launcher = release / "launchers/vip_runtime/launch.py"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("print('launcher')\n", encoding="utf-8")
    os.chmod(launcher, 0o644)
    stable_launcher = release / "launchers/vip-runtime.sh"
    stable_launcher.parent.mkdir(parents=True, exist_ok=True)
    stable_launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(stable_launcher, 0o755)
    inventory = {
        str(path.relative_to(release)): _sha256(path)
        for path in sorted(release.rglob("*"))
        if path.is_file()
    }
    manifest = release / "release-manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema": "vip-runtime-release.v1",
                "release_id": release_id,
                "application_roots": ["application/src", "application/experiments"],
                "source_commit": commit * 40,
                "source_tree": str(int(commit) + 1) * 40,
                "files": inventory,
            }
        ),
        encoding="utf-8",
    )
    os.chmod(manifest, 0o600)
    os.chmod(release, 0o700)
    return release


def _setup_workspace(tmp_path: Path, *, with_pins: bool = True, personal: bool = False) -> tuple[Path, Path]:
    r1 = _make_release(tmp_path, "r1", staged=False, commit="1")
    current = tmp_path / "runtime/current"
    current.symlink_to(os.path.relpath(r1, current.parent), target_is_directory=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = bin_dir / "ffmpeg"
    ffprobe = bin_dir / "ffprobe"
    ffmpeg.write_text("#!/bin/sh\n", encoding="utf-8")
    ffprobe.write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(ffmpeg, 0o755)
    os.chmod(ffprobe, 0o755)
    config: dict[str, object] = {
        "python_executable": sys.executable,
        "dependencies": [{"module": "json"}],
        "models": [],
        "ffmpeg_path": str(ffmpeg),
        "ffprobe_path": str(ffprobe),
    }
    if with_pins:
        config["delivery_pins"] = {
            "manifest": _sha256(r1 / "release-manifest.json"),
            "python": _sha256(Path(sys.executable)),
            "ffmpeg": _sha256(ffmpeg),
            "ffprobe": _sha256(ffprobe),
        }
    config_path = tmp_path / "config/runtime.json"
    config_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(config_path.parent, 0o700)
    config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    os.chmod(config_path, 0o600)
    if personal:
        (tmp_path / "personal").mkdir(parents=True, exist_ok=True)
    return r1, config_path


def test_activate_and_rollback_update_bak_current_and_delivery_pins(tmp_path: Path) -> None:
    r1, config_path = _setup_workspace(tmp_path, with_pins=True)
    stage = _make_release(tmp_path, "r2", staged=True, commit="3")
    original_config = config_path.read_text(encoding="utf-8")

    r2 = activate_release(tmp_path, stage, python_executable=Path(sys.executable))
    assert (config_path.with_name("runtime.json.bak")).read_text(encoding="utf-8") == original_config
    runtime = resolve_current(tmp_path)
    assert runtime.release_id == "r2"
    launch.verify_delivery(tmp_path, r2, runtime)

    r2_config = config_path.read_text(encoding="utf-8")
    rolled = rollback_release(tmp_path, "r1")
    assert rolled == r1.resolve()
    assert (config_path.with_name("runtime.json.bak")).read_text(encoding="utf-8") == r2_config
    runtime_back = resolve_current(tmp_path)
    assert runtime_back.release_id == "r1"
    launch.verify_delivery(tmp_path, r1, runtime_back)


@pytest.mark.parametrize("fail_step", ["bak", "replace_current", "pins"])
def test_interrupted_activation_fails_closed_and_recovers_idempotently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fail_step: str
) -> None:
    r1, config_path = _setup_workspace(tmp_path, with_pins=True)
    stage = _make_release(tmp_path, "r2", staged=True, commit="3")
    real_atomic = runtime_release._atomic_write_bytes
    real_replace = runtime_release._replace_current

    def fail_atomic(path: Path, data: bytes) -> None:
        if fail_step == "bak" and path.name == "runtime.json.bak":
            raise RuntimeError("injected bak failure")
        if fail_step == "pins" and path.name == "runtime.json":
            raise RuntimeError("injected pins failure")
        real_atomic(path, data)

    def fail_replace(workspace: Path, target: Path) -> None:
        if fail_step == "replace_current":
            raise RuntimeError("injected current replacement failure")
        real_replace(workspace, target)

    monkeypatch.setattr(runtime_release, "_atomic_write_bytes", fail_atomic)
    monkeypatch.setattr(runtime_release, "_replace_current", fail_replace)

    with pytest.raises(RuntimeError, match="injected"):
        activate_release(tmp_path, stage, python_executable=Path(sys.executable))

    if fail_step in ("bak", "replace_current"):
        assert (tmp_path / "runtime/current").resolve() == r1.resolve()
        runtime = resolve_current(tmp_path)
        launch.verify_delivery(tmp_path, r1, runtime)
    else:
        assert (tmp_path / "runtime/current").resolve() == (tmp_path / "runtime/releases/r2").resolve()
        runtime = resolve_current(tmp_path)
        with pytest.raises(ValueError, match="Restore the pinned Discovery release"):
            launch.verify_delivery(tmp_path, runtime.release_path, runtime)

    # Idempotent recovery via rollback_release restores verified state.
    monkeypatch.setattr(runtime_release, "_atomic_write_bytes", real_atomic)
    monkeypatch.setattr(runtime_release, "_replace_current", real_replace)
    recovered = rollback_release(tmp_path, "r1")
    runtime_recovered = resolve_current(tmp_path)
    assert recovered == r1.resolve()
    launch.verify_delivery(tmp_path, r1, runtime_recovered)


def test_production_mode_refuses_busy_mps_lock_and_live_owner_socket(tmp_path: Path) -> None:
    _r1, _config_path = _setup_workspace(tmp_path, with_pins=True, personal=True)
    stage = _make_release(tmp_path, "r2", staged=True, commit="3")
    lock_path = tmp_path / "actual-pilot-mps.lock"
    lock_path.write_text("", encoding="utf-8")
    os.chmod(lock_path, 0o600)

    fd = os.open(lock_path, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeResolutionError, match="ACTIVE_OWNER_OR_LOCK_BUSY"):
            activate_release(tmp_path, stage, python_executable=Path(sys.executable), mps_lock_path=lock_path)
        with pytest.raises(RuntimeResolutionError, match="ACTIVE_OWNER_OR_LOCK_BUSY"):
            rollback_release(tmp_path, "r1", mps_lock_path=lock_path)
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)

    # Live owner.sock is refused even when MPS lock is absent.
    with tempfile.TemporaryDirectory(prefix="vip-b2-", dir="/tmp") as short_dir:
        short_root = Path(short_dir)
        (short_root / "personal").mkdir()
        owner_sock = short_root / "personal/owner.sock"
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(owner_sock))
        server.listen(1)
        try:
            with pytest.raises(RuntimeResolutionError, match="ACTIVE_OWNER_OR_LOCK_BUSY"):
                rollback_release(short_root, "r1", mps_lock_path=short_root / "missing.lock")
        finally:
            server.close()
            owner_sock.unlink(missing_ok=True)


def test_validate_release_rejects_writable_mode_hardlink_and_nested_manifest(tmp_path: Path) -> None:
    r1, _config_path = _setup_workspace(tmp_path, with_pins=False)
    target = r1 / "application/src/vip_fvs/bridge.py"
    os.chmod(target, 0o664)
    with pytest.raises(RuntimeResolutionError, match="writable"):
        resolve_current(tmp_path, require_media_tools=False)
    os.chmod(target, 0o644)

    hardlink = tmp_path / "extra-link.py"
    os.link(target, hardlink)
    try:
        with pytest.raises(RuntimeResolutionError, match="link"):
            resolve_current(tmp_path, require_media_tools=False)
    finally:
        hardlink.unlink()

    nested = r1 / "application/release-manifest.json"
    nested.write_text("{}", encoding="utf-8")
    with pytest.raises(RuntimeResolutionError, match="nested"):
        resolve_current(tmp_path, require_media_tools=False)


def test_resolve_current_prefers_explicit_ffmpeg_ffprobe_config_over_path(tmp_path: Path) -> None:
    _r1, config_path = _setup_workspace(tmp_path, with_pins=False)
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    resolved = resolve_current(tmp_path, environment={"PATH": "/nonexistent"})
    assert resolved.ffmpeg_path == Path(cfg["ffmpeg_path"]).resolve()
    assert resolved.ffprobe_path == Path(cfg["ffprobe_path"]).resolve()
