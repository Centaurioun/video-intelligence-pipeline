from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from vip_runtime.runtime_release import (
    RuntimeResolutionError,
    activate_release,
    resolve_current,
    rollback_release,
    verify_release_startup,
)
from vip_runtime.runtime_release import _locked_dependencies


def _release(workspace: Path) -> Path:
    release = workspace / "runtime/releases/r1"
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
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in": "# fixture direct requirements\n",
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": "# fixture lock\n",
    }.items():
        target = application / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")
    launcher = release / "launchers/vip_runtime/launch.py"
    launcher.parent.mkdir(parents=True, exist_ok=True)
    launcher.write_text("print('launcher')\n", encoding="utf-8")
    stable_launcher = release / "launchers/vip-runtime.sh"
    stable_launcher.parent.mkdir(parents=True, exist_ok=True)
    stable_launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    inventory = {
        str(path.relative_to(release)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(release.rglob("*")) if path.is_file()
    }
    release.mkdir(parents=True, exist_ok=True)
    (release / "release-manifest.json").write_text(json.dumps({
        "schema": "vip-runtime-release.v1", "release_id": "r1",
        "application_roots": ["application/src", "application/experiments"],
        "source_commit": "1" * 40, "source_tree": "2" * 40,
        "files": inventory,
    }), encoding="utf-8")
    (workspace / "runtime").mkdir(parents=True, exist_ok=True)
    (workspace / "runtime/current").symlink_to(release, target_is_directory=True)
    config = workspace / "config/runtime.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({
        "python_executable": sys.executable,
        "dependencies": [{"module": "json"}],
        "models": [],
    }), encoding="utf-8")
    return release


def test_resolves_and_pins_release_with_clean_import_environment(tmp_path: Path) -> None:
    release = _release(tmp_path)
    inherited = {"PYTHONPATH": "/tmp/antigravity:/tmp/codex", "PYTHONHOME": "/bad/python"}

    resolved = resolve_current(tmp_path, environment=inherited, require_media_tools=False)

    assert resolved.release_path == release.resolve()
    assert resolved.release_id == "r1"
    assert "/tmp/antigravity" not in resolved.child_environment["PYTHONPATH"]
    assert "/tmp/codex" not in resolved.child_environment["PYTHONPATH"]
    assert "PYTHONHOME" not in resolved.child_environment
    assert str(release.resolve() / "application/src") in resolved.child_environment["PYTHONPATH"]
    assert resolved.python_executable == Path(sys.executable).absolute()


def test_corrupted_shipped_file_is_rejected(tmp_path: Path) -> None:
    release = _release(tmp_path)
    (release / "application/src/vip_fvs/bridge.py").write_text("modified\n", encoding="utf-8")

    with pytest.raises(RuntimeResolutionError, match="hash mismatch"):
        resolve_current(tmp_path, require_media_tools=False)


def test_unlisted_file_and_symlink_are_rejected(tmp_path: Path) -> None:
    release = _release(tmp_path)
    (release / "private.txt").write_text("unlisted", encoding="utf-8")
    with pytest.raises(RuntimeResolutionError, match="inventory is incomplete"):
        resolve_current(tmp_path, require_media_tools=False)
    (release / "private.txt").unlink()
    (release / "application/src/vip_fvs/escape.py").symlink_to(Path(sys.executable))
    with pytest.raises(RuntimeResolutionError, match="symbolic link"):
        resolve_current(tmp_path, require_media_tools=False)


def test_current_outside_release_store_is_rejected(tmp_path: Path) -> None:
    release = _release(tmp_path)
    current = tmp_path / "runtime/current"
    current.unlink()
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    current.symlink_to(outside)

    with pytest.raises(RuntimeResolutionError, match="outside the managed release store"):
        resolve_current(tmp_path, require_media_tools=False)


def test_missing_dependency_names_interpreter_and_action(tmp_path: Path) -> None:
    _release(tmp_path)
    config = tmp_path / "config/runtime.json"
    payload = json.loads(config.read_text())
    payload["dependencies"] = [{"module": "vip_missing_dependency_for_test"}]
    config.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(RuntimeResolutionError, match="vip_missing_dependency_for_test"):
        resolve_current(tmp_path, require_media_tools=False)


