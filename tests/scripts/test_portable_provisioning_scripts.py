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
from unittest.mock import patch

import persistent_local_index.model_space as model_space
import pytest
import vip_backup_agent
import vip_runtime.build_release as build_release_mod
import vip_runtime.launch as launch_mod
import vip_runtime.runtime_release as runtime_release

import vip_fvs.eg2_candidate_identity as eg2_identity
import vip_fvs.eg2_model_loader as eg2_loader
import vip_fvs.portable_settings as portable_settings
from vip_fvs import portable_backup

# The installer prepends its checkout paths at import time.
with patch.object(sys, "path", sys.path.copy()):
    import vip_setup_mac

REPO_ROOT = Path(__file__).resolve().parents[2]
COMMIT = "a" * 40
TREE = "b" * 40
MANIFEST_BYTES = json.dumps({"release": "rel-001"}).encode("utf-8")


@pytest.fixture(autouse=True)
def _restore_process_state(monkeypatch):
    saved_path = list(sys.path)
    for key in ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
        monkeypatch.setenv(key, "")
    # install() is called directly, bypassing the umask set by main().
    saved_umask = os.umask(0o077)
    try:
        yield
    finally:
        sys.path[:] = saved_path
        os.umask(saved_umask)


def _make_fake_tools(base: Path) -> dict[str, str]:
    tools_dir = base / "bin"
    tools_dir.mkdir(parents=True, exist_ok=True)
    resolved = {}
    for name in ("ffmpeg", "ffprobe", "xcrun", "codesign"):
        tool = tools_dir / name
        tool.write_text(f"#!/bin/sh\necho {name}\n", encoding="utf-8")
        tool.chmod(0o755)
        resolved[name] = str(tool.resolve(strict=True))
    return resolved


