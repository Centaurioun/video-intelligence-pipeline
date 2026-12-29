from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import plistlib
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
import vip_backup_agent
import vip_setup_mac
from persistent_local_index.model_space import canonical_json
from vip_runtime import build_release as runtime_build_release
from vip_runtime import launch as runtime_launch
from vip_runtime import runtime_release

from vip_fvs import eg2_candidate_identity, eg2_model_loader, portable_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
COMMIT_SHA = "a" * 40
TREE_SHA = "b" * 40
ENV_KEYS = ("VIP_WORKSPACE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")


@pytest.fixture(autouse=True)
def _restore_process_state():
    orig_sys_path = list(sys.path)
    orig_env = {key: os.environ.get(key) for key in ENV_KEYS}
    orig_umask = os.umask(0o022)
    os.umask(orig_umask)
    try:
        yield
    finally:
        sys.path[:] = orig_sys_path
        os.umask(orig_umask)
        for key, value in orig_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_fake_tools(tmp_path: Path) -> dict[str, str]:
    tools_dir = tmp_path.resolve() / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    tools: dict[str, str] = {}
    for name in ("ffmpeg", "ffprobe", "xcrun", "codesign"):
        tool_path = tools_dir / name
        tool_path.write_text(f"#!/bin/sh\necho {name}\n", encoding="utf-8")
        tool_path.chmod(0o755)
        tools[name] = str(tool_path.resolve(strict=True))
    return tools


def _fake_validate_python(_exe: str, _env: object, _deps: object) -> None:
    return None


def _fake_locked_deps(_repo: Path) -> list[dict[str, str]]:
    return []


def _fake_git_tree(*_args: str) -> str:
    return TREE_SHA


def _fake_build_release(
    _repo: Path,
    _commit: str,
    _tree: str,
    stage: Path,
) -> None:
    stage.mkdir(parents=True, exist_ok=True)
    (stage / "release-manifest.json").write_text('{"schema":"v1"}', encoding="utf-8")


def _fake_activate_release(
    root: Path,
    stage: Path,
    *,
    python_executable: Path,
) -> Path:
    assert python_executable == Path(sys.executable)
    release = root / "runtime/releases/rel-001"
    stage.rename(release)
    return release


def _fake_resolve_current(root: Path) -> SimpleNamespace:
    return SimpleNamespace(release_path=root / "runtime/releases/rel-001")


def _fake_verify_delivery(_root: Path, _release: Path, _current: object) -> None:
    return None


def _patch_preflight_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    commit: str = COMMIT_SHA,
) -> tuple[dict[str, str], list[list[str]], str]:
    tools = _make_fake_tools(tmp_path)
    inventory = {"model.safetensors": "1" * 64}
    inventory_sha = _sha256_bytes(canonical_json(inventory).encode("utf-8"))
    pinned = {"model_inventory_sha256": inventory_sha, "model_revision": "rev-test-1"}
    git_outputs = {
        ("rev-parse", "HEAD"): commit,
        ("status", "--porcelain", "--untracked-files=normal"): "",
    }
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    monkeypatch.setattr(platform, "machine", lambda: "arm64")
    monkeypatch.setattr(sys, "version_info", (3, 13, 1, "final", 0))
    monkeypatch.setattr(vip_setup_mac, "git", lambda *args: git_outputs.get(args, ""))
    monkeypatch.setattr(shutil, "which", tools.get)
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(runtime_release, "_validate_python", _fake_validate_python)
    monkeypatch.setattr(runtime_release, "_locked_dependencies", _fake_locked_deps)
    monkeypatch.setattr(
        eg2_model_loader,
        "verify_eg2_artifact_inventory",
        lambda _model: inventory,
    )
    monkeypatch.setattr(eg2_candidate_identity, "_PINNED_MODEL", pinned)
    return tools, calls, pinned["model_revision"]


def _make_install_args(workspace: Path, model: Path) -> argparse.Namespace:
    return argparse.Namespace(
        workspace=workspace,
        model=model,
        commit=COMMIT_SHA,
        visual=True,
        collections=True,
        install=True,
    )


def _patch_install_deps(
    monkeypatch: pytest.MonkeyPatch,
    probe_result: subprocess.CompletedProcess[str],
) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(list(cmd))
        if cmd[0] == "/bin/sh":
            out_dir = Path(cmd[cmd.index("--out") + 1])
            (out_dir / "VIPDesktop.app").mkdir(parents=True, exist_ok=True)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return probe_result

    monkeypatch.setattr(vip_setup_mac, "git", _fake_git_tree)
    monkeypatch.setattr(runtime_build_release, "build_release", _fake_build_release)
    monkeypatch.setattr(runtime_release, "activate_release", _fake_activate_release)
    monkeypatch.setattr(runtime_release, "resolve_current", _fake_resolve_current)
    monkeypatch.setattr(runtime_launch, "verify_delivery", _fake_verify_delivery)
    monkeypatch.setattr(subprocess, "run", fake_run)
    return calls