def test_model_path_is_referenced_without_opening_model_files(tmp_path: Path) -> None:
    release = _release(tmp_path)
    config = tmp_path / "config/runtime.json"
    model = tmp_path / "models/weights.bin"
    model.parent.mkdir()
    model.write_bytes(b"model-bytes-must-not-be-read")
    payload = json.loads(config.read_text())
    payload["models"] = [{"name": "embeddinggemma2", "path": str(model), "revision": "r"}]
    config.write_text(json.dumps(payload), encoding="utf-8")

    resolved = resolve_current(tmp_path, require_media_tools=False)

    assert resolved.model_references[0]["path"] == str(model.resolve())
    assert hashlib.sha256(model.read_bytes()).hexdigest() == hashlib.sha256(b"model-bytes-must-not-be-read").hexdigest()
    assert release not in model.parents


def test_missing_ffmpeg_has_actionable_diagnostic(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _release(tmp_path)
    empty_path = tmp_path / "empty-bin"
    empty_path.mkdir()
    monkeypatch.setenv("PATH", str(empty_path))

    with pytest.raises(RuntimeResolutionError, match="FFmpeg, FFprobe"):
        resolve_current(tmp_path, require_media_tools=True)


def test_runtime_lock_selection_does_not_forge_one_merged_transitive_lock(tmp_path: Path) -> None:
    release = _release(tmp_path)
    requirements = release / "application/requirements"
    (requirements / "vip-eg2-mps-py313-darwin-arm64-v2.lock").write_text("httpcore2==2.18.1\n", encoding="utf-8")
    (requirements / "vip04-mcp.lock").write_text(
        "httpcore2==2.17.0\nmcp==2.3.0\nmcp-types==2.3.0\n", encoding="utf-8")
    (requirements / "vip04-mcp.in").write_text("mcp==2.3.0\n", encoding="utf-8")

    dependencies = _locked_dependencies(release / "application")
    resolved = {item["distribution"]: item["version"] for item in dependencies}

    assert resolved["httpcore2"] == "2.18.1"
    assert resolved["mcp"] == "2.3.0"
    assert resolved["mcp-types"] == "2.3.0"


def test_activation_pins_old_process_and_rollback_restores_previous(tmp_path: Path) -> None:
    old = _release(tmp_path)
    old_process = resolve_current(tmp_path, require_media_tools=False)
    store = tmp_path / "runtime/releases"
    stage = store / f".stage-{uuid.uuid4().hex}"
    for path in ("application/src/vip_fvs/mcp_server.py", "application/src/vip_fvs/bridge.py",
                 "application/src/vip_fvs/personal_local_model_worker.py",
                 "application/src/vip_fvs/source_adapter.py",
                 "application/src/gate0/canonical_json.py", "application/src/gate3/authority.py",
                 "application/experiments/persistent_local_index/__init__.py",
                 "application/config/runtime/eg2-mps-py313-darwin-arm64-v2.json",
                 "application/requirements/vip04-mcp.in", "application/requirements/vip04-mcp.lock",
                 "application/requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock"):
        target = stage / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n", encoding="utf-8")
    launcher = stage / "launchers/vip_runtime/launch.py"
    launcher.parent.mkdir(parents=True)
    launcher.write_text("print('launcher')\n", encoding="utf-8")
    stable_launcher = stage / "launchers/vip-runtime.sh"
    stable_launcher.parent.mkdir(parents=True, exist_ok=True)
    stable_launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    inventory = {
        str(path.relative_to(stage)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(stage.rglob("*")) if path.is_file()
    }
    (stage / "release-manifest.json").write_text(json.dumps({
        "schema": "vip-runtime-release.v1", "release_id": "r2",
        "application_roots": ["application/src", "application/experiments"],
        "source_commit": "3" * 40, "source_tree": "4" * 40, "files": inventory,
    }), encoding="utf-8")

    activated = activate_release(tmp_path, stage, python_executable=Path(sys.executable))

    assert activated == store / "r2"
    assert resolve_current(tmp_path, require_media_tools=False).release_id == "r2"
    assert old_process.release_id == "r1"
    assert old_process.release_path == old.resolve()
    rollback_release(tmp_path, "r1")
    assert resolve_current(tmp_path, require_media_tools=False).release_id == "r1"


def test_failed_validation_keeps_existing_active_release(tmp_path: Path) -> None:
    old = _release(tmp_path)
    stage = tmp_path / "runtime/releases/.stage-bad"
    stage.mkdir()
    (stage / "release-manifest.json").write_text("{}", encoding="utf-8")

    with pytest.raises(RuntimeResolutionError):
        activate_release(tmp_path, stage, python_executable=Path(sys.executable))

    assert (tmp_path / "runtime/current").resolve() == old.resolve()
    assert not (tmp_path / "runtime/releases/r2").exists()


def test_stable_launcher_runs_both_installed_surfaces_without_worktree_paths(tmp_path: Path) -> None:
    workspace = tmp_path / "VIP-Workspace"
    release = workspace / "runtime/releases/r1"
    source = Path(__file__).resolve().parents[2] / "scripts/vip_runtime"
    app = release / "application"
    for name, content in {
        "vip_fvs/mcp_server.py": "if __name__ == '__main__': print('MCP_RELEASE_OK')\n",
        "vip_fvs/bridge.py": "if __name__ == '__main__': print('DESKTOP_RELEASE_OK')\n",
        "vip_fvs/personal_local_model_worker.py": "\n",
        "vip_fvs/source_adapter.py": "\n",
        "gate0/canonical_json.py": "\n",
        "gate3/authority.py": "\n",
    }.items():
        target = app / "src" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    identity = app / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    identity.parent.mkdir(parents=True, exist_ok=True)
    identity.write_text("{}\n", encoding="utf-8")
    for name in ("vip04-mcp.lock", "vip-eg2-mps-py313-darwin-arm64-v2.lock"):
        target = app / "requirements" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# fixture lock\n", encoding="utf-8")
    for name in ("vip04-mcp.in",):
        target = app / "requirements" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# fixture requirements\n", encoding="utf-8")
    persistent = app / "experiments/persistent_local_index/__init__.py"
    persistent.parent.mkdir(parents=True, exist_ok=True)
    persistent.write_text("\n", encoding="utf-8")
    for name in ("launch.py", "runtime_release.py"):
        target = release / "launchers/vip_runtime" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, target)
    shell = release / "launchers/vip-runtime.sh"
    shell.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "launchers/vip-runtime.sh", shell)
    inventory = {
        str(path.relative_to(release)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(release.rglob("*")) if path.is_file()
    }
    (release / "release-manifest.json").write_text(json.dumps({
        "schema": "vip-runtime-release.v1", "release_id": "r1",
        "application_roots": ["application/src", "application/experiments"],
        "source_commit": "1" * 40, "source_tree": "2" * 40, "files": inventory,
    }), encoding="utf-8")
    (workspace / "runtime/current").symlink_to(release, target_is_directory=True)
    (workspace / "config").mkdir(parents=True)
    (workspace / "config/python-executable").write_text(str(Path(sys.executable).absolute()) + "\n", encoding="utf-8")
    (workspace / "config/runtime.json").write_text(json.dumps({
        "python_executable": str(Path(sys.executable).absolute()), "dependencies": [{"module": "json"}], "models": [],
    }), encoding="utf-8")
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("ffmpeg", "ffprobe"):
        (tools / name).symlink_to(Path(sys.executable))
    env = {"VIP_WORKSPACE": str(workspace), "PATH": os.pathsep.join((str(tools), "/usr/bin", "/bin")),
           "PYTHONPATH": "/temporary/antigravity:/temporary/codex"}
    stable_entry = workspace / "runtime/current/launchers/vip-runtime.sh"

    mcp = subprocess.run(["/bin/sh", str(stable_entry), "mcp"], capture_output=True, text=True, env=env, timeout=20)
    desktop = subprocess.run(["/bin/sh", str(stable_entry), "desktop"], capture_output=True, text=True, env=env, timeout=20)

    assert mcp.returncode == 0, mcp.stderr
    assert "MCP_RELEASE_OK" in mcp.stdout
    assert desktop.returncode == 0, desktop.stderr
    assert "DESKTOP_RELEASE_OK" in desktop.stdout


def test_launcher_sanitizes_poisoned_python_environment_variables(tmp_path: Path) -> None:
    workspace = tmp_path / "VIP-Workspace"
    release = workspace / "runtime/releases/r1"
    source = Path(__file__).resolve().parents[2] / "scripts/vip_runtime"
    app = release / "application"
    for name, content in {
        "vip_fvs/mcp_server.py": "if __name__ == '__main__': print('MCP_RELEASE_OK')\n",
        "vip_fvs/bridge.py": "if __name__ == '__main__': print('DESKTOP_RELEASE_OK')\n",
        "vip_fvs/personal_local_model_worker.py": "\n",
        "vip_fvs/source_adapter.py": "\n",
        "gate0/canonical_json.py": "\n",
        "gate3/authority.py": "\n",
    }.items():
        target = app / "src" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    identity = app / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    identity.parent.mkdir(parents=True, exist_ok=True)
    identity.write_text("{}\n", encoding="utf-8")
    for name in ("vip04-mcp.lock", "vip-eg2-mps-py313-darwin-arm64-v2.lock", "vip04-mcp.in"):
        target = app / "requirements" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# fixture\n", encoding="utf-8")
    persistent = app / "experiments/persistent_local_index/__init__.py"
    persistent.parent.mkdir(parents=True, exist_ok=True)
    persistent.write_text("\n", encoding="utf-8")
    launch_py = release / "launchers/vip_runtime/launch.py"
    launch_py.parent.mkdir(parents=True, exist_ok=True)
    launch_py.write_text(
        "import json, os, sys\n"
        "print(json.dumps({\n"
        "    'env': {k: os.environ.get(k) for k in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PYTHONUSERBASE', 'PYTHONINSPECT')},\n"
        "    'no_user_site': sys.flags.no_user_site,\n"
        "    'ignore_environment': sys.flags.ignore_environment,\n"
        "}))\n",
        encoding="utf-8",
    )
    shell = release / "launchers/vip-runtime.sh"
    shell.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "launchers/vip-runtime.sh", shell)
    (workspace / "runtime/current").symlink_to(release, target_is_directory=True)
    (workspace / "config").mkdir(parents=True)
    (workspace / "config/python-executable").write_text(str(Path(sys.executable).absolute()) + "\n", encoding="utf-8")

    poison = tmp_path / "poison"
    poison.mkdir()
    startup_script = poison / "startup.py"
    startup_script.write_text("raise RuntimeError('PYTHONSTARTUP MUST NOT RUN')\n", encoding="utf-8")
    env = {
        "VIP_WORKSPACE": str(workspace),
        "PATH": "/usr/bin:/bin",
        "PYTHONPATH": str(poison),
        "PYTHONHOME": str(poison),
        "PYTHONSTARTUP": str(startup_script),
        "PYTHONUSERBASE": str(poison),
        "PYTHONINSPECT": "1",
    }

    result = subprocess.run(
        ["/bin/sh", str(workspace / "runtime/current/launchers/vip-runtime.sh"), "info"],
        capture_output=True, text=True, env=env, timeout=20,
    )

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["env"] == {
        "PYTHONPATH": None,
        "PYTHONHOME": None,
        "PYTHONSTARTUP": None,
        "PYTHONUSERBASE": None,
        "PYTHONINSPECT": None,
    }
    assert payload["no_user_site"] == 1
    assert payload["ignore_environment"] == 1