def _patch_preflight_env(monkeypatch, tmp_path: Path):
    tools = _make_fake_tools(tmp_path)
    inventory = {"model": "eg2", "files": ["weights.bin"]}
    expected_sha = hashlib.sha256(
        model_space.canonical_json(inventory).encode()
    ).hexdigest()
    monkeypatch.setattr(vip_setup_mac.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(vip_setup_mac.platform, "machine", lambda: "arm64")
    monkeypatch.setattr(vip_setup_mac.sys, "version_info", (3, 13, 2, "final", 0))
    monkeypatch.setattr(
        vip_setup_mac,
        "git",
        lambda *args: COMMIT if args == ("rev-parse", "HEAD") else "",
    )
    monkeypatch.setattr(runtime_release, "_locked_dependencies", lambda repo: {})
    monkeypatch.setattr(runtime_release, "_validate_python", lambda *a: None)
    monkeypatch.setattr(
        eg2_loader, "verify_eg2_artifact_inventory", lambda m: inventory
    )
    monkeypatch.setitem(
        eg2_identity._PINNED_MODEL, "model_inventory_sha256", expected_sha
    )
    monkeypatch.setattr(vip_setup_mac.shutil, "which", lambda name: tools.get(name))
    return tools


def test_preflight_happy_path(monkeypatch, tmp_path):
    tools = _patch_preflight_env(monkeypatch, tmp_path)
    commands: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        commands.append(cmd)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(vip_setup_mac.subprocess, "run", fake_run)
    got_tools, revision = vip_setup_mac.preflight(tmp_path / "model", COMMIT)
    assert got_tools == tools
    assert revision == eg2_identity._PINNED_MODEL["model_revision"]
    assert commands == [
        [tools["ffmpeg"], "-version"],
        [tools["ffprobe"], "-version"],
        [tools["xcrun"], "swift", "--version"],
    ]


@pytest.mark.parametrize(
    ("attr", "value"),
    [
        ("system", lambda: "Linux"),
        ("machine", lambda: "x86_64"),
        ("version_info", (3, 12, 0, "final", 0)),
    ],
)
def test_preflight_rejects_wrong_platform(monkeypatch, tmp_path, attr, value):
    _patch_preflight_env(monkeypatch, tmp_path)
    target = vip_setup_mac.sys if attr == "version_info" else vip_setup_mac.platform
    monkeypatch.setattr(target, attr, value)
    with pytest.raises(SystemExit, match="arm64 Python 3.13"):
        vip_setup_mac.preflight(tmp_path / "model", COMMIT)


@pytest.mark.parametrize(
    ("head_sha", "porcelain"),
    [(COMMIT, " M scripts/vip_setup_mac.py"), ("c" * 40, "")],
)
def test_preflight_rejects_dirty_or_mismatched_git(
    monkeypatch, tmp_path, head_sha, porcelain
):
    _patch_preflight_env(monkeypatch, tmp_path)
    monkeypatch.setattr(
        vip_setup_mac,
        "git",
        lambda *args: head_sha if args == ("rev-parse", "HEAD") else porcelain,
    )
    with pytest.raises(SystemExit, match="clean checkout"):
        vip_setup_mac.preflight(tmp_path / "model", COMMIT)


def test_preflight_rejects_unverified_inventory(monkeypatch, tmp_path):
    _patch_preflight_env(monkeypatch, tmp_path)
    monkeypatch.setitem(eg2_identity._PINNED_MODEL, "model_inventory_sha256", "0" * 64)
    with pytest.raises(SystemExit, match="UNVERIFIED_EG2_INVENTORY"):
        vip_setup_mac.preflight(tmp_path / "model", COMMIT)


@pytest.mark.parametrize("missing_tool", ["ffmpeg", "ffprobe", "xcrun", "codesign"])
def test_preflight_rejects_missing_tool(monkeypatch, tmp_path, missing_tool):
    tools = _patch_preflight_env(monkeypatch, tmp_path)
    tools.pop(missing_tool)
    with pytest.raises(SystemExit, match=f"Missing {missing_tool}"):
        vip_setup_mac.preflight(tmp_path / "model", COMMIT)


def _fake_build_release(repo, commit, tree, stage):
    stage.mkdir(parents=True, exist_ok=True)
    (stage / "release-manifest.json").write_bytes(MANIFEST_BYTES)


def _fake_activate_release(root, stage, python_executable):
    release = root / "runtime/releases/rel-001"
    stage.rename(release)
    return release


def _make_install_runner(probe_result):
    def fake_run(cmd, **kwargs):
        if str(cmd[0]) == "/bin/sh":
            out_dir = Path(cmd[cmd.index("--out") + 1])
            (out_dir / "VIPDesktop.app").mkdir()
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        return probe_result

    return fake_run


def _patch_install_deps(monkeypatch, probe_result):
    monkeypatch.setattr(vip_setup_mac, "git", lambda *args: TREE)
    monkeypatch.setattr(build_release_mod, "build_release", _fake_build_release)
    monkeypatch.setattr(runtime_release, "activate_release", _fake_activate_release)
    monkeypatch.setattr(runtime_release, "resolve_current", lambda root: root / "cur")
    monkeypatch.setattr(launch_mod, "verify_delivery", lambda root, rel, cur: None)
    monkeypatch.setattr(
        vip_setup_mac.subprocess, "run", _make_install_runner(probe_result)
    )
    return hashlib.sha256(MANIFEST_BYTES).hexdigest()


def test_cli_enforces_private_configuration_and_defaults_to_no_disclosure(monkeypatch, tmp_path):
    base = tmp_path.resolve()
    tools = _make_fake_tools(base)
    model = base / "model"
    model.mkdir()
    workspace = base / "workspace"
    _patch_install_deps(
        monkeypatch, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
    )
    monkeypatch.setattr(vip_setup_mac, "preflight", lambda *args: (tools, "rev-123"))
    monkeypatch.setattr(sys, "argv", [
        "vip_setup_mac.py", "--commit", COMMIT, "--model", str(model),
        "--workspace", str(workspace), "--install",
    ])
    os.umask(0o022)  # Autouse fixture restores the caller's mask after the test.
    vip_setup_mac.main()
    config = workspace / "config"
    assert config.stat().st_mode & 0o777 == 0o700
    for name in ("runtime.json", "management.json", "python-executable"):
        assert (config / name).stat().st_mode & 0o777 == 0o600
    assert json.loads((config / "runtime.json").read_text())["allow_mcp_frame_disclosure"] is False
    management = json.loads((config / "management.json").read_text())
    assert management["collection_read"] is False
    assert management["session_capabilities"]["allow_collection_read"] is False


def test_install_creates_workspace_files_and_permissions(
    monkeypatch, tmp_path, capsys
):
    base = tmp_path.resolve()
    tools = _make_fake_tools(base)
    manifest_sha = _patch_install_deps(
        monkeypatch, SimpleNamespace(returncode=0, stdout='{"readers": []}', stderr="")
    )
    workspace = base / "workspace"
    args = SimpleNamespace(
        workspace=workspace,
        commit=COMMIT,
        model=base / "model",
        visual=True,
        collections=True,
    )
    vip_setup_mac.install(args, tools, "rev-123")

    runtime_cfg = json.loads((workspace / "config/runtime.json").read_text())
    assert (workspace / "config").stat().st_mode & 0o777 == 0o700
    for name in ("runtime.json", "management.json", "python-executable"):
        assert (workspace / "config" / name).stat().st_mode & 0o777 == 0o600
    assert runtime_cfg["python_executable"] == sys.executable
    assert runtime_cfg["models"] == [{"name": "eg2", "path": str(args.model), "revision": "rev-123"}]
    assert runtime_cfg["authority"] == "PERSONAL_LOCAL"
    assert runtime_cfg["allow_mcp_frame_disclosure"] is True
    assert runtime_cfg["delivery_pins"]["manifest"] == manifest_sha
    assert (workspace / "config/python-executable").read_text() == sys.executable + "\n"
    assert json.loads((workspace / "config/management.json").read_text()) == {
        "collection_read": True,
        "session_capabilities": {"allow_collection_read": True},
    }
    assert (workspace / "storage/start.py").read_bytes() == (
        REPO_ROOT / "scripts/vip_storage_start.py"
    ).read_bytes()
    backup_start = workspace / "storage/backup_start.py"
    assert backup_start.read_bytes() == (
        REPO_ROOT / "scripts/vip_backup_start.py"
    ).read_bytes()
    assert backup_start.stat().st_mode & 0o777 == 0o600
    assert json.loads((workspace / "storage/release.json").read_text()) == {
        "directory": "rel-001",
        "sha256": manifest_sha,
    }
    launcher = workspace / "vip-mcp.sh"
    assert launcher.stat().st_mode & 0o777 == 0o700
    assert "personal-mcp" in launcher.read_text()
    assert (workspace / "personal").stat().st_mode & 0o777 == 0o700
    assert (workspace / "VIP Discovery.app").is_dir()
    assert json.loads(capsys.readouterr().out) == {
        "workspace": str(workspace),
        "release": "rel-001",
        "mcp": str(launcher),
        "desktop": str(workspace / "VIP Discovery.app"),
    }


def test_install_rejects_existing_or_symlinked_workspace(tmp_path):
    base = tmp_path.resolve()
    existing = base / "existing"
    existing.mkdir()
    real_dir = base / "real"
    real_dir.mkdir()
    link = base / "link"
    link.symlink_to(real_dir)
    for bad_workspace in (existing, link, link / "child"):
        args = SimpleNamespace(
            workspace=bad_workspace,
            commit=COMMIT,
            model=base / "model",
            visual=False,
            collections=False,
        )
        with pytest.raises(SystemExit, match="without symlinks"):
            vip_setup_mac.install(args, {}, "rev-123")


@pytest.mark.parametrize(("returncode", "stdout"), [(1, ""), (0, '{"readers": ["unexpected"]}')])
def test_install_rejects_failed_storage_probe(monkeypatch, tmp_path, returncode, stdout):
    base = tmp_path.resolve()
    tools = _make_fake_tools(base)
    _patch_install_deps(
        monkeypatch, SimpleNamespace(returncode=returncode, stdout=stdout, stderr="probe boom")
    )
    args = SimpleNamespace(
        workspace=base / "workspace",
        commit=COMMIT,
        model=base / "model",
        visual=False,
        collections=False,
    )
    with pytest.raises(SystemExit, match="Storage probe failed: probe boom"):
        vip_setup_mac.install(args, tools, "rev-123")


def _load_copied_storage_start(workspace: Path, release_dir: str, sha256: str):
    storage = workspace / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    start_py = storage / "start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_storage_start.py", start_py)
    (storage / "release.json").write_text(
        json.dumps({"directory": release_dir, "sha256": sha256}), encoding="utf-8"
    )
    spec = importlib.util.spec_from_file_location("vip_storage_start_test", start_py)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _assert_storage_refusal(module, capsys, code):
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err) == {"error_code": code}


