from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import plistlib
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import vip_backup_agent
from vip_runtime import runtime_release

from vip_fvs import portable_backup

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _restore_process_state(monkeypatch):
    saved_path = list(sys.path)
    for key in ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(key, "")
    saved_umask = os.umask(0o077)
    try:
        yield
    finally:
        sys.path[:] = saved_path
        os.umask(saved_umask)


def _stage_backup_launcher(workspace: Path) -> Path:
    storage = workspace / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    backup_start = storage / "backup_start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_backup_start.py", backup_start)
    backup_start.chmod(0o600)
    return backup_start


def _load_copied_backup_start(workspace: Path, release_dir: str, sha256: str):
    backup_start = _stage_backup_launcher(workspace)
    (backup_start.parent / "release.json").write_text(
        json.dumps({"directory": release_dir, "sha256": sha256}), encoding="utf-8"
    )
    spec = importlib.util.spec_from_file_location("vip_backup_start_test", backup_start)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _assert_backup_refusal(module, capsys, code: str) -> None:
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err) == {"error_code": code}


def test_backup_start_rejects_path_escape_and_bad_sha(tmp_path, capsys):
    workspace = tmp_path.resolve()
    releases = workspace / "runtime/releases"
    releases.mkdir(parents=True)
    escaped = workspace / "runtime/escaped"
    escaped.mkdir()
    manifest = b'{"release": "escaped"}'
    (escaped / "release-manifest.json").write_bytes(manifest)
    good_sha = hashlib.sha256(manifest).hexdigest()

    escape_mod = _load_copied_backup_start(workspace, "../escaped", good_sha)
    _assert_backup_refusal(escape_mod, capsys, "STORAGE_RELEASE_MISMATCH")

    rel = releases / "rel-1"
    rel.mkdir()
    (rel / "release-manifest.json").write_bytes(manifest)
    bad_sha_mod = _load_copied_backup_start(workspace, "rel-1", "0" * 64)
    _assert_backup_refusal(bad_sha_mod, capsys, "STORAGE_RELEASE_MISMATCH")


def test_backup_start_rejects_interpreter_mismatch(monkeypatch, tmp_path, capsys):
    workspace = tmp_path.resolve()
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    manifest = b'{"release": "rel-1"}'
    (rel / "release-manifest.json").write_bytes(manifest)
    mod = _load_copied_backup_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    server = SimpleNamespace(
        python_executable=Path("/nonexistent/python3"),
        application_path=rel / "application",
    )
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    _assert_backup_refusal(mod, capsys, "STORAGE_INTERPRETER_MISMATCH")