def test_verify_release_startup_checks_bridge_and_mcp_server_origins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    release = _release(tmp_path)
    outside = tmp_path / "outside" / "vip_fvs"
    outside.mkdir(parents=True)
    fake_bridge = outside / "bridge.py"
    fake_bridge.write_text("\n", encoding="utf-8")
    fake_mcp = outside / "mcp_server.py"
    fake_mcp.write_text("\n", encoding="utf-8")

    for module_name, bad_origin in (("vip_fvs.bridge", fake_bridge), ("vip_fvs.mcp_server", fake_mcp)):
        real_run = subprocess.run

        def _fake_run(cmd, *args, **kwargs):
            if "-c" in cmd:
                app = release.resolve() / "application"
                origins = {
                    "vip_fvs": str(app / "src/vip_fvs"),
                    "vip_fvs.bridge": str(app / "src/vip_fvs/bridge.py"),
                    "vip_fvs.mcp_server": str(app / "src/vip_fvs/mcp_server.py"),
                    "vip_fvs.personal_local_model_worker": str(app / "src/vip_fvs/personal_local_model_worker.py"),
                    "vip_fvs.source_adapter": str(app / "src/vip_fvs/source_adapter.py"),
                    "gate0.canonical_json": str(app / "src/gate0/canonical_json.py"),
                    "gate3.authority": str(app / "src/gate3/authority.py"),
                    "persistent_local_index": str(app / "experiments/persistent_local_index/__init__.py"),
                }
                origins[module_name] = str(bad_origin.resolve())
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(origins), stderr="")
            return real_run(cmd, *args, **kwargs)

        monkeypatch.setattr(subprocess, "run", _fake_run)
        with pytest.raises(RuntimeResolutionError, match=f"imports {module_name} outside the release"):
            verify_release_startup(release, Path(sys.executable))