def test_storage_start_rejects_path_escape_and_bad_sha(tmp_path, capsys):
    workspace = tmp_path.resolve()
    releases = workspace / "runtime/releases"
    releases.mkdir(parents=True)
    escaped = workspace / "runtime/escaped"
    escaped.mkdir()
    manifest = b'{"release": "escaped"}'
    (escaped / "release-manifest.json").write_bytes(manifest)
    good_sha = hashlib.sha256(manifest).hexdigest()

    escape_mod = _load_copied_storage_start(workspace, "../escaped", good_sha)
    _assert_storage_refusal(escape_mod, capsys, "STORAGE_RELEASE_MISMATCH")

    rel = releases / "rel-1"
    rel.mkdir()
    (rel / "release-manifest.json").write_bytes(manifest)
    bad_sha_mod = _load_copied_storage_start(workspace, "rel-1", "0" * 64)
    _assert_storage_refusal(bad_sha_mod, capsys, "STORAGE_RELEASE_MISMATCH")


def test_storage_start_rejects_interpreter_mismatch(monkeypatch, tmp_path, capsys):
    workspace = tmp_path.resolve()
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    manifest = b'{"release": "rel-1"}'
    (rel / "release-manifest.json").write_bytes(manifest)
    mod = _load_copied_storage_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    server = SimpleNamespace(
        python_executable=Path("/nonexistent/python3"),
        application_path=rel / "application",
    )
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    _assert_storage_refusal(mod, capsys, "STORAGE_INTERPRETER_MISMATCH")