def test_backup_start_sets_env_and_invokes_backup_main(monkeypatch, tmp_path):
    workspace = tmp_path.resolve()
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    manifest = b'{"release": "rel-1"}'
    (rel / "release-manifest.json").write_bytes(manifest)
    mod = _load_copied_backup_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    app_path = rel / "application"
    server = SimpleNamespace(
        python_executable=Path(sys.executable), application_path=app_path
    )
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    captured: dict[str, object] = {}

    def fake_backup_main():
        captured["called"] = True
        captured["env"] = {
            k: os.environ.get(k)
            for k in ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
        }
        captured["sys_path_head"] = sys.path[:2]

    monkeypatch.setattr(portable_backup, "main", fake_backup_main)
    mod.main()

    assert captured["called"] is True
    assert captured["env"] == {
        "VIP_WORKSPACE": str(workspace),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    assert captured["sys_path_head"] == [
        str(app_path / "src"),
        str(app_path / "experiments"),
    ]


def _make_backup_agent_inputs(tmp_path: Path):
    vault = tmp_path / "vault_dir"
    vault.mkdir()
    (vault / "vault").write_bytes(b"sqlite-placeholder")
    state = tmp_path / "state"
    state.mkdir()
    key = tmp_path / "publisher.key"
    key.write_bytes(b"k" * 32)
    _stage_backup_launcher(tmp_path)
    output = tmp_path / "local.vip.backup.home.plist"
    return vault, state, key, output


def _backup_agent_argv(
    vault: Path, state: Path, key: Path, output: Path, *, launcher: Path | None = None
) -> list[str]:
    argv = [
        "vip_backup_agent.py",
        "--vault",
        str(vault),
        "--state",
        str(state),
        "--key",
        str(key),
        "--output",
        str(output),
    ]
    if launcher is not None:
        argv.extend(["--launcher", str(launcher)])
    return argv


def test_backup_agent_generates_valid_plist(monkeypatch, tmp_path):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    launcher = (tmp_path / "storage/backup_start.py").absolute()
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    os.umask(0o022)  # Autouse fixture restores the caller's mask after the test.
    vip_backup_agent.main()
    assert output.stat().st_mode & 0o777 == 0o600
    plist = plistlib.loads(output.read_bytes())
    assert plist["Label"] == "local.vip.backup.home"
    assert plist["RunAtLoad"] is True
    assert plist["KeepAlive"] is True
    assert plist["ThrottleInterval"] == 60
    assert plist["ProcessType"] == "Background"
    assert plist["Umask"] == 0o077
    assert plist["WorkingDirectory"] == str(tmp_path.absolute())
    assert plist["ProgramArguments"] == [
        sys.executable,
        "-I",
        "-B",
        "-u",
        str(launcher),
        "--vault",
        str(vault.absolute()),
        "watch",
        "--state",
        str(state.absolute()),
        "--key",
        str(key.absolute()),
    ]
    assert plist["EnvironmentVariables"] == {}
    assert "PYTHONPATH" not in plist["EnvironmentVariables"]


def test_backup_agent_accepts_explicit_launcher_flag(monkeypatch, tmp_path):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    custom_ws = tmp_path / "custom_ws"
    custom_launcher = _stage_backup_launcher(custom_ws)
    monkeypatch.setattr(
        sys, "argv", _backup_agent_argv(vault, state, key, output, launcher=custom_launcher)
    )
    vip_backup_agent.main()
    plist = plistlib.loads(output.read_bytes())
    assert plist["ProgramArguments"][4] == str(custom_launcher.absolute())
    assert plist["WorkingDirectory"] == str(custom_ws.absolute())
    assert "PYTHONPATH" not in plist["EnvironmentVariables"]


@pytest.mark.parametrize(
    "bad_name", ["wrong.prefix.home.plist", "local.vip.backup.home.xml"]
)
def test_backup_agent_rejects_bad_plist_name(monkeypatch, tmp_path, bad_name, capsys):
    vault, state, key, _ = _make_backup_agent_inputs(tmp_path)
    argv = _backup_agent_argv(vault, state, key, tmp_path / bad_name)
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2
    assert "local.vip.backup.<library>.plist" in capsys.readouterr().err


@pytest.mark.parametrize("missing", ["vault", "state", "key"])
def test_backup_agent_rejects_missing_paths(monkeypatch, tmp_path, missing, capsys):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    removals = {
        "vault": lambda: (vault / "vault").unlink(),
        "state": state.rmdir,
        "key": key.unlink,
    }
    removals[missing]()
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2
    assert "Missing vault, state or signing key" in capsys.readouterr().err


@pytest.mark.parametrize("mode", ["missing", "world_readable"])
def test_backup_agent_rejects_missing_or_non_private_launcher(
    monkeypatch, tmp_path, mode, capsys
):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    launcher = tmp_path / "storage/backup_start.py"
    if mode == "missing":
        launcher.unlink()
    else:
        launcher.chmod(0o644)
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2
    assert "Missing or invalid backup launcher" in capsys.readouterr().err


def _replace_with_symlink(path: Path, real_copy: Path) -> None:
    path.rename(real_copy)
    path.symlink_to(real_copy)


def _make_symlink_for(tmp_path: Path, name: str, target: Path) -> Path:
    link = tmp_path / name
    link.symlink_to(target)
    return link


def _apply_symlink_target(
    tmp_path: Path,
    target: str,
    paths: dict[str, Path],
) -> None:
    if target in ("vault", "state", "key"):
        paths[target] = _make_symlink_for(tmp_path, f"{target}_link", paths[target])
    elif target == "vault_db":
        _replace_with_symlink(paths["vault"] / "vault", tmp_path / "real_vault_db")
    elif target == "output":
        paths["output"].symlink_to(tmp_path / "redirected.plist")
    elif target == "output_parent":
        out_dir = tmp_path / "real_out"
        out_dir.mkdir()
        link_dir = _make_symlink_for(tmp_path, "link_out", out_dir)
        paths["output"] = link_dir / "local.vip.backup.home.plist"
    elif target == "launcher":
        _replace_with_symlink(paths["launcher"], tmp_path / "real_launcher.py")


@pytest.mark.parametrize(
    "target",
    ["vault", "vault_db", "state", "key", "output", "output_parent", "launcher"],
)
def test_backup_agent_rejects_symlinked_paths(monkeypatch, tmp_path, target):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    paths = {
        "vault": vault,
        "state": state,
        "key": key,
        "output": output,
        "launcher": tmp_path / "storage/backup_start.py",
    }
    _apply_symlink_target(tmp_path, target, paths)
    argv = _backup_agent_argv(
        paths["vault"],
        paths["state"],
        paths["key"],
        paths["output"],
        launcher=paths["launcher"],
    )
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2


def test_backup_agent_rejects_existing_output(monkeypatch, tmp_path):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    output.write_bytes(b"existing")
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(FileExistsError):
        vip_backup_agent.main()