def _stage_storage_workspace(
    tmp_path: Path,
    directory: str = "rel-001",
    manifest_sha: str | None = None,
) -> tuple[Path, Path, Path]:
    workspace = tmp_path.resolve() / "workspace"
    release_dir = workspace / "runtime/releases/rel-001"
    release_dir.mkdir(parents=True, exist_ok=True)
    manifest_bytes = b'{"schema":"vip-runtime-release.v1"}'
    (release_dir / "release-manifest.json").write_bytes(manifest_bytes)
    storage_dir = workspace / "storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    start_py = storage_dir / "start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_storage_start.py", start_py)
    pin_sha = (
        manifest_sha if manifest_sha is not None else _sha256_bytes(manifest_bytes)
    )
    (storage_dir / "release.json").write_text(
        json.dumps({"directory": directory, "sha256": pin_sha}),
        encoding="utf-8",
    )
    return workspace, start_py, release_dir


def _load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _make_backup_inputs(tmp_path: Path) -> dict[str, Path]:
    root = tmp_path.resolve()
    vault = root / "vault"
    vault.mkdir()
    (vault / "vault").write_text("vault-meta", encoding="utf-8")
    state = root / "state"
    state.mkdir()
    key = root / "publisher.key"
    key.write_bytes(b"k" * 32)
    output = root / "local.vip.backup.home.plist"
    return {"vault": vault, "state": state, "key": key, "output": output}


def _backup_argv(paths: dict[str, Path]) -> list[str]:
    return [
        "vip_backup_agent.py",
        "--vault",
        str(paths["vault"]),
        "--state",
        str(paths["state"]),
        "--key",
        str(paths["key"]),
        "--output",
        str(paths["output"]),
    ]


# --- scripts/vip_setup_mac.py: preflight() ---


def test_preflight_succeeds_on_verified_apple_silicon_host(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected_tools, calls, expected_rev = _patch_preflight_env(monkeypatch, tmp_path)
    model_dir = tmp_path.resolve() / "model"
    model_dir.mkdir()

    tools, revision = vip_setup_mac.preflight(model_dir, COMMIT_SHA)

    assert tools == expected_tools
    assert revision == expected_rev
    assert calls == [
        [expected_tools["ffmpeg"], "-version"],
        [expected_tools["ffprobe"], "-version"],
        [expected_tools["xcrun"], "swift", "--version"],
    ]


@pytest.mark.parametrize(
    ("target", "attr", "value"),
    [
        (platform, "system", "Linux"),
        (platform, "machine", "x86_64"),
        (sys, "version_info", (3, 12, 0, "final", 0)),
    ],
)
def test_preflight_rejects_unsupported_host(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    attr: str,
    value: object,
) -> None:
    monkeypatch.setattr(platform, "system", lambda: "Darwin")
    monkeypatch.setattr(platform, "machine", lambda: "arm64")
    monkeypatch.setattr(sys, "version_info", (3, 13, 1, "final", 0))
    patch_val = (lambda: value) if isinstance(value, str) else value
    monkeypatch.setattr(target, attr, patch_val)

    with pytest.raises(SystemExit, match="Apple silicon"):
        vip_setup_mac.preflight(Path("/tmp/model"), COMMIT_SHA)


@pytest.mark.parametrize(
    ("head_sha", "status_out"),
    [
        ("f" * 40, ""),
        (COMMIT_SHA, " M scripts/vip_setup_mac.py"),
    ],
)
def test_preflight_rejects_dirty_or_mismatched_checkout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    head_sha: str,
    status_out: str,
) -> None:
    _patch_preflight_env(monkeypatch, tmp_path)
    outputs = {
        ("rev-parse", "HEAD"): head_sha,
        ("status", "--porcelain", "--untracked-files=normal"): status_out,
    }
    monkeypatch.setattr(vip_setup_mac, "git", lambda *args: outputs.get(args, ""))

    with pytest.raises(SystemExit, match="clean checkout"):
        vip_setup_mac.preflight(tmp_path, COMMIT_SHA)


def test_preflight_rejects_eg2_inventory_digest_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_preflight_env(monkeypatch, tmp_path)
    monkeypatch.setattr(
        eg2_model_loader,
        "verify_eg2_artifact_inventory",
        lambda _model: {"tampered": "0" * 64},
    )

    with pytest.raises(SystemExit, match="UNVERIFIED_EG2_INVENTORY"):
        vip_setup_mac.preflight(tmp_path, COMMIT_SHA)