def test_storage_start_sets_env_and_invokes_settings_main(monkeypatch, tmp_path):
    workspace = tmp_path.resolve()
    rel = workspace / "runtime/releases/rel-1"
    (rel / "launchers").mkdir(parents=True)
    manifest = b'{"release": "rel-1"}'
    (rel / "release-manifest.json").write_bytes(manifest)
    mod = _load_copied_storage_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    app_path = rel / "application"
    server = SimpleNamespace(
        python_executable=Path(sys.executable), application_path=app_path
    )
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    captured: dict[str, object] = {}

    def fake_storage_main(ws):
        captured["workspace"] = ws
        captured["env"] = {
            k: os.environ.get(k)
            for k in ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")
        }
        captured["sys_path_head"] = sys.path[:2]

    monkeypatch.setattr(portable_settings, "main", fake_storage_main)
    mod.main()

    assert captured["workspace"] == workspace
    assert captured["env"] == {
        "VIP_WORKSPACE": str(workspace),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    assert captured["sys_path_head"] == [
        str(app_path / "src"),
        str(app_path / "experiments"),
    ]


def _load_copied_backup_start(workspace: Path, release_dir: str, sha256: str):
    storage = workspace / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    backup_start = storage / "backup_start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_backup_start.py", backup_start)
    backup_start.chmod(0o600)
    (storage / "release.json").write_text(
        json.dumps({"directory": release_dir, "sha256": sha256}), encoding="utf-8"
    )
    spec = importlib.util.spec_from_file_location("vip_backup_start_test", backup_start)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
    _assert_storage_refusal(escape_mod, capsys, "STORAGE_RELEASE_MISMATCH")

    rel = releases / "rel-1"
    rel.mkdir()
    (rel / "release-manifest.json").write_bytes(manifest)
    bad_sha_mod = _load_copied_backup_start(workspace, "rel-1", "0" * 64)
    _assert_storage_refusal(bad_sha_mod, capsys, "STORAGE_RELEASE_MISMATCH")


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
    _assert_storage_refusal(mod, capsys, "STORAGE_INTERPRETER_MISMATCH")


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
    storage = tmp_path / "storage"
    storage.mkdir()
    launcher = storage / "backup_start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_backup_start.py", launcher)
    launcher.chmod(0o600)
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
    (custom_ws / "storage").mkdir(parents=True)
    custom_launcher = custom_ws / "storage/backup_start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_backup_start.py", custom_launcher)
    custom_launcher.chmod(0o600)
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


@pytest.mark.parametrize(
    "target",
    ["vault", "vault_db", "state", "key", "output", "output_parent", "launcher"],
)
def test_backup_agent_rejects_symlinked_paths(monkeypatch, tmp_path, target):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    launcher = tmp_path / "storage/backup_start.py"
    if target == "vault":
        link = tmp_path / "vault_link"
        link.symlink_to(vault)
        vault = link
    elif target == "vault_db":
        real_db = tmp_path / "real_vault_db"
        (vault / "vault").rename(real_db)
        (vault / "vault").symlink_to(real_db)
    elif target == "state":
        link = tmp_path / "state_link"
        link.symlink_to(state)
        state = link
    elif target == "key":
        link = tmp_path / "key_link"
        link.symlink_to(key)
        key = link
    elif target == "output":
        output.symlink_to(tmp_path / "redirected.plist")
    elif target == "output_parent":
        out_dir = tmp_path / "real_out"
        out_dir.mkdir()
        link_dir = tmp_path / "link_out"
        link_dir.symlink_to(out_dir)
        output = link_dir / "local.vip.backup.home.plist"
    elif target == "launcher":
        real_launcher = tmp_path / "real_launcher.py"
        launcher.rename(real_launcher)
        launcher.symlink_to(real_launcher)
    monkeypatch.setattr(
        sys, "argv", _backup_agent_argv(vault, state, key, output, launcher=launcher)
    )
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2


def test_backup_agent_rejects_existing_output(monkeypatch, tmp_path):
    vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    output.write_bytes(b"existing")
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(FileExistsError):
        vip_backup_agent.main()
