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


def _stage_backup_agent_release(
    monkeypatch,
    workspace: Path,
    *,
    sha_override: str | None = None,
    python_path: Path | None = None,
):
    rel = workspace / "runtime/releases/rel-1"
    app_path = rel / "application"
    (rel / "launchers").mkdir(parents=True, exist_ok=True)
    (app_path / "src").mkdir(parents=True, exist_ok=True)
    (app_path / "experiments").mkdir(parents=True, exist_ok=True)
    manifest = b'{"release": "rel-1"}'
    (rel / "release-manifest.json").write_bytes(manifest)
    digest = hashlib.sha256(manifest).hexdigest() if sha_override is None else sha_override
    storage = workspace / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    pin_path = storage / "release.json"
    pin_path.write_text(json.dumps({"directory": "rel-1", "sha256": digest}), encoding="utf-8")
    server = SimpleNamespace(
        python_executable=Path(sys.executable) if python_path is None else python_path,
        application_path=app_path,
    )
    monkeypatch.setattr(runtime_release, "resolve_release", lambda ws, r: server)
    return server, pin_path


def _make_backup_agent_inputs(tmp_path: Path):
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    vault = workspace / "vault_dir"
    vault.mkdir(mode=0o700)
    (vault / "vault").write_bytes(b"sqlite-placeholder")
    state = workspace / "personal"
    state.mkdir(mode=0o700)
    key = workspace / "publisher.key"
    key.write_bytes(b"k" * 32)
    output = tmp_path / "local.vip.backup.home.plist"
    return workspace, vault, state, key, output