@pytest.mark.parametrize("missing_tool", ["ffmpeg", "ffprobe", "xcrun", "codesign"])
def test_preflight_rejects_missing_tool(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    missing_tool: str,
) -> None:
    tools, _calls, _rev = _patch_preflight_env(monkeypatch, tmp_path)
    del tools[missing_tool]
    monkeypatch.setattr(shutil, "which", tools.get)

    with pytest.raises(SystemExit, match=f"Missing {missing_tool}"):
        vip_setup_mac.preflight(tmp_path, COMMIT_SHA)


# --- scripts/vip_setup_mac.py: install() ---


def test_install_creates_workspace_artifacts_and_app(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tools = _make_fake_tools(tmp_path)
    root = tmp_path.resolve() / "workspace"
    model = tmp_path.resolve() / "model"
    model.mkdir()
    probe_ok = subprocess.CompletedProcess([], 0, '{"readers": []}', "")
    calls = _patch_install_deps(monkeypatch, probe_ok)

    vip_setup_mac.install(_make_install_args(root, model), tools, "rev-test-1")

    runtime_cfg = json.loads((root / "config/runtime.json").read_text(encoding="utf-8"))
    mgmt_cfg = json.loads((root / "config/management.json").read_text(encoding="utf-8"))
    release_pin = json.loads(
        (root / "storage/release.json").read_text(encoding="utf-8")
    )
    launcher = root / "vip-mcp.sh"
    summary = json.loads(capsys.readouterr().out)

    assert runtime_cfg["authority"] == "PERSONAL_LOCAL"
    assert runtime_cfg["allow_mcp_frame_disclosure"] is True
    assert runtime_cfg["models"] == [
        {"name": "eg2", "path": str(model), "revision": "rev-test-1"}
    ]
    assert mgmt_cfg == {
        "collection_read": True,
        "session_capabilities": {"allow_collection_read": True},
    }
    assert (root / "config/python-executable").read_text(
        encoding="utf-8"
    ) == sys.executable + "\n"
    assert (root / "storage/start.py").read_bytes() == (
        REPO_ROOT / "scripts/vip_storage_start.py"
    ).read_bytes()
    assert release_pin["directory"] == "rel-001"
    assert stat.S_IMODE(launcher.stat().st_mode) == 0o700
    assert (root / "VIP Discovery.app").is_dir()
    assert summary["workspace"] == str(root)
    assert summary["release"] == "rel-001"
    assert len(calls) == 2


@pytest.mark.parametrize("case", ["existing", "symlink_target", "symlink_parent"])
def test_install_rejects_existing_or_symlinked_workspace(
    tmp_path: Path,
    case: str,
) -> None:
    resolved = tmp_path.resolve()
    tools = _make_fake_tools(tmp_path)
    model = resolved / "model"
    model.mkdir()
    real_dir = resolved / "real"
    real_dir.mkdir()
    link_dir = resolved / "link"
    link_dir.symlink_to(real_dir, target_is_directory=True)
    candidates = {
        "existing": real_dir,
        "symlink_target": link_dir,
        "symlink_parent": link_dir / "child",
    }

    with pytest.raises(SystemExit, match="without symlinks"):
        vip_setup_mac.install(
            _make_install_args(candidates[case], model), tools, "rev-1"
        )


@pytest.mark.parametrize(
    "probe_spec",
    [
        (1, "", "boom"),
        (0, '{"readers": ["unexpected"]}', "bad readers"),
    ],
)
def test_install_rejects_failed_storage_probe(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    probe_spec: tuple[int, str, str],
) -> None:
    tools = _make_fake_tools(tmp_path)
    root = tmp_path.resolve() / "workspace"
    model = tmp_path.resolve() / "model"
    model.mkdir()
    returncode, stdout, stderr = probe_spec
    probe_fail = subprocess.CompletedProcess([], returncode, stdout, stderr)
    _patch_install_deps(monkeypatch, probe_fail)

    with pytest.raises(SystemExit, match="Storage probe failed"):
        vip_setup_mac.install(_make_install_args(root, model), tools, "rev-1")


# --- scripts/vip_storage_start.py: main() ---


@pytest.mark.parametrize(
    ("directory", "manifest_sha"),
    [
        ("../outside", None),
        ("rel-001", "0" * 64),
    ],
)
def test_storage_start_rejects_escape_or_bad_manifest_digest(
    tmp_path: Path,
    directory: str,
    manifest_sha: str | None,
) -> None:
    workspace, start_py, _release_dir = _stage_storage_workspace(
        tmp_path,
        directory=directory,
        manifest_sha=manifest_sha,
    )
    outside = workspace / "runtime/outside"
    outside.mkdir(parents=True, exist_ok=True)
    (outside / "release-manifest.json").write_bytes(b"{}")
    mod = _load_module("vip_storage_start_mismatch", start_py)

    with pytest.raises(RuntimeError, match="STORAGE_RELEASE_MISMATCH"):
        mod.main()


def test_storage_start_rejects_interpreter_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _workspace, start_py, _release_dir = _stage_storage_workspace(tmp_path)
    fake_server = SimpleNamespace(
        python_executable=Path("/wrong/python"),
        application_path=tmp_path.resolve() / "app",
    )
    monkeypatch.setattr(
        runtime_release, "resolve_release", lambda _ws, _rel: fake_server
    )
    mod = _load_module("vip_storage_start_interp", start_py)

    with pytest.raises(RuntimeError, match="STORAGE_INTERPRETER_MISMATCH"):
        mod.main()


def test_storage_start_sets_offline_env_and_invokes_portable_settings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace, start_py, _release_dir = _stage_storage_workspace(tmp_path)
    app_path = tmp_path.resolve() / "app"
    fake_server = SimpleNamespace(
        python_executable=Path(sys.executable),
        application_path=app_path,
    )
    observed: dict[str, object] = {}

    def fake_storage_main(ws: Path) -> None:
        observed["workspace"] = ws
        observed["env"] = {key: os.environ.get(key) for key in ENV_KEYS}
        observed["sys_path_head"] = list(sys.path[:2])

    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(
        runtime_release, "resolve_release", lambda _ws, _rel: fake_server
    )
    monkeypatch.setattr(portable_settings, "main", fake_storage_main)
    mod = _load_module("vip_storage_start_ok", start_py)

    mod.main()

    assert observed["workspace"] == workspace
    assert observed["env"] == {
        "VIP_WORKSPACE": str(workspace),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
    }
    assert observed["sys_path_head"] == [
        str(app_path / "src"),
        str(app_path / "experiments"),
    ]


# --- scripts/vip_backup_agent.py: main() ---


def test_backup_agent_writes_valid_launch_agent_plist(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths = _make_backup_inputs(tmp_path)
    monkeypatch.setattr(sys, "argv", _backup_argv(paths))

    vip_backup_agent.main()

    config = plistlib.loads(paths["output"].read_bytes())
    assert config["Label"] == "local.vip.backup.home"
    assert config["RunAtLoad"] is True
    assert config["KeepAlive"] is True
    assert config["ThrottleInterval"] == 60
    assert config["WorkingDirectory"] == str(REPO_ROOT)
    assert config["ProcessType"] == "Background"
    assert config["Umask"] == 0o077
    assert config["ProgramArguments"] == [
        sys.executable,
        "-B",
        "-s",
        "-u",
        "-m",
        "vip_fvs.portable_backup",
        "--vault",
        str(paths["vault"].absolute()),
        "watch",
        "--state",
        str(paths["state"].absolute()),
        "--key",
        str(paths["key"].absolute()),
    ]
    assert config["EnvironmentVariables"]["PYTHONPATH"] == ":".join(
        str(REPO_ROOT / folder) for folder in ("src", "experiments", "scripts")
    )


@pytest.mark.parametrize(
    "bad_name", ["wrong.prefix.home.plist", "local.vip.backup.home.xml"]
)
def test_backup_agent_rejects_invalid_plist_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    bad_name: str,
) -> None:
    paths = _make_backup_inputs(tmp_path)
    paths["output"] = tmp_path.resolve() / bad_name
    monkeypatch.setattr(sys, "argv", _backup_argv(paths))

    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()

    assert exc.value.code == 2
    assert "local.vip.backup.<library>.plist" in capsys.readouterr().err


@pytest.mark.parametrize("missing", ["vault", "state", "key"])
def test_backup_agent_rejects_missing_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    missing: str,
) -> None:
    paths = _make_backup_inputs(tmp_path)
    removers = {
        "vault": lambda: (paths["vault"] / "vault").unlink(),
        "state": paths["state"].rmdir,
        "key": paths["key"].unlink,
    }
    removers[missing]()
    monkeypatch.setattr(sys, "argv", _backup_argv(paths))

    with pytest.raises(SystemExit) as exc:
        vip_backup_agent.main()

    assert exc.value.code == 2
    assert "Missing vault, state or signing key" in capsys.readouterr().err


def test_backup_agent_refuses_overwrite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths = _make_backup_inputs(tmp_path)
    paths["output"].write_bytes(b"existing")
    monkeypatch.setattr(sys, "argv", _backup_argv(paths))

    with pytest.raises(FileExistsError):
        vip_backup_agent.main()