def _backup_agent_argv(vault: Path, state: Path, key: Path, output: Path) -> list[str]:
    return [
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


def _make_open_tracer(real_open, ops: list[str]):
    def trace_open(path, flags, mode=0o777, *args, **kwargs):
        if flags & os.O_CREAT:
            expected_flags = os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
            assert flags & expected_flags == expected_flags
            assert mode == 0o600
            ops.append("open_excl_0600")
        return real_open(path, flags, mode, *args, **kwargs)

    return trace_open


def _trace_atomic_write(monkeypatch) -> list[str]:
    ops: list[str] = []
    real_open, real_fsync, real_replace = os.open, os.fsync, os.replace
    monkeypatch.setattr(os, "open", _make_open_tracer(real_open, ops))
    monkeypatch.setattr(os, "fsync", lambda fd: (ops.append("fsync"), real_fsync(fd))[1])
    monkeypatch.setattr(
        os, "replace", lambda src, dst: (ops.append("replace"), real_replace(src, dst))[1]
    )
    return ops


def test_backup_agent_generates_pinned_isolated_0600_plist(monkeypatch, tmp_path):
    workspace, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    server, pin_path = _stage_backup_agent_release(monkeypatch, workspace)
    ops = _trace_atomic_write(monkeypatch)
    argv = [
        *_backup_agent_argv(vault, state, key, output),
        "--release-pin",
        str(pin_path),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    vip_backup_agent.main()

    assert output.stat().st_mode & 0o777 == 0o600
    assert ops[:3] == ["open_excl_0600", "fsync", "replace"]
    plist = plistlib.loads(output.read_bytes())
    assert plist["Label"] == "local.vip.backup.home"
    assert plist["RunAtLoad"] is True
    assert plist["KeepAlive"] is True
    assert plist["ThrottleInterval"] == 60
    assert plist["ProcessType"] == "Background"
    assert plist["Umask"] == 0o077
    assert plist["WorkingDirectory"] == str(server.application_path)
    assert plist["ProgramArguments"][:5] == [sys.executable, "-I", "-B", "-u", "-c"]
    assert plist["ProgramArguments"][6:] == [
        str(server.application_path / "src"),
        str(server.application_path / "experiments"),
        "--vault",
        str(vault.absolute()),
        "watch",
        "--state",
        str(state.absolute()),
        "--key",
        str(key.absolute()),
    ]
    assert "PYTHONPATH" not in plist["EnvironmentVariables"]
    assert plist["EnvironmentVariables"] == {
        "VIP_WORKSPACE": str(workspace.absolute()),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "DO_NOT_TRACK": "1",
        "TOKENIZERS_PARALLELISM": "false",
    }


@pytest.mark.parametrize(
    "case",
    [
        ("0" * 64, None, "STORAGE_RELEASE_MISMATCH"),
        (None, Path("/nonexistent/other/python"), "STORAGE_INTERPRETER_MISMATCH"),
    ],
)
def test_backup_agent_rejects_unverified_release_or_interpreter(monkeypatch, tmp_path, case):
    sha_override, python_path, expected_error = case
    workspace, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    _stage_backup_agent_release(
        monkeypatch, workspace, sha_override=sha_override, python_path=python_path
    )
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(RuntimeError, match=expected_error):
        vip_backup_agent.main()
    assert not output.exists()


@pytest.mark.parametrize(
    "bad_name", ["wrong.prefix.home.plist", "local.vip.backup.home.xml"]
)
def test_backup_agent_rejects_bad_plist_name(monkeypatch, tmp_path, bad_name, capsys):
    _, vault, state, key, _ = _make_backup_agent_inputs(tmp_path)
    argv = _backup_agent_argv(vault, state, key, tmp_path / bad_name)
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2
    assert "local.vip.backup.<library>.plist" in capsys.readouterr().err


@pytest.mark.parametrize("missing", ["vault", "state", "key"])
def test_backup_agent_rejects_missing_paths(monkeypatch, tmp_path, missing, capsys):
    _, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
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


def _make_symlink(link: Path, target: Path) -> Path:
    link.symlink_to(target)
    return link


def _symlink_vault_db(vault: Path, tmp_path: Path) -> Path:
    real_db = tmp_path / "real_vault_db"
    real_db.write_bytes(b"db")
    (vault / "vault").unlink()
    (vault / "vault").symlink_to(real_db)
    return vault


@pytest.mark.parametrize(
    "target", ["vault", "vault_db", "state", "key", "output", "output_parent"]
)
def test_backup_agent_rejects_symlinked_paths(monkeypatch, tmp_path, target):
    workspace, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    _stage_backup_agent_release(monkeypatch, workspace)
    mutators = {
        "vault": lambda: (_make_symlink(tmp_path / "vault_link", vault), state, key, output),
        "vault_db": lambda: (_symlink_vault_db(vault, tmp_path), state, key, output),
        "state": lambda: (vault, _make_symlink(tmp_path / "state_link", state), key, output),
        "key": lambda: (vault, state, _make_symlink(tmp_path / "key_link", key), output),
        "output": lambda: (
            vault,
            state,
            key,
            _make_symlink(output, tmp_path / "redirected.plist"),
        ),
        "output_parent": lambda: (
            vault,
            state,
            key,
            _make_symlink(tmp_path / "out_dir_link", tmp_path) / "local.vip.backup.home.plist",
        ),
    }
    vault, state, key, output = mutators[target]()
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2


def _replace_with_dir(path: Path) -> None:
    path.unlink()
    path.mkdir(mode=0o700)


@pytest.mark.parametrize("kind", ["non_regular_key", "non_regular_vault_db", "public_key"])
def test_backup_agent_rejects_non_regular_or_non_private_inputs(monkeypatch, tmp_path, kind):
    workspace, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    _stage_backup_agent_release(monkeypatch, workspace)
    mutators = {
        "non_regular_key": lambda: _replace_with_dir(key),
        "non_regular_vault_db": lambda: _replace_with_dir(vault / "vault"),
        "public_key": lambda: key.chmod(0o644),
    }
    mutators[kind]()
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()
    assert exc.value.code == 2


def test_backup_agent_rejects_existing_output(monkeypatch, tmp_path):
    workspace, vault, state, key, output = _make_backup_agent_inputs(tmp_path)
    _stage_backup_agent_release(monkeypatch, workspace)
    output.write_bytes(b"existing")
    monkeypatch.setattr(sys, "argv", _backup_agent_argv(vault, state, key, output))
    with pytest.raises(FileExistsError):
        vip_backup_agent.main()
